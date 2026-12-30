# Load modelling 8.2: realistic workloads. Facts from the Grafana k6 documentation (testing-guides/
# load-testing-websites: component vs end to end testing, use dynamic think time and pacing, use test data, exclude
# third party requests, use http.batch for parallel requests, k6 resets cookies between iterations unless
# noCookiesReset, model the load profile after production, use protocol tests for most of the load in hybrid tests;
# scenarios/executors: arrival rate iterations should not sleep at the end), checked December 2026. Little's Law
# (L = λW) as in Foundations 2.2. All runs are real k6 v2.4.0 runs against Bytes Cafe.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('idea', 'Real users are not robots', f'''
<h3>The model city</h3>
<p>A town planner is building a model of a new crossing. On the table are little houses, streets made of cardboard, and small cars. To see how it works she moves the cars. All at the same speed, all at the same distance from each other, all straight ahead. It works wonderfully. Then the crossing is built, and on the first day there is chaos.</p>
<p>What was missing on the table? A lorry that parks in the second row. A mother who looks round for her child in the middle of the road. Three people who turn left although nobody had planned for it. A driver who is looking for a parking space and drives round the block four times. The small cars were not real drivers. They were only cars.</p>
<p>A load test with a simple loop is this table. &ldquo;Menu, menu, menu, menu.&rdquo; Always the same dish, always at once, never a pause, nobody who changes his mind. You have known all the individual parts for improving this for a few chapters: pauses, a mix, test data, scenarios. In this chapter they are put together.</p>
<h3>Too easy or too hard</h3>
<p>The remarkable thing is that an unrealistic test can be wrong in both directions.</p>
<p>It is too easy if everybody asks for the same thing. The server cooks the answer once and hands it out ten thousand times. In the report it says 3 milliseconds. In real life everybody asks for something different, each one has to be cooked, and it takes 90.</p>
<p>It is too hard if nobody pauses. 50 users who never read make as many requests as 3,000 people. The server falls over, a new one is bought for a lot of money, and it was not needed at all.</p>
<p>And the worst case is both at once. The two mistakes partly cancel each other out, the number looks plausible, and nobody suspects anything. A plausible wrong number is more dangerous than an absurd one, since nobody takes a second look at it.</p>
{steps('What makes a workload realistic (from the k6 website testing guide)', [
    'Think time that varies, not the same fixed pause every time.',
    'A mix of journeys in the same proportions as production.',
    'Different test data for each user, not one account and one search word.',
    'The right load model: users for a closed group, arrivals per second for a public site.',
    'Only your own servers: switch off third party calls you do not have permission to load.',
    'Parallel requests where a browser would make them, using http.batch.'])}
