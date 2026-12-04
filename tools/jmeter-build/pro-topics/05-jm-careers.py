# Pro 5: the professional path. Facts: JMeter history page (first developed by Stefano Mazzocchi of the Apache Software
# Foundation, to test Apache JServ), the Apache License 2.0, k6 by Grafana Labs with JavaScript tests, Gatling with SDKs
# for Java, Kotlin, Scala, JavaScript and TypeScript, Locust with Python, OpenText LoadRunner Professional (now sold as
# OpenText Professional Performance Engineering). The plan lint checks follow the JMeter best practices page. The
# lint runs against the real XML that tools/jmeter-build/jmx.py writes for JMeter 5.6.3.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-careers')
K = Kit()

K.code('lint', r'''
# A tiny plan checker: read a .jmx and warn about things the JMeter best practices advise against
import xml.etree.ElementTree as ET
jmx = """<jmeterTestPlan><hashTree>
  <ThreadGroup testname="Shoppers" enabled="true"><stringProp name="ThreadGroup.num_threads">200</stringProp></ThreadGroup>
  <HTTPSamplerProxy testname="Home" enabled="true"><stringProp name="HTTPSampler.domain">shop.example.com</stringProp></HTTPSamplerProxy>
  <BeanShellPreProcessor testname="Make id" enabled="true"/>
  <ResultCollector guiclass="ViewResultsFullVisualizer" testname="View Results Tree" enabled="true"/>
  <ResultCollector guiclass="SummaryReport" testname="Summary Report" enabled="false"/>
</hashTree></jmeterTestPlan>"""
root = ET.fromstring(jmx)
for el in root.iter():
    on = el.get("enabled") != "false"
    name = el.get("testname")
    if on and el.get("guiclass") in ("ViewResultsFullVisualizer", "TableVisualizer"):
        print("WARN", name, ": heavy listener, disable it for load tests")
    if on and el.tag.startswith("BeanShell"):
        print("WARN", name, ": BeanShell, use JSR223 with Groovy")
    if el.get("name") == "HTTPSampler.domain" and el.text and "${" not in el.text:
        print("WARN host", el.text, ": hard coded, use HTTP Request Defaults with ${__P(host)}")
    if el.get("name") == "ThreadGroup.num_threads" and el.text.isdigit():
        print("WARN threads", el.text, ": fixed number, use ${__P(users,...)}")
''')

K.code('pick', r'''
# Pick a tool by what matters to your team: a simple weighted score
tools = {            # GUI, no-code, code-first, protocols, open source, built-in cloud
    "JMeter": [3, 3, 1, 3, 3, 1],
    "k6":     [0, 1, 3, 2, 3, 2],
    "Gatling":[0, 1, 3, 2, 2, 2],
    "Locust": [0, 0, 3, 1, 3, 1],
}
needs = [2, 2, 1, 3, 3, 0]   # how much your team cares, 0 to 3
for name, s in tools.items():
    print(f"{name:<8} {sum(a * b for a, b in zip(s, needs)):>3}")
''')

LINTPLAN = J.plan('Plan to lint', [
    J.defaults('${__P(host,localhost)}', 8080),
    J.group('Shoppers', '${__P(users,5)}', ramp=1, loops=2, kids=[J.http('Home', '/'), J.uniform_timer(100, 100)])])

K.lesson('where', 'Where JMeter came from and where it stands', f'''
{talk('JMeter began at the Apache Software Foundation, first written by Stefano Mazzocchi to test the performance of Apache JServ, a Java web server project. It grew into a general tool for web, APIs, databases, messaging and more, and it is still free and open source under the Apache License 2.0. Today it sits next to newer tools that write tests as code. Knowing why a team picks one over another is a sign of a senior tester.')}
{table(['Tool', 'Tests written in', 'Strong at', 'Watch out for'], [
    ['Apache JMeter', 'GUI plans saved as XML, Groovy for logic', 'Many protocols, plugins, no code needed, huge community', 'XML is hard to review in Git, heavier per thread'],
    ['Grafana k6', 'JavaScript', 'Tests as code, light engine, Grafana Cloud', 'Fewer protocols out of the box'],
    ['Gatling', 'Java, Kotlin, Scala, JavaScript, TypeScript', 'Tests as code, efficient engine, rich reports', 'Needs coding skills'],
    ['Locust', 'Python', 'Simple Python tests, distributed mode', 'Python speed per worker'],
    ['OpenText LoadRunner Professional', 'Recorded scripts in several languages', 'Enterprise protocols like SAP and Citrix, support', 'Paid licences']])}
{run('pick')}
{note('Brainy Bytes has a separate k6 subject in the same Performance Testing group. Learning both makes you strong: JMeter for breadth of protocols and teams without coders, k6 for tests that live next to the code.', 'tip')}
''', kw=['history', 'Stefano Mazzocchi', 'Apache License', 'k6', 'Gatling', 'Locust', 'LoadRunner'])

