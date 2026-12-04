# 2.3 JMeter in CI/CD pipelines
# Example "trend" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Compare this build with the last good one: flag a slowdown above 10 percent
last = {"Home": 22.0, "Search": 22.0, "Slow report": 740.0}
now = {"Home": 22.8, "Search": 22.0, "Slow report": 861.4}
for label in now:
    change = (now[label] - last[label]) / last[label] * 100
    print(f"{label:12} {last[label]:7.1f} -> {now[label]:7.1f} ms  {change:+6.1f}%  {'SLOWER' if change > 10 else 'ok'}")
