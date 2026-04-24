from __future__ import annotations

from datetime import datetime
from time import sleep
from typing import Any, Callable, Dict, List

from ai_multi_agent_task_automation_system.tools.booking import (
    check_availability,
    create_booking,
    schedule_followup,
)
from ai_multi_agent_task_automation_system.tools.search import get_restaurant_details, search_restaurants
from ai_multi_agent_task_automation_system.utils.logger import configure_logger, log_agent_step, log_retry
from ai_multi_agent_task_automation_system.utils.models import ExecutionPlan, TaskStep, ToolExecutionResult, WorkflowMemory


class ExecutorAgent:
    def __init__(self) -> None:
        self.logger = configure_logger("multi_agent_system.executor")
        self.tool_registry: Dict[str, Callable[[Dict[str, Any], WorkflowMemory], Dict[str, Any]]] = {
            "search_restaurants": self._search_restaurants,
            "retrieve_restaurant_data": self._retrieve_restaurant_data,
            "check_availability": self._check_availability,
            "create_booking": self._create_booking,
            "schedule_followup": self._schedule_followup,
        }

    def execute(self, plan: ExecutionPlan, memory: WorkflowMemory) -> List[ToolExecutionResult]:
        results: List[ToolExecutionResult] = []

        for step in plan.steps:
            step.status = "running"
            memory.add_log("executor", "step_started", f"{step.step_id}:{step.tool_name}")
            log_agent_step(self.logger, "Executor", "step_started", f"{step.step_id} -> {step.tool_name}")

            if not self._dependencies_satisfied(step, memory):
                step.status = "skipped"
                detail = f"Skipped because dependencies were not completed: {step.depends_on}"
                memory.add_log("executor", "step_skipped", detail)
                continue

            result = self._execute_with_retry(step, memory)
            results.append(result)
            memory.add_result(result)
            step.status = "completed" if result.success else "failed"

            if not result.success:
                log_agent_step(self.logger, "Executor", "step_failed", f"{step.step_id} failed after retries", level=40)
                break

        return results

    def _execute_with_retry(self, step: TaskStep, memory: WorkflowMemory) -> ToolExecutionResult:
        last_error = None
        max_attempts = step.max_retries + 1

        for attempt in range(1, max_attempts + 1):
            started_at = datetime.utcnow()
            try:
                resolved_params = self._resolve_params(step, memory)
                log_agent_step(self.logger, "Executor", "tool_call", f"{step.tool_name} with {resolved_params}")
                output = self.tool_registry[step.tool_name](resolved_params, memory)
                completed_at = datetime.utcnow()
                memory.add_log("executor", "tool_succeeded", f"{step.tool_name} completed")
                return ToolExecutionResult(
                    step_id=step.step_id,
                    tool_name=step.tool_name,
                    success=True,
                    output=output,
                    started_at=started_at,
                    completed_at=completed_at,
                    attempts=attempt,
                )
            except Exception as exc:  # pragma: no cover - runtime safety path
                last_error = str(exc)
                completed_at = datetime.utcnow()
                log_retry(self.logger, "Executor", step.tool_name, attempt, max_attempts, last_error)
                memory.add_log("executor", "tool_retry", f"{step.tool_name} -> {last_error}")
                sleep(0.2)
                if attempt == max_attempts:
                    return ToolExecutionResult(
                        step_id=step.step_id,
                        tool_name=step.tool_name,
                        success=False,
                        error=last_error,
                        started_at=started_at,
                        completed_at=completed_at,
                        attempts=attempt,
                    )
        raise RuntimeError("Unreachable executor state.")

    def _dependencies_satisfied(self, step: TaskStep, memory: WorkflowMemory) -> bool:
        completed_steps = {result.step_id for result in memory.tool_results if result.success}
        return all(dependency in completed_steps for dependency in step.depends_on)

    def _resolve_params(self, step: TaskStep, memory: WorkflowMemory) -> Dict[str, Any]:
        params = dict(step.parameters)
        context = memory.context

        if step.tool_name == "retrieve_restaurant_data":
            params["restaurant_id"] = context["selected_restaurant"]["restaurant_id"]
        elif step.tool_name == "check_availability":
            params["restaurant"] = context["restaurant_details"]
        elif step.tool_name == "create_booking":
            params["restaurant"] = context["restaurant_details"]
            availability = context["availability"]
            params["reservation_time"] = availability.get("confirmed_slot") or availability.get("alternatives", [params["reservation_time"]])[0]
        elif step.tool_name == "schedule_followup":
            booking = context["booking"]
            params["booking_reference"] = booking["confirmation_code"]

        return params

    def _search_restaurants(self, params: Dict[str, Any], memory: WorkflowMemory) -> Dict[str, Any]:
        matches = search_restaurants(**params)
        if not matches:
            raise ValueError("No restaurants matched the request.")

        selected = matches[0]
        memory.remember("search_results", matches)
        memory.remember("selected_restaurant", selected)
        return {"matches": matches, "selected_restaurant": selected}

    def _retrieve_restaurant_data(self, params: Dict[str, Any], memory: WorkflowMemory) -> Dict[str, Any]:
        details = get_restaurant_details(params["restaurant_id"])
        memory.remember("restaurant_details", details)
        return details

    def _check_availability(self, params: Dict[str, Any], memory: WorkflowMemory) -> Dict[str, Any]:
        availability = check_availability(
            restaurant=params["restaurant"],
            reservation_time=params["reservation_time"],
            party_size=params["party_size"],
        )

        if not availability["is_available"]:
            alternatives = availability.get("alternatives", [])
            if not alternatives:
                raise ValueError(availability["reason"])
            availability["confirmed_slot"] = alternatives[0]
            availability["fallback_used"] = True
        else:
            availability["fallback_used"] = False

        memory.remember("availability", availability)
        return availability

    def _create_booking(self, params: Dict[str, Any], memory: WorkflowMemory) -> Dict[str, Any]:
        booking = create_booking(
            restaurant=params["restaurant"],
            reservation_time=params["reservation_time"],
            party_size=params["party_size"],
            customer_name=params["customer_name"],
        )
        memory.remember("booking", booking)
        return booking

    def _schedule_followup(self, params: Dict[str, Any], memory: WorkflowMemory) -> Dict[str, Any]:
        followup = schedule_followup(
            booking_reference=params["booking_reference"],
            send_at=params["send_at"],
            channel=params["channel"],
        )
        memory.remember("followup", followup)
        return followup

