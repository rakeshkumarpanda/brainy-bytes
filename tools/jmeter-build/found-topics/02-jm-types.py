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
<h3>Seven ways of testing an umbrella</h3>
<p>You have invented a new umbrella and would like to know whether it is any good. The first thing that you do is to open it in the living room. Does it open? Good. If it already fails at this, you do not have to go outside.</p>
<p>Then you walk in ordinary rain for half an hour. Do you stay dry? This is what it was made for.</p>
<p>Then you hold it into the wind, more and more strongly, and look at what gives way first. Is it the handle, a rib, the fabric? And can you fold it back when it turns inside out?</p>
<p>Then you go round a corner at which a gust catches it suddenly, from nothing to a storm in one second.</p>
<p>Then you leave it standing in the drizzle for a whole night. In the first hour nothing can be seen. In the morning there is a puddle under it. The fabric lets something through, very slowly.</p>
<p>Then you hang weights on it, one after another, until it breaks, and write down the number.</p>
<p>It is the same umbrella every time. You did not change it. You only asked a different question each time.</p>
<h3>The names for it</h3>
<p>With software it is just the same. The script, that is, what a virtual user does, stays the same in all of these. What changes is the shape: how many users there are at which minute. And from the shape follows the question that you get an answer to.</p>
<p>Opening it in the living room is called a smoke test. The ordinary rain is a load test. The wind is a stress test, the gust a spike test, the night in the drizzle a soak test. The weights are a breakpoint test. And if you would like to know whether two umbrellas also keep twice as many people dry, this is a scalability test.</p>
{viz('jmshape')}
<h3>Drawing the shapes</h3>
<p>In the animation you choose a kind and see how the line comes about, minute by minute. Begin with the load test. In ten minutes it goes up to 100 users, for 40 minutes it stays there, then it goes down again. It looks like a table mountain. Most of the time is spent at the top, on the flat part, and only there does one measure.</p>
<p>Then take the spike. From minute 20 to minute 21 it leaps from 80 to 400. Imagine what is happening in the server at this moment. It has hardly had time to fetch its breath.</p>
<p>Then the soak test. It is the most boring line of all, and this is precisely what it is meant to be. If the line is flat and the response time goes up all the same, then it cannot be because of the load. Something is filling up.</p>
<p>Look at the other three as well, stress, breakpoint and scalability. For each of them read the two sentences at the end, what it asks and what you have to watch out for. Without the second sentence one often looks at the wrong number.</p>
{run('pick')}
<p>The program contains the same thing as a small dictionary, question on one side, name on the other. Learn it in this direction, from the question to the name. In real life nobody comes to you and says, &ldquo;Please do a soak test.&rdquo; They say, &ldquo;After a few days we always have to restart it, do you know why?&rdquo;</p>
{note('Always start with a smoke test of 1 to 5 users. If the script is broken at 1 user, a 1,000 user test only gives you 1,000 times the same error.', 'tip')}
<h3>Why the first one is so important</h3>
<p>The smoke test sounds like a waste of time. One user, one round, thirty seconds. But think about what happens without it. You start a test with 1,000 users, go to lunch, come back after an hour and find 400,000 errors. The password in the test data was wrong. With one user you would have found the same error once, after two seconds.</p>
''', kw=['test types', 'load test', 'stress test', 'spike test', 'soak test', 'smoke test', 'breakpoint test'])

K.lesson('load', 'Load and stress tests', f'''
<h3>Everyday life first</h3>
<p>The load test is the most important one, and it is also the most modest. It does not want to break anything. It asks, &ldquo;Will everybody be satisfied on a normal busy day?&rdquo;</p>
<p>Think of the lift from the example below. It is designed for ten people. So one lets ten people ride in it, up and down, for an hour. Not two, that says nothing. Not twenty, that is a different question.</p>
{scene('a lift in an office tower', '<p>A lift is rated for 10 people. A load test puts 10 people in it many times and checks it still moves at normal speed. A stress test (in a safe lab) adds people to see whether the lift refuses to move with a clear alarm, or gets stuck between floors. A good lift refuses politely and works again when people step out.</p>')}
<h3>Two questions side by side</h3>
{table(['', 'Load test', 'Stress test'], [
    ['Load', 'Expected peak, for example 100 percent', 'Above peak in steps, 150 to 300 percent or more'],
    ['Question', 'Do we meet the targets?', 'What breaks first, and do we recover?'],
    ['Length', 'Ramp up plus 30 to 60 minutes steady', 'Steps of 10 to 15 minutes each'],
    ['Result', 'Pass or fail against targets', 'The weak part, the failure mode, the recovery time']])}
