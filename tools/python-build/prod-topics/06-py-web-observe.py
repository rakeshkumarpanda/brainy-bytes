# Production web backends 2.2: seeing what a running service does. Checked against the FastAPI 0.168.4 docs
# (OpenTelemetry, built in since 0.142.0) and release notes, the prometheus-client 0.27.0 and OpenTelemetry Python
# 1.46.2 packages, the W3C Trace Context text, the Google SRE workbook (burn rate alerts) and real runs.
# All programs run on the build machine, see tools/python-build/PROD.md.
import os

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, setup, lab
from coreaikit import versus, recap, src
from pykit import chapter, server, local, run, lc, leet, files, leet_items, show, fill, lines, spread

chapter('py-web-observe')
K = Kit()
HERE = os.path.dirname(os.path.abspath(__file__))


def SRC(key):
    return open(os.path.join(HERE, 'src', key + '.py'), encoding='utf-8').read()


for key in ('obs_logs', 'obs_metrics', 'obs_traces', 'obs_sampling', 'slo_burn', 'load_test'):
    K.code(key, SRC(key), long=True)

K.lesson('logs', 'Logs that can answer a question', fill('''
[[src]]
<p>A family writes everything into one notebook on the kitchen table. "Paid." "Called the doctor." "It hurts again." In the evening the father reads it and wants to know who is in pain. Nobody has signed. The next day they agree on a small rule: each line begins with a name. The notebook is not one word longer than needed, and now it answers questions.</p>
<p>A web service writes such a notebook. It is called a <b>log</b>, a list of lines in the order in which things happened. While you develop, you see one request at a time, and any line is good enough. In production a hundred requests run at once in one process, and their lines are mixed. A customer calls and says that his payment failed at 9:14. You find the line "payment failed" at 9:14, and eleven orders it could belong to.</p>
<p>The family can ask around the table who it was. You cannot ask a process that ended last night. What was not written down is gone, and that is the hard part of this topic: you have to think of the question before it is asked.</p>
<h3>Three small changes</h3>
<p>First, <b>one line is one JSON object</b>. A sentence like "order 17 failed for user 4" is made for eyes. A program that has to search it needs a pattern for every sentence. In <code>{"event": "payment failed", "order_id": 17}</code> each fact has a name, and any log system can filter by it. This is called <b>structured logging</b>. The event is always the same text, and what changes stands in fields.</p>
<p>Second, <b>every line carries the id of its request</b>. A middleware makes a random id at the start or takes the one that the proxy has sent in the header <code>X-Request-ID</code>. It gives the same id back in the answer. When a customer sends you the id from the error page, you have his whole story with one search.</p>
<p>Third, <b>secrets never get in</b>. A formatter in a single place replaces fields such as password and card number, because someone will log them one day without thinking.</p>
<h3>Where to keep the id</h3>
<p>You could pass the request id as an argument through every function. Nobody does that for long. A global variable is no solution, because many requests share one process and would overwrite each other. Python has the right tool, a <b>context variable</b> from the module <code>contextvars</code>. It looks like a global variable, and each running task has its own value. When the event loop switches from one request to another, the value switches as well. Functions called with <code>def</code> in the thread pool get a copy too.</p>
<p>The next program sends two orders at the same moment, once with a plain log and once with JSON. Read the first part and try to say which of the two orders failed.</p>
[[prog]]
[[notes]]
<p>In the plain part the lines come in pairs, and nothing says who is who. "payment failed" could belong to either order. In the JSON part the same six events carry the id. The filter for bbb222 leaves three lines, and they tell a story: received, charging, failed because the limit was exceeded. The amount 900 is there, and the card number shows only stars, although the function <code>charge</code> passed it to the logger.</p>
<p>The failure was logged with <code>log.exception</code>. This writes the level ERROR and adds the traceback, which has several lines. In plain text each of them is a separate entry for the log system, and other requests write in between. In JSON it is one field in one line.</p>
<h3>Play with the mixture</h3>
[[viz]]
<p>With one request at a time the poor log was clear, and that is why the problem is invisible on a laptop. With three requests, the line about the failure had three possible owners. With the id one search was enough. The number of lines was the same in all cases.</p>
<h3>Which lines to write</h3>
<p>Write a line when something happened that you may be asked about: an order was accepted, a payment was refused, a partner did not answer. INFO is for normal events, WARNING for something odd that solved itself, ERROR for something that a person should look at. If errors appear that nobody should look at, they are warnings. A log with a thousand harmless errors a day hides the one that matters.</p>
<p>One line at the end of each request with route, status and duration is worth more than ten in the middle. uvicorn writes a similar access log. It has no id and no duration, so many teams switch it off with <code>--no-access-log</code> and write their own.</p>
<p>Write to the standard output and nothing else. No files, no rotation, no network. The platform around the process, for example Docker or Kubernetes, collects the lines and sends them on. Then the process needs no knowledge about the place where the logs live.</p>
<h3>What must never be in a log</h3>
<p>In January 2019 Facebook found, in a routine security review, that some passwords were stored in a readable form in its internal data systems. It said so <a href="https://about.fb.com/news/2019/03/keeping-passwords-secure/" target="_blank" rel="noopener">in March 2019</a> and expected to inform hundreds of millions of users of Facebook Lite. The login itself was built well. The danger is always the second place into which data flows on its way. A log is such a place: it is copied, kept for months and read by many people.</p>
<p>So do not log complete bodies and headers. Log the fields that you have chosen. A list of forbidden names, as in the program, is a second net and not the first, because it does not know the name that a colleague invents tomorrow.</p>
<h3>What logging costs</h3>
<p>A line costs some microseconds and a few hundred bytes. With 500 requests per second and 5 lines of 300 bytes each, that makes 750 KB per second or 65 GB a day. Log systems charge by volume, and the bill can be larger than the one for the servers. The answer is not fewer facts but fewer lines: one rich line per request, and DEBUG switched off.</p>
<p>Writing also blocks for a moment. Normally that is no problem. If the output is slow, the module <code>logging.handlers</code> has a QueueHandler, which only puts the line into a queue and lets a thread write.</p>
<p>A common wrong belief is that more logging gives more insight. A log answers "what happened to this one request". It is a poor tool for "how many requests were slow today", since you would have to read everything to count it. For that there is something far cheaper, and it comes next.</p>
<p>Sign every line with the id of its request, give each fact a name, and choose what goes in.</p>
''', src=src('FastAPI 0.168.4 documentation, the Python documentation of logging and contextvars, prometheus-client 0.27.0, OpenTelemetry for Python 1.46.2, the W3C recommendation Trace Context, and the Google SRE workbook. The basics of the logging module are in an earlier chapter of this subject. The System Design subject has a chapter about observability in general. You can read it, but you do not need it here.'),
    prog=local('obs_logs', 'It calls the app without a network, as in chapter 1.3, so that both runs are always the same.'),
    notes=lines(SRC('obs_logs'), [
        ('contextvars.ContextVar("request_id"', 'Looks global, and has its own value in every running request.'),
        ('"***" if name in SECRET else value', 'The second net against secrets. The first is not to log them.'),
        ('if given.isalnum() and len(given) <= 40', 'The header comes from outside. Without this check somebody could write whole false lines into your log.'),
        ('token = request_id.set(rid)', 'From here on every log line of this request can read the id.'),
        ('message["headers"].append((b"x-request-id"', 'The client gets the id too, and can quote it when he calls.'),
        ('log.exception("payment failed"', 'Level ERROR plus the traceback of the current exception.')]),
    viz=viz('pylogfilter')),
    kw=['structured logging', 'JSON logs', 'request id', 'X-Request-ID', 'contextvars', 'ContextVar', 'log level', 'traceback', 'redaction', 'access log', 'stdout'])

