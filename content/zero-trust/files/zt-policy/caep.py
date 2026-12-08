# 2.1 The policy engine: PEP, PE, PA, trust algorithms and continuous evaluation
# Example "caep" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Continuous evaluation: a session is re-checked when a signal arrives, not only at sign in
sessions = {"s1": {"user": "ana", "app": "mail", "active": True},
            "s2": {"user": "ana", "app": "payroll", "active": True},
            "s3": {"user": "ben", "app": "mail", "active": True}}

def on_event(event):
    hit = 0
    for sid, s in sessions.items():
        if s["user"] == event["subject"] and s["active"]:
            if event["type"] in ("session-revoked", "credential-change") or (event["type"] == "device-compliance-change" and s["app"] == "payroll"):
                s["active"] = False
                hit += 1
    return hit

print("device became non compliant:", on_event({"type": "device-compliance-change", "subject": "ana"}), "session ended")
print("password reset by admin   :", on_event({"type": "credential-change", "subject": "ana"}), "session ended")
print("still active:", [sid for sid, s in sessions.items() if s["active"]])
