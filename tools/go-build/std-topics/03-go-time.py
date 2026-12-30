# Standard library 1.3: time. Checked against the time package docs (the reference time Mon Jan 2 15:04:05 MST 2006,
# layout constants RFC3339, DateTime, DateOnly and TimeOnly added in Go 1.20, Duration as int64 nanoseconds, monotonic
# clock readings in time.Now used by Sub and Since, AddDate normalisation, LoadLocation and the time/tzdata package,
# Timer and Ticker) and the Go 1.23 release notes (unreferenced timers and tickers are collected, timer channels are
# unbuffered so Reset and Stop never leave a stale value).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task, sh

chapter('go-time')
K = Kit()

K.lesson('layout', 'Formatting with the reference time', f'''
<h3>Showing instead of describing</h3>
<p>You are ordering a name plate from an engraver. You could explain it to them: &ldquo;First name with a capital, then a space, surname, smaller, italic.&rdquo; Or you hand over an old plate and say, &ldquo;Like this, but with my name.&rdquo;</p>
<p>Most languages want an explanation when it comes to a date. <code>dd MMM yyyy</code>, and does MM stand for the month or the minute? Nobody remembers. In Go you hand over a sample. You write one particular date in the way in which you would like to have yours.</p>
<p>This one particular date is always the same: Monday, 2 January 2006, 3:04:05 in the afternoon, seven hours behind UTC. It looks like chance and is not. In the American way of writing it is 1, 2, 3, 4, 5, 6, 7. Month 1, day 2, hour 3, minute 4, second 5, year 6, zone 7.</p>
{viz('gotime')}
<h3>Going through a sample</h3>
<p>In the animation the sample is <code>02 Jan 2006, 3:04 PM</code>. Go goes through it from left to right. &ldquo;02&rdquo;: this is the day, with two digits. So 03 is written there. The space is nothing special and is copied. &ldquo;Jan&rdquo; becomes Dec. &ldquo;2006&rdquo; becomes 2026. The comma stays. &ldquo;3&rdquo; is the hour, 2. &ldquo;04&rdquo; is the minute, 07. &ldquo;PM&rdquo; stays PM, since it is the afternoon. 03 Dec 2026, 2:07 PM.</p>
<p>Type in a sample of your own. And make the mistake on purpose that everybody makes: write 2026 instead of 2006. For Go there is no 2026 in the sample. It sees a 2, which is the day, then an 02, which is the day with two digits, and a 6 that it copies. For 3 December the result is <code>3036</code>. An invoice from the year 3036. No error, no warning, since to Go this was a perfectly good sample.</p>
{table(['Part', 'Write in the layout', 'Example'], [
    ['Year', '<code>2006</code> or <code>06</code>', '2026, 26'],
    ['Month', '<code>01</code>, <code>1</code>, <code>Jan</code>, <code>January</code>', '12, 12, Dec, December'],
    ['Day', '<code>02</code>, <code>2</code>, <code>Mon</code>, <code>Monday</code>', '03, 3, Thu, Thursday'],
    ['Hour', '<code>15</code> (24 hour), <code>03</code> or <code>3</code> (12 hour) with <code>PM</code>', '14, 02 PM'],
    ['Minute and second', '<code>04</code>, <code>05</code>, fractions <code>.000</code>', '07, 09, .123'],
    ['Zone', '<code>MST</code>, <code>-07:00</code>, <code>Z07:00</code>', 'IST, +05:30']])}
<h3>One moment, many clothes</h3>
{gorun('format', """
package main

import (
	"fmt"
	"time"
)

func main() {
	ist := time.FixedZone("IST", 5*3600+30*60)
	t := time.Date(2026, time.December, 3, 14, 7, 9, 0, ist)

	fmt.Println(t.Format(time.RFC3339))
	fmt.Println(t.Format(time.DateTime))
	fmt.Println(t.Format("02 Jan 2006, 3:04 PM"))
	fmt.Println(t.Format("Monday, 2 January"))
	fmt.Println(t.UTC().Format(time.Kitchen))

	p, err := time.Parse(time.DateOnly, "2026-08-19")
	fmt.Println(p.Weekday(), p.YearDay(), err)
	_, err = time.Parse(time.DateOnly, "19/08/2026")
	fmt.Println(err != nil)
}
""", {9: 'A fixed zone 5 hours 30 minutes ahead of UTC, like India.',
      10: 'Build one exact moment.',
      12: 'RFC 3339, the format most APIs use.',
      13: 'DateTime and DateOnly were added in Go 1.20.',
      14: 'A ticket style layout written with the reference time.',
      16: 'Same moment shown in UTC, 12 hour clock.',
      18: 'Parse uses the same layout idea, the other way round.',
      20: 'Text that does not match the layout gives an error.'})}
<p><code>RFC3339</code> is the form for machines, <code>2026-12-03T14:07:09+05:30</code>. Year first, then month, then day. It has a nice property: if one sorts such texts by the alphabet, then they are sorted by time. Provided that they are all in the same zone. Use it for everything that goes from one program to the next.</p>
<p>Then the same moment for people. &ldquo;03 Dec 2026, 2:07 PM&rdquo;. &ldquo;Thursday, 3 December&rdquo;. And in UTC with a kitchen clock it is <code>8:37AM</code>, since India is five and a half hours ahead.</p>
<p>Then the other direction. &ldquo;2026-08-19&rdquo; is read, and Go knows that it was a Wednesday and the 231st day of the year. And &ldquo;19/08/2026&rdquo; does not fit the sample, so there is an error. This is a good thing. 03/04/2026 is the third of April for one half of the world and the fourth of March for the other. If a program guesses here, it is right half the time.</p>
<h3>A small sample collection</h3>
<p>For a German date, <code>02.01.2006</code>. For an American one, <code>01/02/2006</code>. For a file name, <code>20060102-150405</code>, so that the files are sorted by time in the folder. For a heading, <code>January 2006</code>. For a time with thousandths, <code>15:04:05.000</code>.</p>
<p>Notice that 15 is the hour with 24 and 3 or 03 the one with 12. If you write 03 and forget the PM, then from two in the afternoon it says 02, and nobody can tell any longer whether somebody rang in the night. In a log file at a bad moment this has cost people an hour.</p>
<p>The names of months and days come in English only. For other languages one needs a package, or a small table with twelve entries. This is often enough.</p>
<h3>Reading with a zone</h3>
<p><code>time.Parse</code> reads a text without a zone as UTC. If somebody has typed in &ldquo;2026-12-03 09:00&rdquo; and means nine o&rsquo;clock in Pune, then you are off by five and a half hours. For this there is <code>time.ParseInLocation</code>, to which one says what is meant. Remember it together with the form in which people type in appointments.</p>
''', kw=['time.Format', 'reference time', '2006-01-02', 'layout', 'time.Parse', 'RFC3339'])

