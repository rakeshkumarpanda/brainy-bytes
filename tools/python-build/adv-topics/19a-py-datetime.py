# Advanced Python 6.5: dates, times and time zones. Checked against the Python 3.14 documentation of datetime
# (date, time, datetime, timedelta, timezone, datetime.UTC from 3.11, fromisoformat accepting most ISO 8601 forms
# from 3.11, utcnow and utcfromtimestamp deprecated in 3.12, date.strptime and time.strptime added in 3.14, the fold
# attribute of PEP 495), zoneinfo (PEP 615, Python 3.9) and the IANA time zone database, time (monotonic, perf_counter,
# time, the epoch), calendar, and the rules for daylight saving time in the UK (last Sunday of March and October,
# 01:00 UTC) and the US (second Sunday of March, first Sunday of November). India uses UTC+05:30 all year.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, lc, leet, files, grow, leet_items

chapter('py-datetime')
K = Kit()

K.code('dt_basics', r'''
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
''')

K.code('dt_format', r'''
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
''')

K.code('dt_aware', r'''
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
''')

K.code('dt_dst', r'''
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
''')

K.code('dt_clocks', r'''
import time
from datetime import datetime, UTC

print(time.gmtime(0)[:3])                      # the Unix epoch: 1 January 1970, UTC
stamp = 1_800_000_000                          # seconds since the epoch
print(datetime.fromtimestamp(stamp, UTC))
print(datetime(2026, 12, 15, tzinfo=UTC).timestamp())

start = time.perf_counter()                    # a stopwatch: only differences matter
total = sum(i * i for i in range(100))
took = time.perf_counter() - start
print(total, took > 0)

m1 = time.monotonic()                          # never jumps back, even if the clock is changed
time.sleep(0.05)
print(time.monotonic() - m1 >= 0.05)
print(2**31 - 1, datetime.fromtimestamp(2**31 - 1, UTC))   # the year 2038 limit of 32 bit time
''')

K.code('dt_calendar', r'''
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
''')

K.code('dt_project', r'''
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
''')

WHY_TZ = 'It needs the time zone database (tzdata), which the Python inside this page does not have. Your own Python has it on Linux and macOS, and on Windows after pip install tzdata.'

K.lesson('idea', 'Dates and times: moments, lengths and clocks', f'''
<h3>Ringing up the aunt in Australia</h3>
<p>It is Sunday afternoon, three o&rsquo;clock, and you want to ring up your aunt in Sydney for her birthday. You dial, and a sleepy voice answers. It is one in the morning there. And her birthday was yesterday.</p>
<p>You both live in the same moment. If you snap your fingers, you do it at the same time for both of you. But the clocks on your walls show different numbers, and even the calendar pages are different. Time itself is simple. What people write on their walls is complicated.</p>
<p>Nearly all the mistakes that programs make with dates come from mixing up three things. A moment: now, when the finger snaps. A clock reading: &ldquo;15:00 on Sunday&rdquo;, as it hangs on somebody&rsquo;s wall. And a length: &ldquo;three hours&rdquo;. In this chapter we will keep these three apart, and then almost everything becomes easy.</p>
{src('Python 3.14 documentation of datetime, zoneinfo, time and calendar, PEP 495 (fold), PEP 615 (zoneinfo), and the IANA time zone database.')}
{wwh('Python has a <b>datetime</b> module with four main types: <b>date</b> (a day on the calendar), <b>time</b> (a time of day), <b>datetime</b> (both together) and <b>timedelta</b> (a length of time, such as 3 days or 90 minutes). The <b>zoneinfo</b> module adds real time zones, and the <b>time</b> and <b>calendar</b> modules add clocks and calendar facts.',
     'Almost every program meets dates: a train ticket, a bank statement, an exam deadline, a log line, a birthday reminder. Dates look simple but hide traps. February has 28 or 29 days, India is 5 hours 30 minutes ahead of London in winter but only 4 hours 30 minutes ahead in summer, and some clock times happen twice or never in one night. Getting this wrong books people on the wrong flight or charges a customer twice.',
     'Store and calculate moments in <b>UTC</b> (the world reference clock), attach a real time zone with ZoneInfo when you read a time from a person, convert to their own zone only when you show it, and send dates between programs as ISO 8601 text such as 2026-12-15T10:30:00+05:30.')}
{scene('A cricket match for fans everywhere', '<p>A match starts at 7:30 pm in Mumbai. A fan in London, one in New York and one in Tokyo all want to know when to switch on the TV. The match happens at <b>one moment</b>, but each fan reads a different number on their wall clock. Python models exactly that: one aware datetime, shown with astimezone() in as many zones as you like.</p>')}
{viz('pydatetime')}
<p>Type in a clock time and choose the city in which this clock hangs. Then go through the steps. At first it is a bare reading with no city, and nobody can say which moment it means. Only when the city is added does it become a moment. After that you see the same moment on the clocks of the other cities.</p>
{run('dt_basics')}
<h3>The four building blocks</h3>
<p><code>date</code> is a page of the calendar. <code>time</code> is the position of the hands. <code>datetime</code> is both together. And <code>timedelta</code> is a length: seventeen and a half hours.</p>
<p>With these one can calculate as in everyday life. Moment plus length gives a moment: departure 21:45 plus 17.5 hours is 15:15 the next day. Moment minus moment gives a length: from 15 December to New Year it is 17 days. Moment plus moment makes no sense, and Python refuses it. What would Tuesday plus Friday be?</p>
<p>Look at the two lines for the day of the week. <code>weekday()</code> says 1, <code>isoweekday()</code> says 2, and both mean Tuesday. One begins to count with 0 on Monday, the other with 1. This is a source of errors that are always off by exactly one day.</p>
{table(['Type', 'Holds', 'Example'], [
    ['date', 'year, month, day', 'date(2026, 12, 15)'],
    ['time', 'hour, minute, second, microsecond', 'time(6, 30)'],
    ['datetime', 'a date and a time, and maybe a zone', 'datetime(2026, 12, 15, 21, 45)'],
    ['timedelta', 'days, seconds, microseconds (a length)', 'timedelta(hours=17, minutes=30)'],
    ['timezone, ZoneInfo', 'an offset or a full set of zone rules', 'ZoneInfo("Asia/Kolkata")']])}
''', kw=['datetime', 'date', 'time', 'timedelta', 'moment', 'duration', 'time zone', 'UTC', 'ISO 8601'])

