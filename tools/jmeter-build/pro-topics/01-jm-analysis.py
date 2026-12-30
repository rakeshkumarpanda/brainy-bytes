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
<h3>The four questions at the doctor&rsquo;s</h3>
<p>A doctor who is called to somebody in the night asks four things before anything else: pulse, breathing, temperature, is the person responsive? In a minute she has a picture. She would never look at only one of them. A pulse of 60 is wonderful, unless the person is not breathing.</p>
<p>After a load test there are also four numbers, and they belong together. How much was done: throughput. How long did it take: response time, as a percentile. How much went wrong: error rate. And how many were there: active users.</p>
{table(['Number', 'Where in JMeter', 'What to look for'], [
    ['Throughput', 'Aggregate Report, dashboard Throughput graphs', 'Does it grow when users grow, or go flat'],
    ['Response time percentiles', '90%, 95%, 99% Line columns, Response Time Percentiles graph', 'p95 and p99 under the goal, not only the average'],
    ['Error rate', 'Error % column, dashboard Errors table', 'Near zero, and which labels and codes fail'],
    ['Active threads', 'Active Threads Over Time graph, summary Active', 'The load you really made, ramp included']])}
<h3>Why none of them may stand alone</h3>
<p>&ldquo;Only 5 ms response time!&rdquo; With 100% errors, since the door was locked.</p>
<p>&ldquo;No errors at all!&rdquo; With one single user.</p>
<p>&ldquo;5,000 per second!&rdquo; With a 95th percentile of eight seconds.</p>
<p>&ldquo;200 users!&rdquo; Who were all sitting in the queue.</p>
<p>Each of these sentences is true, and each gives the wrong picture. If somebody tells you one number, ask for the other three. It sounds impolite, but it is the shortest way to the truth.</p>
<h3>Always along the time</h3>
<p>The four numbers are not enough either if they stand for the whole test. During a test of an hour 55 minutes may be good and 5 terrible, and on average it is &ldquo;all right&rdquo;. So look at the four in the course of time, on the curves of the dashboard, one above another. First the users: when did they come, when were all of them there? Then the throughput: did it go along? Then the time. Then the errors. From top to bottom, like the doctor.</p>
{note('The average hides the slow users. If 95 requests take 100 ms and 5 take 4 seconds, the average is 295 ms and looks fine, but 1 user in 20 waited 4 seconds. That is why goals use the 95th or 99th percentile.', 'warn')}
{see('jmeter', 'jm-metrics', 'Percentiles and averages', 'Foundations 2.1: every number explained from the start.')}
<h3>An example with all four</h3>
<p>Somebody writes to you, &ldquo;The test went well, on average 180 ms.&rdquo; You ask for the other three and get this: 200 users, 61 requests per second, 95% line 2,900 ms, errors 7%.</p>
<p>Now the picture turns round. If each user thinks for one second and gets an answer after 0.18 seconds, then 200 users should make about 170 requests per second. There were 61. So the users must have spent most of their time waiting for something that the average does not show. The 95% line tells you what: one answer in 20 takes about three seconds or longer. And 7 in 100 get nothing at all, and probably these came back very quickly and pulled the average down.</p>
<p>The first sentence was not a lie. It was one number out of four, and it was the friendliest one.</p>
''', kw=['throughput', 'response time', 'percentile', 'error rate', 'active threads'])

K.lesson('knee', 'Find the knee: when more users stop helping', f'''
<h3>The juice stall</h3>
<p>At a festival there is a stall with fresh juice, and two people are pressing. For each juice they need half a minute.</p>
<p>If one guest comes, they get their juice after half a minute. If two come at once, both do. With three, the third waits. With 20, the two at the press are still making four juices a minute, no more. Shouting does not help. The 20 only wait longer.</p>
<p>There is a point up to which more guests also means more juice sold. And from then on more guests only means a longer queue. This point is called the knee, since the curve bends there like a knee. To find it is the most important thing one can do with a load test.</p>
{viz('jmknee')}
<h3>Finding the bend</h3>
<p>In the animation the shop has two workers, and each request makes 50 ms of work. So it can do at most:</p>
<p>2 × 1,000 ÷ 50 = 40 per second</p>
<p>One user: 11.1 per second, 90 ms. Two: 22.2, still 90 ms. Three: 33.3. Everything grows evenly, and nobody notices the others. Then four: 40.0, and the time goes up for the first time, 100 ms. Six: still 40.0, but 150 ms. Eight: 200. Sixteen: 400.</p>
<p>From four users on nothing more is gained. If the users double, the waiting time doubles.</p>
<p>Now double the workers with the second suggestion. The bend moves to the right. And with the third suggestion each user thinks for a second in between. Suddenly 40 users fit in without the shop getting full, because most of them are reading at any given moment.</p>
{deep('Why response time grows in a straight line after the knee', '<p>Past the knee the server finishes a fixed number of requests per second, its capacity C. With N users and no think time, every user waits for the N minus 1 others in front. So response time is about N divided by C. Double the users and the wait doubles, while throughput stays at C.</p>')}
<h3>What the knee is good for</h3>
<p>It answers the question that everybody asks: &ldquo;How many can we cope with?&rdquo; And it is the only honest answer. Below it everything is good. Above it things get worse with every additional person, and nobody can do anything about it by working harder.</p>
<p>In practice one does not work at the knee but below it, at about 70% of it. Then there is room for a surprise. A bridge that is built for 40 tonnes does not get a sign with 40 on it.</p>
<h3>Why you should step up slowly</h3>
<p>There are two ways of looking for the knee. You can start with 16 users at once, and you will see 398 ms and 39 per second. Then you know that it is slow, but not whether the knee is at 3 or at 15.</p>
<p>Or you go up in steps: 1, 2, 4, 8, 16. Each step stays for a few minutes, until the numbers have settled. Then you see the place at which it bends. This takes longer, but it answers the question.</p>
<p>Doubling is a good way of doing it, since one gets far quickly. Once you have found the area, for example between 4 and 8, you go through it once more in small steps: 4, 5, 6, 7, 8. It is like looking for a word in a dictionary. First you open it roughly in the right place, and then you turn single pages.</p>
''', kw=['knee', 'saturation point', 'capacity', 'queue'])

K.lesson('real', 'A real knee on Brainy Shop', f'''
<h3>A real bend, measured</h3>
<p>The animation calculates. Now it was really measured. The practice shop was started slow on purpose, with two workers and 50 ms of work. Then the same plan five times: 1, 2, 4, 8, 16 users, no pauses.</p>
{steps('Run the same experiment yourself', [
    'Start the shop slow on purpose: <code>python3 shop.py --workers 2 --work-ms 50</code>.',
    'Download the plan below. It reads users with <code>${__P(users,16)}</code>.',
    'Run it 5 times: <code>jmeter -n -t knee16.jmx -l u1.jtl -Jusers=1</code>, then 2, 4, 8 and 16 with new file names.',
    'Open each file in an Aggregate Report, or make a dashboard with <code>jmeter -g u4.jtl -o rep4</code>.',
    'Write users, throughput, average and 95% in one table, and draw both lines against users.'])}
{table(['Users', 'Samples', 'Average ms', '90% ms', '95% ms', 'Max ms', 'Throughput /s'], [[str(x) for x in r] for r in KNEE])}
<h3>Reading the table from the top to the bottom</h3>
<p>Look first only at the last column. 10.8, 21.3, 39.3, 39.4, 39.3. It doubles, it nearly doubles, and then nothing more happens. Whether 4 or 16 people come, it is 39.</p>
<p>Now the column with the average. 92, 93, 101, 201, 398. Up to four users it hardly changes, then it doubles each time.</p>
<p>The bend is at 4. And the prediction was 40 per second, 39.3 were measured. The rest of 0.7 are lost when work is handed over.</p>
<p>What is interesting is also what does not happen: there are no errors. The shop does not collapse. It is patient, and it lets everybody wait. This is precisely what makes a knee so deceptive. In a test in which one only looks at the errors, 16 users look just as good as one.</p>
{jplan('knee16', 'Knee at 16 users: one product request in a loop for 8 seconds', KNEE16, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,16)}, ramp-up 0, loop forever, Duration 8 seconds.'),
    ('Product', 'GET /api/products/1 with no timer, so every user asks again at once.')], server={'workers': 2, 'work_ms': 50})}
