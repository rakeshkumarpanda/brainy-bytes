# 5.6 Debugging and incidents at a customer site
# Example "killswitch" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A kill switch: one flag, owned by the customer, turns the AI step off and sends work back to the old process
FLAGS = {"ai_triage_kill": False}        # in real life read from the flag service on every request, with a short cache
MANUAL_QUEUE = []

def fake_llm(ticket):
    return {"category": "refund" if "refund" in ticket.lower() else "other", "draft": "Thank you for your message."}

def triage(ticket):
    if FLAGS["ai_triage_kill"]:
        MANUAL_QUEUE.append(ticket)          # the process the team used before the AI: a person sorts it
        return "sent to the manual queue"
    try:
        result = fake_llm(ticket)
    except Exception:
        MANUAL_QUEUE.append(ticket)          # fail safe: any model error falls back to the old process too
        return "model error, sent to the manual queue"
    return f"AI suggests {result['category']}, a person approves the reply"

print(triage("I want a refund for order 12"))
FLAGS["ai_triage_kill"] = True               # the customer's on call flips it during an incident
print(triage("Please refund me twice"))
print(triage("Where is my parcel"))
print("manual queue:", MANUAL_QUEUE)
