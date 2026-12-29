# Foundations 2.1: the numbers that matter. Definitions checked on 2026-12-03 against the Apache JMeter 5.6.3 user
# manual glossary (elapsed time, latency, connect time, median, 90% line, population standard deviation, throughput =
# requests / total time from the start of the first sample to the end of the last), the percentile code in
# org.apache.jorphan.math.StatCalculator (value at rank Math.round(p x n)), bin/reportgenerator.properties (Apdex
# satisfied 500 ms and tolerated 1500 ms by default), the Apdex specification (score = (satisfied + tolerating / 2) /
# total) and Little's law (L = lambda W, John Little, 1961).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene, fx, fxs
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see

chapter('jm-metrics')
K = Kit()

K.code('stats', r'''
# Response times in ms from one HTTP request in a test
times = [120, 95, 110, 130, 105, 3000, 115, 100, 125, 98]
n = len(times)
s = sorted(times)
avg = sum(times) / n

def pct(sorted_list, p):
    # JMeter's Aggregate Report: the value at rank round(p x n), at least rank 1
    k = int(p / 100 * len(sorted_list) + 0.5)
    k = max(1, min(len(sorted_list), k))
    return sorted_list[k - 1]

var = sum((t - avg) ** 2 for t in times) / n        # population variance, like JMeter
print("average:", avg)
print("median :", pct(s, 50), " p90:", pct(s, 90), " p95:", pct(s, 95), " p99:", pct(s, 99))
print("min, max:", s[0], s[-1])
print("std dev:", round(var ** 0.5, 1))
''')

K.code('tput', r'''
# Throughput the JMeter way: requests divided by the time from the first start to the last end
samples = [  # (start time in ms, elapsed ms)
    (0, 200), (100, 250), (400, 180), (900, 300), (1500, 220), (2100, 260),
]
first_start = min(s for s, e in samples)
last_end = max(s + e for s, e in samples)
seconds = (last_end - first_start) / 1000
print("requests:", len(samples))
print("window  :", seconds, "s")
print("throughput:", round(len(samples) / seconds, 2), "per second")
''')

K.code('apdex', r'''
# Apdex with JMeter's default thresholds: satisfied <= 500 ms, tolerating <= 1500 ms, the rest frustrated
times = [120, 300, 450, 700, 900, 1200, 1600, 2500, 400, 350]
T, F = 500, 1500
sat = sum(t <= T for t in times)
tol = sum(T < t <= F for t in times)
fru = len(times) - sat - tol
apdex = (sat + tol / 2) / len(times)
print("satisfied", sat, "tolerating", tol, "frustrated", fru)
print("Apdex =", apdex)
''')

K.code('little', r'''
# Little's law for load tests: users N = throughput X x (response time R + think time Z)
def users_needed(x_per_s, r_s, z_s):
    return x_per_s * (r_s + z_s)

print("50 req/s, R 0.5 s, Z 4.5 s ->", users_needed(50, 0.5, 4.5), "users")
print("50 req/s, R 0.5 s, Z 0 s   ->", users_needed(50, 0.5, 0), "users")
# and the other way round: what throughput will 100 users give?
print("100 users, R 0.5 s, Z 4.5 s ->", 100 / (0.5 + 4.5), "req/s")
''')

