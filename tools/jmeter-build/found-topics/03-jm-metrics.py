# Foundations 2.1: the numbers that matter. Definitions checked on 2026-12-03 against the Apache JMeter 5.6.3 user
# manual glossary (elapsed time, latency, connect time, median, 90% line, population standard deviation, throughput =
# requests / total time from the start of the first sample to the end of the last), the percentile code in
# org.apache.jorphan.math.StatCalculator (value at rank Math.round(p x n)), bin/reportgenerator.properties (Apdex
# satisfied 500 ms and tolerated 1500 ms by default), the Apdex specification (score = (satisfied + tolerating / 2) /
# total) and Little's law (L = lambda W, John Little, 1961).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene, fx, fxs
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see

chapter('jm-metrics')
K = Kit()

K.code('stats', r'''
# Response times in ms from one HTTP request in a test
times = [120, 95, 110, 130, 105, 3000, 115, 100, 125, 98]
n = len(times)
s = sorted(times)
avg = sum(times) / n

def pct(sorted_list, p):
    # JMeter's Aggregate Report: the value at rank round(p x n), at least rank 1
    k = int(p / 100 * len(sorted_list) + 0.5)
    k = max(1, min(len(sorted_list), k))
    return sorted_list[k - 1]

var = sum((t - avg) ** 2 for t in times) / n        # population variance, like JMeter
print("average:", avg)
print("median :", pct(s, 50), " p90:", pct(s, 90), " p95:", pct(s, 95), " p99:", pct(s, 99))
print("min, max:", s[0], s[-1])
print("std dev:", round(var ** 0.5, 1))
''')

K.code('tput', r'''
# Throughput the JMeter way: requests divided by the time from the first start to the last end
samples = [  # (start time in ms, elapsed ms)
    (0, 200), (100, 250), (400, 180), (900, 300), (1500, 220), (2100, 260),
]
first_start = min(s for s, e in samples)
last_end = max(s + e for s, e in samples)
seconds = (last_end - first_start) / 1000
print("requests:", len(samples))
print("window  :", seconds, "s")
print("throughput:", round(len(samples) / seconds, 2), "per second")
''')

K.code('apdex', r'''
# Apdex with JMeter's default thresholds: satisfied <= 500 ms, tolerating <= 1500 ms, the rest frustrated
times = [120, 300, 450, 700, 900, 1200, 1600, 2500, 400, 350]
T, F = 500, 1500
sat = sum(t <= T for t in times)
tol = sum(T < t <= F for t in times)
fru = len(times) - sat - tol
apdex = (sat + tol / 2) / len(times)
print("satisfied", sat, "tolerating", tol, "frustrated", fru)
print("Apdex =", apdex)
''')

K.code('little', r'''
# Little's law for load tests: users N = throughput X x (response time R + think time Z)
def users_needed(x_per_s, r_s, z_s):
    return x_per_s * (r_s + z_s)

print("50 req/s, R 0.5 s, Z 4.5 s ->", users_needed(50, 0.5, 4.5), "users")
print("50 req/s, R 0.5 s, Z 0 s   ->", users_needed(50, 0.5, 0), "users")
# and the other way round: what throughput will 100 users give?
print("100 users, R 0.5 s, Z 4.5 s ->", 100 / (0.5 + 4.5), "req/s")
''')

