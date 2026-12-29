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
<h3>The cloakroom attendant and her visitors</h3>
<p>A theatre is to be tested before it opens. The director hires extras who play the audience. He gives each of them the same slip: &ldquo;Come in, hand in your coat, buy a programme, look for your seat, leave.&rdquo; They do it one after another from the top to the bottom, and when they have finished, they begin again from the front.</p>
<p>An extra does precisely one thing at a time. While she is waiting for her coat, she does not buy a programme. This is important. She waits until the cloakroom attendant has finished, no matter how long it takes, and only then goes on.</p>
<p>In JMeter such an extra is called a thread. The slip is your plan. And a group of extras who all have the same slip is a Thread Group.</p>
<h3>A thread is not a person but plays one</h3>
<p>Inside your computer there is nobody with a coat, of course. A thread is a small worker within the Java program. It sends a request, waits for the answer, writes down how long it took, and takes the next line. If you want 200 virtual users, then 200 of these workers are running at the same time.</p>
<p>This has two consequences. Each worker needs space, as you know from the chapter on installation. And each worker can only do one thing at once, just like a person who waits for a page before clicking.</p>
{table(['Real life', 'In JMeter'], [
    ['One shopper', 'One thread'],
    ['A crowd of shoppers doing the same thing', 'A Thread Group'],
    ['Shoppers arriving over the first minutes', 'Ramp-up period'],
    ['How many times each shopper repeats the trip', 'Loop Count'],
    ['How long the shop stays open for the test', 'Duration in the thread lifetime'],
    ['Browsers and buyers', 'Two thread groups with different numbers of threads']])}
