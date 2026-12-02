# 1.1 Access control and IDOR defence (OWASP A01:2025, with SSRF)
# Example "enum_detect" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Detect object enumeration in the access log: one user refused on many different IDs in a short time
from collections import defaultdict

log = [  # (minute, user, object id, status)
    (1, "ravi", 1001, 200), (2, "ravi", 1002, 404), (2, "ravi", 1003, 404), (2, "ravi", 1004, 404),
    (3, "ravi", 1005, 404), (3, "ravi", 1006, 404), (3, "ravi", 1007, 404), (4, "asha", 1002, 200),
    (5, "asha", 1009, 404), (9, "ravi", 1001, 200),
]
WINDOW, LIMIT = 5, 4

refused = defaultdict(set)
for minute, user, oid, status in log:
    if status in (403, 404) and minute <= WINDOW:
        refused[user].add(oid)
for user, ids in refused.items():
    flag = "ALERT: possible ID enumeration" if len(ids) > LIMIT else "normal"
    print(f"{user:6s} refused on {len(ids)} different ids in {WINDOW} min -> {flag}")
