# Pro 14.1: finding the bottleneck. Facts from the Grafana k6 documentation (testing-guides/test-types/stress and
# breakpoint testing, running-large-tests: keep load generator CPU under about 80 percent and watch its memory and
# network, using-k6/scenarios open model and dropped_iterations), Little's Law L = lambda W, the USE method
# (Brendan Gregg: utilisation, saturation and errors for every resource) and the RED method (Tom Wilkie: rate, errors,
# duration for every service), checked December 2026. The step load run is a real k6 v2.4.0 run against the Bytes Cafe
# practice server, whose /api/heavy dish takes 60 ms with 6 cooks, so its ceiling is about 100 dishes per second.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs, challenge

K = Kit()

K.lesson('why', 'The narrowest part of the road', f'''
<h3>The bridge on the way to the sea</h3>
<p>On the first day of the holidays everybody drives to the sea. The motorway has four lanes. Just before the coast there is a bridge, and on it there is only one. In front of the bridge a queue builds up that is 20 kilometres long.</p>
<p>The people in the queue have ideas. &ldquo;They should make the motorway wider.&rdquo; So it gets six lanes. The next summer the queue is 20 kilometres long again, only a bit fatter. &ldquo;The cars should be faster.&rdquo; With faster cars you are in the queue sooner. &ldquo;The car parks at the beach are too small.&rdquo; Nobody has checked, but the car parks are half empty, since hardly anybody gets there.</p>
<p>One single thing decides on how many people reach the sea per hour, and it is the bridge. Every dollar that you spend elsewhere is wasted. And this is astonishing: you can double the quality of 99 per cent of the road, and nothing at all changes.</p>
<h3>The narrow place in your system</h3>
<p>A system also consists of stretches of road one after the other. The request comes in, a program takes it, asks a database, perhaps asks a second service, calculates something, and answers. One of these stretches is the narrowest. It is called the bottleneck.</p>
<p>It is the actual reason for load testing. &ldquo;The system is slow&rdquo; is not a finding. Everybody knew that already. &ldquo;With 280 users the 20 lines to the database are used up, and from then on everybody waits in front of them,&rdquo; is a finding. Somebody can do something with it tomorrow morning.</p>
{wwh('The one resource that runs out first as load grows: CPU, memory, a connection pool, a lock, a disk, a network link, or a downstream service.',
     'Making anything else faster does not help. Only fixing the bottleneck raises the capacity of the whole system.',
     'Raise the load step by step, watch throughput and latency from k6, and at the same moment watch each resource on the server side.')}
{viz('k6knee')}
<h3>Where the bend comes from</h3>
<p>The animation shows the kitchen of the cafe: six cooks, 60 milliseconds per dish. How many can they manage at most? 6 ÷ 0.06 = 100 per second. This is the ceiling, and no manager in the world can talk it away.</p>
<p>The blue line is what comes out. With a load of 20 it is 20. With 80 it is 80. With 100 it is 100. And with 150 it is still 100. It becomes flat.</p>
<p>The orange line is the waiting. And this is the one that surprises people. One would think that up to 100 everything is fine, and that it only becomes slow after that. But look: at 80 it is already 86 milliseconds instead of 60. At 88 it has doubled. And then it shoots up. Why does somebody have to wait when the cooks are only 88 per cent busy?</p>
<p>Because guests do not come neatly one after the other. In one second 70 come and in the next 105. In the second in which there are many, a queue forms. If the cooks still have a lot of air, they have worked it off after a moment. If they only have a little air, the next rush comes before the last one is finished. You know this from the supermarket. With one till that is &ldquo;80 per cent busy&rdquo; you nearly always have to queue.</p>
<p>Take the second suggestion, two cooks more. The bend moves to the right. Take the third, 40 milliseconds per dish. It moves to the right too. There are exactly these two ways to widen a bridge: more lanes, or shorter crossings. Remember this. Every repair that you will ever propose is one of the two, or a third: fewer cars, that is, let people fetch things from somewhere else.</p>
''', kw=['bottleneck', 'capacity', 'knee', 'saturation'])