K.lesson('project', 'A whole project, phase by phase', f'''
{talk('A real performance project is more than running a plan. It starts with goals and a workload model, goes through scripting and an environment that looks like production, then smoke runs, real test runs, analysis, tuning and a report. The animation spreads the weeks you have over the phases. Notice that scripting and analysis take far more time than the test runs themselves.')}
{viz('jmproject')}
{steps('The deliverables you hand over', [
    'A goals sheet signed by the business: p95 per key journey, error rate, throughput, users.',
    'A workload model: mix, peak volume, think time and load shapes, with the data it came from.',
    'Plans in Git, with CSV data scripts, user.properties and a README to run them.',
    'An environment sheet: versions, sizes, data volume, monitoring links, generator machines.',
    'Run logs and dashboards for every run, named with date and build.',
    'The report: verdict, numbers, knee, bottleneck, advice, risks not tested.'])}
''', kw=['project', 'phases', 'deliverables', 'goals', 'environment'])

K.lesson('review', 'Review a plan like a senior engineer', f'''
{talk('Before a big run, a senior engineer reviews the plan the way developers review code. Is every number a property. Are heavy listeners off. Are there BeanShell elements left. Is the host hard coded. Do assertions check something that would really fool the test. You can automate part of this with a small script that reads the jmx file, which is plain XML. Below, a checker finds four problems in a messy plan.')}
{run('lint')}
{jplan('lint', 'A clean plan: host and users from properties, no heavy listeners', LINTPLAN, notes=[
    ('HTTP Request Defaults', 'Server ${__P(host,localhost)}, port 8080.'),
    ('Shoppers', 'Threads ${__P(users,5)}, loop 2.')], show_xml=True)}
{table(['Review question', 'Good answer'], [
    ['Numbers', 'Users, duration, host and ramp-up come from __P properties'],
    ['Listeners', 'Only light ones, or none, the -l file has every result'],
    ['Scripting', 'JSR223 with Groovy, cache on, vars.get inside scripts'],
    ['Data', 'CSV files next to the plan, enough unique rows, share mode chosen on purpose'],
    ['Correlation', 'Every dynamic value extracted, with a default that makes failures visible'],
    ['Assertions', 'One meaningful check per page, not ten'],
    ['Version control', 'Plan, data scripts and properties in Git, reviewed by a second person']])}
''', kw=['review', 'lint', 'jmx XML', 'Git', 'best practices'])

K.lesson('roles', 'Jobs and how to grow', f'''
{talk('People who do this work have titles like performance test engineer, performance engineer, and site reliability engineer with a performance focus. At the start you write and run JMeter plans. Then you learn to model workloads and read server metrics. Senior people find bottlenecks with developers, plan capacity for big events, and build performance checks into pipelines. The best ones explain results in plain words to managers.')}
{table(['Level', 'What you do', 'What to learn next'], [
    ['Starter', 'Record and fix plans, run tests, share dashboards', 'Correlation, CSV data, CLI runs'],
    ['Engineer', 'Own a project, model workloads, run all test types', 'Server metrics, APM, Linux, SQL'],
    ['Senior', 'Find bottlenecks, tune, guide developers', 'Profilers, JVM, databases, cloud scaling'],
    ['Lead', 'Strategy, pipelines, capacity plans, reports for leaders', 'Cost, SRE practices, many tools']])}
{steps('Build a portfolio you can show', [
    'Put your Brainy Shop plans in a public Git repository with a README and screenshots of the dashboard.',
    'Add a GitHub Actions workflow that runs a short test and fails on a performance gate, as in Run 2.3.',
    'Write a one page report of the knee you found in Pro 1, with your own numbers.',
    'Repeat one test in k6 and compare the two tools in a short blog post.'])}
{see('jmeter', 'jm-ci', 'Pipelines', 'Run 2.3: a performance gate in GitHub Actions and Jenkins.')}
''', kw=['career', 'performance engineer', 'SRE', 'portfolio', 'roles'])

