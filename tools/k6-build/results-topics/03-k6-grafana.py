# Observability 12.1: Grafana with Prometheus, InfluxDB and OpenTelemetry. Facts from the Grafana k6 documentation
# (results-output/real-time/prometheus-remote-write: output name experimental-prometheus-rw,
# K6_PROMETHEUS_RW_SERVER_URL, Prometheus 2.x needs --web.enable-remote-write-receiver, native histograms need
# --enable-feature=native-histograms in Prometheus 2.40+ and K6_PROMETHEUS_RW_TREND_AS_NATIVE_HISTOGRAM=true,
# K6_PROMETHEUS_RW_TREND_STATS default p(99), K6_PROMETHEUS_RW_PUSH_INTERVAL default 5s, Trends are aggregated
# before sending, metric names k6_*; influxdb.md: built in output for InfluxDB v1 with --out influxdb=URL/db and the
# xk6-output-influxdb extension for v2 with K6_INFLUXDB_ORGANIZATION, BUCKET, TOKEN, ADDR; opentelemetry.md:
# --out opentelemetry, K6_OTEL_SERVICE_NAME default k6, K6_OTEL_METRIC_PREFIX; grafana-dashboards.md: k6 Prometheus
# dashboard id 19665), checked December 2026. The stack files are shown to run on your own computer.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import conf, term, ostabs

K = Kit()

K.lesson('why', 'Load results next to server health', f'''
{talk('A doctor does not judge a treadmill test by your running speed alone. They watch your heart rate and blood pressure on the same screen. Grafana does this for systems. k6 sends its numbers to a time series database, the servers send CPU, memory and database numbers to the same place, and one dashboard shows them on the same time line. When p(95) jumps at 14:07 and the database CPU hits 100 percent at 14:07, you have your cause.')}
{versus('Where k6 can send metrics for Grafana', ['Store', 'How k6 sends', 'Notes'], [
    ['Prometheus', '<code>-o experimental-prometheus-rw</code>', 'remote write, built in, ready made Grafana dashboard 19665'],
    ['InfluxDB v1', '<code>--out influxdb=http://host:8086/k6</code>', 'built in'],
    ['InfluxDB v2', 'xk6-output-influxdb extension', 'needs a custom build or automatic resolution'],
    ['OpenTelemetry', '<code>--out opentelemetry</code>', 'to any OTel collector or backend'],
    ['Grafana Cloud', 'Prometheus remote write or Grafana Cloud k6', 'managed, nothing to host']],
    'Prometheus remote write is the most common choice today and has an official Grafana dashboard.')}
{viz('k6pipe', o='prometheus')}
''', kw=['Grafana', 'observability', 'Prometheus', 'InfluxDB', 'OpenTelemetry', 'correlate load and server metrics'])

