import jwt
import pytest

from app.config import Settings
from app.main import create_app
from tests.conftest import API_KEY, JD, JWT_SECRET, RESUME, register_and_login

PAYLOAD = {"resume_text": RESUME, "jd_text": JD}
ENDPOINTS = [("/match", PAYLOAD), ("/skill-gap", PAYLOAD), ("/ask", {"question": "What should I add?"})]


@pytest.mark.parametrize("path,body", ENDPOINTS)
def test_no_credentials_is_401(anon, path, body):
    assert anon.post(path, json=body).status_code == 401


@pytest.mark.parametrize("path,body", ENDPOINTS)
def test_wrong_api_key_is_403(anon, path, body):
    assert anon.post(path, json=body, headers={"X-API-Key": "nope"}).status_code == 403


def test_valid_api_key_and_valid_jwt_both_work(anon):
    assert anon.post("/match", json=PAYLOAD, headers={"X-API-Key": API_KEY}).status_code == 200
    assert anon.post("/match", json=PAYLOAD, headers=register_and_login(anon)).status_code == 200


def test_garbage_and_expired_and_forged_tokens_rejected(anon):
    bad = {
        "garbage": "not.a.jwt",
        "forged": jwt.encode({"sub": "1", "exp": 9999999999}, "x" * 40, algorithm="HS256"),
        "expired": jwt.encode({"sub": "1", "exp": 1}, JWT_SECRET, algorithm="HS256"),
        "alg_none": jwt.encode({"sub": "1", "exp": 9999999999}, None, algorithm="none"),
    }
    for name, token in bad.items():
        r = anon.post("/match", json=PAYLOAD, headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401, name


def test_health_is_public(anon):
    r = anon.get("/health")
    assert r.status_code == 200 and r.json()["indexed_jobs"] == 3


def test_refuses_to_start_without_api_keys_or_with_weak_jwt_secret():
    with pytest.raises(RuntimeError, match="API_KEYS"):
        create_app(Settings(_env_file=None, api_keys=" , ", jwt_secret=JWT_SECRET), services=None)
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        create_app(Settings(_env_file=None, api_keys="k", jwt_secret="short"), services=None)
