# 6.5 Dates, times and time zones
# Example "dt_calendar" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

import calendar
from datetime import date

print(calendar.isleap(2024), calendar.isleap(2100), calendar.isleap(2000))
print(calendar.leapdays(2000, 2101))           # leap years from 2000 up to 2100
print(calendar.monthrange(2026, 2))            # (weekday of the 1st, number of days)
print(calendar.day_name[date(2026, 12, 25).weekday()])
print(calendar.month(2026, 12))


def add_months(d, n):
    """Move n months, keeping the day if the month has it (31 Jan + 1 month = 28 Feb)."""
    y, m = divmod(d.month - 1 + n, 12)
    year, month = d.year + y, m + 1
    last = calendar.monthrange(year, month)[1]
    return d.replace(year=year, month=month, day=min(d.day, last))


print(add_months(date(2026, 1, 31), 1), add_months(date(2024, 1, 31), 1), add_months(date(2026, 11, 30), 3))
