"""Seeded synthetic data: candidates, jobs and application outcomes.

Run:  python -m matcher.data_gen
All randomness comes from one random.Random(seed) and all dates from fixed
constants (never "now"), so the same seed always writes the same bytes.
"""
import argparse
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

N_CANDIDATES, N_JOBS, N_APPLICATIONS = 300, 60, 1200
START = datetime(2026, 1, 1)
END = datetime(2026, 6, 30, 23, 59, 59)

CITIES = ["Karachi", "Lahore", "Islamabad", "Rawalpindi", "Faisalabad",
          "Peshawar", "Multan", "Quetta"]

ROLES = {
    "Backend Developer": ["Python", "FastAPI", "PostgreSQL", "Docker", "Git", "Node.js", "Redis"],
    "Frontend Developer": ["JavaScript", "React", "TypeScript", "HTML", "CSS", "Git"],
    "Data Analyst": ["SQL", "Excel", "Python", "Power BI", "Statistics", "Pandas"],
    "ML Engineer": ["Python", "scikit-learn", "PyTorch", "Pandas", "SQL", "Docker"],
    "DevOps Engineer": ["Linux", "Docker", "Kubernetes", "AWS", "CI/CD", "Git"],
    "Mobile Developer": ["Flutter", "Kotlin", "Java", "Firebase", "Git", "REST APIs"],
}

ALIASES = {
    "Node.js": ["NodeJS", "node js"],
    "JavaScript": ["JS", "Java Script"],
    "TypeScript": ["TS"],
    "PostgreSQL": ["Postgres", "postgre sql"],
    "scikit-learn": ["sklearn", "Scikit Learn"],
    "React": ["ReactJS", "React.js"],
    "Kubernetes": ["K8s"],
    "Power BI": ["PowerBI"],
    "CI/CD": ["CICD", "ci-cd"],
    "REST APIs": ["REST API", "RESTful APIs"],
}


def messy(skill: str, rng: random.Random) -> str:
    """Return a skill as a real person might type it."""
    if skill in ALIASES and rng.random() < 0.35:
        skill = rng.choice(ALIASES[skill])
    roll = rng.random()
    if roll < 0.12:
        return skill.lower()
    if roll < 0.18:
        return skill.upper()
    if roll < 0.24:
        return skill.lower() + " "
    if roll < 0.28:
        return " " + skill
    return skill


def timestamp(rng: random.Random, start: datetime, end: datetime) -> datetime:
    return start + timedelta(seconds=rng.randint(0, int((end - start).total_seconds())))


def make_candidates(rng: random.Random):
    """Return (records, clean skills by id). The clean skills are never saved."""
    records, truth = [], {}
    for i in range(1, N_CANDIDATES + 1):
        cid = f"C{i:04d}"
        role = rng.choice(list(ROLES))
        fresh = rng.random() < 0.25
        years = 0 if fresh else rng.randint(1, 12)
        sparse = fresh and rng.random() < 0.5
        count = rng.randint(0, 2) if sparse else rng.randint(3, len(ROLES[role]))
        skills = rng.sample(ROLES[role], count)
        raw = [messy(s, rng) for s in skills]

        if sparse:
            text = "Fresh graduate looking for a first opportunity."
        elif fresh:
            text = f"Fresh graduate interested in {role} roles. Skills: {', '.join(raw)}."
        else:
            text = f"{role} with {years} years of experience. Skills: {', '.join(raw)}."

        truth[cid] = set(skills)
        records.append({"candidate_id": cid, "city": rng.choice(CITIES),
                        "years_exp": years, "raw_skills": raw, "resume_text": text})
    return records, truth


def make_jobs(rng: random.Random):
    records = []
    for i in range(1, N_JOBS + 1):
        role = list(ROLES)[(i - 1) % len(ROLES)]
        skills = rng.sample(ROLES[role], 5)
        # The first five months, so every job has time to receive applications.
        created = timestamp(rng, START, datetime(2026, 5, 31, 23, 59, 59))
        records.append({"job_id": f"J{i:03d}", "title": role,
                        "required_skills": skills[:3], "preferred_skills": skills[3:],
                        "created_at": created.isoformat()})
    return records


def make_applications(rng: random.Random, candidates, truth, jobs):
    """Unique (candidate, job) pairs; better skill overlap means better odds."""
    records, seen = [], set()
    while len(records) < N_APPLICATIONS:
        cand, job = rng.choice(candidates), rng.choice(jobs)
        key = (cand["candidate_id"], job["job_id"])
        if key in seen:
            continue
        seen.add(key)

        skills = truth[cand["candidate_id"]]
        required = len(skills & set(job["required_skills"])) / len(job["required_skills"])
        preferred = len(skills & set(job["preferred_skills"])) / len(job["preferred_skills"])
        chance = 0.05 + 0.60 * required + 0.15 * preferred + 0.01 * min(cand["years_exp"], 8)

        applied = timestamp(rng, datetime.fromisoformat(job["created_at"]), END)
        records.append({"candidate_id": key[0], "job_id": key[1],
                        "applied_at": applied.isoformat(),
                        "shortlisted": int(rng.random() < chance)})
    records.sort(key=lambda r: (r["applied_at"], r["candidate_id"], r["job_id"]))
    return records


def write_jsonl(path: Path, records) -> None:
    # newline="\n" keeps Windows from writing different bytes than Linux/macOS.
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def generate(out_dir: Path, seed: int = 42) -> dict:
    rng = random.Random(seed)
    candidates, truth = make_candidates(rng)
    jobs = make_jobs(rng)
    applications = make_applications(rng, candidates, truth, jobs)

    out_dir.mkdir(parents=True, exist_ok=True)
    data = {"candidates": candidates, "jobs": jobs, "applications": applications}
    for name, records in data.items():
        write_jsonl(out_dir / f"{name}.jsonl", records)
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=Path("data/synthetic"))
    args = parser.parse_args()

    data = generate(args.out, args.seed)
    for name, records in data.items():
        print(f"{name}: {len(records)}")
    rate = sum(a["shortlisted"] for a in data["applications"]) / N_APPLICATIONS
    print(f"shortlist rate: {rate:.1%}")


if __name__ == "__main__":
    main()
