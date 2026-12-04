# Pro 2: workload models. Facts: the Open Model Thread Group (JMeter 5.5 and later, schedule language rate, random_arrivals,
# pause), the Throughput Controller (percent executions), the Constant Throughput Timer modes (this thread only gives
# pacing per user), the JMeter best practices page on the number of threads and Coordinated Omission. Little's Law
# N = X (R + Z). The closed, open and mix numbers come from real runs made while building this chapter, against Brainy
# Shop started with --workers 2 --work-ms 50 (capacity 40 requests per second).
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-workload')
K = Kit()

K.code('logs', r'''
# Build a workload model from an access log: the mix of pages and the busiest minute
from collections import Counter
log = """10:00:01 GET /
10:00:01 GET /api/products?q=bag
10:00:02 GET /api/products/3
10:00:02 GET /
10:00:03 POST /api/cart
10:00:40 GET /api/products?q=pen
10:00:59 GET /
10:01:05 GET /api/products/1
10:01:20 POST /api/orders
10:01:30 GET /""".split("\n")
pages = Counter()
per_minute = Counter()
for line in log:
    time, method, path = line.split()
    name = path.split("?")[0]
    pages[f"{method} {name}"] += 1
    per_minute[time[:5]] += 1
total = sum(pages.values())
for page, n in pages.most_common():
    print(f"{page:<24} {n:>2}  {100 * n / total:5.1f}%")
busiest, count = per_minute.most_common(1)[0]
print("busiest minute:", busiest, "with", count, "requests =", round(count / 60, 2), "per second")
''')

K.code('model', r'''
# From business numbers to a JMeter workload with Little's Law
peak_orders_per_hour = 1800          # from analytics: the busiest hour of the year
pages_per_order = 6                  # home, search, product, cart, login, order
response_s = 0.4                     # expected response time per page
think_s = 5.0                        # time a person reads before the next click

requests_per_s = peak_orders_per_hour * pages_per_order / 3600
users = requests_per_s * (response_s + think_s)
pacing_s = pages_per_order * (response_s + think_s)
print("requests per second :", requests_per_s)
print("users (threads)     :", round(users, 1))
print("one journey takes   :", pacing_s, "seconds")
print("journeys per user/h :", round(3600 / pacing_s, 1))
''')

SLOW = {'workers': 2, 'work_ms': 50}

CLOSED = J.plan('Closed model, 10 users', [
    J.defaults('localhost', 8080),
    J.group('Ten users, no think time', 10, ramp=0, loops=-1, duration=10, kids=[J.http('Product', '/api/products/1')])])

OPEN = J.plan('Open model, 60 arrivals per second', [
    J.defaults('localhost', 8080),
    J.open_model('Arrivals 60 per second', 'rate(60/sec) random_arrivals(10 sec) pause(15 sec)', kids=[J.http('Product', '/api/products/1')])])

MIX = J.plan('Shop mix 60 30 10', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', 5, ramp=1, loops=-1, duration=10, kids=[
        J.throughput_ctrl('60 percent browse', 60, [J.http('Browse', '/')]),
        J.throughput_ctrl('30 percent search', 30, [J.http('Search', '/api/products?q=o')]),
        J.throughput_ctrl('10 percent product', 10, [J.http('Product', '/api/products/2')]),
        J.uniform_timer(100, 100)])])

K.lesson('why', 'A test is only as good as its workload', f'''
{talk('A workload model says who does what, how often, and how fast. If the model is wrong, the best test plan gives the wrong answer. Imagine testing a bank only with logins, while real customers mostly check balances and send money. The test passes, and the real payday morning fails. So before you write a single sampler, you learn how real people use the system.')}
{table(['Question', 'Where the answer comes from'], [
    ['Which pages and APIs, in what mix', 'Web analytics, access logs, APM, the product team'],
    ['How many per hour at the busiest time', 'Logs of the peak hour, sales calendars, marketing plans'],
    ['How long people think between clicks', 'Analytics session data, or a careful guess of 3 to 10 seconds'],
    ['How many users at once', 'Little’s Law from the numbers above'],
    ['How the load changes over the day', 'Hourly graphs of requests from logs']])}
{run('logs')}
''', kw=['workload model', 'access log', 'analytics', 'transaction mix', 'peak hour'])

