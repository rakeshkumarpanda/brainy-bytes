# 2.3 JMeter in CI/CD pipelines
# Example "gate" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# The gate in a few lines: read statistics.json and decide pass or fail
stats = {
    "Home": {"errorPct": 0.0, "pct2ResTime": 22.0},
    "Product": {"errorPct": 17.24, "pct2ResTime": 22.0},
    "Slow report": {"errorPct": 0.0, "pct2ResTime": 861.4},
}
max_error, p95_goal = 1.0, 800
bad = [n for n, s in stats.items() if s["errorPct"] > max_error or s["pct2ResTime"] > p95_goal]
print("failed labels:", bad)
print("exit code:", 1 if bad else 0)
