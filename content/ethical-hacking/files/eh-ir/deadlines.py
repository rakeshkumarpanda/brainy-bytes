# 2.1 Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned
# Example "deadlines" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Legal reporting clocks start when you become aware. Work out each deadline (check the exact rules that apply to you)
from datetime import datetime, timedelta

aware = datetime(2026, 12, 2, 9, 30)          # when the organisation became aware, local time
clocks = [("CERT-In (India)", timedelta(hours=6)), ("NIS2 early warning (EU)", timedelta(hours=24)),
          ("GDPR supervisory authority (EU)", timedelta(hours=72)), ("NIS2 incident notification (EU)", timedelta(hours=72))]
for name, d in clocks:
    print(f"{name:34} by {(aware + d).strftime('%a %d %b %H:%M')}")
print("US SEC: 4 business days after deciding the incident is material, not after becoming aware.")
