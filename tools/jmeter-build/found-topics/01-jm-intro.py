# Foundations 1.1: what performance testing is and why it matters. Facts checked on 2026-12-03 against:
# Ticketmaster Business, "Taylor Swift | The Eras Tour Onsale Explained" (19 Nov 2022): over 3.5 million Verified Fan
# registrations, about 1.5 million sent codes, 3.5 billion total system requests (4 times the previous peak), over 2
# million tickets sold on 15 Nov 2022. Google Cloud blog "Bringing Pokemon GO to life on Google Cloud" (29 Sep 2016):
# traffic reached 50 times the target, 10 times the worst case estimate. NPR, "The number 6 says it all about the
# HealthCare.gov rollout" (27 Dec 2013): six people enrolled on the first day. Think with Google: as page load time goes
# from 1 s to 3 s, the probability of bounce increases 32 percent. Apache JMeter README and user manual (5.6.3).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, stack

chapter('jm-intro')
K = Kit()

K.code('wait', r'''
# How long does a shopper wait when a server is busy? A tiny model of one checkout counter.
work_ms = 40                      # time to serve one request when nobody else is waiting
for waiting in [0, 5, 20, 100]:   # requests already in the line
    wait = work_ms * (waiting + 1)
    print(f"{waiting:3d} in line -> this request takes {wait:5d} ms")
''')

K.code('lost', r'''
# A shop gets 10,000 visitors an hour. If a page gets slower, more people leave.
visitors = 10000
for load_s, leave_pct in [(1, 10), (3, 13.2), (5, 18)]:   # made up bounce rates for practice
    stay = visitors * (100 - leave_pct) / 100
    print(f"page loads in {load_s} s: {leave_pct:4.1f}% leave, {stay:7.0f} visitors stay")
''')

K.code('cap', r'''
# Capacity of a server: workers x (1000 / work time in ms) requests per second
def capacity(workers, work_ms):
    return workers * 1000 / work_ms

print("8 workers, 40 ms each :", capacity(8, 40), "requests per second")
print("16 workers, 40 ms each:", capacity(16, 40), "requests per second")
need = 300
print("Enough for 300 per second with 8 workers?", capacity(8, 40) >= need)
''')

K.lesson('what', 'What performance testing is', f'''
<h3>The sweet shop on the evening before Diwali</h3>
<p>Mr Sharma has a small sweet shop. On an ordinary Tuesday about 20 people come in per hour. Two people serve, everybody gets their box within two minutes, and there is time for a chat about the weather.</p>
<p>Then comes the evening before Diwali. At six o&rsquo;clock 300 people are standing in the street. The two at the counter are working as fast as they can. Each customer still needs two minutes, exactly as on Tuesday. But the person at the back of the queue waits for an hour and a half. The boxes run out at seven. The machine for card payments breaks down at half past seven, since it has never had to handle so much in a row. At eight a woman gives up after 70 minutes and goes to the shop across the road. She will go there next year as well.</p>
<p>What had gone wrong? The sweets were excellent. The two at the counter did not make a single mistake. If somebody had tested the shop on Tuesday, they would have said that everything works. And that would have been true.</p>
<p>The following year Mr Sharma does something that his neighbours find odd. On a Sunday in September he invites 100 relatives, friends and their children. They are all to come at five o&rsquo;clock and buy something, with play money. He stands at the side with a watch and a pad. After 20 minutes he knows where it gets stuck. It is not at the scales, as he had always thought. It is the folding of the boxes. In October he has 500 boxes folded in advance. And he borrows a second card machine.</p>
<p>What Mr Sharma did there is called performance testing.</p>
<h3>The same with a website</h3>
<p>A website is a shop as well. Behind it there are computers which can serve a certain number of people at the same time. On a quiet afternoon each click is answered in a blink. When many people come at once, a queue forms, exactly as in the street, only that nobody can see it. The visitors just see a circle that turns and turns.</p>
<p>Performance testing means sending many visitors to a system before the real ones come, and measuring what happens. Three things are of interest. How quickly does each get their answer? How many can be served per second? And how many go away empty-handed, with an error message?</p>
<p>Of course one does not invite 10,000 relatives. One takes a program that pretends to be 10,000 people. Each of these pretended people is called a virtual user. It opens the start page, looks for something, puts it into the basket, waits a little as a person would, and goes to the checkout. The program that you will learn about in this subject is called Apache JMeter.</p>
{wwh('Performance testing checks how fast, how stable and how big a load a system can handle, by sending it traffic from many virtual users and measuring the answers.',
     'Slow or crashing systems lose customers, money and trust, and the busiest days are exactly the days they fail. Testing finds the limit before real users do.',
     'A tool such as JMeter runs many virtual users at once. Each sends requests like a real user. The tool records response times, throughput and errors, and you compare them with targets.')}
{scene('the school canteen at lunch', '<p>At 1 PM the whole school arrives at the canteen at once. With two counters, the line grows, food gets cold and some children give up and leave. The canteen manager could test this before the first day: send 300 children at once in a practice run, time how long each one waits, and count how many leave. That practice run is a performance test. Adding a third counter and timing again is tuning.</p>')}
<h3>Two questions that sound alike</h3>
<p>If you have already heard of software tests, you may know tests which check whether something works. Does the button do what is written on it? Is the total right? This is functional testing, and one visitor is enough for it.</p>
<p>Performance testing asks something different. Does it still do this when 10,000 people press the button in the same minute, and how long does it take then? Both are needed. A shop with the wrong prices is no good. A shop with the right prices and a queue around the block is no good either.</p>
{note('Functional testing asks: does the button work? Performance testing asks: does it still work, and how fast, when 10,000 people press it in the same minute?', 'tip')}
''', kw=['performance testing', 'virtual users', 'load', 'response time', 'non functional testing'])