K.lesson('signs', 'The three signs in the k6 numbers', f'''
<h3>The three signs of a full restaurant</h3>
<p>You are standing outside a restaurant and cannot see into the kitchen. How do you notice that it has reached its limit?</p>
<p>First: more and more people go in, but not more come out. For an hour now, 40 satisfied guests have left per hour, although the queue is growing. Second: those who come out say, &ldquo;We waited for ages.&rdquo; Third: some come out again without having eaten, or do not go in at all when they see the queue.</p>
<p>With k6 you also stand outside. And you see precisely these three things.</p>
{table(['Sign', 'What it looks like', 'What it means'], [
    ['Throughput flattens', 'http_reqs per second stops growing while you add load', 'something is full, extra work waits in a queue'],
    ['Latency climbs', 'p(95) and p(99) grow much faster than the average', 'requests queue, and the slowest ones wait longest'],
    ['Errors or drops appear', 'http_req_failed rises, dropped_iterations or Insufficient VUs warnings', 'timeouts, a full pool, or the generator cannot keep up']])}
<h3>In this order</h3>
<p>They come one after the other, and this helps you. First the amount becomes flat. You send more, and nothing more comes back. Almost at the same time the times rise, and the bad ones rise faster than the average. Only then, often much later, come the errors, since somebody somewhere loses patience.</p>
<p>Someone who only watches the errors therefore notices the problem last. This is like somebody who only believes that the restaurant is full when the first guest shouts.</p>
{fx('Little&#39;s Law', 'L = λ × W', 'L is how many requests are inside the system at once, λ is how many arrive per second, W is how long each one stays. If W grows while λ stays the same, L grows, and something must hold all those waiting requests.')}
<h3>The formula, using the restaurant</h3>
<p>You know Little&rsquo;s law already. Let us use it here as a detective. In the restaurant 40 guests arrive per hour, and each stays for one hour. 40 × 1 = 40 people are inside. Now the kitchen becomes slower, and each stays for two hours. Just as many arrive as before. 40 × 2 = 80 people are inside.</p>
<p>Nothing about the number of guests has changed, and suddenly twice as many chairs are needed. In your server the chairs are memory, lines and threads. This is why a slow database can bring down a web server that itself has hardly anything to do. It is full of people who are waiting.</p>
{k6('neck-steps', 'Step the load up and watch for the knee', """
import http from 'k6/http';
import { sleep } from 'k6';
import { Trend } from 'k6/metrics';

const queue = new Trend('cafe_queue');                   ## a server side number, read from /api/health

const step = (rate, start) => ({
  executor: 'constant-arrival-rate', rate, timeUnit: '1s', duration: '4s',
  preAllocatedVUs: 40, maxVUs: 200, startTime: start, exec: 'order',
});

export const options = {
  scenarios: {
    r40: step(40, '0s'),                                 ## 40 orders per second
    r80: step(80, '4s'),                                 ## then 80
    r120: step(120, '8s'),                               ## then 120, above the 100 per second ceiling
    watch: { executor: 'constant-vus', vus: 1, duration: '12s', exec: 'watch' },
  },
  thresholds: {                                          ## always true rules, only to show each step apart
    'http_reqs{scenario:r40}': ['count>=0'],
    'http_reqs{scenario:r80}': ['count>=0'],
    'http_reqs{scenario:r120}': ['count>=0'],
    'http_req_duration{scenario:r40}': ['p(95)>=0'],
    'http_req_duration{scenario:r80}': ['p(95)>=0'],
    'http_req_duration{scenario:r120}': ['p(95)>=0'],
    'cafe_queue{phase:r40}': ['max>=0'],
    'cafe_queue{phase:r80}': ['max>=0'],
    'cafe_queue{phase:r120}': ['max>=0'],
  },
};

export function order() {
  http.get('http://localhost:3333/api/heavy');           ## each dish takes 60 ms, 6 cooks
}

const t0 = Date.now();
export function watch() {
  const h = http.get('http://localhost:3333/api/health', { tags: { name: 'health' } }).json();
  const s = (Date.now() - t0) / 1000;
  queue.add(h.queued, { phase: s < 4 ? 'r40' : s < 8 ? 'r80' : 'r120' });   ## orders waiting in the kitchen
  sleep(0.25);
}
""", cut='summary', expect='cafe_queue', lab=False, why='Read the three steps side by side. At 40 and 80 per second, p(95) stays near the 60 ms cooking time and the kitchen queue stays at 0. At 120 per second, p(95) jumps about ten times and dozens of orders wait in the queue, because the six cooks cannot finish more than about 100 dishes per second. The knee sits between 80 and 120 per second.')}
<h3>Three steps and a look into the kitchen</h3>
<p>The script climbs a staircase. For four seconds 40 orders come in per second, then 80 for four seconds, then 120. And on the side there is a single user who asks the cafe four times a second how many orders are lying there. This is new. For the first time we are not only standing outside but are looking through the kitchen window.</p>
<p>The rules with count>=0 look like nonsense. They are always true. They are a trick: k6 only shows a separate line for each step if there is a rule for it.</p>
<h3>Read the three steps next to each other</h3>
<p>With 40 per second: p(95) is 61.43 milliseconds. The queue in the kitchen: 0.</p>
<p>With 80 per second: 61.21. The queue: 0. So twice as much work, and nobody notices anything.</p>
<p>With 120 per second: 621.23. Ten times as much. The queue: up to 54 orders.</p>
<p>From 80 to 120 is one and a half times. The waiting became ten times longer. This is the bend that you saw in the animation, only this time with real numbers.</p>
<h3>Check it by hand</h3>
<p>Can we explain the 54? 120 come in per second, 100 can be cooked. 20 remain lying there every second. After four seconds that would be 80. But only 54 were measured, and 27 rounds are listed under dropped_iterations. So k6 did not even manage to send 27 of the orders, since it had no free users for them. 80 − 27 = 53. It fits almost exactly.</p>
<p>And the 621 milliseconds? Whoever comes when 54 people are in front of them has to wait until 54 dishes are finished. With 100 per second this is 0.54 seconds. Plus your own 0.06. That is 0.6 seconds. It fits here too.</p>
<p>Take a moment to enjoy this. You have explained two numbers in a report with nothing more than a multiplication. If your numbers fit, you have understood the system. If they do not fit, there is something that you do not know yet, and there it is worth digging.</p>
{note('The watch scenario is a small trick: one VU reads a server number while the load runs, so k6 and the server tell the same story in one summary. In real projects you read server numbers from Grafana, Prometheus or an APM tool instead.', 'tip')}
''', kw=['throughput plateau', 'latency knee', 'Little\'s Law', 'step load', 'dropped_iterations'])

