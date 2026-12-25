"""Build the synthetic golden set v1.

Labels follow the rubric in docs/golden-eval-set-spec.md by construction.
They have NOT been reviewed by two people yet.
"""
import hashlib
import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "golden"

# family, title, min_years, required (primary first), preferred, equivalent for
# the third required skill, unrelated stack, domain work
JOBS = [
    ("backend", "Junior Python Developer", 1, ["python", "fastapi", "sql"], ["docker", "git"], "flask", "Java, Spring Boot and MySQL", "web API"),
    ("frontend", "React Developer", 2, ["javascript", "css", "react"], ["typescript", "git"], "vue", "PHP and Laravel", "web interface"),
    ("data", "Data Analyst", 1, ["sql", "excel", "power bi"], ["python", "statistics"], "tableau", "Kotlin and Firebase", "reporting dashboard"),
    ("ai_ml", "ML Engineer", 2, ["python", "pandas", "pytorch"], ["docker", "nlp"], "tensorflow", "C# and .NET", "machine learning model"),
    ("backend", "Node.js Developer", 2, ["nodejs", "mongodb", "express.js"], ["redis", "docker"], None, "Python and Django", "web API"),
    ("frontend", "Angular Developer", 1, ["typescript", "html", "angular"], ["tailwind", "git"], "react", "Ruby and PHP", "web interface"),
    ("data", "BI Analyst", 2, ["sql", "statistics", "tableau"], ["excel", "python"], "power bi", "Java and Android", "reporting dashboard"),
    ("ai_ml", "NLP Engineer", 1, ["python", "nlp", "pytorch"], ["fastapi", "git"], "tensorflow", "C++ and Qt", "text classification model"),
    ("backend", "Java Developer", 2, ["java", "sql", "spring boot"], ["docker", "kafka"], None, "Python and Flask", "web API"),
    ("frontend", "Vue Developer", 1, ["javascript", "html", "vue"], ["css", "git"], "react", "C# and .NET", "web interface"),
    ("data", "Data Engineer", 2, ["sql", "python", "spark"], ["airflow", "aws"], None, "PHP and WordPress", "data pipeline"),
    ("ai_ml", "Computer Vision Engineer", 1, ["python", "opencv", "pytorch"], ["docker", "linux"], "tensorflow", "Swift and iOS", "image recognition model"),
]
FILLER = (" I enjoy teamwork, clear communication and careful planning. I review feedback,"
          " write notes for colleagues, meet deadlines and keep learning from each task."
          " I am comfortable explaining my decisions and asking questions when requirements"
          " are unclear. I prefer steady progress and tidy documentation.")
# (label, kind); each job gets these ten candidates
PLAN = [(3, "full"), (3, "full_sparse"), (2, "equivalent"), (2, "partial_sparse"),
        (1, "tool_only"), (1, "tool_plus"), (1, "tool_sparse"),
        (0, "buzzwords"), (0, "near_miss"), (0, "unrelated_sparse")]


def listing(skills):
    return ", ".join(skills)


def resume(kind, job):
    _, title, _, req, pref, alt, other, domain = job
    primary, second, third = req
    generic = {"backend": "Backend Engineer", "frontend": "Frontend Engineer",
               "data": "Data Specialist", "ai_ml": "AI Engineer"}[job[0]]
    return {
        "full": f"Built and deployed a {domain} project using {listing(req)}. Also used {pref[0]}.",
        "full_sparse": f"Fresh graduate. {domain} project with {listing(req)}.",
        "equivalent": f"Delivered a {domain} using {listing([primary, second] + ([alt] if alt else []))}.",
        "partial_sparse": f"Fresh graduate. Small {domain} with {listing([primary, second])}.",
        "tool_only": f"Coursework and small scripts using {primary}. No {domain} work yet.",
        "tool_plus": f"Used {primary} and {pref[1]} for university exercises in another field.",
        "tool_sparse": f"Fresh graduate. Basic {primary}.",
        "buzzwords": f"{generic} passionate about scalable {domain} work and best practices. Stack: {other}, {pref[0]}.",
        "near_miss": f"{generic} with {domain} experience in {listing([second, third])} and {other}.",
        "unrelated_sparse": f"Fresh graduate. Knows {other}.",
    }[kind]


def build():
    rng = random.Random(42)
    splits = {"dev": [], "test": []}
    number = 0
    for j, job in enumerate(JOBS, 1):
        family, title, min_years, req, pref, _, _, domain = job
        card = {"job_id": f"GJ{j:02d}", "title": title, "role_family": family, "min_years": min_years,
                "required_skills": req, "preferred_skills": pref,
                "description": f"{title} to build a {domain}. Required: {listing(req)}. Preferred: {listing(pref)}."}
        # job files use taxonomy names
        card["required_skills"] = [{"power bi": "power-bi", "express.js": "express", "spring boot": "spring-boot"}.get(s, s) for s in req]
        order = PLAN[:]
        rng.shuffle(order)  # so that ID order gives no hint about the label
        for label, kind in order:
            number += 1
            sparse = kind.endswith("_sparse")
            text = resume(kind, job) + ("" if sparse else FILLER)
            splits["dev" if j <= 8 else "test"].append({
                "pair_id": f"G{number:03d}", "candidate_id": f"GC{number:03d}", **card,
                "years_exp": 0 if sparse else rng.randint(1, 5), "resume_text": text,
                "label": label, "hard_negative": kind in ("buzzwords", "near_miss"),
                "rubric_version": "v1"})
    OUT.mkdir(parents=True, exist_ok=True)
    sums = []
    for split, rows in splits.items():
        path = OUT / f"golden_{split}_v1.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
        sums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}\n")
    (OUT / "golden_v1.sha256").write_text("".join(sums), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
