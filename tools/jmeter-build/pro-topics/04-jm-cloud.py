# Pro 4: JMeter in the cloud. Facts: Azure Load Testing docs (test types URL, JMX and Locust, VUs = threads x engine
# instances, keep threads under 250 per engine, engines healthy below 75 percent CPU and memory, up to 400 engine
# instances per test run, test duration up to 24 hours, the test config YAML keys version v0.1, testId, testPlan,
# testType JMX, engineInstances, configurationFiles, splitAllCSVs, failureCriteria such as avg(response_time_ms) > 300 and
# percentage(error) > 50, autoStop errorPercentage and timeWindow, properties userPropertyFile, the Azure Pipelines task
# AzureLoadTest@1). Distributed Load Testing on AWS docs (ECS tasks on AWS Fargate launched by Step Functions, Taurus in
# standard mode for JMeter, k6, Locust and simple HTTP tests, native mode runs jmeter -n -t, task count x concurrency).
# Kubernetes Indexed Jobs (completionMode Indexed, JOB_COMPLETION_INDEX). The three engine run is real, made while
# building this chapter: three JMeter processes on one machine, merged results, one dashboard with jmeter -g.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-cloud')
K = Kit()

K.code('merge', r'''
# Merge the CSV results of several engines into one file: keep the header of the first file only
engines = {
    "engine1.jtl": ["timeStamp,elapsed,label,success", "1700000000000,21,Home,true", "1700000000300,22,Search,true"],
    "engine2.jtl": ["timeStamp,elapsed,label,success", "1700000000100,20,Home,true"],
    "engine3.jtl": ["timeStamp,elapsed,label,success", "1700000000200,23,Search,false"],
}
merged = []
for i, (name, lines) in enumerate(engines.items()):
    merged += lines if i == 0 else lines[1:]
for line in merged:
    print(line)
print(len(merged) - 1, "samples. Now run: jmeter -g all.jtl -o report")
''')

K.code('split', r'''
# Split one users.csv so every engine gets its own rows, like splitAllCSVs in Azure Load Testing
rows = [f"user{i},secret" for i in range(1, 11)]
engines = 3
for e in range(engines):
    part = rows[e::engines]               # every third row, starting at row e
    print(f"engine {e + 1}: {len(part)} rows -> {part}")
''')

ENGINE = J.plan('Engine plan', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', '${__P(users,5)}', ramp=2, loops=-1, duration='${__P(secs,10)}', kids=[
        J.http('Home', '/'), J.http('Search', '/api/products?q=o'), J.uniform_timer(200, 200)])])

THREE = '''$ jmeter -n -t engine.jmx -l engine1.jtl -j engine1.log -Jusers=5 -Jsecs=10 &
$ jmeter -n -t engine.jmx -l engine2.jtl -j engine2.log -Jusers=5 -Jsecs=10 &
$ jmeter -n -t engine.jmx -l engine3.jtl -j engine3.log -Jusers=5 -Jsecs=10 &
engine 1: summary =    141 in 00:00:10 =   14.0/s Avg:    21 Min:    21 Max:    48 Err:     0 (0.00%)
engine 2: summary =    138 in 00:00:10 =   13.7/s Avg:    21 Min:    20 Max:    46 Err:     0 (0.00%)
engine 3: summary =    144 in 00:00:10 =   14.4/s Avg:    21 Min:    21 Max:    45 Err:     0 (0.00%)
$ head -1 engine1.jtl > all.jtl
$ for f in engine1.jtl engine2.jtl engine3.jtl; do tail -n +2 $f >> all.jtl; done
$ jmeter -g all.jtl -o report
$ ls report
content  index.html  sbadmin2-1.0.7  statistics.json
statistics.json Total: 423 samples, 43.1 per second, 0.0 percent errors, 95% line 22 ms'''.split('\n')

