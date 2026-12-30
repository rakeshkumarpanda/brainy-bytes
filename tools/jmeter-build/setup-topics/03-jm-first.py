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
<h3>A swimming pool of your own</h3>
<p>If you want to learn swimming, you do not jump into the harbour. There are ships there, and the harbour master will be angry. You go into a pool in which you may splash as much as you like.</p>
<p>For load tests this is even more important. A test against somebody else&rsquo;s website is not a splash but something for which one can be punished. So before you build your first plan you need a pool. It is called Brainy Shop and is a small online shop, written in Python, which runs on your own computer. Nobody apart from you can see it.</p>
{shop_card()}
<h3>Filling the pool</h3>
<p>Download the file, open a terminal in the same folder, and start it.</p>
{term(['$ python3 shop.py', 'Brainy Shop is running on http://localhost:8080  (workers=8, work-ms=20). Press Ctrl+C to stop.'], 'Terminal 1: the practice shop')}
<p>One single line comes back, and then nothing happens. Beginners think that it has frozen. On the contrary. It is standing at the counter and waiting for customers. Leave this window open. If you close it, you close the shop. For JMeter you open a second one.</p>
<p>The line contains three details. The address, localhost with the number 8080: localhost means &ldquo;this computer here&rdquo;, and 8080 is the door. Then workers=8: eight people are serving. And work-ms=20: each needs 20 milliseconds per customer. You can calculate its capacity from this. 8 × 1,000 ÷ 20 = 400 per second. Later you will turn these two screws in order to make the shop slow on purpose.</p>
<p>Now open http://localhost:8080 in your browser. Look at the shop with your own eyes before you send 100 virtual people into it. This sounds obvious. But many people test pages that they have never opened.</p>
{table(['Address', 'What it returns'], [
    ['GET /', 'Home page (HTML) with product links'],
    ['GET /login, POST /login', 'Login form with a hidden csrf token, then a SESSION cookie'],
    ['POST /api/login', 'JSON with a bearer token. Password for every user: secret'],
    ['GET /api/products', 'JSON list of six products'],
    ['POST /api/cart, POST /api/orders', 'Need the bearer token'],
    ['GET /api/slow?ms=300', 'Waits 300 ms, for timing practice'],
    ['GET /health', 'JSON status UP']])}
<h3>What is on offer</h3>
<p>Go through the addresses once. The start page. The sign-in with a hidden token, which will play a large part in a later chapter. The list of products, as data and not as a page. Basket and order, for which one has to show a pass. A page that is slow on purpose. And /health, on which there is only &ldquo;I am alive&rdquo;.</p>
<p>In the next lesson you will use two of them, the start page and the products.</p>
''', kw=['practice server', 'Brainy Shop', 'localhost', 'shop.py', 'python3'])

K.lesson('build', 'Build the plan step by step in the GUI', f'''
<h3>Assembling a shelf</h3>
<p>There are two kinds of people who assemble a shelf. The first read the instructions once completely, sort the screws, and then begin. The others have two screws left over at the end.</p>
<p>The nine steps below are complete. But before you begin with the first one, you should know what it is going to be.</p>
<p>What we want to say is, &ldquo;Five people come within five seconds. Each looks at the start page and then at the product list, and does this twice. Between the clicks they take a breath. And each time we check whether the right page came.&rdquo;</p>
<p>That is all. Each of the nine steps is a part of these sentences.</p>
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
<h3>Why each step is there</h3>
<p>Step 1 gives the plan a name. In half a year you will have 30 plans.</p>
<p>Step 2, the defaults: the address of the shop, once. In steps 5 and 7 the fields for server and port are therefore left empty. This is right, even if it looks wrong.</p>
<p>Step 3, the cookies. A real browser remembers a small slip that the shop gives it. Without it, you are a stranger with each click. In this first plan you would not notice if it were missing. In the next one you would. So get into the habit straight away.</p>
<p>Step 4, the people.</p>
<p>Step 5, the first click.</p>
<p>Step 6 is the one that beginners leave out. The assertion looks for the words &ldquo;Brainy Shop&rdquo; in the page. Without it, JMeter only sees that something came back with the number 200, &ldquo;everything all right&rdquo;. But an empty page, or a page on which it says, &ldquo;We are closed for maintenance,&rdquo; often has the number 200 as well. It is like a parcel. That something has been delivered does not mean that the right thing is inside.</p>
<p>Step 8, taking a breath.</p>
<p>And step 9, somebody who writes it down.</p>
{shot('gui-threadgroup.png', 'The Shoppers thread group: 5 threads, 5 seconds ramp-up, 2 loops.')}
{shot('gui-assertion.png', 'The tree with the Response Assertion under Home page.')}
<h3>The five numbers of the thread group</h3>
{cfg('Thread Group fields used here', [
    ('Number of Threads (users)', '5', 'Five virtual users'),
    ('Ramp-up period (seconds)', '5', 'Start them over 5 seconds, one per second'),
    ('Loop Count', '2', 'Each user runs the requests twice'),
    ('Action after a Sampler error', 'Continue', 'Keep going when a request fails'),
    ('Same user on each iteration', 'ticked', 'Keep cookies and cache between loops')])}
