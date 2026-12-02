# 2.2 IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring
# Example "inventory" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# An IoT inventory check: default passwords, old firmware and support end (made up devices, dates as year and month)
TODAY = (2026, 12)
devices = [("lobby camera", True, (2021, 3), (2025, 6)), ("door controller", False, (2026, 9), (2030, 1)),
           ("meeting room TV", False, (2023, 1), (2027, 6)), ("old NVR", True, (2018, 5), (2022, 12))]
def months(a, b):
    return (b[0] - a[0]) * 12 + (b[1] - a[1])
for name, default_pw, firmware, support_end in devices:
    issues = []
    if default_pw: issues.append("default password")
    if months(firmware, TODAY) > 12: issues.append(f"firmware {months(firmware, TODAY)} months old")
    if months(TODAY, support_end) < 0: issues.append("out of support, plan replacement")
    print(f"{name:16}", "ok" if not issues else ", ".join(issues))
