# Chapter 28: dates, times and time zones with java.time. Why the old Date and Calendar classes caused bugs, the main types,
# zones and daylight saving gaps and overlaps, Duration against Period, adjusters, formatting and parsing (and the YYYY bug),
# a Clock for testable code, storing time in databases and JSON, and a flight times scenario.
from kit import part, j, sh, show, say, quiz, calc, panel

MODULE = ('🛠️', 'Professional Java', 'projava', 'The tools of a working Java developer: dates and time zones, Maven and Gradle builds, tests with JUnit and Mockito, and the design patterns teams use every day.')

CODES = {
    'old': j('''
import java.text.SimpleDateFormat;

void main() {
    // The old way (Java 1.1): months start at 0, and bad dates are quietly "fixed"
    Calendar c = new GregorianCalendar(2026, 1, 30);       // meant 30 January? month 1 is February
    SimpleDateFormat f = new SimpleDateFormat("yyyy-MM-dd");
    IO.println("Calendar gave: " + f.format(c.getTime()));   // 30 February does not exist, so it rolls over

    // The java.time way (Java 8): months are 1 to 12 and a wrong date is an error
    IO.println("LocalDate gave: " + LocalDate.of(2026, 1, 30));
    try {
        LocalDate.of(2026, 2, 30);
    } catch (DateTimeException e) {
        IO.println("rejected: " + e.getMessage());
    }
}
''', 'Old Calendar against java.time: the same mistake, two results'),
    'types': j('''
void main() {
    LocalDate exam = LocalDate.of(2026, 3, 14);                  // a date with no time and no zone
    LocalTime bell = LocalTime.of(9, 30);                          // a time of day
    LocalDateTime start = LocalDateTime.of(exam, bell);            // both, still no zone
    ZonedDateTime inDelhi = start.atZone(ZoneId.of("Asia/Kolkata"));   // now an exact moment
    Instant moment = inDelhi.toInstant();                           // the same moment in UTC

    IO.println("LocalDate      " + exam + " (" + exam.getDayOfWeek() + ")");
    IO.println("LocalTime      " + bell);
    IO.println("LocalDateTime  " + start);
    IO.println("ZonedDateTime  " + inDelhi);
    IO.println("Instant        " + moment);
    IO.println("epoch seconds  " + moment.getEpochSecond());

    LocalDate later = exam.plusDays(10);                           // a new object, exam itself never changes
    IO.println("exam is still " + exam + ", ten days later is " + later);
}
''', 'The main java.time types, from a plain date to an exact instant'),
    'zones': j('''
void main() {
    // A cricket final starts at 19:30 in Kolkata. When is that for fans in other cities?
    ZonedDateTime match = ZonedDateTime.of(2026, 7, 1, 19, 30, 0, 0, ZoneId.of("Asia/Kolkata"));
    for (String city : List.of("Europe/London", "America/New_York", "Asia/Tokyo", "Australia/Sydney")) {
        ZonedDateTime there = match.withZoneSameInstant(ZoneId.of(city));
        IO.println(String.format("%-18s %s %s  (UTC%s)", city, there.toLocalDate(), there.toLocalTime(), there.getOffset()));
    }
    IO.println("same instant everywhere? " + match.toInstant().equals(match.withZoneSameInstant(ZoneId.of("Asia/Tokyo")).toInstant()));
}
''', 'One moment shown on clocks around the world'),
    'dst': j('''
void main() {
    ZoneId ny = ZoneId.of("America/New_York");

    // Gap: on 8 March 2026 the clocks jump from 02:00 to 03:00, so 02:30 never happens
    ZonedDateTime gap = ZonedDateTime.of(LocalDateTime.of(2026, 3, 8, 2, 30), ny);
    IO.println("asked for 02:30, got " + gap.toLocalTime() + " " + gap.getOffset());

    // Overlap: on 1 November 2026 the clocks go back, so 01:30 happens twice
    ZonedDateTime first = ZonedDateTime.of(LocalDateTime.of(2026, 11, 1, 1, 30), ny);
    IO.println("01:30 first time  " + first.getOffset());
    IO.println("01:30 second time " + first.withLaterOffsetAtOverlap().getOffset());

    // plusDays keeps the wall clock, plusHours counts real hours
    ZonedDateTime before = ZonedDateTime.of(LocalDateTime.of(2026, 3, 7, 9, 0), ny);
    IO.println("plusDays(1)   " + before.plusDays(1).toLocalTime());
    IO.println("plusHours(24) " + before.plusHours(24).toLocalTime());
    IO.println("zone rules say DST now? " + ny.getRules().isDaylightSavings(before.plusDays(1).toInstant()));
}
''', 'Daylight saving: the missing hour, the repeated hour, and plusDays against plusHours'),
    'period': j('''
void main() {
    LocalDate born = LocalDate.of(2012, 2, 29);                    // a leap day birthday
    LocalDate today = LocalDate.of(2026, 12, 15);
    Period age = Period.between(born, today);
    IO.println("age: " + age.getYears() + " years, " + age.getMonths() + " months, " + age.getDays() + " days");
    IO.println("days alive: " + ChronoUnit.DAYS.between(born, today));
    IO.println("2028 is a leap year? " + Year.isLeap(2028));

    Duration call = Duration.ofMinutes(135);                        // exact time, counted in seconds
    IO.println("call " + call + " = " + call.toHoursPart() + " h " + call.toMinutesPart() + " min");

    // Adjusters answer calendar questions people ask every day
    IO.println("next Monday: " + today.with(TemporalAdjusters.next(DayOfWeek.MONDAY)));
    IO.println("last day of February 2028: " + LocalDate.of(2028, 2, 1).with(TemporalAdjusters.lastDayOfMonth()));
    IO.println("31 January plus one month: " + LocalDate.of(2026, 1, 31).plusMonths(1));
}
''', 'Period for calendar time, Duration for clock time, and adjusters'),
    'format': j('''
void main() {
    LocalDateTime t = LocalDateTime.of(2026, 8, 15, 18, 5);
    IO.println("ISO by default: " + t);
    IO.println(t.format(DateTimeFormatter.ofPattern("dd MMM uuuu, hh:mm a", Locale.ENGLISH)));
    IO.println(t.format(DateTimeFormatter.ofPattern("EEEE d MMMM", Locale.of("hi", "IN"))));
    IO.println(t.format(DateTimeFormatter.ofLocalizedDate(FormatStyle.MEDIUM).withLocale(Locale.GERMANY)));

    LocalDate parsed = LocalDate.parse("26/01/2027", DateTimeFormatter.ofPattern("dd/MM/uuuu"));
    IO.println("parsed: " + parsed + " is a " + parsed.getDayOfWeek());
    try {
        LocalDate.parse("2027-13-01");
    } catch (DateTimeParseException e) {
        IO.println("bad input: " + e.getMessage());
    }
}
''', 'Formatting and parsing with DateTimeFormatter'),
    'yyyy': j('''
void main() {
    LocalDate d = LocalDate.of(2025, 12, 29);
    var right = DateTimeFormatter.ofPattern("yyyy-MM-dd", Locale.US);
    var wrong = DateTimeFormatter.ofPattern("YYYY-MM-dd", Locale.US);   // Y means "week based year"
    IO.println("yyyy: " + d.format(right));
    IO.println("YYYY: " + d.format(wrong) + "   <- a year in the future");
}
''', 'The YYYY bug: week based year against calendar year'),
    'clock': j('''
class Coupon {
    private final Instant expires;
    private final Clock clock;
    Coupon(Instant expires, Clock clock) { this.expires = expires; this.clock = clock; }
    boolean valid() { return Instant.now(clock).isBefore(expires); }
}

void main() {
    Instant expiry = Instant.parse("2026-12-31T18:29:59Z");          // midnight in India is 18:30 UTC
    Clock before = Clock.fixed(Instant.parse("2026-12-31T10:00:00Z"), ZoneOffset.UTC);
    Clock after = Clock.offset(before, Duration.ofHours(9));          // the same clock, nine hours later

    IO.println("at 10:00 UTC: " + new Coupon(expiry, before).valid());
    IO.println("at 19:00 UTC: " + new Coupon(expiry, after).valid());
    IO.println("in production you pass Clock.systemUTC(), in tests a fixed clock");
}
''', 'Inject a Clock so time can be tested'),
    'flight': j('''
void main() {
    ZonedDateTime departs = ZonedDateTime.of(2026, 12, 20, 2, 15, 0, 0, ZoneId.of("Asia/Kolkata"));   // Mumbai
    Duration flight = Duration.ofHours(9).plusMinutes(50);
    ZonedDateTime lands = departs.plus(flight).withZoneSameInstant(ZoneId.of("Europe/London"));

    var fmt = DateTimeFormatter.ofPattern("EEE d MMM, HH:mm z", Locale.ENGLISH);
    IO.println("departs " + departs.format(fmt));
    IO.println("lands   " + lands.format(fmt));
    IO.println("flight time " + flight.toHoursPart() + " h " + flight.toMinutesPart() + " min, but the clocks moved only "
            + Duration.between(departs.toLocalDateTime(), lands.toLocalDateTime()).toMinutes() + " min");
    IO.println("stored in the database as " + departs.toInstant() + " and " + lands.toInstant());
}
''', 'Flight times across zones'),
    'legacy': show('''
// Old API to new: every old type has a bridge
Instant i = oldDate.toInstant();                     // java.util.Date to Instant
Date back = Date.from(i);
ZonedDateTime z = gregorianCalendar.toZonedDateTime();

// JDBC 4.2 reads and writes java.time directly
ps.setObject(1, LocalDate.of(2026, 12, 15));        // DATE column
ps.setObject(2, OffsetDateTime.now(ZoneOffset.UTC)); // TIMESTAMP WITH TIME ZONE column
LocalDate d = rs.getObject("due_date", LocalDate.class);

// Jackson needs the JavaTimeModule (jackson-datatype-jsr310) to write ISO text
ObjectMapper m = new ObjectMapper().registerModule(new JavaTimeModule())
        .disable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS);   // "2026-12-15", not [2026,12,15]
''', 'Bridges to the old API, JDBC and JSON', result='Shows the conversion methods and settings used in real projects.'),
}

