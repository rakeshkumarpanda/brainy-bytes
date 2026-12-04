# Foundations 1.1: what performance testing is and why it matters. Facts checked on 2026-12-03 against:
# Ticketmaster Business, "Taylor Swift | The Eras Tour Onsale Explained" (19 Nov 2022): over 3.5 million Verified Fan
# registrations, about 1.5 million sent codes, 3.5 billion total system requests (4 times the previous peak), over 2
# million tickets sold on 15 Nov 2022. Google Cloud blog "Bringing Pokemon GO to life on Google Cloud" (29 Sep 2016):
# traffic reached 50 times the target, 10 times the worst case estimate. NPR, "The number 6 says it all about the
# HealthCare.gov rollout" (27 Dec 2013): six people enrolled on the first day. Think with Google: as page load time goes
# from 1 s to 3 s, the probability of bounce increases 32 percent. Apache JMeter README and user manual (5.6.3).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, stack

chapter('jm-intro')
K = Kit()

K.code('wait', r'''
# How long does a shopper wait when a server is busy? A tiny model of one checkout counter.
work_ms = 40                      # time to serve one request when nobody else is waiting
for waiting in [0, 5, 20, 100]:   # requests already in the line
    wait = work_ms * (waiting + 1)
    print(f"{waiting:3d} in line -> this request takes {wait:5d} ms")
''')

K.code('lost', r'''
# A shop gets 10,000 visitors an hour. If a page gets slower, more people leave.
visitors = 10000
for load_s, leave_pct in [(1, 10), (3, 13.2), (5, 18)]:   # made up bounce rates for practice
    stay = visitors * (100 - leave_pct) / 100
    print(f"page loads in {load_s} s: {leave_pct:4.1f}% leave, {stay:7.0f} visitors stay")
''')

K.code('cap', r'''
# Capacity of a server: workers x (1000 / work time in ms) requests per second
def capacity(workers, work_ms):
    return workers * 1000 / work_ms

print("8 workers, 40 ms each :", capacity(8, 40), "requests per second")
print("16 workers, 40 ms each:", capacity(16, 40), "requests per second")
need = 300
print("Enough for 300 per second with 8 workers?", capacity(8, 40) >= need)
''')

K.lesson('what', 'What performance testing is', f'''
{talk('Think about the day exam results come out, or the minute a big sale opens. Thousands of people press the same button at the same time. Some websites answer in a blink. Others spin for a minute and then show an error. Performance testing is how teams find out, before that day, how their system behaves when many people use it at once. Instead of real people, a tool like Apache JMeter creates virtual users. Each one is a small program that clicks through the site like a person would. The tool measures how fast each answer comes back, how many answers per second the system can give, and how many fail.')}
{wwh('Performance testing checks how fast, how stable and how big a load a system can handle, by sending it traffic from many virtual users and measuring the answers.',
     'Slow or crashing systems lose customers, money and trust, and the busiest days are exactly the days they fail. Testing finds the limit before real users do.',
     'A tool such as JMeter runs many virtual users at once. Each sends requests like a real user. The tool records response times, throughput and errors, and you compare them with targets.')}
{scene('the school canteen at lunch', '<p>At 1 PM the whole school arrives at the canteen at once. With two counters, the line grows, food gets cold and some children give up and leave. The canteen manager could test this before the first day: send 300 children at once in a practice run, time how long each one waits, and count how many leave. That practice run is a performance test. Adding a third counter and timing again is tuning.</p>')}
{note('Functional testing asks: does the button work? Performance testing asks: does it still work, and how fast, when 10,000 people press it in the same minute?', 'tip')}
''', kw=['performance testing', 'virtual users', 'load', 'response time', 'non functional testing'])

