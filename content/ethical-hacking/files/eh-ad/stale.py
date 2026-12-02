# 2.1 Active Directory and Entra ID defence: tiers, privileged accounts, Kerberos hygiene, health checks and recovery
# Example "stale" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Find stale and risky accounts to disable (made up directory export, report date 2026-12-02)
import datetime

today = datetime.date(2026, 12, 2)
users = [("asha", "2026-11-30", False), ("old_intern", "2026-03-01", False), ("svc_legacy", "2024-07-15", True),
         ("ravi", "2026-12-01", False), ("vpn_test", "2025-01-10", True)]
for name, last, never_expires in users:
    idle = (today - datetime.date.fromisoformat(last)).days
    flags = []
    if idle > 90:
        flags.append(f"idle {idle} days")
    if never_expires:
        flags.append("password never expires")
    if flags:
        print(f"{name:11} {', '.join(flags)} -> review and disable")
