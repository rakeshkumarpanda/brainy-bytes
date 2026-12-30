# Foundations 2.2: the performance testing life cycle. Based on the ISTQB Certified Tester Performance Testing
# syllabus (planning, test design, test environment, execution, analysis and reporting), the Apache JMeter user manual
# "Getting started" process (build and debug in GUI mode, run the load in CLI mode, generate the HTML report) and its
# best practices page. Google SRE book terms (SLI, SLO, SLA, error budget).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see

chapter('jm-process')
K = Kit()

K.code('nfr', r'''
# Check test results against written targets (non functional requirements)
targets = {"p95_ms": 1000, "error_pct": 1.0, "throughput": 40}
result = {"p95_ms": 870, "error_pct": 0.4, "throughput": 46.2}

ok = True
for key, limit in targets.items():
    if key == "throughput":
        good = result[key] >= limit        # more is better
    else:
        good = result[key] <= limit        # less is better
    ok = ok and good
    print(f"{key:10s} target {limit:>6} result {result[key]:>6} -> {'PASS' if good else 'FAIL'}")
print("release decision:", "GO" if ok else "NO GO")
''')

K.code('mix', r'''
# Turn a day of production logs into a workload mix in percent
counts = {"home": 42000, "search": 26000, "product": 21000, "add to cart": 7000, "checkout": 4000}
total = sum(counts.values())
for page, c in counts.items():
    print(f"{page:12s} {100 * c / total:5.1f}%")
print("total requests:", total)
''')

K.code('budget', r'''
# An error budget: with an SLO of 99.9 percent successful requests, how many may fail this month?
requests_per_month = 30_000_000
slo = 99.9
budget = requests_per_month * (100 - slo) / 100
print("allowed failures:", int(budget))
failed_so_far = 18_500
print("budget left:", int(budget - failed_so_far), f"({100 * (budget - failed_so_far) / budget:.0f}% left)")
''')

K.lesson('cycle', 'The life cycle at a glance', f'''
<h3>The marathon and the cups of water</h3>
<p>A town is organising a marathon for the first time. 4,000 people will run. The mayor asks Esra, who works in the sports office, to look after the water. &ldquo;Put up a few tables, it will be all right.&rdquo;</p>
<p>Esra could put up a few tables. In place of this she asks first, &ldquo;When will it have been all right?&rdquo; The mayor looks surprised. After a while they agree: nobody waits longer than ten seconds, and at the last table there is still something for the last runner.</p>
<p>Then she thinks about who comes when. Not all 4,000 come at once. At kilometre 5 they are close together, 600 within three minutes. At kilometre 35 they are spread over three hours.</p>
<p>Then she sets up one table, exactly as it will be, with the same cups, on the same road. She does not do it in the office with empty cups.</p>
<p>Then she writes down who does what: two pour, one hands over, one collects.</p>
<p>Then she has 60 people from the running club go past. She looks and counts.</p>
<p>It gets stuck. The pouring is too slow. She has cups filled beforehand, and lets them run again. Now it works.</p>
<p>In the evening she writes to the mayor. Not ten pages. &ldquo;It works, if we fill 800 cups per table beforehand. On a hot day we need two more tables. I have not tested what happens in the rain.&rdquo;</p>
<p>These are the seven steps of a performance test. There are no others, no matter how large the project is.</p>
{viz('jmlife')}
<h3>The same seven for three projects</h3>
<p>In the animation you can choose one of three projects: an online shop before a sale, a bank at the end of the month, a website for exam results. The stations are the same with all three. But look at what is written there each time.</p>
<p>In the shop it is about the checkout. With the bank it is about salary day, on which everybody looks at their account at nine in the morning, and besides that about a long test, since a bank must not have to be restarted. And with the exam results nearly everything happens within ten minutes, once a year.</p>
<p>Read the seven steps for the shop from the end to the beginning as well. In the report it says &ldquo;Go&rdquo;. This is possible because an index was added in step 6. It was found because in step 5 a test with three times the peak was run. It was run because in step 1 somebody had written &ldquo;3 times the normal peak&rdquo;. If this first sentence had been missing, the whole chain would have fallen apart.</p>
{wwh('A repeatable sequence from targets to a go or no go decision.',
     'Without targets and a workload model, numbers mean nothing and tests are not repeatable.',
     'Requirements, workload model, environment, scripts and data, execution, analysis and tuning, report.')}
''', kw=['performance testing life cycle', 'non functional requirements', 'NFR', 'workload model', 'test environment'])

