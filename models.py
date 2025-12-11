from pydantic import BaseModel, ConfigDict
from typing import Dict, Any, List, Callable, Union, Optional
from uuid import uuid4

class State(BaseModel):
    """Shared mutable workflow state."""

    model_config = ConfigDict(extra="allow")

class CreateGraphRequest(BaseModel):
    nodes: Dict[str, str]  # node_name: tool_name
    edges: Dict[str, Optional[Union[str, Dict[str, str]]]]  # node -> next_node or {condition: next_node}
    start_node: str
    loop_condition: Optional[str] = None  # node to loop until condition in state is met

class RunGraphRequest(BaseModel):
    """Request body for running a graph."""

    model_config = ConfigDict(extra="allow")

    graph_id: str
    state: Optional[Dict[str, Any]] = None

    def resolved_state(self) -> Dict[str, Any]:
        """
        Prefer explicit state if provided; otherwise, fall back to any extra
        fields supplied at the top level for backward compatibility.
        """
        if self.state is not None:
            return self.state
        extras = getattr(self, "__pydantic_extra__", None) or {}
        return extras

class Graph(BaseModel):
    """Executable workflow graph definition."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    graph_id: Optional[str] = None
    nodes: Dict[str, Callable[[State], State]]  # Node functions
    edges: Dict[str, Optional[Union[str, Dict[str, str]]]]  # node -> next_node or {condition: next_node}
    start_node: str
    loop_condition: Optional[str] = None  # node to loop until condition in state is met

    def __init__(self, **data):
        super().__init__(**data)
        if self.graph_id is None:
            self.graph_id = str(uuid4())

class Run(BaseModel):
    """Track a single workflow run."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    run_id: Optional[str] = None
    graph_id: str
    state: State
    log: List[str] = []
    status: str = "running"  # running, completed, failed

    def __init__(self, **data):
        super().__init__(**data)
        if self.run_id is None:
            self.run_id = str(uuid4())
