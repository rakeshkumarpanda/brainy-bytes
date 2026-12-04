# Run 2.3: JMeter in CI/CD. Facts: JMeter exits 0 with failed samples (seen in our own runs), the report writes
# statistics.json with errorPct and pct2ResTime, archive.apache.org serves apache-jmeter-5.6.3.tgz and its .sha512 (the
# download and sha512sum -c were run while building), GitHub Actions actions/checkout@v4, actions/setup-java@v4,
# actions/upload-artifact@v4, Jenkins archiveArtifacts and the HTML Publisher plugin, and the jmeter-maven-plugin 3.8.0
# from Maven Central (com.lazerycode.jmeter, a third party plugin, tests in src/test/jmeter). The job output below is a
# real local rehearsal of the same steps.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-ci')
K = Kit()

JOB = ['$ python3 app/shop.py &', 'Brainy Shop is running on http://localhost:8080  (workers=8, work-ms=20). Press Ctrl+C to stop.', '$ jmeter -n -t mix.jmx -l results.jtl -f -e -o report -Jsecs=20', 'Creating summariser <summary>', 'Created the tree successfully using mix.jmx', 'Starting standalone test @ <time>', 'Waiting for possible Shutdown/StopTestNow/HeapDump/ThreadDump message on port 4445', 'summary +    208 in 00:00:18 =   11.4/s Avg:   135 Min:    20 Max:   916 Err:     9 (4.33%) Active: 10 Started: 10 Finished: 0', 'summary +     29 in 00:00:02 =   15.2/s Avg:   146 Min:    21 Max:   782 Err:     1 (3.45%) Active: 0 Started: 10 Finished: 10', 'summary =    237 in 00:00:20 =   11.8/s Avg:   136 Min:    20 Max:   916 Err:    10 (4.22%)', 'Tidying up ...    @ <time>', '... end of run', '$ python3 perf_gate.py report/statistics.json --max-error 1 --p95 800', 'PASS  Home         errors   0.00%  p95    22.0 ms', 'FAIL  Product      errors  17.24%  p95    22.0 ms', 'PASS  Search       errors   0.00%  p95    22.0 ms', 'FAIL  Slow report  errors   0.00%  p95   861.4 ms', 'FAIL  Total        errors   4.22%  p95   745.3 ms', '3 label(s) broke the goals', '$ echo $?', '1']
GATE = '"""Fail the pipeline when a JMeter report breaks the goals.\nusage: python3 perf_gate.py report/statistics.json --max-error 1 --p95 800\n"""\nimport argparse\nimport json\nimport sys\n\nap = argparse.ArgumentParser()\nap.add_argument(\'stats\')\nap.add_argument(\'--max-error\', type=float, default=1.0, help=\'highest error percent allowed per label\')\nap.add_argument(\'--p95\', type=float, default=800, help=\'highest 95th percentile in ms allowed per label\')\na = ap.parse_args()\n\nstats = json.load(open(a.stats, encoding=\'utf-8\'))\nbad = 0\nfor label, s in sorted(stats.items()):\n    err, p95 = s[\'errorPct\'], s[\'pct2ResTime\']\n    ok = err <= a.max_error and p95 <= a.p95\n    bad += not ok\n    print(f"{\'PASS\' if ok else \'FAIL\'}  {label:12} errors {err:6.2f}%  p95 {p95:7.1f} ms")\nprint(f\'{bad} label(s) broke the goals\' if bad else \'all labels meet the goals\')\nsys.exit(1 if bad else 0)\n'

WORKFLOW = '''name: performance
on:
  pull_request:
  workflow_dispatch:
jobs:
  load-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '21'
      - name: Install JMeter 5.6.3
        run: |
          curl -sSfLO https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz
          curl -sSfLO https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-5.6.3.tgz.sha512
          sha512sum -c apache-jmeter-5.6.3.tgz.sha512
          tar -xzf apache-jmeter-5.6.3.tgz
          echo "$PWD/apache-jmeter-5.6.3/bin" >> "$GITHUB_PATH"
      - name: Start the app under test
        run: python3 app/shop.py &
      - name: Run the load test
        run: jmeter -n -t tests/mix.jmx -l results.jtl -f -e -o report -Jsecs=60
      - name: Performance gate
        run: python3 tools/perf_gate.py report/statistics.json --max-error 1 --p95 800
      - name: Keep the report
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: jmeter-report
          path: report/'''

