# RFC-001: Smart Resume-to-Job Matching Assistant

**Status:** Proposed · **Scale:** 50,000 candidates, 5,000 active jobs · **Runtime:** CPU only, no paid APIs

**Problem.** A bare "64% Match" is not trusted. Every score must show what matched, what is missing and how it was calculated.

## 1. Two-stage architecture

```mermaid
flowchart LR
  A[Candidate request] --> B[Normalize skills]
  B --> C["Stage 1: recall top 100 jobs (<25 ms)"]
  C --> D["Stage 2: score and explain (<125 ms)"]
  D --> E[Ranked JSON]
```

**Offline (on every job or profile change):** normalize skills, update the inverted index (`skill → job_ids`) and store text vectors (`all-MiniLM-L6-v2`, run locally).

**Stage 1, fast recall.** Look up the candidate's skills in the inverted index and take up to 100 jobs by weighted overlap (required = 2, preferred = 1). Add up to 100 nearest jobs by cosine similarity, merge, and keep the best 100 by reciprocal rank fusion. With 5,000 jobs, exact NumPy search is enough; no vector database is needed.

**Stage 2, explainable re-ranker.** For those 100 jobs only:

| Part | Points | Calculation |
|---|---|---|
| Required skills | 70 | 70 × matched ÷ total required |
| Preferred skills | 20 | 20 × matched ÷ total preferred |
| Text similarity | 10 | 10 × cosine similarity, limited to 0–1 |

The score is their sum, rounded to 0–100. If a job lists no skills of one kind, that part is dropped and the rest is rescaled to 100. The weights are a starting point, tuned only on validation data.

Latency figures are p95 targets, to be measured in Week 3.

## 2. Canonical skill taxonomy

Lowercase, trim, collapse repeated spaces, then look up the whole skill name in an alias table.

| Input aliases | Canonical |
|---|---|
| Vue3, Vue.js | `vue` |
| sklearn, Scikit Learn | `scikit-learn` |
| Postgres, postgre sql | `postgresql` |
| NodeJS, node js, Node.js | `node.js` |
| JS, Java Script | `javascript` |
| TS | `typescript` |
| ReactJS, React.js | `react` |
| K8s | `kubernetes` |
| PowerBI | `power-bi` |
| CICD, ci-cd, CI/CD | `ci-cd` |
| REST API, RESTful APIs | `rest-api` |

- Whole names only, so `java` never becomes `javascript`.
- Unknown skills are kept in cleaned form and logged for review.
- **Mandatory** skills come from the job's `required_skills`; **nice-to-have** from `preferred_skills`. A skill in both counts as required.
- A missing required skill lowers the score and is always listed. It does not hide the job.

## 3. Explainable API contract

`POST /v1/match` with `{"candidate_id": "C0001", "top_k": 1}` returns:

```json
{
  "candidate_id": "C0001",
  "model_version": "hybrid-v1.0",
  "degraded": false,
  "matches": [
    {
      "job_id": "J001",
      "title": "Backend Developer",
      "score": 64,
      "matched_required": ["python", "postgresql"],
      "missing_required": ["docker"],
      "matched_preferred": ["git"],
      "missing_preferred": ["redis"],
      "score_breakdown": {
        "required_skills": 46.7,
        "preferred_skills": 10.0,
        "text_similarity": 7.0
      },
      "upskilling_tip": "Learn Docker: it is the only required skill you are missing. Try containerizing one of your projects."
    }
  ]
}
```

Values are illustrative. Tips come from fixed templates, so no skill or claim is invented. An unknown `candidate_id` returns 404. A profile with no skills returns an empty `matches` list and a `message` asking the person to add skills.

## 4. Anti-leakage, fairness and fallback

**Chronological split** by `applied_at` (2026): January–April train, May validation, June test. A random split would let the system learn from later applications and then be tested on earlier ones, which makes results look better than real use. Any history-based feature uses only events before `applied_at`. The test set is used once, for the final report (NDCG@10 and recall@100).

**Excluded from scoring:** name, city, gender, age, date of birth, graduation year, years of experience (an age proxy) and university name. These are also removed from text before it is embedded. City is used only offline, to compare average scores and top-10 rates between groups. Removing fields does not guarantee fairness, so these checks are still needed.

**Fallback:**

1. If the embedding model fails to load, use local TF-IDF similarity.
2. If that also fails, score on skills only and rescale: (required + preferred) × 100 ÷ 90.
3. In both cases set `degraded: true`, change `model_version` (`hybrid-v1.0-tfidf` or `skills-only-v1.0`) and log a warning.

## Limits

The data is synthetic, so test results will not show real hiring quality. The synthetic labels also depend partly on experience, which this design deliberately ignores. The score measures skill fit, not the chance of being hired.
