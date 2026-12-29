# Foundations 1.2: the six test types. Checked against the Grafana k6 docs, testing-guides/test-types (smoke: 2 to 20
# VUs, 30 seconds to 3 minutes, more than 5 VUs is a mini load test; load and stress: 5 to 60 minutes, ramp up 5 to 15
# percent of the test, plateau at least five times the ramp up; soak: typical 3, 4, 8, 12, 24, 48 to 72 hours; spike:
# no or a very short plateau; breakpoint: ramping-arrival-rate recommended, turn off cloud elasticity), December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('family', 'One system, six questions', f'''
<h3>One bridge, six engineers</h3>
<p>A town has built a new bridge over the river. It is finished, the paint is dry, and tomorrow it is to be opened. Six engineers are standing in front of it, and each has a different question.</p>
<p>The first says, &ldquo;Let me drive across with my small car.&rdquo; He only wants to know whether it holds at all and whether nobody has forgotten a plank. The second says, &ldquo;Let us send as many cars across as on a normal Tuesday at five o&rsquo;clock.&rdquo; The third: &ldquo;Tuesday is not enough. In summer, when everybody is going to the lake, it is nearly twice as many.&rdquo; The fourth thinks of something different. &ldquo;On the other side is the stadium. When the final whistle blows, 20,000 people want to go home at the same moment.&rdquo; The fifth does not want more cars, only more time. &ldquo;Let the normal traffic run across for three days without a break. I want to see whether a screw works loose.&rdquo; And the sixth says what the others do not dare to say. &ldquo;I want to know at which weight it breaks.&rdquo;</p>
<p>All six are testing the same bridge. All of them do the same thing, they send cars across. The only difference is how many come, how quickly they come, and for how long. And each finds out something that the other five could never find. The engineer with the small car will never notice that the bridge begins to swing with 200 lorries. The one with the stadium will never notice the screw.</p>
<h3>The same six questions for software</h3>
<p>If you replace the bridge with a website and the cars with virtual users, you have the six kinds of performance test. They have names: smoke, average load, stress, spike, soak and breakpoint.</p>
<p>And here is the good news. In k6 you do not have to write six programs. The script says what one visitor does: open the menu, look at a dish, pay. That stays the same in all six cases. You only change the options at the top, that is how many come and how fast. This is like the engineers, who all use the same cars.</p>
{table(['Test type', 'Question it answers', 'Load', 'Typical length'], [
    ['Smoke', 'Does the script and the system work at all?', '2 to 5 VUs', '30 s to 3 min'],
    ['Average load', 'Is it fast enough on a normal busy day?', 'Normal busy hour', '5 to 60 min'],
    ['Stress', 'What happens above the normal peak?', 'Above average, often 1.5 to 2 times', '5 to 60 min'],
    ['Spike', 'Do we survive a sudden rush?', 'Very high, reached in seconds', 'A few minutes'],
    ['Soak', 'Does it stay healthy for hours?', 'Average', 'Hours, sometimes days'],
    ['Breakpoint', 'Where is the ceiling?', 'Keeps rising until it breaks', 'Until failure']])}
