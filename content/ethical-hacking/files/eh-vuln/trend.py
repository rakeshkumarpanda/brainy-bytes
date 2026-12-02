# 1.2 Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first
# Example "trend" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A weekly trend: new findings in, fixed findings out (made up numbers)
weeks = [(40, 25), (35, 38), (30, 41), (28, 36), (33, 30)]
open_count = 120
for i, (new, fixed) in enumerate(weeks, 1):
    open_count += new - fixed
    print(f"week {i}: +{new:2} new  -{fixed:2} fixed  open {open_count}")
print("Falling open counts are good, but check the oldest P1 and P2 items every week too.")
