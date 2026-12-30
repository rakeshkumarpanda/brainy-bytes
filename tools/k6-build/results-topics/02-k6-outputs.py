# Results 11.2: real time outputs and the web dashboard. Facts from the Grafana k6 documentation
# (results-output/real-time: write to CSV or JSON files, or stream to services such as Grafana Cloud k6, CloudWatch,
# Kafka, Datadog, Dynatrace, Elasticsearch, InfluxDB, Netdata, New Relic, OpenTelemetry, Prometheus remote write,
# TimescaleDB and StatsD; json.md and csv.md formats; web-dashboard: K6_WEB_DASHBOARD, _HOST localhost, _PORT 5665,
# _PERIOD 10s, _OPEN false, _EXPORT for an HTML report, port -1 in CI; --out can be given several times; --tag adds
# a tag to every metric), checked December 2026. All runs and the linked HTML report are real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs

K = Kit()

K.lesson('why', 'From totals to every single sample', f'''
<h3>The bill and the receipt</h3>
<p>At the end of the month your bank tells you, &ldquo;You have spent 1,840 dollars.&rdquo; This is right, and it is of little help. 600 of it are the rent. But where did the rest go? You take out the receipts. On the 3rd: 12 for lunch. On the 4th: 12. On the 9th, at 23:14: 310 for something that you do not remember. Now you know what to talk about.</p>
<p>The sum tells you how it ended. The receipts tell you what happened, and when.</p>
<p>The report at the end of a k6 test is the sum. p(95) was 480 milliseconds. Was it 480 the whole time? Or was it 90 for nine minutes and then 3,000 for one minute, because at 14:07 somebody started a backup? In both cases the same number may be at the end. The first is a slow system. The second is a healthy one with a badly timed backup. You need two entirely different repairs, and the report does not tell you which.</p>
<h3>Every single receipt</h3>
<p>k6 can keep the receipts. For each request it writes down not only one number but about ten: how long it took altogether, how long the waiting was, whether it was an error, and so on. Each of these is called a sample. A sample consists of four things: a name, a value, a time, and a few labels, the tags.</p>
<p>What happens to it then is your decision. It can be written into a file. It can be sent to a database while the test is still running. Or it can be drawn directly on the screen as a curve. For all of this there is one flag, --out, and you may use it more than once.</p>
{viz('k6pipe')}
<h3>Following one receipt</h3>
<p>The animation shows the way of a single sample. First it is created: &ldquo;http_req_duration, 9 milliseconds, GET, status 200, address so and so.&rdquo; Then it goes to the counting office inside k6. There the sums for the report at the end are kept, and there it is checked whether a rule has been broken. This always happens, whichever output you choose. And then it goes outside.</p>
<p>At the top choose json. The sample is written down exactly as it is, with every label. Now choose prometheus. There something different happens. It is not sent individually. k6 collects for a few seconds and then only sends a summary.</p>
<p>This is an important difference, and it is worth thinking about. With json you have every receipt, and after an hour you have a file with ten million lines. With prometheus you have a neat curve, and you can no longer find the individual request that took nine seconds. Neither of the two is better. A shop keeps both, the receipts in a box in the cellar and the daily totals on the desk.</p>
''', kw=['real time outputs', '--out', 'time series', 'every sample'])

