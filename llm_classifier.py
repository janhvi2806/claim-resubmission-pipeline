def infer_retryable(denial_reason):
    """
    Mock logic:
        Returns True for ambiguous reasons except 'form incomplete' and 'not billable'
        False for known non-retryable and empty/null
    """
    reason = denial_reason.lower().strip() if denial_reason else ""
    ambiguous_retryable = ["incorrect procedure"]
    ambiguous_non_retryable = ["form incomplete", "not billable", None, ""]
    retryable_known = ["missing modifier", "incorrect npi", "prior auth required"]

    if reason in retryable_known or reason in ambiguous_retryable:
        return True
    if reason in ambiguous_non_retryable:
        return False
    if "modifier" in reason or "auth" in reason:
        return True
    return False