K.lesson('metrics', 'Metrics: count everything, store almost nothing', fill('''
<p>A lifeguard at a lake has a small counter in his hand and presses it for each person who goes into the water. In the evening he writes down one number. He does not know who came, and he does not need to. If the number is three times as high as usual at noon, he calls a colleague. A list with the names of all swimmers would be more exact, and he would still be writing when somebody drowns.</p>
<p>A <b>metric</b> is such a number, taken again and again over time. A log keeps each event. A metric only keeps the count. A million requests change one number a million times, and the memory for it stays the same. So metrics can be cheap, quick and complete at once, and alarms are built on them.</p>
<p>The lifeguard loses something, of course. From his number alone he can never find out who the swimmer was. Metrics tell you that something is wrong and roughly where. Logs and traces tell you what.</p>
<h3>Three kinds of number</h3>
<p>A <b>counter</b> only goes up: finished requests, failed payments. From the difference between two moments you get a rate. A <b>gauge</b> goes up and down: requests in progress, connections in use, jobs in the queue. A <b>histogram</b> is for times and sizes. It has a row of <b>buckets</b>, each with an upper limit, and counts how many values are below each limit.</p>
<p>Each metric can have <b>labels</b>, pairs of name and value such as route and status. Every combination is a number of its own, called a <b>series</b>. With labels you can ask for the errors of one route.</p>
<h3>Who collects them</h3>
<p>The widely used tool is <b>Prometheus</b>. Your service has an address <code>/metrics</code> that shows all numbers as text. Prometheus calls it every 15 seconds or so and stores the values with the time. The service sends nothing and does not know who is reading. If Prometheus is down, the service does not notice.</p>
<p>The program measures a small app with a middleware, and then prints a part of what Prometheus would read. In the second half it writes 10,000 times into a histogram. One in fifty of these requests is very slow, as with a query that sometimes misses an index.</p>
[[prog]]
[[notes]]
<p>The counters read like a sentence. The books route answered 40 times with 200 and 10 times with 404. The attempt to reach <code>/wp-login.php</code>, which every server on the internet receives daily, is counted under "not found". The histogram line with <code>le="0.01"</code> says that 10 requests took at most 10 ms. Those are the 404 answers, since the good ones wait 15 ms. <code>+Inf</code> means without a limit, so it is the number of all.</p>
<h3>The mean is a liar</h3>
<p>Now look at the search. The mean is 55 ms. That sounds healthy, and no single request took 55 ms. Half of them needed 20 ms or less, and one in fifty needed more than a second. The mean mixes both worlds into a number that describes neither.</p>
<p>A <b>percentile</b> is more honest. p95 is the time within which 95 of 100 requests are done, here 24 ms. p99 is 1,703 ms, and there the slow query becomes visible. 1 in 100 sounds rare. But a page that makes 20 such calls meets at least one of them with a chance of about 18 percent, and your best customers make the most calls.</p>
<h3>How a percentile comes out of buckets</h3>
<p>The histogram has not stored a single time, only counters. Prometheus finds the bucket in which the wanted request lies and assumes that the values are spread evenly inside it. So it got 1,796 ms where 1,703 was right. In the animation you can do this by hand.</p>
[[viz]]
<p>With limits at 100 and 1,000 the estimate for p95 was far from the real value, because the bucket was so wide. The quality comes from where you put the limits. Put several of them close to the time that you have promised, and few elsewhere.</p>
<p>There is a second reason for buckets. Counters from ten processes can be added up, and the percentile of the sum is right. The p99 values of ten processes cannot be averaged. The result would mean nothing at all.</p>
<h3>The label that costs a fortune</h3>
<p>The last two lines of the output are a warning. With the route as a label there are 220 series for 20 routes. Add the user id, and 50,000 users make 11 million out of them. Each series needs memory in Prometheus and in your process. This is called a <b>cardinality</b> explosion, and it is the usual way in which teams break their monitoring.</p>
<p>The rule is simple. A label may only have values that you could write on a sheet of paper: method, route, status, name of the partner. Never an id, an e-mail address or a full path. This is why the middleware takes the template <code>/books/{book_id}</code> and not the address. And everything unknown goes under one name, otherwise any stranger who calls random addresses creates new series.</p>
<h3>What to measure first</h3>
<p>For each route three numbers: how many requests, how many errors, and the histogram of the time. For everything that can become full, such as the connection pool, the thread pool, the queue, the disk: how much is in use and how much waits. With these you find most problems, and it is less than one page of a dashboard.</p>
<p>Two traps belong to Python. With several uvicorn workers each process has its own counters, and Prometheus reaches a different one at each visit, so the numbers jump. The package prometheus-client has a multiprocess mode for this, with files in a shared folder. Simpler is one process per container, which chapter 2.3 recommends anyway. The other trap: <code>/metrics</code> tells strangers a lot about your business. Do not let the outer proxy pass it on.</p>
<p>People often look at the processor load first, because every tool shows it. Users do not feel the load. A server at 90 percent that answers in 30 ms is well used, and one at 5 percent that waits for a lock is down. Measure first what the user feels, and use the rest to explain it.</p>
<p>Count events, put times into buckets, keep the labels few, and look at p99 before you believe the mean.</p>
''', prog=local('obs_metrics', 'The numbers in the second half come from a random generator with a fixed start, so they are the same each time.'),
    notes=lines(SRC('obs_metrics'), [
        ('["method", "route", "status"]', 'Three labels with few values each.'),
        ('buckets=(0.01, 0.025', 'The limits in seconds. Choose them around the times that you care about.'),
        ('status = 500', 'If the endpoint raises, no response comes back, and it is still counted.'),
        ('name = route.path if route else "not found"', 'The template of the route. All unknown addresses share one name.'),
        ('SECONDS.labels(name).observe(', 'Finds the bucket and adds one. The time itself is not kept.'),
        ('return low + (upper - low)', 'A straight line inside the bucket. This is the estimate.')]),
    viz=viz('pybuckets')),
    kw=['metrics', 'Prometheus', 'counter', 'gauge', 'histogram', 'bucket', 'label', 'cardinality', 'percentile', 'p99', 'mean', '/metrics', 'prometheus-client'])

