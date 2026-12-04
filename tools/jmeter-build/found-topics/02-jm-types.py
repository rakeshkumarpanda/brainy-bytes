# Foundations 1.2: the kinds of performance tests. Definitions follow the ISTQB Certified Tester Performance Testing
# syllabus (load, stress, scalability, spike, endurance, concurrency and capacity testing) and the Grafana k6 and
# Apache JMeter documentation on test types. JMeter elements named here exist in JMeter 5.6.3 (Thread Group,
# Open Model Thread Group since 5.5) or in the JMeter Plugins project (Concurrency, Ultimate and Stepping Thread Group).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see

chapter('jm-types')
K = Kit()

K.code('shape', r'''
# Write the load shape of a stress test as steps: (users, minutes to hold)
steps = [(100, 10), (150, 10), (200, 10), (250, 10)]
t = 0
for users, hold in steps:
    print(f"minute {t:3d} to {t + hold:3d}: {users} users")
    t += hold
print("total minutes:", t)
''')

K.code('pick', r'''
# Which test answers which question?
QUESTIONS = {
    "Do we meet targets at the normal busy hour?": "load test",
    "What breaks first above normal load?": "stress test",
    "Can we survive a sudden jump at 12 noon?": "spike test",
    "Does memory leak after 8 hours?": "soak test",
    "How many users before targets fail?": "breakpoint test",
    "Do two servers give twice the throughput?": "scalability test",
}
for q, test in QUESTIONS.items():
    print(f"{test:17s} <- {q}")
''')

K.code('soak', r'''
# Memory readings every hour during a soak test, in MB. Is it leaking?
mem = [512, 540, 566, 590, 617, 641, 668, 693]
growth = [b - a for a, b in zip(mem, mem[1:])]
print("growth per hour:", growth)
avg = sum(growth) / len(growth)
print(f"average growth {avg:.1f} MB per hour")
print("hours until 2048 MB:", round((2048 - mem[-1]) / avg, 1))
''')

K.lesson('family', 'One tool, many questions', f'''
{talk('All performance tests use the same tool and the same scripts. What changes is the shape of the load over time and the question you are asking. A load test checks the normal busy hour. A stress test goes beyond it to see what breaks. A spike test jumps suddenly, like a sale opening at noon. A soak test, also called an endurance test, keeps a normal load for many hours to catch slow problems like memory leaks. A breakpoint or capacity test keeps raising the load until targets fail. A scalability test adds servers and checks that capacity grows with them. Teams also run a smoke test first: a tiny load of one to five users just to prove the script works.')}
{viz('jmshape')}
{run('pick')}
{note('Always start with a smoke test of 1 to 5 users. If the script is broken at 1 user, a 1,000 user test only gives you 1,000 times the same error.', 'tip')}
''', kw=['test types', 'load test', 'stress test', 'spike test', 'soak test', 'smoke test', 'breakpoint test'])

K.lesson('load', 'Load and stress tests', f'''
{talk('A load test uses the expected busy hour load, held steady long enough to measure, often 30 to 60 minutes after a ramp up. Its result is a pass or fail against targets, such as 95 percent of requests under 500 milliseconds with less than 1 percent errors. A stress test goes further, in steps, to 150, 200 or 300 percent of the normal peak. It asks two questions. Which part breaks first, the database, the web servers, the network or a third party? And does the system fail politely, with clear errors, and recover when the load drops? A system that recovers by itself is called resilient.')}
{table(['', 'Load test', 'Stress test'], [
    ['Load', 'Expected peak, for example 100 percent', 'Above peak in steps, 150 to 300 percent or more'],
    ['Question', 'Do we meet the targets?', 'What breaks first, and do we recover?'],
    ['Length', 'Ramp up plus 30 to 60 minutes steady', 'Steps of 10 to 15 minutes each'],
    ['Result', 'Pass or fail against targets', 'The weak part, the failure mode, the recovery time']])}
{run('shape')}
{scene('a lift in an office tower', '<p>A lift is rated for 10 people. A load test puts 10 people in it many times and checks it still moves at normal speed. A stress test (in a safe lab) adds people to see whether the lift refuses to move with a clear alarm, or gets stuck between floors. A good lift refuses politely and works again when people step out.</p>')}
''', kw=['load test', 'stress test', 'resilience', 'recovery', 'step load'])

