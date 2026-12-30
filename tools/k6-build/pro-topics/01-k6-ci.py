# Automation 13.1: k6 in CI pipelines. Facts from the Grafana k6 documentation (testing-guides/automated-performance-testing:
# why automate, which tests, frequency per environment, smoke tests in QA, quality gates with thresholds in pre-release,
# run each test at least twice; reference/integrations: Azure Pipelines, Bamboo, CircleCI, GitHub Actions, GitLab,
# Jenkins, TeamCity), the README files of grafana/setup-k6-action and grafana/run-k6-action (inputs k6-version, browser,
# path, flags, parallel, fail-fast, cloud-run-locally, only-verify-scripts, inspect-flags), and the k6 source file
# errext/exitcodes/codes.go (97 cloud run failed, 98, 99 thresholds failed, 100 setup timeout, 101 teardown timeout,
# 103 stopped from REST API, 104 invalid config, 105 external abort, 107 script exception, 108 test.abort(), 109 Go panic,
# 110 test.fail()), checked December 2026. Every exit code shown is a real k6 v2.4.0 run.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from k6kit import k6, conf, term, ostabs, challenge

K = Kit()

K.lesson('why', 'Why run k6 in a pipeline', f'''
<h3>The smoke detector and the fire brigade</h3>
<p>In a house a pan with oil catches fire in the night. In the first house there is no smoke detector. At some point somebody smells something, gets up, and the kitchen is in flames. The fire brigade comes, the kitchen is gone, and for three months the family lives with relatives. In the second house a small round thing on the ceiling starts beeping after 40 seconds. Somebody runs into the kitchen in their pyjamas and puts a lid on the pan. The next morning the only trace is a tired family.</p>
<p>The fire was the same in both houses. The difference was only when somebody noticed it.</p>
<p>The detector is not especially clever. It cannot say what is burning or why. It costs ten dollars. But it is always awake, it never forgets to look, and it does not think, &ldquo;It will be all right this time.&rdquo; A person who walked through the house every night with a lamp would be much cleverer. And on the third Friday they would stay in bed.</p>
<h3>Friday, 17:10</h3>
<p>A developer changes something small in the search. He tries it out with ten products, it works, it is quick. A colleague looks at it and nods. At 17:10 it goes live. On Saturday morning, with 80,000 products and real customers, the search takes three seconds instead of 300 milliseconds. Nobody is in the office. The first customers leave. On Monday someone reads the complaints, and it takes until Tuesday to find out which of the 14 changes from last week it was.</p>
<p>Now with a detector. At 16:55 the change is handed in. A machine builds it, puts it into a test environment with 80,000 products, and sends ten orders and ten searches. It takes 40 seconds. The search takes 3,000 milliseconds, and the rule says 300. At 16:58 the developer has a red cross on the screen, with precisely his change next to it. He sees it, says, &ldquo;Oh, the index is missing,&rdquo; adds one line, and at 17:15 he goes home.</p>
<p>It is the same mistake. The first one costs a weekend and two days of searching. The second one costs 17 minutes. This is the entire reason for this chapter.</p>
{wwh('A k6 test that runs automatically from a CI/CD tool such as GitHub Actions, GitLab CI, Jenkins or Azure Pipelines, with thresholds that decide pass or fail.',
     'Slowdowns are found hours after the change that caused them, not weeks later. The test becomes a habit, not a one time event before a big launch.',
     'k6 returns a non zero exit code when a threshold fails. Every CI tool treats a non zero exit code as a failed step, so the pipeline stops.')}
<h3>What a pipeline is</h3>
<p>A pipeline is a row of stations through which each change has to pass before it reaches the customers. As in a car factory: at the first station the parts are put together, at the second somebody checks the brakes, at the third the lights. If the brakes do not work, the car does not go on to the lights. It is taken off the belt.</p>
<p>CI, continuous integration, is the name for doing this with every single change and not once a month. GitHub Actions, GitLab CI and Jenkins are machines that move the belt. k6 is one of the stations.</p>
{viz('k6ci')}
<h3>Watch the gate</h3>
<p>In the animation a change goes through six stations. Your developer pushes it. It is built and the small tests run. It is put into the test environment. Then k6 comes. It measures p(95) 180 milliseconds and no errors. The rule says below 300. The gate opens.</p>
<p>Now take the second suggestion. The change is slow, 640 milliseconds. Watch what happens at the fifth station. The rule is broken, k6 ends with the number 99, and at the last station the belt stops. The customers never get to see this version.</p>
<p>The third suggestion is the interesting one. This time the change is quick, 150 milliseconds, but 4 per cent of the requests go wrong. With only a rule for the time it would have got through. You need both rules, since a system can break in two ways: by being slow, and by saying no very quickly.</p>
{note('Automation is more than CI. The Grafana k6 guide also lists cron jobs, scheduled runs in Grafana Cloud k6 and a manual step in the release checklist. Pick the trigger that fits the purpose of each test.', 'tip')}
''', kw=['continuous performance testing', 'CI/CD', 'quality gate', 'why automate'])