K8S = '''apiVersion: batch/v1
kind: Job
metadata:
  name: shop-load
spec:
  completions: 3            # three engines in total
  parallelism: 3            # all three at the same time
  completionMode: Indexed   # each pod gets JOB_COMPLETION_INDEX 0, 1, 2
  backoffLimit: 0           # a failed load test is not retried by itself
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: jmeter
          image: registry.example.com/brainy/jmeter:5.6.3   # built from the Dockerfile of Run 2.3
          command: ["sh", "-c"]
          args:
            - jmeter -n -t /plans/shop.jmx
              -l /results/engine-$JOB_COMPLETION_INDEX.jtl
              -Jusers=250 -Jsecs=600 -Jhost=shop.test.svc
          resources:
            requests: { cpu: "2", memory: "3Gi" }
            limits: { cpu: "2", memory: "3Gi" }
          env:
            - name: HEAP
              value: "-Xms2g -Xmx2g -XX:MaxMetaspaceSize=256m"
          volumeMounts:
            - { name: plans, mountPath: /plans }
            - { name: results, mountPath: /results }
      volumes:
        - name: plans
          configMap: { name: shop-plan }
        - name: results
          persistentVolumeClaim: { claimName: load-results }'''

AZURE = '''version: v0.1
testId: shop-peak
displayName: Brainy Shop peak hour
description: Checkout journey at the peak hour load
testPlan: shop.jmx
testType: JMX
engineInstances: 4
configurationFiles:
  - users.csv
splitAllCSVs: True
properties:
  userPropertyFile: 'user.properties'
failureCriteria:
  - avg(response_time_ms) > 300
  - percentage(error) > 1
autoStop:
  errorPercentage: 80
  timeWindow: 60'''

PIPE = '''- task: AzureLoadTest@1
  inputs:
    azureSubscription: $(serviceConnection)
    loadTestConfigFile: 'config.yaml'
    loadTestResource: $(loadTestResource)
    resourceGroup: $(loadTestResourceGroup)'''

K.lesson('why', 'Why run JMeter in the cloud', f'''
<h3>Marquees for one weekend</h3>
<p>A village celebrates its 800th anniversary. 4,000 guests are expected, and the community hall holds 150. Nobody would think of building a hall for 4,000. One rents marquees, tables and benches, for three days, and on Monday it is all gone again.</p>
<p>With big load tests it is the same. For 50,000 users one would need 20 strong computers. Three times a year for an hour. For the rest of the time they would stand in the cellar and gather dust. So one rents them. This is what the cloud is: computers belonging to somebody else that one can have within a minute and give back after an hour.</p>
<h3>The second reason: from where</h3>
<p>The people do not all live in the same building as your server. A customer in Sydney waits for the light in the cable alone. From Europe to Australia and back is more than a quarter of a second. If you test from the room next door, you will never see this. In the cloud you can say, &ldquo;Two of them in Ireland, two in Mumbai, one in São Paulo.&rdquo;</p>
{table(['Way', 'You manage', 'Good when'], [
    ['Own machines with RMI distributed mode', 'Machines, network, firewall, RMI keys', 'A lab with fixed machines'],
    ['Own containers on Docker or Kubernetes', 'Images, cluster, results storage', 'You already run a cluster near the system'],
    ['Azure Load Testing', 'The plan and a YAML file', 'Systems on Azure, pipelines in Azure DevOps or GitHub'],
    ['Distributed Load Testing on AWS', 'A solution you deploy into your account', 'Systems on AWS, tests from several regions'],
    ['Commercial platforms', 'The plan, the service does the rest', 'Teams that want reports and support out of the box']])}
<h3>Five ways, from &ldquo;do everything yourself&rdquo; to &ldquo;just upload&rdquo;</h3>
<p>At the top you have computers of your own and do everything yourself. At the bottom you upload your plan, enter a card number, and get a finished report.</p>
<p>In between it is like eating. You can cook for yourself, you can order ingredients in a box with a recipe, or you can go to a restaurant. The further down, the less work, and the more expensive per portion. If you test once a year, go to the restaurant. If you test every night, learn to cook.</p>
<p>If your company already is with one of the big providers, take theirs. The difference between the services is smaller than the trouble of getting a new supplier through your purchasing department.</p>
{note('The cloud changes nothing about the rules. Only load test systems you own or have written permission to test, and tell the people who run them first. A big test from the cloud looks just like an attack to a firewall.', 'warn')}
<h3>When the cloud is not needed at all</h3>
<p>Before you rent anything, do the sum from the chapter on the workload. 18,000 orders in one hour, six pages each, are 162 users who think. A single ordinary laptop can do this and is bored while doing it. For most companies in the world this is the largest day of the year.</p>
<p>The cloud is needed if one computer is really not enough, and you have measured this. Or if you want to know what it feels like from far away. Or if your line at home is too thin. Or if the test has to run every night and no laptop is supposed to be left switched on.</p>
<p>&ldquo;We want 100,000 users&rdquo; is often a wish and not a result. Ask politely where the number comes from. In many cases somebody has mixed up the visitors per day with the visitors at the same time. 100,000 visitors per day who each stay for three minutes are about 200 at the same time on average, and perhaps 800 at the busiest moment.</p>
''', kw=['cloud', 'Kubernetes', 'Azure Load Testing', 'AWS', 'BlazeMeter', 'OctoPerf'])

