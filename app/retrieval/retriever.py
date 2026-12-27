class Retriever:
    def __init__(self, store, embedder, confluence, top_k: int, min_score: float,
                 check_permissions: bool):
        self.store = store
        self.embedder = embedder
        self.confluence = confluence
        self.top_k = top_k
        self.min_score = min_score
        self.check_permissions = check_permissions

    def retrieve(self, question: str, email: str = "", token: str = "",
                 space: str | None = None) -> list[dict]:
        vector = self.embedder.encode([question])[0]
        # Fetch extra candidates because some may be filtered out.
        candidates = self.store.search(vector, self.top_k * 4, space)

        allowed: dict[str, bool] = {}  # cached for this request only
        results = []
        for chunk in candidates:
            if chunk["score"] < self.min_score:
                continue
            page_id = chunk["page_id"]
            if self.check_permissions:
                if page_id not in allowed:
                    allowed[page_id] = self.confluence.can_read(page_id, email, token)
                if not allowed[page_id]:
                    continue
            results.append(chunk)
            if len(results) == self.top_k:
                break
        return results