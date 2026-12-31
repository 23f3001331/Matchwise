"""Optional: a user saves their own AI provider key (encrypted at rest, never returned)."""

import httpx
import openai
import pytest
from sqlalchemy import select

from app.models import UserLLMSettings
from app.services.crypto import Vault
from tests.conftest import RESUME, FakeFactory, register_and_login

KEY = "gsk_" + "a1b2c3d4e5f6g7h8i9"
ASK = {"question": "What should I add to my resume?", "resume_text": RESUME}
SAVE = {"provider": "groq", "model": "openai/gpt-oss-20b", "api_key": KEY, "reasoning_effort": "low"}


@pytest.fixture
def secrets_key():
    return Vault.generate_key()


@pytest.fixture
def factory(services):
    services.llm_factory = FakeFactory()
    return services.llm_factory


def api_error(status: int) -> openai.APIStatusError:
    resp = httpx.Response(status, request=httpx.Request("POST", "https://provider.test/v1/chat/completions"))
    return openai.APIStatusError("provider said no", response=resp, body=None)


def test_save_then_read_back_never_exposes_the_key(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    saved = c.put("/me/llm", json=SAVE, headers=h)
    assert saved.status_code == 200
    body = saved.json()
    assert body["configured"] and body["provider"] == "groq" and body["key_hint"] == "…" + KEY[-4:]
    assert KEY not in saved.text and KEY not in c.get("/me/llm", headers=h).text


def test_key_is_encrypted_in_the_database(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    with c.app.state.session_factory() as db:
        row = db.scalars(select(UserLLMSettings)).one()
    assert KEY not in row.key_encrypted and Vault(secrets_key).decrypt(row.key_encrypted) == KEY


def test_without_secrets_key_saving_is_disabled_and_reported(make_client):
    c = make_client()
    h = register_and_login(c)
    assert c.get("/me/llm", headers=h).json()["byok_enabled"] is False
    assert c.put("/me/llm", json=SAVE, headers=h).status_code == 503


def test_invalid_secrets_key_stops_the_server_from_starting(make_client):
    with pytest.raises(RuntimeError, match="SECRETS_KEY"):
        make_client(secrets_key="not-a-valid-fernet-key")


def test_settings_are_private_per_user(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    a, b = register_and_login(c, "a@example.com"), register_and_login(c, "b@example.com")
    c.put("/me/llm", json=SAVE, headers=a)
    assert c.get("/me/llm", headers=b).json()["configured"] is False
    assert c.post("/me/llm/test", headers=b).status_code == 404


def test_update_without_key_keeps_the_saved_key(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    r = c.put("/me/llm", json={"provider": "groq", "model": "other/model"}, headers=h)
    assert (
        r.status_code == 200 and r.json()["model"] == "other/model" and r.json()["key_hint"] == "…" + KEY[-4:]
    )


def test_first_save_requires_a_key(make_client, secrets_key):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    assert c.put("/me/llm", json={"provider": "groq", "model": "m"}, headers=h).status_code == 422


@pytest.mark.parametrize(
    "patch",
    [
        {"provider": "evil"},
        {"api_key": "short"},
        {"api_key": "has spaces in it 12345"},
        {"model": ""},
        {"model": "bad model name"},
        {"model": "x" * 121},
        {"reasoning_effort": "extreme"},
        {"unknown_field": 1},
        {"base_url": "https://x.example"},
    ],
)
def test_save_rejects_bad_input(make_client, secrets_key, patch):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    assert c.put("/me/llm", json=SAVE | patch, headers=h).status_code == 422


def test_custom_urls_are_blocked_by_default_to_prevent_ssrf(make_client, secrets_key):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    r = c.put("/me/llm", json=SAVE | {"provider": "custom", "base_url": "http://169.254.169.254/"}, headers=h)
    assert r.status_code == 400 and c.get("/llm/providers", headers=h).json()["allow_custom"] is False


def test_custom_url_allowed_only_when_enabled_and_must_be_http(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key, allow_custom_llm_url=True)
    h = register_and_login(c)
    bad = c.put("/me/llm", json=SAVE | {"provider": "custom", "base_url": "file:///etc/passwd"}, headers=h)
    assert bad.status_code == 422
    ok = c.put(
        "/me/llm", json=SAVE | {"provider": "custom", "base_url": "http://localhost:11434/v1"}, headers=h
    )
    assert ok.status_code == 200


def test_delete_removes_the_key(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    assert c.delete("/me/llm", headers=h).status_code == 204
    assert c.get("/me/llm", headers=h).json()["configured"] is False
    assert c.delete("/me/llm", headers=h).status_code == 204  # deleting twice is harmless


def test_providers_list_needs_login_and_has_key_links(make_client):
    c = make_client()
    assert c.get("/llm/providers").status_code == 401
    ids = {p["id"]: p for p in c.get("/llm/providers", headers=register_and_login(c)).json()["providers"]}
    assert set(ids) == {"groq", "huggingface", "openrouter"} and ids["groq"]["key_url"].startswith("https://")


def test_ask_uses_the_users_own_key_and_provider(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key, ask_daily_limit_per_user=1)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    for _ in range(3):  # own key: no daily limit
        r = c.post("/ask", json=ASK, headers=h)
        assert r.status_code == 200 and r.json()["llm_source"] == "own"
    call = factory.calls[-1]
    assert call["api_key"] == KEY and call["base_url"] == "https://api.groq.com/openai/v1"
    assert call["model"] == "openai/gpt-oss-20b" and call["reasoning_effort"] == "low"


def test_other_users_still_use_the_server_key(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    a, b = register_and_login(c, "a@example.com"), register_and_login(c, "b@example.com")
    c.put("/me/llm", json=SAVE, headers=a)
    assert c.post("/ask", json=ASK, headers=b).json()["llm_source"] == "server"
    assert factory.calls == []


def test_server_fallback_can_be_switched_off(make_client, secrets_key):
    c = make_client(secrets_key=secrets_key, server_llm_fallback=False)
    r = c.post("/ask", json=ASK, headers=register_and_login(c))
    assert r.status_code == 503 and "own API key" in r.json()["detail"]


def test_unreadable_saved_key_gives_a_clear_409(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    c.app.state.vault = Vault(Vault.generate_key())  # simulate a rotated/lost SECRETS_KEY
    r = c.post("/ask", json=ASK, headers=h)
    assert r.status_code == 409 and "save it again" in r.json()["detail"]


def test_connection_test_ok_and_failure_messages(make_client, secrets_key, factory):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    assert c.post("/me/llm/test", headers=h).json() == {"ok": True, "reply": "Add AWS and Docker."}
    factory.llm.fail = api_error(401)
    r = c.post("/me/llm/test", headers=h)
    assert r.status_code == 502 and "rejected your API key" in r.json()["detail"] and KEY not in r.text


@pytest.mark.parametrize(
    "status,fragment",
    [
        (401, "rejected your API key"),
        (402, "no credits"),
        (403, "refused access"),
        (404, "model name"),
        (429, "rate limit"),
        (503, "internal error"),
    ],
)
def test_ask_turns_provider_errors_into_actionable_messages(
    make_client, secrets_key, factory, status, fragment
):
    c = make_client(secrets_key=secrets_key)
    h = register_and_login(c)
    c.put("/me/llm", json=SAVE, headers=h)
    factory.llm.fail = api_error(status)
    r = c.post("/ask", json=ASK, headers=h)
    assert r.status_code == 502 and fragment in r.json()["detail"]
    assert KEY not in r.text


def test_server_key_errors_do_not_blame_the_user(make_client, services):
    services.llm.fail = api_error(401)
    c = make_client()
    r = c.post("/ask", json=ASK, headers=register_and_login(c))
    assert r.status_code == 502 and "server's API key" in r.json()["detail"]


def test_connection_problems_are_explained(make_client, services):
    services.llm.fail = openai.APIConnectionError(request=httpx.Request("POST", "https://x.test"))
    c = make_client()
    r = c.post("/ask", json=ASK, headers=register_and_login(c))
    assert r.status_code == 502 and "Could not reach" in r.json()["detail"]
