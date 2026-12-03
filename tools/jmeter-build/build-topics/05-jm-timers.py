# Build 2.2: timers. Facts from the JMeter 5.6.3 component reference (timers run before each sampler in their scope,
# several timers in scope add up, Constant, Uniform Random, Gaussian Random, Poisson Random, Constant Throughput Timer
# with its calculation modes, Precise Throughput Timer and its note that the Open Model Thread Group is often better,
# Synchronizing Timer with its timeout warning, Flow Control Action). Both throughput plans ran for real.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha
import jmx as J

chapter('jm-timers')
K = Kit()

K.code('rate', r'''
# A closed workload: rate = users x 1000 / (think time + response time)
users = 50
for think in [0, 1000, 3000, 5000]:
    for resp in [200, 1000]:
        rate = users * 1000 / (think + resp)
        print(f"think {think:4d} ms, response {resp:4d} ms -> {rate:6.1f} requests per second")
''')

K.code('users', r'''
# How many users do you need for a target rate with realistic think time? (Little's law)
target_rps = 20          # requests per second you must reach
think_s, resp_s = 3.0, 0.5
users = target_rps * (think_s + resp_s)
print("users needed:", users)
''')

K.code('kinds', r'''
# What the random timers give, 50 draws each (offset 1000 ms)
import random, statistics as st
random.seed(1)
uniform = [1000 + random.random() * 1000 for _ in range(50)]   # Uniform: offset + random 0..range
gauss = [max(0, 1000 + random.gauss(0, 300)) for _ in range(50)]  # Gaussian: offset + N(0,1) x deviation
for name, d in [("uniform", uniform), ("gaussian", gauss)]:
    print(f"{name:8s} mean {st.mean(d):6.0f}  min {min(d):6.0f}  max {max(d):6.0f}")
''')

CTT = J.plan('Constant Throughput Timer', [
    J.defaults('localhost', 8080),
    J.group('10 users aiming at 300 per minute', users=10, ramp=1, loops=-1, duration=12, kids=[
        J.throughput_timer(300, mode=2, name='Constant Throughput Timer 300 per minute'),
        J.http('Product list', '/api/products', kids=[J.assert_text('Blue Pen')])])])

PRECISE = J.plan('Precise Throughput Timer', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', users=6, ramp=1, loops=-1, duration=12, kids=[
        J.precise_timer(120, period=60, duration=12, name='Precise Throughput Timer 120 per minute'),
        J.http('Home page', '/', kids=[J.assert_text('Brainy Shop')])])])

K.lesson('why', 'Why real users need think time', f'''
{talk('A real person reads a page before clicking the next link. That pause is called think time. Without it, a JMeter thread fires the next request the moment the last answer arrives, so fifty threads act like hundreds of very fast robots. Your test then measures something that never happens in real life. Timers add the pauses. Try the animation: with no timer, fifty users send hundreds of requests a second. With a few seconds of think time, the same fifty users send only about ten.')}
{viz('jmtimer')}
{run('rate')}
{eq('rate = users &times; 1000 / (think time + response time)')}
{run('users')}
''', kw=['think time', 'pacing', 'request rate', 'Little\'s law', 'realistic load'])

K.lesson('scope', 'Where a timer acts: scope rules', f'''
{talk('A timer does nothing on its own. It runs just before each sampler in its scope. Put a timer under a thread group, and it pauses before every sampler of that group. Put it under one sampler as a child, and it pauses only before that sampler. If two timers are in scope, both run and their delays add up. Timers do not run after the last sampler, they only run before samplers.')}
{table(['Where the timer is', 'It pauses before'], [
    ['Child of the Test Plan', 'Every sampler in the plan'],
    ['Child of a Thread Group', 'Every sampler in that group'],
    ['Child of a controller', 'Every sampler inside that controller'],
    ['Child of one sampler', 'Only that sampler'],
    ['Two timers in the same scope', 'Every sampler, with both delays added']])}
{gotcha('A timer added under the thread group of a 10 sampler journey pauses 10 times per loop, not once. For one pause per page, put the timer as a child of the first sampler of each page, or use a Flow Control Action sampler with a pause.')}
''', kw=['timer scope', 'before each sampler', 'timers add up', 'Flow Control Action'])

