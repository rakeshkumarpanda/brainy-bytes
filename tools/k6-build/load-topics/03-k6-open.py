# Load modelling 7.3: open model executors. Facts from the Grafana k6 documentation (scenarios/executors/
# constant-arrival-rate: duration, rate and preAllocatedVUs required, timeUnit 1s, maxVUs defaults to preAllocatedVUs,
# do not put sleep at the end of an iteration; ramping-arrival-rate: stages and preAllocatedVUs required, startRate 0;
# concepts/arrival-rate-vu-allocation: preAllocatedVUs = median iteration duration × rate + a constant, preAllocatedVUs
# count against a cloud subscription; concepts/dropped-iterations; concepts/open-vs-closed: coordinated omission),
# checked December 2026. All runs are real k6 v2.4.0 runs against Bytes Cafe, whose kitchen has 6 cooks.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('idea', 'Open model: arrivals on a timetable', f'''
<h3>The platform does not ask</h3>
<p>On a metro platform people are standing and waiting. A train comes, takes 300 of them along, the platform is nearly empty. Three minutes later it is full again, and the next train comes. On a normal day this works like clockwork.</p>
<p>Then one train has a problem with a door and takes four minutes longer. What do the people do who are still at home? Nothing. They do not know. They walk to the station just as on any other day, go down the stairs, and stand on the platform. Every minute another hundred. After four minutes there are 400 more people than usual there, and the next train cannot take them all along. A small problem with a door has turned into an hour of chaos.</p>
<p>The important thing about this is that nobody waited with coming until there was room again. The new arrivals do not depend on how those inside are doing.</p>
<h3>The open model</h3>
<p>In the last chapter we had a club with ten chairs. There a new one only came when somebody had gone. A website is not such a club. It is a platform. The visitors come from outside, they know nothing of each other, and if your server is slow, they come all the same. This is called an open model. It is open at the front, and there is no bouncer.</p>
<p>In k6 you no longer say, &ldquo;I want 20 users.&rdquo; You say, &ldquo;I want 20 new rounds to begin every second.&rdquo; How many users are needed for this is k6&rsquo;s own problem.</p>
{wwh('An arrival rate executor starts a fixed number of iterations per timeUnit, using any free VU from a pool you size.',
     'In a closed model a slow server makes the test send less load, which hides the problem. Testing literature calls this coordinated omission. The open model keeps the pressure steady.',
     'Use constant-arrival-rate or ramping-arrival-rate, set rate and timeUnit, and give enough preAllocatedVUs and maxVUs.')}
<h3>Where the closed model tells you a fairy tale</h3>
{viz('k6openclosed')}
<p>Let the animation run, and pay attention to the second step. On a normal day both models are the same, 20 rounds per second. Then the server becomes four times slower. An answer now takes 2 seconds instead of half a second. With the half second for thinking that is 2.5 seconds per round.</p>
<p>In the closed model 20 users now only make 20 ÷ 2.5 = 8 rounds per second. The load has dropped to less than half. The server can take a breath. In the report it says, &ldquo;Slower, but stable.&rdquo; In the open model 20 new ones still come every second. For this, 20 × 2.5 = 50 users have to be on the way at the same time. The server gets no breather. It gets the whole truth.</p>
<p>In specialist circles the first one is called coordinated omission. &ldquo;Omission&rdquo; because something is left out, and &ldquo;coordinated&rdquo; because server and test have, without meaning to, agreed on when to leave it out. Whenever it is slow, there are no measurements, since nobody is asking. It is like a traffic report by somebody who only goes out on the road when there is no traffic jam.</p>
<p>Now take the second suggestion. The open model may use only 30 users, although 50 are needed. k6 wants to start a round, and nobody is free. It notes, &ldquo;This one I had to drop.&rdquo; Exactly this will keep us busy in the lesson after next.</p>
''', kw=['open model', 'arrival rate', 'coordinated omission', 'requests per second'])

K.lesson('const', 'constant-arrival-rate: a steady flow', f'''
<h3>The conveyor belt at the airport</h3>
<p>At the luggage belt at the airport a suitcase comes out of the hatch every six seconds. It makes no difference to the belt whether the last one has already been taken off. Every six seconds, one suitcase. If the people are quick, there is hardly anything on the belt. If they are slow, it fills up.</p>
<p>constant-arrival-rate is this belt. You set the pace, and k6 keeps to it, no matter how long the individual rounds take.</p>
{table(['Option', 'Meaning', 'Default'], [
    ['<code>rate</code>', 'Iterations to start in each timeUnit. Required.', 'none'],
    ['<code>timeUnit</code>', 'The period for rate.', '<code>1s</code>'],
    ['<code>duration</code>', 'How long to keep starting iterations. Required.', 'none'],
    ['<code>preAllocatedVUs</code>', 'VUs created before the start. Required.', 'none'],
    ['<code>maxVUs</code>', 'Most VUs allowed if more are needed.', 'same as preAllocatedVUs']])}