K.lesson('files', 'JSON and CSV files', f'''
<h3>The box with the receipts</h3>
<p>The simplest output is a file. You do not need a server, an account or a program. After the test there is a file, and you can look at it today, or send it to somebody who understands more about statistics than you do.</p>
<p>There are two formats, and they differ in the way in which two people keep their receipts. The first sticks each one onto a page of its own and writes next to it what it is: &ldquo;date: 3rd, shop: bakery, amount: 12&rdquo;. This is JSON. The second makes a table: at the top are the headings, below are only the values. This is CSV.</p>
{k6('out-json', 'One iteration, every sample as a JSON line', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  http.get('http://localhost:3333/api/menu');   ## one request makes about a dozen samples
}
""", args='--summary-mode disabled --out json=-', lab=False, expect='"type":"Point"')}
<h3>One request, a dozen lines</h3>
<p>In the script there is one user who does one round with one single request. And yet the output is full. Let us sort it.</p>
<p>The lines with &ldquo;type&rdquo;:&ldquo;Metric&rdquo; are announcements. They say, &ldquo;From now on there will be something with the name http_reqs, and it is a counter.&rdquo; Each metric is announced once.</p>
<p>The lines with &ldquo;type&rdquo;:&ldquo;Point&rdquo; are the receipts. Each has a time that is precise to the billionth of a second, a value, and the tags. Take the last one: iterations, value 1, scenario default. So one round was completed.</p>
<p>In the start command there is --out json=-. The dash means &ldquo;do not write it into a file but onto the screen&rdquo;. This is only good for looking. Normally you write a file name there. And --summary-mode disabled is there so that the report does not get in between.</p>
{k6('out-csv', 'The same run as CSV rows', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  http.get('http://localhost:3333/api/menu');   ## each row: metric, time, value, then the tags
}
""", args='--summary-mode disabled --out csv=-', lab=False, expect='metric_name,timestamp')}
<h3>The same thing as a table</h3>
<p>The second program does the same and writes CSV. Each line begins with the name, then the time as a number, then the value, and then come the labels, separated by commas. Many are empty, so there are commas in a row.</p>
<p>Let us read the lines as if we were checking a bill. blocked 0.39 milliseconds: opening the line. sending 0.045. waiting 8.426. receiving 0.091. If you add up the last three, you get 8.562, and this is precisely what it says at http_req_duration. So the total amount is right. Whoever has done this once by hand never again forgets what http_req_duration consists of, and that opening the line is not included in it.</p>
<p>Two lines from the bottom it says http_req_failed, 0. So no error.</p>
{ostabs([
    ('Save to files', term('Terminal: two outputs at once, gzip for a big JSON file', """k6 run --out json=results.json.gz --out csv=results.csv script.js""")),
    ('Read with jq', term('Terminal: average http_req_duration from the JSON file', """jq -s 'map(select(.type=="Point" and .metric=="http_req_duration") | .data.value) | add/length' results.json""")),
    ('Read with Python', term('Terminal: p(95) from the CSV file with pandas', """python -c "import pandas as p; d=p.read_csv('results.csv'); print(d[d.metric_name=='http_req_duration'].metric_value.quantile(0.95))\"""")),
])}
<h3>What to do with the file</h3>
<p>The first tab saves both formats at once. Notice the ending .gz for the JSON file. k6 then compresses it while writing. This is worth it, since the same words are repeated a million times, and the file becomes about twenty times smaller.</p>
<p>The second tab uses jq, a small tool for JSON. It says, &ldquo;Take all the points that are called http_req_duration, and calculate the average.&rdquo; The third does the same thing with Python and a table, and calculates p(95).</p>
<p>Why should one calculate this again, if k6 has already done so? Because now you can ask questions that k6 does not know. &ldquo;What was p(95) in the first minute, and what was it in the last?&rdquo; &ldquo;What was it for the customers with more than ten things in their basket?&rdquo; &ldquo;Show me the twenty slowest requests with the time and the address.&rdquo; With the last one in particular you often find the cause within five minutes. All twenty slowest are to the same address. Or all twenty were in the same second.</p>
<h3>How large does it become</h3>
<p>Calculate it before you start a long test. One request makes about ten lines with 300 characters each, so 3 kilobytes. With 500 requests per second that is 1.5 megabytes per second, 90 per minute, 5.4 gigabytes per hour. The hard disk of many a build machine is full after two hours, and then the test does not fail because of your server.</p>
<p>And writing takes strength. The computer that is supposed to make the load is also busy with writing receipts. So use the file for short tests and for looking for causes. For the long ones there are databases, in the next chapter.</p>
{note('A long test makes very large files, because every request writes many samples. Give the JSON file a .gz ending and k6 compresses it. For long tests a time series database is usually the better place.', 'warn')}
''', kw=['--out json', '--out csv', 'results.json', 'jq', 'pandas', 'gzip output'])

