"""Each user can save their own AI provider + API key. The key is encrypted and never sent back."""

import logging

from fastapi import APIRouter, HTTPException, Request, Response
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from app.deps import DB, CurrentUser, Svc, VaultDep
from app.models import UserLLMSettings
from app.schemas import (
    LLMSettingsIn,
    LLMSettingsOut,
    LLMTestOut,
    ProviderOut,
    ProvidersOut,
    UsageOut,
)
from app.services import quota
from app.services.crypto import VaultError
from app.services.llm_errors import explain
from app.services.llm_providers import PROVIDERS

log = logging.getLogger("matchwise.llm")
router = APIRouter(tags=["ai settings"])


def _out(row: UserLLMSettings | None, request: Request, vault) -> LLMSettingsOut:
    s = request.app.state.settings
    common = {"byok_enabled": vault is not None, "server_fallback": s.server_llm_fallback}
    if row is None:
        return LLMSettingsOut(configured=False, **common)
    return LLMSettingsOut(
        configured=True,
        provider=row.provider,
        model=row.model,
        reasoning_effort=row.reasoning_effort,
        base_url=row.base_url,
        key_hint=row.key_hint,
        updated_at=row.updated_at,
        **common,
    )


@router.get("/llm/providers", response_model=ProvidersOut)
def providers(request: Request, user: CurrentUser):
    return ProvidersOut(
        providers=[
            ProviderOut(
                id=p.id,
                label=p.label,
                default_model=p.default_model,
                default_effort=p.default_effort,
                key_url=p.key_url,
            )
            for p in PROVIDERS.values()
        ],
        allow_custom=request.app.state.settings.allow_custom_llm_url,
    )


@router.get("/me/llm", response_model=LLMSettingsOut)
def get_llm_settings(request: Request, user: CurrentUser, db: DB, vault: VaultDep):
    return _out(db.get(UserLLMSettings, user.id), request, vault)


@router.put("/me/llm", response_model=LLMSettingsOut)
def save_llm_settings(body: LLMSettingsIn, request: Request, user: CurrentUser, db: DB, vault: VaultDep):
    if vault is None:
        raise HTTPException(
            503, "Saving personal API keys is not enabled on this server (SECRETS_KEY is not set)."
        )
    if body.provider == "custom":
        if not request.app.state.settings.allow_custom_llm_url:
            raise HTTPException(
                400, "Custom endpoints are disabled on this server. Choose a listed provider."
            )
        if not body.base_url or not body.base_url.startswith(("http://", "https://")):
            raise HTTPException(422, "A custom provider needs a base_url starting with http:// or https://")
    elif body.base_url:
        raise HTTPException(422, "base_url is only allowed for the custom provider")

    row = db.get(UserLLMSettings, user.id)
    if body.api_key is None and row is None:
        raise HTTPException(422, "api_key is required the first time you save settings")
    if row is None:
        row = UserLLMSettings(user_id=user.id)
        db.add(row)
    row.provider, row.model, row.reasoning_effort = body.provider, body.model, body.reasoning_effort
    row.base_url = body.base_url if body.provider == "custom" else None
    if body.api_key is not None:
        row.key_encrypted = vault.encrypt(body.api_key)
        row.key_hint = "…" + body.api_key[-4:]
    db.commit()
    db.refresh(row)
    return _out(row, request, vault)


@router.delete("/me/llm", status_code=204)
def delete_llm_settings(user: CurrentUser, db: DB):
    row = db.get(UserLLMSettings, user.id)
    if row is not None:
        db.delete(row)
        db.commit()
    return Response(status_code=204)


@router.post("/me/llm/test", response_model=LLMTestOut)
def test_llm_settings(request: Request, user: CurrentUser, db: DB, svc: Svc, vault: VaultDep):
    """Sends one tiny message with the saved key so the user finds out immediately if it works."""
    row = db.get(UserLLMSettings, user.id)
    if row is None or vault is None:
        raise HTTPException(404, "No personal AI key saved yet.")
    try:
        key = vault.decrypt(row.key_encrypted)
    except VaultError as exc:
        raise HTTPException(409, "The saved key can no longer be read. Please save it again.") from exc
    provider = PROVIDERS.get(row.provider)
    model = svc.llm_factory(
        base_url=provider.base_url if provider else row.base_url,
        api_key=key,
        model=row.model,
        max_tokens=request.app.state.settings.llm_max_tokens,
        reasoning_effort=row.reasoning_effort,
    )
    chain = (
        ChatPromptTemplate.from_messages([("human", "Reply with the single word: ready")])
        | model
        | StrOutputParser()
    )
    try:
        reply = chain.invoke({})
    except Exception as exc:
        log.warning("AI key test failed: %s", type(exc).__name__)
        raise HTTPException(502, explain(exc, own_key=True)) from exc
    return LLMTestOut(ok=True, reply=reply.strip()[:80])


@router.get("/me/usage", response_model=UsageOut)
def usage(request: Request, user: CurrentUser, db: DB):
    s = request.app.state.settings
    return UsageOut(
        uses_own_key=db.get(UserLLMSettings, user.id) is not None,
        asks_used_today=quota.used_by(db, user.id),
        asks_limit_today=s.ask_daily_limit_per_user if s.ask_daily_limit_per_user > 0 else None,
        resets_at=quota.next_reset(),
    )
