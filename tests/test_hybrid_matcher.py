import hashlib
from pathlib import Path

import pytest

from matcher.ranking.hybrid_matcher import HybridMatcher

JOB = {"required_skills": ["python", "fastapi", "sql"], "preferred_skills": ["docker"],
       "min_years": 2, "description": "Python developer: FastAPI, SQL, Docker"}


@pytest.fixture(scope="module")
def matcher():
    return HybridMatcher().fit([JOB["description"], "Java developer", "data analyst"])


def test_cap_when_mandatory_coverage_is_low(matcher):
    result = matcher.score("Python, Docker. Python developer", 10, {**JOB, "preferred_skills": ["docker", "python"]})
    assert result["missing_required"] == ["fastapi", "sql"]
    assert result["score"] <= 55.0


def test_cap_really_lowers_a_high_score(matcher):
    job = {**JOB, "required_skills": ["python", "sql", "java"], "preferred_skills": ["docker"]}
    strict = HybridMatcher().fit([job["description"]])
    strict.config["guardrail"]["capped_score"] = 20.0
    result = strict.score("Python, Docker", 10, job)
    assert result["capped"] and result["score"] == 20.0


def test_full_match_is_not_capped(matcher):
    result = matcher.score(JOB["description"], 5, JOB)
    assert not result["capped"] and result["missing_required"] == []
    assert result["score"] == pytest.approx(100.0)


@pytest.mark.parametrize("text, years", [("", 0), ("Python", -1), ("Java " * 500, 40), (JOB["description"], 5)])
def test_bounds(matcher, text, years):
    result = matcher.score(text, years, JOB)
    assert 0.0 <= result["score"] <= 100.0
    assert all(0.0 <= v <= 100.0 for v in result["score_breakdown"].values())


def test_deterministic(matcher):
    assert matcher.score("Python, SQL", 1, JOB) == matcher.score("Python, SQL", 1, JOB)


def test_golden_files_are_unchanged():
    folder = Path(__file__).resolve().parents[1] / "data" / "golden"
    for line in (folder / "golden_v1.sha256").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest
