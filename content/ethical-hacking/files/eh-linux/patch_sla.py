# 1.2 Linux hardening: SSH, firewalls, patching, least privilege, AppArmor and SELinux, and audit logging
# Example "patch_sla" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Which security updates are overdue under an example policy? (made up packages and ages)
SLA = {"critical": 7, "high": 14, "medium": 30}   # days allowed, an example policy
pending = [("openssh-server", "critical", 9), ("libxml2", "high", 5), ("curl", "medium", 41), ("vim", "medium", 3)]
for pkg, sev, age in pending:
    late = age - SLA[sev]
    print(f"{pkg:15} {sev:8} {age:3} days old  {'OVERDUE by ' + str(late) + ' days' if late > 0 else 'within policy'}")
