# 2.2 Agent frameworks
# Example "handoff" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Handoffs: a triage agent passes the conversation to the right specialist
AGENTS = {
    "billing": ["bill", "refund", "charge", "payment"],
    "tech": ["error", "crash", "login", "password"],
    "orders": ["delivery", "order", "track", "parcel"],
}

def triage(message):
    words = message.lower().replace("?", "").split()
    scores = {name: sum(w in words for w in keys) for name, keys in AGENTS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "triage keeps it"

for m in ["Where is my parcel? I want to track the order",
          "I see an error after login",
          "Why was I charged twice on my bill?",
          "Hello there"]:
    print(f"{m:45s} -> {triage(m)}")