K.lesson('engines', 'Engines: every copy runs the whole plan', f'''
<h3>The photocopied sheet of music</h3>
<p>A choir director has a song for four voices and wants it louder. She photocopies the sheet and gives it to three more choirs. Now four choirs are singing. Each one sings the whole song, from the first to the last bar, and not a quarter of it.</p>
<p>This is the most important idea in this chapter, and the one that is most often misunderstood. In the cloud there is no distribution. If your plan says 1,000 users, and you start four engines, then you do not get 4 times 250. You get four times 1,000. An engine is a computer with JMeter on it, and each engine runs the complete plan.</p>
{eq('total users = threads per engine × engines')}
{viz('jmcloud')}
<h3>Planning in the animation</h3>
<p>You need 1,000 users. 250 per engine is what Azure recommends as a guide. 1,000 ÷ 250 = 4 engines. So in the plan it has to say 250, and best of all as a property, so that you need not change the plan.</p>
<p>Second suggestion: 1,000 in one engine. The animation warns. It might even go well if your plan is light. In the last chapter you learned how to find out.</p>
<p>Third: the tick at &ldquo;Split the CSV&rdquo; is taken away. Now all four read the same file from the top.</p>
{run('split')}
<h3>Dealing out like a pack of cards</h3>
<p>Ten users, three engines. The program deals them out like cards: the first to 1, the second to 2, the third to 3, the fourth to 1 again. In the end 4, 3 and 3.</p>
<p>Without this user1 would log in on all three at the same time. Many systems then throw out the first one. You would see errors that do not exist in reality, and you would look for them for a long time. Azure can do this splitting itself with one line, splitAllCSVs. Elsewhere you do it beforehand with a small script.</p>
{gotcha('If every engine reads the same users.csv from the top, the same user logs in from 4 engines at once, and sessions clash. Split the file across engines (Azure has splitAllCSVs for this), or build the user name from the engine number.')}
<h3>What else should not exist twice</h3>
<p>Think of everything that has to be unique: numbers for orders, e-mail addresses, file names. If the plan counts &ldquo;order 1, order 2, order 3&rdquo;, then with four engines there are four orders with the number 1. Put the number of the engine in front: 2-0001, 3-0001.</p>
<h3>The ramp up is copied as well</h3>
<p>A detail that surprises many people. If your plan says &ldquo;250 users within 60 seconds&rdquo; and you start four engines, then all four begin at the same moment. So it is not 250 but 1,000 users within 60 seconds. The slope is four times as steep.</p>
<p>This may be what you want. If not, then make the ramp up four times as long, so 240 seconds. Then together they climb at the pace that you had in mind.</p>
<p>The same goes for everything that has to do with a speed. If the plan has a Constant Throughput Timer with 600 per minute, then four engines make 2,400 per minute. So divide this number as well. A good habit: write a small table on paper before each big run. On the left what is in the plan, on the right the same times the number of engines. Look at the right-hand column and ask yourself, &ldquo;Is this what I promised the people from the server?&rdquo;</p>
''', kw=['engine', 'engine instances', 'threads per engine', 'splitAllCSVs', 'virtual users'])