JENKINS = '''pipeline {
  agent any
  stages {
    stage('Load test') {
      steps {
        sh 'jmeter -n -t tests/mix.jmx -l results.jtl -f -e -o report -Jsecs=60'
      }
    }
    stage('Gate') {
      steps {
        sh 'python3 tools/perf_gate.py report/statistics.json --max-error 1 --p95 800'
      }
    }
  }
  post {
    always {
      archiveArtifacts artifacts: 'results.jtl, report/**'
      publishHTML(target: [reportDir: 'report', reportFiles: 'index.html', reportName: 'JMeter report',
                           keepAll: true, alwaysLinkToLastBuild: true, allowMissing: false])
    }
  }
}'''

DOCKER = '''FROM eclipse-temurin:21-jre
ARG JMETER_VERSION=5.6.3
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/* \\
 && curl -sSfLO https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-${JMETER_VERSION}.tgz \\
 && curl -sSfLO https://archive.apache.org/dist/jmeter/binaries/apache-jmeter-${JMETER_VERSION}.tgz.sha512 \\
 && sha512sum -c apache-jmeter-${JMETER_VERSION}.tgz.sha512 \\
 && tar -xzf apache-jmeter-${JMETER_VERSION}.tgz -C /opt && rm apache-jmeter-${JMETER_VERSION}.tgz*
ENV PATH="/opt/apache-jmeter-${JMETER_VERSION}/bin:${PATH}"
WORKDIR /tests
ENTRYPOINT ["jmeter"]'''

POM = '''<plugin>
  <groupId>com.lazerycode.jmeter</groupId>
  <artifactId>jmeter-maven-plugin</artifactId>
  <version>3.8.0</version>
  <executions>
    <execution>
      <id>configuration</id>
      <goals><goal>configure</goal></goals>
    </execution>
    <execution>
      <id>jmeter-tests</id>
      <goals><goal>jmeter</goal></goals>
    </execution>
    <execution>
      <id>jmeter-check-results</id>
      <goals><goal>results</goal></goals>
    </execution>
  </executions>
</plugin>'''

K.code('gate', r'''
# The gate in a few lines: read statistics.json and decide pass or fail
stats = {
    "Home": {"errorPct": 0.0, "pct2ResTime": 22.0},
    "Product": {"errorPct": 17.24, "pct2ResTime": 22.0},
    "Slow report": {"errorPct": 0.0, "pct2ResTime": 861.4},
}
max_error, p95_goal = 1.0, 800
bad = [n for n, s in stats.items() if s["errorPct"] > max_error or s["pct2ResTime"] > p95_goal]
print("failed labels:", bad)
print("exit code:", 1 if bad else 0)
''')

K.code('trend', r'''
# Compare this build with the last good one: flag a slowdown above 10 percent
last = {"Home": 22.0, "Search": 22.0, "Slow report": 740.0}
now = {"Home": 22.8, "Search": 22.0, "Slow report": 861.4}
for label in now:
    change = (now[label] - last[label]) / last[label] * 100
    print(f"{label:12} {last[label]:7.1f} -> {now[label]:7.1f} ms  {change:+6.1f}%  {'SLOWER' if change > 10 else 'ok'}")
''')

K.lesson('why', 'Why run load tests in a pipeline', f'''
{talk('A slow release is a bug, even if every button works. When performance tests run only once before a big launch, a slowdown that came in three months ago is hard to find. When a short load test runs on every pull request or every night, the team sees the slowdown the same day, next to the change that caused it. That is called shift left: test earlier and more often. In the animation, see the stages of a pipeline and how a gate turns slow numbers into a red build.')}
{viz('jmci')}
{gotcha('jmeter -n exits with 0 even when samples fail. A pipeline that only runs JMeter will always look green. You need a gate step that reads the results and exits with 1 when a goal is broken.')}
{table(['Kind of test in CI', 'When', 'Length'], [
    ['Smoke load: few users, key journeys', 'Every pull request', '1 to 5 minutes'],
    ['Baseline load: expected traffic', 'Every night or every merge to main', '10 to 30 minutes'],
    ['Stress and soak', 'Before releases, on demand', 'Hours'],
    ['Always', 'Against a test environment like production, never production itself', '']])}
''', kw=['CI/CD', 'pipeline', 'shift left', 'performance gate', 'exit code'])