K.lesson('targets', 'Targets: NFRs, SLIs, SLOs and SLAs', f'''
<h3>&ldquo;It should be fast&rdquo;</h3>
<p>You order a jacket from a tailor and say, &ldquo;It should fit well.&rdquo; He asks, &ldquo;How long may the sleeves be?&rdquo; You say, &ldquo;Well, the right length.&rdquo; You will argue.</p>
<p>The sentence &ldquo;The website should be fast&rdquo; is of this kind. Everybody nods, and everybody imagines something different. A usable goal has five parts: what is meant, which share of it, how fast, at which load, and how many errors.</p>
<p>&ldquo;95 per cent of the searches are finished within 800 ms, at 300 requests per second, with fewer than 1 per cent errors.&rdquo;</p>
<p>If you leave out one part, the sentence is worthless. Without the share: must every single one be faster? Then you will never pass. Without the load: at three in the night everything is fast. Without the errors: an error page takes 5 ms.</p>
{table(['Word', 'Meaning', 'Example'], [
    ['NFR', 'A written, measurable non functional requirement', 'p95 search under 800 ms at 300 req/s'],
    ['SLI', 'What you measure', 'Share of requests under 800 ms'],
    ['SLO', 'The goal for the SLI', '99 percent of requests under 800 ms each month'],
    ['SLA', 'A contract with customers', 'Credit if availability is below 99.9 percent'],
    ['Error budget', 'Failure the SLO still allows', '0.1 percent of 30 million requests is 30,000']])}
<h3>Four abbreviations and one budget</h3>
<p>People in operations use a few abbreviations. They are easily explained by means of the bakery.</p>
<p>SLI is what you measure: &ldquo;How many rolls were sold by eight o&rsquo;clock without anybody having to wait?&rdquo; SLO is the goal that you set yourself: &ldquo;99 out of 100.&rdquo; SLA is what you have promised somebody in writing, with a penalty: &ldquo;If the hotel does not get its rolls by seven, it does not pay for them.&rdquo; The SLO is always stricter than the SLA. You want to notice it yourself before it becomes expensive.</p>
<p>And the error budget is the most sensible idea of them all. If the goal is 99.9 per cent, then 0.1 per cent may go wrong. This is not a failure. This is a budget that you may spend.</p>
{run('budget')}
<h3>Doing the household accounts</h3>
<p>30 million requests in a month, of which 0.1 per cent may fail: 30,000. The program says 29,999. This is a small rounding effect of the computer and not a deep secret. If you calculate with decimal fractions, something like this happens, and with money you should watch out for it.</p>
<p>18,500 have already been used up. 11,499 are left, so 38 per cent.</p>
<p>What does one do with this? If it is the 10th of the month, then two thirds have been spent in one third of the time. So be careful: no risky changes this month. If it is the 28th, there is plenty left, and you may dare to do something. So an argument between &ldquo;We want to publish something new&rdquo; and &ldquo;We want it to be quiet&rdquo; turns into a look at the account.</p>
{run('nfr')}
<h3>Three rows and a decision</h3>
<p>This output is what in the end everything is about. p95 should be at most 1,000 ms, it was 870. PASS. Errors at most 1 per cent, it was 0.4. PASS. Throughput at least 40, it was 46.2. PASS. &ldquo;release decision: GO&rdquo;.</p>
<p>Notice that in the first two rows smaller is better, and in the third larger. When you build something like this yourself, this is the place at which one gets it the wrong way round.</p>
<p>And ask yourself how good a &ldquo;PASS&rdquo; is when it is close. 870 of 1,000 leaves 13 per cent of air. If it were 990, it would also say PASS, and you should have a bad feeling. Write down the distance too.</p>
<h3>Where do the numbers come from</h3>
<p>If nobody can tell you a goal, there are three good sources. How fast is it today, and are people satisfied? Then at least it must not get worse. How fast are the others in your industry? And what does the person who pays for it say when you show them the page with an artificial delay of one, two and three seconds? The last one works wonders. Nobody can imagine 800 ms. Everybody notices when they feel it.</p>
''', kw=['NFR', 'SLI', 'SLO', 'SLA', 'error budget', 'acceptance criteria'])