K.lesson('format', 'Text to dates and back: strftime, strptime and ISO 8601', f'''
<h3>03/04</h3>
<p>A friend from America writes to you: &ldquo;See you on 03/04.&rdquo; You are standing at the station on the third of April. She had been there on the fourth of March.</p>
<p>Dates as text are ambiguous. That is why there are two translators: <code>strftime</code> makes a text out of a date, and <code>strptime</code> a date out of a text. The f stands for &ldquo;format&rdquo; and the p for &ldquo;parse&rdquo;, to take apart.</p>
{run('dt_format')}
<p>You describe the pattern with small abbreviations. <code>%d</code> is the day, <code>%m</code> the month, <code>%Y</code> the year with four digits. Watch out for upper and lower case: <code>%m</code> is the month, <code>%M</code> is the minute. Whoever mixes them up gets a file named after a month 47.</p>
<p><code>isoformat()</code> gives <code>2026-03-07T14:05:09</code>. This is the spelling on which the world has agreed: from large to small, year, month, day, hour, minute, second. It has a pleasant property. If you sort such texts alphabetically, they are also sorted by time. This is why photographs and backups should be named in this way.</p>
<p>The last line shows that <code>strptime</code> does not only look at the form. 31 February has the right form and does not exist, and so there is a ValueError.</p>
{table(['Code', 'Means', 'Code', 'Means'], [
    ['%Y', 'Year with century, 2026', '%m', 'Month as two digits, 03'],
    ['%d', 'Day of the month, 07', '%H', 'Hour on a 24 hour clock, 14'],
    ['%I, %p', 'Hour on a 12 hour clock, AM or PM', '%M, %S', 'Minute, second'],
    ['%a, %A', 'Short and full weekday name', '%b, %B', 'Short and full month name'],
    ['%j', 'Day of the year, 001 to 366', '%z, %Z', 'UTC offset (+0530), zone name']])}
{note('Remember the pair: str<b>f</b>time <b>f</b>ormats a date into text, str<b>p</b>time <b>p</b>arses text into a date. strptime also checks the date is real, so "31/02/2026" raises ValueError.', 'exam')}
{note('03/07/2026 is 3 July in India and the UK but March 7 in the US. For anything a program stores or sends, use ISO 8601 (2026-03-07). It cannot be misread and sorts correctly as plain text.', 'warn')}
<h3>A simple rule for texts with dates</h3>
<p>Let people type and see dates in the way they are used to. But inside the program, in files, in databases and between programs, only the ISO spelling should occur. Translate at the entrance and at the exit, exactly once. It is the same rule as with the decimal comma and with the encodings: be friendly at the door and strict inside.</p>
''', kw=['strftime', 'strptime', 'format codes', 'isoformat', 'fromisoformat', 'ISO 8601', 'date.strptime', 'parsing dates', 'ValueError'])

K.lesson('aware', 'Naive and aware: time zones with zoneinfo', f'''
<h3>A clock without a label</h3>
<p>You find a clock in a drawer. It shows 19:30, and it is running correctly. But you do not know from which city it comes. What time is it now? You cannot say. You have a reading without a place.</p>
<p>Such a <code>datetime</code> is called naive. It is not wrong, but it does not know where it is hanging. If one attaches a label, &ldquo;Kolkata&rdquo;, it becomes aware, and now it stands for one single exact moment.</p>
{local('dt_aware', WHY_TZ)}
<p>The match begins at 19:30 in Kolkata. With <code>astimezone</code> you ask: what do the clocks elsewhere show at this moment? 15:00 in London, 10:00 in New York, 23:00 in Tokyo. The moment has not changed. The comparison <code>same == match</code> therefore prints True, although one says 14:00 and the other 19:30.</p>
{versus('Two kinds of datetime', ['', 'Naive', 'Aware'], [
    ['tzinfo', 'None', 'A timezone or a ZoneInfo'],
    ['Means', '"19:30 somewhere"', '"19:30 in Kolkata", one exact moment'],
    ['Compare or subtract with the other kind', 'TypeError', 'TypeError'],
    ['Good for', 'Alarm clocks, opening hours, birthdays', 'Logs, bookings, meetings, anything between people']],
    'store aware datetimes in UTC, convert with astimezone() at the edges.')}
<h3>Giving a label or converting</h3>
<p>There are two operations that look alike and do quite different things.</p>
<p><code>replace(tzinfo=...)</code> attaches a label. The hands stay where they are. &ldquo;This clock is from Kolkata.&rdquo;</p>
<p><code>astimezone(...)</code> converts. The hands move, the moment remains. &ldquo;What does it say in London at that same moment?&rdquo;</p>
<p>If you use the first when the second is wanted, you shift the moment by hours, and nothing complains. Ask yourself each time: do I want to say where this clock comes from, or do I want to look at another clock?</p>
{table(['Tool', 'Use it for'], [
    ['datetime.UTC (3.11+)', 'The UTC zone, the same object as timezone.utc'],
    ['ZoneInfo("Europe/London")', 'A real zone with its full history of offsets and daylight saving rules'],
    ['timezone(timedelta(hours=5, minutes=30))', 'A fixed offset with no rules, fine for India, wrong for London'],
    ['dt.replace(tzinfo=z)', 'Say which zone a naive time was meant in (the clock numbers stay the same)'],
    ['dt.astimezone(z)', 'Show the same moment on another clock (the numbers change)']])}
{note('datetime.utcnow() and utcfromtimestamp() return NAIVE datetimes that only look like UTC, so they were deprecated in Python 3.12. Write datetime.now(UTC) instead.', 'warn')}
<h3>The rule that solves most problems</h3>
<p>There is one clock on which everybody has agreed, and it has no summer time and no exceptions: UTC. Store every moment in UTC. Calculate in UTC. Convert to the local time only when a person is going to look at it. Think of a warehouse in which everything is stored in the same boxes, and only at the counter is it wrapped the way the customer likes it.</p>
''', kw=['naive datetime', 'aware datetime', 'tzinfo', 'zoneinfo', 'ZoneInfo', 'IANA', 'tzdata', 'astimezone', 'replace', 'UTC', 'utcnow deprecated'])

