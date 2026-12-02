# 2.1 Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure
# Example "slas" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Are we answering researchers on time? (made up reports, hours)
TARGETS = {"first reply": 48, "triage done": 120}
reports = [(101, 20, 70), (103, 50, 100), (104, 10, 200), (105, 30, 90)]
for rid, reply, triage in reports:
    late = []
    if reply > TARGETS["first reply"]: late.append(f"first reply {reply} h")
    if triage > TARGETS["triage done"]: late.append(f"triage {triage} h")
    print(f"#{rid}", "on time" if not late else "LATE: " + ", ".join(late))
