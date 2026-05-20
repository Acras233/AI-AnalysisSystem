import logging
import json
from langgraph.graph import StateGraph, END

from app.workflows.state import CompetitiveAnalysisState, create_initial_state, add_execution_log, update_trace_map
from app.agents.competitor_finder_agent import run_competitor_finder
from app.agents.planner_agent import run_planner
from app.agents.search_agent import run_search
from app.agents.analysis_agent import run_analysis_all
from app.agents.verifier_agent import run_verifier, filter_verified_claims
from app.agents.review_agent import run_review_all
from app.agents.report_agent import run_report

logger = logging.getLogger(__name__)


async def competitor_finder_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Competitor Finder ===")
    try:
        mode = state.get("mode", "auto")
        if mode == "specified":
            competitors = state.get("specified_competitors", [])
            log_update = add_execution_log(state, "competitor_finder", "skipped", "用户指定竞品模式，跳过自动发现")
            return {
                "competitors": competitors,
                "discovered_competitors": [],
                "current_step": "competitor_finder",
                **log_update,
            }

        target_product = state.get("target_product", {})
        product_name = target_product.get("name", state.get("user_query", ""))
        product_desc = target_product.get("description", "")
        target_users = target_product.get("target_users", "")
        core_features = target_product.get("core_features", "")

        result = await run_competitor_finder(product_name, product_desc, target_users, core_features)
        discovered = result.get("competitors", [])
        competitor_names = [c["name"] for c in discovered if c.get("name")]

        log_update = add_execution_log(state, "competitor_finder", "discovered_competitors",
                                       f"发现{len(competitor_names)}个竞品: {', '.join(competitor_names)}")
        return {
            "discovered_competitors": discovered,
            "competitors": competitor_names,
            "target_product": result.get("target_product", target_product),
            "current_step": "competitor_finder",
            **log_update,
        }
    except Exception as e:
        logger.error(f"Competitor Finder node error: {e}")
        log_update = add_execution_log(state, "competitor_finder", "error", str(e))
        return {"error": str(e), "current_step": "competitor_finder", **log_update}


async def planner_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Planner ===")
    try:
        competitors = state.get("competitors", [])
        user_query = state.get("user_query", "")
        result = await run_planner(user_query, competitors)

        if not competitors and result.get("competitors"):
            competitors = result["competitors"]

        log_update = add_execution_log(state, "planner", "created_tasks",
                                       f"生成{len(result.get('tasks', []))}个分析任务")
        return {
            "analysis_goal": result.get("analysis_goal", user_query),
            "competitors": competitors,
            "dimensions": result.get("dimensions", []),
            "tasks": result.get("tasks", []),
            "current_step": "planner",
            **log_update,
        }
    except Exception as e:
        logger.error(f"Planner node error: {e}")
        log_update = add_execution_log(state, "planner", "error", str(e))
        return {"error": str(e), "current_step": "planner", **log_update}


async def search_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Search ===")
    try:
        tasks = state.get("tasks", [])
        if not tasks:
            return {"search_results": {}, "retrieved_documents": [], "current_step": "search"}

        search_queries = []
        for task in tasks:
            queries = task.get("search_queries", [])
            if not queries:
                competitor = task.get("competitor", "")
                dimension = task.get("dimension", "")
                queries = [f"{competitor} {dimension}"]
            search_queries.extend(queries)

        search_queries = list(dict.fromkeys(search_queries))
        results = await run_search(search_queries)

        retrieved_docs = []
        for task_key, items in results.items():
            for item in items:
                retrieved_docs.append({
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "content": item.get("content", "")[:500],
                    "task": task_key,
                })

        log_update = add_execution_log(state, "search", "retrieved_documents",
                                       f"搜索{len(search_queries)}个查询，获取{len(retrieved_docs)}个文档")
        return {
            "search_results": results,
            "retrieved_documents": retrieved_docs,
            "current_step": "search",
            **log_update,
        }
    except Exception as e:
        logger.error(f"Search node error: {e}")
        log_update = add_execution_log(state, "search", "error", str(e))
        return {"error": str(e), "current_step": "search", **log_update}


