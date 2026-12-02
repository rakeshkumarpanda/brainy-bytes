# 1.1 Ethics, law and authorisation: testing only what you are allowed to
# Example "window_check" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Is right now inside the agreed testing window? Times are in the client's time zone.
from datetime import datetime

WINDOW_START = datetime(2026, 12, 7, 9, 0)
WINDOW_END = datetime(2026, 12, 11, 18, 0)
QUIET_HOURS = range(12, 14)          # the client asked for no testing over lunch

def allowed(now):
    if not (WINDOW_START <= now <= WINDOW_END):
        return "no: outside the agreed dates"
    if now.weekday() >= 5:
        return "no: weekend"
    if now.hour in QUIET_HOURS:
        return "no: quiet hours"
    return "yes"

for t in ["2026-12-06 10:00", "2026-12-08 10:30", "2026-12-08 12:15", "2026-12-12 10:00"]:
    now = datetime.strptime(t, "%Y-%m-%d %H:%M")
    print(t, now.strftime("%A"), "->", allowed(now))
