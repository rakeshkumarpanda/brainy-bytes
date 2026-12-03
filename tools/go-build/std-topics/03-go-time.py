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
{talk('Most languages format dates with letter codes such as YYYY or dd. Go is different. You write an example of how the date should look, using one fixed moment called the reference time: Monday, January 2, 2006 at 3:04:05 PM, in the zone MST, which is seven hours behind UTC. It is easy to remember as 1 2 3 4 5 6 7: month 1, day 2, hour 3, minute 4, second 5, year 06, zone minus 7. If you want a railway ticket style date like 03 Dec 2026, you write 02 Jan 2006.')}
{viz('gotime')}
{table(['Part', 'Write in the layout', 'Example'], [
    ['Year', '<code>2006</code> or <code>06</code>', '2026, 26'],
    ['Month', '<code>01</code>, <code>1</code>, <code>Jan</code>, <code>January</code>', '12, 12, Dec, December'],
    ['Day', '<code>02</code>, <code>2</code>, <code>Mon</code>, <code>Monday</code>', '03, 3, Thu, Thursday'],
    ['Hour', '<code>15</code> (24 hour), <code>03</code> or <code>3</code> (12 hour) with <code>PM</code>', '14, 02 PM'],
    ['Minute and second', '<code>04</code>, <code>05</code>, fractions <code>.000</code>', '07, 09, .123'],
    ['Zone', '<code>MST</code>, <code>-07:00</code>, <code>Z07:00</code>', 'IST, +05:30']])}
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
''', kw=['time.Format', 'reference time', '2006-01-02', 'layout', 'time.Parse', 'RFC3339'])

K.lesson('duration', 'Durations and doing maths with time', f'''
{talk('A time dot Duration is just a count of nanoseconds stored in an int64. Constants like time dot Second and time dot Minute let you write 90 times time dot Minute and get 1h30m0s. You can add a duration to a time, subtract two times to get a duration, and compare times with Before, After and Equal. Calendar steps use AddDate: one month after January 31 is not February 31, so Go rolls over into March, the same way a bank statement date can surprise you.')}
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
{note('Compare times with <code>t1.Equal(t2)</code>, not <code>==</code>. Two values can describe the same moment in different zones, or one can carry a monotonic clock reading, and then <code>==</code> says false.', 'warn')}
''', kw=['time.Duration', 'time.Add', 'Sub', 'AddDate', 'ParseDuration', 'Truncate', 'Equal'])

K.lesson('measure', 'Measuring, timers and tickers', f'''
{talk('To time how long work takes, take time dot Now before it and call time dot Since after. Go uses the monotonic clock for this, a clock that only moves forward, so the result stays right even if the computer clock is changed by the network. A Timer fires once, like an egg timer. A Ticker fires again and again, like a wall clock that ticks every second. Since Go 1.23, timers you stop using are cleaned up by the garbage collector, and Stop or Reset never leave an old value waiting in the channel.')}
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
{table(['Tool', 'Fires', 'Use it for'], [
    ['<code>time.Sleep(d)</code>', 'Blocks once', 'Simple pauses, retries'],
    ['<code>time.After(d)</code>', 'Once, as a channel', 'Timeouts inside select'],
    ['<code>time.NewTimer(d)</code>', 'Once, can Stop and Reset', 'Debounce, deadlines you change'],
    ['<code>time.NewTicker(d)</code>', 'Every d', 'Heartbeats, polling, metrics'],
    ['<code>time.AfterFunc(d, f)</code>', 'Runs f once in a goroutine', 'Delayed jobs']])}
''', kw=['time.Since', 'monotonic clock', 'Ticker', 'Timer', 'time.After', 'AfterFunc', 'Go 1.23 timers'])

K.lesson('zones', 'Time zones', f'''
{talk('A meeting at 9 AM in Bengaluru is 3:30 AM in London. Go keeps the moment and the zone together. time dot LoadLocation loads a zone by its name, such as Asia slash Kolkata or Europe slash London, from the zone database on the computer. Small containers often do not have that database, so a program can carry it inside the binary by importing time slash tzdata, at a cost of about 450 KB. A good rule is to store and send times in UTC and only convert to a local zone when you show them to a person.')}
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
''', kw=['time zones', 'LoadLocation', 'time/tzdata', 'UTC', 'In'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>time.Now, Format with the reference time, time.Sleep, Durations.</p>',
        '<p>Parse, Add, Sub, AddDate, Since for timing, Ticker and timeouts in select.</p>',
        '<p>Zones with LoadLocation and tzdata, Equal versus ==, the monotonic clock.</p>',
        '<p>Testing time with fake clocks and testing/synctest, timer leaks, scheduling jobs across zones and daylight saving changes.</p>')}
{grow('Print dates.', 'Measure and schedule.', 'Handle zones and test time.')}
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
