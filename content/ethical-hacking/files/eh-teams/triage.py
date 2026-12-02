# 1.2 Red, Blue, Purple and White teams in real time
# Example "triage" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A Tier 1 analyst's queue: sort alerts by severity times how important the machine is
alerts = [
    {"id": "A-101", "rule": "sign in from new country", "sev": 3, "asset": "laptop of a sales user"},
    {"id": "A-102", "rule": "antivirus blocked a file", "sev": 2, "asset": "kiosk PC"},
    {"id": "A-103", "rule": "many failed admin sign ins", "sev": 4, "asset": "domain controller"},
    {"id": "A-104", "rule": "new admin account created", "sev": 4, "asset": "payroll server"},
    {"id": "A-105", "rule": "large upload at night", "sev": 3, "asset": "file server"},
]
CRITICAL = {"domain controller": 5, "payroll server": 5, "file server": 4, "laptop of a sales user": 2, "kiosk PC": 1}

for a in alerts:
    a["score"] = a["sev"] * CRITICAL[a["asset"]]
for a in sorted(alerts, key=lambda a: -a["score"]):
    print(f'{a["score"]:3d}  {a["id"]}  {a["rule"]:28s} on {a["asset"]}')