K.lesson('local', 'Try the engine pattern on your own machine', f'''
<h3>The dress rehearsal in the living room</h3>
<p>Before a theatre group rents a hall, it rehearses in the living room. The sofa is the ship, and the kitchen chair is the throne. All the mistakes that have to do with the text come to light there, for free.</p>
<p>You can try out the whole idea of the cloud on one computer. Three JMeters at the same time. Each has its own results file, and at the end you put them together.</p>
{jplan('engine', 'One plan, many engines: users and duration from properties', ENGINE, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,5)}, Duration ${__P(secs,10)} seconds.'),
    ('Uniform Random Timer', '200 ms plus up to 200 ms before each sampler.')], run=False)}
{term(THREE, 'Real run of three engines on Linux')}
<h3>What happened there</h3>
<p>Three times the same command, and each with an & at the end. This means, &ldquo;Do it in the background, I will go on typing.&rdquo;</p>
<p>After ten seconds three summaries come: 141, 138 and 144 samples. 14.0, 13.7 and 14.4 per second. They are similar but not equal, since each one has its own random pauses.</p>
<p>Then the putting together. head -1 takes the first line, the headings, from one file. tail -n +2 takes everything from the second line on, from each of the three. All of it goes into one file. Then jmeter -g makes the report.</p>
<p>141 + 138 + 144 = 423. In the report it says 423. Nothing was lost.</p>
<p>And 14.0 + 13.7 + 14.4 = 42.1. The report says 43.1 per second. Why not exactly the same? Each file has its own beginning and end, and in the joined one it is calculated from the very first to the very last. Small differences of this kind are normal.</p>
{run('merge')}
<h3>What you must never add up</h3>
<p>Samples you may add up. Throughput roughly as well. Percentiles never.</p>
<p>Engine 1 has a 95% line of 200 ms, engine 2 one of 1,000. The common one is not 600. It depends on how many samples there are above and below, and for this you need all the single values. This is why the files are joined first and the report is made afterwards, and not the other way round.</p>
<p>The same goes for the clock. If one of the computers is wrong by two minutes, then its samples are shifted by two minutes in the curves. In the cloud the clocks are usually set automatically. With computers of your own, look.</p>
{note('On Windows PowerShell start each engine with <code>Start-Process jmeter.bat -ArgumentList "-n -t engine.jmx -l engine1.jtl -Jusers=5"</code>, then join the files with Get-Content and Select-Object -Skip 1.', 'tip')}
''', kw=['merge results', 'jmeter -g', 'parallel engines', 'one report'])

K.lesson('k8s', 'Your own engines on Kubernetes', f'''
<h3>The foreman on the building site</h3>
<p>&ldquo;I need three people for this wall. Each gets a number. If they are finished, they go home.&rdquo; The foreman does not say who comes. He says how many. If you ask him, &ldquo;How many are still working?&rdquo; he knows.</p>
<p>Kubernetes is this foreman, for programs in boxes. You write on a sheet of paper what you want, and it takes care that it happens. For load tests there is a suitable kind of job, the Indexed Job: a fixed number, each with a number of its own, and when they are finished, it is over.</p>
{show('shop-load-job.yaml', K8S, lang='yaml')}
<h3>Reading the sheet</h3>
<p>completions: 3 and parallelism: 3. Three altogether, and all three at the same time. If it said parallelism: 1, they would come one after another, and it would be three small tests instead of a big one. This is a popular mistake.</p>
<p>completionMode: Indexed. Each gets a number, 0, 1, 2. The box finds it in the variable JOB_COMPLETION_INDEX. With it the results file gets its name: engine-0.jtl, engine-1.jtl. Otherwise all three would write into the same file.</p>
<p>backoffLimit: 0. If one of them dies, do not start it again. For a normal program restarting is sensible. In a load test after ten minutes an additional engine would suddenly begin again at the ramp up, and the results would be a mixture of two tests.</p>
<p>Then the resources, processor and memory for each. Set these. Otherwise the foreman may put all three on the same computer, and they take away each other&rsquo;s air to breathe.</p>
{steps('Run it', [
    'Build and push the JMeter image from Run 2.3 to your registry.',
    'Put the plan in a ConfigMap: <code>kubectl create configmap shop-plan --from-file=shop.jmx</code>.',
    'Create a PersistentVolumeClaim named load-results that many pods can write to.',
    'Start the engines: <code>kubectl apply -f shop-load-job.yaml</code>.',
    'Watch them: <code>kubectl get pods -l job-name=shop-load -w</code> and <code>kubectl logs -f POD_NAME</code>.',
    'When all pods finish, join the engine files and run <code>jmeter -g all.jtl -o report</code>.'])}
<h3>A tip from practice</h3>
<p>Do not put the engines on the same computers on which the shop is running. It sounds obvious, but in a cluster it easily happens, because the foreman distributes as he likes. Then the test takes away the power from the shop that it wants to measure. There is a setting for this with which one can say, &ldquo;Only on these computers.&rdquo; Ask those who look after the cluster. They will be glad that you asked before.</p>
{note('Run the engines in the same region as the system for capacity tests, and in the regions of your users when you want real network delays too. Measure the CPU and memory of the pods during the run, the 75 percent rule from Pro 3 still applies.', 'tip')}
''', kw=['Kubernetes', 'Indexed Job', 'JOB_COMPLETION_INDEX', 'ConfigMap', 'PersistentVolumeClaim'])