DG = {
    'pick': {'t': 'Which type do I need', 'w': 900, 'h': 330, 'mw': 640,
        'n': [['q', 30, 135, 200, 60, 'What are you storing', {'c': 5, 'sub': 'ask this first'}],
              ['ld', 330, 20, 240, 56, 'LocalDate', {'c': 1, 'sub': 'birthday, holiday, due date'}],
              ['ldt', 330, 100, 240, 56, 'LocalDateTime', {'c': 2, 'sub': 'a future meeting in a known city'}],
              ['zdt', 330, 180, 240, 56, 'ZonedDateTime', {'c': 3, 'sub': 'show or plan in a zone'}],
              ['in', 330, 260, 240, 56, 'Instant', {'c': 4, 'sub': 'logs, events, created_at'}],
              ['db', 650, 140, 220, 60, 'Store', {'c': 4, 'sub': 'UTC instant plus zone id'}]],
        'e': [['q', 'ld', {'t': 'a day', 'id': 'a'}], ['q', 'ldt', {'t': 'wall clock', 'id': 'b'}], ['q', 'zdt', {'t': 'a city', 'id': 'c'}], ['q', 'in', {'t': 'a moment', 'id': 'd'}],
              ['zdt', 'db', {'id': 'e'}], ['in', 'db', {'id': 'f'}]],
        'st': [[['q'], 'Start with the question: is this a calendar day, a wall clock reading, or an exact moment on the timeline.'],
               [['ld', 'a'], 'A birthday is the same date everywhere. LocalDate has no time and no zone, so nothing can shift it.'],
               [['ldt', 'b'], 'LocalDateTime is a wall clock reading such as 10:00 on 3 March. Alone it is not a moment, because 10:00 in Delhi and 10:00 in London are different moments.'],
               [['zdt', 'c'], 'ZonedDateTime adds the zone rules, so Java knows the offset on that date, including daylight saving.'],
               [['in', 'd'], 'Instant is a point on the UTC timeline, counted in seconds and nanoseconds from 1970. Logs and events use it.'],
               [['db', 'e', 'f'], 'Store moments in UTC, keep the zone id beside them if you need to show local time later, and convert only when showing them to a person.']]},
}