K.lesson('why', 'Why it matters: real launch day stories', f'''
{talk('Real stories show why this matters. On 15 November 2022 Ticketmaster opened the presale for Taylor Swift’s Eras Tour. Its own statement says the system saw 3.5 billion total system requests, four times its previous peak, and the sale became front page news for the wrong reasons. In July 2016 Pokemon GO launched and, as Google Cloud later wrote, player traffic reached 50 times the target and ten times the worst case the team had planned for. On 1 October 2013 the US HealthCare.gov site opened, and news reports later said only six people managed to enrol on the first day. Speed also matters on normal days. Google’s research says that as a mobile page takes 3 seconds instead of 1, the chance a visitor leaves goes up by 32 percent.')}
{table(['When', 'What happened', 'What a performance test would have shown'], [
    ['15 Nov 2022', 'Ticketmaster Eras Tour presale: 3.5 billion system requests, 4 times its previous peak (Ticketmaster statement, 19 Nov 2022).', 'How the queue and sale systems behave far above the old peak, and where they break.'],
    ['July 2016', 'Pokemon GO launch: traffic reached 50 times the target and 10 times the worst case estimate (Google Cloud blog, Sep 2016).', 'A breakpoint test shows the real limit, so scaling plans are not based on hope.'],
    ['1 Oct 2013', 'HealthCare.gov launch: six people enrolled on the first day (NPR, Dec 2013).', 'End to end load tests of the full sign up journey before launch day.'],
    ['Every day', 'Going from 1 s to 3 s page load raises the chance of a bounce by 32 percent (Think with Google).', 'Response time targets at normal load, checked in every release.']])}
{viz('jmsale')}
{run('wait')}
{run('lost')}
''', kw=['Ticketmaster', 'Eras Tour', 'Pokemon GO', 'HealthCare.gov', 'outage', 'bounce rate', 'business impact'])

K.lesson('words', 'The basic words: load, virtual user, request, response', f'''
{talk('A few words come up again and again. A request is one message to the server, such as open the home page. A response is the answer. Response time is the time from sending the request to getting the whole answer back. A virtual user, also called a thread in JMeter, is one simulated person who sends requests one after another. Load is how much work you put on the system, usually measured in virtual users or in requests per second. Throughput is how many requests the system finishes per second. Capacity is the most throughput it can give while still meeting its targets.')}
{table(['Word', 'Plain meaning', 'Example'], [
    ['Request', 'One message to the server', 'GET /api/products'],
    ['Response time', 'Time until the full answer arrives', '230 ms'],
    ['Virtual user (thread)', 'A simulated person running a script', '100 threads in JMeter'],
    ['Load', 'How much work is put on the system', '100 users or 50 requests per second'],
    ['Throughput', 'Requests finished per second', '48.5 per second'],
    ['Error rate', 'Share of requests that failed', '0.4 percent'],
    ['Capacity', 'Most throughput while targets are still met', '200 requests per second']])}
{run('cap')}
{note('A virtual user is not a real browser. JMeter sends the same HTTP requests a browser would, but it does not draw the page or run its JavaScript. That is why one computer can run hundreds of them.', 'warn')}
''', kw=['request', 'response time', 'virtual user', 'thread', 'load', 'throughput', 'capacity', 'error rate'])

