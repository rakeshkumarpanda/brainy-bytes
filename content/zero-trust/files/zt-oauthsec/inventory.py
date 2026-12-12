# 4.1 Securing OAuth: consent phishing, app governance and server hardening
# Example "inventory" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Review connected OAuth apps: flag the ones that deserve a closer look
apps = [
    {"name": "Calendar Sync", "verified": True, "scopes": ["Calendars.Read"], "users": 340, "last_used_days": 2},
    {"name": "PDF Helper Pro", "verified": False, "scopes": ["Mail.ReadWrite", "Files.ReadWrite.All"], "users": 3, "last_used_days": 1},
    {"name": "Old Survey Tool", "verified": True, "scopes": ["User.Read"], "users": 12, "last_used_days": 400},
]
HIGH = {"Mail.ReadWrite", "Files.ReadWrite.All", "Directory.ReadWrite.All", "full_access_as_app"}

for a in apps:
    flags = []
    if not a["verified"]:
        flags.append("unverified publisher")
    if HIGH & set(a["scopes"]):
        flags.append("high risk scopes")
    if a["last_used_days"] > 90:
        flags.append("unused, remove")
    print(f"{a['name']:15}", "OK" if not flags else "REVIEW: " + ", ".join(flags))