K.lesson('exit', 'Exit codes: how k6 talks to the pipeline', f'''
<h3>The thumb of the inspector</h3>
<p>At the end of the belt an inspector is sitting behind thick glass. The machine cannot hear what he says. It only sees his thumb. Thumb up: carry on. Thumb down: stop. He may have written a wonderful report of 20 pages. It lies on his desk, and the machine cannot read it.</p>
<p>Every program on a computer has such a thumb. When it finishes, it leaves behind one single number. This is the exit code. 0 means, &ldquo;All is well.&rdquo; Every other number means, &ldquo;Something was wrong.&rdquo; All the pipelines in the world only look at this number. Your beautiful green and red report is for people.</p>
{table(['Code', 'Name in the k6 source', 'When it happens'], [
    ['<b>0</b>', 'success', 'the test ran and every threshold passed'],
    ['<b>97</b>', 'CloudTestRunFailed', 'a k6 cloud run failed or aborted for a reason other than thresholds (since v2.0)'],
    ['<b>99</b>', 'ThresholdsHaveFailed', 'one or more thresholds failed'],
    ['<b>100</b>', 'SetupTimeout', 'setup() took longer than setupTimeout'],
    ['<b>101</b>', 'TeardownTimeout', 'teardown() took longer than teardownTimeout'],
    ['<b>104</b>', 'InvalidConfig', 'the options or flags are not valid'],
    ['<b>105</b>', 'ExternalAbort', 'the run was stopped by a signal, such as Ctrl+C'],
    ['<b>107</b>', 'ScriptException', 'the script threw an error that nobody caught'],
    ['<b>108</b>', 'ScriptAborted', 'the script called exec.test.abort()'],
    ['<b>110</b>', 'MarkedAsFailed', 'the script called exec.test.fail()']])}
<h3>Why there are so many different numbers</h3>
<p>A simple program would only know 0 and 1. k6 is more polite. Every kind of misfortune has a number of its own, and with this you know who has to get up.</p>
<p>99 is the only one that says something about your system: a rule was broken, the system is too slow or makes too many mistakes. The developer of the change gets up.</p>
<p>104 and 107 say something about your test: the options are wrong, or there is a mistake in the script. The tester gets up, and the change may have been perfectly fine.</p>
<p>105 says that somebody stopped it from outside. With a pipeline this usually means, &ldquo;It took too long, and the machine lost patience.&rdquo;</p>
<p>100 and 101 concern the preparation and the clearing up. Usually an account could not be created. 97 only exists with tests in the cloud. And 108 and 110 are numbers that you give yourself, on purpose. We will come to that straight away.</p>
{k6('ci-pass', 'A smoke test that passes: exit code 0', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  vus: 2,
  iterations: 10,
  thresholds: {
    http_req_failed: ['rate<0.01'],            ## the gate: fewer than 1 percent errors
    http_req_duration: ['p(95)<300'],          ## and 95 percent of requests under 300 ms
    checks: ['rate==1'],                       ## every check must pass
  },
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'menu is 200': (r) => r.status === 200 });
}
""", cut='summary', expect='http_req_failed', why='All three thresholds show a green tick, so k6 ends with exit code 0 and the CI step is green.')}
<h3>First: everything is all right</h3>
<p>Two users, ten visits, three rules. All three have a tick. p(95) is 9.12 milliseconds, and 300 were allowed. The exit code is 0.</p>
<p>Look at the rules once more, since they are a good minimum for every pipeline. Fewer than one per cent errors. 95 out of 100 quicker than 300 milliseconds. And all the checks right. The three together answer: does it answer, does it answer quickly enough, and does it say the right thing?</p>
{k6('ci-gate', 'The same gate on a slow endpoint: exit code 99', """
import http from 'k6/http';

export const options = {
  vus: 2,
  iterations: 6,
  thresholds: {
    http_req_duration: ['p(95)<300'],          ## /api/slow takes far longer than 300 ms
  },
};

export default function () {
  http.get('http://localhost:3333/api/slow');
}
""", fail=True, exit=99, cut='summary', expect='p(95)<300', why='Look for the red cross next to p(95)&lt;300 and the line that says thresholds on metrics have been crossed. The exit code is 99, so the pipeline stops here.')}
<h3>Second: too slow</h3>
<p>The same test, but at an address that takes half a second. p(95) is 501.35. The cross is there, and in the last line k6 says why: &ldquo;thresholds on metrics &rsquo;http_req_duration&rsquo; have been crossed&rdquo;. The number is 99.</p>
<p>Notice that http_req_failed is at 0.00 per cent. No request failed. Every visitor got what they wanted, only too late. Without a rule for time, this test would have been green.</p>
{k6('ci-abort', 'Stop early on purpose: exec.test.abort() gives 108', """
import http from 'k6/http';
import exec from 'k6/execution';

export const options = { vus: 1, iterations: 3 };

export default function () {
  const res = http.get('http://localhost:3333/api/health');
  if (res.status !== 200) {
    exec.test.abort('the cafe is down');       ## no point in loading a dead server
  }
  if (exec.scenario.iterationInTest === 1) {
    exec.test.abort('demo: abort on the second iteration');   ## forced here so you can see code 108
  }
}
""", fail=True, exit=108, expect='abort', lab=False, why='The run stops at once and k6 prints the reason you gave. teardown() would still run. Use this in a smoke test step so a broken environment does not waste a long load test.')}
<h3>Third: stopping in an emergency</h3>
<p>Now the script itself pulls the emergency brake. At first it looks at whether the cafe is alive at all. If not, it calls exec.test.abort, and everything ends immediately, with 108.</p>
<p>Why should one do this? Imagine a load test of an hour, and the test environment is not running. Without the brake 500 users knock on a dead door for an hour. At the end you get a report with 100 per cent errors that says nothing. With the brake you know after half a second, and the machine is free for others. In the example the brake is pulled on purpose in the second round, so that you can see what it looks like. In the output is the reason that was given. Give a good reason. Somebody will read it at night.</p>
{k6('ci-fail', 'Mark the run as failed but keep going: exec.test.fail() gives 110', """
import http from 'k6/http';
import exec from 'k6/execution';

export const options = { vus: 1, iterations: 3 };

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  if (!res.body.includes('Dosa')) {
    exec.test.fail('menu has no dosa');      ## records the failure, the test continues
  }
  if (exec.scenario.iterationInTest === 0) {
    exec.test.fail('demo: mark this run as failed');   ## forced so you can see code 110
  }
}
""", fail=True, exit=110, expect='fail', lab=False, why='Unlike abort, fail lets every iteration finish, then ends with code 110. It is useful when you want the full results and still want the pipeline to turn red.')}
<h3>Fourth: failed, but carry on to the end</h3>
<p>exec.test.fail is the gentler sister. It says, &ldquo;This run is not in order,&rdquo; but it lets everybody finish. The number is 110.</p>
<p>Think of an exam. abort is, &ldquo;Pens down, everybody out, the fire alarm is ringing.&rdquo; fail is, &ldquo;I have seen that you copied. You may finish writing, but it will not count.&rdquo; You take the second one when you need the full results in order to understand what is going on, and nevertheless do not want the pipeline to be green.</p>
{k6('ci-throw', 'A broken script: an uncaught error gives 107', """
import http from 'k6/http';

const config = JSON.parse('{ "baseUrl": ');   ## broken JSON in the init code

export default function () {
  http.get(config.baseUrl + '/api/menu');
}
""", fail=True, exit=107, expect='SyntaxError', lab=False, why='The script never starts any VU. A CI job that only checks for 99 would miss this, so treat every non zero code as a failure and read the log for the reason.')}
<h3>Fifth: the script itself is broken</h3>
<p>Here there is a typing error in the settings. The user never started. The number is 107, and in the output is even the line in which it happened: script.js:3:26, line 3, position 26.</p>
<p>From this you should remember one rule for all pipelines: never check for &ldquo;is it 99?&rdquo;, but always for &ldquo;is it anything other than 0?&rdquo; In one company somebody had built a gate that only stopped at 99. After a clean-up the script had a typing error. For four months k6 ended with 107 every night, within half a second, and the gate stayed open. Everybody thought that performance was being checked.</p>
{note('A common mistake is a CI step like <code>k6 run test.js || true</code>. It hides every exit code, so the pipeline stays green even when the thresholds fail.', 'warn')}
''', kw=['exit code', 'exit code 99', 'exec.test.abort', 'exec.test.fail', '107', '108', '110', 'ThresholdsHaveFailed'])

