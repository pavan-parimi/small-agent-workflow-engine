import asyncio
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from app.models import Graph, State, Run, CreateGraphRequest, RunGraphRequest
from app.engine import execute_workflow
from app.tools import tool_registry
from typing import Dict

app = FastAPI(title="Small Agent Workflow Engine")

# In-memory storage
graphs: Dict[str, Graph] = {}
runs: Dict[str, Run] = {}

@app.post("/graph/create")
def create_graph(request: CreateGraphRequest):
    """Create a new graph. Data should have 'nodes' as dict of node_name: tool_name, 'edges' as dict, 'start_node'."""
    try:
        nodes = {}
        for node_name, tool_name in request.nodes.items():
            if tool_name not in tool_registry:
                raise HTTPException(status_code=400, detail=f"Tool '{tool_name}' not registered")
            nodes[node_name] = tool_registry[tool_name]

        graph = Graph(
            nodes=nodes,
            edges=request.edges,
            start_node=request.start_node,
            loop_condition=request.loop_condition
        )
        graphs[graph.graph_id] = graph
        return {"graph_id": graph.graph_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to create graph: {e!r}")

@app.post("/graph/run")
def run_graph(request: RunGraphRequest):
    """Run a graph with initial state."""
    if request.graph_id not in graphs:
        raise HTTPException(status_code=404, detail="Graph not found")

    try:
        graph = graphs[request.graph_id]
        state_data = request.resolved_state()
        if not state_data:
            raise HTTPException(status_code=400, detail="State payload is required")

        state = State(**state_data)
        final_state, log = execute_workflow(graph, state)

        run = Run(graph_id=request.graph_id, state=final_state, log=log, status="completed")
        runs[run.run_id] = run

        return {
            "run_id": run.run_id,
            "final_state": final_state.model_dump(),
            "log": log
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to run graph: {e!r}")


@app.websocket("/ws/run")
async def websocket_run(websocket: WebSocket):
    """
    Start a workflow run and stream log events over WebSocket.
    Expected first message:
    {
        "graph_id": "...",
        "state": { ... }   # or include state fields at top-level for backward compatibility
    }
    """
    await websocket.accept()
    worker_task = None
    try:
        init_payload = await websocket.receive_json()
        request = RunGraphRequest(**init_payload)

        if request.graph_id not in graphs:
            await websocket.send_json({"type": "error", "detail": "Graph not found"})
            return

        state_data = request.resolved_state()
        if not state_data:
            await websocket.send_json({"type": "error", "detail": "State payload is required"})
            return

        graph = graphs[request.graph_id]
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[str] = asyncio.Queue()

        def on_log(message: str) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, message)

        async def run_workflow():
            state = State(**state_data)
            final_state, log = await asyncio.to_thread(execute_workflow, graph, state, on_log)
            return final_state, log

        worker_task = asyncio.create_task(run_workflow())

        while True:
            if worker_task.done():
                # Flush remaining logs
                while not queue.empty():
                    msg = await queue.get()
                    await websocket.send_json({"type": "log", "message": msg})
                final_state, log = worker_task.result()
                await websocket.send_json(
                    {"type": "final_state", "state": final_state.model_dump(), "log": log}
                )
                break

            try:
                msg = await asyncio.wait_for(queue.get(), timeout=0.2)
                await websocket.send_json({"type": "log", "message": msg})
            except asyncio.TimeoutError:
                continue

    except WebSocketDisconnect:
        if worker_task:
            worker_task.cancel()
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "detail": str(e)})
        except Exception:
            pass
    finally:
        await websocket.close()

@app.get("/graph/state/{run_id}")
def get_run_state(run_id: str):
    """Get the state of a run."""
    if run_id not in runs:
        raise HTTPException(status_code=404, detail="Run not found")
    run = runs[run_id]
    return {
        "run_id": run.run_id,
        "state": run.state.model_dump(),
        "log": run.log,
        "status": run.status
    }
