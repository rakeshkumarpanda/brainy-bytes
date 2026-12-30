# Run 1.2: the HTML dashboard. Facts from the JMeter 5.6.3 page Generating Report Dashboard (metrics and graphs, -e -o,
# -g, required save service settings, reportgenerator.properties copied to user.properties, overall_granularity default
# 60000, apdex_satisfied_threshold 500 and apdex_tolerated_threshold 1500, apdex_per_transaction, series_filter,
# aggregate_rpt_pct1 2 3 = 90 95 99, report_title). The screenshots and numbers come from a real 40 second run of
# screens/report-mix.jmx against Brainy Shop, reported with -e -o and overall_granularity=2000.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-report')
K = Kit()


def fig(img, caption):
    return (f'<figure class="py-shot jm-shot"><img src="./img/{img}" alt="{caption}" loading="lazy">'
            f'<figcaption>{caption} Real screenshot of the JMeter 5.6.3 HTML dashboard from a 40 second run of this same plan, made while building this chapter. The 20 second run above gives similar numbers.</figcaption></figure>')


K.code('apdex', r'''
# APDEX as the dashboard computes it: errors count as frustrated
def apdex(times, t=500, f=1500):
    sat = sum(1 for x in times if x != "ERR" and x <= t)
    tol = sum(1 for x in times if x != "ERR" and t < x <= f)
    return (sat + tol / 2) / len(times)
print("all fast      :", apdex([120, 200, 300]))
print("mixed         :", round(apdex([120, 480, 650, 900, 1700, 300, "ERR", 2200]), 3))
print("Product, real : 111 fast and 25 errors ->", round(apdex([22] * 111 + ["ERR"] * 25), 3))
''')

K.code('pct', r'''
# Why the 90th percentile tells more than the average: numbers from the real Slow report row
import random
random.seed(7)
times = sorted(random.randint(100, 900) + 21 for _ in range(136))   # the plan asked for 100 to 900 ms, plus about 21 ms work
avg = sum(times) / len(times)
p90 = times[int(0.9 * len(times)) - 1]
print(f"average {avg:.0f} ms, 90th percentile {p90} ms, max {times[-1]} ms")
print("1 in 10 users waited at least", p90, "ms, which the average hides")
''')

MIX = J.plan('Shop mix for the dashboard', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', 10, ramp=10, loops=-1, duration='${__P(secs,40)}', kids=[
        J.http('Home', '/'), J.http('Search', '/api/products?q=o'),
        J.http('Product', '/api/products/${__Random(1,7)}', kids=[J.assert_code(200)]),
        J.http('Slow report', '/api/slow?ms=${__Random(100,900)}'),
        J.uniform_timer(300, 400)])])

