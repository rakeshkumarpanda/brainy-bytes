# 6.5 Dates, times and time zones
# Example "dt_project" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from datetime import date, datetime, timedelta, UTC
from zoneinfo import ZoneInfo


def age(born, today):
    years = today.year - born.year
    if (today.month, today.day) < (born.month, born.day):   # birthday not reached yet
        years -= 1
    return years


print(age(date(2010, 12, 16), date(2026, 12, 15)), age(date(2010, 12, 15), date(2026, 12, 15)))

# a meeting saved once, in UTC, and shown to each person in their own zone
meeting = datetime(2026, 11, 2, 15, 0, tzinfo=UTC)
team = {"Asha": "Asia/Kolkata", "Ben": "America/New_York", "Chen": "Asia/Shanghai"}
for name, zone in team.items():
    local_time = meeting.astimezone(ZoneInfo(zone))
    print(f"{name:5} {local_time:%a %d %b %H:%M} ({local_time.tzname()})")

# working days between two dates (Monday to Friday)
start, end = date(2026, 12, 1), date(2026, 12, 31)
days = (start + timedelta(n) for n in range((end - start).days + 1))
print(sum(1 for d in days if d.weekday() < 5))
