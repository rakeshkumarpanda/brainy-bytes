# Pro 1: reading results and finding bottlenecks. The knee numbers below are real: JMeter 5.6.3 in CLI mode, one HTTP
# Request to /api/products/1, no think time, 8 seconds per run, against Brainy Shop started with --workers 2 --work-ms 50.
# Laws from queueing theory (Little's Law N = X R, Utilization Law U = X S). The Ticketmaster numbers come from the
# Ticketmaster statement of November 2022 about the Eras Tour sale (3.5 billion system requests, 4 times the old peak).
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-analysis')
K = Kit()

KNEE = [  # users, samples, average ms, 90 pct, 95 pct, max, throughput per second (real runs)
    [1, 86, 92, 95, 95, 96, 10.8],
    [2, 170, 93, 95, 96, 100, 21.3],
    [4, 315, 101, 104, 104, 156, 39.3],
    [8, 320, 201, 204, 204, 244, 39.4],
    [16, 326, 398, 404, 408, 1637, 39.3]]

K.code('little', r'''
# Little's Law on the real knee runs: users = throughput x (response time + think time)
runs = [(1, 10.8, 92), (2, 21.3, 93), (4, 39.3, 101), (8, 39.4, 201), (16, 39.3, 398)]
for users, x, r_ms in runs:
    busy = x * r_ms / 1000            # how many users are inside the system on average
    print(f"{users:>2} users  X={x:>5}/s  R={r_ms:>3} ms   X*R = {busy:5.2f}")
print("The product matches the users each time, so the numbers are honest.")
''')

K.code('compare', r'''
# Compare a new run with the baseline and flag anything more than 10 percent worse
base = {"Home": 95, "Search": 120, "Add to cart": 180, "Checkout": 300}
new  = {"Home": 97, "Search": 168, "Add to cart": 185, "Checkout": 290}
for label in base:
    change = (new[label] - base[label]) / base[label] * 100
    flag = "WORSE" if change > 10 else "ok"
    print(f"{label:<12} p95 {base[label]:>4} -> {new[label]:>4} ms  {change:+6.1f}%  {flag}")
''')