K.lesson('jmeter', 'Where JMeter fits', f'''
{talk('Apache JMeter is a free, open source load testing tool written in Java and run by the Apache Software Foundation. Stefano Mazzocchi first wrote it to test the performance of the Apache JServ web server, and it became a top level Apache project in November 2011. It can test websites and APIs over HTTP and HTTPS, databases through JDBC, FTP, LDAP, mail servers, message queues through JMS and plain TCP. The current release is 5.6.3. You build a test plan in its window, then run the real load from the command line. Other tools exist. Gatling and k6 write tests as code, LoadRunner is a paid enterprise tool, and Locust uses Python. Brainy Bytes has a separate k6 subject in the same Performance Testing group.')}
{versus('JMeter and other load tools', ['Tool', 'How you write tests', 'Cost', 'Good at'], [
    ['Apache JMeter', 'GUI tree saved as a .jmx file, Groovy for scripts', 'Free, open source (Apache 2.0)', 'Many protocols, big community, plugins'],
    ['Grafana k6', 'JavaScript files', 'Free tool, paid cloud', 'Developer friendly tests as code'],
    ['Gatling', 'Java, Kotlin or Scala code', 'Free tool, paid enterprise', 'Very efficient load from one machine'],
    ['Locust', 'Python code', 'Free, open source', 'Python teams, custom behaviour'],
    ['OpenText LoadRunner', 'Scripts in C and other languages', 'Paid', 'Large enterprises and many protocols']],
    'JMeter is a safe first tool because it needs no coding to start, covers many protocols and is used in a very large number of companies.')}
{stack([
    ('Apache JMeter 5.6.3', 'Builds and runs load tests, writes results and HTML reports', 'The main tool of this subject'),
    ('Java (JDK 17 or 21)', 'JMeter is a Java program, so it needs Java to run', 'Always, installed first'),
    ('JMeter Plugins Manager', 'Adds extra thread groups, graphs and samplers', 'When the built in elements are not enough'),
    ('InfluxDB and Grafana', 'Show live graphs while a test runs', 'Long or shared test runs'),
    ('Jenkins or GitHub Actions', 'Run the test automatically on every release', 'When performance is part of CI/CD')])}
{see('jmeter', 'jm-install', 'Install Java and JMeter', 'The Setup section installs everything step by step on Windows, macOS and Linux.')}
''', kw=['Apache JMeter', 'open source', 'Java', 'protocols', 'k6', 'Gatling', 'LoadRunner', 'Locust'])