PARTS = [
    part('why', '⏰', 'Why time is hard, and why java.time exists', '''
<p>Time looks easy until real life joins in. Months have 28 to 31 days, some years have 366, countries change their clocks twice a year, and the same moment is a different hour in every city. Small slips here have stopped real systems. On 31 December 2008 many Microsoft Zune 30 GB music players froze for a whole day because a loop could not handle day 366 of a leap year. On 29 February 2012 a leap day bug in certificate dates took parts of Microsoft Azure down for hours.</p>
<p>Java's first date classes, <code>java.util.Date</code> and <code>Calendar</code>, made such slips easy. Months count from 0, objects can be changed by anyone who holds them, <code>SimpleDateFormat</code> breaks when two threads share it, and an impossible date is silently rolled forward.</p>
[[old]]
<p>Java 8 added the <b>java.time</b> package (JSR 310), designed by Stephen Colebourne, the author of the popular Joda-Time library. Every java.time object is <b>immutable</b> and thread safe, months run from 1 to 12, and wrong values throw an exception straight away.</p>
''', kw=['java.time', 'JSR 310', 'Joda-Time', 'java.util.Date', 'Calendar', 'SimpleDateFormat thread safety', 'immutable dates', 'leap year bug', 'Zune bug', 'Azure leap day']),
    part('types', '🧱', 'The main types: LocalDate to Instant', '''
<p>java.time has one type for each kind of question. A <b>LocalDate</b> is a day on the calendar. A <b>LocalTime</b> is a time on a wall clock. A <b>LocalDateTime</b> is both. None of these knows where on Earth it is. Add a zone with <code>atZone</code> and you get a <b>ZonedDateTime</b>, one exact moment. An <b>Instant</b> is that moment on the universal UTC timeline.</p>
[[types]]
<div class="viz" data-viz="flow" data-k="pick"></div>
<p>Two more you will meet: <b>OffsetDateTime</b> carries a fixed offset such as +05:30 without the zone rules, which is what databases and APIs usually send, and <b>Year</b>, <b>YearMonth</b> and <b>MonthDay</b> hold parts of a date, for example a card's expiry month or a yearly festival.</p>
''', kw=['LocalDate', 'LocalTime', 'LocalDateTime', 'ZonedDateTime', 'OffsetDateTime', 'Instant', 'epoch seconds', 'YearMonth', 'MonthDay', 'atZone', 'immutability', 'plusDays']),
    part('zones', '🌍', 'Time zones and daylight saving', '''
<p>A time zone is a set of rules for one region: its offset from UTC and the dates when that offset changes. Java reads the rules from the IANA time zone database bundled with the JDK, using names such as <code>Asia/Kolkata</code> and <code>Europe/London</code>. India is UTC+05:30 all year. London is UTC+00:00 in winter and UTC+01:00 in summer.</p>
[[zones]]
<p>Twice a year, places with daylight saving get a strange hour. In spring one hour <b>never happens</b>, and in autumn one hour <b>happens twice</b>. java.time never fails silently here. For a missing time it moves forward by the length of the gap, and for a repeated time it picks the earlier offset unless you ask for the later one.</p>
[[dst]]
<div class="viz" data-viz="jtime"></div>
<p>Always use region names such as <code>America/New_York</code>, never short codes such as EST or IST. IST means India Standard Time to us, but Irish and Israel Standard Time to other programs. Governments change the rules often, so keep the JDK updated: each update ships the newest IANA data.</p>
''', kw=['ZoneId', 'time zone', 'IANA tz database', 'tzdata', 'UTC offset', 'daylight saving time', 'DST gap', 'DST overlap', 'withZoneSameInstant', 'withLaterOffsetAtOverlap', 'plusHours against plusDays', 'IST ambiguity']),
    part('period', '📏', 'Period, Duration and adjusters', '''
<p>There are two kinds of "how long". A <b>Period</b> counts in years, months and days, the way people talk about age or a lease. A <b>Duration</b> counts exact seconds, the way a stopwatch does. One month is not a fixed number of days, so a Duration cannot hold months, and a Period cannot hold minutes.</p>
[[period]]
<p>Look at the last line. 31 January plus one month is 28 February, because there is no 31 February. java.time clamps to the last valid day instead of spilling into March. Billing systems that charge on the 31st need to decide what to do about this on purpose.</p>
<p><code>TemporalAdjusters</code> answer questions such as "the next Monday", "the first day of next month" or "the last Friday of this month", which appear in payroll, school timetables and recurring meetings.</p>
''', kw=['Period', 'Duration', 'ChronoUnit.DAYS.between', 'Period.between', 'age calculation', 'leap year', 'Year.isLeap', 'TemporalAdjusters', 'next Monday', 'lastDayOfMonth', 'plusMonths end of month']),
    part('format', '🖨️', 'Formatting and parsing text', '''
<p>Every java.time type prints itself in the <b>ISO 8601</b> format, such as <code>2026-08-15T18:05</code>, which sorts correctly as text and is what APIs and JSON should use. For people, a <code>DateTimeFormatter</code> turns a value into local text, in any language, with <code>ofPattern</code> or with ready made localized styles.</p>
[[format]]
<div class="tw"><table class="jt"><tr><th>Letter</th><th>Means</th><th>Example</th></tr>
<tr><td><code>uuuu</code> or <code>yyyy</code></td><td>year</td><td>2026</td></tr>
<tr><td><code>MM</code>, <code>MMM</code>, <code>MMMM</code></td><td>month as number, short name, full name</td><td>08, Aug, August</td></tr>
<tr><td><code>dd</code></td><td>day of month</td><td>15</td></tr>
<tr><td><code>EEE</code>, <code>EEEE</code></td><td>day of week</td><td>Sat, Saturday</td></tr>
<tr><td><code>HH</code> and <code>hh a</code></td><td>24 hour, and 12 hour with AM or PM</td><td>18, 06 PM</td></tr>
<tr><td><code>z</code>, <code>VV</code>, <code>XXX</code></td><td>zone name, zone id, offset</td><td>IST, Asia/Kolkata, +05:30</td></tr></table></div>
<p>One capital letter has caused real outages. <code>Y</code> is the <b>week based year</b>, used by some calendars for week numbers. In the last days of December it can already be next year. In December 2014 this exact mistake made Twitter's Android app log people out and fail for hours.</p>
[[yyyy]]
<div class="viz" data-viz="jfmt"></div>
''', kw=['DateTimeFormatter', 'ofPattern', 'ISO 8601', 'parse', 'DateTimeParseException', 'Locale', 'localized date', 'FormatStyle', 'YYYY bug', 'week based year', 'pattern letters', 'Twitter 2014 bug']),
    part('clock', '🧪', 'Testable time with Clock, and storing time', '''
<p>Code that calls <code>LocalDate.now()</code> directly gives a different answer every time it runs, so tests about expiry, deadlines or "older than 30 days" become flaky. The fix is to pass a <b>Clock</b> into the class. Production passes the real clock, and tests pass a fixed one.</p>
[[clock]]
<p>When storing time, the safe habits are short. Store moments as UTC (<code>Instant</code>, or <code>TIMESTAMP WITH TIME ZONE</code> in the database). Store calendar days as <code>LocalDate</code> (<code>DATE</code>). Send ISO 8601 text in JSON. Convert to a person's zone only when showing the value.</p>
[[legacy]]
''', kw=['Clock', 'Clock.fixed', 'Clock.offset', 'testable time', 'Instant.now(clock)', 'JDBC java.time', 'setObject LocalDate', 'TIMESTAMP WITH TIME ZONE', 'Jackson JavaTimeModule', 'Date.from', 'toInstant']),
    part('scenario', '🎬', 'Real world scenario: flight times on a booking site', '''
<div class="scenario"><b>The situation</b>A booking site shows a night flight from Mumbai to London. The ticket must show the local departure and arrival times, the true flight length, and store both moments safely.</div>
[[flight]]
<p>The flight takes 9 hours 50 minutes, but London's clock is 5 hours 30 minutes behind Mumbai's in December, so the clocks seem to move only 4 hours 20 minutes. Airlines print local times on tickets and compute durations from instants, exactly as this code does.</p>
<div class="tw"><table class="jt"><tr><th>Mistake</th><th>What happens</th><th>Fix</th></tr>
<tr><td>Storing <code>LocalDateTime</code> for events</td><td>times shift when servers move zone</td><td>store <code>Instant</code> in UTC</td></tr>
<tr><td>Adding 24 hours for "tomorrow"</td><td>wrong hour on daylight saving days</td><td><code>plusDays(1)</code> on a ZonedDateTime</td></tr>
<tr><td><code>YYYY</code> in patterns</td><td>wrong year in late December</td><td><code>uuuu</code> or <code>yyyy</code></td></tr>
<tr><td>Calling <code>now()</code> inside logic</td><td>tests pass or fail by the hour</td><td>inject a <code>Clock</code></td></tr></table></div>
''', kw=['flight time zones', 'booking site', 'duration between instants', 'common date mistakes', 'store UTC', 'local display time']),
]