K.lesson('why', 'Why it matters: real launch day stories', f'''
<h3>Three days that everybody remembers</h3>
<p>You may think that this only happens to small shops. It has happened to very large ones.</p>
{table(['When', 'What happened', 'What a performance test would have shown'], [
    ['15 Nov 2022', 'Ticketmaster Eras Tour presale: 3.5 billion system requests, 4 times its previous peak (Ticketmaster statement, 19 Nov 2022).', 'How the queue and sale systems behave far above the old peak, and where they break.'],
    ['July 2016', 'Pokemon GO launch: traffic reached 50 times the target and 10 times the worst case estimate (Google Cloud blog, Sep 2016).', 'A breakpoint test shows the real limit, so scaling plans are not based on hope.'],
    ['1 Oct 2013', 'HealthCare.gov launch: six people enrolled on the first day (NPR, Dec 2013).', 'End to end load tests of the full sign up journey before launch day.'],
    ['Every day', 'Going from 1 s to 3 s page load raises the chance of a bounce by 32 percent (Think with Google).', 'Response time targets at normal load, checked in every release.']])}
<h3>What the stories have in common</h3>
<p>Take the first row. On 15 November 2022 Ticketmaster opened the presale for the tour of Taylor Swift. According to the company&rsquo;s own statement 3.5 billion requests came in, four times as many as ever before. Many people stood in the online queue for hours.</p>
<p>Notice something about this. They knew that many would come. More than 3.5 million fans had registered beforehand. They were not surprised that there was a rush. They were surprised by how large it was.</p>
<p>With Pokemon GO in the summer of 2016 it was even clearer. The team had an expected number and, in addition, a worst case, so a number at which they said, &ldquo;It certainly will not get any higher.&rdquo; It became ten times the worst case. Behind them stood a large provider that was able to add computers quickly. A small shop does not have this luck.</p>
<p>And with HealthCare.gov in October 2013 the site was finished on paper, each part had been worked on by a different company, and hardly anybody had sent the complete journey through it with many people at once, from the first page to the last. On the first day six people managed to sign up. Six.</p>
<p>From these three you can learn three different things. An estimate can be wrong by a factor of ten, so one has to know what happens beyond it. A test of the parts does not replace a test of the whole. And there is only one first day.</p>
<h3>The fourth row is the most important one</h3>
<p>Big failures make it into the newspaper. The small daily losses do not. According to Google&rsquo;s research, the probability that somebody leaves a mobile page goes up by 32 per cent if it needs three seconds to load and not one. Nobody complains about this. Nobody writes a letter, &ldquo;I would have bought something, but it took too long.&rdquo; They are simply gone.</p>
{run('lost')}
<p>The program works it out for a shop with 10,000 visitors per hour. With one second 1,000 of them leave. With three seconds 1,320, with five 1,800. So between one second and five there are 800 people per hour. If every 50th of them had bought something for 1,000 rupees, this is 16,000 rupees in one hour, and it does not appear in any list. The percentages in this program are made up for practising, apart from the step from one to three seconds, which follows Google&rsquo;s figure. In your own company you would take the real ones.</p>
<h3>Watching the queue grow</h3>
{viz('jmsale')}
<p>In the animation a server has eight workers. Think of eight people at the counter. Each needs 40 milliseconds per request, so each manages 25 per second, and all together 200.</p>
<p>In the first two seconds 90 visitors arrive. No problem. Then the sale begins, and 300 arrive per second. 200 are served, 100 are left standing. One second later another 100 are left. After six seconds 600 people are waiting, and whoever comes now waits for three seconds.</p>
<p>Look closely at what happens when the rush is over. In the ninth second only 90 arrive again. But the queue does not disappear. It becomes shorter by 110 per second, and somebody who comes in the tenth second still waits for almost two seconds, although hardly anybody is coming any more. A rush of six seconds has an effect for twice as long. You know this from the motorway. The accident has been cleared away for an hour, and the traffic jam is still there.</p>
<p>Then take the second suggestion with 16 workers. No queue at all. And the third, with 800 visitors per second. Now the waiting room is full, and people are turned away. Watch what this does to the response time of those who did get in. It is limited. Sometimes it is kinder to send somebody away at once than to let everybody wait.</p>
{run('wait')}
<h3>Four lines that explain a great deal</h3>
<p>The small program does the same without a picture. If nobody is in front of you, your request takes 40 ms. With 5 in front of you 240. With 20 it is 840. With 100 it is 4,040, so four seconds.</p>
<p>Now compare the first line with the last. The work itself took 40 ms both times. The server did not become slower. The other 4,000 ms are pure waiting. When a website is slow under load, then this is nearly always the explanation. It does not calculate more slowly. You are standing in a queue that you cannot see.</p>
''', kw=['Ticketmaster', 'Eras Tour', 'Pokemon GO', 'HealthCare.gov', 'outage', 'bounce rate', 'business impact'])

