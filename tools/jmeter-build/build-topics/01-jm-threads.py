# Build 1.1: thread groups. Facts from the JMeter 5.6.3 component reference (Thread Group, setUp Thread Group,
# tearDown Thread Group, Open Model Thread Group, validation mode) and the Custom Thread Groups plugin
# (jpgc-casutg 3.1.1 from Maven Central, Concurrency Thread Group fields as shown in its GUI). All three plans ran for
# real with JMeter 5.6.3 against Brainy Shop when this page was built.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, shot
import jmx as J

chapter('jm-threads')
K = Kit()

K.code('starts', r'''
# Classic Thread Group: when does each thread start, and when does the test end?
threads, ramp, duration = 10, 100, 300
gap = ramp / threads
for i in [0, 1, 2, 9]:
    print(f"thread {i + 1:2d} starts at {i * gap:5.1f} s")
print("the 10th thread starts at", 9 * gap, "s, not", ramp, "s")
print("all threads stop at", duration, "s (loops set to infinite)")
''')

K.code('closed', r'''
# Closed model: a thread sends the next request only after the last one came back.
# So the request rate depends on how fast the server answers.
threads, think_ms = 10, 1000
for resp_ms in [100, 500, 2000]:
    rate = threads * 1000 / (resp_ms + think_ms)
    print(f"response {resp_ms:4d} ms  ->  {rate:4.1f} requests per second")
print("A slower server gets fewer requests. Real shoppers do not slow down like that.")
''')

K.code('stairs', r'''
# Concurrency Thread Group: target 6, ramp-up 6 s, 3 steps, hold 4 s
target, ramp, steps, hold = 6, 6, 3, 4
for t in range(0, ramp + hold, 1):
    if t >= ramp:
        level = target
    else:
        level = target * (t // (ramp // steps) + 1) // steps
    print(f"second {t}: {level} threads " + "#" * level)
''')

LIFE = J.plan('Lifecycle of a test', [
    J.defaults('localhost', 8080),
    J.group('setUp: check the shop is up', 1, kind='SetupThreadGroup', kids=[
        J.http('Health check', '/health', kids=[J.assert_text('UP')])]),
    J.group('Shoppers', users=3, ramp=3, loops=-1, duration=8, kids=[
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')]),
        J.timer(500)]),
    J.group('tearDown: read server stats', 1, kind='PostThreadGroup', kids=[
        J.http('Server stats', '/api/stats')])])

STAIRS = J.plan('Concurrency stairs', [
    J.defaults('localhost', 8080),
    J.concurrency('Stairs to 6 users', 6, ramp=6, steps=3, hold=4, kids=[
        J.http('Slow page 200 ms', '/api/slow?ms=200')])])