<h3>Why several groups</h3>
<p>At the theatre not everybody has the same slip. Most come, see the play and go home. A few buy a season ticket at the box office. And three critics write something. If you put everybody into one group, all 200 would have to buy a season ticket. The box office would collapse, and you would report a problem that nobody will ever have.</p>
<p>So take one group for each kind of visitor. 180 look, 15 buy, 5 search for something very complicated. You get three groups with three different numbers. And if somebody asks tomorrow, &ldquo;What happens if twice as many buy?&rdquo;, then you change one single number.</p>
{note('A thread name like <code>Shoppers 1-3</code> means thread group number 1, thread number 3. You see it in View Results Tree and in the results file.', 'tip')}
''', kw=['thread', 'virtual user', 'Thread Group', 'crowd', 'thread name'])

K.lesson('fields', 'Every field of the Thread Group', f'''
<h3>The form at the car hire counter</h3>
<p>When you hire a car, you get a form with twelve fields. Most people fill in three and sign the rest. Only when something goes wrong do they read what was written under &ldquo;excess&rdquo;. In a thread group it is worth reading the small print beforehand, since there are only eight fields.</p>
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
<h3>What should happen if something goes wrong</h3>
<p>At the very top there is the question that most people skip: what does an extra do when a request fails?</p>
<p>&ldquo;Continue&rdquo; means that they go on. This is the usual setting. If the picture of the day does not load, you still go on shopping.</p>
<p>But imagine that the sign-in fails. The extra now has no pass. They go to the basket and are sent away. They go to the till and are sent away. In the results there are now four errors, although there was only one. &ldquo;Start Next Thread Loop&rdquo; is better here: throw the slip away and start again from the front. Then you count one error, and it is the right one.</p>
<p>&ldquo;Stop Test&rdquo; ends everything for all. It is useful if a mistake makes the whole test worthless, for example if the test data are missing. For a load test it is dangerous, since there is nearly always one error in 100,000, and it would then stop everything at half past two in the morning.</p>
<h3>The start, calculated exactly</h3>
{run('starts')}
<p>10 users, 100 seconds. The distance from one to the next is 100 ÷ 10 = 10 seconds. The first comes at 0, the second at 10, the third at 20. When does the tenth come?</p>
<p>(10 − 1) × 10 = 90 seconds</p>
<p>So at 90 and not at 100. After the first there are only nine distances left. It is the same as with a fence: with ten posts there are nine gaps between them. This does not sound important, but if you say later, &ldquo;From second 100 all of them were there,&rdquo; you can also say, &ldquo;from second 90.&rdquo; If you calculate it the wrong way round, the last user is missing in your measurement.</p>
<h3>Rounds or time</h3>
<p>With the loop count you say, &ldquo;Each one makes five rounds.&rdquo; This is good for trying things out, since you can count how many samples should come out. With a load test it is a disadvantage. If the server is quick, everybody is finished after two minutes. If it is slow, it takes twenty. And at the end the quick ones have already gone, while the slow ones are still running. So the load is getting less while you are measuring.</p>
<p>This is why for a real test one takes &ldquo;Infinite&rdquo; and a duration, here 300 seconds. Everybody runs until the bell rings.</p>
{gotcha('Duration is only checked between samples. JMeter does not cut off a request that is waiting for an answer, so a test can end a little later than the duration says.')}
<p>With this box remember the theatre. When the bell rings, nobody throws the visitors out while the cloakroom attendant is holding their coat in her hand. They wait until the coat has been handed over. If the server needs 40 seconds for an answer, then the test ends 40 seconds after the bell.</p>
<h3>The two ticks</h3>
<p>&ldquo;Same user on each iteration&rdquo; means that somebody who begins the second round is still the same person, with the same cookies. In a shop for regular customers this is right. On an information page to which strangers come all the time you take the tick away.</p>
<p>&ldquo;Delay Thread creation until needed&rdquo; means that the extras are only fetched when it is their turn. Without the tick, all of them are standing in the corridor from the beginning and take up space. With 50 this does not matter. With 5,000 and a start of an hour it does.</p>
{deep('validate a thread group in one click', '<p>Right click a Thread Group and choose <b>Validate</b>. JMeter runs it with one thread, one iteration and no timers, which is the quickest way to check a plan works before a real run. The numbers come from properties such as <code>testplan_validation.nb_threads_per_thread_group</code> that you can change in user.properties. Right click also offers Start and Start no pauses for only the selected groups.</p>')}
<p>This last thing is a quiet favourite of many professionals. &ldquo;Validate&rdquo; runs your group once, with one user and without pauses. Within two seconds you know whether everything is all right. Do this every time before you start the big run.</p>
''', kw=['Thread Group fields', 'action after sampler error', 'ramp-up', 'loop count', 'infinite', 'duration', 'startup delay', 'delay thread creation', 'validate'])

K.lesson('life', 'setUp and tearDown thread groups', f'''
<h3>Before the guests come and after they have gone</h3>
<p>A restaurant opens at six. At five somebody comes, switches on the oven, and checks whether there is gas. If there is no gas, it makes no sense to let in 60 guests. And at eleven, when the last one has gone, somebody stays behind, counts the till and switches everything off.</p>
<p>This person does not belong to the guests. They are only there once, and they come before and after everybody else.</p>
<p>In JMeter there are two special groups for this. The setUp Thread Group runs first, and only when it has finished do the others begin. The tearDown Thread Group runs when all the others have gone.</p>
{jplan('life', 'setUp, main and tearDown in one plan', LIFE, notes=[
    ('setUp Thread Group', '1 thread, runs first. Checks /health says UP.'),
    ('Shoppers', '3 threads, 3 s ramp-up, infinite loops, duration 8 s, think time 500 ms.'),
    ('tearDown Thread Group', '1 thread, runs after Shoppers have stopped.')])}