<p>The two most important are the first two. Five people and a ramp up of five seconds. How do they come in?</p>
{run('ramp')}
<p>The first at 0.0, the second at 1.0, the last at 4.0. So not at 5. The five seconds are divided by five people, and the first one is allowed to go at once. If you had entered 0, they would all have come through the door in the same moment. This is hardly ever what you want. In real life 500 people do not click within the same millisecond, and the server would be dealing with 500 new connections before it has even served the first one.</p>
<p>As a rule of thumb for small tests: at first make the ramp up in seconds as large as the number of people. Later you will be more precise about it.</p>
<h3>The smaller settings and what they do</h3>
<p>Below the two large numbers there are some more fields, and it is worth knowing them, because they often explain why a plan behaves oddly.</p>
<p>The loop count says how many rounds each person makes. If you tick &ldquo;Infinite&rdquo; next to it, they never stop, and then you have to say somewhere else when it is over. We take two, since we want to be able to count.</p>
<p>&ldquo;Same user on each iteration&rdquo; is ticked. It means that the person keeps their slip, the cookie, in the second round. If you take the tick away, somebody new comes through the door in each round. For a shop in which people look at several things, the first is right. For a page on which one is a stranger every time, the second.</p>
<p>And above that there is the question of what is to happen if a request goes wrong. &ldquo;Continue&rdquo; means that the person goes on as if nothing had happened. This is all right for our two pages. If the first page were a sign-in, it would be senseless to go on without it. We will come to that later.</p>
<h3>Checking before the start</h3>
<p>Before you press the arrow, go through the tree from the top to the bottom with your finger and tell somebody next to you what each element does. &ldquo;Here is the address. Here are the cookies. Here five people come. They look at the start page, and we check whether it is the right one.&rdquo; If you get stuck at one of them, you have found the place that you have not yet understood. If nobody is there, tell it to the houseplant. It sounds silly, and it works.</p>
''', kw=['first test plan', 'Thread Group', 'HTTP Request', 'HTTP Request Defaults', 'Response Assertion', 'Constant Timer', 'View Results Tree', 'save jmx'])

K.lesson('gui', 'Run it in the GUI and read the results', f'''
<h3>The first lap in the empty car park</h3>
<p>You have built it. Now drive, but slowly and with an eye on everything. For this the window is just right.</p>
<p>Is the shop running? Then press the green arrow. At the top right the counter goes from 0/5 to 1/5, 2/5, up to 5/5, and back to 0. After eight seconds it is over. If this happens too quickly, press Ctrl and R once more, and look only at the counter.</p>
{shot('gui-run-sample.png', 'View Results Tree after a run: one sample selected, with load time, connect time, latency and the response code.')}
<h3>Reading a single slip</h3>
<p>Click on View Results Tree. On the left there is a list of small shields, green or red. Each one is a request. Click on the first.</p>
<p>Load time is the whole duration. Connect time, the way to the counter. Latency, until the first word came. You know all three from the chapter on the numbers. With the first request, connect is larger than with the second, because the door had to be opened first. After that it stays open.</p>
<p>Then change to the tab &ldquo;Request&rdquo;. There it says what JMeter really sent, letter by letter. And in &ldquo;Response data&rdquo;, what came back. These two tabs are the most valuable tool that you have for looking for faults. When something is red, do not guess. Read what was asked, and read what was answered. In eight of ten cases it is written there quite plainly: &ldquo;Unknown page /api/product&rdquo;. An s was missing.</p>
<h3>Now break something</h3>
<p>Do this once on purpose. It is the best exercise in this whole chapter. Change the word in the assertion from &ldquo;Brainy Shop&rdquo; to &ldquo;Brainy Shoe&rdquo; and start it again. The shields turn red, although the page came. Open one of them. Under the request there is now a line which says that the text was expected to contain &ldquo;Brainy Shoe&rdquo;.</p>
<p>Then stop the shop with Ctrl and C and start the test. Red again. But this time it says &ldquo;Connection refused&rdquo;. Two kinds of red with two completely different reasons. Somebody who has seen them both on a quiet afternoon does not mix them up on an exciting morning. Put everything back to what it was before.</p>
{shot('gui-run-summary.png', 'Summary Report of the same run: 10 samples per label, no errors.')}
<h3>The summary</h3>
<p>The Summary Report has one row for each name. Ten times start page, ten times product list. Why ten? Five people, two rounds each. If you see another number, you know at once that something is different from what you had planned.</p>
{note('View Results Tree keeps every response in memory. Use it to debug with a few threads, then disable it (Ctrl+T) before any real load.', 'warn')}
<h3>The order in which to look</h3>
<p>When something is red, always go in the same order. First the code. 404 means that the page does not exist, so there is a mistake in the path. 500 means that the server stumbled. No code at all, and in its place a sentence with &ldquo;Connection&rdquo;, means that you did not even get through to the server.</p>
<p>Then the request. Is the address right, is the port right, was something sent that should not have been? Then the answer. Read the first lines, not all of it. And only at the very end look at your assertion, since it may be the one that is wrong. In half of all cases a letter is missing in the expected text, and the server did everything right.</p>
<p>With this order it takes less than a minute. Without an order you change three things at once, it works again, and you do not know which of them it was.</p>
''', kw=['run test', 'View Results Tree', 'Summary Report', 'sampler result', 'response data', 'debug'])

K.lesson('cli', 'Run it the right way: CLI mode', f'''
<h3>Taking the measuring tape and not the camera crew</h3>
<p>Imagine that somebody wants to measure how fast a runner is, and takes along a film crew that runs next to her, with lights and a microphone. She will be slower. And it is not her fault.</p>
<p>The window of JMeter is this film crew. It has to draw, scroll and store while it is supposed to measure. With five users this does not matter. With 500 it does. So you close the window and start the test from the terminal.</p>
<p>jmeter -n -t first.jmx -l results.jtl</p>
<p>Read it as a sentence. n: no window. t: this is the test. l: write the log, so the results, into this file.</p>
{jplan('first', 'Your first plan, run for real', FIRST, notes=[
    ('HTTP Request Defaults', 'localhost and 8080 once for every request.'),
    ('HTTP Cookie Manager', 'Stores cookies per thread like a browser does.'),
    ('Shoppers', '5 threads, 5 s ramp-up, 2 loops.'),
    ('Response Assertion', 'Fails the sample if the text is missing, even with code 200.'),
    ('Think time 1000 ms', 'A pause before each request, so users behave like people.'),
    ('View Results Tree', 'Disabled (crossed out) for the CLI run, kept for debugging.')])}
