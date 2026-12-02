# 1.2 Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first
# Example "rating" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Turn a CVSS score into its qualitative rating (CVSS v3.1 and v4.0 use the same bands)
def rating(score):
    if score == 0: return "none"
    if score < 4.0: return "low"
    if score < 7.0: return "medium"
    if score < 9.0: return "high"
    return "critical"
for s in [0.0, 3.1, 4.0, 6.5, 7.5, 8.8, 9.8]:
    print(f"{s:4}  {rating(s)}")