<h3>Reading the run</h3>
<p>In this plan there are three groups. The first one asks once whether the shop is alive. Then three shoppers come and look at the start page for eight seconds, with a pause of half a second. At the end somebody asks the shop for its statistics.</p>
<p>Look at the numbers. &ldquo;Health check: 1.&rdquo; &ldquo;Server stats: 1.&rdquo; And in between &ldquo;Home page: 39&rdquo;. You can check this. One round takes a pause of 500 ms and 21 ms for the answer, so 521 ms. In eight seconds a user manages about 15 rounds. But the second only comes after one second, the third after two. So they have 8, 7 and 6 seconds:</p>
<p>(8 + 7 + 6) ÷ 0.521 = 40.3</p>
<p>39 were counted. This fits, since each one had to break off a round at the end.</p>
<p>By the way, look at the first line, with the health check of 41 ms, twice as much as the others. It is the first request of the whole run. A path had to be opened for it. You will see this in every test.</p>
<h3>What one does with it</h3>
<p>Before: check whether the system is there at all. Create 500 test customers. Fetch a pass that everybody may use, and pin it on the notice board, so save it as a property. After: delete the 500 customers again. Read out how many orders the server has counted, and compare it with your own number.</p>
<p>This last one is a wonderful check. If you have sent 1,000 orders and the server says 994, you have found something that no average time would ever have shown you.</p>
{note('tearDown does not run when you stop a test with the Stop button. After a graceful Shutdown it runs only when the Test Plan option <b>Run tearDown Thread Groups after shutdown of main threads</b> is ticked.', 'warn')}
<p>And note the common mistake in this box. Whoever stops the test with the red octagon sends everybody out into the street, including the person who wanted to switch off the oven. The 500 test customers stay where they are.</p>
''', kw=['setUp Thread Group', 'tearDown Thread Group', 'test data', 'lifecycle', 'Run tearDown after shutdown'])

K.lesson('models', 'Closed and open workload models', f'''
<h3>Two kinds of queue</h3>
<p>Think of a canteen kitchen in a factory with 50 workers. Everybody comes, eats, works, comes again. If the kitchen is slow today, what happens? The people wait longer, so they come back later. There can never be more than 50 in the queue. The slowness slows down the queue as well.</p>
<p>Now think of an ice cream parlour on a hot Sunday. If the seller is slow, does it stop people from coming? No. Every minute five new ones come round the corner. They know nothing of the ones who are waiting inside. If the seller only manages four per minute, then the queue grows by one person every minute. After an hour there are 60 people out in the street.</p>
<p>The canteen is the closed model. The ice cream parlour is the open one. And this difference decides whether your test sees a disaster or overlooks it.</p>
{run('closed')}
<h3>What the program calculates</h3>
<p>10 users, each pauses for 1 second and waits for the answer. With an answer in 100 ms:</p>
<p>10 ÷ (1 + 0.1) = 9.1 requests per second</p>
<p>With an answer in 2 seconds:</p>
<p>10 ÷ (1 + 2) = 3.3 requests per second</p>
<p>So the server becomes twenty times slower, and how does your test react? It sends only a third as many. It is considerate. It behaves like the workers in the factory. In reality it is a Sunday, and people are still coming at 9 per second.</p>
<p>This is dangerous in a very practical sense. You write in your report, &ldquo;Even with a slow server there were no errors.&rdquo; This is true. But only because your test stepped on the brake by itself.</p>
{viz('jmthreads')}
<h3>What the animation shows</h3>
<p>Choose the thread group and look at the line. With the classic one you see a ramp and then a level. Every two seconds one more, at second 6 there are 4, at second 13 there are 7, from second 19 all ten.</p>
<p>Then take the stairs. The line does not rise evenly. It goes up in steps and stays on each step for a while. This is good for finding out on which step things begin to go wrong.</p>
<p>And then the open model. Here the line no longer means &ldquo;how many are there&rdquo; but &ldquo;how many come per second&rdquo;. Move the slider for the users and read the text beside it each time.</p>
{table(['', 'Closed model', 'Open model'], [
    ['You set', 'Number of users', 'Arrivals per second'],
    ['Slow server means', 'Fewer requests per second', 'More users waiting at the same time'],
    ['Good for', 'Apps with a known number of users, like staff in an office', 'Public websites, APIs, sale days'],
    ['JMeter elements', 'Thread Group, Concurrency Thread Group', 'Open Model Thread Group, Arrivals Thread Group (plugin)']])}
