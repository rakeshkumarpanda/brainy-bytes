import importlib.util
import os

from pkit import part, say, quiz, calc, panel, four, one, js, ts, py, jv, shown, table, tip

# the framework chapter reads the four real projects, this chapter reuses them
_spec = importlib.util.spec_from_file_location('fw16', os.path.join(os.path.dirname(os.path.abspath(__file__)), '16-pw-framework.py'))
fw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fw)

MODULE = fw.MODULE
TREE, run_files, js_show, JM, JT = fw.TREE, fw.run_files, fw.js_show, fw.JM, fw.JT
JAVA_NOISE = fw.JAVA_NOISE

IMG_NODE = 'mcr.microsoft.com/playwright:v1.63.0-noble'
IMG_PY = 'mcr.microsoft.com/playwright/python:v1.63.0-noble'
IMG_JAVA = 'mcr.microsoft.com/playwright/java:v1.63.0-noble'
DOCKER = 'docker run --rm --init --ipc=host --network host -v "$PWD":/work -w /work'
# the build machine reaches the internet through a proxy, so containers get its settings too (not shown on the page)
PROXY = ('-e HTTPS_PROXY -e https_proxy -e NO_PROXY -e no_proxy -e npm_config_https_proxy '
         '-e NODE_EXTRA_CA_CERTS=/ca.crt -e PIP_CERT=/ca.crt -v /root/.ccr/ca-bundle.crt:/ca.crt:ro')
M2 = os.path.expanduser('~/.m2')
DOCKER_NOISE = [(r'(?m)^WARNING: IPv4 forwarding is disabled.*\n', ''), (r'(?m)^WARNING: Running pip as the .root. user.*\n', ''),
                (r'(?m)^\n?\[notice\].*\n', ''), (r'(?m)^npm notice.*\n', '')]


def with_files(lang, extra):
    return {**run_files(lang), **extra}


# ---------- the workflow files ----------
def wf(lang):
    name = '.github/workflows/playwright.yml' if lang in ('ts', 'js') else '.github/workflows/tests.yml'
    return {name: TREE[lang][name]}


SHARD_NODE = '''name: Playwright tests (sharded)
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false                # let every shard finish, even if one fails
      matrix:
        shardIndex: [1, 2]
        shardTotal: [2]
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with:
          node-version: 22
      - run: npm ci
      - run: npx playwright install --with-deps chromium
      - run: npx playwright test --shard=${{ matrix.shardIndex }}/${{ matrix.shardTotal }} --reporter=blob
        env:
          BASE_URL: ${{ vars.BASE_URL }}
          ASHA_PASSWORD: ${{ secrets.ASHA_PASSWORD }}
          RAVI_PASSWORD: ${{ secrets.RAVI_PASSWORD }}
      - uses: actions/upload-artifact@v5
        if: ${{ !cancelled() }}
        with:
          name: blob-report-${{ matrix.shardIndex }}
          path: blob-report
          retention-days: 1

  merge-reports:
    if: ${{ !cancelled() }}           # merge even when a shard failed
    needs: [test]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with:
          node-version: 22
      - run: npm ci
      - uses: actions/download-artifact@v5
        with:
          path: all-blob-reports
          pattern: blob-report-*
          merge-multiple: true
      - run: npx playwright merge-reports --reporter html ./all-blob-reports
      - uses: actions/upload-artifact@v5
        with:
          name: html-report--attempt-${{ github.run_attempt }}
          path: playwright-report
          retention-days: 14'''

SHARD_PY = '''name: Playwright tests (split)
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        group: [1, 2]
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: "3.13"
      - run: pip install -r requirements.txt
      - run: python -m playwright install --with-deps chromium
      - run: pytest --splits 2 --group ${{ matrix.group }} --junitxml=results/junit-${{ matrix.group }}.xml
        env:
          BASE_URL: ${{ vars.BASE_URL }}
          ASHA_PASSWORD: ${{ secrets.ASHA_PASSWORD }}
          RAVI_PASSWORD: ${{ secrets.RAVI_PASSWORD }}
      - uses: actions/upload-artifact@v5
        if: ${{ !cancelled() }}
        with:
          name: results-${{ matrix.group }}
          path: results/'''

SHARD_JAVA = '''name: Playwright tests (by feature)
on:
  push:
    branches: [main]
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        feature: [smoke, products, cart]
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-java@v5
        with:
          distribution: temurin
          java-version: "21"
          cache: maven
      - run: mvn -B test-compile
      - run: mvn -B exec:java -e -Dexec.mainClass=com.microsoft.playwright.CLI -Dexec.classpathScope=test -Dexec.args="install --with-deps chromium"
      - run: mvn -B test -Dtest="com.brainy.shop.tests.${{ matrix.feature }}.*Test"
        env:
          BASE_URL: ${{ vars.BASE_URL }}
          ASHA_PASSWORD: ${{ secrets.ASHA_PASSWORD }}
          RAVI_PASSWORD: ${{ secrets.RAVI_PASSWORD }}
      - uses: actions/upload-artifact@v5
        if: ${{ !cancelled() }}
        with:
          name: surefire-${{ matrix.feature }}
          path: target/surefire-reports/'''

JENKINS_NODE = '''pipeline {
  agent { docker { image 'mcr.microsoft.com/playwright:v1.63.0-noble' } }
  environment {
    CI = 'true'                                   // Jenkins does not set CI by itself
    BASE_URL = 'https://staging.shop.example'
    ASHA_PASSWORD = credentials('asha-password')  // a Secret text credential in Jenkins
  }
  stages {
    stage('Install') {
      steps { sh 'npm ci' }
    }
    stage('Test') {
      steps { sh 'npx playwright test' }
    }
  }
  post {
    always {
      junit 'results/junit.xml'
      archiveArtifacts artifacts: 'playwright-report/**', allowEmptyArchive: true
    }
  }
}'''

JENKINS_PY = '''pipeline {
  agent {
    docker {
      image 'mcr.microsoft.com/playwright/python:v1.63.0-noble'
      args '-u root'                              // so pip may install into the image
    }
  }
  environment {
    BASE_URL = 'https://staging.shop.example'
    ASHA_PASSWORD = credentials('asha-password')
  }
  stages {
    stage('Install') {
      steps { sh 'pip install -r requirements.txt' }
    }
    stage('Test') {
      steps { sh 'pytest -n 2 --junitxml=results/junit.xml' }
    }
  }
  post {
    always {
      junit 'results/junit.xml'
      archiveArtifacts artifacts: 'test-results/**', allowEmptyArchive: true
    }
  }
}'''

JENKINS_JAVA = '''pipeline {
  agent { docker { image 'mcr.microsoft.com/playwright/java:v1.63.0-noble' } }
  environment {
    BASE_URL = 'https://staging.shop.example'
    ASHA_PASSWORD = credentials('asha-password')
  }
  stages {
    stage('Test') {
      steps { sh 'mvn -B test' }
    }
  }
  post {
    always {
      junit 'target/surefire-reports/*.xml'
      archiveArtifacts artifacts: 'traces/**', allowEmptyArchive: true
    }
  }
}'''

GITLAB = '''stages:
  - test

e2e:
  stage: test
  image: mcr.microsoft.com/playwright:v1.63.0-noble
  parallel: 2                    # two jobs, CI_NODE_INDEX is 1 and 2
  script:
    - npm ci
    - npx playwright test --shard=$CI_NODE_INDEX/$CI_NODE_TOTAL
  artifacts:
    when: always
    paths:
      - playwright-report/
    reports:
      junit: results/junit.xml'''

AZURE = '''trigger:
  - main

pool:
  vmImage: ubuntu-latest

steps:
  - task: UseNode@1
    inputs:
      version: '22'
    displayName: Install Node.js
  - script: npm ci
    displayName: npm ci
  - script: npx playwright install --with-deps chromium
    displayName: Install Chromium
  - script: npx playwright test
    displayName: Run Playwright tests
    env:
      CI: 'true'
      ASHA_PASSWORD: $(ASHA_PASSWORD)
  - task: PublishTestResults@2
    condition: succeededOrFailed()
    inputs:
      testResultsFormat: JUnit
      testResultsFiles: results/junit.xml
  - task: PublishPipelineArtifact@1
    condition: succeededOrFailed()
    inputs:
      targetPath: playwright-report
      artifact: playwright-report'''

FOCUS_TS = '''import { test, expect } from '../../src/fixtures/index';

test.describe('product sort', () => {
  test.only('the cheapest product comes first', async ({ productsPage }) => {   // left behind after debugging
    await productsPage.open();
    await expect(productsPage.cards.first()).toContainText('Gel pen');
  });
});'''

TS_FAIL = [(r'(?ms)^\s+\d+ \|.*?(?=^\s+at |\Z)', ''), (r'(?m)^\s+Error Context: .*\n', '')]

