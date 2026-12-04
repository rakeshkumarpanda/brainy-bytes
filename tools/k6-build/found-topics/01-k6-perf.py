# Foundations 1.1: what performance testing is and why it matters. Facts checked against ABC News on the HealthCare.gov
# launch memo (6 enrollments on 1 October 2013), Ticketmaster's own statement on the Taylor Swift Eras Tour onsale
# (November 2022: 14 million users and bots, 3.5 billion system requests, four times the previous peak), TechCrunch and
# the ICC on the 2023 Cricket World Cup final (19 November 2023, 59 million peak concurrent viewers on Disney+ Hotstar),
# and the Grafana k6 documentation (grafana/k6-docs, docs/sources/k6/next, December 2026).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, see

K = Kit()

K.lesson('what', 'What performance testing is', f'''
{talk('Imagine your favourite food app on a normal Tuesday. It opens in a second and your order goes through. Now imagine the same app on New Year’s Eve, when a million people order at the same time. Does it still open in a second? Does it crash? Performance testing answers exactly these questions before real customers find out the hard way. We pretend to be many users at once, measure how fast the system answers, and watch what breaks first.')}
{wwh('Performance testing checks how fast, how stable and how scalable a system is when many people use it at the same time.',
     'A system that works for one tester can still fall over for ten thousand customers. Slow pages lose sales, and a crash on a big day can make the news.',
     'A tool such as k6 plays the part of many users (virtual users), sends real requests, measures every response, and compares the numbers with goals you agreed in advance.')}
{scene('a new railway station', '<p>Before a new station opens, engineers do not wait for the first festival rush. They send test trains, count how many people the platforms hold, check that the ticket machines keep up, and time how long a queue takes to clear. Performance testing does the same for software: it rehearses the rush before it happens.</p>')}
{note('Functional testing asks: does it work? Performance testing asks: does it still work, and how fast, when many people use it at once?', 'tip')}
''', kw=['performance testing', 'load testing', 'what is performance testing', 'virtual users', 'non functional testing'])

K.lesson('why', 'Why speed and stability matter', f'''
{talk('Slow systems cost money and trust. On 1 October 2013 the United States launched HealthCare.gov, a website where people could buy health insurance. A government memo later showed that only 6 people managed to enrol on the first day, because the site could not cope with the traffic. In November 2022 Ticketmaster opened presale tickets for Taylor Swift’s Eras Tour. Ticketmaster said 14 million users and bots arrived, making 3.5 billion system requests, four times their previous peak, and the sale broke down for many fans. Good things happen too. On 19 November 2023, during the Cricket World Cup final between India and Australia, Disney+ Hotstar reported 59 million people watching at the same moment, a world record, and the stream held. That kind of success comes from testing at huge scale long before the match.')}
{table(['When', 'What happened', 'The performance lesson'], [
    ['Oct 2013', 'HealthCare.gov: 6 enrolments on day one', 'Test the whole journey at launch scale before launch day'],
    ['Nov 2022', 'Ticketmaster Eras Tour presale: 3.5 billion requests, sale disrupted', 'Plan for the real peak plus bots, not the average day'],
    ['Nov 2023', 'Disney+ Hotstar: 59 million viewers at once, stream held', 'Huge events can succeed when load is rehearsed in advance']])}
{viz('k6queue')}
''', kw=['why performance testing', 'HealthCare.gov', 'Ticketmaster Eras Tour', 'Hotstar World Cup', 'outage', 'cost of slowness'])

