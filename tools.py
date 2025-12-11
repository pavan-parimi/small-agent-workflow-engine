from app.models import State
from typing import List, Dict, Any
import ast

# Tool Registry: Dict of tool functions
tool_registry = {}

def register_tool(name: str, func):
    """Register a tool function."""
    tool_registry[name] = func

# Sample tools for Code Review Mini-Agent

def extract_functions(state: State) -> State:
    """Extract functions from code."""
    code = getattr(state, 'code', '')
    current_score = getattr(state, 'quality_score', 0)
    try:
        tree = ast.parse(code)
        functions = [node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        state.functions = functions
        state.quality_score = current_score  # Preserve existing score across loops
    except Exception:
        state.functions = []
        state.quality_score = current_score
    return state

def check_complexity(state: State) -> State:
    """Check complexity of functions."""
    functions = getattr(state, 'functions', [])
    # Simple complexity: number of functions
    complexity = len(functions)
    state.complexity = complexity
    state.quality_score += max(0, 10 - complexity)  # Higher score for fewer functions
    return state

def detect_issues(state: State) -> State:
    """Detect basic issues in code."""
    code = getattr(state, 'code', '')
    issues = []
    if 'print(' in code:
        issues.append("Uses print statements")
    if len(code.split('\n')) > 50:
        issues.append("Code is too long")
    state.issues = issues
    state.quality_score += max(0, 10 - len(issues) * 2)
    return state

def suggest_improvements(state: State) -> State:
    """Suggest improvements based on issues."""
    issues = getattr(state, 'issues', [])
    suggestions = []
    for issue in issues:
        if "print" in issue:
            suggestions.append("Replace print with logging")
        if "long" in issue:
            suggestions.append("Break into smaller functions")
    state.suggestions = suggestions
    state.quality_score += len(suggestions) * 5  # Bonus for suggestions
    return state

# Register tools
register_tool('extract_functions', extract_functions)
register_tool('check_complexity', check_complexity)
register_tool('detect_issues', detect_issues)
register_tool('suggest_improvements', suggest_improvements)