K.lesson('duration', 'Durations and doing maths with time', f'''
<h3>The length of a film</h3>
<p>&ldquo;The film begins at 20:15&rdquo; is a point in time. &ldquo;The film lasts 135 minutes&rdquo; is a duration. One can add them, 22:30. One can subtract two points in time and get a duration. But one cannot add two points in time. &ldquo;20:15 plus 22:30&rdquo; is nonsense, and Go does not even let you write it.</p>
{gorun('maths', """
package main

import (
	"fmt"
	"time"
)

func main() {
	d := 90 * time.Minute
	fmt.Println(d, d.Hours(), int64(d))

	start := time.Date(2026, 12, 3, 9, 0, 0, 0, time.UTC)
	end := start.Add(7*time.Hour + 45*time.Minute)
	fmt.Println(end.Format(time.TimeOnly), end.Sub(start))
	fmt.Println(end.After(start), start.Equal(start.UTC()))

	jan31 := time.Date(2026, 1, 31, 0, 0, 0, 0, time.UTC)
	fmt.Println(jan31.AddDate(0, 1, 0).Format(time.DateOnly))

	fmt.Println(time.Duration(1500) * time.Millisecond)
	fmt.Println((95 * time.Second).Truncate(time.Minute), (95 * time.Second).Round(time.Minute))
	dd, _ := time.ParseDuration("1h15m30s")
	fmt.Println(dd.Seconds())
}
""", {9: 'Durations multiply like numbers.',
      10: 'It prints 1h30m0s. Inside it is nanoseconds.',
      13: 'Add a duration to a time.',
      14: 'Sub gives the gap between two times.',
      15: 'Compare with After, Before and Equal, never with ==.',
      18: '2026 is not a leap year, so Feb 31 rolls into March 3.',
      20: 'Duration(1500) is 1500 ns. Multiply to scale it.',
      21: 'Truncate cuts down, Round goes to the nearest.',
      22: 'ParseDuration reads text such as 1h15m30s.'})}
<h3>Calculating along</h3>
<p><code>90 * time.Minute</code> is printed as <code>1h30m0s</code>, so 1.5 hours. The large number behind it is what it looks like inside: 5,400,000,000,000 nanoseconds. A Duration is nothing but a whole number, and its unit is a billionth of a second.</p>
<p>From this comes the most frequent mistake. <code>time.Sleep(5)</code> does not sleep for five seconds. It sleeps for five billionths of a second, so not at all. Always write the unit with it, <code>5 * time.Second</code>. And if the number is in a variable, then <code>time.Duration(n) * time.Second</code>.</p>
<p>9:00 plus 7 hours 45 is 16:45. The other way round, 16:45 minus 9:00 is <code>7h45m0s</code>.</p>
<p>95 seconds, cut down to minutes, are <code>1m0s</code>. Rounded they are <code>2m0s</code>. Which one do you need? For a telephone bill the provider will have an opinion on it.</p>
<h3>A month is not a duration</h3>
<p>How long is a month? 28, 29, 30 or 31 days. So there is no <code>time.Month</code> as a duration, and there is no <code>time.Day</code> either, since on the day on which the clocks are changed, a day has 23 or 25 hours. For the calendar there is <code>AddDate</code>.</p>
<p>And there it becomes interesting. 31 January plus one month. A 31 February does not exist. Go counts on: 28 February, then three more, 3 March. In the output it says <code>2026-03-03</code>. If you collect a subscription on the 31st of each month, you have just skipped February and in March you have two dates.</p>
<p>What would be right? The last day of February. Go does not decide it for you. The usual way is to remember the wished for day, 31, and each month take the smaller of it and the last day of the month. Ask somebody what is supposed to happen before you write it. It is a question for the business and not for the programmer.</p>
{note('Compare times with <code>t1.Equal(t2)</code>, not <code>==</code>. Two values can describe the same moment in different zones, or one can carry a monotonic clock reading, and then <code>==</code> says false.', 'warn')}
<h3>Working out working hours</h3>
<p>Somebody came at 8:47 and left at 17:12. In between a break of 45 minutes. 17:12 minus 8:47 is 8 hours 25. Minus the break, 7 hours 40. In Go: <code>end.Sub(start) - 45*time.Minute</code>. <code>Hours()</code> makes 7.666 out of it, which is good for multiplying by the wage. For printing it is ugly. <code>7h40m0s</code> is better, and <code>Truncate(time.Minute)</code> cuts away any seconds.</p>
<p>Careful when somebody works through midnight. If only times without a date are stored, 22:00 and 06:00, then minus 16 hours comes out. This is the reason for which one always stores the full point in time. A time without a day is like an address without a town.</p>
''', kw=['time.Duration', 'time.Add', 'Sub', 'AddDate', 'ParseDuration', 'Truncate', 'Equal'])