K.lesson('workload', 'The workload model', f'''
<h3>What do the people actually do</h3>
<p>Mr Sharma from the first chapter invited 100 relatives. If all of them had only bought one laddu, the test would have been useless. On the evening before Diwali some buy one kilo, some want 20 small boxes, and some just look and ask about the price.</p>
<p>A workload model writes down this mixture. Who does what, how often, and at what hour.</p>
{run('mix')}
<h3>From the notes of the night watchman</h3>
<p>A web server writes down every request, like a night watchman who notes down every visitor. From this diary the program has counted one day: 42,000 times the start page, 26,000 times search, 21,000 product, 7,000 into the basket, 4,000 checkout. 100,000 altogether, so the percentages can be read off directly.</p>
<p>Read the numbers as a funnel. Of 42 people who come, 4 buy. If you build a test in which everybody buys, the checkout gets ten times as much as in reality, and the search far too little. You would find a problem at the checkout that does not exist, and overlook the one in the search.</p>
{table(['Part of the model', 'Where it comes from', 'Where it goes in JMeter'], [
    ['Journeys', 'Analytics, logs, product owners', 'Thread groups or controllers'],
    ['Mix in percent', 'Log counts per page', 'Thread counts or Throughput Controller percentages'],
    ['Peak throughput', 'Busiest hour of the busiest day, plus growth', 'Thread count, timers, Constant Throughput Timer'],
    ['Think time', 'Time between clicks in analytics', 'Timers'],
    ['Test data', 'Masked or generated data', 'CSV Data Set Config']])}
<h3>The busiest hour</h3>
<p>100,000 a day sounds like a lot. Spread over 24 hours it is 100,000 ÷ 86,400 = 1.2 per second. For this you do not have to test anything.</p>
<p>But nobody shops evenly. Often about a tenth to a fifth of the whole day falls in the busiest hour. Let us say 15 per cent: 15,000 ÷ 3,600 = 4.2 per second. And on the best day of the year it may be five times that, so 21 per second. This is the number for the test, and it is 17 times higher than the first one. The most frequent mistake in planning is to take the average of the day.</p>
{see('jmeter', 'jm-workload', 'Workload modelling in depth', 'The Pro section builds a full model from logs and checks it with Little\'s law.')}
<p>Then there are the pauses. Between two clicks a person reads, thinks, answers the door. If this is missing, then 21 requests per second are produced by a handful of users. You know this from Little&rsquo;s law. And there is the data. If all of the virtual users search for &ldquo;shoes&rdquo;, the server remembers the answer after the first one, and everything is lightning fast. So they need different words, different products, different accounts.</p>
''', kw=['workload model', 'user journeys', 'transaction mix', 'peak hour', 'analytics', 'logs'])