<h3>The run with 16</h3>
<p>326 samples, on average 398 ms, 39.3 per second. The median is 403, the 90% line 407. Nearly all of them are at the same value. This is unusual, and it has a reason. If everybody is standing in the same queue and always gets in line again at the end, then everybody waits for the same time.</p>
<p>And the maximum of 1,378 ms? At the beginning all 16 rushed in at the same time, since the ramp up was 0. Somebody had bad luck. You can see this from the fact that 99% are at 1,327, although 95% are only at 412. A few single ones at the start. You would cut out the first seconds in a report.</p>
{note('One request alone took about 92 ms, not 50. The other 40 ms or so is the network stack and the small Python server outside the 50 ms of work. Real servers have this too, which is why you measure instead of guessing.', 'tip')}
''', kw=['knee', 'real run', '--workers', '--work-ms', 'capacity'])

K.lesson('laws', 'Two laws that check your results', f'''
<h3>The bathtub</h3>
<p>If ten litres per minute run into a bathtub and ten run out, the level stays the same. And if you know how long a drop stays in it on average, then you know how much is in it. Ten litres per minute, each stays for eight minutes, so 80 litres. For this you do not have to look into the tub.</p>
<p>With users it is just the same. This is Little&rsquo;s law. You know it already. Here it gets a second job: it checks whether you have measured correctly.</p>
{eq('N = X × (R + Z)')}
{run('little')}
<h3>The check</h3>
<p>With 16 users: 39.3 per second, each stays for 0.398 seconds.</p>
<p>39.3 × 0.398 = 15.6</p>
<p>There were 16. It fits. In all five rows it fits: 0.99, 1.98, 3.97, 7.92, 15.64.</p>
<p>Now imagine that 9 had come out with 16 users. Then 7 users would be missing. They were neither waiting nor reading. Where were they? Probably your own computer did not get round to them. The measurement would be worthless, and you would not have noticed this from any other number.</p>
<p>So make this little calculation after every test, before you say anything to anybody. Users = throughput × (response time + pause). If more than about 10% are missing, look for the reason on your own side first.</p>
{eq('U = X × S ÷ workers')}
<h3>The second law</h3>
<p>How busy is somebody? A hairdresser needs half an hour per customer. If two customers come per hour, she is busy the whole time, 100%. With one customer 50%.</p>
<p>For the shop: 39.3 requests per second, each 0.050 seconds of work, shared by 2:</p>
<p>39.3 × 0.050 ÷ 2 = 0.98</p>
<p>98% busy. There is nothing left. If you had calculated 0.40 and it was slow all the same, then you would know that these two workers are not the problem. Something else is in the way, for example a lock.</p>
{table(['Check on the 16 user run', 'Numbers', 'Result'], [
    ['Little’s Law', '39.3 × 0.398', '15.6 users, close to 16'],
    ['Utilization Law', '39.3 × 0.050 ÷ 2', '0.98, the workers are 98 percent busy']])}
