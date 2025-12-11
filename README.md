# Small Agent Workflow Engine

A simple workflow engine inspired by LangGraph, built with FastAPI. It supports defining workflows as graphs of nodes (functions) with shared state, edges for flow control, basic branching, and looping.

## Features

- **Nodes**: Python functions that modify a shared state (dict-like).
- **State**: Pydantic model allowing arbitrary fields for flexibility.
- **Edges**: Define next nodes or conditional branching.
- **Looping**: Repeat nodes until a condition is met.
- **Tool Registry**: Pre-registered functions for nodes to call.
- **FastAPI Endpoints**: Create graphs, run workflows, and query run states.

## Sample Workflow: Code Review Mini-Agent

1. Extract functions from code
2. Check complexity
3. Detect basic issues
4. Suggest improvements
5. Loop until quality_score >= 80

## Setup

1. Install dependencies:

   py -3 -m pip install -r requirements.txt

2. Run the app:

   py -3 -m uvicorn app.main:app --reload

3. Access API docs at `http://localhost:8000/docs`

## Usage

### Create a Graph

POST `/graph/create`

Body:
```json
{
  "nodes": {
    "extract_functions": "extract_functions",
    "check_complexity": "check_complexity",
    "detect_issues": "detect_issues",
    "suggest_improvements": "suggest_improvements"
  },
  "edges": {
    "extract_functions": "check_complexity",
    "check_complexity": "detect_issues",
    "detect_issues": "suggest_improvements",
    "suggest_improvements": null
  },
  "start_node": "extract_functions",
  "loop_condition": "extract_functions"
}
```

Response: `{"graph_id": "uuid"}`

### Run a Workflow

POST `/graph/run`

Body:
```json
{
  "graph_id": "uuid",
  "state": {
    "code": "def foo(): print('hello')",
    "threshold": 80
  }
}
```

Response:
```json
{
  "run_id": "uuid",
  "final_state": {...},
  "log": [...]
}
```

### Get Run State

GET `/graph/state/{run_id}`

Note: `run_id` is returned by `/graph/run`. Because storage is in-memory, you must call `/graph/run` in the same server session before fetching state; restarting the server clears runs.

### Stream Logs via WebSocket (optional)

- Endpoint: `ws://localhost:8000/ws/run`
- Send once after connect:
```json
{
  "graph_id": "<graph_id>",
  "state": {
    "code": "def foo(): print('hello')",
    "threshold": 80
  }
}
```
- Messages received:
  - `{"type": "log", "message": "..."}` streaming as nodes execute
  - `{"type": "final_state", "state": {...}, "log": [...]}` when complete
*** End Patch

Response:
```json
{
  "run_id": "uuid",
  "state": {...},
  "log": [...],
  "status": "completed"
}
```

## What the Engine Supports

- Linear workflows
- Basic conditional branching (via edge dicts)
- Looping based on state conditions
- In-memory storage (graphs and runs)
- Tool registry for reusable functions

## Improvements for More Time

- Persistent storage (SQLite/Postgres)
- Async execution for long-running nodes
- WebSocket streaming for real-time logs
- More advanced branching (multiple conditions)
- Graph visualization
- Error handling and retries
- Authentication and rate limiting