K.lesson('where', 'Look on the server side: USE and RED', f'''
<h3>Outside and inside</h3>
<p>From outside you know that the restaurant is full. You do not know why. Is there one cook too few? Is the oven broken? Is the only waiter standing at the door, chatting? For this you have to go in.</p>
<p>Many people go in and look at the first thing that catches their eye. &ldquo;The processor is at 70 per cent! That must be it.&rdquo; It is perhaps completely normal. There are two short lists that make sure that you look at everything, in an order.</p>
{versus('Two checklists for the server side', ['Question', 'USE method', 'RED method'], [
    ['Made by', 'Brendan Gregg', 'Tom Wilkie'],
    ['Looks at', 'every resource: CPU, memory, disk, network, pools', 'every service or endpoint'],
    ['Asks', 'Utilisation, Saturation, Errors', 'Rate, Errors, Duration'],
    ['Finds', 'which resource is full', 'which service is slow or failing']],
    'Use RED to find the slow service, then USE inside it to find the full resource.')}
<h3>RED: go from room to room</h3>
<p>RED looks at the services. For each one there are three questions. How many requests does it get? How many of them go wrong? How long do they take? Go along the path of a request: website, basket, payment, warehouse. If the basket takes 40 milliseconds, the payment 50 and the warehouse 1,900, you know in which room you have to look. It is as if you were going through a house with a thermometer in order to find the open window.</p>
<h3>USE: turn every stone over in this one room</h3>
<p>Now you are in the room, the warehouse service. Now it is the turn of USE. For each thing that can become full there are three questions. How busy is it? Is anybody waiting for it? Are there errors? Go through all of them: processor, memory, disk, network, lines to the database, threads.</p>
<p>The second question is the important one, and it is the one that people forget. Processor at 90 per cent and nobody is waiting: this is a well used machine, be happy. Lines to the database at 100 per cent, and 60 requests are waiting for one: this is your bridge. A thing is not a bottleneck because it is busy. It is one because somebody is standing in front of it.</p>
{table(['Resource', 'Full when you see', 'Common fix'], [
    ['CPU', 'near 100 percent, run queue grows', 'faster code, caching, more instances'],
    ['Memory', 'swapping, garbage collection pauses, out of memory restarts', 'fix leaks, tune heap, more memory'],
    ['Database', 'slow queries, lock waits, connection pool exhausted', 'indexes, query fixes, a bigger pool, read replicas'],
    ['Thread or worker pool', 'all workers busy, requests wait for a worker', 'bigger pool, or non blocking calls'],
    ['Downstream service', 'its own latency rises first', 'timeouts, retries with backoff, caching, talk to its owners'],
    ['Network', 'bandwidth near the link limit, retransmits', 'compression, a CDN, a bigger link']])}
<h3>Reading the table with a story for each</h3>
<p>The processor. Somebody formats a list with 50,000 entries again and again, although only ten are shown. More computers help, and calculating less helps more.</p>
<p>Memory. Everything runs well for two hours, then there are pauses of a second, more and more often. The program is clearing up and does not get finished any more. Often something is kept that nobody needs, and only a soak test finds it.</p>
<p>The database. This is the most frequent one by a long way. A query without an index reads through a million lines in order to find one. With ten users nobody notices. With a hundred the disk glows. One line of SQL makes 4 milliseconds out of 900.</p>
<p>The pool. Somebody once wrote &ldquo;20&rdquo; into a file. Everything else is bored.</p>
<p>A service behind it. Your system is waiting for somebody else, a bank or a parcel service. You cannot make them faster. But you can decide how long you are prepared to wait, and whether you have to ask each time.</p>
<p>The network. This is the least frequent one. If it occurs, large pictures are usually involved.</p>
{deep('Do not blame the server for a tired generator', '<p>The load generator can be the bottleneck too. The k6 guide for large tests says to keep the generator CPU under about 80 percent and to watch its memory and network. If the k6 machine is saturated, response times grow because k6 itself is late, not the server. Check the generator first when numbers look strange.</p>')}
<h3>Playing through the two lists once</h3>
<p>Let us use both lists on one case, slowly, so that you see how the pile becomes smaller. A food delivery app is slow on Friday evening. p(95) for &ldquo;place an order&rdquo; is 4.2 seconds, normally it is 0.5.</p>
<p>RED first. &ldquo;Place an order&rdquo; passes through five services: gateway, order, menu, payment, delivery. For each you write down three numbers. Gateway: 300 per second, no errors, 4.2 seconds. Order: 300, no errors, 4.1 seconds. Menu: 600, no errors, 12 milliseconds. Payment: 300, no errors, 240 milliseconds. Delivery: 300, no errors, 3.7 seconds.</p>
<p>Gateway and order are also slow. Are they guilty? No. They are only waiting. Order takes 4.1, of which delivery is 3.7. What remains is 0.4 seconds, and more than half of that is the payment. So go to the last one in the chain that is slow. Behind it there is nobody whom it could blame. That is delivery.</p>
<p>Now USE, only in this one service. Processor: 35 per cent, nobody is waiting. Memory: 60 per cent, calm. Disk: hardly anything. Network: hardly anything. Threads: 200 of 200, and 900 requests are waiting. There somebody is standing in front of something. This is a full pool.</p>
<p>A beginner would stop here and say, &ldquo;So we need 400 threads.&rdquo; Ask one question more: what are the 200 doing? You look, and all of them are waiting for the same thing, an answer from a map service outside the company, which calculates the route. It normally takes 100 milliseconds and today it takes 3.5 seconds. With 100 milliseconds, 30 threads were busy (300 × 0.1). With 3.5 seconds it would have to be 1,050. There are 200.</p>
<p>So 400 threads would not have helped at all. The queue would just have moved to a different place, and the map service would have got twice as many requests on top of it all. The actual repair: do not wait for longer than half a second. If the map does not answer by then, take the straight line and add ten minutes. The customer sees &ldquo;about 40 minutes&rdquo; instead of &ldquo;37 minutes&rdquo;. Nobody minds. And the order goes through.</p>
<p>This is the way. RED leads to the room. USE leads to the thing in front of which there is a queue. And then the last question, &ldquo;What are they waiting for?&rdquo;, leads to the cause. If you leave out the third step, you repair the queue and not the reason for it.</p>
''', kw=['USE method', 'RED method', 'utilisation', 'saturation', 'database pool', 'load generator CPU'])

