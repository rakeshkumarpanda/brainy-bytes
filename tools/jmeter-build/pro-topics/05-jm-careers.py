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
<h3>The pocket knife and the kitchen drawer</h3>
<p>In many families there is an old pocket knife. It came from the grandfather, it is scratched, and it has a blade, a saw, a corkscrew, a tin opener and something of which nobody knows what it is for. In the drawer in the kitchen there are knives that cut better. But on a journey one takes the pocket knife along, since one never knows.</p>
<p>JMeter is this knife. It is older than many of the people who use it. Stefano Mazzocchi wrote it at the Apache foundation to test a Java web server called Apache JServ. JServ has not existed for a long time. The tool that was supposed to test it is still there, and in the meantime it can handle web pages, interfaces, databases, message queues, mail and much more. It costs nothing, and anyone may look inside.</p>
{table(['Tool', 'Tests written in', 'Strong at', 'Watch out for'], [
    ['Apache JMeter', 'GUI plans saved as XML, Groovy for logic', 'Many protocols, plugins, no code needed, huge community', 'XML is hard to review in Git, heavier per thread'],
    ['Grafana k6', 'JavaScript', 'Tests as code, light engine, Grafana Cloud', 'Fewer protocols out of the box'],
    ['Gatling', 'Java, Kotlin, Scala, JavaScript, TypeScript', 'Tests as code, efficient engine, rich reports', 'Needs coding skills'],
    ['Locust', 'Python', 'Simple Python tests, distributed mode', 'Python speed per worker'],
    ['OpenText LoadRunner Professional', 'Recorded scripts in several languages', 'Enterprise protocols like SAP and Citrix, support', 'Paid licences']])}
<h3>The neighbours in the drawer</h3>
<p>k6 and Gatling: tests are written as program text. This is nice for developers, since it lies in Git like the rest, and one can see each change. With JMeter there are XML files, and if two people change something at the same time, it gets unpleasant.</p>
<p>Locust: Python. Whoever can do Python is ready in an hour.</p>
<p>LoadRunner: costs money, and for this it can handle old company systems for which there is hardly anything else.</p>
<p>None of them is &ldquo;better&rdquo;. Somebody who says, &ldquo;JMeter is outdated,&rdquo; has probably never had to test an old message queue. And somebody who says, &ldquo;I only do JMeter,&rdquo; has probably never seen how pleasant a test of 20 lines can be.</p>
{run('pick')}
<h3>A decision with points</h3>
<p>The program does something that you can also do on a sheet of paper. One writes down what is important: a window for clicking, no programming, tests as code, many protocols, open source. Each gets a weight. Then each tool gets points.</p>
<p>Here JMeter comes out with 31, k6 with 20, Gatling with 17, Locust with 15. But this is not a ranking list. For this imagined team the many protocols were important, and there were people in it who do not program. Change the weights, &ldquo;tests as code&rdquo; up to the top, and it turns round.</p>
<p>The value of such a table is not the number at the end. It is that the team talks beforehand about what is important to it. Mostly the quarrel about tools is really a quarrel about this.</p>
{note('Brainy Bytes has a separate k6 subject in the same Performance Testing group. Learning both makes you strong: JMeter for breadth of protocols and teams without coders, k6 for tests that live next to the code.', 'tip')}
<h3>Doing the sum by hand once</h3>
<p>Let us calculate JMeter&rsquo;s 31 points. The program gives points from 0 to 3 for six things: a window for clicking 3, usable without programming 3, tests as code 1, many protocols 3, open source 3, a cloud of its own 1. The team has weighted them like this: 2, 2, 1, 3, 3, 0.</p>
<p>3 × 2 + 3 × 2 + 1 × 1 + 3 × 3 + 3 × 3 + 1 × 0 = 31</p>
<p>Now a different team. They are all developers, they do not want any window, and they would like a finished cloud: 0, 0, 3, 1, 3, 2.</p>
<p>JMeter: 0 + 0 + 3 + 3 + 9 + 2 = 17 k6: 0 + 0 + 9 + 2 + 9 + 4 = 24</p>
<p>The same tools, the same points, a different winner. If somebody shows you a comparison of tools on the internet, then look for the weights. They are nearly always missing, and without them the table says more about the author than about the tools.</p>
''', kw=['history', 'Stefano Mazzocchi', 'Apache License', 'k6', 'Gatling', 'Locust', 'LoadRunner'])

K.lesson('project', 'A whole project, phase by phase', f'''
<h3>The wedding of the cousin</h3>
<p>Everybody sees the one day. The bride, the cake, the dancing. Hardly anybody sees the eight months before it: the list of guests, the hall, the argument about the seating plan, the trial meal, the rain plan.</p>
<p>In a performance project the test run is the wedding day. Beginners believe that it is the work. It is the visible part of it.</p>
{viz('jmproject')}
<h3>Six weeks in the animation</h3>
<p>Six weeks are 30 working days. This is how they are divided:</p>
<p>Goals 2 days. Workload 2. Scripts 7. Environment 4. Small runs and baseline 2. Test runs 7. Analysing and improving 4. Report 2.</p>
<p>2 + 2 + 7 + 4 + 2 + 7 + 4 + 2 = 30.</p>
<p>The scripts take longer than nearly everybody plans. Not because of the clicking but because of the numbers that change with each call, the logins, the data. And the environment! &ldquo;We will quickly get a test system.&rdquo; Four days are optimistic for this. Often one waits for three weeks for a permission.</p>
<p>Now choose &ldquo;Only 2 weeks&rdquo;. See what gets squeezed. The days do not disappear evenly in real life either. People save on the goals and on the analysis, since one cannot see them. Then at the end there is a report with 40 pictures and no answer, since nobody had asked the question.</p>
<p>If you only have two weeks, do less, but do it completely. One journey in place of six. One kind of test in place of four. But with a goal, and with a sentence at the end.</p>
{steps('The deliverables you hand over', [
    'A goals sheet signed by the business: p95 per key journey, error rate, throughput, users.',
    'A workload model: mix, peak volume, think time and load shapes, with the data it came from.',
    'Plans in Git, with CSV data scripts, user.properties and a README to run them.',
    'An environment sheet: versions, sizes, data volume, monitoring links, generator machines.',
    'Run logs and dashboards for every run, named with date and build.',
    'The report: verdict, numbers, knee, bottleneck, advice, risks not tested.'])}