K.lesson('calc', 'From business numbers to threads', f'''
{talk('Business people talk about orders per hour. JMeter needs threads, think time and pacing. Little’s Law connects them. Requests per second times the time each request takes plus the think time gives the number of users you need. In the animation, type the numbers from your business and step through the conversion one line at a time.')}
{viz('jmmix')}
{eq('users = (requests per second) × (response time + think time)')}
{run('model')}
{note('Pacing is the time from the start of one journey to the start of the next for the same user. In JMeter you can make it with a Constant Throughput Timer in the mode this thread only, or with a Flow Control Action and a timer at the end of the loop. Pacing keeps the rate steady even when responses get faster.', 'tip')}
''', kw=["Little's Law", 'pacing', 'think time', 'threads', 'orders per hour'])

K.lesson('closed', 'Closed model: users wait for answers', f'''
{talk('The usual thread group is a closed model. A fixed number of users send a request, wait for the answer, and only then send the next one. When the server slows down, the users slow down too, and fewer new requests arrive. That is polite to the server, but real customers on a website do not wait for each other. This blind spot has a name: coordinated omission. Here is a real run of 10 users against the slow shop that can finish 40 requests per second.')}
{jplan('closed', 'Closed model: 10 users with no think time for 10 seconds', CLOSED, notes=[
    ('Ten users, no think time', 'Number of Threads 10, loop forever, Duration 10 seconds.')], server=SLOW)}
{note('Look at the throughput. Ten users cannot push more than the server lets them. The real run made 39.4 requests per second with an average of 251 ms, and Little’s Law agrees: 39.4 × 0.251 is about 10 users. If the real world sends 60 per second, this test never shows what happens then.', 'warn')}
''', kw=['closed model', 'coordinated omission', 'thread group', 'fixed users'])

K.lesson('open', 'Open model: arrivals do not wait', f'''
{talk('In an open model, new users arrive at a set rate, no matter how slow the server is. That is how the internet behaves on a sale day. JMeter 5.5 added the Open Model Thread Group for this. You write a schedule like rate 60 per second, random arrivals for 10 seconds, and JMeter starts a new thread for every arrival. Here is a real run with 60 arrivals per second against the same shop with a capacity of 40. Compare the response times with the closed run.')}

{jplan('open', 'Open model: 60 arrivals per second for 10 seconds', OPEN, notes=[
    ('Arrivals 60 per second', 'Schedule <code>rate(60/sec) random_arrivals(10 sec) pause(15 sec)</code>. Every arrival runs the children once. The pause gives waiting requests time to finish before the test ends.')], server=SLOW)}
{table(['Real run on the same shop', 'Closed, 10 users', 'Open, 60 per second'], [
    ['Samples', '400', '600'],
    ['Throughput', '39.4 per second', '39.6 per second'],
    ['Average response', '251 ms', '2906 ms'],
    ['95% line', '256 ms', '5399 ms'],
    ['Max', '1232 ms', '5729 ms']])}
<p>The server finished the same 40 per second in both runs. But in the open run, 20 extra arrivals every second had to wait, about 200 by the end of the 10 seconds, so the 95th percentile went past 5 seconds. That is what real users would feel, and the closed test hid it completely.</p>
{table(['', 'Closed model', 'Open model'], [
    ['You set', 'Number of users', 'Arrival rate'],
    ['When the server slows', 'Users wait, fewer requests', 'Requests keep coming, queues grow'],
    ['Good for', 'Apps with a known number of users, like call centre staff', 'Public websites and APIs'],
    ['JMeter element', 'Thread Group, Concurrency Thread Group', 'Open Model Thread Group, Arrivals Thread Group plugin, Precise Throughput Timer']])}
{note('An open model can start a lot of threads when the server slows down, because each waiting arrival is a live thread. Set a sensible test length and watch the memory of the load generator.', 'warn')}
{see('jmeter', 'jm-threads', 'Every kind of thread group', 'Build 1.1: Thread Group, Open Model, Concurrency and Arrivals.')}
''', kw=['open model', 'Open Model Thread Group', 'arrival rate', 'rate()', 'random_arrivals'])

