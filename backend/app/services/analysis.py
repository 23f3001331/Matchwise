from app.schemas import MatchResponse
from app.services import scoring
from app.services.container import Services


def analyze(svc: Services, resume_text: str, jd_text: str) -> MatchResponse:
    """The single place that turns (resume, JD) into scores + skill gap. Used by /match and /analyses."""
    gap = svc.skills.gap(resume_text, jd_text)
    return MatchResponse(
        embedding_score=scoring.embedding_score(svc.embedder, resume_text, jd_text),
        tfidf_score=scoring.tfidf_score(svc.tfidf, resume_text, jd_text),
        matched_skills=gap["matched_skills"],
        missing_skills=gap["missing_skills"],
        predicted_category=svc.classifier.predict(resume_text) if svc.classifier else None,
    )
