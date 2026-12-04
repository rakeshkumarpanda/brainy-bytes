# Foundations 2.3: the tools and how k6 works inside. Facts: Grafana Labs acquired k6 on 17 June 2021 (Grafana press
# release), k6 1.0 announced 7 May 2025 and k6 2.0 on 12 May 2026 (Grafana blog), k6 v2.4.0 released 12 November 2026
# (grafana/k6 release notes), k6 embeds the Sobek JavaScript engine (k6 docs), JMeter is Java with .jmx test plans,
# Gatling has Java, Scala, Kotlin and JavaScript DSLs, Locust is Python. December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, see, playground

K = Kit()

K.lesson('tools', 'The main load testing tools', f'''
{talk('There are many load testing tools, and each team picks one that fits its people and its systems. Apache JMeter is the old favourite, written in Java with a graphical editor and test plans saved as XML files. Gatling writes tests as code in Java, Scala, Kotlin or JavaScript. Locust writes tests in Python. Grafana k6 writes tests in JavaScript or TypeScript and runs them on a fast engine written in Go. This subject teaches k6. JMeter has its own separate subject in this same Performance Testing group.')}
{table(['Tool', 'Test written in', 'Engine', 'Strong points'], [
    ['Grafana k6', 'JavaScript or TypeScript', 'Go with the Sobek JavaScript engine', 'Tests as code, low memory per VU, thresholds for CI, browser module, Grafana integration'],
    ['Apache JMeter', 'GUI, saved as .jmx XML', 'Java', 'Huge plugin ecosystem, many protocols, no coding needed to start'],
    ['Gatling', 'Java, Scala, Kotlin, JavaScript DSL', 'Scala and Akka', 'Code based, detailed HTML reports'],
    ['Locust', 'Python', 'Python with gevent', 'Python teams, simple distributed mode'],
    ['Artillery', 'YAML plus JavaScript', 'Node.js', 'Quick YAML scenarios, Playwright integration']])}
''', kw=['k6 vs JMeter', 'Gatling', 'Locust', 'Artillery', 'load testing tools', 'comparison'])

K.lesson('history', 'Where k6 came from', f'''
{talk('k6 was started by a Swedish company called Load Impact and released as open source in 2017. Grafana Labs, the company behind the Grafana dashboards, bought k6 on 17 June 2021, which is why it is now called Grafana k6. Version 1.0 arrived in May 2025 with stability promises and TypeScript support. Version 2.0 arrived in May 2026 and removed many old commands and options. The newest version when this subject was written is v2.4.0, released on 12 November 2026, and every script on these pages was run with it.')}
{table(['When', 'What happened'], [
    ['2017', 'k6 released as open source by Load Impact'],
    ['17 Jun 2021', 'Grafana Labs acquires k6'],
    ['7 May 2025', 'k6 1.0: stability guarantees, TypeScript support, native extensions'],
    ['12 May 2026', 'k6 2.0: old commands removed, k6 x subcommands, new JSON summary, assertions API'],
    ['12 Nov 2026', 'k6 v2.4.0: experimental native tracing, http.query(), InfluxDB and Prometheus outputs deprecated ahead of v3']])}
{note('Old blog posts still show commands such as k6 login cloud or k6 cloud script.js. They were removed in k6 2.0. Use k6 cloud login and k6 cloud run script.js.', 'warn')}
''', kw=['k6 history', 'Load Impact', 'Grafana Labs', 'k6 1.0', 'k6 2.0', 'k6 v2.4.0'])

K.lesson('inside', 'How k6 works inside', f'''
{talk('k6 is a single program written in Go. When you run a test, it first reads your script to find the options. Then it creates the virtual users. Each VU gets its own small JavaScript runtime, called Sobek, and runs on a goroutine, which is a very light Go thread. That is why one laptop can run thousands of VUs, and why VUs never share variables. The JavaScript you write is not running in a browser or in Node.js, so browser and Node features such as document or require from npm are not there. Requests are made by fast Go code, and every timing is collected into metrics that flow to the summary and to any outputs you choose.')}
{viz('k6arch')}
{versus('k6 JavaScript compared with Node.js', ['Question', 'k6', 'Node.js'], [
    ['Engine', 'Sobek, inside a Go program', 'V8'],
    ['npm packages', 'Only if bundled, no Node APIs', 'Yes'],
    ['Requests', 'Synchronous http.get returns the response', 'Asynchronous fetch with await'],
    ['One runtime per', 'Virtual user', 'Process']],
    'Write plain modern JavaScript and use the k6 modules for everything else.')}
''', kw=['k6 architecture', 'Go', 'Sobek', 'goroutine', 'JavaScript runtime', 'VU', 'not Node.js'])

