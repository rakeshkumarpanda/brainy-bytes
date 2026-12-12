# 3.1 Workload identity: federation, SPIFFE and life without stored secrets
# Example "spiffe" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A SPIFFE ID names a workload. A service only talks to callers whose ID it expects
from urllib.parse import urlparse

ALLOWED_CALLERS = {"spiffe://school.example/ns/prod/sa/grades-api"}

def check(spiffe_id):
    u = urlparse(spiffe_id)
    if u.scheme != "spiffe":
        return "reject: not a SPIFFE ID"
    if u.netloc != "school.example":
        return "reject: other trust domain " + u.netloc
    return "accept" if spiffe_id in ALLOWED_CALLERS else "reject: not on the allow list"

for caller in ["spiffe://school.example/ns/prod/sa/grades-api",
               "spiffe://school.example/ns/dev/sa/grades-api",
               "spiffe://other.example/ns/prod/sa/grades-api"]:
    print(caller.split("//")[1], "->", check(caller))