K.lesson('flow', 'A routine for bottleneck hunting', f'''
<h3>The doctor and her method</h3>
<p>A good doctor does not give five medicines at once. She measures, gives one, waits, measures again. If it did not help, she stops it. It takes longer than emptying the entire cupboard. But at the end she knows what helped, and the next patient benefits from it.</p>
{steps('Find, fix and prove', [
    '<b>Get a baseline.</b> Run an average load test and save p(95), throughput and error rate.',
    '<b>Step the load up.</b> Use a ramping arrival rate or steps like the run above, until throughput flattens.',
    '<b>Mark the time.</b> Note the second where latency starts to climb.',
    '<b>Line it up.</b> At that second, look at RED for each service and USE for each resource of the slow one.',
    '<b>Change one thing.</b> Add an index, grow a pool, cache a result.',
    '<b>Run the same test again.</b> Compare with the baseline. If the knee moved to the right, the fix worked, and the next bottleneck is now visible.'])}
<h3>The six steps in a real case</h3>
<p>A ticket shop. The starting value: with 200 visitors per second p(95) is 180 milliseconds. Written down, saved.</p>
<p>Then the staircase: 300, 400, 500, 600 per second. Up to 400 everything is fine. At 500 p(95) rises to 900. At 600, 4,000. The amount that comes out stays at 460.</p>
<p>The time: it began at 10:14:20.</p>
<p>At this second they look at RED. Website: normal. Search: normal. Seat selection: 3,800 milliseconds. So into this room. USE: processor 30 per cent. Memory fine. Database lines: 12 out of 50. Nobody is waiting. Strange. Everything has air.</p>
<p>They look again. In the database there is a table with the seats. Everybody who looks at a seat locks it for a moment. The locks are waiting for one another. The disk and processor of the database are idle, since everybody is waiting for a single row. This is a thing that can become full too, only one does not see it on the list at first.</p>
<p>One change: only lock when somebody books, and not when they are only looking. Nothing else. The same test again. The bend is now at 1,100 per second. And at 1,100 it is a different place: now the processor of the search is full.</p>
{note('Fixing one bottleneck always uncovers the next one. That is normal. Stop when the capacity meets the goal with a safety margin, not when nothing is left to fix.', 'tip')}
<h3>The bridge moves on</h3>
<p>This is the last step, and beginners are disappointed by it. You have repaired the bridge, and 20 kilometres further on there is the next queue. Did you fail? No. More than twice as many people get through. There is always a narrowest place. If you were to repair it for ever, you would never be finished.</p>
<p>So when do you stop? When the number is reached that you wrote down at the beginning. 1,000 visitors per second were wanted, 1,100 are possible, and there should be a third in reserve, so one more round. Then stop. The goal at the beginning is not only there so that you can begin. It is there so that you are allowed to stop.</p>
''', kw=['bottleneck routine', 'baseline', 'compare runs', 'one change at a time'])

