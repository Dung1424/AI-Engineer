"""Planner scripted kiểm loop,không phải LLM thật."""

from report_flow.agent_demo import run_agent, ScriptedPlanner


def main():
    result = run_agent(ScriptedPlanner())
    print("Mode:", result["mode"], "; stop:", result["stop_reason"])
    print(
        "Turns/calls:",
        result["turns"],
        result["tool_calls"],
        "; facts total:",
        result["facts"]["total"],
    )
    limited = run_agent(ScriptedPlanner(), max_calls=1)
    print("Budget nhỏ:", limited["stop_reason"], "; facts:", limited["facts"])
    print("Loop không có quyền review/publish;model text không tự là facts.")


if __name__ == "__main__":
    main()
