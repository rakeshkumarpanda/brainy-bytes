# 3.1 Rapid prototyping on customer data
# Example "swap" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# One interface for the model. The demo can run on the stub with no network,
# and the real client drops in later without touching the screen code.
class StubModel:
    name = "stub"
    def answer(self, question, rows):
        if not rows:
            return "No open claims for this team."
        top = max(rows, key=lambda r: r[1])
        return f"Claim {top[0]} has been open {top[1]} days. Call the customer today."

class RealModel:
    name = "provider-x"   # in the real build this calls the customer approved model
    def __init__(self, online):
        self.online = online
    def answer(self, question, rows):
        if not self.online:
            raise ConnectionError("model endpoint not reachable")
        return "(real model answer here)"

def pick_model(mode, online):
    return StubModel() if mode == "stub" else RealModel(online)

def ask(model, question, rows):
    try:
        return model.name, model.answer(question, rows)
    except ConnectionError:
        return "stub (fallback)", StubModel().answer(question, rows)

rows = [(2, 40), (5, 61), (7, 9)]
for mode, online in [("stub", False), ("real", True), ("real", False)]:
    used, text = ask(pick_model(mode, online), "Which claim first?", rows)
    print(f"mode={mode:4s} online={str(online):5s} -> {used}: {text}")
