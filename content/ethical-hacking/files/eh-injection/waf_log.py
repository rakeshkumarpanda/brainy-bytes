# 2.1 Injection defence: parameterised queries, safe commands and detection (OWASP A05:2025)
# Example "waf_log" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Detect injection probing from the application's own error counts per client (made up log)
from collections import Counter

log = [  # (minute, client, status, error_type)
    (1, "10.1.1.5", 200, ""), (1, "10.1.1.9", 500, "db_syntax"), (1, "10.1.1.9", 500, "db_syntax"),
    (2, "10.1.1.9", 500, "db_syntax"), (2, "10.1.1.9", 400, "validation"), (2, "10.1.1.7", 200, ""),
    (3, "10.1.1.9", 500, "db_syntax"), (3, "10.1.1.9", 500, "db_syntax"), (4, "10.1.1.5", 500, "timeout"),
]
db_errors = Counter(client for _, client, status, err in log if err == "db_syntax")
for client, n in db_errors.items():
    print(f"{client}: {n} database syntax errors in 3 minutes", "-> ALERT" if n >= 3 else "")
print("Normal users almost never cause database syntax errors, so a burst from one client is a strong signal.")
