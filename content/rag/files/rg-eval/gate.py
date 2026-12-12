# 2.2 Evaluating RAG end to end
# Example "gate" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A regression gate for CI: fail the build if any metric drops more than its tolerance
baseline  = {"hit_rate@5": 0.86, "mrr": 0.71, "faithfulness": 0.93, "p95_ms": 1450}
candidate = {"hit_rate@5": 0.88, "mrr": 0.69, "faithfulness": 0.89, "p95_ms": 1380}
tolerance = {"hit_rate@5": 0.01, "mrr": 0.03, "faithfulness": 0.02, "p95_ms": 200}
higher_is_better = {"hit_rate@5": True, "mrr": True, "faithfulness": True, "p95_ms": False}

failed = []
for m in baseline:
    change = candidate[m] - baseline[m]
    worse = -change if higher_is_better[m] else change
    status = "FAIL" if worse > tolerance[m] else "ok"
    if status == "FAIL":
        failed.append(m)
    print(f"{m:13} {baseline[m]:>7} -> {candidate[m]:<7} {status}")
print("gate:", "blocked by " + ", ".join(failed) if failed else "passed")
