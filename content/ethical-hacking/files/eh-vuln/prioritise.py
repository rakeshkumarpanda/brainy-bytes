# 1.2 Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first
# Example "prioritise" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Risk based priority: known exploited first, then likely to be exploited, weighted by exposure (made up findings)
findings = [("CVE-A", 9.8, 0.02, False, False), ("CVE-B", 9.1, 0.004, False, True), ("CVE-C", 8.8, 0.94, True, True),
            ("CVE-D", 7.5, 0.001, False, False), ("CVE-F", 6.5, 0.71, True, True), ("CVE-H", 4.3, 0.15, False, True)]
for cve, cvss, epss, kev, exposed in findings:
    if kev and exposed:            p = "P1 fix within days"
    elif kev or (epss >= 0.1 and exposed): p = "P2 fix within 2 weeks"
    elif cvss >= 7.0:              p = "P3 fix within 30 days"
    else:                          p = "P4 next normal cycle"
    print(f"{cve}  CVSS {cvss:4}  EPSS {epss:5.1%}  KEV {'yes' if kev else 'no ':3}  exposed {'yes' if exposed else 'no ':3} -> {p}")