K.lesson('measure', 'Measuring, timers and tickers', f'''
<h3>The stopwatch and the church clock</h3>
<p>If you want to time a run, you take a stopwatch. You do not look at the church clock. The church clock is sometimes put right. If the sexton sets it back by a minute while you are running, then you have run a kilometre in minus twenty seconds.</p>
<p>A computer has both. A clock that knows what time it is and that is put right again and again over the network. And one that only ever runs forward and does not know what time it is. <code>time.Now()</code> reads both. If you then call <code>time.Since(start)</code>, Go takes the stopwatch. You do not have to do anything for it.</p>
{gorun('timers', """
package main

import (
	"fmt"
	"time"
)

func main() {
	start := time.Now()
	time.Sleep(20 * time.Millisecond)
	took := time.Since(start)
	fmt.Println("slept at least 20ms:", took >= 20*time.Millisecond)

	tk := time.NewTicker(10 * time.Millisecond)
	defer tk.Stop()
	timeout := time.After(55 * time.Millisecond)
	ticks := 0
	for {
		select {
		case <-tk.C:
			ticks++
		case <-timeout:
			fmt.Println("ticks:", ticks >= 4 && ticks <= 5)
			return
		}
	}
}
""", {9: 'Now carries a monotonic reading.',
      11: 'Since uses it, so clock changes do not spoil the result.',
      14: 'A Ticker sends on tk.C every 10 ms.',
      15: 'Stop it when done.',
      16: 'time.After is a one shot timer channel.',
      21: 'Count ticks until the timer fires at 55 ms.'})}
<h3>Reading the checks</h3>
<p>&ldquo;slept at least 20ms: true&rdquo;. At least. A Sleep never sleeps less, but often a bit more. If the computer has something else to do, then you are woken later. So a test may never demand &ldquo;precisely 20&rdquo;.</p>
<p>Then a ticker strikes every 10 milliseconds, and after 55 it is over. 5 strokes, sometimes 4. The program accepts both. You know this from the chapter on select.</p>
{table(['Tool', 'Fires', 'Use it for'], [
    ['<code>time.Sleep(d)</code>', 'Blocks once', 'Simple pauses, retries'],
    ['<code>time.After(d)</code>', 'Once, as a channel', 'Timeouts inside select'],
    ['<code>time.NewTimer(d)</code>', 'Once, can Stop and Reset', 'Debounce, deadlines you change'],
    ['<code>time.NewTicker(d)</code>', 'Every d', 'Heartbeats, polling, metrics'],
    ['<code>time.AfterFunc(d, f)</code>', 'Runs f once in a goroutine', 'Delayed jobs']])}
<h3>Which one when</h3>
<p>An egg timer: <code>time.After</code>. An egg timer that one can wind up again: <code>NewTimer</code> with Reset. A cuckoo clock: <code>NewTicker</code>. And <code>AfterFunc</code>, &ldquo;in ten minutes do this&rdquo;, without anybody having to wait.</p>
<p>A nice example for Reset is the search box. With each letter one would not like to search straight away. One winds up a timer of 300 milliseconds, and with each letter anew. Only when somebody has not typed for 300 milliseconds does it ring. This is called debounce, and you are using it every day without knowing it.</p>
<h3>Where the time goes</h3>
<p>If one writes <code>defer</code> in front of it, one can time a whole function in a single line. At the beginning <code>start := time.Now()</code>, and then a deferred function that prints <code>time.Since(start)</code>. It runs when the function is left, no matter where.</p>
<p>Do not measure once. The first run is nearly always slower, since the files have to come from the disk and connections have to be set up. Do it ten times and look at the middle one and at the slowest. If the middle one is 40 milliseconds and the slowest 900, then you do not have a slow program. You have one that sometimes waits for something. This is a different search. For small pieces of code there are benchmarks, which you will meet in the next chapter.</p>
''', kw=['time.Since', 'monotonic clock', 'Ticker', 'Timer', 'time.After', 'AfterFunc', 'Go 1.23 timers'])

