# AI Multi-Agent Task Automation System

Production-style Python project that demonstrates agentic workflows, tool usage, multi-step execution, retry handling, logging, and API exposure using FastAPI.

## Project Description

This system accepts a natural language user request, decomposes it into executable steps, routes those steps through specialized agents, calls mock tools that simulate external services, and produces both a structured execution trace and a user-facing final response.

The project is intentionally interview-ready:

- modular Python design
- clear agent boundaries
- observable execution logs
- stateful memory between agents
- API-ready deployment structure
- runnable even without a live API key through deterministic fallbacks

## Architecture

```mermaid
flowchart LR
    U["User Input"] --> P["Planner Agent"]
    P --> E["Executor Agent"]
    E --> T["Tool Layer"]
    T --> E
    E --> R["Response Agent"]
    R --> O["Final Response"]
```

## Agent Responsibilities

### 1. Planner Agent

- interprets the user query
- extracts booking context such as time, city, cuisine, and party size
- creates a structured execution plan

### 2. Executor Agent

- executes each plan step in order
- routes actions to the correct tool
- performs retry logic
- stores tool outputs in workflow memory

### 3. Tool Layer

The tool layer simulates production integrations through deterministic functions:

- restaurant search
- restaurant data retrieval
- availability checking
- booking simulation
- follow-up scheduling

### 4. Response Agent

- reads memory and execution logs
- combines tool results into a final answer
- returns both user-facing and machine-readable output

## Folder Structure

```text
ai_multi_agent_task_automation_system/
├── README.md
├── main.py
├── requirements.txt
├── agents/
│   ├── executor.py
│   ├── planner.py
│   └── responder.py
├── api/
│   └── app.py
├── tools/
│   ├── booking.py
│   └── search.py
└── utils/
    ├── llm.py
    ├── logger.py
    └── models.py
```

## Core Features

- Natural language task decomposition
- Multi-agent coordination
- Tool calling and function execution
- Basic memory and state tracking
- Retry and fallback behavior
- Structured logs for each workflow step
- FastAPI endpoint for external access

## LLM Support

The project uses OpenAI by default through the Python SDK. If `OPENAI_API_KEY` is available, the planner and response agent call the model through the Responses API. If no API key is configured, the system still runs using deterministic local fallbacks for planning and response synthesis.

This keeps the project easy to demo while still showing how a real production integration would work.

Reference:
- OpenAI recommends the Responses API for new projects and documents function/tool calling flows here: [Text generation](https://platform.openai.com/docs/guides/text?api-mode=chat&lang=python)
- Tool calling flow and Python examples: [Function calling](https://platform.openai.com/docs/guides/function-calling?api-mode=responses&lang=python)
- Current model selection overview: [Models](https://developers.openai.com/api/docs/models)

## How to Run

### 1. Install dependencies

```bash
pip install -r ai_multi_agent_task_automation_system/requirements.txt
```

### 2. Optional: configure OpenAI

```bash
set OPENAI_API_KEY=your_key_here
set OPENAI_MODEL=gpt-5.4-mini
```

### 3. Run the CLI workflow

```bash
python -m ai_multi_agent_task_automation_system.main --query "Find a restaurant and book a table tomorrow at 7 PM"
```

### 4. Run the FastAPI server

```bash
uvicorn ai_multi_agent_task_automation_system.api.app:app --reload
```

### 5. Call the API

```bash
curl -X POST http://127.0.0.1:8000/run ^
  -H "Content-Type: application/json" ^
  -d "{\"query\": \"Find a restaurant and book a table tomorrow at 7 PM\"}"
```

## Example Input

```text
Find a restaurant and book a table tomorrow at 7 PM
```

## Example Output Summary

```text
I found The Table House in Bengaluru and completed the reservation for Guest User at 2026-04-25T19:00:00. Confirmation code: BOOK-XXXXXXX.
```

The API and CLI also return the full structured execution trace, including:

- generated plan
- tool outputs
- memory snapshot
- step-by-step logs

## Production-Oriented Design Notes

- Agents are modular and independently testable.
- The executor owns retry logic and dependency handling.
- Tools are isolated from LLM logic for cleaner boundaries.
- Memory acts as a shared state layer across the workflow.
- The LLM adapter supports real model usage with safe fallback behavior.

## Suggested Extensions

- replace mock tools with real restaurant and calendar APIs
- add Redis or database-backed memory
- support multiple provider adapters such as Anthropic
- add authentication and rate limiting to the FastAPI service
- persist workflow traces for observability dashboards