INFO = {'title': 'Time without tears', 'panels': [
    panel([['e', '📅'], ['t', 'LocalDate.of(2026, 3, 14)', {'b': 1, 'size': 10}]], 'A calendar day', 'No time, no zone.', 'Birthdays and due dates.'),
    panel([['e', '🌍'], ['t', 'atZone(ZoneId.of("Asia/Kolkata"))', {'b': 1, 'size': 9}]], 'Add a zone', 'Now it is a real moment.', 'Zone rules include daylight saving.'),
    panel([['e', '⏱️'], ['t', 'Instant', {'b': 1}]], 'Store in UTC', 'One number on one timeline.', 'Convert only when showing.'),
    panel([['e', '🧪'], ['t', 'Clock.fixed(...)', {'b': 1}]], 'Test with a Clock', 'Time stops when you want.', 'No more flaky date tests.')],
    'remember': 'Pick the type by the question: LocalDate for days, ZonedDateTime for a moment in a city, Instant for storing moments. Use region zone ids, plusDays for calendar days, uuuu not YYYY in patterns, and a Clock for code you need to test.'}

REAL = [
    ['🎵', 'A music player', 'Froze worldwide on the last day of a leap year in 2008 because its date loop never handled day 366. Libraries such as java.time exist so nobody writes that loop by hand.'],
    ['🐦', 'A social network', 'Logged users out in late December 2014 because a date pattern used YYYY, the week based year, instead of yyyy.'],
    ['✈️', 'An airline', 'Stores every departure and arrival as a UTC instant with the airport zone id, and prints local times only on the ticket and the screens.'],
]

