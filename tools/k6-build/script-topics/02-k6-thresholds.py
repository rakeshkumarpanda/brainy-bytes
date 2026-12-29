# Scripting 5.2: thresholds. Facts from the Grafana k6 documentation (using-k6/thresholds: syntax
# aggregation_method operator value, aggregation methods per metric type, thresholds on tags and on group_duration,
# abortOnFail and delayAbortEval, cloud runs evaluate thresholds every 60 seconds, exit code 99), and the k6 v2.1
# release notes (invalid percentile values are rejected), checked December 2026. All runs are real k6 v2.4.0 runs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('what', 'Thresholds turn numbers into pass or fail', f'''
<h3>The mark and the pass mark</h3>
<p>A girl comes home from school and says, &ldquo;I got 54 points in mathematics.&rdquo; The father does not know whether he should be happy or comfort her. 54 out of what? What is needed to pass? What did the others get? She says, &ldquo;You need 50.&rdquo; Now he smiles.</p>
<p>The number alone was no message. It only became one when a line was put next to it. Above it is good, below it is not. Whoever draws this line has to do so before the exam. If the teacher first looked at the marks and then decided where the line is, everybody would always pass.</p>
<p>A load test without a line is a girl with 54 points. &ldquo;The 95th percentile was 240 milliseconds.&rdquo; And now? Ten people sit in a room and look at the number. One says, &ldquo;That is really good.&rdquo; Another says, &ldquo;It was 180 last month.&rdquo; A third looks out of the window. After an hour they decide to observe the matter further.</p>
<h3>Drawing the line beforehand</h3>
<p>In k6 the line is called a threshold. It is written in the script, in the options, before the test even starts. At the end k6 compares by itself and says yes or no. Nobody has to interpret anything, nobody has to have an opinion. And the answer is given in such a way that even a machine understands it: with the exit code 99 if a line has been missed.</p>
{fx('Threshold expression', eq('aggregation operator value'), 'For example p(95) &lt; 200: the 95th percentile must be below 200 ms. Spaces around the operator are allowed.', key=True)}
<p>A line has three parts. First, what is measured: here the 95th percentile. Then the direction: less than. Then the number: 200. Read it aloud, &ldquo;95 out of 100 requests have to be faster than 200 milliseconds.&rdquo; If you cannot say the sentence aloud in such a way that somebody without any technical knowledge understands it, it is not a good line yet.</p>
{viz('k6thresh')}
<h3>Follow the judge at work</h3>
<p>In the animation there are 20 response times and one rule. First the times are sorted, then p(95) is worked out. It is 279. Then the comparison: is 279 less than 200? No. Not passed.</p>
<p>Look at the times. 18 out of 20 were around 100, only two were slow, 640 and 260. Two are enough, since two out of 20 is 10 per cent, and only 5 were allowed. Now take the second suggestion, the median. It is about 104, and the test has been passed. The third, p(90), is 143, passed as well. So the same 20 measurements are good or bad depending on where you look.</p>
<p>This is not a trick, and it is a great responsibility. With the choice of the line you decide whose pain counts. With the median you are saying, &ldquo;I am interested in the normal visitor.&rdquo; With p(95) you are saying, &ldquo;I am also interested in the one out of twenty who has bad luck.&rdquo;</p>
{k6('thr-first', 'Two thresholds that pass', """
import http from 'k6/http';

export const options = {
  vus: 3,
  duration: '3s',
  thresholds: {
    http_req_duration: ['p(95)<200'],          ## 95 percent of requests under 200 ms
    http_req_failed: ['rate<0.01'],            ## fewer than 1 percent of requests failed
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", cut='summary', expect="✓ 'p(95)<200'")}
<h3>The first two lines you should always have</h3>
<p>The script has two rules, and they belong together in every test that you will ever write. The first is about speed, p(95) under 200. The second is about errors, fewer than 1 per cent. In the result there are two ticks and behind them what it really was: 9.16 milliseconds and 0.00 per cent.</p>
<p>Why always both? Think of a restaurant that throws out every guest immediately. Nobody waits for even a minute. The speed rule would be delighted. Only the second rule notices that nobody has eaten.</p>
<p>The position in the report is no coincidence either. The rules are at the very top. If there are only ticks there, you may stop reading if you are in a hurry. If there is a cross, you know where to go on reading.</p>
''', kw=['thresholds', 'pass fail criteria', 'SLO', 'p(95)<200', 'rate<0.01', 'exit code 99'])

K.lesson('agg', 'What you can measure in a threshold', f'''
<h3>The right ruler for each thing</h3>
<p>You measure the length of a table with a ruler and its weight with scales. Nobody asks how many kilograms long it is. If somebody did, you would not answer with a number but with a puzzled look.</p>
<p>k6 has four kinds of measurements, and for each there are certain rulers. A response time is a long list of values. From it you can work out an average, a median, a percentile. For &ldquo;failed or not&rdquo; there are only yes and no. From these you can calculate a share. For the number of requests there is only one thing, counting. And for &ldquo;how many users are there just now&rdquo; there is a current value, as on a fuel gauge.</p>
{table(['Metric type', 'Allowed in thresholds', 'Example metric', 'Example threshold'], [
    ['Trend', '<code>avg</code>, <code>min</code>, <code>max</code>, <code>med</code>, <code>p(N)</code>', 'http_req_duration', '<code>p(99)&lt;500</code>'],
    ['Rate', '<code>rate</code>', 'http_req_failed, checks', '<code>rate&lt;0.01</code>'],
    ['Counter', '<code>count</code>, <code>rate</code> (per second)', 'http_reqs, iterations', '<code>rate&gt;100</code>'],
    ['Gauge', '<code>value</code>', 'vus', '<code>value&lt;=50</code>']])}
<p>If you mix them up, k6 looks puzzled and does not start. <code>p(95)</code> of http_req_failed, the 95th percentile of yes and no, does not exist. The error message comes at once, before the first request. This is friendly. It would be worse if it calculated for an hour and then said it.</p>
<p>Read the third line in the table carefully, since there is a small trap in it. The word rate occurs twice and means two different things. For the errors, rate is a share between 0 and 1. 0.01 is one per cent. For the number of requests, rate is how many per second. 100 is a hundred per second. If you write <code>http_req_failed: ['rate&lt;1']</code> and mean one per cent, then you have allowed everything up to 100 per cent. This rule can never go red. It is an exam with a pass mark of zero.</p>
{k6('thr-many', 'Several rules: three fail, one passes', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  vus: 4,
  duration: '4s',
  thresholds: {
    http_req_duration: ['p(95)<300', 'avg<200', 'max<400'],   ## a list: every rule must pass
    http_reqs: ['rate>10'],                                   ## at least 10 requests per second
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=350');          ## each answer takes about 350 ms
  sleep(0.1);
}
""", fail=True, exit=99, cut='summary', expect="✓ 'max<400'")}
<h3>Three crosses and one tick</h3>
<p>This script is built in such a way that it fails, and it is worth understanding each line of the result.</p>
<p>Each answer takes about 350 milliseconds. The first rule wants p(95) under 300, and it was 352. Cross. The second wants an average below 200, and it was 351. Cross. The third says the slowest must be under 400, and it was 352. Tick. So nobody waited for very long, but everybody waited for too long.</p>
<p>The fourth is about the amount. At least 10 per second were wanted, and it was 8.85. Cross. Could we have known this beforehand? One round takes 350 for the answer and 100 for the pause, together 450 milliseconds. One user manages 1,000 ÷ 450 = 2.2 per second. Four users 8.9. So this rule could not have been met with four users at all, no matter how well the server had been working. The answers would have had to come in 300.</p>
<p>This is an important lesson about rules on throughput. They do not only judge the server. They also judge your own script. If such a rule goes red, first calculate whether your users were able to make so many requests at all.</p>
<h3>All together or not at all</h3>
<p>If there are several rules for one metric, all of them have to be met. It is like at the airport: ticket, passport, luggage. Two out of three is not good enough. And k6 shows you all of them and does not stop at the first that failed. So you see at once whether it is only one thing or a general problem.</p>
{note('Read the THRESHOLDS block at the top of the summary first. Each rule shows a tick or a cross and the real value next to it, so you can see by how much it missed.', 'tip')}
''', kw=['aggregation methods', 'avg', 'med', 'p(N)', 'rate', 'count', 'value', 'multiple thresholds'])

K.lesson('tags', 'Thresholds for one endpoint or one step', f'''
<h3>Different rules for different rooms</h3>
<p>In a house there are different temperatures. In the bathroom one wants 24 degrees, in the bedroom 17, in the cellar it does not matter. If somebody says, &ldquo;The house has an average of 20 degrees,&rdquo; then this can mean that the bathroom is freezing and the bedroom is a sauna. A single thermostat in the hall helps nobody.</p>
<p>A website has rooms too. The menu has to appear at once, since otherwise people leave. A yearly report may take two seconds. Whoever orders it knows that something is being calculated. If you put both into one pot and demand &ldquo;95 per cent under 300&rdquo;, then either the report is always too slow, or it gets lost among all the quick menus and nobody notices that it now takes 20 seconds.</p>
<h3>Sticking on labels</h3>
<p>So you put a label on each request that says which room it belongs to. This is a tag. And with the rule you write in curly brackets which room it applies to.</p>
{k6('thr-tags', 'A tight rule for the menu, a looser one for the slow report', """
import http from 'k6/http';
import { group } from 'k6';

export const options = {
  vus: 2,
  duration: '3s',
  thresholds: {
    'http_req_duration{page:menu}': ['p(95)<100'],              ## only requests tagged page=menu
    'http_req_duration{page:report}': ['p(95)<700'],            ## only requests tagged page=report
    'group_duration{group:::checkout}': ['avg<1000'],           ## the whole checkout group
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu', { tags: { page: 'menu' } });
  group('checkout', () => {
    http.get('http://localhost:3333/api/slow?ms=500', { tags: { page: 'report' } });
  });
}
""", cut='summary', expect='page:report')}
<p>Look at the first rule: &rsquo;http_req_duration{{page:menu}}&rsquo;. This means, &ldquo;the response time, but only of the requests with the label page = menu&rdquo;. 100 milliseconds are allowed there. For the report it is 700. The quotation marks round it are necessary because of the brackets. If you forget them, the script does not start.</p>
<p>In the result you see how useful this is. The average of all requests is 254.72 milliseconds. Is there any request that took 254? Not one. The menus took 8.57 and the reports 500.86. The overall average is again the sign on the river. Only when you separate the rooms do you see something true. k6 prints these separate lines by itself as soon as there is a rule for them, indented, with the label in brackets.</p>
<p>There is a small trick in this. If you only want to see the numbers of one room and do not have a rule yet, write one that is always true, for example &rsquo;max>=0&rsquo;. Then the line appears.</p>
<h3>A rule for an entire journey</h3>
<p>The third rule is about something else. A visitor does not experience single requests. He experiences, &ldquo;I paid, and it took a long time.&rdquo; Paying may consist of five requests. You can bundle these in a group, here called checkout, and k6 measures how long the group took from the first to the last.</p>
<p>The name in the rule looks like a typing error: group:::checkout, with three colons. The first belongs to the label, and the other two are the separator between groups, since groups may lie inside each other. Copy it exactly as it is. It is one of the few places in k6 where everybody has to look it up again each time.</p>
<p>A word of caution about groups: if you put a pause in the middle of a group, it counts as well. If somebody thinks for 5 seconds between basket and payment, then the group takes 5 seconds longer, and this has nothing to do with the server.</p>
<h3>How many labels are sensible</h3>
<p>As many as there are rooms, and not as many as there are guests. If you put the number of the order on the label, there are 100,000 labels with one measurement each. You already know this problem from the chapter on requests. Labels are for kinds, &ldquo;menu&rdquo;, &ldquo;search&rdquo;, &ldquo;payment&rdquo;, and never for individual things.</p>
{note('A tagged threshold also makes the summary print a line for that sub metric, which is a handy trick: add a threshold such as p(95)&gt;=0 just to see one endpoint separately.', 'tip')}
''', kw=['tagged thresholds', 'sub metric', 'http_req_duration{page:menu}', 'group_duration', 'per endpoint SLO'])

K.lesson('abort', 'Stop early with abortOnFail', f'''
<h3>The cook who tastes in time</h3>
<p>A cook is making soup for 200 people. After ten minutes she tastes it. It is far too salty, she took the wrong measuring spoon. Now she could say, &ldquo;The recipe says 90 minutes, so I will cook it for 80 minutes more and then decide.&rdquo; Nobody would do that. She pours it away and begins again. This saves 80 minutes and a lot of gas.</p>
<p>With load tests many people do exactly this. The test is planned for two hours. After three minutes nearly every request fails. It goes on running for another 117 minutes, since that is what it says in the plan. In this time it keeps the test server busy, on which three other teams wanted to work. And in the end it says what everybody could have seen after three minutes.</p>
<p>With abortOnFail k6 becomes a cook who tastes.</p>
{k6('thr-abort', 'Stop the test as soon as p(95) goes above 300 ms', """
import http from 'k6/http';

export const options = {
  vus: 10,
  duration: '30s',                                             ## planned for 30 seconds
  thresholds: {
    http_req_duration: [{
      threshold: 'p(95)<300',
      abortOnFail: true,                                       ## stop the whole test when this fails
      delayAbortEval: '2s',                                    ## but not during the first two seconds
    }],
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=400');           ## every answer is too slow
}
""", fail=True, exit=99, cut='summary', expect='p(95)<300')}
<h3>Reading the longer form of a rule</h3>
<p>Until now a rule was one short text. Here it is an object with three entries. The first is the rule itself. The second says, &ldquo;If it is broken, stop everything.&rdquo; The third says, &ldquo;But do not judge in the first two seconds.&rdquo;</p>
<p>Why this grace period? At the beginning everything is slower. The lines have to be opened, the caches are empty, the program warms up. If you judge after 100 milliseconds, you have three measurements, and one unlucky one is enough. In a restaurant you do not judge the kitchen by how long the first guest waits at opening time. In a real test take at least the ramp up time, so rather minutes than seconds.</p>
<p>In the output you see &ldquo;stopping test prematurely&rdquo;, and the test ended after about 4 seconds instead of 30. In this time 90 requests were finished. 10 users divided by 0.4 seconds is 25 per second, and 4 seconds make 100. The missing 10 are the ones that were still under way when the whistle blew.</p>
<h3>Why 4 seconds and not 2</h3>
<p>The grace period was 2 seconds, and the end came after 4. k6 does not judge after every single request. It looks every few seconds. In the cloud of Grafana it only looks once a minute. So abortOnFail is not an emergency brake that stops within a thousandth of a second. If a system is really in danger, for example because real customers are using it at the same time, somebody has to be sitting there with a finger on Ctrl+C.</p>
<h3>For which rules it is a good idea</h3>
<p>Use it for things that make everything else pointless. A high share of errors, for example <code>http_req_failed: rate&lt;0.2</code>. If every fifth request goes wrong, the rest of the test is no longer worth anything. And for breakpoint tests, in which you increase until it breaks. There you want to stop exactly when it begins.</p>
<p>Do not use it for your ordinary goal. If p(95) is a little above 300, you want to see the test to the end all the same. Perhaps it only took a while to warm up. Perhaps you would like to know whether it becomes worse or stays as it is. For this there are two rules with two numbers: a yellow one that only judges at the end, and a red one far above it that stops.</p>
''', kw=['abortOnFail', 'delayAbortEval', 'stop test early', 'threshold evaluation interval'])

K.lesson('slo', 'Writing good thresholds', f'''
<h3>Setting the bar in the high jump</h3>
<p>A trainer has a new group. He puts the bar at two metres. Nobody gets over it, everybody is frustrated, and after two weeks they stop coming. The next trainer puts it at 50 centimetres. Everybody gets over it, everybody laughs, and after a year nobody jumps any higher than on the first day. The third first watches how high they jump. Most manage 1.10. He puts the bar at 1.15. A few weeks later at 1.20.</p>
<p>With thresholds you can make the same two mistakes. Set too strictly, everything is always red, and people learn to look away. Set too loosely, everything is always green, and nobody notices when it becomes twice as slow.</p>
<h3>How to find the height</h3>
<p>There are two places from which a good number comes, and you need both.</p>
<p>The first is what people need. What did you promise your customers? What do they put up with? If they leave after three seconds, then 2.9 is not a goal, it is a disaster with a delay. This number comes from a conversation and not from a computer.</p>
<p>The second is what you manage today. Run the test three times on a quiet day and write down p(95). Let us say 180, 195, 188. Put the line a little above it, at 250 perhaps. If something makes the page a third slower tomorrow, it goes red. If you put it at 2,000 because that is what was promised to the customers, the page could become ten times slower without anybody noticing, and only on the day on which it reaches 2,000 would the bell ring. By then a hundred small changes have been made, and nobody knows which of them it was.</p>
<p>So the promise is the wall, and the line in the test should be well in front of it. And if the system gets better, raise the bar.</p>
{table(['Goal in plain words', 'Threshold'], [
    ['95 percent of all requests under 300 ms', "<code>http_req_duration: ['p(95)&lt;300']</code>"],
    ['Fewer than 1 in 100 requests fail', "<code>http_req_failed: ['rate&lt;0.01']</code>"],
    ['At least 99 percent of checks pass', "<code>checks: ['rate&gt;0.99']</code>"],
    ['Login is fast for 99 percent of users', "<code>'http_req_duration{name:login}': ['p(99)&lt;800']</code>"],
    ['The whole checkout journey on average under 2 s', "<code>'group_duration{group:::checkout}': ['avg&lt;2000']</code>"],
    ['The system serves at least 50 orders per second', "<code>orders_placed: ['rate&gt;50']</code> (a custom Counter, next chapter)"]])}
