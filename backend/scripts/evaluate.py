"""Run every measurement and save the output to EVAL_RESULTS.md.

python -m scripts.evaluate
"""

import subprocess
import sys
from datetime import date
from pathlib import Path

report = [f"# Evaluation results ({date.today()})"]
for title, module in (
    ("Retrieval", "scripts.eval_retrieval"),
    ("Coach", "scripts.eval_coach"),
    ("Chunking", "scripts.eval_chunking"),
):
    run = subprocess.run([sys.executable, "-m", module], capture_output=True, text=True)  # noqa: S603
    output = run.stdout if run.returncode == 0 else run.stdout + run.stderr[-1000:]
    print(output)
    report.append(f"## {title}\n```\n{output.strip()}\n```")
Path("../EVAL_RESULTS.md").write_text("\n\n".join(report) + "\n", encoding="utf-8")
print("Saved to EVAL_RESULTS.md")