K.lesson('gha', 'GitHub Actions step by step', f'''
<h3>Setting up a station</h3>
<p>A new station is to be added to the belt in the factory. For this you need five decisions. Where are the tools? When is there an inspection, with each car or once in the night? Who brings the measuring device? What exactly is measured? And where is the report kept?</p>
<p>With GitHub it is exactly these five, and they are written in one single file. GitHub looks into the folder .github/workflows, and whatever lies there is carried out. You do not have to switch anything on.</p>
{steps('Add k6 to GitHub Actions', [
    '<b>Put the tests in the repository.</b> For example tests/perf/smoke.js and tests/perf/load.js, next to the application code.',
    '<b>Create the workflow file.</b> Add .github/workflows/k6.yml. GitHub runs every file in that folder.',
    '<b>Choose the trigger.</b> pull_request runs the smoke test on every change. schedule runs the longer test at night.',
    '<b>Install k6.</b> Use grafana/setup-k6-action@v1. Pin a version with k6-version, or leave it out for the latest. Set browser: true for browser tests.',
    '<b>Run the tests.</b> Use grafana/run-k6-action@v1 with path. A glob such as tests/perf/smoke*.js runs every matching file.',
    '<b>Keep the reports.</b> Write an HTML report with the web dashboard and upload it with actions/upload-artifact, so people can open it from the run page.',
])}
{conf('.github/workflows/k6.yml', """
name: performance
on:
  pull_request:
  schedule:
    - cron: '0 2 * * *'          # every night at 02:00 UTC
jobs:
  k6:
    runs-on: ubuntu-latest
    env:
      K6_WEB_DASHBOARD: 'true'
      K6_WEB_DASHBOARD_PORT: '-1'
      K6_WEB_DASHBOARD_EXPORT: k6-report.html
    steps:
      - uses: actions/checkout@v4
      - uses: grafana/setup-k6-action@v1
        with:
          k6-version: '2.4.0'
      - uses: grafana/run-k6-action@v1
        with:
          path: tests/perf/smoke*.js
          flags: --env BASE_URL=https://staging.example.com
      - uses: actions/upload-artifact@v4
        if: always()             # keep the report even when the test fails
        with:
          name: k6-report
          path: k6-report.html
""")}
<h3>Reading the file from the top to the bottom</h3>
<p><code>on</code> is the &ldquo;when&rdquo;. pull_request: with each change that somebody hands in. schedule with &rsquo;0 2 * * *&rsquo;: every night at two o&rsquo;clock. The five signs are minute, hour, day, month and weekday, and a star means &ldquo;every&rdquo;. Note that the time is UTC. In India this is half past seven in the morning, and then the &ldquo;night test&rdquo; runs into the start of the working day.</p>
<p><code>runs-on</code> is the machine. You borrow a fresh, empty computer. It knows nothing about yesterday. This is an advantage, since nothing old can get in the way, and it means that k6 has to be installed each time.</p>
<p><code>env</code> holds the settings for the dashboard. You know them from the chapter on outputs. The port is -1, since nobody is watching.</p>
<p>Then the steps. checkout fetches your code. setup-k6-action installs k6, in a fixed version. Do not leave this out. If you always take the newest, then one morning everything is red, and it is not because of your code but because k6 has become stricter. run-k6-action starts all the scripts whose names begin with smoke. And the last one puts the report away.</p>
<p>Look closely at this last one: if: always(). Without these two words the report would only be saved when everything was green. That is, it would be missing in precisely the case in which you need it.</p>
{table(['run-k6-action input', 'Default', 'What it does'], [
    ['<code>path</code>', 'required', 'glob of scripts to run'],
    ['<code>flags</code>', 'empty', 'extra flags for every k6 run'],
    ['<code>parallel</code>', 'false', 'run the matching scripts at the same time'],
    ['<code>fail-fast</code>', 'false', 'stop the other tests as soon as one fails'],
    ['<code>cloud-run-locally</code>', 'true', 'with a cloud token, run on the runner and stream results to Grafana Cloud k6'],
    ['<code>only-verify-scripts</code>', 'false', 'only check the scripts with k6 inspect, run nothing'],
    ['<code>cloud-comment-on-pr</code>', 'true', 'post a link to the cloud results on the pull request'],
    ['<code>debug</code>', 'false', 'turn on debug logs of the action itself']])}
<h3>Two of the switches</h3>
<p>fail-fast stops everything as soon as one test fails. This saves time. But if you have ten tests and the first is red, you do not know whether the other nine would have been red as well. For a change that somebody is waiting for, switch it on. For the night, leave it off.</p>
<p>only-verify-scripts only checks whether the scripts are written correctly, without sending a single request. This is useful in a repository in which many people are working on scripts. It takes seconds, and typing errors are caught before somebody presses the button for the large test.</p>
{note('For Grafana Cloud k6, add K6_CLOUD_TOKEN and K6_CLOUD_PROJECT_ID as repository secrets and pass them in env. k6 v2 also needs K6_CLOUD_STACK_ID. Never write a token into the YAML file.', 'warn')}
<h3>The first week</h3>
<p>Something happens to almost everybody. You set up the gate, are proud, and on the second day a change is red that has nothing to do with performance. Somebody changed a text. You run it again, and it is green. What was going on?</p>
<p>The borrowed computer shares its processor with strangers. Sometimes it is quick, sometimes sluggish. A rule that lies just above your normal value is broken by chance. If this happens three times, people begin to press &ldquo;Run again&rdquo; without looking. And then the detector is dead, although it is still beeping.</p>
<p>So give the rules in the gate some air. If p(95) is normally 120, do not set the limit at 130 but at 300. The gate is not there to notice five per cent. It is there to stop the change that makes everything ten times slower. The five per cent are found by the test at night, which always runs on the same machine.</p>
''', kw=['GitHub Actions', 'setup-k6-action', 'run-k6-action', 'workflow', 'upload-artifact', 'schedule'])