K.lesson('env', 'The test environment and the run', f'''
<h3>The rehearsal on the real stage</h3>
<p>A theatre group rehearses in a living room. Everything works. On the evening of the premiere the stage is three times as wide. The actor needs nine steps for the way to the door and not three, and his sentence is over after four. For the last five steps he walks in silence.</p>
<p>The environment in which you test should be as close to the real one as you can afford. Often you cannot afford the same. Then you should know what is different, and write it down.</p>
{table(['Check before running', 'Why'], [
    ['Versions and settings match production', 'Different settings give different limits'],
    ['Data volume is realistic', 'A database with 100 rows is fast for the wrong reason'],
    ['Third party services stubbed', 'No real payments or emails, and stable timing'],
    ['Monitoring is on', 'Server numbers explain client numbers'],
    ['JMeter machines are healthy', 'A busy load generator makes the server look slow'],
    ['Everyone is told', 'Nobody mistakes the test for an attack, nobody deploys during it']])}
<h3>Six points and what happens without them</h3>
<p>Versions and settings. In the test the database may open 100 connections, in reality 20. You test wonderfully and fail at the 21st.</p>
<p>The amount of data. This is the most frequent sin. In the test there are 100 products in the table, in reality 2 million. The search takes 2 ms in the test. This says nothing.</p>
<p>Outside services. You must not test the payment service of somebody else. So a stand-in is put there that always says &ldquo;paid&rdquo;. But let it take as long as the real one does. If the real one takes 700 ms and yours 1, then your checkout is dreamily fast.</p>
<p>Monitoring is on. Without it you only have the thermometer.</p>
<p>The load generators are healthy. If the computer on which JMeter runs is at its limit itself, then it measures its own tiredness and blames the server. This is as if the person with the stopwatch had fallen asleep.</p>
<p>And everybody knows about it. There are teams that have been woken up at night since the monitoring reported an attack. It was a colleague with a test.</p>
{note('Run the real load in CLI mode, never in the GUI. The JMeter manual says: GUI mode should only be used for creating the test script.', 'warn')}
<h3>Half as large, and then times two</h3>
<p>&ldquo;Our test environment is half as large as the real one. So we will simply double the result.&rdquo; It is tempting, and mostly wrong. If two servers manage 200 per second, four of them do not necessarily manage 400, since all four ask the same database. It is as if a restaurant had twice as many waiters and still only one cook.</p>
<p>If you have to scale up, do it with two measured points. Measure with one server, then with two. If you get 100 and 180, then the second one only brought 80 per cent. Then you can guess that the fourth will bring even less. It is still a guess. But it is an honest one, and you write it in the report as a guess.</p>
''', kw=['test environment', 'production like', 'stubs', 'mocks', 'load generator', 'CLI mode'])