K.lesson('zones', 'Time zones', f'''
<h3>The telephone conference</h3>
<p>Somebody in Bengaluru writes, &ldquo;Let us talk at nine.&rdquo; For the colleague in London it is half past three in the morning. In New York it is half past ten in the evening, and the day before. It is the same moment. There are only different numbers on the wall.</p>
{gorun('zones', """
package main

import (
	"fmt"
	"time"
	_ "time/tzdata"
)

func main() {
	kol, err := time.LoadLocation("Asia/Kolkata")
	if err != nil {
		fmt.Println(err)
		return
	}
	lon, _ := time.LoadLocation("Europe/London")
	ny, _ := time.LoadLocation("America/New_York")

	meet := time.Date(2026, 12, 3, 9, 0, 0, 0, kol)
	for _, z := range []*time.Location{kol, lon, ny, time.UTC} {
		fmt.Printf("%-16s %s\\n", z, meet.In(z).Format("Mon 15:04"))
	}
	fmt.Println(meet.Equal(meet.In(ny)))
}
""", {6: 'Embed the zone database, so it works in tiny containers too.',
      10: 'Load a zone by its IANA name.',
      18: 'One moment, written in Kolkata time.',
      20: 'In shows the same moment in another zone.',
      22: 'Still the same moment, so Equal is true.'})}
<h3>Reading the output</h3>
<p><code>Thu 09:00</code> in Kolkata, <code>Thu 03:30</code> in London, <code>Wed 22:30</code> in New York, and in UTC the same as in London, since it is winter. <code>true</code> at the end: all of them are the same moment, <code>Equal</code> knows this.</p>
<p>In Go a <code>time.Time</code> carries both along, the moment and the zone. <code>In(ny)</code> does not change the moment. It only hangs up a different clock.</p>
<p>Notice that you load zones by names like &ldquo;Asia/Kolkata&rdquo; and not by &ldquo;+05:30&rdquo;. For India it makes no difference. For London it does. In summer it is one hour different there. &ldquo;Europe/London&rdquo; knows this, &ldquo;+00:00&rdquo; does not. And the rules change. Every year some country decides to abolish summer time or to begin it a week later. The names stay, and the list behind them is updated.</p>
<h3>Store in UTC, show locally</h3>
<p>For everything that has happened, store UTC. An order, a log line, a payment. Convert only when a person looks at it.</p>
<p>But there is an exception that hardly anybody mentions. An appointment in the future, &ldquo;On 12 July next year at nine at the dentist in Madrid&rdquo;. If you turn this into UTC today, and Spain abolishes summer time in the meantime, then you will be standing at a locked door an hour early. For such things store what the person said: nine o&rsquo;clock, Madrid. And only calculate when it gets near.</p>
<h3>The list in small containers</h3>
<p>The import <code>time/tzdata</code> with an underscore in front puts the list of all zones into your program. It costs 450 kilobytes. Without it you may be in for a surprise. On your computer everything works, and in the tiny container it says &ldquo;unknown time zone Asia/Kolkata&rdquo;, because the operating system in it has no list. Put it in when you build containers.</p>
<h3>What to write into the database</h3>
<p>Take a plan with three columns for a calendar app. The moment in UTC, so that one can sort and compare. The name of the zone, &ldquo;Europe/Madrid&rdquo;, so that one can show it the way it was meant. And for future appointments, the time on the wall, &ldquo;09:00&rdquo;, as text.</p>
<p>This seems like too much. But look at the questions that will come. &ldquo;What is next?&rdquo; You need UTC. &ldquo;When does it begin for me?&rdquo; UTC plus the zone of whoever is looking. &ldquo;The law has changed, what is now with the dentist?&rdquo; You need nine o&rsquo;clock and Madrid. If one of the three is missing, then one of these questions can no longer be answered, and by then the data is already there.</p>
''', kw=['time zones', 'LoadLocation', 'time/tzdata', 'UTC', 'In'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>time.Now, Format with the reference time, time.Sleep, Durations.</p>',
        '<p>Parse, Add, Sub, AddDate, Since for timing, Ticker and timeouts in select.</p>',
        '<p>Zones with LoadLocation and tzdata, Equal versus ==, the monotonic clock.</p>',
        '<p>Testing time with fake clocks and testing/synctest, timer leaks, scheduling jobs across zones and daylight saving changes.</p>')}
{grow('Print dates.', 'Measure and schedule.', 'Handle zones and test time.')}
<h3>Five small sums</h3>
<p>An order was placed on 3 December at 23:50 in Kolkata. What day is it in UTC? 18:20, still the 3rd. And one placed at 03:00 on the 4th? 21:30 on the 3rd. So if somebody asks for &ldquo;all orders of 3 December&rdquo;, the answer depends on whose 3 December is meant. In reports this is the most frequent reason for two numbers that do not agree.</p>
<p>A token is valid for 15 minutes. Created at 10:00:00, checked at 10:15:00 exactly. Valid or not? <code>now.Before(expiry)</code> says no. <code>!now.After(expiry)</code> says yes. Choose one and write a test for precisely this second.</p>
<p>And how old is somebody born on 29 February 2008, on 28 February 2026? 17 or 18? In different countries the law gives different answers. Time is a subject in which the difficult part is not the calculating.</p>
<h3>A second example: Pilar&rsquo;s night train to Lisbon</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Pilar Quintana is the conductor on a night train from Madrid to Lisbon. Portugal is an hour behind Spain. The train crosses the border at about three.</p>
<p>In her first month she writes in her book, &ldquo;2:55 left the station of Badajoz. 2:20 arrived in Elvas.&rdquo; Her boss reads it twice. &ldquo;You arrived before you left?&rdquo; She had written down what was hanging on the station wall each time. Now she has two watches. On the left wrist one that she never changes. With this she writes the report. On the right one for the passengers.</p>
<p>&ldquo;When shall we be there?&rdquo; asks a man. She says, &ldquo;In five hours and ten minutes.&rdquo; He wants to know the time. &ldquo;Which one?&rdquo; she asks. &ldquo;The one on your telephone or the one in your stomach?&rdquo;</p>
<p>A passenger shows her a ticket from the internet: &ldquo;Departure 04/05.&rdquo; She has already had people who came a month too late, and one who came a month too early and slept in the station. On her own reservations she writes the month in letters. &ldquo;4 May. Then nobody can understand it wrongly.&rdquo;</p>
<p>In the last week of October there is the night with 25 hours. At three it becomes two again. The train stops for an hour in the middle of nowhere, because otherwise it would arrive everywhere too early. A child is awake. &ldquo;Why are we standing here?&rdquo; &ldquo;We are waiting until it is three,&rdquo; says Pilar. &ldquo;But it was already.&rdquo; &ldquo;Yes. Now it will be again.&rdquo;</p>
<p>She measures the time between two stations with a stopwatch, since the railway wants to know it exactly. A trainee took the difference between two station clocks instead. For one stretch he got four minutes less than nothing. The second clock was five minutes slow. &ldquo;The clocks on the wall are for people who want to know whether they are late,&rdquo; says Pilar. &ldquo;For measuring I take one that does not care what time it is.&rdquo;</p>
<p>Her salary comes on the 31st. In months without a 31st there is always a discussion. The old bookkeeper used to pay on the last day. The new program counts on, and in February the money came on 3 March. All 40 conductors rang up on the same morning. &ldquo;Nobody programs such a thing on purpose,&rdquo; says the bookkeeper. &ldquo;No,&rdquo; says Pilar. &ldquo;Somebody just did not ask.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;A day has 24 hours.&rdquo; So people write <code>t.Add(24 * time.Hour)</code> for &ldquo;tomorrow at the same time&rdquo;. Twice a year it is wrong, on the Sundays on which the clocks are changed. Then the reminder rings at eight instead of nine. For &ldquo;tomorrow&rdquo;, take <code>AddDate(0, 0, 1)</code>. This moves the date in the calendar and leaves the time on the wall alone. For &ldquo;in 24 hours&rdquo;, the validity of a token for example, take Add. They sound the same, and they are two different promises.</p>
{task('age', 'm', 'Days until the trip', '<p>Parse both dates with <code>time.DateOnly</code> and print how many days are between them, as <code>days: 45</code>.</p>', """
package main

import (
	"fmt"
	"time"
)

func main() {
	from := "2026-12-03"
	to := "2027-01-17"
	_ = time.DateOnly
	fmt.Println("days:", from, to)
}
""", """
package main

import (
	"fmt"
	"time"
)

func main() {
	from, _ := time.Parse(time.DateOnly, "2026-12-03")
	to, _ := time.Parse(time.DateOnly, "2027-01-17")
	days := int(to.Sub(from).Hours() / 24)
	fmt.Println("days:", days)
}
""", 'days: 45\n', 'Sub gives a Duration. Hours divided by 24 gives days, since both dates are in UTC.')}
''', kw=['beginner', 'expert', 'days between dates'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write today&rsquo;s date in five ways, and for each the sample in Go. Begin with <code>2006-01-02</code>. Cover up the table and check it afterwards. If you get stuck, say: one, two, three, four, five, six, seven.</p>
<p>Then ask three people what date it is one month after 31 January. If you get three different answers, then you have understood why a program should not guess here.</p>
{recap([
    '<b>Layouts</b> are written with the reference time Mon Jan 2 15:04:05 MST 2006. Constants: RFC3339, DateTime, DateOnly, TimeOnly.',
    '<b>Duration</b> is int64 nanoseconds. Add, Sub, AddDate, Truncate, Round, ParseDuration.',
    '<b>Measure</b> with Now and Since, which use the monotonic clock.',
    '<b>Timers and tickers</b> for one shot and repeating events. Stop tickers you start.',
    '<b>Zones</b>: store UTC, show local with In. LoadLocation and time/tzdata. Compare with Equal.'],
    'Standard library 2.1: testing.')}
''', kw=['summary'])