K.lesson('others', 'GitLab, Jenkins and Azure Pipelines', f'''
<h3>The same coffee in three cups</h3>
<p>You order the same coffee in three cafes. In one it comes in a glass, in the second in a mug, in the third in a paper cup. The coffee is the same. You only have to know where to hold the cup.</p>
<p>GitLab, Jenkins and Azure Pipelines are three cups. The coffee is the ready-made box with k6 in it, the image grafana/k6. Each of these systems can start such a box. So you do not have to install anything, and the script does not change by a single letter.</p>
{ostabs([
    ('GitLab CI', conf('.gitlab-ci.yml', """
stages: [perf]

k6-smoke:
  stage: perf
  image:
    name: grafana/k6:2.4.0
    entrypoint: ['']              # the image starts k6 by itself, so clear it
  variables:
    K6_WEB_DASHBOARD: 'true'
    K6_WEB_DASHBOARD_PORT: '-1'
    K6_WEB_DASHBOARD_EXPORT: k6-report.html
  script:
    - k6 run --env BASE_URL=$BASE_URL tests/perf/smoke.js
  artifacts:
    when: always
    paths: [k6-report.html]
""")),
    ('Jenkins', conf('Jenkinsfile', """
pipeline {
  agent {
    docker {
      image 'grafana/k6:2.4.0'
      args '--entrypoint='        // let Jenkins run its own shell in the container
    }
  }
  environment {
    K6_WEB_DASHBOARD = 'true'
    K6_WEB_DASHBOARD_PORT = '-1'
    K6_WEB_DASHBOARD_EXPORT = 'k6-report.html'
  }
  stages {
    stage('Performance') {
      steps {
        sh 'k6 run tests/perf/smoke.js'
      }
    }
  }
  post {
    always { archiveArtifacts artifacts: 'k6-report.html' }
  }
}
""", 'groovy')),
    ('Azure Pipelines', conf('azure-pipelines.yml', """
trigger: [main]
pool:
  vmImage: ubuntu-latest
steps:
  - script: |
      docker run --rm -i -v $(pwd):/work -w /work \\
        -e K6_WEB_DASHBOARD=true -e K6_WEB_DASHBOARD_PORT=-1 \\
        -e K6_WEB_DASHBOARD_EXPORT=k6-report.html \\
        grafana/k6:2.4.0 run tests/perf/smoke.js
    displayName: Run k6
  - publish: k6-report.html
    artifact: k6-report
    condition: always()
""")),
])}
<h3>What is the same in all three</h3>
<p>Read the three files next to each other and look for four things. The box: grafana/k6:2.4.0, with a fixed version. The three settings for the dashboard. The start command, k6 run with the script. And the instruction to keep the report, always, even when it has failed. With GitLab this is <code>when: always</code>, with Jenkins it is <code>post {{ always {{ ... }} }}</code>, with Azure it is <code>condition: always()</code>. If you ever come across a fourth system, look for these four things in its manual, and you are finished after ten minutes.</p>
<h3>The line that confuses everybody</h3>
<p>With GitLab it says <code>entrypoint: ['']</code>, with Jenkins <code>--entrypoint=</code>. What is this about? The box from Grafana is built in such a way that k6 starts as soon as you open it. You only say &ldquo;run script.js&rdquo;, and it does so. But GitLab and Jenkins want to open the box and first type a few commands of their own. They type <code>sh</code>, and the box understands &ldquo;k6 sh&rdquo;. k6 does not know this and complains.</p>
<p>The empty entry says, &ldquo;Do not start anything on your own, just be there.&rdquo; With Azure this is not needed, since there we call the box ourselves. If you ever see an error like &ldquo;unknown command sh for k6&rdquo;, you know the reason.</p>
{note('The docs list guides for Azure Pipelines, Bamboo, CircleCI, GitHub Actions, GitLab, Jenkins and TeamCity. The container pattern above works in all of them.', 'tip')}
''', kw=['GitLab CI', 'Jenkins', 'Jenkinsfile', 'Azure Pipelines', 'grafana/k6 image', 'artifacts'])