K.lesson('report', 'Analyse, tune and report', f'''
<h3>The doctor speaks</h3>
{scene('a doctor’s check up', '<p>A doctor measures blood pressure, compares it with healthy ranges, orders one more test if something looks off, and ends with a clear answer: you are fine, or start this medicine. A performance report works the same way: measure, compare with targets, investigate, then a clear decision.</p>')}
<h3>One change at a time</h3>
<p>After the run the numbers are lying there. One goal has been missed. Now everybody has an idea. One wants to add memory, one wants to enlarge the pool, one wants to change the query. They do all three at once. It gets better.</p>
<p>Which of the three was it? Nobody knows. Perhaps one of them made it worse, and the other two made up for it. Now you have to live with three changes, and at the next problem you will begin from the beginning.</p>
<p>So: one thing, the same test, look. The next thing, the same test, look. It takes longer, and in the end you have understood something. It is like seasoning. If you put in salt, sugar and vinegar at the same time and it tastes good, you cannot cook it again.</p>
{table(['Report section', 'What goes in it'], [
    ['Decision', 'Go, no go, or go with named risks'],
    ['Targets against results', 'One row per target with pass or fail'],
    ['Findings', 'Bottlenecks found, fixes made, before and after numbers'],
    ['Risks', 'What was not tested and what could still fail'],
    ['Appendix', 'HTML dashboard, test plan version, environment details']])}
<h3>The report that is read</h3>
<p>Look at the order in the table. The decision comes first. This is unfamiliar, since one would like to tell how much work it was. But the person who reads it has five minutes and one question: &ldquo;Can we go live on Friday?&rdquo;</p>
<p>A good beginning looks like this:</p>
<p>&ldquo;Yes, with one condition. The shop withstands three times last year&rsquo;s peak. The checkout is at 1.2 seconds, the goal was 2. The condition: somebody has to watch the payment service on that evening, since we were not able to test it.&rdquo;</p>
<p>Three sentences. After this comes the table with the goals and the results. Then what was found and repaired, with the number before and after. &ldquo;Before the index 4.1 seconds, after it 1.2.&rdquo; This is a sentence that even people from the finance department like to read.</p>
<p>And then the part that takes courage: what you did not test. &ldquo;We did not test what happens if a server fails.&rdquo; If you leave this out, everybody will believe that you did. If it goes wrong then, it was your fault. If it is written there, it was a decision that somebody made with open eyes.</p>
<p>The 200 graphs go into the appendix. Nobody will look at them. But the one person who wants to know next year how it was then will be grateful to you.</p>
''', kw=['analysis', 'tuning', 'report', 'go no go', 'bottleneck', 'retest'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Decide what fast means, test, and say if it passed.</p>',
    '<p>Measurable NFRs, a workload model, smoke then load, a short report.</p>',
    '<p>Models from logs, production like environments, tuning cycles, risk based reports.</p>',
    '<p>Continuous performance engineering with SLOs, error budgets and automated gates.</p>')}
{grow('Write one measurable target.', 'Plan a full test cycle.', 'Run performance as a continuous practice.')}
{deep('shift left and shift right', '<p>Shift left means testing performance early, for example small API load tests in every build. Shift right means learning from production: real user monitoring, synthetic checks and canary releases. Mature teams do both and feed production data back into their workload models.</p>')}
<h3>A second example: vaccination day at the school</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At a school 900 children are to be vaccinated in one day. The school nurse, Mrs Tembo, is responsible. The last time it had taken until nine in the evening, two children had fainted in the queue, and one had been vaccinated twice.</p>
<p>Goals. She writes them on the board in the staff room so that nobody can say later that they did not know. All 900 by three in the afternoon. No child waits for longer than 15 minutes. Zero mistakes in the list. The headmistress says, &ldquo;Zero? Shall we not say, hardly any?&rdquo; Mrs Tembo looks at her. With some things the error budget is zero.</p>
<p>Workload. Who comes when? In the first plan it said, &ldquo;All classes from eight o&rsquo;clock.&rdquo; This would be 900 at once. She makes a timetable: every ten minutes a class of 25 or 30. From eight to three it is 420 minutes. 900 ÷ 420 = 2.1 children per minute. And there are differences: the small ones need longer, because they cry. She takes this into account, three minutes for the small ones, one and a half for the big ones.</p>
<p>Environment. She sets up the gym as it will be, on the afternoon before. With the real tables, the real lists, the real cool box. It turns out that there is no socket for the cool box near the window. If they had practised in the staff room, they would have found this out at eight in the morning.</p>
<p>Script and data. Each helper gets a card with their steps. She takes a list with 30 invented names, among them two brothers with nearly the same name. This is precisely how the mix-up had happened last time.</p>
<p>The run. First a single child, her own nephew, from the door to the exit. The smoke test. The stamp is missing. Then a class of 28 volunteers, without a needle, with a sticking plaster. She measures. Sign-in 20 seconds, waiting, sitting down and rolling up the sleeve 50 seconds, the injection 10, the plaster and the entry 40.</p>
<p>Analysis. With three places it is 3 × 60 ÷ 100 = 1.8 children per minute. 2.1 are needed. It is not enough. Everybody looks at the doctors, &ldquo;They have to work faster.&rdquo; But the injection takes 10 seconds. The 50 seconds for the sleeve are the problem. One change: the children roll up their sleeves in the queue already, and somebody walks along it and helps. Then again with 28. Now 50 seconds have turned into 15. 3 × 60 ÷ 65 = 2.8 per minute. Enough.</p>
<p>The report to the headmistress fits on a postcard. &ldquo;It works. We will be finished at about half past one if nobody faints. For fainting there are two camp beds and Mr Lal. Not tested: what we do if the cool box fails.&rdquo;</p>
<p>On the day itself it was ten to two. The cool box failed at eleven. Because it was on the postcard, somebody had borrowed a second one from the canteen in the evening.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Performance testing means starting JMeter.&rdquo; Starting it is step 5 of 7, and it is the easiest of them. If the goals are missing, the test has no result. If the workload is wrong, it has a wrong one. If the environment is different, it has one for another planet. Beginners spend nine tenths of their time with the tool. Professionals spend half of it with questions before they open it for the first time.</p>
''', kw=['shift left', 'shift right', 'continuous performance'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take something that you organise soon and for which more than ten people come: a birthday, a team meeting, a parents&rsquo; evening. Go through the seven steps on one sheet of paper. Write a goal with numbers, the load in the busiest ten minutes, a small rehearsal, and at the end a report of three sentences. What did you change because of the rehearsal?</p>
<p>Then play the three projects in the animation and write down for each what would have gone wrong if the first step had been left out.</p>
{recap([
    '<b>Life cycle</b>: requirements, workload model, environment, scripts and data, run, analyse and tune, report.',
    '<b>Targets</b> must be measurable: SLI, SLO, SLA, error budget.',
    '<b>Workload</b> from real data: journeys, mix, peak throughput, think time, test data.',
    '<b>Run</b> in a production like environment, CLI mode, monitoring on, everyone told.',
    '<b>Report</b>: decision first, targets against results, risks, appendix.'],
    'Setup 1.1: install Java and JMeter.')}
{files('Two tasks: check results against targets and build a workload mix.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The first step of the life cycle is', ['Running the test', 'Writing measurable targets', 'Buying servers', 'The report'], 1, 'Know what good means.', 'Without targets no result can pass or fail.')
K.quiz('e', 'An SLO is', ['A contract with money back', 'A goal for a measured indicator', 'A JMeter element', 'A log file'], 1, 'Objective.', 'The SLA is the contract.')
K.quiz('e', 'Where should the real load be run from?', ['The JMeter GUI', 'JMeter CLI mode', 'A browser', 'A spreadsheet'], 1, 'Command line.', 'The GUI is for building and debugging.')
K.quiz('m', 'Which target is measurable?', ['The site should be fast', '95 percent of searches under 800 ms at 300 req/s with under 1 percent errors', 'Users should be happy', 'As fast as possible'], 1, 'Numbers and load.', 'It names the indicator, the limit and the load.')
K.quiz('m', 'Why stub a payment gateway in tests?', ['It is too fast', 'So no real money moves and timing is stable', 'JMeter cannot call it', 'To skip the cart'], 1, 'Safety.', 'Stubs also avoid hitting partner limits.')
K.quiz('m', 'A workload mix usually comes from', ['Guessing', 'Production logs and analytics', 'The JMeter manual', 'Random numbers'], 1, 'Real data.', 'Add expected growth for future events.')
K.quiz('m', 'During tuning, how many changes should you make between runs?', ['As many as possible', 'One, so you know what helped', 'None', 'Ten'], 1, 'Cause and effect.', 'Change one thing and retest.')
K.quiz('h', 'An SLO of 99.9 percent on 10 million requests gives an error budget of', ['1,000', '10,000', '100,000', '99,900'], 1, '0.1 percent.', '10,000,000 &times; 0.001.')
K.quiz('h', 'The test environment is half the size of production. Can you double the throughput result?', ['Yes exactly', 'No, systems rarely scale in a straight line', 'Always triple', 'Only for errors'], 1, 'Not linear.', 'Shared parts like databases do not double.')
K.quiz('h', 'What should the first line of a performance report be?', ['The JMeter version', 'The decision: go, no go, or go with risks', 'A graph', 'The tester\'s name'], 1, 'Decision makers.', 'Details go after the answer.')
K.quiz('x', 'Interview: walk me through how you plan a performance test for a new checkout service.', ['Just run 1,000 users', 'Agree measurable NFRs, build a workload model from analytics and forecasts, prepare a production like environment with stubs, script with correlation and CSV data, smoke then load, stress and soak, monitor servers, tune one change at a time, and report a decision', 'Ask developers if it is fast', 'Only run a unit test'], 1, 'Full life cycle.', 'Interviewers look for targets first and decisions last.')

K.calc('e', 'Logs show 4,000 checkouts out of 100,000 requests. What percent is checkout?', '4', 'Part over total.', ['4,000 / 100,000 = 0.04.', '&times; 100.', eq('4 percent')], check=4)
K.calc('e', 'Target p95 is 1,000 ms and the result is 870 ms. By how many ms does it pass?', '130', 'Target minus result.', ['1,000 ms.', '- 870 ms.', eq('130 ms to spare')], check=130)
K.calc('m', 'SLO 99.9 percent, 30 million requests a month. Error budget?', '30000', 'The 0.1 percent.', ['100 - 99.9 = 0.1 percent.', '30,000,000 &times; 0.001.', eq('30,000 failures allowed')], check=30000)
K.calc('m', 'Budget is 30,000 and 18,500 failed so far. Percent of budget left? Round to whole.', '38', 'Left over budget.', ['Left: 11,500.', '11,500 / 30,000 = 0.383.', eq('38 percent')], check=38, tol=0.5)
K.calc('h', 'Peak last year was 200 requests per second and 40 percent growth is forecast. What peak should the test use?', '280', 'Add the growth.', ['Growth: 200 &times; 0.4 = 80.', '200 + 80.', eq('280 per second')], check=280)
K.calc('h', 'A test plan has 5 journeys with shares 42, 26, 21, 7 and 4 percent of 300 users. How many users run checkout (4 percent)?', '12', 'Share times users.', ['0.04 &times; 300.', '= 12.', eq('12 users')], check=12)

K.assign('verdict', 'e', 'Pass or fail against targets',
         '<p>Write <code>verdict(p95, err, p95_max, err_max)</code> that returns "PASS" if p95 is at most p95_max and err is at most err_max, else "FAIL".</p>',
         '''