<p>Read the second column of the table aloud, and only that one. These are six questions, and if you know which one you have, you also know which test you need. Many teams do it the other way round. They say, &ldquo;We need a stress test,&rdquo; and after it they do not know what they have actually learned. Begin with the question.</p>
{viz('k6types')}
<h3>Seeing the shapes</h3>
<p>In the animation you choose a kind of test, and it draws the load from left to right. The time goes to the right, and the number of users upwards. With the average load test it looks like a table: a gentle slope up to 200, a long flat top, a slope down again. With the spike it is a needle. With the breakpoint test there is no top at all. The line climbs and climbs, and the test ends where something breaks.</p>
<p>Go through all six and draw each on a sheet of paper from memory. Six small sketches side by side. This takes two minutes, and after that you will recognise in every meeting what somebody means, even if they use the wrong word for it. Names for these tests are used a little differently everywhere. The shape is never misunderstood.</p>
<p>Then change the number of users on a normal day from 200 to something from your own life, the number of pupils at your school for example. You will see that all the other shapes adapt, because they are always described in relation to the normal day. This is an important point. &ldquo;Stress&rdquo; is not a fixed number. 500 users are stress for the website of a village and a quiet Sunday morning for a bank.</p>
{note('Start with a smoke test, then go to higher loads and longer durations. This is the order the k6 documentation recommends.', 'tip')}
''', kw=['test types', 'smoke test', 'load test', 'stress test', 'spike test', 'soak test', 'breakpoint test'])

K.lesson('smoke', 'Smoke test: is it alive?', f'''
<h3>Is there smoke coming out</h3>
<p>The name comes from the workshop. If somebody had repaired a radio, they plugged it in for a second and looked at it. If smoke came out, they pulled out the plug. If not, one could begin with the real testing. Nobody listened to a whole concert before knowing that it does not burn.</p>
<p>Plumbers know the same thing. Before a new pipe is closed up in the wall, a little water is let through and somebody looks for drops. This takes five minutes. If the wall has already been tiled, the same drop costs a week.</p>
<p>A smoke test in k6 is this short moment. Two to five virtual users run through the script for a few seconds or minutes. We do not want to know how fast the system is under load. We want to know two much simpler things.</p>
<h3>Two things that a smoke test proves</h3>
<p>The first is about the script. You have written a test with a typing error in the address. If you now start it with 500 users for 40 minutes, you will have 200,000 error messages after 40 minutes and have learned that you cannot type. With 3 users you know it after five seconds. So always begin small. This is a rule without an exception.</p>
<p>The second is about the system. Is it running at all? Did the last change break something so badly that even three users cannot get through? Then you need not test any further.</p>
<p>And there is a bonus. The smoke test gives you numbers for the best case. With three users there is no queue, so you see how fast the system is when it has all the time in the world. This is called the baseline. Write it down. If the menu takes 8 milliseconds today with three users and 25 in a month&rsquo;s time, also with three, then somebody has made it slower, and it has nothing to do with the load.</p>
{k6('smoke', 'A smoke test with three VUs', """
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 3,                                                       ## smoke: keep it at 2, 3, at most 5 VUs
  duration: '5s',                                               ## seconds to a few minutes (shortened for this page)
  thresholds: { http_req_failed: ['rate==0'] },                 ## a smoke test should have no errors at all
};

export default function () {
  const menu = http.get('http://localhost:3333/api/menu');      ## the main journey, step 1
  check(menu, { 'menu is 200': (r) => r.status === 200 });
  const item = http.get('http://localhost:3333/api/menu/3');    ## step 2: open one dish
  check(item, { 'dish found': (r) => r.json('name') === 'Chicken Biryani' });
  sleep(1);                                                     ## a person reads the page
}
""", expect='dish found')}
<h3>What it says in the result</h3>
<p>Let us read the script like a story. Three people come for five seconds. Each opens the menu and checks whether it is there. Then they open dish number 3 and check whether it really is the Chicken Biryani. Then they read for a second. And so on.</p>
<p>Notice the second check. It does not only ask, &ldquo;Did anything come?&rdquo; It asks, &ldquo;Is it the right thing?&rdquo; A server can politely send an error page with the number 200. Whoever only looks at the number does not notice. Whoever looks for the biryani does.</p>
<p>Now to the result. At the top it says THRESHOLDS with a tick at &rsquo;rate==0&rsquo;. This was our rule: no errors at all. In a large test one may allow 1 per cent of errors. With three users there is no excuse. If one of 30 requests fails, something is broken, and not overloaded.</p>
<p>Then 30 checks and 30 requests. Calculate: one round takes about 1.01 seconds, since the pause is one second. In 5 seconds a user begins 5 rounds. Three users, so 15 rounds. In each round there are 2 requests, so 30. It is right. The average response time is 8.5 milliseconds. This is your baseline.</p>
<h3>When it should run</h3>
<p>Always when something changes. A new version of the program, a new version of the script, a new server. It costs seconds, so there is no reason to save on it. Most teams let it start automatically as soon as somebody hands in a change. If it is red, the change does not get in.</p>
<p>And one word about the limit. The k6 documentation says that more than 5 virtual users is already a small load test. This is not a law of nature. But it prevents people from starting with 50 &ldquo;just to be on the safe side&rdquo; and then wondering why the test server is groaning.</p>
''', kw=['smoke test', 'baseline', 'few VUs', 'script check'])

K.lesson('average', 'Average load test: a normal busy day', f'''
<h3>An ordinary Tuesday</h3>
<p>A baker does not plan his day according to Christmas Eve. He plans it according to an ordinary Tuesday. How many people come between seven and eight? About 120. Is one oven enough for this, and are two people behind the counter enough? Only when Tuesday works well does he think about Christmas.</p>
<p>The average load test is this Tuesday. It copies a normal busy hour. Not the quietest and not the worst. If your system is not good at this, then all the other tests are pointless, because this is what your visitors experience on most days.</p>
<h3>Why one does not begin with everybody at once</h3>
<p>At the bakery not all 120 people come at seven o&rsquo;clock on the dot. At half past six there are two, then five, then it becomes fuller, and after nine it becomes quieter. A test should do the same. It has three parts: ramp up, hold, ramp down.</p>
<p>The ramp up is not only politeness. It gives you information. Suppose that you begin with 1,000 users at once, and the system falls over. What do you know? It does not hold 1,000. Is it 900 that it holds, or 50? You have no idea. If you increase slowly over five minutes and it falls over after three, then you know that it was at about 600.</p>
<p>There is a second reason as well. Many systems need to warm up. In the first minute nothing is in the cache, the connections to the database are still being opened, some programs become faster only after they have run a few thousand times. Whoever measures in this minute measures a cold engine.</p>
{fx('Ramp up length', eq('ramp up ≈ 5% to 15% of the test'), 'For a 40 minute test, a ramp up of 2 to 6 minutes. The k6 example uses 5 minutes up, 30 minutes hold, 5 minutes down.')}
<p>Take a test of 40 minutes. 5 per cent of this is 2 minutes, and 15 per cent is 6. So a ramp up of between 2 and 6 minutes is sensible. In the example of the k6 documentation it is 5 minutes up, 30 minutes hold, 5 minutes down. The flat part should be at least five times as long as the ramp up. Why so long? Because you want to see whether the numbers stay the same. If the response time in the tenth minute is 200 milliseconds and in the thirtieth 260, then something is slowly growing. With a test of three minutes you would never have seen this.</p>
{k6('average', 'Average load: ramp up, hold, ramp down', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [                                                     ## each stage moves the VU count to a target
    { duration: '2s', target: 10 },                             ## ramp up from 0 to 10 VUs
    { duration: '6s', target: 10 },                             ## hold the normal busy level
    { duration: '2s', target: 0 },                              ## ramp down
  ],
  thresholds: { http_req_duration: ['p(95)<200'] },             ## the goal agreed with the business
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1);
}
""", expect='p(95)<200')}
<h3>Reading the stages</h3>
<p>In the script it says &ldquo;stages&rdquo;. Each line means, &ldquo;Go to this number of users within this time.&rdquo; 2 seconds to 10, 6 seconds at 10, 2 seconds to 0. This is shortened so that it fits on this page. In real life write minutes instead of seconds.</p>
<p>Then comes the promise: p(95)<200. In words, 95 out of 100 requests have to be finished in less than 200 milliseconds. In the result there is a tick, since it was 9.46. This looks very comfortable. And it should make you suspicious as well. If a limit is twenty times higher than what is measured, it will not notice if everything becomes ten times slower. A good limit is close enough to hurt when something changes, perhaps at 30 or 50.</p>
<p>85 requests were made. Can we check this? If all 10 users had been there for the whole 10 seconds, each would have made about 10 rounds, together 100. But at the beginning and at the end there were fewer. The area under the table is 10 × 6 for the flat part, and 10 × 2 ÷ 2 = 10 for each slope, so 80. A few more because rounds that have been begun are still finished. 85 fits well. This kind of calculation, the area under the curve, is useful for every ramping test.</p>
<h3>Where the number for a normal day comes from</h3>
<p>You will ask, &ldquo;And how do I know how many users are normal for us?&rdquo; Please do not guess, and do not ask the loudest person in the room. It is written in your own records. How many visits were there in the busiest hour of an ordinary week, and how long did each stay? From these two numbers you can calculate it, and there is a separate chapter on it in this section. Until then a rough number is better than none. You can correct it later, and the script remains the same.</p>
''', kw=['average load test', 'load test', 'stages', 'ramp up', 'plateau', 'ramp down'])

K.lesson('stress', 'Stress and spike: more than usual, and all at once', f'''
<h3>Payday and the final whistle</h3>
<p>Two situations, both at the same bank.</p>
<p>It is the last working day of the month. Everybody has received their salary and looks at their account. Some do it in the morning, others at lunch, many in the evening. Over the whole day it is nearly twice as many people as usual. The system is under pressure for hours.</p>
<p>And now the other. A football match on television. In the half-time break the presenter says, &ldquo;The first thousand people who open an account now receive 50 dollars.&rdquo; Within ten seconds 40,000 people take out their telephones. Three minutes later most of them have gone again.</p>
<p>Both are &ldquo;a lot&rdquo;. But they are completely different kinds of a lot. The first is a stress test, the second a spike test.</p>
{versus('Stress against spike', ['Question', 'Stress', 'Spike'], [
    ['Speed of the rise', 'Gradual ramp up', 'Seconds'],
    ['Plateau', 'Held for a while', 'None or very short'],
    ['Real life example', 'Payday, end of quarter', 'Ticket sale, product launch, flash sale'],
    ['What breaks', 'Slow leaks of capacity, queues, thread pools', 'Autoscaling that is too slow, connection limits, caches that are still cold']],
    'Both go above the normal peak. A spike also tests how fast the system reacts.')}
<h3>What breaks in each case</h3>
<p>Let us go through the table with the bank. With stress the load rises slowly and stays. What breaks is something that has just been enough so far. A pool with 50 connections to the database was enough on normal days, since at most 40 were needed. On payday 70 are needed, and 20 requests always have to wait. A queue grows, not dramatically, but for hours.</p>
<p>With a spike something else breaks. Many systems can call for reinforcements by themselves: if it is full, another server is started. This is called autoscaling. It is an excellent thing for payday. But a new server needs two or three minutes until it is ready. The spike was over by then. The reinforcements arrive when the guests have already gone home annoyed. And the caches, in which frequent answers are kept ready, are still empty for this new page, so that everything hits the database at once.</p>
<p>So a system can pass a stress test splendidly and fail a spike with half as many users. This is why you need both if both can happen to you. For a tax office stress is enough: everybody knows the last day of the deadline. For somebody who sells tickets, the spike is the more important one.</p>
<h3>How much is &ldquo;more than normal&rdquo;</h3>
<p>There is no fixed number. The k6 documentation says: sometimes a few per cent, often 50 to 100 per cent more, and in some businesses far more. Ask your own past. What was the busiest day of the last two years, and how many times the normal day was it? If it was 1.8 times, then test with twice as much. If you are planning an advertisement on television, forget the past, since it knows nothing about it.</p>
{k6('spike', 'A spike: from 1 to 30 VUs in one second', """
import http from 'k6/http';

