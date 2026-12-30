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
<h3>Four ways to cook rice</h3>
<p>Four neighbours cook rice. One has an electric rice cooker with buttons. One takes a pot and knows by heart how much water is needed. One uses a pressure cooker, because it is quick and she cooks for ten. And one buys it ready-made in a bag. In the evening there is rice on all four tables. If you ask them which way is the best, you will still be sitting there at midnight.</p>
<p>With tools for load tests it is similar. They all do the same thing: they pretend to be many visitors and write down the times. What differs is how you tell them what to do. And that depends mainly on who has to do it.</p>
<h3>Buttons or recipes</h3>
<p>The most important difference is whether you click a test together or write it.</p>
<p>Apache JMeter is the rice cooker with buttons. You open a window, add a &ldquo;thread group&rdquo;, in it a request, in it a check. You can start without being able to program. JMeter has been around since the late nineties, and because of this there is an extension for almost everything. It saves the test as a file in the XML format. That is a text in which every small thing is wrapped in brackets. A machine can read it well and a person cannot. If two colleagues change something in the same test, it is hard to see afterwards who changed what.</p>
<p>The others are recipes. You write down what is to happen. With Gatling in Java, Scala, Kotlin or JavaScript, with Locust in Python, with k6 in JavaScript or TypeScript. Such a test is an ordinary text file. It lies next to the program that it tests. Whoever changes a line can be asked why. And a machine can start it at night without anybody pressing anything.</p>
{table(['Tool', 'Test written in', 'Engine', 'Strong points'], [
    ['Grafana k6', 'JavaScript or TypeScript', 'Go with the Sobek JavaScript engine', 'Tests as code, low memory per VU, thresholds for CI, browser module, Grafana integration'],
    ['Apache JMeter', 'GUI, saved as .jmx XML', 'Java', 'Huge plugin ecosystem, many protocols, no coding needed to start'],
    ['Gatling', 'Java, Scala, Kotlin, JavaScript DSL', 'Scala and Akka', 'Code based, detailed HTML reports'],
    ['Locust', 'Python', 'Python with gevent', 'Python teams, simple distributed mode'],
    ['Artillery', 'YAML plus JavaScript', 'Node.js', 'Quick YAML scenarios, Playwright integration']])}
<h3>How to read the table</h3>
<p>Go through it from the left to the right with a real team in mind. In the second column look for the language that your colleagues speak already. This is worth more than any other property. A tool that only one person can use becomes an orphan as soon as this person goes on holiday.</p>
<p>The third column says what the engine is made of. You notice this when the test becomes large. Each virtual user costs memory. In the case of k6 it is little, since the engine is written in Go, and Go can keep very many small tasks going side by side. So one laptop is enough for a few thousand users, and with some other tools you need several machines earlier.</p>
<p>The last column is what the makers are proud of. Read it with a smile, and nevertheless take it seriously. For k6 it says &ldquo;thresholds for CI&rdquo;. That is, the test itself says at the end whether it has been passed, and a machine can understand this. This is the reason why many teams choose it.</p>
<p>This subject teaches k6. JMeter has a subject of its own in the same group. You do not have to decide today. Everything that you have learned in this section so far, the six shapes, the percentiles, Little&rsquo;s law, holds for all of them. It is like cooking: whoever knows when rice is done can do it in any pot.</p>
''', kw=['k6 vs JMeter', 'Gatling', 'Locust', 'Artillery', 'load testing tools', 'comparison'])

K.lesson('history', 'Where k6 came from', f'''
<h3>A small company with a big idea</h3>
<p>It is worth knowing where a tool comes from, just as with a used car. Who built it, who owned it, and is anybody looking after it?</p>
<p>In Sweden there was a company called Load Impact. It sold load tests as a service. You entered an address, and its machines made many visitors come. Over the years they noticed that developers did not like the tools that were available. They were heavy, one had to click a lot, and they did not fit into the daily work. So they built their own, for people who write code, and called it k6. In 2017 they gave it away as open source. Everybody could look into it, use it and improve it.</p>
<p>In 2021 Grafana Labs bought it. You may know the name from the dashboards with coloured curves that hang on the wall in many offices. This fits together well. One makes the load, and the other shows what it does. Since then the tool has officially been called Grafana k6, and in everyday life everybody goes on saying k6.</p>
{table(['When', 'What happened'], [
    ['2017', 'k6 released as open source by Load Impact'],
    ['17 Jun 2021', 'Grafana Labs acquires k6'],
    ['7 May 2025', 'k6 1.0: stability guarantees, TypeScript support, native extensions'],
    ['12 May 2026', 'k6 2.0: old commands removed, k6 x subcommands, new JSON summary, assertions API'],
    ['12 Nov 2026', 'k6 v2.4.0: experimental native tracing, http.query(), InfluxDB and Prometheus outputs deprecated ahead of v3']])}