K.lesson('time', 'Response time, latency and connect time', f'''
{talk('JMeter records three times for every request. Elapsed time, the one usually called response time, runs from just before the request is sent to just after the last byte of the answer arrives. Latency runs from the same start to the first byte of the answer, so it shows how long the server thought before it started talking. Connect time is the time to open the connection, including the TLS handshake for HTTPS. JMeter does not draw pages or run JavaScript, so its elapsed time is the time on the wire, not what a browser shows on screen. Browser tools such as Lighthouse measure the screen side.')}
{wwh('Elapsed (response) time is send to last byte. Latency is send to first byte. Connect time is the time to open the connection.',
     'Splitting the time tells you where it goes: a long connect time points at the network or TLS, a long latency at the server, a big gap between latency and elapsed at a large or slow download.',
     'JMeter writes elapsed, Latency and Connect for every sample in the results file, and listeners and the HTML report summarise them.')}
{table(['Number', 'From', 'To', 'Points at'], [
    ['Connect time', 'Start of connecting', 'Connection open, TLS done', 'Network distance, TLS, a full connection pool'],
    ['Latency', 'Just before sending', 'First byte of the answer', 'Server thinking time plus network'],
    ['Elapsed (response time)', 'Just before sending', 'Last byte of the answer', 'Everything the client waits for']])}
{note('Connect time is part of latency, and latency is part of elapsed time. They are not three separate pieces you can add up.', 'warn')}
''', kw=['elapsed time', 'response time', 'latency', 'time to first byte', 'connect time', 'TLS handshake'])

K.lesson('pct', 'Average, median and percentiles', f'''
{talk('An average is easy but it lies. If nine requests take about 100 milliseconds and one takes 3 seconds, the average is around 400 milliseconds, which nobody actually saw. The median is the middle value when you sort them: half the requests were faster. The 90th percentile, written p90 or the 90 percent line, is the value that 90 percent of requests were at or below. Teams write targets with percentiles, for example 95 percent of checkout requests under 1 second. JMeter’s Aggregate Report sorts the times and takes the value at rank p times n, rounded. The HTML dashboard computes percentiles with a slightly different method, so the two can differ by a little.')}
{viz('jmpct')}
{run('stats')}
{fxs(fx('Percentile in the Aggregate Report', 'value at rank round(p &times; n) of the sorted times', 'p is 0.90 for p90, n is the number of samples, rank at least 1', key=True),
     fx('Standard deviation (population)', '&sigma; = &radic;( &Sigma;(t &minus; mean)&sup2; / n )', 'JMeter divides by n, like STDEVP in spreadsheets'))}
''', kw=['average', 'median', 'percentile', 'p90', 'p95', 'p99', '90 percent line', 'standard deviation', 'tail latency'])

K.lesson('tput', 'Throughput, errors and bytes', f'''
{talk('Throughput is the number of requests finished per unit of time, usually per second. JMeter counts the time from the start of the first sample to the end of the last sample, including gaps between them, because that is the load the server really felt. Error percent is failed samples divided by all samples. A sample fails if the server answered with an error code like 500, if the connection failed, or if an assertion you added said the answer was wrong. Received and sent kilobytes per second show the network load, which matters for big pages and downloads.')}
{run('tput')}
{fxs(fx('Throughput', 'X = requests &divide; (end of last sample &minus; start of first sample)', 'requests per second', key=True),
     fx('Error percent', 'errors &divide; samples &times; 100', 'a sample fails on an error code, a connection failure or a failed assertion'))}
{scene('a toll plaza', '<p>Throughput is how many cars pass the toll plaza per minute. Response time is how long one car spends from joining the queue to driving away. On a quiet morning both look good. At the festival rush, throughput stops rising because every booth is busy, and each car’s time shoots up because of the queue. A load test finds that point before the festival.</p>')}
''', kw=['throughput', 'requests per second', 'error rate', 'error percent', 'KB per second', 'bandwidth'])

K.lesson('apdex', 'Apdex: one score for user happiness', f'''
{talk('Apdex, short for Application Performance Index, turns response times into one score between 0 and 1. You pick a target time T. Requests at or under T count as satisfied, those up to F count as tolerating and count half, and slower ones count as frustrated and count zero. The JMeter HTML dashboard shows an Apdex table and by default uses 500 milliseconds for satisfied and 1,500 milliseconds for tolerated. You can change both in the report settings, and even set them per request.')}
{run('apdex')}
{fx('Apdex score', 'Apdex = (satisfied + tolerating &divide; 2) &divide; total', 'JMeter defaults: satisfied at or under 500 ms, tolerating at or under 1500 ms', key=True)}
{table(['Apdex', 'Usual reading'], [['0.94 to 1.00', 'Excellent'], ['0.85 to 0.93', 'Good'], ['0.70 to 0.84', 'Fair'], ['0.50 to 0.69', 'Poor'], ['below 0.50', 'Unacceptable']])}
''', kw=['Apdex', 'satisfied', 'tolerating', 'frustrated', 'apdex_satisfied_threshold'])

