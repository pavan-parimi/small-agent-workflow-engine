from app.workflows import get_code_review_workflow
from app.engine import execute_workflow
from app.models import State

# Get the sample workflow
graph = get_code_review_workflow()

# Initial state with sample code
initial_state = State(code="def foo(): print('hello')\ndef bar(x, y): return x + y", threshold=80)

# Execute the workflow
final_state, log = execute_workflow(graph, initial_state)

print("Final State:")
print(final_state.model_dump())
print("\nExecution Log:")
for entry in log:
    print(entry)