K.lesson('dst', 'Daylight saving time: missing and repeated hours', f'''
<h3>The hour that does not exist</h3>
<p>Once a year somebody is standing in the kitchen in the morning and wondering why the cooker and the telephone do not agree. In spring the clocks in many countries jump forward by an hour. In London on 29 March 2026 it is 00:59 and a minute later 02:00. A quarter past one simply did not happen that night. In autumn it is the other way round. Then there is half past one twice.</p>
{local('dt_dst', WHY_TZ)}
<p>Go through the output, because it is subtle.</p>
<p>At 00:30 an hour is added. The naive way of calculating gives 01:30, a time that did not exist that night. The right way goes via UTC: there an hour is always an hour. The result is 02:30.</p>
<p>In autumn there are two &ldquo;01:30&rdquo;. Which one is meant? For this there is the small sign <code>fold</code>. 0 is the first time round, 1 the second. Between them there is a whole hour.</p>
{steps('What happens to UK clocks in 2026', [
    'Winter: London uses GMT, which is UTC+00:00.',
    'Sunday 29 March 2026 at 01:00 GMT the clocks jump to 02:00 BST. Times from 01:00 to 01:59 never happen that night.',
    'Summer: London uses BST, which is UTC+01:00. India is now only 4 hours 30 minutes ahead instead of 5 hours 30.',
    'Sunday 25 October 2026 at 02:00 BST the clocks go back to 01:00 GMT. Times from 01:00 to 01:59 happen twice.',
    'Python marks the second 01:30 with fold=1 (PEP 495). fold=0 is the first one.'])}
{note('Adding timedelta(hours=1) to an aware datetime moves the <b>wall clock</b>, not the real time. For true elapsed time, convert to UTC, add, and convert back. That is why servers keep everything in UTC.', 'tip')}
<h3>Where this costs money</h3>
<p>A night watchman works from 22:00 to 06:00. How many hours is that? Eight, one would say. In the night in March it is seven, in October nine. Whoever calculates with the wall clock pays him wrongly twice a year.</p>
<p>A medicine is to be given every six hours. The machine calculates with the wall clock, and in October there are seven hours in between. A backup starts every night at 01:30. In March it does not run, in October it runs twice. None of these mistakes shows itself in a test in June.</p>
<h3>What you can learn from this for appointments</h3>
<p>There is one important exception to the UTC rule. If you enter &ldquo;Dentist, 9 June 2028, 10 o&rsquo;clock in Lisbon&rdquo;, then you do not mean a moment but a wall clock in Lisbon. If the government abolishes summer time by then, the dentist will still open at ten by the clock on the wall. Therefore, for appointments in the future, store the clock time and the name of the city. For things that have already happened, UTC is enough.</p>
{deep('Where the zone rules come from', '<p>Time zone rules are political: countries change them, sometimes with only weeks of warning. The <b>IANA time zone database</b> (also called tzdata or the Olson database) records every change since 1970 for zones such as Asia/Kolkata and America/New_York. It is updated several times a year. zoneinfo reads it from the operating system, or from the tzdata package on PyPI when the system has none (Windows). Keep it updated, or your program will show the wrong time after a country changes its rules.</p>')}
''', kw=['daylight saving time', 'DST', 'BST', 'GMT', 'fold', 'PEP 495', 'ambiguous time', 'missing time', 'wall clock', 'IANA database', 'tzdata'])

K.lesson('clocks', 'Clocks and timers: time, monotonic and perf_counter', f'''
<h3>The wall clock and the stopwatch</h3>
<p>A sports teacher does not measure the hundred metres with the clock in the gym. Somebody could put it right just at that moment, and then a child would have run minus three seconds. He takes a stopwatch. It does not know what time it is. It only knows how much has passed.</p>
<p>In the computer there are also both.</p>
{run('dt_clocks')}
<p><code>time.time()</code> is the wall clock. It counts the seconds since 1 January 1970 in UTC, and this moment is called the epoch. The computer compares it from time to time with others on the internet, and in doing so it can jump, also backwards.</p>
<p><code>time.monotonic()</code> and <code>time.perf_counter()</code> are stopwatches. Their number alone means nothing. Only the difference counts, and it can never be negative.</p>
{table(['Function', 'Gives', 'Use it for'], [
    ['time.time()', 'Seconds since 1 January 1970 UTC (the epoch)', 'Timestamps to store or send'],
    ['time.monotonic()', 'Seconds from an unknown start, never goes back', 'Timeouts and retry delays'],
    ['time.perf_counter()', 'The most precise stopwatch', 'Measuring how long code takes'],
    ['time.sleep(s)', 'Waits s seconds', 'Pauses, polling, rate limits'],
    ['datetime.now(UTC)', 'The current moment as an aware datetime', 'Logs and records']])}
{note('Never measure durations with datetime.now() or time.time(). The computer clock can be corrected by the network time service, or changed by hand, and then your "duration" goes negative. monotonic and perf_counter cannot go backwards.', 'warn')}
<h3>A date in the calendar of programmers</h3>
<p>The last line prints 19 January 2038, 03:14:07. Many old systems store the seconds in 32 bits, and at this second the number is full. A second later it jumps to 1901. In Python you do not have to worry about this, because its numbers have no upper limit. But in washing machines, lifts and old databases there are such counters, and you may still experience people having to look for them. The same thing had happened before, with two-digit years, when 1999 ended.</p>
<h3>Storing times so that nobody suffers later</h3>
<p>Whoever stores a point in time should decide beforehand what it is. There are three kinds, and they want different treatment.</p>
<ul><li>Something that happened. A payment, a login, a measurement. Store it in UTC. It is a point on the world&rsquo;s time axis, and it never changes.</li><li>An appointment in the future at one place. The dentist on 12 May at 9 o&rsquo;clock in Lisbon. Store the local time and the name of the time zone. If the government abolishes the change of the clocks before then, the appointment remains at 9 o&rsquo;clock.</li><li>A day without a time. A birthday, a public holiday. Store a <code>date</code> and nothing else. If you make midnight UTC out of a birthday, the person in New York is a day younger.</li></ul>
<p>Most of the terrible stories about dates come from treating one kind like another.</p>
''', kw=['time.time', 'epoch', 'Unix time', 'timestamp', 'monotonic', 'perf_counter', 'sleep', 'year 2038', 'clock'])

