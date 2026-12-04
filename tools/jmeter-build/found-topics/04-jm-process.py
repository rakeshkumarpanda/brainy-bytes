# Foundations 2.2: the performance testing life cycle. Based on the ISTQB Certified Tester Performance Testing
# syllabus (planning, test design, test environment, execution, analysis and reporting), the Apache JMeter user manual
# "Getting started" process (build and debug in GUI mode, run the load in CLI mode, generate the HTML report) and its
# best practices page. Google SRE book terms (SLI, SLO, SLA, error budget).
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see

chapter('jm-process')
K = Kit()

K.code('nfr', r'''
# Check test results against written targets (non functional requirements)
targets = {"p95_ms": 1000, "error_pct": 1.0, "throughput": 40}
result = {"p95_ms": 870, "error_pct": 0.4, "throughput": 46.2}

ok = True
for key, limit in targets.items():
    if key == "throughput":
        good = result[key] >= limit        # more is better
    else:
        good = result[key] <= limit        # less is better
    ok = ok and good
    print(f"{key:10s} target {limit:>6} result {result[key]:>6} -> {'PASS' if good else 'FAIL'}")
print("release decision:", "GO" if ok else "NO GO")
''')

K.code('mix', r'''
# Turn a day of production logs into a workload mix in percent
counts = {"home": 42000, "search": 26000, "product": 21000, "add to cart": 7000, "checkout": 4000}
total = sum(counts.values())
for page, c in counts.items():
    print(f"{page:12s} {100 * c / total:5.1f}%")
print("total requests:", total)
''')

K.code('budget', r'''
# An error budget: with an SLO of 99.9 percent successful requests, how many may fail this month?
requests_per_month = 30_000_000
slo = 99.9
budget = requests_per_month * (100 - slo) / 100
print("allowed failures:", int(budget))
failed_so_far = 18_500
print("budget left:", int(budget - failed_so_far), f"({100 * (budget - failed_so_far) / budget:.0f}% left)")
''')

K.lesson('cycle', 'The life cycle at a glance', f'''
{talk('Good performance testing follows the same steps every time. First write down the targets, called non functional requirements. Then model the workload: who does what, how often, at the busiest time. Prepare a test environment as close to production as you can. Write scripts and test data. Run the tests, starting with a smoke test. Analyse results together with server numbers, tune, and test again. Finally write a report that ends in a clear decision. Skipping the first step is the most common mistake: without targets, nobody can say whether 900 milliseconds is good or bad.')}
{viz('jmlife')}
{wwh('A repeatable sequence from targets to a go or no go decision.',
     'Without targets and a workload model, numbers mean nothing and tests are not repeatable.',
     'Requirements, workload model, environment, scripts and data, execution, analysis and tuning, report.')}
''', kw=['performance testing life cycle', 'non functional requirements', 'NFR', 'workload model', 'test environment'])

K.lesson('targets', 'Targets: NFRs, SLIs, SLOs and SLAs', f'''
{talk('A target must be measurable. "The site should be fast" is not a target. "95 percent of search requests finish within 800 milliseconds at 300 requests per second, with fewer than 1 percent errors" is. Site reliability engineers use three related words. A service level indicator, SLI, is the thing you measure, like p95 latency. A service level objective, SLO, is the goal for it, like under 800 milliseconds. A service level agreement, SLA, is a contract with customers that says what happens, often money back, if it is missed. The error budget is how much failure the SLO still allows.')}
{table(['Word', 'Meaning', 'Example'], [
    ['NFR', 'A written, measurable non functional requirement', 'p95 search under 800 ms at 300 req/s'],
    ['SLI', 'What you measure', 'Share of requests under 800 ms'],
    ['SLO', 'The goal for the SLI', '99 percent of requests under 800 ms each month'],
    ['SLA', 'A contract with customers', 'Credit if availability is below 99.9 percent'],
    ['Error budget', 'Failure the SLO still allows', '0.1 percent of 30 million requests is 30,000']])}
{run('nfr')}
{run('budget')}
''', kw=['NFR', 'SLI', 'SLO', 'SLA', 'error budget', 'acceptance criteria'])