K.lesson('plan', 'Which test runs where, and how often', f'''
<h3>When do you go to the doctor</h3>
<p>You brush your teeth every day. Once every six months somebody looks at them. An X-ray is taken every few years. And nobody would think of having an X-ray after each meal. It would be more thorough, and it would be nonsense.</p>
<p>With tests it is the same. A small one that takes a minute is done with each change. A large one that takes an hour is done at night or before a release. If you do everything all the time, nobody can work any more. If you only do the large one once a year, you find ten mistakes at once and do not know which one came from where.</p>
{table(['Environment', 'What to run', 'How often'], [
    ['Developer machine', 'smoke tests while writing scripts', 'by hand'],
    ['QA', 'smoke tests to catch script and functional errors', 'on every change, in CI'],
    ['Pre-release', 'average load, stress and spike tests with thresholds as quality gates, each run at least twice', 'for each release, for example every 4 or 8 hours over a day or more'],
    ['Staging', 'a few key tests to watch trends and regressions', 'two or three times a week'],
    ['Production', 'synthetic monitoring, and load tests only with great care', 'scheduled']])}
<h3>From the top to the bottom</h3>
<p>On your own computer you only test whether the script works. In the QA environment, with every change, the small test. It is not supposed to find out how much the system can take. It is supposed to notice when something has suddenly become ten times slower, or when somebody has broken the login. In the environment before the release, the large ones: average, stress, spike. There the rules decide on whether it goes live. In staging, a few selected ones, two or three times a week, always the same, always at the same time. From this comes a curve. And in production, small checks around the clock, and large tests only with a great deal of care, with an appointment, and with somebody who has their hand on the switch.</p>
{versus('Pull request gate or scheduled trend test', ['Question', 'Gate on every pull request', 'Scheduled trend tests'], [
    ['Load', 'small: a smoke test or a short average test', 'larger: average, stress or soak'],
    ['Time', 'one or two minutes', 'tens of minutes'],
    ['Result', 'pass or fail by thresholds', 'a trend over days, compared with a baseline'],
    ['Main risk', 'false alarms from a noisy shared runner', 'a slow drift that nobody looks at']])}
<h3>Two questions that people mix up</h3>
<p>The gate and the trend look for different things. The gate asks, &ldquo;Is this change a catastrophe?&rdquo; It has two minutes, and it has to be sure.</p>
<p>The trend asks, &ldquo;Are we slowly getting worse?&rdquo; Think of weight. One kilogram more after the holidays is nothing. One kilogram more every month is twelve after a year. No single day was conspicuous. With software it is the same. Each change costs two milliseconds, and no gate in the world stops because of two milliseconds. After 150 changes it is 300, and nobody knows who it was. It was everybody.</p>
<p>You only see this in a curve over weeks. And somebody has to look at it. This is the hard part, and it is not technical. Put a fixed appointment in the calendar, ten minutes every Monday, one person, one curve. This is worth more than any tool.</p>
{deep('Why run each test twice', '<p>A single run can be unlucky. Another job on the same server, a cold cache or a network blip can fail one run. The guide recommends running each test at least twice in a row. If both runs fail, it is a real problem. If only one fails, look at what else was happening at that time before you blame the code.</p>')}
<h3>What if it is red and it is urgent</h3>
<p>At some point it happens. The gate is red, and the change absolutely has to go live, since it closes a security hole. What then?</p>
<p>Decide this before it happens. Who may open the gate by hand? It should be possible, with a name and a reason that is written down. If it is impossible, then at three in the morning somebody will delete the whole test in order to get through, and it will never come back. A gate with a door for emergencies, with a list next to it, lives longer than one without.</p>
''', kw=['test frequency', 'environments', 'pre-release', 'baseline', 'trend', 'run twice'])

