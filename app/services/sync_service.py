"""Incremental sync. Run once with: python -m app.services.sync_service"""
import hashlib
import logging

from app.ingestion.chunking import chunk_sections
from app.ingestion.html_parser import parse_sections

log = logging.getLogger("sync")


def sync_space(space: str, confluence, store, embedder) -> dict:
    indexed = {pid: h for pid, (s, h) in store.page_hashes().items() if s == space}
    stats = {"added": 0, "updated": 0, "unchanged": 0, "deleted": 0}
    seen = set()

    for page in confluence.iter_pages(space):
        seen.add(page.page_id)
        digest = hashlib.sha256(f"{page.title}\n{page.url}\n{page.html}".encode()).hexdigest()
        if indexed.get(page.page_id) == digest:
            stats["unchanged"] += 1
            continue

        texts = [f"{page.title}\n{c}" for c in chunk_sections(parse_sections(page.html))]
        # Embed before deleting, so a failure keeps the old version searchable.
        vectors = embedder.encode(texts) if texts else []
        existed = page.page_id in indexed
        store.delete_page(page.page_id)
        if texts:
            meta = {"page_id": page.page_id, "title": page.title, "space": space,
                    "url": page.url, "version": page.version,
                    "updated_at": page.updated_at, "content_hash": digest}
            store.add([f"{page.page_id}-{i}" for i in range(len(texts))],
                      texts, vectors, [dict(meta) for _ in texts])
        stats["updated" if existed else "added"] += 1

    # Reached only if the whole listing succeeded, so deletions are safe.
    for page_id in set(indexed) - seen:
        store.delete_page(page_id)
        stats["deleted"] += 1
    return stats


def sync_all(spaces, confluence, store, embedder):
    # Remove spaces that are no longer configured.
    for page_id, (space, _) in store.page_hashes().items():
        if space not in spaces:
            store.delete_page(page_id)
    for space in spaces:
        log.info("%s: %s", space, sync_space(space, confluence, store, embedder))


if __name__ == "__main__":
    from app.config import load_settings
    from app.main import build_components

    logging.basicConfig(level=logging.INFO)
    settings = load_settings()
    confluence, store, embedder = build_components(settings)
    sync_all(settings.spaces, confluence, store, embedder)