SAY = [
    say('top', 'Welcome', 'Welcome to dates, times and time zones in Java. We will learn the java dot time types and avoid the bugs that stopped real systems.',
        'Java में dates, times और time zones में स्वागत है। हम java dot time के types सीखेंगे और उन bugs से बचेंगे जिन्होंने असली systems रोके।',
        'Java ನಲ್ಲಿ ದಿನಾಂಕ, ಸಮಯ ಮತ್ತು time zone ಗೆ ಸ್ವಾಗತ.',
        'Java ରେ ତାରିଖ, ସମୟ ଏବଂ time zone କୁ ସ୍ୱାଗତ।',
        'مرحبًا بك في التواريخ والأوقات والمناطق الزمنية في Java، وسنتعلم أنواع java.time ونتجنب الأخطاء التي أوقفت أنظمة حقيقية.',
        'Willkommen zu Datum, Uhrzeit und Zeitzonen in Java. Wir lernen die Typen von java.time und vermeiden Fehler, die echte Systeme gestoppt haben.'),
    say('why', 'Why java.time', 'The old Date and Calendar classes count months from zero, can be changed by anyone and quietly fix wrong dates. java dot time is immutable and rejects wrong dates.',
        'पुराने Date और Calendar classes महीने शून्य से गिनते हैं, कोई भी उन्हें बदल सकता है और गलत dates चुपचाप ठीक कर देते हैं। java dot time immutable है और गलत dates को मना करता है।',
        'ಹಳೆಯ Calendar ತಿಂಗಳನ್ನು ಸೊನ್ನೆಯಿಂದ ಎಣಿಸುತ್ತದೆ. java.time ತಪ್ಪು ದಿನಾಂಕ ತಿರಸ್ಕರಿಸುತ್ತದೆ.',
        'ପୁରୁଣା Calendar ମାସକୁ ଶୂନ୍ୟରୁ ଗଣେ। java.time ଭୁଲ ତାରିଖ ମନା କରେ।',
        'تبدأ الأصناف القديمة Date وCalendar عدّ الأشهر من الصفر ويمكن لأي أحد تغييرها، بينما java.time ثابتة وترفض التواريخ الخاطئة.',
        'Die alten Klassen Date und Calendar zählen Monate ab null und korrigieren falsche Daten stillschweigend. java.time ist unveränderlich und lehnt falsche Daten ab.'),
    say('types', 'Main types', 'LocalDate is a day, LocalTime a clock time, LocalDateTime both. Add a zone to get a ZonedDateTime, and an Instant is that moment in UTC.',
        'LocalDate एक दिन है, LocalTime घड़ी का समय, LocalDateTime दोनों। Zone जोड़ने पर ZonedDateTime मिलता है, और Instant वही पल UTC में है।',
        'LocalDate ದಿನ, LocalTime ಸಮಯ. Zone ಸೇರಿಸಿದರೆ ZonedDateTime, Instant UTC ಯಲ್ಲಿ ಅದೇ ಕ್ಷಣ.',
        'LocalDate ଦିନ, LocalTime ସମୟ। Zone ଯୋଡ଼ିଲେ ZonedDateTime, Instant UTC ରେ ସେହି ମୁହୂର୍ତ୍ତ।',
        'LocalDate يوم، وLocalTime وقت على الساعة، وLocalDateTime كلاهما. أضف منطقة لتحصل على ZonedDateTime، وInstant هو اللحظة نفسها بتوقيت UTC.',
        'LocalDate ist ein Tag, LocalTime eine Uhrzeit, LocalDateTime beides. Mit einer Zone wird daraus ein ZonedDateTime, und ein Instant ist derselbe Moment in UTC.'),
    say('zones', 'Zones', 'A zone is a set of rules with an offset that can change for daylight saving. In spring one hour never happens and in autumn one hour happens twice.',
        'Zone नियमों का एक set है जिसका offset daylight saving के लिए बदल सकता है। वसंत में एक घंटा कभी नहीं आता और पतझड़ में एक घंटा दो बार आता है।',
        'Zone ಒಂದು ನಿಯಮಗಳ ಗುಂಪು. ವಸಂತದಲ್ಲಿ ಒಂದು ಗಂಟೆ ಇಲ್ಲ, ಶರತ್ತಿನಲ್ಲಿ ಎರಡು ಬಾರಿ.',
        'Zone ନିୟମର ଏକ ସେଟ୍। ବସନ୍ତରେ ଏକ ଘଣ୍ଟା ନଥାଏ, ଶରତରେ ଦୁଇଥର।',
        'المنطقة الزمنية مجموعة قواعد لها فرق توقيت قد يتغير للتوقيت الصيفي، ففي الربيع تختفي ساعة وفي الخريف تتكرر ساعة.',
        'Eine Zone ist ein Regelwerk mit einem Versatz, der sich zur Sommerzeit ändern kann. Im Frühling fehlt eine Stunde, im Herbst gibt es eine doppelt.'),
    say('period', 'Period and Duration', 'A Period counts years, months and days. A Duration counts exact seconds. Adjusters find dates such as the next Monday.',
        'Period साल, महीने और दिन गिनता है। Duration सही seconds गिनता है। Adjusters अगला सोमवार जैसी dates ढूँढते हैं।',
        'Period ವರ್ಷ, ತಿಂಗಳು, ದಿನ. Duration ಸೆಕೆಂಡುಗಳು.',
        'Period ବର୍ଷ, ମାସ, ଦିନ। Duration ସେକେଣ୍ଡ।',
        'يعدّ Period السنوات والأشهر والأيام، ويعدّ Duration الثواني بدقة، وتجد المعدّلات تواريخ مثل يوم الاثنين القادم.',
        'Eine Period zählt Jahre, Monate und Tage, eine Duration exakte Sekunden. Adjuster finden Daten wie den nächsten Montag.'),
    say('format', 'Formatting', 'DateTimeFormatter prints and parses text in any language. Use small y or u for the year. Capital Y is the week based year and can be wrong in late December.',
        'DateTimeFormatter किसी भी भाषा में text print और parse करता है। साल के लिए छोटा y या u लिखें। बड़ा Y week based year है और दिसंबर के आखिर में गलत हो सकता है।',
        'ವರ್ಷಕ್ಕೆ ಸಣ್ಣ y ಬಳಸಿ. ದೊಡ್ಡ Y ಡಿಸೆಂಬರ್ ಕೊನೆಯಲ್ಲಿ ತಪ್ಪಾಗಬಹುದು.',
        'ବର୍ଷ ପାଇଁ ଛୋଟ y ବ୍ୟବହାର କରନ୍ତୁ। ବଡ଼ Y ଡିସେମ୍ବର ଶେଷରେ ଭୁଲ ହୋଇପାରେ।',
        'يطبع DateTimeFormatter النص ويقرؤه بأي لغة. استخدم y الصغيرة للسنة، فحرف Y الكبير سنة أسبوعية وقد يخطئ في أواخر ديسمبر.',
        'DateTimeFormatter gibt Text in jeder Sprache aus und liest ihn ein. Nimm kleines y für das Jahr. Großes Y ist das wochenbasierte Jahr und kann Ende Dezember falsch sein.'),
    say('clock', 'Clock', 'Pass a Clock into your classes. Production uses the real clock and tests use a fixed one. Store moments in UTC and days as dates.',
        'अपनी classes में Clock पास करें। Production असली clock और tests fixed clock इस्तेमाल करते हैं। पलों को UTC में और दिनों को dates के रूप में रखें।',
        'Class ಗೆ Clock ಕೊಡಿ. Test ನಲ್ಲಿ fixed clock.',
        'Class କୁ Clock ଦିଅନ୍ତୁ। Test ରେ fixed clock।',
        'مرّر Clock إلى أصنافك، فالإنتاج يستخدم الساعة الحقيقية والاختبارات تستخدم ساعة ثابتة. خزّن اللحظات بتوقيت UTC والأيام كتواريخ.',
        'Gib deinen Klassen eine Clock. Produktion nutzt die echte Uhr, Tests eine feste. Speichere Momente in UTC und Tage als Datum.'),
    say('scenario', 'Scenario', 'A flight from Mumbai to London takes nine hours fifty minutes, but the clocks move only four hours twenty minutes. Compute durations from instants.',
        'मुंबई से लंदन की उड़ान नौ घंटे पचास मिनट की है, पर घड़ियाँ सिर्फ चार घंटे बीस मिनट आगे बढ़ती हैं। Durations instants से निकालें।',
        'ಮುಂಬೈ ಇಂದ ಲಂಡನ್ ವಿಮಾನ ಒಂಬತ್ತು ಗಂಟೆ ಐವತ್ತು ನಿಮಿಷ.',
        'ମୁମ୍ବାଇରୁ ଲଣ୍ଡନ ବିମାନ ନଅ ଘଣ୍ଟା ପଚାଶ ମିନିଟ୍।',
        'تستغرق الرحلة من مومباي إلى لندن تسع ساعات وخمسين دقيقة، لكن الساعات تتقدم أربع ساعات وعشرين دقيقة فقط، فاحسب المدد من اللحظات.',
        'Ein Flug von Mumbai nach London dauert neun Stunden fünfzig, aber die Uhren rücken nur vier Stunden zwanzig vor. Berechne Dauern aus Instants.'),
]

