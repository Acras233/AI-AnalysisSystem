import logging
import json
from app.services.llm_service import call_llm
from app.prompts.report_prompt import REPORT_SYSTEM_PROMPT, REPORT_USER_TEMPLATE

logger = logging.getLogger(__name__)


async def run_report(competitors: list[str], reviewed_claims: list[dict],
                     extracted_claims: list[dict] = None) -> str:
    logger.info(f"Report Agent: generating report for {competitors}")

    claims_to_use = reviewed_claims
    if not claims_to_use or all(not c.get("claims") for c in claims_to_use):
        logger.warning("Report Agent: no reviewed claims, falling back to extracted claims")
        claims_to_use = extracted_claims or []

    if not claims_to_use:
        claims_to_use = [{"competitor": comp, "claims": []} for comp in competitors]

    claims_json = json.dumps(claims_to_use, ensure_ascii=False, indent=2)
    competitors_str = "、".join(competitors)
    user_prompt = REPORT_USER_TEMPLATE.format(
        competitors=competitors_str,
        verified_claims_json=claims_json,
    )
    result = await call_llm(REPORT_SYSTEM_PROMPT, user_prompt, temperature=0.3, max_tokens=8192)
    logger.info("Report Agent: report generation completed")
    return result