<h3>Why the version number matters to you</h3>
<p>Look at the lines for 2025 and 2026. A version 1.0 is a promise: from now on we will not break anything without announcing it. For eight years k6 had been &ldquo;0.something&rdquo;, and all the same thousands of companies used it.</p>
<p>Then in May 2026 version 2.0 came. With a new number in front of the dot, makers are allowed to throw out old things. This is like moving house: one takes the opportunity to get rid of what has been standing in the cellar for years. Some commands and options from earlier no longer exist. This concerns you directly, since the internet does not forget anything. If you look for help, you will find instructions from 2019, copy a line, and k6 answers that it does not know it. The mistake is not yours. The instructions are simply older than the tool.</p>
<p>So get used to two things. With every instruction look at the date first. And with every problem look at your own version first, with the command k6 version. Every script in this subject was run with v2.4.0, and the results that you see here are from real runs.</p>
{note('Old blog posts still show commands such as k6 login cloud or k6 cloud script.js. They were removed in k6 2.0. Use k6 cloud login and k6 cloud run script.js.', 'warn')}
<h3>Is somebody looking after it</h3>
<p>There is a third question that you should ask with every free tool: what happens if the company loses interest? With open source the code remains public. Anybody may carry it on. This is no guarantee, yet it is much better than with a closed product, where one morning only a letter arrives. And in the case of k6 a company stands behind it that earns money with the service around it: large tests in the cloud, storage, support. The tool itself is free. This is a business model that has proved itself with many programs, and it explains why you will meet &ldquo;Grafana Cloud k6&rdquo; in some places in the documentation. You do not need it for anything in this subject.</p>
''', kw=['k6 history', 'Load Impact', 'Grafana Labs', 'k6 1.0', 'k6 2.0', 'k6 v2.4.0'])

K.lesson('inside', 'How k6 works inside', f'''
<h3>The puppet theatre</h3>
<p>Imagine a puppet theatre with a hundred puppets that all play at the same time. How can this be done? You could hire a hundred puppeteers. Each needs a room, a chair, lunch. This becomes expensive and cramped. Or you build a clever machine. One motor drives everything, and each puppet hangs on its own thin thread. The motor pulls at the thread whose turn it is just now. A puppet that is asleep costs nothing.</p>
<p>With older tools one virtual user is often a puppeteer: a &ldquo;thread&rdquo; of the operating system, for which the computer reserves about one megabyte just as a precaution. A thousand users, a gigabyte. k6 is the machine with the thin threads. It is written in Go, and in Go there are goroutines. Such a goroutine begins with a few kilobytes. If a virtual user is waiting for an answer, and they do this most of the time, the motor looks after another.</p>
<h3>Every puppet has its own script</h3>
<p>Now there is one more thing. Your script is written in JavaScript, but the machine is made of Go. So somebody has to translate. For this, k6 has a small JavaScript engine built in, which is called Sobek. And each virtual user gets one of their own. This is as if each puppet had its own copy of the script in its pocket and its own pencil.</p>
<p>If puppet number 3 crosses something out in its copy, number 4 does not notice. This is what is meant by &ldquo;VUs never share variables&rdquo;. Beginners stumble over this in the second week at the latest. They write a counter at the top of the script, let ten users count, and expect 10 in the end. Each has counted its own number, and it says 1 everywhere. It is not a mistake. It has been built this way on purpose, since only in this way does nobody have to wait for anybody else.</p>
{viz('k6arch')}
<h3>What the animation shows</h3>
<p>First k6 reads the script and looks for the options, for how many are there to be and for how long. Then four users are made, each with its own engine. And then they run side by side. Each does one round, and as soon as it is finished, it begins the next.</p>
<p>Count the blocks: 10 seconds, 2 seconds per round, so 5 rounds per user, with 4 users 20. Now set the time for one round to 5 seconds. You get 2 rounds each, 8 altogether. Nobody has changed the number of users, and yet less than half as much is happening on the server. This is again Little&rsquo;s law, now as a picture.</p>
<p>At the end all the measurements flow into one place. The puppets do not calculate any averages. They only call out, &ldquo;Request finished, 9 milliseconds!&rdquo; and one bookkeeper writes everything down. It is this bookkeeper who prints the result at the end.</p>
<h3>It looks like Node, and it is not Node</h3>
{versus('k6 JavaScript compared with Node.js', ['Question', 'k6', 'Node.js'], [
    ['Engine', 'Sobek, inside a Go program', 'V8'],
    ['npm packages', 'Only if bundled, no Node APIs', 'Yes'],
    ['Requests', 'Synchronous http.get returns the response', 'Asynchronous fetch with await'],
    ['One runtime per', 'Virtual user', 'Process']],
    'Write plain modern JavaScript and use the k6 modules for everything else.')}
