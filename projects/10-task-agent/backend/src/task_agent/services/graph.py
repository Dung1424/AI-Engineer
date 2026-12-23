"""Graph thực: planner → tool (8 công cụ gồm lookup_order) → review interrupt → apply nguyên tử."""

import re
from typing import Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import ValidationError
from typing_extensions import TypedDict

from task_agent.domain.errors import AppError
from task_agent.domain.fixtures import HANDBOOK, SLA_RULES
from task_agent.domain.policy import detect_injection_signals, prepare_proposal
from task_agent.domain.schemas import MAX_STEPS, TOOL_MODELS
from task_agent.repositories.store import encode


class AgentState(TypedDict, total=False):
    ticket_id: str
    goal: str
    messages: list[dict[str, Any]]
    steps: int
    call: dict[str, Any]
    observations: dict[str, Any]
    proposal: dict[str, Any]
    proposal_hash: str
    decision: dict[str, Any]
    outcome: dict[str, Any]


class TicketGraph:
    def __init__(self, store, planner, job, stop):
        self.store, self.planner, self.job, self.stop = store, planner, job, stop

    def check_stop(self):
        if self.stop.is_set():
            raise AppError("server_stopping", "Server đang dừng; tiếp tục từ checkpoint sau.", 503)

    def plan(self, state):
        self.check_stop()
        step = state.get("steps", 0) + 1
        if step > MAX_STEPS:
            return {
                "outcome": {
                    "status": "limited",
                    "message": f"Đã chạm giới hạn {MAX_STEPS} lượt chọn tool; chưa cập nhật ticket hoặc đơn hàng.",
                }
            }
        key = f"plan:{step}"
        call = self.store.cached_event(self.job["id"], key)
        if call is None:
            call = self.planner.next(state, self.job["provider"])
            if call.get("name") not in TOOL_MODELS:
                raise AppError(
                    "tool_not_allowed", "Model yêu cầu tool ngoài danh sách cho phép; đã chặn.", 409
                )
            try:
                call["arguments"] = (
                    TOOL_MODELS[call["name"]].model_validate(call["arguments"]).model_dump()
                )
            except (ValidationError, KeyError, TypeError):
                raise AppError(
                    "tool_arguments", "Tham số tool sai schema; chưa thực hiện thao tác.", 409
                ) from None
            call = self.store.event(self.job["id"], key, "tool_call", call)
        message = {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "type": "function",
                    "function": {"name": call["name"], "arguments": call["arguments"]},
                }
            ],
        }
        return {"steps": step, "call": call, "messages": [*state["messages"], message]}

    def execute_tool(self, state):
        self.check_stop()
        call, observations = state["call"], dict(state.get("observations", {}))
        name, args = call["name"], call["arguments"]
        key = f"tool:{state['steps']}"
        cached = self.store.cached_event(self.job["id"], key)
        if cached is not None:
            output = cached["output"]
        else:
            if name == "get_ticket":
                ticket_data = self.store.ticket(self.job["owner"], self.job["ticket_id"])
                flags = detect_injection_signals(
                    ticket_data.get("title", ""), ticket_data.get("description", "")
                )
                output = {**ticket_data, "security_flags": flags}
            elif name == "lookup_order":
                output = self.store.order(self.job["owner"], args["order_id"])
            elif name == "get_team_capacity":
                output = self.store.teams(self.job["owner"])
            elif name == "check_sla_policy":
                sev = args["severity"]
                output = {"severity": sev, "citation_id": "sla-v1", **SLA_RULES[sev]}
            elif name == "list_recent_tickets":
                output = self.store.recent_tickets(self.job["owner"])
            elif name == "search_handbook":
                terms = set(re.findall(r"\w+", args["query"].casefold()))
                ranked = [
                    (
                        len(
                            terms
                            & set(
                                re.findall(r"\w+", (doc["keywords"] + " " + doc["text"]).casefold())
                            )
                        ),
                        doc,
                    )
                    for doc in HANDBOOK
                ]
                output = [
                    {key: doc[key] for key in ["id", "title", "version", "text"]}
                    for _, doc in sorted(ranked, key=lambda pair: (-pair[0], pair[1]["id"]))
                ][:4]
            elif name == "propose_assignment":
                output = prepare_proposal(args, observations, state["goal"])
            else:
                output = args
            output = self.store.event(
                self.job["id"], key, "tool_result", {"name": name, "output": output}
            )["output"]
        observations[name] = output
        update = {
            "observations": observations,
            "messages": [
                *state["messages"],
                {"role": "tool", "tool_name": name, "content": encode(output)},
            ],
        }
        if name == "propose_assignment":
            update.update(
                proposal=output, proposal_hash=self.store.save_proposal(self.job["id"], output)
            )
        if name == "stop_without_action":
            update["outcome"] = {"status": "stopped", "message": output["reason"]}
        return update

    def review(self, state):
        # Node sẽ chạy lại khi resume; không có hiệu ứng ghi trước interrupt.
        answer = interrupt({"proposal_hash": state["proposal_hash"], "proposal": state["proposal"]})
        if answer.get("proposal_hash") != state["proposal_hash"] or answer.get("decision") not in {
            "approve",
            "reject",
        }:
            raise AppError("invalid_approval", "Phê duyệt không khớp checkpoint.", 409)
        self.store.event(self.job["id"], "review", "decision", answer)
        if answer["decision"] == "reject":
            return {
                "decision": answer,
                "outcome": {
                    "status": "rejected",
                    "message": "Bạn đã từ chối đề xuất. Ticket và đơn hàng giữ nguyên chưa thay đổi.",
                },
            }
        return {"decision": answer}

    def apply(self, state):
        self.check_stop()
        receipt = self.store.apply(self.job["id"], state["proposal"], state["proposal_hash"])
        self.store.event(self.job["id"], "apply", "action_receipt", receipt)
        edited_msg = " (kèm chỉnh sửa của bạn)" if receipt.get("edited_by_human") else ""
        return {
            "outcome": {
                "status": "completed",
                "message": f"Đã thực thi trọn gói đề xuất đã duyệt{edited_msg}.",
                "receipt": receipt,
            }
        }

    def compile(self, checkpointer):
        graph = StateGraph(AgentState)
        graph.add_node("plan", self.plan)
        graph.add_node("tools", self.execute_tool)
        graph.add_node("review", self.review)
        graph.add_node("apply", self.apply)
        graph.add_edge(START, "plan")
        graph.add_conditional_edges("plan", lambda state: END if state.get("outcome") else "tools")
        graph.add_conditional_edges(
            "tools",
            lambda state: (
                END if state.get("outcome") else ("review" if state.get("proposal") else "plan")
            ),
        )
        graph.add_conditional_edges(
            "review", lambda state: END if state.get("outcome") else "apply"
        )
        graph.add_edge("apply", END)
        return graph.compile(checkpointer=checkpointer)
