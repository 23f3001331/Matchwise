import chromadb

from app.services.skills import SkillExtractor
from app.services.store import ChromaJobStore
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


def test_store_query_orders_by_similarity_and_handles_empty():
    emb = FakeEmbedder()
    s = ChromaJobStore(chromadb.EphemeralClient(), "unit_test_jobs")
    assert s.query(emb.encode(["x"])[0], 3) == []
    docs = ["python sql analytics", "nursing patient care"]
    s.add_jobs(
        ["a", "b"], emb.encode(docs), docs, [{"title": "A", "category": "X"}, {"title": "B", "category": "Y"}]
    )
    hits = s.query(emb.encode(["python sql"])[0], k=5)  # k > count must not crash
    assert [h.id for h in hits] == ["a", "b"] and hits[0].similarity > hits[1].similarity
