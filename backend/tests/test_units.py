import numpy as np
import pytest

from app.db import make_engine
from app.services.embedding import GeminiEmbedder
from app.services.skills import SkillExtractor
from app.services.store import JobStore
from tests.conftest import FakeEmbedder


def test_skill_matching_is_whole_word():
    ex = SkillExtractor(["java", "javascript", "r", "project management"])
    assert ex.extract("Strong JavaScript developer") == ["javascript"]  # not "java"
    assert ex.extract("Java and JavaScript") == ["java", "javascript"]


def test_skill_matching_handles_case_newlines_and_phrases():
    ex = SkillExtractor(["project management", "sql"])
    assert ex.extract("Project\n  Management, SQL.") == ["project management", "sql"]


def test_empty_vocab_is_safe():
    assert SkillExtractor([]).extract("anything") == []


def test_store_returns_closest_first_and_handles_empty(tmp_path):
    emb = FakeEmbedder()
    assert JobStore.load(tmp_path, emb).similarity_search_with_score("x", 3) == []
    jobs = [{"title": t, "category": "X", "text": t} for t in ("nursing patient care", "python sql")]
    store = JobStore(jobs, emb.encode([j["text"] for j in jobs]), emb)
    hits = store.similarity_search_with_score("python sql", k=5)
    assert [d.id for d, _ in hits] == ["1", "0"] and hits[0][1] < hits[1][1]


def test_store_rejects_misaligned_vectors():
    with pytest.raises(ValueError, match="rebuild"):
        JobStore([], np.zeros((1, 2)), FakeEmbedder())


def test_neon_url_uses_the_psycopg_driver():
    assert make_engine("postgresql://u:p@host/db").url.drivername == "postgresql+psycopg"


def test_matching_without_a_key_is_a_clear_503(client, services):
    services.embedder = GeminiEmbedder(None, "m", 8)
    body = {"resume_text": "python " * 20, "jd_text": "sql " * 20}
    r = client.post("/match", json=body)
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]
