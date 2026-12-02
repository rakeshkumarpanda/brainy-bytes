# 2.3 Ransomware readiness: prevention, backups, early detection and recovery
# Example "rpo" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# How much data could we lose (RPO), and how long would a restore take (RTO)? (made up systems)
SPEED = 0.25          # terabytes restored per hour
systems = [("payroll DB", 24, 4, 0.5, 8), ("file share", 24, 24, 8, 24), ("web shop", 1, 1, 0.2, 2)]
# name, backup every (h), RPO target (h), size (TB), RTO target (h)
for name, every, rpo, size, rto in systems:
    restore = size / SPEED
    a = "ok " if every <= rpo else "FIX"
    b = "ok" if restore <= rto else "FIX"
    print(f"{name:10} lose up to {every:2} h (target {rpo:2}) {a}   restore {restore:4.1f} h (target {rto:2}) {b}")
