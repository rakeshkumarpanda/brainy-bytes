# 3.10 Evals as acceptance tests
# Example "prodmetrics" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# After launch the suite keeps running, and production adds its own numbers:
# deflection, escalation, satisfaction and how much people edit the drafts the AI writes.
def edit_ratio(draft, final):
    """Share of words a person changed, a rough edit distance on words."""
    a, b = draft.split(), final.split()
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[len(b)] / max(len(a), 1)

week = {"conversations": 2000, "resolved_by_ai": 1240, "escalated": 520, "csat_votes": 300, "csat_good": 246}
print(f"deflection {week['resolved_by_ai'] / week['conversations']:.0%}")
print(f"escalation {week['escalated'] / week['conversations']:.0%}")
print(f"CSAT {week['csat_good'] / week['csat_votes']:.0%} of {week['csat_votes']} votes")

drafts = [("Your claim is with the adjuster and you will hear back within five days",
           "Your claim is with the adjuster and you will hear back within three working days"),
          ("We are sorry for the delay", "We are sorry for the delay")]
for d, f in drafts:
    print(f"edited {edit_ratio(d, f):.0%} of the draft")