K.lesson('gate', 'The performance gate', f'''
{talk('The gate is a small script. It opens statistics dot json from the HTML report, which JMeter writes next to index dot html, and checks each label against your goals: error percent at most 1, and the 95th percentile at most 800 milliseconds, for example. If any label breaks a goal, the script exits with 1 and the pipeline stops. Here is the script, and below it a real rehearsal of the whole job on our machine: start the shop, run JMeter with the report, run the gate. The Slow report and the Product errors broke the goals, so the gate failed the job, which is exactly what it should do.')}
{show('perf_gate.py', GATE, lang='python')}
{term(JOB, 'Real rehearsal of the CI job')}
{run('gate')}
{table(['statistics.json field', 'Means'], [
    ['<code>errorPct</code>', 'Error percent of the label'],
    ['<code>pct1ResTime</code>, <code>pct2ResTime</code>, <code>pct3ResTime</code>', '90th, 95th and 99th percentiles by default'],
    ['<code>meanResTime</code>, <code>medianResTime</code>, <code>maxResTime</code>', 'Average, median, max in ms'],
    ['<code>throughput</code>', 'Samples per second'],
    ['<code>sampleCount</code>, <code>errorCount</code>', 'How many ran and failed']])}
{note('Agree the goals with the product team before you build the gate, and write them down, for example: checkout 95th under 800 ms, errors under 1 percent, at 200 orders per minute. A gate without agreed goals only creates arguments.', 'tip')}
''', kw=['perf_gate.py', 'statistics.json', 'errorPct', 'pct2ResTime', 'goals', 'exit code 1'])

K.lesson('github', 'GitHub Actions, step by step', f'''
{talk('GitHub Actions runs a workflow file from the folder dot github slash workflows. Our workflow installs Java 21 with setup java, downloads JMeter 5.6.3 from the Apache archive and checks its sha512 sum, which we tested while building this chapter, puts the bin folder on the path, starts the app, runs the test, runs the gate, and always uploads the report so you can open it from the run page, even when the gate failed.')}
{steps('Add the workflow', [
    'Put the plan in your repository, for example <code>tests/mix.jmx</code>, with users and duration as properties.',
    'Put <code>perf_gate.py</code> in <code>tools/</code>.',
    'Create <code>.github/workflows/performance.yml</code> with the file below and push it.',
    'Open the <b>Actions</b> tab. Run it by hand with <b>Run workflow</b>, or open a pull request.',
    'At the bottom of the run page, download <b>jmeter-report</b> and open index.html.'])}
{show('.github/workflows/performance.yml', WORKFLOW, lang='yaml')}
{note('A cloud runner is a small shared machine. Keep CI tests short and modest, and compare numbers only between runs on the same kind of runner. For heavy tests use your own runners or a load testing service.', 'warn')}
''', kw=['GitHub Actions', 'workflow', 'setup-java', 'sha512', 'upload-artifact', 'if always'])

K.lesson('jenkins', 'Jenkins, Docker and Maven', f'''
{talk('Jenkins runs the same steps from a Jenkinsfile. Install JMeter and Python on the agent, run the two shell steps, and in post always keep the results and publish the HTML report with the HTML Publisher plugin. Docker gives every pipeline the same JMeter: build one image with Java and JMeter, then run it with your tests folder mounted. Java teams can use the jmeter maven plugin, a third party plugin that runs every plan in src slash test slash jmeter during mvn verify.')}
{show('Jenkinsfile', JENKINS, lang='groovy')}
{show('Dockerfile', DOCKER, lang='docker')}
{term(['docker build -t my-jmeter:5.6.3 .', 'docker run --rm -v "$PWD":/tests my-jmeter:5.6.3 -n -t mix.jmx -l results.jtl -f -e -o report'], 'Build and run the image (Linux and macOS, PowerShell uses ${PWD})')}
{show('pom.xml, inside build plugins', POM, lang='xml')}
{term(['mvn clean verify'], 'Runs every jmx in src/test/jmeter')}
{table(['Tool', 'Report', 'Gate'], [
    ['GitHub Actions', 'upload-artifact of report/', 'perf_gate.py step'],
    ['Jenkins', 'archiveArtifacts and publishHTML', 'perf_gate.py stage, or the Performance plugin'],
    ['GitLab CI', 'artifacts: paths: report/', 'perf_gate.py job'],
    ['Maven', 'target/jmeter/results', 'results goal fails the build on errors']])}
''', kw=['Jenkins', 'Jenkinsfile', 'HTML Publisher', 'Docker', 'Dockerfile', 'jmeter-maven-plugin', 'GitLab CI'])

