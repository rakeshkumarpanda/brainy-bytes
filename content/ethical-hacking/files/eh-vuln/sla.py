# 1.2 Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first
# Example "sla" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Remediation deadlines and what is overdue (made up open findings, days since found)
SLA = {"P1": 7, "P2": 14, "P3": 30, "P4": 90}
open_items = [("CVE-C web server", "P1", 3), ("CVE-F file transfer", "P1", 9), ("CVE-H wiki", "P2", 10),
              ("CVE-A internal app", "P3", 45), ("CVE-G printer", "P4", 20)]
for name, p, age in open_items:
    left = SLA[p] - age
    print(f"{name:20} {p}  age {age:2} d  ", f"OVERDUE by {-left} d" if left < 0 else f"{left} d left")