<p>With the load test there is a yes or a no at the end. For this the goals have to be fixed beforehand, for example 95 per cent of the answers in less than 500 ms and fewer than one per cent errors. If you only think about what would be good enough after the test, you will always find that the result is good enough.</p>
<p>With the stress test there is no yes and no. There is a story. &ldquo;At 150 per cent it became slower. At 200 the first errors came, from the database. At 250 it was no longer reachable. When we went back down, it took eleven minutes until it was healthy again.&rdquo; Each of these sentences is worth money.</p>
<p>The last one is overlooked most often. Look at a person who has fainted because of the heat. The question of whether they get up again by themselves when they are in the shade is at least as important as the question of the temperature at which they fell over. A system that remains lying there after a rush until somebody restarts it at night is ill. One that recovers by itself is called resilient.</p>
{run('shape')}
<h3>Four steps up the stairs</h3>
<p>The output is the plan for a stress test. 100 users for ten minutes, then 150, 200, 250. 40 minutes in all.</p>
<p>Why steps, and not a slope? Because each step gives you a clean measurement. If at minute 25 something breaks, you know that it was with 200 users. On a slope you would only know that it was somewhere around there.</p>
<p>And why ten minutes for each step? Because a system needs time until it shows how it feels. In the first minute after a step everything is unsettled. Memory is being filled, connections are being opened, a second server may be starting. If you hold it for only one minute, you measure the unrest. With ten you can throw away the first three and still have seven good ones.</p>
<p>Work it out for yourself. If your normal peak is 300 users and you would like to go up to 250 per cent in five steps, then these are 300, 412, 525, 637 and 750. With ten minutes each, 50 minutes. In addition there are ten minutes at the end with 300 again, to see whether it recovers. This last step is missing in most plans. It costs ten minutes and answers the most important question.</p>
<h3>What does &ldquo;politely&rdquo; mean</h3>
<p>When a restaurant is full, a good waiter says at the door, &ldquo;I am sorry, we have nothing free until nine. May I write down your name?&rdquo; A bad one lets everybody in, and then 80 people sit there for two hours without food, including those who had been there early.</p>
<p>With a server it is the same. If too much comes, it should turn away some of it quickly and clearly, with a friendly page, and go on serving the others well. If it accepts everything, then everybody waits, and in the end nobody gets anything. In the stress test look at how it fails. An error after 50 ms is better than one after 60 seconds.</p>
''', kw=['load test', 'stress test', 'resilience', 'recovery', 'step load'])

K.lesson('spike', 'Spike, soak and breakpoint tests', f'''
<h3>Three special cases with a story</h3>
{table(['Test', 'Load shape', 'Typical length', 'What it catches'], [
    ['Spike', 'Sudden jump, then back down', 'Minutes', 'Slow auto scaling, missing rate limits, cold caches'],
    ['Soak or endurance', 'Normal load held flat', '4 to 24 hours or more', 'Memory leaks, connection leaks, disk filling, slow drift'],
    ['Breakpoint or capacity', 'Slow steady rise', 'Until a target fails', 'The real capacity and the headroom'],
    ['Scalability', 'Same test with 1, 2, 4 servers', 'One run per size', 'Whether adding servers adds throughput']])}
