from app.models import Graph, State
from typing import List, Optional, Callable

def evaluate_condition(condition: str, state: State) -> bool:
    """Evaluate a simple condition string against the state."""
    # Simple eval for conditions like "quality_score >= 80"
    # Replace state keys with their values
    for key, value in state.model_dump().items():
        if key in condition:
            condition = condition.replace(key, str(value))
    try:
        return eval(condition)
    except Exception:
        return False

def execute_workflow(
    graph: Graph,
    initial_state: State,
    on_log: Optional[Callable[[str], None]] = None,
    max_steps: int = 100,
) -> (State, List[str]):
    """Execute the workflow and return final state and log."""
    state = initial_state.copy()
    log: List[str] = []
    current_node = graph.start_node
    steps = 0

    def emit(message: str) -> None:
        log.append(message)
        if on_log:
            try:
                on_log(message)
            except Exception:
                # Avoid breaking execution if streaming fails
                pass

    while current_node:
        if steps >= max_steps:
            emit("Reached maximum step limit; stopping to avoid infinite loop.")
            break

        steps += 1
        emit(f"Executing node: {current_node}")
        if current_node not in graph.nodes:
            emit(f"Error: Node {current_node} not found")
            break

        # Run the node function
        try:
            state = graph.nodes[current_node](state)
            emit(f"Node {current_node} completed")
        except Exception as e:
            emit(f"Error in node {current_node}: {str(e)}")
            break

        # Determine next node
        edge = graph.edges.get(current_node)
        next_node: Optional[str] = None

        if isinstance(edge, str):
            next_node = edge
        elif isinstance(edge, dict):
            # Branching: evaluate conditions
            for cond, candidate in edge.items():
                if evaluate_condition(cond, state):
                    next_node = candidate
                    break
        # If edge is None or no conditions matched, next_node stays None

        # Handle looping if a loop_condition is set and we are at a terminal step
        if next_node is None and graph.loop_condition:
            quality_score = getattr(state, "quality_score", None)
            threshold = getattr(state, "threshold", None)
            if quality_score is not None and threshold is not None and quality_score < threshold:
                next_node = graph.loop_condition
                emit(
                    f"Looping back to {graph.loop_condition} "
                    f"(quality_score={quality_score} < threshold={threshold})"
                )

        current_node = next_node

    emit("Workflow execution completed")
    return state, log