<h3>Reading the settings</h3>
<p>rate and timeUnit belong together, like &ldquo;ten per minute&rdquo;. rate: 10 with timeUnit &rsquo;1s&rsquo; is ten per second, one every tenth of a second, nicely spread out and not ten at once. If you have a number per hour from your statistics, for example 7,200 orders, you do not have to convert it. Write rate: 7200, timeUnit: &rsquo;1h&rsquo;. Then it says in the script exactly what it says in the statistics, and everybody can check it.</p>
<p>preAllocatedVUs are the people who are standing ready beforehand. A suitcase must not have to wait until somebody has been hired. maxVUs is how many may be fetched in addition if things get tight. Fetching somebody during the test costs time and can falsify the measurement a little. So plan enough of them from the beginning.</p>
{k6('ex-car', 'Exactly 10 orders a second for 3 seconds', """
import http from 'k6/http';

export const options = {
  scenarios: {
    steady_orders: {
      executor: 'constant-arrival-rate',
      rate: 10,                                      ## 10 iterations ...
      timeUnit: '1s',                                ## ... every second
      duration: '3s',
      preAllocatedVUs: 2,                            ## created before the start
      maxVUs: 5,                                     ## k6 may add up to 3 more
    },
  },
};

export default function () {
  http.get('http://localhost:3333/api/menu');        ## no sleep: the executor already paces the starts
}
""", cut='summary', expect='iterations')}
<h3>31 rounds in three seconds</h3>
<p>Ten per second for three seconds. 31 came out, 10.3 per second. The one extra is the first one at second zero, just as with fence posts: for a fence 30 metres long with a post every metre you need 31.</p>
<p>Now look at the line vus: 0, min 0, max 0. No users? Of course there were some. But one round takes 9 milliseconds, and then 91 milliseconds pass until the next one. Whenever k6 looked, nobody was busy at that moment. It is like in a shop with ten customers per hour. If you look in at random, it is usually empty.</p>
<p>And notice what is missing in the script: a sleep. In the closed model you needed it, since otherwise the users would have raced. Here the belt sets the pace. A pause at the end of the round would only keep a user busy without anybody having anything from it. Pauses in the middle, between two steps of a person, are still right.</p>
{note('Do not put sleep at the end of an iteration in an arrival rate test. The executor already decides when the next one starts, so a sleep only keeps a VU busy and makes k6 need more VUs.', 'warn')}
''', kw=['constant-arrival-rate', 'rate', 'timeUnit', 'preAllocatedVUs', 'maxVUs', 'no sleep at the end'])

K.lesson('size', 'How many VUs does an arrival rate need', f'''
<h3>How many people at the belt</h3>
<p>Every six seconds a suitcase comes. One person needs 30 seconds to take it off, load it onto a trolley and come back. How many people do you need? While one is on the way, five more suitcases come. So five people. Little&rsquo;s law, once more: 1/6 per second times 30 seconds is 5.</p>
<p>For your test it is the same calculation. 20 rounds per second, each takes half a second. 20 × 0.5 = 10 are on the way at any time. So you need ten users.</p>
{fx('VUs for an arrival rate', eq('preAllocatedVUs ≈ median iteration time × rate + spare'), 'With rate 20 per second and a 0.5 s iteration: 0.5 × 20 = 10 VUs, plus a few spare.', key=True)}
<p>And why &ldquo;plus spare&rdquo;? Because half a second is the usual time. Sometimes it takes two. If you plan with exactly ten, then a single slow moment is enough for a suitcase to fall off the belt. Twice as many as calculated is a good beginning. They cost a little memory, and nothing else as long as they are standing around.</p>
{viz('k6exec', ex='constant-arrival-rate', rate=20, it=0.6, vus=10)}
<h3>Two too few</h3>
<p>In this animation 20 per second are set, and one round takes 0.6 seconds. 20 × 0.6 = 12 users are needed. There are 10. What is missing is little, only two. Look at the result: of 600 rounds, 500 took place and 100 were dropped. Every sixth. Set the users to 12 and let it run again. Now none is dropped. Then set the time to 0.8, and at once 12 is not enough either.</p>
<p>You see how sharp this edge is. This is not a gentle slope on which it becomes a bit worse. If there are enough, all of them get through. If one is missing, it is missing the whole time.</p>
{k6('ex-drop', 'Too few VUs: k6 drops iterations and says so', """
import http from 'k6/http';

export const options = {
  scenarios: {
    rush: {
      executor: 'constant-arrival-rate',
      rate: 20, timeUnit: '1s', duration: '3s',
      preAllocatedVUs: 3,
      maxVUs: 5,                                     ## needs about 10, only 5 allowed
    },
  },
  thresholds: {
    dropped_iterations: ['count<1'],                 ## fail the test if any iteration was dropped
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=500'); ## every iteration takes about 0.5 s
}
""", fail=True, exit=99, expect='dropped_iterations', why='Read the warning near the top: "Insufficient VUs, reached 5 active VUs and cannot initialize more". Then read dropped_iterations in the summary.')}
<h3>Reading the warning</h3>
<p>Here it happens for real. 20 per second are wanted, each takes half a second, so ten users are needed. Only five are allowed. In the report it says 29 rounds and 32 dropped. Together 61, that is the 60 that were planned, plus the fence post.</p>
<p>Five users with half a second each manage 5 ÷ 0.5 = 10 per second. In three seconds 30. This fits. And in the log there is a line that you should know by heart: &ldquo;Insufficient VUs, reached 5 active VUs and cannot initialize more.&rdquo; In plain words, &ldquo;I could have done more, but you did not let me.&rdquo;</p>
<p>Now comes the most important thing. The response time in this report is 500 milliseconds, constant, with no errors. Whoever reads only this line says, &ldquo;The server is managing 20 per second without any trouble.&rdquo; That is wrong. It got 10 and not 20. The test did not do what was planned, and the only number that says so is dropped_iterations. So put a rule on it in every test with an arrival rate, as in the script: <code>dropped_iterations: ['count&lt;1']</code>. Then a test that could not keep its promise goes red by itself.</p>
''', kw=['size VUs', "Little's Law", 'dropped_iterations', 'Insufficient VUs warning', 'preAllocatedVUs formula'])

K.lesson('ramp', 'ramping-arrival-rate: raise the rate step by step', f'''
<h3>Turning up the tap</h3>
<p>You want to know how much water a drain can swallow. You turn on the tap a little. It runs off. A little more. It runs off. At some point there is a puddle in the basin, and it becomes larger. Now you know: the drain can manage this much and no more. You did not need a formula. You only needed patience and a hand on the tap.</p>
<p>ramping-arrival-rate is the hand on the tap. It begins with startRate and increases in stages. There is no other plan with which one can find the limit of a system so directly.</p>
<h3>First calculate, then try</h3>
<p>With Bytes Cafe we know the drain. Six cooks, 60 milliseconds per dish. 6 ÷ 0.06 = 100 dishes per second. More is not possible, no matter how many people are ordering. Now we ask for 160.</p>
{k6('ex-rar', 'Push the kitchen past its limit of 100 a second', """
import http from 'k6/http';

export const options = {
  scenarios: {
    climb: {
      executor: 'ramping-arrival-rate',
      startRate: 20,                                 ## begin at 20 iterations per second
      timeUnit: '1s',
      preAllocatedVUs: 10,
      maxVUs: 40,
      stages: [
        { duration: '3s', target: 160 },             ## raise the rate to 160 per second
        { duration: '2s', target: 160 },             ## and hold it
      ],
    },
  },
  thresholds: {
    http_req_duration: ['p(95)<200'],
    dropped_iterations: ['count<1'],
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');       ## 6 cooks, 60 ms each: at most 100 per second
}
""", fail=True, exit=99, cut='summary', expect='dropped_iterations', why='Three signals tell the same story. iterations per second stays below 100, the real limit. p(95) grows far above 60 ms because orders wait in the queue. And dropped_iterations counts the arrivals k6 could not even start.')}
<h3>Three witnesses for the same story</h3>
<p>Let us question the witnesses in the report one after the other.</p>
<p>The first is the throughput: 85.9 per second. Wanted were up to 160. This average also includes the quiet beginning. But it stays below 100, as calculated.</p>
<p>The second is the response time. The quickest dish took 59.68 milliseconds, it was cooked at once. p(95) is 404. Where does the 404 come from? At most 40 users are allowed. If all 40 are waiting and 100 are finished per second, then each one waits for 40 ÷ 100 = 0.4 seconds. Exactly 400 milliseconds. You could have predicted this number to within one per cent.</p>
<p>The third is dropped_iterations: 125. How many should have been started altogether? In the first three seconds it goes from 20 to 160, on average 90, makes 270. Then two seconds of 160, makes 320. Together 590. 464 were finished, 125 dropped, together 589. It adds up to the last one.</p>
<p>All three are saying the same thing: at about 100 it is over.</p>
{deep('why both signals matter', '<p>Response time grows first, because requests queue up inside the server. Dropped iterations come next, when so many requests are waiting that every VU is stuck holding one. If you only raise maxVUs, the drops go away but the response time keeps growing, which is exactly what real users would feel. So a dropped iteration is not always a k6 problem. Early in a test it usually means too few VUs. Later in a test it usually means the system under test has slowed down.</p>')}
<h3>In which order it happens</h3>
<p>In a real test you do not know the limit. Then the order in which the witnesses speak up helps. First the response time begins to rise. The basin is filling up. A little later rounds are dropped, since all users are stuck in the basin. Right at the end the errors come, when the server gives up.</p>
<p>If rounds are dropped although the response time is still low, then the server is not to blame. You have planned too few users. If they are dropped after the time has gone up, it is the server. Look at the two curves on top of each other, and the question &ldquo;Is it us or is it them?&rdquo; is answered.</p>
<p>What would have happened with maxVUs: 400 instead of 40? Nothing would have been dropped. All the 590 would have stood in line. The throughput would have remained at 100, and the last one would have waited for nearly two seconds. This is the version that is closest to real life, since nobody turns visitors away at the door for you.</p>
''', kw=['ramping-arrival-rate', 'startRate', 'breakpoint test', 'capacity', 'queueing'])

K.lesson('pick', 'Open or closed: choosing', f'''
<h3>A club or a platform</h3>
<p>Ask yourself one single question: &ldquo;If it is slow inside, do the people outside notice?&rdquo; In a call centre, yes. There are 200 people sitting there, they notice it, and nobody new comes. In a hospital in which 50 nurses work with a program, yes. In a shop on the internet, no. With an interface that other companies use, not at all. Their programs send their requests by the clock and do not care how you are doing.</p>
{versus('Open model or closed model', ['Question', 'Closed model (VUs)', 'Open model (arrival rate)'], [
    ['What you set', 'number of users', 'iterations per second'],
    ['When the server slows', 'less load is sent', 'the same load is sent, VUs grow, drops appear'],
    ['Matches', 'a fixed group, for example 200 call centre staff', 'a public site or API where new users keep arriving'],
    ['Production numbers you have', 'concurrent users', 'requests or transactions per second'],
    ['Executors', 'shared-iterations, per-vu-iterations, constant-vus, ramping-vus', 'constant-arrival-rate, ramping-arrival-rate']],
    'For most public APIs, SLOs are written in requests per second, so the open model fits better. For a fixed internal team, a closed model is honest.')}
