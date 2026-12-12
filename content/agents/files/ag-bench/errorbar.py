# 1.3 Benchmarks and what they mean
# Example "errorbar" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# How sure is a benchmark score? A 95% error bar from the number of tasks.
import math

def error_bar(score, n):
    return 1.96 * math.sqrt(score * (1 - score) / n)

for n in [50, 500, 1865]:
    e = error_bar(0.65, n)
    print(f"65% on {n:>4} tasks: between {0.65 - e:.3f} and {0.65 + e:.3f}")

a, b, n = 0.62, 0.68, 50
gap_noise = 1.96 * math.sqrt(a * (1 - a) / n + b * (1 - b) / n)
print(f"gap {b - a:.2f} vs noise {gap_noise:.2f} ->", "real" if b - a > gap_noise else "too close to call")
