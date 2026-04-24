from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from dateutil import parser as date_parser

from ai_multi_agent_task_automation_system.utils.llm import LLMGateway
from ai_multi_agent_task_automation_system.utils.logger import configure_logger, log_agent_step
from ai_multi_agent_task_automation_system.utils.models import ExecutionPlan, TaskStep, WorkflowMemory


class PlannerAgent:
    def __init__(self, llm: Optional[LLMGateway] = None) -> None:
        self.llm = llm or LLMGateway()
        self.logger = configure_logger("multi_agent_system.planner")

    def create_plan(self, query: str, memory: WorkflowMemory) -> ExecutionPlan:
        log_agent_step(self.logger, "Planner", "analyze_query", query)
        memory.add_log("planner", "analyze_query", query)

        fallback_plan = self._build_fallback_plan(query)
        plan_payload = self.llm.generate_json(
            system_prompt=self._system_prompt(),
            user_prompt=f"User query: {query}\nReference datetime: {datetime.utcnow().isoformat()}",
            fallback=lambda: fallback_plan.model_dump(),
        )

        try:
            plan = ExecutionPlan.model_validate(plan_payload)
        except Exception:
            plan = fallback_plan

        memory.plan = plan
        memory.remember("parsed_request", self._extract_request_context(query))
        memory.add_log("planner", "plan_created", f"{len(plan.steps)} steps prepared")
        return plan

    def _system_prompt(self) -> str:
        return (
            "You are a production planning agent for a multi-agent task automation system. "
            "Convert a user request into a compact JSON execution plan with objective, assumptions, and steps. "
            "Each step must contain: step_id, description, tool_name, parameters, expected_output, depends_on, max_retries, status. "
            "Use tool names only from this set: search_restaurants, retrieve_restaurant_data, check_availability, create_booking, schedule_followup."
        )

    def _build_fallback_plan(self, query: str) -> ExecutionPlan:
        request_context = self._extract_request_context(query)
        reservation_time = request_context["reservation_time"]
        party_size = request_context["party_size"]
        city = request_context.get("city")
        cuisine = request_context.get("cuisine")

        assumptions = [
            f"Default party size is {party_size}.",
            "The system will pick the highest-rated restaurant when the user does not name one explicitly.",
            "Restaurant search and booking are mocked to simulate real external integrations.",
        ]

        steps = [
            TaskStep(
                step_id="step_1",
                description="Search for candidate restaurants that match the request.",
                tool_name="search_restaurants",
                parameters={
                    "query": query,
                    "city": city,
                    "cuisine": cuisine,
                    "party_size": party_size,
                },
                expected_output="A ranked list of restaurants.",
            ),
            TaskStep(
                step_id="step_2",
                description="Retrieve detailed information for the best-matching restaurant.",
                tool_name="retrieve_restaurant_data",
                expected_output="Selected restaurant metadata and booking constraints.",
                depends_on=["step_1"],
            ),
            TaskStep(
                step_id="step_3",
                description="Check table availability for the requested time.",
                tool_name="check_availability",
                parameters={
                    "reservation_time": reservation_time,
                    "party_size": party_size,
                },
                expected_output="Availability status and alternative slots if unavailable.",
                depends_on=["step_2"],
                max_retries=2,
            ),
            TaskStep(
                step_id="step_4",
                description="Create a booking if an acceptable slot is available.",
                tool_name="create_booking",
                parameters={
                    "reservation_time": reservation_time,
                    "party_size": party_size,
                    "customer_name": request_context["customer_name"],
                },
                expected_output="Booking confirmation details.",
                depends_on=["step_3"],
                max_retries=2,
            ),
            TaskStep(
                step_id="step_5",
                description="Schedule a follow-up confirmation message.",
                tool_name="schedule_followup",
                parameters={
                    "channel": "email",
                    "send_at": (datetime.fromisoformat(reservation_time) - timedelta(hours=2)).isoformat(),
                },
                expected_output="Follow-up notification job metadata.",
                depends_on=["step_4"],
            ),
        ]
        return ExecutionPlan(
            objective="Fulfill the user's restaurant booking request through a coordinated multi-agent workflow.",
            user_query=query,
            assumptions=assumptions,
            steps=steps,
        )

    def _extract_request_context(self, query: str) -> Dict[str, Any]:
        lowered = query.lower()
        now = datetime.now()
        reservation_date = now

        if "tomorrow" in lowered:
            reservation_date = now + timedelta(days=1)
        elif "today" in lowered:
            reservation_date = now

        time_match = re.search(r"(\d{1,2}(?::\d{2})?\s*(?:am|pm))", lowered)
        if time_match:
            parsed_time = date_parser.parse(time_match.group(1))
            reservation_date = reservation_date.replace(hour=parsed_time.hour, minute=parsed_time.minute, second=0, microsecond=0)
        else:
            reservation_date = reservation_date.replace(hour=19, minute=0, second=0, microsecond=0)

        party_size_match = re.search(r"(?:for|table for|party of)\s+(\d+)", lowered)
        party_size = int(party_size_match.group(1)) if party_size_match else 2

        cuisine_keywords = ["indian", "japanese", "continental", "cafe", "multi-cuisine"]
        city_keywords = ["bengaluru", "bangalore", "mumbai", "delhi", "hyderabad"]

        cuisine = next((item.title() for item in cuisine_keywords if item in lowered), None)
        city = next((item.title().replace("Bangalore", "Bengaluru") for item in city_keywords if item in lowered), None)

        customer_name = "Guest User"
        return {
            "reservation_time": reservation_date.isoformat(),
            "party_size": party_size,
            "city": city,
            "cuisine": cuisine,
            "customer_name": customer_name,
        }

