# 6.5 Dates, times and time zones
# Example "dt_dst" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from datetime import datetime, timedelta, UTC
from zoneinfo import ZoneInfo

london = ZoneInfo("Europe/London")

# UK clocks go forward on 29 March 2026: 01:00 becomes 02:00
before = datetime(2026, 3, 29, 0, 30, tzinfo=london)
print(before, before.tzname())
print((before + timedelta(hours=1)).tzname())  # wall clock maths: 01:30 does not exist
real = (before.astimezone(UTC) + timedelta(hours=1)).astimezone(london)
print(real, real.tzname())                     # true elapsed time: do maths in UTC

# UK clocks go back on 25 October 2026: 01:30 happens twice
first = datetime(2026, 10, 25, 1, 30, tzinfo=london, fold=0)
second = datetime(2026, 10, 25, 1, 30, tzinfo=london, fold=1)
print(first.tzname(), first.utcoffset())
print(second.tzname(), second.utcoffset())
print(second.astimezone(UTC) - first.astimezone(UTC))   # one hour apart

print(datetime(2026, 1, 15, 12, tzinfo=london).utcoffset(),
      datetime(2026, 7, 15, 12, tzinfo=london).utcoffset())
