# Foundations 2.1: the numbers that matter. Percentiles follow the k6 docs (trend stats avg, min, med, max, p(N),
# summaryTrendStats default avg min med max p(90) p(95)). SLI, SLO and SLA wording follows the Google SRE book chapter
# "Service Level Objectives". Apdex formula from apdex.org: (satisfied + tolerating / 2) / total. December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('avg', 'Why the average lies', f'''
<h3>The river that is one metre deep</h3>
<p>There is an old joke. A man wants to walk across a river. He cannot swim. On a sign it says, &ldquo;Average depth one metre.&rdquo; He is 1.80 metres tall, so he starts walking. In the middle he drowns. At the edges the river was 20 centimetres deep, and in the middle four metres. The sign was right, and it was of no use to him.</p>
<p>With response times the average is such a sign. Let us take ten friends who are waiting for a lift. For nine of them it comes after 10 seconds. With the tenth it gets stuck, and he waits for 5 minutes, so 300 seconds. The average: 9 × 10 + 300 = 390, divided by 10 is 39 seconds. Now go through the ten and ask each one, &ldquo;Did you wait for 39 seconds?&rdquo; Nobody nods. Nine say, &ldquo;No, it was quick.&rdquo; One says something that I will not write down here. So 39 describes the experience of nobody at all.</p>
<p>This is typical of websites. Most requests are quick, and a few are very slow. The average lies in between, in a place where nobody is. And it does two bad things at the same time. It makes the quick ones look slower than they were. And it hides how bad the slow ones really were.</p>
<h3>Standing in a row</h3>
<p>What should one do instead? You do what a sports teacher does with a school class: line up in order of size. All the times stand side by side, the quickest on the left, the slowest on the right. Now you can ask good questions.</p>
<p>Who stands exactly in the middle? This is the median. Half were quicker, half were slower. With the friends the median is 10 seconds, and this really is what most of them experienced. In k6 it is called med or p(50).</p>
<p>Who stands where 95 out of 100 are to their left? This is the 95th percentile, written p(95). It says, &ldquo;95 out of 100 people waited at most this long.&rdquo; And therefore also, &ldquo;5 out of 100 waited even longer.&rdquo; If p(95) is 300 milliseconds, and you have 10,000 visitors a day, then 500 of them waited for longer than 300 milliseconds. Every day.</p>
{viz('k6pct')}
<h3>Following one calculation completely</h3>
<p>The animation has 20 response times. First they lie there as they came. Then they are sorted, from 88 milliseconds to 3,100. Look at the average: 371 milliseconds. Now count how many of the 20 are at 371 or above. Two. So 18 out of 20 visitors were clearly quicker than the average. The two slow ones, 2,400 and 3,100, have pulled it up all by themselves.</p>
<p>The median is 104.5. This is honest: a normal visitor waited for about a tenth of a second.</p>
<p>How does the animation find p(95) = 2,435? Here you can learn how k6 calculates. There are 20 values, and the places are numbered from 0 to 19. 0.95 × 19 = 18.05. So we are looking for place 18 and a little bit. At place 18 is 2,400, at place 19 is 3,100. The little bit is 0.05 of the distance: 0.05 × 700 = 35. So 2,435. Do it yourself for the median: 0.5 × 19 = 9.5, so exactly between place 9 and place 10.</p>
<p>Then take the second suggestion. The two slow values are taken out, and suddenly the average is close to the median. From this you can learn a quick rule. If the average and the median are close together, there are hardly any outliers. If the average is far above the median, then somebody is suffering, and you should go and look for them.</p>
{fx('Percentile', eq('p(N) = the value below which N percent of the sorted times fall'), 'k6 sorts the samples and interpolates between the two nearest values. p(50) is the median.', key=True)}
<h3>Which percentile should you take</h3>
<p>The higher you go, the closer you look at the unlucky ones. p(50) is the normal visitor. p(95) is somebody who has bad luck. p(99) is somebody who has very bad luck, one in a hundred.</p>
<p>You may think, &ldquo;One in a hundred, I can live with that.&rdquo; But think about how a page is built. One page of a shop often makes 30 or more requests: the menu, the pictures, the price, the recommendations. If each of them is slow in one case out of a hundred, what is the chance that all 30 are quick? 0.99³⁰ = 0.74. So every fourth visitor experiences at least one slow one. What was rare for a single request is an everyday thing for the whole page. This is why large companies look at p(99) and even at p(99.9).</p>
<p>And do not make the opposite mistake either, by only looking at the maximum. The slowest of a million requests may have been slow because somebody pulled out a cable for a moment. The maximum is a curiosity. The percentiles are a pattern.</p>
''', kw=['average', 'mean', 'percentile', 'p(95)', 'p(99)', 'median', 'tail latency'])

K.lesson('trend', 'The trend numbers k6 prints', f'''
<h3>The weather report</h3>
<p>In a weather report it does not say, &ldquo;Tomorrow it will be 18 degrees on average.&rdquo; It says, &ldquo;At night 9, in the afternoon 26, in the mountains 4.&rdquo; From three or four numbers you know what to put on. From one you do not.</p>
<p>k6 does the same for each kind of time. In every result there is a line such as http_req_duration, and behind it six numbers: avg, min, med, max, p(90) and p(95). min is the quickest and max the slowest. You know the other four now. Together they are called trend stats, because the metric behind them is of the kind &ldquo;trend&rdquo;. That is a metric that collects many values and summarises them at the end.</p>
<h3>How to read such a line in ten seconds</h3>
<p>Begin with med. This is what a normal visitor experiences. Then jump to p(95). How many times as much is it? If it is twice as much, that is normal. If it is ten times as much, there are two worlds in your system, a quick one and a slow one, and you want to know who lives in the slow one. Then have a short look at max. Is it at exactly 30 or 60 seconds? This is suspicious, because machines like round numbers. It is probably a timeout: somebody waited until they were not allowed to wait any longer. And look at avg last, if at all.</p>
{k6('trendstats', 'Ask k6 for more percentiles', """
import http from 'k6/http';

export const options = {
  vus: 4,
  iterations: 60,                                                      ## 60 iterations shared by 4 VUs
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'p(99)', 'max', 'count'],   ## the columns we want
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=' + (__ITER % 10 === 0 ? 400 : 20));   ## every 10th request is slow
}
""", cut='summary', expect='p(99)')}
<h3>A test with two worlds</h3>
<p>This script builds two worlds on purpose, so that you can practise. Every tenth round of a virtual user asks for something that takes 400 milliseconds. The others take 20. In __ITER there is the number of the round, beginning with 0, and the percent sign gives the rest of a division. So rounds 0, 10, 20 and so on are slow.</p>
<p>Now read the result with the method from above. med is 20.83. So a normal request takes 20. p(90) is 401. That is twenty times as much, two worlds. avg is 71.54, and that is a place where nobody lives. Not one single request took about 71 milliseconds.</p>
<p>Can we calculate how many were slow? 60 rounds were divided among 4 users, about 15 for each. In 15 rounds there are two slow ones, number 0 and number 10. So 8 of 60, 13 per cent. Check with the average: 8 × 401 + 52 × 21 = 4,300, divided by 60 is 71.7. It fits. And now you also understand why p(90) is already slow: if 13 per cent are slow, then the slow world begins at the 87th percentile. p(75) would still have been 21.</p>
<p>This is an important insight. A percentile can jump. If 4 per cent of your requests are slow, p(95) looks perfect, since the slow world only begins at 96. If it becomes 6 per cent tomorrow, p(95) jumps from 21 to 401, although almost nothing has changed. So never look at just one percentile. Take p(50), p(95) and p(99) together, and you will see the edge coming.</p>
{note('Look at how far avg sits from med. A big gap means a few slow requests are pulling the average up, which is exactly the tail that percentiles show.', 'tip')}
<h3>How many samples do you need</h3>
<p>At the end of the line there is count=60. The script asked for it, and that was wise. With 60 values p(99) is almost the same as the slowest one of all. It rests on a single measurement. If somebody shows you a p(99) from a test with 60 requests, smile politely. As a rule of thumb you need at least 100 values above the line for a percentile you want to rely on. For p(95) that means about 2,000 requests, and for p(99) 10,000. A test of a few minutes with a few dozen users usually manages this easily.</p>
''', kw=['trend stats', 'summaryTrendStats', 'avg', 'min', 'med', 'max', 'p(90)', 'p(99)', 'count'])

K.lesson('slo', 'SLI, SLO and SLA: turning numbers into promises', f'''
<h3>The pizza in 30 minutes</h3>
<p>A pizza service has a clock in its kitchen. For every pizza it is written down how long it took from the call to the front door. This is a measurement, nothing more.</p>
<p>Then the owner says to her people, &ldquo;I want 95 out of 100 pizzas to be there within 30 minutes.&rdquo; Now the measurement has become a goal. If it was 91 last month, they have to do something, for example hire another driver. No customer knows anything about it.</p>
<p>And then she has a sign made for the window: &ldquo;More than 45 minutes? Then you do not pay.&rdquo; This is a promise with a punishment. Look closely at the numbers: inside 30, outside 45. She is not silly. She sets herself a stricter goal than what she promises, so that there is room before it becomes expensive.</p>
<h3>Three abbreviations</h3>
<p>These three things have names that sound similar and are often confused.</p>
<p>The measurement is the SLI, the service level indicator. The goal is the SLO, the service level objective. The promise with the punishment is the SLA, the service level agreement. If you mix them up, think of the last letter: I for indicator, like the fuel gauge in the car. O for objective, what one is aiming for. A for agreement, the thing with a signature under it.</p>
{table(['Word', 'Meaning', 'Example', 'In k6'], [
    ['SLI', 'What you measure', 'Share of searches answered under 500 ms', 'http_req_duration'],
    ['SLO', 'The internal goal', '99 percent of searches under 500 ms', "thresholds: { http_req_duration: ['p(99)<500'] }"],
    ['SLA', 'A contract with a penalty', '99.9 percent uptime or a refund', 'Usually not in the test itself']])}