K.lesson('trend', 'Track the trend, not one run', f'''
{talk('Fixed goals catch big problems. Small slowdowns sneak in a few percent at a time. So also compare each run with the last good one, and flag any label that got more than about 10 percent slower. Keep the statistics dot json of every main branch run, or send results live to InfluxDB with a tag per build, and draw the trend in Grafana.')}
{run('trend')}
{steps('A healthy CI routine', [
    'Short smoke load on every pull request with fixed goals.',
    'Longer baseline every night, compared with the last good night.',
    'Reports kept for every run, linked from the build page.',
    'Goals reviewed every quarter with the product team.',
    'A failed gate is treated like a failed unit test: someone owns it the same day.'])}
{see('jmeter', 'jm-monitor', 'Send every run to InfluxDB', 'Run 2.2: tags per build and a Grafana trend.')}
''', kw=['trend', 'regression', 'baseline', 'nightly', 'compare runs'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs JMeter in a pipeline step. A student adds the report as an artifact. A professional adds a gate with agreed goals and runs short tests on every pull request. An expert keeps trends, compares builds, runs heavy tests on dedicated machines, and makes performance part of the definition of done.')}
{ladder(
    '<p>jmeter -n in a pipeline step.</p>',
    '<p>Report as an artifact, JMeter installed with a checksum, properties for users and time.</p>',
    '<p>Gate on agreed goals, smoke loads on pull requests, Docker image for repeatable runs.</p>',
    '<p>Trends and build to build comparison, dedicated runners, performance in the definition of done.</p>')}
{grow('Run JMeter in GitHub Actions.', 'Fail the build with a gate.', 'Flag a 10 percent slowdown against the last good run.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Exit code 0</b> even with failures, so add a gate step.',
    '<b>Gate</b>: read report/statistics.json, check errorPct and pct2ResTime per label, exit 1 when broken.',
    '<b>GitHub Actions</b>: setup-java, download and sha512 check, run, gate, upload-artifact with if: always().',
    '<b>Jenkins, Docker, Maven</b>: Jenkinsfile with publishHTML, one image for all, jmeter-maven-plugin.',
    '<b>Trend</b>: compare with the last good run, flag 10 percent slowdowns.'],
    'Pro 1: analysis and bottlenecks.')}
{files('Two tasks: a gate and a trend check.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why does a pipeline need a gate step?', ['JMeter cannot run in CI', 'jmeter -n exits with 0 even when samples fail', 'Gates make tests faster', 'For the report'], 1, 'Exit 0.', 'The gate exits 1.')
K.quiz('e', 'Which file of the report does the gate read?', ['index.html', 'statistics.json', 'jmeter.log', 'content/js'], 1, 'JSON.', 'errorPct and pct2ResTime.')
K.quiz('e', 'Which tests fit every pull request?', ['4 hour soak', 'Short smoke load of key journeys', 'Production stress', 'None'], 1, 'Short.', 'Longer ones nightly.')
K.quiz('m', 'In statistics.json, pct2ResTime is by default the', ['90th', '95th', '99th', 'median'], 1, '95th.', 'pct1 90th, pct3 99th.')
K.quiz('m', 'Why if: always() on upload-artifact?', ['Faster', 'So the report is kept even when the gate failed', 'Required by GitHub', 'To skip the gate'], 1, 'Keep evidence.', 'A failed run needs its report most.')
K.quiz('m', 'Why check the sha512 of the JMeter download?', ['Speed', 'To be sure the file is the real, unbroken release', 'GitHub needs it', 'To unzip it'], 1, 'Integrity.', 'sha512sum -c.')
K.quiz('m', 'Jenkins plugin to show the HTML report on the build page', ['Git plugin', 'HTML Publisher', 'Docker plugin', 'Mailer'], 1, 'publishHTML.', 'keepAll keeps each build.')
K.quiz('h', 'Where does the jmeter-maven-plugin look for plans?', ['src/main/java', 'src/test/jmeter', 'bin', 'target'], 1, 'Test folder.', 'mvn verify runs them.')
K.quiz('h', 'A label went from 740 to 861 ms. Change percent?', ['5', 'about 16', '50', '121'], 1, '(861 - 740) / 740.', 'Above 10 percent: flag it.')
K.quiz('h', 'Compare numbers from a shared cloud runner with your laptop?', ['Yes, always', 'No, compare only runs on the same kind of machine', 'Only averages', 'Only errors'], 1, 'Same machine kind.', 'Hardware changes times.')
K.quiz('x', 'Interview: how do you add performance testing to CI/CD?', ['Run a long test before each release only', 'Short JMeter smoke loads on pull requests and longer baselines nightly against a test environment, a gate on agreed goals, reports kept, trends compared', 'Run in production', 'Use only unit tests'], 1, 'Shift left with gates.', 'Plus trends.')

K.calc('e', 'Labels: Home 0%, Product 17.24%, Search 0%. Max error 1%. Failing labels?', '1', 'Count.', ['Only Product is above 1.', '1 label.', eq('1')], check=1)
K.calc('e', 'p95 goal 800 ms. Slow report 861.4 ms. Over by how many ms?', '61.4', 'Subtract.', ['861.4 - 800.', '= 61.4.', eq('61.4 ms over')], check=61.4)
K.calc('m', 'Last good 740 ms, now 861.4 ms. Change percent to one place?', '16.4', 'Difference over old.', ['121.4 / 740 = 0.164.', '&times; 100.', eq('+16.4%')], check=16.4)
K.calc('m', '20 pull requests a day, each runs a 3 minute test. Runner minutes per day?', '60', 'Multiply.', ['20 &times; 3.', '= 60.', eq('60 minutes')], check=60)
K.calc('h', '237 samples, 10 failed in the rehearsal. Error percent to two places?', '4.22', 'Divide.', ['10 / 237.', '= 0.0422.', eq('4.22%, as the summary said')], check=4.22)
K.calc('h', 'Nightly 30 minute test, 22 working nights a month. Hours per month?', '11', 'Multiply.', ['22 &times; 30 = 660 minutes.', '/ 60.', eq('11 hours')], check=11)

K.assign('gate', 'e', 'Write a gate',
         '<p>Write <code>gate(stats, max_error, p95)</code>. stats maps a label to a dictionary with <code>errorPct</code> and <code>pct2ResTime</code>. Return the sorted list of labels that break a goal.</p>',
         '''
def gate(stats, max_error, p95):
    # your code here
    pass
''', [('gate({"A": {"errorPct": 0, "pct2ResTime": 900}, "B": {"errorPct": 0.5, "pct2ResTime": 100}}, 1, 800)', ['A']), ('gate({}, 1, 800)', [])],
         '''
def gate(stats, max_error, p95):
    return sorted(n for n, s in stats.items() if s["errorPct"] > max_error or s["pct2ResTime"] > p95)
''', 'Check both goals per label.', '<p>Exit with 1 when the list is not empty.</p>')
K.assign('slower', 'm', 'Find slowdowns',
         '<p>Write <code>slower(last, now, limit)</code>. Both map a label to a time in ms. Return the sorted labels whose time grew by more than limit percent. Skip labels missing from last.</p>',
         '''
def slower(last, now, limit):
    # your code here
    pass
''', [('slower({"A": 100, "B": 100}, {"A": 115, "B": 105, "C": 50}, 10)', ['A'])],
         '''
def slower(last, now, limit):
    return sorted(n for n, t in now.items() if n in last and (t - last[n]) / last[n] * 100 > limit)
''', 'Percent change per label.', '<p>New labels have no history yet.</p>')

K.must('Exit code', 'jmeter -n exits 0 even with failed samples. Add a gate that exits 1.')
K.must('Gate', 'Read report/statistics.json: errorPct, pct2ResTime (95th) per label, agreed goals.')
K.must('GitHub Actions', 'checkout, setup-java 21, download and sha512sum -c, PATH, run, gate, upload-artifact with if: always().')
K.must('Jenkins, Docker, Maven', 'Jenkinsfile with archiveArtifacts and publishHTML, Dockerfile from eclipse-temurin, jmeter-maven-plugin 3.8.0 with src/test/jmeter.')
K.must('Routine', 'Smoke loads per pull request, nightly baselines, trend checks of 10 percent, test environments only.')

T = K.topic(
    slug='jm-ci', topic='jm-ci', step=(2, 'Scale and automate', 'jm-r2', 'Spread load over many machines, watch tests live, and run them in pipelines.', 'Running at scale'),
    title='JMeter in CI/CD pipelines', short='CI/CD', badge='2.3', minutes=40,
    lead='Why pipelines need a performance gate, a gate script on statistics.json, GitHub Actions, Jenkins, Docker and the Maven plugin step by step, and trend checks, with a real rehearsal of the job.',
    desc='JMeter CI/CD, pipeline, performance gate, exit code, statistics.json, GitHub Actions workflow, setup-java, sha512, upload-artifact, Jenkins Jenkinsfile, HTML Publisher, Docker, Dockerfile, jmeter-maven-plugin, trend, regression',
    summary='Run JMeter on every change and fail the build when performance goals break.',
    keywords=['CI/CD', 'GitHub Actions', 'Jenkins', 'Docker', 'performance gate'],
    recap='<p>Install JMeter the same way every time, run short tests often, gate on agreed goals because JMeter exits with 0, keep the report, and watch the trend.</p>',
    added='2026-12-04')
