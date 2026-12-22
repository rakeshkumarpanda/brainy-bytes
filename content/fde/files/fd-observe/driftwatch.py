# 5.5 Observability, SLOs and cost for a customer deployment
# Example "driftwatch" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Watch drift after go live: compare this week with the launch month on language mix, input length and quality
import math

def psi(before, after):
    # population stability index over shared categories, a common drift score
    total = 0.0
    for k in before:
        b = max(before[k], 0.001)
        a = max(after.get(k, 0), 0.001)
        total += (a - b) * math.log(a / b)
    return total

launch = {"language": {"en": 0.80, "de": 0.20, "other": 0.00},
          "length": {"short": 0.50, "medium": 0.40, "long": 0.10}}
this_week = {"language": {"en": 0.62, "de": 0.18, "other": 0.20},     # a new region started using it
             "length": {"short": 0.48, "medium": 0.41, "long": 0.11}}

for feature in launch:
    score = psi(launch[feature], this_week[feature])
    level = "stable" if score < 0.1 else "watch" if score < 0.25 else "drift: re-check the eval set"
    print(f"{feature:9s} PSI {score:.3f}  {level}")

# quality: a sample of 200 production answers a week, scored by the acceptance suite's graders
weekly_pass = [0.95, 0.94, 0.95, 0.91, 0.88]
threshold = 0.92
for week, score in enumerate(weekly_pass, 1):
    flag = "" if score >= threshold else "  <- below the signed threshold, open a quality incident"
    print(f"week {week}: {score:.0%} of sampled answers pass{flag}")

# usage: weekly active users from the launch team of 40
wau = [36, 35, 33, 24]
drop = (wau[-2] - wau[-1]) / wau[-2]
print(f"weekly active users {wau[-2]} -> {wau[-1]}, a {drop:.0%} drop: ask the team lead what changed")