CODES = {
    'cimode': four('Run the suite the way the pipeline runs it',
                   java=jv(run_files('java'), kind='testng', cmd='mvn test && ls target/surefire-reports | grep xml', show=['pom.xml'], replace=JAVA_NOISE),
                   py=py(run_files('python'), ini=None, cmd='pytest -n 2 --junitxml=results/junit.xml && ls results', show=['pytest.ini'],
                         replace=[(r'(?m)^(=+ test session starts =+|platform .*|rootdir: .*|configfile: .*|plugins: .*)\n', '')]),
                   js=js(run_files('js'), config=None, cmd='CI=true npx playwright test && ls results', show=['playwright.config.js']),
                   ts=ts(run_files('ts'), cmd='CI=true npx playwright test && ls results', show=['playwright.config.ts']),
                   result='The same seven tests passed, this time with the settings a pipeline uses. <code>CI=true</code> is what GitHub Actions and GitLab set on every job, and the config reads it: two workers, two retries, forbidOnly, and a JUnit XML file next to the HTML report. pytest wrote its JUnit file with <code>--junitxml</code> and spread the tests over two processes with <code>-n 2</code> from pytest-xdist. Surefire writes its XML files for every run. Every CI server can read JUnit XML, which is why all four runs leave one behind.'),
    'forbid': one('A forgotten test.only fails the pipeline',
                  ts(with_files('ts', {'tests/products/sort.spec.ts': FOCUS_TS}), cmd='CI=true npx playwright test', expect='fail',
                     show=['tests/products/sort.spec.ts'], replace=TS_FAIL),
                  result='On a laptop, test.only would quietly run one test and report success. With <code>CI=true</code> the config turns on forbidOnly, and the whole run stops before any test starts. Without it, a pull request could pass CI having run one test out of seven.'),
    'gha': four('The workflow file each project keeps in .github/workflows',
                java=shown(wf('java'), 'java', 'git push', note='Runs on GitHub, shown here'),
                py=shown(wf('python'), 'py', 'git push', note='Runs on GitHub, shown here'),
                js=shown(wf('js'), 'js', 'git push', note='Runs on GitHub, shown here'),
                ts=shown(wf('ts'), 'ts', 'git push', note='Runs on GitHub, shown here'),
                result='These are the real workflow files of the four framework projects. GitHub runs them on every push to main and on every pull request. The steps are always the same five: get the code, install the language, install the packages, install the browser with its system libraries, run the tests, and keep the results even when tests fail.'),
    'secret': four('What a run looks like when a secret is wrong',
                   java=jv(run_files('java'), kind='testng', cmd='ASHA_PASSWORD=wrong mvn test -Dtest="com.brainy.shop.tests.smoke.*Test"', expect='fail',
                           show=[JM + 'data/Users.java'], replace=JAVA_NOISE + [(r'(?m)^\tat .*\n', '')]),
                   py=py(run_files('python'), ini=None, cmd='ASHA_PASSWORD=wrong pytest tests/smoke -q --tb=line', expect='fail',
                         show=['framework/data/users.py']),
                   js=js(run_files('js'), config=None, cmd='ASHA_PASSWORD=wrong npx playwright test tests/smoke --reporter=line', expect='fail',
                         show=['src/data/users.js'], replace=TS_FAIL),
                   ts=ts(run_files('ts'), cmd='ASHA_PASSWORD=wrong npx playwright test tests/smoke --reporter=line', expect='fail',
                         show=['src/data/users.ts'], replace=TS_FAIL),
                   result='The password came from the environment variable, so the framework signed in with the wrong one and the greeting never appeared. The wrong password test still passed, because it sets its own password. This is exactly what a team sees when a secret is missing or out of date in the CI settings: the sign in tests fail and everything else is fine. The fix is in the CI settings, not in the code.'),
    'matrix': four('Each matrix job runs its own part of the suite',
                   java=jv({**run_files('java'), '.github/workflows/tests.yml': SHARD_JAVA}, kind='testng',
                           cmd='for f in smoke products cart; do echo "== job $f"; mvn -o -B -Dstyle.color=never test -Dtest="com.brainy.shop.tests.$f.*Test" | grep -E "Running|Tests run:" | grep -v " in " | sed "s/^\\[INFO\\] //"; done',
                           shown_cmd='for f in smoke products cart; do echo "== job $f"; mvn test -Dtest="com.brainy.shop.tests.$f.*Test"; done',
                           show=['.github/workflows/tests.yml'], replace=JAVA_NOISE),
                   py=py({**run_files('python'), '.github/workflows/tests.yml': SHARD_PY}, ini=None, replace=[(r'\n{3,}', '\n\n')],
                         cmd='for i in 1 2; do echo "== job group $i of 2"; pytest --splits 2 --group $i -q; done',
                         show=['.github/workflows/tests.yml']),
                   js=js({**run_files('js'), '.github/workflows/playwright.yml': SHARD_NODE}, config=None,
                         cmd='for i in 1 2; do echo "== job shard $i of 2"; npx playwright test --shard=$i/2 --reporter=blob; mkdir -p all-blob-reports; mv blob-report/*.zip all-blob-reports/; done; echo "== job merge-reports"; npx playwright merge-reports --reporter=list ./all-blob-reports',
                         show=['.github/workflows/playwright.yml']),
                   ts=ts({**run_files('ts'), '.github/workflows/playwright.yml': SHARD_NODE},
                         cmd='for i in 1 2; do echo "== job shard $i of 2"; npx playwright test --shard=$i/2 --reporter=blob; mkdir -p all-blob-reports; mv blob-report/*.zip all-blob-reports/; done; echo "== job merge-reports"; npx playwright merge-reports --reporter=list ./all-blob-reports',
                         show=['.github/workflows/playwright.yml']),
                   result='The loop does here, one after another, what the matrix does on GitHub at the same time on separate machines. Playwright Test split the seven tests into four and three, each shard saved a blob report, and merge-reports joined them into one result for the whole run. pytest-split split the tests into two groups. Maven has no shard option, so the Java matrix runs one test package per job with <code>-Dtest</code>, which also overrides the suite file.'),
    'docker': four('The framework inside the official Playwright image',
                   java=jv(run_files('java'), kind='testng',
                           cmd=f'{DOCKER} -v {M2}:/root/.m2 {IMG_JAVA} mvn -o -B -Dstyle.color=never test -Dsuite=testng-smoke.xml',
                           shown_cmd=f'{DOCKER} -v "$HOME/.m2":/root/.m2 {IMG_JAVA} mvn -B test -Dsuite=testng-smoke.xml',
                           show=['pom.xml'], replace=JAVA_NOISE + DOCKER_NOISE),
                   py=py({**run_files('python'), 'requirements.txt': TREE['python']['requirements.txt']}, ini=None,
                         cmd=f'{DOCKER} {PROXY} {IMG_PY} /bin/bash -c "pip install -q -r requirements.txt && pytest -m smoke"',
                         shown_cmd=f'{DOCKER} {IMG_PY} /bin/bash -c "pip install -q -r requirements.txt && pytest -m smoke"',
                         show=['requirements.txt'], replace=DOCKER_NOISE),
                   js=js({**run_files('js'), 'package-lock.json': TREE['js']['package-lock.json']}, config=None,
                         cmd=f'{DOCKER} {PROXY} {IMG_NODE} /bin/bash -c "npm ci --no-audit --no-fund && npx playwright test --grep @smoke"',
                         shown_cmd=f'{DOCKER} {IMG_NODE} /bin/bash -c "npm ci && npx playwright test --grep @smoke"',
                         show=['package.json'], replace=DOCKER_NOISE),
                   ts=ts({**run_files('ts'), 'package-lock.json': TREE['ts']['package-lock.json']},
                         cmd=f'{DOCKER} {PROXY} {IMG_NODE} /bin/bash -c "npm ci --no-audit --no-fund && npx playwright test --grep @smoke"',
                         shown_cmd=f'{DOCKER} {IMG_NODE} /bin/bash -c "npm ci && npx playwright test --grep @smoke"',
                         show=['package.json'], replace=DOCKER_NOISE),
                   result='The smoke tests passed inside the official images, which already hold Chromium, Firefox, WebKit and every system library they need. The image does not hold your packages, so npm ci, pip install or Maven still install them. The image tag v1.63.0 matches the Playwright version in the project. If the two differ, Playwright cannot find its browsers. <code>--network host</code> lets the container reach the shop running on this machine. Against a staging server it is not needed.'),
    'jenkins': four('A Jenkinsfile for each project',
                    java=shown({'Jenkinsfile': JENKINS_JAVA}, 'java', note='Runs on Jenkins, shown here'),
                    py=shown({'Jenkinsfile': JENKINS_PY}, 'py', note='Runs on Jenkins, shown here'),
                    js=shown({'Jenkinsfile': JENKINS_NODE}, 'js', note='Runs on Jenkins, shown here'),
                    ts=shown({'Jenkinsfile': JENKINS_NODE}, 'ts', note='Runs on Jenkins, shown here'),
                    result='Jenkins starts the job inside the same official image, so nothing has to be installed on the Jenkins machine except Docker. credentials() reads a secret stored in Jenkins. The junit step reads the JUnit XML and shows passed and failed tests on the build page, and archiveArtifacts keeps the report.'),
    'gitlab': one('GitLab CI with two parallel jobs', shown({'.gitlab-ci.yml': GITLAB}, 'ts', note='Runs on GitLab, shown here'),
                  result='GitLab starts two copies of the job because of <code>parallel: 2</code>, and gives each one CI_NODE_INDEX and CI_NODE_TOTAL, which fit straight into --shard. The JUnit report appears in the merge request.'),
    'azure': one('Azure Pipelines', shown({'azure-pipelines.yml': AZURE}, 'ts', note='Runs on Azure DevOps, shown here'),
                 result='Azure Pipelines does not set CI, so the step sets it, and the config switches to its CI settings. PublishTestResults shows the JUnit results in the Tests tab, and PublishPipelineArtifact keeps the HTML report.'),
}

