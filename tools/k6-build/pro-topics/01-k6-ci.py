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
{talk('Imagine a small change goes live on Friday evening. Nobody notices that the search page now takes three seconds instead of three hundred milliseconds, until customers start to complain on Saturday. If a short k6 test had run on every change, the pipeline would have turned red on Friday afternoon and the change would never have shipped. That is the whole idea: a performance check that runs by itself, every time, and stops a slow release before people feel it.')}
{wwh('A k6 test that runs automatically from a CI/CD tool such as GitHub Actions, GitLab CI, Jenkins or Azure Pipelines, with thresholds that decide pass or fail.',
     'Slowdowns are found hours after the change that caused them, not weeks later. The test becomes a habit, not a one time event before a big launch.',
     'k6 returns a non zero exit code when a threshold fails. Every CI tool treats a non zero exit code as a failed step, so the pipeline stops.')}
{viz('k6ci')}
{note('Automation is more than CI. The Grafana k6 guide also lists cron jobs, scheduled runs in Grafana Cloud k6 and a manual step in the release checklist. Pick the trigger that fits the purpose of each test.', 'tip')}
''', kw=['continuous performance testing', 'CI/CD', 'quality gate', 'why automate'])

K.lesson('exit', 'Exit codes: how k6 talks to the pipeline', f'''
{talk('A pipeline cannot read your summary. It only reads one number when the program ends, the exit code. 0 means success. Anything else means something went wrong, and k6 uses a different number for each kind of problem, so you can tell a slow server from a broken script.')}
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
{k6('ci-throw', 'A broken script: an uncaught error gives 107', """
import http from 'k6/http';

const config = JSON.parse('{ "baseUrl": ');   ## broken JSON in the init code

export default function () {
  http.get(config.baseUrl + '/api/menu');
}
""", fail=True, exit=107, expect='SyntaxError', lab=False, why='The script never starts any VU. A CI job that only checks for 99 would miss this, so treat every non zero code as a failure and read the log for the reason.')}
{note('A common mistake is a CI step like <code>k6 run test.js || true</code>. It hides every exit code, so the pipeline stays green even when the thresholds fail.', 'warn')}
''', kw=['exit code', 'exit code 99', 'exec.test.abort', 'exec.test.fail', '107', '108', '110', 'ThresholdsHaveFailed'])

K.lesson('gha', 'GitHub Actions step by step', f'''
{talk('Grafana publishes two official actions. setup-k6-action installs k6 on the runner. run-k6-action runs one or many scripts and fails the job when a test fails. Together they need only a few lines of YAML.')}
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
{table(['run-k6-action input', 'Default', 'What it does'], [
    ['<code>path</code>', 'required', 'glob of scripts to run'],
    ['<code>flags</code>', 'empty', 'extra flags for every k6 run'],
    ['<code>parallel</code>', 'false', 'run the matching scripts at the same time'],
    ['<code>fail-fast</code>', 'false', 'stop the other tests as soon as one fails'],
    ['<code>cloud-run-locally</code>', 'true', 'with a cloud token, run on the runner and stream results to Grafana Cloud k6'],
    ['<code>only-verify-scripts</code>', 'false', 'only check the scripts with k6 inspect, run nothing'],
    ['<code>cloud-comment-on-pr</code>', 'true', 'post a link to the cloud results on the pull request'],
    ['<code>debug</code>', 'false', 'turn on debug logs of the action itself']])}
{note('For Grafana Cloud k6, add K6_CLOUD_TOKEN and K6_CLOUD_PROJECT_ID as repository secrets and pass them in env. k6 v2 also needs K6_CLOUD_STACK_ID. Never write a token into the YAML file.', 'warn')}
''', kw=['GitHub Actions', 'setup-k6-action', 'run-k6-action', 'workflow', 'upload-artifact', 'schedule'])

K.lesson('others', 'GitLab, Jenkins and Azure Pipelines', f'''
{talk('Every CI tool can run a container, and Grafana publishes k6 as the grafana/k6 image. So the same pattern works everywhere: start the image, run the script, keep the report. Only the YAML or Groovy around it changes.')}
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
{note('The docs list guides for Azure Pipelines, Bamboo, CircleCI, GitHub Actions, GitLab, Jenkins and TeamCity. The container pattern above works in all of them.', 'tip')}
''', kw=['GitLab CI', 'Jenkins', 'Jenkinsfile', 'Azure Pipelines', 'grafana/k6 image', 'artifacts'])

K.lesson('plan', 'Which test runs where, and how often', f'''
{talk('Not every test belongs on every commit. A 30 minute soak test on each pull request would make developers wait all day. The Grafana guide suggests matching the test to the environment and its purpose.')}
{table(['Environment', 'What to run', 'How often'], [
    ['Developer machine', 'smoke tests while writing scripts', 'by hand'],
    ['QA', 'smoke tests to catch script and functional errors', 'on every change, in CI'],
    ['Pre-release', 'average load, stress and spike tests with thresholds as quality gates, each run at least twice', 'for each release, for example every 4 or 8 hours over a day or more'],
    ['Staging', 'a few key tests to watch trends and regressions', 'two or three times a week'],
    ['Production', 'synthetic monitoring, and load tests only with great care', 'scheduled']])}
{versus('Pull request gate or scheduled trend test', ['Question', 'Gate on every pull request', 'Scheduled trend tests'], [
    ['Load', 'small: a smoke test or a short average test', 'larger: average, stress or soak'],
    ['Time', 'one or two minutes', 'tens of minutes'],
    ['Result', 'pass or fail by thresholds', 'a trend over days, compared with a baseline'],
    ['Main risk', 'false alarms from a noisy shared runner', 'a slow drift that nobody looks at']])}
{deep('Why run each test twice', '<p>A single run can be unlucky. Another job on the same server, a cold cache or a network blip can fail one run. The guide recommends running each test at least twice in a row. If both runs fail, it is a real problem. If only one fails, look at what else was happening at that time before you blame the code.</p>')}
''', kw=['test frequency', 'environments', 'pre-release', 'baseline', 'trend', 'run twice'])

K.lesson('ch', 'Hands on: build a CI gate', f'''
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
{ladder(
    '<p>Run k6 from a CI job and know that a failed threshold turns the job red.</p>',
    '<p>Use the official GitHub actions or the grafana/k6 image, pass settings with --env and keep the HTML report as an artifact.</p>',
    '<p>Read exit codes 99, 107, 108 and 110 and plan which tests run on each environment.</p>',
    '<p>Design a whole performance pipeline: smoke gates on pull requests, nightly trend tests, baselines, cloud runs and alerts.</p>')}
{grow('Run k6 in CI.', 'Gate releases with thresholds.', 'Plan a full performance pipeline.')}
''', kw=['challenge', 'CI gate', 'beginner to expert'])

K.lesson('recap', 'Chapter summary', f'''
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
