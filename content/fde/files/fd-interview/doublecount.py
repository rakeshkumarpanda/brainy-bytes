# 6.6 FDE interviews and the decomposition round
# Example "doublecount" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The re-engineering round: a daily visitors report counts too many people. Write a failing test, then fix it.
web = [("ana", "2026-03-02"), ("ben", "2026-03-02"), ("ana", "2026-03-02")]
app = [("ana", "2026-03-02"), ("cy", "2026-03-03")]

def daily_visitors_old(*sources):
    counts = {}
    for source in sources:
        seen = set()                     # the bug: a fresh set for each source
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts

def daily_visitors(*sources):
    seen, counts = set(), {}            # the fix: one set across every source
    for source in sources:
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts

def test(fn):
    want = {"2026-03-02": 2, "2026-03-03": 1}
    got = fn(web, app)
    return "pass" if got == want else f"FAIL, got {got}"

print("old version:", test(daily_visitors_old))
print("fixed version:", test(daily_visitors))
