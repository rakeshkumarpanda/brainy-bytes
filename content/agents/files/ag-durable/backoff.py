# 2.3 Durable agents: surviving crashes
# Example "backoff" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Retries with exponential backoff and jitter: wait longer after each failure, with a little randomness.
import random

random.seed(7)
def delays(base, factor, cap, attempts):
    out = []
    for n in range(attempts):
        d = min(cap, base * factor ** n)
        out.append(round(random.uniform(0, d), 2))   # "full jitter": spread retries so they do not all hit at once
    return out

print("no jitter: ", [min(30, 1 * 2 ** n) for n in range(6)])
print("with jitter:", delays(1, 2, 30, 6))