<p>This table prevents an entire afternoon of frustration. JavaScript is the language. A browser and Node.js are places in which it lives, and each place has its own furniture. In a browser there is &ldquo;document&rdquo;, the page. In Node there are files and packages from npm. In k6 there is neither of the two. The language is the same, the furniture is different. Instead you have k6/http, k6/metrics and a few more.</p>
<p>Notice the third line as well. In Node one fetches something from the network with await, because the program goes on doing other things in the meantime. In k6 http.get simply waits until the answer is there and then goes to the next line. Why is this allowed? Because each user is a person of their own. A person also waits until the page is there before clicking on. This makes scripts wonderfully simple. You read them from top to bottom, like a slip of paper.</p>
<p>And there is a practical consequence. When you look for a solution on the internet and find something for Node, it will usually not work. Look for &ldquo;k6&rdquo; in the text. If it begins with require(&rsquo;fs&rsquo;), close the page.</p>
''', kw=['k6 architecture', 'Go', 'Sobek', 'goroutine', 'JavaScript runtime', 'VU', 'not Node.js'])

K.lesson('vu', 'Virtual users, iterations and the default function', f'''
<h3>The three words on every line</h3>
<p>A sports teacher sends children on a round through the woods. There are two children, Asha and Ben. One round is one run through the woods. And on a board there is the route: past the lake, round the oak, back again.</p>
<p>The child is the virtual user, VU for short. One run is an iteration. The route on the board is the default function. Everything that k6 reports to you uses these three words. &ldquo;6 iterations, 2 VUs&rdquo; means that two children ran six rounds in total. It does not say who ran how many. If Ben is quicker, he may have run four and Asha two.</p>
{k6('vu-iter', 'Which VU, which iteration', """
import { sleep } from 'k6';

export const options = { vus: 2, iterations: 6 };                   ## 6 iterations shared between 2 VUs

export default function () {
  console.log(`VU ${__VU} is running its iteration ${__ITER}`);     ## __VU starts at 1, __ITER at 0
  sleep(0.2);
}
""", cut='log', expect='VU 2')}
<h3>Reading the diary of the two children</h3>
<p>The script writes one line per round. In it are two special variables that k6 provides by itself. They begin with two underscores so that nobody uses the name by accident. __VU is the number on the child&rsquo;s shirt, and __ITER is how many rounds this child has already run.</p>
<p>In the result each has run three, numbers 0, 1 and 2. Notice that the shirts begin with 1 and the rounds with 0. This is confusing, and there is no deep reason for it. Computers like to begin counting at 0, and with people one begins at 1. Simply remember it, since later you will use both numbers in order to give each user their own account from a list, and then one step too many or too few decides whether two children fight over the same shirt.</p>
<p>Notice also who comes first. In the first line it is VU 2 and not VU 1. If you start the test again, it may be the other way round. They run side by side, and nobody has laid down an order. Never write a script in which user 1 has to be finished before user 2. If something has to happen first, for example preparing the data, there is a separate place for this, and it comes in the chapter on the life of a test.</p>
<h3>What is meant by shared rounds</h3>
<p>The options say vus: 2 and iterations: 6. These are six rounds altogether, not six each. They lie in a pile, and whoever is free takes the next. If instead of this you write a duration, 10 seconds for example, then there is no pile. Everybody runs until the whistle blows. For the first tries the pile is more practical, since you know exactly how many requests will come. For real load tests one takes the time, because one wants to know what the system can do in this time.</p>
{playground()}
<p>Try three small things here. Set the users to 3 and leave the rounds at 6, and look at how they are divided up. Then make one of the children slower, by letting VU 1 sleep for longer. Now the other one runs more rounds. And finally put a counter outside the function, let it be increased in each round, and print it. You will see that each child counts for itself. Whoever has seen this once will never forget that there is no shared memory.</p>
''', kw=['virtual user', 'VU', 'iteration', 'default function', '__VU', '__ITER', 'console.log'])

K.lesson('pick', 'When to pick k6', f'''
<h3>Which shoes for which path</h3>
<p>Nobody asks in a shoe shop, &ldquo;Which is the best shoe?&rdquo; The assistant would ask back, &ldquo;Where do you want to go?&rdquo; For a mountain you need something different from what you need for a dance.</p>
<p>So let us look at four people who want to go somewhere.</p>
<p>Meera is a developer. Her team writes the user interface in TypeScript. Each change is tested automatically before it is accepted. She wants a small load test to run there as well, and it is to say yes or no. For her k6 is nearly made to measure. The language is known, the test is a file, and the thresholds say yes or no.</p>
<p>Tomás has been a tester for fifteen years. He knows the system inside out, and he does not like to write code. In his company there are 80 finished test plans in JMeter. For him it would be a loss to start again from the beginning. He stays with JMeter, and he is right.</p>
<p>Li works with data. She and all her colleagues write Python all day long. For her Locust feels like home. And Sam has to test an old system that speaks a protocol from the nineties. For this there is an extension for JMeter that somebody wrote in 2009, and for k6 there is none. The decision has been made without Sam having to think about it.</p>
{steps('A quick decision guide', [
    'Team writes JavaScript or TypeScript and wants tests in Git: k6.',
    'Team prefers a GUI and record and replay: JMeter (or k6 Studio for k6).',
    'Team writes Python: Locust, or k6 with a small amount of JavaScript.',
    'Need Grafana dashboards and Grafana Cloud: k6.',
    'Need very old or rare protocols through plugins: JMeter.'])}