<p>In k6 the middle line is the most interesting. A goal turns into one line in the script, a threshold. <code>p(99)&lt;500</code> means, &ldquo;99 out of 100 in under half a second.&rdquo; At the end of the test there is a tick or a cross. Nobody has to interpret or discuss anything. It is the same goal that is written in the agreement with the business, now in a form that a machine can check.</p>
<h3>How do you find a good goal</h3>
<p>Do not simply take what looks nice. &ldquo;All under 100 milliseconds&rdquo; sounds great, and it may cost a year of work that no visitor notices. Ask three questions.</p>
<p>What does a person need? For a search one second feels all right, for typing letters 100 milliseconds is already too slow, and for a yearly report ten seconds are fine. What do we manage today? If it is 800 today, then 700 is a goal and 100 is a dream. And what happens if we do not manage it? If nothing happens, it is not a goal but decoration.</p>
<p>An example of how it sounds in the end: &ldquo;99 per cent of all searches are answered in less than 500 milliseconds, measured over 30 days.&rdquo; In this sentence are four parts: the share, the thing, the limit and the period. If one of them is missing, people will argue about it later.</p>
<h3>The budget for mistakes</h3>
{fx('Error budget', eq('error budget = 100% − SLO'), 'An SLO of 99.9 percent success allows 0.1 percent failures: 1 in 1,000 requests.')}
<p>100 per cent is never the goal. This surprises many. But 100 would mean that you may never change anything again, since every change is a risk. So one deliberately allows a small amount and calls it the error budget.</p>
<p>Let us calculate. The goal is 99.9 per cent successful. So 0.1 per cent may go wrong. With 2 million requests in a month these are 2,000. If you have used up only 300 after two weeks, then there is room, and you can dare something new. If you have already used 1,900, then this month nothing risky goes out any more, and everybody helps to make things more stable. So a number that sounded technical suddenly answers the most frequent argument between two teams: &ldquo;May we release this today or not?&rdquo;</p>
<p>The same with time: 99.9 per cent of 30 days means that 43 minutes of failure are allowed. With 99.99 it is 4.3 minutes. In four minutes nobody has got up, opened the laptop and found the mistake. So with this fourth nine you no longer promise that people will repair it. You promise that it repairs itself. Think of this before somebody adds another nine to the contract, because it looks nicer.</p>
''', kw=['SLI', 'SLO', 'SLA', 'error budget', 'service level objective', 'thresholds'])

K.lesson('apdex', 'Apdex and the user’s point of view', f'''
<h3>Three faces at the exit</h3>
<p>At some airports there is a small machine behind the security check with three buttons: a smiling green face, a yellow one with a straight mouth, a red one with a sad mouth. You press one while walking past. In the evening somebody gets one number.</p>
<p>Apdex is the same for response times, except that nobody has to press anything. You decide on a time with which people are happy, and call it T. Let us say half a second. Everybody who waited for less gets the green face, satisfied. Whoever waited between T and four times T, so between half a second and two seconds, gets the yellow one, tolerating. Anybody who waited even longer gets the red one, frustrated. And with an error it is always red, no matter how quickly it came.</p>
{fx('Apdex', eq('Apdex = (satisfied + tolerating ÷ 2) ÷ total'), 'With T = 500 ms: 800 satisfied, 150 tolerating, 50 frustrated gives (800 + 75) ÷ 1000 = 0.875.', key=True)}
<p>The yellow ones count half, the red ones not at all. In the example there are 1,000 requests: 800 green, 150 yellow, 50 red. 800 + 75 = 875, divided by 1,000 is 0.875. If all were green, it would be 1. If all were red, 0.</p>
{table(['Apdex', 'Rating often used'], [['0.94 to 1.00', 'Excellent'], ['0.85 to 0.93', 'Good'], ['0.70 to 0.84', 'Fair'], ['0.50 to 0.69', 'Poor'], ['below 0.50', 'Unacceptable']])}
<p>According to the table 0.875 is &ldquo;good&rdquo;. You can see why managers like this. A single number between 0 and 1, and next to it a word. One can hang it on the wall.</p>
<h3>What the number does not tell you</h3>
<p>Now be careful. Let us build two different days. On the first day 750 are green and 250 yellow. The score is 0.875. On the second day 875 are green and 125 red. The score is 0.875 as well. The first day was a bit sluggish for a quarter of the people. On the second every eighth person gave up in anger. The number does not see any difference.</p>
<p>This is why you should never look at the score alone. Take it as a doorbell. If it falls from 0.95 to 0.80, get up and go and look. But for looking you need the percentiles.</p>
<p>And think carefully about the T. With T = 0.5 seconds the day may have a score of 0.88 and with T = 2 seconds 0.99. Nothing about the system has changed. Anybody can make a score look nice by being generous with T. So write the T next to the number each time, and never change it without saying so.</p>
<p>You can calculate Apdex from the result of k6, but k6 does not print it by itself. If your company uses the score in another tool, you now know what is behind it.</p>
''', kw=['Apdex', 'satisfied', 'tolerating', 'frustrated', 'user satisfaction'])

K.lesson('curve', 'Throughput, latency and the knee', f'''
<h3>The motorway at half past five</h3>
<p>In the morning at five there are few cars on the motorway. Everybody drives at 120. At half past six there are three times as many, and everybody still drives at 120. The road now moves three times as many people per hour, and nobody has noticed anything. This is the good time.</p>
<p>At half past seven there are even more. Now somebody brakes because another one changes lanes, and the ones behind them brake too. You drive at 90, then at 70. More cars per hour hardly get through any more, it only becomes slower. This is the bend.</p>
<p>At eight everything is standing. There are more cars on the road than ever before, and fewer arrive than at half past six. So at a certain point more cars lead to less traffic. Each additional car makes it worse for everybody else.</p>
<h3>The same three stretches for a server</h3>
<p>If you increase the users in a test step by step and draw two curves, you see the motorway. The first curve is the throughput, how many requests are finished. It rises in a straight line at first, then it becomes flat like a roof, and in bad cases it falls again. The second is the response time. It is flat at first, then it bends upwards, and then it goes up steeply.</p>
<p>Both bend at the same point. This place is called the knee, because it looks like a bent leg. Below it you live comfortably. Above it you pay with waiting time for every additional visitor, and get nothing for it.</p>
{viz('k6queue', rate=95)}
<p>You know this kitchen. This time it begins at 95 orders per second, and it can do 100. Compare: at 90 the average wait was about 90 milliseconds. At 95 it is about 190. So five more orders per second, 5.5 per cent more, have doubled the waiting. Now set it to 98 and then to 99 and write down the waits. You will see how the curve goes up like a wall. And below, at 50 or 60 orders, almost nothing changes no matter what you do.</p>
<p>This shows you why it is so dangerous to run a system at 95 per cent. Everything still works, no error, everybody is pleased about how well the servers are being used. And then one morning 5 per cent more people come. This is why experienced people plan so that on a normal day the machines are 50 to 70 per cent busy. The rest is not waste. It is the hard shoulder of the motorway.</p>
{steps('Reading a load test like a doctor', [
    'Throughput rises with load: healthy.',
    'Throughput flattens but response time rises: you passed the knee, a resource is full.',
    'Throughput drops and errors appear: the system is overloaded.',
    'Compare with server CPU, memory, database and queue numbers to find which resource is full.'])}