K.lesson('spike', 'Spike, soak and breakpoint tests', f'''
{talk('A spike test jumps from normal to many times normal in seconds or a minute. Think of exam results at 10 AM, a cricket final ticket sale, or a flash sale. It checks whether auto scaling reacts in time and whether queues and rate limits protect the system. A soak test holds a normal load for hours, sometimes a whole night or a weekend. Slow problems show up only then: memory that grows and never comes back, database connections that leak, log files that fill the disk. A breakpoint test, also called a capacity test, raises the load slowly and steadily until a target fails. The load at that moment is the capacity, and the gap to your expected peak is your headroom.')}
{table(['Test', 'Load shape', 'Typical length', 'What it catches'], [
    ['Spike', 'Sudden jump, then back down', 'Minutes', 'Slow auto scaling, missing rate limits, cold caches'],
    ['Soak or endurance', 'Normal load held flat', '4 to 24 hours or more', 'Memory leaks, connection leaks, disk filling, slow drift'],
    ['Breakpoint or capacity', 'Slow steady rise', 'Until a target fails', 'The real capacity and the headroom'],
    ['Scalability', 'Same test with 1, 2, 4 servers', 'One run per size', 'Whether adding servers adds throughput']])}
{run('soak')}
{note('A soak test that looks fine for one hour can still fail at hour seven. Graph memory and response time over the whole run, not only the final averages.', 'warn')}
''', kw=['spike test', 'soak test', 'endurance test', 'breakpoint', 'capacity test', 'headroom', 'memory leak', 'scalability'])

K.lesson('jm', 'How each shape is built in JMeter', f'''
{talk('In JMeter the shape comes from the thread group. The plain Thread Group has a number of threads, a ramp up time and a loop count or a duration, which is enough for smoke and load tests. For step shapes like stress tests, testers often use the free JMeter Plugins: the Concurrency Thread Group and the Ultimate Thread Group let you draw steps and holds. Since JMeter 5.5 there is also the built in Open Model Thread Group, which takes a schedule written as text, for example rate of 10 per second for 5 minutes then rate of 50 per second, so you control arrivals per second instead of users. The Thread groups chapter builds each of these.')}
{versus('Which thread group for which test', ['Test', 'Built in choice', 'Plugin choice'], [
    ['Smoke', 'Thread Group, 1 to 5 threads, 1 loop', 'Not needed'],
    ['Load', 'Thread Group with ramp up and a duration', 'Concurrency Thread Group'],
    ['Stress (steps)', 'Several Thread Groups with start delays, or Open Model Thread Group', 'Concurrency or Ultimate Thread Group'],
    ['Spike', 'Open Model Thread Group: rate() then a higher rate()', 'Ultimate Thread Group'],
    ['Soak', 'Thread Group with a long duration', 'Concurrency Thread Group'],
    ['Breakpoint', 'Open Model Thread Group with a rising rate', 'Arrivals Thread Group']],
    'Start with the plain Thread Group. Reach for the Open Model Thread Group or plugins when you need steps or a fixed arrival rate.')}
{see('jmeter', 'jm-threads', 'Thread groups and load shapes', 'Builds every one of these shapes as a real .jmx plan.')}
''', kw=['Thread Group', 'Open Model Thread Group', 'Concurrency Thread Group', 'Ultimate Thread Group', 'load shape'])

