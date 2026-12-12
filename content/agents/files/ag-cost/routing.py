# 2.3 Cost and latency
# Example "routing" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Route easy steps to a small model and hard steps to a big one. Prices per million tokens, December 2026.
PRICES = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}

def step_cost(model, tokens_in, tokens_out):
    pin, pout = PRICES[model]
    return (tokens_in * pin + tokens_out * pout) / 1_000_000

steps = [("classify request", "easy"), ("search orders", "easy"), ("plan refund", "hard"),
         ("draft reply", "hard"), ("check format", "easy")]

all_big = sum(step_cost("opus", 6000, 300) for _ in steps)
routed = sum(step_cost("haiku" if kind == "easy" else "sonnet", 6000, 300) for _, kind in steps)
print(f"all Opus: ${all_big:.4f}   routed: ${routed:.4f}   saving {1 - routed / all_big:.0%}")