<h3>The gust</h3>
<p>At ten in the morning the results of an examination are published. At 9:59 there are 200 visitors, at 10:01 there are 60,000. This is a spike.</p>
<p>Why is it something other than a stress test, when it goes up high in both cases? Because of the time. In the cloud a system can grow by itself: if it gets full, another server is started. But a server needs perhaps three minutes until it is awake. If the load rises over an hour, this does not matter. If it rises within 30 seconds, the rush is over before the help has arrived.</p>
<p>There is another reason. In quiet times many systems have a memory for what was asked most recently, a cache, and this is cold at the beginning. 60,000 people want something which nobody has asked for yet, and each request goes right down to the database. After a minute the cache is warm, and everything runs smoothly. But one has to survive this minute.</p>
<h3>The night in the drizzle</h3>
<p>With the soak test one waits for something that is too slow to be seen.</p>
{run('soak')}
<p>The program has written down the memory of a server once an hour: 512 MB, 540, 566, up to 693 after seven hours. Between one hour and the next there are 24 to 28 MB. If you had run a test of half an hour, you would have seen 13 MB more and thought nothing of it. Memory always goes up and down a little.</p>
<p>But it does not go down. On average it is 25.9 MB per hour. The server has 2,048. So it still has 2,048 − 693 = 1,355, and</p>
<p>1,355 ÷ 25.9 = 52.4 hours</p>
<p>After a little more than two days it falls over. If you start it on Friday evening, it is Sunday at midnight. Now you also understand why somebody in the company says, &ldquo;Funny, it always happens on Sundays.&rdquo;</p>
<p>Something like this is called a leak. Somewhere something is taken and not given back, like library books. One book does not matter. After a year the shelf is empty. In the same way connections to the database can leak, or a disk can fill up with notes until nothing fits any more.</p>
{note('A soak test that looks fine for one hour can still fail at hour seven. Graph memory and response time over the whole run, not only the final averages.', 'warn')}
<h3>The weights</h3>
<p>The breakpoint test is the simplest of all: slowly more and more, until a goal is missed. The number at which this happens is the capacity.</p>
<p>This one number answers a question that every boss asks at some point: &ldquo;How many can we take?&rdquo; And it gives you a second one for free, the headroom. If your busiest hour has 300 users and it breaks at 480, then you have</p>
<p>(480 − 300) ÷ 300 = 0.6</p>
<p>so 60 per cent of air. If your shop grows by 20 per cent per year, you can work out when it will become tight: 300, 360, 432, 518. In the third year. So you have two years to do something about it, in peace and quiet. Compare this with the evening on which one finds out by accident.</p>
''', kw=['spike test', 'soak test', 'endurance test', 'breakpoint', 'capacity test', 'headroom', 'memory leak', 'scalability'])

K.lesson('jm', 'How each shape is built in JMeter', f'''
<h3>How to draw a mountain with JMeter</h3>
<p>Now you know the shapes. How do you tell JMeter? By means of the thread group. This is the part of a plan in which it says how many virtual users there are and when they come.</p>
<p>The ordinary Thread Group knows three things: how many, how quickly they arrive, and how long they stay. With this you can draw a table mountain. 100 users, in 600 seconds, for a total of an hour. For smoke, load and soak tests this is entirely sufficient. These are three quarters of all tests.</p>
{versus('Which thread group for which test', ['Test', 'Built in choice', 'Plugin choice'], [
    ['Smoke', 'Thread Group, 1 to 5 threads, 1 loop', 'Not needed'],
    ['Load', 'Thread Group with ramp up and a duration', 'Concurrency Thread Group'],
    ['Stress (steps)', 'Several Thread Groups with start delays, or Open Model Thread Group', 'Concurrency or Ultimate Thread Group'],
    ['Spike', 'Open Model Thread Group: rate() then a higher rate()', 'Ultimate Thread Group'],
    ['Soak', 'Thread Group with a long duration', 'Concurrency Thread Group'],
    ['Breakpoint', 'Open Model Thread Group with a rising rate', 'Arrivals Thread Group']],
    'Start with the plain Thread Group. Reach for the Open Model Thread Group or plugins when you need steps or a fixed arrival rate.')}
