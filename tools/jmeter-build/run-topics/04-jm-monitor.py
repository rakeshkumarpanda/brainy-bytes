# Run 2.2: live monitoring. Facts from the JMeter 5.6.3 Live Statistics page (Backend Listener since 2.13, Graphite
# client, InfluxdbBackendListenerClient since 3.2, metric names, default percentiles 90;95;99, InfluxDB 1.x CREATE DATABASE
# jmeter, InfluxDB 2 bucket, org and influxdbToken), the Backend Listener component reference (parameters, TAG_ custom
# tags, InfluxDBRawBackendListenerClient since 5.4), jmeter.properties (backend_influxdb.send_interval=5) and grafana.com
# dashboard 5496. The line protocol below was captured from a real run into tools/jmeter-build/app/influx_catch.py.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-monitor')
K = Kit()

LINES = ['#POST /write?db=jmeter', 'events,application=brainyshop,title=ApacheJMeter text="brainyshop started" <time>', 'jmeter,application=brainyshop,transaction=internal minAT=0,maxAT=0,meanAT=0,startedT=0,endedT=0 <time>', '#POST /write?db=jmeter', 'jmeter,application=brainyshop,transaction=all,statut=all count=50,countError=3,avg=22.340425531914892,min=21.0,max=37.0,hit=50,sb=6300,rb=20776,pct95.0=23.449999999999996,pct99.0=37.0,pct90.0=22.0 <time>', 'jmeter,application=brainyshop,transaction=Product,statut=all count=25,avg=22.12,min=21.0,max=24.0,hit=25,sb=3325,rb=5426,pct95.0=23.7,pct99.0=24.0,pct90.0=23.0 <time>', 'jmeter,application=brainyshop,transaction=Product,statut=ok count=22,avg=22.136363636363637,min=21.0,max=24.0,hit=25,sb=3325,rb=5426,pct95.0=23.849999999999998,pct99.0=24.0,pct90.0=23.0 <time>', 'jmeter,application=brainyshop,transaction=Product,statut=ko count=3,avg=22.0,min=22.0,max=22.0,hit=25,sb=3325,rb=5426,pct95.0=22.0,pct99.0=22.0,pct90.0=22.0 <time>', 'jmeter,application=brainyshop,transaction=Product,responseCode=Assertion\\ failed,responseMessage=Test\\ failed:\\ code\\ expected...  count=3 <time>', 'jmeter,application=brainyshop,transaction=Home,statut=all count=25,avg=22.52,min=21.0,max=37.0,hit=25,sb=2975,rb=15350,pct95.0=32.499999999999986,pct99.0=37.0,pct90.0=22.0 <time>', 'jmeter,application=brainyshop,transaction=Home,statut=ok count=25,avg=22.52,min=21.0,max=37.0,hit=25,sb=2975,rb=15350,pct95.0=32.499999999999986,pct99.0=37.0,pct90.0=22.0 <time>', 'jmeter,application=brainyshop,transaction=internal minAT=1,maxAT=4,meanAT=3,startedT=4,endedT=0 <time>', '#POST /write?db=jmeter', 'jmeter,application=brainyshop,transaction=all,statut=all count=64,countError=4,avg=21.9,min=21.0,max=25.0,hit=64,sb=8064,rb=26571,pct95.0=22.94999999999999,pct99.0=24.989999999999995,pct90.0=22.0 <time>']

K.code('line', r'''
# Read one InfluxDB line the way the database does: measurement, tags, fields, time
line = "jmeter,application=brainyshop,transaction=Product,statut=ko count=3,avg=22.0,min=22.0,max=22.0 1796347407612000000"
head, fields, stamp = line.split(" ")
measurement, *tags = head.split(",")
print("measurement:", measurement)
print("tags       :", dict(t.split("=") for t in tags))
print("fields     :", {k: float(v) for k, v in (f.split("=") for f in fields.split(","))})
print("time (s)   :", int(stamp) // 10**9)
''')

K.code('window', r'''
# One line per label per interval: how many writes a test makes
labels, statuses, interval, minutes = 12, 3, 5, 60      # all, ok, ko per label
writes = minutes * 60 // interval
lines_per_write = labels * statuses + 3 + 1             # plus all/all, errors and the thread line, roughly
print("writes:", writes, " lines per write about", lines_per_write, " lines in total about", writes * lines_per_write)
''')

