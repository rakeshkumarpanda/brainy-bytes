# 1.2 Workflow patterns: chain, route, parallel, orchestrate, evaluate
# Example "route" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Routing: a cheap classifier sends each request to a specialised handler
def classify(msg):                      # in real systems: a small, fast model or a trained classifier
    m = msg.lower()
    if any(w in m for w in ["refund", "charged", "invoice", "payment"]):
        return "billing"
    if any(w in m for w in ["crash", "error", "login", "slow"]):
        return "technical"
    return "general"

HANDLERS = {
    "billing":   lambda m: "billing prompt + payment tools (careful, strong model)",
    "technical": lambda m: "technical prompt + log search tool",
    "general":   lambda m: "general FAQ prompt (cheap, fast model)",
}
for msg in ["I was charged twice", "App crashes at login", "Do you ship to Goa?"]:
    label = classify(msg)
    print(f"{msg:22s} -> {label:9s} -> {HANDLERS[label](msg)}")