<h3>Go through the six points with a real shop</h3>
<p>Take a shop for shoes. Think time: whoever is looking at a pair of shoes takes 40 seconds, whoever is filling in the address takes 90. Mix: of 100 visitors 65 look around, 25 filter and compare, 7 put something into the basket, 3 pay. Test data: 400 different shoes, with the 20 favourites being chosen far more often. The right model: the visitors come from outside, so arrivals per second.</p>
<p>The fifth point is one that many overlook. On the page of the shop there is a map by Google, a payment service, a chat window by another company, and five small programs for statistics. If you copy everything that the browser loads, you send 10,000 requests to Google and to the payment service. You are not allowed to do that. And it would falsify your result, since you would be measuring their servers. So go through the list of requests, and cross out everything that does not carry your own name.</p>
<p>The sixth: when a page is opened, the browser fetches the pictures side by side. You know http.batch for this.</p>
<h3>How realistic does it have to be</h3>
<p>Not perfect. A model is allowed to leave things out, as long as they do not change the result. Whether the visitors wear hats does not matter to the crossing. Whether they turn left does. Ask with each detail, &ldquo;Would the server notice the difference?&rdquo; If somebody reads for 38 or for 42 seconds, no. If somebody never reads, yes. This saves you from a test that has taken three weeks to build and that nobody understands any more.</p>
''', kw=['realistic workload', 'workload model', 'test realism', 'user behaviour'])

K.lesson('think', 'Think time that varies', f'''
<h3>The applause</h3>
<p>When people applaud after a concert, at first each one claps for himself. It sounds like rain. Sometimes something strange happens: all of a sudden everybody claps in time. Clap. Clap. Clap. Between two claps it is completely quiet, and with each one the hall shakes. The number of people has not changed. The number of claps per minute has even become smaller. But the noise at its loudest is many times as strong.</p>
<p>If all virtual users pause for exactly one second, they clap in time. They all start at the same moment, all of them wait for exactly one second, and all of them come back at the same moment. The server hears silence, then 50 requests at once, then silence.</p>
{viz('k6think')}
<h3>Rain instead of applause</h3>
<p>In the animation each line is a user, and each dot a request. Below there is a count of how many there were in each half second. With the fixed pause the dots stand exactly one below the other. In the busiest half second all 8 come at once, and in others hardly anybody. With the random pause they drift apart from round to round. After four seconds it is only 6 in the busiest half second.</p>
<p>Do not be disappointed that it did not become 1. Four seconds are short. The longer it runs, the more even it becomes. Set the randomness to 90 per cent and look at how quickly it happens then. And with 0 they stay in step for ever.</p>
<p>Why does this matter to you? Because the average is the same in both cases, 8 per second. Two tests with the same average, and in one of them the server has to be able to deal with 8 at once, in the other with 2. With 500 users the difference is 500 or 20. If your server only has 100 connections to the database, one test breaks it and the other does not, and in the report there is the same number of requests per second.</p>
{k6('wl-think', 'A random 0.5 to 1.5 second pause between steps', """
import http from 'k6/http';
import { sleep } from 'k6';

function think(min, max) {
  return min + Math.random() * (max - min);          ## a random number between min and max
}

export const options = { vus: 3, duration: '4s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(think(0.5, 1.5));                            ## reading the menu
  http.get('http://localhost:3333/api/search?q=dosa');
  sleep(think(0.5, 1.5));                            ## choosing
}
""", cut='summary', expect='iteration_duration')}
<h3>Reading the result</h3>
<p>The small function think(min, max) is worth keeping. It takes a random number between 0 and 1, stretches it to the right width and moves it to the right place. Between 0.5 and 1.5 that is 0.5 plus something between 0 and 1.</p>
<p>Three users ran for four seconds. In each round there are two requests and two pauses, on average one second each. So one round takes about 2 seconds, and each user should manage two rounds, six altogether. There were seven, with 14 requests. That is chance: whoever drew several short pauses managed a third one.</p>
<p>Notice where the pauses are. After the menu, since people read there. After the search, since people choose there. Not somewhere at the end because &ldquo;a sleep belongs in there&rdquo;. Each pause has a reason, and in the script it is noted next to it.</p>
{note('The jslib k6-utils library has randomIntBetween and randomItem for this. It is fetched from jslib.k6.io, so on your own computer you can import it from https://jslib.k6.io/k6-utils/1.4.0/index.js. The small think function above does the same job with no download.', 'tip')}
<h3>Is an even random number right</h3>
<p>Real pauses are not evenly spread between 0.5 and 1.5. Most people take about the same time, a few are very quick, and now and then somebody goes to fetch a coffee and comes back after four minutes. If you want to copy this, there is a function in k6-utils for a distribution of this kind. For most tests the simple form is good enough. The step from &ldquo;all the same&rdquo; to &ldquo;a little different&rdquo; is worth a great deal. The step from &ldquo;a little different&rdquo; to &ldquo;exactly as in reality&rdquo; is worth hardly anything.</p>
''', kw=['think time', 'dynamic think time', 'random sleep', 'randomIntBetween'])

K.lesson('pace', 'Pacing: a fixed rhythm per user', f'''
<h3>The bus that waits at the stop</h3>
<p>A bus runs once every 20 minutes. Its route takes 14 minutes. When it is back, the driver has 6 minutes for a coffee. If there is a lot of traffic, the route takes 18, then he has only 2. In this way the bus always leaves on the hour, at twenty past and at twenty to. The passengers can rely on it.</p>
<p>If he always took a coffee break of exactly 6 minutes, no matter how long the trip had taken, then after three slow trips the timetable would be ruined.</p>
<p>This is the difference between think time and pacing. Think time is a fixed coffee break. Pacing is a fixed departure time, and the break is what is left over.</p>
{fx('Pacing in a closed model', eq('iterations per second ≈ VUs ÷ pace'), 'Pacing only works while the journey is shorter than the pace. If the journey takes longer, the user starts late and throughput falls.', key=True)}
{k6('wl-pace', 'Each VU starts a journey every 2 seconds', """
import http from 'k6/http';
import { sleep } from 'k6';

const PACE = 2;                                      ## seconds per journey, per VU

export const options = { vus: 4, duration: '6s' };

export default function () {
  const start = Date.now();
  http.get('http://localhost:3333/api/menu');
  http.get('http://localhost:3333/api/slow?ms=300');
  const used = (Date.now() - start) / 1000;
  sleep(Math.max(0, PACE - used));                   ## wait out the rest of the 2 seconds
}
""", cut='summary', expect='iterations')}
<h3>How the script does it</h3>
<p>At the beginning of the round the script looks at the clock. Then it does its work, two requests, together about 0.31 seconds. Then it looks at the clock again and calculates: how much of the 2 seconds have I used? 0.31. So 1.69 are left, and it sleeps for that long.</p>
<p>Math.max(0, ...) is there for bad days. If the work took 2.4 seconds, then -0.4 would be left over. One cannot sleep for minus 0.4 seconds. So 0 is taken, and the next round starts at once. The bus is late and has no break.</p>
<p>In the result there are 12 rounds in 6 seconds, 1.999 per second. 4 ÷ 2 = 2. You could set your watch by it. Even if the server answered three times as slowly, it would be exactly the same number. Only when the work takes longer than 2 seconds does the pace break down.</p>
<h3>When you need it and when you do not</h3>
<p>You need it if you have a fixed group of users that works in a fixed rhythm. 30 tills in a supermarket that each report their figures every 10 seconds. 200 sensors that send a value every minute. These are not people, and they do not think. They have a clock.</p>
<p>You do not need it with arrival rates. There k6 has the clock in its hand. If you built in a pace there as well, you would only be keeping users busy with waiting.</p>
<p>And notice what the pace hides, too. It keeps the number of rounds constant while the server is getting slower. This is good if you want to compare two versions under the same load. But then look at the response time and not at the throughput. The throughput is what you laid down yourself.</p>
''', kw=['pacing', 'iteration pacing', 'fixed rhythm', 'closed model throughput'])

K.lesson('mix', 'A mix of journeys with weights', f'''
<h3>Drawing lots with weights</h3>
<p>At a fair there is a barrel with 100 lots. 70 are white, 20 are blue, 10 are red. White means &ldquo;You may look at the stalls.&rdquo; Blue means &ldquo;Please ask the man at the information desk something.&rdquo; Red means &ldquo;You buy something.&rdquo; Each visitor draws a lot at the entrance, does what it says, and puts it back at the exit.</p>
<p>You could give this order to 100 volunteers, and the fair would look almost like a real one. Nobody would have to say, &ldquo;You are now a buyer.&rdquo; It comes about by itself.</p>
<p>You have already done this once with nested if questions. If there are three journeys, that is fine. With eight it becomes confusing, and if you change a share, you have to change all the numbers after it as well. The following script does it more elegantly.</p>
{k6('wl-mix', 'Pick a journey: 70 browse, 20 search, 10 order', """
import http from 'k6/http';
import { group } from 'k6';

const MIX = [['browse', 70], ['search', 20], ['order', 10]];  ## from production analytics

function pick() {
  let r = Math.random() * 100;
  for (const [name, weight] of MIX) {
    if (r < weight) return name;
    r -= weight;
  }
  return MIX[0][0];
}

export const options = {
  vus: 5,
  iterations: 200,
  thresholds: {                                      ## count>=0 always passes, it just prints each count
    'http_reqs{group:::browse}': ['count>=0'],
    'http_reqs{group:::search}': ['count>=0'],
    'http_reqs{group:::order}': ['count>=0'],
  },
};

export default function () {
  const journey = pick();
  group(journey, () => {                             ## group name shows the journey in results
    if (journey === 'browse') http.get('http://localhost:3333/api/menu');
    if (journey === 'search') http.get('http://localhost:3333/api/search?q=paneer');
    if (journey === 'order') http.get('http://localhost:3333/api/health');
  });
}
""", cut='summary', expect='http_reqs')}
<h3>How the lot is drawn</h3>
<p>At the top is the list, name and weight. Imagine the 100 lots lying in a row, first the 70 white ones, then the 20 blue ones, then the 10 red ones. A random number is drawn, 83 for example. The function asks, &ldquo;Is it less than 70?&rdquo; No. So it takes 70 away, 13 are left. &ldquo;Is 13 less than 20?&rdquo; Yes. So it is the blue one, search. With 95: minus 70 is 25, not less than 20, minus 20 is 5, less than 10, so order.</p>
<p>The beauty of it is that in the list you only write down the shares. If tomorrow 60, 25, 15 are to be taken, you change three numbers and nothing else. And if you add a fourth journey, one line is enough.</p>
<h3>Did it come out right</h3>
<p>browse 150, search 28, order 22. In per cent 75, 14 and 11. We had wanted 70, 20 and 10. This is further off than in the earlier chapter. Is something wrong?</p>
<p>No, it is chance with a small number. With 200 draws and a share of 20 per cent one expects 40. But 28 to 52 is quite possible. With 20,000 rounds you would be within half a per cent. Remember this for short tests: if one journey only makes up 2 per cent and you do 100 rounds, it may not occur at all. Then a green report means nothing for this journey, since nobody was there.</p>
<p>The rules with count>=0 are the trick from the chapter on metrics. They are always met and only have the purpose of having the lines printed.</p>
{note('Read the three counts in the THRESHOLDS block. They land close to the 70, 20 and 10 percent shares, but not exactly on them, because the choice is random. For an exact mix, use separate scenarios with arrival rates instead.', 'tip')}
<h3>Lots or separate queues</h3>
<p>You know the second way too, a scenario for each journey. Which one is better? If you have a fixed number of users and simply want a colourful mix, take the lots. They are in one place, and the total number is right. If the journeys should not hold each other up, or if each has a rate of its own, &ldquo;browsing 40 per second, ordering 4 per second&rdquo;, take scenarios. The larger and more important the test, the more likely it is that you will want scenarios. For the first weeks the lots are enough.</p>
''', kw=['journey mix', 'weighted scenarios', 'user mix', 'traffic mix', 'group per journey'])

K.lesson('size', 'From analytics to VUs and rates', f'''
<h3>The swimming pool, once again</h3>
<p>Do you remember the manager of the swimming pool? He knew only how many tickets had been sold, and wanted to know how many people were in the water. Here is the same thing for a website, and this time all the way to the finished numbers for your test.</p>
{fx("Little's Law for sessions", eq('concurrent users = sessions per second × average session length (s)'), '36,000 sessions an hour is 10 per second. With a 5 minute session, 10 × 300 = 3,000 users are on the site at once.', key=True)}
<p>A news site reports, &ldquo;In our busiest hour we have 36,000 visits, and each takes 5 minutes on average.&rdquo; 36,000 ÷ 3,600 = 10 visits begin every second. Each stays for 300 seconds. 10 × 300 = 3,000 people are there at the same time.</p>
<p>Now you have two ways to turn this into a test.</p>
<p>Open: constant-arrival-rate with rate: 10. One round is then a complete visit of 5 minutes, with all its pauses. For this you need 3,000 users, plus spare. Closed: constant-vus with 3,000, and each has the pauses of a person. Both give the same load as long as everything is quick. They only differ when it becomes slow, and you know how.</p>
{table(['From analytics', 'Becomes in k6'], [
    ['Peak requests per second per endpoint', 'constant-arrival-rate or ramping-arrival-rate per scenario'],
    ['Concurrent users at peak', 'VUs in constant-vus or the ramping-vus target'],
    ['Average time between page views', 'think time range'],
    ['Share of each journey', 'scenarios with their rates, or weights in one scenario'],
    ['Busiest hour and its shape', 'stages']])}