K.lesson('traces', 'Traces: where did the time go', fill('''
<p>A parcel took nine days. The sender says that it left on the first day, and the driver says that he was quick. On the box is a row of stamps: arrived at the depot in the north on day one, left on day seven. One look, and nobody has to argue any more. The stamps show a story that no single person knew.</p>
<p>A request goes through many hands as well. Your endpoint, three queries, another service, its own database. The user says that it was slow, and each part says that it was not. The metrics show p99 at 1.7 seconds for the route, but not what those seconds consist of. A <b>trace</b> is the row of stamps of one request. Each piece of work in it is a <b>span</b>: a name, a start, an end, and a note of the span inside which it ran.</p>
<p>The stamps on a box are always complete, because the box carries them. In software somebody has to hand them over at every border. If one service does not, the trace breaks there.</p>
<h3>The shape shows the mistake</h3>
<p>Spans are drawn as bars below each other, a picture that is called a waterfall. After a few of them you recognise the mistakes by their shape. Try the three ways of writing the same endpoint.</p>
[[viz]]
<p>A staircase of many short bars with the same name is N + 1, which you met in chapter 1.2. Each step was quick, so no list of slow queries would have named it. One long bar with nothing inside is a place where nobody measures, or real computing in Python. Two bars one after the other that do not need each other are a chance for <code>asyncio.gather</code>. And a gap without any bar is time in which the request waited, often for a connection from the pool or for the event loop.</p>
<h3>A trace in FastAPI</h3>
<p><b>OpenTelemetry</b> is the common standard for this, with libraries for all large languages. FastAPI has support for it built in since version 0.142.0. Every request gets a span with the name of the route, without a line of code from you. As long as nobody is configured to receive the spans, they cost nearly nothing and go nowhere.</p>
<p>For the calls that leave your app, there are small packages called instrumentations. One for httpx makes a span for each outgoing request, one for SQLAlchemy makes a span for each statement. And for your own steps you write <code>with tracer.start_as_current_span("make the page")</code>.</p>
<p>The program has two services, a shop and a price service, and a PostgreSQL with three books. The shop makes the mistake with the loop on purpose. The finished spans are collected in memory and printed as a tree.</p>
[[prog]]
[[notes]]
<p>Read the tree from the top. The page of the author is slow. Under it is a connect, which means taking a connection from the pool. Then one SELECT for the ids and three SELECT for the titles, with the same text. There is the staircase, and it would have thirty steps with thirty books. All of them were quick. The slow part is the GET to the price service, and inside it is the span of that service itself. So the time was lost there and not on the way.</p>
<p>The statements show <code>$1</code> and not the value. That is intended. Values can be personal data, and a trace is read by many people, just like a log.</p>
<h3>How the second service knew</h3>
<p>The last three lines explain the bond. The httpx instrumentation added a header named <code>traceparent</code> to the request. It has four parts: a version, the id of the trace with 32 characters, the id of the calling span with 16, and flags. The price service read it and made its own span a child of that one. This format is a standard of the W3C, so a Java service and a Python service understand each other.</p>
<p>The same must happen at every border that is not HTTP. If your endpoint puts a job into a queue, put the header into the job, and let the worker continue with it. The instrumentation for Celery does that by itself. A job of your own in a table needs one more column.</p>
<h3>Where the spans go</h3>
<p>In production the spans leave the process through an exporter, in a format called OTLP. Usually they go to a <b>collector</b>, a small program next to your service that takes spans, metrics and logs, and passes them on to the system of your choice. If you change the vendor, you change the collector and not your code.</p>
[[env]]
<p>With these settings and <code>fastapi[standard]</code> no code is needed. The first line matters. Since 0.143.0 FastAPI sets up exporters only when it is asked to. The variables with OTEL in front are the same for all languages.</p>
<p>The export must happen in the background. The <code>BatchSpanProcessor</code> collects spans and sends them in groups from a thread. If the collector is away, spans are dropped and the service goes on. The SimpleSpanProcessor from our program sends each span at once and holds up the request, so it is for tests only.</p>
<h3>What a trace costs</h3>
<p>Each span takes some microseconds and about a kilobyte of data on its way. A request with 30 spans and 500 requests per second gives 15,000 spans per second. Nobody keeps all of that. How to choose is the next lesson.</p>
<p>Instrument the borders first: incoming requests, the database, outgoing calls, the cache. A span around each small function makes the picture unreadable and slows the code down.</p>
<p>A usual mistake is to think that tracing is only for companies with a hundred services. A single FastAPI app with a database already has a network, a pool and a loop in it. The staircase above was in one service, and the trace shows it in ten seconds.</p>
<p>Metrics say which route is slow. A trace of one slow request says why.</p>
''', viz=viz('pywaterfall'),
    prog=server('obs_traces', 'Two FastAPI apps run in one process and call each other through httpx. The database is real.', needs=('pg',)),
    notes=lines(SRC('obs_traces'), [
        ('p.add_span_processor(SimpleSpanProcessor(spans))', 'Every finished span goes into a list in memory. Good for tests and for this page.'),
        ('traceparent: str = Header(default="none")', 'Only to show the header. FastAPI reads it by itself.'),
        ('"operation_spans": False', 'Without this, FastAPI also adds spans for the dependencies and for turning the answer into JSON.'),
        ('HTTPXClientInstrumentor.instrument_client(', 'From now on each call of this client makes a span and sends the header along.'),
        ('SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine', 'An async engine has a normal engine inside, and that is the one to give.'),
        ('for i in ids]', 'The mistake: one query for each book.'),
        ('tracer.start_as_current_span("make the page")', 'A span of our own, with an attribute.')]),
    env=show('environment of the service', '''FASTAPI_OTEL_AUTO_CONFIGURE=true
OTEL_SERVICE_NAME=bookshop
OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318
OTEL_TRACES_SAMPLER=parentbased_traceidratio
OTEL_TRACES_SAMPLER_ARG=0.1''', {1: 'FastAPI adds the exporters itself.', 2: 'The name under which you find the service.', 3: 'The collector next to it. 4318 is the usual port for OTLP over HTTP.', 5: 'Keep one trace in ten, decided at the start.'}, lang='shell')),
    kw=['trace', 'span', 'OpenTelemetry', 'traceparent', 'W3C Trace Context', 'waterfall', 'instrumentation', 'collector', 'OTLP', 'BatchSpanProcessor', 'N + 1', 'FASTAPI_OTEL_AUTO_CONFIGURE'])

