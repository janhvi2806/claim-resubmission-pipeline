import csv
import json
from datetime import datetime, timedelta
from llm_classifier import infer_retryable

UNIFIED_SCHEMA = ["claim_id", "patient_id", "procedure_code", "denial_reason", "status", "submitted_at", "source_system"]

def read_alpha_csv(filepath):
    with open(filepath, newline="") as csvfile:
        reader = csv.DictReader(csvfile)
        claims = []
        for row in reader:
            claims.append({**row, "source_system": "alpha"})
        return claims

def read_beta_json(filepath):
    with open(filepath) as f:
        data = json.load(f)
        claims = []
        for item in data:
            item["source_system"] = "beta"
            claims.append(item)
        return claims

def normalize_date(dtstr):
    try:
        return datetime.strptime(dtstr[:10], "%Y-%m-%d").strftime("%Y-%m-%d")
    except Exception:
        return None

def normalize_record(record):
    if record["source_system"] == "alpha":
        return {
            "claim_id": record["claim_id"],
            "patient_id": record.get("patient_id") or None,
            "procedure_code": record["procedure_code"],
            "denial_reason": record.get("denial_reason") if record.get("denial_reason", None) not in ["None", ""] else None,
            "status": record["status"].lower(),
            "submitted_at": normalize_date(record["submitted_at"]),
            "source_system": "alpha"
        }
    elif record["source_system"] == "beta":
        return {
            "claim_id": record.get("id"),
            "patient_id": record.get("member") or None,
            "procedure_code": record.get("code"),
            "denial_reason": record.get("error_msg") if record.get("error_msg", None) not in ["None", ""] else None,
            "status": record.get("status", "").lower(),
            "submitted_at": normalize_date(record["date"]),
            "source_system": "beta"
        }
    else:
        raise ValueError("Unknown source system")

def is_eligible_for_resubmission(claim, today):
    """Returns (eligible:bool, reason:str, suggested_change:str)"""
    if claim.get("status") != "denied":
        return False, None, "Not denied"
    if not claim.get("patient_id"):
        return False, None, "Missing patient ID"
    submitted = datetime.strptime(claim.get("submitted_at"), "%Y-%m-%d") if claim.get("submitted_at") else None
    if not submitted:
        return False, None, "Invalid date"
    if (today - submitted).days <= 7:
        return False, None, "Claim less than 8 days old"
    reason = claim.get("denial_reason", "").strip() if claim.get("denial_reason") else ""
    retryable_known = ["Missing modifier", "Incorrect NPI", "Prior auth required"]
    non_retryable_known = ["Authorization expired", "Incorrect provider type"]
    ambiguous_examples = ["incorrect procedure", "form incomplete", "not billable", None, ""]

    if reason in retryable_known:
        return True, reason, get_recommended_changes(reason)
    if reason in non_retryable_known:
        return False, reason, "Known non-retryable denial"
    if reason in ambiguous_examples or reason.lower() in [s.lower() for s in ambiguous_examples]:
        inferred = infer_retryable(reason)
        if inferred:
            return True, reason, get_recommended_changes(reason)
        else:
            return False, reason, "Ambiguous, classified as non-retryable"
    inferred = infer_retryable(reason)
    if inferred:
        return True, reason, get_recommended_changes(reason)
    return False, reason, "Unmapped denial reason"

def get_recommended_changes(reason):
    if reason == "Missing modifier":
        return "Add missing modifier and resubmit"
    if reason == "Incorrect NPI":
        return "Review NPI number and resubmit"
    if reason == "Prior auth required":
        return "Obtain prior authorization and resubmit"
    if reason.lower() == "incorrect procedure":
        return "Validate procedure code and resubmit"
    return "Review denial and determine needed action"
