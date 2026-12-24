import os
import subprocess
import sys
from datetime import datetime

import pytest

from matcher.data_gen import END, START, generate

FILES = ["candidates.jsonl", "jobs.jsonl", "applications.jsonl"]


@pytest.fixture(scope="module")
def data(tmp_path_factory):
    return generate(tmp_path_factory.mktemp("data"), seed=42)


def test_two_runs_are_byte_identical(tmp_path):
    # Separate processes with different hash seeds expose set-ordering bugs.
    for run, hash_seed in (("a", "1"), ("b", "2")):
        subprocess.run(
            [sys.executable, "-m", "matcher.data_gen", "--out", str(tmp_path / run)],
            check=True, env={**os.environ, "PYTHONHASHSEED": hash_seed},
        )
    for name in FILES:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_different_seed_changes_output(tmp_path):
    generate(tmp_path / "a", seed=42)
    generate(tmp_path / "b", seed=7)
    for name in FILES:
        assert (tmp_path / "a" / name).read_bytes() != (tmp_path / "b" / name).read_bytes()


def test_counts(data):
    assert len(data["candidates"]) == 300
    assert len(data["jobs"]) == 60
    assert len(data["applications"]) == 1200


def test_ids_and_references(data):
    candidates = {c["candidate_id"] for c in data["candidates"]}
    jobs = {j["job_id"] for j in data["jobs"]}
    pairs = {(a["candidate_id"], a["job_id"]) for a in data["applications"]}
    assert len(candidates) == 300 and len(jobs) == 60 and len(pairs) == 1200
    assert all(c in candidates and j in jobs for c, j in pairs)
    assert {a["shortlisted"] for a in data["applications"]} == {0, 1}


def test_timestamps_span_six_months(data):
    created = {j["job_id"]: datetime.fromisoformat(j["created_at"]) for j in data["jobs"]}
    months = set()
    for a in data["applications"]:
        applied = datetime.fromisoformat(a["applied_at"])
        assert START <= created[a["job_id"]] <= applied <= END
        months.add(applied.month)
    assert months == {1, 2, 3, 4, 5, 6}


def test_messiness(data):
    skills = [s for c in data["candidates"] for s in c["raw_skills"]]
    assert any(s != s.strip() for s in skills)
    assert {"Python", "python "} <= set(skills)
    assert {"Node.js", "NodeJS"} <= set(skills)
    assert any(c["years_exp"] == 0 and len(c["raw_skills"]) <= 2 for c in data["candidates"])