K.lesson('time', 'Response time, latency and connect time', f'''
<h3>The letter and the reply</h3>
<p>You write to an office and ask for a form. How long does it take? It depends on when you start the watch and when you stop it.</p>
<p>First you have to find the address and take the letter to the post office. Then the letter travels there. Somebody opens it, thinks, looks for the form. Then the first page of the answer arrives. And because it is a thick form, it comes in five envelopes, and the last one arrives two days after the first.</p>
<p>&ldquo;It took a week,&rdquo; you say. The clerk says, &ldquo;With me it was an hour.&rdquo; Both are right. So you have to agree on what is meant.</p>
<h3>Three watches in JMeter</h3>
<p>JMeter runs three watches with every request.</p>
<p>The first is the connect time: how long it took until there was a connection at all. With HTTPS this includes a small ceremony at which both sides agree on a secret language. This is the way to the post office.</p>
<p>The second is the latency. It runs from the sending to the first letter of the answer. Here the server was thinking.</p>
<p>The third is the elapsed time, and this one is meant when somebody simply says &ldquo;response time&rdquo;. It runs from the sending until the last byte has arrived.</p>
{wwh('Elapsed (response) time is send to last byte. Latency is send to first byte. Connect time is the time to open the connection.',
     'Splitting the time tells you where it goes: a long connect time points at the network or TLS, a long latency at the server, a big gap between latency and elapsed at a large or slow download.',
     'JMeter writes elapsed, Latency and Connect for every sample in the results file, and listeners and the HTML report summarise them.')}
{table(['Number', 'From', 'To', 'Points at'], [
    ['Connect time', 'Start of connecting', 'Connection open, TLS done', 'Network distance, TLS, a full connection pool'],
    ['Latency', 'Just before sending', 'First byte of the answer', 'Server thinking time plus network'],
    ['Elapsed (response time)', 'Just before sending', 'Last byte of the answer', 'Everything the client waits for']])}
<h3>What the difference tells you</h3>
<p>The three together are like a doctor who listens in three places. Suppose that a page takes 900 ms.</p>
<p>Connect 20, latency 850, elapsed 900. The server thought for a long time and then sent quickly. So look in the program or in the database.</p>
<p>Connect 20, latency 60, elapsed 900. It answered at once and then took 840 ms to hand over. The answer is huge, or the line is thin. Somebody is sending a photograph of 5 MB.</p>
<p>Connect 700, latency 850, elapsed 900. The way to the post office was the problem. Perhaps the server is on another continent. Perhaps it no longer accepts new connections, since all of its doors are occupied.</p>
<p>The same 900 ms three times, and three completely different repairs. If you only write down the total, you send the wrong person to look for the fault.</p>
{note('Connect time is part of latency, and latency is part of elapsed time. They are not three separate pieces you can add up.', 'warn')}
<p>And remember what JMeter does not measure. When the last byte has arrived, the telephone in the visitor&rsquo;s hand still has to draw the page. This can take longer than everything before it. JMeter knows nothing about it, just as the post office does not know how long you need to fill in the form.</p>
''', kw=['elapsed time', 'response time', 'latency', 'time to first byte', 'connect time', 'TLS handshake'])

