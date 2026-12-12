# 1.3 Workflow or agent: choosing the simplest design
# Example "cost" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Cost and speed: a fixed workflow against an agent on the same job
calls_workflow, calls_agent = 3, 9             # the agent explores, retries and checks
cost_per_call, seconds_per_call = 0.006, 2.5
for name, calls in (("workflow", calls_workflow), ("agent", calls_agent)):
    print(f"{name:8}: {calls} calls, {calls * cost_per_call:.3f} dollars, {calls * seconds_per_call:.1f} seconds")
print("the agent is worth it only if it solves cases the workflow cannot")
