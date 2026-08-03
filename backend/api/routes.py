"""API routes for the URL Knowledge Assistant."""

import time
import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Request

from models.schemas import (
    AskRequest, AskResponse, Source,
    ScrapeRequest, ScrapeResponse,
    SummarizeRequest, SummarizeResponse,
    KeywordResponse, FAQResponse,
    StatusResponse, CacheDeleteResponse, HistoryResponse,
    KeywordRequest,
)
from services.scraper.manager import ScraperManager
from services.embeddings.factory import create_embedding_provider
from services.vectorstore.factory import create_vector_store
from services.retriever import RetrieverService
from services.llm.factory import create_llm_provider
from services.cache import CacheManager
from services.history import HistoryManager
from services.router import RouterAgent
from utils.url_utils import validate_url, normalize_url
from utils.text_processing import chunk_text, extract_keywords as extract_kw
from utils.security import sanitize_for_llm
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize services
scraper_manager = ScraperManager()
embedding_provider = create_embedding_provider()
vector_store = create_vector_store()
retriever_service = RetrieverService(embedding_provider, vector_store)
llm_provider = create_llm_provider()
cache_manager = CacheManager()
history_manager = HistoryManager()
router_agent = RouterAgent(llm_provider)


def _process_url(url: str, crawl: bool = False, max_depth: Optional[int] = None) -> dict:
    """Scrape and index a URL (or crawl if requested)."""
    if not validate_url(url):
        raise HTTPException(status_code=400, detail=f"Invalid or blocked URL: {url}")

    url = normalize_url(url)
    start_time = time.time()

    # Check cache first
    cache_key = f"scrape:{url}"
    cached = cache_manager.get(cache_key)
    if cached and not crawl:
        logger.info(f"Cache hit for URL: {url}")
        # Ensure vector store has these chunks indexed (in case it was cleared)
        stats = vector_store.get_collection_stats()
        if stats.get("count", 0) == 0 and cached.get("chunks"):
            logger.info(f"Vector store empty but cache has chunks — re-indexing {len(cached['chunks'])} chunks")
            texts = [c["text"] for c in cached["chunks"]]
            embeddings = embedding_provider.embed_documents(texts)
            ids = [f"{normalize_url(url)}_chunk_{i}" for i in range(len(cached["chunks"]))]
            metadatas = []
            for chunk in cached["chunks"]:
                metadatas.append({
                    "source_url": chunk.get("source_url", url),
                    "heading": chunk.get("heading", ""),
                    "title": chunk.get("title", ""),
                    "index": chunk.get("index", 0),
                })
            vector_store.add_documents(texts, embeddings, metadatas, ids)
            logger.info(f"Re-indexed {len(cached['chunks'])} chunks into vector store")
        return {
            "url": url,
            "chunks": cached["chunks"],
            "pages_count": 1,
            "cached": True,
        }

    if crawl:
        depth = max_depth or settings.max_crawl_depth
        results = scraper_manager.crawl(url, max_depth=depth, max_pages=settings.max_pages_per_domain)
        pages_count = len(results)
        all_chunks = []
        for result in results:
            clean_content = sanitize_for_llm(result.content)
            chunks = chunk_text(clean_content, settings.chunk_size, settings.chunk_overlap)
            for chunk in chunks:
                chunk["source_url"] = result.url
                chunk["title"] = result.title
            all_chunks.extend(chunks)
    else:
        result = scraper_manager.scrape(url)
        if not result.success:
            raise HTTPException(status_code=502, detail=f"Failed to scrape URL: {result.error}")

        clean_content = sanitize_for_llm(result.content)
        pages_count = 1
        all_chunks = chunk_text(clean_content, settings.chunk_size, settings.chunk_overlap)
        for chunk in all_chunks:
            chunk["source_url"] = url
            chunk["title"] = result.title

    if not all_chunks:
        raise HTTPException(status_code=422, detail="No readable content extracted from the URL")

    # Generate embeddings
    texts = [c["text"] for c in all_chunks]
    logger.info(f"Generating embeddings for {len(texts)} chunks")
    embed_start = time.time()
    embeddings = embedding_provider.embed_documents(texts)
    embed_time = time.time() - embed_start
    logger.info(f"Embedding generation took {embed_time:.2f}s")

    # Prepare metadata
    ids = [f"{normalize_url(url)}_chunk_{i}" for i in range(len(all_chunks))]
    metadatas = []
    for chunk in all_chunks:
        metadatas.append({
            "source_url": chunk.get("source_url", url),
            "heading": chunk.get("heading", ""),
            "title": chunk.get("title", ""),
            "index": chunk.get("index", 0),
        })

    # Add to vector store
    vector_store.add_documents(texts, embeddings, metadatas, ids)

    processing_time = time.time() - start_time

    # Cache the result
    if not crawl:
        cache_manager.set(cache_key, {
            "chunks": all_chunks,
            "pages_count": pages_count,
        })

    return {
        "url": url,
        "chunks": all_chunks,
        "pages_count": pages_count,
        "processing_time": f"{processing_time:.2f}s",
    }