K.lesson('words', 'The basic words: load, virtual user, request, response', f'''
<h3>The vocabulary of the counter</h3>
<p>Before you can talk about something, you need words. There are only seven, and you can learn all of them in the sweet shop.</p>
{table(['Word', 'Plain meaning', 'Example'], [
    ['Request', 'One message to the server', 'GET /api/products'],
    ['Response time', 'Time until the full answer arrives', '230 ms'],
    ['Virtual user (thread)', 'A simulated person running a script', '100 threads in JMeter'],
    ['Load', 'How much work is put on the system', '100 users or 50 requests per second'],
    ['Throughput', 'Requests finished per second', '48.5 per second'],
    ['Error rate', 'Share of requests that failed', '0.4 percent'],
    ['Capacity', 'Most throughput while targets are still met', '200 requests per second']])}
<h3>Going through them in the shop</h3>
<p>A request is what a customer says: &ldquo;A kilo of laddus, please.&rdquo; The response is the box that is handed over the counter, with the change.</p>
<p>The response time runs from the moment at which somebody joins the queue until they have the box in their hands. Not only while they are being served. This is an important point, since the shopkeeper likes to say, &ldquo;It only takes two minutes with us.&rdquo; For him, yes. For the person at the back it took 90.</p>
<p>A virtual user is one of the relatives on that Sunday in September. In JMeter it is called a thread, because the program uses one thread of execution for each pretended person.</p>
<p>Load is how much is asked of the shop. You can state it in two ways: &ldquo;There are 100 people in the shop,&rdquo; or, &ldquo;50 orders arrive per minute.&rdquo; This is not the same. 100 people who take their time and look around cause less work than 20 who are in a hurry.</p>
<p>Throughput is what comes out: how many boxes are handed over per minute. The error rate is the share of those who leave without a box although they wanted one. And capacity is the greatest throughput at which everything is still in order.</p>
{run('cap')}
<h3>Working out the capacity of a counter</h3>
<p>The formula in the program is so simple that you can do it in your head. A worker who needs 40 ms manages 1,000 ÷ 40 = 25 per second. Eight of them:</p>
<p>8 × 1,000 ÷ 40 = 200 requests per second</p>
<p>16 of them manage 400. And if 300 arrive per second, then eight are not enough. &ldquo;False&rdquo; says the last line.</p>
<p>You see that there are two ways of getting from 200 to 400. Double the workers. Or make each of them twice as quick, 20 ms in place of 40. Mr Sharma chose the second one. He did not hire anybody. He had the boxes folded beforehand.</p>
<p>In reality it is less smooth. If you put 16 people behind a counter that was built for eight, they step on each other&rsquo;s toes. They all need the one pair of scales. So doubling the workers seldom gives you exactly double. This is one of the things that you find out by testing and not by calculating.</p>
{note('A virtual user is not a real browser. JMeter sends the same HTTP requests a browser would, but it does not draw the page or run its JavaScript. That is why one computer can run hundreds of them.', 'warn')}
<h3>What a virtual user is not</h3>
<p>A real browser fetches the page, and then the actual work begins: it draws, loads fonts, carries out small programs, moves pictures. JMeter does not do any of this. It sends the same requests as a browser, takes the answers, looks at the clock and throws them away.</p>
<p>This is on purpose. A real browser needs a good part of a computer for itself. With a normal laptop you could run perhaps ten of them. With JMeter, many hundreds. For the question of whether the server can cope this is entirely sufficient, since the server does not see any difference. It gets a request and answers it.</p>
<p>But you must not say, &ldquo;The page is there in 200 ms,&rdquo; when you mean the answer of the server. After that the visitor&rsquo;s telephone still has something to do. For this second part there are other tools, and you will hear about them in the chapter on the numbers.</p>
''', kw=['request', 'response time', 'virtual user', 'thread', 'load', 'throughput', 'capacity', 'error rate'])