K.lesson('together', 'One question, three tools, and what to keep', fill('''
<p>A doctor does not take a scan of every visitor. She measures the temperature first, which takes seconds. If it is high, she asks questions. Only when there is a reason she orders the expensive picture. All three belong together, and the skill is to go from the cheap to the exact in the right order.</p>
<p>Metrics are the thermometer. Traces are the picture. Logs are the notes of what was said. Many teams buy all three and use each alone. Somebody sees a peak in a graph, opens the log system in another window, types the time, and reads ten thousand lines. What is missing is the bridge from one to the next.</p>
<h3>The bridge is an id</h3>
<p>Every trace has an id, and it can stand in each log line in the place of our own request id. With OpenTelemetry you get it from <code>trace.get_current_span().get_span_context().trace_id</code> in the formatter. Written with <code>format(trace_id, "032x")</code> it is the text that the trace system knows. Then one click leads from a log line to the picture, and from the picture to all lines of that request, over all services.</p>
<p>From a metric to a trace there is a bridge too. A histogram can store one trace id for each bucket, as an example of a request that landed there. It is called an <b>exemplar</b>. You see the tall bar at two seconds, click on the dot in it, and look at a request that really took two seconds.</p>
[[order]]
<h3>A slow Tuesday, step by step</h3>
<p>At 10:05 the alarm says that p99 of the page <code>/authors</code> is 2 s instead of 100 ms. The graph shows that it began at 10:02 and that other routes are fine, so it is not the whole server. You open an example from the slow bucket. The waterfall shows a long gap before the first query, and then everything is quick. A gap before a query means that the request waited for a connection from the pool. The gauge of the pool confirms it: all connections are in use since 10:02. The question is now who holds them. You look for traces that hold a connection for long and find a report that a colleague started at 10:01. That took six minutes, and no line of code was read.</p>
<p>Without the trace the first idea would have been a slow query, because it usually is one. You would have looked at the query for an hour, and it was innocent.</p>
<h3>Which traces to keep</h3>
<p>You cannot keep all traces, and that is fine, because most of them look the same. The question is which ones to throw away. The simplest rule throws dice at the start: keep one in a hundred. All services come to the same decision, because it is computed from the trace id. This is called <b>head sampling</b>. The other way, <b>tail sampling</b>, waits until the trace is complete, looks at it, and then decides.</p>
<p>The program compares both for 100,000 requests, with few errors and few slow ones. How many of the 43 errors will be left after keeping one in a hundred?</p>
[[prog]]
<p>None. Of 43 errors the first rule kept not a single one, and 3 of the 203 slow requests. It kept 1,024 healthy ones that nobody will ever open. The second rule kept all errors and all slow requests and stored only about 240 traces more. The two cost nearly the same and are worth something very different.</p>
<p>Tail sampling has a price elsewhere. Somebody has to hold all spans of a trace in memory until it is over, and all spans of one trace have to arrive at the same collector. So the service sends everything over the local network, and the collector decides. For a small service there is an easier path: keep everything as long as it is affordable. With 10 requests per second it is.</p>
<h3>Errors deserve their own place</h3>
<p>An exception that nobody expected should appear in a list with its traceback, the number of times and the first time it was seen. Tools for error tracking do this. They group equal errors, so a thousand failures become one entry with the number 1,000. FastAPI writes unhandled exceptions as OpenTelemetry logs that are bound to the trace, and it does so even if the trace was not kept.</p>
<p>The message of an exception can contain data of the user, for example the full SQL with its values. Decide what is taken out before it leaves your system.</p>
<h3>How long to keep what</h3>
<p>Metrics are small, so keep them for a year and compare December with December. Logs are often kept for 30 days, traces for a week. If logs have personal data, the law sets a limit as well. Write these numbers down, since nobody remembers them later and the bill grows silently.</p>
<h3>The cost of watching</h3>
<p>All this is code that runs in every request. Together it should stay below a few percent of the time. Measure it once with everything on and once with everything off, with the load test from the last lesson of this chapter. And the watching must never bring down what it watches: background sending, a limit for each queue, and dropping when it is full. That is the rule for the slow reader from chapter 2.1.</p>
<p>It is a common belief that a good dashboard has many graphs. During a problem nobody can read forty of them. Four on the first page are enough: requests, errors, p99, and how full the scarcest resource is. Everything else belongs one click deeper.</p>
<p>Go from the number to the example and from the example to the lines, with one id that joins all three, and throw away the boring traces, not the interesting ones.</p>
''', order=table(['Question', 'Tool', 'What it costs', 'What it cannot do'], [
        ['Is something wrong, since when, where', 'metrics', 'very little, the same for any traffic', 'show a single request'],
        ['What took the time in this request', 'traces', 'much, so only a part is kept', 'count reliably'],
        ['What exactly happened, with which data', 'logs', 'grows with the traffic', 'show how things belong together over time']]),
    prog=run('obs_sampling')),
    kw=['trace id', 'exemplar', 'sampling', 'head sampling', 'tail sampling', 'error tracking', 'dashboard', 'retention', 'collector', 'correlation'])

K.lesson('slo', 'When to wake somebody: goals and budgets', fill('''
<p>A smoke detector over the stove beeps each time you fry an onion. After two weeks somebody takes out the battery. The detector worked perfectly. It reported every bit of smoke. It is worthless now, because the family has learned that the noise means nothing.</p>
<p>Alarms for services die in the same way. Somebody sets a limit for the processor, another for the memory, a third for each error in the log. The phone rings forty times a week, and thirty nine times nothing has to be done. The fortieth is the one that people sleep through. A good alarm has to say: users are being hurt now, and if you do nothing, it will become serious.</p>
<p>A fire is either there or not. A service nearly always has a few errors, and that is the difference which makes this lesson necessary. We need a way to say how many are too many.</p>
<h3>From a wish to a number</h3>
<p>First choose something that the user feels and that can be counted as good or bad. For example: the share of requests that are answered without a 5xx status and within 300 ms. This is the <b>indicator</b>, in short SLI. Then choose how high this share should be, over 30 days: 99.9 percent. This is the <b>objective</b>, in short SLO. If you also promise a customer money in case you miss it, it becomes an agreement, an SLA, and that one should be lower than what you aim for.</p>
<p>99.9 percent sounds like nearly everything. The rest is what counts. With 4.32 million requests in a month, 4,320 may fail. This is the <b>error budget</b>. It is a permission: you may use it for risky deploys, for a move of the database, for bad luck. If it is full at the end of the month, you were perhaps too careful.</p>
<h3>Why not 100 percent</h3>
<p>Each additional nine costs about ten times as much. And the user cannot see it. His phone, his WLAN and his provider together fail more often than one time in a thousand. For a payment you choose a higher goal than for the list of recommendations. Different routes may have different goals.</p>
[[viz]]
<p>With 4 failures in 10,000 requests, less than half of the budget was used in a quiet month. One bad day with 1 percent cost a third of the whole month, although 99 of 100 requests worked on that day. A small permanent leak of 15 in 10,000 used the budget up on day 21, without a single day that looked bad. Such leaks do not show in any alarm that looks at one minute.</p>
<h3>Ask how fast the budget burns</h3>
<p>A limit like "more than 5 percent errors" is blind on two sides. It rings for one bad minute that nobody will remember, and it is silent when 4 percent fail for days. A better question is how fast the budget is being used. The <b>burn rate</b> is the share of errors divided by the share that is allowed. At 1 the budget lasts exactly for the 30 days. At 10 it lasts for three.</p>
<p>The workbook of Google&#39;s engineers for reliability suggests to wake somebody when the rate is above 14.4 over the last hour, since that uses up 2 percent of the budget of the month in this single hour. A second, short window of five minutes has to agree. It makes the alarm stop soon after the problem is over. For slower leaks a second rule with a rate of 6 over six hours is used, and for very slow ones a ticket for the next working day.</p>
<p>The next program runs both kinds of alarm over three situations. Look at the middle one before you read on.</p>
[[prog]]
<p>In the first case one minute was bad. The simple alarm rang and the burn rate stayed silent, and the burn rate was right, since 8 failures are 0.2 percent of the budget. In the second case 4 percent failed for three hours. The simple alarm never rang, because its limit was 5. The other one rang at minute 82, that is 22 minutes after the beginning. 720 people had an error and one sixth of the month was gone. In the third case everything failed, and both reacted within a minute.</p>
<p>The rate also tells you how quickly you have to act. In the last case nearly half of the budget of the month was gone after 20 minutes.</p>
<h3>Small services need care</h3>
<p>With 100 requests a day, one failure is 1 percent, and the burn rate is 10. The method needs numbers. For a quiet service look at a longer window, or send an artificial request every minute that does what a user does. Such a robot is called a synthetic check. It also finds what your own metrics can never show: that the server cannot be reached at all.</p>
<h3>What belongs to an alarm</h3>
<p>Each alarm needs a link to the graph and a short text that says what it means, what to look at first, and how to help quickly, for example by going back to the last version. This text is called a runbook. If the honest instruction is "wait, it usually goes away", delete the alarm.</p>
<p>Causes such as a full disk or a certificate that ends soon also deserve a warning, but with days in advance and in the morning, not at night.</p>
<h3>What a budget is not</h3>
<p>It is not a tool to judge people. If a team is blamed for each percent, it will count fewer things as errors. And the number is only as good as the indicator. A service that answers 200 with an empty list because the database is away looks perfect.</p>
<p>Many believe that alarms should be set as sensitively as possible to miss nothing. The family with the stove shows where that leads. An alarm is as good as the readiness of people to get up for it.</p>
<p>Say what good means, allow a number of failures, and ring when they come faster than you can afford.</p>
''', viz=viz('pybudget'), prog=run('slo_burn')),
    kw=['SLI', 'SLO', 'SLA', 'error budget', 'burn rate', 'alert', 'runbook', 'synthetic check', 'false alarm', '14.4', 'availability'])

