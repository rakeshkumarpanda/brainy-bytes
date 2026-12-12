admins, admins_fido = 120, 102
apps, apps_sso = 340, 221
devices, managed = 4800, 4416

def pct(part, whole):
    return round(100 * part / whole)

print("admins with phishing resistant MFA:", pct(admins_fido, admins), "percent")
print("apps behind single sign on       :", pct(apps_sso, apps), "percent")
print("devices managed and healthy      :", pct(managed, devices), "percent")
