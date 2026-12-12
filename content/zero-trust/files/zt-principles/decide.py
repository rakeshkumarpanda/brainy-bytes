def decide(req):
    if not req["user_ok"]:
        return "deny"
    if not req["device_healthy"]:
        return "deny"
    if req["sensitivity"] == "high" and not req["phishing_resistant_mfa"]:
        return "step up"
    if req["risk"] > 70:
        return "step up"
    return "allow"

requests = [
    {"name": "Ana, managed laptop, payroll, passkey", "user_ok": True, "device_healthy": True, "sensitivity": "high", "phishing_resistant_mfa": True, "risk": 10},
    {"name": "Ana, old phone without updates", "user_ok": True, "device_healthy": False, "sensitivity": "low", "phishing_resistant_mfa": True, "risk": 10},
    {"name": "Ben, payroll with SMS code only", "user_ok": True, "device_healthy": True, "sensitivity": "high", "phishing_resistant_mfa": False, "risk": 20},
    {"name": "Ben, wiki, new country at 3 am", "user_ok": True, "device_healthy": True, "sensitivity": "low", "phishing_resistant_mfa": False, "risk": 85},
]
for r in requests:
    print(f"{decide(r):8} {r['name']}")
