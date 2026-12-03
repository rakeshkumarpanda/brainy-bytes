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
{talk('The k6 guide for large tests says one k6 process on a strong machine can run 30,000 to 40,000 simple protocol VUs, using about 1 to 5 MB each. A national exam results day or a big cricket final needs far more, from many cities at once. There are two ways to scale k6. Grafana Cloud k6 runs your script on Grafana’s servers in the load zones you choose and keeps every result. The k6 Operator runs the same script spread over pods in your own Kubernetes cluster, inside your own network.')}
{versus('Ways to scale', ['Way', 'Runs on', 'Best when'], [
    ['One machine', 'your laptop, a CI runner or a big VM', 'up to tens of thousands of simple VUs, tune the OS first'],
    ['Grafana Cloud k6', 'Grafana managed load zones around the world', 'big tests, many regions, history and sharing without hosting anything'],
    ['Local execution to the cloud', 'your machine, results in Grafana Cloud k6', 'testing private systems while keeping cloud reports'],
    ['k6 Operator', 'pods in your Kubernetes cluster', 'private networks, existing Kubernetes, data that must stay inside']],
    'All four run the same k6 script.')}
''', kw=['scale k6', 'distributed load testing', 'Grafana Cloud k6', 'k6 Operator', 'load zones'])

K.lesson('cloud', 'Grafana Cloud k6 from the command line', f'''
{talk('You log in once with an API token and your stack, then choose where the test runs. k6 cloud run uploads the script and runs it on cloud servers, printing status updates. Adding --local-execution runs it on your own machine and streams the results to the cloud. In k6 v2 the old k6 login command and the short k6 cloud script.js form are gone, and a stack is always required.')}
{ostabs([
    ('Windows', term('PowerShell', """k6 cloud login --token $env:K6_CLOUD_TOKEN --stack my-stack
k6 cloud run script.js
k6 cloud run --local-execution script.js""")),
    ('macOS and Linux', term('Terminal', """k6 cloud login --token "$K6_CLOUD_TOKEN" --stack my-stack
k6 cloud run script.js
k6 cloud run --local-execution script.js""")),
    ('CI without login', term('Terminal: token and stack id from CI secrets', """K6_CLOUD_TOKEN=*** K6_CLOUD_STACK_ID=12345 k6 cloud run script.js""")),
])}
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
{table(['Command', 'What it does'], [
    ['<code>k6 cloud login --token T --stack S</code>', 'saves your credentials'],
    ['<code>k6 cloud run script.js</code>', 'runs on cloud servers'],
    ['<code>k6 cloud run --local-execution script.js</code>', 'runs here, streams results to the cloud'],
    ['<code>k6 cloud upload script.js</code>', 'stores the test in the cloud without running it'],
    ['<code>k6 cloud project list</code>, <code>test list</code>, <code>load-zone list</code>', 'look things up, add --json for scripts']])}
{note('Cloud tests use your subscription, including runs with --local-execution and the preAllocatedVUs of arrival rate scenarios. Check the plan and run a small test first. Cloud thresholds are checked every 60 seconds.', 'warn')}
''', kw=['k6 cloud login', 'k6 cloud run', '--local-execution', 'options.cloud', 'load zones', 'projectID'])

K.lesson('operator', 'Distributed tests on Kubernetes with the k6 Operator', f'''
{talk('The k6 Operator teaches Kubernetes a new kind of object called TestRun. You put the script in a ConfigMap, write a TestRun that says how many pods to use, and apply it. The operator starts the pods, gives each one a slice of the test, starts them together and cleans up after.')}
{viz('k6dist')}
{ostabs([
    ('Install with Helm', term('Terminal', """helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm install k6-operator grafana/k6-operator""")),
    ('Install with the bundle', term('Terminal', """curl https://raw.githubusercontent.com/grafana/k6-operator/main/bundle.yaml | kubectl apply -f -""")),
])}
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
{term('Terminal: put the script in a ConfigMap and start the run', """kubectl create configmap checkout-test --from-file test.js
kubectl apply -f testrun.yml
kubectl get testruns
kubectl delete -f testrun.yml""")}
''', kw=['k6 Operator', 'TestRun', 'Kubernetes load testing', 'parallelism', 'ConfigMap', 'Helm'])

K.lesson('segments', 'Execution segments by hand', f'''
{talk('Under the hood, the operator uses execution segments, which you can also use yourself on plain machines. Each machine runs the same script with its own slice, such as the first quarter. The segment sequence lists all the cut points so no two machines overlap. Below, one machine runs its quarter of a 8 VU test for real, which gives it 2 VUs.')}
{k6('seg-quarter', 'This machine runs the first quarter of the test', """
import http from 'k6/http';
import { sleep } from 'k6';

export const options = { vus: 8, duration: '2s' };      ## the whole test across all machines

export default function () {
  http.get('http://localhost:3333/api/menu');
  sleep(0.5);
}
""", args="--execution-segment 0:1/4 --execution-segment-sequence 0,1/4,1/2,3/4,1", lab=False, expect='2 max VUs', cut='summary')}
{term('Terminal: the four machines, one line each', """k6 run --execution-segment 0:1/4   --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js
k6 run --execution-segment 1/4:1/2 --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js
k6 run --execution-segment 1/2:3/4 --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js
k6 run --execution-segment 3/4:1   --execution-segment-sequence 0,1/4,1/2,3/4,1 script.js""")}
{note('Each machine prints its own summary and checks its own thresholds. Stream all of them to one Prometheus or to Grafana Cloud k6 to see the whole test.', 'tip')}
''', kw=['execution segment', 'execution segment sequence', 'distributed manually', 'split VUs'])

K.lesson('os', 'Getting the most from one machine', f'''
{talk('Before buying more machines, make sure one machine is not holding itself back. A load generator that runs out of CPU, memory or network ports makes the system under test look slower than it is. The k6 docs have pages on tuning the operating system and on running large tests.')}
{steps('Load generator checklist', [
    'Watch the load generator’s CPU. The k6 guide for large tests says to keep it within 80 percent, with at least 20 percent idle.',
    'Raise the open file limit on Linux and macOS, for example ulimit -n 5000 or higher, because every connection uses a file handle.',
    'Widen the local port range on Linux, for example sysctl -w net.ipv4.ip_local_port_range="16384 65000", so many short connections do not run out of ports.',
    'Use discardResponseBodies: true when you do not read bodies, to save memory.',
    'Prefer protocol VUs. Keep browser VUs few.',
    'Put the load generator close to the system, or in the region your users are in, on purpose.'])}
''', kw=['fine tune OS', 'ulimit', 'load generator limits', 'discardResponseBodies', 'CPU of load generator'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder(
    '<p>Run a test on one machine and know its limits.</p>',
    '<p>Log in to Grafana Cloud k6 and run with --local-execution or on cloud servers.</p>',
    '<p>Spread a test across load zones, or across pods with the k6 Operator and a TestRun.</p>',
    '<p>Run scheduled, distributed tests from CI, with results in one place and costs planned.</p>')}
''', kw=['beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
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
