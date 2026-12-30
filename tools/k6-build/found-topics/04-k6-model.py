# Foundations 2.2: modelling the workload. Little's law (L = lambda W) as used in the k6 docs on open and closed models
# and in the k6 guide "Calculate concurrent users for load tests" (concurrent users = hourly sessions x average session
# duration / 3600, worked example 990 sessions x 92 s / 3600 = 25.3). December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, challenge

K = Kit()

K.lesson('why', 'Why a workload model', f'''
<h3>Practising for the wrong exam</h3>
<p>A pupil has a driving test on Friday. He is afraid of it, so he practises every evening for two weeks. He practises parking. Forwards, backwards, between two bins, in the dark. On Friday he can park better than his teacher. The test takes 45 minutes, and 43 of them are spent driving through the city, turning left, giving way to others, joining the motorway. At the end he has to park once. He fails at the second roundabout.</p>
<p>He was not lazy. He practised a great deal, only he practised something that hardly comes up. Before the first evening he should have asked one question: what does this test consist of, and how much of each part?</p>
<h3>The same mistake in a load test</h3>
<p>A team wants to test a food shop. Somebody says, &ldquo;Paying is the most important thing,&rdquo; and so the test places orders, 200 per second. The database groans, everybody works for three weeks and makes ordering faster. Then the evening of the festival comes. Out of 100 visitors 70 only look at the menu, 20 search for something, and 10 order. The page with the menu loads 40 pictures for each visitor, and nobody has ever tested it. It falls over at a quarter past seven.</p>
<p>This is why there is one step before the first line of a script. You write down how the real visitors behave. This description is called a workload model. The word sounds bigger than it is. On one sheet of paper there are three answers. What do people do? How often do they do it? And how long do they pause in between?</p>
{steps('Building a workload model', [
    'List the main user journeys, for example browse the menu, search, log in and order.',
    'From analytics or logs, find how many times each journey happens in the busiest hour.',
    'Work out the mix in percent, for example 70 percent browse, 20 percent search, 10 percent order.',
    'Measure think time: how long people stay on a page before the next click.',
    'Turn it into k6 numbers: VUs with Little’s law, or an arrival rate per journey.'])}
<h3>The five steps with real numbers</h3>
<p>Let us go through it with our food shop, so that you can see how small this work is.</p>
<p>First, the journeys. You write down what people come for. You do not list every button. Three or four journeys are enough at the beginning: look at the menu, search, order. Second, you look into the records of the busiest hour. Last Friday between 7 and 8 there were 8,400 visits to the menu, 2,400 searches and 1,200 orders. Together 12,000.</p>
<p>Third, the mix. 8,400 ÷ 12,000 = 70 per cent, 2,400 ÷ 12,000 = 20, and 1,200 ÷ 12,000 = 10. Now you no longer have to argue about how important paying is. You know how frequent it is. Fourth, the pauses. In the records you see that somebody who opens the menu clicks on something after 25 seconds on average. People read. Fifth, you turn it into numbers for k6. That is what the next lesson is about, and it is one multiplication.</p>
{scene('a restaurant planning a festival night', '<p>A restaurant owner does not plan for the average Tuesday. She looks at last Diwali: how many tables, how long each family stayed, what they ordered. Then she staffs the kitchen for that night plus a little extra. A workload model is the same planning, written down for a load test.</p>')}
<h3>What the restaurant owner does cleverly</h3>
<p>Notice what she looks at. Not the average over the year. Not what she feels. She takes the hardest night that she has already had, counts tables, minutes and dishes, and adds something on top.</p>
<p>And notice &ldquo;how long each family stayed&rdquo;. Two evenings can have the same number of guests and be completely different. If 100 families come and each stays for one hour, half as many tables are needed as if each stays for two. The number of guests is the same, and the room is twice as full. This is exactly the relationship that the next lesson turns into a formula.</p>
<p>There is one more thing to say about guessing. Sometimes there are no records, because the system is new. Then guess, but guess openly. Write down, &ldquo;We assume 500 visitors in the busiest hour, because the old shop had 300.&rdquo; A written assumption can be corrected after two weeks. One that nobody has written down turns into a fact without anybody noticing.</p>
''', kw=['workload model', 'user journeys', 'traffic mix', 'think time', 'analytics'])