<h3>What you hand over</h3>
<p>Six things. The most underestimated is the last half of the last sentence: &ldquo;risks not tested&rdquo;. Write down what you have not done. &ldquo;The payment provider was replaced by a dummy.&rdquo; &ldquo;We tested with 10,000 products, in reality it will be 200,000.&rdquo; It feels as if you were admitting a weakness. Half a year later it is the page that everybody looks for.</p>
''', kw=['project', 'phases', 'deliverables', 'goals', 'environment'])

K.lesson('review', 'Review a plan like a senior engineer', f'''
<h3>The second pair of eyes in the operating theatre</h3>
<p>Before an operation the team stops for a minute. Somebody reads from a sheet. &ldquo;Which patient? Which side? Any allergies?&rdquo; All of them know it. They say it all the same. Since this has been done, far fewer mistakes happen, and it is not because the doctors had been stupid before. It is because everybody overlooks something in their own work.</p>
<p>A plan that will put 5,000 users on to a system has earned such a minute.</p>
{run('lint')}
<h3>Four warnings, one after another</h3>
<p>&ldquo;threads 200: fixed number&rdquo;. Somebody will want 50 tomorrow and will have to change the plan for it. Then there are two versions, and in the end six.</p>
<p>&ldquo;host shop.example.com: hard coded&rdquo;. This is the most dangerous one. If this is the real address, then anybody who starts the plan thoughtlessly is testing the real shop. The address belongs outside, and the emergency value has to be something harmless, localhost.</p>
<p>&ldquo;Make id: BeanShell&rdquo;. Slow. You know this from the last chapter.</p>
<p>&ldquo;View Results Tree: heavy listener&rdquo;. Forgotten after looking for errors. It happens to everyone.</p>
<p>The program only looks for four things, and it needs a second for it. The remaining questions have to be asked by a person.</p>
{jplan('lint', 'A clean plan: host and users from properties, no heavy listeners', LINTPLAN, notes=[
    ('HTTP Request Defaults', 'Server ${__P(host,localhost)}, port 8080.'),
    ('Shoppers', 'Threads ${__P(users,5)}, loop 2.')], show_xml=True)}