LIVE = J.plan('Live shop', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', 4, ramp=2, loops=-1, duration=12, kids=[
        J.http('Home', '/'), J.http('Product', '/api/products/${__Random(1,7)}', kids=[J.assert_code(200)]), J.uniform_timer(200, 200)]),
    J.backend_influx('http://localhost:8086/write?db=jmeter', 'brainyshop')])

K.lesson('why', 'Why watch a test while it runs', f'''
<h3>The baby monitor</h3>
<p>Parents of a small child could go and look every morning whether everything was all right during the night. Nobody does this. There is a small device on the bedside table. It is quiet as long as everything is quiet, and it makes itself heard when something is wrong, at three in the morning, when one can still do something.</p>
<p>The HTML report is the look in the morning. After a test of eight hours you open it and find out that everything had been broken since the first half hour. Seven and a half hours for nothing, and the room was booked for the night, and three colleagues were on call.</p>
<p>Live monitoring is the device on the bedside table. While the test is running, a curve grows on a screen, one point every five seconds. If it climbs, you can stop, look, ask. And, just as important, you can look at the server at that very moment, while the trouble is there. The next morning all the traces have gone cold.</p>
{viz('jmlive')}
<h3>Watching the curve grow</h3>
<p>In the animation the test runs for a minute, and every five seconds a point comes. The first six are at 22 ms. Calm. In the seventh it is 82, then 142, 202, 262. At second 40 you already see it: something is climbing and will not come back by itself.</p>
<p>Now change the controls. &ldquo;Server gets slow after second&rdquo; to 60: a quiet test. &ldquo;Error percent&rdquo; to 30: the time stays good, and yet something is very wrong. So always have two curves on the screen, one for the time and one for the errors. The interval to 1 second: more points, a finer line, but five times as much work for JMeter and for the database behind it. For a test of eight hours five seconds are quite enough. Nobody looks at 28,800 points.</p>
{table(['Piece', 'Job', 'Default port'], [
    ['JMeter Backend Listener', 'Sums samples and sends lines every 5 seconds', '-'],
    ['InfluxDB', 'Stores the lines as time series', '8086'],
    ['Grafana', 'Draws live dashboards from InfluxDB', '3000'],
    ['Server monitoring (Prometheus, node exporter, cloud tools)', 'CPU, memory, disk and database of the system under test', 'varies']])}
<h3>Four pieces and what each of them does</h3>
<p>The Backend Listener stands in JMeter. It adds up for five seconds and then sends a few lines. It does not send each request singly, since this would be far too much.</p>
<p>InfluxDB stores the lines. It is a database which is good at only one thing: numbers with a time.</p>
<p>Grafana draws. It asks the database every few seconds for something new and makes curves out of it.</p>
<p>And the fourth is for the other side, the server that is being tested. JMeter does not know anything about its processor. This is covered in the last lesson.</p>
<p>You could also imagine it like this: a nurse who takes the temperature every hour, the chart at the foot of the bed into which she enters it, and the doctor who glances at the chart. Each of the three can be replaced without the others noticing.</p>
<h3>What one does when the curve climbs</h3>
<p>A device that beeps is only useful if somebody knows what they will do then. So agree on it before the test, in three sentences.</p>
<p>First: from when on do we stop? For example, &ldquo;If more than 5% are errors for two minutes, or if an answer takes longer than ten seconds.&rdquo; If this has been settled, then nobody has to discuss at eleven at night whether to go on.</p>
<p>Second: who presses the button? One person, with a name. If all six are allowed to, none of them does it.</p>
<p>Third: what do we look at before we stop? This is what most people forget. The moment at which it goes wrong is the most precious one in the whole test. Take two minutes, save a picture of the page with the curves, write down the time, look at the processor, the memory and the database. Only then press the button. If you stop at once, you know that it went wrong, but the reason disappears with the last user.</p>
''', kw=['live monitoring', 'Backend Listener', 'InfluxDB', 'Grafana', 'time series'])

