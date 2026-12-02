# 1.1 Purple team exercises: plan, run harmless tests, measure and improve
# Example "coverage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Results of one purple exercise: what did each harmless test reach? (made up results)
results = [("T1136.001 new local admin", True, True, False), ("T1053.005 scheduled task", False, False, False),
           ("T1059.001 PowerShell test string", True, True, True), ("T1486 mass rename of test files", True, True, True),
           ("T1021.001 remote desktop to server", True, False, False), ("T1567 upload to new cloud site", True, True, False)]
logged = sum(r[1] for r in results)
alerted = sum(r[2] for r in results)
handled = sum(r[3] for r in results)
n = len(results)
print(f"logged {logged}/{n}   alerted {alerted}/{n}   handled {handled}/{n}")
for name, lg, al, hd in results:
    if not al:
        print("gap:", name, "-> fix logging first" if not lg else "-> write or tune a rule")
