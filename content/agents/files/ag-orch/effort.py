# 1.2 Orchestrators and workers
# Example "effort" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Scale the effort to the question. These bands come from Anthropic's research system prompts.
def effort(kind):
    if kind == "fact":
        return {"helpers": 0, "tool_calls": "3 to 10", "why": "one agent is enough"}
    if kind == "compare":
        return {"helpers": "2 to 4", "tool_calls": "10 to 15 each", "why": "one helper per option"}
    return {"helpers": "more than 10", "tool_calls": "many", "why": "clear split of duties"}

for q, kind in [("Capital of Bhutan?", "fact"),
                ("Compare 3 phones for a parent", "compare"),
                ("Map every EV maker in India and their supply chains", "deep")]:
    e = effort(kind)
    print(f"{q[:45]:<46} helpers: {e['helpers']}, calls: {e['tool_calls']}")
