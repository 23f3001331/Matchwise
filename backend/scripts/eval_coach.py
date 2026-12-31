"""Does the coach judge evidence correctly? Old prompt against new. 3 runs, 36 Gemini calls.

    python -m scripts.eval_coach

The expected verdicts are written by hand. Check them yourself before trusting the score.
"""

import re
import time

from app.config import get_settings
from app.services.rag import SYSTEM_PROMPT, build_llm

OLD_PROMPT = SYSTEM_PROMPT.split("When judging fit")[0] + SYSTEM_PROMPT[SYSTEM_PROMPT.index("Format:") :]

# (resume, {requirement: expected verdict})
CASES = [
    ("Skills: Python, Docker, AWS. Education: B.Sc.", {"Python": "weak", "Docker": "weak", "AWS": "weak"}),
    (
        "Built a Python service that cut report time by 60%. Skills: Kubernetes.",
        {"Python": "strong", "Kubernetes": "weak", "SQL": "absent"},
    ),
    (
        "Wrote PostgreSQL queries joining 12 tables to find billing errors, saving 5 hours a week.",
        {"SQL": "strong", "Docker": "absent"},
    ),
    (
        "I have no experience with Docker or AWS yet. Built Excel reports used weekly by 3 sales teams.",
        {"Docker": "absent", "AWS": "absent", "Excel": "strong"},
    ),
    (
        "Led 4 students to ship an attendance app used by 200 people. Ran weekly planning.",
        {"Leadership": "strong", "Project management": "strong", "Java": "absent"},
    ),
    (
        "Interested in machine learning. Watched online videos about TensorFlow.",
        {"Machine learning": "weak", "TensorFlow": "weak", "Python": "absent"},
    ),
]
QUESTION = (
    "Rate each requirement: strong (used in described work with a result), weak (only mentioned) or "
    "absent. Reply with one line per requirement, exactly as 'requirement = verdict'. Requirements: "
)


def run(llm, system, resume, expected):
    human = f"<resume>\n{resume}\n</resume>\n\nQuestion: {QUESTION}{', '.join(expected)}"
    for attempt in range(4):
        try:
            answer = llm.invoke([("system", system), ("human", human)]).text
            break
        except Exception as exc:
            if attempt == 3:
                raise SystemExit(f"Model call failed: {exc}") from exc
            time.sleep(30)
    found = dict(re.findall(r"([a-z ]+?)\W*=\W*(strong|weak|absent)", answer.lower()))
    found = {k.strip(): v for k, v in found.items()}
    wrong = [
        f"{r}: got {found.get(r.lower())}, expected {v}"
        for r, v in expected.items()
        if found.get(r.lower()) != v
    ]
    return len(expected) - len(wrong), wrong


if __name__ == "__main__":
    llm = build_llm(get_settings())
    if llm is None:
        raise SystemExit("Set GEMINI_API_KEY in .env first.")
    total = sum(len(e) for _, e in CASES)
    for name, system in (("old prompt", OLD_PROMPT), ("new prompt", SYSTEM_PROMPT)):
        runs = []
        for attempt_number in range(3):  # answers vary, so one run proves little
            correct = 0
            for number, (resume, expected) in enumerate(CASES, 1):
                score, wrong = run(llm, system, resume, expected)
                correct += score
                for line in wrong:
                    print(f"  {name}, run {attempt_number + 1}, case {number}: {line}")
                time.sleep(8)
            runs.append(correct)
        print(f"{name}: {runs} out of {total}, average {sum(runs) / len(runs):.1f}")
