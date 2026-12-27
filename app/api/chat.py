from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter()


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    space: str | None = None


@router.post("/api/chat")
def chat(body: Question, request: Request,
         x_confluence_email: str = Header(""),
         x_confluence_token: str = Header("")):
    settings = request.app.state.settings
    if settings.check_permissions:
        missing_email = settings.confluence_type == "cloud" and not x_confluence_email
        if not x_confluence_token or missing_email:
            raise HTTPException(401, "Enter your own Confluence credentials.")
    return request.app.state.rag.ask(
        body.question, x_confluence_email, x_confluence_token, body.space
    )