<h3>Do not choose for ever</h3>
<p>People make this decision heavier than it is. A script for one journey is written in a day. If after a month you notice that it does not suit you, you have lost one month and not ten years. And what you have learned stays with you: which journeys there are, how the mix looks, what the goals are. This is by far the larger part of the work, and it does not depend on any tool.</p>
<p>It also happens that a company uses two. The old plans go on running in JMeter, and new things are written in k6. This is not untidy. In a workshop there is more than one screwdriver as well.</p>
<p>Only one thing is really bad: comparing numbers from two tools with each other as if they were the same. Each measures a little differently, begins its clock at a different moment and treats pauses differently. If you change over, let both run side by side for a while, and take the new numbers as a new beginning.</p>
''', kw=['choose a tool', 'k6 or JMeter', 'tool selection'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>k6 plays many pretend users with a JavaScript script.</p>',
    '<p>VUs, iterations, the default function, and how k6 compares with JMeter, Gatling and Locust.</p>',
    '<p>Sobek runtimes per VU on goroutines, synchronous requests, no Node APIs, and memory per VU when planning big tests.</p>',
    '<p>Extensions in Go with xk6, the k6 x subcommands, distributed runs with the k6 Operator and Grafana Cloud k6.</p>')}
{grow('Know what k6 is.', 'Explain VUs and iterations.', 'Choose and extend the right tool.')}
<h3>A wrong belief</h3>
<p>&ldquo;k6 is a kind of browser. It opens my page the way a visitor sees it.&rdquo; No. In its normal way of working it only fetches what you name. If you write http.get for the start page, it fetches this one text. The 40 pictures, the fonts and the program code that a browser would load afterwards are not fetched, and nothing is drawn. So the time that k6 shows is the time of the server and of the network. What the visitor waits for in the end is longer.</p>
<p>Think of a restaurant. k6 measures how long the plate takes from the order to the table. It does not measure how long the guest needs in order to eat it. For the question &ldquo;can the kitchen cope with 500 guests?&rdquo; this is exactly right. For the question &ldquo;when does the visitor see something on the screen?&rdquo; there is a browser module, and it has its own chapter in the section on protocols. Both belong together, and one does not replace the other.</p>
''', kw=['beginner to expert', 'xk6', 'extensions'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through the four people in the lesson on choosing once more, and add a fifth: yourself. Write down which language you know best, whether you would like a test to run automatically with each change, whether there are already tests in your team, and whether your system speaks something unusual. Four short answers. Compare them with the quick guide. If you are reading this without a team and only want to learn, k6 is a good beginning, since you need nothing but a text editor and one single program.</p>
<p>Then set the animation to 8 users and a round of 0.5 seconds. Before you press Play, calculate how many rounds there will be in 10 seconds. If you come to 160, you have understood the whole engine room.</p>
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