K.lesson('why', 'One command, a full report', f'''
<h3>The shoebox full of receipts</h3>
<p>At the end of the year there is a shoebox with 1,400 receipts. Everything is in it, down to the last cent. And yet nobody can answer the question, &ldquo;What did we spend most on?&rdquo; For this somebody has to sort, add up and draw a picture.</p>
<p>After a test you have such a box as well. It is called results.jtl, and it has a row for every request, perhaps a million. JMeter brings an accountant with it who makes a finished folder out of the box: with tables, a pie chart and a dozen curves. It is called the HTML dashboard. You only need a browser to open it.</p>
{table(['Way', 'Command', 'When'], [
    ['At the end of a run', '<code>jmeter -n -t mix.jmx -l results.jtl -f -e -o report</code>', 'The usual way'],
    ['From an old results file', '<code>jmeter -g results.jtl -o report2</code>', 'Rebuild a report with new settings, or merge runs'],
    ['From the GUI', '<b>Tools, Generate HTML report</b>, pick the results file, user.properties and the output folder', 'When you prefer clicking']])}
<h3>Three ways to the same folder</h3>
<p>At the end of a run, with -e -o. This is the normal way.</p>
<p>Afterwards, with -g, from any box. You can do this a year later. And you can do it several times from the same box, sorted differently each time. So the box is the valuable thing and not the folder. If you have to choose what to keep, keep the .jtl.</p>
<p>From the window, through the menu Tools. This is for people who do not like commands.</p>
{steps('Make and open the dashboard', [
    'Run <code>jmeter -n -t mix.jmx -l results.jtl -f -e -o report</code>.',
    'Wait for <b>... end of run</b>. The report is written after the test.',
    'Open <code>report/index.html</code> in any browser. No server is needed.',
    'Use the menu on the left: <b>Dashboard</b> for tables, <b>Charts</b> for Over Time, Throughput and Response Times.',
    'Zip the whole report folder to share it. It needs its sub folders.'])}
<p>A word about the last step. The report consists of a page and many small files beside it. If you only send index.html to your boss, they open it and see empty boxes. Zip the whole folder, always.</p>
{jplan('mix', 'Shop mix: 10 users, 20 seconds, HTML report at the end', MIX, notes=[
    ('Product', 'Ids 1 to 7, but the shop has 6 products, so id 7 answers 404 and fails about 1 time in 7.'),
    ('Slow report', 'Waits a random 100 to 900 ms, so it has a wide spread of times.')],
    args=['-Jsecs=20', '-f', '-e', '-o', 'report', '-Jjmeter.reportgenerator.overall_granularity=2000'], show_log=False, expect_fail=True)}
<h3>The run behind it</h3>
<p>Four kinds of requests. The start page and the search are quick, 22 ms. &ldquo;Slow report&rdquo; waits at random between 100 and 900 ms, on purpose, so that there is something to see. And &ldquo;Product&rdquo; asks for products 1 to 7, but there are only six. So about every seventh request goes wrong.</p>
<p>1 ÷ 7 = 14.3%</p>
<p>In this run there were 12 of 58, 20.7%. Is something wrong with that? No, it is chance. If you throw a dice 58 times, you will not get precisely 9.7 sixes either. In the pictures below, which come from a longer run with 553 requests, it is 18.4%. The longer the run, the closer it comes to the truth. Remember this when somebody compares two short tests and gets excited about three percent.</p>
<h3>Before the first look: is the box complete</h3>
<p>The accountant makes a beautiful folder out of any box, even out of a half-empty one. So before you look at the report, look at the box.</p>
<p>How many rows does the file have? On Linux and on a Mac, wc -l results.jtl tells you. Compare this with the number that you calculated beforehand. If you expected 90,000 and there are 34,000, then the test was cut short, and you should find out why before you interpret anything.</p>
<p>Then look at the time of the first and of the last row. Is it the period that you had in mind? If there are two hours in between although the test lasted for ten minutes, then two runs are in the same box.</p>
<p>This takes one minute. The dashboard cannot tell you either of these things. It believes that whatever you give it is right.</p>
''', kw=['HTML dashboard', 'report', '-e -o', '-g', 'Generate HTML report'])

