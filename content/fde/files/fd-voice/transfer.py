# 3.9 Voice agents and realtime systems
# Example "transfer" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A warm transfer: the voice agent hands the call to a person with a short context packet,
# so the caller never has to repeat themselves. The packet appears on the agent desktop.
import json

call = {
    "call_id": "c-2041", "caller_verified": True, "language": "en",
    "intent": "change delivery date", "order": "A-7781",
    "turns": ["wants Friday delivery", "office address", "asked twice for a human"],
    "sentiment": "frustrated", "agent_attempts": 2,
}

def should_transfer(c):
    reasons = []
    if "asked twice for a human" in c["turns"]:
        reasons.append("caller asked for a person")
    if c["agent_attempts"] >= 2:
        reasons.append("two failed attempts")
    if not c["caller_verified"]:
        reasons.append("identity not verified")
    return reasons

reasons = should_transfer(call)
if reasons:
    packet = {
        "call_id": call["call_id"], "queue": "deliveries",
        "summary": f"Caller wants order {call['order']} delivered Friday to the office address.",
        "verified": call["caller_verified"], "why_transferred": reasons,
        "say_first": "Hello, I can see you want your delivery moved to Friday. Let me sort that for you.",
    }
    print("warm transfer to the deliveries queue")
    print(json.dumps(packet, indent=2))
