from fastapi import FastAPI, HTTPException

from app.llm import AnswerGenerator
from app.models import ChatRequest, ChatResponse, Citation
from app.retrieval import SearchClientError, SharePointSearchRetriever
from app.settings import get_settings

app = FastAPI(title="SharePoint RAG API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    settings = get_settings()
    top_k = request.top_k or settings.rag_top_k

    retriever = SharePointSearchRetriever(settings)
    generator = AnswerGenerator(settings)

    try:
        documents = retriever.search(request.question, top_k=top_k)
    except SearchClientError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    answer = generator.answer(request.question, documents)
    citations = [
        Citation(
            id=doc.id,
            title=doc.title,
            url=doc.url,
            path=doc.path,
            score=doc.score,
        )
        for doc in documents
    ]

    return ChatResponse(answer=answer, citations=citations)