K.lesson('azure', 'Azure Load Testing step by step', f'''
<h3>The laundry</h3>
<p>You bring the bag, say &ldquo;40 degrees, no starch&rdquo;, and come back in the evening. You do not know what kind of machines are standing there, and you do not want to know.</p>
<p>With Azure Load Testing you bring your plan, the user list and a small sheet with your wishes. The service starts the engines, runs the test, collects everything, draws the curves and switches the engines off again.</p>
{steps('Set it up', [
    'In the Azure portal, create an Azure Load Testing resource in the region near your system.',
    'Open it, choose Create, then Upload a script, and add shop.jmx, users.csv and user.properties.',
    'On the Load tab set Engine instances, for example 4 for 1000 users with 250 threads in the plan.',
    'On the Test criteria tab add the goals, for example average response time over 300 ms or errors over 1 percent fail the test.',
    'Optionally add the Azure resources of your app under Monitoring, so server metrics appear next to the client metrics.',
    'Run the test and read the dashboard. Download the results and the JMeter log when you need more detail.'])}
{show('config.yaml', AZURE, lang='yaml')}
<h3>The sheet with your wishes</h3>
<p>testPlan: which file. engineInstances: 4, so four engines. If the plan says 250, this makes 1,000. splitAllCSVs: True, so please deal out the cards.</p>
<p>failureCriteria is the gate that you know from the pipelines. Average above 300 ms: failed. Errors above 1%: failed.</p>
<p>autoStop is the emergency brake. If too much goes wrong for a certain time, the service stops by itself. In the cloud each minute costs money, and a test that produces 100% errors for an hour is the most expensive kind of nothing.</p>
{show('azure-pipelines.yml (step)', PIPE, lang='yaml')}
<h3>From the pipeline</h3>
<p>With these few lines the same test starts from the pipeline. The sheet lies in Git next to the plan. If somebody changes the number of engines, one can see who it was.</p>
<h3>What the service allows</h3>
<p>In December 2026 its page with the limits says at most 400 engines per test run and at most 24 hours. New customers often start with far less, in some cases with a single engine or a few, and can ask for more. Do this two weeks before your big test and not the day before. It is a form, and somebody has to read it.</p>
{note('The failure criteria use the client metrics response_time_ms, latency, error, requests_per_sec and requests with aggregates like avg, min, max, percentage and count. Check the exact spelling in the current docs before you copy a rule, the examples change between versions.', 'exam')}
''', kw=['Azure Load Testing', 'engineInstances', 'failureCriteria', 'autoStop', 'AzureLoadTest@1', 'config.yaml'])