K.lesson('load', 'Load tests that tell the truth', fill('''
<p>A new bridge is tested before it is opened. Trucks full of sand drive onto it, first two, then ten, then thirty, and engineers read their instruments. They want to know two things. Does it hold what the plan says, and how does it behave when it becomes too much. A bridge that bends early and visibly is safer than one that looks perfect up to the last kilo.</p>
<p>A <b>load test</b> does this for a service. A program sends many requests and you watch the times. The bridge has it easier, since a truck stands still and has a weight. Requests come and go, and the way in which you send them decides what you will see. Two honest programmers can test the same server and get opposite results.</p>
<h3>Two ways to send</h3>
<p>In the first way you have a number of artificial users. Each sends a request, waits for the answer, and sends the next one. This is a <b>closed</b> test. In the second way requests start at a fixed rate, for example 40 in each second, whatever happens to the earlier ones. This is an <b>open</b> test.</p>
<p>The difference shows when the server becomes slow. In a closed test the users wait, so they send less. The test is polite and takes the load away at the very moment when it becomes interesting. Real visitors are not polite. They do not know about each other, and new ones come all the time.</p>
<h3>Find the edge, then freeze the server</h3>
<p>The endpoint in the program can work on four requests at a time, as with a pool of four connections, and each needs 50 ms. So one place serves 20 per second and all four serve 80. This is Little&#39;s law, which you used in chapter 1.4 for the workers. First we send four different rates. Then the server is frozen for one second in the middle of the test, as with a table lock, and we compare both ways of measuring.</p>
[[prog]]
[[notes]]
<p>At 20, 60 and 76 requests per second nothing happens. All are done in 50 ms. At 120 half of them need 1.5 s or more, and the slowest about 2.5 s. There is no gentle slope. Below the limit the line is empty, above it the line grows for as long as the test runs. If the test had taken ten seconds, the last ones would have waited five.</p>
<p>Our requests arrived evenly, like a clock. Real ones come in small crowds, and then the times begin to grow at 60 or 70 percent of the limit. That is why you should not plan to run at 95 percent.</p>
<p>In the second part the server stood still for one second. The four users in a loop report 4 slow requests, and 95 of 100 were done in 50 ms. The report looks fine. With arrivals at a fixed rate about 70 requests were slow, and 95 of 100 needed up to a second. It was the same server and the same second. In the closed test each user was caught once and then sent nothing, and the 36 or more requests that real people would have sent in this second do not appear in any table.</p>
<p>This error has a name, <b>coordinated omission</b>: the test and the server agree silently to leave out the bad moments. Look at one detail in the program. The time is measured from the moment when the request was planned, not from when it was sent.</p>
<h3>Tools</h3>
<p>For real tests use a tool that knows the open way. k6 has the executor <code>constant-arrival-rate</code>, and this site has a whole subject about it. wrk2 and vegeta send at a fixed rate as well. Locust is written in Python and is closed by default, with users that wait between their steps. Our small program is good for learning and for a quick look. At some thousand requests per second Python itself becomes the limit, and you would measure the test and not the server.</p>
<h3>How to do it properly</h3>
<p>Write the question down first: does the service hold 60 per second with p99 below 300 ms on one container. Take a copy of the real system with the real amount of data, because a table with a hundred rows is always fast. Warm it up. Raise the rate in steps, and stay on each for some minutes. Stop when p99 leaves the goal. The step before is your limit.</p>
<p>During the test look at your own metrics from this chapter. The purpose is not only the number but the name of what broke first. If the pool is full while the processor sleeps, more processor does not help. After each change to the code repeat the same test, and change one thing at a time.</p>
<p>Never test other people&#39;s servers, and tell your own colleagues first. A load test against a payment partner looks like an attack to them, and it is a breach of contract. Replace partners with a stand-in that answers with a realistic delay.</p>
<h3>What a load test costs, and what it cannot say</h3>
<p>It needs a second environment, time, and data without real names in it. A test with 100 equal requests also flatters the caches: the same book is asked for again and again. Mix the addresses as the access log shows them.</p>
<p>And it does not tell the future. It says how this version with this data behaved today. Its best use is a short run in the CI every night that compares today with yesterday. Then you notice that a change has cost 20 percent, on the day it was made.</p>
<p>A frequent wrong sentence is "it holds 1,000 users". Users who read a page for a minute send little, and users in a loop without a pause send as fast as they can. Say it in requests per second, together with p99, or do not say it.</p>
<p>Let the requests come at their own rate, measure from the planned start, and read the name of the thing that breaks first.</p>
''', prog=server('load_test', 'It puts real load on a small server on your own machine for about half a minute.', needs=('http',)),
    notes=lines(SRC('load_test'), [
        ('pool = asyncio.Semaphore(4)', 'Only four at a time get in, all others wait in a line.'),
        ('start = planned or time.perf_counter()', 'The honest clock begins when the request should have started.'),
        ('planned = begin + i / rate', 'The time table of the arrivals. It does not look at the server.'),
        ('while time.perf_counter() < end:', 'A user in a loop. While he waits, he sends nothing.'),
        ('call_later(seconds, frozen.set)', 'After one second the server goes on.')])),
    kw=['load test', 'open model', 'closed model', 'coordinated omission', 'throughput', 'k6', 'Locust', 'requests per second', 'saturation', 'capacity', 'warm up'])