K.lesson('little', 'Little’s law', f'''
<h3>The barber with three chairs</h3>
<p>A barber cuts hair. Every 10 minutes a customer comes in, so 6 in one hour. Each one stays for half an hour, from the hello to the payment. How many customers are in the shop at any time?</p>
<p>Think about it with your fingers. At 10:00 somebody comes in, and stays until 10:30. At 10:10 the second, until 10:40. At 10:20 the third, until 10:50. At 10:30 the first leaves and the fourth comes. From then on there are always three. So the barber needs three chairs.</p>
<p>You could have calculated it as well. 6 customers per hour times half an hour is 3. Or: one customer every 10 minutes and a stay of 30 minutes, 30 ÷ 10 = 3. This is the whole of Little&rsquo;s law. How many are inside is equal to how quickly they arrive, times how long each one stays.</p>
{fx('Little’s law', eq('L = λ × W'), 'L is how many are in the system, λ (lambda) the arrival rate, W the time each one stays.', key=True)}
<p>L is how many are inside. The Greek letter λ, pronounced lambda, is how many arrive per unit of time. W is how long each one stays. Only one thing you have to watch out for: both must use the same unit. If you count arrivals per minute, the stay has to be in minutes too. Six per hour times 30 minutes would be 180, and so many people have never fitted into a barber&rsquo;s shop.</p>
<h3>Why this law is so astonishing</h3>
<p>It was proved in 1961 by John Little. What is special about it is what it does not ask for. It does not matter whether the customers come evenly or in groups. It does not matter whether one stays for five minutes and another for two hours, as long as you take the average. It does not matter whether there is one barber or ten. It always holds as long as in the long run as many leave as come in. It works for barbers, for car parks, for hospitals, for the plates in a canteen, and for the requests in a server.</p>
<p>And you can turn it round. If you know two of the three, you have the third. A car park has 200 cars at any time, and 50 come per hour. How long does one car stay? 200 ÷ 50 = 4 hours. Nobody had to stand there with a stopwatch.</p>
<h3>How many virtual users do I need</h3>
<p>In a load test the question is usually this: &ldquo;In the busiest hour we have 50 journeys per second. How many virtual users do I have to start so that exactly this comes out?&rdquo;</p>
<p>A virtual user is a customer who comes back into the shop as soon as he has left. He does his journey, pauses, and begins again. So &ldquo;how long one stays&rdquo; is the time of the journey plus the pause.</p>
{fx('VUs for a closed model test', eq('VUs = throughput × (response time + think time)'), '50 journeys per second × (1.2 s + 3 s) = 210 VUs.')}
<p>50 journeys per second. The requests of one journey need 1.2 seconds, and the person pauses for 3 seconds. One round takes 4.2 seconds. 50 × 4.2 = 210. So we need 210 virtual users.</p>
{viz('k6little')}
<h3>Follow the calculation from the other side</h3>
<p>The animation does it in small steps, and one of them is worth stopping at. One single virtual user manages 1 ÷ 4.2 = 0.238 journeys per second. So about one every four seconds. If one manages about a quarter, you need about four times as many users as journeys. This is the same calculation, only you can feel it better.</p>
<p>Now take the second suggestion and set the think time to 0. The number falls from 210 to 60. &ldquo;Wonderful,&rdquo; some people say, &ldquo;then we need fewer users!&rdquo; It is the same number of journeys per second, that is true. But 60 people who never pause do not exist. And there is a real difference as well: each real visitor keeps a connection, a session, a basket. 210 people leave 210 baskets open. If you test with 60, you will not notice that the memory for the baskets is full at 150.</p>
<p>Play with the first slider too. Set the time for one journey from 1.2 to 5 seconds and leave the rest. Now you need 400 users. This is what happens when the server becomes slow. If you do not start more users, the number of journeys falls: 210 ÷ 8 = 26 per second. So the test puts less pressure on the server precisely when the server is having a hard time. This is a trap that has its own chapter in the section on load. For now it is enough that you have seen it once.</p>
<h3>A quick check for every result</h3>
<p>The law is not only for planning. Use it afterwards as well. k6 tells you how many users there were, how many rounds per second were finished, and how long one round took. Multiply the last two. If the number of users does not come out, something about your picture is wrong. Take the first script in this subject: 9.79 rounds per second and 0.5106 seconds per round give 5.0. There were 5 users. It fits.</p>
''', kw=["Little's law", 'L = lambda W', 'concurrency', 'throughput', 'think time', 'how many VUs'])

