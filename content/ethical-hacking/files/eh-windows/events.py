# 1.3 Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging
# Example "events" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Turn a list of Windows security events into alerts (made up events)
MEANING = {4625: "failed sign in", 4720: "user account created", 4732: "member added to a local group",
           7045: "new service installed", 4698: "scheduled task created", 1102: "security log cleared"}
events = [("08:59", 4624, "asha"), ("09:01", 4625, "admin"), ("09:01", 4625, "admin"), ("09:02", 4625, "admin"),
          ("09:05", 4720, "helpdesk2"), ("09:06", 4732, "helpdesk2"), ("09:10", 7045, "UpdaterSvc"), ("09:12", 1102, "-")]
fails = sum(1 for _, eid, _ in events if eid == 4625)
for t, eid, who in events:
    if eid in MEANING and eid != 4625:
        level = "HIGH" if eid in (1102, 7045) else "check"
        print(f"{t} [{level}] {eid} {MEANING[eid]}: {who}")
print(f"{fails} failed sign ins for 'admin' in 2 minutes: worth a look, and a reason to rename or disable built in accounts")