DG = {
    'pipe': {'t': 'What happens after git push', 'w': 900, 'h': 230,
             'n': [['push', 20, 85, 120, 56, 'git push', {'c': 0, 'sub': 'or a pull request', 'i': 'A push or a pull request starts the workflow.'}],
                   ['vm', 170, 85, 130, 56, 'fresh machine', {'c': 5, 'sub': 'runner', 'i': 'CI gives the job a clean machine or container every time.'}],
                   ['inst', 330, 20, 140, 56, 'install', {'c': 1, 'sub': 'packages, browser', 'i': 'npm ci, pip install or Maven, then the browser with its system libraries.'}],
                   ['test', 330, 150, 140, 56, 'run tests', {'c': 2, 'sub': 'CI settings', 'i': 'Retries, workers and reporters for CI, with secrets from the CI settings.'}],
                   ['rep', 510, 85, 140, 56, 'keep results', {'c': 3, 'sub': 'reports, traces', 'i': 'Reports and traces are uploaded even when tests fail.'}],
                   ['gate', 690, 85, 170, 56, 'merge allowed?', {'c': 4, 'sub': 'required check', 'i': 'A pull request can only be merged when the check is green.'}]],
             'e': [['push', 'vm'], ['vm', 'inst'], ['inst', 'test'], ['test', 'rep'], ['rep', 'gate']],
             'st': [[['push'], 'A developer pushes code or opens a pull request.'],
                    [['vm', 'push>vm'], 'The CI service starts a fresh machine for the job.'],
                    [['inst', 'vm>inst'], 'It installs the packages and the browser.'],
                    [['test', 'inst>test'], 'It runs the tests with the CI settings and secrets.'],
                    [['rep', 'test>rep'], 'It keeps the reports and traces, pass or fail.'],
                    [['gate', 'rep>gate'], 'The result decides whether the pull request can be merged.']]},
}

