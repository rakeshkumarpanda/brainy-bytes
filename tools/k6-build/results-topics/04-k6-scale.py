# Observability 12.2: Grafana Cloud k6 and distributed tests. Facts from the Grafana k6 documentation
# (reference/cloud-commands: k6 cloud login with --token and --stack, k6 cloud run, k6 cloud run --local-execution,
# k6 cloud upload, k6 cloud project list, test list, load-zone list with ids such as amazon:us:ashburn;
# results-output/real-time/cloud: local execution streams results and uses VUH or test runs from the subscription,
# K6_CLOUD_TOKEN and K6_CLOUD_STACK_ID; k6-options: options.cloud name and projectID, cloud thresholds every 60 s,
# --exit-on-running; v2.0 release notes: k6 login and the positional k6 cloud script.js form were removed and a
# stack is required; set-up-distributed-k6: the k6 Operator runs TestRun resources on Kubernetes, installed with
# the bundle or Helm (helm install k6-operator grafana/k6-operator), scripts from a ConfigMap, parallelism, and
# execution segments such as 0:1/4 with an execution segment sequence; fine-tune-os ulimit -n and ip_local_port_range;
# testing-guides/running-large-tests: keep CPU within 80 percent), checked December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs

K = Kit()

K.lesson('when', 'When one laptop is not enough', f'''
<h3>One choir and ten thousand voices</h3>
<p>In a football stadium they want to find out whether the new roof can stand the noise. One person shouting is not enough. Ten people are not enough either. With a hundred, who are each shouting as loudly as they can, it becomes loud, and perhaps this already suffices for the question. But at some point you need more people than fit into one bus, and then the work changes. It is no longer about shouting. It is about buses, about meeting points, and about all of them beginning at the same moment.</p>
<p>With k6 the first bus is surprisingly large. A single, strong computer manages 30,000 to 40,000 simple users. Many people do not believe this and set up a dozen machines straight away, although one would have been bored. So the first question is not, &ldquo;How do I distribute it?&rdquo; The first question is, &ldquo;Do I have to distribute it at all?&rdquo;</p>
<h3>Doing the calculation</h3>
<p>Let us do it with a real example. A shop expects 2,000 orders per minute on the day of the sale. For each order there are about 30 requests. That is 60,000 per minute, 1,000 per second. One round lasts two minutes with pauses. By Little&rsquo;s law that is 2,000 ÷ 60 × 120 = 4,000 users at the same time.</p>
<p>4,000 users with 3 megabytes each need 12 gigabytes of memory. A normal machine in the cloud with 16 gigabytes manages this. It costs less than one dollar per hour. So you need exactly one computer and no distribution at all.</p>
<p>There are four honest reasons for more than one. You really need more than 40,000 users. Your scripts are heavy, with browsers or large files. The visitors come from several continents, and you want to know what it feels like in Cape Town. Or your system only lets a certain number of lines through per address, and with a single computer everything comes from the same one.</p>
{versus('Ways to scale', ['Way', 'Runs on', 'Best when'], [
    ['One machine', 'your laptop, a CI runner or a big VM', 'up to tens of thousands of simple VUs, tune the OS first'],
    ['Grafana Cloud k6', 'Grafana managed load zones around the world', 'big tests, many regions, history and sharing without hosting anything'],
    ['Local execution to the cloud', 'your machine, results in Grafana Cloud k6', 'testing private systems while keeping cloud reports'],
    ['k6 Operator', 'pods in your Kubernetes cluster', 'private networks, existing Kubernetes, data that must stay inside']],
    'All four run the same k6 script.')}
<h3>Reading the table with an example for each</h3>
<p>One machine: you have just seen it. Grafana Cloud: you want to test tomorrow with 50,000 from six countries, and you do not want to look after any computers. You pay for it, and in return somebody else drives the buses. Local execution: your system is behind a wall, nobody from outside gets in, but you would like to have the beautiful reports. Then the test runs with you, and only the numbers go out. And the operator: your company already has a Kubernetes cluster, and nothing may leave the building.</p>
<p>What is pleasant is the last line. The script is the same in all four cases. So you do not have to decide today. Write it on your laptop, try it out there with five users, and only when it is right take it somewhere else.</p>
''', kw=['scale k6', 'distributed load testing', 'Grafana Cloud k6', 'k6 Operator', 'load zones'])

