# 2.3 Ransomware readiness: prevention, backups, early detection and recovery
# Example "renames" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Ransomware renames and rewrites files very fast. Count renames per minute on one server (made up numbers)
LIMIT = 100
per_minute = [(0, 3), (1, 2), (2, 4), (3, 180), (4, 950)]
decoy_touched_at = 3                    # a decoy file nobody should open, such as ~budget-2026.xlsx
for minute, n in per_minute:
    flags = []
    if n > LIMIT: flags.append("mass renames")
    if minute == decoy_touched_at: flags.append("decoy file changed")
    print(f"minute {minute}: {n:4} renames", "ALERT: " + " and ".join(flags) + ", isolate FILES-01" if flags else "")