<h3>The clean plan</h3>
<p>Address and number come from outside. No heavy listeners. Ten samples, no errors, on average 25 ms. The program that looks for problems finds nothing here.</p>
<p>It is a boring plan, and this is a compliment. A person who has never seen it understands it within a minute.</p>
{table(['Review question', 'Good answer'], [
    ['Numbers', 'Users, duration, host and ramp-up come from __P properties'],
    ['Listeners', 'Only light ones, or none, the -l file has every result'],
    ['Scripting', 'JSR223 with Groovy, cache on, vars.get inside scripts'],
    ['Data', 'CSV files next to the plan, enough unique rows, share mode chosen on purpose'],
    ['Correlation', 'Every dynamic value extracted, with a default that makes failures visible'],
    ['Assertions', 'One meaningful check per page, not ten'],
    ['Version control', 'Plan, data scripts and properties in Git, reviewed by a second person']])}
<h3>How one says it</h3>
<p>A review is not an examination. &ldquo;Why did you do it so stupidly?&rdquo; and nobody will ever show you a plan again. Ask instead: &ldquo;What happens if two people have the same login?&rdquo; Perhaps the other person has thought about it. Perhaps they turn pale. In both cases they have found it themselves.</p>
<p>And have your own plans reviewed, also when you have twenty years of experience. Above all then.</p>
<h3>A sheet for your own pocket</h3>
<p>Make a short list for the last minute before a big run. It must fit on a card, otherwise nobody reads it.</p>
<p>Is the address the right one, and does the person responsible for it know about the test? Is the number of users the one agreed on, multiplied by the number of engines? Are the listeners off? Are there enough rows in the data file? Was the small test with one user green today, and not last week? Where do the results go, and is there room on the disk? Who presses stop, and when?</p>
<p>Seven questions, one minute. Read them aloud, even if you are alone. It feels silly. The one time on which you stop short at the first question and see that it is the real shop makes up for all the other times.</p>
''', kw=['review', 'lint', 'jmx XML', 'Git', 'best practices'])

K.lesson('roles', 'Jobs and how to grow', f'''
<h3>From the apprentice to the master baker</h3>
<p>The apprentice weighs flour. She does it precisely, and she learns what 500 grams feel like. After two years she bakes on her own. After five she notices from the smell that the oven is too hot. The master no longer stands at the oven so often. She decides what is baked in autumn, buys the new oven, and explains to the bank why it is worthwhile.</p>
{table(['Level', 'What you do', 'What to learn next'], [
    ['Starter', 'Record and fix plans, run tests, share dashboards', 'Correlation, CSV data, CLI runs'],
    ['Engineer', 'Own a project, model workloads, run all test types', 'Server metrics, APM, Linux, SQL'],
    ['Senior', 'Find bottlenecks, tune, guide developers', 'Profilers, JVM, databases, cloud scaling'],
    ['Lead', 'Strategy, pipelines, capacity plans, reports for leaders', 'Cost, SRE practices, many tools']])}
<h3>The four levels</h3>
<p>Starter: you repair plans and run them. &ldquo;The test does not work any more.&rdquo; You find out why. Do not look down on this. Here you learn more in half a year than in any course.</p>
<p>Engineer: you have a project of your own from the goals to the report. You no longer ask, &ldquo;How many threads shall I take?&rdquo; You calculate it.</p>
<p>Senior: you do not say, &ldquo;The search is slow.&rdquo; You say, &ldquo;The search is slow since the database reads the whole table with each call, and here is the evidence.&rdquo; Developers come to you before they build something.</p>
<p>Lead: you decide what is not tested. You explain to the management in three sentences what it costs and what it saves.</p>
<p>From one level to the next the tool gets less important. The starter talks about JMeter. The senior talks about the system. The lead talks about the business.</p>
{steps('Build a portfolio you can show', [
    'Put your Brainy Shop plans in a public Git repository with a README and screenshots of the dashboard.',
    'Add a GitHub Actions workflow that runs a short test and fails on a performance gate, as in Run 2.3.',
    'Write a one page report of the knee you found in Pro 1, with your own numbers.',
    'Repeat one test in k6 and compare the two tools in a short blog post.'])}