K.lesson('stack', 'Build a local Prometheus and Grafana stack', f'''
{talk('You can run the whole stack on a laptop with Docker Compose. Prometheus receives the k6 metrics through remote write, and Grafana reads from Prometheus. The two flags on Prometheus are the ones the k6 docs ask for: one turns on the remote write receiver, the other turns on native histograms, which keep Trend data more accurately.')}
{conf('docker-compose.yml', """services:
  prometheus:
    image: prom/prometheus:latest
    command:
      - --config.file=/etc/prometheus/prometheus.yml
      - --web.enable-remote-write-receiver
      - --enable-feature=native-histograms
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana:latest
    environment:
      - GF_AUTH_ANONYMOUS_ENABLED=true
      - GF_AUTH_ANONYMOUS_ORG_ROLE=Admin
    volumes:
      - ./datasource.yml:/etc/grafana/provisioning/datasources/datasource.yml
    ports:
      - "3000:3000"
""", 'yaml')}
{conf('datasource.yml (tells Grafana where Prometheus is)', """apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
""", 'yaml')}
{steps('Start it and send a test', [
    'Install Docker Desktop on Windows or macOS, or Docker Engine on Linux, as in Getting started 3.1.',
    'Save both files in one folder and run docker compose up -d there.',
    'Run the k6 command for your system from the tabs below.',
    'Open http://localhost:3000, go to Dashboards, New, Import, type 19665 and pick the Prometheus data source. Importing by id needs internet, or download the dashboard JSON on another machine and upload it.',
    'Pick your testid in the dashboard filter and watch the run live.'])}
{ostabs([
    ('Windows', term('PowerShell', """$env:K6_PROMETHEUS_RW_SERVER_URL="http://localhost:9090/api/v1/write"
$env:K6_PROMETHEUS_RW_TREND_AS_NATIVE_HISTOGRAM="true"
k6 run -o experimental-prometheus-rw --tag testid=run-1 script.js""")),
    ('macOS and Linux', term('Terminal', """K6_PROMETHEUS_RW_SERVER_URL=http://localhost:9090/api/v1/write \\
K6_PROMETHEUS_RW_TREND_AS_NATIVE_HISTOGRAM=true \\
k6 run -o experimental-prometheus-rw --tag testid=run-1 script.js""")),
    ('k6 in Docker', term('Terminal: k6 joins the same Compose network', """docker run --rm -i --network host \\
  -e K6_PROMETHEUS_RW_SERVER_URL=http://localhost:9090/api/v1/write \\
  grafana/k6:2.4.0 run -o experimental-prometheus-rw - <script.js""")),
])}
''', kw=['docker compose Prometheus Grafana', 'remote write receiver', 'native histograms', 'dashboard 19665', 'k6 Prometheus setup'])

K.lesson('trend', 'How Trends become Prometheus numbers', f'''
{talk('Prometheus does not store every single response time. k6 squeezes each Trend before sending, every 5 seconds by default. Without native histograms it sends chosen statistics as separate series, by default only p(99). With native histograms it sends a compact histogram, from which Grafana can work out any percentile later. That is why the docs suggest native histograms when your Prometheus supports them.')}
{table(['Option', 'Default', 'Meaning'], [
    ['<code>K6_PROMETHEUS_RW_SERVER_URL</code>', 'http://localhost:9090/api/v1/write', 'where to send'],
    ['<code>K6_PROMETHEUS_RW_TREND_STATS</code>', 'p(99)', 'stats to send for each Trend, for example p(95),p(99),max'],
    ['<code>K6_PROMETHEUS_RW_TREND_AS_NATIVE_HISTOGRAM</code>', 'false', 'send Trends as native histograms instead'],
    ['<code>K6_PROMETHEUS_RW_PUSH_INTERVAL</code>', '5s', 'how often to send'],
    ['<code>K6_PROMETHEUS_RW_USERNAME</code> and <code>_PASSWORD</code>', 'empty', 'basic auth for a secured endpoint']])}
{note('Every series starts with k6_. Counters end in _total, Rates in _rate, and each trend stat gets its own ending such as _p95 or _max. Look the exact names up in Grafana Explore before writing your own panels.', 'tip')}
''', kw=['K6_PROMETHEUS_RW_TREND_STATS', 'native histogram', 'push interval', 'k6_ metric names'])

K.lesson('influx', 'InfluxDB and OpenTelemetry', f'''
{ostabs([
    ('InfluxDB v1 (built in)', term('Terminal: k6 creates the database if it does not exist', 'k6 run --out influxdb=http://localhost:8086/k6 script.js')),
    ('InfluxDB v2 (extension)', term('Terminal: build once, then send to a bucket', """xk6 build --with github.com/grafana/xk6-output-influxdb
K6_INFLUXDB_ORGANIZATION=my-org \\
K6_INFLUXDB_BUCKET=k6 \\
K6_INFLUXDB_TOKEN=my-token \\
K6_INFLUXDB_ADDR=http://localhost:8086 \\
./k6 run -o xk6-influxdb script.js""")),
    ('OpenTelemetry', term('Terminal: send to an OTel collector over gRPC', """K6_OTEL_GRPC_EXPORTER_INSECURE=true \\
K6_OTEL_METRIC_PREFIX=k6_ \\
k6 run --tag testid=run-1 -o opentelemetry script.js""")),
])}
{deep('OpenTelemetry in one sentence', '<p>OpenTelemetry is a shared standard for metrics, traces and logs that most monitoring tools now accept. If your company already runs an OTel collector, k6 can send to it like any other service, under the service name k6 by default, and your existing dashboards and alerts can use the load test data straight away.</p>')}
''', kw=['InfluxDB output', 'xk6-output-influxdb', 'OpenTelemetry output', 'OTel collector'])