K.lesson('roles', 'Who does performance testing, and the practice rule', f'''
{talk('In a company, performance testers and performance engineers plan and run these tests, but developers, QA engineers, site reliability engineers and DevOps engineers all take part. Testers design the workload and scripts. Developers fix slow code. Database and infrastructure people tune servers. One rule matters more than any other. Only load test systems you own, or that you have written permission to test. A load test sends a lot of traffic, and against someone else’s site it looks exactly like an attack and can break the law. In this subject every test runs against Brainy Shop, a tiny practice shop you download and run on your own computer.')}
{note('Never point a load test at a website you do not own or have written permission to test. Heavy traffic to someone else’s server can take it down and may be illegal. Use the Brainy Shop practice server on your own computer.', 'warn')}
{table(['Role', 'What they do in performance work'], [
    ['Performance tester', 'Writes scripts, prepares data, runs tests, reports numbers'],
    ['Performance engineer', 'Finds bottlenecks, tunes code, databases and servers, plans capacity'],
    ['Developer', 'Fixes slow queries and code, adds caching'],
    ['SRE or DevOps engineer', 'Monitors servers, scales them, puts tests in CI/CD pipelines'],
    ['Product owner', 'Agrees the targets, for example 95 percent of pages under 2 seconds']])}
''', kw=['performance engineer', 'roles', 'ethics', 'permission', 'practice server'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows what a load test is and why slow systems lose users. A student can run JMeter, read response times and spot when errors start. A professional plans tests from real traffic, writes targets as percentiles, and finds the bottleneck. An expert designs capacity plans, builds performance checks into every release, and explains results to managers in money and risk.')}
{ladder(
    '<p>Many people at once can make a website slow. A load test tries it first with pretend users.</p>',
    '<p>Run JMeter with threads, read response time, throughput and errors, and compare them with targets.</p>',
    '<p>Workload models from production logs, percentile targets, correlation, distributed runs and bottleneck analysis.</p>',
    '<p>Capacity planning, queueing theory, coordinated omission, performance gates in CI/CD and continuous performance engineering.</p>')}
{grow('Explain load, response time and throughput.', 'Run and read a JMeter test.', 'Find bottlenecks and plan capacity.')}
{deep('why averages hide pain', '<p>If 99 requests take 100 ms and one takes 10 seconds, the average is 199 ms, which sounds fine. But on a page that makes 50 requests, the chance that at least one is in the slowest 1 percent is 1 minus 0.99 to the power 50, about 39 percent. So far more users feel the slow tail than the average suggests. This is why the next chapters write targets with percentiles.</p>')}
''', kw=['beginner', 'expert', 'tail latency', 'percentiles'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Performance testing</b> measures speed, stability and capacity under load from many virtual users.',
    '<b>Real stories</b>: the Eras Tour presale (3.5 billion requests), Pokemon GO (50 times the target), HealthCare.gov (6 sign ups on day one).',
    '<b>Words</b>: request, response time, virtual user (thread), load, throughput, error rate, capacity.',
    '<b>JMeter</b>: free Apache tool in Java, current release 5.6.3, GUI to build, CLI to run.',
    '<b>Rule</b>: only test systems you own or have written permission to test.'],
    'Foundations 1.2: the kinds of performance tests.')}
{files('Two tasks: work out server capacity and spot when the waiting line grows.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Performance testing mainly checks', ['Whether a button has the right colour', 'How fast and stable a system is under load', 'Spelling on pages', 'Which browser is used'], 1, 'Speed under many users.', 'Functional tests check behaviour, performance tests check speed and stability under load.')
K.quiz('e', 'In JMeter a virtual user is called a', ['Sampler', 'Thread', 'Listener', 'Timer'], 1, 'Thread Group.', 'Each thread runs the plan like one person.')
K.quiz('e', 'Throughput means', ['Size of a page', 'Requests finished per second', 'Number of servers', 'Time to log in'], 1, 'Per second.', 'JMeter reports it as requests per second.')
K.quiz('e', 'Which is the current Apache JMeter release in this subject?', ['3.0', '5.6.3', '7.2', '2.13'], 1, 'Five point six.', 'Released in January 2024. Version 6.0 is in development.')
K.quiz('m', 'Ticketmaster said the Eras Tour presale system saw how many total system requests?', ['3.5 million', '3.5 billion', '35 thousand', '350'], 1, 'Billion.', 'Four times its previous peak, per its 19 Nov 2022 statement.')
K.quiz('m', 'Pokemon GO launch traffic reached what, compared with its target?', ['2 times', '50 times', 'The same', 'Half'], 1, 'Google Cloud blog.', 'Ten times even the worst case estimate.')
K.quiz('m', 'Why does JMeter not need a browser for each virtual user?', ['It uses screenshots', 'It sends the same HTTP requests without drawing pages or running JavaScript', 'It only tests databases', 'It uses real people'], 1, 'Protocol level.', 'That is why one machine can run many threads.')
K.quiz('m', 'Which tool writes load tests in JavaScript and has its own Brainy Bytes subject?', ['Locust', 'k6', 'LoadRunner', 'Selenium'], 1, 'Grafana.', 'k6 sits next to JMeter in the Performance Testing group.')
K.quiz('h', 'Before load testing a website you must', ['Tell nobody', 'Own it or have written permission', 'Use a VPN', 'Turn off logging'], 1, 'Legal and ethical.', 'Unplanned load looks like an attack.')
K.quiz('h', 'A page makes 50 requests and each has a 1 percent chance of being slow. Roughly how many page views hit at least one slow request?', ['1 percent', 'About 39 percent', '50 percent', '100 percent'], 1, '1 minus 0.99 to the 50.', 'Tail latency adds up across many requests.')
K.quiz('x', 'Interview: why can a system look fine on average but users still complain?', ['Users are wrong', 'The average hides a slow tail, so percentiles like p95 and p99 show what many users feel', 'Averages are always too high', 'Throughput is low'], 1, 'Tails.', 'Report percentiles and error rates, not only the average.')

K.calc('e', 'A server has 8 workers and each request takes 40 ms. How many requests per second can it serve?', '200', 'Workers times 1000 over the work time.', ['One worker: 1000 / 40 = 25 per second.', '8 workers: 8 &times; 25.', eq('200 requests per second')], check=8 * 1000 / 40)
K.calc('e', 'A test sends 1,200 requests in 60 seconds. What is the throughput per second?', '20', 'Requests over seconds.', ['1,200 requests.', 'Divided by 60 s.', eq('20 per second')], check=1200 / 60)
K.calc('m', '1,000 requests were sent and 15 failed. What is the error rate in percent?', '1.5', 'Failed over total.', ['15 / 1,000 = 0.015.', '&times; 100.', eq('1.5 percent')], check=1.5)
K.calc('m', 'A server can do 200 requests per second but 300 arrive each second. By how many does the waiting line grow each second?', '100', 'Arrivals minus capacity.', ['300 arrive.', '200 served.', eq('100 more wait each second')], check=100)
K.calc('h', 'Each request needs 40 ms and 5 requests are ahead in one line. How long does a new request take in ms?', '240', 'Its own work plus the ones ahead.', ['Ahead: 5 &times; 40 = 200 ms.', 'Its own: 40 ms.', eq('240 ms')], check=240)
K.calc('h', 'A page makes 20 requests, each slow with chance 0.05. What is the chance at least one is slow? Give 2 decimals.', '0.64', '1 minus the chance none is slow.', ['None slow: 0.95 to the power 20 = 0.358.', '1 - 0.358 = 0.642.', eq('0.64')], check=round(1 - 0.95 ** 20, 2), tol=0.005)

K.assign('capacity', 'e', 'Server capacity',
         '<p>Write <code>capacity(workers, work_ms)</code> that returns how many requests per second a server can serve: workers times 1000 divided by work_ms.</p>',
         '''
def capacity(workers, work_ms):
    # your code here
    pass
''', [('capacity(8, 40)', 200.0), ('capacity(1, 1000)', 1.0), ('capacity(16, 20)', 800.0)],
         '''
def capacity(workers, work_ms):
    return workers * 1000 / work_ms
''', 'One worker does 1000 / work_ms per second.', '<p>Capacity tells you the load at which a waiting line starts to build.</p>')
K.assign('backlog', 'm', 'Watch the waiting line grow',
         '<p>Write <code>backlog(arrivals, cap)</code>. arrivals is a list of how many requests arrive each second and cap is how many the server finishes per second. Start with an empty line. Each second add the arrivals, then take away up to cap. Return the list of line lengths after each second.</p>',
         '''
def backlog(arrivals, cap):
    # your code here
    pass
''', [('backlog([300, 300, 100], 200)', [100, 200, 100]), ('backlog([50, 50], 200)', [0, 0]), ('backlog([], 10)', []), ('backlog([10, 30, 0, 0], 10)', [0, 20, 10, 0])],
         '''
def backlog(arrivals, cap):
    line, out = 0, []
    for a in arrivals:
        line = max(0, line + a - cap)
        out.append(line)
    return out
''', 'Never let the line go below zero.', '<p>A growing line means growing response times, which is the first sign of overload.</p>')

K.must('What it is', 'Performance testing measures speed, stability and capacity by sending traffic from many virtual users (threads in JMeter).')
K.must('Why', 'Busy days fail first: Eras Tour presale 3.5 billion requests (4 times the old peak), Pokemon GO 50 times its target, HealthCare.gov 6 sign ups on day one.')
K.must('Words', 'Request, response time, throughput (requests per second), error rate, load, capacity. Capacity = workers times 1000 / work ms.')
K.must('JMeter', 'Free Apache tool in Java. Current release 5.6.3. Build plans in the GUI, run load in CLI mode.')
K.must('Rule', 'Only load test systems you own or have written permission to test.')

T = K.topic(
    slug='jm-intro', topic='jm-intro', step=(1, 'Why performance matters', 'jm-f1', 'What performance testing is, the real outages that show why it matters, and the kinds of tests.', 'Foundations'),
    title='What performance testing is and why it matters', short='Why performance matters', badge='1.1', minutes=35,
    lead='What performance testing is in plain words, the real launch days that went wrong, the basic words every tester uses, where Apache JMeter fits among load tools, and the one rule about permission.',
    desc='performance testing, load testing, virtual users, response time, throughput, capacity, Ticketmaster Eras Tour, Pokemon GO, HealthCare.gov, Apache JMeter, k6, Gatling, LoadRunner, Locust',
    summary='Why speed under load matters, the basic words, and where JMeter fits.',
    keywords=['performance testing', 'load testing', 'virtual users', 'JMeter'],
    recap='<p>Performance testing sends traffic from many virtual users and measures how fast, how stable and how big a load a system can take, before real users find out on the busiest day.</p>',
    added='2026-12-03')
