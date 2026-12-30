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
<h3>The stress test at the doctor&rsquo;s</h3>
<p>Somebody goes to the doctor because they get out of breath when climbing stairs. The doctor puts them on a treadmill. After five minutes she makes it steeper. After ten minutes the patient says, &ldquo;I cannot go on.&rdquo;</p>
<p>If she only had a stopwatch, she would now write, &ldquo;Stopped after ten minutes.&rdquo; This is right and does not help anybody. But she has stuck wires to the patient&rsquo;s chest and put a cuff round the arm. On one screen, one below the other, there are three lines: the speed of the treadmill, the pulse, the blood pressure. In minute nine the pulse no longer rose, although the treadmill became steeper, and the blood pressure fell. She points at this place. &ldquo;Look, here it happened. It is not the lungs. It is the heart.&rdquo;</p>
<p>She found it because all the lines have the same time underneath. A pulse of 160 on its own says nothing. A pulse of 160 at the moment in which the belt became steeper says a great deal.</p>
<h3>Two halves that belong together</h3>
<p>k6 is the treadmill and the stopwatch. It knows how much load there was, and how long people had to wait. It does not know what was happening inside the server, since it is standing outside. Your server has its own numbers: how busy is the processor, how full is the memory, how many lines to the database are occupied. It does not know that a test is taking place.</p>
<p>Grafana is the screen on which the two are placed one below the other. It does not measure anything itself. It fetches the numbers from a memory and draws them. So you need three parts: somebody who measures, somebody who stores, and somebody who draws.</p>
{versus('Where k6 can send metrics for Grafana', ['Store', 'How k6 sends', 'Notes'], [
    ['Prometheus', '<code>-o experimental-prometheus-rw</code>', 'remote write, built in, ready made Grafana dashboard 19665'],
    ['InfluxDB v1', '<code>--out influxdb=http://host:8086/k6</code>', 'built in'],
    ['InfluxDB v2', 'xk6-output-influxdb extension', 'needs a custom build or automatic resolution'],
    ['OpenTelemetry', '<code>--out opentelemetry</code>', 'to any OTel collector or backend'],
    ['Grafana Cloud', 'Prometheus remote write or Grafana Cloud k6', 'managed, nothing to host']],
    'Prometheus remote write is the most common choice today and has an official Grafana dashboard.')}