K.lesson('read', 'Reading a load test dashboard', f'''
{steps('A checklist for any run', [
    'Look at VUs or the request rate first. Did the load shape match the plan?',
    'Next, p(95) and p(99) over time. Did they rise with load, jump at one moment, or drift slowly?',
    'Then the error rate. Errors that start when latency jumps point to timeouts or overload.',
    'Put server CPU, memory, connection pools and database time on the same time axis.',
    'Note the exact minute of any change and check deploys, backups and autoscaling events at that time.',
    'Compare with the same panel for the last good run, filtered by its testid.'])}
{ladder(
    '<p>Start the Compose stack and import dashboard 19665.</p>',
    '<p>Send runs with a testid and compare two runs.</p>',
    '<p>Choose native histograms, trend stats and push intervals on purpose, and add server panels next to k6 panels.</p>',
    '<p>Build alerting on SLO panels and link each load test run to traces of slow requests.</p>')}
''', kw=['read dashboard', 'correlate', 'compare runs', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Prometheus</b>: -o experimental-prometheus-rw with K6_PROMETHEUS_RW_SERVER_URL. Prometheus needs --web.enable-remote-write-receiver.',
    '<b>Trends</b>: sent as stats (default p(99)) or as native histograms (Prometheus 2.40+ with the feature flag).',
    '<b>Grafana</b>: import dashboard 19665, filter by testid, put server metrics on the same time axis.',
    '<b>InfluxDB</b>: v1 built in with --out influxdb=URL/db, v2 through xk6-output-influxdb.',
    '<b>OpenTelemetry</b>: -o opentelemetry to any OTel collector.'],
    'Observability 12.2: Grafana Cloud k6 and distributed tests with the k6 Operator.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which output name sends k6 metrics to Prometheus?', ['prometheus', 'experimental-prometheus-rw', 'prom', 'remote'], 1, 'Remote write.', 'Set K6_PROMETHEUS_RW_SERVER_URL.')
K.quiz('e', 'Which Prometheus flag lets it receive remote write?', ['--remote', '--web.enable-remote-write-receiver', '--storage', '--k6'], 1, 'Receiver.', 'For Prometheus 2.x.')
K.quiz('e', 'Which Grafana dashboard id is the official k6 Prometheus dashboard?', ['1860', '19665', '2587', '3000'], 1, 'From the k6 docs.', 'Import it by id.')
K.quiz('m', 'What is sent for Trends by default without native histograms?', ['Every sample', 'p(99)', 'avg only', 'Nothing'], 1, 'One stat.', 'Change with K6_PROMETHEUS_RW_TREND_STATS.')
K.quiz('m', 'Why choose native histograms?', ['Smaller Grafana', 'Any percentile can be computed later from the histogram', 'They are required', 'Faster k6'], 1, 'Flexible.', 'Needs Prometheus 2.40+ with the feature flag.')
K.quiz('m', 'How do you send to InfluxDB v1?', ['--out influxdb=http://localhost:8086/k6', 'Only with an extension', '-o prometheus', 'It is not supported'], 0, 'Built in.', 'v2 needs xk6-output-influxdb.')
K.quiz('m', 'How often does the Prometheus output push by default?', ['1s', '5s', '10s', '60s'], 1, 'Five.', 'K6_PROMETHEUS_RW_PUSH_INTERVAL changes it.')
K.quiz('h', 'p(95) jumps at 14:07 in k6 and database CPU hits 100 percent at 14:07. What is the next step?', ['Add VUs', 'Look at which queries ran at that time, for example a backup or a slow query, because the database is the likely bottleneck', 'Ignore the database', 'Restart k6'], 1, 'Correlate.', 'Same time axis, same cause.')
K.quiz('h', 'Why add a testid tag when streaming to a shared Prometheus?', ['It is required', 'To filter one run and compare it with others', 'To save space', 'For security'], 1, 'Find the run.', 'The dashboard has a filter for it.')
K.quiz('x', 'Interview: set up observability for your team’s load tests.', ['Read terminal output', 'Stream k6 to Prometheus with native histograms or to Grafana Cloud, tag runs with build ids, use the k6 dashboard beside service dashboards, and alert on SLO breaches', 'Email screenshots', 'Use CSV only'], 1, 'One place, one time line.', 'Make it part of CI.')

