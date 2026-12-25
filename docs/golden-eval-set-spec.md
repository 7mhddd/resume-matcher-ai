# Golden Evaluation Set Specification (v1)

**Goal:** one frozen, human-labelled yardstick to show whether the Week 3 hybrid ranker beats a keyword-search baseline. This is a plan; the pairs are not labelled yet.

## 1. Labelling rubric (0–3)

Before labelling, each job card lists its **required skills** and one **primary tool** (the job's main language; for Data roles, SQL). Judge only what the resume says.

Apply the questions in order and stop at the first "yes".

| Order | Question | Label |
|---|---|---|
| 1 | Is the primary tool missing? | **0** Mismatch |
| 2 | Are all required skills present, plus a project or job in the same domain? | **3** Ideal |
| 3 | Is there same-domain work, and at least two thirds of required skills (an accepted equivalent counts)? | **2** Strong |
| 4 | Anything else with the primary tool | **1** Stretch |

Accepted equivalents: FastAPI/Flask/Django, React/Vue/Angular, PyTorch/TensorFlow, Power BI/Tableau.

Example job: Junior Python developer requiring Python, FastAPI, SQL.

| Resume | Label |
|---|---|
| Python, FastAPI, SQL, Pytest and a deployed REST API | 3 |
| Python, SQL, Flask and a web API project | 2 |
| Python, Pandas, NumPy, no backend or API work | 1 |
| "Backend Engineer" using Java Spring Boot and Oracle | 0 |

**Agreement:** two reviewers label independently. Target at least 85% exact agreement and quadratic weighted kappa of at least 0.75. A third person settles disagreements. If the target is missed, fix the rubric and relabel.

## 2. Dataset composition

**120 synthetic pairs** = 12 jobs (3 each in AI/ML, Backend, Frontend, Data) × 10 candidates.

Each job's candidates are designed to include:

- About 2 ideal, 2 strong, 3 stretch and 3 mismatch cases. Final labels come from reviewers.
- At least 2 **hard negatives**: similar title or buzzwords, wrong core stack, labelled 0. That is at least 24 pairs (20%).
- At least 2 **sparse fresh-grad** resumes (under 50 words, 0 years).

Include messy spellings such as `NodeJS`, `sklearn` and `Vue 3`. No real people, names or personal details.

One record per line:

```json
{"pair_id": "G001", "job_id": "GJ01", "candidate_id": "GC001", "role_family": "backend", "years_exp": 0, "resume_text": "...", "label": 2, "hard_negative": false, "rubric_version": "v1"}
```

## 3. Metrics, slices and versioning

Rank the 10 candidates for each job. Report **NDCG@5** (main), NDCG@10 and the share of top-5 places taken by hard negatives. Compare against the keyword baseline on identical pairs.

| Slice | Groups |
|---|---|
| Experience | fresh grad (0 years), experienced (1+) |
| Resume length | short (under 50 words), long |
| Role family | AI/ML, Backend, Frontend, Data |
| Difficulty | hard negatives, all others |

Show the number of pairs beside every slice result. Small groups are noisy, so treat small differences with caution. For slice NDCG, average per job and skip jobs with no relevant candidate in that slice.

**Split by job, never by pair:**

- `golden_dev_v1.jsonl`: 8 jobs, 80 pairs, used for tuning.
- `golden_test_v1.jsonl`: 4 jobs (one per family), 40 pairs, final holdout.

Candidates are not shared between the two files.

**Freezing:**

1. Save UTF-8 files with LF line endings and record their SHA-256 values in `golden_v1.sha256`.
2. A Pytest check fails if either file no longer matches its checksum.
3. Never edit v1. Any correction creates v2 with a change note.
4. Tune only on dev. Run test once per release, and do not change settings after seeing its result.

A checksum detects file changes; it cannot stop someone looking at test results. Rule 4 is enforced in Pull Request review.