K.lesson('jmeter', 'Where JMeter fits', f'''
<h3>A tool with a long life</h3>
<p>At the end of the 1990s an Italian developer, Stefano Mazzocchi, wanted to know how fast a web server was that he and others were building. He wrote himself a small program for it. The server has long been forgotten. The tool is still there. Since 2011 it has been a project of its own at the Apache Software Foundation, a non-profit organisation in which volunteers look after free software together.</p>
<p>This has a few consequences for you. It costs nothing, neither for you nor for your company. You can read its source code. And for nearly every question that you will ever have, somebody has already had it and written down the answer.</p>
<p>It does not only understand websites. It can talk to databases, to mail servers, to message queues. This is unusual, and it is one of the reasons why it is found in so many companies. A bank has a website, but behind it there are ten other things, and it is often one of these that is slow.</p>
{versus('JMeter and other load tools', ['Tool', 'How you write tests', 'Cost', 'Good at'], [
    ['Apache JMeter', 'GUI tree saved as a .jmx file, Groovy for scripts', 'Free, open source (Apache 2.0)', 'Many protocols, big community, plugins'],
    ['Grafana k6', 'JavaScript files', 'Free tool, paid cloud', 'Developer friendly tests as code'],
    ['Gatling', 'Java, Kotlin or Scala code', 'Free tool, paid enterprise', 'Very efficient load from one machine'],
    ['Locust', 'Python code', 'Free, open source', 'Python teams, custom behaviour'],
    ['OpenText LoadRunner', 'Scripts in C and other languages', 'Paid', 'Large enterprises and many protocols']],
    'JMeter is a safe first tool because it needs no coding to start, covers many protocols and is used in a very large number of companies.')}
<h3>Which one should you learn</h3>
<p>People like to argue about this, as they do about cars. Look at the second column, &ldquo;How you write tests&rdquo;, because this is the real difference.</p>
<p>With JMeter you put a plan together in a window, by clicking, like a tree with branches. You do not have to be able to program to begin. With k6, Gatling and Locust you write a small program.</p>
<p>If you come from testing, the first way will be easier for you. If you are a developer, perhaps the second. Many companies have both. And the ideas are the same everywhere: virtual users, ramp up, percentiles, throughput. Whoever has understood them in one of the tools needs a week for the next one. On this site there is a separate subject on k6. You do not have to decide for ever.</p>
<h3>The parts of your toolbox</h3>
{stack([
    ('Apache JMeter 5.6.3', 'Builds and runs load tests, writes results and HTML reports', 'The main tool of this subject'),
    ('Java (JDK 17 or 21)', 'JMeter is a Java program, so it needs Java to run', 'Always, installed first'),
    ('JMeter Plugins Manager', 'Adds extra thread groups, graphs and samplers', 'When the built in elements are not enough'),
    ('InfluxDB and Grafana', 'Show live graphs while a test runs', 'Long or shared test runs'),
    ('Jenkins or GitHub Actions', 'Run the test automatically on every release', 'When performance is part of CI/CD')])}
<p>Of these five you only need two at first, JMeter itself and Java, the environment in which it runs. The other three come along later in this subject, each at the moment at which you miss it. This is the best moment for learning a tool.</p>
{see('jmeter', 'jm-install', 'Install Java and JMeter', 'The Setup section installs everything step by step on Windows, macOS and Linux.')}
<p>There is one peculiarity that you should know from the first day on, since it surprises everybody. JMeter has a window with buttons, and in it there is a green arrow for starting. Use it only for building and for trying things out with a handful of users. The real test is started from the command line, without a window. The window itself needs so much power that it would falsify the measurement. It is as if Mr Sharma were to serve customers himself while he is holding the stopwatch.</p>
''', kw=['Apache JMeter', 'open source', 'Java', 'protocols', 'k6', 'Gatling', 'LoadRunner', 'Locust'])