K.lesson('analytics', 'From analytics to concurrent users', f'''
<h3>How full is the swimming pool</h3>
<p>The manager of a swimming pool wants to know how many people are in the water at the same time. At the cash desk he sees only one thing: how many tickets were sold. On Saturday between 3 and 4 there were 300. So are there 300 people in the pool? No. Some stay for one hour, others for ten minutes. He asks a few, and on average they stay for 40 minutes.</p>
<p>Now you know the law from the lesson before. 300 per hour, that is 5 per minute. 5 × 40 = 200. So there are about 200 people in the water at the same time. If he had simply taken the 300 tickets, he would have hired too many lifeguards. If he had divided the tickets for the whole month by all its hours, he would have come to 12 and would have hired one.</p>
<h3>From the statistics to a number of users</h3>
<p>A website has a cash desk as well. It is a tool that counts visits, for example Google Analytics or Matomo. A visit is called a session there. You look for two numbers: how many sessions there were in the busiest hour, and how many seconds one lasted on average.</p>
{fx('Concurrent users from analytics', eq('users = hourly sessions × session seconds ÷ 3600'), '990 × 92 ÷ 3600 = 25.3 concurrent users in the peak hour.', key=True)}
<p>The division by 3,600 is there because an hour has 3,600 seconds, and the length is given in seconds. It is Little&rsquo;s law once again: sessions per second times seconds per session.</p>
<p>The example in the guide by k6 is about a real website. In its busiest hour it had 990 sessions of 92 seconds each. 990 × 92 = 91,080, divided by 3,600 is 25.3. So about 25 people were there at the same time. If you take the average over the entire month instead, less than one comes out. Both numbers are correct. Only one of them helps you.</p>
<h3>The trap with the average</h3>
<p>Let us look at this more closely, since it is the most frequent mistake of all. A shop says, &ldquo;We have 1.2 million visitors a month.&rdquo; This is impressive. Divided by 30 days and 24 hours it is 1,667 per hour. With 3 minutes per visit that is 83 at the same time. So one tests with 100 and is satisfied.</p>
<p>But people sleep. At four in the morning there are 40 visitors, at eight in the evening 6,000. On a Sunday evening shortly before Christmas 14,000. 14,000 × 180 ÷ 3,600 = 700 at the same time. The test with 100 was a test for a Wednesday morning. It is as if you had bought a coat for the average temperature of the year.</p>
<p>So always take the busiest hour of the busiest day. And if you can, look inside this hour too. If an email with an offer goes out at 8 o&rsquo;clock, then half of the visitors of this hour come within the first ten minutes.</p>
{table(['Source', 'What it gives you'], [
    ['Web analytics (Google Analytics 4, Matomo)', 'Sessions per hour, session length, top pages'],
    ['Server or CDN logs', 'Requests per second per endpoint, peaks, status codes'],
    ['APM and tracing (Grafana, Datadog, New Relic)', 'Which endpoints are slow and how often they are called'],
    ['The business', 'Expected growth, marketing campaigns, big days']])}
<h3>Four witnesses</h3>
<p>The table lists four sources, and it is best to question all of them, like witnesses after an accident. Each has seen something different. The visitor statistics know how long people stay, but they do not see programs that visit your page, and they do not see visitors who block the counting. The records of the server see everything, every single request, but they do not know which of them belong together to one person. The tools that look inside the program know what is slow. And the business knows something that is not in any record: &ldquo;In March we are opening in three new cities.&rdquo;</p>
<p>If the witnesses contradict each other, that is not a nuisance but a find. The statistics say 6,000 visits, the server says 30,000. Where do the others come from? Perhaps from an app that nobody thought of. Perhaps from a program that reads your prices every minute. Both belong in your model, since your server has to serve them too.</p>
<p>At the end you add a margin. How much depends on what is coming. If you grow by 5 per cent a month, and the test is supposed to hold for half a year, then you need about a third more. For a campaign ask the people who are planning it. And write down why you chose this number. In a year somebody will ask, and it will be you.</p>
''', kw=['concurrent users', 'analytics', 'sessions', 'peak hour', 'Google Analytics', 'safety margin'])