K.lesson('little', 'Little\'s law: users, throughput and think time', f'''
{talk('In 1961 John Little proved a simple rule about queues: the average number of items in a system equals the arrival rate times the average time each item spends inside. For load testing it becomes very practical. A virtual user spends each cycle waiting for the response, R, and thinking before the next click, Z. So the number of users you need for a throughput X is N equals X times R plus Z. If the business says 50 requests per second, with half a second response and four and a half seconds of thinking, you need 250 virtual users. If you forget think time, 25 users would give the same throughput, but they would behave like robots, not people.')}
{viz('jmlittle')}
{run('little')}
{fx("Little's law for load tests", 'N = X &times; (R + Z)', 'N users, X throughput per second, R response time in s, Z think time in s', key=True)}
''', kw=["Little's law", 'think time', 'concurrent users', 'throughput', 'workload'])

K.lesson('server', 'Numbers from the server side', f'''
{talk('JMeter measures from the client side. To find out why something is slow you also need numbers from the servers. Watch CPU use, memory and garbage collection for Java services, disk input and output, network traffic, database connections in use, slow queries, thread pools and queue lengths. Most teams collect these with tools like Prometheus and Grafana, an APM tool such as Dynatrace, New Relic or Datadog, or cloud monitoring. A good rule is that a test without server side numbers can tell you that something is slow, but not why.')}
{table(['Server number', 'Warning sign'], [
    ['CPU use', 'Above about 80 percent for a long time'],
    ['Memory and garbage collection', 'Memory never drops, or long GC pauses'],
    ['Database connections', 'Pool always full, requests waiting for a connection'],
    ['Thread pool or worker queue', 'Queue keeps growing'],
    ['Disk and network', 'Disk always busy, network near its limit'],
    ['Error logs', 'Timeouts, out of memory, connection refused']])}
{see('jmeter', 'jm-monitor', 'Live monitoring', 'Sends JMeter results to InfluxDB and Grafana and puts them next to server numbers.')}
''', kw=['server metrics', 'CPU', 'memory', 'garbage collection', 'database connections', 'APM', 'Prometheus', 'Grafana'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner reads response time and errors. A student uses percentiles and throughput. A professional uses Little’s law to size tests and joins client and server numbers. An expert knows the traps, such as coordinated omission and averaging percentiles, and builds service level objectives on these numbers.')}
{ladder(
    '<p>How long did it take, and how many failed?</p>',
    '<p>p90, p95, p99, throughput, error percent, Apdex.</p>',
    '<p>Little\'s law to size users, client and server numbers together.</p>',
    '<p>Coordinated omission, histograms, never averaging percentiles across runs, SLOs and error budgets.</p>')}
{grow('Read response time and errors.', 'Use percentiles and throughput.', 'Size tests and explain bottlenecks.')}
{deep('coordinated omission', '<p>Gil Tene named this trap. If a closed test waits for each slow response before sending the next request, it sends fewer requests exactly while the system is slow, so the slow period is under sampled and percentiles look better than reality. Open arrival models, constant throughput timers and comparing with server side histograms reduce it.</p>')}
''', kw=['coordinated omission', 'SLO', 'histogram'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Times</b>: elapsed (to last byte), latency (to first byte), connect time.',
    '<b>Percentiles</b>: median, p90, p95, p99. Aggregate Report uses rank round(p &times; n).',
    '<b>Throughput</b>: requests over the time from first start to last end. <b>Error %</b>: failed over all.',
    '<b>Apdex</b>: (satisfied + tolerating / 2) / total, JMeter defaults 500 and 1500 ms.',
    '<b>Little\'s law</b>: N = X &times; (R + Z).'],
    'Foundations 2.2: the performance testing life cycle.')}
{files('Two tasks: percentiles JMeter style and the number of users from Little\'s law.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Latency in JMeter is the time until', ['The last byte arrives', 'The first byte of the answer arrives', 'The page is drawn', 'The test ends'], 1, 'First byte.', 'Elapsed time runs to the last byte.')
K.quiz('e', 'p95 = 800 ms means', ['Average is 800', '95 percent of requests took 800 ms or less', '95 requests failed', 'Max is 800'], 1, 'Percentile.', 'Only 5 percent were slower.')
K.quiz('e', 'Throughput is measured as', ['Requests per unit of time', 'Bytes per page', 'Users per server', 'Errors per day'], 0, 'Per second.', 'Requests over the test window.')
K.quiz('m', 'Why is the average a poor target?', ['It is hard to compute', 'One very slow value can pull it far from what most users saw', 'It is always zero', 'JMeter does not show it'], 1, 'Outliers.', 'Use percentiles.')
K.quiz('m', 'JMeter’s default Apdex satisfied threshold in the HTML report is', ['100 ms', '500 ms', '1500 ms', '5 s'], 1, 'reportgenerator.properties.', 'Tolerated defaults to 1500 ms.')
K.quiz('m', 'A sample counts as failed when', ['It is fast', 'The server returns an error code, the connection fails, or an assertion fails', 'It uses POST', 'It has a timer'], 1, 'Three ways.', 'Assertions turn wrong content into errors.')
K.quiz('m', 'JMeter’s standard deviation divides by', ['n minus 1', 'n (population)', '2', 'the median'], 1, 'Like STDEVP.', 'From the JMeter glossary.')
K.quiz('h', 'Little\'s law: X = 20 per second, R = 1 s, Z = 9 s. Users needed?', ['20', '200', '29', '10'], 1, 'X times (R + Z).', '20 &times; 10 = 200.')
K.quiz('h', 'High connect time but low server latency points at', ['Slow SQL', 'Network or TLS setup', 'Big images', 'Wrong assertions'], 1, 'Connection.', 'Check keep alive and network distance.')
K.quiz('h', 'Can you average the p95 of three runs to get the p95 of all three?', ['Yes always', 'No, percentiles must be computed from all the samples together', 'Only on Mondays', 'Only for errors'], 1, 'Not additive.', 'Merge the results files and compute again.')
K.quiz('x', 'Interview: 100 users with 5 s think time give only 10 requests per second. Response time is 0.5 s. Is something wrong?', ['No, by Little\'s law X = N / (R + Z) = 100 / 5.5, about 18 per second, so 10 means responses are slower than 0.5 s or users are not all running', 'Yes, JMeter is broken', 'It is always 100 per second', 'Think time adds load'], 0, 'Check with Little.', 'Use the law to sanity check every test.')

K.calc('e', '10 samples, 2 failed. Error percent?', '20', 'Failed over all.', ['2 / 10 = 0.2.', '&times; 100.', eq('20 percent')], check=20)
K.calc('e', '600 requests between the first start and the last end of 120 s. Throughput per second?', '5', 'Requests over seconds.', ['600 requests.', '/ 120 s.', eq('5 per second')], check=5)
K.calc('m', '20 sorted samples. Which rank is p90 in JMeter\'s Aggregate Report?', '18', 'round(0.9 &times; 20).', ['0.9 &times; 20 = 18.', 'Round: 18.', eq('the 18th value')], check=18)
K.calc('m', 'Apdex with 6 satisfied, 2 tolerating and 2 frustrated out of 10?', '0.7', '(satisfied + tolerating / 2) / total.', ['6 + 2 / 2 = 7.', '7 / 10.', eq('0.7')], check=0.7)
K.calc('h', 'Need 50 requests per second, R = 0.5 s, Z = 4.5 s. How many users by Little\'s law?', '250', 'X times (R + Z).', ['R + Z = 5 s.', '50 &times; 5.', eq('250 users')], check=250)
K.calc('h', '120 users, R = 0.8 s, Z = 3.2 s. What throughput per second will they give?', '30', 'X = N / (R + Z).', ['R + Z = 4 s.', '120 / 4.', eq('30 per second')], check=30)

K.assign('pctj', 'm', 'Percentile, JMeter style',
         '<p>Write <code>percentile(times, p)</code>. Sort the times, then return the value at rank k = int(p / 100 * n + 0.5), kept between 1 and n (ranks count from 1).</p>',
         '''
def percentile(times, p):
    # your code here
    pass
''', [('percentile([5, 1, 4, 2, 3], 50)', 3), ('percentile([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], 90)', 90), ('percentile([7], 99)', 7), ('percentile([3, 1, 2], 1)', 1)],
         '''
def percentile(times, p):
    s = sorted(times)
    k = int(p / 100 * len(s) + 0.5)
    k = max(1, min(len(s), k))
    return s[k - 1]
''', 'Sort first, then convert the rank to a list index by subtracting 1.', '<p>This is how the Aggregate Report fills its 90%, 95% and 99% columns.</p>')
K.assign('users', 'e', 'Users from Little\'s law',
         '<p>Write <code>users(x, r, z)</code> that returns the number of virtual users needed, rounded up to a whole number: x times (r + z). Use <code>math.ceil</code>.</p>',
         '''
import math

def users(x, r, z):
    # your code here
    pass
''', [('users(50, 0.5, 4.5)', 250), ('users(10, 0.3, 0)', 3), ('users(7, 1.0, 2.0)', 21)],
         '''
import math

def users(x, r, z):
    return math.ceil(x * (r + z))
''', 'Multiply, then round up.', '<p>Sizing the test with Little\'s law is the first step of every workload model.</p>')

K.must('Three times', 'Elapsed (send to last byte), latency (to first byte), connect time (connection and TLS). Connect is inside latency, latency inside elapsed.')
K.must('Percentiles', 'Write targets as percentiles. Aggregate Report: value at rank round(p x n) of sorted times. Never average percentiles.')
K.must('Throughput and errors', 'Throughput = requests / (end of last - start of first). Error % = failed / all x 100. Assertions can fail samples.')
K.must('Apdex', '(satisfied + tolerating / 2) / total. JMeter report defaults: 500 ms satisfied, 1500 ms tolerated.')
K.must("Little's law", 'N = X x (R + Z). Without think time, few users create the same load but behave like robots.')

T = K.topic(
    slug='jm-metrics', topic='jm-metrics', step=(2, 'Numbers and process', 'jm-f2', 'The numbers every performance test reports, and the life cycle from requirements to report.', 'Foundations'),
    title="The numbers that matter: response time, percentiles, throughput and Little's law", short='The numbers that matter', badge='2.1', minutes=45,
    lead="Elapsed time, latency and connect time as JMeter measures them, average against median and percentiles, throughput and error percent, the Apdex score, Little's law for sizing tests, and the server side numbers that explain why.",
    desc="performance metrics, response time, elapsed time, latency, connect time, average, median, percentile, p90, p95, p99, standard deviation, throughput, error rate, Apdex, Little's law, think time, CPU, memory, coordinated omission",
    summary="Read every number a load test gives, and size a test with Little's law.",
    keywords=['percentiles', 'throughput', 'latency', 'Apdex', "Little's law"],
    recap="<p>Measure elapsed time, latency and connect time, report percentiles not averages, count throughput and errors, and size every test with Little's law N = X &times; (R + Z).</p>",
    added='2026-12-03')
