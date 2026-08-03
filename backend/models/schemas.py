"""Pydantic models for API request and response schemas."""

from typing import Optional
from pydantic import BaseModel, HttpUrl, Field


class AskRequest(BaseModel):
    url: str = Field(..., description="The website URL to query")
    question: str = Field(..., description="The user's question about the webpage content")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID for memory")


class Source(BaseModel):
    heading: str = Field("", description="Section heading or title")
    text: str = Field(..., description="Relevant paragraph text")
    url: str = Field(..., description="Source URL")
    similarity_score: float = Field(0.0, description="Similarity score (0-1)")


class AskResponse(BaseModel):
    answer: str = Field(..., description="The generated answer")
    confidence: float = Field(0.0, description="Confidence score (0-1)")
    sources: list[Source] = Field(default_factory=list, description="Source citations")
    processing_time: str = Field("0s", description="Total processing time")
    conversation_id: Optional[str] = Field(None, description="Conversation ID for follow-ups")


class ScrapeRequest(BaseModel):
    url: str = Field(..., description="The website URL to scrape and index")
    crawl: bool = Field(False, description="Whether to crawl the entire domain")
    max_depth: Optional[int] = Field(None, description="Maximum crawl depth")


class ScrapeResponse(BaseModel):
    url: str = Field(..., description="The URL that was scraped")
    status: str = Field(..., description="Status: success, partial, or error")
    chunks_count: int = Field(0, description="Number of chunks indexed")
    pages_count: int = Field(1, description="Number of pages scraped")
    processing_time: str = Field("0s", description="Processing time")
    error: Optional[str] = Field(None, description="Error message if any")


class SummarizeRequest(BaseModel):
    url: str = Field(..., description="The website URL to summarize")
    max_length: Optional[int] = Field(500, description="Maximum summary length in words")


class SummarizeResponse(BaseModel):
    summary: str = Field(..., description="The generated summary")
    url: str = Field(..., description="Source URL")
    processing_time: str = Field("0s", description="Processing time")


class KeywordResponse(BaseModel):
    keywords: list[str] = Field(default_factory=list, description="Extracted keywords")
    url: str = Field(..., description="Source URL")
    processing_time: str = Field("0s", description="Processing time")


class KeywordRequest(BaseModel):
    url: str = Field(..., description="The website URL to extract keywords from")


class FAQResponse(BaseModel):
    faqs: list[dict] = Field(default_factory=list, description="Generated FAQ items with Q&A pairs")
    url: str = Field(..., description="Source URL")
    processing_time: str = Field("0s", description="Processing time")


class StatusResponse(BaseModel):
    status: str = Field("healthy", description="Service status")
    llm_provider: str = Field(..., description="Configured LLM provider")
    embedding_provider: str = Field(..., description="Configured embedding provider")
    vector_db_provider: str = Field(..., description="Configured vector DB provider")
    indexed_urls: int = Field(0, description="Number of indexed URLs")


class CacheDeleteResponse(BaseModel):
    status: str = Field(..., description="Operation status")
    deleted_count: int = Field(0, description="Number of cache entries deleted")


class HistoryResponse(BaseModel):
    items: list[dict] = Field(default_factory=list, description="History items")
    total: int = Field(0, description="Total history items")
