# 2.5 Scope, estimates and the statement of work
# Example "acceptci" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Probabilistic acceptance for an AI feature: state the threshold, the sample size and the confidence level.
# The Wilson interval gives a range for the true accuracy from a sample of graded cases.
import math

def wilson(correct, n, z=1.96):
    p = correct / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half

TARGET = 0.88  # agreed in the SOW: the lower bound of the 95 percent interval must reach 88 percent
for correct, n in [(46, 50), (184, 200), (368, 400)]:
    low, high = wilson(correct, n)
    verdict = "accept" if low >= TARGET else "not proven yet"
    print(f"{correct}/{n} = {correct / n:.0%}  95% interval {low:.1%} to {high:.1%}  {verdict}")
