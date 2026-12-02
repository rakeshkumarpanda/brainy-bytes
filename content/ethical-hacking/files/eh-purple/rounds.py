# 1.1 Purple team exercises: plan, run harmless tests, measure and improve
# Example "rounds" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Compare two rounds of the same exercise (made up results: tests alerted out of 6)
round1 = {"logged": 5, "alerted": 4, "handled": 2}
round2 = {"logged": 6, "alerted": 6, "handled": 5}
for k in round1:
    print(f"{k:8} {round1[k]}/6 -> {round2[k]}/6   (+{round2[k] - round1[k]})")
print("Keep every passing test in a regression set and rerun it monthly, so fixes do not quietly break.")
