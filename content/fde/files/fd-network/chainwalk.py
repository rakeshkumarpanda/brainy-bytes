# 4.1 Corporate networks, proxies and certificates
# Example "chainwalk" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Walk a certificate chain from the server up to a trusted root, and stop at the first problem.
# Every certificate here is a made up record, so the program needs no network.
from datetime import date

CERTS = {
    "api.vendor.example": {"issuer": "Corp Inspection CA", "expires": date(2027, 3, 1)},
    "Corp Inspection CA": {"issuer": "Corp Root CA", "expires": date(2030, 1, 1)},
    "Corp Root CA": {"issuer": "Corp Root CA", "expires": date(2035, 1, 1)},
}

def walk(leaf, trusted, today):
    name = leaf
    for hop in range(5):
        cert = CERTS.get(name)
        if cert is None:
            return f"FAIL: unable to get local issuer certificate (nobody has a certificate for {name})"
        if cert["expires"] < today:
            return f"FAIL: certificate has expired ({name}, {cert['expires']})"
        print(f"  hop {hop}: {name} is signed by {cert['issuer']}")
        if name in trusted:
            return f"OK: chain ends at {name}, which this client trusts"
        if cert["issuer"] == name:
            return f"FAIL: self signed certificate in certificate chain ({name} is not trusted here)"
        name = cert["issuer"]
    return "FAIL: chain too long"

print("Laptop with only the public roots:")
print(walk("api.vendor.example", {"Public Root X1"}, date(2026, 12, 19)))
print("Laptop after adding the company root to the trust bundle:")
print(walk("api.vendor.example", {"Public Root X1", "Corp Root CA"}, date(2026, 12, 19)))
