"""Create a small, committable demo sample from your full (git-ignored) job data.

    python -m scripts.make_sample            # 15 postings per category (~360 rows)

Writes ml/sample/jobs_tokenized.csv + ml/sample/jobs_embeddings.npy with rows and vectors kept aligned.
Check the job-posting dataset's licence before committing even a sample.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ml-dir", type=Path, default=Path("../ml"))
    ap.add_argument("--per-category", type=int, default=15)
    a = ap.parse_args()

    jobs = pd.read_csv(
        a.ml_dir / "data" / "jobs_tokenized.csv", usecols=["title", "description", "matched_category"]
    )
    vecs = np.load(a.ml_dir / "data" / "jobs_embeddings.npy")
    assert len(jobs) == len(vecs), "CSV and embeddings are not aligned"

    idx = (
        jobs.groupby("matched_category", group_keys=False)
        .apply(lambda g: g.sample(min(len(g), a.per_category), random_state=42), include_groups=False)
        .index.sort_values()
    )
    out = a.ml_dir / "sample"
    out.mkdir(exist_ok=True)
    jobs.loc[idx].to_csv(out / "jobs_tokenized.csv", index=False)
    np.save(out / "jobs_embeddings.npy", vecs[idx.to_numpy()])
    print(f"Wrote {len(idx)} postings to {out}")
