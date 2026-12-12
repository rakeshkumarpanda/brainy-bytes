# 2.3 Cost and latency
# Example "runcost" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Cost of one agent run. Every step resends the history, so input grows step by step.
IN, OUT = 2.0, 10.0              # dollars per million tokens (Sonnet 5.5, December 2026)
CACHE_READ = 0.05                # Sonnet 5.5 cache reads cost 0.05 x input

def run_cost(steps, start=5000, grow=1500, out=300, cached=False):
    total = 0.0
    for i in range(steps):
        ctx = start + i * grow
        reused = start + (i - 1) * grow if cached and i > 0 else 0
        fresh = ctx - reused
        total += (fresh * IN + reused * IN * CACHE_READ + out * OUT) / 1_000_000
        if cached:
            total += fresh * IN * 0.25 / 1_000_000      # writing new tokens to the cache costs 1.25 x
    return total

for steps in [4, 12]:
    plain, cache = run_cost(steps), run_cost(steps, cached=True)
    print(f"{steps:>2} steps: ${plain:.4f} plain, ${cache:.4f} cached ({1 - cache / plain:.0%} less)")