K.lesson('more', 'Other names you will hear', f'''
{talk('You will meet more names in job posts and the ISTQB performance testing syllabus. Volume testing checks the system with a large amount of data, such as a database with ten years of orders. Concurrency testing checks many users doing the same thing at the same moment, like everyone pressing pay at once. Configuration testing compares settings, such as two database pool sizes. Baseline and benchmark tests record numbers to compare future releases against. Component or micro benchmark tests measure one function or one API alone. All of them are planned with the same life cycle.')}
{table(['Name', 'What it checks'], [
    ['Volume test', 'Behaviour with large amounts of data, not many users'],
    ['Concurrency test', 'Many users doing the same action at the same moment'],
    ['Configuration test', 'Which settings give the best performance'],
    ['Baseline test', 'Numbers recorded today to compare with every later release'],
    ['Component test', 'One API, query or service alone'],
    ['Smoke test', 'A tiny load to prove the script and environment work']])}
{note('Interviewers often ask the difference between load, stress, spike and soak. Answer with the load shape and the question each one answers.', 'exam')}
''', kw=['volume test', 'concurrency test', 'configuration test', 'baseline', 'benchmark', 'ISTQB'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name the test types. A student can draw their shapes and say what each one finds. A professional chooses the right mix for a release and builds the shapes in JMeter. An expert ties each test to a business risk and a decision, and runs them continuously.')}
{ladder(
    '<p>Normal busy day, too busy, sudden rush, and a very long day are four different tests.</p>',
    '<p>Load, stress, spike, soak, breakpoint and scalability tests, each with its shape and question.</p>',
    '<p>Choose the mix from risks, build the shapes with thread groups or the Open Model Thread Group, and read recovery.</p>',
    '<p>Continuous performance testing, chaos and load combined, capacity models that predict the breakpoint.</p>')}
{grow('Name six test types.', 'Build their shapes in JMeter.', 'Choose tests from business risk.')}
{deep('closed and open workload models', '<p>In a closed model a fixed number of users loop, so when the server slows down, they send fewer requests. In an open model new users arrive at a fixed rate whatever the server does, which is closer to the real internet. A closed test can hide overload, because slow responses automatically slow the load. The Open Model Thread Group and the Constant Throughput Timer help create open style load in JMeter.</p>')}
''', kw=['beginner', 'expert', 'open model', 'closed model'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Smoke</b>: 1 to 5 users to prove the script works.',
    '<b>Load</b>: the normal peak, pass or fail against targets.',
    '<b>Stress</b>: above peak in steps, what breaks first and does it recover.',
    '<b>Spike, soak, breakpoint, scalability</b>: sudden rush, long run, rising until failure, more servers.',
    '<b>In JMeter</b>: Thread Group for most, Open Model Thread Group or plugins for steps and arrival rates.'],
    'Foundations 2.1: the numbers that matter.')}
{files('Two tasks: total length of a step load and spotting a leak in soak data.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A test that holds the normal load for 8 hours is a', ['Spike test', 'Soak test', 'Smoke test', 'Unit test'], 1, 'Long and flat.', 'It catches memory leaks and slow drift.')
K.quiz('e', 'What should you always run before a big load test?', ['A soak test', 'A smoke test with 1 to 5 users', 'A stress test', 'Nothing'], 1, 'Prove the script.', 'A broken script at 1 user is broken at 1,000.')
K.quiz('e', 'A sudden jump in users, like a sale at noon, is tested with a', ['Spike test', 'Volume test', 'Baseline test', 'Soak test'], 0, 'Sudden.', 'It checks scaling and protection during the jump.')
K.quiz('m', 'A stress test mainly answers', ['Is the page blue', 'What breaks first above normal load and does it recover', 'How many bugs exist', 'Is the code formatted'], 1, 'Beyond peak.', 'Failure mode and recovery are the results.')
K.quiz('m', 'A breakpoint test raises load until', ['The tester goes home', 'A target fails, which gives the capacity', 'Exactly 100 users', 'One hour'], 1, 'Find the limit.', 'The gap to expected peak is the headroom.')
K.quiz('m', 'Volume testing is about', ['Many users', 'Large amounts of data', 'Sound volume', 'Many servers'], 1, 'Data size.', 'For example a database with years of orders.')
K.quiz('m', 'Which built in JMeter element (since 5.5) takes a text schedule of arrival rates?', ['Loop Controller', 'Open Model Thread Group', 'Constant Timer', 'CSV Data Set'], 1, 'Open model.', 'Example: rate(10/sec) random_arrivals(5 min).')
K.quiz('h', 'Why can a closed workload hide overload?', ['It uses fewer servers', 'When the server slows, the fixed users send fewer requests, so the load drops by itself', 'It ignores errors', 'It never ramps up'], 1, 'Feedback.', 'Open models keep arriving at a fixed rate.')
K.quiz('h', 'Doubling servers raised throughput from 400 to 560 per second. Scaling is', ['Perfect', 'Partial, about 70 percent of ideal', 'Negative', 'Unknown'], 1, 'Ideal would be 800.', '560 / 800 = 0.7.')
K.quiz('h', 'A soak test shows memory rising 25 MB every hour and never dropping. The likely problem is', ['Network latency', 'A memory leak', 'Too few threads', 'A slow disk'], 1, 'Never comes back.', 'Leaks show only in long runs.')
K.quiz('x', 'Interview: a cricket final ticket sale opens at 10 AM. Which tests and why?', ['Only a smoke test', 'Smoke, a load test at the expected peak, a spike test from normal to many times normal in a minute, and a stress test to find the breaking point, plus checks that queues and rate limits work', 'Only a soak test', 'A unit test'], 1, 'Sudden rush plus limits.', 'Spike behaviour and recovery are the main risks.')

K.calc('e', 'A stress test has 4 steps of 15 minutes each. How long is it in minutes?', '60', 'Steps times length.', ['4 steps.', '&times; 15 minutes.', eq('60 minutes')], check=60)
K.calc('e', 'Normal peak is 200 users. A stress step at 150 percent uses how many users?', '300', '1.5 times.', ['200 users.', '&times; 1.5.', eq('300 users')], check=300)
K.calc('m', 'Capacity is 1,200 users and the expected peak is 800. What is the headroom in percent of the peak?', '50', 'Extra over peak.', ['Extra: 1,200 - 800 = 400.', '400 / 800 = 0.5.', eq('50 percent')], check=50)
K.calc('m', 'Memory grows from 512 MB to 692 MB in 6 hours. How many MB per hour?', '30', 'Change over hours.', ['Change: 180 MB.', 'Over 6 hours.', eq('30 MB per hour')], check=30)
K.calc('h', 'Memory is 692 MB and grows 30 MB per hour. The limit is 2,048 MB. After how many hours is it reached? Give 1 decimal.', '45.2', 'Room left over growth.', ['Room: 2,048 - 692 = 1,356 MB.', '1,356 / 30 = 45.2.', eq('45.2 hours')], check=round(1356 / 30, 1))
K.calc('h', 'One server gives 400 requests per second and three give 1,020. What is the scaling efficiency in percent?', '85', 'Real over ideal.', ['Ideal: 3 &times; 400 = 1,200.', '1,020 / 1,200 = 0.85.', eq('85 percent')], check=85)

K.assign('duration', 'e', 'Length of a step load',
         '<p>Write <code>total_minutes(steps)</code>. steps is a list of (users, minutes) pairs. Return the total minutes.</p>',
         '''
def total_minutes(steps):
    # your code here
    pass
''', [('total_minutes([(100, 10), (150, 10)])', 20), ('total_minutes([])', 0), ('total_minutes([(5, 1), (50, 30), (5, 2)])', 33)],
         '''
def total_minutes(steps):
    return sum(m for u, m in steps)
''', 'Add the second item of each pair.', '<p>Knowing the length lets you book the test environment and warn the team.</p>')
K.assign('leak', 'm', 'Is it leaking?',
         '<p>Write <code>leaking(mem)</code>. mem is a list of memory readings taken every hour of a soak test. Return True if every reading is higher than the one before it and the last is at least 20 percent above the first, else False.</p>',
         '''
def leaking(mem):
    # your code here
    pass
''', [('leaking([500, 550, 610, 650])', True), ('leaking([500, 520, 510, 530])', False), ('leaking([500, 501, 502])', False), ('leaking([100, 130])', True)],
         '''
def leaking(mem):
    rising = all(b > a for a, b in zip(mem, mem[1:]))
    return rising and mem[-1] >= mem[0] * 1.2
''', 'Check pairs with zip, then compare last with first.', '<p>A healthy service goes up and down as garbage is collected. Steady growth with no drops is the leak pattern.</p>')

K.must('Smoke first', '1 to 5 users to prove the script and environment before any real test.')
K.must('Load and stress', 'Load: normal peak, pass or fail against targets. Stress: above peak in steps, what breaks first, does it recover.')
K.must('Spike, soak, breakpoint', 'Spike: sudden jump. Soak: hours at normal load for leaks. Breakpoint: raise until targets fail to find capacity and headroom.')
K.must('Scalability and volume', 'Scalability: more servers, more throughput? Efficiency = real over ideal. Volume: large data, not many users.')
K.must('In JMeter', 'Thread Group for smoke, load and soak. Open Model Thread Group (5.5 and later) or Concurrency and Ultimate Thread Group plugins for steps and arrival rates.')

T = K.topic(
    slug='jm-types', topic='jm-types', step=(1, 'Why performance matters', 'jm-f1', 'What performance testing is, the real outages that show why it matters, and the kinds of tests.', 'Foundations'),
    title='Kinds of performance tests: load, stress, spike, soak and more', short='Kinds of tests', badge='1.2', minutes=35,
    lead='Smoke, load, stress, spike, soak, breakpoint, scalability, volume and concurrency tests: the load shape of each, the question it answers, how long it runs, and how to build it in JMeter.',
    desc='types of performance testing, smoke test, load test, stress test, spike test, soak test, endurance test, breakpoint test, capacity test, scalability test, volume test, concurrency test, open and closed workload model',
    summary='Every kind of performance test, its shape and the question it answers.',
    keywords=['load test', 'stress test', 'spike test', 'soak test', 'breakpoint test'],
    recap='<p>Every performance test uses the same scripts. The load shape over time and the question you ask decide whether it is a load, stress, spike, soak, breakpoint or scalability test.</p>',
    added='2026-12-03')
