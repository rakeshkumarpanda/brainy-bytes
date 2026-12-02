# 1.1 Access control and IDOR defence (OWASP A01:2025, with SSRF)
# Example "two_user_test" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# The two user test: user A must never read or change user B's objects. Run it for every endpoint.
ORDERS = {1001: "ravi", 1002: "asha"}

def get_order(caller, oid):                 # the endpoint under test, with the owner check
    owner = ORDERS.get(oid)
    return 200 if owner == caller else 404

failures = []
for a, b in [("asha", "ravi"), ("ravi", "asha")]:
    for oid, owner in ORDERS.items():
        if owner == b and get_order(a, oid) != 404:
            failures.append((a, oid))
print("two user test:", "PASS" if not failures else f"FAIL {failures}")