<h3>Which one to take</h3>
<p>Ask yourself one question: do the people know of each other? In an office with 200 employees who all work with one program the number is fixed. Closed. With a public website anybody can come at any time. Open.</p>
<p>If you do not know, take the open one for the question, &ldquo;What happens on the day of the sale?&rdquo;, and the closed one for the question, &ldquo;How many people can work at the same time?&rdquo;</p>
{see('jmeter', 'jm-workload', 'Workload models in depth', 'Pro 2: how to turn real traffic numbers into a model.')}
''', kw=['closed model', 'open model', 'arrival rate', 'coordinated omission', 'workload'])

K.lesson('open', 'The Open Model Thread Group', f'''
<h3>A timetable in place of a list of names</h3>
<p>For the opening of a museum the director can plan in two ways. &ldquo;I will invite 50 people.&rdquo; Or, &ldquo;I expect five visitors per second, for ten seconds.&rdquo; In the second case he does not know who is coming, and not how many will be in the building at the same time either. This is the result and not the plan.</p>
<p>The Open Model Thread Group works like the second one. You do not enter a number of users. You write a timetable, in a small language of its own.</p>
{table(['Schedule', 'Meaning'], [
    ['<code>rate(10/sec) random_arrivals(1 min)</code>', 'Constant 10 new users per second for 1 minute'],
    ['<code>rate(0) random_arrivals(1 min) rate(10/sec)</code>', 'Climb from 0 to 10 per second over 1 minute'],
    ['<code>rate(10/sec) random_arrivals(1 min) pause(2 sec)</code>', 'Hold, then give running users 2 s to finish'],
    ['<code>rate(${__P(rate,5)}/sec) random_arrivals(${__P(dur,60)} sec)</code>', 'Read the numbers from properties'],
    ['<code>/* a comment */</code> and <code>// a comment</code>', 'Comments inside the schedule']])}
<h3>Reading the timetable</h3>
<p>rate(5/sec) random_arrivals(10 sec) pause(2 sec)</p>
<p>&ldquo;Five per second. Let them arrive at random, for ten seconds. Then wait for two seconds.&rdquo;</p>
<p>At random is important. Real people do not come precisely every 200 ms. There is a moment when three come at once, then nobody for a while. For a server this is harder than an even stream, and it is closer to the truth.</p>
<p>If you put two rates around it, the load climbs. rate(0) random_arrivals(1 min) rate(10/sec) means: begin with nobody, and after one minute it is ten per second. So the ramp is a straight line between the two numbers.</p>
{jplan('open', 'Five arrivals per second for ten seconds', OPEN, notes=[
    ('Open Model Thread Group', 'Schedule rate(5/sec) random_arrivals(10 sec) pause(2 sec).'),
    ('Home page', 'Each arrival opens the home page once.')])}