K.quiz('e', 'Which year does Go use in layouts?', ['1970', '2006', '2000', '2009'], 1, 'Reference time.', 'Mon Jan 2 15:04:05 MST 2006.')
K.quiz('e', 'Which layout gives 2026-12-03?', ['YYYY-MM-DD', '2006-01-02', '2006-02-01', 'yyyy-mm-dd'], 1, 'Month 01, day 02.', 'Or use time.DateOnly.')
K.quiz('e', 'What does 90 * time.Minute print?', ['90m', '1h30m0s', '5400', '1.5h'], 1, 'Duration String.', 'Hours, minutes, seconds.')
K.quiz('e', 'How do you time a piece of code?', ['time.Clock()', 'start := time.Now() then time.Since(start)', 'runtime.Time()', 'os.Time'], 1, 'Since.', 'It uses the monotonic clock.')
K.quiz('m', 'Inside, a Duration is?', ['A float of seconds', 'An int64 count of nanoseconds', 'A string', 'A struct of h, m, s'], 1, 'Nanoseconds.', 'About 292 years fit.')
K.quiz('m', 'Jan 31 2026 plus AddDate(0, 1, 0)?', ['Feb 28', 'Mar 3', 'Feb 31', 'An error'], 1, 'Normalised.', 'Feb 31 rolls over 3 days into March.')
K.quiz('m', 'How do you check that two times are the same moment?', ['==', 't1.Equal(t2)', 't1 - t2 == 0', 'reflect.DeepEqual'], 1, 'Equal.', '== also compares zone and monotonic data.')
K.quiz('m', 'Which fires again and again?', ['Timer', 'Ticker', 'time.After', 'Sleep'], 1, 'Ticker.', 'Stop it when done.')
K.quiz('h', 'Why import _ "time/tzdata"?', ['Speed', 'To embed the zone database in the binary for systems without one', 'For UTC', 'It is required'], 1, 'Tiny images.', 'Scratch and distroless images may lack zoneinfo.')
K.quiz('h', 'What changed for timers in Go 1.23?', ['Removed', 'Unreferenced timers are collected and timer channels are unbuffered', 'Became slower', 'Need a context'], 1, 'Go 1.23.', 'Reset and Stop leave no stale value.')
K.quiz('x', 'Interview: a job must run at 2:30 AM local time. What can go wrong?', ['Nothing', 'On daylight saving days 2:30 may not exist or happen twice', 'Go has no clocks', 'Leap years only'], 1, 'DST.', 'Schedule in UTC or handle the gap and overlap.')

