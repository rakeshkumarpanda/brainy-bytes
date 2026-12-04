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
{talk('A load test is only as good as the traffic it copies. If real customers mostly browse the menu and only a few order, but your test only places orders, you test the wrong thing. A workload model answers three questions before you write the script: what do users do (the journeys), how often (the mix and the rate), and how long they pause (think time). The answers come from production analytics, logs and the business, never from a guess.')}
{steps('Building a workload model', [
    'List the main user journeys, for example browse the menu, search, log in and order.',
    'From analytics or logs, find how many times each journey happens in the busiest hour.',
    'Work out the mix in percent, for example 70 percent browse, 20 percent search, 10 percent order.',
    'Measure think time: how long people stay on a page before the next click.',
    'Turn it into k6 numbers: VUs with Little’s law, or an arrival rate per journey.'])}
{scene('a restaurant planning a festival night', '<p>A restaurant owner does not plan for the average Tuesday. She looks at last Diwali: how many tables, how long each family stayed, what they ordered. Then she staffs the kitchen for that night plus a little extra. A workload model is the same planning, written down for a load test.</p>')}
''', kw=['workload model', 'user journeys', 'traffic mix', 'think time', 'analytics'])

K.lesson('little', 'Little’s law', f'''
{talk('Little’s law is a simple and very powerful rule. The average number of things inside a system equals the rate they arrive multiplied by how long each one stays. In a shop: if 2 customers arrive every minute and each stays 15 minutes, about 30 customers are inside at any time. For a load test it tells you how many virtual users you need for a target throughput: VUs equal throughput times the time one loop takes, including think time.')}
{fx('Little’s law', eq('L = λ × W'), 'L is how many are in the system, λ (lambda) the arrival rate, W the time each one stays.', key=True)}
{fx('VUs for a closed model test', eq('VUs = throughput × (response time + think time)'), '50 journeys per second × (1.2 s + 3 s) = 210 VUs.')}
{viz('k6little')}
''', kw=["Little's law", 'L = lambda W', 'concurrency', 'throughput', 'think time', 'how many VUs'])

K.lesson('analytics', 'From analytics to concurrent users', f'''
{talk('The k6 guide shows how to get the number from analytics. Take the busiest hour, not the monthly average. Concurrent users equal the sessions in that hour times the average session length in seconds, divided by 3,600 seconds in an hour. In the k6 example a site had 990 sessions of 92 seconds in its peak hour, which gives about 25 users at once, while its monthly average was far below one. Then add a safety margin for growth and surprises.')}
{fx('Concurrent users from analytics', eq('users = hourly sessions × session seconds ÷ 3600'), '990 × 92 ÷ 3600 = 25.3 concurrent users in the peak hour.', key=True)}
{table(['Source', 'What it gives you'], [
    ['Web analytics (Google Analytics 4, Matomo)', 'Sessions per hour, session length, top pages'],
    ['Server or CDN logs', 'Requests per second per endpoint, peaks, status codes'],
    ['APM and tracing (Grafana, Datadog, New Relic)', 'Which endpoints are slow and how often they are called'],
    ['The business', 'Expected growth, marketing campaigns, big days']])}
''', kw=['concurrent users', 'analytics', 'sessions', 'peak hour', 'Google Analytics', 'safety margin'])

K.lesson('mix', 'The traffic mix in a script', f'''
{talk('Real users do different things. A simple way to copy the mix in one script is to pick a journey at random with the right weights. Below, 70 percent of iterations browse, 20 percent search and 10 percent open one dish. Later, in Load modelling, you will learn the cleaner way: one scenario per journey, each with its own rate. The output shows the counter for each journey, and it matches the mix closely.')}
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
''', kw=['traffic mix', 'weighted journeys', 'Math.random', 'Counter', 'user journeys'])

K.lesson('think', 'Think time and pacing', f'''
{talk('Real people pause. They read, type and decide. In k6 the sleep function adds this think time. Without it, each VU fires requests as fast as the server answers, so 10 VUs can behave like hundreds of real people, and the test no longer matches the model. A little randomness helps too, so users do not move in step like soldiers. Pacing is the related idea of keeping each loop to a fixed length, which arrival rate executors do for you.')}
{k6('think', 'Random think time between 1 and 3 seconds', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 3, duration: '6s' };

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(1 + Math.random() * 2);                                     ## pause between 1 and 3 seconds, like a person reading
}
""", cut='summary')}
{note('Compare iteration_duration with http_req_duration in the result. Almost all of each loop is think time, exactly like a real visitor.', 'tip')}
''', kw=['think time', 'sleep', 'random sleep', 'pacing', 'realistic load'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Workload modelling is where performance testing meets the business. Experts spend more time here than writing scripts, because a wrong model makes every later number wrong.')}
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
{grow('Copy real behaviour.', 'Size a test with Little’s law.', 'Own the workload model.')}
''', kw=['workload modelling', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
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
