from fastapi import FastAPI

from ai_multi_agent_task_automation_system.main import MultiAgentTaskAutomationSystem
from ai_multi_agent_task_automation_system.utils.models import RunRequest, WorkflowResult


app = FastAPI(title="AI Multi-Agent Task Automation System", version="1.0.0")
system = MultiAgentTaskAutomationSystem()


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}


@app.post("/run", response_model=WorkflowResult)
def run_workflow(request: RunRequest) -> WorkflowResult:
    return system.run(request.query)

