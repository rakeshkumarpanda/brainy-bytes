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
{talk('The HTML report comes at the end. In a two hour soak test you do not want to learn at the end that errors started after ten minutes. Live monitoring shows the numbers while the test runs, on a big screen the whole team can see, next to the CPU and memory of the servers. JMeter does this with the Backend Listener: every few seconds it sends a summary of the samples to a time series database, usually InfluxDB, and Grafana draws the charts. In the animation, see how each interval becomes one point.')}
{viz('jmlive')}
{table(['Piece', 'Job', 'Default port'], [
    ['JMeter Backend Listener', 'Sums samples and sends lines every 5 seconds', '-'],
    ['InfluxDB', 'Stores the lines as time series', '8086'],
    ['Grafana', 'Draws live dashboards from InfluxDB', '3000'],
    ['Server monitoring (Prometheus, node exporter, cloud tools)', 'CPU, memory, disk and database of the system under test', 'varies']])}
''', kw=['live monitoring', 'Backend Listener', 'InfluxDB', 'Grafana', 'time series'])

K.lesson('setup', 'Set up InfluxDB and Grafana, step by step', f'''
{talk('The quickest way to get both tools on Windows, macOS or Linux is Docker Desktop or Docker Engine. Put both containers on one Docker network so Grafana can reach InfluxDB by its name. InfluxDB 1.8 is the simplest for JMeter because it needs only a database name. Then import a ready made JMeter dashboard into Grafana by its number, 5496.')}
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
{steps('Add the Backend Listener in JMeter', [
    'Right click the Test Plan, <b>Add, Listener, Backend Listener</b>.',
    'Backend Listener implementation: <b>org.apache.jmeter.visualizers.backend.influxdb.InfluxdbBackendListenerClient</b>.',
    'Set influxdbUrl to <code>http://localhost:8086/write?db=jmeter</code>, application to <b>brainyshop</b>, summaryOnly to <b>false</b>.',
    'Run the test in CLI mode. Pick the application in the Grafana dashboard and watch the panels fill.'])}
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
{note('For InfluxDB 2 create a bucket named jmeter, then set influxdbUrl to the v2 write address with the org and bucket, like http://localhost:8086/api/v2/write?org=myorg&amp;bucket=jmeter, and paste an API token into influxdbToken. Keep the token out of the plan: use ${__P(influxtoken)}.', 'tip')}
''', kw=['Docker', 'InfluxDB 1.8', 'CREATE DATABASE jmeter', 'Grafana', 'dashboard 5496', 'data source', 'InfluxDB 2 token', 'Backend Listener parameters'])

K.lesson('real', 'A real run: what JMeter sends', f'''
{talk('While building this chapter we ran a small plan with a Backend Listener and pointed it at a tiny catcher program that pretends to be InfluxDB and writes down every line it gets. You can run the same catcher from the practice folder. Every 5 seconds JMeter posted a batch. There is a line for all samples, one per label for all, ok and ko, one per error message, and one internal line with the active threads. At the start and end it writes an events line, which Grafana shows as an annotation. Note the field statut: that is the real spelling JMeter uses.')}
{jplan('live', 'Live shop with a Backend Listener', LIVE, notes=[
    ('Product', 'Ids 1 to 7, so about 1 in 7 fails with 404, which shows up as statut=ko lines.'),
    ('Backend Listener', 'InfluxdbBackendListenerClient to http://localhost:8086/write?db=jmeter, application brainyshop.')], show_log=False, expect_fail=True)}
{term(['$ python3 tools/jmeter-build/app/influx_catch.py lines.txt', '$ cat lines.txt'] + LINES, 'The first two batches the catcher received (long numbers shortened to <time>)')}
{run('line')}
{table(['Line', 'Means'], [
    ['<code>events ... text="brainyshop started"</code>', 'Start annotation for Grafana'],
    ['<code>transaction=all,statut=all count=50,countError=3</code>', 'All samples of the last 5 seconds, 3 errors'],
    ['<code>transaction=Product,statut=ok</code> and <code>statut=ko</code>', 'The same label split into passed and failed'],
    ['<code>responseCode=Assertion\\ failed ... count=3</code>', 'How often each error message appeared'],
    ['<code>transaction=internal minAT=1,maxAT=4,meanAT=3</code>', 'Active threads: min, max and mean']])}
''', kw=['line protocol', 'statut', 'events annotation', 'influx_catch.py', 'send_interval'])

K.lesson('server', 'Watch the servers too', f'''
{talk('Response times tell you that something is slow. Server numbers tell you why. Always watch the system under test during a load test: CPU, memory, disk, network, the database, the thread pools and the garbage collector. Also watch the load generator itself: if the JMeter machine is at 100 percent CPU, the numbers are wrong. Most teams use Prometheus with node exporter, or the cloud monitoring of their provider, and put those panels next to the JMeter ones in the same Grafana.')}
{table(['Watch', 'On', 'Warning sign'], [
    ['CPU', 'App servers, database, JMeter machine', 'Above about 80 percent for long periods'],
    ['Memory and garbage collection', 'App servers', 'Memory that only grows, long GC pauses'],
    ['Database', 'Database server', 'Slow queries, locks, connection pool full'],
    ['Network', 'All machines', 'Bandwidth limit reached, many retransmits'],
    ['Errors and logs', 'App servers', '5xx errors, timeouts, exceptions'],
    ['JMeter machine', 'Load generator', 'CPU near 100 percent, heap full: then JMeter is the bottleneck']])}
{cfg('Useful jmeter.properties for live data', [
    ('backend_influxdb.send_interval', '5', 'Seconds between writes'),
    ('backend_metrics_window_mode', 'fixed', 'Or timed'),
    ('backend_metrics_window', '100', 'Samples kept for live percentiles in fixed mode')])}
{run('window')}
{note('The InfluxDBRawBackendListenerClient, added in JMeter 5.4, writes every sample instead of summaries. The manual warns it costs more for both JMeter and InfluxDB. Use it only when you need each sample in the database.', 'warn')}
{see('jmeter', 'jm-analysis', 'Find the bottleneck', 'Pro 1: read JMeter and server numbers together.')}
''', kw=['server monitoring', 'CPU', 'garbage collection', 'Prometheus', 'node exporter', 'load generator health', 'InfluxDBRawBackendListenerClient'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner adds a Backend Listener and sees a chart move. A student sets up InfluxDB and Grafana with Docker and imports a dashboard. A professional tags every test, watches servers and load generators on the same screen, and stops bad tests early. An expert keeps a history of runs in InfluxDB, compares releases, and wires alerts.')}
{ladder(
    '<p>Backend Listener and a ready dashboard.</p>',
    '<p>Docker setup, data source, dashboard 5496, application and test titles.</p>',
    '<p>TAG_ tags per environment, server and generator panels side by side, early stops.</p>',
    '<p>Run history, release comparisons, alerts, retention settings.</p>')}
{grow('See JMeter lines in a catcher.', 'Watch a live Grafana dashboard.', 'Put server CPU and JMeter numbers on one screen.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