K.lesson('pct', 'Average, median and percentiles', f'''
<h3>The bus that comes every ten minutes on average</h3>
<p>At a stop there is a sign, &ldquo;On average every ten minutes.&rdquo; On Monday you wait for 4 minutes, on Tuesday for 6, on Wednesday for 5. On Thursday for 45. You miss your appointment. On Friday for 5 again.</p>
<p>Average: 65 ÷ 5 = 13 minutes. Did you wait for 13 minutes on any day? No. On four days it was much better, and on one it was a disaster. The average describes a day that has never existed.</p>
<p>What would help you? &ldquo;On four of five days you wait for at most 6 minutes.&rdquo; And, &ldquo;On the worst day it is 45.&rdquo; With these two sentences you can plan. When it is about an examination, you leave an hour earlier.</p>
<p>These two sentences are percentiles.</p>
{viz('jmpct')}
<h3>Standing in a row by size</h3>
<p>The animation shows how it is done, and it is so simple that a child can do it. You type in ten times. They are put in a row by size, the shortest at the front. And then one counts.</p>
<p>95, 98, 100, 105, 110, 115, 120, 125, 130, 3,000</p>
<p>The median is the one in the middle, so the fifth of the ten: 110. Half of the people waited for at most this long.</p>
<p>p90 is the ninth: 130. Nine out of ten had it at least this good.</p>
<p>p95 would be the 9.5th. There is no such person, so one rounds, and it is the tenth: 3,000.</p>
<p>Now look at the average: 399.8. In the whole row there is nobody who waited for about 400. The one with the 3,000 has pulled it up all by themselves.</p>
<p>Then take the second suggestion, in which the 3,000 has been replaced by a 140. The average collapses to 114. The median stays at 110. It did not even notice. This is its strength and its weakness: it is not deceived by outliers, but it does not tell you about them either.</p>
{run('stats')}
<h3>Six numbers, one after another</h3>
<p>The program calculates the same. The last line is new: a standard deviation of 866.8. It says how far the values are scattered around the average. When it is larger than the average itself, as here, 866 against 399, then this is a signal: do not believe the average, something is going on at the edge.</p>
{fxs(fx('Percentile in the Aggregate Report', 'value at rank round(p &times; n) of the sorted times', 'p is 0.90 for p90, n is the number of samples, rank at least 1', key=True),
     fx('Standard deviation (population)', '&sigma; = &radic;( &Sigma;(t &minus; mean)&sup2; / n )', 'JMeter divides by n, like STDEVP in spreadsheets'))}
<p>The first formula is what you have just done with your finger. p times n, rounded, and then count off at this place. With 200 measurements and p90 it is 0.90 × 200 = 180, so the 180th in the row.</p>
<h3>Which one should be in the goal</h3>
<p>For most pages one takes p95. It leaves out the very worst that can happen to anybody for reasons that you have no influence on, and still does not forget the unlucky ones. For something as important as paying many take p99.</p>
<p>But look at how many measurements you have. With 20 values the p99 is simply the slowest. One single hiccup decides on everything. As a rule of thumb you should have at least ten values above the line. For p99 this means 1,000 measurements, for p95 it is 200.</p>
<p>One more trap. You cannot average percentiles. If server A has a p95 of 200 ms and server B one of 800, then the p95 of both together is not 500. It depends on how many each of them served. You have to put all the values in one row and count again. In many reports this is done wrongly, and nobody notices, since the number looks quite sensible.</p>
''', kw=['average', 'median', 'percentile', 'p90', 'p95', 'p99', '90 percent line', 'standard deviation', 'tail latency'])

K.lesson('tput', 'Throughput, errors and bytes', f'''
<h3>Cars at the toll</h3>
{scene('a toll plaza', '<p>Throughput is how many cars pass the toll plaza per minute. Response time is how long one car spends from joining the queue to driving away. On a quiet morning both look good. At the festival rush, throughput stops rising because every booth is busy, and each car’s time shoots up because of the queue. A load test finds that point before the festival.</p>')}
<h3>Counting properly</h3>
<p>Throughput sounds simple: how many per second. But from when to when? JMeter begins the watch when the first request starts, and stops it when the last one has ended. The pauses in between count as well.</p>
{run('tput')}
<p>Six requests, the first begins at 0, the last at 2,100 ms and takes 260. So the window is 2.36 seconds.</p>
<p>6 ÷ 2.36 = 2.54 per second</p>
<p>Somebody might think that one has to add up the durations: 200 + 250 + 180 + 300 + 220 + 260 = 1,410 ms, and 6 ÷ 1.41 = 4.3 per second. This would be wrong. At the beginning two were running at the same time, and later on nobody was doing anything for a while. The server felt six requests in 2.36 seconds, and nothing else.</p>
{fxs(fx('Throughput', 'X = requests &divide; (end of last sample &minus; start of first sample)', 'requests per second', key=True),
     fx('Error percent', 'errors &divide; samples &times; 100', 'a sample fails on an error code, a connection failure or a failed assertion'))}
<h3>The plateau</h3>
<p>Now comes the most important picture of all in load testing, and you can imagine it at the toll plaza. In the early morning 10 cars per minute arrive, and 10 drive off. Then 20 arrive, and 20 drive off. Then 40 and 40. The throughput rises with the load.</p>
<p>Then 60 arrive. But there are only four booths, and each one manages ten. 40 drive off. Then 80 arrive. 40 drive off. The line that shows the throughput becomes flat. This is the plateau. From here on every additional car does not go through more quickly but only stands further back.</p>
<p>In the same moment the other line, the response time, goes up steeply. If you see both next to each other, one flat, one steep, then you have found the limit. In the last part of the subject you will look for this bend in real measurements.</p>
<h3>The third number belongs to it</h3>
<p>Look at the error percentage each time as well. There is a nasty case: the throughput rises, the response time falls, everybody is pleased. Then somebody looks at the errors: 70 per cent. The server was simply sending an error page, and that is quick. It is like a toll booth at which somebody waves everybody back. The queue moves wonderfully.</p>
''', kw=['throughput', 'requests per second', 'error rate', 'error percent', 'KB per second', 'bandwidth'])

