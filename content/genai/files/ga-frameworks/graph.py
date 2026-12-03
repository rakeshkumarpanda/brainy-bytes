# 2.2 Agent frameworks
# Example "graph" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny state graph engine: nodes update a shared state, edges pick the next node
def classify(s):     return {"kind": "refund" if "refund" in s["text"] else "question"}
def check_refund(s): return {"decision": "approved" if s["amount"] <= 2000 else "ask a human"}
def write_reply(s):  return {"reply": f"Your {s['kind']} is handled: {s.get('decision', 'answered')}"}

NODES = {"classify": classify, "check_refund": check_refund, "write_reply": write_reply}
EDGES = {"classify": lambda s: "check_refund" if s["kind"] == "refund" else "write_reply",
         "check_refund": lambda s: "write_reply",
         "write_reply": lambda s: "END"}

def run_graph(state, node="classify"):
    while node != "END":
        state.update(NODES[node](state))       # the node returns only what it changes
        print(f"{node:13s} -> {state}")
        node = EDGES[node](state)
    return state

run_graph({"text": "I want a refund for my shoes", "amount": 1500})
