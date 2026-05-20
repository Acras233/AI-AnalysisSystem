import logging
from app.services.llm_service import call_llm_json
from app.prompts.competitor_finder_prompt import COMPETITOR_FINDER_SYSTEM_PROMPT, COMPETITOR_FINDER_USER_TEMPLATE

logger = logging.getLogger(__name__)


async def run_competitor_finder(product_name: str, product_description: str = "",
                                target_users: str = "", core_features: str = "") -> dict:
    logger.info(f"Competitor Finder: discovering competitors for {product_name}")
    user_prompt = COMPETITOR_FINDER_USER_TEMPLATE.format(
        product_name=product_name,
        product_description=product_description or "暂无描述",
        target_users=target_users or "暂无信息",
        core_features=core_features or "暂无信息",
    )
    result = await call_llm_json(COMPETITOR_FINDER_SYSTEM_PROMPT, user_prompt, temperature=0.3, max_tokens=4096)

    if "competitors" not in result:
        logger.warning("Competitor Finder output missing competitors field")
        result = {"target_product": {"name": product_name, "description": product_description}, "competitors": []}

    competitors = result.get("competitors", [])
    logger.info(f"Competitor Finder: discovered {len(competitors)} competitors")
    return result