<h3>Reading what comes back</h3>
<p>&ldquo;summary = 20 in 00:00:08 = 2.5/s Avg: 22 Min: 21 Max: 39 Err: 0 (0.00%)&rdquo;.</p>
<p>20 requests in 8 seconds. 2.5 per second. On average 22 ms, the fastest 21, the slowest 39. No errors.</p>
<p>Is this plausible? You should ask yourself this with every result.</p>
{run('count')}
<p>The small program says beforehand: 5 × 2 × 2 = 20 samples. Correct. But for the duration it says about 7.1 seconds, and it was 8. Who made a mistake?</p>
<p>The program did. It assumes one pause per round. But the timer hangs at the level of the thread group, and in the group there are two requests. So it applies to both, and there are two pauses per round. Let us calculate it anew. The last person comes in at second 4. They make four requests, with a pause of 1 second before each, and four times about 0.02 seconds for the answer:</p>
<p>4 + 4 × (1 + 0.02) = 8.1 seconds</p>
<p>This fits. And you have just done what a professional does. A number was a little different from what was expected. They did not say, &ldquo;Well, more or less.&rdquo; They asked why, and found out something about their own plan.</p>
<h3>The table under it</h3>
<p>The start page took 24 ms on average, the products 21. But look at the line of the start page: the median is 22, the maximum 39. A single request took much longer than the others. It was the very first one, for which a connection had to be opened. If you calculate an average from ten values, one such outlier is enough to shift it.</p>
<p>The throughput in the table is 2.8 per second, and in the terminal it says 2.5. It is not an error either. The table counts from the start of the first request to the end of the last. The terminal counts the whole run, together with the time before the first request. So with every number you should know from where to where the watch was running.</p>
{run('jtl')}
<h3>What is in the results file</h3>
<p>results.jtl is a simple table with commas. The program reads five rows of such a file and adds them up by name. &ldquo;Home page: samples 3, avg 30.3 ms, errors 1&rdquo;.</p>
<p>(46 + 21 + 24) ÷ 3 = 30.3</p>
<p>With this you see that no magic is needed for a report. Everything that the beautiful dashboards show later on comes from this file. If you keep it, you can still make a new report from it in a year&rsquo;s time. If you lose it, the test never took place.</p>
<p>One row in it is instructive: the start page with the number 500, &ldquo;Server Error&rdquo;, took 24 ms. It is just as fast as the good ones. Nobody would notice from the times that somebody got an error page. This is why there is always a column for the errors next to the one for the time.</p>
<h3>When the numbers are not the same on your computer</h3>
<p>You will build the same plan and get other times, perhaps 24 ms in place of 21, or 35. This is as it should be. Your computer is a different one, and at the same moment it is doing other things as well. What has to be the same are the counts: 20 samples, ten for each page, no errors. And the length should be about eight seconds, since this is determined by your pauses and not by the speed of the computer.</p>
<p>So get used to dividing the results into two kinds. Some numbers follow from your plan, and you can calculate them beforehand. If they are not right, the plan is wrong. The others are the actual measurement. You could not have known them, and this is why you are doing the whole thing.</p>
<p>If you want to know how much the second kind varies, run the test three times one after another without changing anything. Write down the average each time. If you get 22, 21 and 23, then a difference of 1 means nothing at all. Later, when somebody says, &ldquo;The new version is 1 ms faster,&rdquo; you will smile and ask how often they measured.</p>
''', kw=['CLI mode', 'non GUI', 'jmeter -n -t -l', 'results.jtl', 'summary line'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Five pretend shoppers open two pages twice.</p>',
    '<p>Thread group fields, defaults, assertions, timers, View Results Tree, Summary Report.</p>',
    '<p>Debug in the GUI with few threads, run load in CLI mode, read the results file.</p>',
    '<p>Plans as code reviewed in Git, smoke runs in CI, assertions on every request.</p>')}
{grow('Build and run the first plan.', 'Debug with View Results Tree.', 'Run everything from the CLI.')}
{deep('why add assertions from day one', '<p>A server can answer 200 OK with an error page, a login page or an empty list. Without assertions, JMeter counts these as successes and the test looks perfect while users would see failures. A cheap text check on every request turns these into real errors.</p>')}
<h3>A second example: testing a new bus line</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A town is planning a new bus line, number 14, from the station to the hospital. Before it is announced, Mrs Haddad from the transport office wants to test it.</p>
<p>First she needs a road on which she may practise. On Sunday morning at six there is nobody on the streets, and she has asked for permission. This is the pool.</p>
<p>Then she writes down what is to be tested, in one sentence. &ldquo;Five passengers get on, one minute apart, each goes to the hospital and back, twice.&rdquo; Then she writes the settings on a sheet once so that nobody has to ask: line 14, ticket 2.50, driver Tarek. These are the defaults.</p>
<p>Each passenger gets a card on which they are to note something. Not only, &ldquo;The bus came.&rdquo; It should say, &ldquo;I got off, and I was standing in front of the hospital.&rdquo; Tarek laughs. &ldquo;Where else?&rdquo; On the first journey three passengers note down that they are standing in front of the old hospital, which was closed two years ago. The bus was punctual, friendly and clean. Without the question about the place it would have passed. This is the assertion.</p>
<p>For the first round Mrs Haddad goes along herself. She sits at the front, looks at everything, asks, has the bus stop. The bus is therefore eleven minutes late. This does not matter. She does not want to measure on this trip. She wants to understand. This is the window with the green arrow.</p>
<p>Then she gets off. The second round is driven without her, without stopping, without questions. The passengers write down their times. This is the CLI. She sits in the café with a coffee, and waits for the slips.</p>
<p>Before that she has calculated: 5 passengers, 2 journeys there and back, so 20 slips. She gets 20. If it had been 19, she would have looked for the missing one before reading a single time.</p>
<p>By her calculation it should have been finished after 71 minutes. It took 80. She does not say, &ldquo;Roughly right.&rdquo; She puts the slips next to each other. At every stop the bus waited for a minute. She had only allowed for a minute at the last one. It was not the traffic and not Tarek. It was a sentence in her own plan: &ldquo;The driver waits for one minute at stops.&rdquo; She had meant the final stop.</p>
<p>She keeps the slips in an envelope with the date. In spring there are road works, and somebody claims that the bus always used to take that long. She takes out the envelope.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The first plan is only a toy, for a real one you need something completely different.&rdquo; Look at what is in it: people who come in gradually, defaults in one place, cookies, a check of the content, pauses, a run without a window, a file with results. A plan for a large company has 200 requests and not two, and it has data and sign-ins in addition. But it consists of the same seven things. If one of these is missing in a large plan, then it is usually the reason why nobody believes the result.</p>
''', kw=['beginner', 'expert', 'assertions'])

K.lesson('recap', 'Chapter summary', f'''
<p>Build the plan yourself from beginning to end without downloading it. Then change exactly one thing each time and say beforehand what will come out: 10 people in place of 5. 4 rounds in place of 2. The timer below the start page only. For each write down the expected number of samples and the expected duration, run it from the terminal, and compare. If you are more than half a second out, look for the reason.</p>
<p>After that open results.jtl in a spreadsheet and find the slowest row. Can you explain why it was precisely this one?</p>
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