K.lesson('setup', 'Set up InfluxDB and Grafana, step by step', f'''
<h3>Building it once, using it for years</h3>
<p>If you want an aquarium, you have to set up a lot in the first week: basin, pump, heating, light. After that you only look at fish. It is the same here. The setting up takes an hour. Do it on a quiet day and not on the day of the test.</p>
{steps('InfluxDB 1.8 and Grafana with Docker', [
    'Install Docker Desktop (Windows, macOS) or Docker Engine (Linux) and start it.',
    'Create a network: <code>docker network create perf</code>.',
    'Start InfluxDB: <code>docker run -d --name influxdb --network perf -p 8086:8086 influxdb:1.8</code>.',
    'Create the database: <code>docker exec influxdb influx -execute "CREATE DATABASE jmeter"</code>.',
    'Start Grafana: <code>docker run -d --name grafana --network perf -p 3000:3000 grafana/grafana</code>.',
    'Open <b>http://localhost:3000</b>, log in with admin and admin, and set a new password.',
    'Add a data source: <b>Connections, Data sources, Add, InfluxDB</b>. URL <code>http://influxdb:8086</code>, Database <b>jmeter</b>, query language InfluxQL. Save and test.',
    'Import the dashboard: <b>Dashboards, New, Import</b>, type <b>5496</b> (Apache JMeter Dashboard using Core InfluxdbBackendListenerClient), pick the data source, Import.'])}
{term(['docker network create perf', 'docker run -d --name influxdb --network perf -p 8086:8086 influxdb:1.8', 'docker exec influxdb influx -execute "CREATE DATABASE jmeter"', 'docker run -d --name grafana --network perf -p 3000:3000 grafana/grafana'], 'Any system with Docker')}
<h3>What the four commands do</h3>
<p>Docker is a program with which one can start finished programs in a box of their own, without installing them. If you do not have it, install Docker Desktop first.</p>
<p>The first command makes a small network called perf. The two boxes are supposed to be able to talk to each other.</p>
<p>The second starts the database. -p 8086:8086 means &ldquo;open door 8086 to the outside&rdquo;, so that JMeter can get in.</p>
<p>The third says to the database, &ldquo;Make a drawer called jmeter.&rdquo; If you forget this one, everything seems to work, and nothing ever appears. JMeter sends, the database says, &ldquo;I do not know that drawer,&rdquo; and in jmeter.log there is an error that nobody reads.</p>
<p>The fourth starts Grafana at door 3000.</p>
<h3>The stumbling block with the name</h3>
<p>In Grafana you enter http://influxdb:8086 as the address, and not localhost. This surprises everybody. For Grafana, localhost means &ldquo;this box here&rdquo;, and there is no database in its own box. The neighbour is called influxdb, since this is the name that we gave it. For JMeter, which runs outside the boxes, on the other hand, localhost is right.</p>
{steps('Add the Backend Listener in JMeter', [
    'Right click the Test Plan, <b>Add, Listener, Backend Listener</b>.',
    'Backend Listener implementation: <b>org.apache.jmeter.visualizers.backend.influxdb.InfluxdbBackendListenerClient</b>.',
    'Set influxdbUrl to <code>http://localhost:8086/write?db=jmeter</code>, application to <b>brainyshop</b>, summaryOnly to <b>false</b>.',
    'Run the test in CLI mode. Pick the application in the Grafana dashboard and watch the panels fill.'])}
<h3>The number 5496</h3>
<p>Nobody has to draw the curves themselves. Other people have already done it and published it, and each such page has a number. You enter 5496, and there is a complete page with users, times, errors and requests per second. Later you will change it. For the beginning it is good as it is.</p>
{cfg('Backend Listener parameters (InfluxdbBackendListenerClient)', [
    ('influxdbMetricsSender', 'org.apache.jmeter.visualizers.backend.influxdb.HttpMetricsSender', 'Sends over HTTP'),
    ('influxdbUrl', 'http://localhost:8086/write?db=jmeter', 'InfluxDB 1.x write address'),
    ('influxdbToken', 'empty', 'Only for InfluxDB 2, since JMeter 5.2'),
    ('application', 'brainyshop', 'Tag to tell tests apart'),
    ('measurement', 'jmeter', 'Name of the measurement'),
    ('summaryOnly', 'false', 'false sends one set of lines per label, true only totals'),
    ('samplersRegex', '.*', 'Which labels to send'),
    ('percentiles', '<code>90;95;99</code>', 'Semicolon separated'),
    ('testTitle', 'Sale test 4 Dec', 'Text of the start and end annotations'),
    ('TAG_env', 'staging', 'Any extra tag, name starts with TAG_')])}
<h3>The few settings that you have to look at</h3>
<p>influxdbUrl: the address with the drawer at the end.</p>
<p>application: a name for your test. Take one that you can recognise, &ldquo;shop-search&rdquo;. In Grafana you choose by it. If all of your tests are called &ldquo;test&rdquo;, then all the curves are on top of one another.</p>
<p>summaryOnly: false. With true, only the totals are sent. You see that something is slow but not what.</p>
<p>percentiles: which ones you want.</p>
<p>And TAG_ for things of your own: TAG_build=4711. With it you can later compare the versions.</p>
{note('For InfluxDB 2 create a bucket named jmeter, then set influxdbUrl to the v2 write address with the org and bucket, like http://localhost:8086/api/v2/write?org=myorg&amp;bucket=jmeter, and paste an API token into influxdbToken. Keep the token out of the plan: use ${__P(influxtoken)}.', 'tip')}
<h3>Four checks if nothing appears</h3>
<p>Nearly everybody sees an empty page in Grafana the first time. Go along the path from the front to the back.</p>
<p>Does JMeter send anything? Look in jmeter.log for &ldquo;influx&rdquo;. If there is an error with &ldquo;Connection refused&rdquo; there, the address or the door is wrong.</p>
<p>Does the database accept it? A 404 in the log with the words &ldquo;database not found&rdquo; means that the drawer is missing, so the third command.</p>
<p>Does Grafana reach the database? In the settings of the data source there is a button, &ldquo;Save and test&rdquo;. If it is red, it is nearly always localhost in place of influxdb.</p>
<p>Does Grafana ask for the right thing? At the top of the page there is a field for the application and one for the period. If it says &ldquo;last 6 hours&rdquo; there and your test ran for one minute, then your curve is a dot at the right-hand edge. Set it to &ldquo;last 5 minutes&rdquo;.</p>
<p>These are four checks, and with each one you rule out one of the pieces. It is the same order as with a lamp: plug, fuse, switch, bulb.</p>
''', kw=['Docker', 'InfluxDB 1.8', 'CREATE DATABASE jmeter', 'Grafana', 'dashboard 5496', 'data source', 'InfluxDB 2 token', 'Backend Listener parameters'])