<h3>The real run</h3>
<p>50 samples in 12 seconds. 5 per second for 10 seconds gives 50. Exactly right, and yet nobody ever said &ldquo;50 users&rdquo;. JMeter created a new thread each time somebody arrived.</p>
<p>Each of them made one request in 22 ms and went. How many were there at the same time? You can calculate this with Little&rsquo;s law from the chapter on numbers: 5 per second × 0.022 seconds = 0.11. So most of the time there was nobody at all in the shop. If the server took 4 seconds, there would be 20. And you would see how the number climbs while the number of arrivals remains the same. This is precisely the queue in front of the ice cream parlour.</p>
{gotcha('Without the pause, the last arrival of a test run made while building this page failed with Socket closed, because the group stopped its thread in the middle of the request. Always end an open model schedule with a short pause.')}
<p>The two seconds of pause at the end are the time in which the last ones are allowed to finish their ice cream. Without them the door is slammed while somebody is still standing at the counter. This then appears in the results as an error of the server, although it was your own door.</p>
<p>One more word of caution. This group is marked as experimental by the makers. It works well, but details may still change. And at an open rate against a server that has broken down, more and more threads come into being. Watch the memory, and set response timeouts, so that nobody stays for ever.</p>
''', kw=['Open Model Thread Group', 'schedule', 'rate', 'random_arrivals', 'pause', 'experimental'])

K.lesson('plugin', 'Concurrency and Ultimate thread groups (plugins)', f'''
<h3>The staircase at the swimming baths</h3>
<p>With new swimming baths they do not let in 600 people on the first morning. They let in 200 and look. Is the water still warm? Are the showers working? After half an hour 400. Then 600. If something goes wrong, they know, &ldquo;It was all right with 400, with 600 it was not.&rdquo;</p>
<p>With an even ramp you do not see this so clearly. At the moment at which it goes wrong there are 437 people inside, a second later 441. No level is held for long enough to look at it calmly.</p>
<p>This is what the Concurrency Thread Group is for. It does not come with JMeter. It is an attachment from the Plugins Manager with the abbreviation jpgc-casutg.</p>
{cfg('Concurrency Thread Group fields', [
    ('Target Concurrency', '6', 'Threads to keep busy at the top'),
    ('Ramp Up Time', '6', 'Time to reach the target'),
    ('Ramp-Up Steps Count', '3', 'Number of stairs. Empty or 0 means a smooth climb'),
    ('Hold Target Rate Time', '4', 'How long to stay at the target'),
    ('Time Unit', 'seconds', 'Or minutes'),
    ('Thread Iterations Limit', '(empty)', 'Empty means no limit')])}
{run('stairs')}
<h3>The stairs in the output</h3>
<p>Target 6, in 6 seconds, with 3 steps. So each step is 2 users high and 2 seconds wide. In the output you see the hash signs growing: 2, 2, 4, 4, 6, 6, and then it stays at 6 for the four seconds of holding.</p>
{jplan('stairs', 'Stairs to six users', STAIRS, notes=[
    ('Concurrency Thread Group', 'Plugin element from jpgc-casutg 3.1.1: 6 users, 3 steps over 6 s, hold 4 s.'),
    ('Slow page 200 ms', 'Each request takes about 200 ms, so one user makes about 4 to 5 requests a second.')])}
<h3>What the real run says about the shop</h3>
<p>The page has a delay of 200 ms. The shop needs a little more, on average 263. One user therefore manages 1,000 ÷ 263 = 3.8 per second. With six users:</p>
<p>6 × 3.8 = 22.8 per second</p>
<p>And this is what it says in the second line of the run: 23.0 per second, with all six. In the first line, which contains the whole climb, it is only 15.6. The last line, over everything, says 18.1.</p>
<p>Which number is right? All three, but they answer different questions. If you are asked, &ldquo;What can six users do?&rdquo;, then only the 23.0 is a good answer. The 18.1 contains the time when there were only two. So never take the number over the whole run if the load was not even. Look at the step.</p>
<p>And one more observation. The times hardly change, from 262 to 264. The shop has eight workers, and with six users there is always one free. The staircase has not yet reached the place where it hurts. If you want to see that, build it up to 16.</p>
{table(['Plugin group', 'Shape', 'Model'], [
    ['Concurrency Thread Group', 'Stairs up to a target, then hold', 'Closed'],
    ['Ultimate Thread Group', 'Any shape from rows: start count, delay, startup, hold, shutdown', 'Closed'],
    ['Arrivals Thread Group', 'Target arrivals per minute or second, stairs', 'Open'],
    ['Free-Form Arrivals Thread Group', 'Arrival rate from a table of points', 'Open']])}
