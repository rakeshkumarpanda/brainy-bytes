# 5.6 Debugging and incidents at a customer site
# Example "sevclock" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Set the severity from impact, then work out the response and update clocks from a made up support policy
from datetime import datetime, timedelta

POLICY = {  # severity: (first response, update every, target to mitigate), in minutes. A made up example policy.
    1: (15, 30, 240),
    2: (60, 60, 1440),
    3: (480, 1440, 7200),
    4: (1440, 0, 0),
}

def severity(users_pct, data_at_risk, workaround):
    if data_at_risk or users_pct >= 50:
        return 1
    if users_pct >= 10 and not workaround:
        return 2
    if users_pct >= 1:
        return 3
    return 4

opened = datetime(2026, 3, 9, 14, 5)
tickets = [("Assistant down for the whole claims team", 100, False, False),
           ("Refund tool fired from a pasted chat message", 2, True, False),
           ("German answers slow, English fine", 20, False, True),
           ("Typo in one help text", 0, False, True)]
for text, users, risk, work in tickets:
    sev = severity(users, risk, work)
    first, every, mitigate = POLICY[sev]
    line = f"SEV{sev}  respond by {opened + timedelta(minutes=first):%a %H:%M}"
    if every:
        line += f", update every {every} min, mitigate by {opened + timedelta(minutes=mitigate):%a %H:%M}"
    print(f"{line}\n      {text}")