K.lesson('real', 'A real run: what JMeter sends', f'''
<h3>Listening in on the post</h3>
<p>It is easy to say, &ldquo;JMeter sends something.&rdquo; What does it send exactly? To find out, a small program was put in the place of the database. It takes every letter, writes it down, and says, &ldquo;Thank you.&rdquo; This is what a curious person would do with a new flatmate&rsquo;s radio messages.</p>
{jplan('live', 'Live shop with a Backend Listener', LIVE, notes=[
    ('Product', 'Ids 1 to 7, so about 1 in 7 fails with 404, which shows up as statut=ko lines.'),
    ('Backend Listener', 'InfluxdbBackendListenerClient to http://localhost:8086/write?db=jmeter, application brainyshop.')], show_log=False, expect_fail=True)}
<h3>The run itself</h3>
<p>Two kinds of requests, start page and products. The products 1 to 7, and number 7 does not exist. So a few of them fail, 9 out of 66. This is on purpose, so that something can be seen on the error lines.</p>
{term(['$ python3 tools/jmeter-build/app/influx_catch.py lines.txt', '$ cat lines.txt'] + LINES, 'The first two batches the catcher received (long numbers shortened to <time>)')}
<h3>Reading the lines</h3>
<p>The first has the word events. &ldquo;brainyshop started&rdquo;. In Grafana this becomes a thin vertical line with a label. After three tests in one afternoon you will be grateful for it, since otherwise you no longer know which hump belonged to which test.</p>
<p>Then it gets interesting. &ldquo;transaction=all, statut=all, count=50, countError=3, avg=22.34&rdquo;. In the last five seconds there were 50 requests, 3 of them wrong, on average 22 ms.</p>
<p>Below this the same for each kind. Products: 25 altogether, 22 good ones, 3 bad ones. Start page: 25, all good. 25 + 25 = 50. It fits.</p>
<p>The bad ones have a line of their own with the reason, &ldquo;Test failed: code expected...&rdquo;.</p>
<p>And at the end of the parcel &ldquo;internal&rdquo;: minAT=1, maxAT=4, meanAT=3. AT stands for &ldquo;active threads&rdquo;. In these five seconds there were at first one, at the end four, on average three. The users were just arriving.</p>
<p>You will have noticed the word &ldquo;statut&rdquo;. It is not a printing error here. It is French for &ldquo;status&rdquo;, and somebody once wrote it like this in the program. Since then it has had to stay, because thousands of finished Grafana pages rely on it. If you write a question of your own in Grafana and type &ldquo;status&rdquo;, nothing comes. Now you know why.</p>
{run('line')}
<h3>How such a line is built</h3>
<p>The program takes one apart. In front the name, jmeter. Then the tags, with commas between them: application, transaction, statut. These are the labels by which one can sort. Then a space, and then the fields: count, avg, min, max. These are the numbers. At the very end the time.</p>
<p>The difference between labels and numbers is important if you add something yourself. Labels should have few different values. &ldquo;env=staging&rdquo; is good. &ldquo;customer=83719&rdquo; is bad, since for each new customer the database creates a new drawer of its own, and after a day it has a million of them and gets slow.</p>
{table(['Line', 'Means'], [
    ['<code>events ... text="brainyshop started"</code>', 'Start annotation for Grafana'],
    ['<code>transaction=all,statut=all count=50,countError=3</code>', 'All samples of the last 5 seconds, 3 errors'],
    ['<code>transaction=Product,statut=ok</code> and <code>statut=ko</code>', 'The same label split into passed and failed'],
    ['<code>responseCode=Assertion\\ failed ... count=3</code>', 'How often each error message appeared'],
    ['<code>transaction=internal minAT=1,maxAT=4,meanAT=3</code>', 'Active threads: min, max and mean']])}
<h3>How a bad moment would look</h3>
<p>In this quiet run nothing much happens. Let us imagine what the same lines would look like if the shop got into trouble.</p>
<p>&ldquo;transaction=all, count=50, countError=3, avg=22&rdquo; is a normal parcel. Five seconds later: &ldquo;count=48, countError=3, avg=60&rdquo;. Slightly fewer, slightly slower. Then &ldquo;count=21, countError=2, avg=410&rdquo;. Now less than half as many came through in the same five seconds, although the number of users is the same. And then &ldquo;count=9, countError=9, avg=5003&rdquo;. Nine requests, all of them wrong, and each after precisely five seconds. This round number is no chance. It is the timeout that you set yourself.</p>
<p>You can learn from this to look at count as well. Many people only watch the time. But a count that is falling while the users remain the same is often the earliest sign that something is stuck.</p>
''', kw=['line protocol', 'statut', 'events annotation', 'influx_catch.py', 'send_interval'])

