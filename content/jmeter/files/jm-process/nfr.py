# 2.2 The performance testing life cycle: targets to report
# Example "nfr" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Check test results against written targets (non functional requirements)
targets = {"p95_ms": 1000, "error_pct": 1.0, "throughput": 40}
result = {"p95_ms": 870, "error_pct": 0.4, "throughput": 46.2}

ok = True
for key, limit in targets.items():
    if key == "throughput":
        good = result[key] >= limit        # more is better
    else:
        good = result[key] <= limit        # less is better
    ok = ok and good
    print(f"{key:10s} target {limit:>6} result {result[key]:>6} -> {'PASS' if good else 'FAIL'}")
print("release decision:", "GO" if ok else "NO GO")