<h3>If 3,000 is too many</h3>
<p>A round that lasts for 5 minutes and consists mainly of sleeping is a waste. 3,000 users are lying around in the memory of your computer, and most of them are asleep. There is a way out. Ask how many requests per second arrive at the server. If each visit calls up 12 pages, that is 10 × 12 = 120 pages per second. So you can also take a scenario in which a round is one single page, with rate: 120. For this 120 × 0.2 seconds, about 25 users, are enough.</p>
<p>For the server this is nearly the same load. Not exactly the same: 3,000 people keep 3,000 connections and 3,000 sessions open, and 25 users keep 25. If you want to know whether the memory for the sessions is sufficient, you need the large version. If you want to know whether the pages are delivered quickly enough, the small one will do. This is again the question from the beginning, &ldquo;Would the server notice the difference?&rdquo; Now you can see that the answer depends on what you want to know.</p>
{deep('component tests versus end to end tests', '<p>The k6 guide separates two styles. A component test hits only the endpoints that matter, with little or no think time, often to stress one service. Realism matters less there. An end to end test follows a whole user journey with think time and test data, to see what a real user feels. Most teams need both. In a hybrid test, use protocol level scenarios for most of the load and only a few browser VUs, because a browser VU costs far more CPU and memory.</p>')}
<h3>A complete example on one page</h3>
<p>Put together, the plan for this news site is as follows. Busiest hour: Monday, 8 to 9 in the morning. 36,000 visits, so 10 per second. Each visit has 12 pages on average. 70 per cent of the pages are articles, 25 per cent the start page, 5 per cent the search. So three scenarios with arrival rates: articles 84 per second, start page 30, search 6. 5,000 different articles, with the 50 newest being chosen half of the time. Slow rise over 10 minutes, then 40 minutes, then 5 down. Rules: articles p(95) below 300, search below 800, errors below 0.5 per cent, no dropped iterations.</p>
<p>Each of these numbers has a source, and if somebody asks, &ldquo;Why 84?&rdquo;, you can answer, &ldquo;120 times 0.7.&rdquo; This is what separates a load test from a guess.</p>
''', kw=["Little's Law", 'sessions to VUs', 'analytics to load model', 'component vs end to end'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Add a sleep between steps so a VU behaves like a person.</p>',
    '<p>Use random think time, pacing and a weighted mix with groups.</p>',
    '<p>Turn analytics into VUs and rates with Little’s Law, and choose component or end to end tests on purpose.</p>',
    '<p>Build a workload model document with the team, review it against production every quarter, and keep it in code next to the tests.</p>')}
{challenge('wl-ch', 'Make the robot human', 'This script hammers the menu with no pause. Add a random think time between 0.3 and 0.9 seconds after each request, and put the request inside a group named browse.', """
import http from 'k6/http';

export const options = { vus: 2, duration: '3s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
}
""", [('Uses sleep', "src.includes('sleep(')"), ('Uses Math.random for a varying pause', "src.includes('Math.random')"), ('A group named browse', "src.includes(\"group('browse'\") || src.includes('group(\"browse\"')"), ('Far fewer than 100 menu requests', "r.reqLog.length > 0 && (r.M.http_reqs ? r.M.http_reqs.samples.length : 0) < 100")], """
import http from 'k6/http';
import { sleep, group } from 'k6';

export const options = { vus: 2, duration: '3s' };

export default function () {
  group('browse', () => {
    http.get('http://localhost:3333/api/menu');
  });
  sleep(0.3 + Math.random() * 0.6);
}""")}
<h3>A hint for the exercise</h3>
<p>Bring the parts together one after the other, and run the script after each one: first the journeys without a pause, then the mix, then the pauses. If you put it all together at once and the shares are wrong, you do not know whether it comes from drawing the lots or from something else. And with few rounds do not expect exact shares. The check knows about this and allows some room.</p>
{grow('Pause like a person.', 'Mix journeys and pace users.', 'Model traffic from real data.')}
<h3>A wrong belief</h3>
<p>&ldquo;The more realistic, the better.&rdquo; There is a point at which it tips over. Imagine a test with 40 journeys, random mouse movements and simulated weather. Soon nobody can say any more why a number has changed. If the test is as complicated as reality, it is just as difficult to understand as reality. Then you might as well observe reality. A good workload has three to five journeys, sensible pauses, varied data, and one sheet of paper on which every number is explained. Everything beyond this has to earn its place by changing the result.</p>
''', kw=['beginner to expert', 'challenge', 'workload model'])