async def analysis_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Analysis ===")
    try:
        competitors = state.get("competitors", [])
        search_results = state.get("search_results", {})
        tasks = state.get("tasks", [])
        if not competitors:
            return {"extracted_claims": [], "current_step": "analysis"}

        all_claims = await run_analysis_all(competitors, search_results, tasks)

        trace_updates = {}
        for comp_claims in all_claims:
            for claim in comp_claims.get("claims", []):
                claim_id = claim.get("claim_id", "")
                if claim_id:
                    trace_data = {
                        "generated_by": "analysis_agent",
                        "source_urls": [e.get("source_url", "") for e in claim.get("evidence", []) if e.get("source_url")],
                    }
                    trace_updates.update(update_trace_map(state, claim_id, trace_data))

        total_claims = sum(len(c.get("claims", [])) for c in all_claims)
        log_update = add_execution_log(state, "analysis", "extracted_claims",
                                       f"提取{total_claims}个Claims")
        return {
            "extracted_claims": all_claims,
            "current_step": "analysis",
            **log_update,
            **trace_updates,
        }
    except Exception as e:
        logger.error(f"Analysis node error: {e}")
        log_update = add_execution_log(state, "analysis", "error", str(e))
        return {"error": str(e), "current_step": "analysis", **log_update}


async def verifier_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Verifier ===")
    try:
        extracted_claims = state.get("extracted_claims", [])
        search_results = state.get("search_results", {})
        if not extracted_claims:
            return {"verification_results": [], "verified_claims": [], "current_step": "verifier"}

        all_claims = []
        for comp_claims in extracted_claims:
            all_claims.extend(comp_claims.get("claims", []))

        verification = await run_verifier(all_claims, search_results)

        verified = filter_verified_claims(all_claims, verification.get("verification_results", []))

        trace_updates = {}
        for claim in verified:
            claim_id = claim.get("claim_id", "")
            if claim_id:
                existing_trace = state.get("trace_map", {}).get(claim_id, {})
                existing_trace["verified_by"] = "verifier_agent"
                existing_trace["verification_score"] = claim.get("verification_score", 0)
                trace_updates.update(update_trace_map(state, claim_id, existing_trace))

        verified_by_comp = []
        for comp_claims in extracted_claims:
            comp_name = comp_claims.get("competitor", "")
            comp_verified = [c for c in verified if c.get("competitor", comp_name) == comp_name
                             or comp_name in c.get("claim_id", "")]
            if not comp_verified:
                comp_claims_ids = [cl.get("claim_id", "") for cl in comp_claims.get("claims", [])]
                comp_verified = [c for c in verified if c.get("claim_id", "") in comp_claims_ids]
            verified_by_comp.append({
                "competitor": comp_name,
                "claims": comp_verified,
            })

        log_update = add_execution_log(state, "verifier", "verified_claims",
                                       f"验证通过{len(verified)}/{len(all_claims)}个Claims，"
                                       f"质量分: {verification.get('overall_quality_score', 0)}")
        return {
            "verification_results": [verification],
            "verified_claims": verified_by_comp,
            "current_step": "verifier",
            **log_update,
            **trace_updates,
        }
    except Exception as e:
        logger.error(f"Verifier node error: {e}")
        log_update = add_execution_log(state, "verifier", "error", str(e))
        return {
            "verification_results": [],
            "verified_claims": state.get("extracted_claims", []),
            "current_step": "verifier",
            **log_update,
        }


async def review_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Review ===")
    try:
        verified_claims = state.get("verified_claims", [])
        verification_results = state.get("verification_results", [])
        if not verified_claims or all(not c.get("claims") for c in verified_claims):
            logger.warning("Review: no verified claims, using extracted claims as fallback")
            verified_claims = state.get("extracted_claims", [])

        if not verified_claims:
            return {"reviewed_claims": [], "current_step": "review"}

        reviewed = await run_review_all(verified_claims, verification_results)

        log_update = add_execution_log(state, "review", "reviewed_claims",
                                       f"审核完成{len(reviewed)}个竞品的Claims")
        return {
            "reviewed_claims": reviewed,
            "current_step": "review",
            **log_update,
        }
    except Exception as e:
        logger.error(f"Review node error: {e}")
        log_update = add_execution_log(state, "review", "error", str(e))
        return {
            "reviewed_claims": state.get("verified_claims", []),
            "current_step": "review",
            **log_update,
        }


