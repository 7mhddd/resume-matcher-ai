"""Compare a keyword baseline with the hybrid matcher on the golden set."""
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from matcher.ranking.hybrid_matcher import HybridMatcher

GOLDEN = Path(__file__).resolve().parents[1] / "data" / "golden"


def load(split):
    path = GOLDEN / f"golden_{split}_v1.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def keyword_score(row):
    """Share of the job's skill words that appear literally in the resume."""
    skills = row["required_skills"] + row["preferred_skills"]
    text = row["resume_text"].lower()
    hits = sum(bool(re.search(rf"(?<!\w){re.escape(s)}(?!\w)", text)) for s in skills)
    return hits / len(skills)


def dcg(labels):
    return sum((2 ** label - 1) / math.log2(i + 2) for i, label in enumerate(labels))


def evaluate(rows, scorer):
    jobs = defaultdict(list)
    for row in rows:
        jobs[row["job_id"]].append(row)
    precision, ndcg, hard = [], [], []
    for group in jobs.values():
        ranked = sorted(group, key=lambda r: (-scorer(r), r["candidate_id"]))
        labels = [r["label"] for r in ranked]
        precision.append(sum(label >= 2 for label in labels[:5]) / 5)
        ndcg.append(dcg(labels[:10]) / dcg(sorted(labels, reverse=True)[:10]))
        hard.append(sum(r["hard_negative"] for r in ranked[:5]) / 5)
    return tuple(sum(v) / len(v) for v in (precision, ndcg, hard))


def main():
    dev = load("dev")
    matcher = HybridMatcher().fit(
        [r["resume_text"] for r in dev] + [r["description"] for r in dev])
    scorers = {
        "Keyword baseline": keyword_score,
        "Hybrid matcher": lambda r: matcher.score(r["resume_text"], r["years_exp"], r)["score"],
    }
    print("| Split | Model | Precision@5 | NDCG@10 | Hard negatives in top 5 |")
    print("|---|---|---|---|---|")
    for split in ("dev", "test"):
        rows = load(split)
        for name, scorer in scorers.items():
            p, n, h = evaluate(rows, scorer)
            print(f"| {split} | {name} | {p:.3f} | {n:.3f} | {h:.0%} |")


if __name__ == "__main__":
    main()
