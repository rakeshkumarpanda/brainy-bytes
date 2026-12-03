# 2.2 Agent and tool security: least privilege for AI that acts
# Example "budget" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Hard limits stop runaway agents: maximum steps, maximum spend, and a stop when the same action repeats
def run_agent(actions, max_steps=6, max_cost=1.00, max_repeat=2):
    cost, last, repeat = 0.0, None, 0
    for step, (action, price) in enumerate(actions, 1):
        repeat = repeat + 1 if action == last else 1
        cost += price
        if step > max_steps:
            return f"stopped: more than {max_steps} steps"
        if cost > max_cost:
            return f"stopped: cost {cost:.2f} over budget {max_cost:.2f}"
        if repeat > max_repeat:
            return f"stopped: '{action}' repeated {repeat} times"
        last = action
    return f"finished in {len(actions)} steps, cost {cost:.2f}"

print(run_agent([("search", 0.1), ("read", 0.1), ("answer", 0.2)]))
print(run_agent([("search", 0.1), ("search", 0.1), ("search", 0.1), ("answer", 0.2)]))
print(run_agent([("think", 0.3)] * 2 + [("search", 0.3), ("read", 0.3)]))
