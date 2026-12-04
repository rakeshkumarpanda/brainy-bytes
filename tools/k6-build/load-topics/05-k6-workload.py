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
{talk('A robot in a loop asks for the menu, the menu, the menu, a hundred times a second, always for the same item, never pausing to read. No real customer does that. Real people read the page, choose different dishes, some only look and leave, and a few place an order. A test that ignores this can be too easy, because the same answer sits in a cache, or too hard, because nobody ever pauses. This chapter turns production facts into a realistic k6 workload.')}
{steps('What makes a workload realistic (from the k6 website testing guide)', [
    'Think time that varies, not the same fixed pause every time.',
    'A mix of journeys in the same proportions as production.',
    'Different test data for each user, not one account and one search word.',
    'The right load model: users for a closed group, arrivals per second for a public site.',
    'Only your own servers: switch off third party calls you do not have permission to load.',
    'Parallel requests where a browser would make them, using http.batch.'])}
''', kw=['realistic workload', 'workload model', 'test realism', 'user behaviour'])

K.lesson('think', 'Think time that varies', f'''
{talk('Think time is the pause while a person reads or types. If every VU sleeps exactly 1 second, they move in step like soldiers marching, and the server sees waves instead of a natural stream. A random pause between a minimum and a maximum spreads them out. The k6 docs call this dynamic think time.')}
{viz('k6think')}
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
{note('The jslib k6-utils library has randomIntBetween and randomItem for this. It is fetched from jslib.k6.io, so on your own computer you can import it from https://jslib.k6.io/k6-utils/1.4.0/index.js. The small think function above does the same job with no download.', 'tip')}
''', kw=['think time', 'dynamic think time', 'random sleep', 'randomIntBetween'])

K.lesson('pace', 'Pacing: a fixed rhythm per user', f'''
{talk('Pacing means each user starts a new journey on a fixed rhythm, for example once every 3 seconds, however fast the journey was. If the journey took 1 second, the user waits 2. If it took 2.5 seconds, the user waits only 0.5. In a closed model this keeps throughput steady, close to VUs divided by the pace. In an open model the arrival rate executor already does this for you, so you do not need it there.')}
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
<p>In this real run 4 VUs with a 2 second pace give close to 2 iterations per second, which is 4 ÷ 2, whatever the response time was.</p>
''', kw=['pacing', 'iteration pacing', 'fixed rhythm', 'closed model throughput'])

K.lesson('mix', 'A mix of journeys with weights', f'''
{talk('Analytics may show that 70 out of 100 visitors only browse, 20 search and 10 place an order. There are two ways to copy that. One is a scenario per journey with its own rate, from chapter 7.1. The other, shown here, is one scenario where each iteration picks a journey at random using the weights. Tags then let you read each journey on its own.')}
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
{note('Read the three counts in the THRESHOLDS block. They land close to the 70, 20 and 10 percent shares, but not exactly on them, because the choice is random. For an exact mix, use separate scenarios with arrival rates instead.', 'tip')}
''', kw=['journey mix', 'weighted scenarios', 'user mix', 'traffic mix', 'group per journey'])

K.lesson('size', 'From analytics to VUs and rates', f'''
{talk('Production analytics usually give you sessions per hour and the average session length. Little’s Law from Foundations 2.2 turns those into concurrent users: users in the system equals arrival rate multiplied by time in the system. For an open model test you use the arrival rate directly. For a closed model you use the concurrent users as VUs, with think time so each VU behaves like one person.')}
{fx("Little's Law for sessions", eq('concurrent users = sessions per second × average session length (s)'), '36,000 sessions an hour is 10 per second. With a 5 minute session, 10 × 300 = 3,000 users are on the site at once.', key=True)}
{table(['From analytics', 'Becomes in k6'], [
    ['Peak requests per second per endpoint', 'constant-arrival-rate or ramping-arrival-rate per scenario'],
    ['Concurrent users at peak', 'VUs in constant-vus or the ramping-vus target'],
    ['Average time between page views', 'think time range'],
    ['Share of each journey', 'scenarios with their rates, or weights in one scenario'],
    ['Busiest hour and its shape', 'stages']])}
{deep('component tests versus end to end tests', '<p>The k6 guide separates two styles. A component test hits only the endpoints that matter, with little or no think time, often to stress one service. Realism matters less there. An end to end test follows a whole user journey with think time and test data, to see what a real user feels. Most teams need both. In a hybrid test, use protocol level scenarios for most of the load and only a few browser VUs, because a browser VU costs far more CPU and memory.</p>')}
''', kw=["Little's Law", 'sessions to VUs', 'analytics to load model', 'component vs end to end'])

K.lesson('levels', 'From beginner to expert', f'''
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
{grow('Pause like a person.', 'Mix journeys and pace users.', 'Model traffic from real data.')}
''', kw=['beginner to expert', 'challenge', 'workload model'])

K.lesson('recap', 'Chapter summary', f'''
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
