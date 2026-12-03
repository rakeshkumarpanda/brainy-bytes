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
{talk('The summary tells you the final score. It cannot tell you that the slowdown started at minute 7, exactly when a backup job began. For that you need every sample with its time and tags. k6 can write every sample to a file, stream it to a database while the test runs, or show it live in its own web dashboard. You can use several outputs at once by repeating --out.')}
{viz('k6pipe')}
''', kw=['real time outputs', '--out', 'time series', 'every sample'])

K.lesson('files', 'JSON and CSV files', f'''
{talk('The JSON output writes one line for every sample, plus one line describing each metric the first time it appears. The CSV output writes one row per sample with the tags as columns. Both are easy to load into Python, Excel or a database later. The examples below write to - which means the terminal, so you can see the lines. Normally you give a file name.')}
{k6('out-json', 'One iteration, every sample as a JSON line', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  http.get('http://localhost:3333/api/menu');   ## one request makes about a dozen samples
}
""", args='--summary-mode disabled --out json=-', lab=False, expect='"type":"Point"')}
{k6('out-csv', 'The same run as CSV rows', """
import http from 'k6/http';

export const options = { vus: 1, iterations: 1 };

export default function () {
  http.get('http://localhost:3333/api/menu');   ## each row: metric, time, value, then the tags
}
""", args='--summary-mode disabled --out csv=-', lab=False, expect='metric_name,timestamp')}
{ostabs([
    ('Save to files', term('Terminal: two outputs at once, gzip for a big JSON file', """k6 run --out json=results.json.gz --out csv=results.csv script.js""")),
    ('Read with jq', term('Terminal: average http_req_duration from the JSON file', """jq -s 'map(select(.type=="Point" and .metric=="http_req_duration") | .data.value) | add/length' results.json""")),
    ('Read with Python', term('Terminal: p(95) from the CSV file with pandas', """python -c "import pandas as p; d=p.read_csv('results.csv'); print(d[d.metric_name=='http_req_duration'].metric_value.quantile(0.95))\"""")),
])}
{note('A long test makes very large files, because every request writes many samples. Give the JSON file a .gz ending and k6 compresses it. For long tests a time series database is usually the better place.', 'warn')}
''', kw=['--out json', '--out csv', 'results.json', 'jq', 'pandas', 'gzip output'])

K.lesson('dash', 'The built in web dashboard', f'''
{talk('k6 has a dashboard built in. Set K6_WEB_DASHBOARD=true and open http://127.0.0.1:5665 while the test runs to see live charts of requests, response times and VUs. At the end it can save a single HTML report you can email or attach to a ticket. Nothing extra needs to be installed.')}
{table(['Variable', 'Default', 'Meaning'], [
    ['<code>K6_WEB_DASHBOARD</code>', 'false', 'turn the dashboard on'],
    ['<code>K6_WEB_DASHBOARD_HOST</code>', 'localhost', 'address to listen on'],
    ['<code>K6_WEB_DASHBOARD_PORT</code>', '5665', 'port, or -1 for no web server, as in CI'],
    ['<code>K6_WEB_DASHBOARD_PERIOD</code>', '10s', 'how often charts update'],
    ['<code>K6_WEB_DASHBOARD_OPEN</code>', 'false', 'open the browser on start'],
    ['<code>K6_WEB_DASHBOARD_EXPORT</code>', 'empty', 'file name for the HTML report at the end']])}
{ostabs([
    ('Windows', term('PowerShell: live dashboard plus an HTML report', """$env:K6_WEB_DASHBOARD="true"; $env:K6_WEB_DASHBOARD_EXPORT="report.html"; k6 run script.js""")),
    ('macOS and Linux', term('Terminal: live dashboard plus an HTML report', """K6_WEB_DASHBOARD=true K6_WEB_DASHBOARD_EXPORT=report.html k6 run script.js""")),
    ('CI', term('Terminal: no web server, just the report file', """K6_WEB_DASHBOARD=true K6_WEB_DASHBOARD_PORT=-1 K6_WEB_DASHBOARD_EXPORT=report.html k6 run script.js""")),
])}
<div class="ml-link ga-see"><div><b>Open a real report made for this chapter</b><span>A 25 second ramp to 20 VUs against the Bytes Cafe kitchen, with the /api/flaky endpoint failing about 1 in 10 calls. The error threshold fails, and you can see it in the charts.</span></div><a class="ck-nb-a" href="./files/k6-dashboard-report.html" target="_blank" rel="noopener">Open the HTML report</a></div>
{note('k6 skips the report when a run is too short to have data. A run of a few seconds with K6_WEB_DASHBOARD_PERIOD=1s is enough for a demo.', 'tip')}
''', kw=['web dashboard', 'K6_WEB_DASHBOARD', 'HTML report', 'K6_WEB_DASHBOARD_EXPORT', 'port 5665'])

K.lesson('tags', 'Tag every run so you can find it later', f'''
{talk('When results from many runs land in one database, you need a way to tell them apart. --tag adds a tag to every sample of the run, for example the build number or the environment. Grafana can then filter by that tag, and you can compare build 812 with build 813 side by side.')}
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
''', kw=['--tag', 'test wide tags', 'testid', 'compare runs'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Write a JSON or CSV file with --out and open it.</p>',
    '<p>Use the web dashboard and save an HTML report for every CI run.</p>',
    '<p>Tag runs with a test id and stream to a time series database.</p>',
    '<p>Correlate k6 samples with server metrics and traces in one Grafana dashboard.</p>')}
''', kw=['beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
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
