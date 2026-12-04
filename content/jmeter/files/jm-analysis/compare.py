# 1.1 Analysing results and finding bottlenecks
# Example "compare" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Compare a new run with the baseline and flag anything more than 10 percent worse
base = {"Home": 95, "Search": 120, "Add to cart": 180, "Checkout": 300}
new  = {"Home": 97, "Search": 168, "Add to cart": 185, "Checkout": 290}
for label in base:
    change = (new[label] - base[label]) / base[label] * 100
    flag = "WORSE" if change > 10 else "ok"
    print(f"{label:<12} p95 {base[label]:>4} -> {new[label]:>4} ms  {change:+6.1f}%  {flag}")
