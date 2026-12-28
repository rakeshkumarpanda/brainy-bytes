# 7.8 Security and privacy architecture
# Example "dates" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two calendars: which part of India's data law is in force on a day, and when a report after a leak is due.
from datetime import date, datetime, timedelta

PHASES = [(date(2026, 11, 13), "consent managers can register"),
          (date(2027, 5, 13), "duties of companies and rights of people")]
for today in (date(2026, 10, 1), date(2026, 12, 25), date(2027, 6, 1)):
    active = [text for start, text in PHASES if start <= today]
    waiting = [(start - today).days for start, _ in PHASES if start > today]
    print(today, "| in force:", "; ".join(active) or "only the first part", "| next part in", waiting[0] if waiting else 0, "days")

known = datetime(2027, 6, 4, 18, 30)                     # a Friday evening
due = known + timedelta(hours=72)
print("leak known:", known.strftime("%A %H:%M"), "| detailed report due:", due.strftime("%A %H:%M"))
asked = date(2027, 6, 4)
print("a request of a person, answered within 90 days: until", asked + timedelta(days=90))
