# 2.2 Security metrics and reporting: good measures, risk in money and board reports
# Example "kpis" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A small security scorecard with targets and red, amber or green status (made up numbers)
kpis = [("Admins with phishing resistant MFA", 86, 100, "higher"), ("KEV findings fixed on time", 91, 95, "higher"),
        ("Laptops and servers with EDR", 97, 98, "higher"), ("Median hours to contain an incident", 6, 4, "lower"),
        ("Staff who reported the last phishing test", 41, 50, "higher")]
for name, value, target, better in kpis:
    gap = (target - value) if better == "higher" else (value - target)
    status = "GREEN" if gap <= 0 else "AMBER" if gap <= 0.1 * target else "RED"
    print(f"{name:42} {value:>4} (target {target:>3}) {status}")