<h3>Which storehouse</h3>
<p>The table lists the storehouses to which k6 can deliver. If your company already has one, take that. This is by far the most important rule. The server&rsquo;s numbers are already in there, and you want to have both on the same screen. The best storehouse is the one in which the other half already is.</p>
<p>If there is nothing yet, take Prometheus. It costs nothing, very many people use it, and for k6 there is a finished screen that you only have to import. Its number is 19665.</p>
{viz('k6pipe', o='prometheus')}
<h3>What arrives there</h3>
<p>You know the animation from the last chapter. This time it is set to prometheus. Follow the third step. Here not each individual request is sent on, but a summary every few seconds. So in Grafana you will see curves and not individual cases. For the question, &ldquo;When did it begin?&rdquo;, this is ideal. For the question, &ldquo;Which order was it?&rdquo;, you need the file from the last chapter.</p>
''', kw=['Grafana', 'observability', 'Prometheus', 'InfluxDB', 'OpenTelemetry', 'correlate load and server metrics'])

K.lesson('stack', 'Build a local Prometheus and Grafana stack', f'''
<h3>Setting up a small weather station</h3>
<p>You want to know what the weather is like in your garden. For this you need a thermometer, a notebook, and a sheet of graph paper on which you draw the curve. You could now build each of these yourself. Or you buy a box in which everything is included, plug it in, and it works.</p>
<p>With computers this box is called Docker Compose. You write down in a file which programs you want and how they are connected, and with one command all of them start. If you do not want them any more, you delete them with one command, and nothing remains on your computer.</p>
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
<h3>Reading the shopping list</h3>
<p>There are two services on the list. prometheus is the notebook. grafana is the graph paper.</p>
<p>With prometheus there are two unusual lines. --web.enable-remote-write-receiver means, &ldquo;Accept it when somebody brings you numbers.&rdquo; Normally Prometheus does it the other way round: it goes round every 15 seconds and asks everybody, &ldquo;How are you?&rdquo; For a server that stands there for months, this is right. But a k6 test is over after five minutes, and perhaps nobody would have come by in this time. So k6 brings its numbers itself, and Prometheus has to be told that it should open the door. If you forget this line, k6 reports an error with the number 404. This is the mistake that everybody makes once.</p>
<p>--enable-feature=native-histograms allows a better way of storing times. More on this in the next lesson.</p>
<p>ports says which door leads outside. 9090 for Prometheus, 3000 for Grafana.</p>
<p>With grafana it says that everybody may come in without a password and may do everything. For your own laptop this is comfortable. Never use it on a computer that others can reach.</p>
{conf('datasource.yml (tells Grafana where Prometheus is)', """apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
""", 'yaml')}
<p>The second file tells Grafana where the notebook is lying. Notice the address: http://prometheus:9090 and not localhost. Inside the box each program is a small computer of its own. For Grafana, localhost would be Grafana itself. The neighbour is reached by its name from the list. This confuses everybody at the beginning, and it is the most frequent reason for &ldquo;No data&rdquo;.</p>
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
<h3>The first time with a curve</h3>
<p>Start any script with one of the commands. Take one that runs for at least two minutes, otherwise you will hardly see anything. Then open Grafana and choose your testid at the top.</p>
<p>In the first ten seconds there is nothing. This is normal, since k6 only delivers every five seconds, and Grafana also only looks at intervals. Then the first points appear, and then it is like the monitor beside the bed.</p>
<p>If nothing comes even after half a minute, check in this order. Does k6 print an error? Then it cannot deliver. Open localhost:9090 and type k6_ into the field: are there suggestions? Then the numbers are in the notebook, and Grafana is looking in the wrong place. No suggestions? Then they never arrived. In this way you know after one minute on which of the two paths something is stuck. Always walk along the path from the front to the back, and do not turn all the screws at once.</p>
''', kw=['docker compose Prometheus Grafana', 'remote write receiver', 'native histograms', 'dashboard 19665', 'k6 Prometheus setup'])

K.lesson('trend', 'How Trends become Prometheus numbers', f'''
<h3>The post office that weighs parcels</h3>
<p>A post office weighs 10,000 parcels a day. At the head office they want to know how heavy the parcels are. There are three possibilities.</p>
<p>The clerk could write down each individual weight and send the list. This is precise, and it is 10,000 numbers per day per post office.</p>
<p>He could only send one number, &ldquo;99 out of 100 were lighter than 14 kilograms&rdquo;. This is short. But if the head office asks on the next day, &ldquo;And how many were lighter than 5?&rdquo;, nobody can say any more. The parcels have gone.</p>
<p>Or he sets up a row of boxes: up to 1 kilogram, 1 to 2, 2 to 3, and so on. For each parcel he makes a mark on the right box. In the evening he sends the marks. These are only 30 numbers, and with them you can later answer nearly every question. How many below 5? What is the middle? What is p(95)?</p>
<p>The third way is a histogram. This is what the setting with the long name does.</p>
{table(['Option', 'Default', 'Meaning'], [
    ['<code>K6_PROMETHEUS_RW_SERVER_URL</code>', 'http://localhost:9090/api/v1/write', 'where to send'],
    ['<code>K6_PROMETHEUS_RW_TREND_STATS</code>', 'p(99)', 'stats to send for each Trend, for example p(95),p(99),max'],
    ['<code>K6_PROMETHEUS_RW_TREND_AS_NATIVE_HISTOGRAM</code>', 'false', 'send Trends as native histograms instead'],
    ['<code>K6_PROMETHEUS_RW_PUSH_INTERVAL</code>', '5s', 'how often to send'],
    ['<code>K6_PROMETHEUS_RW_USERNAME</code> and <code>_PASSWORD</code>', 'empty', 'basic auth for a secured endpoint']])}