QUIZ = [
    quiz('e', 'Which type fits a birthday?', ['LocalDate', 'Instant', 'Duration', 'LocalTime'], 0, 'No time, no zone.', 'A birthday is the same calendar day wherever you are.'),
    quiz('e', 'What happens to <code>d</code> after <code>d.plusDays(5)</code> if you ignore the result?', ['Nothing, d never changes', 'd moves forward five days', 'It throws an exception', 'd becomes null'], 0, 'Immutable.', 'Every java.time method returns a new object.'),
    quiz('e', 'What does <code>LocalDate.of(2026, 2, 30)</code> do?', ['Throws DateTimeException', 'Gives 2 March 2026', 'Gives 28 February 2026', 'Gives 30 March 2026'], 0, 'No silent fixes.', 'The old Calendar class would roll it over to March.'),
    quiz('m', 'Which zone id should a program use for India?', ['Asia/Kolkata', 'IST', 'GMT+5', 'India'], 0, 'Region names.', 'IST is ambiguous and is not accepted by ZoneId.of.'),
    quiz('m', 'Which holds "2 years, 3 months and 4 days"?', ['Period', 'Duration', 'Instant', 'ChronoUnit'], 0, 'Calendar amounts.', 'A Duration holds seconds and nanoseconds only.'),
    quiz('m', 'Why pass a <code>Clock</code> into a class?', ['So tests can fix the current time', 'To make it faster', 'To change the time zone database', 'Because now() is deprecated'], 0, 'Testable time.', 'Instant.now(clock) returns whatever the clock says.'),
    quiz('m', 'What should a server store for an order created at a moment in time?', ['An Instant in UTC', 'A LocalDateTime in server time', 'A formatted String', 'A LocalTime'], 0, 'One timeline.', 'Convert to the customer\'s zone only when showing it.'),
    quiz('h', 'What is 31 January 2026 plus one month?', ['28 February 2026', '3 March 2026', '31 February 2026', 'An exception'], 0, 'Clamped.', 'java.time uses the last valid day of the month.'),
    quiz('h', 'In New York on 8 March 2026 the clocks jump from 02:00 to 03:00. What does asking for 02:30 give?', ['03:30 with the summer offset', 'An exception', '02:30 with the winter offset', '01:30'], 0, 'The gap.', 'java.time moves a time in a gap forward by the length of the gap.'),
    quiz('h', 'Which pattern letter caused the late December bugs?', ['Y, the week based year', 'y, the year of era', 'u, the year', 'D, the day of year'], 0, 'Capital letter.', 'Y belongs to week numbering systems.'),
    quiz('x', 'What does this print?', ['2028-02-29', '2028-02-28', '2028-03-01', '2028-02-01'], 0, '2028 is a leap year.', 'lastDayOfMonth finds 29 February in a leap year.', code='System.out.println(LocalDate.of(2028, 2, 10).with(TemporalAdjusters.lastDayOfMonth()));', run=True),
    quiz('x', 'What does this print?', ['P1Y2M', 'P14M', 'PT10080H', 'P1Y1M30D'], 0, 'Period.between.', 'From 1 January 2026 to 1 March 2027 is 1 year and 2 months.', code='System.out.println(Period.between(LocalDate.of(2026, 1, 1), LocalDate.of(2027, 3, 1)));', run=True),
]

