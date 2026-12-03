# Setup 2.1: build and run the first test plan. Follows the JMeter 5.6.3 user manual "Building a Web Test Plan"
# (Thread Group, HTTP Request Defaults, Cookie Manager, HTTP Requests, a listener) and "Getting started" (debug in GUI
# mode, load test in CLI mode). The plan below is a real .jmx file. It was run with JMeter 5.6.3 against Brainy Shop
# (app/shop.py) when this page was built, and the output and table come from that run. Screenshots come from
# screens/gui.py with the same plan.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, shot, jplan, shop_card, term, cfg, gotcha
import jmx as J

chapter('jm-first')
K = Kit()

K.code('jtl', r'''
# A results file (.jtl) is CSV. Read a few real looking lines and summarise them per label.
import csv, io

jtl = """timeStamp,elapsed,label,responseCode,responseMessage,threadName,success,bytes,Latency,Connect
1764748800000,46,Home page,200,OK,Shoppers 1-1,true,527,41,17
1764748800050,22,Product list,200,OK,Shoppers 1-1,true,520,22,0
1764748801100,21,Home page,200,OK,Shoppers 1-2,true,527,21,1
1764748801130,23,Product list,200,OK,Shoppers 1-2,true,520,23,0
1764748802150,24,Home page,500,Server Error,Shoppers 1-3,false,180,24,1
"""
by = {}
for row in csv.DictReader(io.StringIO(jtl)):
    by.setdefault(row["label"], []).append(row)
for label, rows in by.items():
    times = [int(r["elapsed"]) for r in rows]
    errors = sum(r["success"] != "true" for r in rows)
    print(f"{label:13s} samples {len(rows)}  avg {sum(times) / len(times):5.1f} ms  errors {errors}")
''')

K.code('ramp', r'''
# Ramp-up: JMeter starts threads evenly over the ramp-up period
threads, ramp_s = 5, 5
for t in range(threads):
    print(f"thread {t + 1} starts at {t * ramp_s / threads:.1f} s")
''')

K.code('count', r'''
# How many samples will the first plan make?
threads, loops, samplers = 5, 2, 2
print("samples:", threads * loops * samplers)
# and roughly how long will it take, with a 1 s think time after each iteration?
iteration_s = 0.05 + 1.0
print("about", round(5 + loops * iteration_s, 1), "seconds including a 5 s ramp-up")
''')

FIRST = J.plan('Brainy Shop first test', [
    J.defaults('localhost', 8080),
    J.cookies(),
    J.group('Shoppers', users=5, ramp=5, loops=2, kids=[
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')]),
        J.http('Product list', '/api/products', kids=[J.assert_text('Blue Pen')]),
        J.timer(1000)]),
    J.view_tree(enabled=False)])

K.lesson('shop', 'Start the practice shop', f'''
{talk('Every plan in this subject runs against Brainy Shop, a tiny web shop written in plain Python that you run on your own computer. It has a home page, a login form with a hidden security token, and a small JSON API for products, a cart and orders. Download shop.py, open a terminal in that folder and run python3 shop.py. It listens on localhost port 8080. Leave that terminal open while you test, and press Control and C to stop it. Because it runs on your own computer, you are allowed to load test it as much as you like.')}
{shop_card()}
{term(['$ python3 shop.py', 'Brainy Shop is running on http://localhost:8080  (workers=8, work-ms=20). Press Ctrl+C to stop.'], 'Terminal 1: the practice shop')}
{table(['Address', 'What it returns'], [
    ['GET /', 'Home page (HTML) with product links'],
    ['GET /login, POST /login', 'Login form with a hidden csrf token, then a SESSION cookie'],
    ['POST /api/login', 'JSON with a bearer token. Password for every user: secret'],
    ['GET /api/products', 'JSON list of six products'],
    ['POST /api/cart, POST /api/orders', 'Need the bearer token'],
    ['GET /api/slow?ms=300', 'Waits 300 ms, for timing practice'],
    ['GET /health', 'JSON status UP']])}
''', kw=['practice server', 'Brainy Shop', 'localhost', 'shop.py', 'python3'])