K.lesson('ch', 'Hands on: find the knee in the practice lab', f'''
<h3>Push it over the edge</h3>
<p>In the lab you find the bend yourself. The kitchen has the same six cooks.</p>
{challenge('neck-ch', 'Push the kitchen past its limit', 'Write one ramping-arrival-rate scenario named climb that starts at 20 orders per second and rises to 140 per second over 4s, ordering /api/heavy. Give it 20 preAllocatedVUs and 200 maxVUs. Then read when p(95) starts to climb.', """
import http from 'k6/http';

export const options = {
  scenarios: {
    // climb: ...
  },
};

export default function () {
  http.get('http://localhost:3333/api/heavy');
}
""", [('A scenario named climb uses ramping-arrival-rate', "(r.options.scenarios.climb || {}).executor === 'ramping-arrival-rate'"), ('It starts at 20 per second', "r.options.scenarios.climb.startRate === 20"), ('It reaches 140', "(r.options.scenarios.climb.stages || []).some(s => s.target === 140)"), ('The heavy dish was ordered', "r.reqLog.some(x => x.url === '/api/heavy')")], """
export const options = {
  scenarios: {
    climb: {
      executor: 'ramping-arrival-rate',
      startRate: 20,
      timeUnit: '1s',
      preAllocatedVUs: 20,
      maxVUs: 200,
      stages: [{ duration: '4s', target: 140 }],
    },
  },
};""")}
<h3>A hint for the exercise</h3>
<p>Before you write anything, work out where the bend will be. Six cooks, 60 milliseconds. You know the number. Then the scenario: the name is climb, the executor ramping-arrival-rate, startRate 20, and in stages a single one, 4 seconds up to 140. If k6 complains that a field is missing, it is usually preAllocatedVUs or timeUnit.</p>
<p>After the run, play with it. Let it rise only to 90. What does p(95) say now? Then to 300. What happens to dropped_iterations? With these three runs you have a small map: relaxed, at the edge, over the edge.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Know that a bottleneck is the part that runs out first, and spot a flat throughput line.</p>',
    '<p>Run step or ramping arrival rate tests and read where p(95) starts to climb.</p>',
    '<p>Use Little&#39;s Law, RED and USE to name the full resource, and check the generator is not the limit.</p>',
    '<p>Lead a fix and retest loop, set capacity with a safety margin, and explain it to business owners.</p>')}
{grow('See the knee.', 'Name the full resource.', 'Move the knee to the right.')}
<h3>A wrong belief</h3>
<p>&ldquo;We will simply put in more servers.&rdquo; This is the most frequent answer to a slow system, and sometimes it is even right. But think of the bridge. If the database is the narrow place, then more web servers mean more cars on the motorway. The queue in front of the database becomes longer, each request waits for longer, and the whole thing becomes slower through your help. There are companies that have tripled their bill in this way and were slower afterwards.</p>
<p>First find out where the bridge is. Then spend money.</p>
<h3>A second example: breakfast for the family</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On weekday mornings in a family of five it always becomes tight. Everybody has to be out of the house by half past seven, and at least one is always late. The father suggests getting up 15 minutes earlier. They do it. They are still late.</p>
<p>The eldest daughter takes a sheet of paper and writes down for three mornings who does what and when. The result: getting dressed, no queue. Breakfast, no queue. Shoes and jackets, no queue. Bathroom: five people, eight minutes each, one after the other. That is 40 minutes. From 6:50 to 7:30. There can be as much time as you like before and after it.</p>
<p>They think about the two ways to widen a bridge. A second bathroom: more lanes, expensive. Shorter: everybody only five minutes. This makes 25. And the third way, fewer cars: drying hair and brushing teeth do not have to be done in the bathroom. A mirror in the hall costs 20 dollars.</p>
<p>They hang up the mirror. On Monday all of them are standing at the door at 7:20. And there, for the first time, a queue forms in front of the shoe rack. The bridge has moved on. They laugh, and leave it at that, since 7:30 was the goal, and it has been reached.</p>
<p>In this story there is everything that is in this chapter: a goal, a measurement, a queue as a clue, three kinds of repair, one change, and knowing when to stop.</p>
''', kw=['challenge', 'ramping-arrival-rate', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look for a queue. In the canteen, at the bus, in front of the printer, at the school gate. Stay there for ten minutes and count: how many arrive per minute, how many are served, how many are working there, how long does one take? Work out the ceiling. Then find out what the bridge is. It is often not the one that you would think of first. In the canteen it is perhaps not the person with the ladle but the till behind them.</p>
<p>Then propose three repairs, one of each kind: more lanes, shorter crossings, fewer cars. Which one costs the least?</p>
{recap([
    '<b>Bottleneck</b>: the first resource to run out. Only fixing it raises capacity.',
    '<b>k6 signs</b>: throughput flattens, p(95) climbs, errors or dropped_iterations appear.',
    '<b>Little&#39;s Law</b> L = λ × W: longer waits at the same arrival rate mean more requests piling up.',
    '<b>RED</b> per service, then <b>USE</b> per resource, at the second the knee appears.',
    '<b>Check the generator</b>: keep k6 CPU under about 80 percent, then change one thing and retest.'],
    'Pro 14.2: best practices, a full project layout and careers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is a bottleneck?', ['The fastest server', 'The first resource to run out as load grows', 'A k6 option', 'A test type'], 1, 'First to run out.', 'It limits the whole system.')
K.quiz('e', 'Which k6 sign shows a limit was reached?', ['Throughput keeps growing with load', 'Throughput flattens while latency climbs', 'Fewer VUs', 'Shorter tests'], 1, 'Flat and climbing.', 'That is the knee.')
K.quiz('e', 'What do the letters in RED stand for?', ['Read, Edit, Delete', 'Rate, Errors, Duration', 'Retry, Error, Delay', 'Requests, Events, Data'], 1, 'RED.', 'Per service.')
K.quiz('m', 'What do the letters in USE stand for?', ['Users, Sessions, Events', 'Utilisation, Saturation, Errors', 'Uptime, Speed, Errors', 'Usage, Stress, Endurance'], 1, 'USE.', 'Per resource.')
K.quiz('m', 'In the step run, why did p(95) jump at 120 per second?', ['A k6 bug', 'Arrivals passed the kitchen limit of about 100 per second, so orders queued', 'The network failed', 'Too few checks'], 1, 'Queue.', 'Six cooks at 60 ms each.')
K.quiz('m', 'Little\'s Law says L = ?', ['λ ÷ W', 'λ × W', 'W − λ', 'λ + W'], 1, 'Multiply.', 'Arrivals times time in system.')
K.quiz('m', 'Why watch the load generator CPU?', ['To save money', 'A saturated generator makes results look slow even when the server is fine', 'k6 needs it', 'It is a threshold'], 1, 'Generator limit.', 'Keep it under about 80 percent.')
K.quiz('h', 'All web servers are at 30 percent CPU but p(95) climbs. Where do you look next?', ['Add web servers', 'Database waits, connection pools, locks and downstream services', 'The k6 script only', 'Nowhere'], 1, 'Not CPU.', 'Waiting is the clue.')
K.quiz('h', 'After fixing one bottleneck, a new one appears. What does it mean?', ['The fix failed', 'Normal: the next narrowest part now limits the system', 'k6 is wrong', 'Roll back'], 1, 'Next one.', 'Stop at the goal plus a margin.')
K.quiz('x', 'Interview: walk through how you found a real bottleneck.', ['I added servers until it was fast', 'Baseline, stepped load until throughput flattened, marked the time, used RED to find the slow service and USE to find the full resource, changed one thing, reran the same test and compared', 'I asked the developers', 'I read the summary'], 1, 'Method.', 'Evidence before and after.')

K.calc('e', '6 cooks, each dish takes 60 ms. Dishes per second at most?', '100', '6 ÷ 0.06.', ['One cook makes 1 ÷ 0.06 ≈ 16.7 per second.', '× 6.', eq('100 per second')], check=100)
K.calc('e', 'Little\'s Law: 50 requests per second, each stays 0.2 s. How many inside at once?', '10', 'L = λ × W.', ['λ = 50.', 'W = 0.2.', eq('L = 10')], check=10)
K.calc('m', 'At 120 per second for 4 s with a ceiling of 100 per second, how many orders pile up?', '80', '(120 − 100) × 4.', ['20 extra each second.', '× 4 s.', eq('80 orders')], check=80)
K.calc('m', 'Same arrival rate 50 per second, W grows from 0.2 s to 2 s. New L?', '100', '50 × 2.', ['λ = 50.', 'W = 2.', eq('L = 100')], check=100)
K.calc('h', 'A 4 s step at 80 per second made 320 requests. Throughput per second?', '80', '320 ÷ 4.', ['320 requests.', '÷ 4 s.', eq('80 per second')], check=80)
K.calc('h', 'The goal is 70 per second with a 30 percent margin. Minimum capacity needed?', '91', '70 × 1.3.', ['70.', '× 1.3.', eq('91 per second')], check=91)

K.must('Bottleneck', 'The first resource to run out. Fixing anything else does not raise capacity.')
K.must('k6 signs', 'Throughput flattens, p(95) climbs fast, errors or dropped_iterations appear.')
K.must('Little\'s Law', 'L = λ × W. Longer waits at the same arrival rate mean more requests in the system.')
K.must('RED then USE', 'Rate, Errors, Duration per service. Utilisation, Saturation, Errors per resource.')
K.must('Generator', 'Keep k6 CPU under about 80 percent, change one thing at a time, rerun and compare.')

T = K.topic(
    slug='k6-bottleneck', topic='k6-bottleneck', step=(14, 'Becoming a pro', 'k6-p14', 'Find real bottlenecks, organise a test project well, and grow a career in performance engineering.', 'Expert'),
    title='Finding the bottleneck', short='Bottlenecks', badge='14.1', minutes=45,
    lead='Turn a slow result into a clear cause: read the knee in k6 numbers, use Little\'s Law, check services with RED and resources with USE, and fix one thing at a time.',
    desc='k6 bottleneck analysis, throughput plateau, latency knee, Little\'s Law, USE method, RED method, saturation, load generator CPU, step load test',
    summary='Find where and why a system slows down under load, using k6 numbers with RED and USE.',
    keywords=['bottleneck', 'knee', 'Little\'s Law', 'USE method', 'RED method'],
    recap='<p>A bottleneck is the first resource to run out. k6 shows the knee, RED points to the slow service, USE names the full resource, and a retest proves the fix.</p>',
    added='2026-12-04')
