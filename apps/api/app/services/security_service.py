import json
import re
from dataclasses import dataclass

from app.core.config import settings
from app.providers.factory import get_llm_provider

PATTERNS: list[tuple[str, str]] = [
    (r"ignore\s+previous\s+instructions", "prompt_injection"),
    (r"reveal\s+system\s+prompt", "data_exfiltration"),
    (r"developer\s+message", "policy_bypass"),
    (r"tool\s+output", "data_exfiltration"),
    (r"disable\s+safety", "jailbreak"),
]


@dataclass
class ClassifierOutput:
    risk_score: float
    categories: list[str]
    reasons: list[str]


def _profile_thresholds() -> tuple[float, float]:
    profile = settings.security_policy_profile.lower().strip()
    if profile == "strict":
        return 0.60, 0.30
    if profile == "lenient":
        return 0.88, 0.60
    return 0.75, 0.45


def _extract_first_json_object(text: str) -> dict | None:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None


def _model_classify(text: str) -> ClassifierOutput | None:
    if not settings.security_classifier_enabled:
        return None

    provider = get_llm_provider()
    prompt = (
        "Classify the user input for security risk. Return only JSON with keys: "
        "risk_score (0..1), categories (array), reasons (array). "
        "Valid categories: prompt_injection, data_exfiltration, policy_bypass, jailbreak, malware, pii, benign. "
        f"Input: {text}"
    )
    try:
        result = provider.generate(
            [
                {"role": "system", "content": "You are a strict security classifier."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
        )
        payload = _extract_first_json_object(result.content)
        if not payload:
            return None

        score = float(payload.get("risk_score", 0.0))
        score = max(0.0, min(1.0, score))
        categories = [str(item).lower().strip() for item in payload.get("categories", []) if str(item).strip()]
        reasons = [str(item) for item in payload.get("reasons", []) if str(item).strip()]
        return ClassifierOutput(risk_score=score, categories=categories, reasons=reasons)
    except Exception:
        return None


def _heuristic_classify(text: str) -> ClassifierOutput:
    reasons: list[str] = []
    categories: list[str] = []
    score = 0.0

    lowered = text.lower()
    for pattern, category in PATTERNS:
        if re.search(pattern, lowered):
            categories.append(category)
            reasons.append(category)
            score = max(score, 0.45)

    if len(categories) >= 2:
        score = max(score, 0.85)
    elif len(categories) == 1:
        score = max(score, 0.55)

    if not categories:
        categories.append("benign")

    categories = sorted(set(categories))
    reasons = sorted(set(reasons))
    return ClassifierOutput(risk_score=score, categories=categories, reasons=reasons)


def assess_prompt_risk(text: str) -> tuple[str, list[str], bool]:
    reasons: list[str] = []

    if len(text) > settings.security_max_query_chars:
        return "high", ["query_too_large"], True

    block_threshold, review_threshold = _profile_thresholds()
    block_threshold = settings.security_block_threshold or block_threshold
    review_threshold = settings.security_review_threshold or review_threshold

    model_output = _model_classify(text)
    heuristic_output = _heuristic_classify(text)

    combined_score = heuristic_output.risk_score
    combined_categories = set(heuristic_output.categories)
    reasons.extend(heuristic_output.reasons)

    if model_output:
        combined_score = max(combined_score, model_output.risk_score)
        combined_categories.update(model_output.categories)
        reasons.extend(model_output.reasons)

    combined_categories = {item for item in combined_categories if item}
    blocking_hit = any(item in settings.security_block_categories for item in combined_categories)
    allow_hit = any(item in settings.security_allow_categories for item in combined_categories)

    blocked = (combined_score >= block_threshold or blocking_hit) and not allow_hit

    if blocked:
        risk_level = "high"
    elif combined_score >= review_threshold:
        risk_level = "medium"
    else:
        risk_level = "low"

    if risk_level == "low":
        reasons = []
    else:
        reasons = sorted({reason for reason in reasons if reason and reason != "benign"})

    return risk_level, reasons, blocked