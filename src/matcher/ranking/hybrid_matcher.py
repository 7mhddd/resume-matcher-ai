"""Explainable hybrid resume-to-job scorer (skills + TF-IDF + experience)."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from matcher.taxonomy.normalizer import extract_skills

CONFIG_PATH = Path(__file__).resolve().parents[3] / "config" / "ranking.json"


class HybridMatcher:
    def __init__(self, config_path: Path = CONFIG_PATH):
        self.config = json.loads(Path(config_path).read_text(encoding="utf-8"))
        self.vectorizer = TfidfVectorizer(sublinear_tf=True)

    def fit(self, corpus):
        """Learn word weights from job descriptions and resumes."""
        self.vectorizer.fit(corpus)
        return self

    def score(self, resume_text: str, years_exp: float, job: dict) -> dict:
        have = set(extract_skills(resume_text)["canonical_skills"])
        required, preferred = set(job["required_skills"]), set(job["preferred_skills"])

        vectors = self.vectorizer.transform([resume_text or "", job["description"]])
        similarity = float(cosine_similarity(vectors[0], vectors[1])[0, 0])
        min_years = job.get("min_years", 0)

        # None means the job gave nothing to measure, so that part is dropped.
        parts = {
            "mandatory": len(have & required) / len(required) if required else None,
            "preferred": len(have & preferred) / len(preferred) if preferred else None,
            "text": min(max(similarity, 0.0), 1.0),
            "experience": min(max(years_exp, 0) / min_years, 1.0) if min_years else 1.0,
        }
        weights = {k: w for k, w in self.config["weights"].items() if parts[k] is not None}
        total = sum(weights.values())
        breakdown = {k: 100 * w * parts[k] / total for k, w in weights.items()}
        score = sum(breakdown.values())

        guard = self.config["guardrail"]
        capped = (parts["mandatory"] is not None
                  and parts["mandatory"] < guard["min_mandatory_coverage"]
                  and score > guard["capped_score"])
        if capped:
            score = guard["capped_score"]

        return {
            "score": round(min(max(score, 0.0), 100.0), 2),
            "capped": capped,
            "model_version": self.config["model_version"],
            "matched_required": sorted(have & required),
            "missing_required": sorted(required - have),
            "matched_preferred": sorted(have & preferred),
            "missing_preferred": sorted(preferred - have),
            # Points before the cap.
            "score_breakdown": {k: round(v, 2) for k, v in breakdown.items()},
        }
