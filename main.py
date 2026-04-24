from __future__ import annotations

import argparse
import json

from ai_multi_agent_task_automation_system.agents.executor import ExecutorAgent
from ai_multi_agent_task_automation_system.agents.planner import PlannerAgent
from ai_multi_agent_task_automation_system.agents.responder import ResponseAgent
from ai_multi_agent_task_automation_system.utils.logger import configure_logger, log_agent_step
from ai_multi_agent_task_automation_system.utils.models import WorkflowMemory, WorkflowResult


class MultiAgentTaskAutomationSystem:
    def __init__(self) -> None:
        self.logger = configure_logger("multi_agent_system.main")
        self.planner = PlannerAgent()
        self.executor = ExecutorAgent()
        self.responder = ResponseAgent()

    def run(self, query: str) -> WorkflowResult:
        log_agent_step(self.logger, "System", "start", query)
        memory = WorkflowMemory(query=query)

        plan = self.planner.create_plan(query, memory)
        self.executor.execute(plan, memory)
        result = self.responder.build_response(memory)

        log_agent_step(self.logger, "System", "completed", result.status)
        return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the AI Multi-Agent Task Automation System.")
    parser.add_argument(
        "--query",
        default="Find a restaurant and book a table tomorrow at 7 PM",
        help="Natural language automation request.",
    )
    args = parser.parse_args()

    system = MultiAgentTaskAutomationSystem()
    result = system.run(args.query)

    print("\n=== FINAL RESPONSE ===")
    print(result.final_response)
    print("\n=== STRUCTURED EXECUTION ===")
    print(json.dumps(result.model_dump(mode="json"), indent=2))


if __name__ == "__main__":
    main()

