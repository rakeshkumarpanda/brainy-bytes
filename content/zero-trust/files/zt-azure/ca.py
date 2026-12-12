# 2.1 Microsoft Entra ID and Azure RBAC: roles, scopes, Conditional Access and PIM
# Example "ca" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A simplified Conditional Access decision: signals in, grant controls out
def conditional_access(s):
    if s["country"] in {"blocked-region"}:
        return "block"
    needs = []
    if s["role"] == "admin" or s["app"] == "azure-management":
        needs.append("phishing resistant MFA")
    elif s["risk"] in {"medium", "high"}:
        needs.append("MFA")
    if s["app"] == "payroll" and not s["compliant_device"]:
        return "block: compliant device required"
    return "grant with " + ", ".join(needs) if needs else "grant"

signals = [
    {"role": "user", "app": "mail", "risk": "low", "compliant_device": True, "country": "IN"},
    {"role": "admin", "app": "azure-management", "risk": "low", "compliant_device": True, "country": "IN"},
    {"role": "user", "app": "payroll", "risk": "low", "compliant_device": False, "country": "IN"},
    {"role": "user", "app": "mail", "risk": "high", "compliant_device": True, "country": "IN"},
]
for s in signals:
    print(f"{s['role']:5} {s['app']:16} risk={s['risk']:6} ->", conditional_access(s))
