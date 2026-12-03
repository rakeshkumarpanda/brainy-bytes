# 2.2 Agent frameworks
# Example "resume" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Pause for a human, save the state, and resume later: what checkpointers and interrupts do
import json

saved = {}                                     # stands in for a database of checkpoints

def step_one(thread, state):
    state["decision"] = None
    if state["amount"] > 2000:
        saved[thread] = json.dumps(state)      # save and stop: wait for a person
        return "paused for approval"
    state["decision"] = "approved"
    return state

def resume(thread, human_says):
    state = json.loads(saved.pop(thread))      # load exactly where we stopped
    state["decision"] = "approved by human" if human_says == "yes" else "declined by human"
    return state

print(step_one("order-77", {"amount": 8000}))
print("saved checkpoints:", list(saved))
print(resume("order-77", "yes"))
