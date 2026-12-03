# 1.2 Evaluating AI systems: test sets, metrics and confidence
# Example "ci" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How sure are we? A 95 percent confidence interval for a pass rate
import math

def interval(passed, n):
    p = passed / n
    half = 1.96 * math.sqrt(p * (1 - p) / n)
    return round(p, 3), round(max(0, p - half), 3), round(min(1, p + half), 3)

print("45 of 50 passed:  ", interval(45, 50))
print("450 of 500 passed:", interval(450, 500))