K.lesson('dash', 'The built in web dashboard', f'''
<h3>The monitor beside the bed</h3>
<p>In a hospital there is a monitor next to the bed. A green line runs across it, the pulse, and next to it is a number. The nurse does not have to do anything. She walks past, looks at it for a second and knows that everything is as it should be. If the line does something strange, she sees it immediately, and not only when the report is printed out in the evening.</p>
<p>During a k6 test you have been looking at a bar up to now that fills up. This says how much time has passed. It does not say how the patient is.</p>
<p>The dashboard is the monitor, and it is already built in. You set a variable, start your test, and open an address in the browser. There the curves run: requests per second, response time, number of users.</p>
{table(['Variable', 'Default', 'Meaning'], [
    ['<code>K6_WEB_DASHBOARD</code>', 'false', 'turn the dashboard on'],
    ['<code>K6_WEB_DASHBOARD_HOST</code>', 'localhost', 'address to listen on'],
    ['<code>K6_WEB_DASHBOARD_PORT</code>', '5665', 'port, or -1 for no web server, as in CI'],
    ['<code>K6_WEB_DASHBOARD_PERIOD</code>', '10s', 'how often charts update'],
    ['<code>K6_WEB_DASHBOARD_OPEN</code>', 'false', 'open the browser on start'],
    ['<code>K6_WEB_DASHBOARD_EXPORT</code>', 'empty', 'file name for the HTML report at the end']])}
<h3>The small numbers in the table</h3>
<p>Two of them deserve a remark. The period says how often a new point is drawn. By default it is ten seconds. For a test of an hour this is fine. For one of 30 seconds you would get three points, and this is not a curve. Then set it to 1s.</p>
<p>And the port. 5665 is the door through which your browser looks in. If you set it to -1, there is no door. The dashboard still counts along in the background and at the end writes the page, but nobody can watch. This is what you want on a build machine, on which nobody is sitting.</p>
{ostabs([
    ('Windows', term('PowerShell: live dashboard plus an HTML report', """$env:K6_WEB_DASHBOARD="true"; $env:K6_WEB_DASHBOARD_EXPORT="report.html"; k6 run script.js""")),
    ('macOS and Linux', term('Terminal: live dashboard plus an HTML report', """K6_WEB_DASHBOARD=true K6_WEB_DASHBOARD_EXPORT=report.html k6 run script.js""")),
    ('CI', term('Terminal: no web server, just the report file', """K6_WEB_DASHBOARD=true K6_WEB_DASHBOARD_PORT=-1 K6_WEB_DASHBOARD_EXPORT=report.html k6 run script.js""")),
])}
<h3>The page that remains</h3>
<p>With the variable K6_WEB_DASHBOARD_EXPORT a single HTML file is written at the end. In it is everything, the curves and the numbers. You can send it by e-mail, and the recipient needs nothing except a browser. This is probably the best relation between effort and benefit in the whole of k6: one word more in the command, and you have a report with pictures.</p>
<p>But do not close the browser window with the live view too quickly. As long as it is open, k6 waits at the end so that you can go on looking. On your own computer this is pleasant. If you wonder why the command does not come to an end, look for the open tab.</p>
{'<div class="ml-link ga-see"><div><b>Open a real report made for this chapter</b><span>A 25 second ramp to 20 VUs against the Bytes Cafe kitchen, with the /api/flaky endpoint failing about 1 in 10 calls. The error threshold fails, and you can see it in the charts.</span></div><a class="ck-nb-a" href="./files/k6-dashboard-report.html" target="_blank" rel="noopener">Open the HTML report</a></div>'}
<h3>How to read the real report</h3>
<p>Open the report above. It is from a real test against the cafe: within 25 seconds the number of users rises to 20, and one of the addresses goes wrong about once in ten times.</p>
<p>Look at it in this order. First the curve of the users. It rises evenly, so the plan was carried out. Then the requests per second. Do they rise along with it? For as long as they do, the kitchen has reserves. Then the response time. At which number of users does it begin to rise? And finally the errors. Do they come evenly from the beginning, or only from a certain point on?</p>
<p>Here they come evenly. This is a clue. Errors that are there from the first second have nothing to do with the load. They would be there with a single guest as well. Errors that begin with 15 users come from the load. In the summary there is the same percentage in both cases. Only the curve tells the two apart.</p>
{note('k6 skips the report when a run is too short to have data. A run of a few seconds with K6_WEB_DASHBOARD_PERIOD=1s is enough for a demo.', 'tip')}
''', kw=['web dashboard', 'K6_WEB_DASHBOARD', 'HTML report', 'K6_WEB_DASHBOARD_EXPORT', 'port 5665'])