<h3>The doctor&rsquo;s round</h3>
<p>Take these four points as a sequence of questions that you ask with every result. Is the throughput rising with the load? Then the patient is healthy. Is it standing still while the times are rising? Then you have passed the knee, and somewhere there is a resource that is full. Is it falling, and are there errors? Then the patient belongs in bed, and you should end the test.</p>
<p>And then the most important question: which resource is it? k6 can only tell you that there is a jam. It cannot see where the construction site is. So look at the servers at the same moment. If the processor is at 100 per cent, it is that. If it is at 20 per cent and everything is slow all the same, then the program is waiting for something else, usually for the database or for a lock. In practice the second case is more frequent than the first, and it surprises people every time. &ldquo;But the server has nothing to do!&rdquo; Exactly. It is standing in the traffic jam.</p>
''', kw=['knee', 'throughput vs latency', 'saturation', 'utilisation', 'bottleneck', 'queueing'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Most users are fast, a few are slow. The average mixes them up, so look at the slow ones too.</p>',
    '<p>p(50), p(90), p(95) and p(99), error rate and throughput, read together.</p>',
    '<p>SLIs, SLOs and error budgets turned into k6 thresholds, and the knee of the throughput curve.</p>',
    '<p>Histogram accuracy, percentile aggregation across machines (you cannot average percentiles), and coordinated omission in closed model tests.</p>')}
{deep('why you cannot average percentiles', '<p>Two servers each report p(95). Server A answered 9,000 requests with p(95) 100 ms. Server B answered 1,000 with p(95) 900 ms. The average of the two p(95) values is 500 ms, but the real p(95) of all 10,000 requests is close to 100 ms or a bit more, because B has far fewer requests. Combine the raw samples or histograms, never the percentiles themselves. Grafana Cloud k6 and Prometheus native histograms do this correctly.</p>')}
{challenge('numbers-p99', 'Ask for p(99) and guard it', 'Add p(99) to the trend stats and add a threshold that the 99th percentile of http_req_duration must be below 500 ms.', """
import http from 'k6/http';

export const options = {
  vus: 4,
  iterations: 40,
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", [('summaryTrendStats includes p(99)', "(r.options.summaryTrendStats || []).includes('p(99)')"), ('There is a p(99)<500 threshold on http_req_duration and it passed', "r.results.some(x => x.metric === 'http_req_duration' && x.expr.replace(/ /g, '') === 'p(99)<500' && x.ok)")], """
export const options = {
  vus: 4,
  iterations: 40,
  summaryTrendStats: ['avg', 'med', 'p(95)', 'p(99)', 'max'],
  thresholds: { http_req_duration: ['p(99)<500'] },
};""")}
<h3>A hint for the exercise</h3>
<p>In the exercise you are to change something about the columns or the limits in the result. Go back to the script in the lesson on trend numbers. There you see in which line the columns are chosen. Read the task sentence by sentence and tick off each part, since the check looks at each one separately.</p>
{grow('Look past the average.', 'Read percentiles and set SLOs.', 'Avoid the measurement traps.')}
<h3>A wrong belief</h3>
<p>&ldquo;The average is 200 milliseconds, so our users wait for 200 milliseconds.&rdquo; Think of the river. The average is the sign on the bank. If you want to know whether people drown, you have to ask where it is deepest. Get used to answering with two numbers when somebody asks you for the speed: &ldquo;Normally 120, and one in twenty waits for more than 900.&rdquo; With this sentence everybody understands at once that something has to be done. With &ldquo;on average 200&rdquo; everybody goes on drinking their coffee.</p>
''', kw=['coordinated omission', 'histograms', 'percentile aggregation', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the ten friends at the lift once more and calculate p(90) as k6 does it. There are 10 values, the places go from 0 to 9. 0.9 × 9 = 8.1. At place 8 is a 10, at place 9 is 300. So 10 + 0.1 × 290 = 39 seconds. It is a coincidence that this is the same as the average here. Now calculate p(95): 0.95 × 9 = 8.55, so 10 + 0.55 × 290 = 169.5. You see how quickly it changes if there are only ten values. That is why one needs many.</p>
<p>Then type the times of your own way to school or to work of the last ten days into the animation, in minutes. Which number would you give a friend who wants to come with you and must not be late? Certainly not the average. You would say, &ldquo;It usually takes 25 minutes, but plan for 40.&rdquo; You have been using percentiles your whole life.</p>
{recap([
    '<b>Average lies</b>: a few slow requests pull it up. Use p(90), p(95), p(99).',
    '<b>Trend stats</b>: avg, min, med, max, p(90), p(95) by default, more with summaryTrendStats.',
    '<b>SLI, SLO, SLA</b>: measure, goal, contract. An SLO becomes a k6 threshold. Error budget = 100 percent minus the SLO.',
    '<b>Apdex</b> = (satisfied + tolerating ÷ 2) ÷ total, with tolerating up to 4 times T.',
    '<b>The knee</b>: past it, more users add waiting, not throughput.'],
    'Foundations 2.2: modelling the workload with Little’s law.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'p(95) of 300 ms means', ['The average is 300 ms', '95 out of 100 requests took 300 ms or less', 'Only 95 requests ran', 'The slowest took 300 ms'], 1, 'Out of 100.', 'Only 5 in 100 were slower.')
K.quiz('e', 'Which statistic is the same as p(50)?', ['avg', 'med', 'max', 'min'], 1, 'The middle.', 'The median splits the sorted list in half.')
K.quiz('e', 'An SLO is', ['A contract with a penalty', 'An internal goal for a measured number', 'A type of server', 'A k6 module'], 1, 'Objective.', 'The SLA is the contract.')
K.quiz('m', 'Which option adds p(99) to the k6 summary?', ['thresholds', 'summaryTrendStats', 'stages', 'tags'], 1, 'Trend stats.', 'List the stats you want in the summary.')
K.quiz('m', 'Why is the average a poor goal for response time?', ['It is hard to compute', 'A few slow requests pull it up and it hides the slow tail', 'k6 does not print it', 'It is always zero'], 1, 'Think of the lift.', 'Percentiles show what most users felt and how bad the tail is.')
K.quiz('m', 'With an SLO of 99.9 percent success, the error budget is', ['9.9 percent', '0.1 percent', '1 percent', '99.9 percent'], 1, '100 minus the SLO.', '1 failure in 1,000 requests.')
K.quiz('m', 'In Apdex, a request between T and 4T counts as', ['Satisfied', 'Tolerating', 'Frustrated', 'Ignored'], 1, 'Half credit.', 'Faster than T is satisfied, slower than 4T frustrated.')
K.quiz('h', 'Past the knee of the throughput curve, adding users mostly adds', ['Throughput', 'Waiting time and later errors', 'Free capacity', 'Nothing at all'], 1, 'The queue.', 'A resource is full, so requests wait.')
K.quiz('h', 'Two servers report p(95) of 100 ms and 900 ms. The p(95) of all requests together is', ['Always 500 ms', 'Cannot be known from the two numbers alone. You need the raw samples or histograms.', 'Always 900 ms', 'Always 100 ms'], 1, 'Different request counts.', 'Never average percentiles.')
K.quiz('h', 'Coordinated omission means', ['k6 omits checks', 'A slow system makes a closed model test send fewer requests, so the slowness is under measured', 'Two VUs share a cookie', 'Tags are dropped'], 1, 'The test waits with the system.', 'Open model executors avoid it.')
K.quiz('x', 'Interview: a manager says the average response time is 200 ms so all is fine. What do you check?', ['Nothing', 'p(95) and p(99), the error rate, and whether throughput reached the target, because the average can hide a slow tail', 'Only CPU', 'Only the max'], 1, 'The tail.', 'Ask what share of users had a bad time.')

K.calc('e', 'Nine waits of 10 s and one wait of 300 s. What is the average wait in seconds?', '39', 'Sum over count.', ['9 × 10 = 90.', '90 + 300 = 390.', eq('390 ÷ 10 = 39 s')], check=39)
K.calc('e', 'An SLO is 99.5 percent success. What is the error budget in percent?', '0.5', '100 minus the SLO.', ['100 − 99.5.', '= 0.5.', eq('0.5 percent')], check=0.5)
K.calc('m', 'Apdex with 800 satisfied, 150 tolerating and 50 frustrated requests. Give 3 decimals.', '0.875', 'Half credit for tolerating.', ['150 ÷ 2 = 75.', '800 + 75 = 875.', eq('875 ÷ 1000 = 0.875')], check=0.875)
K.calc('m', 'A month has 2,000,000 requests and the SLO is 99.9 percent success. How many failures does the error budget allow?', '2000', 'Budget times requests.', ['Budget 0.1 percent = 0.001.', '2,000,000 × 0.001.', eq('2,000 failures')], check=2000)
K.calc('h', 'Sorted times (ms): 10, 20, 30, 40, 50. Using k6’s rule, what is p(90)? Position = 0.9 × (n − 1).', '46', 'Interpolate.', ['Position 0.9 × 4 = 3.6.', 'Between index 3 (40) and 4 (50), 0.6 of the way.', eq('40 + 0.6 × 10 = 46 ms')], check=46)
K.calc('h', 'With Apdex T = 400 ms, what is the slowest time in ms that still counts as tolerating?', '1600', 'Four times T.', ['Tolerating ends at 4T.', '4 × 400.', eq('1,600 ms')], check=1600)

K.must('Percentiles', 'p(N) is the time N percent of requests beat. Use p(90), p(95), p(99), not the average, for goals.')
K.must('Trend stats', 'k6 prints avg, min, med, max, p(90), p(95). Add more with summaryTrendStats.')
K.must('SLI, SLO, SLA', 'Measure, internal goal, customer contract. A k6 threshold is an SLO in code. Error budget = 100 percent minus the SLO.')
K.must('Apdex', '(satisfied + tolerating ÷ 2) ÷ total. Satisfied under T, tolerating up to 4T, frustrated above.')
K.must('The knee', 'Throughput grows with load until a resource is full. After the knee, extra load only adds waiting and errors.')

T = K.topic(
    slug='k6-numbers', topic='k6-numbers', step=(2, 'Numbers and models', 'k6-f2', 'Percentiles, goals, workload models and the tools.', 'Beginner'),
    title='The numbers that matter: percentiles, SLOs and the knee', short='Percentiles and SLOs', badge='2.1', minutes=45,
    lead='Why the average lies, how k6 works out percentiles, how SLIs, SLOs and error budgets become thresholds, the Apdex score, and the knee where a system starts to struggle.',
    desc='percentiles, p(95), p(99), median, average, summaryTrendStats, SLI, SLO, SLA, error budget, Apdex, knee, throughput, coordinated omission',
    summary='Percentiles, trend stats, SLOs and error budgets, Apdex and the throughput knee.',
    keywords=['percentile', 'p(95)', 'SLO', 'Apdex', 'error budget'],
    recap='<p>Judge speed by percentiles, turn business goals into SLOs and thresholds, and watch for the knee where more load only adds waiting.</p>',
    added='2026-12-03')
