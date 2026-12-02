# 2.3 Careers, certifications and revision: your path in defensive security
# Example "spaced" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Spaced repetition: review each chapter after 1, 3, 7, 14 and 30 days (dates from a start day)
from datetime import date, timedelta
start = date(2026, 12, 2)
for gap in [1, 3, 7, 14, 30]:
    print(f"review after {gap:2} day{'s' if gap > 1 else ' '} -> {start + timedelta(days=gap)}")
print("Short, spaced reviews beat one long cram before an exam.")