<h3>Reading the table backwards</h3>
<p>Cover the right column with your hand and try to write each rule yourself. The sentence on the left is what somebody from the business would say. The rule on the right is the same sentence for k6. This translating is what this lesson is about. If the business cannot say a sentence of this kind, then there is no goal yet, and no tool can help with this.</p>
<p>Notice that the six rules look at different things: speed, errors, content, one important page, a whole journey, the amount. Not every test needs all six. But a test that only looks at one of them is like a doctor who only ever takes your temperature.</p>
{steps('Common mistakes', [
    'Only an average: a few very slow users hide behind it. Add p(95) or p(99).',
    'No error threshold: a fast stream of 500 errors passes a time threshold easily.',
    'Thresholds on a smoke test with 1 VU copied to a stress test: the same numbers mean different things under load.',
    'A typo in the metric name: k6 v2 stops with an error for unknown metrics, so read the message, do not delete the threshold.',
    'Running with --no-thresholds in CI and forgetting it there.'])}
<h3>Which of the five mistakes is the most expensive</h3>
<p>Probably the second. Under heavy load a server often begins to refuse. &ldquo;503, too busy.&rdquo; It can say this in 2 milliseconds, much more quickly than it can cook a dish. So the more errors, the better the average time becomes. There are reports in which p(95) improved wonderfully under overload, and everybody congratulated each other. If there is no rule for the errors, this can happen to you too.</p>
<p>And the fourth is the one with the greatest temptation. It is five in the afternoon, the release has to go out, and a rule is red because of a typing error in the name. Somebody deletes the rule so that it becomes green. It is never put back. Get used to repairing a red rule or changing it openly, with a reason in the note next to it. Never remove it quietly.</p>
''', kw=['good thresholds', 'SLO thresholds', 'baseline', 'common mistakes', 'percentiles not averages'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Add p(95) on http_req_duration and rate on http_req_failed.</p>',
    '<p>Use several rules per metric, read the THRESHOLDS block, know the aggregation methods per metric type.</p>',
    '<p>Write tagged and group thresholds per endpoint, use abortOnFail with delayAbortEval, derive limits from SLOs.</p>',
    '<p>Keep thresholds in version control next to SLOs, alert in Grafana on the same rules, and review them every release.</p>')}
{challenge('thr-ch', 'Protect the login', 'Add thresholds so that requests tagged name:login have p(95) under 200 ms, no more than 1 percent of all requests fail, and the test stops early if login p(95) goes above 200 ms after 1 second.', """
import http from 'k6/http';

export const options = {
  vus: 3,
  duration: '4s',
  // thresholds here
};

export default function () {
  http.post('http://localhost:3333/api/login', JSON.stringify({ username: 'fatima', password: 'pass123' }),
    { headers: { 'Content-Type': 'application/json' }, tags: { name: 'login' } });
  http.get('http://localhost:3333/api/menu');
}
""", [('A threshold on http_req_duration{name:login}', "Object.keys(r.options.thresholds || {}).some(k => k.replace(/\\s/g, '') === 'http_req_duration{name:login}')"), ('A threshold on http_req_failed', "!!(r.options.thresholds && r.options.thresholds.http_req_failed)"), ('abortOnFail is used', "src.includes('abortOnFail')"), ('All thresholds passed', 'r.results.length >= 2 && r.results.every(x => x.ok)')], """
export const options = {
  vus: 3,
  duration: '4s',
  thresholds: {
    'http_req_duration{name:login}': [{ threshold: 'p(95)<200', abortOnFail: true, delayAbortEval: '1s' }],
    http_req_failed: ['rate<0.01'],
  },
};""")}
<h3>A hint for the exercise</h3>
<p>First run the script without rules and read the numbers. Then write the rule so that it fits what the task demands, and run it again. If k6 does not start at all, read the message from the beginning. It is almost always one of three things: a missing quotation mark, a wrong ruler for this kind of metric, or a name that does not exist.</p>
{grow('Add pass marks.', 'Target endpoints and stop early.', 'Turn SLOs into living thresholds.')}
<h3>A wrong belief</h3>
<p>&ldquo;All thresholds are green, so we are fast enough.&rdquo; You only know that you are over the bar that you yourself have set up. How high it was hanging is not in the tick. So whenever you show somebody a green report, show them the rules as well. &ldquo;Green, with 95 per cent under 300 milliseconds at 200 users.&rdquo; If you leave out the second half of the sentence, you are the girl with the 54 points, only this time with a smile.</p>
''', kw=['beginner to expert', 'challenge', 'login threshold'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write three rules for a place that you know, a bakery, a doctor&rsquo;s practice or a bus line. One about speed, one about errors, one about the amount. Each has to have the three parts: what is measured, the direction, the number. For the bus for example: 95 out of 100 buses arrive less than 5 minutes late, fewer than 1 in 200 does not come at all, at least 6 per hour.</p>
<p>Then type ten of your own times into the animation, and try out three different rules on them. Find one that is just met and one that is just missed. Then change a single one of the ten times, the slowest, and see which of the rules notices.</p>
{recap([
    '<b>Syntax</b>: thresholds: { metric: [&#39;aggregation operator value&#39;] }. Any failure gives exit code 99.',
    '<b>Aggregations</b>: Trend avg, min, max, med, p(N). Rate rate. Counter count and rate. Gauge value.',
    '<b>Targeted</b>: &#39;http_req_duration{page:menu}&#39; for a tag, &#39;group_duration{group:::checkout}&#39; for a group.',
    '<b>Stop early</b>: { threshold, abortOnFail: true, delayAbortEval: &#39;10s&#39; }. Cloud evaluates every 60 s.',
    '<b>Good sets</b> combine a percentile time, an error rate and a checks rate, taken from agreed SLOs.'],
    'Metrics, data and auth 6.1: built in and custom metrics, tags and groups.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which exit code means a threshold failed?', ['0', '1', '99', '107'], 2, 'Two nines.', 'CI marks the step failed.')
K.quiz('e', 'What does p(95)&lt;200 mean?', ['The average is under 200 ms', '95 percent of requests finished under 200 ms', '95 requests were under 200 ms', 'Under 95 ms'], 1, 'A percentile.', 'The slowest 5 percent may be above.')
K.quiz('e', 'Which threshold limits failed requests to under 1 percent?', ["http_req_failed: ['rate<0.01']", "http_reqs: ['count<1']", "checks: ['rate<0.01']", "http_req_failed: ['p(99)<1']"], 0, 'A Rate.', 'http_req_failed is a Rate metric.')
K.quiz('m', 'Which aggregations are allowed on a Trend?', ['rate only', 'count and rate', 'avg, min, max, med and p(N)', 'value only'], 2, 'Times.', 'Rates use rate, counters count and rate.')
K.quiz('m', 'How do you put a threshold on requests tagged page=menu?', ["'http_req_duration{page:menu}': [...]", "http_req_duration.menu: [...]", "page_menu: [...]", 'It is not possible'], 0, 'Curly brackets.', 'This creates a sub metric.')
K.quiz('m', 'What does abortOnFail: true do?', ['Ignores the threshold', 'Stops the whole test as soon as the threshold fails', 'Retries the request', 'Fails only that VU'], 1, 'Stop early.', 'Pair it with delayAbortEval.')
K.quiz('m', 'How is a group threshold written?', ["'group_duration{group:::checkout}'", "'checkout_duration'", "'group{checkout}'", "'duration:checkout'"], 0, 'Three colons.', 'Groups are nested with :: in their path.')
K.quiz('h', 'Why use delayAbortEval?', ['To slow the test', 'To let enough samples arrive before judging, so a noisy start does not abort the run', 'To delay setup', 'To retry'], 1, 'Warm up.', 'Early percentiles jump around.')
K.quiz('h', 'How often are thresholds evaluated in Grafana Cloud k6?', ['Every second', 'Every 10 seconds', 'Every 60 seconds', 'Only at the end'], 2, 'One minute.', 'So abortOnFail can be up to a minute late there.')
K.quiz('h', 'A test passes avg&lt;200 but users complain. Why?', ['k6 is wrong', 'The average hides a slow tail, add p(95) or p(99)', 'Users are wrong', 'The test was too long'], 1, 'Percentiles.', 'Foundations 2.1 showed why.')
K.quiz('x', 'Interview: how do you decide threshold values for a new service?', ['Pick round numbers', 'Start from SLOs agreed with the business, measure a baseline, set limits slightly above it, and include latency percentiles, error rate and checks', 'Use the defaults', 'Copy another team'], 1, 'Promises plus data.', 'Review them as the system changes.')

K.calc('e', '1,000 requests, 7 failed. What is http_req_failed as a rate?', '0.007', 'Divide.', ['7 ÷ 1000.', '= 0.007.', eq('0.007 = 0.7%')], check=0.007)
K.calc('e', 'With rate&lt;0.01 and 2,000 requests, what is the most failures allowed? Give the largest whole number.', '19', 'Rate must stay below 0.01.', ['0.01 × 2000 = 20.', '20 would be exactly 0.01, not below.', eq('19 failures')], check=19)
K.calc('m', 'A test made 1,500 requests in 60 s. Does http_reqs rate&gt;20 pass? Give the rate.', '25', 'Requests ÷ seconds.', ['1500 ÷ 60.', '= 25 per second.', eq('25 &gt; 20, passes')], check=25)
K.calc('m', 'Sorted times have 20 values, p(95) uses linear interpolation. At which position (counting from 0) does it sit? Give 2 decimals.', '18.05', '0.95 × (n − 1).', ['n − 1 = 19.', '0.95 × 19.', eq('18.05')], check=18.05)
K.calc('h', 'abortOnFail with delayAbortEval 10s, and the run is planned for 30 minutes. If it fails at 12 s, what percent of the planned time is saved? Give 1 decimal.', '99.3', 'Saved ÷ planned.', ['30 min = 1800 s.', 'Saved 1800 − 12 = 1788 s.', eq('1788 ÷ 1800 ≈ 99.3%')], check=1788 / 18, tol=0.05)
K.calc('h', 'Baseline p(95) is 160 ms. You set the threshold 25 percent above it. What is the limit in ms?', '200', 'Multiply by 1.25.', ['160 × 1.25.', '= 200.', eq('p(95)&lt;200')], check=200)

K.must('Syntax', "thresholds: { http_req_duration: ['p(95)<200'], http_req_failed: ['rate<0.01'] }. A failure gives exit 99.")
K.must('Aggregations', 'Trend: avg min max med p(N). Rate: rate. Counter: count, rate. Gauge: value.')
K.must('Targeted thresholds', "'http_req_duration{page:menu}' for a tag, 'group_duration{group:::checkout}' for a group.")
K.must('Abort early', "{ threshold: 'p(95)<300', abortOnFail: true, delayAbortEval: '10s' }. Cloud evaluates every 60 s.")
K.must('Good thresholds', 'From SLOs and a baseline. Combine percentile latency, error rate and checks rate.')

T = K.topic(
    slug='k6-thresholds', topic='k6-thresholds', step=(5, 'Checks and thresholds', 'k6-s5', 'Prove answers are correct and turn numbers into pass or fail.', 'Intermediate'),
    title='Thresholds: pass or fail rules', short='Thresholds', badge='5.2', minutes=45,
    lead='Turn the numbers of a test into pass or fail with thresholds: the expression syntax, what each metric type allows, thresholds for one tag or one group, stopping early with abortOnFail, and how to choose good values from SLOs.',
    desc='k6 thresholds, p(95), http_req_failed rate, aggregation methods, tagged thresholds, group_duration threshold, abortOnFail, delayAbortEval, exit code 99, SLO',
    summary='Thresholds as pass or fail rules, targeted thresholds and early abort.',
    keywords=['thresholds', 'abortOnFail', 'SLO', 'exit code 99', 'tagged thresholds'],
    recap='<p>Thresholds compare the results with your pass marks and make k6 exit with 99 when any of them fails, which lets CI stop a slow release.</p>',
    added='2026-12-03')