<h3>Why the default surprises many people</h3>
<p>Look at the second line of the table. By default k6 sends only one number per time measurement, p(99). Then somebody sets up everything, is happy, builds a screen, and wants to have p(95) on it, since this is in the contract. It is not there. It cannot be calculated from p(99) either, and the test is over.</p>
<p>You have two choices. Either you name in advance everything that you will need: p(95),p(99),avg,max. Or you switch on the boxes with the setting in the third line, and you can decide later. If your Prometheus is new enough, take the second.</p>
<h3>A trap with averages of percentiles</h3>
<p>There is one more reason for the boxes, and it is important. Suppose that three computers are making load, and each one reports its p(95): 100, 100 and 700. What is p(95) for all of them? The first idea is the average, 300. This is wrong. Perhaps the third had only ten requests and the other two 10,000 each. Then the true value is about 100.</p>
<p>You cannot calculate with percentiles, neither add them up nor take the average. It is as if you wanted to work out the median income of a country from the median incomes of its villages without knowing how many people live in each. Boxes, on the other hand, can be added up without any problem. 40 marks here and 12 there are 52 marks. As soon as you use more than one computer, boxes are therefore not a luxury. They are the only way that gives you the right number.</p>
{note('Every series starts with k6_. Counters end in _total, Rates in _rate, and each trend stat gets its own ending such as _p95 or _max. Look the exact names up in Grafana Explore before writing your own panels.', 'tip')}
''', kw=['K6_PROMETHEUS_RW_TREND_STATS', 'native histogram', 'push interval', 'k6_ metric names'])

K.lesson('influx', 'InfluxDB and OpenTelemetry', f'''
<h3>Other storehouses</h3>
<p>Not everybody uses Prometheus. Perhaps there has been an InfluxDB in your company for years, with all the curves of the servers in it. Or somebody decided that everything should run through OpenTelemetry. Then do not set up a second system beside it. Deliver to where the others are.</p>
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
<h3>What differs</h3>
<p>With InfluxDB you have to know which version you have. The first is built in. For the second you need an extension, and it wants to have three more things: the organisation, the bucket and a token. A token is a key, so do not write it into the script and not into the repository. It comes from outside, as you have learned for passwords.</p>
<p>Unlike Prometheus, InfluxDB gets every single sample. So you can look for the individual slow request in it. The price is the amount. With 1,000 requests per second that is 10,000 entries per second. A small InfluxDB breaks down under this, and then you have carried out a load test of your storehouse without wanting to. This has happened to very many teams. If your curves have gaps in the middle of the test, look there first.</p>
{deep('OpenTelemetry in one sentence', '<p>OpenTelemetry is a shared standard for metrics, traces and logs that most monitoring tools now accept. If your company already runs an OTel collector, k6 can send to it like any other service, under the service name k6 by default, and your existing dashboards and alerts can use the load test data straight away.</p>')}
<h3>Why a common language is worth so much</h3>
<p>Imagine a building site with an electrician from Poland, a plumber from Turkey and a carpenter from Portugal. Each has their own plans with their own symbols. If they agree on one drawing with one set of symbols, each of them can see where the others are going to drill.</p>
<p>This is what OpenTelemetry is for systems. Many different programs, one language for &ldquo;This is how long it took&rdquo;. If k6 speaks it too, then your load test appears in the same view as everything else. You can click from a slow request in the test directly to what was happening in the database at this moment. A few years ago this was a dream. Today it is a flag.</p>
''', kw=['InfluxDB output', 'xk6-output-influxdb', 'OpenTelemetry output', 'OTel collector'])

K.lesson('read', 'Reading a load test dashboard', f'''
<h3>Reading an X-ray</h3>
<p>A layman looks at an X-ray and sees grey. A doctor looks at it in a fixed order, always the same one: first the bones, then the edges of the heart, then the lungs from the top to the bottom. She does not look for something. She goes through everything. In this way she also finds what nobody had asked about.</p>
<p>A dashboard with 20 curves is such a picture. If you jump around in it, you find what you expected. Go through it in an order.</p>
{steps('A checklist for any run', [
    'Look at VUs or the request rate first. Did the load shape match the plan?',
    'Next, p(95) and p(99) over time. Did they rise with load, jump at one moment, or drift slowly?',
    'Then the error rate. Errors that start when latency jumps point to timeouts or overload.',
    'Put server CPU, memory, connection pools and database time on the same time axis.',
    'Note the exact minute of any change and check deploys, backups and autoscaling events at that time.',
    'Compare with the same panel for the last good run, filtered by its testid.'])}