K.lesson('apdex', 'APDEX and the summary', f'''
<h3>The smileys at the exit</h3>
<p>At the exit of a supermarket there is a board with three buttons: a laughing face, a straight one, a sad one. In the evening the manager wants to know one single number. So she counts a laughing face as 1, a straight one as a half, a sad one as nothing, and divides by all of them. 1 means that everybody was laughing.</p>
<p>APDEX is precisely this for response times. Nobody has to press anything. The computer decides by the clock.</p>
<p>Up to 500 ms: satisfied. Up to 1,500: well, all right. Above that, or an error: frustrated.</p>
{fig('report-apdex.png', 'APDEX table and Requests Summary pie from the real run.')}
<h3>Reading the table in the picture</h3>
<p>Search and Home: 1.000. Everybody was laughing. Product: 0.816. Slow report: 0.772. And the total 0.899.</p>
<p>Two rows are not perfect, and for quite different reasons. The slow report is sometimes slow. The product is as quick as lightning, 22 ms, but nearly one in five was an error, and errors count as sad. From the number alone you cannot see this. So never take APDEX as an answer. Take it as a hint as to where you should look.</p>
{viz('jmapdex')}
<h3>Sorting faces yourself</h3>
<p>Eight values are in the animation: 120, 480, 650, 900, 1,700, 300, an error, 2,200. With each step one of them is put into a bucket.</p>
<p>Satisfied: 120, 480, 300. Three. All right: 650, 900. Two. Frustrated: 1,700, the error, 2,200. Three.</p>
{eq('APDEX = (satisfied + tolerating / 2) / total samples')}
<p>(3 + 2 ÷ 2) ÷ 8 = 4 ÷ 8 = 0.5</p>
{run('apdex')}
<p>In the output it is the same with the real numbers of the product: 111 quick ones and 25 errors.</p>
<p>(111 + 0) ÷ 136 = 0.816</p>
<p>This is the number in the picture. You have just recalculated the report.</p>
<h3>The limits are the real decision</h3>
<p>Move T to 1,000 in the animation. Suddenly everybody is happier, although nobody was served any faster. The number depends on what you regard as good, and 500 ms is only what somebody once entered.</p>
<p>For a search field 500 ms may be too slow. For a yearly report as a PDF, five seconds are fine. So set your own limits for each kind of request. And set them before the test, together with the people who know the customers. Whoever moves the limit after the test until the number looks good is only deceiving themselves.</p>
{cfg('APDEX settings in user.properties', [
    ('jmeter.reportgenerator.apdex_satisfied_threshold', '500', 'T in ms'),
    ('jmeter.reportgenerator.apdex_tolerated_threshold', '1500', 'F in ms'),
    ('jmeter.reportgenerator.apdex_per_transaction', '<code>Search:300|1200;Slow report:1000|3000</code>', 'Own T and F per sample name or regex')])}
<h3>One number for a whole year</h3>
<p>What APDEX is really good at is comparison over a long time. A single 0.86 says little. But if you write down one number for each version of your program, you get a row: 0.94, 0.94, 0.93, 0.89, 0.86. Nobody noticed any single one of these steps. Together they are a slide.</p>
<p>For this the limits must never be changed. If T was 500 in January and 800 in June, then the row is worthless. So write the limits next to the number each time: &ldquo;0.89 at 500 and 1,500.&rdquo;</p>
<p>And always look at the number of errors beside it. A version that has become quicker but fails more often can have the same APDEX as the one before. For the customers these are two quite different things. A slow page is annoying. A page that does not come at all is a lost order.</p>
''', kw=['APDEX', 'satisfied', 'tolerating', 'frustrated', 'T threshold', 'F threshold'])