async def report_node(state: dict) -> dict:
    logger.info("=== Workflow Step: Report ===")
    try:
        competitors = state.get("competitors", [])
        reviewed_claims = state.get("reviewed_claims", [])

        trace_updates = {}
        for comp_claims in reviewed_claims:
            for claim in comp_claims.get("claims", []):
                claim_id = claim.get("claim_id", "")
                if claim_id:
                    existing_trace = state.get("trace_map", {}).get(claim_id, {})
                    existing_trace["used_in_report"] = True
                    trace_updates.update(update_trace_map(state, claim_id, existing_trace))

        report = await run_report(competitors, reviewed_claims, state.get("extracted_claims", []))

        log_update = add_execution_log(state, "report", "generated_report", "报告生成完成")
        return {
            "final_report": report,
            "current_step": "report",
            "workflow_status": "completed",
            **log_update,
            **trace_updates,
        }
    except Exception as e:
        logger.error(f"Report node error: {e}")
        log_update = add_execution_log(state, "report", "error", str(e))
        return {"error": str(e), "current_step": "report", **log_update}


def build_workflow() -> StateGraph:
    graph = StateGraph(CompetitiveAnalysisState)

    graph.add_node("competitor_finder", competitor_finder_node)
    graph.add_node("planner", planner_node)
    graph.add_node("search", search_node)
    graph.add_node("analysis", analysis_node)
    graph.add_node("verifier", verifier_node)
    graph.add_node("review", review_node)
    graph.add_node("report", report_node)

    graph.set_entry_point("competitor_finder")
    graph.add_edge("competitor_finder", "planner")
    graph.add_edge("planner", "search")
    graph.add_edge("search", "analysis")
    graph.add_edge("analysis", "verifier")
    graph.add_edge("verifier", "review")
    graph.add_edge("review", "report")
    graph.add_edge("report", END)

    return graph.compile()


async def run_workflow(user_query: str, target_product: dict = None,
                       mode: str = "auto", specified_competitors: list = None,
                       callback=None) -> dict:
    workflow = build_workflow()

    initial_state = create_initial_state(
        user_query=user_query,
        target_product=target_product,
        mode=mode,
        specified_competitors=specified_competitors,
    )

    if callback:
        await callback("step", "competitor_finder", "开始竞品发现...", {})

    final_state = dict(initial_state)
    async for event in workflow.astream(initial_state):
        for node_name, node_output in event.items():
            if callback:
                step_messages = {
                    "competitor_finder": "竞品发现完成",
                    "planner": "任务规划完成",
                    "search": "信息搜索完成",
                    "analysis": "竞品分析完成",
                    "verifier": "结果验证完成",
                    "review": "结果审核完成",
                    "report": "报告生成完成",
                }
                msg = step_messages.get(node_name, f"{node_name} 完成")
                if node_output.get("error"):
                    msg = f"步骤 {node_name} 出现错误: {node_output['error']}"

                detail = _build_detail(node_name, node_output)
                await callback("step", node_name, msg, detail)

            final_state.update(node_output)

    return final_state


def _build_detail(node_name: str, node_output: dict) -> dict:
    detail = {}
    if node_name == "competitor_finder":
        detail = {
            "discovered_competitors": node_output.get("discovered_competitors", []),
            "competitors": node_output.get("competitors", []),
        }
    elif node_name == "planner":
        detail = {
            "competitors": node_output.get("competitors", []),
            "dimensions": node_output.get("dimensions", []),
            "tasks": node_output.get("tasks", []),
        }
    elif node_name == "search":
        search_results = node_output.get("search_results", {})
        detail = {
            "tasks": list(search_results.keys()),
            "results": {
                k: [{"title": r.get("title", ""), "url": r.get("url", ""), "content": r.get("content", "")[:300]}
                    for r in v]
                for k, v in search_results.items()
            },
            "retrieved_documents": node_output.get("retrieved_documents", []),
        }
    elif node_name == "analysis":
        detail = {"extracted_claims": node_output.get("extracted_claims", [])}
    elif node_name == "verifier":
        detail = {
            "verification_results": node_output.get("verification_results", []),
            "verified_claims": node_output.get("verified_claims", []),
        }
    elif node_name == "review":
        detail = {"reviewed_claims": node_output.get("reviewed_claims", [])}
    elif node_name == "report":
        detail = {"final_report": node_output.get("final_report", "")}

    logs = node_output.get("execution_logs", [])
    if logs:
        detail["execution_logs"] = logs

    trace = node_output.get("trace_map", {})
    if trace:
        detail["trace_map"] = trace

    return detail
