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
{talk('One laptop can make a few hundred or a few thousand users. A big sale or a national exam result can bring far more, from many cities at once. The cloud lets you rent many load machines for an hour, start them in the regions where your users live, and switch them off when the test ends. There are three common ways: your own containers on Docker or Kubernetes, a managed service like Azure Load Testing or Distributed Load Testing on AWS, or a commercial JMeter platform such as BlazeMeter or OctoPerf.')}
{table(['Way', 'You manage', 'Good when'], [
    ['Own machines with RMI distributed mode', 'Machines, network, firewall, RMI keys', 'A lab with fixed machines'],
    ['Own containers on Docker or Kubernetes', 'Images, cluster, results storage', 'You already run a cluster near the system'],
    ['Azure Load Testing', 'The plan and a YAML file', 'Systems on Azure, pipelines in Azure DevOps or GitHub'],
    ['Distributed Load Testing on AWS', 'A solution you deploy into your account', 'Systems on AWS, tests from several regions'],
    ['Commercial platforms', 'The plan, the service does the rest', 'Teams that want reports and support out of the box']])}
{note('The cloud changes nothing about the rules. Only load test systems you own or have written permission to test, and tell the people who run them first. A big test from the cloud looks just like an attack to a firewall.', 'warn')}
''', kw=['cloud', 'Kubernetes', 'Azure Load Testing', 'AWS', 'BlazeMeter', 'OctoPerf'])

K.lesson('engines', 'Engines: every copy runs the whole plan', f'''
{talk('The managed services do not use the old RMI distributed mode. They start many independent copies of JMeter, called engines or tasks. Each engine runs the whole plan with its own threads, writes its own results, and the service merges them at the end. So the total users are threads times engines. Azure gives the example of 1000 virtual users as 250 threads on 4 engines, and suggests staying under 250 threads per engine. AWS says the same in its own words: task count times concurrency. In the animation, plan the engines for your test.')}
{viz('jmcloud')}
{eq('total users = threads per engine × engines')}
{run('split')}
{gotcha('If every engine reads the same users.csv from the top, the same user logs in from 4 engines at once, and sessions clash. Split the file across engines (Azure has splitAllCSVs for this), or build the user name from the engine number.')}
''', kw=['engine', 'engine instances', 'threads per engine', 'splitAllCSVs', 'virtual users'])

K.lesson('local', 'Try the engine pattern on your own machine', f'''
{talk('You can see the whole idea with no cloud at all. We started three JMeter processes at the same time on one machine, each running the same plan with 5 users and its own results file. Then we joined the three files, keeping only one header line, and built one dashboard from the joined file. This is exactly what a cloud service does for you, only on many machines.')}
{jplan('engine', 'One plan, many engines: users and duration from properties', ENGINE, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,5)}, Duration ${__P(secs,10)} seconds.'),
    ('Uniform Random Timer', '200 ms plus up to 200 ms before each sampler.')], run=False)}
{term(THREE, 'Real run of three engines on Linux')}
{run('merge')}
{note('On Windows PowerShell start each engine with <code>Start-Process jmeter.bat -ArgumentList "-n -t engine.jmx -l engine1.jtl -Jusers=5"</code>, then join the files with Get-Content and Select-Object -Skip 1.', 'tip')}
''', kw=['merge results', 'jmeter -g', 'parallel engines', 'one report'])

K.lesson('k8s', 'Your own engines on Kubernetes', f'''
{talk('If your team already runs Kubernetes, a Job is a neat way to start engines. An Indexed Job starts a fixed number of pods and gives each one a number in the variable JOB COMPLETION INDEX, which we use to name its results file. The plan comes from a ConfigMap, the results go to a shared volume, and the image is the JMeter image you built in the CI chapter. Give each pod fixed CPU and memory, so engines do not fight each other on the same node.')}
{show('shop-load-job.yaml', K8S, lang='yaml')}
{steps('Run it', [
    'Build and push the JMeter image from Run 2.3 to your registry.',
    'Put the plan in a ConfigMap: <code>kubectl create configmap shop-plan --from-file=shop.jmx</code>.',
    'Create a PersistentVolumeClaim named load-results that many pods can write to.',
    'Start the engines: <code>kubectl apply -f shop-load-job.yaml</code>.',
    'Watch them: <code>kubectl get pods -l job-name=shop-load -w</code> and <code>kubectl logs -f POD_NAME</code>.',
    'When all pods finish, join the engine files and run <code>jmeter -g all.jtl -o report</code>.'])}
{note('Run the engines in the same region as the system for capacity tests, and in the regions of your users when you want real network delays too. Measure the CPU and memory of the pods during the run, the 75 percent rule from Pro 3 still applies.', 'tip')}
''', kw=['Kubernetes', 'Indexed Job', 'JOB_COMPLETION_INDEX', 'ConfigMap', 'PersistentVolumeClaim'])

K.lesson('azure', 'Azure Load Testing step by step', f'''
{talk('Azure Load Testing is a managed service that runs JMeter plans, Locust scripts or simple URL tests. You upload the plan with a small YAML file that says how many engines to use, which extra files go with it, and when the test should count as failed. Per test run you can use up to 400 engine instances, and a test can run for up to 24 hours, according to the service limits page. The same YAML file drives the test from Azure Pipelines or GitHub Actions, so a pipeline can fail the build on bad numbers.')}
{steps('Set it up', [
    'In the Azure portal, create an Azure Load Testing resource in the region near your system.',
    'Open it, choose Create, then Upload a script, and add shop.jmx, users.csv and user.properties.',
    'On the Load tab set Engine instances, for example 4 for 1000 users with 250 threads in the plan.',
    'On the Test criteria tab add the goals, for example average response time over 300 ms or errors over 1 percent fail the test.',
    'Optionally add the Azure resources of your app under Monitoring, so server metrics appear next to the client metrics.',
    'Run the test and read the dashboard. Download the results and the JMeter log when you need more detail.'])}
{show('config.yaml', AZURE, lang='yaml')}
{show('azure-pipelines.yml (step)', PIPE, lang='yaml')}
{note('The failure criteria use the client metrics response_time_ms, latency, error, requests_per_sec and requests with aggregates like avg, min, max, percentage and count. Check the exact spelling in the current docs before you copy a rule, the examples change between versions.', 'exam')}
''', kw=['Azure Load Testing', 'engineInstances', 'failureCriteria', 'autoStop', 'AzureLoadTest@1', 'config.yaml'])

K.lesson('aws', 'Distributed Load Testing on AWS', f'''
{talk('AWS offers a ready solution, Distributed Load Testing on AWS, that you deploy into your own account. It gives you a web console. When you start a test, AWS Step Functions launches containers as Amazon ECS tasks on AWS Fargate in each region you choose. In standard mode a tool called Taurus inside the container runs your JMeter, k6 or Locust test, or a simple HTTP endpoint test. In native mode the container runs jmeter minus n minus t directly. The load per region is the task count times the concurrency, or for native mode one full copy of your plan per task.')}
{table(['Setting in the console', 'Meaning'], [
    ['Test type', 'JMeter, k6, Locust or simple HTTP endpoint'],
    ['Script', 'Your .jmx, or a zip with the plan, CSV files and plugins'],
    ['Task count', 'How many containers in each region'],
    ['Concurrency', 'Virtual users per task in standard mode'],
    ['Ramp up and hold', 'How fast to reach the load and how long to keep it'],
    ['Regions', 'Where the tasks start, to test from near your users']])}
{note('Both cloud services cost money while engines run. Start with 1 engine for 5 minutes to check the plan, the files and the goals, then scale up.', 'tip')}
''', kw=['AWS', 'Fargate', 'ECS', 'Taurus', 'Step Functions', 'task count', 'concurrency'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs everything from a laptop. A student starts a few engines with properties and joins the results. A professional runs engines on Kubernetes or a managed service with split data and pass or fail criteria. An expert picks regions on purpose, watches engine health, links server metrics into the same view, keeps cloud costs low with short smoke runs, and drives it all from the pipeline.')}
{ladder(
    '<p>One machine in CLI mode.</p>',
    '<p>Several engines with properties, merged results, one dashboard.</p>',
    '<p>Kubernetes Jobs or a managed service, split CSV data, failure criteria.</p>',
    '<p>Regions chosen on purpose, engine health and server metrics together, pipeline driven, cost aware.</p>')}
{grow('Run three engines on your machine and merge the results.', 'Write a Kubernetes Job or an Azure config.yaml for your plan.', 'Run a pipeline that fails on the criteria.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
