# 2.1 Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned
# Example "timeline" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Build one timeline from logs written in different time zones, by converting everything to UTC (made up events)
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
raw = [("EDR", "2026-12-02 14:41:10", IST, "mass file renames on FS01"),
       ("VPN", "2026-12-02 08:55:02", timezone.utc, "sign in svc_backup from 203.0.113.7"),
       ("AD", "2026-12-02 14:32:40", IST, "svc_backup added to Domain Admins"),
       ("Email", "2026-12-01 21:03:00", timezone(timedelta(hours=-5)), "invoice email delivered to asha")]
events = []
for src, text, tz, what in raw:
    t = datetime.strptime(text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz).astimezone(timezone.utc)
    events.append((t, src, what))
for t, src, what in sorted(events):
    print(t.strftime("%Y-%m-%d %H:%M:%S UTC"), f"{src:5}", what)
