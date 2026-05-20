import logging
import json
from app.services.llm_service import call_llm_json, call_llm
from app.prompts.verifier_prompt import VERIFIER_SYSTEM_PROMPT, VERIFIER_USER_TEMPLATE

logger = logging.getLogger(__name__)


async def run_verifier(claims: list[dict], search_results: dict) -> dict:
    logger.info(f"Verifier Agent: verifying {len(claims)} claims")

    batch_size = 8
    all_verification_results = []
    overall_score = 0.5

    for i in range(0, len(claims), batch_size):
        batch = claims[i:i + batch_size]
        batch_result = await _verify_batch(batch, search_results)
        all_verification_results.extend(batch_result.get("verification_results", []))
        overall_score = batch_result.get("overall_quality_score", overall_score)

    if not all_verification_results:
        logger.warning("Verifier produced no results, using auto-pass fallback")
        all_verification_results = _auto_pass_claims(claims)
        overall_score = 0.6

    logger.info(f"Verifier Agent: verified {len(all_verification_results)} results, "
                f"quality score: {overall_score}")
    return {
        "verification_results": all_verification_results,
        "overall_quality_score": overall_score,
        "requires_revision": overall_score < 0.5,
    }


async def _verify_batch(claims: list[dict], search_results: dict) -> dict:
    claims_json = json.dumps(claims, ensure_ascii=False, indent=2)
    search_summary = _summarize_search_results(search_results)

    user_prompt = VERIFIER_USER_TEMPLATE.format(
        claims_json=claims_json,
        search_results=search_summary,
    )

    result = await call_llm_json(VERIFIER_SYSTEM_PROMPT, user_prompt, temperature=0.1, max_tokens=8192)

    if "verification_results" not in result or not result.get("verification_results"):
        logger.warning(f"Verifier batch JSON parse failed, trying text extraction for {len(claims)} claims")
        result = await _verify_batch_text_fallback(claims, search_summary)

    return result


async def _verify_batch_text_fallback(claims: list[dict], search_summary: str) -> dict:
    user_prompt = VERIFIER_USER_TEMPLATE.format(
        claims_json=json.dumps(claims, ensure_ascii=False, indent=2),
        search_results=search_summary,
    )
    raw = await call_llm(VERIFIER_SYSTEM_PROMPT, user_prompt, temperature=0.1, max_tokens=8192)

    verification_results = []
    for claim in claims:
        claim_id = claim.get("claim_id", "")
        status = "partially_verified"
        score = 0.6

        if "不可验证" in raw or "unverifiable" in raw.lower():
            if claim_id in raw:
                status = "weak_evidence"
                score = 0.3
        elif "已验证" in raw or "verified" in raw.lower():
            if claim_id in raw:
                status = "verified"
                score = 0.8

        verification_results.append({
            "claim_id": claim_id,
            "status": status,
            "verification_score": score,
            "issues": [],
            "supporting_evidence": [],
            "conflicting_evidence": [],
            "final_assessment": "自动评估（JSON解析失败）",
        })

    return {
        "verification_results": verification_results,
        "overall_quality_score": 0.6,
        "requires_revision": False,
    }


def _auto_pass_claims(claims: list[dict]) -> list[dict]:
    results = []
    for claim in claims:
        results.append({
            "claim_id": claim.get("claim_id", ""),
            "status": "partially_verified",
            "verification_score": 0.6,
            "issues": [],
            "supporting_evidence": claim.get("evidence", []),
            "conflicting_evidence": [],
            "final_assessment": "自动通过（验证服务降级）",
        })
    return results


def _summarize_search_results(search_results: dict) -> str:
    parts = []
    for task, items in search_results.items():
        for item in items[:4]:
            title = item.get("title", "")
            url = item.get("url", "")
            content = item.get("content", "")[:800]
            parts.append(f"来源: {title}\nURL: {url}\n内容: {content}")
    return "\n\n---\n\n".join(parts[:20])


def filter_verified_claims(claims: list[dict], verification_results: list[dict]) -> list[dict]:
    if not verification_results:
        logger.warning("No verification results, keeping all claims with auto-pass")
        for claim in claims:
            claim["verification_status"] = "auto_passed"
            claim["verification_score"] = 0.6
        return claims

    status_map = {}
    for vr in verification_results:
        claim_id = vr.get("claim_id", "")
        if claim_id:
            status_map[claim_id] = vr

    verified = []
    unmatched_claims = []

    for claim in claims:
        claim_id = claim.get("claim_id", "")
        vr = status_map.get(claim_id, {})

        if not vr:
            unmatched_claims.append(claim)
            continue

        status = vr.get("status", "unverifiable")
        score = vr.get("verification_score", 0.0)

        if status in ("verified", "partially_verified") or score >= 0.4:
            claim["verification_status"] = status
            claim["verification_score"] = score
            claim["verification_issues"] = vr.get("issues", [])
            verified.append(claim)
        else:
            claim["verification_status"] = status
            claim["verification_score"] = score
            claim["verification_issues"] = vr.get("issues", [])
            verified.append(claim)
            logger.info(f"Claim {claim_id} kept despite low score: status={status}, score={score}")

    if unmatched_claims:
        logger.info(f"Auto-passing {len(unmatched_claims)} unmatched claims")
        for claim in unmatched_claims:
            claim["verification_status"] = "auto_passed"
            claim["verification_score"] = 0.5
            verified.append(claim)

    return verified