KNEE16 = J.plan('Knee at 16 users', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', '${__P(users,16)}', ramp=0, loops=-1, duration=8, kids=[J.http('Product', '/api/products/1')])])

K.lesson('numbers', 'The four numbers that tell the story', f'''
{talk('After a test you have thousands of rows. Four numbers tell almost the whole story. Throughput, how many requests per second the system finished. Response time, best read as percentiles like the 90th and 95th, not the average. Error rate, the share of failed samples. And the number of users or threads that made the load. Always read them together, against time. A good response time with 20 percent errors is not good. High throughput with a 95th percentile of 8 seconds is not good either.')}
{table(['Number', 'Where in JMeter', 'What to look for'], [
    ['Throughput', 'Aggregate Report, dashboard Throughput graphs', 'Does it grow when users grow, or go flat'],
    ['Response time percentiles', '90%, 95%, 99% Line columns, Response Time Percentiles graph', 'p95 and p99 under the goal, not only the average'],
    ['Error rate', 'Error % column, dashboard Errors table', 'Near zero, and which labels and codes fail'],
    ['Active threads', 'Active Threads Over Time graph, summary Active', 'The load you really made, ramp included']])}
{note('The average hides the slow users. If 95 requests take 100 ms and 5 take 4 seconds, the average is 295 ms and looks fine, but 1 user in 20 waited 4 seconds. That is why goals use the 95th or 99th percentile.', 'warn')}
{see('jmeter', 'jm-metrics', 'Percentiles and averages', 'Foundations 2.1: every number explained from the start.')}
''', kw=['throughput', 'response time', 'percentile', 'error rate', 'active threads'])

K.lesson('knee', 'Find the knee: when more users stop helping', f'''
{talk('Picture a juice shop with 2 people making juice. Each juice takes a fixed time. When 1 or 2 customers come, they get served at once. When 4 come, the 2 makers are busy all the time. When 16 come, the makers still make the same number of juices per minute, and the extra customers only wait in line. The point where throughput stops growing is called the knee or the saturation point. In the animation, change the workers and the work time and watch the knee move.')}
{viz('jmknee')}
{deep('Why response time grows in a straight line after the knee', '<p>Past the knee the server finishes a fixed number of requests per second, its capacity C. With N users and no think time, every user waits for the N minus 1 others in front. So response time is about N divided by C. Double the users and the wait doubles, while throughput stays at C.</p>')}
''', kw=['knee', 'saturation point', 'capacity', 'queue'])

K.lesson('real', 'A real knee on Brainy Shop', f'''
{talk('We started Brainy Shop with only 2 workers and 50 milliseconds of work per request, so its capacity is 2 times 1000 divided by 50, which is 40 requests per second. Then we ran the same plan 5 times with 1, 2, 4, 8 and 16 users and no think time. Look at the table. Throughput doubles from 1 to 2 users and again to 4, then stays at about 39 per second. Response time stays near 92 milliseconds up to 4 users, then doubles to 201 and doubles again to 398. That is the knee, in real numbers.')}
{steps('Run the same experiment yourself', [
    'Start the shop slow on purpose: <code>python3 shop.py --workers 2 --work-ms 50</code>.',
    'Download the plan below. It reads users with <code>${__P(users,16)}</code>.',
    'Run it 5 times: <code>jmeter -n -t knee16.jmx -l u1.jtl -Jusers=1</code>, then 2, 4, 8 and 16 with new file names.',
    'Open each file in an Aggregate Report, or make a dashboard with <code>jmeter -g u4.jtl -o rep4</code>.',
    'Write users, throughput, average and 95% in one table, and draw both lines against users.'])}
{table(['Users', 'Samples', 'Average ms', '90% ms', '95% ms', 'Max ms', 'Throughput /s'], [[str(x) for x in r] for r in KNEE])}
{jplan('knee16', 'Knee at 16 users: one product request in a loop for 8 seconds', KNEE16, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,16)}, ramp-up 0, loop forever, Duration 8 seconds.'),
    ('Product', 'GET /api/products/1 with no timer, so every user asks again at once.')], server={'workers': 2, 'work_ms': 50})}
{note('One request alone took about 92 ms, not 50. The other 40 ms or so is the network stack and the small Python server outside the 50 ms of work. Real servers have this too, which is why you measure instead of guessing.', 'tip')}
''', kw=['knee', 'real run', '--workers', '--work-ms', 'capacity'])

K.lesson('laws', 'Two laws that check your results', f'''
{talk('Two simple laws from queueing theory help you check whether your numbers make sense. Little’s Law says the users inside the system equal throughput times the time each one spends there. The Utilization Law says how busy a resource is: throughput times the work each request needs, divided by the number of workers. If your results break these laws, something in the test is wrong, for example the load generator itself was too slow.')}
{eq('N = X × (R + Z)')}
<p>N is users, X is throughput per second, R is response time in seconds and Z is think time in seconds.</p>
{eq('U = X × S ÷ workers')}
<p>U is utilization from 0 to 1, S is the service time of one request in seconds.</p>
{run('little')}
{table(['Check on the 16 user run', 'Numbers', 'Result'], [
    ['Little’s Law', '39.3 × 0.398', '15.6 users, close to 16'],
    ['Utilization Law', '39.3 × 0.050 ÷ 2', '0.98, the workers are 98 percent busy']])}
{note('A plan with 100 threads, no think time and a 200 ms response should give about 100 ÷ 0.2 = 500 requests per second. If the report shows 150, the load generator, a timer or a slow sampler is holding the threads back. Find out before you blame the server.', 'exam')}
''', kw=["Little's Law", 'Utilization Law', 'think time', 'service time'])

K.lesson('bottleneck', 'Where is the bottleneck', f'''
{talk('JMeter tells you that something is slow. It does not tell you why. To find the why, you watch the server side while the test runs: CPU, memory, garbage collection pauses, database connections, thread pools, disk and network. The resource that is near 100 percent busy when the knee comes is the bottleneck. In November 2022 Ticketmaster said its systems got 3.5 billion requests during the Eras Tour sale, 4 times its earlier peak. No test had pushed that far, so the first bottlenecks were found by real fans.')}
{table(['What you see in JMeter', 'Likely cause', 'Look next at'], [
    ['Throughput flat, response time rising, no errors', 'A resource is saturated and requests queue', 'Server CPU, thread pool, database pool, locks'],
    ['Errors start at the knee (503, 504, timeouts)', 'Queues are full and the server refuses work', 'Web server limits, load balancer, timeouts'],
    ['Response time grows slowly during a long run', 'Memory leak or growing data', 'Heap after each GC, table sizes, caches'],
    ['One label slow, others fine', 'That page or query', 'Slow query log, profiler, APM trace of that call'],
    ['Response time jumps in waves', 'Garbage collection pauses, batch jobs, autoscaling', 'GC logs, cron jobs, scaling events'],
    ['JMeter machine at 100 percent CPU', 'The load generator is the bottleneck', 'Pro 3 tuning, more machines']])}
{steps('A calm way to hunt a bottleneck', [
    'Find the knee with a step load, as above.',
    'Repeat at the knee and collect server metrics at the same time (Grafana, an APM tool, or top and vmstat on Linux).',
    'Mark the resource that is near its limit at that moment.',
    'Change one thing only, for example a bigger database pool or a new index.',
    'Run the same test again and compare with the baseline. Keep the change only if the numbers improve.'])}
{see('jmeter', 'jm-monitor', 'Watch the server live', 'Run 2.2: Backend Listener, InfluxDB and Grafana.')}
''', kw=['bottleneck', 'CPU', 'garbage collection', 'connection pool', 'Ticketmaster', 'APM'])

K.lesson('compare', 'Compare a run with the baseline', f'''
{talk('A single result means little by itself. You need a baseline, a good earlier run with the same plan, the same data and the same environment. Then every new build is compared with it, label by label. A change of a few percent is normal noise. A big jump in the 95th percentile of one label points straight at the code that changed. Run each test at least twice before you trust a difference.')}
{run('compare')}
{table(['Rule', 'Why'], [
    ['Same plan, data, environment and duration', 'Otherwise you compare two different things'],
    ['Compare percentiles per label', 'A total hides which page got worse'],
    ['Repeat a run before you raise a bug', 'Noise of 5 to 10 percent between runs is common'],
    ['Keep old reports and results files', 'You can rebuild a dashboard with jmeter -g at any time']])}
{note('Write down what was different in each run: build number, server size, data volume and time of day. Without these notes a comparison weeks later is guesswork.', 'tip')}
''', kw=['baseline', 'comparison', 'regression', 'noise'])

K.lesson('report', 'Write the findings so people act', f'''
{talk('The last step is a short report that a manager can read in two minutes. Start with the answer: did the system meet the goals or not. Then show the numbers, the knee, the bottleneck you found and what you advise. Put the long tables and graphs at the end. Use plain words. Saying the checkout page needs 2.4 seconds at 300 users, and the goal is 1 second, is clearer than any chart title.')}
{table(['Section', 'What to write'], [
    ['Verdict', 'Pass or fail against each goal, in one line each'],
    ['Test summary', 'Type of test, users, duration, environment, build, date'],
    ['Key numbers', 'Throughput, p95 and error rate per important label, against the goals'],
    ['Findings', 'The knee, the bottleneck, and the evidence from server metrics'],
    ['Advice', 'What to change, ordered by impact, and what to test next'],
    ['Appendix', 'Dashboard link, plan version, raw files']])}
''', kw=['report', 'verdict', 'findings', 'stakeholders'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner reads the average and the error count. A student reads percentiles and throughput together. A professional finds the knee with a step load and checks results with Little’s Law. An expert ties the knee to a server resource with metrics, proves the fix with a baseline comparison, and writes a report people act on.')}
{ladder(
    '<p>Average and error count from the Summary Report.</p>',
    '<p>Throughput, p95, p99 and errors together, over time.</p>',
    '<p>Step loads to find the knee, Little’s Law and the Utilization Law as checks.</p>',
    '<p>Server metrics at the knee, one change at a time, baseline comparison, a clear verdict.</p>')}
{grow('Read the four numbers of a run.', 'Find the knee of the slow shop with 5 runs.', 'Name the bottleneck with server metrics and prove a fix.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Four numbers</b>: throughput, percentiles, error rate, users. Read them together.',
    '<b>The knee</b>: throughput goes flat and response time climbs. Real run: about 39 per second at 2 workers.',
    '<b>Little’s Law</b> N = X (R + Z) and the <b>Utilization Law</b> U = X S ÷ workers check your results.',
    '<b>Bottleneck</b>: the server resource near its limit at the knee. JMeter shows the symptom, metrics show the cause.',
    '<b>Baseline</b> comparisons per label, and a short report that starts with the verdict.'],
    'Pro 2: workload models.')}
{files('Two tasks: find the knee in a table, and check a run with Little’s Law.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why are goals written with the 95th percentile and not the average?', ['It is smaller', 'The average hides the slow users', 'JMeter has no average', 'It is a law'], 1, 'Slow tail.', '1 in 20 users is slower than p95.')
K.quiz('e', 'Throughput stays flat while users grow. This is', ['A good sign', 'The knee or saturation point', 'A JMeter bug', 'Think time'], 1, 'Saturation.', 'Requests only queue.')
K.quiz('e', 'In the real run, capacity of 2 workers with 50 ms work is', ['20 per second', '40 per second', '100 per second', '400 per second'], 1, '2 × 1000 ÷ 50.', 'Real throughput was 39.3.')
K.quiz('m', 'Little’s Law is', ['U = X S', 'N = X × (R + Z)', 'R = N + X', 'X = U ÷ N'], 1, 'Users = throughput × time.', 'Z is think time.')
K.quiz('m', 'After the knee, doubling users does what to response time?', ['Nothing', 'About doubles it', 'Halves it', 'Makes it zero'], 1, 'Linear growth.', '201 to 398 ms in the real run.')
K.quiz('m', 'JMeter machine CPU is at 100 percent. Your results are', ['Perfect', 'Not trustworthy, the load generator is the bottleneck', 'Faster', 'Only wrong for errors'], 1, 'Client bottleneck.', 'Tune or add machines.')
K.quiz('m', 'Response time grows slowly over a 4 hour run at steady load. Suspect', ['DNS', 'A memory leak or growing data', 'Think time', 'The ramp-up'], 1, 'Soak symptom.', 'Watch heap after GC.')
K.quiz('h', '100 threads, no think time, 200 ms responses, but only 150 requests per second. What is wrong?', ['Nothing', 'Something holds the threads back, expected about 500 per second', 'The server is too fast', 'Little’s Law is false'], 1, '100 ÷ 0.2 = 500.', 'Check the generator and timers.')
K.quiz('h', 'A new build shows p95 of Search from 120 to 168 ms. First step?', ['Raise a bug at once', 'Repeat the run to rule out noise, then compare per label', 'Delete the baseline', 'Average it'], 1, 'Repeat first.', 'Then look at what changed in Search.')
K.quiz('h', 'Best first line of a performance report', ['A list of tools', 'The verdict against each goal', 'The jmx XML', 'A thank you'], 1, 'Verdict first.', 'Details go to the appendix.')
K.quiz('x', 'Interview: how do you find a bottleneck with JMeter?', ['Run once with many users and look at the average', 'Step the load to find the knee, watch server metrics at that load, find the saturated resource, change one thing and compare with the baseline', 'Add more listeners', 'Use the GUI'], 1, 'Method.', 'JMeter shows the symptom, metrics the cause.')

K.calc('e', '2 workers, 80 ms work per request. Capacity per second?', '25', 'workers × 1000 ÷ work.', ['2 × 1000 ÷ 80.', '= 25.', eq('25 per second')], check=25)
K.calc('e', 'Real run at 8 users: 39.4 per second and 201 ms. Users by Little’s Law?', '7.92', 'X × R.', ['39.4 × 0.201.', '= 7.92.', eq('about 8 users')], check=7.92)
K.calc('m', 'Capacity 40 per second, 50 users, no think time. Expected response time in ms?', '1250', 'R = N ÷ X.', ['Past the knee, X is the capacity, 40.', '50 ÷ 40 = 1.25 s.', eq('1250 ms')], check=1250)
K.calc('m', 'Real run at 16 users: X 39.3, S 0.050 s, 2 workers. Utilization?', '0.98', 'U = X S ÷ workers.', ['39.3 × 0.05 = 1.965.', '1.965 ÷ 2.', eq('0.98')], check=0.98)
K.calc('h', 'Goal 200 requests per second, response 0.5 s, think time 4.5 s. Users needed?', '1000', 'N = X (R + Z).', ['R + Z = 0.5 + 4.5 = 5 s.', '200 × 5.', eq('1000 users')], check=1000)
K.calc('h', 'p95 went from 300 to 345 ms. Percent change?', '15', '(new minus old) ÷ old.', ['345 minus 300 = 45.', '45 ÷ 300 = 0.15.', eq('+15 percent')], check=15)

K.assign('knee', 'm', 'Find the knee in a table',
         '<p>Write <code>knee(rows)</code>. Each row is <code>(users, throughput)</code>, sorted by users. Return the users of the first row whose throughput is less than 10 percent above the row before it. Return None if throughput always grows by 10 percent or more.</p>',
         '''
def knee(rows):
    # your code here
    pass
''', [('knee([(1, 10.8), (2, 21.3), (4, 39.3), (8, 39.4), (16, 39.3)])', 8), ('knee([(1, 10), (2, 20), (4, 40)])', None), ('knee([(5, 50), (10, 52)])', 10)],
         '''
def knee(rows):
    for (u0, x0), (u1, x1) in zip(rows, rows[1:]):
        if x1 < x0 * 1.1:
            return u1
    return None
''', 'Walk pairs of rows.', '<p>This is how you spot the knee in the real table.</p>')
K.assign('little', 'e', 'Check a run with Little’s Law',
         '<p>Write <code>honest(users, x, r_ms, z_ms)</code>. Compute <code>x × (r_ms + z_ms) ÷ 1000</code> and return True when it is within 10 percent of users, else False.</p>',
         '''
def honest(users, x, r_ms, z_ms):
    # your code here
    pass
''', [('honest(16, 39.3, 398, 0)', True), ('honest(100, 150, 200, 0)', False), ('honest(1000, 200, 500, 4500)', True)],
         '''
def honest(users, x, r_ms, z_ms):
    n = x * (r_ms + z_ms) / 1000
    return abs(n - users) <= 0.1 * users
''', 'One formula, one comparison.', '<p>Run this after every test to catch a slow load generator.</p>')

K.must('Four numbers', 'Throughput, p90 p95 p99, error rate and active users, read together over time. Averages hide the slow tail.')
K.must('Knee', 'Step the users. Throughput goes flat, response time climbs in a straight line. Capacity = workers × 1000 ÷ work ms.')
K.must('Laws', 'Little: N = X (R + Z). Utilization: U = X S ÷ workers. Results that break them point to a test problem.')
K.must('Bottleneck', 'JMeter shows the symptom. Server metrics at the knee show the saturated resource. Change one thing, retest.')
K.must('Report', 'Baseline per label, repeat before you raise a bug, verdict first, details last.')

T = K.topic(
    slug='jm-analysis', topic='jm-analysis', step=(1, 'Analyse results and find bottlenecks', 'jm-p1', 'Read results like an expert, find the knee, check numbers with queueing laws, and hunt the bottleneck.', 'Analysis and pro skills'),
    title='Analysing results and finding bottlenecks', short='Analysis', badge='1.1', minutes=40,
    lead='The four numbers that matter, a real knee on a slow server, Little’s Law and the Utilization Law, symptom to cause tables, baseline comparisons and a report people act on.',
    desc='JMeter result analysis, throughput, percentiles, knee, saturation point, Little’s Law, Utilization Law, bottleneck, baseline comparison, performance test report',
    summary='Turn raw results into a verdict, a knee, a bottleneck and clear advice.',
    keywords=['knee', "Little's Law", 'bottleneck', 'baseline', 'percentiles'],
    recap='<p>Read the four numbers together, find the knee with a step load, check results with the laws, tie the knee to a server resource, and report the verdict first.</p>',
    added='2026-12-04')