K.lesson('kinds', 'The timers you can choose', f'''
{talk('The Constant Timer always waits the same time. Real people are not that regular, so random timers are more natural. The Uniform Random Timer waits a fixed offset plus a random part between zero and the range. The Gaussian Random Timer waits around the offset, most often close to it, sometimes more or less, following the bell curve. The Poisson Random Timer works in a similar way with a Poisson curve. The JSR223 Timer lets a script return any delay you can compute.')}
{table(['Timer', 'Delay', 'Example fields'], [
    ['Constant Timer', 'Always the same', 'Thread Delay 1000'],
    ['Uniform Random Timer', 'Offset + random between 0 and range', 'Random Delay Maximum 2000, Constant Delay Offset 1000'],
    ['Gaussian Random Timer', 'Offset + bell curve value &times; deviation', 'Deviation 300, Constant Delay Offset 2000'],
    ['Poisson Random Timer', 'Offset + Poisson value with mean lambda', 'Lambda 2000, Constant Delay Offset 0'],
    ['JSR223 Timer', 'Whatever the script returns, in ms', '<code>return 1000 + new Random().nextInt(2000)</code>']])}
{run('kinds')}
''', kw=['Constant Timer', 'Uniform Random Timer', 'Gaussian Random Timer', 'Poisson Random Timer', 'JSR223 Timer'])

K.lesson('ctt', 'Constant Throughput Timer: aim for a rate', f'''
{talk('Often the business gives you a target rate, like 300 product list calls a minute. The Constant Throughput Timer works backwards: it makes each thread wait just long enough to keep the total near the target. The number is per minute, not per second, which trips up many people. The calculation mode says who shares the target. In the real run below, ten users aimed at 300 per minute, which is 5 per second, sharing the target across all active threads in the group. The run made 69 samples in 12 seconds. When the samples were counted second by second, the first second had 13, because the ten new threads sent their first requests straight away. After that every second had 4 to 6, an average of 5 per second, right on target. Without the timer, ten users against this fast shop would send hundreds per second.')}
{cfg('Constant Throughput Timer fields', [
    ('Target throughput (in samples per minute)', '300', 'Per MINUTE. 300 per minute is 5 per second'),
    ('Calculate Throughput based on', 'all active threads in current thread group', 'Share the target in this group'),
    ('', 'this thread only', 'Each thread aims at the target, total = target &times; threads'),
    ('', 'all active threads', 'Share the target across every thread group'),
    ('', '(shared) variants', 'Same targets, but each thread waits based on when any thread last ran')])}
{jplan('ctt', 'Ten users held at 300 per minute', CTT, notes=[
    ('10 users aiming at 300 per minute', 'Infinite loops for 12 seconds.'),
    ('Constant Throughput Timer', '300 per minute shared by all active threads in this group.')])}
{note('A timer can only slow threads down. If the server is slow or there are not enough threads, the rate stays below the target. Check that you have enough users: users needed = rate &times; (response time + other waits).', 'warn')}
''', kw=['Constant Throughput Timer', 'samples per minute', 'calculation mode', 'target rate'])

K.lesson('precise', 'Precise Throughput Timer and better choices', f'''
{talk('The Precise Throughput Timer also aims for a rate, but it plans the arrival moments in advance like a schedule, so the rate is steadier and does not drift with the number of threads. You give a throughput, a period, for example 120 per 60 seconds, and a test duration. It still cannot create threads, so the thread group must have enough of them. The JMeter manual itself says that in many cases the Open Model Thread Group is a better way to get a target rate, because it creates the users as needed.')}
{cfg('Precise Throughput Timer fields', [
    ('Target throughput', '120', 'Samples per period'),
    ('Throughput period (seconds)', '60', 'So 120 per minute, 2 per second'),
    ('Test duration (seconds)', '12', 'Used to plan the schedule'),
    ('Number of threads in the batch', '1', 'More to send requests in small bursts'),
    ('Random seed', '0', 'A fixed seed gives the same schedule every run')])}
{jplan('precise', 'Six users held at 120 per minute', PRECISE, notes=[
    ('Shoppers', '6 threads, infinite loops for 12 seconds.'),
    ('Precise Throughput Timer', '120 per 60 seconds, so about 24 samples in 12 seconds.')])}
{table(['Need', 'Best tool'], [
    ['Natural pauses between pages', 'Uniform or Gaussian Random Timer'],
    ['A target rate with a fixed set of users', 'Constant or Precise Throughput Timer'],
    ['A target arrival rate, users created as needed', 'Open Model Thread Group (Build 1.1)'],
    ['Many users hitting at the same instant', 'Synchronizing Timer']])}
''', kw=['Precise Throughput Timer', 'throughput period', 'schedule', 'Open Model'])

