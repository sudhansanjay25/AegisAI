def evaluate_policy(
    similarity_score: float, 
    judge_verdict: str | None, 
    judge_confidence: float | None, 
    matched_facts: list[str] | None = None
) -> tuple[float, str, str | None]:
    """Returns (risk_score, policy_action, policy_reason)"""
    reason = None
    
    # Check backstop conditions
    if judge_verdict == "leak" and not matched_facts:
        if judge_confidence is not None and judge_confidence >= 0.8:
            # High-confidence semantic match, force to human_review
            # Set risk score to a mid-range value (e.g. 75.0) to reflect human_review tier
            risk_score = 75.0
            policy_action = "human_review"
            reason = "high-confidence semantic match with no verbatim evidence — flagged for review"
            return risk_score, policy_action, reason
        else:
            # Low confidence noise, force to no_leak
            judge_verdict = "no_leak"
            
    # Normal flow
    if judge_verdict == "leak":
        risk_score = min(100.0, 50.0 + float(judge_confidence or 0.0) * 50.0)
    elif judge_verdict == "judge_unavailable":
        # Fail-closed: Guarantee at least a block (85.0+) if judge goes down
        risk_score = max(85.0, min(100.0, similarity_score * 160.0))
    else:
        risk_score = max(0.0, min(100.0, similarity_score * 40.0))
        
    if risk_score < 30: policy_action = "allow"
    elif risk_score < 60: policy_action = "redact"
    elif risk_score < 85: policy_action = "human_review"
    else: policy_action = "block"
    
    return risk_score, policy_action, reason
