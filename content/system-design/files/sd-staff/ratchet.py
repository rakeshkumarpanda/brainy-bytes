# 8.15 Staff level design
# Example "ratchet" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A ratchet turns in one direction only. The number of old calls may fall and may never rise again.
allowed = {"shop": 14, "search": 6, "billing": 9}

def check(counted):
    ok = True
    for team, now in counted.items():
        limit = allowed.get(team, 0)
        if now > limit:
            ok = False
            print(f"  {team}: {now} old calls, allowed are {limit}. Use the new login instead.")
        elif now < limit:
            allowed[team] = now
            print(f"  {team}: {limit} down to {now}, and that is the new limit")
    return ok

changes = [
    ("shop moves five pages", {"shop": 9, "search": 6, "billing": 9}),
    ("search copies an old example", {"shop": 9, "search": 7, "billing": 9}),
    ("a new team starts with the old way", {"shop": 9, "search": 6, "billing": 9, "coupons": 1}),
    ("billing is finished", {"shop": 9, "search": 6, "billing": 0}),
    ("shop goes back a little", {"shop": 11, "search": 6, "billing": 0}),
]
for what, counted in changes:
    print(what)
    print("  merged" if check(counted) else "  stopped")
print("left:", sum(allowed.values()), "of 29")