PARTS = [
    part('what', '🚦', 'What CI does for your tests', '''
<h3>The caretaker who checks every night</h3>
<p>In a large apartment building everybody is supposed to check the front door when they come home late. Does it close properly? Is the light in the cellar off? For the first week everybody does it. In the second week half of them do. In November the door stands open one night, and in the morning three bicycles are gone. Nobody was careless on purpose. Everybody thought that somebody else had looked.</p>
<p>Then the building hires a caretaker. Every evening at ten they go round with a list. Door, light, heating, lift. They do it on holidays as well, they do it when it rains, and they write down what they found. From then on nobody has to remember anything.</p>
<p>Your tests have the same problem. You have built a good set of them, and on the first day everybody runs them before they send their code. Then somebody is in a hurry. Then somebody changes &ldquo;only one word&rdquo;. A week later signing in is broken, and nobody knows since when. Continuous integration, CI for short, is the caretaker. It is a server that runs your tests every time somebody sends code to the shared project. Nobody has to think of it.</p>
<div class="viz" data-viz="flow" data-k="pipe"></div>
<p>Press Play and follow one change from the left to the right. Somebody types <code>git push</code>. A machine is started that has never seen your project before. It installs everything that is needed, runs the tests and keeps what came out. At the end there is a green tick or a red cross next to the change, and everybody in the team can see it.</p>
<p>The most surprising box is the second one. The machine is brand new every time, and after the run it is thrown away. This sounds like a waste, but it is the best thing about it. On your own laptop there are things that you installed two years ago and have forgotten. Your tests may be living on them without your knowing it. On an empty machine that comes to light at once.</p>
''' + str(table(['', 'On your laptop', 'On CI'], [
    ['the machine', 'yours, with everything already installed', 'a fresh machine for every run'],
    ['the browser', 'installed once', 'installed in every run, or already in a Docker image'],
    ['the settings', 'a local .env file', 'variables and secrets in the CI settings'],
    ['a failure', 'you watch it happen', 'you read the report, the logs and the trace afterwards'],
    ['test.only', 'handy while debugging', 'must fail the run'],
])) + '''
<p>Read the table once from top to bottom, and you have the plan for the whole chapter. Each row is something that you do by hand at home and that has to be written down for the server.</p>
<p>The second half of the name is CD, continuous delivery. It means that a change which has passed all the checks can go on by itself in the direction of the customers. The tests are then no longer only a piece of information. They are the gate.</p>
''' + str(tip('The Playwright documentation sums CI up in three steps: make sure the machine can run browsers, install the packages and browsers, then run the tests. Everything in this chapter is a version of those three steps.', 'tip')) + '''
<p class="key">CI is a server that runs your tests on an empty machine every time somebody sends code. Nobody has to remember it, and nobody can say &ldquo;it works on my computer&rdquo; any more.</p>
''', easy=True, kw=['CI', 'CD', 'continuous integration', 'pipeline', 'pull request', 'runner']),

    part('cimode', '🤖', 'Running the suite the way the pipeline does', '''
<h3>The dress rehearsal</h3>
<p>A school theatre group rehearses in the classroom for weeks. They wear jeans, the king has a ruler as a sword, and if somebody forgets a line, everybody laughs. One evening before the first night they do it differently. Costumes, light, no stopping, no laughing. This is the dress rehearsal. The play is the same, but the rules are stricter, because tomorrow there will be people sitting there.</p>
<p>Your tests should also have two sets of rules. At your desk you want things to go quickly, and you are watching anyway. On the server nobody is watching. There the run has to look after itself and leave enough behind for somebody to understand it the next morning.</p>
<p>The switch between the two is a single word. GitHub Actions and GitLab set the environment variable <code>CI</code> to <code>true</code> on every machine they start. An environment variable is a note that hangs on the wall of the computer and that every program may read. Your settings file reads it and says: &ldquo;Aha, today it&rsquo;s serious.&rdquo; Jenkins and Azure Pipelines don&rsquo;t hang up this note. There you have to do it yourself, and further down you will see where.</p>
''' + str(table(['Setting on CI', 'Why'], [
    ['forbidOnly: true', 'a forgotten test.only stops the run instead of skipping the rest'],
    ['retries: 2', 'a test that fails once and then passes is reported as flaky, not hidden'],
    ['a fixed number of workers', 'CI machines are smaller than laptops. The Playwright docs suggest 1 for the most stable runs, or sharding for speed'],
    ['JUnit XML and HTML reporters', 'the CI server reads the XML, and people read the HTML'],
    ['trace: on-first-retry', 'every retried test leaves a trace to open later'],
])) + '''
<p>Go through the rows one after the other, because each of them answers something that has gone wrong somewhere before.</p>
<p>Retries: on the server a test may try again twice. The point isn&rsquo;t to hide the mistake. A test that fails first and then passes is marked as &ldquo;flaky&rdquo; in the report, which means unreliable. So you find out about it, but the whole team doesn&rsquo;t have to stop because of it.</p>
<p>Workers: your laptop perhaps has ten processor cores, a rented machine often only two to four. If you start as many browsers there as at home, they take the air from each other, and tests fail that have nothing wrong with them. That is why the number is fixed here.</p>
<p>Trace: the recording with all steps is only made when a test is repeated. If everything is green, it costs nothing. If something is red, it is there.</p>
[[cimode]]
<p>The good thing is that you can hold the dress rehearsal at your own desk. In the command you see <code>CI=true</code> at the front, and that is all it takes. The seven tests are the same as before, and they all pass. But now there is a second file lying next to the report, <code>junit.xml</code>. People don&rsquo;t read it. It is a list in a format that practically every CI server understands, and from it the server later draws its numbers.</p>
<p><div class="only-py"><p>In Python the special settings are in the command itself. <code>-n 2</code> spreads the tests over two processes, and <code>--junitxml</code> writes the list for the server.</p></div></p>
<p><div class="only-java"><p>In Java you don&rsquo;t have to do anything for the list. Surefire, the part of Maven that runs the tests, writes one XML file per test class into <code>target/surefire-reports</code> each time.</p></div></p>
<p>There is one mistake that is only dangerous on the server. You are looking for a fault and want to run just this one test, so you write <code>test.only</code> in front of it. The fault is found, you are pleased, and you send your code. The word is still there.</p>
[[forbid]]
<p>Without protection the following would happen now: the server runs one test out of the whole collection, it passes, and there is a green tick. The other tests are silent, and nobody notices it for weeks. With <code>forbidOnly</code> the run stops before it begins and names the file and the line. This is a rude answer, and exactly the right one.</p>
''' + str(tip('pytest and TestNG have no test.only, so there is nothing to forbid. In pytest the closest mistake is leaving <code>-k</code> or a single file in the CI command, so keep the command in the workflow file and review changes to it.', 'pro')) + '''
<p class="key">Let the same tests run with stricter rules on the server: no forgotten test.only, two retries that are reported, few workers, a recording of repeated tests. With CI=true you can try this out at your desk.</p>
''', kw=['CI=true', 'forbidOnly', 'retries', 'workers', 'junit', 'junitxml', 'surefire', 'xdist']),

    part('github', '🐙', 'GitHub Actions, line by line', '''
<h3>A recipe for somebody who has never been in your kitchen</h3>
<p>Imagine that you write a cake recipe for your sister. &ldquo;Make the dough as always, then into the oven.&rdquo; She understands that. Now write it for somebody who enters your kitchen for the first time and who takes every word literally. &ldquo;Go into the kitchen. Take the bowl out of the left cupboard. Turn the oven to 180 degrees.&rdquo; You leave nothing out, because this person doesn&rsquo;t guess.</p>
<p>A workflow is such a recipe. It is a text file in the folder <code>.github/workflows</code>, and it lies in the project right next to your tests. GitHub looks into this folder by itself. If there is a recipe in it, it is cooked.</p>
[[gha]]
<p>Read it in three sections.</p>
<p>First comes the question of when. Under <code>on</code> there are two occasions: somebody sends something to the main branch, or somebody opens a pull request. A pull request is the polite question: &ldquo;I have changed something, may it go in?&rdquo; This is the more important of the two occasions, because at that moment the change isn&rsquo;t in yet.</p>
<p>Then comes the question of where. <code>ubuntu-latest</code> is an empty Linux machine that GitHub lends you. <code>timeout-minutes: 30</code> is the egg timer. If something hangs, the machine isn&rsquo;t on until tomorrow morning.</p>
<p>Then come the steps, and they are what you would do on a new laptop. Fetch the code. Install the language. Install the packages. Install the browser. Run the tests. Take the report with you. Two of them deserve a closer look.</p>
<p>The browser is installed with <code>--with-deps</code>. A browser on Linux needs a few dozen small system libraries for fonts, pictures and sound. On your laptop they have been there for a long time. On the empty machine they are missing, and without this addition the browser doesn&rsquo;t even start. This is a very common reason why somebody&rsquo;s very first run on a server is red.</p>
<p>And the last step has a condition, <code>!cancelled()</code>. Normally a workflow stops at the first step that fails. So if the tests are red, the report wouldn&rsquo;t be taken along at all. But that is precisely the day on which you need it. The condition says: do this in any case, unless somebody has cancelled the run by hand.</p>
''' + str(table(['Line', 'What it does'], [
    ['on: push / pull_request', 'when the workflow runs'],
    ['runs-on: ubuntu-latest', 'a fresh Linux machine from GitHub'],
    ['timeout-minutes: 30', 'stops a job that hangs. Keep it above any global timeout in the test config'],
    ['actions/checkout', 'gets the code of the commit'],
    ['setup-node, setup-python, setup-java', 'installs the language version'],
    ['npm ci, pip install -r, mvn', 'installs the exact package versions from the lock or requirements file'],
    ['playwright install --with-deps chromium', 'downloads Chromium and installs the Linux libraries it needs'],
    ['env: with secrets. and vars.', 'hands settings and passwords to the tests'],
    ['if: ${{ !cancelled() }}', 'uploads the results even when tests failed, which is when you need them most'],
    ['upload-artifact', 'keeps the report as a download on the run page'],
])) + '''
<p>Keep this table next to the file and go through it line by line. After that you will be able to read almost any workflow in the world, for the words are always the same.</p>
''' + str(table(['Trigger', 'Use it for'], [
    ['push to main', 'checking what was merged'],
    ['pull_request', 'checking a change before it is merged'],
    ['schedule with cron', 'a nightly run of the full suite, for example in every browser'],
    ['workflow_dispatch', 'a Run workflow button for runs by hand'],
    ['deployment_status', 'testing a preview or staging deployment once it is ready'],
])) + '''
<p>The occasions can also be mixed. Many teams let the few quick tests run with every pull request and the complete collection in all browsers once a night. The first gives an answer in three minutes, the second one in forty, but nobody is waiting for that.</p>
''' + str(tip('In the repository settings, a branch rule can make this workflow a required check. Then a pull request cannot be merged while its tests are red.', 'pro')) + '''
<p>This tip turns information into a rule. As long as the red cross is only a cross, somebody in a hurry will overlook it on a Friday. If the check is &ldquo;required&rdquo;, the button for merging is grey.</p>
<p class="key">A workflow is a recipe for a machine that knows nothing: when, where, and every step. Install the browser with its system libraries, and take the report along even when the tests are red.</p>
''', kw=['GitHub Actions', 'workflow', 'yaml', 'upload-artifact', 'install --with-deps', 'triggers', 'cron', 'required check']),

    part('secrets', '🔐', 'Secrets and settings per environment', '''
<h3>The key box at the holiday flat</h3>
<p>If you rent out a holiday flat, the guests need two things from you: the address and the code for the key box. You can put the address on the website. The code you send to each guest separately, and you would never print it on the photo of the front door.</p>
<p>With your tests it is just the same. The address of the test server may be seen by anybody in the team. The password may not. GitHub has two drawers for this, and they are on the same page of the settings.</p>
''' + str(table(['Kind', 'In GitHub', 'In the workflow', 'Seen in logs'], [
    ['a setting such as BASE_URL', 'Settings, Secrets and variables, Actions, Variables', '${{ vars.BASE_URL }}', 'yes'],
    ['a password', 'the same page, Secrets', '${{ secrets.ASHA_PASSWORD }}', 'no, GitHub masks it as ***'],
])) + '''
<p><code>vars</code> is the open drawer, <code>secrets</code> is the locked one. Once you have put something into the locked one, you can&rsquo;t read it any more yourself, only replace it. And if a test prints it by mistake, there are three asterisks in the log in its place.</p>
<p>In the recipe both are handed to the tests under <code>env</code>. The tests themselves know nothing about GitHub. They only read the notes on the wall, exactly as they do at your desk from the file <code>.env</code>. For this reason the same code works in both places.</p>
<p>Sooner or later a secret will be wrong. Somebody changes the password of the test person and forgets the drawer. It is worth having seen once what this looks like.</p>
[[secret]]
<p>Look closely at what is red and what isn&rsquo;t. Signing in with the right password fails. The greeting should be &ldquo;Hello, Asha&rdquo;, but nothing is there. The other test, the one with the wrong password, passes, because it brings its own password along. This pattern is like a fingerprint: everything that needs an account is red, everything else is green. If you see it, don&rsquo;t look in the code. Go to the drawer.</p>
<p>It is easy to look in the wrong place here. The message talks about a greeting that is missing. A beginner looks for a mistake in the greeting for an hour. So get into the habit of asking the first question like this: what do the red tests have in common?</p>
''' + str(tip('Secrets are not given to workflows that run for pull requests from forks, so a fork cannot read your passwords. Tests that need them are skipped or fail there, which is expected.', 'warn')) + '''
<p>The tip explains something that seems unfair at first. If a stranger copies your public project and sends you a suggestion, the tests run without the passwords. If it were different, the stranger could write a &ldquo;test&rdquo; that sends your passwords home. So these runs are allowed to be incomplete.</p>
<p class="key">Addresses go into the open drawer, passwords into the locked one, and nothing of either is in the code. If only the tests with an account are red, look at the secret first.</p>
''', kw=['secrets', 'variables', 'vars', 'environment', 'BASE_URL', 'masked', 'credentials']),

    part('shards', '🧩', 'Shards with a matrix, and one merged report', '''
<h3>Four people read one book</h3>
<p>A publisher gets a manuscript with 400 pages on Thursday, and on Friday it has to be proofread. One person can&rsquo;t do that. Four can, if each of them takes a hundred pages. But afterwards somebody has to sit down and put the four lists of mistakes together into one. Otherwise the author gets four letters and has to sort them out.</p>
<p>As long as your collection of tests takes three minutes, you don&rsquo;t need any of this. If it has grown to forty, nobody waits for the answer any more. More workers on the same machine only help up to a point, because the machine has only so many processor cores. So you take more machines. Each one gets a share, and such a share is called a shard.</p>
[[matrix]]
<p>The word <code>matrix</code> in the recipe means: cook this recipe several times and put in a different number each time. The first machine is told &ldquo;you are part 1 of 2&rdquo;, the second &ldquo;you are part 2 of 2&rdquo;. They don&rsquo;t talk to each other and don&rsquo;t need to. They all divide the list of tests in the same way and then take only their own part.</p>
<p>In the output you can see it: seven tests, four on the first machine and three on the second. Together they are seven, none is missing and none is run twice.</p>
<p><div class="only-js only-ts"><p>Each machine writes a <code>blob</code> report. That is a box with raw results which nobody reads directly. The last job waits until all of them are finished, fetches the boxes and makes one report from them with <code>merge-reports</code>. This is the person who puts the four lists together.</p></div></p>
<p><div class="only-py"><p>In Python the package <code>pytest-split</code> divides the list. When it has never seen how long your tests take, it shares them out evenly by number. If you let it save the times once with <code>--store-durations</code>, it shares them out by time, and then no machine is finished long before the other.</p></div></p>
<p><div class="only-java"><p>Maven has no switch for this. So here each machine gets one folder of tests by name. You have to do the sharing out yourself, and from time to time look whether one machine has become much slower than the others.</p></div></p>
''' + str(table(['', 'Playwright Test', 'pytest', 'Maven with TestNG'], [
    ['split the suite', '--shard=1/2', '--splits 2 --group 1 (pytest-split)', 'one package or suite per job'],
    ['balance', 'by test count, with fullyParallel', 'by stored durations with --store-durations', 'by hand'],
    ['one report', 'blob reports, then merge-reports', 'one JUnit file per job', 'one Surefire folder per job'],
])) + '''
''' + str(tip('fail-fast: false keeps the other shards running when one fails, so you see every failure in one run. The merge job uses if: !cancelled() for the same reason.', 'tip')) + '''
<p><code>fail-fast: false</code> is a small line with a big effect. Without it GitHub stops all the machines as soon as one is red. You repair that mistake, send it off again, and only then learn that there was a second one on the other machine. With this line you learn about both in one go.</p>
<p>Don&rsquo;t split too finely. Every machine first has to fetch the code and install everything, and that takes perhaps a minute and a half. If the tests themselves only take two minutes after that, a further split saves almost nothing and costs you a machine.</p>
<p class="key">Shards distribute the tests over several machines, and a last job puts the results together. Let every machine finish, even if one is red, so that you see all the mistakes at once.</p>
''', kw=['matrix', 'shard', 'blob', 'merge-reports', 'pytest-split', 'fail-fast', 'parallel jobs']),

    part('docker', '🐳', 'The official Docker images', '''
<h3>The packed suitcase</h3>
<p>Some people travel for work every week. They don&rsquo;t pack a new suitcase each time. There is one standing ready in the cupboard, with a toothbrush, a charger and two shirts, always the same. They only put the papers for this week on top.</p>
<p>A Docker image is such a suitcase for computers. It holds a small Linux system with everything that somebody has put in once. Microsoft packs one for Playwright: all three browsers are in it, together with all the small libraries that you would otherwise have to install every time.</p>
''' + str(table(['Language', 'Image'], [
    ['JavaScript and TypeScript', 'mcr.microsoft.com/playwright:v1.63.0-noble'],
    ['Python', 'mcr.microsoft.com/playwright/python:v1.63.0-noble'],
    ['Java', 'mcr.microsoft.com/playwright/java:v1.63.0-noble'],
    ['.NET', 'mcr.microsoft.com/playwright/dotnet:v1.63.0-noble'],
])) + '''
<p>The image is started, and what then runs is called a container. You put your project in, the tests run, the container is thrown away. The next time you start from the same suitcase again.</p>
[[docker]]
<p>In the output you will notice that packages are still being installed, or that they are named in the command. This is right. The browsers are in the suitcase, but not your own packages. Those are the papers for this week.</p>
<p>Now to the mistake that almost everybody makes once. On the suitcase there is a label, <code>v1.63.0</code>. It has to be the same number as in your project. Every version of Playwright looks for browsers with a quite particular build number. If you update Playwright in the project to a newer version and forget the label, it stands in front of the suitcase and says that it can&rsquo;t find its browser. The browser is there, but it is last month&rsquo;s one. So change both numbers in the same commit.</p>
''' + str(table(['Flag', 'Why the Playwright docs recommend it'], [
    ['--ipc=host', 'without it Chromium can run out of memory and crash'],
    ['--init', 'avoids special treatment of the process with id 1, a common cause of leftover processes'],
    ['a fixed tag such as v1.63.0-noble', 'the image must match the Playwright version in the project. noble means Ubuntu 24.04'],
    ['--user pwuser with a seccomp profile', 'only when the tests visit sites you do not trust'],
])) + '''
<p>You don&rsquo;t have to understand the flags in order to use them. <code>--ipc=host</code> gives the browser enough shared memory, because in a container it is very little to begin with. <code>--init</code> clears away programs that have been left behind.</p>
<p>There is a second advantage, and for picture comparisons it is the main one. Letters look slightly different on every system. If you take your reference pictures on a Mac and compare them on Linux, every page is &ldquo;different&rdquo;. If both happen in the same image, a difference is a real difference.</p>
''' + str(tip('In GitHub Actions, the same image goes under <code>container: image:</code> in the job, with <code>options: --user 1001</code>, and the browser install step is left out.', 'pro')) + '''
<p class="key">The official image already holds the browsers and their libraries, but not your packages. The version in the label and the version in the project must be the same number.</p>
''', kw=['docker', 'image', 'container', 'ipc=host', 'init', 'noble', 'mcr.microsoft.com']),

    part('others', '🏭', 'Jenkins, GitLab and Azure DevOps', '''
<h3>The rental car with the light switch on the other side</h3>
<p>You get into a rental car in another country. The light switch is on the left instead of on the right, and the handbrake is a button. After five minutes you are driving. You didn&rsquo;t have to learn to drive again, only to look for a few levers.</p>
<p>In many companies there is no GitHub Actions but Jenkins, GitLab or Azure DevOps. The recipe stays the same: fetch the code, install, test, keep the report. Only the levers have different names.</p>
[[jenkins]]
<p>Jenkins runs on a machine that the company looks after itself. That is why it starts the job in the official image straight away. Then nothing apart from Docker needs to be installed on this machine. Look for the old acquaintances: <code>credentials()</code> is the locked drawer. The block <code>post</code> with <code>always</code> is the condition that takes the report along even if the tests are red. The line <code>junit</code> reads the XML list and draws a curve from it over the last builds.</p>
[[gitlab]]
<p>In GitLab the splitting is particularly short. <code>parallel: 2</code> starts two machines, and GitLab itself hangs up the notes that say which one is which.</p>
[[azure]]
<p>In Azure you see the line <code>CI: 'true'</code>. Here is the note that Azure doesn&rsquo;t hang up by itself. If you forget it, there is no error message. The tests simply run with the gentle rules from your desk: no retries, no XML list, and a forgotten <code>test.only</code> slips through. Mistakes that don&rsquo;t make a noise are the unpleasant ones.</p>
''' + str(table(['CI service', 'File', 'Sets CI=true', 'Secrets'], [
    ['GitHub Actions', '.github/workflows/*.yml', 'yes', 'secrets.NAME'],
    ['GitLab CI', '.gitlab-ci.yml', 'yes', 'CI/CD variables, marked masked'],
    ['Jenkins', 'Jenkinsfile', 'no, set it yourself', "credentials('id')"],
    ['Azure Pipelines', 'azure-pipelines.yml', 'no, set it yourself', 'secret pipeline variables, $(NAME)'],
])) + '''
<p>If you change your company one day, take this table with you. Four columns, and you know where the levers are.</p>
<p class="key">Every CI service follows the same recipe with different names. Jenkins and Azure don&rsquo;t set CI by themselves, so do it in the file.</p>
''', kw=['Jenkins', 'Jenkinsfile', 'GitLab', 'Azure DevOps', 'Azure Pipelines', 'CircleCI', 'Bitbucket']),

    part('red', '🧯', 'When the pipeline goes red', '''
<h3>The light on the dashboard</h3>
<p>An orange light comes on in the car. There are three kinds of people. The first ones stick a plaster over it. The second ones turn the engine off and on again and are happy if it goes out. The third ones look in the manual to see which light it is.</p>
<p>A red run is such a light. The plaster is called <code>skip</code>. Switching off and on again is called &ldquo;run the job again&rdquo;. Both make it go out. Neither has found anything.</p>
''' + str(table(['Step', 'Playwright Test', 'pytest', 'Java'], [
    ['1. read the failure in the job log', 'the list reporter output', 'the short summary at the end', 'the Surefire summary'],
    ['2. download the artifact', 'playwright-report', 'test-results', 'target/surefire-reports and traces'],
    ['3. open the trace', 'npx playwright show-report, then the trace', 'playwright show-trace trace.zip', 'mvn exec:java with show-trace'],
    ['4. run only the failures again', 'npx playwright test --last-failed', 'pytest --lf', 'mvn test -Dtest=CheckoutTest'],
])) + '''
<p>Go in this order, because each step is a little more expensive than the one before.</p>
<p>First read the message in the log. Often that is enough: an address that can&rsquo;t be reached, a package that is missing, an expected price that is no longer right. If not, fetch the packed results. There is the picture from the moment of the failure. Very often you see on it what nobody has thought of, for example a cookie notice across the button. If that isn&rsquo;t enough either, open the trace. In it you can walk through the test step by step as if you had been there. Only then run it again, and only the tests that were red.</p>
<p>While doing so ask yourself which of three things is the case. Is the app broken? Then the test has done its job, and you report the bug. Is the test out of date? Then the shop has changed on purpose, and you change the test. Or was it the surroundings, a server that was asleep or a secret that has expired? Then neither of the two needs to be touched.</p>
''' + str(tip('Never fix a red pipeline by adding a skip or a longer sleep. Find out whether the app or the test is wrong. The trace from the debugging chapter shows the page at every step of the failed run.', 'warn')) + '''
''' + str(tip('A test marked flaky in the report passed on a retry. Treat it as a bug to fix this week, not as a pass.', 'pro')) + '''
<p>An unreliable test is worse than none, and there is a simple reason for that. If the light comes on every third day for nothing, everybody in the team learns that it means nothing. On the day on which it means something, nobody looks.</p>
<h3>A second example: the weaving house of Luang Prabang</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Mekong in Laos, near Luang Prabang, there is a workshop where silk is woven. Visitors can book a course: two hours, half a day, or three days with dyeing. Noy looks after the page for it. Her brother Khamla built it, and he has written eleven tests that he always runs before he changes anything. Always, he says.</p>
<p>In October the first message comes from a guest. She has booked half a day and paid for three. Noy looks it up. Khamla had changed the prices on Tuesday evening, just the prices, and hadn&rsquo;t run the tests, because it was only the prices.</p>
<p>He isn&rsquo;t proud of it. On Saturday he writes a workflow. The first run is red after nineteen seconds: the browser doesn&rsquo;t start. He has forgotten <code>--with-deps</code>. The second one is red as well. Nine tests are green, two are red, and both have to do with signing in. He looks for a mistake in the sign in page for a while. Then he puts the red tests next to each other and sees what they have in common. The password for the test guest is only on his own laptop. He puts it into the locked drawer. The third run is green.</p>
<p>On Monday he shows Noy the tick. &ldquo;And if it&rsquo;s red?&rdquo; she asks. &ldquo;Then I can&rsquo;t put it on the page.&rdquo; &ldquo;Not even if you&rsquo;re in a hurry?&rdquo; He makes the check a required one while she is standing next to him.</p>
<p>In December there is a red cross again, on a Friday, half an hour before a festival. A test with the calendar has failed. Khamla&rsquo;s hand is already on the button for running it again. Then he opens the report after all. In the picture you can see the calendar, and the month in it is empty. The new library starts the week on Sunday, and the last days of December have slipped out of sight. The guests who wanted to book for New Year would have seen an empty page.</p>
<p>He has written a sentence on the wall above his desk. It doesn&rsquo;t say &ldquo;Run the tests&rdquo;. He doesn&rsquo;t need that any more. It says: &ldquo;First look, then press.&rdquo;</p>
<h3>A wrong belief: red is bad and green is good</h3>
<p>A team that has never had a red run in three months is not automatically a good team. Perhaps its tests check nothing. Perhaps somebody has left a <code>-k smoke</code> in the command, and eighty tests have been silent since summer. So look not only at the colour but also at the number. If there were 84 tests yesterday and there are 12 today, something is wrong, even though the tick is green. And a red cross in a pull request is no disgrace. The mistake was found before anybody else saw it. That is what the whole thing was built for.</p>
<h3>What you should take with you</h3>
<p>A server runs your tests with every change, on an empty machine and with stricter rules than at your desk. The recipe for it is a file in the project. Passwords come from the locked drawer. If it takes too long, you share it out over several machines, and if the browsers are supposed to be ready, you take the official image with the right number. The names differ from service to service, the steps don&rsquo;t. And if it turns red, you read first and press afterwards.</p>
<p>Something for today: run the tests of a project once with <code>CI=true</code> at the front, in Python with <code>-n 2</code> and <code>--junitxml</code>. Then look at which files are new in the folder. Those are exactly the things that a server would take along.</p>
<p class="key">Look at the colour and at the number of tests. If a run is red, find out whether the app, the test or the surroundings are to blame, before you press anything.</p>
''', kw=['failure', 'artifact', 'trace', 'last-failed', 'flaky', 'rerun']),
]

