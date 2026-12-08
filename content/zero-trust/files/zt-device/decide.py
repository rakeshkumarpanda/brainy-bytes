def decide(person_mfa, device, app):
    if not person_mfa:
        return "deny: sign in again"
    if app == "admin-portal":
        return "allow" if device == "paw" else "deny: admin only from a privileged workstation"
    if device in ("managed", "paw"):
        return "allow"
    if device == "personal":
        return "allow in browser, no downloads" if app != "payroll" else "deny: payroll needs a managed device"
    return "deny: unknown device"

for mfa, dev, app in [(True, "managed", "mail"), (True, "personal", "mail"), (True, "personal", "payroll"), (True, "managed", "admin-portal"), (True, "paw", "admin-portal")]:
    print(f"{dev:8} {app:12} -> {decide(mfa, dev, app)}")