@router.post("/ask", response_model=AskResponse)
async def ask(request: AskRequest):
    """Answer a question about a webpage."""
    start_time = time.time()
    url = request.url.strip()
    question = request.question.strip()

    if not question:
        raise HTTPException(status_code=400, detail="Question is required")

    logger.info(f"Ask request - URL: {url}, Question: {question[:100]}...")

    # Process URL (scrape and index if needed)
    process_result = _process_url(url, crawl=False)
    normalized_url = process_result["url"]
    chunks = process_result["chunks"]

    # Retrieve relevant chunks from the current URL only
    retrieval_start = time.time()
    results = retriever_service.retrieve(
        query=question,
        k=5,
        score_threshold=0.05,
        filter={"source_url": normalized_url},
    )
    retrieval_time = time.time() - retrieval_start
    logger.info(f"Retrieval took {retrieval_time:.2f}s, found {len(results)} chunks")

    if not results:
        processing_time = time.time() - start_time
        answer = "I could not find this information on the provided webpage."
        response = AskResponse(
            answer=answer,
            confidence=0.0,
            sources=[],
            processing_time=f"{processing_time:.2f}s",
        )

        # Save to history
        history_manager.add_entry({
            "url": url,
            "question": question,
            "answer": answer,
            "confidence": 0.0,
            "sources": [],
            "conversation_id": request.conversation_id,
        })

        return response

    # Build context from retrieved chunks
    context_parts = []
    sources = []
    for i, chunk in enumerate(results):
        context_parts.append(f"[Source {i+1}]: {chunk['text']}")
        heading = chunk.get("metadata", {}).get("heading", "")
        source_url = chunk.get("metadata", {}).get("source_url", url)
        sources.append(Source(
            heading=heading,
            text=chunk["text"][:500] + ("..." if len(chunk["text"]) > 500 else ""),
            url=source_url,
            similarity_score=round(chunk["score"] * 100, 1),
        ))

    context = "\n\n".join(context_parts)

    # Generate answer using LLM
    llm_start = time.time()
    try:
        answer = llm_provider.generate_with_context(question, context)
    except Exception as e:
        logger.error(f"LLM generation failed: {e}")
        answer = "I could not find this information on the provided webpage."
    llm_time = time.time() - llm_start
    logger.info(f"LLM generation took {llm_time:.2f}s")

    # Calculate confidence based on retrieval scores
    scores = [s.similarity_score / 100.0 for s in sources]
    confidence = round(max(scores) if scores else 0.0, 2)

    # Check if answer indicates no information found
    if "could not find" in answer.lower() and "provided webpage" in answer.lower():
        confidence = 0.0

    processing_time = time.time() - start_time

    response = AskResponse(
        answer=answer,
        confidence=confidence,
        sources=sources,
        processing_time=f"{processing_time:.2f}s",
        conversation_id=request.conversation_id or f"conv_{int(time.time() * 1000)}",
    )

    # Save to history
    history_manager.add_entry({
        "url": url,
        "question": question,
        "answer": answer,
        "confidence": confidence,
        "sources": [s.model_dump() for s in sources],
        "conversation_id": response.conversation_id,
    })

    return response


@router.post("/scrape", response_model=ScrapeResponse)
async def scrape(request: ScrapeRequest):
    """Scrape and index a webpage."""
    start_time = time.time()
    url = request.url.strip()

    try:
        process_result = _process_url(url, crawl=request.crawl, max_depth=request.max_depth)
        return ScrapeResponse(
            url=process_result["url"],
            status="success",
            chunks_count=len(process_result.get("chunks", [])),
            pages_count=process_result.get("pages_count", 1),
            processing_time=process_result.get("processing_time", f"{time.time() - start_time:.2f}s"),
        )
    except HTTPException as e:
        return ScrapeResponse(
            url=url,
            status="error",
            chunks_count=0,
            pages_count=0,
            processing_time=f"{time.time() - start_time:.2f}s",
            error=e.detail,
        )
    except Exception as e:
        logger.error(f"Scrape error: {e}")
        return ScrapeResponse(
            url=url,
            status="error",
            chunks_count=0,
            pages_count=0,
            processing_time=f"{time.time() - start_time:.2f}s",
            error=str(e),
        )


