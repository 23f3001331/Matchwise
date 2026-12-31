import logging

from fastapi import APIRouter, HTTPException, Request

from app.deps import DB, OptionalUser, Svc, VaultDep
from app.models import UserLLMSettings
from app.schemas import AskRequest, AskResponse, Source
from app.services import quota
from app.services.crypto import VaultError
from app.services.llm_errors import explain
from app.services.llm_providers import PROVIDERS
from app.services.privacy import redact
from app.services.rag import build_rag_chain

log = logging.getLogger("matchwise.ask")
router = APIRouter(tags=["rag"])


def _pick_llm(request: Request, user, db, svc, vault):
    """Whose AI key answers: the logged-in user's own key first, else the server's (if allowed)."""
    settings = request.app.state.settings
    if user is not None:
        row = db.get(UserLLMSettings, user.id)
        if row is not None and vault is not None:
            try:
                key = vault.decrypt(row.key_encrypted)
            except VaultError as exc:
                raise HTTPException(
                    409, "Your saved AI key can no longer be read. Please save it again in Settings."
                ) from exc
            provider = PROVIDERS.get(row.provider)
            model = svc.llm_factory(
                base_url=provider.base_url if provider else row.base_url,
                api_key=key,
                model=row.model,
                max_tokens=settings.llm_max_tokens,
                reasoning_effort=row.reasoning_effort,
            )
            return model, "own"
    if svc.llm is not None and settings.server_llm_fallback:
        return svc.llm, "server"
    if user is not None:
        raise HTTPException(
            503, "No AI model is available. Add your own API key in Settings to use the coach."
        )
    raise HTTPException(503, "LLM is not configured (set GEMINI_API_KEY or OPENROUTER_API_KEY)")


def _quota_message(scope: str, settings, vault) -> str:
    own = " Or add your own API key in Settings for unlimited use." if vault is not None else ""
    if scope == "user":
        n = settings.ask_daily_limit_per_user
        return f"You have used your {n} free coach questions for today. They reset at midnight UTC.{own}"
    return f"Today's free AI capacity for everyone is used up. Please try again tomorrow.{own}"


@router.post("/ask", response_model=AskResponse)
def ask(body: AskRequest, request: Request, svc: Svc, db: DB, user: OptionalUser, vault: VaultDep):
    llm, source = _pick_llm(request, user, db, svc, vault)
    settings = request.app.state.settings
    metered = source == "server" and user is not None  # only logged-in users on the server's key are limited
    if metered:
        try:
            quota.check(db, user.id, settings.ask_daily_limit_per_user, settings.ask_daily_limit_total)
        except quota.QuotaExceeded as exc:
            raise HTTPException(429, _quota_message(exc.scope, settings, vault)) from exc
    chain = build_rag_chain(svc.vectorstore, llm)
    try:
        fields = body.model_dump(exclude={"top_k"})
        clean = {k: redact(v) if isinstance(v, str) else v for k, v in fields.items()}
        out = chain.invoke(clean | {"top_k": body.top_k})
    except Exception as exc:  # network, quota, bad key, provider outage...
        log.warning("RAG chain failed (%s): %s", source, type(exc).__name__)
        raise HTTPException(502, explain(exc, own_key=source == "own")) from exc

    if metered:
        quota.record(db, user.id)  # counted only after a successful answer
    return AskResponse(
        answer=out["answer"],
        llm_source=source,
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