<p>These two laws are more than a hundred years of experience with queues in two lines, and they apply everywhere: at the till, on the motorway, in a hospital. They need no special conditions. If your numbers contradict them, then your numbers are wrong and not the law.</p>
{note('A plan with 100 threads, no think time and a 200 ms response should give about 100 ÷ 0.2 = 500 requests per second. If the report shows 150, the load generator, a timer or a slow sampler is holding the threads back. Find out before you blame the server.', 'exam')}
''', kw=["Little's Law", 'Utilization Law', 'think time', 'service time'])

K.lesson('bottleneck', 'Where is the bottleneck', f'''
<h3>The narrow place in the road</h3>
<p>On the motorway there are three lanes, then roadworks with one, then three again. The jam is before the roadworks. If you build a fourth lane at the beginning, you get a wider jam. Only the narrow place counts.</p>
<p>In a system there is always precisely one narrow place at a time. If you widen it, another one becomes the narrow one, but further along. This is called a bottleneck.</p>
{table(['What you see in JMeter', 'Likely cause', 'Look next at'], [
    ['Throughput flat, response time rising, no errors', 'A resource is saturated and requests queue', 'Server CPU, thread pool, database pool, locks'],
    ['Errors start at the knee (503, 504, timeouts)', 'Queues are full and the server refuses work', 'Web server limits, load balancer, timeouts'],
    ['Response time grows slowly during a long run', 'Memory leak or growing data', 'Heap after each GC, table sizes, caches'],
    ['One label slow, others fine', 'That page or query', 'Slow query log, profiler, APM trace of that call'],
    ['Response time jumps in waves', 'Garbage collection pauses, batch jobs, autoscaling', 'GC logs, cron jobs, scaling events'],
    ['JMeter machine at 100 percent CPU', 'The load generator is the bottleneck', 'Pro 3 tuning, more machines']])}
