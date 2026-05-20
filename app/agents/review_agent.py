import logging
import json
import asyncio
from app.services.llm_service import call_llm_json, call_llm
from app.prompts.review_prompt import REVIEW_SYSTEM_PROMPT, REVIEW_USER_TEMPLATE

logger = logging.getLogger(__name__)


async def run_review(claims_json: str, verification_results: str) -> list[dict]:
    logger.info("Review Agent: reviewing claims")
    user_prompt = REVIEW_USER_TEMPLATE.format(
        verification_results=verification_results,
        claims_json=claims_json,
    )
    result = await call_llm_json(REVIEW_SYSTEM_PROMPT, user_prompt, temperature=0.2, max_tokens=8192)

    reviewed = _extract_claims_from_review(result)
    if not reviewed:
        logger.warning("Review JSON parse failed, trying text fallback")
        raw = await call_llm(REVIEW_SYSTEM_PROMPT, user_prompt, temperature=0.2, max_tokens=8192)
        reviewed = _parse_claims_from_text(raw, claims_json)

    logger.info(f"Review Agent: reviewed, got {len(reviewed)} claims")
    return reviewed


def _extract_claims_from_review(result: dict) -> list[dict]:
    if isinstance(result, dict):
        if "claims" in result:
            return result["claims"]
        for key in result:
            if isinstance(result[key], list) and len(result[key]) > 0:
                if isinstance(result[key][0], dict) and "statement" in result[key][0]:
                    return result[key]
    if isinstance(result, list) and len(result) > 0:
        if isinstance(result[0], dict):
            return result
    return []


def _parse_claims_from_text(raw_text: str, original_claims_json: str) -> list[dict]:
    try:
        original = json.loads(original_claims_json)
        if isinstance(original, list):
            return original
    except:
        pass
    return []


async def run_review_all(all_claims: list[dict], verification_results: list[dict]) -> list[dict]:
    if not all_claims:
        logger.warning("Review Agent: no claims to review")
        return []

    claims_by_comp = {}
    for comp_claims in all_claims:
        comp_name = comp_claims.get("competitor", "unknown")
        claims_by_comp[comp_name] = comp_claims.get("claims", [])

    vr_by_comp = {}
    for vr in verification_results:
        comp_name = vr.get("competitor", "unknown")
        vr_by_comp[comp_name] = vr

    review_coros = []
    comp_names = list(claims_by_comp.keys())

    for comp in comp_names:
        claims = claims_by_comp.get(comp, [])
        if not claims:
            review_coros.append(_empty_review(comp))
            continue
        vr = vr_by_comp.get(comp, {})
        claims_json = json.dumps(claims, ensure_ascii=False, indent=2)
        vr_json = json.dumps(vr, ensure_ascii=False, indent=2) if vr else "{}"
        review_coros.append(run_review(claims_json, vr_json))

    results = await asyncio.gather(*review_coros, return_exceptions=True)

    reviewed_all = []
    for comp, result in zip(comp_names, results):
        if isinstance(result, Exception):
            logger.error(f"Review failed for {comp}: {result}")
            reviewed_all.append({
                "competitor": comp,
                "claims": claims_by_comp.get(comp, []),
            })
        else:
            reviewed_all.append({
                "competitor": comp,
                "claims": result if result else claims_by_comp.get(comp, []),
            })

    return reviewed_all


async def _empty_review(comp_name: str) -> list[dict]:
    return []