K.lesson('words', 'The words every performance tester uses', f'''
{talk('A few words come up again and again. Response time, also called latency, is how long one request takes from asking to getting the full answer. Throughput is how many requests or journeys the system finishes each second. Concurrency is how many users are active at the same moment. Error rate is the share of requests that fail. Utilisation is how busy a resource such as the CPU is, as a percentage. Keep these five in your head and every report will make sense.')}
{table(['Word', 'Plain meaning', 'Typical unit', 'k6 metric'], [
    ['Response time (latency)', 'How long one request takes', 'milliseconds', 'http_req_duration'],
    ['Throughput', 'How much work finishes per second', 'requests per second', 'http_reqs (rate)'],
    ['Concurrency', 'Users active at the same moment', 'virtual users', 'vus'],
    ['Error rate', 'Share of requests that failed', 'percent', 'http_req_failed'],
    ['Utilisation', 'How busy a resource is', 'percent', 'measured on the server, not by k6']])}
{fx('Throughput', eq('throughput = completed requests ÷ seconds'), 'If 6,000 requests finish in 60 seconds, the throughput is 100 requests per second.', key=True)}
{fx('Error rate', eq('error rate = failed requests ÷ all requests × 100'), '12 failures in 4,000 requests is 0.3 percent.')}
''', kw=['latency', 'response time', 'throughput', 'concurrency', 'error rate', 'utilisation', 'requests per second'])

K.lesson('first', 'A first look at k6', f'''
{talk('k6 is a free, open source load testing tool from Grafana Labs. You write the test in JavaScript, and k6 itself is a fast program written in Go. Below is a real k6 script. It plays 5 virtual users for 3 seconds, each one asking the Bytes Cafe practice app for its menu and then pausing for half a second, like a person reading the screen. Press Explain line by line to walk through it, and read the real result under it. You will install k6 and run this yourself in Getting started.')}
{k6('first-look', 'Five users read the menu for three seconds', """
import http from 'k6/http';                                         ## the module that sends HTTP requests
import { check, sleep } from 'k6';                                  ## check tests a response, sleep pauses like a real person

export const options = { vus: 5, duration: '3s' };                  ## 5 virtual users, for 3 seconds

export default function () {                                        ## every VU runs this function again and again
  const res = http.get('http://localhost:3333/api/menu');           ## ask Bytes Cafe for its menu
  check(res, { 'menu loaded': (r) => r.status === 200 });           ## did the server answer 200 OK
  sleep(0.5);                                                       ## think for half a second, then loop
}
""", expect='menu loaded')}
{note('Read the summary from the top: checks first, then http_req_duration with avg, med and p(95), then how many requests and iterations ran. Each chapter teaches one part of it.', 'tip')}
''', kw=['k6', 'Grafana k6', 'first script', 'virtual user', 'end of test summary', 'Bytes Cafe'])