lc(1093, 'Statistics from a Large Sample', 'statistics-from-a-large-sample', 'm', 'Work with counters instead of values', 'The sample is given as counts per value, exactly like a histogram. Walk through the counters until you have passed the middle, as you did for a percentile.', r"""
def sampleStats(count):
    n = sum(count)
    values = [i for i, c in enumerate(count) if c]
    mean = sum(i * c for i, c in enumerate(count)) / n
    mode = max(range(len(count)), key=lambda i: count[i])

    def kth(k):
        seen = 0
        for i, c in enumerate(count):
            seen += c
            if seen >= k:
                return i

    median = (kth((n + 1) // 2) + kth(n // 2 + 1)) / 2
    return [float(values[0]), float(values[-1]), mean, median, float(mode)]
""", [('sampleStats([0, 1, 3, 4] + [0] * 252)', [1.0, 3.0, 2.375, 2.5, 3.0]), ('sampleStats([0, 4, 3, 2, 2] + [0] * 251)', [1.0, 4.0, 2.1818181818181817, 2.0, 1.0])])
lc(1491, 'Average Salary Excluding the Minimum and Maximum Salary', 'average-salary-excluding-the-minimum-and-maximum-salary', 'e', 'Take the extremes out of the mean', 'One very large value pulls the mean away. Leaving out the smallest and the largest gives a fairer picture, which is the first step from the mean to percentiles.', r"""
def average(salary):
    return (sum(salary) - min(salary) - max(salary)) / (len(salary) - 2)
""", [('average([4000, 3000, 1000, 2000])', 2500.0), ('average([1000, 2000, 3000])', 2000.0)])

K.lesson('practice', 'Lab, project files and LeetCode', fill('''
<p>You need nothing but Python for the logs, the metrics and the load test. To see graphs and waterfalls you want a place that receives the data. The image <code>grafana/otel-lgtm</code> puts a collector, Prometheus, a store for logs and one for traces, and Grafana into one container. It is made for learning and not for production.</p>
[[setup]]
<p>Open <code>http://localhost:3000</code> after some requests, choose Explore, and look for the traces of the service bookshop.</p>
[[lab]]
[[leet]]
''', setup=setup('Something that shows your data', [
        ('Every system', 'uv add "fastapi[standard]" prometheus-client opentelemetry-instrumentation-httpx opentelemetry-instrumentation-sqlalchemy'),
        ('Docker', 'Windows and macOS: install Docker Desktop. Linux: install Docker Engine from docs.docker.com for your distribution'),
        ('Start the viewer', 'docker run -p 3000:3000 -p 4317:4317 -p 4318:4318 --rm -ti grafana/otel-lgtm'),
        ('Tell the app where it is (macOS, Linux)', 'export FASTAPI_OTEL_AUTO_CONFIGURE=true OTEL_SERVICE_NAME=bookshop OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318'),
        ('The same in PowerShell on Windows', '$env:FASTAPI_OTEL_AUTO_CONFIGURE="true", and in the same way the other two, each in a line of its own'),
        ('Start the app', 'uv run fastapi run')]),
    lab=lab('make your bookshop visible', '<p>1. Add the middleware with the request id and the JSON formatter. Send ten requests at once and filter the output for one of them. 2. Search your code for a place that logs a whole object, and choose the fields instead. 3. Add the three metrics from the second lesson and open /metrics in the browser. 4. Put a time.sleep(0.3) into an async endpoint, send 20 requests at once, and find the mistake in the metrics alone. 5. Send the traces to the viewer and open a page with a list. Look for a staircase, repair it with selectinload from chapter 1.2, and compare the two pictures. 6. Choose a goal for one route and work out how many failures a week allows. 7. Run load_test.py against your own endpoint. Raise the rate until p99 doubles, and write down what broke first.</p>'),
    leet=leet('<h3>LeetCode practice</h3><p>Two problems about describing many values with a few numbers.</p>')),
    kw=['setup', 'Grafana', 'Docker', 'OTEL_EXPORTER_OTLP_ENDPOINT', 'lab', 'LeetCode'])

K.lesson('recap', 'Chapter summary', fill('''
[[recap]]
[[ladder]]
[[files]]
''', recap=recap([
    'One JSON object per log line, with the id of the request from a context variable. Secrets stay out, and everything goes to the standard output.',
    'Counters, gauges and histograms cost the same for any traffic. Labels only with few values, the route as a template, never an id.',
    'The mean hides the slow ones. Look at p95 and p99, and place the buckets near your promise.',
    'A trace shows one request as bars. A staircase is N + 1, a gap is waiting. The header traceparent joins the services, and FastAPI makes its spans itself.',
    'Go from metric to trace to log with one id. Keep all errors and slow requests, and few of the healthy ones.',
    'Choose a goal and an error budget, and ring when the budget burns fast. An alarm needs a text that says what to do.',
    'Test with a fixed rate of arrivals, measure from the planned start, and find out what breaks first.'],
    'Next: chapter 2.3, how to serve the app with several workers, pack it into a container and replace it while people use it.'),
    ladder=ladder('<p>Write a log line with fields, and read a counter and a histogram on /metrics.</p>',
        '<p>Add request ids, metrics per route and traces to a FastAPI app, and find an N + 1 in a waterfall.</p>',
        '<p>Define a goal for a route, build a burn rate alarm, and find the limit of a service with an open load test.</p>',
        '<p>Take over a service with forty alarms a week and no idea why it is slow on Mondays. Replace the alarms by two that matter, join the three signals, and present the cause with one graph and one trace.</p>', title='What to be able to do at each level'),
    files=files('Three tasks: read a percentile from buckets, find the staircase in a trace, and work out a burn rate.')),
    kw=['summary', 'recap'])

