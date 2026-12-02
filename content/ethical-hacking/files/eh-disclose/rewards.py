# 2.1 Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure
# Example "rewards" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A simple reward table for a bounty programme (made up amounts, in dollars)
TABLE = {"critical": 5000, "high": 2000, "medium": 500, "low": 100}
valid = [("#101 order access bug", "high", True), ("#103 missing header", "low", False),
         ("#107 account takeover", "critical", True), ("#108 info leak in error", "medium", True)]
total = 0
for name, sev, in_scope in valid:
    pay = TABLE[sev] if in_scope else 0
    total += pay
    print(f"{name:26} {sev:8} {'in scope' if in_scope else 'out of scope (thank, no reward)':32} ${pay}")
print("total paid this month: $" + str(total))