K.lesson('when', 'When to test performance', f'''
{talk('The old habit was to test performance once, just before launch, when it was too late and too expensive to fix anything. Modern teams shift performance testing left: a small smoke test runs on every code change, a load test runs every night or every week, and bigger stress and soak tests run before big events such as a festival sale or an exam result day. Real user monitoring and synthetic checks then watch production, which is sometimes called shifting right.')}
{steps('Where performance testing fits in a project', [
    'Agree performance goals with the business, for example 95 percent of searches under 500 ms.',
    'Write a small k6 smoke test with the first working API and run it in CI on every change.',
    'Add an average load test and run it every night against a test environment that looks like production.',
    'Before a big event, run stress, spike and soak tests and fix what breaks.',
    'In production, watch the same metrics on dashboards and keep improving.'])}
{versus('Old way and modern way', ['Question', 'Old way', 'Modern way'], [
    ['When', 'Once, just before launch', 'Small tests every day, big tests before events'],
    ['Who', 'A separate performance team', 'Developers, testers and SRE together'],
    ['Tooling', 'Heavy GUI tools', 'Tests as code in Git, run in CI'],
    ['Result', 'A report nobody reads', 'Pass or fail rules (thresholds) that stop a bad release']],
    'Performance is a habit, not a single event.')}
''', kw=['shift left', 'when to performance test', 'continuous performance testing', 'CI', 'performance goals', 'SLO'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that many users can make a system slow. A tester can run a k6 script and read the summary. A performance engineer models real traffic, sets goals, runs every test type and finds the bottleneck. An expert designs performance programs for a whole company, connects tests to monitoring and capacity plans, and coaches teams.')}
{ladder(
    '<p>Many people at once can make an app slow or crash. We test that on purpose before it happens.</p>',
    '<p>Run k6 scripts, read response times, throughput and errors, and know the six test types.</p>',
    '<p>Model workloads with Little’s law, design scenarios and thresholds, run tests in CI and find bottlenecks with Grafana.</p>',
    '<p>Plan capacity for big events, run distributed tests at millions of requests per minute and build a performance culture.</p>')}
{grow('Know why performance matters.', 'Test one system well.', 'Lead performance for a company.')}
{deep('performance testing and performance engineering', '<p>Performance testing measures. Performance engineering also fixes and designs: choosing caches, database indexes, connection pools, autoscaling and timeouts so the system is fast by design. Good testers grow into performance engineers by asking why a number is slow, not only what the number is.</p>')}
''', kw=['performance engineer', 'beginner to expert', 'performance engineering', 'capacity planning'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Performance testing</b> checks speed, stability and scalability when many people use a system at once.',
    '<b>Real events</b>: HealthCare.gov 2013 (6 enrolments on day one), Ticketmaster 2022 (3.5 billion requests), Hotstar 2023 (59 million viewers held).',
    '<b>Five words</b>: response time, throughput, concurrency, error rate, utilisation.',
    '<b>k6</b> is open source, scripts are JavaScript, the engine is Go, and a VU runs the default function in a loop.',
    '<b>Shift left</b>: small tests on every change, bigger tests before big events.'],
    'Foundations 1.2: the six test types and when to use each one.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Performance testing mainly checks', ['Whether buttons have the right colour', 'How fast and stable a system is under many users', 'Spelling on the page', 'Whether the code is pretty'], 1, 'Many users at once.', 'Functional testing checks the rest.')
K.quiz('e', 'In k6, a virtual user (VU) is', ['A real person paid to click', 'A simulated user that runs your script in a loop', 'A server', 'A database row'], 1, 'Pretend user.', 'Each VU runs the default function again and again.')
K.quiz('e', 'Throughput means', ['How long one request takes', 'How much work finishes per second', 'How many testers there are', 'The size of the page'], 1, 'Per second.', 'For example 100 requests per second.')
K.quiz('m', 'Which k6 metric holds the response time of each request?', ['http_reqs', 'http_req_duration', 'vus', 'iterations'], 1, 'Duration.', 'http_reqs counts requests, it does not time them.')
K.quiz('m', 'How many people enrolled on HealthCare.gov on its first day in October 2013?', ['6', '6,000', '60,000', '6 million'], 0, 'A very small number.', 'A government memo showed only 6.')
K.quiz('m', 'Why add sleep() in a k6 script?', ['To make k6 faster', 'To act like a real person who pauses between actions', 'To save memory', 'It is required by JavaScript'], 1, 'Think time.', 'Without it each VU hammers the server non stop.')
K.quiz('m', 'What does shifting performance testing left mean?', ['Testing only in production', 'Running small performance tests early and often, for example in CI', 'Moving the tester’s desk', 'Testing on the left half of the screen'], 1, 'Earlier in the project.', 'Problems found early are cheaper to fix.')
K.quiz('h', 'Ticketmaster said its Eras Tour presale got how many system requests?', ['3.5 million', '35 million', '3.5 billion', '350 billion'], 2, 'Billions.', 'Four times its previous peak.')
K.quiz('h', 'k6 scripts are written in', ['Python', 'JavaScript (or TypeScript)', 'Go', 'XML'], 1, 'The engine is Go, the script is not.', 'k6 runs JavaScript inside its own runtime.')
K.quiz('h', 'Utilisation of a server is measured by', ['k6 http_reqs', 'Monitoring on the server, such as CPU percent', 'The number of VUs', 'The test name'], 1, 'k6 sees the outside.', 'Pair k6 results with server monitoring to find the cause.')
K.quiz('x', 'Interview: what is the difference between performance testing and performance engineering?', ['None', 'Testing measures behaviour under load. Engineering also designs and fixes the system so it is fast and scales.', 'Engineering is only about hardware', 'Testing is only manual'], 1, 'Measure or fix.', 'Senior roles are expected to do both.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6,000 requests finish in 60 seconds. What is the throughput in requests per second?', '100', 'Requests over seconds.', ['Completed requests: 6,000.', 'Time: 60 s.', eq('6000 ÷ 60 = 100 requests per second')], check=6000 / 60)
K.calc('e', '12 of 4,000 requests failed. What is the error rate in percent? Give 1 decimal.', '0.3', 'Failed over all, times 100.', ['12 ÷ 4000 = 0.003.', '× 100.', eq('0.3 percent')], check=0.3, tol=0.01)
K.calc('m', 'Five VUs each finish one iteration every 0.51 seconds. About how many iterations run in 3 seconds? Give a whole number.', '29', 'Iterations per VU, times VUs.', ['One VU: 3 ÷ 0.51 = 5.88 iterations.', 'Five VUs: 5 × 5.88 = 29.4.', eq('about 29 iterations (k6 counted 30 because each VU starts one at time 0)')], check=29, tol=1)
K.calc('m', 'A page takes 2.4 seconds. The team wants it under 0.8 seconds. By what percent must it get faster? Give a whole number.', '67', 'Saving over the old time.', ['Saving: 2.4 − 0.8 = 1.6 s.', '1.6 ÷ 2.4 = 0.667.', eq('67 percent faster')], check=67, tol=0.5)
K.calc('h', 'Ticketmaster said 3.5 billion requests were four times its previous peak. What was the previous peak in billions? Give 3 decimals.', '0.875', 'Divide by four.', ['3.5 ÷ 4.', '= 0.875.', eq('0.875 billion, or 875 million requests')], check=0.875)
K.calc('h', '59 million viewers watched at once. If each player asked the server for a new video piece every 4 seconds, how many requests per second is that in millions? Give 2 decimals.', '14.75', 'Viewers divided by seconds per request.', ['59,000,000 ÷ 4.', '= 14,750,000 per second.', eq('14.75 million requests per second')], check=14.75)

K.must('Performance testing', 'Checks speed, stability and scalability under many users, before real customers find the problems.')
K.must('Five words', 'Response time (latency), throughput, concurrency, error rate and utilisation.')
K.must('Real events', 'HealthCare.gov 2013 (6 enrolments on day one), Ticketmaster Eras Tour 2022 (3.5 billion requests), Hotstar World Cup final 2023 (59 million at once).')
K.must('k6', 'Open source tool from Grafana Labs. Scripts in JavaScript, engine in Go, each VU runs the default function in a loop.')
K.must('Shift left', 'Small tests on every change, nightly load tests, big tests before big events, and monitoring in production.')

T = K.topic(
    slug='k6-perf', topic='k6-perf', step=(1, 'Why performance matters', 'k6-f1', 'What performance testing is, the test types and the numbers that matter.', 'Beginner'),
    title='What performance testing is and why it matters', short='Why performance', badge='1.1', minutes=40,
    lead='What performance testing is, real events where speed made the news, the five words every tester uses, a first real k6 script, and where performance testing fits in a project.',
    desc='performance testing, load testing, latency, throughput, concurrency, error rate, HealthCare.gov, Ticketmaster, Hotstar, k6 first script, shift left',
    summary='What performance testing is, with real events, the key words and a first k6 script.',
    keywords=['performance testing', 'load testing', 'latency', 'throughput', 'k6'],
    recap='<p>Performance testing pretends to be many users at once and measures speed and stability before real customers arrive. k6 does it with JavaScript scripts run by a fast Go engine.</p>',
    added='2026-12-03')
