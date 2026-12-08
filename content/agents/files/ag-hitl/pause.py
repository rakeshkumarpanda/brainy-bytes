# 2.2 Humans in the loop
# Example "pause" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Pause and resume: save the agent's state when it needs approval, and continue later from exactly there.
import json

def agent_step(state, decision=None):
    if state["next"] == "issue_refund" and decision is None:
        state["waiting"] = {"action": "issue_refund", "amount": state["amount"]}
        return state, "paused for approval"
    if decision is not None:
        state.pop("waiting", None)
        if decision["action"] == "reject":
            state["next"] = "send_apology"
            return state, "rejected: " + decision["reason"]
        state["amount"] = decision.get("amount", state["amount"])
        state["next"] = "send_email"
        return state, "refunded " + str(state["amount"]) + " rupees"
    return state, "nothing to do"

state = {"ticket": 4521, "amount": 2400, "next": "issue_refund"}
state, msg = agent_step(state)
print(msg)
saved = json.dumps(state)                    # the checkpoint: could sit in a database for hours
print("checkpoint:", saved)

later = json.loads(saved)                    # a reviewer answers, maybe on another machine
later, msg = agent_step(later, {"action": "approve", "amount": 1200})
print(msg, "| next:", later["next"])