<h3>The order with a real picture</h3>
<p>Let us go through it with an example. A shop was tested, 20 minutes, rising to 400 users.</p>
<p>First the load. The curve of the users rises evenly up to minute ten and then stays at 400. The plan was kept.</p>
<p>Then p(95). It lies at 120 milliseconds. In minute seven it begins to rise. In minute ten it is at 900, and there it stays.</p>
<p>Then the errors. Nothing at all until minute twelve. Then 2 per cent. They came after the slowness and not before it. This is typical: first it becomes slow, then somebody waits for too long, then the timeouts come.</p>
<p>Now the other half of the screen. The processor of the server: 45 per cent, the whole time. So it is not the bottleneck. Memory: flat. Lines to the database: they rise from 5 to 20, reach 20 in minute seven, and from then on are a completely straight line.</p>
<p>There it is. A curve that rises and then becomes as straight as if drawn with a ruler has hit a ceiling. Nothing in nature is that straight. 20 is a number that somebody once wrote into a settings file. From minute seven on, every further request has had to wait for a line to become free. The processor is bored, the database perhaps as well, and between them is a gate that is too narrow.</p>
<p>Without the second half of the screen you would have written, &ldquo;The system copes with 280 users, we need larger servers.&rdquo; With it you write, &ldquo;Someone should look at the number in line 14.&rdquo; Larger servers would have cost thousands every month and would have changed nothing.</p>
<h3>Building your own first screen</h3>
<p>The finished screen with the number 19665 is a good beginning. But at some point you will want one of your own, since only you know what matters in your system. Let us plan one for the cafe on a sheet of paper, before you click anything.</p>
<p>The page has two rows. In the upper one is what the guests feel. At the left, the load: orders per second, as a line. In the middle, the waiting: p(50) and p(95) in the same picture. If the two lines run close together, everybody is treated equally. If they move apart, some are having a bad time, and this often begins before the average shows anything. At the right, the errors in per cent, with a red line at one per cent.</p>
<p>In the lower row is what is going on in the building, exactly underneath and with the same time. At the left, how many cooks are busy, with a line at six, since there are no more than six. In the middle, how many orders are waiting in the kitchen. At the right, the processor and the memory of the server.</p>
<p>Six pictures. Now play through a test in your head. The load at the upper left rises from 40 to 120. At which picture do you look first? At the cooks at the lower left. At 100 they reach the line at six and stay there. Then the queue in the lower middle begins to rise. A few seconds later p(95) in the upper middle rises. Processor: calm. In this order, from the lower left through the middle to the upper middle, you can literally watch the cause turning into the effect.</p>
<p>If you had only built the upper row, you would know that it became slow. If you had only built the lower one, you would know that the cooks were busy, and not whether anybody minded. With both, and with the same time underneath, you can tell a story: &ldquo;At 14:07 all six cooks were busy, from then on orders piled up, and ten seconds later the guests noticed.&rdquo;</p>
<p>Put one more thing at the top: a field with the testid. Then you can look at the same six pictures for yesterday&rsquo;s test and for today&rsquo;s. And draw a line at each limit that you know, at six cooks, at one per cent of errors, at 300 milliseconds. A curve without a limit is only a curve. With a limit everybody sees from the other end of the room whether something is wrong.</p>
{ladder(
    '<p>Start the Compose stack and import dashboard 19665.</p>',
    '<p>Send runs with a testid and compare two runs.</p>',
    '<p>Choose native histograms, trend stats and push intervals on purpose, and add server panels next to k6 panels.</p>',
    '<p>Build alerting on SLO panels and link each load test run to traces of slow requests.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The more curves on the screen, the better.&rdquo; In some companies there are walls full of monitors with a hundred curves. They look impressive when visitors come. Nobody looks at them. If something goes wrong, people search for the right one for a quarter of an hour.</p>
<p>A good screen for a load test has six to eight curves. How much load, how long, how many errors. Then for each part of the system the one number that becomes full first. Everything else is on a second page. If you add a curve, ask, &ldquo;What would I do differently if it went up?&rdquo; If you do not know an answer, leave it out.</p>
<h3>A second example: the car journey</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Think of a long journey by car. In front of you is a dashboard, and that is where the word comes from. How many things are on it? The speed. The fuel. The temperature. A few lamps that are off when all is well. A modern car measures several thousand values. The manufacturer decided that you need four of them while driving, and the others are read out in the workshop.</p>
<p>Now suppose that the car becomes slower on a hill. You look: the speed is falling, the engine speed is rising, the temperature is normal. From three needles that move at the same time you conclude, &ldquo;The gear is slipping.&rdquo; With only one of them you would not have known anything. With three hundred you would have driven into the ditch while reading.</p>
<p>This is how you should build your screen. Few needles, all in view at the same time, and each one tells you what to do.</p>
''', kw=['read dashboard', 'correlate', 'compare runs', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose something at home that is connected with something else: the electricity meter and the washing machine, the temperature in the living room and the window, how tired you are and how late you went to bed. Write down both values for two days, every two hours, with the time. Then draw them on one sheet, one curve above the other, with the same time underneath. Look for the places at which both of them do something. With this you have built a dashboard with two lines, and you have done what the doctor does at the treadmill.</p>
<p>If you have Docker, start the box from this chapter and send it one of your tests. Then change something in the middle, for example start a second test at the same time. Can you find the minute in the curve without knowing it beforehand?</p>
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
