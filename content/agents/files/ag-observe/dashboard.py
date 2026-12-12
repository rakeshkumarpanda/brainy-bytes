# 2.1 Observability and tracing
# Example "dashboard" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# From many traces to the numbers on a dashboard: p50 and p95 latency, error rate, tokens per run.
runs = [{"secs": s, "error": e, "tokens": t} for s, e, t in [
    (4.1, False, 9000), (5.0, False, 11000), (3.8, False, 8500), (12.5, True, 21000), (4.6, False, 9800),
    (5.2, False, 10200), (4.0, False, 9100), (30.0, True, 40000), (4.4, False, 9600), (4.9, False, 10100)]]

def percentile(values, p):
    v = sorted(values)
    i = round(p / 100 * (len(v) - 1))
    return v[i]

secs = [r["secs"] for r in runs]
print("p50 latency:", percentile(secs, 50), "s")
print("p95 latency:", percentile(secs, 95), "s")
print("error rate:", sum(r["error"] for r in runs) / len(runs))
print("mean tokens per run:", sum(r["tokens"] for r in runs) // len(runs))
