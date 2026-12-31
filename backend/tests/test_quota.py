"""Zero-setup default: logged-in users are answered with the server's AI key, within daily limits."""

import pytest

from tests.conftest import RESUME, register_and_login

ASK = {"question": "What should I add to my resume?", "resume_text": RESUME}


def test_user_without_any_setup_gets_an_answer_from_the_server_key(make_client):
    c = make_client()
    h = register_and_login(c)
    r = c.post("/ask", json=ASK, headers=h)
    assert r.status_code == 200 and r.json()["llm_source"] == "server"


def test_per_user_daily_limit_then_429_with_a_clear_message(make_client):
    c = make_client(ask_daily_limit_per_user=2)
    h = register_and_login(c)
    assert [c.post("/ask", json=ASK, headers=h).status_code for _ in range(2)] == [200, 200]
    r = c.post("/ask", json=ASK, headers=h)
    assert r.status_code == 429
    assert "2 free coach questions" in r.json()["detail"] and "midnight UTC" in r.json()["detail"]


def test_limit_is_per_user_not_shared(make_client):
    c = make_client(ask_daily_limit_per_user=1)
    a, b = register_and_login(c, "a@example.com"), register_and_login(c, "b@example.com")
    assert c.post("/ask", json=ASK, headers=a).status_code == 200
    assert c.post("/ask", json=ASK, headers=a).status_code == 429
    assert c.post("/ask", json=ASK, headers=b).status_code == 200


def test_global_daily_cap_protects_the_shared_key(make_client):
    c = make_client(ask_daily_limit_per_user=5, ask_daily_limit_total=2)
    a, b = register_and_login(c, "a@example.com"), register_and_login(c, "b@example.com")
    assert c.post("/ask", json=ASK, headers=a).status_code == 200
    assert c.post("/ask", json=ASK, headers=b).status_code == 200
    r = c.post("/ask", json=ASK, headers=a)
    assert r.status_code == 429 and "everyone" in r.json()["detail"]


def test_limit_zero_means_unlimited(make_client):
    c = make_client(ask_daily_limit_per_user=0, ask_daily_limit_total=0)
    h = register_and_login(c)
    assert all(c.post("/ask", json=ASK, headers=h).status_code == 200 for _ in range(4))


def test_failed_answers_do_not_use_up_the_quota(make_client, services):
    c = make_client(ask_daily_limit_per_user=1)
    h = register_and_login(c)
    services.llm.fail = True
    assert c.post("/ask", json=ASK, headers=h).status_code == 502
    services.llm.fail = False
    assert c.post("/ask", json=ASK, headers=h).status_code == 200


def test_service_api_key_callers_are_not_metered(make_client):
    c = make_client(ask_daily_limit_per_user=1, ask_daily_limit_total=1)
    for _ in range(3):
        r = c.post("/ask", json=ASK, headers={"X-API-Key": "test-key"})
        assert r.status_code == 200 and r.json()["llm_source"] == "server"


def test_usage_endpoint_reports_remaining_quota(make_client):
    c = make_client(ask_daily_limit_per_user=3)
    h = register_and_login(c)
    c.post("/ask", json=ASK, headers=h)
    u = c.get("/me/usage", headers=h).json()
    assert u["asks_used_today"] == 1 and u["asks_limit_today"] == 3 and u["uses_own_key"] is False
    assert u["resets_at"].endswith("Z") or "+00:00" in u["resets_at"]


def test_usage_requires_login(make_client):
    assert make_client().get("/me/usage").status_code == 401


def test_no_server_key_and_no_own_key_tells_user_what_to_do(make_client, services):
    services.llm = None
    c = make_client()
    r = c.post("/ask", json=ASK, headers=register_and_login(c))
    assert r.status_code == 503 and "Settings" in r.json()["detail"]


@pytest.mark.parametrize("limit", [-1])
def test_negative_limits_are_treated_as_unlimited(make_client, limit):
    c = make_client(ask_daily_limit_per_user=limit)
    h = register_and_login(c)
    assert c.post("/ask", json=ASK, headers=h).status_code == 200
