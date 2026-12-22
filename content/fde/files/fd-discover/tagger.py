# 2.1 Customer discovery and shadowing
# Example "tagger" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Tag interview notes: find pains, workarounds, numbers and direct quotes, then total the hours lost each week
import re

PAIN = ["late", "slow", "error", "wrong", "lost", "chase", "manual", "retype", "wait"]
WORKAROUND = ["spreadsheet", "copy", "paste", "email", "print", "sticky note", "by hand"]

notes = """Anna, claims team: "Every Monday I retype 40 claim forms by hand."
That takes her about 3 hours a week.
Ben keeps his own spreadsheet to chase late claims, about 2 hours a week.
Carla likes the new logo.
The scanner is slow, maybe 1 hour a week of waiting."""

total = 0.0
for line in notes.splitlines():
    low = line.lower()
    tags = []
    if any(w in low for w in PAIN):
        tags.append("PAIN")
    if any(w in low for w in WORKAROUND):
        tags.append("WORKAROUND")
    hours = re.findall(r"(\d+(?:\.\d+)?) hours? a week", low)
    if hours:
        tags.append("NUMBER")
        total += sum(float(h) for h in hours)
    if '"' in line:
        tags.append("QUOTE")
    print(f"{'+'.join(tags) or 'NOISE':24s} {line[:52]}")
print(f"Hours lost each week, from the notes: {total:g}")