K.lesson('sync', 'Synchronizing Timer: everybody at once', f'''
{talk('Sometimes you want a crowd to press the button at the very same moment, like fans when ticket sales open. The Synchronizing Timer holds threads until a set number have arrived, then releases them together. Set a timeout, or a test can wait forever if the number is never reached, for example when fewer threads are running than the group size. It only works inside one JMeter process, so in a distributed test each load machine forms its own groups.')}
{cfg('Synchronizing Timer fields', [
    ('Number of Simultaneous Users to Group by', '50', '0 means all threads of the group'),
    ('Timeout in milliseconds', '5000', 'Release whoever is waiting after 5 s. 0 waits forever')])}
{gotcha('A group size bigger than the threads that can reach the timer, with timeout 0, freezes the test. Always set a timeout.')}
''', kw=['Synchronizing Timer', 'spike', 'simultaneous users', 'timeout'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner adds a Constant Timer. A student uses random timers and understands scope. A professional sizes users from the target rate and think time, and uses throughput timers or the open model on purpose. An expert takes think times from real user data and checks the achieved rate in every report.')}
{ladder(
    '<p>A Constant Timer of a second between requests.</p>',
    '<p>Random timers, scope rules, one pause per page.</p>',
    '<p>Users sized with rate &times; (think + response). Throughput timers or open model for target rates.</p>',
    '<p>Think times taken from analytics, achieved rate checked against the target after every run.</p>')}
{grow('Add a Uniform Random Timer to your plan.', 'Hit 300 per minute with a Constant Throughput Timer.', 'Compare with the Open Model Thread Group.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Think time</b> makes threads behave like people. No timer means robots.',
    '<b>Scope</b>: a timer runs before each sampler in its scope. Timers in the same scope add up.',
    '<b>Random timers</b>: Uniform (offset + range), Gaussian (offset + deviation), Poisson.',
    '<b>Constant Throughput Timer</b> target is per minute. It can only slow threads down.',
    '<b>Rate</b> = users &times; 1000 / (think + response).',
    '<b>Synchronizing Timer</b> for spikes, always with a timeout.'],
    'Build 2.3: assertions.')}
{files('Two tasks: request rate and users needed.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why add think time?', ['To slow JMeter down for fun', 'Real users pause to read, so the load is realistic', 'It is required', 'To save memory'], 1, 'People pause.', 'Without it, threads act like robots.')
K.quiz('e', 'A timer runs', ['After each sampler', 'Before each sampler in its scope', 'Only once per test', 'Only at the end'], 1, 'Before.', 'Scope decides which samplers.')
K.quiz('e', 'Constant Throughput Timer target is given per', ['Second', 'Minute', 'Hour', 'Thread'], 1, 'Per minute.', '300 per minute is 5 per second.')
K.quiz('m', 'Two Constant Timers of 500 ms in the same scope. Pause before each sampler?', ['500 ms', '1,000 ms', '250 ms', '0 ms'], 1, 'They add up.', 'Both are processed.')
K.quiz('m', 'Uniform Random Timer: range 2000, offset 1000. Pause between', ['0 and 2000', '1000 and 3000', '1000 and 2000', '2000 and 3000'], 1, 'Offset + 0..range.', 'Mean 2000.')
K.quiz('m', 'A timer as a child of one sampler pauses', ['Every sampler', 'Only that sampler', 'Nothing', 'After the sampler'], 1, 'Its own scope.', 'Good for one pause per page.')
K.quiz('m', 'The Constant Throughput Timer cannot reach the target. A likely reason', ['Too many threads', 'Too few threads or a slow server, since a timer can only slow threads down', 'Wrong color', 'CSV file'], 1, 'Only slows down.', 'Add users or use the open model.')
K.quiz('h', 'Synchronizing Timer with group size 100, only 60 threads, timeout 0. What happens?', ['It releases 60', 'The test waits forever', 'It fails at once', 'It doubles threads'], 1, 'Never reaches 100.', 'Always set a timeout.')
K.quiz('h', 'According to the JMeter manual, what is often better than the Precise Throughput Timer for a target load?', ['Constant Timer', 'Open Model Thread Group', 'Gaussian Timer', 'Debug Sampler'], 1, 'Arrivals.', 'It creates users as needed.')
K.quiz('h', 'Constant Throughput Timer mode "this thread only" with 10 threads and target 60 gives', ['60 per minute total', 'About 600 per minute total', '6 per minute', '1 per second per thread exactly always'], 1, 'Each thread aims at 60.', 'Total = target &times; threads.')
K.quiz('x', 'Interview: you must reach 20 requests per second with 3 s think time and 0.5 s response. How many users?', ['20', '70', '3', '200'], 1, 'Little\'s law.', '20 &times; (3 + 0.5) = 70.')

K.calc('e', '300 samples per minute. Per second?', '5', 'Divide by 60.', ['300.', '/ 60.', eq('5 per second')], check=5)
K.calc('e', 'Uniform Random Timer: offset 1000, range 2000. Average pause in ms?', '2000', 'Offset + half the range.', ['1000.', '+ 2000 / 2.', eq('2,000 ms')], check=2000)
K.calc('m', '100 users, think 4,500 ms, response 500 ms. Requests per second?', '20', 'Users &times; 1000 / cycle.', ['Cycle 5,000 ms.', '100 &times; 1000 / 5000.', eq('20 per second')], check=20)
K.calc('m', 'Target 50 per second, think 2 s, response 0.4 s. Users needed?', '120', 'Rate &times; cycle.', ['Cycle 2.4 s.', '50 &times; 2.4.', eq('120 users')], check=120)
K.calc('h', 'Journey of 8 samplers, timer of 1,500 ms under the thread group. Think time per loop in s?', '12', 'Before every sampler.', ['8 timers per loop.', '&times; 1.5 s.', eq('12 s')], check=12)
K.calc('h', 'Precise Throughput Timer 120 per 60 s for a 12 s test. Expected samples?', '24', 'Rate &times; time.', ['2 per second.', '&times; 12 s.', eq('24 samples')], check=24)

K.assign('rate', 'e', 'Request rate of a closed workload',
         '<p>Write <code>rate(users, think_ms, resp_ms)</code> that returns requests per second, rounded to 1 decimal.</p>',
         '''
def rate(users, think_ms, resp_ms):
    # your code here
    pass
''', [('rate(50, 0, 200)', 250.0), ('rate(100, 4500, 500)', 20.0), ('rate(10, 1000, 1000)', 5.0)],
         '''
def rate(users, think_ms, resp_ms):
    return round(users * 1000 / (think_ms + resp_ms), 1)
''', 'One cycle is think plus response.', '<p>This is why think time changes the load so much.</p>')
K.assign('need', 'm', 'Users needed',
         '<p>Write <code>users_needed(rps, think_s, resp_s)</code> that returns the whole number of users needed, rounding up.</p>',
         '''
import math

def users_needed(rps, think_s, resp_s):
    # your code here
    pass
''', [('users_needed(20, 3, 0.5)', 70), ('users_needed(10, 1, 0.25)', 13), ('users_needed(1, 0, 0.1)', 1)],
         '''
import math

def users_needed(rps, think_s, resp_s):
    return math.ceil(rps * (think_s + resp_s) - 1e-9)
''', 'Little\'s law, then round up.', '<p>Add a margin for slow responses during the test.</p>')

K.must('Think time', 'Timers make threads behave like people. rate = users x 1000 / (think + response).')
K.must('Scope', 'A timer runs before each sampler in its scope. Several timers in scope add up.')
K.must('Random timers', 'Uniform: offset + random 0..range. Gaussian: offset + N(0,1) x deviation. Poisson: offset + Poisson(lambda).')
K.must('Throughput timers', 'Constant Throughput Timer per minute with calculation modes. Precise Throughput Timer per period. Both only slow threads down.')
K.must('Spikes', 'Synchronizing Timer releases a group at once. Always set a timeout. Works within one JMeter process.')

T = K.topic(
    slug='jm-timers', topic='jm-timers', step=(2, 'Logic, timing and checks', 'jm-b2', 'Control the flow of each user, add think time, check every answer and read the results.', 'Building test plans'),
    title='Timers: think time, pacing and target rates', short='Timers and think time', badge='2.2', minutes=35,
    lead='Why think time matters, the scope rules, the random timers, the Constant and Precise Throughput Timers with real runs, and the Synchronizing Timer for spikes.',
    desc='JMeter timers, think time, Constant Timer, Uniform Random Timer, Gaussian Random Timer, Poisson Random Timer, JSR223 Timer, Constant Throughput Timer, samples per minute, calculation mode, Precise Throughput Timer, Synchronizing Timer, timer scope, pacing, Little\'s law',
    summary='Add realistic think time and hold a target request rate with timers.',
    keywords=['think time', 'Constant Throughput Timer', 'Uniform Random Timer', 'timer scope', 'Synchronizing Timer'],
    recap='<p>Timers run before samplers in scope and add up. Use random timers for think time, throughput timers or the open model for target rates, and size users with Little\'s law.</p>',
    added='2026-12-03')