def verdict(p95, err, p95_max, err_max):
    # your code here
    pass
''', [('verdict(870, 0.4, 1000, 1.0)', 'PASS'), ('verdict(1200, 0.4, 1000, 1.0)', 'FAIL'), ('verdict(900, 2.0, 1000, 1.0)', 'FAIL'), ('verdict(1000, 1.0, 1000, 1.0)', 'PASS')],
         '''
def verdict(p95, err, p95_max, err_max):
    return "PASS" if p95 <= p95_max and err <= err_max else "FAIL"
''', 'Both must hold.', '<p>Automated pass or fail checks like this become performance gates in CI.</p>')
K.assign('mix', 'm', 'Workload mix from logs',
         '<p>Write <code>mix(counts)</code>. counts maps a page name to how many requests it had. Return a dictionary from page name to its share in percent, rounded to 1 decimal.</p>',
         '''
def mix(counts):
    # your code here
    pass
''', [('mix({"a": 1, "b": 3})', {'a': 25.0, 'b': 75.0}), ('mix({"home": 2, "buy": 1, "search": 1})', {'home': 50.0, 'buy': 25.0, 'search': 25.0}), ('mix({"x": 1, "y": 2})', {'x': 33.3, 'y': 66.7})],
         '''
def mix(counts):
    total = sum(counts.values())
    return {k: round(100 * v / total, 1) for k, v in counts.items()}
