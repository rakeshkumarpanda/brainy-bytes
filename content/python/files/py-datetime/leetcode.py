# 6.5 Dates, times and time zones
# LeetCode solutions for this chapter. Try each problem on leetcode.com before you read its answer.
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


# ================================================================== 2651. Calculate Delayed Arrival Time (Easy)
# https://leetcode.com/problems/calculate-delayed-arrival-time/
# Pattern: Add and wrap with mod 24
# Idea: A 24 hour clock wraps around, so the new hour is (arrival + delay) % 24.

def findDelayedArrivalTime(arrivalTime, delayedTime):
    return (arrivalTime + delayedTime) % 24


# ================================================================== 2224. Minimum Number of Operations to Convert Time (Easy)
# https://leetcode.com/problems/minimum-number-of-operations-to-convert-time/
# Pattern: Greedy on minutes
# Idea: Turn both times into minutes after midnight. Use as many 60 minute steps as fit, then 15, 5
# and 1.

def convertTime(current, correct):
    def minutes(t):
        h, m = map(int, t.split(":"))
        return h * 60 + m
    gap, ops = minutes(correct) - minutes(current), 0
    for step in (60, 15, 5, 1):
        ops += gap // step
        gap %= step
    return ops


# ================================================================== 2446. Determine if Two Events Have Conflict (Easy)
# https://leetcode.com/problems/determine-if-two-events-have-conflict/
# Pattern: Overlap of two intervals
# Idea: "HH:MM" strings of the same length compare in time order. Two intervals overlap when each
# starts before the other ends.

def haveConflict(event1, event2):
    return event1[0] <= event2[1] and event2[0] <= event1[1]


# ================================================================== 2409. Count Days Spent Together (Easy)
# https://leetcode.com/problems/count-days-spent-together/
# Pattern: Day of the year and an overlap
# Idea: Turn each "MM-DD" into a day of the year with a fixed (non leap) year, then the overlap is
# min(ends) minus max(starts) plus 1, or 0.

from datetime import date


def countDaysTogether(arriveAlice, leaveAlice, arriveBob, leaveBob):
    def day(s):
        m, d = map(int, s.split("-"))
        return date(2023, m, d).timetuple().tm_yday
    start = max(day(arriveAlice), day(arriveBob))
    end = min(day(leaveAlice), day(leaveBob))
    return max(0, end - start + 1)


# ================================================================== 2437. Number of Valid Clock Times (Easy)
# https://leetcode.com/problems/number-of-valid-clock-times/
# Pattern: Count the choices for hours and minutes
# Idea: Hours and minutes are independent. Count the hours 00 to 23 that fit the pattern, the
# minutes 00 to 59 that fit, and multiply.

def countTime(time):
    def fits(pattern, value):
        return all(p in ("?", v) for p, v in zip(pattern, value))
    hours = sum(fits(time[:2], f"{h:02d}") for h in range(24))
    mins = sum(fits(time[3:], f"{m:02d}") for m in range(60))
    return hours * mins


# ================================================================== 1736. Latest Time by Replacing Hidden Digits (Easy)
# https://leetcode.com/problems/latest-time-by-replacing-hidden-digits/
# Pattern: Try every time from late to early
# Idea: Only 1440 times exist. Walk from 23:59 down and return the first that fits the pattern.

def maximumTime(time):
    for t in range(1439, -1, -1):
        cand = f"{t // 60:02d}:{t % 60:02d}"
        if all(p in ("?", c) for p, c in zip(time, cand)):
            return cand
    return ""


# ================================================================== 3114. Latest Time You Can Obtain After Replacing Characters (Easy)
# https://leetcode.com/problems/latest-time-you-can-obtain-after-replacing-characters/
# Pattern: The same search on a 12 hour clock
# Idea: The hours now go from 00 to 11. Try every minute of a 12 hour day from the end.

def findLatestTime(s):
    for t in range(12 * 60 - 1, -1, -1):
        cand = f"{t // 60:02d}:{t % 60:02d}"
        if all(p in ("?", c) for p, c in zip(s, cand)):
            return cand
    return ""


