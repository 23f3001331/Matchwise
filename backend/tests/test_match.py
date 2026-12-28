import pytest

from tests.conftest import JD, RESUME


def test_match_happy_path(client):
    r = client.post("/match", json={"resume_text": RESUME, "jd_text": JD})
    assert r.status_code == 200
    body = r.json()
    assert 0 <= body["embedding_score"] <= 1 and 0 <= body["tfidf_score"] <= 1
    assert body["matched_skills"] == ["python", "sql"]
    assert body["missing_skills"] == ["aws", "communication", "docker", "project management"]
    assert body["predicted_category"] == "INFORMATION-TECHNOLOGY"


def test_identical_texts_score_near_one(client):
    r = client.post("/match", json={"resume_text": RESUME, "jd_text": RESUME}).json()
    assert r["embedding_score"] > 0.99 and r["tfidf_score"] > 0.99


@pytest.mark.parametrize(
    "payload",
    [
        {},  # nothing
        {"resume_text": RESUME},  # missing jd_text
        {"jd_text": JD},  # missing resume_text
        {"resume_text": "too short", "jd_text": JD},  # below min length
        {"resume_text": " " * 80, "jd_text": JD},  # whitespace only
        {"resume_text": "x" * 20_001, "jd_text": JD},  # above max length
        {"resume_text": 123, "jd_text": JD},  # wrong type
        {"resume_text": None, "jd_text": JD},  # null
        {"resume_text": RESUME, "jd_text": JD, "extra": 1},  # unknown field
    ],
)
def test_match_rejects_bad_input(client, payload):
    r = client.post("/match", json=payload)
    assert r.status_code == 422
    assert "detail" in r.json()


def test_match_rejects_non_json(client):
    r = client.post("/match", content="not json", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


def test_skill_gap(client):
    r = client.post("/skill-gap", json={"resume_text": RESUME, "jd_text": JD})
    assert r.status_code == 200
    body = r.json()
    assert body["jd_skills"] == ["aws", "communication", "docker", "project management", "python", "sql"]
    assert body["coverage"] == pytest.approx(2 / 6, abs=1e-3)
    assert "tableau" in body["resume_skills"] and "tableau" not in body["missing_skills"]


def test_skill_gap_when_jd_lists_no_known_skills(client):
    jd = "Join our friendly team and help us grow the company in an exciting and fast moving environment."
    body = client.post("/skill-gap", json={"resume_text": RESUME, "jd_text": jd}).json()
    assert body["jd_skills"] == [] and body["coverage"] is None


def test_skill_gap_rejects_bad_input(client):
    assert client.post("/skill-gap", json={"resume_text": RESUME}).status_code == 422