K.lesson('cloud', 'Grafana Cloud k6 from the command line', f'''
<h3>Hiring a choir</h3>
<p>You can look for singers yourself, rent buses, and organise the catering. Or you call an agency: &ldquo;I need 5,000 people, half of them in Virginia and half in Cape Town, on Thursday at 14:00.&rdquo; On Friday you get a recording. This costs money, and in return you slept well.</p>
<p>Grafana Cloud k6 is the agency. You log in once, you send your script, and it starts there.</p>
{ostabs([
    ('Windows', term('PowerShell', """k6 cloud login --token $env:K6_CLOUD_TOKEN --stack my-stack
k6 cloud run script.js
k6 cloud run --local-execution script.js""")),
    ('macOS and Linux', term('Terminal', """k6 cloud login --token "$K6_CLOUD_TOKEN" --stack my-stack
k6 cloud run script.js
k6 cloud run --local-execution script.js""")),
    ('CI without login', term('Terminal: token and stack id from CI secrets', """K6_CLOUD_TOKEN=*** K6_CLOUD_STACK_ID=12345 k6 cloud run script.js""")),
])}
<h3>Three lines, three meanings</h3>
<p>login is the handshake. You show a token, a key that you have got from the website, and say to which stack you belong. A stack is your area with this provider. Since version 2 you always have to state it. If you find an old instruction with <code>k6 login cloud</code>, it no longer works.</p>
<p>cloud run sends the script there. Your own computer only watches. You could close it, and the test would go on.</p>
<p>--local-execution turns this round. The load comes from your computer, and only the measurements are sent out. This is the choice for everything that cannot be reached from outside.</p>
<p>In the third tab you see how it is done on a build machine. There nobody can log in. So the key comes from the safe of the CI system as a variable. The three stars stand for it. Never write a real key there.</p>
{conf('options.cloud: name the test, pick the project and the load zones', """export const options = {
  cloud: {
    name: 'Checkout before festival sale',
    projectID: 12345,
    distribution: {
      ashburn: { loadZone: 'amazon:us:ashburn', percent: 50 },
      capeTown: { loadZone: 'amazon:sa:cape town', percent: 50 },
    },
  },
  stages: [{ duration: '5m', target: 500 }, { duration: '20m', target: 500 }, { duration: '5m', target: 0 }],
};""", 'javascript')}
<h3>Where the people are standing</h3>
<p>In the options it says how the crowd is distributed. 50 per cent in Ashburn, 50 per cent in Cape Town. Why should one do this? Because distance costs time, and no server in the world can do anything about it. Light in a cable needs about 200 milliseconds from Cape Town to Virginia and back. If your server is in Virginia and answers within 40 milliseconds, then a guest from there waits for 50 and one from Cape Town for 250.</p>
<p>And a page often needs several journeys, one after the other. With five of them it is 1.25 seconds against 0.25. If you only test from Virginia, you never learn that the page feels sluggish in South Africa. Then somebody will say, &ldquo;But our tests are green.&rdquo;</p>
<p>So distribute the crowd as your real customers are distributed. You find this in your analytics. If 90 per cent of them live in one country, then a test from six continents is a nice picture and answers a question that nobody has.</p>
{table(['Command', 'What it does'], [
    ['<code>k6 cloud login --token T --stack S</code>', 'saves your credentials'],
    ['<code>k6 cloud run script.js</code>', 'runs on cloud servers'],
    ['<code>k6 cloud run --local-execution script.js</code>', 'runs here, streams results to the cloud'],
    ['<code>k6 cloud upload script.js</code>', 'stores the test in the cloud without running it'],
    ['<code>k6 cloud project list</code>, <code>test list</code>, <code>load-zone list</code>', 'look things up, add --json for scripts']])}
<h3>Before you press the button</h3>
<p>A test in the cloud costs money, and usually it is calculated by users and time. 5,000 users for one hour are a different matter from 50 for five minutes. So try the script out beforehand on your own computer, with one user. Then with 50 in the cloud for one minute. Only then the large one. A typing error in a large test costs exactly as much as a good test.</p>
<p>And tell your provider. If you suddenly send 50,000 users to a server that is in somebody else&rsquo;s data centre, it looks like an attack to them. With many of them you have to announce it. And only ever test systems that belong to you or for which you have permission in writing. This is true for every load test, but for a large one it is particularly true.</p>
{note('Cloud tests use your subscription, including runs with --local-execution and the preAllocatedVUs of arrival rate scenarios. Check the plan and run a small test first. Cloud thresholds are checked every 60 seconds.', 'warn')}
''', kw=['k6 cloud login', 'k6 cloud run', '--local-execution', 'options.cloud', 'load zones', 'projectID'])

