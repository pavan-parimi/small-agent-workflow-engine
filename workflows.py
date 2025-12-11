from app.models import Graph
from app.tools import tool_registry

def get_code_review_workflow():
    """Return the sample Code Review Mini-Agent workflow graph."""
    nodes = {
        'extract_functions': tool_registry['extract_functions'],
        'check_complexity': tool_registry['check_complexity'],
        'detect_issues': tool_registry['detect_issues'],
        'suggest_improvements': tool_registry['suggest_improvements']
    }

    edges = {
        'extract_functions': 'check_complexity',
        'check_complexity': 'detect_issues',
        'detect_issues': 'suggest_improvements',
        'suggest_improvements': None  # End, but loop handled in engine
    }

    return Graph(
        nodes=nodes,
        edges=edges,
        start_node='extract_functions',
        loop_condition='extract_functions'  # Loop back if quality_score < threshold
    )
