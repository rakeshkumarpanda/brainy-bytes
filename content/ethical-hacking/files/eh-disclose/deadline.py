# 2.1 Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure
# Example "deadline" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A coordinated disclosure date with a 90 day window and a 30 day grace after a fix (Project Zero style)
from datetime import date, timedelta
reported = date(2026, 9, 1)
fixed = date(2026, 11, 15)
deadline = reported + timedelta(days=90)
print("90 day deadline:", deadline)
if fixed <= deadline:
    print("fixed in time on", fixed, "-> details published by", fixed + timedelta(days=30), "at the latest")
else:
    print("not fixed in time -> details may be published on", deadline)
