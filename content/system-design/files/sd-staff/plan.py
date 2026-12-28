# 8.15 Staff level design
# Example "plan" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Which work decides when the programme ends? Weeks and dependencies of the example.
work = {
    "agree on the design":   (3, []),
    "build the new login":   (8, ["agree on the design"]),
    "write the tool":        (5, ["agree on the design"]),
    "pilot with payments":   (4, ["build the new login"]),
    "move seven easy teams": (6, ["write the tool", "pilot with payments"]),
    "move the old app":      (9, ["pilot with payments"]),
    "switch off":            (2, ["move seven easy teams", "move the old app"]),
}

def plan(work):
    end, before = {}, {}
    for name, (weeks, needs) in work.items():          # the list is written so that needs come first
        last = max(needs, key=lambda n: end[n], default=None)
        before[name] = last
        end[name] = (end[last] if last else 0) + weeks
    path, name = [], max(end, key=end.get)
    while name:
        path.append(name)
        name = before[name]
    return max(end.values()), path[::-1]

weeks, path = plan(work)
print(weeks, "weeks:", " > ".join(path))
for name in work:
    changed = dict(work)
    changed[name] = (work[name][0] + 3, work[name][1])
    print(f"three weeks late: {name:22s} the end moves by {plan(changed)[0] - weeks}")