K.lesson('calendar', 'Calendars, leap years and month maths', f'''
<h3>Thirty days have September</h3>
<p>Months are of unequal length, and years too. This is not the fault of the programmers but of the sun. The earth does not need a whole number of days for one orbit, but roughly 365.2422.</p>
{run('dt_calendar')}
<p>A leap year every four years is a little too much. So every hundredth is left out. That is a little too little. So every four hundredth is kept after all. That is why 2000 was a leap year and 2100 will not be one.</p>
{steps('The leap year rule (Gregorian calendar)', [
    'A year divisible by 4 is a leap year: 2024, 2028.',
    'Except a year divisible by 100 is not: 1900, 2100.',
    'Except a year divisible by 400 is a leap year again: 2000, 2400.',
    'So 2100 has no 29 February, which is why calendar.isleap(2100) is False.'])}
<h3>What is one month after 31 January</h3>
<p>Try to answer this before you read on. 28 February? 3 March? The question has no right answer, only an agreement. That is why <code>timedelta</code> does not know any months. The function <code>add_months</code> lays down a rule: the same day, or the last one that the month has.</p>
<p>This rule has a peculiarity. From 31 January one month forward is 28 February. One month back from there is 28 January. So you do not arrive where you started. If somebody has a contract with payment on the 31st, never calculate from month to month. Always calculate from the original date: plus one month, plus two months, plus three. Otherwise he pays on the 28th for ever after the first February.</p>
{note('timedelta has no "months", because months have different lengths. Write a small helper like add_months, decide what 31 January plus one month should be (here 28 or 29 February), and test it. The third party package python-dateutil has relativedelta for this.', 'tip')}
''', kw=['calendar', 'leap year', 'isleap', 'monthrange', 'weekday', 'add months', 'relativedelta', 'Gregorian calendar'])

K.lesson('project', 'Real world: ages, meetings and working days', f'''
<h3>Three questions from real life</h3>
{local('dt_project', WHY_TZ)}
<p>How old is somebody? The difference of the years is not enough. If the birthday has not been yet this year, one must be taken off. The program compares the pairs (month, day), and in this way December needs no special treatment. The one was born on 16 December and is still 15 on the 15th. The other is 16.</p>
<p>When is the meeting? It is stored once, in UTC. Each person sees their own clock. In the output New York shows 10:00 with EST and not EDT, because on 1 November the clocks there had been put back. The program did not have to know this. The database with the time zones knows it.</p>
<p>How many working days are there? Go through all the days, count those from Monday to Friday. December 2026 has 23. Public holidays are not included, because they are different from country to country, in India even from state to state, and they belong in a list that somebody maintains.</p>
{note('The age function compares (month, day) tuples. Tuples compare item by item, so the birthday check is one line and has no special case for December.', 'tip')}
{deep('Dates in test automation', '<p>Tests that call datetime.now() pass today and fail at midnight, at month end or on 29 February. Pass the current time into your functions as an argument (as age does with today), or freeze time in tests with a library such as time-machine or freezegun. Run date tests with several zones, including one with half hour offsets like Asia/Kolkata and one with daylight saving like Europe/London.</p>')}
<h3>A wrong belief: I will quickly write this myself</h3>
<p>A day has 86,400 seconds, so three days are three times that. It sounds so simple that one does it. It is wrong twice a year. &ldquo;The offset for India is five and a half hours, I&rsquo;ll add it by hand.&rdquo; It works for India, and for London it is wrong from March to October. Everything in this chapter has been programmed by hand thousands of times, and almost every time it was wrong. Date calculations are among the few areas in which &ldquo;I would rather use the library&rdquo; is always the right answer.</p>
''', kw=['age calculation', 'meeting planner', 'working days', 'business days', 'testing dates', 'freezegun', 'time-machine', 'dependency injection'])