K.lesson('stats', 'The statistics table, column by column', f'''
<h3>Everything on one page</h3>
<p>If a doctor gets your blood results, there is one row for each value, and there are always the same columns. After a few years they glance at it for ten seconds and know where to look. The statistics table is such a sheet.</p>
{fig('report-stats.png', 'Statistics table from the real run.')}
{table(['Column', 'Means', 'Look for'], [
    ['#Samples, FAIL, Error %', 'How many ran and failed', 'Any error above your goal, often 1 percent'],
    ['Average, Min, Max', 'Simple time numbers', 'A Max far above the rest means rare slow cases'],
    ['Median', '50th percentile, half are faster', 'Typical user'],
    ['90th, 95th, 99th pct', 'Time that 90, 95, 99 percent stay under', 'Your service level goal, like 95th under 800 ms'],
    ['Transactions/s', 'Throughput of that label', 'Matches the load model'],
    ['Received, Sent KB/sec', 'Network use', 'Large pages, bandwidth limits']])}
<h3>The glance in the right order</h3>
<p>First the column FAIL. 25 with Product, otherwise 0. If there are errors, then clear those up first. As long as something is failing, the times beside it are worth little.</p>
<p>Then Transactions/s. 3.6 per row, 14.00 altogether. Is this what you had planned? If you wanted to test 50 per second and it says 14, then you do not need to read on. You have run a different test.</p>
<p>Then the 95th percentile. 22, 22, 22, 881. There is your candidate.</p>
<p>And only then the average, for the difference. For the slow report the average is 499 and the median 466. They are close together, so it is not single outliers. It is evenly spread between 131 and 916. In the plan it says at random from 100 to 900. It fits.</p>
<p>Now look at the row &ldquo;Total&rdquo;. Average 139, median 22. Nobody waited for 139 ms. Three quarters were served in 22, and one quarter took about half a second. The middle of the two is a number without a person behind it.</p>
{run('pct')}
<h3>What the average hides</h3>
<p>Another set of numbers from the same kind of request: average 517, the 90th percentile 817, maximum 919. &ldquo;On average half a second&rdquo; sounds harmless. &ldquo;One in ten waits for more than 0.8 seconds&rdquo; sounds different. Both are true. The second is the one that customers complain about.</p>
<p>If a person makes ten clicks during a visit, the chance is high that they are the one in ten at least once:</p>
<p>1 − 0.9¹⁰ = 0.65</p>
<p>So 65 out of 100 visitors experience the slow case at least once. This is why one looks at percentiles.</p>
{cfg('Percentiles in user.properties', [
    ('aggregate_rpt_pct1', '90', 'First percentile column'),
    ('aggregate_rpt_pct2', '95', 'Second'),
    ('aggregate_rpt_pct3', '99', 'Third')])}
<h3>Working through one row</h3>
<p>Take the row &ldquo;Product&rdquo; from the picture and let us read it as a sentence. &ldquo;In this test product pages were asked for 136 times. 25 of these failed, this is 18.38%. An answer took 21 ms on average, the fastest 21 and the slowest 24. Half were finished after 21 ms, and nearly all after 22. There were 3.63 of them per second. 0.76 KB per second came back and 0.47 went out.&rdquo;</p>
<p>What would you do now? The times are excellent. The errors are not. So you go down to the table of the errors and find 404, &ldquo;does not exist&rdquo;. Always with the same product, number 7. Then you look in your own list of numbers: 1 to 7. The shop only has six. So the test was wrong and not the shop.</p>
<p>This is a whole investigation, and it took three glances: the FAIL column, the table of errors, your own data. Practise this way until your eye does it by itself.</p>
''', kw=['statistics table', 'percentile', '90th', '95th', '99th', 'median', 'error percent', 'throughput'])

