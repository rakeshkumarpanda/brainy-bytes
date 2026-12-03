# 1.2 Evaluating AI systems: test sets, metrics and confidence
# Example "compare" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Is version B really better than version A, or is it noise? A two proportion z test
import math

def z_score(pass_a, pass_b, n):
    pa, pb = pass_a / n, pass_b / n
    pooled = (pass_a + pass_b) / (2 * n)
    se = math.sqrt(pooled * (1 - pooled) * 2 / n)
    return (pb - pa) / se

for n, a, b in [(100, 85, 89), (1000, 850, 890)]:
    z = z_score(a, b, n)
    print("n =", n, " z =", round(z, 2), " real difference" if abs(z) > 1.96 else " could be noise")