K.lesson('operator', 'Distributed tests on Kubernetes with the k6 Operator', f'''
<h3>The conductor with several choirs</h3>
<p>There are 1,000 singers in four halls. If each choir begins when it feels like it, it is noise. So there is a conductor. He gives each choir its part, &ldquo;You sing bars 1 to 250.&rdquo; He waits until all four have said that they are ready. Then he raises his arm. At the end he sends them home and has the halls swept.</p>
<p>Kubernetes is a system that starts and looks after programs on many computers. The k6 Operator is the conductor in it. You no longer say, &ldquo;Start four programs, give them these settings, wait, watch, clear away.&rdquo; You say, &ldquo;I want this test with four choirs.&rdquo; The rest is its work.</p>
{viz('k6dist')}
<h3>Watching the parts being handed out</h3>
<p>Set 1,000 users and 4 runners in the animation. Each gets a quarter, 250. In the second step you see how this is written: 0:1/4. &ldquo;From zero to a quarter.&rdquo; The second gets 1/4:1/2, and so on. The four pieces fit together without a gap and without an overlap.</p>
<p>Now set it to three runners. 1,000 cannot be divided by three. Look at what comes out. One of them gets one more. k6 takes care that the sum is right. If you had tried to do this by hand with three separate tests, you would have taken 333 each and would have been one short. With one user this does not matter. With &ldquo;exactly 100 purchases&rdquo; it would.</p>
<p>And read the last step carefully: each runner prints its own summary. So you get four reports, and none of them is the whole truth. You already know from the last chapter that you may not calculate the average of four p(95) values. This is why such a test always needs a common storehouse, Prometheus for example, into which all of them deliver.</p>
{ostabs([
    ('Install with Helm', term('Terminal', """helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install k6-operator grafana/k6-operator""")),
    ('Install with the bundle', term('Terminal', """curl https://raw.githubusercontent.com/grafana/k6-operator/main/bundle.yaml | kubectl apply -f -""")),
])}
<h3>Setting it up</h3>
<p>You install the operator once per cluster, with Helm or with the finished file. After that Kubernetes knows a new kind of thing, a TestRun, just as it knows programs and disks.</p>
{conf('testrun.yml: 4 pods share one test', """apiVersion: k6.io/v1alpha1
kind: TestRun
metadata:
  name: festival-checkout
spec:
  parallelism: 4
  script:
    configMap:
      name: checkout-test
      file: test.js
  arguments: --out experimental-prometheus-rw --tag testid=festival-1
  runner:
    env:
      - name: K6_PROMETHEUS_RW_SERVER_URL
        value: http://prometheus.monitoring:9090/api/v1/write
""", 'yaml')}
<h3>Reading the order to the conductor</h3>
<p>parallelism: 4 is the number of choirs. script says where the notes are: in a ConfigMap, a kind of pigeonhole in the cluster in which you put small files. arguments are the flags that you would otherwise type after k6 run. Here you see again the delivery to Prometheus and the label. And env is the address of the storehouse. Since the programs are running inside the cluster, it is an internal name and not localhost.</p>
{term('Terminal: put the script in a ConfigMap and start the run', """kubectl create configmap checkout-test --from-file test.js
kubectl apply -f testrun.yml
kubectl get testruns
kubectl delete -f testrun.yml""")}
<p>Four commands. The first puts the script into the pigeonhole. The second gives the order. The third looks at how things are. And the fourth clears everything away. Do not forget the last one. A TestRun that has finished remains lying around, and if you give the order again under the same name, nothing happens. You are then sitting there, waiting for a test that does not begin.</p>
<p>One warning from practice. Do not let the choirs sing in the same hall in which the audience is sitting. If the k6 runners are on the same machines as the shop that you are testing, they take away its processor. You are then measuring how two programs fight over one computer. Kubernetes has labels with which you can say, &ldquo;These only on those machines over there.&rdquo; Use them.</p>
''', kw=['k6 Operator', 'TestRun', 'Kubernetes load testing', 'parallelism', 'ConfigMap', 'Helm'])

