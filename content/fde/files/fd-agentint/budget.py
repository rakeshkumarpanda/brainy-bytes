# 3.8 Agents and MCP inside the enterprise
# Example "budget" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A runaway guard enforced in code: hard limits on steps, tokens and spend per run.
# An alert only tells someone. The limit stops the loop.
PRICE_PER_1K_TOKENS = 0.01      # a made up blended price, not a real price list

class OverBudget(Exception):
    pass

class Budget:
    def __init__(self, steps, tokens, spend):
        self.max = {"steps": steps, "tokens": tokens, "spend": spend}
        self.used = {"steps": 0, "tokens": 0, "spend": 0.0}
        self.alerted = False

    def charge(self, tokens):
        self.used["steps"] += 1
        self.used["tokens"] += tokens
        self.used["spend"] += tokens / 1000 * PRICE_PER_1K_TOKENS
        for k, limit in self.max.items():
            if self.used[k] > limit:
                raise OverBudget(f"{k} {round(self.used[k], 2)} over the limit of {limit}")
            if k == "spend" and self.used[k] > 0.5 * limit and not self.alerted:
                self.alerted = True         # an alert tells a person, it does not stop anything
                print(f"  alert sent: half the spend budget used at step {self.used['steps']}")

def stuck_agent_step(step):
    """The tool keeps failing and the agent keeps retrying with a longer context each time."""
    return 2000 + 1500 * step

b = Budget(steps=25, tokens=200_000, spend=1.50)
try:
    step = 0
    while True:
        b.charge(stuck_agent_step(step))
        step += 1
except OverBudget as e:
    print(f"stopped after {b.used['steps']} steps: {e}")
n = 200
total = sum(stuck_agent_step(s) for s in range(n)) / 1000 * PRICE_PER_1K_TOKENS
print(f"with an alert only, {n} retries would cost {total:.2f} for one stuck run")
