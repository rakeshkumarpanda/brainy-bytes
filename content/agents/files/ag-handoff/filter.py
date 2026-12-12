# 1.3 Handoffs and agents as tools
# Example "filter" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A history filter: the next agent gets the customer's words, not the last agent's internal tool calls.
history = [
    {"role": "user", "text": "I was charged twice for order 4521"},
    {"role": "tool_call", "text": "lookup_customer(id=88)"},
    {"role": "tool_result", "text": "{name: Asha, plan: gold, notes: ...}"},
    {"role": "assistant", "text": "Let me pass you to billing."},
    {"role": "tool_call", "text": "transfer_to_billing_agent()"},
]

def remove_tools(items):
    return [h for h in items if h["role"] in ("user", "assistant")]

kept = remove_tools(history)
print("before:", len(history), "items | after:", len(kept), "items")
for h in kept:
    print(" ", h["role"], "->", h["text"])
