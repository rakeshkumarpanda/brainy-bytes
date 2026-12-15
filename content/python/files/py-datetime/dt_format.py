# 6.5 Dates, times and time zones
# Example "dt_format" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

from datetime import date, datetime, time

order = datetime(2026, 3, 7, 14, 5, 9)

print(order.isoformat())                       # the safe, sortable standard form
print(order.strftime("%d/%m/%Y %H:%M"))        # day/month/year, 24 hour clock
print(order.strftime("%I:%M %p on %a %d %b"))  # 12 hour clock with AM or PM
print(order.strftime("%Y-%m-%d"), order.strftime("%j"))   # day of the year

back = datetime.strptime("07/03/2026 14:05", "%d/%m/%Y %H:%M")   # text in, datetime out
print(back, back == order.replace(second=0))

print(datetime.fromisoformat("2026-03-07T14:05:09"))
print(datetime.fromisoformat("2026-03-07T14:05:09Z"))   # Z means UTC (accepted since 3.11)
print(date.strptime("2026-03-07", "%Y-%m-%d"))          # new in Python 3.14
print(time.strptime("14:05", "%H:%M"))                  # new in Python 3.14

try:
    datetime.strptime("31/02/2026", "%d/%m/%Y")         # 31 February does not exist
except ValueError as e:
    print("ValueError:", e)