K.lesson('tags', 'Tag every run so you can find it later', f'''
<h3>The label on the jam jar</h3>
<p>You have made jam. Five jars are standing on the shelf, all of them red. In winter you open one, and it is excellent. Which one was it? With how much sugar? From which year? You do not know, since you did not write anything on it. Next year you begin again from the beginning.</p>
<p>With load tests it is exactly like this. You carry out a test today and one tomorrow, and in between somebody has changed something about the database. Everything ends up in the same place. If you do not stick a label on it, then after two weeks you have a mountain of numbers and cannot say what belongs to what.</p>
{k6('out-tag', 'Every sample carries testid and env', """
import http from 'k6/http';

export const options = {
  vus: 1,
  iterations: 1,
  tags: { env: 'staging' },                     ## a test wide tag in the script
};

export default function () {
  http.get('http://localhost:3333/api/health');
}
""", args='--summary-mode disabled --tag testid=build-812 --out json=-', lab=False, expect='build-812')}
<h3>Two ways of sticking it on</h3>
<p>In the script it says tags: {{ env: &rsquo;staging&rsquo; }}. This is the label that is always true for this test, whoever starts it. In the start command it says --tag testid=build-812. This is the label for precisely this one run.</p>
<p>Look at the output. In the last line are both: &ldquo;env&rdquo; and &ldquo;testid&rdquo;:&ldquo;build-812&rdquo;. From now on they are stuck on every single sample, on each of the ten lines per request. In a database you can then say, &ldquo;Show me p(95) for build-812,&rdquo; and next to it, &ldquo;and for build-813.&rdquo; Two curves on top of each other. If the second is higher, you know which change it was.</p>
<h3>What belongs on a good label</h3>
<p>Three things are enough in most cases. What was tested: the version or the number of the build. Where: staging or a computer of your own. And why: &ldquo;before the festival&rdquo;, &ldquo;after the index&rdquo;. The date is there anyway.</p>
<p>And there are things that do not belong on it. Do not take anything that is different for each request, such as the number of an order or a random number. You remember the warehouse with a shelf for each individual screw. Each new value of a label opens a new curve in the database. With 100,000 orders you have 100,000 curves with one point each. The database becomes slow, and nobody can read anything any more.</p>
<p>A good test for a label: could you list all of its possible values on a small slip of paper? staging, test, production: yes. build-812, build-813: one per run, yes. Order numbers: no.</p>
''', kw=['--tag', 'test wide tags', 'testid', 'compare runs'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>Three questions to the receipts</h3>
<p>To finish, let us work with the receipts properly once. Somebody carried out a test of ten minutes with a shop. At the end p(95) was 740 milliseconds, and 400 were allowed. The report says no more than this. But there is a CSV file with 2 million lines. What do you ask it?</p>
<p>First question: was it slow the whole time? You group the lines by minute and calculate p(95) for each. The result: 210, 215, 220, 212, 1,900, 2,100, 230, 218, 214, 221. So it was not a slow system. For eight minutes it was twice as quick as it had to be. In minutes five and six something happened. With this the question has changed completely. You no longer ask, &ldquo;How do we make it faster?&rdquo; You ask, &ldquo;What was going on at 14:05?&rdquo;</p>
<p>Second question: was everybody affected? You only take these two minutes and group by address. Start page: 90 milliseconds. Search: 180. Product page: 2,900. Basket: 110. So it was only the product page. All the others did not notice anything.</p>
<p>Third question: was every product affected? You take the product pages from these two minutes and look at the addresses. Of 40 products 39 are normal. One has 14,000 calls, all of them slow.</p>
<p>Now you go to the developers, and you do not say, &ldquo;The system is slow.&rdquo; You say, &ldquo;Between 14:05 and 14:07 the page of product 8812 took three seconds, all others were fine.&rdquo; Somebody looks it up and says after a minute, &ldquo;At 14:05 we changed the picture of this product, and until it had been calculated anew in all sizes, everybody waited.&rdquo;</p>
<p>Three questions, each of them a grouping: by time, by address, by content. In each step the pile became smaller. You did not need any special tool, only the receipts and the right order. If you carry out the same three groupings with every test that is red, you will find the cause more often than somebody who knows ten tools and does not ask any questions.</p>
{ladder(
    '<p>Write a JSON or CSV file with --out and open it.</p>',
    '<p>Use the web dashboard and save an HTML report for every CI run.</p>',
    '<p>Tag runs with a test id and stream to a time series database.</p>',
    '<p>Correlate k6 samples with server metrics and traces in one Grafana dashboard.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We collect everything, then we can look at it later.&rdquo; Later never comes. In many companies there are terabytes of load test data that nobody has ever opened. Collecting is easy, and it feels like work. Looking is the work.</p>
<p>So go about it the other way round. First write down the question: &ldquo;From how many users on does paying take longer than a second?&rdquo; Then think about which curve would answer it. Then collect precisely this one. If you notice that you need something else, repeat the test. A load test is not a wedding that takes place only once. You may do it again on Thursday.</p>
<h3>A second example: the night shift in the bakery</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A baker notices that on some days the rolls are too dark. In the evening he writes down: &ldquo;Average oven temperature 218 degrees.&rdquo; That is as it should be. On the next day the rolls are dark again. Average: 218. He does not understand it.</p>
<p>His daughter puts a small device into the oven that writes down the temperature every ten seconds. In the evening they look at the curve. It lies at 215, very quietly, for hours. And then, at 4:10, it jumps to 260 for six minutes. At 5:40 the same. At 7:10 again. Every 90 minutes.</p>
<p>The average was right. (215 for 84 minutes and 260 for 6 give 218.) But no roll is baked at the average. The ones that were in the oven at 4:12 are black.</p>
<p>And now the time helps. What happens every 90 minutes? They look at the clock and into the bakery. At 4:10 the big dough machine next door switches off, and then the oven gets more current. Nobody would have found this in the oven. They found it because they had the time next to the temperature.</p>
<p>This is the whole reason for this chapter. The report at the end says 218 degrees. The curve says 4:10. And with 4:10 you can go and look what else happened at 4:10.</p>
''', kw=['beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>For one day keep a small curve by hand. Take something that fluctuates: how full the lift is, how long the queue in the canteen is, how loud it is in the office. Write down one number every half hour, with the time. In the evening calculate the average. Then draw the points on a sheet of paper and connect them. Look at the two next to each other, the one number and the curve. Which of them would you show to somebody who wants to improve something?</p>
<p>Then run any of your scripts with --out csv=- and add up sending, waiting and receiving of one request by hand. If the sum is the same as http_req_duration, you have understood what this number consists of, and you will never confuse it with the time that your user waits.</p>
{recap([
    '<b>--out</b> sends every sample somewhere. Repeat it for several outputs.',
    '<b>json=file</b> one line per sample (.gz to compress). <b>csv=file</b> one row per sample.',
    '<b>Web dashboard</b>: K6_WEB_DASHBOARD=true, port 5665, K6_WEB_DASHBOARD_EXPORT=report.html, port -1 in CI.',
    '<b>--tag testid=...</b> marks every sample, so runs can be compared later.',
    '<b>Services</b>: Prometheus, InfluxDB, OpenTelemetry, Grafana Cloud k6 and more, next chapter.'],
    'Observability 12.1: Grafana with InfluxDB, Prometheus and OpenTelemetry.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which flag sends results to an output?', ['--report', '--out or -o', '--save', '--export'], 1, 'Out.', 'Repeat it for several outputs.')
K.quiz('e', 'Which variable turns on the web dashboard?', ['K6_DASHBOARD', 'K6_WEB_DASHBOARD=true', 'K6_UI', '--dashboard'], 1, 'Web dashboard.', 'It listens on port 5665.')
K.quiz('e', 'How does the JSON output store results?', ['One file per metric', 'One JSON line per sample', 'Only totals', 'As HTML'], 1, 'Lines.', 'Plus metric description lines.')
K.quiz('m', 'How do you save an HTML report from the dashboard in CI?', ['Click Report', 'K6_WEB_DASHBOARD_EXPORT=report.html, with port -1', '--html', 'It is not possible'], 1, 'Export.', 'Port -1 means no web server.')
K.quiz('m', 'Why gzip a JSON output?', ['It is required', 'Long tests make very big files', 'For security', 'Grafana needs it'], 1, 'Size.', 'Name the file with .gz.')
K.quiz('m', 'What does --tag testid=build-812 do?', ['Renames the script', 'Adds the tag to every sample of the run', 'Sets a threshold', 'Runs build 812'], 1, 'Every sample.', 'Use it to compare runs.')
K.quiz('m', 'What does the summary not tell you that a time series does?', ['The average', 'When during the test things changed', 'The error rate', 'The p(95)'], 1, 'Time.', 'A slowdown at minute 7 is visible only over time.')
K.quiz('h', 'A run of 3 seconds with the dashboard export makes no report. Why?', ['A bug', 'k6 skips the report when the run is too short to have enough data', 'Wrong port', 'It needs internet'], 1, 'Too short.', 'Shorten the period or run longer.')
K.quiz('h', 'You use --out json and --out csv together. What happens?', ['Error', 'Both files are written in the same run', 'Only the last one', 'Only JSON'], 1, 'Several outputs.', 'Repeat --out as needed.')
K.quiz('x', 'Interview: how do you investigate a latency spike in the middle of a test?', ['Rerun with more VUs', 'Use time series output, find when the spike started, filter by tags such as url and scenario, then line it up with server CPU, GC, database and deploy events in Grafana', 'Read the summary again', 'Ignore it'], 1, 'Time plus tags.', 'Correlate with the system under test.')

K.calc('e', 'Each request makes 12 samples. A test makes 50,000 requests. How many samples?', '600000', 'Multiply.', ['12 per request.', '× 50,000.', eq('600,000')], check=600000)
K.calc('e', 'Each JSON sample line is about 400 bytes. Size for 600,000 lines in MB? Use 1 MB = 1,000,000 bytes.', '240', 'Multiply then divide.', ['600,000 × 400 = 240,000,000 bytes.', '÷ 1,000,000.', eq('240 MB')], check=240)
K.calc('m', 'gzip shrinks that file to 8 percent. New size in MB?', '19.2', '× 0.08.', ['240 MB.', '× 0.08.', eq('19.2 MB')], check=19.2)
K.calc('m', 'The dashboard updates every 10 s. How many updates in a 30 minute test?', '180', 'Divide.', ['30 min = 1800 s.', '÷ 10.', eq('180')], check=180)
K.calc('h', 'A latency spike starts at sample time 1796329700 and the test started at 1796329280. How many minutes in?', '7', 'Seconds ÷ 60.', ['1796329700 − 1796329280 = 420 s.', '÷ 60.', eq('7 minutes')], check=7)
K.calc('h', 'CSV has 19 columns. With 600,000 rows, how many cells?', '11400000', 'Multiply.', ['19 per row.', '× 600,000.', eq('11,400,000')], check=11400000)

K.must('Outputs', 'k6 run --out json=results.json.gz --out csv=results.csv script.js. Repeat --out for more.')
K.must('JSON and CSV', 'JSON: one line per sample plus metric lines. CSV: one row per sample, tags as columns.')
K.must('Web dashboard', 'K6_WEB_DASHBOARD=true, http://127.0.0.1:5665, K6_WEB_DASHBOARD_EXPORT=report.html, PORT=-1 in CI.')
K.must('Tag runs', '--tag testid=build-812 or options.tags to tell runs apart in a shared database.')
K.must('When to use what', 'Files for small or one off runs, a time series database for long and repeated tests.')

T = K.topic(
    slug='k6-outputs', topic='k6-outputs', step=(11, 'Reading results', 'k6-r11', 'Read and shape the summary, write reports, and stream every sample to files and dashboards.', 'Advanced'),
    title='Outputs: JSON, CSV and the web dashboard', short='Outputs and dashboard', badge='11.2', minutes=35,
    lead='Keep every sample, not just totals: write JSON and CSV files, watch the built in web dashboard live, save an HTML report in CI, and tag every run so results can be compared later.',
    desc='k6 --out json, --out csv, web dashboard, K6_WEB_DASHBOARD, HTML report, K6_WEB_DASHBOARD_EXPORT, --tag testid, real time results',
    summary='JSON and CSV outputs, the web dashboard and tagging runs.',
    keywords=['--out', 'JSON output', 'CSV output', 'web dashboard', 'HTML report'],
    recap='<p>Outputs keep every sample with its time and tags. Files suit short runs, the web dashboard shows a run live and saves an HTML report, and tags let you compare runs.</p>',
    added='2026-12-03')
