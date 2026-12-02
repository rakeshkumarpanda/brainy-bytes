# 2.1 Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure
# Example "triage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Triage: group incoming reports and spot duplicates (made up reports)
reports = [(101, "IDOR on /orders/{id}", "/orders"), (102, "Order numbers of other users visible", "/orders"),
           (103, "Missing HSTS header", "/"), (104, "Self XSS in own profile name", "/profile"),
           (105, "Access control bug in orders page", "/orders")]
seen = {}
for rid, title, path in reports:
    if path in seen:
        print(f"#{rid} duplicate of #{seen[path]} ({path})")
    else:
        seen[path] = rid
        print(f"#{rid} new: {title}")
print("Always check duplicates by the affected endpoint and behaviour, not only by the title.")
