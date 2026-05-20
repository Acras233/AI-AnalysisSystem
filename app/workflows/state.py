import logging
from typing import TypedDict, Optional

logger = logging.getLogger(__name__)


class CompetitiveAnalysisState(TypedDict, total=False):
    user_query: str
    target_product: dict
    mode: str
    specified_competitors: list[str]

    discovered_competitors: list[dict]
    competitors: list[str]

    analysis_goal: str
    dimensions: list[str]
    tasks: list[dict]

    search_results: dict[str, list[dict]]
    retrieved_documents: list[dict]

    extracted_claims: list[dict]

    verification_results: list[dict]
    verified_claims: list[dict]

    review_feedback: list[dict]
    reviewed_claims: list[dict]

    final_report: str

    trace_map: dict
    execution_logs: list[dict]
    workflow_status: str
    current_step: str
    error: Optional[str]


def create_initial_state(user_query: str, target_product: dict = None,
                         mode: str = "auto", specified_competitors: list = None) -> dict:
    return {
        "user_query": user_query,
        "target_product": target_product or {},
        "mode": mode,
        "specified_competitors": specified_competitors or [],
        "discovered_competitors": [],
        "competitors": [],
        "analysis_goal": "",
        "dimensions": [],
        "tasks": [],
        "search_results": {},
        "retrieved_documents": [],
        "extracted_claims": [],
        "verification_results": [],
        "verified_claims": [],
        "review_feedback": [],
        "reviewed_claims": [],
        "final_report": "",
        "trace_map": {},
        "execution_logs": [],
        "workflow_status": "init",
        "current_step": "init",
        "error": None,
    }


def add_execution_log(state: dict, agent: str, action: str, detail: str = "") -> dict:
    from datetime import datetime
    timestamp = datetime.now().strftime("%H:%M:%S")
    log_entry = {
        "timestamp": timestamp,
        "agent": agent,
        "action": action,
        "detail": detail,
    }
    logs = list(state.get("execution_logs", []))
    logs.append(log_entry)
    return {"execution_logs": logs}


def update_trace_map(state: dict, claim_id: str, trace_data: dict) -> dict:
    trace = dict(state.get("trace_map", {}))
    trace[claim_id] = trace_data
    return {"trace_map": trace}