# ================================================================== 949. Largest Time for Given Digits (Medium)
# https://leetcode.com/problems/largest-time-for-given-digits/
# Pattern: Try every order of four digits
# Idea: There are only 4! = 24 orders. Keep the valid ones (hour under 24, minute under 60) and take
# the largest.

from itertools import permutations


def largestTimeFromDigits(arr):
    best = -1
    for a, b, c, d in permutations(arr):
        h, m = a * 10 + b, c * 10 + d
        if h < 24 and m < 60:
            best = max(best, h * 60 + m)
    return "" if best < 0 else f"{best // 60:02d}:{best % 60:02d}"


# ================================================================== 681. Next Closest Time (Medium)
# https://leetcode.com/problems/next-closest-time/
# Pattern: Step forward one minute at a time
# Idea: At most 1440 minutes. Move forward one minute (wrapping at midnight) until every digit of
# the new time is one of the original digits.

def nextClosestTime(time):
    allowed = set(time.replace(":", ""))
    t = int(time[:2]) * 60 + int(time[3:])
    while True:
        t = (t + 1) % 1440
        cand = f"{t // 60:02d}:{t % 60:02d}"
        if set(cand.replace(":", "")) <= allowed:
            return cand


# ================================================================== 1904. The Number of Full Rounds You Have Played (Medium)
# https://leetcode.com/problems/the-number-of-full-rounds-you-have-played/
# Pattern: Round up the start, round down the end
# Idea: Rounds start every 15 minutes. If you log out before you log in, you played past midnight,
# so add 1440 to the end. Count the 15 minute marks between ceil(start) and floor(end).

def numberOfRounds(loginTime, logoutTime):
    def minutes(t):
        return int(t[:2]) * 60 + int(t[3:])
    start, end = minutes(loginTime), minutes(logoutTime)
    if end < start:
        end += 1440
    first = (start + 14) // 15
    last = end // 15
    return max(0, last - first)


if __name__ == "__main__":
    results = []
    results.append(check("2651. Calculate Delayed Arrival Time", [('findDelayedArrivalTime(15, 5)', 20), ('findDelayedArrivalTime(13, 11)', 0)]))
    results.append(check("2224. Minimum Number of Operations to Convert Time", [('convertTime("02:30", "04:35")', 3), ('convertTime("11:00", "11:01")', 1)]))
    results.append(check("2446. Determine if Two Events Have Conflict", [('haveConflict(["01:15", "02:00"], ["02:00", "03:00"])', True), ('haveConflict(["10:00", "11:00"], ["14:00", "15:00"])', False)]))
    results.append(check("2409. Count Days Spent Together", [('countDaysTogether("08-15", "08-18", "08-16", "08-19")', 3), ('countDaysTogether("10-01", "10-31", "11-01", "12-31")', 0)]))
    results.append(check("2437. Number of Valid Clock Times", [('countTime("?5:00")', 2), ('countTime("0?:0?")', 100), ('countTime("??:??")', 1440)]))
    results.append(check("1736. Latest Time by Replacing Hidden Digits", [('maximumTime("2?:?0")', '23:50'), ('maximumTime("0?:3?")', '09:39'), ('maximumTime("1?:22")', '19:22')]))
    results.append(check("3114. Latest Time You Can Obtain After Replacing Characters", [('findLatestTime("1?:?4")', '11:54'), ('findLatestTime("0?:5?")', '09:59')]))
    results.append(check("949. Largest Time for Given Digits", [('largestTimeFromDigits([1, 2, 3, 4])', '23:41'), ('largestTimeFromDigits([5, 5, 5, 5])', ''), ('largestTimeFromDigits([0, 0, 0, 0])', '00:00')]))
    results.append(check("681. Next Closest Time", [('nextClosestTime("19:34")', '19:39'), ('nextClosestTime("23:59")', '22:22')]))
    results.append(check("1904. The Number of Full Rounds You Have Played", [('numberOfRounds("09:31", "10:14")', 1), ('numberOfRounds("21:30", "03:00")', 22), ('numberOfRounds("00:47", "00:57")', 0)]))
    if all(results):
        print("Every solution passes its tests.")
