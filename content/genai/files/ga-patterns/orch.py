# 1.2 Workflow patterns: chain, route, parallel, orchestrate, evaluate
# Example "orch" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Orchestrator and workers: a planner splits the job at run time, workers do one piece each
def plan(task):                         # stand in for an orchestrator model call
    files = ["login.py", "cart.py", "report.py"]
    return [f"update the old API call in {f}" for f in files if f != "report.py" or "all" in task]

def worker(subtask):                    # stand in for a worker model call with focused context
    return f"done: {subtask}"

task = "update all files that use the old payment API"
subtasks = plan(task)
print("plan:", subtasks)
results = [worker(s) for s in subtasks]  # often run in parallel
print("synthesis:", "; ".join(results))
