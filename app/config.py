import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    confluence_type: str  # "cloud", "datacenter" or "demo"
    url: str
    email: str
    token: str
    spaces: list[str]
    check_permissions: bool
    embedding_model: str
    chroma_dir: str
    ollama_url: str
    ollama_model: str
    top_k: int
    min_score: float
    sync_minutes: int


def load_settings() -> Settings:
    load_dotenv()
    env = os.getenv
    kind = env("CONFLUENCE_TYPE", "demo").strip().lower()
    if kind not in {"cloud", "datacenter", "demo"}:
        raise ValueError("CONFLUENCE_TYPE must be cloud, datacenter or demo")

    url = env("CONFLUENCE_URL", "").strip().rstrip("/")
    if kind == "cloud":
        url = url.removesuffix("/wiki")
    spaces = [s.strip() for s in env("CONFLUENCE_SPACES", "").split(",") if s.strip()]

    if kind == "demo":
        spaces = ["DEMO"]
    elif not (url and env("CONFLUENCE_TOKEN") and spaces):
        raise ValueError("Set CONFLUENCE_URL, CONFLUENCE_TOKEN and CONFLUENCE_SPACES in .env")

    return Settings(
        confluence_type=kind,
        url=url,
        email=env("CONFLUENCE_EMAIL", ""),
        token=env("CONFLUENCE_TOKEN", ""),
        spaces=spaces,
        # Permission checks are on unless explicitly disabled.
        check_permissions=kind != "demo" and env("CHECK_PERMISSIONS", "true").lower() != "false",
        embedding_model=env("EMBEDDING_MODEL", "BAAI/bge-m3"),
        chroma_dir=env("CHROMA_DIR", "data/chroma"),
        ollama_url=env("OLLAMA_URL", "http://localhost:11434").rstrip("/"),
        ollama_model=env("OLLAMA_MODEL", "llama3.1:8b"),
        top_k=int(env("TOP_K", "5")),
        min_score=float(env("MIN_SCORE", "0.3")),
        sync_minutes=int(env("SYNC_INTERVAL_MINUTES", "60")),
    )