K.lesson('build', 'Build the plan step by step in the GUI', f'''
{talk('Now build the first plan by hand, so you know every click. Open JMeter. Rename the Test Plan. Add a Thread Group with 5 threads, a ramp up of 5 seconds and 2 loops. Under the test plan add HTTP Request Defaults with server localhost and port 8080, so you do not repeat them in every request. Add an HTTP Cookie Manager. Under the thread group add two HTTP Requests, one for the path slash and one for slash api slash products. Under each, add a Response Assertion that checks for a word that must be in the page. Add a Constant Timer of 1000 milliseconds as a pause between iterations. Finally add a View Results Tree to see what happened, and save the plan.')}
{steps('Build the first test plan', [
    'Click Test Plan and type the name <b>Brainy Shop first test</b>.',
    'Right click Test Plan, Add, Config Element, <b>HTTP Request Defaults</b>. Server Name: localhost. Port Number: 8080.',
    'Right click Test Plan, Add, Config Element, <b>HTTP Cookie Manager</b>.',
    'Right click Test Plan, Add, Threads (Users), <b>Thread Group</b>. Name: Shoppers. Number of Threads: 5. Ramp-up period: 5. Loop Count: 2.',
    'Right click Shoppers, Add, Sampler, <b>HTTP Request</b>. Name: Home page. Method GET. Path: <code>/</code>. Leave server and port empty.',
    'Right click Home page, Add, Assertions, <b>Response Assertion</b>. Field: Text Response. Pattern Matching: Substring. Add the pattern <code>Brainy Shop</code>.',
    'Add a second HTTP Request named Product list with Path <code>/api/products</code>, and an assertion for <code>Blue Pen</code>.',
    'Right click Shoppers, Add, Timer, <b>Constant Timer</b> with Thread Delay 1000.',
    'Right click Test Plan, Add, Listener, <b>View Results Tree</b>. Save with Ctrl+S as first.jmx.'])}
{shot('gui-threadgroup.png', 'The Shoppers thread group: 5 threads, 5 seconds ramp-up, 2 loops.')}
{shot('gui-assertion.png', 'The tree with the Response Assertion under Home page.')}
{cfg('Thread Group fields used here', [
    ('Number of Threads (users)', '5', 'Five virtual users'),
    ('Ramp-up period (seconds)', '5', 'Start them over 5 seconds, one per second'),
    ('Loop Count', '2', 'Each user runs the requests twice'),
    ('Action after a Sampler error', 'Continue', 'Keep going when a request fails'),
    ('Same user on each iteration', 'ticked', 'Keep cookies and cache between loops')])}
{run('ramp')}
''', kw=['first test plan', 'Thread Group', 'HTTP Request', 'HTTP Request Defaults', 'Response Assertion', 'Constant Timer', 'View Results Tree', 'save jmx'])

K.lesson('gui', 'Run it in the GUI and read the results', f'''
{talk('With the shop running, press the green start button or Control and R. Watch the counter at the top right go up to 5 slash 5 and back to 0. Click View Results Tree. Each line is one sample, with a green shield for success and red for failure. Click one and the Sampler result tab shows the load time, connect time, latency, size, the response code and message. The Request tab shows exactly what was sent and the Response data tab shows what came back. That is how you debug a plan. A Summary Report listener gives one row per label with samples, average, min, max, standard deviation, error percent and throughput.')}
{shot('gui-run-sample.png', 'View Results Tree after a run: one sample selected, with load time, connect time, latency and the response code.')}
{shot('gui-run-summary.png', 'Summary Report of the same run: 10 samples per label, no errors.')}
{note('View Results Tree keeps every response in memory. Use it to debug with a few threads, then disable it (Ctrl+T) before any real load.', 'warn')}
''', kw=['run test', 'View Results Tree', 'Summary Report', 'sampler result', 'response data', 'debug'])