INFO = {'title': 'A pipeline in four ideas', 'panels': [
    panel([['e', '🚀'], ['t', 'git push', {'b': 1}]], 'Every push', 'Tests run by themselves.', 'Nobody has to remember.'),
    panel([['e', '🖥️'], ['t', 'fresh', {'b': 1}]], 'Fresh machine', 'Install everything each time.', 'Or use the Docker image.'),
    panel([['e', '🔐'], ['t', 'secrets', {'b': 1}]], 'Secrets', 'From the CI settings.', 'Masked in the logs.'),
    panel([['e', '📦'], ['t', 'artifacts', {'b': 1}]], 'Evidence', 'Reports kept, pass or fail.', 'Traces explain failures.')],
    'remember': 'CI runs the same three steps everywhere: a machine that can run browsers, the packages and browsers installed, then the tests with CI settings and secrets.'}

REAL = [
    ['🛒', 'A sale day saved', 'A developer changes the cart total for a festival discount. The checkout test fails on the pull request with ₹698 expected and ₹0 shown. The bug never reaches customers.'],
    ['⏱️', 'Forty minutes to twelve', 'A suite of 600 tests takes forty minutes on one CI machine. A matrix of four shards brings each pull request check down to about twelve minutes, and one merged report still shows the whole run.'],
    ['🔑', 'The password that expired', 'Every sign in test fails on Monday morning. The trace shows the error message for a wrong password. The staging password had been changed, and updating one CI secret fixes the whole suite.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter runs the framework the way a CI pipeline does: CI settings, GitHub Actions files, secrets, shards with a merged report, the official Docker images, and Jenkins, GitLab and Azure DevOps.',
        'यह अध्याय framework को वैसे चलाता है जैसे CI pipeline चलाती है: CI settings, GitHub Actions files, secrets, merged report के साथ shards, official Docker images, और Jenkins, GitLab और Azure DevOps।',
        'ಈ ಅಧ್ಯಾಯ framework ಅನ್ನು CI pipeline ನಡೆಸುವಂತೆ ನಡೆಸುತ್ತದೆ: CI settings, GitHub Actions files, secrets, merged report ಜೊತೆ shards, official Docker images, ಮತ್ತು Jenkins, GitLab, Azure DevOps.',
        'ଏହି ଅଧ୍ୟାୟ framework କୁ CI pipeline ପରି ଚଳାଏ: CI settings, GitHub Actions files, secrets, merged report ସହ shards, official Docker images, ଏବଂ Jenkins, GitLab ଓ Azure DevOps।',
        'يشغّل هذا الفصل الإطار كما يشغّله خط CI: إعدادات CI، وملفات GitHub Actions، والأسرار، والتقسيم مع تقرير مدمج، وصور Docker الرسمية، وJenkins وGitLab وAzure DevOps.',
        'Dieses Kapitel führt das Framework so aus wie eine CI-Pipeline: CI-Einstellungen, GitHub-Actions-Dateien, Secrets, Shards mit einem zusammengeführten Bericht, die offiziellen Docker-Images sowie Jenkins, GitLab und Azure DevOps.'),
    say('what', 'What CI does', 'CI runs your tests on a fresh machine every time someone pushes code or opens a pull request. A broken change is caught before it is merged.',
        'CI हर बार किसी के code push करने या pull request खोलने पर एक नई machine पर आपके tests चलाता है। टूटा हुआ बदलाव merge से पहले पकड़ा जाता है।',
        'ಯಾರಾದರೂ code push ಮಾಡಿದಾಗ ಅಥವಾ pull request ತೆರೆದಾಗ CI ಹೊಸ machine ನಲ್ಲಿ ನಿಮ್ಮ tests ನಡೆಸುತ್ತದೆ. ಮುರಿದ ಬದಲಾವಣೆ merge ಮೊದಲು ಸಿಗುತ್ತದೆ.',
        'କେହି code push କଲେ ବା pull request ଖୋଲିଲେ CI ନୂଆ machine ରେ ଆପଣଙ୍କ tests ଚଳାଏ। ଭଙ୍ଗା ପରିବର୍ତ୍ତନ merge ପୂର୍ବରୁ ଧରାପଡେ।',
        'يشغّل CI اختباراتك على جهاز جديد في كل مرة يدفع فيها أحد كودًا أو يفتح طلب دمج. فيُكتشف التغيير المعطوب قبل دمجه.',
        'CI führt deine Tests auf einer frischen Maschine aus, sobald jemand Code pusht oder einen Pull Request öffnet. Eine fehlerhafte Änderung wird vor dem Mergen entdeckt.'),
    say('cimode', 'CI settings', 'Most CI services set CI to true. The config reads it and turns on forbidOnly, retries, a fixed number of workers and JUnit XML reports.',
        'ज़्यादातर CI services CI को true करती हैं। Config इसे पढ़कर forbidOnly, retries, तय workers और JUnit XML reports चालू करता है।',
        'ಹೆಚ್ಚಿನ CI services CI ಅನ್ನು true ಮಾಡುತ್ತವೆ. Config ಅದನ್ನು ಓದಿ forbidOnly, retries, ನಿಗದಿತ workers ಮತ್ತು JUnit XML reports ಆನ್ ಮಾಡುತ್ತದೆ.',
        'ଅଧିକାଂଶ CI services CI କୁ true କରନ୍ତି। Config ଏହାକୁ ପଢି forbidOnly, retries, ନିର୍ଦ୍ଦିଷ୍ଟ workers ଓ JUnit XML reports ଚାଲୁ କରେ।',
        'تضبط معظم خدمات CI المتغير CI على true. ويقرؤه الإعداد فيفعّل forbidOnly وإعادة المحاولة وعددًا ثابتًا من العمال وتقارير JUnit XML.',
        'Die meisten CI-Dienste setzen CI auf true. Die Konfiguration liest das und schaltet forbidOnly, Wiederholungen, eine feste Zahl von Workern und JUnit-XML-Berichte ein.'),
    say('github', 'GitHub Actions', 'A workflow file in .github/workflows gets the code, installs the language, the packages and the browser, runs the tests, and uploads the report even when tests fail.',
        '.github/workflows की workflow file code लेती है, language, packages और browser install करती है, tests चलाती है, और tests fail होने पर भी report upload करती है।',
        '.github/workflows ನ workflow file code ಪಡೆಯುತ್ತದೆ, language, packages, browser install ಮಾಡುತ್ತದೆ, tests ನಡೆಸುತ್ತದೆ, tests fail ಆದರೂ report upload ಮಾಡುತ್ತದೆ.',
        '.github/workflows ର workflow file code ଆଣେ, language, packages ଓ browser install କରେ, tests ଚଳାଏ, ଏବଂ tests fail ହେଲେ ମଧ୍ୟ report upload କରେ।',
        'ملف سير العمل في ‎.github/workflows يجلب الكود، ويثبّت اللغة والحزم والمتصفح، ويشغّل الاختبارات، ويرفع التقرير حتى عند فشلها.',
        'Eine Workflow-Datei in .github/workflows holt den Code, installiert Sprache, Pakete und Browser, führt die Tests aus und lädt den Bericht auch bei Fehlern hoch.'),
    say('secrets', 'Secrets', 'Settings and passwords live in the CI settings and reach the tests as environment variables. A wrong or missing secret makes the sign in tests fail, and the fix is in the settings.',
        'Settings और passwords CI settings में रहते हैं और environment variables के रूप में tests तक पहुँचते हैं। गलत या गायब secret से sign in tests fail होते हैं, और सुधार settings में होता है।',
        'Settings ಮತ್ತು passwords CI settings ನಲ್ಲಿ ಇರುತ್ತವೆ, environment variables ಆಗಿ tests ಗೆ ತಲುಪುತ್ತವೆ. ತಪ್ಪು ಅಥವಾ ಇಲ್ಲದ secret ನಿಂದ sign in tests fail ಆಗುತ್ತವೆ, ಸರಿಪಡಿಸುವುದು settings ನಲ್ಲಿ.',
        'Settings ଓ passwords CI settings ରେ ରହେ ଏବଂ environment variables ଭାବେ tests ପାଖରେ ପହଞ୍ଚେ। ଭୁଲ ବା ନଥିବା secret ରେ sign in tests fail ହୁଏ, ଏବଂ ସମାଧାନ settings ରେ।',
        'تعيش الإعدادات وكلمات المرور في إعدادات CI وتصل إلى الاختبارات كمتغيرات بيئة. والسر الخاطئ أو المفقود يُفشل اختبارات تسجيل الدخول، وإصلاحه في الإعدادات.',
        'Einstellungen und Passwörter liegen in den CI-Einstellungen und erreichen die Tests als Umgebungsvariablen. Ein falsches oder fehlendes Secret lässt die Anmeldetests scheitern, und die Lösung liegt in den Einstellungen.'),
    say('shards', 'Shards', 'A matrix starts the same job several times, each with its own shard. Playwright Test saves a blob report per shard and merges them into one report at the end.',
        'Matrix एक ही job को कई बार चलाता है, हर बार अपने shard के साथ। Playwright Test हर shard का blob report बचाता है और आख़िर में उन्हें एक report में जोड़ता है।',
        'Matrix ಒಂದೇ job ಅನ್ನು ಹಲವು ಬಾರಿ ಆರಂಭಿಸುತ್ತದೆ, ಪ್ರತಿಯೊಂದಕ್ಕೂ ತನ್ನ shard. Playwright Test ಪ್ರತಿ shard ಗೆ blob report ಉಳಿಸಿ ಕೊನೆಯಲ್ಲಿ ಒಂದು report ಆಗಿ ಸೇರಿಸುತ್ತದೆ.',
        'Matrix ସେହି job କୁ ଅନେକ ଥର ଆରମ୍ଭ କରେ, ପ୍ରତ୍ୟେକର ନିଜ shard ସହ। Playwright Test ପ୍ରତି shard ର blob report ସଞ୍ଚୟ କରି ଶେଷରେ ଗୋଟିଏ report ରେ ଯୋଡେ।',
        'تبدأ المصفوفة المهمة نفسها عدة مرات، لكل نسخة جزؤها. ويحفظ Playwright Test تقرير blob لكل جزء ثم يدمجها في تقرير واحد في النهاية.',
        'Eine Matrix startet denselben Job mehrmals, jeden mit seinem eigenen Shard. Playwright Test speichert pro Shard einen Blob-Bericht und führt sie am Ende zu einem Bericht zusammen.'),
    say('docker', 'Docker', 'The official Playwright images already hold the browsers and their system libraries. Use the tag that matches your Playwright version, and run with ipc host and init.',
        'Official Playwright images में browsers और उनकी system libraries पहले से होती हैं। अपने Playwright version वाला tag इस्तेमाल करें, और ipc host और init के साथ चलाएँ।',
        'Official Playwright images ನಲ್ಲಿ browsers ಮತ್ತು system libraries ಮೊದಲೇ ಇವೆ. ನಿಮ್ಮ Playwright version ಗೆ ಹೊಂದುವ tag ಬಳಸಿ, ipc host ಮತ್ತು init ಜೊತೆ ನಡೆಸಿ.',
        'Official Playwright images ରେ browsers ଓ system libraries ଆଗରୁ ଅଛି। ଆପଣଙ୍କ Playwright version ସହ ମେଳ ଖାଉଥିବା tag ବ୍ୟବହାର କରନ୍ତୁ, ଏବଂ ipc host ଓ init ସହ ଚଳାନ୍ତୁ।',
        'تحتوي صور Playwright الرسمية على المتصفحات ومكتباتها مسبقًا. استخدم الوسم المطابق لإصدار Playwright لديك، وشغّلها مع ipc host وinit.',
        'Die offiziellen Playwright-Images enthalten die Browser und ihre Systembibliotheken bereits. Nimm das Tag, das zu deiner Playwright-Version passt, und starte mit ipc host und init.'),
    say('others', 'Other CI services', 'Jenkins, GitLab and Azure DevOps run the same steps from their own files. Jenkins and Azure do not set CI, so their files set it.',
        'Jenkins, GitLab और Azure DevOps अपनी files से वही steps चलाते हैं। Jenkins और Azure CI set नहीं करते, इसलिए उनकी files इसे set करती हैं।',
        'Jenkins, GitLab ಮತ್ತು Azure DevOps ತಮ್ಮ files ನಿಂದ ಅದೇ steps ನಡೆಸುತ್ತವೆ. Jenkins ಮತ್ತು Azure CI set ಮಾಡುವುದಿಲ್ಲ, ಆದ್ದರಿಂದ ಅವರ files ಅದನ್ನು set ಮಾಡುತ್ತವೆ.',
        'Jenkins, GitLab ଓ Azure DevOps ନିଜ files ରୁ ସେହି steps ଚଳାନ୍ତି। Jenkins ଓ Azure CI set କରନ୍ତି ନାହିଁ, ତେଣୁ ସେମାନଙ୍କ files ଏହାକୁ set କରେ।',
        'تشغّل Jenkins وGitLab وAzure DevOps الخطوات نفسها من ملفاتها. ولا تضبط Jenkins وAzure المتغير CI، لذا تضبطه ملفاتها.',
        'Jenkins, GitLab und Azure DevOps führen dieselben Schritte aus eigenen Dateien aus. Jenkins und Azure setzen CI nicht, also setzen ihre Dateien es.'),
    say('red', 'A red pipeline', 'Read the failure in the log, download the report, open the trace, then run only the failed tests again. Never hide a failure with a skip or a longer sleep.',
        'Log में failure पढ़ें, report download करें, trace खोलें, फिर सिर्फ fail हुए tests दोबारा चलाएँ। Failure को skip या लंबे sleep से कभी न छिपाएँ।',
        'Log ನಲ್ಲಿ failure ಓದಿ, report download ಮಾಡಿ, trace ತೆರೆಯಿರಿ, ನಂತರ fail ಆದ tests ಮಾತ್ರ ಮತ್ತೆ ನಡೆಸಿ. Failure ಅನ್ನು skip ಅಥವಾ ಉದ್ದ sleep ನಿಂದ ಮರೆಮಾಡಬೇಡಿ.',
        'Log ରେ failure ପଢନ୍ତୁ, report download କରନ୍ତୁ, trace ଖୋଲନ୍ତୁ, ତାପରେ କେବଳ fail ହୋଇଥିବା tests ପୁଣି ଚଳାନ୍ତୁ। Failure କୁ skip ବା ଲମ୍ବା sleep ରେ କେବେ ଲୁଚାନ୍ତୁ ନାହିଁ।',
        'اقرأ الفشل في السجل، ونزّل التقرير، وافتح الأثر، ثم أعد تشغيل الاختبارات الفاشلة فقط. ولا تُخفِ الفشل أبدًا بتخطٍّ أو انتظار أطول.',
        'Lies den Fehler im Log, lade den Bericht herunter, öffne den Trace und führe dann nur die fehlgeschlagenen Tests erneut aus. Verstecke einen Fehler nie mit einem Skip oder einem längeren Sleep.'),
    say('practice', 'Playground labs', 'In the labs you make two tests safe for CI: one without a fixed wait, and one that takes the shop address from the config instead of the code.',
        'Labs में आप दो tests को CI के लिए सुरक्षित बनाते हैं: एक बिना fixed wait के, और एक जो shop address code की जगह config से लेता है।',
        'Labs ನಲ್ಲಿ ಎರಡು tests ಅನ್ನು CI ಗೆ ಸುರಕ್ಷಿತ ಮಾಡುತ್ತೀರಿ: ಒಂದು fixed wait ಇಲ್ಲದೆ, ಇನ್ನೊಂದು shop address ಅನ್ನು code ಬದಲು config ನಿಂದ ಪಡೆಯುತ್ತದೆ.',
        'Labs ରେ ଆପଣ ଦୁଇଟି tests କୁ CI ପାଇଁ ସୁରକ୍ଷିତ କରନ୍ତି: ଗୋଟିଏ fixed wait ବିନା, ଏବଂ ଗୋଟିଏ ଯାହା shop address code ବଦଳରେ config ରୁ ନିଏ।',
        'في المختبرات تجعل اختبارين آمنين لـ CI: أحدهما بلا انتظار ثابت، والآخر يأخذ عنوان المتجر من الإعداد بدل الكود.',
        'In den Labs machst du zwei Tests CI-sicher: einen ohne feste Wartezeit und einen, der die Shop-Adresse aus der Konfiguration statt aus dem Code nimmt.'),
]