K.lesson('server', 'Watch the servers too', f'''
<h3>Two thermometers</h3>
<p>A child has a temperature. The thermometer says 39.5. This is important, but it does not say why. The doctor looks into the throat, listens to the lungs, feels the stomach.</p>
<p>JMeter is the thermometer. &ldquo;The payment takes four seconds.&rdquo; To find out why, you have to look into the server. And you have to do it while the temperature is high.</p>
{table(['Watch', 'On', 'Warning sign'], [
    ['CPU', 'App servers, database, JMeter machine', 'Above about 80 percent for long periods'],
    ['Memory and garbage collection', 'App servers', 'Memory that only grows, long GC pauses'],
    ['Database', 'Database server', 'Slow queries, locks, connection pool full'],
    ['Network', 'All machines', 'Bandwidth limit reached, many retransmits'],
    ['Errors and logs', 'App servers', '5xx errors, timeouts, exceptions'],
    ['JMeter machine', 'Load generator', 'CPU near 100 percent, heap full: then JMeter is the bottleneck']])}
<h3>Where one looks and what is alarming</h3>
<p>The processor. If it is above 80% for a long time, then it is close to the limit. If it is at 20% although everything is slow, this is even more interesting: the server is not working, it is waiting. For a database, a lock, a different service.</p>
<p>The memory. A saw tooth is normal, it fills up and is emptied. What is alarming is a saw tooth whose lowest points climb from hour to hour. Something is not being given back. This is a leak.</p>
<p>The database. How many questions at the same time, how long does the slowest take, how many are waiting for a lock.</p>
<p>The network. Is the line full?</p>
<p>And the last line in the table, which nearly everybody forgets: your own measuring computer. If JMeter is at 100%, then everything that it reports is wrong. Put its processor on the same screen as well. It has already happened that a team looked for a fault in the server for two days, and it was the laptop.</p>
{cfg('Useful jmeter.properties for live data', [
    ('backend_influxdb.send_interval', '5', 'Seconds between writes'),
    ('backend_metrics_window_mode', 'fixed', 'Or timed'),
    ('backend_metrics_window', '100', 'Samples kept for live percentiles in fixed mode')])}
{run('window')}
<h3>Does that become too much</h3>
<p>An hour of testing, every five seconds a parcel, that is 720. In each about 40 lines, so 28,800 altogether. For a database this is nothing. If each of your 360,000 requests were sent singly, it would be 12 times as much, and it would put a strain on JMeter as well. This is why one adds up first.</p>
<p>A detail for later: the percentiles in the live curve are calculated from the last 100 values or so and are only approximate. For watching this is fine. In your report, use those from the results file.</p>
{note('The InfluxDBRawBackendListenerClient, added in JMeter 5.4, writes every sample instead of summaries. The manual warns it costs more for both JMeter and InfluxDB. Use it only when you need each sample in the database.', 'warn')}
<h3>The screen for the evening of the test</h3>
<p>Put six pictures onto one page and leave everything else out. Top left: active users. Next to it: requests per second. Next to it: errors. Bottom left: response time, 95%. Next to it: processor of the server. Next to it: processor of the measuring computer.</p>
<p>All with the same time axis, one below another. Then you can draw a vertical line with your finger: &ldquo;Here, at 20:14, the users went above 300. In the same second the time climbed. And here, the processor of the database was at 100.&rdquo; Three pictures, one line, and the case is half solved.</p>
{see('jmeter', 'jm-analysis', 'Find the bottleneck', 'Pro 1: read JMeter and server numbers together.')}
<h3>Reading two curves together</h3>
<p>Here is a small exercise with made-up numbers. Minute by minute, users: 50, 100, 150, 200, 250. Response time: 40, 41, 44, 130, 400 ms. Processor of the shop: 18, 35, 52, 55, 55%. Connections to the database: 5, 10, 18, 20, 20.</p>
<p>Read it from the left to the right. Up to 150 users everything grows evenly, and the time hardly changes. At 200 the time jumps. What has reached its limit at this moment? Not the processor, it stays at 55. But the connections: 20, 20. They had grown with the users until then, and now they are stuck. Somewhere it is set that there may be at most 20.</p>
<p>The processor even stops growing, although more people come. This is a typical sign: it has nothing to do because the work does not get through to it. Whoever only looks at the processor says, &ldquo;It still has plenty of room,&rdquo; and buys nothing, or buys the wrong thing. Whoever looks at all four finds the one line in the settings within five minutes.</p>
''', kw=['server monitoring', 'CPU', 'garbage collection', 'Prometheus', 'node exporter', 'load generator health', 'InfluxDBRawBackendListenerClient'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Backend Listener and a ready dashboard.</p>',
    '<p>Docker setup, data source, dashboard 5496, application and test titles.</p>',
    '<p>TAG_ tags per environment, server and generator panels side by side, early stops.</p>',
    '<p>Run history, release comparisons, alerts, retention settings.</p>')}
{grow('See JMeter lines in a catcher.', 'Watch a live Grafana dashboard.', 'Put server CPU and JMeter numbers on one screen.')}
<h3>A second example: the greenhouse of the Lindgrens</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Lindgrens grow tomatoes in three greenhouses. For years Arne went through once in the morning and once in the evening and wrote down the temperature. One night in April the heating of house 2 failed at eleven. At six in the morning he opened the door. 4,000 plants. On his sheet everything was right: &ldquo;18:00, 21 degrees. 06:00, 3 degrees.&rdquo;</p>
<p>After that his daughter Signe builds something. In each house there is a small sensor which measures all the time and sends one line every five minutes: which house, average, lowest, highest. In the beginning she had wanted to have every single measurement sent, ten per second. The box in the kitchen, which stores everything, was full after two days, and nobody had ever looked at it.</p>
<p>On an old tablet next to the coffee machine there are three curves. Arne grumbles, &ldquo;I do not need that, I have a feel for it.&rdquo; After a week he looks at it before he pours the milk.</p>
<p>On each line there is a label: house 1, 2, 3. At first Signe had also wanted a label for each plant. That would have been 12,000. &ldquo;With this you would never have found anything again,&rdquo; she says today.</p>
<p>One evening in May the curve of house 3 rises. Not much, half a degree every ten minutes. In the past nobody would have noticed until noon the next day. Arne goes over at nine. The ventilation is running, the window is shut, everything looks normal. &ldquo;It is only a number,&rdquo; he says. Signe says, &ldquo;Yes. The number tells us that. Not why.&rdquo; So they look at the other things: electricity, water, the weather outside. The water consumption of house 3 has been at zero since four in the afternoon. A hose had slipped off. Without water no evaporation, without evaporation it gets warmer. They had looked at the thermometer, and it was the hose.</p>
<p>Since then the water is on the same page, right below the temperature.</p>
<p>And then there is the night on which all three curves jump up to 60 degrees at the same time. Arne runs out in his slippers. In the houses it is pleasantly cool. The tablet had been lying in the sun the whole afternoon, and the box beside it, which does the calculating, had become so hot that it was producing nonsense. If all three say the same impossible thing in the same second, says Signe, then it is probably not the tomatoes. She puts up a fourth curve: the temperature of the box itself.</p>
<p>In the autumn they write the dates below the curves with thin lines: &ldquo;New plants.&rdquo; &ldquo;Window repaired.&rdquo; &ldquo;Heat wave.&rdquo; In winter Arne sits in front of it with a cup of coffee and scrolls back. &ldquo;Look,&rdquo; he says, &ldquo;here one can see everything.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;If we have Grafana, we no longer need the report.&rdquo; The live curve is for deciding: go on or stop. It is rough, its percentiles are estimated, and after a few weeks the data are usually deleted. The results file is exact, and it is what you will compare with in a year. The one is the glance at the road while you are driving, the other the logbook. You need both. If you can only have one, take the file.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Set up the small database and Grafana according to the steps, on a calm afternoon. Then run the plan of this chapter for two minutes and watch the curve. In the middle of the run, stop the shop for ten seconds and start it again. How long does it take until you see it on the screen? What does the curve for the time do and what does the one for the errors?</p>
<p>If you have no Docker: use the small catcher from this chapter, and read the lines. Find the one with the most errors, and tell somebody what it says as a sentence.</p>
{recap([
    '<b>Backend Listener</b> with InfluxdbBackendListenerClient sends summaries every 5 seconds.',
    '<b>InfluxDB</b> 1.8: CREATE DATABASE jmeter. InfluxDB 2: bucket, org and token.',
    '<b>Grafana</b> on port 3000, InfluxDB data source, import dashboard 5496.',
    '<b>Lines</b>: transaction, statut all, ok, ko, counts, averages, percentiles, active threads, events.',
    '<b>Watch servers and the load generator</b> next to JMeter.'],
    'Run 2.3: pipelines and CI.')}
{files('Two tasks: parse a line and count writes.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which listener sends live results to InfluxDB?', ['View Results Tree', 'Backend Listener', 'Summary Report', 'Simple Data Writer'], 1, 'Backend.', 'With InfluxdbBackendListenerClient.')
K.quiz('e', 'Grafana runs on which port by default?', ['8086', '3000', '1099', '8080'], 1, '3000.', 'InfluxDB is 8086.')
K.quiz('e', 'Default send interval to InfluxDB?', ['1 s', '5 s', '60 s', 'At the end'], 1, '5 seconds.', 'backend_influxdb.send_interval.')
K.quiz('m', 'InfluxDB 1.x: what must exist before the test?', ['A Grafana user', 'A database named in the URL, like jmeter', 'A CSV file', 'A keystore'], 1, 'CREATE DATABASE jmeter.', 'The URL ends with ?db=jmeter.')
K.quiz('m', 'A popular Grafana dashboard number for this client is', ['4026', '5496', '1099', '3000'], 1, '5496.', 'Apache JMeter Dashboard using Core InfluxdbBackendListenerClient.')
K.quiz('m', 'summaryOnly=false means', ['No data', 'Lines per label as well as totals', 'Only errors', 'Only percentiles'], 1, 'Per label.', 'Needed for per page panels.')
K.quiz('m', 'statut=ko lines hold', ['Passed samples', 'Failed samples', 'Threads', 'Events'], 1, 'ko is failed.', 'ok passed, all both.')
K.quiz('h', 'How do you add an environment tag to every line?', ['A Header Manager', 'A parameter named TAG_env with the value', 'A CSV column', 'A timer'], 1, 'TAG_ prefix.', 'Any number of tags.')
K.quiz('h', 'The JMeter machine shows 100 percent CPU. What about the results?', ['They are perfect', 'They are not trustworthy, the generator is the bottleneck', 'Only errors are wrong', 'Nothing'], 1, 'Generator limit.', 'Watch the generator too.')
K.quiz('h', 'InfluxDB 2 needs which extra parameter?', ['application', 'influxdbToken, plus org and bucket in the URL', 'measurement', 'percentiles'], 1, 'Token.', 'Since JMeter 5.2.')
K.quiz('x', 'Interview: how do you monitor a 4 hour soak test?', ['Wait for the HTML report', 'Backend Listener to InfluxDB with a Grafana dashboard, server and generator metrics on the same screen, alerts or rules to stop early', 'View Results Tree', 'Read jmeter.log only'], 1, 'Live plus servers.', 'The report still comes at the end.')

K.calc('e', 'A 60 minute test, writes every 5 s. Writes?', '720', 'Divide.', ['3600 / 5.', '= 720.', eq('720 writes')], check=720)
K.calc('e', 'Same test at 1 s. Writes?', '3600', 'Divide.', ['3600 / 1.', '= 3600.', eq('3,600')], check=3600)
K.calc('m', '12 samples per second, 5 s interval. count in the all line?', '60', 'Multiply.', ['12 &times; 5.', '= 60.', eq('60')], check=60)
K.calc('m', 'count=50, countError=3. Error percent?', '6', 'Divide.', ['3 / 50.', '= 0.06.', eq('6%')], check=6)
K.calc('h', 'A timestamp is 1796347407612000000 ns. Seconds since 1970?', '1796347407', 'Divide by a billion.', ['Nanoseconds / 10^9.', 'Drop the rest.', eq('1,796,347,407 s')], check=1796347407)
K.calc('h', 'meanAT went 3, 4, 4, 3 across four intervals. Average active threads?', '3.5', 'Mean.', ['(3 + 4 + 4 + 3) / 4.', '= 3.5.', eq('3.5')], check=3.5)

K.assign('parse', 'e', 'Parse a line',
         '<p>Write <code>parse(line)</code> for a line like <code>jmeter,transaction=Home,statut=ok count=25,avg=22.5 1796347407613000000</code>. Return a dictionary with <code>tags</code> (dict of text), <code>fields</code> (dict of float) and <code>seconds</code> (int).</p>',
         '''
def parse(line):
    # your code here
    pass
''', [('parse("jmeter,transaction=Home,statut=ok count=25,avg=22.5 1796347407613000000")', {'tags': {'transaction': 'Home', 'statut': 'ok'}, 'fields': {'count': 25.0, 'avg': 22.5}, 'seconds': 1796347407})],
         '''
def parse(line):
    head, fields, stamp = line.split(" ")
    tags = dict(t.split("=") for t in head.split(",")[1:])
    vals = {k: float(v) for k, v in (f.split("=") for f in fields.split(","))}
    return {"tags": tags, "fields": vals, "seconds": int(stamp) // 10**9}
''', 'Split on spaces, then commas, then equals.', '<p>Real lines can escape spaces with a backslash. This simple version is enough for most JMeter lines.</p>')
K.assign('err', 'm', 'Error percent per interval',
         '<p>Write <code>errors(rows)</code>. rows is a list of (count, countError) pairs, one per interval. Return a list of error percents rounded to 1 place, 0.0 when count is 0.</p>',
         '''
def errors(rows):
    # your code here
    pass
''', [('errors([(50, 3), (64, 4), (0, 0)])', [6.0, 6.2, 0.0])],
         '''
def errors(rows):
    return [round(100 * e / c, 1) if c else 0.0 for c, e in rows]
''', 'One division per row.', '<p>A Grafana panel does the same math live.</p>')

K.must('Backend Listener', 'InfluxdbBackendListenerClient (since 3.2), HttpMetricsSender, influxdbUrl, application, summaryOnly false, percentiles 90, 95 and 99, TAG_ tags.')
K.must('InfluxDB', '1.8: CREATE DATABASE jmeter, URL /write?db=jmeter. 2.x: bucket, org, influxdbToken. Port 8086.')
K.must('Grafana', 'Port 3000, InfluxDB data source, import dashboard 5496, pick the application.')
K.must('Data', 'Every 5 s: lines per transaction with statut all, ok, ko, error lines, internal active threads, start and end events.')
K.must('Servers', 'Watch CPU, memory, GC, database and the JMeter machine itself next to the test.')

T = K.topic(
    slug='jm-monitor', topic='jm-monitor', step=(2, 'Scale and automate', 'jm-r2', 'Spread load over many machines, watch tests live, and run them in pipelines.', 'Running at scale'),
    title='Live monitoring with InfluxDB and Grafana', short='Live monitoring', badge='2.2', minutes=40,
    lead='Backend Listener, InfluxDB and Grafana set up step by step with Docker, the exact lines JMeter sends, dashboard 5496, InfluxDB 2 tokens, and watching servers and the load generator, with a real capture.',
    desc='JMeter live monitoring, Backend Listener, InfluxdbBackendListenerClient, InfluxDB, line protocol, Grafana dashboard 5496, Docker, influxdbUrl, influxdbToken, send_interval, TAG_, Prometheus, server monitoring',
    summary='Watch a test live on a Grafana dashboard fed by the Backend Listener.',
    keywords=['Backend Listener', 'InfluxDB', 'Grafana', 'live monitoring', 'line protocol'],
    recap='<p>Send summaries to InfluxDB with the Backend Listener, draw them in Grafana, and keep the servers and the load generator on the same screen.</p>',
    added='2026-12-04')