<h3>Something to show</h3>
<p>&ldquo;I know JMeter,&rdquo; anybody can write. &ldquo;Here is my project&rdquo; is something different. A public folder with your plans for the practice shop, a file with instructions, a picture of the dashboard, a pipeline that turns red when it gets slow. And one page about the knee you have found.</p>
<p>This takes two weekends. Whoever looks at applications has a pile of 60 and 5 minutes for each. A link behind which there really is something will be opened.</p>
<p>Use the practice shop or something of your own for it. Never publish anything from your company, no addresses, no numbers, no data of customers. And do not test somebody else&rsquo;s website in order to have something interesting to show. This would make an impression, but the wrong one.</p>
{see('jmeter', 'jm-ci', 'Pipelines', 'Run 2.3: a performance gate in GitHub Actions and Jenkins.')}
<h3>A normal Tuesday</h3>
<p>What does such a person do all day? Let us accompany somebody who has been doing it for three years.</p>
<p>At nine the nightly test is on the screen. One value is red. Before the first coffee it has been repeated, and it is green. She notes it down all the same.</p>
<p>At ten a conversation with the team that is building a new payment. She does not say much. She asks, &ldquo;What happens if the bank takes ten seconds?&rdquo; Silence. It gets written on the board.</p>
<p>Until one she looks for a number in a plan which changes with every call and which nobody had noticed. This is the part that is never mentioned in job advertisements. It is patience.</p>
<p>After lunch she sits with a colleague from the database. Together they look at one single query. It takes 400 ms, and after one additional line it takes 3. Both of them grin like children.</p>
<p>At four she writes a mail to the head of the department. She needs 40 minutes for five sentences. The shortest text of the day was the hardest work.</p>
<p>There was no test with 10,000 users on this day. There is one perhaps twice a year.</p>
''', kw=['career', 'performance engineer', 'SRE', 'portfolio', 'roles'])

K.lesson('interview', 'Get ready for interviews', f'''
<h3>The driving instructor&rsquo;s question</h3>
<p>In the theory test one ticks what a sign means. In the car the instructor asks, &ldquo;Why did you just slow down?&rdquo; &ldquo;Because there was a ball rolling out from between the cars.&rdquo; With this answer they know that you can drive.</p>
<p>Interviews begin with ticking. What does a timer do? What is the difference between a pre and a post processor? You can learn this. Then somebody leans back and asks, &ldquo;Tell me about a problem that you have found.&rdquo; Here it is decided.</p>
{table(['They ask', 'A strong answer covers'], [
    ['How do you plan a load test?', 'Goals, workload model from logs, Little’s Law, environment, smoke, runs, report'],
    ['How do you handle dynamic values?', 'Extractors, defaults, variables, checking with View Results Tree in debug runs'],
    ['Why not run in GUI mode?', 'Resources, best practices, CLI with -n -l -e -o'],
    ['How do you find a bottleneck?', 'Knee with step load, server metrics, one change at a time, baseline'],
    ['How do you scale to 10000 users?', 'Calibrated threads per engine, many engines, split data, merge results'],
    ['How do you fail a build on bad performance?', 'Read statistics.json or results, compare with goals, exit non zero']])}