K.lesson('workload', 'The workload model', f'''
{talk('A workload model says what the virtual users will do. It comes from real data where possible: web server logs, analytics, APM tools or the business forecast for a sale. It lists the user journeys, such as browse, search and buy, the share of users on each, the busiest hour throughput, think times, and the test data needed. In JMeter, each journey often becomes a thread group or a section under a Throughput Controller, and the shares become thread counts or percentages.')}
{run('mix')}
{table(['Part of the model', 'Where it comes from', 'Where it goes in JMeter'], [
    ['Journeys', 'Analytics, logs, product owners', 'Thread groups or controllers'],
    ['Mix in percent', 'Log counts per page', 'Thread counts or Throughput Controller percentages'],
    ['Peak throughput', 'Busiest hour of the busiest day, plus growth', 'Thread count, timers, Constant Throughput Timer'],
    ['Think time', 'Time between clicks in analytics', 'Timers'],
    ['Test data', 'Masked or generated data', 'CSV Data Set Config']])}
{see('jmeter', 'jm-workload', 'Workload modelling in depth', 'The Pro section builds a full model from logs and checks it with Little\'s law.')}
''', kw=['workload model', 'user journeys', 'transaction mix', 'peak hour', 'analytics', 'logs'])

K.lesson('env', 'The test environment and the run', f'''
{talk('The test environment should match production as closely as you can afford: the same software versions, similar server sizes, the same settings, and realistic amounts of data. If it is half the size, results do not simply double, so be careful when scaling numbers. Outside services such as payment gateways are usually replaced by stubs or mocks, so a test does not charge real cards. The load generators, the machines running JMeter, must be healthy too. JMeter’s own documentation says to build and debug in the GUI, and to run real load only in CLI mode, which uses far less memory and processor time.')}
{table(['Check before running', 'Why'], [
    ['Versions and settings match production', 'Different settings give different limits'],
    ['Data volume is realistic', 'A database with 100 rows is fast for the wrong reason'],
    ['Third party services stubbed', 'No real payments or emails, and stable timing'],
    ['Monitoring is on', 'Server numbers explain client numbers'],
    ['JMeter machines are healthy', 'A busy load generator makes the server look slow'],
    ['Everyone is told', 'Nobody mistakes the test for an attack, nobody deploys during it']])}
{note('Run the real load in CLI mode, never in the GUI. The JMeter manual says: GUI mode should only be used for creating the test script.', 'warn')}
''', kw=['test environment', 'production like', 'stubs', 'mocks', 'load generator', 'CLI mode'])