K.lesson('mix', 'The traffic mix in a script', f'''
<h3>The ice cream van</h3>
<p>An ice cream seller has three kinds: chocolate, vanilla and lemon. On a hot day he sells 70 scoops of chocolate, 20 of vanilla and 10 of lemon. His nephew is to practise serving, and plays customers for him. If the nephew orders in turn, chocolate, vanilla, lemon, chocolate, vanilla, lemon, he practises something wrong. Lemon is at the very bottom and takes the longest to scoop out. The practice queue becomes longer than the real one ever is, and the chocolate runs out too late.</p>
<p>How could he do it better? He writes numbers from 1 to 100 on slips of paper and puts them into a hat. For each customer he draws one. 1 to 70 means chocolate, 71 to 90 vanilla, 91 to 100 lemon. Nobody can predict what comes next, just as with real people. And in the end the numbers are about right.</p>
<h3>The hat in the script</h3>
<p>This is exactly what the following program does. Math.random() * 100 is the draw from the hat, a number between 0 and 100. Below 70 the virtual user looks at the menu. Below 90, so between 70 and 90, he searches. Otherwise he opens a single dish.</p>
{k6('mix', 'Pick a journey with weights 70, 20 and 10', """
import http from 'k6/http';
import { Counter } from 'k6/metrics';

const browse = new Counter('journey_browse');                       ## one counter per journey, made in the init code
const search = new Counter('journey_search');
const dish = new Counter('journey_dish');

export const options = { vus: 5, iterations: 400 };

export default function () {
  const roll = Math.random() * 100;                                 ## a number from 0 up to 100
  if (roll < 70) {                                                  ## 70 percent of the time
    http.get('http://localhost:3333/api/menu');
    browse.add(1);
  } else if (roll < 90) {                                           ## the next 20 percent
    http.get('http://localhost:3333/api/search?q=dosa');
    search.add(1);
  } else {                                                          ## the last 10 percent
    http.get('http://localhost:3333/api/menu/4');
    dish.add(1);
  }
}
""", cut='summary', expect='journey_browse')}
<p>Pay attention to the order of the questions. The second line asks &ldquo;below 90&rdquo;, and not &ldquo;between 70 and 90&rdquo;. This is enough because it is only reached if the number was not below 70. Beginners often write 20 here because the share is 20 per cent. Then the search would never happen, since every number below 20 has already been caught by the first question.</p>
<p>The counters at the top are three small tally lists, one per journey. k6 does not know what &ldquo;browse&rdquo; means to you. It only sees requests. If you want to know afterwards how often each journey took place, you have to count for yourself. A counter must be created at the very top, outside the function, because k6 has to know all its metrics before the start.</p>
<h3>Does it come out right</h3>
<p>400 rounds were made. In the result: browse 285, search 79, dish 36. Together 400. In per cent this is 71.25, 19.75 and 9. We had wanted 70, 20 and 10. Close, and not exact, and this is as it should be. If you toss a coin 400 times, you do not get heads 200 times either. With 40,000 rounds the difference would be almost gone.</p>
<p>But look at another number, and be surprised for a moment. 536 requests per second, with only 5 virtual users! How can this be? There is no pause in the script. One round takes 9.27 milliseconds, so one user manages 1,000 ÷ 9.27 = 108 rounds per second. Times 5 that is 539. Little&rsquo;s law again. Five people cannot click 108 times per second, of course. What we have here is not five visitors. If a real visitor makes one request every five seconds, it is as many as 2,700 of them. The script shows the mix well, and it does not show people yet. What is missing comes in the next lesson.</p>
<h3>A cleaner way for later</h3>
<p>Drawing from a hat is good for the beginning, and it has a weakness. If looking at the menu becomes slow, then the users are stuck there longer, and so fewer searches take place too. The journeys hold each other up, although in real life they have nothing to do with each other. In the section on load you will learn scenarios. There each journey gets its own group of users and its own pace. Like two cash desks, where a long queue at one does not slow down the other.</p>
''', kw=['traffic mix', 'weighted journeys', 'Math.random', 'Counter', 'user journeys'])

