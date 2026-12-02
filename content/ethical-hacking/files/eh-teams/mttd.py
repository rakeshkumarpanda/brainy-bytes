# 1.2 Red, Blue, Purple and White teams in real time
# Example "mttd" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Mean time to detect (MTTD) and mean time to respond (MTTR) from a small incident list (made up)
from datetime import datetime as dt

incidents = [
    # (started, detected, contained)
    ("2026-03-02 09:10", "2026-03-02 09:40", "2026-03-02 11:10"),
    ("2026-03-09 22:05", "2026-03-10 08:15", "2026-03-10 09:00"),
    ("2026-03-17 14:00", "2026-03-17 14:12", "2026-03-17 14:50"),
    ("2026-03-25 03:30", "2026-03-25 03:45", "2026-03-25 05:15"),
]

def minutes(a, b):
    f = "%Y-%m-%d %H:%M"
    return (dt.strptime(b, f) - dt.strptime(a, f)).total_seconds() / 60

detect = [minutes(s, d) for s, d, c in incidents]
respond = [minutes(d, c) for s, d, c in incidents]
for i, (a, b) in enumerate(zip(detect, respond), 1):
    print(f"incident {i}: detected after {a:5.0f} min, contained {b:4.0f} min later")
print(f"MTTD = {sum(detect) / len(detect):.1f} min   MTTR = {sum(respond) / len(respond):.1f} min")