CALC = [
    calc('e', 'India is UTC+05:30. A meeting is at 15:00 in Delhi. What hour and minute is it in UTC? Answer as HH:MM.', '09:30', 'Subtract the offset.', ['<span class="eq">15:00 − 5:30 = 9:30</span>']),
    calc('e', 'How many days are there in the year 2028?', '366', '2028 is divisible by 4 and not a century year.', ['<span class="eq">365 + 1 = 366</span>']),
    calc('m', 'What does this print?', '365', 'Days between two dates a year apart.', ['2026 is not a leap year.'], code='System.out.println(ChronoUnit.DAYS.between(LocalDate.of(2026, 1, 1), LocalDate.of(2027, 1, 1)));', run=True),
    calc('m', 'A Duration of 135 minutes. What does <code>toHoursPart()</code> return?', '2', 'Whole hours.', ['<span class="eq">135 ÷ 60 = 2 remainder 15</span>']),
    calc('m', 'What does this print?', '23', 'The spring forward day in London.', ['On 29 March 2026 London skips one hour, so that day is 23 hours long.'], code='var z = ZoneId.of("Europe/London");\nvar a = LocalDate.of(2026, 3, 29).atStartOfDay(z);\nSystem.out.println(Duration.between(a, a.plusDays(1)).toHours());', run=True),
    calc('h', 'A flight leaves Mumbai (UTC+05:30) at 02:15 and lasts 9 h 50 min. London is UTC+00:00 in December. At what London time does it land? Answer as HH:MM.', '06:35', 'Go through UTC.', ['<span class="eq">02:15 − 5:30 = 20:45 UTC the day before</span>', '<span class="eq">20:45 + 9:50 = 06:35 UTC</span>', 'London is on UTC in December, so 06:35.']),
    calc('h', 'What does this print?', '1767225600', 'Seconds since 1 January 1970 UTC.', ['That is the Unix time of midnight UTC on 1 January 2026.'], code='System.out.println(Instant.parse("2026-01-01T00:00:00Z").getEpochSecond());', run=True),
    calc('x', 'A coupon expires at 23:59:59 on 31 December 2026 in India. What hour is that in UTC (0 to 23)?', '18', 'Subtract 5 hours 30 minutes.', ['<span class="eq">23:59:59 − 5:30 = 18:29:59 UTC</span>']),
]

