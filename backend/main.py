"""FastAPI application entry point for the URL Knowledge Assistant."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import router
from api.dependencies import rate_limit_middleware
from config import settings
from utils.logging_config import setup_logging

# Setup logging
setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    logger.info("=" * 50)
    logger.info("URL Knowledge Assistant Backend Starting")
    logger.info(f"LLM Provider: {settings.llm_provider}")
    logger.info(f"Embedding Provider: {settings.embedding_provider}")
    logger.info(f"Vector DB Provider: {settings.vector_db_provider}")
    logger.info(f"Host: {settings.host}:{settings.port}")
    logger.info("=" * 50)
    yield
    logger.info("Shutting down URL Knowledge Assistant Backend")
    try:
        from services.scraper.playwright_scraper import PlaywrightScraper
        PlaywrightScraper.cleanup()
    except ImportError:
        pass
    except Exception as e:
        logger.warning(f"Playwright cleanup error: {e}")

    try:
        from services.scraper.nodriver_scraper import NodriverScraper
        NodriverScraper.cleanup()
    except ImportError:
        pass
    except Exception as e:
        logger.warning(f"Nodriver cleanup error: {e}")


app = FastAPI(
    title="URL Knowledge Assistant API",
    description="AI-powered agent that answers questions about webpage content",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware
app.middleware("http")(rate_limit_middleware)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log incoming requests."""
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"{request.method} {request.url.path} -> {response.status_code}")
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please try again later."},
    )


# Include routers
app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        log_level=settings.log_level.lower(),
    )