K.lesson('segments', 'Execution segments by hand', f'''
<h3>Cutting a cake with four people</h3>
<p>Four friends share a cake, and each of them is in a different room. You cannot cut it together. So you agree on a rule beforehand: &ldquo;The cuts are at 12, at 3, at 6 and at 9 o&rsquo;clock. You take the piece from 12 to 3, you the one from 3 to 6.&rdquo; If everybody knows the same cuts, then each can cut out their piece on their own, and in the end nothing is missing and no piece is there twice.</p>
<p>This is what the operator does in the background, and you can also do it by hand. You do not need Kubernetes for it, only a few computers and somebody who types.</p>
{k6('seg-quarter', 'This machine runs the first quarter of the test', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 8, duration: '2s' };      ## the whole test across all machines

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
""", args="--execution-segment 0:1/4 --execution-segment-sequence 0,1/4,1/2,3/4,1", lab=False, expect='2 max VUs', cut='summary')}
<h3>A quarter of eight is two</h3>
<p>In the script it says vus: 8. This is the whole test, on all the computers together. In the start command it says --execution-segment 0:1/4. This computer takes the first quarter. In the output you see: vus 2. A quarter of eight.</p>
<p>It made 8 requests in two seconds. Two users with a pause of half a second make four rounds each. Four such computers would therefore make 32.</p>
<p>Notice how the work is divided. You do not write 2 into the script. The script always describes the whole test. Each computer gets the same file and the same options and only a different piece. So if you want to double the load tomorrow, you change one number in one file, and not four numbers in four places.</p>
{term('Terminal: the four machines, one line each', """k6 run --execution-segment 0:1/4   --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js
k6 run --execution-segment 1/4:1/2 --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js
k6 run --execution-segment 1/2:3/4 --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js
k6 run --execution-segment 3/4:1   --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js""")}
<h3>Why there is a second, longer flag</h3>
<p>--execution-segment says, &ldquo;This is my piece.&rdquo; --execution-segment-sequence says, &ldquo;And these are all the cuts.&rdquo; At first glance the second seems superfluous. But think of the friends and of a cake with 10 cherries. If each one only knows their own quarter, each calculates for themselves: a quarter of ten is 2.5, so what do I take, 2 or 3? If all of them round up, 12 cherries are gone, although there were only 10. If they know all the cuts, they come to the same result by the same calculation: 3, 2, 3, 2.</p>
<p>So always give both, on each of the computers, and the sequence has to be exactly the same everywhere.</p>
<p>There are two things that the conductor does for you and that you have to do yourself here. All of them have to begin at the same moment. If you type into four windows one after the other, the last one begins 20 seconds later, and your ramp gets steps. And setup() runs on each of the computers. If it creates a hundred test customers, you suddenly have 400. For the first you agree on a clock time and let each computer start by itself at that moment. For the second you create the data beforehand.</p>
{note('Each machine prints its own summary and checks its own thresholds. Stream all of them to one Prometheus or to Grafana Cloud k6 to see the whole test.', 'tip')}
''', kw=['execution segment', 'execution segment sequence', 'distributed manually', 'split VUs'])

