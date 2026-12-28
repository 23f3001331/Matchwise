import logging

from fastapi import APIRouter, HTTPException

from app.deps import Svc
from app.schemas import AskRequest, AskResponse, Source
from app.services.rag import build_rag_chain

log = logging.getLogger("matchwise.ask")
router = APIRouter(tags=["rag"])


@router.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, svc: Svc):
    if svc.llm is None:
        raise HTTPException(503, "LLM is not configured (set HF_TOKEN)")
    chain = build_rag_chain(svc.vectorstore, svc.llm)
    try:
        out = chain.invoke(body.model_dump(exclude={"top_k"}) | {"top_k": body.top_k})
    except Exception as exc:  # network, quota, bad token, provider outage...
        log.exception("RAG chain failed")
        raise HTTPException(502, "LLM provider error") from exc

    return AskResponse(
        answer=out["answer"],
        sources=[
            Source(
                id=doc.id or "",
                title=doc.metadata.get("title", ""),
                category=doc.metadata.get("category", ""),
                similarity=round(max(0.0, 1.0 - dist), 4),  # cosine distance -> similarity
            )
            for doc, dist in out["hits"]
        ],
    )