<h3>Reading the signs</h3>
<p>JMeter only sees the jam and not the roadworks. But the kind of jam is a clue.</p>
<p>Everything gets slower evenly, no errors: people are standing in a proper queue. Somewhere all the places are taken. Look for what is at 100%, or for a fixed number such as &ldquo;20 connections&rdquo;.</p>
<p>Errors begin at a certain point: somebody has shut the door. &ldquo;The waiting room is full, come back another time.&rdquo; 503 and 504 say precisely this.</p>
<p>It gets a little slower every hour, although the number of users is the same: something is filling up.</p>
<p>Only one page is slow: look at this page. This is the most pleasant case.</p>
<p>It comes in waves: something is running regularly beside it.</p>
<p>And your own computer is at 100%: stop, you are the roadworks yourself.</p>
{steps('A calm way to hunt a bottleneck', [
    'Find the knee with a step load, as above.',
    'Repeat at the knee and collect server metrics at the same time (Grafana, an APM tool, or top and vmstat on Linux).',
    'Mark the resource that is near its limit at that moment.',
    'Change one thing only, for example a bigger database pool or a new index.',
    'Run the same test again and compare with the baseline. Keep the change only if the numbers improve.'])}
<h3>One thing at a time</h3>
<p>The fourth point is the most difficult one, because everybody has ideas. &ldquo;We will double the memory, change the setting, and Ali has another faster query.&rdquo; You do everything at once, and it gets faster. Which of the three was it? Nobody knows. Perhaps two of them were useless, and one of these costs 400 a month. Change one thing, measure, write it down. Then the next.</p>
<p>In November 2022 tickets for a large tour were sold in the United States. The seller said afterwards that its systems had received 3.5 billion requests, four times as many as ever before. Nobody had tested for that. So the narrow places were not found by a test, but by the people who were waiting with their credit card in their hand. The question after that was not, &ldquo;Why was it slow?&rdquo; but, &ldquo;Why did nobody know beforehand how much it can take?&rdquo;</p>
{see('jmeter', 'jm-monitor', 'Watch the server live', 'Run 2.2: Backend Listener, InfluxDB and Grafana.')}
''', kw=['bottleneck', 'CPU', 'garbage collection', 'connection pool', 'Ticketmaster', 'APM'])

K.lesson('compare', 'Compare a run with the baseline', f'''
<h3>The photograph from last summer</h3>
<p>&ldquo;You have got thinner!&rdquo; says your neighbour. Have you? You do not know. You see yourself every day. You fetch the photograph from last summer and hold it beside the mirror. Now it can be decided.</p>
<p>A single test result is like the glance into the mirror. 168 ms. Is this good? It depends on what it was before. The photograph is called a baseline: a good run from earlier that you have kept, with the same plan, the same data, in the same environment.</p>
{run('compare')}
<h3>Four rows, one finding</h3>
<p>Home: from 95 to 97. Basket: 180 to 185. Payment: 300 to 290, so even a little quicker. These are three changes of about 3%, and not one of them means anything.</p>
<p>Search: from 120 to 168, 40% more.</p>
<p>If you had only looked at the total, you would hardly have noticed it. The other three would have hidden it. So always compare row by row.</p>
<p>And now it is easy: what has been changed in the search since the last run? Usually one person knows this at once.</p>
{table(['Rule', 'Why'], [
    ['Same plan, data, environment and duration', 'Otherwise you compare two different things'],
    ['Compare percentiles per label', 'A total hides which page got worse'],
    ['Repeat a run before you raise a bug', 'Noise of 5 to 10 percent between runs is common'],
    ['Keep old reports and results files', 'You can rebuild a dashboard with jmeter -g at any time']])}