@router.post("/summarize", response_model=SummarizeResponse)
async def summarize(request: SummarizeRequest):
    """Summarize a webpage."""
    start_time = time.time()
    url = request.url.strip()

    if not validate_url(url):
        raise HTTPException(status_code=400, detail=f"Invalid URL: {url}")

    url = normalize_url(url)

    # Check cache
    cache_key = f"summary:{url}"
    cached = cache_manager.get(cache_key)
    if cached:
        return SummarizeResponse(
            summary=cached["summary"],
            url=url,
            processing_time="0s (cached)",
        )

    # Scrape
    result = scraper_manager.scrape(url)
    if not result.success:
        raise HTTPException(status_code=502, detail=f"Failed to scrape: {result.error}")

    clean_content = sanitize_for_llm(result.content)

    # Generate summary via LLM
    summary_prompt = f"""Please provide a concise summary of the following webpage content in {request.max_length} words or less.

Content:
{clean_content[:8000]}

Summary:"""
    try:
        summary = llm_provider.generate(summary_prompt)
    except Exception as e:
        logger.error(f"Summarization failed: {e}")
        summary = "Could not generate summary."

    cache_manager.set(cache_key, {"summary": summary})

    return SummarizeResponse(
        summary=summary,
        url=url,
        processing_time=f"{time.time() - start_time:.2f}s",
    )


@router.post("/keywords", response_model=KeywordResponse)
async def keywords(request: KeywordRequest):
    """Extract important keywords from a webpage."""
    start_time = time.time()
    url = request.url.strip()

    if not validate_url(url):
        raise HTTPException(status_code=400, detail=f"Invalid URL: {url}")

    url = normalize_url(url)
    result = scraper_manager.scrape(url)
    if not result.success:
        raise HTTPException(status_code=502, detail=f"Failed to scrape: {result.error}")

    clean_content = sanitize_for_llm(result.content)
    kw = extract_kw(clean_content, top_n=50)

    return KeywordResponse(
        keywords=kw,
        url=url,
        processing_time=f"{time.time() - start_time:.2f}s",
    )


@router.post("/questions", response_model=FAQResponse)
async def questions(request: Request):
    """Generate FAQs from a webpage."""
    # Parse URL from request body
    body = await request.json()
    url = body.get("url", "").strip()

    start_time = time.time()

    if not validate_url(url):
        raise HTTPException(status_code=400, detail=f"Invalid URL: {url}")

    url = normalize_url(url)
    result = scraper_manager.scrape(url)
    if not result.success:
        raise HTTPException(status_code=502, detail=f"Failed to scrape: {result.error}")

    clean_content = sanitize_for_llm(result.content)

    # Generate FAQs via LLM
    faq_prompt = f"""Based on the following webpage content, generate 5-10 frequently asked questions (FAQs) with answers. 
Format each as: Q: [question] | A: [answer]

Content:
{clean_content[:8000]}

FAQs:"""
    try:
        response = llm_provider.generate(faq_prompt)
        faqs = []
        for line in response.strip().split("\n"):
            line = line.strip()
            if line.startswith("Q:") or line.startswith("Q:"):
                parts = line.split("| A:", 1) if "| A:" in line else line.split("A:", 1)
                if len(parts) == 2:
                    faqs.append({
                        "question": parts[0].replace("Q:", "").strip(),
                        "answer": parts[1].strip(),
                    })
    except Exception as e:
        logger.error(f"FAQ generation failed: {e}")
        faqs = []

    return FAQResponse(
        faqs=faqs,
        url=url,
        processing_time=f"{time.time() - start_time:.2f}s",
    )


@router.get("/status", response_model=StatusResponse)
async def status():
    """Health check endpoint."""
    stats = vector_store.get_collection_stats()
    return StatusResponse(
        status="healthy",
        llm_provider=llm_provider.name,
        embedding_provider=embedding_provider.name,
        vector_db_provider=settings.vector_db_provider,
        indexed_urls=stats.get("count", 0),
    )


@router.delete("/cache", response_model=CacheDeleteResponse)
async def delete_cache():
    """Clear all cached data and indexed pages."""
    # Clear vector store
    vector_store.delete_collection("web_knowledge")
    # Clear cache
    cache_count = cache_manager.clear()
    # Clear history
    history_count = history_manager.clear_all()

    return CacheDeleteResponse(
        status="success",
        deleted_count=cache_count + history_count,
    )


@router.get("/history", response_model=HistoryResponse)
async def get_history(limit: int = 50, offset: int = 0):
    """Get conversation history."""
    items = history_manager.get_all(limit=limit, offset=offset)
    return HistoryResponse(
        items=items,
        total=len(items),
    )