<h3>Reading the table with one example</h3>
<p>Suppose that you want the stairs: 100, 150, 200, 250. With the ordinary Thread Group you need a trick. You take four of them. The first has 100 users and begins at once. The second has 50 and begins after ten minutes. The third has 50 and begins after 20, the fourth has 50 after 30. Together they make the stairs. It works, and it is a little awkward, because you have four copies of the same script, and if you change something, you have to do it four times.</p>
<p>It is easier with an additional plugin, the Concurrency Thread Group. There you enter, &ldquo;up to 250, in four steps, ten minutes each,&rdquo; and it draws a picture of it.</p>
<p>And the Open Model Thread Group thinks differently from the ground up. It does not ask, &ldquo;How many people are in the shop?&rdquo; but, &ldquo;How many come through the door per second?&rdquo; This is an important difference. When the shop becomes slow, the first way of thinking has a peculiar effect. The 100 people are standing in the queue, and as long as they are standing there, nobody new comes. The shop gets a rest just when it is in difficulty. In real life people keep coming. They do not know that it is full inside.</p>
<p>You do not have to understand this fully now. In the chapter on thread groups you will build both and see with real numbers how differently they turn out. For now remember this: for the question, &ldquo;Will we survive the gust?&rdquo; the second way of thinking is the honest one.</p>
{see('jmeter', 'jm-threads', 'Thread groups and load shapes', 'Builds every one of these shapes as a real .jmx plan.')}
''', kw=['Thread Group', 'Open Model Thread Group', 'Concurrency Thread Group', 'Ultimate Thread Group', 'load shape'])

K.lesson('more', 'Other names you will hear', f'''
<h3>Other names on the list</h3>
<p>If you read job advertisements or prepare for an exam such as ISTQB, more names come up. Do not let them confuse you. Most of them do not describe a new shape but a different view.</p>
{table(['Name', 'What it checks'], [
    ['Volume test', 'Behaviour with large amounts of data, not many users'],
    ['Concurrency test', 'Many users doing the same action at the same moment'],
    ['Configuration test', 'Which settings give the best performance'],
    ['Baseline test', 'Numbers recorded today to compare with every later release'],
    ['Component test', 'One API, query or service alone'],
    ['Smoke test', 'A tiny load to prove the script and environment work']])}
