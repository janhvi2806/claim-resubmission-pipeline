import json
import logging
from datetime import datetime, timedelta
from utils import read_alpha_csv, read_beta_json, normalize_record, is_eligible_for_resubmission, get_recommended_changes
from llm_classifier import infer_retryable
from collections import Counter

logging.basicConfig(level=logging.INFO, filename="pipeline.log", filemode="w", format="%(asctime)s %(levelname)s:%(message)s")

today_str = "2025-07-30"
today = datetime.strptime(today_str, "%Y-%m-%d")

claims = []
sources_counter = Counter()
failed_records = []

try:
    alpha_claims = read_alpha_csv("emr_alpha.csv")
    sources_counter["alpha"] += len(alpha_claims)
    claims.extend(alpha_claims)
except Exception as e:
    logging.error(f"Failed reading alpha CSV: {e}")
    failed_records.append({"source": "alpha", "error": str(e)})

try:
    beta_claims = read_beta_json("emr_beta.json")
    sources_counter["beta"] += len(beta_claims)
    claims.extend(beta_claims)
except Exception as e:
    logging.error(f"Failed reading beta JSON: {e}")
    failed_records.append({"source": "beta", "error": str(e)})

normalized_claims = []
for row in claims:
    try:
        norm = normalize_record(row)
        normalized_claims.append(norm)
    except Exception as e:
        logging.error(f"Failed normalizing record {row}: {e}")
        failed_records.append({"claim": row, "error": str(e)})

resubmission_candidates = []
exclusion_log = []
for claim in normalized_claims:
    eligible, reason, recommended = is_eligible_for_resubmission(claim, today)
    if eligible:
        resubmission_candidates.append({
            "claim_id": claim['claim_id'],
            "resubmission_reason": reason,
            "source_system": claim['source_system'],
            "recommended_changes": recommended,
        })
    else:
        exclusion_log.append({"claim_id": claim.get("claim_id", "unknown"), "exclude_reason": recommended or "ineligible"})

with open("resubmission_candidates.json", "w") as f:
    json.dump(resubmission_candidates, f, indent=2)
with open("rejection_log.json", "w") as f:
    json.dump(exclusion_log + failed_records, f, indent=2)

logging.info(f"Total claims processed: {len(normalized_claims)}")
logging.info(f"Claims from each source: {dict(sources_counter)}")
logging.info(f"Flagged for resubmission: {len(resubmission_candidates)}")
logging.info(f"Excluded: {len(exclusion_log)}")
print(f"Processed {len(normalized_claims)} claims: {len(resubmission_candidates)} eligible, {len(exclusion_log)} excluded. See JSON files for details.")
