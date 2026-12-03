# 1.3 LLMOps: running LLM apps
# Example "latency" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# p50 and p95 latency: the typical request and the slow ones users remember
lat = [820, 760, 910, 1250, 700, 880, 790, 3100, 840, 950, 730, 860, 1020, 770, 2400, 810, 900, 760, 980, 850]

def pct(values, p):
    s = sorted(values)
    k = max(0, min(len(s) - 1, round(p / 100 * len(s) + 0.5) - 1))   # nearest rank
    return s[k]

print("average:", sum(lat) / len(lat), "ms")
print("p50:", pct(lat, 50), "ms")
print("p95:", pct(lat, 95), "ms  <- two slow requests pull this up")