K.calc('e', 'Start 09:00, work lasts 7 h 45 min. End time in minutes after midnight?', '1065', '9 h + 7 h 45.', ['16 h 45 min.', '16 &times; 60 = 960.', eq('960 + 45 = 1065')], check=1065)
K.calc('e', 'A Ticker every 10 ms, timeout at 55 ms. How many ticks happen?', '5', '10, 20, 30, 40, 50.', ['60 is after 55.', 'Count the multiples of 10 up to 55.', eq('5 ticks')], check=5)
K.calc('m', 'How many seconds is 1h15m30s?', '4530', 'Convert each part.', ['1 h = 3600 s.', '15 min = 900 s.', '3600 + 900 + 30.', eq('4530 s')], check=4530)
K.calc('m', 'Days from 2026-12-03 to 2027-01-17?', '45', 'Count by month.', ['December 3 to 31 is 28 days.', 'Then 17 days of January.', eq('28 + 17 = 45')], check=45)
K.calc('h', 'IST is UTC+5:30, New York in December is UTC-5. A 9:00 IST meeting is what hour in New York (24 h clock, previous day)?', '22', 'Go via UTC.', ['9:00 IST = 3:30 UTC.', '3:30 &minus; 5 h = 22:30 the day before.', eq('22')], check=22)
K.calc('h', 'Largest Duration is 2^63 &minus; 1 ns, about 9.22e18 ns. About how many years? (1 year is about 3.156e16 ns)', '292', 'Divide.', ['9.22e18 / 3.156e16.', 'About 292.', eq('292 years')], check=292)

