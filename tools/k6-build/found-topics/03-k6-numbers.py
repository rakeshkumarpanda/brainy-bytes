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
{talk('Ten friends wait for a lift. Nine of them wait 10 seconds. One waits 5 minutes because the lift broke for a moment. The average wait is 39 seconds, a number that nobody actually experienced. Response times work the same way: most requests are quick, a few are very slow, and the average hides both. That is why performance testers use percentiles. The 95th percentile, written p(95), is the time that 95 out of 100 requests beat. If p(95) is 300 ms, only 5 in 100 users waited longer.')}
{viz('k6pct')}
{fx('Percentile', eq('p(N) = the value below which N percent of the sorted times fall'), 'k6 sorts the samples and interpolates between the two nearest values. p(50) is the median.', key=True)}
''', kw=['average', 'mean', 'percentile', 'p(95)', 'p(99)', 'median', 'tail latency'])

K.lesson('trend', 'The trend numbers k6 prints', f'''
{talk('For every time based metric k6 prints avg, min, med, max, p(90) and p(95). These are called trend stats. You can ask for others, such as p(99) or p(99.9), with the summaryTrendStats option, and you can use any of them in a threshold. The script below asks for p(99) and also shows count, which is how many samples there were.')}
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
{note('Look at how far avg sits from med. A big gap means a few slow requests are pulling the average up, which is exactly the tail that percentiles show.', 'tip')}
''', kw=['trend stats', 'summaryTrendStats', 'avg', 'min', 'med', 'max', 'p(90)', 'p(99)', 'count'])

K.lesson('slo', 'SLI, SLO and SLA: turning numbers into promises', f'''
{talk('A number on its own is not good or bad. It needs a goal. Site reliability engineers use three words. A service level indicator, SLI, is what you measure, such as the share of requests faster than 500 ms. A service level objective, SLO, is the goal you set for it, such as 99 percent of requests faster than 500 ms over 30 days. A service level agreement, SLA, is a promise to a customer with a penalty, such as money back if availability falls below 99.9 percent. In k6, an SLO becomes a threshold, so a test passes or fails against the same goal the business cares about.')}
{table(['Word', 'Meaning', 'Example', 'In k6'], [
    ['SLI', 'What you measure', 'Share of searches answered under 500 ms', 'http_req_duration'],
    ['SLO', 'The internal goal', '99 percent of searches under 500 ms', "thresholds: {{ http_req_duration: ['p(99)<500'] }}"],
    ['SLA', 'A contract with a penalty', '99.9 percent uptime or a refund', 'Usually not in the test itself']])}
{fx('Error budget', eq('error budget = 100% − SLO'), 'An SLO of 99.9 percent success allows 0.1 percent failures: 1 in 1,000 requests.')}
''', kw=['SLI', 'SLO', 'SLA', 'error budget', 'service level objective', 'thresholds'])

K.lesson('apdex', 'Apdex and the user’s point of view', f'''
{talk('Apdex is a simple score from 0 to 1 that some monitoring tools use. You pick a target time T. A request faster than T counts as satisfied. A request between T and 4 times T counts as tolerating. Slower requests count as frustrated. The score is satisfied plus half the tolerating, divided by all requests. It turns many numbers into one, which managers like, but it hides detail, so keep the percentiles too.')}
{fx('Apdex', eq('Apdex = (satisfied + tolerating ÷ 2) ÷ total'), 'With T = 500 ms: 800 satisfied, 150 tolerating, 50 frustrated gives (800 + 75) ÷ 1000 = 0.875.', key=True)}
{table(['Apdex', 'Rating often used'], [['0.94 to 1.00', 'Excellent'], ['0.85 to 0.93', 'Good'], ['0.70 to 0.84', 'Fair'], ['0.50 to 0.69', 'Poor'], ['below 0.50', 'Unacceptable']])}
''', kw=['Apdex', 'satisfied', 'tolerating', 'frustrated', 'user satisfaction'])

K.lesson('curve', 'Throughput, latency and the knee', f'''
{talk('As you add users, throughput first rises in a straight line while response times stay flat. Then the system gets busy and response times start to bend upwards. This bend is called the knee. Past the knee, adding users no longer adds throughput: it only adds waiting, and soon errors. Finding the knee is one of the main reasons to run stress and breakpoint tests. The widget below shows why: when a resource is busy most of the time, every extra request waits behind the others.')}
{viz('k6queue', rate=95)}
{steps('Reading a load test like a doctor', [
    'Throughput rises with load: healthy.',
    'Throughput flattens but response time rises: you passed the knee, a resource is full.',
    'Throughput drops and errors appear: the system is overloaded.',
    'Compare with server CPU, memory, database and queue numbers to find which resource is full.'])}
''', kw=['knee', 'throughput vs latency', 'saturation', 'utilisation', 'bottleneck', 'queueing'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Numbers become useful when you know which ones to trust. A beginner reads the average. A tester reads percentiles and error rates. A performance engineer sets SLOs and thresholds and reads the curve. An expert also knows the traps, such as coordinated omission, where a slow system makes the test send fewer requests and hide its own slowness.')}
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
{grow('Look past the average.', 'Read percentiles and set SLOs.', 'Avoid the measurement traps.')}
''', kw=['coordinated omission', 'histograms', 'percentile aggregation', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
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