QUIZ = [
    quiz(1, 'What does continuous integration do with your tests?', ['deletes them', 'runs them on every push and pull request', 'writes them', 'runs them once a year'], 1,
         'Every change.', 'A CI server runs the suite for every push and pull request, so problems are caught before merging.'),
    quiz(1, 'Which command installs Chromium together with the Linux libraries it needs?', ['npm install chromium', 'npx playwright install --with-deps chromium', 'apt install chrome', 'npx playwright test --deps'], 1,
         'with deps.', '--with-deps also installs the system packages the browser needs on Linux.'),
    quiz(1, 'Where should the staging password for CI live?', ['in the workflow file', 'in the CI secrets', 'in users.ts', 'in the README'], 1,
         'Not in Git.', 'Secrets live in the CI settings and reach the job as environment variables.'),
    quiz(1, 'Why does the upload step use if: !cancelled()?', ['to save space', 'so results are kept even when tests failed', 'to skip uploads', 'it is required syntax'], 1,
         'Failures need evidence.', 'Without it, a failed test step would skip the upload, and the report you need would be lost.'),
    quiz(2, 'What happens to a test.only when CI is true in the framework config?', ['it runs alone', 'the run fails because forbidOnly is on', 'it is ignored', 'it is retried'], 1,
         'forbidOnly.', 'forbidOnly makes Playwright stop the run when any test.only is found.'),
    quiz(2, 'Which CI services set CI=true by themselves?', ['Jenkins and Azure Pipelines', 'GitHub Actions and GitLab', 'none', 'only Jenkins'], 1,
         'Two of them do.', 'GitHub Actions and GitLab set it. In Jenkins and Azure Pipelines the pipeline file sets it.'),
    quiz(2, 'What does --ipc=host prevent in the Playwright Docker image?', ['slow downloads', 'Chromium running out of memory and crashing', 'wrong time zones', 'missing fonts'], 1,
         'Shared memory.', 'The Playwright docs recommend it because Chromium can run out of memory without it.'),
    quiz(2, 'What happens when the Docker image tag does not match the Playwright version in the project?', ['nothing', 'Playwright cannot find its browsers', 'tests run twice', 'the image updates itself'], 1,
         'Versions must match.', 'Each Playwright version expects its own browser builds, which the matching image holds.'),
    quiz(2, 'How does pytest split a suite across two CI jobs in this chapter?', ['--shard=1/2', 'pytest-split with --splits 2 --group 1', '-n 2', '-m smoke'], 1,
         'A plugin.', 'pytest-split adds --splits and --group. -n 2 only uses two processes on one machine.'),
    quiz(3, 'Why does the merge-reports job need blob reports instead of HTML reports?', ['blob is smaller to type', 'blob reports hold the raw results that can be merged into one report', 'HTML cannot be uploaded', 'GitHub needs blob'], 1,
         'Merging needs raw data.', 'Each shard writes a blob report, and merge-reports builds one HTML report from all of them.'),
    quiz(3, 'Which Surefire option overrides the TestNG suite file to run one package?', ['-Dsuite', '-Dtest', '-Dgroups', '-Dparallel'], 1,
         'test wins.', '-Dtest picks the test classes, and Surefire then ignores the suite file.'),
    quiz(3, 'Why do the Playwright docs not recommend caching browsers in CI?', ['it is not allowed', 'restoring the cache takes about as long as downloading, and system libraries cannot be cached', 'browsers change every day', 'caches are unsafe'], 1,
         'No time saved.', 'Restoring takes about as long as the download, and the Linux libraries still need installing.'),
]

