# 6.4 Build vs custom: what to productise and what to throw away
# Example "register" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The field script register: read each script's header and flag expired, ownerless or long lived one-offs
from datetime import date

TODAY = date(2026, 6, 1)
SCRIPTS = {
    "retention_cleanup.py": """# owner: none
# customers: bank
# expires: never
# purpose: nightly delete of closed accounts older than 7 years""",
    "ticket_import.py": """# owner: priya
# customers: insurer
# expires: 2026-04-30
# purpose: one time import of last year's tickets""",
    "dms_connector.py": """# owner: field-platform-team
# customers: bank, hospital, retailer, insurer
# expires: never
# purpose: connector to a common document system""",
}

def header(text):
    out = {}
    for line in text.splitlines():
        if line.startswith("# ") and ":" in line:
            key, value = line[2:].split(":", 1)
            out[key.strip()] = value.strip()
    return out

for name, text in SCRIPTS.items():
    h = header(text)
    custs = [c.strip() for c in h["customers"].split(",")]
    flags = []
    if h["owner"] == "none":
        flags.append("NO OWNER")
    if h["expires"] == "never" and len(custs) == 1:
        flags.append("one customer, no end date: decide productise or retire")
    elif h["expires"] != "never" and date.fromisoformat(h["expires"]) < TODAY:
        flags.append(f"expired {h['expires']}, delete it")
    if len(custs) >= 3:
        flags.append(f"{len(custs)} customers: product candidate")
    print(f"{name:22s} {', '.join(flags) or 'ok'}")