<h3>A good answer has a shape</h3>
<p>Situation, what you did, what came out, what you learned. In one minute.</p>
<p>A weak one: &ldquo;I made load tests with JMeter and analysed the results and made suggestions for improvement.&rdquo;</p>
<p>A strong one: &ldquo;The report page of our practice shop took 700 ms. I wanted to know whether this was because of the load. With one user it was also 700, so no. I looked in the program, and there was a fixed wait in it. In a real case I would have looked in the log of the database first. I learned from this always to measure with one user first.&rdquo;</p>
<p>The second one is about a tiny practice shop. It is better all the same. There is a question in it, a number, a conclusion, and a person who thinks.</p>
<h3>Six questions, six short answers</h3>
<p>How do you choose the number of users? &ldquo;From the busiest hour in the log, with Little&rsquo;s law. 1,800 orders with six pages each and 5.4 seconds per page are 17 users.&rdquo;</p>
<p>How do you know that JMeter is not the bottleneck? &ldquo;Processor and memory below 75%, and a second small test beside it with a single user.&rdquo;</p>
<p>Average or 95%? &ldquo;Both, but the goal goes on to the 95%. The average hides those who are badly off.&rdquo;</p>
<p>Why without a window? &ldquo;The window costs memory and time and falsifies the result.&rdquo;</p>
<p>10,000 users? &ldquo;First measure how many one computer can carry, then divide, split the data, put the results together.&rdquo;</p>
<p>And if you do not know something: &ldquo;I do not know. I would look it up here, and try it out like this.&rdquo; This is a very good answer. Those who interview you have been doing this job for years, and they do not know everything either.</p>
{note('The interview questions page of this subject has many more questions with model answers, from beginner to expert.', 'tip')}
<h3>Practising out loud</h3>
<p>Take the six questions from the table and answer them aloud, to a friend, to the dog, or into your telephone. In your head every answer is good. Only when speaking do you notice that after the second sentence nothing more comes.</p>
<p>Stop at one minute. If you listen to the recording, look for two things. Is there a number in it? Is there an &ldquo;I&rdquo;? &ldquo;We optimised the performance&rdquo; leaves open whether you were in the room. &ldquo;I measured with one user, and it was already 700 ms&rdquo; does not.</p>
<p>And prepare a question of your own. &ldquo;Who does what when a test is red?&rdquo; You will learn more about the company from the answer than from its website. If all of them look at each other, you know what your first task would be.</p>
''', kw=['interview', 'questions', 'answers', 'story'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Record, replay, read a report.</p>',
    '<p>Correlation, CSV data, assertions, CLI runs, the dashboard.</p>',
    '<p>Workload models, distributed and cloud engines, monitoring, CI gates.</p>',
    '<p>Bottleneck hunting, capacity planning, plan reviews, clear reports, mentoring.</p>')}
{grow('Finish the Brainy Shop project end to end.', 'Publish it as a portfolio with a pipeline.', 'Find, fix and prove one real bottleneck with a team.')}
<h3>A second example: Benedikt inspects bridges</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Benedikt is 24 and begins with a firm that checks bridges. On the first day he gets a small hammer. He walks along under a bridge and taps. A clear sound is good, a dull one is bad. He puts a chalk cross on it. For three weeks he taps. In the evening he hears tapping in his dreams.</p>
<p>&ldquo;This is boring,&rdquo; he says to old Mrs Falk, who has been doing it for 35 years. &ldquo;Yes,&rdquo; she says. &ldquo;What does the third pillar sound like?&rdquo; He thinks about it. &ldquo;Differently from the others. Not dull. But differently.&rdquo; She puts down her coffee cup. They go there. There is water in it.</p>
<p>In the firm there are newer devices as well, one with ultrasound, one with a camera on a drone. Two colleagues argue all through lunch about which is best. Mrs Falk listens for a while. &ldquo;What is the bridge made of?&rdquo; she asks. Both fall silent. The one is of steel, the other of stone.</p>
<p>In the second year he gets a bridge of his own. He is supposed to say whether it can take the new, heavier buses. He has five weeks, and the lorry with the sandbags for the test is ordered for the last day. He wants to use the time before it for looking forward to it. Mrs Falk asks, &ldquo;How heavy are the buses? How many at the same time? Also in winter, with snow on it? Who gives you the drawings from 1961?&rdquo; The drawings alone took three weeks. The lorry was on the bridge for 40 minutes.</p>
<p>Before he hands in his report, he puts it on her desk. She reads it with a pencil. She makes no crosses. She asks questions. &ldquo;It says &rsquo;loads as usual&rsquo; here. What if somebody reads it who does not know what is usual?&rdquo; He takes it away with him and comes back an hour later with numbers.</p>
<p>On the first page he writes: &ldquo;The bridge can take the buses, one at a time. Two at the same time, no. We could not check the pillar in the river, since the water was too high.&rdquo; His boss wants to delete the last sentence. Benedikt looks over at Mrs Falk. She is looking out of the window and saying nothing. He leaves it in.</p>
<p>In March the water is low. The pillar has a crack. Because of this one sentence somebody had put it on a list, and somebody else had a look.</p>
<p>Years later he applies for a position with the state. There are three people sitting at the table. They ask him about formulas, and he knows most of them. Then one asks, &ldquo;And what is your greatest strength?&rdquo; He thinks for a while. &ldquo;I hear it when something sounds differently,&rdquo; he says. &ldquo;And I write down what I have not checked.&rdquo;</p>
<p>At home, in a drawer, is the small hammer.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I will learn one more tool, then I will be good.&rdquo; After JMeter k6, after k6 Gatling, and then a certificate. The list in the CV gets longer, and in the interview somebody asks, &ldquo;Why does the throughput not rise any further here?&rdquo; and it is quiet. A tool can be learned in two weeks. To understand why something is slow takes years, and it is the same for all the tools. Queues, memory, databases, networks. Whoever knows these is ready to work with any new tool after a few days.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>You have come to the end of the subject. Take a sheet of paper and write down, without looking, the way of a test from the question to the report. Then compare it with the phases in the animation. What did you forget? This is what you should repeat.</p>
<p>And then begin your project, today, with the first step: an empty folder, a file with the name README, and in it one sentence. &ldquo;I want to find out how many visitors the practice shop can cope with, and why no more.&rdquo; Everything that you need for this is in these 31 chapters.</p>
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