T = {
    'slug': 'java-datetime', 'title': 'Dates, times and time zones with java.time', 'short': 'Dates and time zones', 'emoji': '📅', 'module': MODULE, 'minutes': 25, 'added': '2026-12-15',
    'lead': 'Every app deals with time: due dates, birthdays, flights, logs and coupons that expire at midnight. This chapter shows why the old Date and Calendar classes caused bugs, then walks through java.time from LocalDate to Instant, time zones and daylight saving, Period and Duration, formatting and the YYYY trap, and how to make time testable with a Clock.',
    'desc': 'java.time in depth: why Date and Calendar were replaced, LocalDate, LocalTime, LocalDateTime, ZonedDateTime, OffsetDateTime and Instant, ZoneId and the IANA rules, daylight saving gaps and overlaps, Period, Duration and TemporalAdjusters, DateTimeFormatter and the YYYY bug, Clock for tests, JDBC and JSON storage, and flight times across zones.',
    'summary': 'Old Date and Calendar pitfalls, the java.time types, choosing the right type, time zones and daylight saving gaps and overlaps, Period against Duration, adjusters, formatting and parsing in any language, the YYYY bug, a Clock for testable code, storing time in databases and JSON, and a flight times scenario.',
    'keywords': ['java.time', 'LocalDate', 'LocalDateTime', 'ZonedDateTime', 'Instant', 'ZoneId', 'time zone', 'daylight saving', 'Period', 'Duration', 'DateTimeFormatter', 'YYYY bug', 'Clock', 'Joda-Time', 'JSR 310'],
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC,
}