<p>There is a second clue, and it is in your own records. Which number do you have? If it says, &ldquo;On average there are 300 people logged in,&rdquo; then this is a number of users, and a closed plan fits. If it says, &ldquo;In the busiest hour we have 40 requests per second,&rdquo; it is a pace, and an open plan fits. Do not convert one into the other if you do not have to. With each conversion you build in an assumption about how long somebody pauses.</p>
<p>Large systems need both. An open scenario for the customers and a closed one for the 30 employees in the office who are looking after their orders at the same time. Thanks to scenarios this is one single test.</p>
<h3>Where you stand</h3>
<h3>A second example: the call centre on the day of the storm</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An electricity company has a call centre. On an ordinary day 120 people call per hour, and a conversation takes five minutes. How many employees have to sit there? 120 per hour are 2 per minute. 2 × 5 = 10. So ten people are talking at any time. The manager plans 14, so that there is some air.</p>
<p>Then a storm comes. A tree falls on a line, and in one district it is dark. Now 600 people call per hour, so 10 per minute. And the conversations take longer, eight minutes, since everybody is upset and nobody knows anything for certain. 10 × 8 = 80. There are 14.</p>
<p>What happens now cannot be seen from the employees. All 14 are working without a break. Each of them deals with a call in eight minutes, one after the other, calmly and in a friendly way. If you asked them, &ldquo;How long does a call take?&rdquo;, they would say, &ldquo;Eight minutes, a bit more than usual.&rdquo; In the evening report it says, &ldquo;105 calls dealt with per hour, average duration eight minutes.&rdquo; It looks almost respectable.</p>
<p>Outside, 495 people per hour are listening to music. This is in no report, since nobody spoke to them.</p>
<p>This is the difference between the two models. A closed test with 14 users is the view of the employees. It reports: slower, but it works. An open test with 10 per minute is the view of the street. It reports: of 600, 105 got through, and 495 were dropped.</p>
<p>Now go one step further and think about how the manager would have to test this in advance. He should not ask, &ldquo;What do 14 conversations at the same time feel like?&rdquo; He should ask, &ldquo;What if 10 per minute come?&rdquo; So constant-arrival-rate, rate 10, timeUnit one minute. For how many conversations at once? He calculates with 80, plus spare, so 120. And he looks at one number above all: how many were dropped.</p>
<p>He might then find that no money in the world will buy him 80 additional people for one evening in the year. But he finds a different way: a recorded message right at the beginning. &ldquo;We know about the power cut in the north, it will take until nine.&rdquo; After 20 seconds most of them hang up, satisfied. 10 per minute times a third of a minute are 3.3 lines. In load testing you would call this a cache. The answer is the same for everybody, so you prepare it once, instead of cooking it anew for each guest.</p>
{ladder(
    '<p>Write constant-arrival-rate with rate, timeUnit, duration and preAllocatedVUs.</p>',
    '<p>Size VUs from rate × iteration time, read dropped_iterations and the Insufficient VUs warning.</p>',
    '<p>Run a breakpoint test with ramping-arrival-rate and explain coordinated omission.</p>',
    '<p>Translate production traffic into arrival rates per endpoint, combine open and closed scenarios, and set a dropped_iterations error budget.</p>')}
{challenge('open-ch', 'A steady 8 orders a second', 'Write a constant-arrival-rate scenario named orders with rate 8 per second for 3s. Each iteration takes about 0.5 s, so give it enough VUs that nothing is dropped, and add a threshold that fails if any iteration is dropped.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // orders: ...
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow?ms=500');
}
""", [('orders uses constant-arrival-rate', "(r.options.scenarios.orders || {}).executor === 'constant-arrival-rate'"), ('rate 8 per second', "r.options.scenarios.orders.rate === 8 && (r.options.scenarios.orders.timeUnit || '1s') === '1s'"), ('A dropped_iterations threshold', "!!(r.options.thresholds && r.options.thresholds.dropped_iterations)"), ('Nothing was dropped', "!(r.M.dropped_iterations && r.M.dropped_iterations.samples.length)"), ('All thresholds passed', 'r.results.length >= 1 && r.results.every(x => x.ok)')], """
export const options = {
  scenarios: {
    orders: {
      executor: 'constant-arrival-rate',
      rate: 8, timeUnit: '1s', duration: '3s',
      preAllocatedVUs: 5,
      maxVUs: 10,
    },
  },
  thresholds: { dropped_iterations: ['count<1'] },
};""")}
<h3>A hint for the exercise</h3>
<p>Calculate first: 8 per second, half a second each. So how many are on the way at the same time? Take a few more than that. Then write the rule for dropped_iterations. If it is red although you have enough users, look at preAllocatedVUs. If there are only two at the beginning, k6 has to fetch the others first, and while it is doing so, the first suitcase may already have fallen off the belt.</p>
{grow('Start iterations at a rate.', 'Size VUs and read drops.', 'Model real arrivals per endpoint.')}
<h3>A wrong belief</h3>
<p>&ldquo;Dropped iterations are errors of the server.&rdquo; The server does not even know about them. No request was sent. They are requests that k6 wanted to send and could not. So they do not appear in the error rate either. You can have a report with 0 per cent errors in which half of the visitors never got as far as the door. Think of the platform: the statistics of the trains only count people who got on. Those who gave up on the stairs are missing in it. If you want to know about them, somebody has to be standing on the stairs and counting. In k6 this somebody is called dropped_iterations.</p>
''', kw=['open vs closed', 'choose a model', 'challenge', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find three places in your town where people arrive without knowing how full it is. The emergency room of a hospital, a petrol station, a bakery on Sunday. For one of them estimate two numbers: how many come per minute and how long one stays. Multiply. This is how many are there at the same time. Now imagine that it takes twice as long because somebody is ill. Nobody comes less often because of it. How many are standing there now?</p>
<p>Then set exactly this in the animation: your pace, your time, and then the server slows down by two. Compare the closed and the open answer, and say in one sentence which of the two would have warned the bakery.</p>
{recap([
    '<b>Open model</b>: iterations start on a timetable whatever the server does. It avoids coordinated omission.',
    '<b>constant-arrival-rate</b>: rate, timeUnit 1s, duration, preAllocatedVUs required, maxVUs defaults to preAllocatedVUs.',
    '<b>ramping-arrival-rate</b>: stages of rate targets from startRate 0. Best for breakpoint tests.',
    '<b>Sizing</b>: VUs ≈ median iteration time × rate, plus spare. No sleep at the end of an iteration.',
    '<b>dropped_iterations</b>: arrivals with no free VU. Early means too few VUs, later means the system slowed down.'],
    'Load modelling 8.1: turn each test type into a real k6 load profile.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In an open model, what do you set?', ['The number of VUs only', 'How many iterations start per time unit', 'Response time', 'Think time'], 1, 'Arrivals.', 'k6 uses VUs from a pool to run them.')
K.quiz('e', 'What is the default timeUnit?', ['1ms', '1s', '1m', '1h'], 1, 'One second.', 'rate 10 means 10 per second.')
K.quiz('e', 'Which metric counts iterations that could not start?', ['iterations', 'dropped_iterations', 'http_req_failed', 'vus_max'], 1, 'Dropped.', 'It is a Counter.')
K.quiz('m', 'If maxVUs is not set, what is it?', ['Unlimited', 'Equal to preAllocatedVUs', '100', '1'], 1, 'Same as the pool.', 'So k6 cannot add VUs.')
K.quiz('m', 'rate 30, timeUnit &#39;1m&#39;. How often does an iteration start?', ['Every 30 s', 'Every 2 s', 'Every 0.5 s', '30 times a second'], 1, '60 ÷ 30.', 'Starts are spread evenly.')
K.quiz('m', 'Why should you not sleep at the end of an arrival rate iteration?', ['sleep is not allowed', 'The executor already paces starts, so sleep only keeps VUs busy and needs more of them', 'It slows the server', 'It breaks thresholds'], 1, 'Pacing.', 'Think time inside a journey is still fine.')
K.quiz('m', 'What is the default startRate of ramping-arrival-rate?', ['0', '1', '10', 'Same as preAllocatedVUs'], 0, 'Zero.', 'Set it to start higher.')
K.quiz('h', 'What is coordinated omission?', ['A k6 bug', 'A closed model test sending less load when the server slows, hiding the true impact', 'Dropping requests on purpose', 'Running two tests together'], 1, 'Closed model weakness.', 'Arrival rate executors avoid it.')
K.quiz('h', 'Many dropped iterations appear only in the last minute of a ramp. What is the likely cause?', ['Too few preAllocatedVUs from the start', 'The system under test slowed down, so each iteration took longer and every VU was busy', 'A typo', 'Thresholds'], 1, 'Late drops.', 'Early drops usually mean the pool is too small.')
K.quiz('x', 'Interview: production peaks at 1,200 requests per second on checkout. How would you test it in k6?', ['constant-vus with 1,200 VUs', 'ramping-arrival-rate to 1,200 per second on the checkout journey, VUs sized from iteration time, thresholds on p(95), errors and dropped_iterations', 'shared-iterations with 1,200 iterations', 'A single VU in a loop'], 1, 'Rates mean open model.', 'Iteration time sets the VU count.')

K.calc('e', 'rate 10, timeUnit 1s, duration 30s. How many iterations start?', '300', 'Rate × time.', ['10 per second.', '30 seconds.', eq('10 × 30 = 300')], check=300)
K.calc('e', 'rate 120, timeUnit 1m. How many per second?', '2', 'Divide by 60.', ['120 per minute.', '÷ 60.', eq('2 per second')], check=2)
K.calc('m', 'rate 20 per second, median iteration 0.5 s. About how many VUs are busy?', '10', 'Rate × time.', ['20 per second.', '× 0.5 s.', eq('10 VUs')], check=10)
K.calc('m', 'Kitchen: 6 cooks, each dish takes 60 ms. Most dishes per second?', '100', 'Cooks ÷ time.', ['One cook does 1 ÷ 0.06 ≈ 16.7 per second.', '× 6 cooks.', eq('6 ÷ 0.06 = 100')], check=100)
K.calc('h', 'rate 50 per second, iteration 0.8 s, add 20 percent spare. How many preAllocatedVUs?', '48', 'Busy VUs × 1.2.', ['50 × 0.8 = 40 busy.', '20 percent spare.', eq('40 × 1.2 = 48')], check=48)
K.calc('h', 'rate 20 per second, iteration 0.5 s, maxVUs 5. Roughly how many iterations per second are dropped?', '10', 'What 5 VUs can do.', ['5 VUs ÷ 0.5 s = 10 per second can start.', '20 are asked.', eq('20 − 10 = 10 dropped per second')], check=10)

K.must('Open model', 'Iterations start at a rate whatever the server does. Avoids coordinated omission.')
K.must('constant-arrival-rate', 'rate, timeUnit (1s), duration, preAllocatedVUs required. maxVUs defaults to preAllocatedVUs.')
K.must('ramping-arrival-rate', 'stages of rate targets, startRate 0, preAllocatedVUs required. Best for breakpoint tests.')
K.must('Sizing VUs', 'VUs ≈ median iteration time × rate, plus spare. No sleep at the end of the iteration.')
K.must('dropped_iterations', 'Arrivals with no free VU. Threshold it, for example count<1 or rate<0.01.')

T = K.topic(
    slug='k6-open', topic='k6-open', step=(7, 'Scenarios and executors', 'k6-s7', 'Model real traffic with scenarios and pick the right executor for closed and open workloads.', 'Intermediate'),
    title='Open model executors: arrival rate load', short='Open executors', badge='7.3', minutes=50,
    lead='Start iterations on a timetable with constant-arrival-rate and ramping-arrival-rate: rate and timeUnit, sizing preAllocatedVUs and maxVUs, reading dropped_iterations, finding the real capacity of a system, and choosing between the open and closed model.',
    desc='k6 open model, constant-arrival-rate, ramping-arrival-rate, rate, timeUnit, preAllocatedVUs, maxVUs, dropped_iterations, coordinated omission, breakpoint, capacity',
    summary='Arrival rate executors, VU sizing and dropped iterations.',
    keywords=['constant-arrival-rate', 'ramping-arrival-rate', 'dropped_iterations', 'open model', 'coordinated omission'],
    recap='<p>Arrival rate executors start iterations at a set rate whatever the server does. Size the VU pool from rate times iteration time and watch dropped_iterations.</p>',
    added='2026-12-03')