''', 'Divide each count by the total.', '<p>The mix decides how many threads run each journey.</p>')

K.must('Life cycle', 'Requirements, workload model, environment, scripts and data, run (smoke first), analyse and tune, report.')
K.must('Targets', 'Measurable NFRs with indicator, limit and load. SLI measured, SLO goal, SLA contract, error budget = (100 - SLO) percent of requests.')
K.must('Workload', 'From logs and analytics: journeys, mix, peak throughput plus growth, think time, test data.')
K.must('Environment and run', 'Production like, third parties stubbed, monitoring on, team told. Build in the GUI, run load in CLI mode.')
K.must('Report', 'Decision first, targets against results, findings with before and after, risks, appendix with the HTML dashboard.')

T = K.topic(
    slug='jm-process', topic='jm-process', step=(2, 'Numbers and process', 'jm-f2', 'The numbers every performance test reports, and the life cycle from requirements to report.', 'Foundations'),
    title='The performance testing life cycle: targets to report', short='Testing life cycle', badge='2.2', minutes=40,
    lead='Every step of a real performance test: measurable targets with SLIs, SLOs and error budgets, a workload model from production data, a production like environment, running in CLI mode, tuning one change at a time, and a report that ends in a decision.',
    desc='performance testing life cycle, non functional requirements, NFR, SLI, SLO, SLA, error budget, workload model, transaction mix, test environment, stubs, CLI mode, analysis, tuning, performance test report',
    summary='Plan a performance test from measurable targets to a clear decision.',
    keywords=['life cycle', 'NFR', 'SLO', 'workload model', 'report'],
    recap='<p>Write measurable targets, model the workload from real data, run in a production like environment from the command line, tune one change at a time, and report a clear decision.</p>',
    added='2026-12-03')