<h3>How much is a lot</h3>
<p>Run the same test twice without having changed anything. Note the difference. If the search takes 120 the first time and 127 the second, then your measuring instrument has a wobble of 6%. A change of 5% is then nothing at all. One of 40% is something.</p>
<p>This is so easy to do that it is a pity how seldom it is done. Teams talk for an hour about 4%, and nobody has ever measured how much it wobbles by itself.</p>
{note('Write down what was different in each run: build number, server size, data volume and time of day. Without these notes a comparison weeks later is guesswork.', 'tip')}
<h3>What a baseline has to have beside it</h3>
<p>A number without its circumstances is of no use for comparing. So write down with every baseline: the date, the version of the program, the version of the plan, the number of users, the duration, the size of the database, and the computer from which you tested.</p>
<p>It sounds like a lot of paper. But think of the photograph from last summer. If you do not know whether you were wearing a thick pullover in it, then it tells you nothing about your weight.</p>
<p>The most frequent false alarm comes from the data. Last month there were 10,000 products in the test system, today there are 80,000, since somebody has filled it up. The search is slower, and everybody looks at the program. One line in your notes, &ldquo;10,000 products&rdquo;, saves the whole team an afternoon.</p>
''', kw=['baseline', 'comparison', 'regression', 'noise'])

K.lesson('report', 'Write the findings so people act', f'''
<h3>The letter to somebody who is in a hurry</h3>
<p>You have worked for three weeks. You know everything: the knee, the narrow place, the 14 runs. The person who decides has two minutes and is standing in the lift. What do you say?</p>
<p>Not, &ldquo;First we set up the environment.&rdquo; But, &ldquo;Not yet. With 300 users the payment takes 2.4 seconds, one second was agreed. It is because of one question to the database. The repair takes two days.&rdquo;</p>
<p>Four sentences: the verdict, the number beside the goal, the reason, what has to be done. Everything else is an appendix.</p>
{table(['Section', 'What to write'], [
    ['Verdict', 'Pass or fail against each goal, in one line each'],
    ['Test summary', 'Type of test, users, duration, environment, build, date'],
    ['Key numbers', 'Throughput, p95 and error rate per important label, against the goals'],
    ['Findings', 'The knee, the bottleneck, and the evidence from server metrics'],
    ['Advice', 'What to change, ordered by impact, and what to test next'],
    ['Appendix', 'Dashboard link, plan version, raw files']])}
