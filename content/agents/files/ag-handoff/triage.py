# 1.3 Handoffs and agents as tools
# Example "triage" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A handoff in miniature: the active agent changes, and the conversation moves with it.
AGENTS = {
    "triage":  {"handles": [], "hands_to": ["billing", "tech"]},
    "billing": {"handles": ["charge", "refund", "invoice"], "hands_to": ["triage"]},
    "tech":    {"handles": ["crash", "login", "error"], "hands_to": ["triage"]},
}

def pick(message):
    words = message.lower().split()
    for name, a in AGENTS.items():
        if any(w.strip(".,!?") in a["handles"] for w in words):
            return name
    return None

history = []
active = "triage"
for msg in ["Hi there", "I got a double charge on order 4521", "Also the app shows an error"]:
    history.append(("customer", msg))
    target = pick(msg)
    if target and target != active and target in AGENTS[active]["hands_to"] + AGENTS["triage"]["hands_to"]:
        print(f"{active} -> transfer_to_{target}")
        active = target
    print(f"  {active} answers: {msg[:30]}")
print("history kept:", len(history), "messages")