K.lesson('recap', 'Chapter summary', f'''
<p>Watch a person using a website for five minutes, with their permission, of course. Do not say anything. Write down every click, with the time. Afterwards you will have a small list: what did they do, how long did they pause, where did they go back, where did they change their mind? Compare it with the script that you would have written. Usually the greatest surprise is how long the pauses are and how often somebody goes back.</p>
<p>Then set the average pause that you measured in the animation, up to 2 seconds are possible there, and play with the randomness. From which percentage on do the waves disappear for you? This is the number that you should use in your next script.</p>
{recap([
    '<b>Think time</b>: random pauses between steps, not one fixed sleep.',
    '<b>Pacing</b>: sleep the rest of a fixed interval. Throughput ≈ VUs ÷ pace. Not needed with arrival rates.',
    '<b>Mix</b>: scenarios per journey for an exact mix, or weighted random choice with groups.',
    '<b>Sizing</b>: concurrent users = sessions per second × session length (Little’s Law).',
    '<b>Realism</b>: varied test data, no third party calls, http.batch for parallel requests, model after production.'],
    'Protocols and browser 9.1: WebSockets, gRPC and the browser module.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is think time?', ['Time the server thinks', 'A pause that copies a person reading or typing', 'The test length', 'Time to start k6'], 1, 'Human pause.', 'Use sleep().')
K.quiz('e', 'Why vary think time instead of sleeping exactly 1 s?', ['It is faster', 'So VUs do not move in step and send waves of requests', 'k6 needs it', 'To use less memory'], 1, 'Spread.', 'The docs call it dynamic think time.')
K.quiz('e', 'Which k6 function sends several requests in parallel like a browser?', ['http.batch', 'http.all', 'Promise.race', 'group'], 0, 'Batch.', 'It takes a list of requests.')
K.quiz('m', 'What does pacing control?', ['The number of VUs', 'How often each VU starts a new journey', 'Response time', 'The number of scenarios'], 1, 'Rhythm.', 'It sleeps the rest of a fixed interval.')
K.quiz('m', '4 VUs with a 2 s pace. About how many iterations per second?', ['8', '2', '0.5', '4'], 1, 'VUs ÷ pace.', '4 ÷ 2.')
K.quiz('m', 'When is pacing not needed?', ['With constant-vus', 'With arrival rate executors, which already pace the starts', 'With groups', 'Never'], 1, 'Open model.', 'They start iterations on a timetable.')
K.quiz('m', 'Why should a load test skip third party calls such as analytics?', ['They are slow', 'You must not load servers you do not own without permission', 'k6 cannot call them', 'They are free'], 1, 'Not yours.', 'The k6 guide says to disable them.')
K.quiz('h', 'Which way gives an exact journey mix?', ['Random weights in one scenario', 'A scenario per journey with its own arrival rate', 'One VU', 'Global stages'], 1, 'Scenarios.', 'Random weights land near the mix, not exactly on it.')
K.quiz('h', 'In a hybrid test, why use mostly protocol VUs and few browser VUs?', ['Browser VUs are not allowed', 'A browser VU uses far more CPU and memory on the load generator', 'Protocol VUs are slower', 'For thresholds'], 1, 'Cost.', 'A few browser VUs still measure what users see.')
K.quiz('x', 'Interview: how do you build a workload model for a new load test?', ['Guess the numbers', 'Take peak rates, concurrent users, journey shares and think times from production analytics, convert with Little’s Law, choose open or closed executors, and agree the model with the team', 'Use the default options', 'Use the biggest number possible'], 1, 'Data first.', 'Then review it regularly.')

K.calc('e', '36,000 sessions an hour. How many per second?', '10', 'Divide by 3,600.', ['1 hour = 3600 s.', '36000 ÷ 3600.', eq('10 per second')], check=10)
K.calc('e', '10 sessions per second, each lasts 300 s. How many concurrent users?', '3000', "Little's Law.", ['L = λ × W.', '10 × 300.', eq('3000 users')], check=3000)
K.calc('m', 'Think time random between 0.5 s and 1.5 s. What is the average pause?', '1', 'Middle of the range.', ['(0.5 + 1.5).', '÷ 2.', eq('1 s')], check=1)
K.calc('m', '20 VUs paced at 4 s per journey. About how many journeys per second?', '5', 'VUs ÷ pace.', ['20 VUs.', '4 s pace.', eq('20 ÷ 4 = 5')], check=5)
K.calc('h', 'Journey shares 70, 20 and 10 percent. Total target 50 iterations per second. Rate for the order journey?', '5', 'Share × total.', ['10 percent is the order share.', '0.1 × 50.', eq('5 per second')], check=5)
K.calc('h', 'A journey has 4 requests of 0.2 s and 3 think pauses averaging 1 s. Using 120 VUs, about how many journeys per second?', '30', 'VUs ÷ journey time.', ['Requests: 4 × 0.2 = 0.8 s.', 'Pauses: 3 × 1 = 3 s, total 3.8 s, round to about 4 s.', eq('120 ÷ 4 ≈ 30 per second')], check=120 / 3.8, tol=1.6)

K.must('Think time', 'Random pauses between steps, for example sleep(0.5 + Math.random()), not one fixed value.')
K.must('Pacing', 'Sleep the rest of a fixed interval. Throughput ≈ VUs ÷ pace. Arrival rates do not need it.')
K.must('Journey mix', 'Exact: one scenario per journey. Approximate: weighted random choice with groups.')
K.must("Little's Law", 'Concurrent users = sessions per second × session length.')
K.must('Realism', 'Varied test data, no third party calls, http.batch for parallel requests, profile from production.')

T = K.topic(
    slug='k6-workload', topic='k6-workload', step=(8, 'Load profiles and workloads', 'k6-s8', 'Write every test type as a k6 profile and make the workload realistic.', 'Intermediate'),
    title='Realistic workloads: think time, pacing and mix', short='Workload model', badge='8.2', minutes=40,
    lead='Make a load test behave like real people: random think time, pacing, a weighted mix of journeys, turning analytics into VUs and rates with Little’s Law, and choosing component or end to end tests.',
    desc='k6 workload model, think time, pacing, journey mix, weighted scenarios, Little’s Law, concurrent users, sessions per second, test realism, http.batch',
    summary='Think time, pacing, journey mix and sizing from analytics.',
    keywords=['think time', 'pacing', 'workload model', "Little's Law", 'journey mix'],
    recap='<p>A realistic workload copies how people really use a system: varied pauses, a mix of journeys, varied data and a load level taken from production numbers.</p>',
    added='2026-12-03')