K.calc('e', 'A 20 minute test pushes every 5 s. How many pushes?', '240', 'Divide.', ['20 min = 1200 s.', '÷ 5.', eq('240')], check=240)
K.calc('e', 'K6_PROMETHEUS_RW_TREND_STATS has 4 stats and there are 6 Trend metrics. How many series without tags?', '24', 'Multiply.', ['4 per Trend.', '× 6.', eq('24')], check=24)
K.calc('m', 'p(95) rises from 120 ms to 480 ms. How many times slower?', '4', 'Divide.', ['480 ÷ 120.', '= 4.', eq('4 times')], check=4)
K.calc('m', 'The test started at 14:00:00 and latency jumps at 14:07:30. Seconds into the test?', '450', 'Minutes and seconds.', ['7 min = 420 s.', '+ 30 s.', eq('450 s')], check=450)
K.calc('h', '24 series, each with 30 url tag values. How many series in total?', '720', 'Multiply.', ['24 base series.', '× 30 tag values.', eq('720')], check=720)
K.calc('h', 'Database CPU is 35 percent at 200 requests per second and grows in a straight line. At what rate does it reach 100 percent? Round to a whole number.', '571', 'Scale.', ['35% per 200 req/s.', '100 ÷ 35 × 200.', eq('≈ 571 req/s')], check=100 / 35 * 200, tol=1)

K.must('Prometheus', 'K6_PROMETHEUS_RW_SERVER_URL=http://localhost:9090/api/v1/write k6 run -o experimental-prometheus-rw script.js')
K.must('Prometheus flags', '--web.enable-remote-write-receiver, plus --enable-feature=native-histograms for native histograms.')
K.must('Trends', 'Default stat p(99). K6_PROMETHEUS_RW_TREND_STATS=p(95),p(99),max or ..._TREND_AS_NATIVE_HISTOGRAM=true.')
K.must('Grafana', 'Import dashboard 19665, filter by testid, show server metrics on the same time line.')
K.must('Other stores', 'InfluxDB v1: --out influxdb=URL/db. v2: xk6-output-influxdb. OpenTelemetry: -o opentelemetry.')

T = K.topic(
    slug='k6-grafana', topic='k6-grafana', step=(12, 'Observability and scale', 'k6-r12', 'Watch tests in Grafana next to server health, and run them at scale in the cloud or on Kubernetes.', 'Advanced'),
    title='Grafana with Prometheus, InfluxDB and OpenTelemetry', short='Grafana stack', badge='12.1', minutes=45,
    lead='Stream k6 results to Prometheus, InfluxDB or OpenTelemetry and read them in Grafana next to server metrics: a local Docker Compose stack, the k6 Prometheus dashboard, Trend conversion and a checklist for reading a run.',
    desc='k6 Grafana dashboard, Prometheus remote write, experimental-prometheus-rw, native histograms, dashboard 19665, InfluxDB output, OpenTelemetry output, docker compose',
    summary='k6 metrics in Grafana through Prometheus, InfluxDB or OpenTelemetry.',
    keywords=['Grafana', 'Prometheus remote write', 'InfluxDB', 'OpenTelemetry', 'dashboard'],
    recap='<p>Streaming k6 metrics into the same Grafana as your servers puts cause and effect on one time line. Prometheus remote write with native histograms is the common setup.</p>',
    added='2026-12-03')