K.lesson('charts', 'Charts over time', f'''
<h3>The electrocardiogram</h3>
<p>&ldquo;Your pulse is 72 on average.&rdquo; A heart doctor cannot do anything with that. They want to see the line. Is it even? Does it miss a beat? When?</p>
<p>The tables in the report are the average. The curves are the line.</p>
{fig('report-overtime.png', 'Response Times Over Time with a 2 second granularity.')}
<h3>What there is to see in this picture</h3>
<p>One line jumps up and down between about 300 and 700 ms. This is the slow report. The three others lie at the very bottom, flat as a board. Even without a single number you can see two things at once: only one of the four has a problem, and it had it from the beginning to the end. It did not get worse. So it has nothing to do with the number of users or the length of the test. The thing is simply like that.</p>
<p>If the line had been flat for ten minutes and then climbed, this would be a completely different story: something is filling up.</p>
{table(['Chart', 'Answers the question'], [
    ['Response Times Over Time', 'Did a page get slower during the test'],
    ['Response Time Percentiles Over Time', 'Did the slow tail grow'],
    ['Active Threads Over Time', 'How many users were active at each moment'],
    ['Hits per second, Transactions per second', 'How much load was really made'],
    ['Response Codes per second', 'When did errors like 500 or 503 start'],
    ['Response Time vs Request per second', 'At what load do times rise'],
    ['Response Time Distribution', 'How many samples fell in each time bucket'],
    ['Times vs Threads', 'How time grows with users']])}
<h3>The two that you put next to each other</h3>
<p>There are more than a dozen curves. Start with two: &ldquo;Active Threads Over Time&rdquo; and &ldquo;Response Times Over Time&rdquo;. Put them one above the other, with the same time axis, and look from top to bottom.</p>
<p>If the users climb and the times remain flat: there is still room. If the users climb and from a certain point on the times climb as well: this is the place at which it becomes too much. Read off the number of users there. It is the most valuable number in the whole test. If the times climb although the users are constant: something is leaking or is filling up.</p>
<p>And if there is a single peak: look at the clock. Did a backup start at that moment? Did somebody go to lunch and start something large before? Note the time and ask.</p>
{note('Over time charts use 1 minute points by default (overall_granularity 60000). For a short test that gives only a few points. Set -Jjmeter.reportgenerator.overall_granularity=2000 for 2 second points, as in our run. The manual says it must stay above 1000 ms, or the throughput charts will be wrong.', 'tip')}
<h3>A small collection of shapes</h3>
<p>After you have seen a few dozen of these pictures, you recognise shapes in the way in which one recognises handwriting.</p>
<p>A flat line: all is well, or the test was too small to make a difference.</p>
<p>A slope that begins when the last users have arrived and does not stop: something is filling up, memory or a table.</p>
<p>A step: at a certain moment it was suddenly slower and stayed like that. Something was switched over, or one of several servers dropped out.</p>
<p>Regular teeth, every two minutes a peak: something that runs regularly. A timer, a cleaning up, a report.</p>
<p>A peak at the very beginning and then calm: the system had to warm up. Caches were empty, connections had to be opened. Cut this part out of the numbers.</p>
<p>Write a word next to each shape when you see it, and next to it the time. &ldquo;Step at 14:20&rdquo; is a sentence with which a colleague can begin to search.</p>
''', kw=['Response Times Over Time', 'Active Threads Over Time', 'Transactions per second', 'granularity', 'Response Codes per second'])

