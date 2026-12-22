# 3.5 Model choice, cost and model change
# Example "cascade" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A cascade: try the small model first and send the case to the large model only when
# the small model is unsure. Check quality against a floor on a made up eval set.
CASES = [  # (question id, small model right, small model confidence, large model right)
    (1, True, 0.95, True), (2, True, 0.91, True), (3, False, 0.55, True), (4, True, 0.88, True),
    (5, False, 0.62, False), (6, True, 0.97, True), (7, False, 0.81, True), (8, True, 0.93, True),
    (9, True, 0.70, True), (10, True, 0.99, True),
]
COST = {"small": 0.0011, "large": 0.0132}   # example cost per task
FLOOR = 0.85                                 # quality the customer signed off

def run(threshold):
    right = cost = escalated = 0
    for _, small_ok, conf, large_ok in CASES:
        cost += COST["small"]
        if conf >= threshold:
            right += small_ok
        else:
            escalated += 1
            cost += COST["large"]
            right += large_ok
    return right / len(CASES), cost / len(CASES), escalated

large_only = sum(c[3] for c in CASES) / len(CASES)
print(f"large only      quality {large_only:.0%}  cost {COST['large']:.4f}")
for threshold in [0.6, 0.8, 0.9]:
    q, c, e = run(threshold)
    verdict = "meets floor" if q >= FLOOR else "below floor"
    print(f"threshold {threshold:.1f}   quality {q:.0%}  cost {c:.4f}  escalated {e}/10  {verdict}")
