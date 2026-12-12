# 3.2 Identity proofing and account recovery: IAL levels, deepfakes and the help desk
# Example "score" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A help desk risk check before any password or passkey reset
def reset_risk(req):
    score = 0
    reasons = []
    if req["new_phone_number"]:
        score += 30; reasons.append("asks to change the phone number")
    if req["privileged"]:
        score += 30; reasons.append("admin account")
    if req["urgent"]:
        score += 15; reasons.append("pressure: urgent")
    if not req["callback_ok"]:
        score += 25; reasons.append("refused a call back on the HR number")
    action = "manager plus video ID check" if score >= 50 else "call back, then reset" if score >= 20 else "normal reset"
    return score, action, reasons

requests = {
    "lost phone, staff": {"new_phone_number": True, "privileged": False, "urgent": False, "callback_ok": True},
    "urgent admin caller": {"new_phone_number": True, "privileged": True, "urgent": True, "callback_ok": False},
}
for name, r in requests.items():
    s, a, why = reset_risk(r)
    print(f"{name}: score {s} -> {a}")
    print("   because:", ", ".join(why))