<h3>The same shop, looked at from six sides</h3>
<p>Volume test: few people, but a warehouse with ten years of old stock in it. In a new database everything is fast. With 50 million orders in it, a search that was carelessly written takes a minute. Many tests go well only because the test database is empty. If you remember one thing from this lesson, let it be this one.</p>
<p>Concurrency test: 40 people reach for the last box at the same moment. How many boxes are sold? If the answer is not &ldquo;one&rdquo;, there is an error in the program that nobody will ever find with one single user.</p>
<p>Configuration test: the same test with 20 and with 50 connections to the database. Which is better? It is not always the larger number.</p>
<p>Baseline: today&rsquo;s result, framed and hung on the wall. Without it you can say in March, &ldquo;480 ms,&rdquo; and nobody knows whether this is better or worse than before.</p>
<p>Component test: only the oven and not the entire kitchen. It is quick and easy to repeat, so it can run with every change. But a fast oven does not yet make a fast kitchen.</p>
<p>And the smoke test you already know.</p>
{note('Interviewers often ask the difference between load, stress, spike and soak. Answer with the load shape and the question each one answers.', 'exam')}
<h3>Which one when</h3>
<p>If you only have time for one, take the load test. If you have time for two, take the soak test with it, overnight, since it costs you nothing but patience. Before a big event you add stress and spike. And once a year, or when somebody asks about growth, the breakpoint.</p>
<p>One mistake is made by nearly all beginners. They would like to answer all the questions in one single test: &ldquo;We go up to 1,000, stay there for eight hours, and see what breaks.&rdquo; If something then breaks after three hours, was it the load or the leak? You do not know. One test, one question.</p>
''', kw=['volume test', 'concurrency test', 'configuration test', 'baseline', 'benchmark', 'ISTQB'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Normal busy day, too busy, sudden rush, and a very long day are four different tests.</p>',
    '<p>Load, stress, spike, soak, breakpoint and scalability tests, each with its shape and question.</p>',
    '<p>Choose the mix from risks, build the shapes with thread groups or the Open Model Thread Group, and read recovery.</p>',
    '<p>Continuous performance testing, chaos and load combined, capacity models that predict the breakpoint.</p>')}
{grow('Name six test types.', 'Build their shapes in JMeter.', 'Choose tests from business risk.')}
{deep('closed and open workload models', '<p>In a closed model a fixed number of users loop, so when the server slows down, they send fewer requests. In an open model new users arrive at a fixed rate whatever the server does, which is closer to the real internet. A closed test can hide overload, because slow responses automatically slow the load. The Open Model Thread Group and the Constant Throughput Timer help create open style load in JMeter.</p>')}
<h3>A second example: water for a new district</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A town has built a new district with 800 flats. Before the people move in, the engineer for the waterworks, Mr Mbeki, has to say whether the pipes are sufficient.</p>
<p>First he turns on one single tap in the last house. Does water come out, and is it clear? It is brown. Somebody had forgotten to flush the pipe. It would have been embarrassing to find this out with 800 taps. This was the smoke test.</p>
<p>Then the ordinary morning. Between half past six and half past seven everybody showers. His colleagues open 300 taps in empty flats, for one hour. The pressure on the top floor stays above the limit that is laid down. Passed. There was a limit, it was known beforehand, and there is a yes.</p>
<p>Now it gets interesting. 400 taps, 500, 600, ten minutes for each. At 500 there is only a trickle on the top floor. At 600 the pump goes off with a bang. He writes both down. And he looks at what happens when they are closed again. The pump does not start by itself. Somebody has to drive there with a key. &ldquo;In the middle of the night,&rdquo; he says, &ldquo;this would be me.&rdquo; A small switch is added which starts it again after five minutes. The pump would have gone off once in ten years, perhaps. But it would have remained off.</p>
<p>The half-time break of a big football match is the gust. A whole district goes to the toilet within three minutes. He tests it by having 500 people open their taps at a whistle. The pressure falls, and then something happens that did not happen on the stairs: the water hammers in the pipes, and at one place a joint begins to leak. The amount was the same as before. The suddenness was new.</p>
<p>After that they leave it running for four days, with an ordinary amount. On the first day everything is fine. On the third the pump is two degrees warmer than on the first. On the fourth another one. He does the sum, and after five weeks it would be too hot. A filter is clogging up. In a test of one hour nobody would have noticed.</p>
<p>At the end he closes everything and has it opened tap by tap, slowly, until the pressure falls below the limit. It is 470. The district needs 300. &ldquo;So there is still room for 170 taps,&rdquo; he tells the mayor, who would like to build another two houses. &ldquo;Two houses, yes. Four, no.&rdquo;</p>
<p>They were the same pipes for the whole week. He asked them six different questions.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We did a load test, so we are prepared for the sale.&rdquo; You are prepared for a normal busy day. The load test never went above it. This is like somebody who has passed the driving test in good weather and concludes from this that they can drive on ice. It is not that the test was bad. It answered a different question. So whenever somebody says, &ldquo;It has been tested,&rdquo; ask in a friendly way, &ldquo;With which shape?&rdquo;</p>
''', kw=['beginner', 'expert', 'open model', 'closed model'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose a thing in your household and invent all seven tests for it, for example for a chair, the internet connection or the washing machine. For each write down the question, the shape over time, and what you would look at. For one of them carry out the smoke test and the load test for real.</p>
<p>Then look at the spike in the animation and write down in two sentences why the response time can still be high in minute 28, although the users have already gone.</p>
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
