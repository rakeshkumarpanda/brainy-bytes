# 6.5 Dates, times and time zones
# Example "dt_basics" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from datetime import date, datetime, time, timedelta

launch = date(2026, 12, 15)                    # year, month, day
alarm = time(6, 30)                            # hour, minute (seconds default to 0)
train = datetime(2026, 12, 15, 21, 45)         # a date and a time together

print(launch, alarm, train)
print(launch.year, launch.month, launch.day, launch.weekday())   # Monday is 0
print(launch.isoweekday(), launch.strftime("%A"))               # Monday is 1 here
print(train.date(), train.time())

trip = timedelta(hours=17, minutes=30)         # a length of time, not a moment
print(train + trip)                            # 17.5 hours later is the next day
print(date(2027, 1, 1) - launch)               # date minus date gives a timedelta
print((date(2027, 1, 1) - launch).days, trip.total_seconds())
print(datetime.combine(launch, alarm))