K.must('Layouts', 'Reference time Mon Jan 2 15:04:05 MST 2006 (1 2 3 4 5 6 -7). time.RFC3339, DateTime, DateOnly, TimeOnly.')
K.must('Parse and Format', 't.Format(layout), time.Parse(layout, s), time.ParseDuration("1h15m").')
K.must('Maths', 'Duration is int64 ns. t.Add(d), t2.Sub(t1), t.AddDate(y, m, d), Before, After, Equal.')
K.must('Timing', 'time.Since(start) uses the monotonic clock. NewTicker plus defer Stop. time.After in select.')
K.must('Zones', 'LoadLocation("Asia/Kolkata"), t.In(loc), store UTC, import _ "time/tzdata" for small images.')

T = K.topic(
    slug='go-time', topic='go-time', step=(1, 'Text, files and data', 'go-s1', 'Printing, files, JSON and time.', 'Intermediate'),
    title='Dates, durations and timers with time', short='time', badge='1.3', minutes=40,
    lead='Format and parse dates with the reference time, add and subtract durations, measure code with the monotonic clock, use timers and tickers, and handle time zones safely.',
    desc='Go time package, reference time 2006-01-02 15:04:05, Format, Parse, RFC3339 DateTime DateOnly, Duration, Add Sub AddDate, Equal, time.Since monotonic clock, Ticker Timer time.After, Go 1.23 timer changes, LoadLocation, time/tzdata',
    summary='The reference time layout, durations, timing, tickers and time zones.',
    keywords=['time', 'Format', 'Duration', 'Ticker', 'time zone'],
    recap='<p>Write layouts with the reference time, do maths with Durations, measure with Since, and keep times in UTC until you show them.</p>',
    added='2026-12-03')