K.lesson('ch', 'Hands on: build a CI gate', f'''
<h3>Your own gate</h3>
<p>In the lab you now build the smallest gate that deserves the name. Two users, ten visits, three rules, one check.</p>
{challenge('ci-ch', 'A gate the pipeline can trust', 'Write a smoke test for the menu with 2 VUs and 10 iterations. Add three thresholds: errors under 1 percent, p(95) under 300 ms, and every check passing. Add one check that the status is 200. The run must end with exit code 0.', """
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  // vus, iterations and three thresholds here
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  // add a check here
}
""", [('2 VUs and 10 iterations', "r.options.vus === 2 && r.options.iterations === 10"), ('An error rate threshold', "Object.keys(r.options.thresholds || {}).includes('http_req_failed')"), ('A p(95) threshold', "JSON.stringify((r.options.thresholds || {}).http_req_duration || []).includes('p(95)')"), ('A checks threshold', "Object.keys(r.options.thresholds || {}).includes('checks')"), ('The run passes with exit code 0', "r.exitCode === 0")], """
export const options = {
  vus: 2,
  iterations: 10,
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<300'],
    checks: ['rate==1'],
  },
};

export default function () {
  const res = http.get('http://localhost:3333/api/menu');
  check(res, { 'menu is 200': (r) => r.status === 200 });
}""")}
<h3>A hint for the exercise</h3>
<p>Take the first of the five programs as a pattern and do not copy it, but write the three rules yourself. Errors: rate<0.01. Time: p(95)<300. Checks: rate==1, with two equals signs. If the run is green, make it red on purpose. Set the time to p(95)<1 and look at what is different. A gate that you have never seen closed is a gate of which you do not know whether it closes. This is true for the one in the exercise and even more so for the real one.</p>
<h3>Where you stand</h3>
{ladder(
    '<p>Run k6 from a CI job and know that a failed threshold turns the job red.</p>',
    '<p>Use the official GitHub actions or the grafana/k6 image, pass settings with --env and keep the HTML report as an artifact.</p>',
    '<p>Read exit codes 99, 107, 108 and 110 and plan which tests run on each environment.</p>',
    '<p>Design a whole performance pipeline: smoke gates on pull requests, nightly trend tests, baselines, cloud runs and alerts.</p>')}
{grow('Run k6 in CI.', 'Gate releases with thresholds.', 'Plan a full performance pipeline.')}
<h3>A wrong belief</h3>
<p>&ldquo;We have a performance test in the pipeline, so we are safe.&rdquo; The question is what it tests. Ten users in an environment with 200 products do not find what goes wrong with 80,000 products and 2,000 users. The small gate finds the gross blunders. It finds a great many of them, and that is why it is worth it. But it does not replace the large test before the festival. A smoke detector does not replace the person who checks the electric cables once every ten years.</p>
''', kw=['challenge', 'CI gate', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look for the detectors in your surroundings. The beep of the fridge when the door is open. The lamp in the car. The barrier in the car park that does not open without a ticket. For each one write down: what does it measure, what is its limit, what happens when it goes off, and what do people do if it goes off for no reason? With the last question in particular you will find something. Somewhere there is a detector over which somebody has stuck a piece of tape.</p>
<p>Then set the animation in such a way that the gate is just barely open, and explain in one sentence whether you would like to have this change with your customers.</p>
{recap([
    '<b>Thresholds plus exit codes</b> are the quality gate. 0 passes, 99 means thresholds failed.',
    '<b>Other codes</b>: 107 script error, 108 test.abort(), 110 test.fail(), 104 bad config, 97 cloud failure.',
    '<b>GitHub Actions</b>: grafana/setup-k6-action@v1 then grafana/run-k6-action@v1 with path and flags.',
    '<b>GitLab, Jenkins, Azure</b>: run the grafana/k6 image and keep k6-report.html as an artifact.',
    '<b>Plan</b>: smoke tests on every change, larger tests per release and on a schedule, each run at least twice.'],
    'Automation 13.2: debugging scripts with --http-debug, k6 inspect and k6 archive.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which exit code means thresholds failed?', ['1', '99', '107', '0'], 1, 'Ninety nine.', 'Every CI tool treats it as a failed step.')
K.quiz('e', 'Which action installs k6 on a GitHub runner?', ['actions/k6', 'grafana/setup-k6-action', 'k6/install', 'grafana/k6-cli'], 1, 'Setup action.', 'run-k6-action then runs the scripts.')
K.quiz('e', 'Why does a CI tool stop the pipeline when a threshold fails?', ['k6 sends an email', 'k6 exits with a non zero code', 'The summary is red', 'It does not stop'], 1, 'Exit code.', 'The pipeline only reads the exit code.')
K.quiz('m', 'What does exec.test.abort() do?', ['Nothing', 'Stops the test at once with exit code 108, teardown still runs', 'Marks failed but continues', 'Restarts the test'], 1, 'Abort.', 'fail() is the one that continues.')
K.quiz('m', 'What does exec.test.fail() do?', ['Stops at once', 'Lets the test finish, then exits 110', 'Skips teardown', 'Fails one check'], 1, 'Fail.', 'Useful when you want the full results.')
K.quiz('m', 'Why add if: always() to the upload step?', ['It is faster', 'To keep the report even when the k6 step failed', 'It is required', 'To skip it'], 1, 'Always.', 'A failed run is the one you most want to read.')
K.quiz('m', 'Why set entrypoint to empty for grafana/k6 in GitLab?', ['For speed', 'The image starts k6 by itself, and GitLab needs a shell to run the script lines', 'To use a newer k6', 'It is a bug'], 1, 'Entrypoint.', 'Jenkins does the same with --entrypoint=.')
K.quiz('h', 'A CI step is k6 run test.js || true. What is wrong?', ['Nothing', 'It hides every exit code, so failed thresholds never stop the pipeline', 'It runs twice', 'It needs sudo'], 1, 'Hidden failures.', 'Remove || true.')
K.quiz('h', 'Which test is a poor fit for every pull request?', ['A smoke test', 'A 30 minute soak test', 'A check for 200', 'A 1 minute average test'], 1, 'Too long.', 'Schedule it instead.')
K.quiz('x', 'Interview: how would you add performance testing to an existing CI/CD pipeline?', ['Run a big load test on every commit', 'Start with a smoke test gate on pull requests using thresholds and exit codes, keep HTML reports as artifacts, add scheduled average and stress tests per environment with baselines, run each at least twice, and send results to a dashboard', 'Only test before a launch', 'Ask developers to test by hand'], 1, 'Layered plan.', 'Gate small, trend big.')

K.calc('e', 'A pipeline runs 40 times a day. Each smoke test takes 90 s. Minutes of k6 per day?', '60', 'Multiply then divide by 60.', ['40 × 90 = 3600 s.', '÷ 60.', eq('60 minutes')], check=60)
K.calc('e', 'Exit code 99 minus exit code 97?', '2', 'Subtract.', ['99 is thresholds.', '97 is cloud failure.', eq('2')], check=2)
K.calc('m', 'A nightly load test runs every 4 hours over 2 days. How many runs?', '12', 'Hours ÷ 4.', ['2 days = 48 hours.', '48 ÷ 4.', eq('12 runs')], check=12)
K.calc('m', 'Each test is run twice in a row. There are 5 tests. How many runs per release?', '10', 'Multiply.', ['5 tests.', '× 2.', eq('10 runs')], check=10)
K.calc('h', 'A CI runner costs 0.008 dollars per minute. 60 minutes of k6 per day for 30 days costs how much?', '14.4', 'Multiply.', ['60 × 30 = 1800 minutes.', '× 0.008.', eq('14.4 dollars')], check=14.4)
K.calc('h', 'A slow change ships on Friday at 17:00 and complaints start Saturday at 11:00. A CI gate would have caught it at 16:30. Hours saved before complaints?', '18.5', 'Count from 16:30 to 11:00 next day.', ['16:30 to 24:00 = 7.5 h.', '00:00 to 11:00 = 11 h.', eq('18.5 hours')], check=18.5)

K.must('The gate', 'Thresholds decide pass or fail. k6 exits 99 when one fails, and CI stops on any non zero code.')
K.must('Exit codes', '0 pass, 99 thresholds, 107 script error, 108 test.abort(), 110 test.fail(), 104 bad config, 97 cloud run failed.')
K.must('GitHub Actions', 'grafana/setup-k6-action@v1 to install, grafana/run-k6-action@v1 with path and flags to run.')
K.must('Any CI tool', 'Run the grafana/k6 image, pass settings with --env, keep k6-report.html as an artifact even on failure.')
K.must('Plan', 'Smoke tests on every change, bigger tests per release or on a schedule, each run at least twice.')

T = K.topic(
    slug='k6-ci', topic='k6-ci', step=(13, 'Automation', 'k6-a13', 'Run k6 by itself in CI pipelines, read exit codes, and debug scripts when they misbehave.', 'Advanced'),
    title='k6 in CI/CD pipelines', short='CI pipelines', badge='13.1', minutes=45,
    lead='Turn a k6 test into a quality gate: thresholds and exit codes, the official GitHub Actions, GitLab, Jenkins and Azure Pipelines setups, reports as artifacts, and a plan for which test runs where.',
    desc='k6 CI/CD, GitHub Actions setup-k6-action run-k6-action, GitLab CI grafana/k6, Jenkinsfile, Azure Pipelines, exit codes 99 107 108 110, quality gates, automated performance testing',
    summary='Quality gates in CI with thresholds and exit codes, and pipeline setups for GitHub, GitLab, Jenkins and Azure.',
    keywords=['CI/CD', 'GitHub Actions', 'exit codes', 'quality gate', 'GitLab CI', 'Jenkins'],
    recap='<p>Thresholds make the decision and exit codes carry it to the pipeline. Run small gates on every change and larger tests on a schedule, and always keep the report.</p>',
    added='2026-12-04')
