from __future__ import annotations

from typing import Optional

from ai_multi_agent_task_automation_system.utils.llm import LLMGateway
from ai_multi_agent_task_automation_system.utils.logger import configure_logger, log_agent_step
from ai_multi_agent_task_automation_system.utils.models import WorkflowMemory, WorkflowResult


class ResponseAgent:
    def __init__(self, llm: Optional[LLMGateway] = None) -> None:
        self.llm = llm or LLMGateway()
        self.logger = configure_logger("multi_agent_system.responder")

    def build_response(self, memory: WorkflowMemory) -> WorkflowResult:
        log_agent_step(self.logger, "Responder", "compose_response", "Generating final answer from execution trace.")
        memory.add_log("responder", "compose_response", "Started final response synthesis")

        final_response = self.llm.generate_text(
            system_prompt=self._system_prompt(),
            user_prompt=self._build_user_prompt(memory),
            fallback=lambda: self._fallback_response(memory),
        )
        memory.final_response = final_response

        successful_steps = sum(1 for item in memory.tool_results if item.success)
        total_steps = len(memory.plan.steps) if memory.plan else 0
        status = "success" if successful_steps == total_steps else "partial_success"
        if successful_steps == 0:
            status = "failed"

        return WorkflowResult(
            status=status,
            query=memory.query,
            plan=memory.plan,
            tool_results=memory.tool_results,
            final_response=final_response,
            memory=memory.context,
            execution_log=memory.execution_log,
        )

    def _system_prompt(self) -> str:
        return (
            "You are the response agent in a production multi-agent automation system. "
            "Summarize what happened, mention any fallback behavior, and end with a user-friendly final outcome. "
            "Keep the answer operational and concise."
        )

    def _build_user_prompt(self, memory: WorkflowMemory) -> str:
        selected = memory.context.get("restaurant_details", {})
        booking = memory.context.get("booking", {})
        availability = memory.context.get("availability", {})
        return (
            f"Original query: {memory.query}\n"
            f"Selected restaurant: {selected}\n"
            f"Availability: {availability}\n"
            f"Booking: {booking}\n"
            f"Follow-up: {memory.context.get('followup', {})}\n"
            f"Execution log count: {len(memory.execution_log)}"
        )

    def _fallback_response(self, memory: WorkflowMemory) -> str:
        selected = memory.context.get("restaurant_details")
        booking = memory.context.get("booking")
        availability = memory.context.get("availability", {})

        if booking and selected:
            slot = booking["reservation_time"]
            fallback_note = ""
            if availability.get("fallback_used"):
                fallback_note = " The requested slot was unavailable, so the system booked the closest available alternative."
            return (
                f"I found {selected['name']} in {selected['city']} and completed the reservation for "
                f"{booking['customer_name']} at {slot}. Confirmation code: {booking['confirmation_code']}."
                f"{fallback_note}"
            )

        return "The system attempted the workflow, but it could not complete the booking end to end."

