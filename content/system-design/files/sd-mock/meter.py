# 8.16 Mock interviews and the final exam
# Example "meter" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Usage of one customer in March, as it reaches the billing system. Each report has its own id.
# (id, day of use, calls, day of arrival). Day 32 is the 1st of April.
reports = [
    ("a1", 3, 4000, 3), ("a2", 9, 2500, 9), ("a2", 9, 2500, 9),      # a2 is sent twice after a timeout
    ("a3", 17, 6000, 17), ("a4", 30, 1500, 32),                      # a4 was stuck for two days
    ("a5", 31, 3000, 31), ("a6", 12, 800, 41), ("a5", 31, 3000, 33), # a6 comes from a server that was down
]
PRICE = 2                                                            # euros for 1,000 calls
true = 4000 + 2500 + 6000 + 1500 + 3000 + 800

def bill(reports, closes, by_id):
    seen, march, later = set(), 0, 0
    for id_, used, calls, came in reports:
        if by_id and id_ in seen:
            continue
        seen.add(id_)
        if came <= closes:
            march += calls
        else:
            later += calls
    return march, later

for name, closes, by_id in [("count each report", 31, False), ("count each id once", 31, True), ("and wait three days", 34, True)]:
    march, later = bill(reports, closes, by_id)
    print(f"{name:20s} March {march:6,} calls, {march * PRICE / 1000:5.2f} euros, after closing {later:5,}, together {march + later:6,}")
print(f"{'really used':20s}       {true:6,} calls, {true * PRICE / 1000:5.2f} euros")
