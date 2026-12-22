# 3.2 Demos that land
# Example "cutplan" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Two cuts of the same demo: the executive cut fits in 5 minutes, the practitioner cut in 20.
# Each beat has a length per cut. A zero means the beat is left out of that cut.
BEATS = [
    ("Pain in their numbers", 1.0, 2),
    ("Before: today's spreadsheet", 0.5, 3),
    ("After: oldest claims list", 1.5, 5),
    ("After: open one claim and read the summary", 0, 4),
    ("After: edge case with missing notes", 0, 3),
    ("Known limit and how we measure it", 0.5, 1),
    ("Value and the ask", 1.5, 2),
]

def cut(which):
    col = 1 if which == "exec" else 2
    shown = [(b[0], b[col]) for b in BEATS if b[col] > 0]
    return shown, sum(m for _, m in shown)

for which, limit in [("exec", 5), ("practitioner", 20)]:
    shown, total = cut(which)
    print(f"{which} cut: {len(shown)} beats, {total} of {limit} minutes")
    for name, minutes in shown:
        print(f"   {minutes:>4} min  {name}")
