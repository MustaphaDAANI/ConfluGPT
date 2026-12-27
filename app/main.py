import logging
import threading
from contextlib import asynccontextmanager

from app.config import load_settings
from app.connectors.confluence_client import ConfluenceClient, DemoClient
from app.embeddings.embedding_service import EmbeddingService
from app.vectorstore.chroma_client import ChromaStore

log = logging.getLogger("rag")


def build_components(settings):
    if settings.confluence_type == "demo":
        confluence = DemoClient()
    else:
        confluence = ConfluenceClient(settings.confluence_type, settings.url,
                                      settings.email, settings.token)
    return confluence, ChromaStore(settings.chroma_dir), EmbeddingService(settings.embedding_model)


def create_app():
    from fastapi import FastAPI

    from app.api.chat import router
    from app.generation.llm_client import OllamaClient
    from app.retrieval.retriever import Retriever
    from app.services.rag_service import RagService
    from app.services.sync_service import sync_all

    logging.basicConfig(level=logging.INFO)

    @asynccontextmanager
    async def lifespan(app):
        settings = load_settings()
        confluence, store, embedder = build_components(settings)
        retriever = Retriever(store, embedder, confluence, settings.top_k,
                              settings.min_score, settings.check_permissions)
        app.state.settings = settings
        app.state.rag = RagService(retriever, OllamaClient(settings.ollama_url, settings.ollama_model))
        stop = threading.Event()

        def sync_loop():
            while True:
                try:
                    sync_all(settings.spaces, confluence, store, embedder)
                except Exception:
                    log.exception("Sync failed")
                if settings.sync_minutes <= 0 or stop.wait(settings.sync_minutes * 60):
                    return

        threading.Thread(target=sync_loop, daemon=True).start()
        yield
        stop.set()

    app = FastAPI(title="Confluence RAG", lifespan=lifespan)
    app.include_router(router)
    return app