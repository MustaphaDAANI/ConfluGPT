from app.generation.prompt_template import build_messages

NO_ANSWER = "I don't know: I found no page you can access that answers this."


class RagService:
    def __init__(self, retriever, llm):
        self.retriever = retriever
        self.llm = llm

    def ask(self, question: str, email: str = "", token: str = "", space: str | None = None) -> dict:
        chunks = self.retriever.retrieve(question, email, token, space)
        if not chunks:
            return {"answer": NO_ANSWER, "sources": []}
        messages, sources = build_messages(question, chunks)
        return {"answer": self.llm.chat(messages), "sources": sources}