K.lesson('roles', 'Who does performance testing, and the practice rule', f'''
<h3>Who is standing there with the watch</h3>
<p>In a small company it is one person who does this on the side. In a large one there are many.</p>
{table(['Role', 'What they do in performance work'], [
    ['Performance tester', 'Writes scripts, prepares data, runs tests, reports numbers'],
    ['Performance engineer', 'Finds bottlenecks, tunes code, databases and servers, plans capacity'],
    ['Developer', 'Fixes slow queries and code, adds caching'],
    ['SRE or DevOps engineer', 'Monitors servers, scales them, puts tests in CI/CD pipelines'],
    ['Product owner', 'Agrees the targets, for example 95 percent of pages under 2 seconds']])}
<h3>One morning, five people</h3>
<p>Let us see how they work together. In the shop&rsquo;s online version the checkout became slow in a test. At 300 users it takes four seconds.</p>
<p>The performance tester has noticed it. She has the graph and can say, &ldquo;It begins at 220 users, and only the checkout is affected.&rdquo;</p>
<p>The performance engineer looks at the servers at the same time. The computers for the website are bored. The database is at 98 per cent. He looks at what it is doing, and finds a single question that it is being asked again and again and for which it searches through the whole table each time.</p>
<p>The developer knows this place. An index is missing, a kind of register for the table. She adds it. It is one line.</p>
<p>The person from operations has seen in the meantime that nobody would have been warned if this had happened in real life. He sets up an alarm.</p>
<p>And the product owner had said weeks ago what &ldquo;good enough&rdquo; means: 95 per cent of the checkouts in less than two seconds. Without this sentence they would now be sitting there and arguing about whether four seconds is really so bad.</p>
<p>The test is run again. 0.8 seconds at 300 users. The whole thing took a morning. On the evening before Diwali it would have cost a fortune.</p>
<h3>The one rule that you must never break</h3>
{note('Never point a load test at a website you do not own or have written permission to test. Heavy traffic to someone else’s server can take it down and may be illegal. Use the Brainy Shop practice server on your own computer.', 'warn')}
<p>This box is more than a formality. A load test sends thousands of requests to a server in a short time. From the outside it cannot be distinguished from an attack with which somebody wants to bring down a website on purpose. In most countries this is a criminal offence, and &ldquo;I only wanted to test something&rdquo; does not help.</p>
<p>So test only what belongs to you or for which you have permission in writing. This also applies to small things. &ldquo;Just briefly 50 users at the website of my favourite shop&rdquo; is already too many. And it applies to parts of your own system that belong to others: the payment service, the map, the login by way of a large provider. You are not allowed to load these either. In a test they are replaced by stand-ins.</p>
<p>In this subject you therefore get your own shop. It is called Brainy Shop, is a small program that you download, and runs on your own computer. You can do with it whatever you like. You can bring it to its knees and start it again. This is exactly what it is there for.</p>
''', kw=['performance engineer', 'roles', 'ethics', 'permission', 'practice server'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Many people at once can make a website slow. A load test tries it first with pretend users.</p>',
    '<p>Run JMeter with threads, read response time, throughput and errors, and compare them with targets.</p>',
    '<p>Workload models from production logs, percentile targets, correlation, distributed runs and bottleneck analysis.</p>',
    '<p>Capacity planning, queueing theory, coordinated omission, performance gates in CI/CD and continuous performance engineering.</p>')}
{grow('Explain load, response time and throughput.', 'Run and read a JMeter test.', 'Find bottlenecks and plan capacity.')}
<h3>Why the average is not to be trusted</h3>
<p>Before the second example there is a thought which will accompany you through the whole subject.</p>
{deep('why averages hide pain', '<p>If 99 requests take 100 ms and one takes 10 seconds, the average is 199 ms, which sounds fine. But on a page that makes 50 requests, the chance that at least one is in the slowest 1 percent is 1 minus 0.99 to the power 50, about 39 percent. So far more users feel the slow tail than the average suggests. This is why the next chapters write targets with percentiles.</p>')}
<p>Imagine that Mr Sharma says, &ldquo;On average people wait for two minutes with me.&rdquo; 99 people waited for one minute, and one for 101. The average is right. For the one person it is no consolation. And if somebody comes 50 times a year, it is quite likely that they will be the unlucky one at some point. This is why professionals do not ask, &ldquo;How long on average?&rdquo; but, &ldquo;How long did the unlucky ones have to wait?&rdquo;</p>
<h3>A second example: the polling station</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a small town there is an election every five years. The polling station is in the school gym, and the person responsible for it is a retired post office clerk, Ms Iyer. In the last election the queue went twice round the building. Some people went home without having voted. She has sworn that this will not happen again.</p>
<p>She begins with numbers. 2,400 people may vote here. Last time about 1,500 came. The station is open for ten hours. &ldquo;150 per hour,&rdquo; says her helper, &ldquo;this is easy.&rdquo; Ms Iyer shakes her head. She has kept the lists. 420 came between five and six in the evening, after work. This is the hour that counts, and not the average. The peak is the load.</p>
<p>Then she wants to know what the gym can do. One Saturday she sets up everything as it will be, and invites the volleyball club, 30 people. She stands next to it with a watch. Show the identity card: 20 seconds. Find the name in the list: 40 seconds. Go into the booth: 70 seconds. Put the paper into the box: 5.</p>
<p>There are three booths. Each manages one person every 70 seconds, so about 51 per hour, three of them 154. And 420 are coming. It is not the list that is the problem, as everybody believed since you can see the helpers leafing through it. It is the booths. They are quiet, and nobody looks at them. This is a bottleneck, and one finds it by measuring and not by looking.</p>
<p>She needs 420 ÷ 51 = 8.2, so nine booths. She orders ten. Then she repeats the test with ten booths, and something new comes to light. Now the booths are empty, and the queue is in front of the list. One helper manages 90 names per hour. So five helpers are needed, and the list has to be divided up by letters. She had only been able to see the second bottleneck after the first one was gone. This is always so.</p>
<p>She does a third run in which everything is as it should be, and at half past five in the evening of this Saturday she has the light turned off for a moment. &ldquo;What do we do when the power goes out?&rdquo; It turns out that nobody knows where the torches are. This is a stress test.</p>
<p>On election day 1,610 people come. Between five and six it is 470, more than ever before. The longest wait is eleven minutes. In the newspaper there is nothing about it. Ms Iyer cuts out the page all the same.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our servers are fast, so we do not need any load tests.&rdquo; Fast for whom? A server that answers one visitor in 40 ms may need four seconds with 100 in the queue, and it is still the same fast server. Speed with one user and behaviour with many are two different properties. A sports car is fast too, until it is standing in a traffic jam. You can only find out the second property by creating the traffic jam yourself, on a day on which it does not hurt anybody.</p>
''', kw=['beginner', 'expert', 'tail latency', 'percentiles'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go to a place where people queue, a bakery, a post office, a canteen, and stand at the side for ten minutes with a watch. Write down how many arrive, how many are served, how long one person takes at the counter, and how long the longest wait was. Work out the capacity as in the program. Is it greater or smaller than the number of people arriving? And where exactly is the bottleneck?</p>
<p>Then use the animation with 300 visitors per second and find out how many workers are needed at the least so that nobody has to wait. Work it out beforehand on paper.</p>
{recap([
    '<b>Performance testing</b> measures speed, stability and capacity under load from many virtual users.',
    '<b>Real stories</b>: the Eras Tour presale (3.5 billion requests), Pokemon GO (50 times the target), HealthCare.gov (6 sign ups on day one).',
    '<b>Words</b>: request, response time, virtual user (thread), load, throughput, error rate, capacity.',
    '<b>JMeter</b>: free Apache tool in Java, current release 5.6.3, GUI to build, CLI to run.',
    '<b>Rule</b>: only test systems you own or have written permission to test.'],
    'Foundations 1.2: the kinds of performance tests.')}
{files('Two tasks: work out server capacity and spot when the waiting line grows.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Performance testing mainly checks', ['Whether a button has the right colour', 'How fast and stable a system is under load', 'Spelling on pages', 'Which browser is used'], 1, 'Speed under many users.', 'Functional tests check behaviour, performance tests check speed and stability under load.')
K.quiz('e', 'In JMeter a virtual user is called a', ['Sampler', 'Thread', 'Listener', 'Timer'], 1, 'Thread Group.', 'Each thread runs the plan like one person.')
K.quiz('e', 'Throughput means', ['Size of a page', 'Requests finished per second', 'Number of servers', 'Time to log in'], 1, 'Per second.', 'JMeter reports it as requests per second.')
K.quiz('e', 'Which is the current Apache JMeter release in this subject?', ['3.0', '5.6.3', '7.2', '2.13'], 1, 'Five point six.', 'Released in January 2024. Version 6.0 is in development.')
K.quiz('m', 'Ticketmaster said the Eras Tour presale system saw how many total system requests?', ['3.5 million', '3.5 billion', '35 thousand', '350'], 1, 'Billion.', 'Four times its previous peak, per its 19 Nov 2022 statement.')
K.quiz('m', 'Pokemon GO launch traffic reached what, compared with its target?', ['2 times', '50 times', 'The same', 'Half'], 1, 'Google Cloud blog.', 'Ten times even the worst case estimate.')
K.quiz('m', 'Why does JMeter not need a browser for each virtual user?', ['It uses screenshots', 'It sends the same HTTP requests without drawing pages or running JavaScript', 'It only tests databases', 'It uses real people'], 1, 'Protocol level.', 'That is why one machine can run many threads.')
K.quiz('m', 'Which tool writes load tests in JavaScript and has its own Brainy Bytes subject?', ['Locust', 'k6', 'LoadRunner', 'Selenium'], 1, 'Grafana.', 'k6 sits next to JMeter in the Performance Testing group.')
K.quiz('h', 'Before load testing a website you must', ['Tell nobody', 'Own it or have written permission', 'Use a VPN', 'Turn off logging'], 1, 'Legal and ethical.', 'Unplanned load looks like an attack.')
K.quiz('h', 'A page makes 50 requests and each has a 1 percent chance of being slow. Roughly how many page views hit at least one slow request?', ['1 percent', 'About 39 percent', '50 percent', '100 percent'], 1, '1 minus 0.99 to the 50.', 'Tail latency adds up across many requests.')
K.quiz('x', 'Interview: why can a system look fine on average but users still complain?', ['Users are wrong', 'The average hides a slow tail, so percentiles like p95 and p99 show what many users feel', 'Averages are always too high', 'Throughput is low'], 1, 'Tails.', 'Report percentiles and error rates, not only the average.')

K.calc('e', 'A server has 8 workers and each request takes 40 ms. How many requests per second can it serve?', '200', 'Workers times 1000 over the work time.', ['One worker: 1000 / 40 = 25 per second.', '8 workers: 8 &times; 25.', eq('200 requests per second')], check=8 * 1000 / 40)
K.calc('e', 'A test sends 1,200 requests in 60 seconds. What is the throughput per second?', '20', 'Requests over seconds.', ['1,200 requests.', 'Divided by 60 s.', eq('20 per second')], check=1200 / 60)
K.calc('m', '1,000 requests were sent and 15 failed. What is the error rate in percent?', '1.5', 'Failed over total.', ['15 / 1,000 = 0.015.', '&times; 100.', eq('1.5 percent')], check=1.5)
K.calc('m', 'A server can do 200 requests per second but 300 arrive each second. By how many does the waiting line grow each second?', '100', 'Arrivals minus capacity.', ['300 arrive.', '200 served.', eq('100 more wait each second')], check=100)
K.calc('h', 'Each request needs 40 ms and 5 requests are ahead in one line. How long does a new request take in ms?', '240', 'Its own work plus the ones ahead.', ['Ahead: 5 &times; 40 = 200 ms.', 'Its own: 40 ms.', eq('240 ms')], check=240)
K.calc('h', 'A page makes 20 requests, each slow with chance 0.05. What is the chance at least one is slow? Give 2 decimals.', '0.64', '1 minus the chance none is slow.', ['None slow: 0.95 to the power 20 = 0.358.', '1 - 0.358 = 0.642.', eq('0.64')], check=round(1 - 0.95 ** 20, 2), tol=0.005)

K.assign('capacity', 'e', 'Server capacity',
         '<p>Write <code>capacity(workers, work_ms)</code> that returns how many requests per second a server can serve: workers times 1000 divided by work_ms.</p>',
         '''
