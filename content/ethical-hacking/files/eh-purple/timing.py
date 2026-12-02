# 1.1 Purple team exercises: plan, run harmless tests, measure and improve
# Example "timing" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Time from each test to alert and to a person acting (made up, minutes, None = never)
tests = [("new local admin", None, None), ("PowerShell test", 1, 6), ("mass rename", 1, 40), ("cloud upload", 3, None)]
import statistics
alerts = [a for _, a, _ in tests if a is not None]
acts = [h for _, _, h in tests if h is not None]
print("median minutes to alert:", statistics.median(alerts))
print("median minutes to act:  ", statistics.median(acts))
for name, a, h in tests:
    if a is None: print(f"{name}: no alert")
    elif h is None: print(f"{name}: alerted in {a} min but nobody acted")