<h3>The order is the opposite of your work</h3>
<p>You worked like this: goal, plan, runs, analysis, result. You write it the other way round: result, numbers, reason, advice, and at the very end how you did it. This feels wrong, since your effort is at the back. But whoever reads it wants to know what they should do.</p>
<h3>Words that help</h3>
<p>Put the goal next to each number. &ldquo;2.4 seconds&rdquo; says nothing. &ldquo;2.4 seconds, 1 was agreed&rdquo; says everything.</p>
<p>Say what you do not know. &ldquo;We have not tested what happens if the payment provider is slow.&rdquo; This is no weakness. It is what protects you and the others three months later.</p>
<p>And write no word that your aunt would not understand. &ldquo;The p95 latency degrades beyond the saturation point&rdquo; and &ldquo;With more than 300 people at the same time, everybody waits longer than a second&rdquo; mean the same thing. With the second one somebody will act.</p>
''', kw=['report', 'verdict', 'findings', 'stakeholders'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Average and error count from the Summary Report.</p>',
    '<p>Throughput, p95, p99 and errors together, over time.</p>',
    '<p>Step loads to find the knee, Little’s Law and the Utilization Law as checks.</p>',
    '<p>Server metrics at the knee, one change at a time, baseline comparison, a clear verdict.</p>')}
{grow('Read the four numbers of a run.', 'Find the knee of the slow shop with 5 runs.', 'Name the bottleneck with server metrics and prove a fix.')}
<h3>A second example: the vaccination hall and Mr Dos Santos</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a gymnasium people are being vaccinated. There are complaints about the waiting times. The town sends Mr Dos Santos. He has a stopwatch, a counter and a folding chair.</p>
<p>On the first day the mayor calls. &ldquo;Well, how long do they wait?&rdquo; &ldquo;42 minutes.&rdquo; &ldquo;Terrible!&rdquo; &ldquo;That was at eleven. At two it was nine minutes.&rdquo; He does not say an average. He draws four lines below one another: how many arrive, how many leave, how long they are inside, how many go away without having been vaccinated.</p>
<p>He sees something. Up to 60 people per hour everything runs smoothly. From 60 on, the number of those who leave does not rise any more. 80 come, 60 go. 100 come, 60 go. &ldquo;The hall can do 60,&rdquo; he writes. This is the knee.</p>
<p>Then he does a sum. 60 per hour, 42 minutes, so 0.7 hours. 60 × 0.7 = 42 people should be in the hall. He counts. 41. &ldquo;Good,&rdquo; he says to himself, &ldquo;my watch is right.&rdquo; On the first morning 25 had come out, and 40 were there. He had overlooked a second entrance.</p>
<p>Now, where is the narrow place? There are five stations: registration, conversation with the doctor, injection, resting, checking out. Everybody says, &ldquo;The doctors! We need more doctors.&rdquo; There is a long queue in front of the doctors. Mr Dos Santos sits down beside them for an hour. The doctors are often looking at their telephones. Why? They are waiting for a form from the printer at the registration. The printer needs one minute per page, and there is one printer. 60 pages per hour.</p>
<p>&ldquo;60,&rdquo; he says and closes his folder.</p>
<p>The head of the hall wants to do everything at once: a second printer, two more doctors, new signs, and an earlier start. &ldquo;One,&rdquo; says Mr Dos Santos. They fetch a printer from the school next door. On the next day it is 85 per hour. Now the jam is at the chairs for resting. &ldquo;Of course,&rdquo; he says, &ldquo;now it is there.&rdquo; 20 more chairs. 110.</p>
<p>The two doctors were never hired.</p>
<p>In his report there are five sentences. &ldquo;The hall can do 110 people per hour, 100 are needed. Before, it was 60. The reason was a printer. It cost 0, since it was borrowed. We have not tested what happens if the computer system breaks down.&rdquo; The mayor reads it in the car. Below it there are 30 pages with lines and numbers. He never opened them, but he was glad that they were there.</p>
<p>A year later there is a new vaccination and a new head. &ldquo;Waiting time 14 minutes,&rdquo; she says, &ldquo;is this good?&rdquo; Somebody fetches the folder. Last year with 100 per hour it was eight. So they begin to look.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The analysis is what one does when the test is over.&rdquo; The best analysis begins before it. Write down what you expect: &ldquo;The knee will be at about 200 users, the search will be the first to get slow.&rdquo; Then you test. If it comes out like that, then you have understood your system. If not, it has become interesting, and you know at once where. Whoever expects nothing is surprised by nothing, and finds an explanation for every number afterwards.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find your own juice stall: a bakery, a canteen, a post office. Sit there for half an hour and measure how long one customer takes at the counter and how many people are serving. Calculate the most that can be done per hour. Then count how many come. Is the shop to the left or to the right of its knee? And what would move the knee: a second person, a quicker till, or something else?</p>
<p>After that measure the knee of the practice shop with 3 workers and 40 ms. Write down beforehand where it will be.</p>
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
