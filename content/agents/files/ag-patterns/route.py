# 2.1 Workflow patterns
# Example "route" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Routing: a cheap classifier picks a category, each category has its own prompt and model.
ROUTES = {
    "refund": {"model": "large", "prompt": "Follow refunds.md. Ask before refunds over 2,000 rupees."},
    "tech": {"model": "large", "prompt": "Ask for the app version and steps to reproduce."},
    "general": {"model": "small", "prompt": "Answer briefly and kindly."},
}

def classify(text):                        # in real life: a small, fast model with a few examples
    t = text.lower()
    if any(w in t for w in ["refund", "money back", "broken", "return"]):
        return "refund"
    if any(w in t for w in ["crash", "error", "login", "upload"]):
        return "tech"
    return "general"

for msg in ["My order arrived broken, I want my money back", "The app crashes on upload", "What are your opening hours?"]:
    r = classify(msg)
    print(r.ljust(8), ROUTES[r]["model"].ljust(6), "|", ROUTES[r]["prompt"])
