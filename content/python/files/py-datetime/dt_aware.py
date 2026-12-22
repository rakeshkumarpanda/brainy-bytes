# 6.5 Dates, times and time zones
# Example "dt_aware" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from datetime import datetime, timedelta, timezone, UTC
from zoneinfo import ZoneInfo

naive = datetime(2026, 7, 1, 19, 30)
print(naive.tzinfo, naive.utcoffset())         # naive: no zone, so no offset

kolkata = ZoneInfo("Asia/Kolkata")
match = datetime(2026, 7, 1, 19, 30, tzinfo=kolkata)   # 7:30 pm in India
print(match, match.tzname())

for city in ["Europe/London", "America/New_York", "Asia/Tokyo"]:
    there = match.astimezone(ZoneInfo(city))   # same moment, other clock
    print(f"{city:17} {there:%Y-%m-%d %H:%M} {there.tzname()}")

print(match.astimezone(UTC))                   # UTC is the shared reference
same = datetime(2026, 7, 1, 14, 0, tzinfo=UTC)
print(same == match)                           # equal: the same instant

fixed = timezone(timedelta(hours=5, minutes=30))   # a fixed offset, no rules
print(datetime(2026, 7, 1, 19, 30, tzinfo=fixed).isoformat())