K.lesson('apdex', 'Apdex: one score for user happiness', f'''
<h3>Smiley faces at the exit</h3>
<p>At some airports there are buttons after the security check. A laughing face, a so-so one, an annoyed one. At the end of the day there is one number for the boss.</p>
<p>Apdex does the same with times, without anybody having to press anything. You say beforehand up to how long somebody is satisfied. Here it is 500 ms. Up to 1,500 ms they put up with it. After that they are annoyed. The satisfied ones count as one, those who put up with it as a half, the annoyed ones as nothing.</p>
{run('apdex')}
<h3>Calculating it once by hand</h3>
<p>Ten times: 120, 300, 450, 400, 350 are at most 500. So five are satisfied. 700, 900, 1,200 are in between: three. 1,600 and 2,500 are too slow: two.</p>
<p>(5 + 3 ÷ 2) ÷ 10 = (5 + 1.5) ÷ 10 = 0.65</p>
{fx('Apdex score', 'Apdex = (satisfied + tolerating &divide; 2) &divide; total', 'JMeter defaults: satisfied at or under 500 ms, tolerating at or under 1500 ms', key=True)}
{table(['Apdex', 'Usual reading'], [['0.94 to 1.00', 'Excellent'], ['0.85 to 0.93', 'Good'], ['0.70 to 0.84', 'Fair'], ['0.50 to 0.69', 'Poor'], ['below 0.50', 'Unacceptable']])}
<p>0.65 is &ldquo;poor&rdquo;. And yet the average of these ten is 852 ms, and somebody could say, &ldquo;Less than a second, that is fine.&rdquo; The score says, half of your visitors are not satisfied.</p>
<h3>What it is good for, and what it is not</h3>
<p>A single number between 0 and 1 is easy to understand for people who have no time. You can hang it on the wall and see whether it is going up or down. In the dashboard of JMeter it is right at the top, with exactly these limits of 500 and 1,500.</p>
<p>But it hides a lot. Two groups can both have 0.65, once because many had to wait a little, once because some had to wait for a minute. These are two different illnesses. And above all it depends on the limits. If somebody moves the 500 to 1,000, the score goes up without a single visitor having got their page any sooner. So whenever you see an Apdex, ask with which limits. For a report that is calculated once a month five seconds are fine. For a search field that suggests something while you are typing, 200 ms are already slow. JMeter lets you set the limits separately for each kind of request, and you should use this.</p>
''', kw=['Apdex', 'satisfied', 'tolerating', 'frustrated', 'apdex_satisfied_threshold'])