K.lesson('think', 'Think time and pacing', f'''
<h3>A conversation with pauses</h3>
<p>Listen to two people talking. One asks something, the other thinks, answers, takes a sip of tea. In an hour of conversation there is perhaps half an hour in which nobody says anything at all. If you cut out all the pauses, the hour would take 30 minutes, and it would sound like two machines.</p>
<p>Somebody who visits a website is quiet for most of the time as well. The page appears after 0.3 seconds. Then the person reads for 25 seconds. During this time the server has nothing to do with them. This silence is called think time.</p>
<p>Suppose that you leave it out in the script. Then the virtual user reads the whole menu in 0 seconds and clicks on. In the time in which a person makes one request, he makes 80. So ten virtual users become 800 people. The test shows a disaster at &ldquo;10 users&rdquo;, and everybody runs around in panic, although in real life nothing would have happened. The opposite is possible as well. Somebody calculates with Little&rsquo;s law and forgets that the script has no pause. Then nothing fits together any more.</p>
{k6('think', 'Random think time between 1 and 3 seconds', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 3, duration: '6s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1 + Math.random() * 2);                                     ## pause between 1 and 3 seconds, like a person reading
}
""", cut='summary')}
<h3>Why the pause is not always the same</h3>
<p>In the script it says sleep(1 + Math.random() * 2). Math.random() gives a number between 0 and 1. Times 2 it is between 0 and 2. Plus 1 it is between 1 and 3. So each pause lasts between one and three seconds, two on average.</p>
<p>Why not simply sleep(2)? Think of soldiers walking across a bridge. If they all walk in step, all the feet come down at the same time, and the bridge begins to swing. This is why they are told to walk out of step on bridges. If 500 virtual users all start at the same second and all pause for exactly two seconds, then 500 requests come at once every two seconds, and in between there is silence. The server sees a hammer. Real visitors are like rain. A little chance is enough to turn the hammer into rain.</p>
<h3>Checking the result</h3>
<p>In the result one round lasts 2.12 seconds on average, the shortest 1.01 and the longest 2.93. This suits a pause between 1 and 3, since the request itself needs only 9 milliseconds. There were 10 rounds. Check with the law: 1.34 rounds per second times 2.12 seconds is 2.8, so almost the 3 users that we started. The little that is missing comes from the end, when one user had already finished and the others were still pausing.</p>
<p>And compare with the lesson before. There 5 users without a pause made 536 requests per second. Here 3 users with a pause make 1.3. The only difference is one line. There is hardly any other line in a load test that changes so much.</p>
{note('Compare iteration_duration with http_req_duration in the result. Almost all of each loop is think time, exactly like a real visitor.', 'tip')}
<h3>How long should the pause be</h3>
<p>Take it from your records, just like everything else. If you do not have any, sit down next to somebody who does not know the page, and look at the clock. A menu with pictures takes 20 to 30 seconds. A form takes a minute. A confirmation is clicked away in three seconds. In a script for a real test the pauses are therefore different from step to step.</p>
<p>And there is one case in which you really do leave out the pause: when no people are involved. A program that fetches data from another program does not drink tea. If you want to know how many requests the interface can bear, you do not need a pause. Only then please do not speak of &ldquo;users&rdquo; in the report. Say &ldquo;requests per second&rdquo;.</p>
<p>A related word is pacing. It means that each round should take a fixed time altogether, for example 10 seconds. If the requests took 3, one pauses for 7, if they took 4, for 6. So the rhythm stays the same even if the server becomes slower. In k6 you do not have to calculate this yourself. There are executors that keep the rhythm, and you will meet them in the section on load.</p>
''', kw=['think time', 'sleep', 'random sleep', 'pacing', 'realistic load'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Copy what real people do, how many do it and how long they pause.</p>',
    '<p>Use Little’s law and analytics to work out VUs, and add think time.</p>',
    '<p>Build a mix of journeys from logs, use one scenario per journey, and add margins for growth.</p>',
    '<p>Model seasonality, bots and caches, and keep the model updated from production data after every big event.</p>')}
{challenge('model-vus', 'Size a test with Little’s law', 'The goal is about 10 journeys per second. One journey takes about 0.01 s and the think time is 1 s. Set vus with Little’s law (round up) and keep the duration at 10s.', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 1, duration: '10s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1);
}
""", [('vus is between 10 and 11', 'r.options.vus >= 10 && r.options.vus <= 11'), ('Throughput reached about 10 iterations per second', 'r.M.iterations.samples.length / r.end > 9')], """
// VUs = 10 per second × (0.01 s + 1 s) = 10.1, so 10 or 11 VUs
export const options = { vus: 11, duration: '10s' };""")}
<h3>A hint for the exercise</h3>
<p>Do it in the same order as at the barber&rsquo;s. How many journeys per second are wanted? How long does one round take, the requests and the pause together? Multiply. Only then write the number into the script. If the check says that it does not fit, take the result and calculate backwards: users divided by the length of one round gives the journeys per second. The difference shows you which of the two numbers you had wrong.</p>
{grow('Copy real behaviour.', 'Size a test with Little’s law.', 'Own the workload model.')}
<h3>A wrong belief</h3>
<p>&ldquo;We have 10,000 users, so we test with 10,000 virtual users.&rdquo; The first 10,000 are people who have an account. How many of them are there at eight o&rsquo;clock on a Friday evening, and how long do they stay? If 2,000 come in the hour and stay for 3 minutes, it is 2,000 × 180 ÷ 3,600 = 100. So the test needs 100 virtual users and not 10,000. Somebody who runs it with 10,000 is testing for a disaster that will never happen, and will buy servers for it. The word &ldquo;user&rdquo; has two completely different meanings here. Whenever you hear it, ask, &ldquo;Users who exist or users who are there at the same time?&rdquo;</p>
''', kw=['workload modelling', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Make a workload model for your own kitchen at home on an ordinary evening. What are the journeys? Fetching a glass of water, warming up something, cooking dinner. How often does each happen between six and nine? How long does each take? Now calculate with Little&rsquo;s law how many people are standing in the kitchen on average. Then compare it with reality. If the number is right, you know why a kitchen can feel full although each person &ldquo;is only in there for a moment&rdquo;.</p>
<p>Then set the animation to these three values for your favourite website: how many people perhaps do something there per second, how long it takes, how long you yourself pause between two clicks. For the last one do not guess. Take a clock and measure yourself for two minutes. Most people are surprised at how long they do nothing.</p>
{recap([
    '<b>Workload model</b>: journeys, mix, rate and think time, taken from real data.',
    '<b>Little’s law</b>: L = λ × W, so VUs = throughput × (response time + think time).',
    '<b>From analytics</b>: users = peak hourly sessions × session seconds ÷ 3600, plus a margin.',
    '<b>Mix</b>: weighted random journeys in one script, or one scenario per journey.',
    '<b>Think time</b>: sleep, with a little randomness, keeps VUs human.'],
    'Foundations 2.3: the tools and how k6 works inside.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Little’s law says L equals', ['λ + W', 'λ × W', 'λ ÷ W', 'W − λ'], 1, 'Rate times time.', 'Things inside = arrival rate × time each stays.')
K.quiz('e', 'Think time is', ['Time the server thinks', 'The pause a real user makes between actions', 'Time to write the script', 'Time k6 takes to start'], 1, 'People pause.', 'In k6 it is sleep().')
K.quiz('e', 'Which hour should a load model be based on?', ['A quiet night hour', 'The busiest hour', 'Any random hour', 'The monthly average'], 1, 'The hard case.', 'Averages hide peaks.')
K.quiz('m', 'Without sleep, 10 VUs usually', ['Act like 10 calm people', 'Send far more requests than 10 real people would', 'Send no requests', 'Crash k6'], 1, 'No pauses.', 'Each VU loops as fast as the server answers.')
K.quiz('m', 'Where do the numbers for a workload model come from?', ['A guess', 'Analytics, logs, APM data and the business', 'The k6 defaults', 'Random numbers'], 1, 'Real data.', 'A wrong model makes every result wrong.')
K.quiz('m', 'A shop has 2 customers arriving per minute, each staying 15 minutes. How many are inside on average?', ['17', '30', '7.5', '2'], 1, 'Multiply.', 'Little’s law: 2 × 15.')
K.quiz('m', 'Why add randomness to think time?', ['To make the script longer', 'So VUs do not move in lockstep like soldiers', 'k6 needs it', 'To use more memory'], 1, 'Real people differ.', 'It spreads the requests more naturally.')
K.quiz('h', 'In the k6 guide, 990 peak hour sessions of 92 s give about how many concurrent users?', ['2.5', '25', '250', '2,500'], 1, '990 × 92 ÷ 3600.', 'About 25.3.')
K.quiz('h', 'If the server gets slower in a closed model test, what happens to throughput?', ['It rises', 'It falls, because each loop takes longer', 'It stays the same', 'It doubles'], 1, 'Little’s law with W growing.', 'Same VUs, longer loops, fewer per second.')
K.quiz('h', 'Which k6 metric type counts how many times each journey ran?', ['Trend', 'Counter', 'Gauge', 'Rate'], 1, 'Adds up.', 'A Counter sums values.')
K.quiz('x', 'Interview: how do you decide the number of VUs for a load test?', ['Pick 100', 'From the target throughput and loop time with Little’s law, using peak hour data, plus a margin, then verify the achieved throughput in the results', 'Ask the developer', 'As many as the laptop allows'], 1, 'Use the law and the data.', 'Then check the result matches the target.')

K.calc('e', 'Arrival rate 2 per minute, each stays 15 minutes. How many are in the system?', '30', 'L = λ × W.', ['λ = 2 per minute.', 'W = 15 minutes.', eq('2 × 15 = 30')], check=30)
K.calc('e', 'Target 50 journeys per second, journey 1.2 s, think 3 s. How many VUs?', '210', 'Throughput × loop time.', ['Loop = 1.2 + 3 = 4.2 s.', '50 × 4.2.', eq('210 VUs')], check=210)
K.calc('m', '990 sessions in the peak hour, 92 s each. How many concurrent users? Give 1 decimal.', '25.3', 'Sessions × seconds ÷ 3600.', ['990 × 92 = 91,080.', '÷ 3600.', eq('25.3 users')], check=990 * 92 / 3600, tol=0.05)
K.calc('m', 'A model has 25.3 users. Add a 50 percent margin and round up. How many VUs?', '38', 'Multiply by 1.5, round up.', ['25.3 × 1.5 = 37.95.', 'Round up.', eq('38 VUs')], check=38)
K.calc('h', '100 VUs each loop in 4 s (1 s request + 3 s think). What throughput in loops per second?', '25', 'VUs ÷ loop time.', ['λ = L ÷ W.', '100 ÷ 4.', eq('25 loops per second')], check=25)
K.calc('h', 'The same 100 VUs, but the request now takes 5 s. What is the new throughput? Give 1 decimal.', '12.5', 'Loop grows to 8 s.', ['Loop = 5 + 3 = 8 s.', '100 ÷ 8.', eq('12.5 loops per second, half the target')], check=12.5)

K.must('Workload model', 'Journeys, mix, rate and think time, all from real data such as analytics, logs and APM.')
K.must('Little’s law', 'L = λ × W. VUs = throughput × (response time + think time).')
K.must('Concurrent users', 'Peak hourly sessions × average session seconds ÷ 3600, then add a safety margin.')
K.must('Think time', 'sleep() with some randomness keeps VUs human. Without it a few VUs act like many people.')
K.must('Closed model effect', 'With fixed VUs, a slower server means longer loops and lower throughput.')

T = K.topic(
    slug='k6-model', topic='k6-model', step=(2, 'Numbers and models', 'k6-f2', 'Percentiles, goals, workload models and the tools.', 'Beginner'),
    title='Workload modelling and Little’s law', short='Workload model', badge='2.2', minutes=45,
    lead='How to copy real traffic: journeys, mix, rate and think time, Little’s law to size a test, concurrent users from analytics, and a weighted mix in one script.',
    desc="workload model, Little's law, concurrent users, think time, traffic mix, analytics, sessions, VUs, pacing",
    summary='Workload modelling, Little’s law, concurrent users from analytics, traffic mix and think time.',
    keywords=["Little's law", 'workload model', 'think time', 'concurrent users', 'traffic mix'],
    recap='<p>Model real traffic from real data, size the test with Little’s law and keep virtual users human with think time.</p>',
    added='2026-12-03')