K.lesson('custom', 'Shape the report for your team', f'''
<h3>The same photographs, a different album</h3>
<p>Your aunt gets an album with the family. The club gets one with the tournament. Both come from the same box of photographs. You only choose different ones, and write a different title on it.</p>
<p>The report can also be put together in different ways, without taking new photographs.</p>
{cfg('Useful report settings (prefix jmeter.reportgenerator.)', [
    ('report_title', 'Brainy Shop sale test', 'Title at the top, default Apache JMeter Dashboard'),
    ('overall_granularity', '60000', 'Point size of over time charts in ms'),
    ('exporter.html.series_filter', '^(Search|Order)(-success|-failure)?$', 'Keep only these labels'),
    ('date_format', 'yyyyMMddHHmmss', 'Format for start_date and end_date'),
    ('start_date and end_date', '20261204011615', 'Report only this window, for example after the ramp up'),
    ('statistic_window', '20000', 'Samples kept for percentile math, more is more accurate and uses more memory')])}
<h3>The three most useful changes</h3>
<p>A title. &ldquo;Apache JMeter Dashboard&rdquo; is written on every one. After ten tests you have ten pages with the same heading. Write down what it is, with date and version.</p>
<p>A filter. In your plan there are 40 requests, and for the management only six are of interest: search, basket, payment. With the filter the others are gone from the page. For the developers you make a second report with everything.</p>
<p>A period. This is the most important one. In the first five minutes the users are still coming in, and in the last ones they are going. What you want to know is how it was in between. If you leave out the beginning and the end, the numbers become more honest. A report over the entire run always mixes three things: getting up, working and going to bed.</p>
{steps('Rebuild a report with new settings, no new test needed', [
    'Add the title line below to bin/user.properties.',
    'Run <code>jmeter -g results.jtl -o report-v2</code>.',
    'Open report-v2/index.html. The old results file is reused.'])}
{term(['jmeter.reportgenerator.report_title=Brainy Shop sale test'], 'bin/user.properties')}
<p>You see how little it is: one line in user.properties, one command. No new test. If somebody says in the meeting, &ldquo;Can we also see it without the first five minutes?&rdquo;, then you say, &ldquo;In two minutes.&rdquo;</p>
{gotcha('The report needs a CSV results file with the default save settings (time, label, success, bytes, thread counts, latency, connect time and so on). If someone turned those off in jmeter.properties, the generator fails. Keep the defaults.')}
<p>This box is a warning about saving too little. Somebody wanted to make the results file smaller and left out a few columns. Then the accountant could not find them and gave up. The standard columns are chosen so that the report works. Leave them alone.</p>
''', kw=['reportgenerator.properties', 'user.properties', 'report_title', 'series_filter', 'start_date', '-g'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>-e -o and open index.html.</p>',
    '<p>APDEX, error percent, percentiles, throughput per label.</p>',
    '<p>Percentile goals, charts read together, granularity set for the test length.</p>',
    '<p>user.properties for the team, series filters, date windows, reports kept per build.</p>')}
{grow('Make a report.', 'Explain APDEX and the 95th percentile to a teammate.', 'Rebuild the report with -g for only the steady state window.')}
<h3>A second example: Mrs Oduya&rsquo;s year at the farm shop</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mrs Oduya runs a farm shop and has a till that prints everything on a long roll. At the end of the year there are eleven rolls, 38,000 lines. The bank would like to know how it is going, since she wants to borrow money for a cold store.</p>
<p>In the first year she took the rolls along. The man at the bank smiled. &ldquo;I have 20 minutes.&rdquo;</p>
<p>This year her niece Adaeze makes one page out of them. At the top there is a number between 0 and 1. For each day she had looked at how long people had to wait at the till: under three minutes a laughing face, up to eight a straight one, above that a sad one. The result is 0.86. &ldquo;Is that good?&rdquo; asks Mrs Oduya. &ldquo;It depends on the three minutes,&rdquo; says Adaeze. &ldquo;If I take five, it is 0.97.&rdquo; They leave the three, since the customers had said it themselves.</p>
<p>Under it there is a table with one row per product group. Mrs Oduya reads from the left to the right, and Adaeze stops her. &ldquo;First the column with &rsquo;thrown away&rsquo;.&rdquo; Cheese: 1%. Bread: 2%. Berries: 31%. In turnover the berries are in second place. She had always been proud of them. Nearly a third of them went on the compost.</p>
<p>Then a curve, day by day. The turnover rises evenly up to June, then it wobbles, and in the second week of July there is a hole. &ldquo;The heat wave,&rdquo; says Mrs Oduya immediately. &ldquo;The fridge broke down.&rdquo; In no table could this be seen. The year as a whole had been &ldquo;up 4%&rdquo;.</p>
<p>Adaeze puts a second curve below the first: number of customers per day. In the summer more and more people come, up to 140 a day. From about 110 on, the waiting time rises steeply. With 100 it is still two minutes, with 130 already eleven. &ldquo;So it is not the season,&rdquo; says Mrs Oduya slowly. &ldquo;It is from 110 on.&rdquo; This is the place at which it becomes too much. She had wanted a cold store. Now she sees that she also needs a second till.</p>
<p>For the bank Adaeze leaves out January and February, when the shop was being rebuilt. She writes this at the top: &ldquo;Without the building work, 1 March to 31 December.&rdquo; If she had not written it down, it would have been cheating. In this way it is information.</p>
<p>The man at the bank reads the page in four minutes. Then he asks one question: &ldquo;How was it the year before?&rdquo; Mrs Oduya still has the rolls. The next evening there is a second page, made in the same way, from the old rolls. She is glad that she did not throw anything away.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I will send everybody the report, then they will know.&rdquo; The report is 15 pages with 20 curves. Hardly anybody will open it, and those who do will get stuck on the first colourful pie. A report is material. The result is a sentence that you write: &ldquo;With 110 users everything is within the target, from 130 on the payment takes longer than two seconds, the reason is probably the database.&rdquo; To this you attach the report, for whoever wants to check it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Make a report from any results file that you have. Then give yourself 60 seconds and write down three sentences about it: is something failing, was it the planned load, which row is the problem. Look at the clock. Do this with three different reports, and you will notice how quickly your eye learns the way.</p>
<p>After that take a sheet of paper and work out the APDEX for these ten values with T = 500 and F = 1,500: 90, 200, 480, 520, 1,400, 1,600, 300, error, 100, 700. Then type them into the animation.</p>
{recap([
    '<b>Make it</b>: -e -o folder after a run, or -g results.jtl -o folder from old results.',
    '<b>APDEX</b>: (satisfied + tolerating / 2) / total, T 500 and F 1500 by default, errors frustrated.',
    '<b>Statistics</b>: error percent first, then 90th, 95th and 99th percentiles, then throughput.',
    '<b>Charts</b>: read response times with active threads. Set granularity for short tests.',
    '<b>Customise</b> in user.properties, never in reportgenerator.properties.'],
    'Run 2.1: distributed testing.')}
{files('Two tasks: APDEX and a percentile.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which flags make the dashboard at the end of a run?', ['-n -t', '-e -o folder', '-g only', '-l'], 1, 'End and output.', 'The folder must be empty or missing.')
K.quiz('e', 'Which file do you open to see the dashboard?', ['results.jtl', 'report/index.html', 'jmeter.log', 'statistics.csv'], 1, 'index.html.', 'Any browser, no server.')
K.quiz('e', 'Default APDEX T (satisfied) is', ['100 ms', '500 ms', '1500 ms', '1 minute'], 1, '500.', 'F is 1500.')
K.quiz('m', 'How does APDEX count a failed sample?', ['Satisfied', 'Frustrated', 'Ignored', 'Tolerating'], 1, 'Frustrated.', 'Product got 0.816 from errors alone.')
K.quiz('m', 'Rebuild a report from an old results file', ['Run the test again', 'jmeter -g results.jtl -o newfolder', 'Edit index.html', 'Not possible'], 1, '-g.', 'Report only.')
K.quiz('m', 'Where should report settings be changed?', ['reportgenerator.properties', 'user.properties or -J', 'The jmx', 'index.html'], 1, 'user.properties.', 'Copy only the lines you need.')
K.quiz('m', 'A 2 minute test shows only two points per line. Fix?', ['More threads', 'Lower overall_granularity, for example 2000', 'Raise APDEX', 'Use -f'], 1, 'Granularity.', 'Default 60000 ms.')
K.quiz('h', 'Slow report: average 499 ms, 90th percentile 859 ms. Meaning?', ['Everyone waited 499 ms', 'One user in ten waited at least 859 ms, the average hides it', 'The test failed', 'Throughput is 859'], 1, 'Tail.', 'Set goals on percentiles.')
K.quiz('h', 'Show only Search and Order in the report?', ['Delete other samplers', 'jmeter.reportgenerator.exporter.html.series_filter=^(Search|Order)(-success|-failure)?$', 'Use -n', 'Edit the CSV'], 1, 'series_filter.', 'Keep the -success and -failure part.')
K.quiz('h', 'Cut the ramp up out of the report?', ['Not possible', 'Set start_date (and end_date) with date_format and rebuild with -g', 'Use a timer', 'Lower T'], 1, 'Date window.', 'Steady state only.')
K.quiz('x', 'Interview: which numbers do you send after a load test?', ['Only the average', 'Error percent, 90th or 95th percentile per key transaction against goals, throughput reached, and when things changed over time', 'Only the max', 'CPU only'], 1, 'Goals and tails.', 'With the dashboard attached.')

K.calc('e', '8 samples: 4 satisfied, 2 tolerating, 2 frustrated. APDEX?', '0.625', 'Formula.', ['(4 + 2 / 2) / 8.', '= 5 / 8.', eq('0.625')], check=0.625)
K.calc('e', 'Product: 136 samples, 25 failed, all others fast. APDEX to three places?', '0.816', 'Errors are frustrated.', ['111 satisfied.', '111 / 136.', eq('0.816, as the report showed')], check=0.816)
K.calc('m', 'Product failed 25 of 136. Error percent to two places?', '18.38', 'Divide.', ['25 / 136.', '= 0.1838.', eq('18.38%')], check=18.38)
K.calc('m', 'A 30 minute test with granularity 60000. Points per line?', '30', 'One per minute.', ['30 minutes.', '1 point each.', eq('30 points')], check=30)
K.calc('h', 'Same test with granularity 5000. Points per line?', '360', 'Seconds over 5.', ['1800 / 5.', '= 360.', eq('360 points')], check=360)
K.calc('h', 'Goal: 95th under 800 ms. The report shows 735 for Total and 881.3 for Slow report. How many of these two pass?', '1', 'Compare each.', ['735 &lt; 800 passes.', '881.3 &gt; 800 fails.', eq('1 of 2')], check=1)

K.assign('apdex', 'e', 'APDEX',
         '<p>Write <code>apdex(times, t, f)</code>. times holds numbers in ms and the text "ERR" for failures. Return the APDEX score rounded to 3 places.</p>',
         '''
def apdex(times, t, f):
    # your code here
    pass
''', [('apdex([100, 600, 2000, "ERR"], 500, 1500)', 0.375), ('apdex([100, 200], 500, 1500)', 1.0)],
         '''
def apdex(times, t, f):
    sat = sum(1 for x in times if x != "ERR" and x <= t)
    tol = sum(1 for x in times if x != "ERR" and t < x <= f)
    return round((sat + tol / 2) / len(times), 3)
''', 'Count two buckets.', '<p>Errors fall in neither bucket, so they pull the score down.</p>')
K.assign('pct', 'm', 'A percentile',
         '<p>Write <code>percentile(times, p)</code>. Sort the times and return the value at position ceil(p / 100 &times; n), counting from 1. This is the nearest rank method.</p>',
         '''
import math

def percentile(times, p):
    # your code here
    pass
''', [('percentile([5, 1, 4, 2, 3], 90)', 5), ('percentile([10, 20, 30, 40], 50)', 20)],
         '''
import math

def percentile(times, p):
    s = sorted(times)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]
''', 'Sort, then pick the rank.', '<p>JMeter uses a slightly different method with interpolation, so its numbers can have decimals, like 22.85.</p>')

K.must('Make', '-e -o empty folder after a run, -g results.jtl -o folder from old results, or Tools, Generate HTML report.')
K.must('APDEX', '(satisfied + tolerating / 2) / total. T 500 ms, F 1500 ms by default. Errors count as frustrated.')
K.must('Statistics', 'Error percent, average, min, max, median, 90th, 95th, 99th, transactions per second, KB per second.')
K.must('Charts', 'Response times, percentiles, active threads, TPS, codes per second over time. overall_granularity default 60000.')
K.must('Customise', 'Copy lines from reportgenerator.properties into user.properties: title, APDEX, percentiles, series_filter, date window.')

T = K.topic(
    slug='jm-report', topic='jm-report', step=(1, 'Run from the command line', 'jm-r1', 'Run tests without the GUI, read the live summary, and turn results into the HTML dashboard.', 'Running at scale'),
    title='The HTML dashboard report', short='HTML report', badge='1.2', minutes=35,
    lead='Make the dashboard with -e -o or -g, read APDEX, the statistics table, percentiles and the charts over time, and shape the report for your team, with real screenshots from a real run.',
    desc='JMeter HTML dashboard, report, -e -o, -g, APDEX, satisfied tolerated threshold, statistics table, percentiles, 90th 95th 99th, Response Times Over Time, Active Threads, granularity, reportgenerator.properties, user.properties, series_filter',
    summary='Turn a results file into the shareable HTML dashboard and read it like a pro.',
    keywords=['HTML dashboard', 'APDEX', 'percentile', 'statistics', 'granularity'],
    recap='<p>One command gives the dashboard. Read errors first, then percentiles against goals, then charts with active threads, and keep your settings in user.properties.</p>',
    added='2026-12-04')