OPEN = J.plan('Open model arrivals', [
    J.defaults('localhost', 8080),
    J.open_model('Arrivals 5 per second', 'rate(5/sec) random_arrivals(10 sec) pause(2 sec)', kids=[
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')])])])

K.lesson('what', 'A thread is one pretend user', f'''
{talk('Every virtual user in JMeter is a thread. A thread is a small worker inside the Java program that runs the steps of your plan from top to bottom, again and again, and waits for every answer before it sends the next request, just like a person who waits for a page before clicking. A Thread Group is a crowd of these users who all do the same thing. Real websites have different crowds: some people only browse, a few buy. So a real plan often has two or three thread groups, one per crowd, each with its own number of users.')}
{table(['Real life', 'In JMeter'], [
    ['One shopper', 'One thread'],
    ['A crowd of shoppers doing the same thing', 'A Thread Group'],
    ['Shoppers arriving over the first minutes', 'Ramp-up period'],
    ['How many times each shopper repeats the trip', 'Loop Count'],
    ['How long the shop stays open for the test', 'Duration in the thread lifetime'],
    ['Browsers and buyers', 'Two thread groups with different numbers of threads']])}
{note('A thread name like <code>Shoppers 1-3</code> means thread group number 1, thread number 3. You see it in View Results Tree and in the results file.', 'tip')}
''', kw=['thread', 'virtual user', 'Thread Group', 'crowd', 'thread name'])

K.lesson('fields', 'Every field of the Thread Group', f'''
{talk('Here are all the settings of the normal Thread Group, in the order you see them on screen. The action after a sampler error decides what a thread does when a request fails. Continue is the usual choice for load tests. Start Next Thread Loop is good when one failed step makes the rest of the journey pointless, for example a failed login. Number of threads, ramp-up and loop count you already know. Same user on each iteration keeps cookies between loops. Delay thread creation until needed saves memory when the ramp-up is long. Specify thread lifetime lets you set a duration in seconds and a startup delay.')}
{shot('gui-threadgroup.png', 'The Thread Group screen in JMeter 5.6.3.')}
{cfg('Thread Group fields', [
    ('Action to be taken after a Sampler error', 'Continue', 'Or Start Next Thread Loop, Stop Thread, Stop Test, Stop Test Now'),
    ('Number of Threads (users)', '10', 'How many virtual users'),
    ('Ramp-up period (seconds)', '100', 'Time to start all of them. Thread 10 starts at 90 s'),
    ('Loop Count', 'Infinite', 'Repeat until the duration ends. Or a number like 5'),
    ('Same user on each iteration', 'ticked', 'Keep cookies and cache between loops'),
    ('Delay Thread creation until needed', 'ticked', 'Create each thread only when it is due to start'),
    ('Specify Thread lifetime, Duration (seconds)', '300', 'Stop every thread after 5 minutes'),
    ('Specify Thread lifetime, Startup delay (seconds)', '0', 'Wait before this group starts')])}
{run('starts')}
{gotcha('Duration is only checked between samples. JMeter does not cut off a request that is waiting for an answer, so a test can end a little later than the duration says.')}
{deep('validate a thread group in one click', '<p>Right click a Thread Group and choose <b>Validate</b>. JMeter runs it with one thread, one iteration and no timers, which is the quickest way to check a plan works before a real run. The numbers come from properties such as <code>testplan_validation.nb_threads_per_thread_group</code> that you can change in user.properties. Right click also offers Start and Start no pauses for only the selected groups.</p>')}
''', kw=['Thread Group fields', 'action after sampler error', 'ramp-up', 'loop count', 'infinite', 'duration', 'startup delay', 'delay thread creation', 'validate'])

K.lesson('life', 'setUp and tearDown thread groups', f'''
{talk('Some work must happen once before the test and once after it. A setUp Thread Group runs before all normal thread groups start. Use it to check the system is up, create test data or fetch a token for everybody. A tearDown Thread Group runs after all normal thread groups are done. Use it to clean up or collect server numbers. In the real run below, the setUp group checked the health page, three shoppers then opened the home page for eight seconds, and the tearDown group read the server statistics. Look at the sample counts: one health check, one stats call, and many home page visits.')}
{jplan('life', 'setUp, main and tearDown in one plan', LIFE, notes=[
    ('setUp Thread Group', '1 thread, runs first. Checks /health says UP.'),
    ('Shoppers', '3 threads, 3 s ramp-up, infinite loops, duration 8 s, think time 500 ms.'),
    ('tearDown Thread Group', '1 thread, runs after Shoppers have stopped.')])}
{note('tearDown does not run when you stop a test with the Stop button. After a graceful Shutdown it runs only when the Test Plan option <b>Run tearDown Thread Groups after shutdown of main threads</b> is ticked.', 'warn')}
''', kw=['setUp Thread Group', 'tearDown Thread Group', 'test data', 'lifecycle', 'Run tearDown after shutdown'])

K.lesson('models', 'Closed and open workload models', f'''
{talk('The classic Thread Group is a closed model. A fixed number of users each wait for an answer before the next click. If the server slows down, every user waits longer, and the number of requests per second drops on its own. That sounds kind, but it hides problems, because real shoppers on a sale day do not wait for each other. They keep arriving. An open model starts new users at a fixed rate, no matter how slow the server is. If the server falls behind, the number of busy users grows, which is exactly what happens in real life. Use the animation to compare the shapes.')}
{viz('jmthreads')}
{run('closed')}
{table(['', 'Closed model', 'Open model'], [
    ['You set', 'Number of users', 'Arrivals per second'],
    ['Slow server means', 'Fewer requests per second', 'More users waiting at the same time'],
    ['Good for', 'Apps with a known number of users, like staff in an office', 'Public websites, APIs, sale days'],
    ['JMeter elements', 'Thread Group, Concurrency Thread Group', 'Open Model Thread Group, Arrivals Thread Group (plugin)']])}
{see('jmeter', 'jm-workload', 'Workload models in depth', 'Pro 2: how to turn real traffic numbers into a model.')}
''', kw=['closed model', 'open model', 'arrival rate', 'coordinated omission', 'workload'])

K.lesson('open', 'The Open Model Thread Group', f'''
{talk('Since JMeter 5.5 there is an Open Model Thread Group. It is still marked experimental. Instead of a number of threads you type a schedule. rate 5 per second, random arrivals 10 seconds means about five new users arrive each second for ten seconds, at random moments like real people. Each arrival runs the children once. A rate at the end of a step makes the load climb or fall in a straight line. The pause at the end matters. The group stops threads as soon as the schedule ends, so the last requests can be cut off. A short pause gives them time to finish. Below is the real run of this schedule.')}
{table(['Schedule', 'Meaning'], [
    ['<code>rate(10/sec) random_arrivals(1 min)</code>', 'Constant 10 new users per second for 1 minute'],
    ['<code>rate(0) random_arrivals(1 min) rate(10/sec)</code>', 'Climb from 0 to 10 per second over 1 minute'],
    ['<code>rate(10/sec) random_arrivals(1 min) pause(2 sec)</code>', 'Hold, then give running users 2 s to finish'],
    ['<code>rate(${__P(rate,5)}/sec) random_arrivals(${__P(dur,60)} sec)</code>', 'Read the numbers from properties'],
    ['<code>/* a comment */</code> and <code>// a comment</code>', 'Comments inside the schedule']])}
{jplan('open', 'Five arrivals per second for ten seconds', OPEN, notes=[
    ('Open Model Thread Group', 'Schedule rate(5/sec) random_arrivals(10 sec) pause(2 sec).'),
    ('Home page', 'Each arrival opens the home page once.')])}
{gotcha('Without the pause, the last arrival of a test run made while building this page failed with Socket closed, because the group stopped its thread in the middle of the request. Always end an open model schedule with a short pause.')}
''', kw=['Open Model Thread Group', 'schedule', 'rate', 'random_arrivals', 'pause', 'experimental'])

K.lesson('plugin', 'Concurrency and Ultimate thread groups (plugins)', f'''
{talk('Many teams use the Custom Thread Groups plugin. Install it with the Plugins Manager, the id is jpgc dash casutg. Its Concurrency Thread Group says how many users should be busy, the target concurrency, and climbs to it in stairs. It replaces a thread that ends, so the level stays steady. The Ultimate Thread Group lets you draw any shape with rows of start, hold and stop times. The Arrivals Thread Group is its open model cousin. In the real run below, the target was 6 users in 3 steps of 2 seconds against a page that takes 200 milliseconds, so you can see the throughput climb with each stair.')}
{cfg('Concurrency Thread Group fields', [
    ('Target Concurrency', '6', 'Threads to keep busy at the top'),
    ('Ramp Up Time', '6', 'Time to reach the target'),
    ('Ramp-Up Steps Count', '3', 'Number of stairs. Empty or 0 means a smooth climb'),
    ('Hold Target Rate Time', '4', 'How long to stay at the target'),
    ('Time Unit', 'seconds', 'Or minutes'),
    ('Thread Iterations Limit', '(empty)', 'Empty means no limit')])}
{jplan('stairs', 'Stairs to six users', STAIRS, notes=[
    ('Concurrency Thread Group', 'Plugin element from jpgc-casutg 3.1.1: 6 users, 3 steps over 6 s, hold 4 s.'),
    ('Slow page 200 ms', 'Each request takes about 200 ms, so one user makes about 4 to 5 requests a second.')])}
{run('stairs')}
{table(['Plugin group', 'Shape', 'Model'], [
    ['Concurrency Thread Group', 'Stairs up to a target, then hold', 'Closed'],
    ['Ultimate Thread Group', 'Any shape from rows: start count, delay, startup, hold, shutdown', 'Closed'],
    ['Arrivals Thread Group', 'Target arrivals per minute or second, stairs', 'Open'],
    ['Free-Form Arrivals Thread Group', 'Arrival rate from a table of points', 'Open']])}
''', kw=['Concurrency Thread Group', 'Ultimate Thread Group', 'Arrivals Thread Group', 'jpgc-casutg', 'stairs', 'target concurrency', 'plugin'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner sets threads, ramp-up and loops. A student uses duration instead of loops and adds setUp and tearDown groups. A professional chooses closed or open on purpose and reads the numbers from properties. An expert models each kind of visitor as its own group or arrival rate, taken from real traffic data.')}
{ladder(
    '<p>Threads, ramp-up and loops in one Thread Group.</p>',
    '<p>Infinite loops with a duration, setUp and tearDown groups, validation mode.</p>',
    '<p>Open Model or Concurrency Thread Group chosen on purpose, numbers from __P properties.</p>',
    '<p>One group or arrival rate per user journey, shaped from production traffic and checked against it.</p>')}
{grow('Run a plan with duration instead of loops.', 'Add setUp and tearDown groups.', 'Try the same test in closed and open model and compare.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Thread</b> = one virtual user. <b>Thread Group</b> = a crowd doing the same journey.',
    '<b>Thread i</b> (from 0) starts at i &times; ramp-up / threads.',
    '<b>Duration</b> with infinite loops is the normal way to run for a set time.',
    '<b>setUp</b> runs before, <b>tearDown</b> after the normal groups.',
    '<b>Closed</b> model: fixed users. <b>Open</b> model: fixed arrival rate. End open schedules with a pause.',
    '<b>Concurrency Thread Group</b> (jpgc-casutg): stairs to a target, then hold.'],
    'Build 1.2: HTTP requests and the managers.')}
{files('Two tasks: thread start times and stairs levels.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In JMeter one virtual user is', ['A sampler', 'A thread', 'A listener', 'A test plan'], 1, 'Thread.', 'A Thread Group is a crowd of them.')
K.quiz('e', 'Which group runs before the normal thread groups?', ['tearDown Thread Group', 'setUp Thread Group', 'Open Model Thread Group', 'Concurrency Thread Group'], 1, 'setUp.', 'tearDown runs after.')
K.quiz('e', 'Loop Count infinite with Duration 300 means', ['The test never ends', 'Threads loop until 300 seconds have passed', '300 loops', 'Nothing runs'], 1, 'Duration ends it.', 'The scheduler stops threads.')
K.quiz('m', '10 threads, 100 s ramp-up. When does the 10th thread start?', ['100 s', '90 s', '10 s', '0 s'], 1, '(10 - 1) &times; 10.', 'The manual gives this exact example.')
K.quiz('m', 'A failed login makes the rest of the journey useless. Best action after sampler error?', ['Continue', 'Start Next Thread Loop', 'Stop Test Now', 'Ignore'], 1, 'Skip to the next iteration.', 'The thread tries again from the top.')
K.quiz('m', 'In a closed model, the server gets slower. The requests per second', ['Go up', 'Go down', 'Stay exactly the same', 'Become zero'], 1, 'Threads wait longer.', 'That can hide problems.')
K.quiz('m', 'rate(0) random_arrivals(1 min) rate(10/sec) means', ['10 per second for 1 minute', 'Climb from 0 to 10 per second over 1 minute', '0 per second', 'A pause'], 1, 'A rate at the end makes a slope.', 'Without it the rate stays the same.')
K.quiz('h', 'Why end an Open Model schedule with pause(2 sec)?', ['To slow the test', 'The group stops threads when the schedule ends, so running requests need time to finish', 'It is required syntax', 'To save memory'], 1, 'Threads are interrupted.', 'Otherwise the last samples can fail.')
K.quiz('h', 'Which plugin id installs the Concurrency Thread Group?', ['jpgc-graphs', 'jpgc-casutg', 'jpgc-json', 'jmeter-core'], 1, 'Custom thread groups.', 'Install with PluginsManagerCMD install jpgc-casutg.')
K.quiz('h', 'When does tearDown run after you press Stop (not Shutdown)?', ['Always', 'Never', 'Only in CLI mode', 'Only with plugins'], 1, 'Stop is abrupt.', 'After Shutdown it runs if the Test Plan option is ticked.')
K.quiz('x', 'Interview: why might an open workload model find problems a closed model hides?', ['It uses more threads by default', 'Arrivals keep coming at the set rate even when the server slows, so queues and response times grow like in real traffic, while a closed model quietly sends fewer requests', 'It is faster', 'It has no timers'], 1, 'Closed loops back off.', 'This effect is called coordinated omission.')

K.calc('e', '20 threads, 60 s ramp-up. Seconds between starts?', '3', 'Ramp over threads.', ['60 s.', '/ 20.', eq('3 s')], check=3)
K.calc('e', '50 threads, 100 s ramp-up. When does thread 26 start, in s?', '50', '(n - 1) &times; gap.', ['Gap 100 / 50 = 2 s.', '(26 - 1) &times; 2.', eq('50 s')], check=50)
K.calc('m', 'Closed model: 10 users, 500 ms response, 1,500 ms think time. Requests per second?', '5', 'Users over cycle time.', ['Cycle: 0.5 + 1.5 = 2 s.', '10 / 2.', eq('5 per second')], check=5)
K.calc('m', 'Same users, response grows to 2,500 ms. Requests per second?', '2.5', 'New cycle.', ['Cycle: 2.5 + 1.5 = 4 s.', '10 / 4.', eq('2.5 per second')], check=2.5)
K.calc('h', 'Open model at 5 arrivals per second, each visit takes 4 s. Busy users on average?', '20', 'Little\'s law.', ['Users = rate &times; time in system.', '5 &times; 4.', eq('20 users')], check=20)
K.calc('h', 'Concurrency Thread Group target 12, 4 steps, ramp 8 s. Users at second 5?', '9', 'Which stair.', ['Each stair is 8 / 4 = 2 s.', 'Second 5 is stair 3 (from 1).', eq('12 &times; 3 / 4 = 9 users')], check=9)

K.assign('starts', 'e', 'Thread start times',
         '<p>Write <code>start_of(i, threads, ramp)</code> that returns the start time in seconds of thread number i, counting from 1, rounded to 2 decimals.</p>',
         '''
def start_of(i, threads, ramp):
    # your code here
    pass
''', [('start_of(10, 10, 100)', 90.0), ('start_of(1, 5, 50)', 0.0), ('start_of(3, 3, 1)', 0.67)],
         '''
def start_of(i, threads, ramp):
    return round((i - 1) * ramp / threads, 2)
''', 'Thread 1 starts at 0.', '<p>This is why the last thread starts one gap before the end of the ramp-up.</p>')
K.assign('stairs', 'm', 'Stairs of the Concurrency Thread Group',
         '<p>Write <code>level(t, target, ramp, steps)</code>: the number of threads at second t. After the ramp-up it is the target. During it, stair k (from 0) lasts ramp / steps seconds and has target * (k + 1) // steps threads. steps is at least 1.</p>',
         '''
def level(t, target, ramp, steps):
    # your code here
    pass
''', [('level(0, 6, 6, 3)', 2), ('level(3, 6, 6, 3)', 4), ('level(7, 6, 6, 3)', 6), ('level(5, 12, 8, 4)', 9)],
         '''
def level(t, target, ramp, steps):
    if t >= ramp:
        return target
    k = int(t // (ramp / steps))
    return target * (k + 1) // steps
''', 'Find the stair first, then the level.', '<p>Compare with the throughput climbing in the real run.</p>')

K.must('Thread Group', 'Threads, ramp-up, loops, action after error, same user on each iteration, delay thread creation, duration and startup delay.')
K.must('Start times', 'Thread i (from 0) starts at i x ramp-up / threads. Duration is checked only between samples.')
K.must('Lifecycle', 'setUp Thread Group before, tearDown after. tearDown is skipped on Stop.')
K.must('Models', 'Closed: fixed users, rate drops when the server slows. Open: fixed arrival rate. Open Model Thread Group schedule with rate, random_arrivals, pause.')
K.must('Plugins', 'jpgc-casutg: Concurrency (target, ramp, steps, hold), Ultimate, Arrivals and Free-Form Arrivals thread groups.')

T = K.topic(
    slug='jm-threads', topic='jm-threads', step=(1, 'Users and requests', 'jm-b1', 'Shape the crowd of virtual users, send real HTTP requests and record a browser session.', 'Building test plans'),
    title='Thread groups: shape the crowd of virtual users', short='Thread groups', badge='1.1', minutes=40,
    lead='Every field of the Thread Group, setUp and tearDown groups, closed and open workload models, the Open Model Thread Group and the Concurrency Thread Group plugin, each with a real run.',
    desc='JMeter Thread Group, threads, ramp-up, loop count, duration, startup delay, action after sampler error, same user on each iteration, setUp Thread Group, tearDown Thread Group, validation mode, closed model, open model, Open Model Thread Group schedule, rate, random_arrivals, Concurrency Thread Group, Ultimate Thread Group, Arrivals Thread Group, jpgc-casutg',
    summary='Choose and configure the right thread group for the load you need.',
    keywords=['Thread Group', 'ramp-up', 'setUp', 'open model', 'Concurrency Thread Group'],
    recap='<p>A thread is a user, a Thread Group is a crowd. Use duration for timed tests, setUp and tearDown for once-only work, and pick a closed or open model on purpose.</p>',
    added='2026-12-03')
