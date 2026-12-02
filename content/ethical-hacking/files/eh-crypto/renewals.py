# 2.3 Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum
# Example "renewals" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Public TLS certificate lifetimes are shrinking (CA/Browser Forum ballot SC-081). Renewals per year at each step
import math
for when, days in [("before March 2026", 398), ("from March 2026", 200), ("from March 2027", 100), ("from March 2029", 47)]:
    n = math.ceil(365 / days)
    print(f"{when:18} max {days:3} days -> at least {n} renewal{'s' if n > 1 else ''} a year")
print("At 8 or more renewals a year, manual renewal stops being realistic. Automate with ACME.")
