# Claim Resubmission Ingestion Pipeline

A data pipeline to identify which insurance claims should be automatically resubmitted.
It ingests heterogeneous EMR data (CSV and JSON), standardizes the schema, applies business rules, and outputs eligible claims for retry.

## 📌 Features

- Ingests claims data from multiple EMR formats (CSV and JSON).
- Normalizes records into a unified schema.
- Applies eligibility rules for claim resubmission:
    1. Claim status is denied.
    2. patient_id is not null.
    3. Claim was submitted more than 7 days ago (reference date: 2025-07-30).
    4. Denial reason is retryable (Missing modifier, Incorrect NPI, Prior auth required)
    or inferred as retryable using a heuristic/mock classifier.

- Saves results into structured output files:
    - ✅ resubmission_candidates.json → eligible claims
    - ❌ rejection_log.json → rejected claims with reasons

- Provides a log file (claim_pipeline.log) with metrics and errors.

## ⚙️ How It Works
1. Install [Python 3.9+](https://www.python.org/downloads/).
2. Install required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. **Schema Normalization**
   - Unified format:
     ```json
     {
       "claim_id": "string",
       "patient_id": "string",
       "procedure_code": "string",
       "denial_reason": "string or null",
       "status": "approved/denied",
       "submitted_at": "ISO date",
       "source_system": "alpha/beta"
     }
     ```
3. **Eligibility Check**
   - Applies deterministic + heuristic rules to decide resubmission.
4. **Outputs**
   - Eligible claims → `resubmission_candidates.json`
   - Rejected claims (with reason) → `rejection_log.json`

## ▶️ How to Run

1. Install Python 3.9+
2. Place input files (emr_alpha.csv, emr_beta.json) in the same folder as claim_pipeline.py.
3. Run:
python claim_pipeline.py
4. Check outputs:
    - resubmission_candidates.json
    - rejection_log.json
    - claim_pipeline.log

## 📊 Example Output

->resubmission_candidates.json

 ```json
[
  {
    "claim_id": "A124",
    "resubmission_reason": "Incorrect NPI",
    "source_system": "alpha",
    "recommended_changes": "Review NPI number and resubmit"
  }
]
```

-> rejection_log.json

 ```json
[
  {
    "claim_id": "A125",
    "reason": "Missing patient_id"
  }
]
```

## 🛠️ Future Improvements
- Add a FastAPI endpoint for uploading datasets and retrieving candidates.
- Integrate an LLM classifier for ambiguous denial reasons.
- Orchestrate with Dagster/Prefect.
- Add visualization of metrics.