K.lesson('report', 'Analyse, tune and report', f'''
{talk('After each run, compare the numbers with the targets, look at how they change over time, and line them up with server numbers to find the bottleneck. Fix one thing at a time and run the same test again, so you know which change helped. The report is for decision makers. Start with the answer, go or no go, then the targets against results in a simple table, the main risks, and what was changed. Put graphs and the full HTML dashboard in an appendix.')}
{table(['Report section', 'What goes in it'], [
    ['Decision', 'Go, no go, or go with named risks'],
    ['Targets against results', 'One row per target with pass or fail'],
    ['Findings', 'Bottlenecks found, fixes made, before and after numbers'],
    ['Risks', 'What was not tested and what could still fail'],
    ['Appendix', 'HTML dashboard, test plan version, environment details']])}
{scene('a doctor’s check up', '<p>A doctor measures blood pressure, compares it with healthy ranges, orders one more test if something looks off, and ends with a clear answer: you are fine, or start this medicine. A performance report works the same way: measure, compare with targets, investigate, then a clear decision.</p>')}
''', kw=['analysis', 'tuning', 'report', 'go no go', 'bottleneck', 'retest'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner follows the steps. A student writes measurable targets. A professional builds workload models from real data and writes clear reports. An expert runs performance testing continuously, with SLOs and error budgets driving decisions in every release.')}
{ladder(
    '<p>Decide what fast means, test, and say if it passed.</p>',
    '<p>Measurable NFRs, a workload model, smoke then load, a short report.</p>',
    '<p>Models from logs, production like environments, tuning cycles, risk based reports.</p>',
    '<p>Continuous performance engineering with SLOs, error budgets and automated gates.</p>')}
{grow('Write one measurable target.', 'Plan a full test cycle.', 'Run performance as a continuous practice.')}
{deep('shift left and shift right', '<p>Shift left means testing performance early, for example small API load tests in every build. Shift right means learning from production: real user monitoring, synthetic checks and canary releases. Mature teams do both and feed production data back into their workload models.</p>')}
''', kw=['shift left', 'shift right', 'continuous performance'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Life cycle</b>: requirements, workload model, environment, scripts and data, run, analyse and tune, report.',
    '<b>Targets</b> must be measurable: SLI, SLO, SLA, error budget.',
    '<b>Workload</b> from real data: journeys, mix, peak throughput, think time, test data.',
    '<b>Run</b> in a production like environment, CLI mode, monitoring on, everyone told.',
    '<b>Report</b>: decision first, targets against results, risks, appendix.'],
    'Setup 1.1: install Java and JMeter.')}
{files('Two tasks: check results against targets and build a workload mix.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The first step of the life cycle is', ['Running the test', 'Writing measurable targets', 'Buying servers', 'The report'], 1, 'Know what good means.', 'Without targets no result can pass or fail.')
K.quiz('e', 'An SLO is', ['A contract with money back', 'A goal for a measured indicator', 'A JMeter element', 'A log file'], 1, 'Objective.', 'The SLA is the contract.')
K.quiz('e', 'Where should the real load be run from?', ['The JMeter GUI', 'JMeter CLI mode', 'A browser', 'A spreadsheet'], 1, 'Command line.', 'The GUI is for building and debugging.')
K.quiz('m', 'Which target is measurable?', ['The site should be fast', '95 percent of searches under 800 ms at 300 req/s with under 1 percent errors', 'Users should be happy', 'As fast as possible'], 1, 'Numbers and load.', 'It names the indicator, the limit and the load.')
K.quiz('m', 'Why stub a payment gateway in tests?', ['It is too fast', 'So no real money moves and timing is stable', 'JMeter cannot call it', 'To skip the cart'], 1, 'Safety.', 'Stubs also avoid hitting partner limits.')
K.quiz('m', 'A workload mix usually comes from', ['Guessing', 'Production logs and analytics', 'The JMeter manual', 'Random numbers'], 1, 'Real data.', 'Add expected growth for future events.')
K.quiz('m', 'During tuning, how many changes should you make between runs?', ['As many as possible', 'One, so you know what helped', 'None', 'Ten'], 1, 'Cause and effect.', 'Change one thing and retest.')
K.quiz('h', 'An SLO of 99.9 percent on 10 million requests gives an error budget of', ['1,000', '10,000', '100,000', '99,900'], 1, '0.1 percent.', '10,000,000 &times; 0.001.')
K.quiz('h', 'The test environment is half the size of production. Can you double the throughput result?', ['Yes exactly', 'No, systems rarely scale in a straight line', 'Always triple', 'Only for errors'], 1, 'Not linear.', 'Shared parts like databases do not double.')
K.quiz('h', 'What should the first line of a performance report be?', ['The JMeter version', 'The decision: go, no go, or go with risks', 'A graph', 'The tester\'s name'], 1, 'Decision makers.', 'Details go after the answer.')
K.quiz('x', 'Interview: walk me through how you plan a performance test for a new checkout service.', ['Just run 1,000 users', 'Agree measurable NFRs, build a workload model from analytics and forecasts, prepare a production like environment with stubs, script with correlation and CSV data, smoke then load, stress and soak, monitor servers, tune one change at a time, and report a decision', 'Ask developers if it is fast', 'Only run a unit test'], 1, 'Full life cycle.', 'Interviewers look for targets first and decisions last.')

K.calc('e', 'Logs show 4,000 checkouts out of 100,000 requests. What percent is checkout?', '4', 'Part over total.', ['4,000 / 100,000 = 0.04.', '&times; 100.', eq('4 percent')], check=4)
K.calc('e', 'Target p95 is 1,000 ms and the result is 870 ms. By how many ms does it pass?', '130', 'Target minus result.', ['1,000 ms.', '- 870 ms.', eq('130 ms to spare')], check=130)
K.calc('m', 'SLO 99.9 percent, 30 million requests a month. Error budget?', '30000', 'The 0.1 percent.', ['100 - 99.9 = 0.1 percent.', '30,000,000 &times; 0.001.', eq('30,000 failures allowed')], check=30000)
K.calc('m', 'Budget is 30,000 and 18,500 failed so far. Percent of budget left? Round to whole.', '38', 'Left over budget.', ['Left: 11,500.', '11,500 / 30,000 = 0.383.', eq('38 percent')], check=38, tol=0.5)
K.calc('h', 'Peak last year was 200 requests per second and 40 percent growth is forecast. What peak should the test use?', '280', 'Add the growth.', ['Growth: 200 &times; 0.4 = 80.', '200 + 80.', eq('280 per second')], check=280)
K.calc('h', 'A test plan has 5 journeys with shares 42, 26, 21, 7 and 4 percent of 300 users. How many users run checkout (4 percent)?', '12', 'Share times users.', ['0.04 &times; 300.', '= 12.', eq('12 users')], check=12)

K.assign('verdict', 'e', 'Pass or fail against targets',
         '<p>Write <code>verdict(p95, err, p95_max, err_max)</code> that returns "PASS" if p95 is at most p95_max and err is at most err_max, else "FAIL".</p>',
         '''
def verdict(p95, err, p95_max, err_max):
    # your code here
    pass
''', [('verdict(870, 0.4, 1000, 1.0)', 'PASS'), ('verdict(1200, 0.4, 1000, 1.0)', 'FAIL'), ('verdict(900, 2.0, 1000, 1.0)', 'FAIL'), ('verdict(1000, 1.0, 1000, 1.0)', 'PASS')],
         '''
def verdict(p95, err, p95_max, err_max):
    return "PASS" if p95 <= p95_max and err <= err_max else "FAIL"
''', 'Both must hold.', '<p>Automated pass or fail checks like this become performance gates in CI.</p>')
K.assign('mix', 'm', 'Workload mix from logs',
         '<p>Write <code>mix(counts)</code>. counts maps a page name to how many requests it had. Return a dictionary from page name to its share in percent, rounded to 1 decimal.</p>',
         '''
def mix(counts):
    # your code here
    pass
''', [('mix({"a": 1, "b": 3})', {'a': 25.0, 'b': 75.0}), ('mix({"home": 2, "buy": 1, "search": 1})', {'home': 50.0, 'buy': 25.0, 'search': 25.0}), ('mix({"x": 1, "y": 2})', {'x': 33.3, 'y': 66.7})],
         '''
def mix(counts):
    total = sum(counts.values())
    return {k: round(100 * v / total, 1) for k, v in counts.items()}
''', 'Divide each count by the total.', '<p>The mix decides how many threads run each journey.</p>')

K.must('Life cycle', 'Requirements, workload model, environment, scripts and data, run (smoke first), analyse and tune, report.')
K.must('Targets', 'Measurable NFRs with indicator, limit and load. SLI measured, SLO goal, SLA contract, error budget = (100 - SLO) percent of requests.')
K.must('Workload', 'From logs and analytics: journeys, mix, peak throughput plus growth, think time, test data.')
K.must('Environment and run', 'Production like, third parties stubbed, monitoring on, team told. Build in the GUI, run load in CLI mode.')
K.must('Report', 'Decision first, targets against results, findings with before and after, risks, appendix with the HTML dashboard.')

T = K.topic(
    slug='jm-process', topic='jm-process', step=(2, 'Numbers and process', 'jm-f2', 'The numbers every performance test reports, and the life cycle from requirements to report.', 'Foundations'),
    title='The performance testing life cycle: targets to report', short='Testing life cycle', badge='2.2', minutes=40,
    lead='Every step of a real performance test: measurable targets with SLIs, SLOs and error budgets, a workload model from production data, a production like environment, running in CLI mode, tuning one change at a time, and a report that ends in a decision.',
    desc='performance testing life cycle, non functional requirements, NFR, SLI, SLO, SLA, error budget, workload model, transaction mix, test environment, stubs, CLI mode, analysis, tuning, performance test report',
    summary='Plan a performance test from measurable targets to a clear decision.',
    keywords=['life cycle', 'NFR', 'SLO', 'workload model', 'report'],
    recap='<p>Write measurable targets, model the workload from real data, run in a production like environment from the command line, tune one change at a time, and report a clear decision.</p>',
    added='2026-12-03')
