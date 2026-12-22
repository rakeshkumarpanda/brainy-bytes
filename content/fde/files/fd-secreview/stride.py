# 4.3 Passing the customer’s security review
# Example "stride" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A data flow model and a STRIDE table generator. Only flows that cross a trust boundary get threats.
NODES = {
    "Browser": "internet",
    "Claims app": "customer",
    "Vector index": "customer",
    "Model API": "vendor",
}
FLOWS = [("Browser", "Claims app", "claim question"), ("Claims app", "Vector index", "search"),
         ("Claims app", "Model API", "redacted prompt"), ("Model API", "Claims app", "answer")]

RULES = {
    ("internet", "customer"): [("S", "Someone pretends to be a staff member", "SSO with MFA"),
                               ("D", "A flood of requests", "Rate limits per user")],
    ("customer", "vendor"): [("I", "Personal data leaves the bank", "Redact before the call, zero retention terms"),
                             ("T", "The prompt is changed in transit", "TLS, PrivateLink where offered")],
    ("vendor", "customer"): [("T", "The answer carries injected instructions", "Treat output as data, validate it"),
                             ("E", "The answer triggers a tool the user may not use", "Tools run with the user\u2019s rights")],
}

rows = []
for src, dst, what in FLOWS:
    zones = (NODES[src], NODES[dst])
    if zones[0] == zones[1]:
        continue
    for letter, threat, fix in RULES.get(zones, []):
        rows.append((f"{src} to {dst} ({what})", letter, threat, fix))
for flow, letter, threat, fix in rows:
    print(f"{flow:40s} {letter}  {threat:45s} {fix}")
print(len(rows), "threats on", len({r[0] for r in rows}), "boundary crossings. Same zone flows skipped: 1")