K.lesson('little', 'Little\'s law: users, throughput and think time', f'''
<h3>How many people are in the bakery</h3>
<p>A bakery. Every minute two people come in. Each stays for five minutes. How many are inside at the same time?</p>
<p>Two per minute, times five minutes: ten. You do not have to know how many shop assistants there are, or whether they come evenly. On average it is ten.</p>
<p>In 1961 John Little proved that this always holds, for bakeries, for hospitals, for websites. It is one of the few laws in this subject that has no &ldquo;it depends&rdquo; attached to it.</p>
<h3>Turning it round for load tests</h3>
<p>With a load test one knows how much has to come out, and would like to know how many virtual users are needed for it.</p>
<p>A virtual user goes round in circles. They click, wait for the answer, read, click again. The time for one lap is made up of two parts: the response time R and the thinking time Z.</p>
{viz('jmlittle')}
<p>In the animation 50 requests per second are wanted. The answer takes half a second, the reading 4.5. One lap therefore takes 5 seconds. So one user manages 1 ÷ 5 = 0.2 requests per second. How many are needed for 50?</p>
<p>50 ÷ 0.2 = 250</p>
<p>Or directly with the formula:</p>
<p>N = X × (R + Z) = 50 × (0.5 + 4.5) = 250</p>
{fx("Little's law for load tests", 'N = X &times; (R + Z)', 'N users, X throughput per second, R response time in s, Z think time in s', key=True)}
{run('little')}
<h3>Three lines, three uses</h3>
<p>The first line is the one that we have just worked out.</p>
<p>In the second the pause has been forgotten. Then 25 users are enough for the same 50 requests per second. It sounds as if one had saved something. But these 25 are not people. They are machines that click without a break. They have 25 connections open and not 250, 25 baskets and not 250, 25 sign-ins and not 250. The server has a much easier time of it than on the real day. Many a test has been passed in this way and many a Friday evening lost.</p>
<p>The third line turns the formula round. If you have 100 users, how much comes out? 100 ÷ 5 = 20 per second. This is your check after each test. Look in the result: 100 users, R was 0.5, the pause was 4.5. If it says 20 per second there, fine. If it says 12, something in the plan is different from what you think. You will find mistakes with this that nobody else sees.</p>
<p>Try the third suggestion in the animation too. The server becomes slower, R rises from 0.5 to 2. Now you need 325 users for the same amount. A slow server fills up with waiting people, exactly like a slow bakery.</p>
''', kw=["Little's law", 'think time', 'concurrent users', 'throughput', 'workload'])

