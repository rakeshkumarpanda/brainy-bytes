# 6.5 Dates, times and time zones
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Days until an event
# Write days_until(today, event) that takes two "YYYY-MM-DD" strings and returns the number of days
# from today to the event. Return 0 if the event is today and a negative number if it has passed.
# Use date.fromisoformat.
# Why it works: The starter only compares the day numbers, which breaks across months and leap
# years. Letting date do the counting is always safer than doing it by hand.

from datetime import date


def days_until(today, event):
    return (date.fromisoformat(event) - date.fromisoformat(today)).days


# ================================================================== task 2: Accept three date formats
# Write to_iso(text) that accepts a date written as "2026-12-15", "15/12/2026" (day first, as in
# India) or "15 Dec 2026", and returns the ISO form "2026-12-15". If none of the formats fits, or
# the date does not exist, return "invalid". Try each format with datetime.strptime and catch
# ValueError.
# Why it works: Real forms do this a lot. Keep the list short and say in the form which format you
# expect, because "03/04/2026" is still ambiguous between day first and month first.

from datetime import datetime

FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"]


def to_iso(text):
    for fmt in FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return "invalid"


# ================================================================== task 3: A meeting planner across time zones
# Write local_times(utc_text, zones). utc_text is an ISO time in UTC such as
# "2026-07-01T14:00:00+00:00". zones is a list of IANA names. Return a list of strings "Zone HH:MM",
# in the same order, with the local wall clock time in each zone. Use datetime.fromisoformat,
# ZoneInfo and astimezone. (On Windows, run pip install tzdata first.)
# Why it works: This is how calendar apps work: the meeting is saved once in UTC and every attendee
# sees it on their own clock. The same code is right in every season without any if statements about
# summer time.

from datetime import datetime
from zoneinfo import ZoneInfo


def local_times(utc_text, zones):
    t = datetime.fromisoformat(utc_text)
    return [f"{z} {t.astimezone(ZoneInfo(z)):%H:%M}" for z in zones]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Days until an event", [('days_until("2026-12-15", "2027-01-01")', 17), ('days_until("2026-12-15", "2026-12-15")', 0), ('days_until("2026-03-01", "2026-02-27")', -2), ('days_until("2024-02-28", "2024-03-01")', 2)]))
    results.append(check("Task 2: Accept three date formats", [('to_iso("2026-12-15")', '2026-12-15'), ('to_iso("15/12/2026")', '2026-12-15'), ('to_iso("5 Mar 2026")', '2026-03-05'), ('to_iso("31/02/2026")', 'invalid'), ('to_iso("tomorrow")', 'invalid')]))
    results.append(check("Task 3: A meeting planner across time zones", [('local_times("2026-07-01T14:00:00+00:00", ["Asia/Kolkata", "Europe/London"])', ['Asia/Kolkata 19:30', 'Europe/London 15:00']), ('local_times("2026-01-15T14:00:00+00:00", ["Europe/London", "America/New_York"])', ['Europe/London 14:00', 'America/New_York 09:00']), ('local_times("2026-12-31T20:00:00+00:00", ["Asia/Tokyo"])', ['Asia/Tokyo 05:00'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
