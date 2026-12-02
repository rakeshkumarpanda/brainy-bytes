# 1.3 Software supply chain defence: SBOMs, lockfiles, signing and SLSA (OWASP A03:2025)
# Example "cooldown" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A cooldown policy: do not adopt package versions younger than 7 days (dates made up)
from datetime import date

TODAY = date(2026, 12, 2)
MIN_AGE_DAYS = 7
candidates = [("web-framework", "4.3.0", date(2026, 11, 10)),
              ("tiny-logger", "1.0.4", date(2026, 12, 1)),
              ("http-client", "5.0.3", date(2026, 11, 28))]

for pkg, ver, published in candidates:
    age = (TODAY - published).days
    verdict = "adopt" if age >= MIN_AGE_DAYS else f"wait {MIN_AGE_DAYS - age} more day(s)"
    print(f"{pkg:14s} {ver:6s} published {age:2d} days ago -> {verdict}")
print("Exception: a security fix for a critical advisory may skip the wait after review.")