K.lesson('server', 'Numbers from the server side', f'''
<h3>The fever and the cause</h3>
<p>A thermometer says 39.5. Now you know that somebody is ill. You do not know what with. For this one has to look inside: throat, lungs, blood.</p>
<p>JMeter is the thermometer. It stands outside and says, &ldquo;The checkout takes four seconds.&rdquo; Why, it does not know and cannot know.</p>
{table(['Server number', 'Warning sign'], [
    ['CPU use', 'Above about 80 percent for a long time'],
    ['Memory and garbage collection', 'Memory never drops, or long GC pauses'],
    ['Database connections', 'Pool always full, requests waiting for a connection'],
    ['Thread pool or worker queue', 'Queue keeps growing'],
    ['Disk and network', 'Disk always busy, network near its limit'],
    ['Error logs', 'Timeouts, out of memory, connection refused']])}
<h3>The doctor&rsquo;s round</h3>
<p>While the test is running, somebody should look at these six places. Let us go through them with the checkout that takes four seconds.</p>
<p>Computing power: the servers of the website are at 20 per cent. So they are not tired. They are waiting for somebody.</p>
<p>Memory: calm.</p>
<p>Database connections: the pool has 10, and all 10 are in use. 60 requests are waiting for one to become free. Here it is. It is like in an office with ten telephones and 70 people who want to make a call.</p>
<p>Now one could buy more telephones. But first ask why each conversation takes so long. In the list of slow queries there is one that takes 380 ms. If it is brought down to 20, then each telephone is free 19 times as fast, and ten are more than enough.</p>
<p>Without the look inside somebody would have said, &ldquo;Four seconds, so we need bigger servers.&rdquo; These were at 20 per cent.</p>
{see('jmeter', 'jm-monitor', 'Live monitoring', 'Sends JMeter results to InfluxDB and Grafana and puts them next to server numbers.')}
<h3>Two clocks that have to agree</h3>
<p>One practical tip. If you want to lay the curves of JMeter and those of the servers on top of each other, their clocks have to be the same. If one is two minutes fast, then it looks as if the database became busy before the users came. People have searched for days because of this. And note down for each test when it began and ended, to the minute. A week later nobody will remember.</p>
''', kw=['server metrics', 'CPU', 'memory', 'garbage collection', 'database connections', 'APM', 'Prometheus', 'Grafana'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>How long did it take, and how many failed?</p>',
    '<p>p90, p95, p99, throughput, error percent, Apdex.</p>',
    '<p>Little\'s law to size users, client and server numbers together.</p>',
    '<p>Coordinated omission, histograms, never averaging percentiles across runs, SLOs and error budgets.</p>')}
{grow('Read response time and errors.', 'Use percentiles and throughput.', 'Size tests and explain bottlenecks.')}
{deep('coordinated omission', '<p>Gil Tene named this trap. If a closed test waits for each slow response before sending the next request, it sends fewer requests exactly while the system is slow, so the slow period is under sampled and percentiles look better than reality. Open arrival models, constant throughput timers and comparing with server side histograms reduce it.</p>')}
<h3>A second example: the ambulance service</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The manager of an ambulance service, Ms Kowalczyk, has to report every year how quickly her vehicles are on the spot. For a long time the report had one line: &ldquo;Average time until arrival: 8 minutes. Goal: 10. Fulfilled.&rdquo; Everybody was satisfied, except for the people in the three villages up in the hills.</p>
<p>She has the 1,200 journeys of the last year printed out and sorts them by length. This takes a morning. The one in the middle: 6 minutes. In the town half of the people have help after six minutes, an excellent figure. The 1,080th, so p90: 13 minutes. The 1,140th, p95: 21. And the last twelve took more than 40.</p>
<p>The average had been right. 8 minutes. It was made up of very many good ones and a few terrible ones, and with an ambulance it is the terrible ones that matter.</p>
<p>Then she looks at which part takes so long. From the call to the departure, from the departure to the arrival. These are her two watches. In the town the first is 1 minute and the second 5. In the hills the first is 1 minute and the second 24. So it makes no sense to train the crews to get into the vehicle more quickly. They are quick. It is the distance.</p>
<p>She also wants to know how many vehicles are needed. On Saturday evenings there are 6 calls per hour, and a vehicle is on the road for an hour and a half until it is free again. How many are out at the same time? 6 × 1.5 = 9. She has eight. This is Little&rsquo;s law, and it explains why on Saturdays somebody always has to wait, even in the town. In the average of the week, with 2 calls per hour, three would be enough.</p>
<p>And then there was a colleague who proudly reported that the number of completed journeys had risen by 15 per cent. She looked at it more closely. 60 more journeys than usual had been completed within 4 minutes. They were false alarms, at which the vehicle turned round after two streets. The throughput had gone up because of the errors.</p>
<p>In the new report there are four lines and not one. Half within 6 minutes. 90 of 100 within 13. 95 of 100 within 21. And a sentence: &ldquo;In the three villages it takes more than 25 minutes in half of the cases.&rdquo; The last line was unpleasant. Six months later there was a small station up there.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The average is good enough, and besides, everybody understands it.&rdquo; Everybody believes that they understand it. When people hear, &ldquo;on average 400 ms,&rdquo; they imagine that nearly everybody waited for about 400 ms. In our example that was not a single person. The average is not wrong. It is the answer to a different question, namely how much time everybody has spent waiting in total. For the question of how it was for the visitors it is of no use.</p>
''', kw=['coordinated omission', 'SLO', 'histogram'])

K.lesson('recap', 'Chapter summary', f'''
<p>Measure something every day for ten days that takes a different amount of time each time: your way to work, the wait for the lift, the time until your computer is ready. Sort the ten values and determine the median, p90 and the average by hand. Which of the three would you give to somebody who asks you, &ldquo;How long does that take?&rdquo; And which to somebody who has to catch a train?</p>
<p>Then enter your own ten values into the animation, and check whether you counted correctly.</p>
{recap([
    '<b>Times</b>: elapsed (to last byte), latency (to first byte), connect time.',
    '<b>Percentiles</b>: median, p90, p95, p99. Aggregate Report uses rank round(p &times; n).',
    '<b>Throughput</b>: requests over the time from first start to last end. <b>Error %</b>: failed over all.',
    '<b>Apdex</b>: (satisfied + tolerating / 2) / total, JMeter defaults 500 and 1500 ms.',
    '<b>Little\'s law</b>: N = X &times; (R + Z).'],
    'Foundations 2.2: the performance testing life cycle.')}
{files('Two tasks: percentiles JMeter style and the number of users from Little\'s law.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Latency in JMeter is the time until', ['The last byte arrives', 'The first byte of the answer arrives', 'The page is drawn', 'The test ends'], 1, 'First byte.', 'Elapsed time runs to the last byte.')
K.quiz('e', 'p95 = 800 ms means', ['Average is 800', '95 percent of requests took 800 ms or less', '95 requests failed', 'Max is 800'], 1, 'Percentile.', 'Only 5 percent were slower.')
K.quiz('e', 'Throughput is measured as', ['Requests per unit of time', 'Bytes per page', 'Users per server', 'Errors per day'], 0, 'Per second.', 'Requests over the test window.')
K.quiz('m', 'Why is the average a poor target?', ['It is hard to compute', 'One very slow value can pull it far from what most users saw', 'It is always zero', 'JMeter does not show it'], 1, 'Outliers.', 'Use percentiles.')
K.quiz('m', 'JMeter’s default Apdex satisfied threshold in the HTML report is', ['100 ms', '500 ms', '1500 ms', '5 s'], 1, 'reportgenerator.properties.', 'Tolerated defaults to 1500 ms.')
K.quiz('m', 'A sample counts as failed when', ['It is fast', 'The server returns an error code, the connection fails, or an assertion fails', 'It uses POST', 'It has a timer'], 1, 'Three ways.', 'Assertions turn wrong content into errors.')
K.quiz('m', 'JMeter’s standard deviation divides by', ['n minus 1', 'n (population)', '2', 'the median'], 1, 'Like STDEVP.', 'From the JMeter glossary.')
K.quiz('h', 'Little\'s law: X = 20 per second, R = 1 s, Z = 9 s. Users needed?', ['20', '200', '29', '10'], 1, 'X times (R + Z).', '20 &times; 10 = 200.')
K.quiz('h', 'High connect time but low server latency points at', ['Slow SQL', 'Network or TLS setup', 'Big images', 'Wrong assertions'], 1, 'Connection.', 'Check keep alive and network distance.')
K.quiz('h', 'Can you average the p95 of three runs to get the p95 of all three?', ['Yes always', 'No, percentiles must be computed from all the samples together', 'Only on Mondays', 'Only for errors'], 1, 'Not additive.', 'Merge the results files and compute again.')
K.quiz('x', 'Interview: 100 users with 5 s think time give only 10 requests per second. Response time is 0.5 s. Is something wrong?', ['No, by Little\'s law X = N / (R + Z) = 100 / 5.5, about 18 per second, so 10 means responses are slower than 0.5 s or users are not all running', 'Yes, JMeter is broken', 'It is always 100 per second', 'Think time adds load'], 0, 'Check with Little.', 'Use the law to sanity check every test.')

K.calc('e', '10 samples, 2 failed. Error percent?', '20', 'Failed over all.', ['2 / 10 = 0.2.', '&times; 100.', eq('20 percent')], check=20)
K.calc('e', '600 requests between the first start and the last end of 120 s. Throughput per second?', '5', 'Requests over seconds.', ['600 requests.', '/ 120 s.', eq('5 per second')], check=5)
K.calc('m', '20 sorted samples. Which rank is p90 in JMeter\'s Aggregate Report?', '18', 'round(0.9 &times; 20).', ['0.9 &times; 20 = 18.', 'Round: 18.', eq('the 18th value')], check=18)
K.calc('m', 'Apdex with 6 satisfied, 2 tolerating and 2 frustrated out of 10?', '0.7', '(satisfied + tolerating / 2) / total.', ['6 + 2 / 2 = 7.', '7 / 10.', eq('0.7')], check=0.7)
K.calc('h', 'Need 50 requests per second, R = 0.5 s, Z = 4.5 s. How many users by Little\'s law?', '250', 'X times (R + Z).', ['R + Z = 5 s.', '50 &times; 5.', eq('250 users')], check=250)
K.calc('h', '120 users, R = 0.8 s, Z = 3.2 s. What throughput per second will they give?', '30', 'X = N / (R + Z).', ['R + Z = 4 s.', '120 / 4.', eq('30 per second')], check=30)

K.assign('pctj', 'm', 'Percentile, JMeter style',
         '<p>Write <code>percentile(times, p)</code>. Sort the times, then return the value at rank k = int(p / 100 * n + 0.5), kept between 1 and n (ranks count from 1).</p>',
         '''
def percentile(times, p):
    # your code here
    pass
''', [('percentile([5, 1, 4, 2, 3], 50)', 3), ('percentile([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], 90)', 90), ('percentile([7], 99)', 7), ('percentile([3, 1, 2], 1)', 1)],
         '''
def percentile(times, p):
    s = sorted(times)
    k = int(p / 100 * len(s) + 0.5)
    k = max(1, min(len(s), k))
    return s[k - 1]
''', 'Sort first, then convert the rank to a list index by subtracting 1.', '<p>This is how the Aggregate Report fills its 90%, 95% and 99% columns.</p>')
K.assign('users', 'e', 'Users from Little\'s law',
         '<p>Write <code>users(x, r, z)</code> that returns the number of virtual users needed, rounded up to a whole number: x times (r + z). Use <code>math.ceil</code>.</p>',
         '''
import math

def users(x, r, z):
    # your code here
    pass
''', [('users(50, 0.5, 4.5)', 250), ('users(10, 0.3, 0)', 3), ('users(7, 1.0, 2.0)', 21)],
         '''
import math

def users(x, r, z):
    return math.ceil(x * (r + z))
''', 'Multiply, then round up.', '<p>Sizing the test with Little\'s law is the first step of every workload model.</p>')

K.must('Three times', 'Elapsed (send to last byte), latency (to first byte), connect time (connection and TLS). Connect is inside latency, latency inside elapsed.')
K.must('Percentiles', 'Write targets as percentiles. Aggregate Report: value at rank round(p x n) of sorted times. Never average percentiles.')
K.must('Throughput and errors', 'Throughput = requests / (end of last - start of first). Error % = failed / all x 100. Assertions can fail samples.')
K.must('Apdex', '(satisfied + tolerating / 2) / total. JMeter report defaults: 500 ms satisfied, 1500 ms tolerated.')
K.must("Little's law", 'N = X x (R + Z). Without think time, few users create the same load but behave like robots.')

T = K.topic(
    slug='jm-metrics', topic='jm-metrics', step=(2, 'Numbers and process', 'jm-f2', 'The numbers every performance test reports, and the life cycle from requirements to report.', 'Foundations'),
    title="The numbers that matter: response time, percentiles, throughput and Little's law", short='The numbers that matter', badge='2.1', minutes=45,
    lead="Elapsed time, latency and connect time as JMeter measures them, average against median and percentiles, throughput and error percent, the Apdex score, Little's law for sizing tests, and the server side numbers that explain why.",
    desc="performance metrics, response time, elapsed time, latency, connect time, average, median, percentile, p90, p95, p99, standard deviation, throughput, error rate, Apdex, Little's law, think time, CPU, memory, coordinated omission",
    summary="Read every number a load test gives, and size a test with Little's law.",
    keywords=['percentiles', 'throughput', 'latency', 'Apdex', "Little's law"],
    recap="<p>Measure elapsed time, latency and connect time, report percentiles not averages, count throughput and errors, and size every test with Little's law N = X &times; (R + Z).</p>",
    added='2026-12-03')