<h3>Another small advantage</h3>
<p>If a user in the normal group stops, there is one less. The Concurrency Thread Group makes sure that somebody else takes the place. &ldquo;Keep six people in the pool, no matter who.&rdquo; This is why it is called concurrency and not number of users.</p>
''', kw=['Concurrency Thread Group', 'Ultimate Thread Group', 'Arrivals Thread Group', 'jpgc-casutg', 'stairs', 'target concurrency', 'plugin'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Threads, ramp-up and loops in one Thread Group.</p>',
    '<p>Infinite loops with a duration, setUp and tearDown groups, validation mode.</p>',
    '<p>Open Model or Concurrency Thread Group chosen on purpose, numbers from __P properties.</p>',
    '<p>One group or arrival rate per user journey, shaped from production traffic and checked against it.</p>')}
{grow('Run a plan with duration instead of loops.', 'Add setUp and tearDown groups.', 'Try the same test in closed and open model and compare.')}
<h3>A second example: the ferry to the island</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A ferry company wants to know whether its new landing stage will be good enough for the summer. Nadia plans the trial.</p>
<p>She has 60 volunteers. Her first plan is simple. Everybody crosses to the island, gets off, walks round the lighthouse, and comes back. As soon as they are back, they get in line again. In the morning one of the two gangways jams. Everything takes twice as long. Nadia looks at the queue on the landing stage. It has not become any longer. &ldquo;It works even with one gangway!&rdquo; she writes down.</p>
<p>Her grandfather, who was a ferryman for 40 years, looks at it and shakes his head. &ldquo;In July they come by train. Every half hour 200 people get off, whether your gangway is working or not. Your 60 are always the same ones. If they are waiting on the island, they cannot be waiting here.&rdquo;</p>
<p>So in the afternoon she does it differently. She stands at the station, and sends five people down to the harbour every minute, no matter what is going on there. When they have come back, they walk up to the station again and mix with the others. With both gangways it works. She blocks one. After ten minutes there are 20 people on the landing stage, after twenty 40. The queue does not stop growing. Now she knows what happens in July.</p>
<p>She also changes the groups. Until now everybody had walked with a rucksack. The grandfather asks, &ldquo;And the ones with a bicycle?&rdquo; So there are three groups: 48 with a rucksack, 10 with a bicycle, 2 with a wheelchair. The bicycles take up as much time at the gangway as all the others together.</p>
<p>Before the first crossing, one man goes on board alone, starts the engine and looks at whether the life jackets are there. One day they are locked up, and the key is in the office. The trial begins half an hour later. If the 60 had already been standing there, they would have been angry. In the evening somebody stays behind and counts the life jackets. Two are missing. Nobody had noticed.</p>
<p>And on the last day she makes stairs. An hour with 2 per minute, an hour with 4, an hour with 6. With 4 everything is quiet. With 6 people begin to push. In her report there is one sentence with a number and not, &ldquo;It got worse at some time in the afternoon.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;100 threads are 100 visitors to our website.&rdquo; One is a number of people who are there at the same time. The other is usually the number of people who come in the course of an hour. If each stays for three minutes, then with 100 visitors per hour there are on average 100 × 3 ÷ 60 = 5 present at the same time. Whoever starts 100 threads for this tests twenty times too much. The reverse is also possible: 10,000 visitors per hour, and somebody starts 100 threads, because it is such a nice round number. It ought to have been 500. So always ask first: per hour, or at the same time?</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Sit down in a café or stand at a bus stop for ten minutes and write down two numbers: how many new people come per minute, and how many are there at the same time. Work out from this how long each one stays on average. Then decide whether this place is a canteen or an ice cream parlour.</p>
<p>After that take the plan with the stairs and change the target to 12 with 6 steps. Write down beforehand on which step the time will begin to rise. Remember: the shop has eight workers.</p>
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