K.lesson('aws', 'Distributed Load Testing on AWS', f'''
<h3>The set for building it yourself</h3>
<p>There is furniture that is delivered finished, and there is the kind in a flat box, with all the parts and good instructions. You put it up yourself, and afterwards it is in your own room.</p>
<p>Distributed Load Testing on AWS is a box of this kind. It is not a service that you simply call up. You install it in your own account, with a few clicks, and then a small website of your own is there on which you start tests.</p>
{table(['Setting in the console', 'Meaning'], [
    ['Test type', 'JMeter, k6, Locust or simple HTTP endpoint'],
    ['Script', 'Your .jmx, or a zip with the plan, CSV files and plugins'],
    ['Task count', 'How many containers in each region'],
    ['Concurrency', 'Virtual users per task in standard mode'],
    ['Ramp up and hold', 'How fast to reach the load and how long to keep it'],
    ['Regions', 'Where the tasks start, to test from near your users']])}
<h3>Two ways of driving</h3>
<p>Standard: a program in between called Taurus takes your plan, and what you enter in the console counts, so the number per box, the ramp up, the duration. What the plan says about this is overwritten.</p>
<p>Native: JMeter is started directly, jmeter -n -t. Here nothing is overwritten. What is in the plan counts, and each box runs the plan in full. You can only turn the number of boxes. If the plan has 200 users, then with five boxes it is 1,000. 1,100 is not possible.</p>
<p>This leads to a typical mistake. Somebody has 200 in the plan and enters 50 in the console. In standard mode it is 50 per box, in native mode 200. So before each big run look at which way it is set, and do the sum once on paper.</p>
<h3>What runs in the background</h3>
<p>When you press the button, a set number of boxes is started. They run on Fargate. This is Amazon&rsquo;s name for &ldquo;boxes without your having to look after a computer&rdquo;. You pay for the time during which they are running. In the end all results lie in a storage space in your account.</p>
{note('Both cloud services cost money while engines run. Start with 1 engine for 5 minutes to check the plan, the files and the goals, then scale up.', 'tip')}
<h3>What does an hour cost</h3>
<p>Let us calculate with invented round numbers, only to see the way. An engine costs 0.20 per hour. 20 engines for one hour: 4.00. This is little. But there are two items that people forget. The data which your server sends out usually cost money as well. 3.6 million pages of 100 KB each are 360 GB, and at 0.08 per GB this is 28.80, seven times as much as the engines. And the second: whoever forgets to switch off pays through the night. Put a limit into every test, and set an alarm in the account at an amount that would hurt you.</p>
<p>The real prices are on the provider&rsquo;s page, and they change. The way of calculating stays.</p>
''', kw=['AWS', 'Fargate', 'ECS', 'Taurus', 'Step Functions', 'task count', 'concurrency'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>One machine in CLI mode.</p>',
    '<p>Several engines with properties, merged results, one dashboard.</p>',
    '<p>Kubernetes Jobs or a managed service, split CSV data, failure criteria.</p>',
    '<p>Regions chosen on purpose, engine health and server metrics together, pipeline driven, cost aware.</p>')}
{grow('Run three engines on your machine and merge the results.', 'Write a Kubernetes Job or an Azure config.yaml for your plan.', 'Run a pipeline that fails on the criteria.')}
<h3>A second example: the singing record of Porto Alto</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A coastal town wants to set a record: 10,000 people sing the same song at the same time. In the town itself there are 6,000. Conductor Beatriz has an idea: ten places along the coast, 1,000 each, and all sing at noon.</p>
<p>She sends off a sheet with the song. The first answer comes from the lighthouse village. &ldquo;We are 1,000 and will sing the first tenth.&rdquo; Beatriz has to laugh. &ldquo;No! Everybody sings everything!&rdquo; From this day on it says in capital letters at the top: &ldquo;WHOLE SONG.&rdquo;</p>
<p>Next the solo. In the song there is a line that one person sings alone, &ldquo;I am Maria from the harbour.&rdquo; With ten places there would be ten Marias from the harbour. So each place gets its own line. Maria from the harbour, João from the lighthouse, Rosa from the mill.</p>
<p>A month before the day she makes a rehearsal, at home, in the garden, with three groups of five neighbours each: one behind the house, one in front of it, one on the balcony. Each has a small recorder. In the evening she puts the three recordings together, and they do not fit. The one from the balcony is four seconds late. The clock on the balcony was slow. &ldquo;Good that it was the garden,&rdquo; says her husband. From then on there is one rule: everybody sets their clock by the radio at half past eleven.</p>
<p>For the places she has the choice. In two villages she knows somebody who will organise everything. Two others she gives to an agency: &ldquo;1,000 singers, noon, please send me the recording.&rdquo; It is expensive, but there is no work. For the rest there is a box: a loudspeaker, a recorder, instructions with pictures. People set it up themselves, and it belongs to them afterwards.</p>
<p>The agency calls. &ldquo;For how long shall we book the 1,000?&rdquo; &ldquo;Four minutes.&rdquo; &ldquo;We only do whole hours.&rdquo; So she adds a second song.</p>
<p>And then there is the question of who is counting. Each place reports, &ldquo;Half of us were loud, on average.&rdquo; The man from the record book shakes his head. &ldquo;I cannot calculate with averages of averages. Send me the recordings. All of them. I will count myself.&rdquo;</p>
<p>On the day there is a storm at the mill. The people from there call at five to twelve: &ldquo;The loudspeaker has fallen over. Shall we begin again when it is standing?&rdquo; Beatriz thinks for a second. &ldquo;No. Whoever is out is out. If you begin at ten past twelve, it will be a mess.&rdquo; Nine places sing. 9,140 people. She writes this number down and not 10,000.</p>
<p>In the following year it was eleven places. &ldquo;One in reserve,&rdquo; says Beatriz.</p>
<h3>A wrong belief</h3>
<p>&ldquo;In the cloud we have unlimited power, so we no longer have to think about it.&rdquo; The cloud makes the marquee larger. It does not make a bad plan any better. A plan with BeanShell and three trees with results in it is just as bad in the cloud, only forty times and with an invoice. First lean, then measured on one computer, then multiplied. And a last thing: the server that you are testing perhaps stands with the same provider. Tell them before you send 50,000 users. From the outside such a test looks just like an attack, and there are rules about what you have to announce.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Start three engines on your own computer, as in the chapter. Put the files together and make a report. Before you look, calculate how many samples it must show. Then make the mistake on purpose: join the files without removing the headings, and see what happens.</p>
<p>Afterwards plan on paper: 3,000 users, your measured number per engine, a list with 5,000 logins. How many engines, how many rows each, how much reserve? And which two things in your plan would have to have the number of the engine in front of them?</p>
{recap([
    '<b>Engines</b>: every engine runs the whole plan. Total users = threads × engines.',
    '<b>Split data</b> across engines, or users clash.',
    '<b>Own engines</b>: Docker image, Kubernetes Indexed Job, shared results, jmeter -g on the joined file.',
    '<b>Azure Load Testing</b>: config.yaml with engineInstances, failureCriteria and autoStop, AzureLoadTest@1 in pipelines.',
    '<b>AWS</b>: ECS tasks on Fargate, Taurus or native mode, task count × concurrency.'],
    'Pro 5: careers, tools and interviews.')}
{files('Two tasks: plan the engines, and merge engine results.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In Azure Load Testing and similar services, each engine runs', ['A part of the threads', 'The whole plan with its own threads', 'Only listeners', 'Nothing'], 1, 'Whole plan.', 'Users = threads × engines.')
K.quiz('e', 'Threads per engine Azure suggests staying under', ['25', '250', '2500', '25000'], 1, '250.', 'From the high scale guide.')
K.quiz('e', 'Before any cloud load test you must', ['Buy a domain', 'Own the system or have written permission, and tell its operators', 'Turn off the firewall', 'Use the GUI'], 1, 'Permission.', 'It looks like an attack otherwise.')
K.quiz('m', 'Why split users.csv across engines?', ['Smaller files', 'So two engines do not log in as the same user at once', 'Faster upload', 'It is required by JMeter'], 1, 'No clashes.', 'splitAllCSVs in Azure.')
K.quiz('m', 'An Indexed Job gives each pod', ['A random name only', 'A number in JOB_COMPLETION_INDEX', 'Its own cluster', 'A GUI'], 1, 'An index.', 'Use it in file names.')
K.quiz('m', 'To build one dashboard from three engine files', ['Open three reports', 'Join them with one header and run jmeter -g all.jtl -o report', 'Use View Results Tree', 'It is impossible'], 1, 'Join and -g.', 'The real run gave 423 samples.')
K.quiz('m', 'In Distributed Load Testing on AWS, containers run on', ['EC2 only', 'Amazon ECS tasks on AWS Fargate', 'Lambda', 'S3'], 1, 'Fargate.', 'Launched by Step Functions.')
K.quiz('h', 'A config.yaml line that fails the test when errors pass 1 percent', ['error > 1', 'percentage(error) > 1', 'avg(error) = 1', 'max(error) < 1'], 1, 'percentage(error).', 'Error only takes percentage and >.')
K.quiz('h', '2000 users, 250 threads per engine. Engines?', ['4', '8', '250', '2000'], 1, '2000 ÷ 250.', 'Set users=250 in each.')
K.quiz('h', 'Why give each Kubernetes JMeter pod fixed CPU and memory?', ['Prettier YAML', 'So engines do not fight on the same node and skew timings', 'It is free', 'JMeter needs it to start'], 1, 'Stable engines.', 'The 75 percent rule still applies.')
K.quiz('x', 'Interview: how would you run 10000 users with JMeter?', ['One big laptop', 'Calibrate threads per engine, run many engines in the cloud or Kubernetes with split data, watch engine health, merge results and judge against criteria', 'GUI mode on a server', 'Ask the developers'], 1, 'Engines.', 'Calibrated and watched.')

K.calc('e', '1000 users, 250 threads per engine. Engines?', '4', 'Divide.', ['1000 ÷ 250.', '= 4.', eq('4 engines')], check=4)
K.calc('e', '3 engines of 5 users. Total users?', '15', 'Multiply.', ['Each engine runs the whole plan.', '3 × 5.', eq('15 users')], check=15)
K.calc('m', 'Engines gave 141, 138 and 144 samples. Joined total?', '423', 'Add.', ['141 + 138 = 279.', '279 + 144.', eq('423 samples')], check=423)
K.calc('m', '1000 CSV rows split across 4 engines. Rows each?', '250', 'Divide.', ['Every engine gets its own share.', '1000 ÷ 4.', eq('250 rows')], check=250)
K.calc('h', '6000 users, 250 per engine, 3 regions with the same number each. Engines per region?', '8', 'Total engines ÷ regions.', ['6000 ÷ 250 = 24 engines.', '24 ÷ 3.', eq('8 per region')], check=8)
K.calc('h', 'A smoke run uses 1 engine for 5 minutes, the full run 8 engines for 60 minutes. Engine minutes of the full run?', '480', 'Engines × minutes.', ['Smoke: 1 × 5 = 5.', 'Full: 8 × 60.', eq('480 engine minutes')], check=480)

K.assign('engines', 'e', 'Plan the engines',
         '<p>Write <code>plan(users, per_engine)</code>. Return a tuple <code>(engines, threads)</code>: the fewest engines so that no engine runs more than per_engine threads, and the threads each engine runs (round up) so that the total is at least users.</p>',
         '''
import math

def plan(users, per_engine):
    # your code here
    pass
''', [('plan(1000, 250)', (4, 250)), ('plan(1001, 250)', (5, 201)), ('plan(100, 250)', (1, 100))],
         '''
import math

def plan(users, per_engine):
    engines = math.ceil(users / per_engine)
    return engines, math.ceil(users / engines)
''', 'Ceil twice.', '<p>Spreading evenly keeps every engine equally busy.</p>')
K.assign('merge', 'm', 'Merge engine results',
         '<p>Write <code>merge(files)</code>. files is a list of lists of CSV lines, each starting with the same header. Return one list with the header once, then every data line in order.</p>',
         '''
def merge(files):
    # your code here
    pass
''', [('merge([["h", "a"], ["h", "b", "c"]])', ['h', 'a', 'b', 'c']), ('merge([["h"]])', ['h']), ('merge([["h", "1"], ["h"], ["h", "2"]])', ['h', '1', '2'])],
         '''
def merge(files):
    out = list(files[0])
    for f in files[1:]:
        out += f[1:]
    return out
''', 'Keep the first header only.', '<p>Then jmeter -g builds one dashboard.</p>')

K.must('Engines', 'Each engine runs the whole plan. Users = threads × engines. Azure suggests under 250 threads per engine.')
K.must('Data', 'Split CSV files across engines (splitAllCSVs). Put plan, data and user.properties next to each other.')
K.must('Own engines', 'Docker image, Kubernetes Indexed Job with JOB_COMPLETION_INDEX, fixed resources, shared results, jmeter -g.')
K.must('Azure', 'config.yaml: version v0.1, testId, testPlan, testType JMX, engineInstances, failureCriteria, autoStop. Up to 400 engines, 24 h.')
K.must('AWS', 'Distributed Load Testing on AWS: Step Functions, ECS on Fargate, Taurus or native jmeter -n, task count × concurrency.')

T = K.topic(
    slug='jm-cloud', topic='jm-cloud', step=(4, 'Run JMeter in the cloud', 'jm-p4', 'Scale out with engines: your own containers on Kubernetes, Azure Load Testing and Distributed Load Testing on AWS.', 'Analysis and pro skills'),
    title='JMeter in the cloud: engines, Kubernetes, Azure and AWS', short='Cloud', badge='4.1', minutes=40,
    lead='Why tests move to the cloud, the engine pattern where every copy runs the whole plan, a real three engine run with merged results, Kubernetes Jobs, Azure Load Testing and Distributed Load Testing on AWS.',
    desc='JMeter cloud load testing, engines, engine instances, Kubernetes Job, Indexed Job, Azure Load Testing config.yaml, failureCriteria, Distributed Load Testing on AWS, Fargate, Taurus, merge jtl',
    summary='Scale a JMeter plan to thousands of users with independent engines in containers or managed services.',
    keywords=['cloud', 'engines', 'Kubernetes', 'Azure Load Testing', 'AWS'],
    recap='<p>Every engine runs the whole plan, so plan threads times engines, split the data, merge the results, and let a managed service or Kubernetes do the starting and stopping.</p>',
    added='2026-12-04')