K.quiz('e', 'Two requests run at the same time and one fails. What makes the log useful?', ['Each line carries the id of its request', 'More lines at the level DEBUG', 'A line break after each request', 'Longer sentences'], 0, 'Whose line is it?', 'The lines are mixed, and only an id on each of them lets you filter one story. More lines without an id make the mixture worse.')
K.quiz('e', 'Which kind of metric fits the number of requests that are running at this moment?', ['A gauge', 'A counter', 'A histogram', 'A log line'], 0, 'Can the number go down?', 'A gauge goes up and down. A counter only goes up, so it fits finished requests.')
K.quiz('e', 'What is a span?', ['One piece of work in a trace, with a start and an end', 'The time between two deploys', 'All requests of one user', 'A line in the access log'], 0, 'Think of one bar in the picture.', 'A trace consists of spans. Each has a name, a start, an end and mostly a parent.')
K.quiz('m', 'Where should the request id be kept so that every function can log it?', ['In a context variable', 'In a global variable', 'In a file', 'In the database session'], 0, 'Many requests share one process.', 'Each running request has its own value of a context variable. A global variable would be overwritten by the next request.')
K.quiz('m', 'Mean 55 ms, p95 24 ms, p99 1,703 ms. What is going on?', ['Few requests are very slow and pull the mean up', 'All requests take about 55 ms', 'The measurement is broken, because the mean is above p95', 'Half of the requests are slow'], 0, 'Which requests lie between p95 and the end?', 'A small group of about 2 percent takes more than a second. That is enough to lift the mean above p95, although 95 of 100 are quick.')
K.quiz('m', 'Somebody adds the user id as a label to a histogram. What happens?', ['The number of series explodes, one set for every user', 'The percentiles become more exact', 'Prometheus groups the users automatically', 'Nothing, labels are free'], 0, 'Multiply.', 'Every combination of label values is a series of its own. Look at the last line of the program: 11 million. A user id belongs into the log or the trace.')
K.quiz('m', 'A waterfall shows 40 short bars with the same SELECT, one after the other. What is it?', ['N + 1: a query for each row', 'A slow network', 'Tail sampling', 'A missing index'], 0, 'The shape of a staircase.', 'Each query is quick, but there is one for every row. Load the related rows with one query. An index would make one bar shorter and leave all forty.')
K.quiz('m', 'How does the second service know to which trace its span belongs?', ['From the header traceparent in the request', 'From the clock', 'It asks the collector', 'From the IP address'], 0, 'What was added to the request?', 'The instrumentation of the HTTP client writes trace id and span id into this header, and the receiving side continues with them.')
K.quiz('h', 'Of 100,000 traces 43 have an error. You keep 1 percent, decided by chance at the start. What do you get?', ['Probably none or one of the errors', 'All 43 errors', 'About 1,000 errors', 'Exactly 4 errors'], 0, 'Take 1 percent of 43.', 'The rule does not know which traces will fail. On average 0.43 of the 43 are kept. A decision at the end can keep all of them.')
K.quiz('h', '4 percent of the requests fail for hours, and the alarm for "more than 5 percent" is silent. Which alarm would ring?', ['One on the burn rate of the error budget over an hour', 'One on the processor load', 'One for each single error', 'The same with the limit 6 percent'], 0, 'With a goal of 99.9 percent, how much is allowed?', '4 percent is 40 times the allowed 0.1 percent, so the budget burns 40 times too fast. An alarm for each single error would ring all day, also when all is well.')
K.quiz('h', 'A load test with 4 looping users reports 4 slow requests during a pause of one second. Why does it hide the truth?', ['The users send nothing while they wait', 'Four users are too many', 'The clock is not exact enough', 'The pause was too short'], 0, 'Who sends during the pause?', 'The closed test takes the load away when the server stands. The requests of real visitors in that second were never sent and never counted.')
K.quiz('x', 'Two containers report p99 of 100 ms and 900 ms. What is the p99 of the service?', ['It cannot be computed from these two numbers', '500 ms', '900 ms', '1,000 ms'], 0, 'What would you need from each container?', 'Percentiles cannot be averaged, since you do not know how many requests each had. Add up the buckets of both histograms and compute the percentile from the sum.')

K.calc('e', 'A service gets 300 requests per second and writes 4 log lines of 250 bytes for each. How many KB per second is that? Take 1 KB as 1,000 bytes.', '300', 'Multiply all three.', ['4 &times; 250 = 1,000 bytes per request.', '300 &times; 1,000 = 300,000 bytes.', eq('300 KB per second')], check=300 * 4 * 250 / 1000)
K.calc('e', 'How many GB is that in a day? One GB is 1,000,000 KB. Give one decimal.', '25.9', 'A day has 86,400 seconds.', ['300 &times; 86,400 = 25,920,000 KB.', '25,920,000 / 1,000,000.', eq('25.9 GB')], check=300 * 86400 / 1e6, tol=0.05)
K.calc('e', '98 requests take 20 ms and 2 take 2,000 ms. What is the mean in ms?', '59.6', 'Add everything, then divide by 100.', ['98 &times; 20 = 1,960.', '2 &times; 2,000 = 4,000. Together 5,960.', '5,960 / 100.', eq('59.6 ms')], check=(98 * 20 + 2 * 2000) / 100, tol=0.01)
K.calc('m', 'A histogram has 9 limits. It has the labels route with 30 values and method with 2. Each series set has the limits, +Inf, a sum and a count. How many series are there at most?', '720', 'First for one combination.', ['9 + 1 + 2 = 12 for one combination.', '30 &times; 2 = 60 combinations.', '60 &times; 12.', eq('720')], check=60 * 12)
K.calc('m', 'Up to 100 ms there are 800 of 1,000 requests, up to 200 ms there are 960. What is p90 in ms, with a straight line inside the bucket?', '162.5', 'Which request is it, and how far into the bucket?', ['p90 is request number 900.', '900 &minus; 800 = 100 of the 160 in this bucket: 0.625.', '100 + 0.625 &times; 100.', eq('162.5 ms')], check=100 + 100 * (900 - 800) / (960 - 800), tol=0.01)
K.calc('m', 'A page makes 10 calls, and 1 of 100 calls is slow. In how many percent of the pages is at least one call slow? Give one decimal.', '9.6', 'First the chance that all are quick.', ['One call is quick with 0.99.', 'All ten: 0.99<sup>10</sup> = 0.9044.', '1 &minus; 0.9044 = 0.0956.', eq('9.6 percent')], check=(1 - 0.99 ** 10) * 100, tol=0.05)
K.calc('m', 'The goal is 99.5 percent, with 2,000,000 requests in 30 days. How many may fail?', '10000', '0.5 percent of all.', ['100 &minus; 99.5 = 0.5 percent.', '2,000,000 &times; 0.005.', eq('10,000')], check=2_000_000 * 0.005, tol=0.01)
K.calc('m', 'With this goal 3 percent fail at the moment. What is the burn rate?', '6', 'Divide by what is allowed.', ['Allowed are 0.5 percent.', '3 / 0.5.', eq('6')], check=3 / 0.5)
K.calc('h', 'At a burn rate of 6 from the first day on, after how many days is a budget for 30 days used up?', '5', 'Six times as fast.', ['At a rate of 1 it lasts 30 days.', '30 / 6.', eq('5 days')], check=30 / 6)
K.calc('h', 'An endpoint has 8 places and needs 40 ms for each request. 250 requests per second arrive for 10 s. How many are waiting at the end?', '500', 'First the limit.', ['One place serves 1,000 / 40 = 25 per second, eight serve 200.', '250 &minus; 200 = 50 too many in each second.', '50 &times; 10.', eq('500 requests')], check=(250 - 8 * 1000 / 40) * 10)