K.lesson('vu', 'Virtual users, iterations and the default function', f'''
{talk('Three words describe every k6 run. A virtual user, VU, is one simulated user. An iteration is one run of the default function by one VU. The default function is the code you export as default, the journey a VU repeats. The script below prints which VU and which iteration is running, using the built in variables __VU, which starts at 1, and __ITER, which starts at 0.')}
{k6('vu-iter', 'Which VU, which iteration', """
import { sleep } from 'k6';

export const options = { vus: 2, iterations: 6 };                   ## 6 iterations shared between 2 VUs

export default function () {
  console.log(`VU ${__VU} is running its iteration ${__ITER}`);     ## __VU starts at 1, __ITER at 0
  sleep(0.2);
}
""", cut='log', expect='VU 2')}
{playground()}
''', kw=['virtual user', 'VU', 'iteration', 'default function', '__VU', '__ITER', 'console.log'])

K.lesson('pick', 'When to pick k6', f'''
{talk('Pick k6 when your team is happy writing code, when tests must run in CI on every change, when you want pass or fail thresholds, when you already use Grafana, or when you need protocol and browser tests in one tool. Pick JMeter when testers prefer a graphical tool, when you need a rare protocol plugin, or when a team already has many JMeter plans. Many companies use both. The skills in this Foundations section, such as test types, percentiles and workload models, work with every tool.')}
{steps('A quick decision guide', [
    'Team writes JavaScript or TypeScript and wants tests in Git: k6.',
    'Team prefers a GUI and record and replay: JMeter (or k6 Studio for k6).',
    'Team writes Python: Locust, or k6 with a small amount of JavaScript.',
    'Need Grafana dashboards and Grafana Cloud: k6.',
    'Need very old or rare protocols through plugins: JMeter.'])}
''', kw=['choose a tool', 'k6 or JMeter', 'tool selection'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Knowing the inside of your tool helps you trust its numbers and avoid its traps.')}
{ladder(
    '<p>k6 plays many pretend users with a JavaScript script.</p>',
    '<p>VUs, iterations, the default function, and how k6 compares with JMeter, Gatling and Locust.</p>',
    '<p>Sobek runtimes per VU on goroutines, synchronous requests, no Node APIs, and memory per VU when planning big tests.</p>',
    '<p>Extensions in Go with xk6, the k6 x subcommands, distributed runs with the k6 Operator and Grafana Cloud k6.</p>')}
{grow('Know what k6 is.', 'Explain VUs and iterations.', 'Choose and extend the right tool.')}
''', kw=['beginner to expert', 'xk6', 'extensions'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Tools</b>: k6 (JavaScript, Go), JMeter (GUI, Java, .jmx), Gatling (code DSLs), Locust (Python), Artillery (YAML).',
    '<b>History</b>: open source 2017, Grafana Labs 17 June 2021, v1.0 May 2025, v2.0 May 2026, v2.4.0 12 November 2026.',
    '<b>Inside</b>: one Go program, one Sobek runtime per VU on a goroutine, not Node.js, not a browser.',
    '<b>Words</b>: VU, iteration, default function, __VU from 1, __ITER from 0.',
    '<b>k6 2.0</b> removed old commands: use k6 cloud login and k6 cloud run.'],
    'Getting started 3.1: install k6 on your own computer.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'k6 test scripts are written in', ['Java', 'JavaScript or TypeScript', 'XML', 'YAML only'], 1, 'Web language.', 'The engine is Go.')
K.quiz('e', 'JMeter test plans are saved as', ['.js files', '.jmx XML files', '.py files', '.yaml files'], 1, 'XML.', 'Usually built in the GUI.')
K.quiz('e', '__VU in k6 starts at', ['0', '1', '-1', '100'], 1, 'Humans count from one.', '__ITER starts at 0.')
K.quiz('m', 'Which company bought k6 in June 2021?', ['Microsoft', 'Grafana Labs', 'Google', 'Apache'], 1, 'Dashboards.', 'Hence the name Grafana k6.')
K.quiz('m', 'Why can one machine run thousands of k6 VUs?', ['Each VU is a full browser', 'Each VU is a small JavaScript runtime on a light goroutine', 'k6 uses the GPU', 'VUs share one runtime'], 1, 'Light threads.', 'Memory per VU is small.')
K.quiz('m', 'Can you require() any npm package in a k6 script?', ['Yes, like Node.js', 'No, k6 is not Node.js. Only bundled code without Node APIs works.', 'Only in Docker', 'Only TypeScript packages'], 1, 'Different runtime.', 'Use k6 modules and jslib, or bundle.')
K.quiz('m', 'What is an iteration in k6?', ['One request', 'One run of the default function by one VU', 'One second', 'One test'], 1, 'One loop.', 'An iteration can hold many requests.')
K.quiz('h', 'Which command replaced k6 cloud script.js in k6 2.0?', ['k6 run --cloud', 'k6 cloud run script.js', 'k6 upload script.js', 'k6 cloud start'], 1, 'Subcommand run.', 'The old positional form was removed.')
K.quiz('h', 'Which JavaScript engine does k6 embed?', ['V8', 'SpiderMonkey', 'Sobek', 'JavaScriptCore'], 2, 'Written in Go.', 'A fork that grew from goja.')
K.quiz('h', 'Which outputs did k6 v2.4.0 deprecate ahead of v3?', ['JSON and CSV', 'InfluxDB and Prometheus remote write', 'Cloud and web dashboard', 'StatsD and Datadog'], 1, 'Move to OpenTelemetry.', 'They still work in v2.4.0 with a warning.')
K.quiz('x', 'Interview: why might a team choose k6 over JMeter?', ['k6 has a GUI', 'Tests as code in Git, JavaScript skills, CI friendly thresholds, low resource use and Grafana integration', 'JMeter is not free', 'k6 supports more old protocols'], 1, 'Developer friendly.', 'JMeter wins on GUI and plugins.')

K.calc('e', '2 VUs share 6 iterations. How many iterations does each VU run on average?', '3', 'Divide.', ['6 iterations.', '2 VUs.', eq('6 ÷ 2 = 3')], check=3)
K.calc('e', 'k6 became open source in 2017 and Grafana bought it in 2021. How many years later?', '4', 'Subtract.', ['2021 − 2017.', '= 4.', eq('4 years')], check=4)
K.calc('m', 'A VU uses about 2 MB of memory. How many GB do 5,000 VUs need? Give 1 decimal.', '9.8', 'MB to GB with 1024.', ['5000 × 2 = 10,000 MB.', '10,000 ÷ 1024.', eq('about 9.8 GB')], check=10000 / 1024, tol=0.05)
K.calc('m', 'A browser based tool uses 300 MB per user. How many times more memory than a 2 MB k6 VU?', '150', 'Divide.', ['300 ÷ 2.', '= 150.', eq('150 times more')], check=150)
K.calc('h', '10 VUs each run an iteration that takes 0.25 s for 30 s. How many iterations in total?', '1200', 'Per VU, then times VUs.', ['One VU: 30 ÷ 0.25 = 120.', '10 VUs.', eq('1,200 iterations')], check=1200)
K.calc('h', 'k6 1.0 came in May 2025 and v2.0 in May 2026. How many months between them?', '12', 'One year.', ['May 2025 to May 2026.', '12 months.', eq('12 months')], check=12)

K.must('Tools', 'k6 (JavaScript, Go engine), JMeter (Java, GUI, .jmx), Gatling (code DSLs), Locust (Python).')
K.must('History', 'Open source 2017, Grafana Labs 17 June 2021, v1.0 May 2025, v2.0 May 2026, v2.4.0 12 November 2026.')
K.must('Inside k6', 'One Go program. Each VU is its own Sobek JavaScript runtime on a goroutine. Not Node.js, not a browser.')
K.must('VU and iteration', 'A VU repeats the default function. One run is an iteration. __VU starts at 1, __ITER at 0.')
K.must('k6 2.0 changes', 'k6 login, pause, resume, scale and status removed, use k6 cloud login and k6 cloud run.')

T = K.topic(
    slug='k6-tools', topic='k6-tools', step=(2, 'Numbers and models', 'k6-f2', 'Percentiles, goals, workload models and the tools.', 'Beginner'),
    title='The tools, and how k6 works inside', short='Tools and k6 inside', badge='2.3', minutes=40,
    lead='k6 compared with JMeter, Gatling and Locust, where k6 came from, how its Go engine runs one JavaScript runtime per virtual user, and what VUs and iterations are.',
    desc='k6 vs JMeter, Gatling, Locust, Grafana Labs, k6 history, k6 2.0, Sobek, goroutine, VU, iteration, __VU, __ITER',
    summary='Load testing tools compared, k6 history and versions, and how k6 runs VUs inside.',
    keywords=['k6 vs JMeter', 'k6 architecture', 'Sobek', 'VU', 'iteration'],
    recap='<p>k6 is a Go program that gives every virtual user its own small JavaScript runtime. It suits teams who want tests as code in CI.</p>',
    added='2026-12-03')
