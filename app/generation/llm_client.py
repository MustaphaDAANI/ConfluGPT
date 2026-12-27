class OllamaClient:
    def __init__(self, url: str, model: str):
        import httpx

        self.http = httpx.Client(base_url=url, timeout=300)
        self.model = model

    def chat(self, messages: list[dict]) -> str:
        response = self.http.post("/api/chat", json={
            "model": self.model,
            "messages": messages,
            "stream": False,
            # Ollama's default context window can be too small for RAG.
            "options": {"temperature": 0.1, "num_ctx": 8192},
        })
        response.raise_for_status()
        return response.json()["message"]["content"]