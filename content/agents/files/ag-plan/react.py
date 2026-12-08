# 1.3 Planning and reasoning
# Example "react" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# ReAct: Thought, Action, Observation, repeated. A scripted "model" stands in for the real one.
TRAINS = {"Intercity": {"price": 375, "seats": 0}, "Deccan": {"price": 410, "seats": 12}, "Pragati": {"price": 390, "seats": 3}}

def act(action, arg):
    if action == "search":
        return sorted(TRAINS, key=lambda t: TRAINS[t]["price"])
    if action == "seats":
        return TRAINS[arg]["seats"]

def model(seen):
    if not seen:
        return "I need the trains first.", "search", None
    ranked = seen[0][2]
    checked = [arg for a, arg, obs in seen if a == "seats"]
    for t in ranked:
        if t not in checked:
            return "Check seats on the next cheapest: " + t, "seats", t
        if dict((arg, obs) for a, arg, obs in seen if a == "seats")[t] > 0:
            return "Found one: " + t + " has seats.", "finish", t

seen = []
while True:
    thought, action, arg = model(seen)
    print("Thought:", thought)
    if action == "finish":
        print("Answer:", arg)
        break
    obs = act(action, arg)
    print("Action:", action, arg or "", "| Observation:", obs)
    seen.append((action, arg, obs))
