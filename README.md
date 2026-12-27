# Confluence RAG

A chatbot API that answers questions from your Confluence pages and cites them.

## How it works

1. **Sync:** reads pages from Confluence, splits them into sections, embeds them and stores them in ChromaDB.
   Only new or changed pages are re-embedded. Deleted pages are removed.
2. **Ask:** finds the closest chunks, keeps only pages you are allowed to read, and sends them to a
   local model in Ollama, which answers with numbered sources.

## Project structure

    confluence-rag/
    ├── requirements.txt
    ├── .env
    └── app/
        ├── config.py                      settings from .env
        ├── main.py                        starts the API and the background sync
        ├── connectors/confluence_client.py  Cloud, Data Center and demo mode
        ├── ingestion/html_parser.py       Confluence HTML to text
        ├── ingestion/chunking.py          section-aware chunks
        ├── embeddings/embedding_service.py
        ├── vectorstore/chroma_client.py
        ├── retrieval/retriever.py         search and permission filter
        ├── generation/prompt_template.py
        ├── generation/llm_client.py       Ollama
        ├── services/sync_service.py       incremental sync
        ├── services/rag_service.py        question to answer
        └── api/chat.py                    POST /api/chat

## Requirements

- Python 3.12 or later
- VS Code with the Python extension
- [Ollama](https://ollama.com), installed and running

## Installation

Open the `confluence-rag` folder in VS Code, then open a terminal.

    python -m venv .venv

    # Windows (PowerShell)
    .venv\Scripts\Activate.ps1
    # macOS / Linux
    source .venv/bin/activate

    pip install -r requirements.txt
    ollama pull llama3.1:8b

## Configuration

Create a file named `.env` in the project root:

    CONFLUENCE_TYPE=demo
    CONFLUENCE_URL=
    CONFLUENCE_EMAIL=
    CONFLUENCE_TOKEN=
    CONFLUENCE_SPACES=
    CHECK_PERMISSIONS=true
    EMBEDDING_MODEL=BAAI/bge-m3
    OLLAMA_URL=http://localhost:11434
    OLLAMA_MODEL=llama3.1:8b
    TOP_K=5
    MIN_SCORE=0.3
    SYNC_INTERVAL_MINUTES=60

| Setting | Meaning |
|---|---|
| `CONFLUENCE_TYPE` | `demo`, `cloud` or `datacenter` |
| `CONFLUENCE_URL` | e.g. `https://yourcompany.atlassian.net` |
| `CONFLUENCE_EMAIL` | Cloud only |
| `CONFLUENCE_TOKEN` | API token (Cloud) or Personal Access Token (Data Center) |
| `CONFLUENCE_SPACES` | Space keys separated by commas |
| `CHECK_PERMISSIONS` | Keep `true` unless every user may read every indexed page |
| `MIN_SCORE` | Minimum similarity; lower it if relevant pages are missed |
| `SYNC_INTERVAL_MINUTES` | `0` syncs only at startup |

Never commit `.env` or share your token.

## Run

    uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000

The first start downloads the embedding model (about 2 GB). Wait for the sync line in the terminal.

## Ask a question

Open http://127.0.0.1:8000/docs, choose `POST /api/chat`, then **Try it out**:

    {"question": "How do I migrate a cube to EDHv3?"}

With a real Confluence and permission checks on, also fill in the `x-confluence-token` header with
your own token (and `x-confluence-email` on Cloud).

The response contains `answer` and `sources` (number, title and URL).

## Switching from demo to your Confluence

1. Stop the server.
2. Set `CONFLUENCE_TYPE`, the URL, the token and the space keys in `.env`.
3. Delete the `data/` folder to remove the demo page.
4. Start the server again.

## Limits

- Pages only: no blog posts or attachments.
- No hybrid search or reranking.
- Each sync downloads all pages.
- For local use. Before sharing it, add HTTPS and company sign-on.
- Delete `data/` after changing the embedding model or chunk sizes.
- Get your company's approval before indexing internal content.