CALC = [
    calc(1, 'A suite takes 40 minutes on one CI machine. With 4 equal shards, about how many minutes does each shard take?', 10, '40 / 4', ['40 / 4 = 10 minutes']),
    calc(1, 'The matrix has shardIndex [1, 2, 3] and shardTotal [3]. How many test jobs start?', 3, '3 × 1', ['3 values × 1 value = 3 jobs']),
    calc(2, 'The framework has 7 tests and the run used 2 shards. Shard 1 ran 4 tests. How many did shard 2 run?', 3, '7 - 4', ['7 - 4 = 3']),
    calc(2, 'A test fails twice, then passes on the last retry with retries: 2. How many times did it run?', 3, '1 + 2', ['first run + 2 retries = 3']),
    calc(2, 'A team has 30 pull requests a week and each check takes 12 minutes. How many CI minutes a week is that?', 360, '30 × 12', ['30 × 12 = 360']),
    calc(3, 'The Java matrix has the features smoke, products and cart, in 2 browsers. How many jobs start?', 6, '3 × 2', ['3 features × 2 browsers = 6 jobs']),
    calc(3, 'Shards take 9, 11, 10 and 14 minutes, then the merge job takes 2. How many minutes until the merged report is ready?', 16, 'slowest shard + merge', ['the shards run at the same time, so the slowest one decides: 14', '14 + 2 = 16']),
    calc(3, 'An artifact is kept 14 days and one run makes 25 MB. With 20 runs a day, how many MB are stored at most?', 7000, '25 × 20 × 14', ['25 × 20 = 500 MB a day', '500 × 14 = 7000 MB']),
]