K.lesson('cli', 'Run it the right way: CLI mode', f'''
{talk('For real load, close the GUI and run from a terminal. The command jmeter dash n means no GUI, dash t names the test plan, and dash l names the results file to write. While it runs, JMeter prints a summary line, and at the end it prints the totals. Below is the real run of this exact plan against Brainy Shop, made when this page was built. The table under it is worked out from the results file, the same way JMeter’s Aggregate Report does. Every sample passed, and the home page was slower on the first request because the connection had to be opened.')}
{jplan('first', 'Your first plan, run for real', FIRST, notes=[
    ('HTTP Request Defaults', 'localhost and 8080 once for every request.'),
    ('HTTP Cookie Manager', 'Stores cookies per thread like a browser does.'),
    ('Shoppers', '5 threads, 5 s ramp-up, 2 loops.'),
    ('Response Assertion', 'Fails the sample if the text is missing, even with code 200.'),
    ('Think time 1000 ms', 'A pause before each request, so users behave like people.'),
    ('View Results Tree', 'Disabled (crossed out) for the CLI run, kept for debugging.')])}
{run('count')}
{run('jtl')}
''', kw=['CLI mode', 'non GUI', 'jmeter -n -t -l', 'results.jtl', 'summary line'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner builds and runs this plan. A student reads View Results Tree and the Summary Report and explains every column. A professional always debugs with one or two threads in the GUI, then runs load from the CLI with listeners off. An expert keeps plans small, named and in Git, with smoke runs in every build.')}
{ladder(
    '<p>Five pretend shoppers open two pages twice.</p>',
    '<p>Thread group fields, defaults, assertions, timers, View Results Tree, Summary Report.</p>',
    '<p>Debug in the GUI with few threads, run load in CLI mode, read the results file.</p>',
    '<p>Plans as code reviewed in Git, smoke runs in CI, assertions on every request.</p>')}
{grow('Build and run the first plan.', 'Debug with View Results Tree.', 'Run everything from the CLI.')}
{deep('why add assertions from day one', '<p>A server can answer 200 OK with an error page, a login page or an empty list. Without assertions, JMeter counts these as successes and the test looks perfect while users would see failures. A cheap text check on every request turns these into real errors.</p>')}
''', kw=['beginner', 'expert', 'assertions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Practice shop</b>: python3 shop.py on localhost:8080. Only load test what you own.',
    '<b>First plan</b>: Defaults, Cookie Manager, Thread Group (5 threads, 5 s ramp-up, 2 loops), two HTTP Requests with assertions, a timer.',
    '<b>Debug</b> in the GUI with View Results Tree, then disable it.',
    '<b>Run load</b> with <code>jmeter -n -t first.jmx -l results.jtl</code>.',
    '<b>Samples</b> = threads &times; loops &times; samplers.'],
    'Setup 2.2: properties, variables and plugins.')}
{files('Two tasks: count samples and summarise a results file.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does -n mean in jmeter -n -t plan.jmx?', ['New plan', 'No GUI (CLI mode)', 'Number of threads', 'Network'], 1, 'Non GUI.', '-t is the plan, -l the results file.')
K.quiz('e', 'HTTP Request Defaults lets you', ['Skip assertions', 'Set server and port once for every request', 'Add users', 'Save results'], 1, 'Defaults.', 'Requests leave those fields empty.')
K.quiz('e', 'A green shield in View Results Tree means', ['The sample failed', 'The sample succeeded', 'The test stopped', 'A timer ran'], 1, 'Success.', 'Red means a failure.')
K.quiz('m', '5 threads, 2 loops, 2 samplers. How many samples?', ['10', '20', '4', '7'], 1, 'Multiply.', '5 &times; 2 &times; 2 = 20.')
K.quiz('m', '5 threads with 5 s ramp-up start', ['All at once', 'About one per second', 'One per minute', 'Randomly'], 1, 'Evenly spread.', 'Ramp-up divided by threads.')
K.quiz('m', 'Why disable View Results Tree before a load test?', ['It is ugly', 'It keeps every response in memory and slows JMeter', 'It changes results', 'It is not allowed'], 1, 'Memory.', 'Ctrl+T toggles an element.')
K.quiz('m', 'Which tab of View Results Tree shows what was sent?', ['Sampler result', 'Request', 'Response data', 'Parsed'], 1, 'Request.', 'Response data shows what came back.')
K.quiz('h', 'A page answers 200 OK with "Service unavailable" text. Without an assertion JMeter counts it as', ['A failure', 'A success', 'Skipped', 'A timeout'], 1, 'Only codes count.', 'Assertions catch wrong content.')
K.quiz('h', 'Why was the first Home page request slower than later ones?', ['Bad luck', 'The first request had to open the connection (connect time)', 'Assertions are slow', 'The timer'], 1, 'Connect time.', 'Later requests reuse the kept alive connection.')
K.quiz('h', 'Same user on each iteration, when ticked, means', ['Only one thread', 'Cookies and cache are kept between loops of a thread', 'All threads share one cookie', 'The test loops forever'], 1, 'Like one person.', 'Untick it to start each loop as a new user.')
K.quiz('x', 'Interview: how do you run a JMeter plan you built in the GUI as a real load test?', ['Press start in the GUI with 1,000 threads', 'Debug with 1 to 2 threads in the GUI, disable heavy listeners, save, then run jmeter -n -t plan.jmx -l results.jtl -e -o report from a terminal', 'Email it to the server team', 'Convert it to Python'], 1, 'GUI to build, CLI to run.', 'The -e -o options also build the HTML report.')

K.calc('e', '5 threads, 5 s ramp-up. Seconds between thread starts?', '1', 'Ramp-up over threads.', ['5 s.', '/ 5 threads.', eq('1 s')], check=1)
K.calc('e', '10 threads, 3 loops, 4 samplers. Samples?', '120', 'Multiply.', ['10 &times; 3 = 30.', '&times; 4.', eq('120 samples')], check=120)
K.calc('m', '20 threads, 60 s ramp-up. When does thread 11 start, in seconds?', '30', '(n - 1) &times; ramp / threads.', ['Gap: 60 / 20 = 3 s.', '(11 - 1) &times; 3.', eq('30 s')], check=30)
K.calc('m', '20 samples took a total of 560 ms. Average ms?', '28', 'Total over count.', ['560.', '/ 20.', eq('28 ms')], check=28)
K.calc('h', 'One iteration has 2 requests of 25 ms and a 1,000 ms timer. How long do 2 loops take for one thread in ms?', '2100', 'Per loop times loops.', ['Per loop: 25 + 25 + 1,000 = 1,050.', '&times; 2.', eq('2,100 ms')], check=2100)
K.calc('h', '20 samples over 6.5 s from first start to last end. Throughput per second? 1 decimal.', '3.1', 'Samples over time.', ['20 / 6.5.', '= 3.08.', eq('3.1 per second')], check=round(20 / 6.5, 1))

K.assign('samples', 'e', 'How many samples?',
         '<p>Write <code>samples(threads, loops, samplers)</code> that returns how many samples a simple plan makes.</p>',
         '''
def samples(threads, loops, samplers):
    # your code here
    pass
''', [('samples(5, 2, 2)', 20), ('samples(1, 1, 1)', 1), ('samples(100, 10, 3)', 3000)],
         '''
def samples(threads, loops, samplers):
    return threads * loops * samplers
''', 'Multiply all three.', '<p>Knowing the count lets you check the run finished completely.</p>')
K.assign('starts', 'm', 'When does each thread start?',
         '<p>Write <code>starts(threads, ramp)</code> that returns a list of start times in seconds, one per thread: thread i (from 0) starts at i * ramp / threads, rounded to 2 decimals.</p>',
         '''
def starts(threads, ramp):
    # your code here
    pass
''', [('starts(5, 5)', [0.0, 1.0, 2.0, 3.0, 4.0]), ('starts(3, 1)', [0.0, 0.33, 0.67]), ('starts(2, 0)', [0.0, 0.0])],
         '''
def starts(threads, ramp):
    return [round(i * ramp / threads, 2) for i in range(threads)]
''', 'One value per thread with a list comprehension.', '<p>This is how JMeter spreads thread starts over the ramp-up period.</p>')

K.must('Practice server', 'python3 shop.py runs Brainy Shop on localhost:8080. Only load test systems you own.')
K.must('First plan', 'HTTP Request Defaults (server, port), Cookie Manager, Thread Group (threads, ramp-up, loops), HTTP Requests with Response Assertions, a timer.')
K.must('Debug', 'View Results Tree: Sampler result, Request, Response data. Disable it with Ctrl+T before load.')
K.must('CLI', 'jmeter -n -t plan.jmx -l results.jtl. -n no GUI, -t plan, -l results file.')
K.must('Counts', 'Samples = threads x loops x samplers. Thread i starts at i x ramp / threads.')

T = K.topic(
    slug='jm-first', topic='jm-first', step=(2, 'Your first plan and settings', 'jm-s2', 'Build and run a real test plan, then learn how JMeter is configured.', 'Setup and first plan'),
    title='Your first test plan: build it, debug it and run it for real', short='Your first test plan', badge='2.1', minutes=45,
    lead='Start the Brainy Shop practice server, build a test plan click by click in the GUI, debug it with View Results Tree and Summary Report, then run it in CLI mode, with the real output of that run.',
    desc='first JMeter test plan, Brainy Shop, Thread Group, ramp-up, loop count, HTTP Request, HTTP Request Defaults, Cookie Manager, Response Assertion, Constant Timer, View Results Tree, Summary Report, CLI mode, jmeter -n -t -l, jtl',
    summary='Build, debug and run a real JMeter test plan against a practice shop.',
    keywords=['first test plan', 'Thread Group', 'HTTP Request', 'View Results Tree', 'CLI'],
    recap='<p>Build the plan in the GUI, debug it with a few threads in View Results Tree, then run the real load with jmeter -n -t plan.jmx -l results.jtl.</p>',
    added='2026-12-03')
