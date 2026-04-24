from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


StepStatus = Literal["pending", "running", "completed", "failed", "skipped"]


class TaskStep(BaseModel):
    step_id: str
    description: str
    tool_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    expected_output: str
    depends_on: List[str] = Field(default_factory=list)
    max_retries: int = 2
    status: StepStatus = "pending"


class ExecutionPlan(BaseModel):
    objective: str
    user_query: str
    assumptions: List[str] = Field(default_factory=list)
    steps: List[TaskStep]


class ToolExecutionResult(BaseModel):
    step_id: str
    tool_name: str
    success: bool
    output: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    started_at: datetime
    completed_at: datetime
    attempts: int = 1


class AgentLogEntry(BaseModel):
    timestamp: datetime
    agent: str
    action: str
    detail: str


class WorkflowMemory(BaseModel):
    query: str
    plan: Optional[ExecutionPlan] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    tool_results: List[ToolExecutionResult] = Field(default_factory=list)
    execution_log: List[AgentLogEntry] = Field(default_factory=list)
    final_response: Optional[str] = None

    def remember(self, key: str, value: Any) -> None:
        self.context[key] = value

    def add_result(self, result: ToolExecutionResult) -> None:
        self.tool_results.append(result)

    def add_log(self, agent: str, action: str, detail: str) -> None:
        self.execution_log.append(
            AgentLogEntry(timestamp=datetime.utcnow(), agent=agent, action=action, detail=detail)
        )


class WorkflowResult(BaseModel):
    status: Literal["success", "partial_success", "failed"]
    query: str
    plan: ExecutionPlan
    tool_results: List[ToolExecutionResult]
    final_response: str
    memory: Dict[str, Any]
    execution_log: List[AgentLogEntry]


class RunRequest(BaseModel):
    query: str = Field(..., min_length=3, description="Natural language task request.")