K.lesson('interview', 'Get ready for interviews', f'''
{talk('Interviews for performance roles mix tool questions with thinking questions. Expect questions about thread groups, timers, correlation, CSV data, assertions and CLI mode. Then come the deeper ones: how do you choose the number of users, how do you know JMeter is not the bottleneck, what is the difference between average and 95th percentile, and how did you find a real bottleneck. Answer with a short story from your own project and real numbers.')}
{table(['They ask', 'A strong answer covers'], [
    ['How do you plan a load test?', 'Goals, workload model from logs, Little’s Law, environment, smoke, runs, report'],
    ['How do you handle dynamic values?', 'Extractors, defaults, variables, checking with View Results Tree in debug runs'],
    ['Why not run in GUI mode?', 'Resources, best practices, CLI with -n -l -e -o'],
    ['How do you find a bottleneck?', 'Knee with step load, server metrics, one change at a time, baseline'],
    ['How do you scale to 10000 users?', 'Calibrated threads per engine, many engines, split data, merge results'],
    ['How do you fail a build on bad performance?', 'Read statistics.json or results, compare with goals, exit non zero']])}
{note('The interview questions page of this subject has many more questions with model answers, from beginner to expert.', 'tip')}
''', kw=['interview', 'questions', 'answers', 'story'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('You have walked the whole road. A beginner records a plan and runs it. A student correlates, uses data and assertions, and runs from the command line. A professional models workloads, scales with engines, watches servers and gates pipelines. An expert finds and proves bottlenecks, plans capacity for big days, reviews other people’s plans and explains it all simply.')}
{ladder(
    '<p>Record, replay, read a report.</p>',
    '<p>Correlation, CSV data, assertions, CLI runs, the dashboard.</p>',
    '<p>Workload models, distributed and cloud engines, monitoring, CI gates.</p>',
    '<p>Bottleneck hunting, capacity planning, plan reviews, clear reports, mentoring.</p>')}
{grow('Finish the Brainy Shop project end to end.', 'Publish it as a portfolio with a pipeline.', 'Find, fix and prove one real bottleneck with a team.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>JMeter</b>: free, Apache License 2.0, many protocols, GUI plans. k6, Gatling and Locust write tests as code.',
    '<b>Projects</b>: goals, workload, scripts, environment, smoke, runs, analysis, report.',
    '<b>Review</b> plans like code: properties, light listeners, Groovy, data, real assertions, Git.',
    '<b>Careers</b>: starter, engineer, senior, lead. Grow from tools to systems to people.',
    '<b>Interviews</b>: answer with your own project story and real numbers.'],
    'You finished the JMeter subject. Try the cheat sheet and the interview questions next.')}
{files('Two tasks: lint a plan, and plan the project days.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'JMeter is licensed under', ['GPL', 'Apache License 2.0', 'A paid licence', 'MIT'], 1, 'Apache.', 'Free and open source.')
K.quiz('e', 'k6 tests are written in', ['XML', 'JavaScript', 'COBOL', 'Groovy only'], 1, 'JavaScript.', 'By Grafana Labs.')
K.quiz('e', 'Locust tests are written in', ['Python', 'Java', 'Go', 'XML'], 0, 'Python.', 'Simple and popular.')
K.quiz('m', 'Which phase usually takes the most time?', ['The report', 'Scripting and analysis', 'Smoke run', 'Goals'], 1, 'Scripts and analysis.', 'The runs themselves are short.')
K.quiz('m', 'A plan review finds a hard coded host. Fix?', ['Leave it', 'HTTP Request Defaults with ${__P(host,localhost)}', 'Add a second plan', 'Use the GUI'], 1, 'Property.', 'One plan for every environment.')
K.quiz('m', 'Why is a jmx easy to check with a script?', ['It is binary', 'It is plain XML', 'It is JSON', 'It is encrypted'], 1, 'XML.', 'Parse it with any language.')
K.quiz('m', 'JMeter was first written to test', ['Google', 'Apache JServ', 'Windows', 'Oracle'], 1, 'JServ.', 'By Stefano Mazzocchi.')
K.quiz('h', 'A strong interview answer about a bottleneck includes', ['Only tool names', 'The knee, the server metric that saturated, the change made and the before and after numbers', 'A joke', 'The JMeter version'], 1, 'A story with numbers.', 'Evidence, not opinion.')
K.quiz('h', 'Two weeks for a project. Wise move?', ['Script every page', 'Script the few journeys with most load or money, and list untested risks', 'Skip goals', 'Skip the report'], 1, 'Focus.', 'Name the gaps.')
K.quiz('h', 'Why keep plans and results in Git and storage after the project?', ['Rules say so', 'They are the baseline for the next release', 'No reason', 'To fill disks'], 1, 'Baseline.', 'Next release compares with it.')
K.quiz('x', 'Interview: when would you pick JMeter over k6?', ['Never', 'When you need many protocols like JDBC or JMS, a GUI for non coders, or existing JMeter plans and plugins', 'Always', 'When you like XML'], 1, 'Breadth and team.', 'k6 suits code first teams.')

K.calc('e', 'A 6 week project. Working days?', '30', 'Weeks × 5.', ['A work week has 5 days.', '6 × 5.', eq('30 days')], check=30)
K.calc('e', 'Scripts weigh 3 of 14 parts. Share in percent?', '21.4', 'Divide.', ['3 ÷ 14 = 0.214.', 'Times 100.', eq('about 21.4 percent')], check=21.4)
K.calc('m', '30 days, scripts weigh 3 of 14. Days for scripts?', '6.43', 'Days × share.', ['3 ÷ 14 = 0.214.', '30 × 0.214.', eq('about 6.4 days')], check=6.43)
K.calc('m', 'The lint found 4 warnings in 5 elements. Warnings per element?', '0.8', 'Divide.', ['4 warnings.', '4 ÷ 5.', eq('0.8')], check=0.8)
K.calc('h', 'Tool score: strengths 3,3,1,3,3,1 and needs 2,2,1,3,3,0. Score?', '28', 'Multiply and add.', ['6 + 6 + 1 + 9 + 9 + 0.', 'Add them up.', eq('28')], check=28)
K.calc('h', 'p95 fell from 2400 to 900 ms after a fix. Percent better?', '62.5', '(old minus new) ÷ old.', ['2400 minus 900 = 1500.', '1500 ÷ 2400 = 0.625.', eq('62.5 percent faster')], check=62.5)

K.assign('lint', 'm', 'Lint a plan',
         '<p>Write <code>lint(xml_text)</code>. Return a list of the testname of every enabled element whose guiclass is <code>ViewResultsFullVisualizer</code> or whose tag starts with <code>BeanShell</code>, in document order. An element is enabled unless it has <code>enabled="false"</code>.</p>',
         '''
import xml.etree.ElementTree as ET

def lint(xml_text):
    # your code here
    pass
''', [('lint(\'<a><ResultCollector guiclass="ViewResultsFullVisualizer" testname="Tree" enabled="true"/><BeanShellSampler testname="BS"/></a>\')', ['Tree', 'BS']),
      ('lint(\'<a><ResultCollector guiclass="ViewResultsFullVisualizer" testname="Tree" enabled="false"/></a>\')', []),
      ('lint(\'<a><HTTPSamplerProxy testname="Home"/></a>\')', [])],
         '''
import xml.etree.ElementTree as ET

def lint(xml_text):
    out = []
    for el in ET.fromstring(xml_text).iter():
        if el.get("enabled") == "false":
            continue
        if el.get("guiclass") == "ViewResultsFullVisualizer" or el.tag.startswith("BeanShell"):
            out.append(el.get("testname"))
    return out
''', 'Walk every element with iter().', '<p>Run it in your pipeline before every load test.</p>')
K.assign('days', 'e', 'Plan the project days',
         '<p>Write <code>split_days(weeks, weights)</code>. There are <code>weeks × 5</code> working days. Return a list with each phase’s days, rounded to whole days and at least 1.</p>',
         '''
def split_days(weeks, weights):
    # your code here
    pass
''', [('split_days(6, [1, 1, 3, 2, 1, 3, 2, 1])', [2, 2, 6, 4, 2, 6, 4, 2]), ('split_days(1, [1, 1])', [2, 2]), ('split_days(2, [1, 9])', [1, 9])],
         '''
def split_days(weeks, weights):
    days = weeks * 5
    total = sum(weights)
    return [max(1, round(w / total * days)) for w in weights]
''', 'Share by weight, round, at least 1.', '<p>A simple version of the rule in the project animation, which also hands out the days lost to rounding.</p>')

K.must('Tools', 'JMeter: GUI and XML plans, many protocols, Apache License 2.0. k6 JavaScript, Gatling Java Kotlin Scala JS TS, Locust Python, LoadRunner paid.')
K.must('Project', 'Goals, workload, scripts, environment, smoke and baseline, runs, analysis and tuning, report.')
K.must('Review', 'Properties for numbers and hosts, light listeners, Groovy with cache, real data, meaningful assertions, Git.')
K.must('Career', 'Starter to engineer to senior to lead. Portfolio: plans in Git, pipeline gate, a real knee report.')
K.must('Interviews', 'Answer with a project story: goals, model, knee, bottleneck, change, before and after numbers.')

T = K.topic(
    slug='jm-careers', topic='jm-careers', step=(5, 'Grow as a performance engineer', 'jm-p5', 'Choose tools wisely, run a full project, review plans like a senior, build a portfolio and prepare for interviews.', 'Analysis and pro skills'),
    title='Tools, projects and careers in performance testing', short='Careers', badge='5.1', minutes=30,
    lead='Where JMeter came from and how it compares with k6, Gatling, Locust and LoadRunner, a full project phase by phase, reviewing plans with a script, job levels, a portfolio and interview preparation.',
    desc='JMeter vs k6 vs Gatling vs Locust vs LoadRunner, performance testing project phases, deliverables, jmx lint, plan review, performance engineer career, portfolio, interview preparation',
    summary='Pick the right tool, run a full project, review plans like a senior, and grow your career.',
    keywords=['tools comparison', 'project', 'plan review', 'career', 'interview'],
    recap='<p>Know the tools and when each fits, walk every project phase with clear deliverables, review plans like code, and grow from tools to systems to people.</p>',
    added='2026-12-04')