export const options = {
  stages: [
    { duration: '1s', target: 30 },                             ## a sudden jump, like the moment tickets go on sale
    { duration: '3s', target: 30 },                             ## a short peak
    { duration: '1s', target: 0 },                              ## everyone leaves just as fast
  ],
};

export default function () {
  http.get('http://localhost:3333/api/heavy');                  ## a dish that keeps a cook busy for 60 ms
}
""", cut='summary')}
<h3>A small law of nature in the result</h3>
<p>Now look closely at the result of the spike, since there is something beautiful in it. The dish &ldquo;heavy&rdquo; keeps a cook busy for 60 milliseconds. The fastest request really needed 60.17, so it was cooked at once. But the middle one took 300, five times as long. What happened to the other 240 milliseconds?</p>
<p>They were waiting. There are 6 cooks in the kitchen, so together they manage 100 dishes per second, as you know from the first chapter. 30 users each want one dish and order the next one as soon as they have got theirs. So there are always 30 orders in the house. If 100 are finished each second, how long does it take until 30 are finished? 30 ÷ 100 = 0.3 seconds. So 300 milliseconds. The result says 300.13.</p>
<p>Is this not wonderful? You can calculate a response time in advance without starting the test. And the throughput fits as well: 96.5 requests per second, almost exactly the 100 that the kitchen can do. This means the kitchen is full. If you took 60 users instead of 30, the throughput would not rise by a single dish. Everybody would only wait for 600 milliseconds.</p>
<p>Notice as well that there was not a single error. The system did not break. It only made everybody wait. Whoever looks only at the error rate would say, &ldquo;Test passed.&rdquo; Whoever looks at the time sees that every dish took five times as long as it had to.</p>
{note('Look at http_req_duration in the result. With no sleep, 30 VUs ask for more than the 6 cooks of Bytes Cafe can make, so requests wait in the queue and the p(95) grows far above the 60 ms cooking time.', 'warn')}
''', kw=['stress test', 'spike test', 'sudden load', 'flash sale', 'autoscaling'])

K.lesson('soak', 'Soak and breakpoint: for hours, and until it breaks', f'''
<h3>The holiday flat</h3>
<p>You rent a holiday flat. On the first day everything is perfect. After a week the bin is overflowing. After two weeks there is a damp patch under the sink, because the tap loses one drop a minute. Nobody could have noticed this drop on the first day. It is too small. Only the time makes it large.</p>
<p>In programs there are such drops as well. For each request a program puts something into its memory and forgets to clear it away again. Two kilobytes, ridiculously little. With 100 requests a second this is 200 kilobytes per second, 720 megabytes per hour. After six hours 4 gigabytes are full, and the program falls over. If your test takes 30 minutes, you see a memory that is a little higher at the end than at the beginning, and you think nothing of it.</p>
<p>A soak test lets the normal load run for a very long time. Not more users, only more time. The k6 documentation names 3, 4, 8, 12, 24 and even 48 to 72 hours. You start it on Friday evening and look on Monday morning.</p>
{table(['Soak finds', 'Because'], [
    ['Memory leaks', 'A tiny leak per request becomes gigabytes after hours'],
    ['Disk filling up', 'Logs and temp files grow without cleanup'],
    ['Connection pool exhaustion', 'Connections that are never returned run out slowly'],
    ['Slow database growth', 'Tables and indexes grow, queries slow down over time']])}
<h3>What to look for on Monday morning</h3>
<p>You do not look at the average here. You look at the slope. Draw the response time over the hours. If the line is flat, everything is fine, even if it is not particularly low. If it rises gently, then something is running full. Extend the line with a ruler, and you can say when it will become critical. &ldquo;If it goes on like this, we have 9 days.&rdquo; Many teams restart their server every Sunday night and no longer know why. This is a drop that somebody put a bucket under.</p>
<p>Look at the servers at the same time: the memory, the space on the disk, the number of open connections. k6 only shows you that it becomes slower. Why it becomes slower you can only see from inside.</p>
<p>There is an unpleasant side as well. A soak test needs an environment for days, and in the cloud this costs money. So do not run it with every change. Before a major release, or when something fundamental was altered, is enough.</p>
<h3>Until it breaks</h3>
<p>And now to the sixth engineer. A breakpoint test has no top on which it rests. It goes up slowly, 100, 200, 300, until something gives way. It is like a lift: on the sign it says &ldquo;maximum 8 persons, 630 kilograms&rdquo;. Somebody found this number out by loading more and more, and they did not do it with people in it.</p>
<p>Why does one want to know this? Because a distance can be calculated from it. If your normal day has 200 users and it breaks at 260, then you are living on the edge. If it breaks at 2,000, you can sleep. The ratio, here 1.3 or 10, is called the headroom.</p>
{steps('Running a breakpoint test safely', [
    'Use a test environment, never production, and tell the people who run it.',
    'Turn off autoscaling so you find the limit of the system, not of your budget.',
    'Raise the load slowly with ramping-arrival-rate.',
    'Stop the test as soon as errors or response times cross the line, with abortOnFail.',
    'Write down the load at the first sign of trouble. That is the breaking point.'])}
<h3>Why each of the five steps is there</h3>
<p>The first protects others. You are planning to break something. Do it only with a system that belongs to you and that nobody else needs at the moment, and tell everybody beforehand. Somebody who overloads the system of somebody else without permission is not testing, they are attacking it, and that is a crime in most countries.</p>
<p>The second protects your wallet. If the cloud always starts new servers by itself, then you will never find the limit of the system. You will find it on the invoice. A thousand servers later it is still holding, and the month costs as much as a car.</p>
<p>The third is about the method. In k6 one takes an executor called ramping-arrival-rate, which increases the number of arriving visitors evenly, no matter how slowly the system responds. Why this matters is explained in the section on load. The fourth is about stopping in time. With abortOnFail the test ends as soon as your line has been crossed. You want to know when it begins to break, and you do not have to see how everything lies in pieces.</p>
<p>And the fifth, write it down. Not the number at which everything was dead. The number at which the first sign appeared. Between the two there is often a wide stretch, and the first one is the one that counts, since from there on your users suffer.</p>
''', kw=['soak test', 'endurance test', 'memory leak', 'breakpoint test', 'capacity test', 'ramping-arrival-rate'])

K.lesson('choose', 'Choosing the right test', f'''
<h3>The medicine chest</h3>
<p>At home you have a medicine chest. There is a plaster in it, something for a headache, a bandage. You do not take everything every day. You take what suits the problem. But the thermometer lies right at the front, since you use it most often.</p>
<p>With the tests it is the same. The smoke test is the thermometer. It runs with each change. The average load test is the yearly check-up, only more often: every night or every week. The other four stay in the chest until there is a reason for them.</p>
<p>Reasons could be the following. In six weeks there is a sale: stress and spike. A new version of the database is being installed: average load before and after, and once a soak. The company is moving to another data centre: all six, one after another. The boss asks, &ldquo;How many more customers can we take on before we need new servers?&rdquo; That is a breakpoint test, and this question can be answered with a single number.</p>
<h3>A plan for one year</h3>
<p>Take a small shop as an example. In January it writes the script and the smoke test. From February on this runs with every change, about 20 times a week for 30 seconds each. In March the first average load test comes, with 150 users, every night at two. In June there is a new payment provider: one additional soak over the weekend, and look, the connections are not returned. In September preparation for the festival: a stress test with 300, then a spike with 600. The spike fails because of an empty cache. In October it is repaired and tested again. In November is the festival. In December everybody rests, and somebody writes down on one page what was learned.</p>
<p>In the whole year this is perhaps 15 days of work, for one person. And in November nobody was sitting at the computer at midnight with a pale face.</p>
<h3>Always the same script</h3>
<p>One last piece of advice, and it sounds more unimportant than it is. Use the same script for all of them. If the smoke test opens the menu and the stress test opens something different, you cannot compare the results. If 8 milliseconds become 300, you want to know that this comes from the load and not from the fact that you asked for something else. So the slip of paper stays the same, and only the number of children changes.</p>
{ladder(
    '<p>Different tests ask different questions: is it alive, is it fast on a busy day, what if it gets much busier, what if everyone comes at once, does it last, and where does it break.</p>',
    '<p>Smoke 2 to 5 VUs and short, load and stress 5 to 60 minutes, spike in seconds, soak for hours, breakpoint until failure.</p>',
    '<p>Ramp up for 5 to 15 percent of the test, hold for at least five times the ramp up, use arrival rate executors for breakpoint tests, and stop early with abortOnFail.</p>',
    '<p>Build a test strategy that links each test type to business events, release gates and capacity plans, and compares every run with the last one.</p>')}
{challenge('types-smoke', 'Turn a load test into a smoke test', 'This script is an average load test. Change only the options so that it becomes a smoke test: at most 5 VUs and at most 1 minute, and keep the threshold.', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 50 },
    { duration: '3m', target: 50 },
    { duration: '30s', target: 0 },
  ],
  thresholds: { http_req_duration: ['p(95)<300'] },
};

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1);
}
""", [('The test ran with at most 5 VUs', 'r.vusMax <= 5'), ('It lasted at most 60 seconds', 'r.end <= 61'), ('The threshold p(95)<300 is still there and passed', "r.results.some(x => x.expr === 'p(95)<300' && x.ok)")], """
export const options = {
  vus: 3,
  duration: '30s',
  thresholds: { http_req_duration: ['p(95)<300'] },
};""")}
<h3>A hint for the exercise</h3>
<p>In the exercise there is a load test with 50 users for four minutes, and you are to turn it into a smoke test. Think of the bridge: which engineer is this, and how many cars does he have? The part with &ldquo;stages&rdquo; has to go, and in its place come two short lines, as in the script in the lesson on the smoke test. Do not touch the threshold. A smoke test may be small. It should still have a rule, for otherwise it is always green and does not tell you anything.</p>
{grow('Name the six test types.', 'Pick the right one for a question.', 'Plan a full performance test strategy.')}
<h3>A wrong belief</h3>
<p>&ldquo;We have done a load test, so we are prepared.&rdquo; Prepared for what? If it was an average load test, you know that a normal Tuesday goes well. You know nothing about the final whistle, nothing about the third day, and nothing about how far away the edge is. When somebody says to you, &ldquo;We have tested it,&rdquo; ask with a friendly smile, &ldquo;Which of the six?&rdquo;</p>
''', kw=['test strategy', 'which test to run', 'test plan'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take something that you know well: the canteen of your school or your company. For each of the six tests write one sentence about how it would look there. Smoke: I go there by myself at eleven and fetch a plate. Average: an ordinary Wednesday at half past twelve. Continue with the other four. For the last one you have to think about what &ldquo;breaking&rdquo; means in a canteen. Is it when there is no food left? Or when people leave because the queue is too long? For your website you will have to answer the same question.</p>
<p>Then set the animation to each of the six shapes and compare it with your sentences.</p>
{recap([
    '<b>Smoke</b>: 2 to 5 VUs, short, checks the script and records a baseline.',
    '<b>Average load</b>: a normal busy hour, ramp up 5 to 15 percent, hold at least five times longer.',
    '<b>Stress</b>: above the normal peak, often 50 to 100 percent more. <b>Spike</b>: very high load in seconds, short or no plateau.',
    '<b>Soak</b>: average load for hours (3 to 72) to find leaks. <b>Breakpoint</b>: keep rising to find the ceiling, autoscaling off.',
    '<b>Same script</b>, different options. Start small and grow.'],
    'Foundations 2.1: the metrics that matter and how to read percentiles.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which test checks that a script works with very few VUs?', ['Soak', 'Smoke', 'Stress', 'Spike'], 1, 'The small first check.', '2 to 5 VUs, short.')
K.quiz('e', 'A soak test is mainly about', ['Very high load in seconds', 'Average load for a long time', 'Finding the ceiling', 'Only one user'], 1, 'Hours.', 'It finds leaks that need time.')
K.quiz('e', 'Tickets for a huge concert go on sale at 10 AM. Which test fits?', ['Smoke', 'Spike', 'Soak', 'None'], 1, 'Everyone at once.', 'The load arrives in seconds.')
K.quiz('m', 'According to the k6 guide, more than how many VUs turns a smoke test into a mini load test?', ['1', '5', '50', '500'], 1, 'Small number.', 'Keep a smoke test at 2, 3, at most 5 VUs.')
K.quiz('m', 'The ramp up of an average load test usually takes', ['1 percent of the test', '5 to 15 percent of the test', 'Half the test', 'No time at all'], 1, 'A short slope.', 'Then hold for at least five times longer.')
K.quiz('m', 'Why turn off autoscaling for a breakpoint test in the cloud?', ['To save electricity', 'Otherwise the system keeps growing and you only find the limit of your cloud bill', 'k6 requires it', 'Autoscaling makes requests fail'], 1, 'What limit do you want to find?', 'The k6 guide warns about exactly this.')
K.quiz('m', 'Which executor does the k6 guide recommend for a breakpoint test?', ['shared-iterations', 'ramping-arrival-rate', 'per-vu-iterations', 'constant-vus'], 1, 'Raise the arrival rate.', 'It keeps adding load even when the system slows down.')
K.quiz('h', 'A stress test should use exactly 2 times the average load.', ['True, always', 'False, there is no fixed percentage. It depends on the stressful situation you expect.', 'True for websites only', 'False, it must be 10 times'], 1, 'The docs say no fixed number.', 'Often 50 to 100 percent more, sometimes far more.')
K.quiz('h', 'A soak test that runs 8 hours finds a memory leak. Why did the 30 minute load test miss it?', ['The load was different', 'A small leak needs many hours to grow big enough to matter', 'k6 hides leaks', 'Soak tests use more VUs'], 1, 'Time.', 'The load is usually the same. Only the duration differs.')
K.quiz('h', 'Which part of a spike test is usually very short or missing?', ['The ramp up', 'The plateau', 'The script', 'The thresholds'], 1, 'People do one thing and leave.', 'A spike has a short or no plateau.')
K.quiz('x', 'Interview: how would you plan performance tests for an exam results website?', ['Only a smoke test', 'Smoke on every change, an average load test regularly, and before results day a spike test at the expected peak plus margin, with thresholds and monitoring', 'Only a soak test', 'Test in production on results day'], 1, 'Everyone opens it at the same minute.', 'The spike is the key test here.')

K.calc('e', 'A load test lasts 40 minutes. The ramp up is 10 percent of it. How many minutes is the ramp up?', '4', 'Ten percent.', ['40 × 0.10.', '= 4.', eq('4 minutes')], check=4)
K.calc('e', 'A normal busy hour has 200 users. A stress test adds 50 percent. How many users?', '300', 'Add half.', ['50 percent of 200 = 100.', '200 + 100.', eq('300 users')], check=300)
K.calc('m', 'The ramp up is 5 minutes. The plateau must be at least five times longer. What is the shortest plateau in minutes?', '25', 'Multiply.', ['5 × 5.', '= 25.', eq('25 minutes or more')], check=25)
K.calc('m', 'A soak test runs for 12 hours. A memory leak adds 3 MB every minute. How many MB leak in total?', '2160', 'Minutes times MB.', ['12 hours = 720 minutes.', '720 × 3.', eq('2,160 MB, about 2.1 GB')], check=2160)
K.calc('h', 'A spike goes from 0 to 2,000 VUs in 2 minutes, like the k6 example. How many VUs are added each second on average? Give 1 decimal.', '16.7', 'VUs over seconds.', ['2 minutes = 120 s.', '2000 ÷ 120.', eq('16.7 VUs per second')], check=2000 / 120, tol=0.05)
K.calc('h', 'A breakpoint test adds 50 requests per second every minute from 0. Errors start at 15 minutes. What is the breaking point in requests per second?', '750', 'Steps times step size.', ['15 minutes of steps.', '15 × 50.', eq('750 requests per second')], check=750)

K.must('Smoke', '2 to 5 VUs, seconds to a few minutes. Proves the script works and records a baseline. Run it on every change.')
K.must('Average load', 'A normal busy hour. Ramp up 5 to 15 percent of the test, hold at least five times the ramp up, then ramp down.')
K.must('Stress and spike', 'Stress goes above the normal peak (no fixed percentage). A spike reaches very high load in seconds with a short or no plateau.')
K.must('Soak', 'Average load for hours (3 to 72) to find leaks, full disks and exhausted pools.')
K.must('Breakpoint', 'Keep raising the load, ideally with ramping-arrival-rate, with autoscaling off, and stop at the first failure.')

T = K.topic(
    slug='k6-types', topic='k6-types', step=(1, 'Why performance matters', 'k6-f1', 'What performance testing is, the test types and the numbers that matter.', 'Beginner'),
    title='The six test types: smoke, load, stress, spike, soak and breakpoint', short='Test types', badge='1.2', minutes=45,
    lead='Six questions about one system, six load shapes, and how to write each one in k6 with the same script and different options.',
    desc='smoke test, average load test, stress test, spike test, soak test, breakpoint test, stages, ramp up, k6 test types',
    summary='The six performance test types, what each answers, and how to shape each one in k6.',
    keywords=['test types', 'smoke', 'load test', 'stress', 'spike', 'soak', 'breakpoint'],
    recap='<p>Every test type uses the same script with a different load shape. Start with a smoke test and grow towards longer and heavier tests.</p>',
    added='2026-12-03')
