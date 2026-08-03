# URL Knowledge Assistant

An AI-powered agent that accepts a website URL and a user's question, then answers the question **using only the information available on that webpage**. The agent never hallucinates or uses outside knowledge unless explicitly enabled.

## Architecture

```
┌─────────────────┐     ┌─────────────────────────────────────┐
│   Frontend      │     │           Backend (FastAPI)          │
│   (Next.js)     │────▶│                                      │
│                 │     │  ┌─────────┐  ┌──────────┐          │
│  ▪ URL Input    │     │  │Scraper  │  │Embeddings│          │
│  ▪ Chat UI      │     │  │Service  │─▶│Service   │          │
│  ▪ Citations    │     │  ├─────────┤  ├──────────┤          │
│  ▪ Dark Mode    │     │  │BS4      │  │Sentence  │          │
│                 │     │  │Trafilatura│  │Trans.  │          │
└─────────────────┘     │  │Readability│  │OpenAI   │          │
                         │  └─────────┘  │Gemini   │          │
                         │               └──────────┘          │
                         │                    │                │
                         │                    ▼                │
                         │  ┌─────────┐  ┌──────────┐          │
                         │  │Vector   │◀─│Retriever │          │
                         │  │Store    │  │Service   │          │
                         │  │ChromaDB │  └──────────┘          │
                         │  └─────────┘       │                │
                         │                    ▼                │
                         │  ┌─────────┐  ┌──────────┐          │
                         │  │LLM      │◀─│Router    │          │
                         │  │Service  │  │Agent     │          │
                         │  │Gemini/  │  └──────────┘          │
                         │  │OpenAI/  │                        │
                         │  │Claude   │                        │
                         │  └─────────┘                        │
                         └─────────────────────────────────────┘
```

## Features

### Core
- **URL-based Q&A**: Ask questions about any webpage content
- **Grounded Answers**: Answers are generated ONLY from retrieved webpage chunks, never from model knowledge
- **Source Citations**: Every answer includes references with similarity scores
- **Confidence Scoring**: Each answer includes a confidence score based on retrieval quality

### Advanced
- **Multi-strategy Scraping**: Automatic fallback between BeautifulSoup, Trafilatura, and Readability
- **Full Site Crawling**: Crawl entire documentation websites
- **Conversation Memory**: Maintain context across multiple questions about the same page
- **Multiple Outputs**: Summarization, keyword extraction, FAQ generation
- **AI Router Agent**: Automatically determines the appropriate workflow

### Technical
- **Multi-provider LLM Support**: Gemini, OpenAI GPT, Claude (configurable via `.env`)
- **Local Embeddings**: Sentence Transformers run locally (no API key needed)
- **Persistent Vector Store**: ChromaDB for efficient similarity search
- **Caching**: LRU memory cache + disk cache for scraped content
- **Security**: SSRF protection, URL validation, prompt injection prevention, rate limiting
- **Async Processing**: Concurrent embedding generation and API handling
- **Docker Support**: Full Docker Compose setup

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- (Optional) API keys for your chosen LLM provider

### 1. Clone & Setup

```bash
git clone <repository-url>
cd url-knowledge-assistant
```

### 2. Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

### 4. Configure Environment

```bash
cp .env.example .env
# Edit .env with your API keys
```

### 5. Run

**Backend:**
```bash
cd backend
python main.py
# Server starts at http://localhost:8000
```

**Frontend (separate terminal):**
```bash
cd frontend
npm run dev
# App starts at http://localhost:3000
```

### Using Docker Compose

```bash
docker-compose up --build
```

## API Reference

### POST `/ask`
Answer a question about a webpage.

```json
{
  "url": "https://example.com/docs",
  "question": "How do I create an API key?",
  "conversation_id": "optional-conversation-id"
}
```

**Response:**
```json
{
  "answer": "You can create API keys from the Developer Settings page...",
  "confidence": 0.95,
  "sources": [
    {
      "heading": "Authentication",
      "text": "You can create API keys from the Developer Settings page...",
      "url": "https://example.com/docs/authentication",
      "similarity_score": 96.0
    }
  ],
  "processing_time": "1.2s",
  "conversation_id": "conv_1234567890"
}
```

### POST `/scrape`
Scrape and index a webpage.

```json
{
  "url": "https://example.com/docs",
  "crawl": false,
  "max_depth": 3
}
```

### GET `/status`
Health check endpoint.

### DELETE `/cache`
Clear all cached data and indexed pages.

### GET `/history`
Get conversation history.

### POST `/summarize`
Summarize a webpage.

### POST `/keywords`
Extract important keywords.

### POST `/questions`
Generate FAQs from a webpage.

## Configuration

All configuration is via environment variables (see `.env.example`):

| Variable | Default | Options |
|----------|---------|---------|
| `LLM_PROVIDER` | `gemini` | `gemini`, `openai`, `claude` |
| `LLM_MODEL` | `gemini-2.0-flash` | Model-specific |
| `EMBEDDING_PROVIDER` | `sentence_transformer` | `sentence_transformer`, `openai`, `gemini` |
| `VECTOR_DB_PROVIDER` | `chroma` | `chroma` |
| `CHUNK_SIZE` | `1000` | Tokens per chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `MAX_CRAWL_DEPTH` | `3` | Maximum crawl depth |
| `CACHE_TTL_SECONDS` | `3600` | Cache TTL in seconds |

## Security

- **SSRF Protection**: Blocks requests to private/internal IP addresses
- **URL Validation**: Validates URL format and protocol
- **Rate Limiting**: 60 requests/minute per IP
- **Prompt Injection Prevention**: Detects and sanitizes injection attempts in webpage content
- **HTML Sanitization**: Removes scripts, event handlers, and dangerous elements
- **Size Limits**: Maximum page size of 5MB

## Project Structure

```
├── backend/
│   ├── api/              # FastAPI routes
│   │   ├── routes.py     # API endpoints
│   │   └── dependencies.py
│   ├── services/
│   │   ├── scraper/      # Web scraping (BS4, Trafilatura, Readability)
│   │   ├── embeddings/   # Embedding providers
│   │   ├── vectorstore/  # Vector database (ChromaDB)
│   │   ├── retriever/    # Similarity search
│   │   ├── llm/          # LLM providers (Gemini, OpenAI, Claude)
│   │   ├── router/       # AI Router Agent
│   │   ├── cache/        # Caching service
│   │   └── history/      # Conversation history
│   ├── models/           # Pydantic schemas
│   ├── utils/            # Utilities (URL, security, text, logging)
│   ├── main.py           # Application entry point
│   └── config.py         # Configuration
├── frontend/
│   ├── components/       # React components
│   ├── pages/            # Next.js pages
│   ├── hooks/            # Custom React hooks
│   ├── services/         # API client
│   └── styles/           # CSS styles
├── docker-compose.yml
├── .env.example
└── README.md
```

## Extending

The modular architecture makes it easy to add:

- **New Document Sources**: PDFs, DOCX, Confluence, SharePoint, GitHub
- **New Embedding Providers**: Add to `services/embeddings/`
- **New LLM Providers**: Add to `services/llm/`
- **New Vector Databases**: FAISS, Qdrant, Pinecone
- **New Scraping Strategies**: Puppeteer, Selenium, Firecrawl
