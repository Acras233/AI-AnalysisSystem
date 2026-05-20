import logging
import json
from app.services.llm_service import call_llm_json
from app.prompts.planner_prompt import PLANNER_SYSTEM_PROMPT, PLANNER_USER_TEMPLATE

logger = logging.getLogger(__name__)


async def run_planner(user_query: str, competitors: list[str] = None) -> dict:
    logger.info(f"Planner Agent: processing input - {user_query}")
    competitors_str = "、".join(competitors) if competitors else "待确定"
    analysis_goal = user_query

    user_prompt = PLANNER_USER_TEMPLATE.format(
        analysis_goal=analysis_goal,
        competitors=competitors_str,
        user_query=user_query,
    )
    result = await call_llm_json(PLANNER_SYSTEM_PROMPT, user_prompt, temperature=0.1, max_tokens=4096)

    if "tasks" not in result:
        logger.warning("Planner output missing tasks, generating fallback")
        comps = competitors or result.get("competitors", [])
        if not comps:
            comps = [user_query]
        tasks = []
        tid = 1
        for comp in comps:
            for dim in ["产品定位", "核心功能", "商业模式", "用户评价"]:
                tasks.append({
                    "task_id": f"t{tid:03d}",
                    "competitor": comp,
                    "dimension": dim,
                    "objective": f"分析{comp}的{dim}",
                    "search_queries": [f"{comp} {dim}"],
                })
                tid += 1
        result = {
            "analysis_goal": user_query,
            "competitors": comps,
            "dimensions": ["产品定位", "核心功能", "商业模式", "用户评价"],
            "tasks": tasks,
        }

    if not result.get("competitors") and competitors:
        result["competitors"] = competitors

    logger.info(f"Planner Agent: {len(result.get('tasks', []))} tasks, "
                f"{len(result.get('competitors', []))} competitors")
    return result