K.assign('bucket_quantile', 'e', 'A percentile from buckets',
         'Write <code>quantile(q, limits, counts)</code>. <code>limits</code> are the upper limits of the buckets, growing. <code>counts</code> says how many values fell into each bucket, not added up. Find the bucket in which the value number <code>q * total</code> lies and go through it on a straight line. The first bucket begins at 0. If there are no values, return None. Round the result to 1 decimal.',
         '''def quantile(q, limits, counts):
    return 0.0
''',
         [('quantile(0.5, [10, 20, 40], [2, 6, 2])', 15.0), ('quantile(0.9, [10, 20, 40], [2, 6, 2])', 30.0), ('quantile(0.5, [100], [4])', 50.0), ('quantile(0.99, [1, 2], [0, 0])', None)],
         '''def quantile(q, limits, counts):
    total = sum(counts)
    if total == 0:
        return None
    want, below, low = q * total, 0, 0
    for limit, n in zip(limits, counts):
        if n and below + n >= want:
            return round(low + (limit - low) * (want - below) / n, 1)
        below, low = below + n, limit
''',
         'Keep two things while you walk: how many you have passed, and where the current bucket begins.',
         'For the second call the wanted value is number 9. Eight lie before the last bucket, so you go half of the way from 20 to 40.')
K.assign('find_staircase', 'm', 'Find the staircase in a trace',
         'A trace is a list of spans, each a dict with <code>name</code>, <code>parent</code>, <code>start</code> and <code>end</code>. Write <code>staircases(spans, least=3)</code>. It returns a sorted list of tuples <code>(parent, name, how many)</code> for all spans with the same parent and the same name that occur at least <code>least</code> times and never overlap, so that each begins when the one before is over or later.',
         '''def staircases(spans, least=3):
    return []


def row(name, parent, *times):
    return [{"name": name, "parent": parent, "start": a, "end": b} for a, b in times]
''',
         [('staircases(row("SELECT book", "GET /authors", (0, 2), (2, 4), (5, 7)))', [('GET /authors', 'SELECT book', 3)]),
          ('staircases(row("GET price", "GET /cart", (0, 9), (0, 8), (1, 9)))', []),
          ('staircases(row("SELECT a", "x", (4, 5), (0, 1), (2, 3)) + row("SELECT b", "x", (0, 1), (1, 2)))', [('x', 'SELECT a', 3)]),
          ('staircases(row("SELECT a", "x", (0, 1), (1, 2)) + row("SELECT a", "y", (2, 3)))', [])],
         '''def staircases(spans, least=3):
    groups = {}
    for s in spans:
        groups.setdefault((s["parent"], s["name"]), []).append((s["start"], s["end"]))
    found = []
    for (parent, name), times in groups.items():
        times.sort()
        alone = all(a[1] <= b[0] for a, b in zip(times, times[1:]))
        if len(times) >= least and alone:
            found.append((parent, name, len(times)))
    return sorted(found)


def row(name, parent, *times):
    return [{"name": name, "parent": parent, "start": a, "end": b} for a, b in times]
''',
         'Group by parent and name, sort by start, and compare each with the next one.',
         'The second example has three equal calls that overlap, so they run together with gather and are fine. Tools for tracing find N + 1 with a rule very close to this one.')
K.assign('burn_alarm', 'h', 'An alarm on the burn rate',
         'Write <code>alarm(minutes, goal, limit)</code>. <code>minutes</code> is a list of pairs <code>(requests, failed)</code>, one for each minute. For each minute look at the last 60 minutes and at the last 5, with fewer at the beginning. The burn rate is the share of failed requests divided by <code>1 - goal</code>. Return the number of the first minute, counted from 1, in which both rates are above <code>limit</code>, or None. A window without requests has the rate 0.',
         '''def alarm(minutes, goal, limit):
    return None
''',
         [('alarm([(100, 0)] * 60 + [(100, 4)] * 60, 0.999, 14.4)', 82), ('alarm([(100, 0)] * 60 + [(100, 100)] * 5, 0.999, 14.4)', 61),
          ('alarm([(100, 0)] * 100 + [(100, 8)] + [(100, 0)] * 50, 0.999, 14.4)', None), ('alarm([(0, 0)] * 10, 0.99, 1)', None)],
         '''def alarm(minutes, goal, limit):
    def rate(part):
        total = sum(n for n, _ in part)
        failed = sum(f for _, f in part)
        return failed / total / (1 - goal) if total else 0

    for now in range(1, len(minutes) + 1):
        long = minutes[max(0, now - 60):now]
        short = minutes[max(0, now - 5):now]
        if rate(long) > limit and rate(short) > limit:
            return now
    return None
''',
         'Write a small function for the rate of a slice, and use it twice.',
         'The long window makes sure that it matters, the short one that it is still happening. The first example rings after 22 bad minutes, the second in the first.')

spread(K, 34)

K.must('Logs', 'One JSON object per line on the standard output. The request id lives in a ContextVar and goes back in X-Request-ID. Choose the fields, never log bodies, passwords or tokens.')
K.must('Metrics', 'Counter up only, gauge up and down, histogram with buckets. Labels with few values, route as template. Percentiles come from added buckets and are never averaged.')
K.must('Traces', 'Spans with start, end and parent. traceparent joins services. FastAPI makes request spans itself, httpx and SQLAlchemy need an instrumentation. BatchSpanProcessor, never Simple in production.')
K.must('Sampling', 'Deciding at the start is simple and loses errors. Deciding at the end keeps errors and slow requests and needs a collector with memory.')
K.must('Goals', 'SLI: share of good requests. SLO: how high. Budget = 1 minus SLO. Burn rate = share of errors / budget share. Page at 14.4 over 1 h and 5 min.')
K.must('Load tests', 'Open: fixed arrival rate. Closed: users in a loop, hides pauses (coordinated omission). Limit = places / time per request. State requests per second together with p99.')

T = K.topic(
    slug='py-web-observe', topic='py-web-observe',
    step=(2, 'Stream, observe and ship', 'py-p2', 'Send answers piece by piece with streams, Server-Sent Events and WebSockets, see what a running service does with logs, metrics, traces and load tests, then serve it with several workers in a container and replace it without losing a request.', 'Advanced'),
    title='Observability for Python web services: logs, metrics, traces, load', short='Logs, metrics, traces and load tests', badge='2.2', minutes=130,
    lead='Find out what a running service is doing. You write logs that can be searched, count with metrics, follow one request through two services with OpenTelemetry, set a goal with an alarm that rings at the right time, and learn how a load test can fool you.',
    desc='Observability for FastAPI 0.168 in Python 3.14: structured JSON logs with a request id in contextvars, redaction, Prometheus counters, gauges and histograms with prometheus-client, percentiles from buckets, label cardinality, the built in OpenTelemetry support of FastAPI with httpx and SQLAlchemy spans and traceparent, head and tail sampling, SLO, error budget and burn rate alerts, and open against closed load tests with coordinated omission. All programs were really run.',
    summary='JSON logs with request ids, Prometheus metrics, OpenTelemetry traces across services, sampling, error budgets and honest load tests.',
    keywords=['observability', 'logging', 'Prometheus', 'OpenTelemetry', 'tracing', 'metrics', 'SLO', 'error budget', 'load testing', 'FastAPI'],
    recap='<p>Metrics say that something is wrong, a trace says where, a log line says what. One id joins them, a budget decides when to ring, and an open load test shows the limit.</p>',
    added='2026-12-26', leet=leet_items())
