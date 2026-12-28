import json
import re
from pathlib import Path


class SkillExtractor:
    """Whole-word / whole-phrase matching against skills_vocab.json (notebook 04).

    The notebooks counted skills with str.count(), which matches substrings
    ("java" inside "javascript"). The lookarounds here fix that.
    """

    def __init__(self, vocab: list[str]):
        terms = sorted({t.strip().lower() for t in vocab if t and t.strip()}, key=len, reverse=True)
        alt = "|".join(re.escape(t) for t in terms)
        self._rx = re.compile(rf"(?<![a-z0-9])(?:{alt})(?![a-z0-9])") if terms else None

    @classmethod
    def from_file(cls, path: Path) -> "SkillExtractor":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def extract(self, text: str) -> list[str]:
        if self._rx is None:
            return []
        normalised = re.sub(r"\s+", " ", text.lower())
        return sorted(set(self._rx.findall(normalised)))

    def gap(self, resume_text: str, jd_text: str) -> dict:
        resume, jd = set(self.extract(resume_text)), set(self.extract(jd_text))
        matched, missing = sorted(jd & resume), sorted(jd - resume)
        return {
            "resume_skills": sorted(resume),
            "jd_skills": sorted(jd),
            "matched_skills": matched,
            "missing_skills": missing,
            "coverage": round(len(matched) / len(jd), 4) if jd else None,
        }