K.lesson('mix', 'Make the mix: who does what', f'''
{talk('Real users do different things. Out of 100 clicks, maybe 60 are browsing, 30 are searches and 10 open a product. The Throughput Controller in percent mode runs its children for a share of the loops. Put each part of the journey in its own controller with the share from your logs. Here is a real run with a 60, 30, 10 mix. Count the samples of each label in the result and compare with the plan. The real run gave 140 browse, 69 search and 22 product samples out of 231, which is 60.6, 29.9 and 9.5 percent.')}
{jplan('mix', 'A 60, 30, 10 mix with Throughput Controllers', MIX, notes=[
    ('60 percent browse', 'Throughput Controller, Percent Executions, 60.'),
    ('30 percent search', 'Throughput Controller, Percent Executions, 30.'),
    ('10 percent product', 'Throughput Controller, Percent Executions, 10.'),
    ('Uniform Random Timer', '100 ms plus up to 100 ms before each sampler.')], server=SLOW)}
{deep('Why a percent controller is exact over time', '<p>With Per User unchecked, the Throughput Controller counts all loops of all threads together and runs its children whenever its share would otherwise fall behind. So after 100 loops, the 60 percent controller ran 60 times, not a random number near 60. That makes runs easy to compare.</p>')}
''', kw=['Throughput Controller', 'percent executions', 'mix', 'journey'])

