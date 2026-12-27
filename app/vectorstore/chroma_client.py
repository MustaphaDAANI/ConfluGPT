class ChromaStore:
    def __init__(self, path: str):
        import chromadb

        client = chromadb.PersistentClient(path=path)
        self.collection = client.get_or_create_collection(
            "confluence", metadata={"hnsw:space": "cosine"}
        )

    def page_hashes(self) -> dict[str, tuple[str, str]]:
        """page_id -> (space, content_hash) for everything indexed."""
        data = self.collection.get(include=["metadatas"])
        return {m["page_id"]: (m["space"], m["content_hash"]) for m in data["metadatas"]}

    def delete_page(self, page_id: str):
        self.collection.delete(where={"page_id": page_id})

    def add(self, ids, documents, embeddings, metadatas):
        self.collection.add(ids=ids, documents=documents,
                            embeddings=embeddings, metadatas=metadatas)

    def search(self, embedding, limit: int, space: str | None = None) -> list[dict]:
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=limit,
            where={"space": space} if space else None,
            include=["documents", "metadatas", "distances"],
        )
        return [
            {**meta, "content": doc, "score": 1 - distance}
            for doc, meta, distance in zip(
                result["documents"][0], result["metadatas"][0], result["distances"][0]
            )
        ]