LABS = [
    {'id': 'nowait', 'title': 'Take out the fixed wait', 'name': 'search finds the lamp',
     'task': 'This test waits three seconds before it checks, which slows CI and still fails on a busy machine. On <code>/products</code>, search for <code>lamp</code> and check that exactly <b>one</b> card is in the list named <b>Products</b>, with no fixed wait at all.',
     'goal': 'One card is shown and the test has no fixed wait.', 'start': '/products',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('search finds the lamp', async ({ page }) => {
  await page.goto('/products');
  await page.getByPlaceholder('Search products').fill('lamp');
  await page.waitForTimeout(3000);
  // replace the wait with a check that waits by itself
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('search finds the lamp', async ({ page }) => {
  await page.goto('/products');
  await page.getByPlaceholder('Search products').fill('lamp');
  await expect(page.getByRole('list', { name: 'Products' }).getByRole('listitem')).toHaveCount(1);
});'''},
     'hint': "A web first check waits by itself: <code>await expect(page.getByRole('list', { name: 'Products' }).getByRole('listitem')).toHaveCount(1)</code>.",
     'why': 'The check retries until the list has one card or the timeout runs out. It is as fast as the page allows on a laptop and still patient on a slow CI machine.',
     'check': [[r"!/wait_?for_?timeout/i.test(ctx.code)", 'No fixed wait is left'], [r"/count(Async)?\(1\)/i.test(ctx.code)", 'The test checks for one card'],
               ["/'lamp'|\"lamp\"/.test(ctx.code)", 'The test searches for lamp']]},
    {'id': 'relative', 'title': 'Let the config choose the address', 'name': 'the water bottle is listed',
     'task': 'This test has the shop address written into it, so it can never run against staging. Open <code>/products</code> with a <b>relative</b> address and check that the card with the test id <code>product-5</code> contains <b>Water bottle</b>.',
     'goal': 'The products page is open through the base URL and the bottle is listed.', 'start': '',
     'code': {'ts': '''import { test, expect } from '@playwright/test';

test('the water bottle is listed', async ({ page }) => {
  await page.goto('http://localhost:4173/products');
  // use a relative address, then check the card product-5
});'''},
     'answer': {'ts': '''import { test, expect } from '@playwright/test';

test('the water bottle is listed', async ({ page }) => {
  await page.goto('/products');
  await expect(page.getByTestId('product-5')).toContainText('Water bottle');
});'''},
     'hint': "Start the address with a slash: <code>page.goto('/products')</code>. The base URL from the config, or BASE_URL on CI, is put in front.",
     'why': 'With a relative address, the same test runs against a laptop, a Docker container or staging. Only BASE_URL changes, in the CI settings.',
     'check': [[r"!/https?:\/\//.test(ctx.code)", 'No full address in the test'], ["ctx.url.includes('/products')", 'The products page is open'],
               ["/Water bottle/.test(ctx.text)", 'The bottle is on the page']]},
]

T = {
    'slug': 'pw-ci', 'title': 'CI/CD pipelines', 'short': 'CI/CD', 'emoji': '🚦', 'module': MODULE, 'minutes': 30,
    'lead': 'Run the framework on every push. CI settings, GitHub Actions files for each language, secrets, shards with one merged report, the official Docker images, and Jenkins, GitLab and Azure DevOps.',
    'desc': 'Playwright in continuous integration for TypeScript, JavaScript, Python and Java: CI=true settings, forbidOnly, GitHub Actions workflows, secrets and variables, matrix sharding with blob reports and merge-reports, pytest-split, Maven per package jobs, the official Docker images with ipc host and init, Jenkinsfiles, GitLab CI, Azure Pipelines and what to do when a pipeline fails.',
    'summary': 'The framework ran with CI settings, a forgotten test.only failed the run, a wrong secret failed the sign in tests, shards merged into one report, and the smoke tests passed inside the official Docker images in all four languages.',
    'keywords': ['CI', 'CD', 'pipeline', 'GitHub Actions', 'workflow', 'Jenkins', 'GitLab', 'Azure', 'Docker', 'shard', 'matrix', 'secrets', 'artifact', 'forbidOnly'],
    'plain': 'CI is a server that runs your tests every time code changes. It starts a fresh machine, installs everything, runs the tests with settings and passwords from its own settings, and keeps the reports so you can see why something failed.',
    'parts': PARTS, 'codes': CODES, 'dg': DG, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'labs': LABS,
}
