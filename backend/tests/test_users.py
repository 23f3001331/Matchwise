import pytest

from tests.conftest import JD, RESUME, register_and_login


def test_register_login_me(anon):
    h = register_and_login(anon, "Ruchi@Example.com")
    me = anon.get("/auth/me", headers=h).json()
    assert me["email"] == "ruchi@example.com" and "password" not in str(me)


def test_duplicate_email_is_409_case_insensitive(anon):
    register_and_login(anon, "a@example.com")
    r = anon.post("/auth/register", json={"email": "A@EXAMPLE.com", "password": "password123"})
    assert r.status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"email": "nope", "password": "password123"},
        {"email": "a@example.com", "password": "short"},
        {"email": "a@example.com"},
        {"email": "a@example.com", "password": "password123", "role": "admin"},
    ],
)
def test_register_rejects_bad_input(anon, body):
    assert anon.post("/auth/register", json=body).status_code == 422


def test_login_failures_are_401_and_indistinguishable(anon):
    register_and_login(anon)
    wrong_pw = anon.post("/auth/login", json={"email": "a@example.com", "password": "wrongwrong"})
    unknown = anon.post("/auth/login", json={"email": "ghost@example.com", "password": "password123"})
    assert wrong_pw.status_code == unknown.status_code == 401
    assert wrong_pw.json() == unknown.json()


def test_me_requires_token(anon):
    assert anon.get("/auth/me").status_code == 401


def test_resume_create_list_delete(anon):
    h = register_and_login(anon)
    r = anon.post("/resumes", json={"text": RESUME, "label": "data-v1"}, headers=h)
    assert r.status_code == 201 and r.json()["predicted_category"] == "INFORMATION-TECHNOLOGY"
    assert "text" not in r.json()  # list view never dumps full text
    assert len(anon.get("/resumes", headers=h).json()) == 1
    assert anon.delete(f"/resumes/{r.json()['id']}", headers=h).status_code == 204
    assert anon.get("/resumes", headers=h).json() == []


@pytest.mark.parametrize(
    "body", [{}, {"text": "short"}, {"text": RESUME, "label": ""}, {"text": RESUME, "x": 1}]
)
def test_resume_rejects_bad_input(anon, body):
    assert anon.post("/resumes", json=body, headers=register_and_login(anon)).status_code == 422


def test_analysis_flow_and_history_order(anon):
    h = register_and_login(anon)
    rid = anon.post("/resumes", json={"text": RESUME}, headers=h).json()["id"]
    first = anon.post("/analyses", json={"resume_id": rid, "jd_text": JD, "jd_title": "Analyst"}, headers=h)
    assert first.status_code == 201
    body = first.json()
    assert body["matched_skills"] == ["python", "sql"] and "aws" in body["missing_skills"]
    anon.post("/analyses", json={"resume_id": rid, "jd_text": RESUME, "jd_title": "Second"}, headers=h)
    hist = anon.get("/analyses", headers=h).json()
    assert [a["jd_title"] for a in hist] == ["Second", "Analyst"]  # newest first
    assert len(anon.get("/analyses?limit=1", headers=h).json()) == 1
    assert anon.get(f"/analyses/{body['id']}", headers=h).json()["id"] == body["id"]


@pytest.mark.parametrize("qs", ["limit=0", "limit=101", "offset=-1", "limit=abc"])
def test_history_pagination_validation(anon, qs):
    assert anon.get(f"/analyses?{qs}", headers=register_and_login(anon)).status_code == 422


def test_users_cannot_see_or_use_each_others_data(anon):
    alice = register_and_login(anon, "alice@example.com")
    bob = register_and_login(anon, "bob@example.com")
    rid = anon.post("/resumes", json={"text": RESUME}, headers=alice).json()["id"]
    aid = anon.post("/analyses", json={"resume_id": rid, "jd_text": JD}, headers=alice).json()["id"]

    assert anon.get("/resumes", headers=bob).json() == []
    assert anon.get("/analyses", headers=bob).json() == []
    assert anon.get(f"/analyses/{aid}", headers=bob).status_code == 404
    assert anon.delete(f"/resumes/{rid}", headers=bob).status_code == 404
    assert anon.post("/analyses", json={"resume_id": rid, "jd_text": JD}, headers=bob).status_code == 404


def test_analysis_for_unknown_resume_is_404_and_bad_input_422(anon):
    h = register_and_login(anon)
    assert anon.post("/analyses", json={"resume_id": 999, "jd_text": JD}, headers=h).status_code == 404
    assert anon.post("/analyses", json={"resume_id": 0, "jd_text": JD}, headers=h).status_code == 422
    assert anon.post("/analyses", json={"resume_id": 1, "jd_text": "short"}, headers=h).status_code == 422


def test_api_key_alone_cannot_read_user_data(anon):
    assert anon.get("/analyses", headers={"X-API-Key": "test-key"}).status_code == 401
