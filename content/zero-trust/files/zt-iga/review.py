# 3.2 Identity governance: joiners, movers, leavers, SCIM and access reviews
# Example "review" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# An access review: compare what each person holds with what their current job needs
needs = {"teacher": {"lms", "email", "grades"}, "admin-office": {"email", "payroll"}}
people = [
    {"name": "ana", "job": "teacher", "holds": {"lms", "email", "grades"}},
    {"name": "ben", "job": "teacher", "holds": {"lms", "email", "grades", "payroll"}},   # moved from the office last year
    {"name": "cara", "job": None, "holds": {"email", "lms"}},                            # left in June
]
for p in people:
    if p["job"] is None:
        print(f"{p['name']:5} LEFT: remove everything {sorted(p['holds'])}")
        continue
    extra = p["holds"] - needs[p["job"]]
    print(f"{p['name']:5} {'ok' if not extra else 'remove ' + str(sorted(extra))}")