K.lesson('maths', 'The maths: day numbers and offsets', f'''
<h3>Numbering the days</h3>
<p>The simplest way of dealing with dates is to number the days consecutively. The first of January of the year 1 is number 1. Every day has a number, and the question of how many days lie between two dates is a subtraction. Months and leap years no longer matter.</p>
{fxs(fx('Days between dates', 'd2 &minus; d1 = (ordinal of d2) &minus; (ordinal of d1)', 'date.toordinal() counts days from 1 January of year 1, so subtracting dates is subtracting two whole numbers.', key=True),
     fx('Weekday', 'weekday = (ordinal + 6) mod 7, with Monday as 0', '1 January of year 1 was a Monday in this calendar.'),
     fx('Leap years in a range', 'L = &lfloor;n/4&rfloor; &minus; &lfloor;n/100&rfloor; + &lfloor;n/400&rfloor;', 'Leap years from year 1 to year n. 2000 to 2100: 25 leap years.', key=True),
     fx('UTC from local time', 'UTC = local &minus; offset', '19:30 in Kolkata (+05:30) is 14:00 UTC.', key=True),
     fx('Seconds in a day', '24 &times; 60 &times; 60 = 86,400', 'timedelta(days=1).total_seconds() is 86400.0.'),
     fx('The 2038 limit', '2<sup>31</sup> &minus; 1 = 2,147,483,647 seconds', 'A signed 32 bit counter of seconds from 1970 runs out on 19 January 2038 at 03:14:07 UTC.'))}
{steps('Worked example: when does a 19:30 match in Mumbai start in New York in July?', [
    'Mumbai uses UTC+05:30 all year.',
    'UTC = 19:30 &minus; 5:30 = 14:00 UTC.',
    'In July New York uses daylight time, EDT, which is UTC&minus;04:00.',
    '14:00 &minus; 4:00 = 10:00.',
    eq('10:00 in New York, the same morning')])}
<p>With time zones the direction is what people confuse. India is ahead with +05:30. To get to UTC you therefore subtract the offset. 19:30 minus 5:30 is 14:00. From UTC to New York you add its offset, and that is −4, so 10:00. Always go via UTC. Whoever tries to go directly from one city to another gets a sign wrong sooner or later.</p>
''', kw=['ordinal', 'day count', 'weekday formula', 'leap year count', 'offset', 'UTC conversion', '2038 problem', 'seconds per day'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the calendar page to world time</h3>
{ladder(
    '<p>Make dates and datetimes, read their parts, add a timedelta, and print with strftime.</p>',
    '<p>Parse with strptime and fromisoformat, compare and subtract dates, and know naive from aware.</p>',
    '<p>Use ZoneInfo, keep data in UTC, handle daylight saving gaps and folds, and choose the right clock for timing.</p>',
    '<p>Know the IANA database, leap seconds and why UTC uses them, the 2038 problem, calendar arithmetic edge cases, and how to test code that depends on time.</p>')}
{grow('Build and print dates.', 'Parse, compare and convert zones.', 'Design time safe systems and tests.')}
<h3>A second example: the sleeper train from Vienna</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Vienna Liesl works for a small company that sells tickets for night trains. Departure in Vienna at 21:40, arrival in Rome at 9:05. The duration is on every ticket: 11 hours and 25 minutes. It is calculated by the program, arrival minus departure.</p>
<p>On the last Sunday in October a customer writes. The train had taken 12 hours and 25 minutes, and he wants compensation for an hour&rsquo;s delay. It had been punctual to the minute. That night had simply been an hour longer, and at three o&rsquo;clock the train had stood still at a station and waited, so as not to be too early. In the program the times were naive, clocks without a label. Liesl attaches a label to each of them and calculates the duration via UTC. For this one night the ticket now says 12 hours and 25 minutes.</p>
<p>In spring a new connection to Bucharest is added. Romania is an hour ahead. The duration is wrong by an hour again, this time every day. She had given all the clocks the label Vienna, including the one in Bucharest. Now each station has its own time zone in the table.</p>
<p>In summer a woman from Texas complains. Her ticket says 7/8, and so she stands on the platform in Vienna on 8 July. Her train leaves on 7 August. From this day on &ldquo;7 August 2026&rdquo; is written on the tickets, with the name of the month.</p>
<p>At the end there is a sheet of paper on the wall beside her desk. It has three lines. &ldquo;Which clock? Which city? In words.&rdquo; Whoever writes something with a date in it has to walk past it.</p>
<h3>What you should take with you</h3>
<ul><li>Keep three things apart: a moment, a clock reading, a length.</li><li>A reading without a zone is not a moment. Attach a zone with <code>ZoneInfo</code>.</li><li>Store and calculate in UTC. Convert only for people&rsquo;s eyes.</li><li>For appointments in the future store the clock time and the city.</li><li>Between programs only <code>2026-03-07</code>. For people the name of the month.</li><li>For measuring take <code>perf_counter</code> or <code>monotonic</code>, never the wall clock.</li><li>&ldquo;One month later&rdquo; is an agreement. Always calculate from the original date.</li><li><code>datetime.now(UTC)</code>, not <code>utcnow()</code>.</li></ul>
<p>Something for today: calculate how many days old you are, and on which date you will reach the next round thousand. After that find out on which day of the week it is, and whether you should bake a cake.</p>
''', kw=['beginner', 'expert', 'leap seconds', 'time safe design'])

lc(2651, 'Calculate Delayed Arrival Time', 'calculate-delayed-arrival-time', 'e', 'Add and wrap with mod 24', 'A 24 hour clock wraps around, so the new hour is (arrival + delay) % 24.', r'''
def findDelayedArrivalTime(arrivalTime, delayedTime):
    return (arrivalTime + delayedTime) % 24
''', [('findDelayedArrivalTime(15, 5)', 20), ('findDelayedArrivalTime(13, 11)', 0)])
lc(2224, 'Minimum Number of Operations to Convert Time', 'minimum-number-of-operations-to-convert-time', 'e', 'Greedy on minutes', 'Turn both times into minutes after midnight. Use as many 60 minute steps as fit, then 15, 5 and 1.', r'''
def convertTime(current, correct):
    def minutes(t):
        h, m = map(int, t.split(":"))
        return h * 60 + m
    gap, ops = minutes(correct) - minutes(current), 0
    for step in (60, 15, 5, 1):
        ops += gap // step
        gap %= step
    return ops
''', [('convertTime("02:30", "04:35")', 3), ('convertTime("11:00", "11:01")', 1)])
lc(2446, 'Determine if Two Events Have Conflict', 'determine-if-two-events-have-conflict', 'e', 'Overlap of two intervals', '"HH:MM" strings of the same length compare in time order. Two intervals overlap when each starts before the other ends.', r'''
def haveConflict(event1, event2):
    return event1[0] <= event2[1] and event2[0] <= event1[1]
''', [('haveConflict(["01:15", "02:00"], ["02:00", "03:00"])', True), ('haveConflict(["10:00", "11:00"], ["14:00", "15:00"])', False)])
lc(2409, 'Count Days Spent Together', 'count-days-spent-together', 'e', 'Day of the year and an overlap', 'Turn each "MM-DD" into a day of the year with a fixed (non leap) year, then the overlap is min(ends) minus max(starts) plus 1, or 0.', r'''
from datetime import date


def countDaysTogether(arriveAlice, leaveAlice, arriveBob, leaveBob):
    def day(s):
        m, d = map(int, s.split("-"))
        return date(2023, m, d).timetuple().tm_yday
    start = max(day(arriveAlice), day(arriveBob))
    end = min(day(leaveAlice), day(leaveBob))
    return max(0, end - start + 1)
''', [('countDaysTogether("08-15", "08-18", "08-16", "08-19")', 3), ('countDaysTogether("10-01", "10-31", "11-01", "12-31")', 0)])
lc(2437, 'Number of Valid Clock Times', 'number-of-valid-clock-times', 'e', 'Count the choices for hours and minutes', 'Hours and minutes are independent. Count the hours 00 to 23 that fit the pattern, the minutes 00 to 59 that fit, and multiply.', r'''
def countTime(time):
    def fits(pattern, value):
        return all(p in ("?", v) for p, v in zip(pattern, value))
    hours = sum(fits(time[:2], f"{h:02d}") for h in range(24))
    mins = sum(fits(time[3:], f"{m:02d}") for m in range(60))
    return hours * mins
''', [('countTime("?5:00")', 2), ('countTime("0?:0?")', 100), ('countTime("??:??")', 1440)])
lc(1736, 'Latest Time by Replacing Hidden Digits', 'latest-time-by-replacing-hidden-digits', 'e', 'Try every time from late to early', 'Only 1440 times exist. Walk from 23:59 down and return the first that fits the pattern.', r'''
def maximumTime(time):
    for t in range(1439, -1, -1):
        cand = f"{t // 60:02d}:{t % 60:02d}"
        if all(p in ("?", c) for p, c in zip(time, cand)):
            return cand
    return ""
''', [('maximumTime("2?:?0")', '23:50'), ('maximumTime("0?:3?")', '09:39'), ('maximumTime("1?:22")', '19:22')])
lc(3114, 'Latest Time You Can Obtain After Replacing Characters', 'latest-time-you-can-obtain-after-replacing-characters', 'e', 'The same search on a 12 hour clock', 'The hours now go from 00 to 11. Try every minute of a 12 hour day from the end.', r'''
def findLatestTime(s):
    for t in range(12 * 60 - 1, -1, -1):
        cand = f"{t // 60:02d}:{t % 60:02d}"
        if all(p in ("?", c) for p, c in zip(s, cand)):
            return cand
    return ""
''', [('findLatestTime("1?:?4")', '11:54'), ('findLatestTime("0?:5?")', '09:59')])
lc(949, 'Largest Time for Given Digits', 'largest-time-for-given-digits', 'm', 'Try every order of four digits', 'There are only 4! = 24 orders. Keep the valid ones (hour under 24, minute under 60) and take the largest.', r'''
from itertools import permutations


def largestTimeFromDigits(arr):
    best = -1
    for a, b, c, d in permutations(arr):
        h, m = a * 10 + b, c * 10 + d
        if h < 24 and m < 60:
            best = max(best, h * 60 + m)
    return "" if best < 0 else f"{best // 60:02d}:{best % 60:02d}"
''', [('largestTimeFromDigits([1, 2, 3, 4])', '23:41'), ('largestTimeFromDigits([5, 5, 5, 5])', ''), ('largestTimeFromDigits([0, 0, 0, 0])', '00:00')])
lc(681, 'Next Closest Time', 'next-closest-time', 'm', 'Step forward one minute at a time', 'At most 1440 minutes. Move forward one minute (wrapping at midnight) until every digit of the new time is one of the original digits.', r'''
def nextClosestTime(time):
    allowed = set(time.replace(":", ""))
    t = int(time[:2]) * 60 + int(time[3:])
    while True:
        t = (t + 1) % 1440
        cand = f"{t // 60:02d}:{t % 60:02d}"
        if set(cand.replace(":", "")) <= allowed:
            return cand
''', [('nextClosestTime("19:34")', '19:39'), ('nextClosestTime("23:59")', '22:22')])
lc(1904, 'The Number of Full Rounds You Have Played', 'the-number-of-full-rounds-you-have-played', 'm', 'Round up the start, round down the end', 'Rounds start every 15 minutes. If you log out before you log in, you played past midnight, so add 1440 to the end. Count the 15 minute marks between ceil(start) and floor(end).', r'''
def numberOfRounds(loginTime, logoutTime):
    def minutes(t):
        return int(t[:2]) * 60 + int(t[3:])
    start, end = minutes(loginTime), minutes(logoutTime)
    if end < start:
        end += 1440
    first = (start + 14) // 15
    last = end // 15
    return max(0, last - first)
''', [('numberOfRounds("09:31", "10:14")', 1), ('numberOfRounds("21:30", "03:00")', 22), ('numberOfRounds("00:47", "00:57")', 0)])

K.lesson('leetcode', 'LeetCode practice', leet('<p>Clock problems are about one idea: turn "HH:MM" into minutes after midnight, do whole number maths, and wrap with % 1440 or % 24. The medium ones add a small search over every possible time, which is cheap because a day has only 1440 minutes.</p>'), kw=['LeetCode', 'clock problems', 'minutes after midnight', 'modulo', 'intervals', 'permutations'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'date, time, datetime and timedelta model days, times, moments and lengths. Subtracting dates gives a timedelta.',
    'strftime formats, strptime parses and checks. Use ISO 8601 with isoformat and fromisoformat for data.',
    'A naive datetime has no zone. An aware one has a tzinfo and means one exact moment.',
    'ZoneInfo gives real zones with daylight saving rules. Store in UTC, convert with astimezone when you show.',
    'Daylight saving makes some times missing and some repeated (fold). Do elapsed time maths in UTC.',
    'Use monotonic or perf_counter to measure durations, never the wall clock.'],
    'Next: how CPython reads, compiles and runs your code.')}
{files('Three tasks: a countdown in days, a parser that accepts three date formats, and a meeting planner that converts between zones.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which type holds a length of time such as 90 minutes?', ['date', 'time', 'timedelta', 'datetime'], 2, 'Delta means difference.', 'timedelta(minutes=90) is a length, not a moment.')
K.quiz('e', 'What does date(2026, 12, 15).weekday() return for a Tuesday?', ['0', '1', '2', '3'], 1, 'Monday is 0.', 'weekday() counts from Monday as 0, isoweekday() from Monday as 1.')
K.quiz('e', 'Which function turns the text "15/12/2026" into a datetime?', ['strftime', 'strptime', 'isoformat', 'timestamp'], 1, 'p for parse.', 'strptime parses text with a format. strftime does the opposite.')
K.quiz('m', 'What is a naive datetime?', ['One with microseconds', 'One with no tzinfo, so it is not tied to one moment', 'One before 1970', 'One made with date()'], 1, 'No zone.', 'Without a zone, 19:30 could be any of 24 or more moments around the world.')
K.quiz('m', 'Why was datetime.utcnow() deprecated in Python 3.12?', ['It was slow', 'It returns a naive datetime that is easy to mistake for local time', 'UTC was renamed', 'It used the wrong epoch'], 1, 'Naive again.', 'Use datetime.now(UTC), which returns an aware datetime.')
K.quiz('m', 'You subtract a naive datetime from an aware one. What happens?', ['You get a timedelta', 'TypeError', 'Python assumes UTC', 'You get 0'], 1, 'Two different kinds.', 'Python refuses to guess which zone the naive one meant.')
K.quiz('m', 'Which zone tool knows that London moves its clocks in March and October?', ['timezone(timedelta(hours=0))', 'ZoneInfo("Europe/London")', 'datetime.UTC', 'time.timezone'], 1, 'Rules, not one offset.', 'ZoneInfo reads the IANA rules. A fixed timezone offset never changes.')
K.quiz('m', 'Which clock should you use to measure how long a function takes?', ['datetime.now()', 'time.time()', 'time.perf_counter()', 'date.today()'], 2, 'A stopwatch.', 'perf_counter is precise and never jumps when the system clock is changed.')
K.quiz('h', 'On 25 October 2026, 01:30 happens twice in London. How does Python mark the second one?', ['tz=2', 'fold=1', 'dst=True', 'repeat=1'], 1, 'PEP 495.', 'fold=0 is the first time the wall clock shows 01:30, fold=1 the second.')
K.quiz('h', 'Why is ISO 8601 (2026-03-07) better than 07/03/2026 for stored data?', ['It is shorter', 'It cannot be read as a different date and sorts correctly as text', 'Only Python can read it', 'It includes the weekday'], 1, 'US versus India.', '07/03 is 7 March in India but July 3 in the US.')
K.quiz('h', 'Adding timedelta(hours=1) to 00:30 in London on 29 March 2026 gives which result?', ['01:30 GMT, a time that never happens', '02:30 BST', 'An error', '00:30 BST'], 0, 'Wall clock maths.', 'Aware datetimes add on the wall clock. For real elapsed time, add in UTC.')
K.quiz('x', 'In the style of a Stanford CS106 exam: why should servers store timestamps in UTC rather than local time?', ['UTC is faster', 'UTC has no daylight saving gaps or repeats, so times stay unique and ordered', 'Databases cannot store zones', 'Local time is illegal'], 1, 'Unique and ordered.', 'Local time repeats an hour each autumn, so two events can look out of order.')

K.calc('e', 'How many seconds does timedelta(days=1).total_seconds() give?', '86400', '24 &times; 60 &times; 60.', ['24 hours.', '60 minutes per hour, 60 seconds per minute.', eq('86,400')], check=24 * 60 * 60)
K.calc('e', 'How many days are there from date(2026, 12, 15) to date(2027, 1, 1)?', '17', 'Days left in December.', ['December has 31 days.', '31 &minus; 15 = 16, plus 1 to reach 1 January.', eq('17')], check=17)
K.calc('e', 'A match starts at 19:30 in Kolkata (UTC+05:30). What hour is it in UTC? Give the hour only.', '14', 'Subtract the offset.', ['19:30 &minus; 5:30.', '= 14:00.', eq('14')], check=14)
K.calc('m', 'How many leap years are there from 2000 to 2100, both included?', '25', '2100 is not a leap year.', ['Every 4th year: 2000, 2004, ..., 2100 is 26 years.', 'Remove 2100 (divisible by 100, not 400).', eq('25')], check=25)
K.calc('m', 'What day of the year (%j) is 1 March 2024?', '61', '2024 is a leap year.', ['January 31, February 29.', '31 + 29 + 1.', eq('61')], check=61)
K.calc('m', 'How many minutes is a flight from 22:40 to 06:15 the next morning?', '455', 'Cross midnight.', ['22:40 to 24:00 is 80 minutes.', '00:00 to 06:15 is 375 minutes.', eq('455')], check=80 + 375)
K.calc('m', 'How many 15 minute game rounds fully fit between 09:31 and 10:14?', '1', 'Round the start up, the end down.', ['The first round after 09:31 starts at 09:45.', 'The last round that ends by 10:14 ends at 10:00.', eq('1')], check=1)
K.calc('h', 'In summer London is UTC+01:00 and India UTC+05:30. How many minutes ahead is India?', '270', '5:30 &minus; 1:00.', ['4 hours 30 minutes.', '4 &times; 60 + 30.', eq('270')], check=270)
K.calc('h', 'In which year does a signed 32 bit count of seconds since 1970 run out? It holds 2<sup>31</sup> &minus; 1 seconds.', '2038', 'About 68 years.', ['2,147,483,647 / 31,556,952 seconds per year is about 68.05.', '1970 + 68.', eq('2038')], check=2038)
K.calc('x', 'In the style of an olympiad: how many days are there from 1 January 2001 to 1 January 2401?', '146097', '400 Gregorian years.', ['400 years have 97 leap years.', '400 &times; 365 + 97.', eq('146,097')], check=400 * 365 + 97)

K.assign('countdown', 'e', 'Days until an event',
         '<p>Write <code>days_until(today, event)</code> that takes two "YYYY-MM-DD" strings and returns the number of days from today to the event. Return 0 if the event is today and a negative number if it has passed. Use date.fromisoformat.</p>',
         '''
from datetime import date


def days_until(today, event):
    return int(event[-2:]) - int(today[-2:])
''', [('days_until("2026-12-15", "2027-01-01")', 17), ('days_until("2026-12-15", "2026-12-15")', 0), ('days_until("2026-03-01", "2026-02-27")', -2), ('days_until("2024-02-28", "2024-03-01")', 2)],
         '''
from datetime import date


def days_until(today, event):
    return (date.fromisoformat(event) - date.fromisoformat(today)).days
''', 'Subtracting two dates gives a timedelta. Its .days is the whole number of days, negative when the event is earlier.', '<p>The starter only compares the day numbers, which breaks across months and leap years. Letting date do the counting is always safer than doing it by hand.</p>')
K.assign('parse_any', 'm', 'Accept three date formats',
         '<p>Write <code>to_iso(text)</code> that accepts a date written as "2026-12-15", "15/12/2026" (day first, as in India) or "15 Dec 2026", and returns the ISO form "2026-12-15". If none of the formats fits, or the date does not exist, return "invalid". Try each format with datetime.strptime and catch ValueError.</p>',
         '''
from datetime import datetime


def to_iso(text):
    return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
''', [('to_iso("2026-12-15")', '2026-12-15'), ('to_iso("15/12/2026")', '2026-12-15'), ('to_iso("5 Mar 2026")', '2026-03-05'), ('to_iso("31/02/2026")', 'invalid'), ('to_iso("tomorrow")', 'invalid')],
         '''
from datetime import datetime

FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"]


def to_iso(text):
    for fmt in FORMATS:
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            continue
    return "invalid"
''', 'Loop over a list of formats. strptime raises ValueError both when the shape is wrong and when the date does not exist, so one except covers both.', '<p>Real forms do this a lot. Keep the list short and say in the form which format you expect, because "03/04/2026" is still ambiguous between day first and month first.</p>')
K.assign('planner', 'h', 'A meeting planner across time zones',
         '<p>Write <code>local_times(utc_text, zones)</code>. utc_text is an ISO time in UTC such as "2026-07-01T14:00:00+00:00". zones is a list of IANA names. Return a list of strings "Zone HH:MM", in the same order, with the local wall clock time in each zone. Use datetime.fromisoformat, ZoneInfo and astimezone. (On Windows, run pip install tzdata first.)</p>',
         '''
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def local_times(utc_text, zones):
    t = datetime.fromisoformat(utc_text)
    return [f"{z} {t:%H:%M}" for z in zones]
''', [('local_times("2026-07-01T14:00:00+00:00", ["Asia/Kolkata", "Europe/London"])', ['Asia/Kolkata 19:30', 'Europe/London 15:00']), ('local_times("2026-01-15T14:00:00+00:00", ["Europe/London", "America/New_York"])', ['Europe/London 14:00', 'America/New_York 09:00']), ('local_times("2026-12-31T20:00:00+00:00", ["Asia/Tokyo"])', ['Asia/Tokyo 05:00'])],
         '''
from datetime import datetime
from zoneinfo import ZoneInfo


def local_times(utc_text, zones):
    t = datetime.fromisoformat(utc_text)
    return [f"{z} {t.astimezone(ZoneInfo(z)):%H:%M}" for z in zones]
''', 'Parse once, then call astimezone(ZoneInfo(name)) for each zone. ZoneInfo applies daylight saving for that date, so London is 15:00 in July but 14:00 in January.', '<p>This is how calendar apps work: the meeting is saved once in UTC and every attendee sees it on their own clock. The same code is right in every season without any if statements about summer time.</p>')

K.must('Types', 'date, time, datetime, timedelta. date minus date is a timedelta. weekday() starts at Monday 0.')
K.must('Text', 'strftime formats, strptime parses and validates. isoformat and fromisoformat for ISO 8601. date.strptime from 3.14.')
K.must('Zones', 'Naive has no tzinfo, aware has one. ZoneInfo("Area/City"), datetime.UTC, astimezone to convert, replace(tzinfo=) to attach.')
K.must('Daylight saving', 'Missing hour in spring, repeated hour in autumn (fold=1). Elapsed time maths in UTC.')
K.must('Clocks', 'time.time for timestamps, monotonic for timeouts, perf_counter for timing. Never datetime.utcnow().')

T = K.topic(
    slug='py-datetime', topic='py-datetime', step=(6, 'The standard library toolbox: text, data, databases and GUIs', 'py-a6', 'Find patterns in text, read and write data formats, store data in SQLite, and build desktop windows with tkinter.', 'Advanced'),
    title='Dates, times and time zones', short='Dates and time zones', badge='6.5', minutes=70,
    lead='Work with days, times, moments and lengths of time. Learn date, time, datetime and timedelta, formatting and parsing, ISO 8601, naive and aware times, real time zones with zoneinfo, daylight saving gaps and folds, the right clock for timing, calendars and leap years.',
    desc='datetime module, date, time, datetime, timedelta, strftime, strptime, format codes, isoformat, fromisoformat, ISO 8601, naive and aware datetimes, tzinfo, timezone, datetime.UTC, zoneinfo, IANA time zone database, tzdata, astimezone, daylight saving time, fold, PEP 495, utcnow deprecation, time.time, the epoch, monotonic, perf_counter, sleep, the year 2038 problem, calendar, leap years, monthrange, adding months, testing code that uses time.',
    summary='date, datetime and timedelta, strftime and strptime, ISO 8601, zoneinfo, daylight saving, clocks, calendars.',
    keywords=['datetime', 'date', 'timedelta', 'strftime', 'strptime', 'ISO 8601', 'time zone', 'zoneinfo', 'UTC', 'daylight saving', 'leap year', 'perf_counter'],
    recap='<p>Store moments in UTC, attach real zones with ZoneInfo, show local time only at the edges, and measure durations with monotonic clocks.</p>',
    added='2026-12-15', leet=leet_items())