def capacity(workers, work_ms):
    # your code here
    pass
''', [('capacity(8, 40)', 200.0), ('capacity(1, 1000)', 1.0), ('capacity(16, 20)', 800.0)],
         '''
def capacity(workers, work_ms):
    return workers * 1000 / work_ms
''', 'One worker does 1000 / work_ms per second.', '<p>Capacity tells you the load at which a waiting line starts to build.</p>')
K.assign('backlog', 'm', 'Watch the waiting line grow',
         '<p>Write <code>backlog(arrivals, cap)</code>. arrivals is a list of how many requests arrive each second and cap is how many the server finishes per second. Start with an empty line. Each second add the arrivals, then take away up to cap. Return the list of line lengths after each second.</p>',
         '''
def backlog(arrivals, cap):
    # your code here
    pass
''', [('backlog([300, 300, 100], 200)', [100, 200, 100]), ('backlog([50, 50], 200)', [0, 0]), ('backlog([], 10)', []), ('backlog([10, 30, 0, 0], 10)', [0, 20, 10, 0])],
         '''
def backlog(arrivals, cap):
    line, out = 0, []
    for a in arrivals:
        line = max(0, line + a - cap)
        out.append(line)
    return out
''', 'Never let the line go below zero.', '<p>A growing line means growing response times, which is the first sign of overload.</p>')

K.must('What it is', 'Performance testing measures speed, stability and capacity by sending traffic from many virtual users (threads in JMeter).')
K.must('Why', 'Busy days fail first: Eras Tour presale 3.5 billion requests (4 times the old peak), Pokemon GO 50 times its target, HealthCare.gov 6 sign ups on day one.')
K.must('Words', 'Request, response time, throughput (requests per second), error rate, load, capacity. Capacity = workers times 1000 / work ms.')
K.must('JMeter', 'Free Apache tool in Java. Current release 5.6.3. Build plans in the GUI, run load in CLI mode.')
K.must('Rule', 'Only load test systems you own or have written permission to test.')

T = K.topic(
    slug='jm-intro', topic='jm-intro', step=(1, 'Why performance matters', 'jm-f1', 'What performance testing is, the real outages that show why it matters, and the kinds of tests.', 'Foundations'),
    title='What performance testing is and why it matters', short='Why performance matters', badge='1.1', minutes=35,
    lead='What performance testing is in plain words, the real launch days that went wrong, the basic words every tester uses, where Apache JMeter fits among load tools, and the one rule about permission.',
    desc='performance testing, load testing, virtual users, response time, throughput, capacity, Ticketmaster Eras Tour, Pokemon GO, HealthCare.gov, Apache JMeter, k6, Gatling, LoadRunner, Locust',
    summary='Why speed under load matters, the basic words, and where JMeter fits.',
    keywords=['performance testing', 'load testing', 'virtual users', 'JMeter'],
    recap='<p>Performance testing sends traffic from many virtual users and measures how fast, how stable and how big a load a system can take, before real users find out on the busiest day.</p>',
    added='2026-12-03')
