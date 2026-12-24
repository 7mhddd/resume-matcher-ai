# resume-matcher-ai

Reproducible synthetic data for a resume-job matcher. CPU only, no API keys.

## Setup (Python 3.12)

1. Create and activate a virtual environment
   - Windows (PowerShell): `py -3.12 -m venv .venv; .venv\Scripts\Activate.ps1`
   - macOS / Linux: `python3.12 -m venv .venv && source .venv/bin/activate`
2. Install: `pip install -r requirements.txt`
3. Generate and test: `python -m matcher.data_gen` then `pytest`

## Output (`data/synthetic/`, not committed)

| File | Rows | Fields |
|---|---|---|
| candidates.jsonl | 300 | candidate_id, city, years_exp, raw_skills, resume_text |
| jobs.jsonl | 60 | job_id, title, required_skills, preferred_skills, created_at |
| applications.jsonl | 1200 | candidate_id, job_id, applied_at, shortlisted |

## Design notes

- One `random.Random(42)` instance and fixed dates (January to June 2026).
- Candidate skills are deliberately messy (casing, spaces, aliases); job skills are clean.
- About a quarter of candidates are fresh grads, some with very sparse profiles.
- `shortlisted` depends on skill overlap, experience and chance, so ranking has a signal to learn.
- All data is synthetic: no names or personal details.