K.lesson('shapes', 'Shapes of load over time', f'''
{talk('Load also has a shape over time. A load test holds the expected peak. A stress test climbs past it to find the breaking point. A spike test jumps up suddenly, like the moment a sale opens. A soak test holds a normal load for hours to find leaks. Each one is the same plan with a different schedule, so build the plan once and drive the shape with properties.')}
{table(['Shape', 'Open Model schedule example', 'Closed model way'], [
    ['Load', '<code>rate(0) random_arrivals(5 min) rate(50/sec) random_arrivals(30 min)</code>', 'Thread Group with ramp-up and duration'],
    ['Stress', '<code>rate(10/sec) random_arrivals(30 min) rate(200/sec)</code>', 'Concurrency Thread Group with steps'],
    ['Spike', '<code>rate(10/sec) random_arrivals(5 min) rate(300/sec) random_arrivals(1 min)</code>', 'Ultimate Thread Group plugin'],
    ['Soak', '<code>rate(30/sec) random_arrivals(4 hour)</code>', 'Thread Group with a long duration']])}
{see('jmeter', 'jm-types', 'Types of performance tests', 'Foundations 1.3: load, stress, spike, soak and more.')}
''', kw=['load test', 'stress test', 'spike test', 'soak test', 'schedule'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner picks a number of threads that feels right. A student uses a mix and think time. A professional derives users and pacing from logs with Little’s Law. An expert chooses open or closed models on purpose, knows about coordinated omission, and keeps the workload model in writing so everyone agrees what was tested.')}
{ladder(
    '<p>A number of threads and a loop.</p>',
    '<p>A realistic mix with Throughput Controllers and think time.</p>',
    '<p>Users and pacing from analytics with Little’s Law.</p>',
    '<p>Open or closed models chosen on purpose, shapes driven by properties, a signed off workload document.</p>')}
{grow('Read a mix from a log.', 'Turn orders per hour into threads.', 'Run the same peak in a closed and an open model and explain the difference.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Workload model</b>: which pages, what mix, how many per hour, think time. Taken from logs and analytics.',
    '<b>Little’s Law</b>: users = requests per second × (response + think).',
    '<b>Closed model</b> slows down with the server. <b>Open model</b> keeps arriving. Mind coordinated omission.',
    '<b>Mix</b> with Throughput Controllers in percent mode.',
    '<b>Shapes</b>: load, stress, spike, soak, driven by schedules and properties.'],
    'Pro 3: tune JMeter itself.')}
{files('Two tasks: count a mix from log lines, and turn orders into users.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A workload model says', ['Which server to buy', 'Who does what, how often and how fast', 'The JMeter version', 'The colour of the report'], 1, 'Who, what, how often.', 'Taken from real usage.')
K.quiz('e', 'Best source for the transaction mix', ['A guess', 'Access logs and analytics', 'The JMeter manual', 'The test name'], 1, 'Real data.', 'Then agree it with the team.')
K.quiz('e', 'In a closed model, when the server slows down', ['More requests arrive', 'Users wait, so fewer requests arrive', 'JMeter stops', 'Nothing changes'], 1, 'Users wait.', 'That hides real pain.')
K.quiz('m', 'Which element arrives at a set rate no matter how slow the server is?', ['Thread Group', 'Open Model Thread Group', 'Loop Controller', 'Once Only Controller'], 1, 'Open model.', 'JMeter 5.5 and later.')
K.quiz('m', 'Coordinated omission means', ['Two timers clash', 'A closed test sends fewer requests while the server is slow, so the worst moments are missed', 'Missing CSV rows', 'Lost cookies'], 1, 'Load backs off.', 'Named in the best practices.')
K.quiz('m', 'A Throughput Controller at 30 percent, Per User unchecked, after 200 loops ran', ['About 30', 'Exactly 60', 'Random', '200'], 1, '30 percent of 200.', 'It counts across all threads.')
K.quiz('m', 'Pacing is', ['Think time inside a page', 'Time from the start of one journey to the start of the next for one user', 'Ramp-up', 'Timeout'], 1, 'Journey start to start.', 'Keeps the rate steady.')
K.quiz('h', '120 requests per second, 0.5 s response, 2.5 s think time. Users?', ['60', '360', '240', '48'], 1, '120 × 3.', 'Little’s Law.')
K.quiz('h', 'A public API gets bursts from many clients. Best model?', ['Closed with 5 users', 'Open, arrivals at the measured rate', 'No model', 'Only a soak'], 1, 'Open.', 'Clients do not wait for each other.')
K.quiz('h', 'Spike test shape is', ['Flat for hours', 'Low, then a sudden jump, then back', 'Slow climb only', 'Zero'], 1, 'Sudden jump.', 'Like a sale opening.')
K.quiz('x', 'Interview: how do you decide the number of users for a load test?', ['Pick 1000', 'From the peak business volume in logs, the mix, response and think time, with Little’s Law, then agree it with the business', 'Ask JMeter', 'As many as the machine allows'], 1, 'From data.', 'Write it down as the workload model.')

K.calc('e', '1800 orders per hour, 6 pages each. Requests per second?', '3', 'Orders × pages ÷ 3600.', ['1800 × 6 = 10800 pages per hour.', '10800 ÷ 3600.', eq('3 per second')], check=3)
K.calc('e', '3 requests per second, 0.4 s response, 5 s think. Users?', '16.2', 'X × (R + Z).', ['R + Z = 5.4 s.', '3 × 5.4.', eq('16.2 users')], check=16.2)
K.calc('m', '6 pages, each 0.4 s plus 5 s think. Pacing of one journey in seconds?', '32.4', 'Pages × (R + Z).', ['0.4 + 5 = 5.4.', '6 × 5.4.', eq('32.4 s')], check=32.4)
K.calc('m', 'Peak minute had 3000 requests. Per second?', '50', 'Divide by 60.', ['A minute has 60 seconds.', '3000 ÷ 60.', eq('50 per second')], check=50)
K.calc('h', 'Server capacity 40 per second. Open model at 60 per second for 10 s. Requests left waiting at the end, roughly?', '200', 'Arrivals minus served.', ['Arrived 60 × 10 = 600.', 'Served at most 40 × 10 = 400.', eq('about 200 waiting')], check=200)
K.calc('h', 'Mix 60, 30, 10 percent over 450 loops. Runs of the 30 percent part?', '135', 'Multiply.', ['30 percent is 0.3.', '450 × 0.3.', eq('135')], check=135)

K.assign('mix', 'e', 'Count the mix',
         '<p>Write <code>mix(paths)</code>. Each item is a path like <code>/api/products?q=bag</code>. Drop the part after <code>?</code>, count each path, and return a dictionary of path to percent of the total, rounded to 1 decimal.</p>',
         '''
def mix(paths):
    # your code here
    pass
''', [('mix(["/", "/", "/api/products?q=a", "/api/products?q=b"])', {'/': 50.0, '/api/products': 50.0}), ('mix(["/a", "/b", "/b", "/b"])', {'/a': 25.0, '/b': 75.0})],
         '''
def mix(paths):
    counts = {}
    for p in paths:
        k = p.split("?")[0]
        counts[k] = counts.get(k, 0) + 1
    total = len(paths)
    return {k: round(100 * n / total, 1) for k, n in counts.items()}
''', 'Split on ?, count, divide.', '<p>The first step of every workload model.</p>')
K.assign('users', 'm', 'Orders to threads',
         '<p>Write <code>threads(orders_per_hour, pages, response_s, think_s)</code>. Return the number of threads needed, rounded up to a whole number.</p>',
         '''
import math

def threads(orders_per_hour, pages, response_s, think_s):
    # your code here
    pass
''', [('threads(1800, 6, 0.4, 5)', 17), ('threads(3600, 1, 1, 0)', 1), ('threads(36000, 5, 0.5, 4.5)', 250)],
         '''
import math

def threads(orders_per_hour, pages, response_s, think_s):
    x = orders_per_hour * pages / 3600
    return math.ceil(round(x * (response_s + think_s), 6))
''', 'Little’s Law, then round up.', '<p>The heart of every capacity plan.</p>')

K.must('Model first', 'Mix, peak volume, think time and shape come from logs and analytics, agreed with the business, before any sampler.')
K.must('Little', 'users = requests per second × (response + think). Pacing = pages × (response + think).')
K.must('Closed and open', 'Closed users wait and back off (coordinated omission). Open Model Thread Group keeps arrivals at the set rate.')
K.must('Mix', 'Throughput Controller, Percent Executions, Per User unchecked: exact shares across all threads.')
K.must('Shapes', 'Load, stress, spike, soak from one plan with schedules and properties.')

T = K.topic(
    slug='jm-workload', topic='jm-workload', step=(2, 'Model a realistic workload', 'jm-p2', 'Turn business numbers and logs into users, pacing, mix and load shape, in closed and open models.', 'Analysis and pro skills'),
    title='Workload models: users, mix, pacing and arrivals', short='Workload', badge='2.1', minutes=40,
    lead='Where workload numbers come from, Little’s Law from orders to threads, closed against open models with real runs, coordinated omission, the transaction mix, and load shapes.',
    desc='JMeter workload model, transaction mix, Little’s Law, pacing, think time, closed model, open model, Open Model Thread Group, coordinated omission, Throughput Controller, load shapes',
    summary='Build a workload model from real usage and drive it with the right kind of thread group.',
    keywords=['workload model', 'pacing', 'open model', 'coordinated omission', 'mix'],
    recap='<p>Learn the real mix and peak from logs, convert it with Little’s Law, choose an open or closed model on purpose, and shape the load with properties.</p>',
    added='2026-12-04')