K.lesson('os', 'Getting the most from one machine', f'''
<h3>The runner with a stone in the shoe</h3>
<p>A runner takes part in a race and comes in last. She buys more expensive shoes. She hires a trainer. Then somebody looks into the shoe and finds a small stone.</p>
<p>Before you rent ten computers, look into the shoe of the first one. Very often it is not at its limit at all. It has been told that it may not go any faster.</p>
{steps('Load generator checklist', [
    'Watch the load generator’s CPU. The k6 guide for large tests says to keep it within 80 percent, with at least 20 percent idle.',
    'Raise the open file limit on Linux and macOS, for example ulimit -n 5000 or higher, because every connection uses a file handle.',
    'Widen the local port range on Linux, for example sysctl -w net.ipv4.ip_local_port_range="16384 65000", so many short connections do not run out of ports.',
    'Use discardResponseBodies: true when you do not read bodies, to save memory.',
    'Prefer protocol VUs. Keep browser VUs few.',
    'Put the load generator close to the system, or in the region your users are in, on purpose.'])}
<h3>Going through the most important ones</h3>
<p>The processor. As long as it is below 80 per cent, k6 measures correctly. Above this, something nasty happens. The answer from the server has arrived, but k6 has no time to look at it, since it is busy with other users. The stopwatch goes on. In your report it then says 300 milliseconds, although it was only 80. The measurement is too high, and nobody has done anything wrong except for the measuring device. So always keep an eye on the processor of the load machine during the test. If it is at 95 per cent, throw the results away.</p>
<p>The open files. For Linux each line to a server is an &ldquo;open file&rdquo;. By default a program may often only have 1,024 of them. With 1,500 users it says &ldquo;too many open files&rdquo;. This has nothing to do with your server, and nevertheless half of the requests are red. ulimit -n raises the limit for this window.</p>
<p>The ports. Each outgoing line gets a number from a fixed range. After it is closed, the number remains blocked for about a minute. With 28,000 numbers and 500 new lines per second you have used them all up after 56 seconds. This is so nasty because in the small test everything worked. With the setting from the list you get more. It is even better not to open so many new lines.</p>
<p>The bodies. If a page is 200 kilobytes and you fetch it 1,000 times per second, that is 200 megabytes per second that go into the memory and straight out again. If you do not look inside, say discardResponseBodies: true. For the one request in which you need it, you can switch it on again individually.</p>
<p>And the place. A computer in Frankfurt that tests a server in Mumbai measures 120 milliseconds of cable with each request. Decide deliberately. If you want to know how good the server is, stand next to it. If you want to know what the customer feels, stand where the customer is.</p>
''', kw=['fine tune OS', 'ulimit', 'load generator limits', 'discardResponseBodies', 'CPU of load generator'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run a test on one machine and know its limits.</p>',
    '<p>Log in to Grafana Cloud k6 and run with --local-execution or on cloud servers.</p>',
    '<p>Spread a test across load zones, or across pods with the k6 Operator and a TestRun.</p>',
    '<p>Run scheduled, distributed tests from CI, with results in one place and costs planned.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Our system copes with a million users, we have tested it.&rdquo; Ask how. A frequent answer is that somebody started 20 machines with 50,000 users each, and all of them were at 100 per cent processor load. On the outside it looks tremendous. In reality these machines were so busy with themselves that together they sent perhaps 3,000 requests per second, and one single well configured one could have done that too.</p>
<p>The number that counts is not how many users you have started. It is how many requests really arrived at the server, and whether this fits your calculation. If you planned 20,000 per second and 3,000 arrived, then you have not tested the server. You have tested your singers.</p>
<h3>A second example: counting the visitors of a museum</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A museum wants to know how many visitors it has. At the main entrance somebody sits with a counter in his hand. On quiet days this works perfectly. On Sunday so many people come that he cannot keep up with clicking. In the evening it says 2,100 on his counter. The management concludes, &ldquo;On Sundays no more than 2,100 come.&rdquo;</p>
<p>It was the counter that was full, and not the museum. Two years later they open three entrances with one person each. What do they have to pay attention to? All of them have to begin at the same time. No visitor may be counted twice when they go out for a short time and come back in through another door. And in the evening the three numbers have to be put together on one sheet, since each person on their own only knows their third.</p>
<p>These are the three rules of this chapter: a common start, pieces without an overlap, one place for the results. And above them is a fourth: before you put up three counters, make sure that the first one is really at his limit, and does not merely have a stiff thumb.</p>
''', kw=['beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Do the calculation for a system that you know or that you think up. How many visits per hour at the busiest time? How many requests per visit? How long is a visit, with pauses? From this work out the requests per second and the users at the same time, and multiply the users by 3 megabytes. Then decide in one sentence: is one computer enough, and if so, how large does it have to be? In nine out of ten cases the answer is yes. Then you have just saved a cluster.</p>
<p>Then set 5,000 users and 8 runners in the animation and write the eight pieces next to each other as fractions. Check that the end of each one is the beginning of the next. This is all there is to it.</p>
{recap([
    '<b>Cloud</b>: k6 cloud login --token --stack, then k6 cloud run (cloud servers) or --local-execution (your machine).',
    '<b>options.cloud</b>: name, projectID and distribution over load zones such as amazon:us:ashburn.',
    '<b>k6 Operator</b>: Helm or bundle install, script in a ConfigMap, TestRun with parallelism.',
    '<b>Segments</b>: --execution-segment 0:1/4 with --execution-segment-sequence 0,1/4,1/2,3/4,1.',
    '<b>One machine first</b>: watch its CPU, raise file limits, discard bodies you do not read.'],
    'Automation 13.1: k6 in CI pipelines.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which command runs a test on Grafana’s cloud servers?', ['k6 run --cloud', 'k6 cloud run script.js', 'k6 login', 'k6 upload'], 1, 'cloud run.', 'k6 cloud script.js was removed in v2.')
K.quiz('e', 'What does --local-execution do?', ['Runs on cloud servers', 'Runs on your machine and streams results to the cloud', 'Disables the cloud', 'Runs offline'], 1, 'Local plus cloud.', 'It still uses the subscription.')
K.quiz('e', 'What does the k6 Operator run on?', ['Windows only', 'Kubernetes', 'A single VM', 'Grafana Cloud'], 1, 'Kubernetes.', 'It adds the TestRun resource.')
K.quiz('m', 'Which TestRun field sets how many pods share the test?', ['replicas', 'parallelism', 'vus', 'pods'], 1, 'Parallel.', 'Each pod gets one segment.')
K.quiz('m', 'Where does the TestRun usually find the script?', ['In the image only', 'In a ConfigMap', 'On GitHub', 'In Prometheus'], 1, 'ConfigMap.', 'kubectl create configmap ... --from-file test.js')
K.quiz('m', 'What is required for every k6 cloud command in v2?', ['A credit card', 'A stack', 'Docker', 'A browser'], 1, 'Stack.', 'The fallback to the first stack was removed.')
K.quiz('m', 'With --execution-segment 0:1/4 and vus 8, how many VUs run here?', ['8', '4', '2', '1'], 2, 'A quarter.', '8 ÷ 4.')
K.quiz('h', 'Why stream all runner results to one place in a distributed test?', ['Faster runners', 'Each runner only sees its own slice, so totals and percentiles need all the data together', 'It is required by Kubernetes', 'To save disk'], 1, 'The whole picture.', 'Prometheus or Grafana Cloud k6.')
K.quiz('h', 'The load generator CPU is at 98 percent during a test. What does that mean for results?', ['Nothing', 'k6 timings and throughput may be unreliable, so scale out or reduce load per machine', 'The server is slow', 'The test passed'], 1, 'Generator bottleneck.', 'Keep it under about 80 percent.')
K.quiz('x', 'Interview: you must test 50,000 concurrent users from India and Europe on a private staging system. How?', ['One laptop', 'Use the k6 Operator in clusters inside each region or Grafana Cloud private load zones, split VUs with parallelism, stream to one Prometheus or Grafana Cloud, and tune nodes first', 'Run 50,000 browser VUs', 'Skip Europe'], 1, 'Distributed and private.', 'Results in one place.')

K.calc('e', 'A test needs 12,000 VUs and one pod handles 3,000. How many pods?', '4', 'Divide.', ['12,000 VUs.', '÷ 3,000.', eq('4 pods, parallelism 4')], check=4)
K.calc('e', 'Two load zones at 50 percent each share 800 VUs. VUs per zone?', '400', 'Half.', ['800 VUs.', '× 0.5.', eq('400')], check=400)
K.calc('m', 'Execution segment 1/4:1/2 of a 1,000 VU test. How many VUs?', '250', 'Width of the segment.', ['1/2 − 1/4 = 1/4.', '× 1000.', eq('250')], check=250)
K.calc('m', 'A load generator is at 60 percent CPU with 1,500 VUs. About how many VUs keep it under 80 percent?', '2000', 'Scale.', ['1500 VUs per 60%.', '80 ÷ 60 × 1500.', eq('2000 VUs')], check=2000)
K.calc('h', 'Each VU opens 4 connections. How many file handles for 60,000 VUs on one machine?', '240000', 'Multiply.', ['4 per VU.', '× 60,000.', eq('240,000, so raise ulimit -n above that')], check=240000)
K.calc('h', 'A cloud test runs 500 VUs for 30 minutes. How many VU hours?', '250', 'VUs × hours.', ['30 min = 0.5 h.', '500 × 0.5.', eq('250 VU hours')], check=250)

K.must('Cloud login', 'k6 cloud login --token T --stack S (or K6_CLOUD_TOKEN and K6_CLOUD_STACK_ID in CI).')
K.must('Cloud run', 'k6 cloud run script.js on cloud servers. k6 cloud run --local-execution script.js streams from here.')
K.must('options.cloud', "{ name, projectID, distribution: { zone: { loadZone: 'amazon:us:ashburn', percent: 50 } } }")
K.must('k6 Operator', 'helm install k6-operator grafana/k6-operator. ConfigMap with the script, TestRun with parallelism.')
K.must('Segments', '--execution-segment 0:1/4 --execution-segment-sequence 0,1/4,1/2,3/4,1. Results per machine.')

T = K.topic(
    slug='k6-scale', topic='k6-scale', step=(12, 'Observability and scale', 'k6-r12', 'Watch tests in Grafana next to server health, and run them at scale in the cloud or on Kubernetes.', 'Advanced'),
    title='Scale out: Grafana Cloud k6 and the k6 Operator', short='Cloud and Operator', badge='12.2', minutes=45,
    lead='Run tests bigger than one machine: Grafana Cloud k6 commands, local execution and load zones, the k6 Operator on Kubernetes with TestRun, execution segments by hand, and tuning a single load generator first.',
    desc='Grafana Cloud k6, k6 cloud run, --local-execution, load zones, options.cloud, k6 Operator, TestRun, Kubernetes, execution segment, distributed load test, ulimit',
    summary='Grafana Cloud k6, the k6 Operator and execution segments.',
    keywords=['Grafana Cloud k6', 'k6 Operator', 'TestRun', 'execution segment', 'load zones'],
    recap='<p>Grafana Cloud k6 and the k6 Operator both split one script across many machines. Keep results in one place, and make sure each load generator is not the bottleneck.</p>',
    added='2026-12-03')
