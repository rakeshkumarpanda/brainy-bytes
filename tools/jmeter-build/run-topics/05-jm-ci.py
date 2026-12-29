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
<h3>The scales in the bathroom</h3>
<p>If you only weigh yourself once a year, on 1 January, you may get a fright: eight kilos more. When did that happen? Was it the holiday, the new job, the evenings with crisps? You do not know any more. Whoever stands on the scales every Monday sees half a kilo after the first week, and remembers the birthday cake.</p>
<p>Programs put on weight as well. Hardly ever all at once. This week one additional question to the database, 30 ms. Next week a larger picture. After three months the page takes a second longer, and there have been 400 changes in between. If somebody only tests before the big launch, they then have to search through 400 changes. If a small test runs with every change, it is one.</p>
<p>This is why the test is put into the pipeline. A pipeline is a row of steps that a computer carries out by itself as soon as somebody hands in a change: fetch the code, build it, test it, and only then let it go on.</p>
{viz('jmci')}
<h3>Walking along the pipeline</h3>
<p>In the animation there are six steps. The code is fetched. The program is started in a test environment. JMeter runs. A report is made. And then comes the fifth step, the gate. It reads the numbers and compares them with the goals: errors 0.4%, allowed is 1. 95% at 620 ms, allowed are 800. The gate opens.</p>
<p>Second suggestion: 950 ms. The gate stays shut. The change does not get in until somebody has looked at it.</p>
<p>Third: everything is quick, 600 ms, but 3% errors. Also shut. This case is the more treacherous one, since many people only look at the time.</p>
<p>Now notice the last step. The report is kept in both cases. Above all when it went wrong, since this is when somebody needs it.</p>
{gotcha('jmeter -n exits with 0 even when samples fail. A pipeline that only runs JMeter will always look green. You need a gate step that reads the results and exits with 1 when a goal is broken.')}
<h3>Why the fifth step is needed at all</h3>
<p>You know this from the chapter on the command line. JMeter says &ldquo;0, everything fine&rdquo; when it has finished, even if half was wrong. A pipeline only listens to this number. Without a gate it would be green every day, for years. This is worse than no test, because everybody relies on it.</p>
{table(['Kind of test in CI', 'When', 'Length'], [
    ['Smoke load: few users, key journeys', 'Every pull request', '1 to 5 minutes'],
    ['Baseline load: expected traffic', 'Every night or every merge to main', '10 to 30 minutes'],
    ['Stress and soak', 'Before releases, on demand', 'Hours'],
    ['Always', 'Against a test environment like production, never production itself', '']])}
<h3>Small and often, large and seldom</h3>
<p>With each change, one to five minutes. Longer than that and people begin to go round it. &ldquo;I will just quickly push it through without.&rdquo; Every night the full load, half an hour. Before a big release the long ones that take hours.</p>
<p>And never against the real system. Not even &ldquo;only a little&rdquo;. A pipeline runs without anybody watching, also at eleven in the morning, when the customers are there.</p>
<h3>The first week with such a pipeline</h3>
<p>Do not switch everything on in one day. On the first day let the test run along, without a gate, and only look. Does it work every time? How long does it take? Do the numbers jump about?</p>
<p>On the third day switch the gate on, but so that it only warns and does not stop anything. Collect the cases. How often would it have been shut? Was it justified each time?</p>
<p>After a week or two, when the warnings are nearly always right, let it really stop. By then everybody has seen it several times and knows what it means. If you had begun with this, the first false alarm would have hit somebody who wanted to go home at six, and that person would have been against it for ever.</p>
<p>This slow way costs you ten days. It decides whether the gate will still exist in a year.</p>
''', kw=['CI/CD', 'pipeline', 'shift left', 'performance gate', 'exit code'])

K.lesson('gate', 'The performance gate', f'''
<h3>The height bar at the ghost train</h3>
<p>In front of the ghost train there is a board with a line at 1.20 metres. &ldquo;You must be this tall.&rdquo; Nobody discusses. The person at the entrance does not have to judge whether a child is brave enough. The line decides, and everybody has known it beforehand.</p>
<p>A gate is such a line. The goals are laid down beforehand, in a calm moment, and then a small script applies them.</p>
{show('perf_gate.py', GATE, lang='python')}
<h3>What the script does</h3>
<p>It is 20 lines long. It opens the file statistics.json. JMeter puts it into the report folder, and everything that you see in the table of the dashboard is in it in a form that a program can read.</p>
<p>Then it goes through it row by row. For each: is the share of errors at most as high as allowed? Is the 95th percentile at most as high as allowed? If both, PASS, otherwise FAIL. At the end it says a number: 0 if everything was good, 1 if not. This 1 is what it is all about. The pipeline sees it and stops.</p>
{term(JOB, 'Real rehearsal of the CI job')}
<h3>A real rehearsal</h3>
<p>The shop is started, the test is run, 237 samples, 4.22% errors. JMeter itself is content. Then the gate:</p>
<p>Home: PASS, 22 ms. Product: FAIL, 17.24% errors. Search: PASS. Slow report: FAIL, 95% at 861 ms, allowed are 800. Total: FAIL, because of the errors.</p>
<p>&ldquo;3 label(s) broke the goals&rdquo;, and then the 1.</p>
<p>You know the reasons for both. Product number 7, which does not exist, and the report that is slow on purpose. In a real case you would now have two clear tasks, and one of them would be, &ldquo;Repair our own test.&rdquo;</p>
{run('gate')}
{table(['statistics.json field', 'Means'], [
    ['<code>errorPct</code>', 'Error percent of the label'],
    ['<code>pct1ResTime</code>, <code>pct2ResTime</code>, <code>pct3ResTime</code>', '90th, 95th and 99th percentiles by default'],
    ['<code>meanResTime</code>, <code>medianResTime</code>, <code>maxResTime</code>', 'Average, median, max in ms'],
    ['<code>throughput</code>', 'Samples per second'],
    ['<code>sampleCount</code>, <code>errorCount</code>', 'How many ran and failed']])}
<h3>Where the names come from</h3>
<p>pct1, pct2 and pct3 are a stumbling block. They do not mean 1%, 2% and 3%. They mean &ldquo;the first, second and third percentile that is set&rdquo;, so normally 90, 95 and 99. If somebody has changed the setting, then pct2 is suddenly something else, and your gate checks the wrong value without saying anything.</p>
<h3>Which line should it be</h3>
<p>Too strict, and the gate is shut three times a week because of nothing. After a month nobody takes it seriously any more. Somebody writes into the script, &ldquo;just for today&rdquo;, a higher number, and it stays there. Too lax, and it lets everything through.</p>
<p>A good way: run the test ten times without a change. Look at the worst of the ten. Put the line a bit above it, perhaps 20%. Then a shut gate really means something.</p>
{note('Agree the goals with the product team before you build the gate, and write them down, for example: checkout 95th under 800 ms, errors under 1 percent, at 200 orders per minute. A gate without agreed goals only creates arguments.', 'tip')}
<h3>Goals that somebody can explain</h3>
<p>&ldquo;95% under 800 ms&rdquo; should not come from the script but from a sentence that a person has said. Go to those who know the customers and ask, &ldquo;At what point do people complain?&rdquo; Perhaps they say, &ldquo;If the search takes longer than a second, people press the button a second time, and then it gets really bad.&rdquo; There is your goal, and there is its reason.</p>
<p>Write both down next to each other, in the same folder as the script. &ldquo;Search: 95% under 800 ms, since above one second people click twice. Agreed on 12 March with Ines from sales.&rdquo; If somebody wants to raise the number in a year&rsquo;s time, they read this and know whom they have to ask.</p>
<p>A goal without a reason is changed the first time it is in the way. A goal with a name and a sentence survives.</p>
''', kw=['perf_gate.py', 'statistics.json', 'errorPct', 'pct2ResTime', 'goals', 'exit code 1'])

K.lesson('github', 'GitHub Actions, step by step', f'''
<h3>The robot with the checklist</h3>
<p>Many projects are on GitHub, and there a robot is included. You put a file into a certain folder, and in it there is what it is to do and when. From then on it does so. It never forgets, and it does it in the same way every time.</p>
{steps('Add the workflow', [
    'Put the plan in your repository, for example <code>tests/mix.jmx</code>, with users and duration as properties.',
    'Put <code>perf_gate.py</code> in <code>tools/</code>.',
    'Create <code>.github/workflows/performance.yml</code> with the file below and push it.',
    'Open the <b>Actions</b> tab. Run it by hand with <b>Run workflow</b>, or open a pull request.',
    'At the bottom of the run page, download <b>jmeter-report</b> and open index.html.'])}
{show('.github/workflows/performance.yml', WORKFLOW, lang='yaml')}
<h3>Reading the file like a recipe</h3>
<p>At the top &ldquo;on&rdquo;: when? With each pull request, so with each suggested change. And &ldquo;workflow_dispatch&rdquo;, this is a button for starting it by hand. You will need it on the first day.</p>
<p>Then the steps, one after another. Fetch the code. Install Java 21. Fetch JMeter, and now look closely: fetch the .sha512 file as well and compare. This is the seal from the first chapter on installation. A robot that installs a program unseen every day should check at least this.</p>
<p>Then the folder bin is put onto the PATH. Start the shop. Run the test. Run the gate.</p>
<p>And the last step has the addition &ldquo;if: always()&rdquo;. This is the small line that makes the difference between a useful and an annoying pipeline. Normally the robot stops at the first error. But the report is needed precisely then. &ldquo;always&rdquo; means, &ldquo;Do this in any case.&rdquo;</p>
{note('A cloud runner is a small shared machine. Keep CI tests short and modest, and compare numbers only between runs on the same kind of runner. For heavy tests use your own runners or a load testing service.', 'warn')}
<h3>What you should not expect of it</h3>
<p>The computers on which this robot works are small, and you share them with others. Today it is a quick one, tomorrow a slow one. If you see 640 ms today and 710 tomorrow, then this may have nothing to do with your change.</p>
<p>So use it for large differences and for errors. &ldquo;Has it become twice as slow?&rdquo; it can answer. &ldquo;Has it become 5% slower?&rdquo; it cannot. For this you need a computer of your own on which nothing else is running.</p>
<h3>The bill at the end of the month</h3>
<p>A robot does not work for nothing. Each minute counts, and for private projects one pays from a certain number on. Work it out once. A test of 4 minutes including the setting up, 30 changes per day, 20 working days:</p>
<p>4 × 30 × 20 = 2,400 minutes per month</p>
<p>If you test in addition with each intermediate state, it quickly becomes 10,000. So think about when it is really needed. Only for suggested changes and not for every saved line. Only if something in the program has changed, and not when somebody corrects a typing mistake in the instructions. There is a small setting for this called &ldquo;paths&rdquo;, with which you say which folders matter.</p>
<p>And the fetching of JMeter, about 90 MB each time, can be put into a cache. Then it comes from next door and no longer from the other side of the world, and it is politer towards those who provide it for nothing.</p>
''', kw=['GitHub Actions', 'workflow', 'setup-java', 'sha512', 'upload-artifact', 'if always'])

K.lesson('jenkins', 'Jenkins, Docker and Maven', f'''
<h3>The same recipe in another kitchen</h3>
<p>A good recipe works in any kitchen. The cooker looks different, the drawers are elsewhere, but the steps are the same: start the shop, JMeter, gate, keep the report.</p>
<p>Many companies do not use GitHub but Jenkins, a robot that stands in their own cellar. There the file is called Jenkinsfile.</p>
{show('Jenkinsfile', JENKINS, lang='groovy')}
<p>&ldquo;stage&rdquo; is a step. &ldquo;sh&rdquo; is a command. In &ldquo;post&rdquo; there is what always happens at the end. Compare it with the file for GitHub, and you will find each step again.</p>
<h3>A box in which everything is included</h3>
<p>The most tedious sentence in all of computing is, &ldquo;It works on my machine.&rdquo; On one computer there is Java 17, on another 21, on the third JMeter 5.4. A Docker image is the way out: a box in which everything is already installed, in exactly the right version. Whoever has the box has the same as everybody else.</p>
{show('Dockerfile', DOCKER, lang='docker')}
{term(['docker build -t my-jmeter:5.6.3 .', 'docker run --rm -v "$PWD":/tests my-jmeter:5.6.3 -n -t mix.jmx -l results.jtl -f -e -o report'], 'Build and run the image (Linux and macOS, PowerShell uses ${PWD})')}
<p>The first command builds the box. The second runs it. -v &ldquo;$PWD&rdquo;:/tests means, &ldquo;Put my current folder inside, under the name /tests.&rdquo; This is how the plan gets in and the results get out. --rm throws the box away at the end. The next one is fresh again.</p>
<p>What comes after the name of the box are the same letters as always: -n -t mix.jmx -l results.jtl. You do not have to learn anything new.</p>
<h3>For people who build Java programs</h3>
{show('pom.xml, inside build plugins', POM, lang='xml')}
{term(['mvn clean verify'], 'Runs every jmx in src/test/jmeter')}
<p>With Maven there is an extension. You put your plans into a certain folder, and with &ldquo;mvn verify&rdquo; they run along with the other tests. It has a gate of its own for errors. If your team works with Maven anyway, this is the shortest way.</p>
{table(['Tool', 'Report', 'Gate'], [
    ['GitHub Actions', 'upload-artifact of report/', 'perf_gate.py step'],
    ['Jenkins', 'archiveArtifacts and publishHTML', 'perf_gate.py stage, or the Performance plugin'],
    ['GitLab CI', 'artifacts: paths: report/', 'perf_gate.py job'],
    ['Maven', 'target/jmeter/results', 'results goal fails the build on errors']])}
<h3>Which of these you should take</h3>
<p>The one that your team already has. A performance test in a system of its own that nobody looks at is worth nothing. It belongs where people go every day.</p>
''', kw=['Jenkins', 'Jenkinsfile', 'HTML Publisher', 'Docker', 'Dockerfile', 'jmeter-maven-plugin', 'GitLab CI'])

K.lesson('trend', 'Track the trend, not one run', f'''
<h3>The pencil marks on the door frame</h3>
<p>In many families there are pencil marks on a door frame. Every birthday one more, with the date. A single mark is not interesting. All of them together show how a child grows, and also that there was hardly anything in the year of the long illness.</p>
<p>The gate only looks at one mark: &ldquo;Is it below the line?&rdquo; It does not notice when every week it gets 20 ms closer to the line. 600, 620, 640, 660, each time green. And one day 801, red. Then somebody looks for the fault in the last change, and it was the 14 before it.</p>
<p>So compare as well: with the last good run.</p>
{run('trend')}
<h3>Reading the comparison</h3>
<p>Home: from 22.0 to 22.8, that is 3.6% more. This is noise. Search: unchanged. Slow report: from 740 to 861, 16.4% more. SLOWER.</p>
<p>Everything above 10% is reported here. Why 10? Because it is more than what comes about by chance. You find out your own number by running it twice without a change. If the difference is already 8%, then 10 is too tight.</p>
<p>Take care with very small times. From 2 ms to 3 ms are 50% more, and nobody in the world notices. So report only if it is more than 10% and more than, let us say, 20 ms.</p>
{steps('A healthy CI routine', [
    'Short smoke load on every pull request with fixed goals.',
    'Longer baseline every night, compared with the last good night.',
    'Reports kept for every run, linked from the build page.',
    'Goals reviewed every quarter with the product team.',
    'A failed gate is treated like a failed unit test: someone owns it the same day.'])}
<h3>The last of the five</h3>
<p>&ldquo;A failed gate is treated like a failed unit test: someone owns it the same day.&rdquo; This is not a technical sentence. It is the most important one in the chapter. You can build the most beautiful gate. If it is red and somebody says, &ldquo;Oh, that is only the performance test, just carry on,&rdquo; then it has been dead since that day.</p>
<p>So agree on it with the team before you switch it on. Who looks when it is red? Within what time? What happens if nobody finds anything? Three answers on half a page.</p>
{see('jmeter', 'jm-monitor', 'Send every run to InfluxDB', 'Run 2.2: tags per build and a Grafana trend.')}
<h3>Two questions before you sound the alarm</h3>
<p>If the comparison says SLOWER, do not write to anybody yet. Ask two things first.</p>
<p>Does it happen again? Let the same run go a second time. If it is gone, it was a wobble. Note it down all the same. If the same thing wobbles every week, then it is not a wobble.</p>
<p>Was it really the same test? Same number of users, same duration, same computer, same data. If somebody has doubled the number of products in the test system yesterday, then the search is slower and nobody has done anything wrong.</p>
<p>If both are answered with yes, then you have something good in your hands: a change of which you know when it happened. Look at what came in between the last good run and this one. In a small pipeline these are two or three changes. Go to the person who made one of them, with the numbers, and without reproach. &ldquo;The report takes 16% longer since your change on Tuesday. Shall we look at it together?&rdquo;</p>
''', kw=['trend', 'regression', 'baseline', 'nightly', 'compare runs'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>jmeter -n in a pipeline step.</p>',
    '<p>Report as an artifact, JMeter installed with a checksum, properties for users and time.</p>',
    '<p>Gate on agreed goals, smoke loads on pull requests, Docker image for repeatable runs.</p>',
    '<p>Trends and build to build comparison, dedicated runners, performance in the definition of done.</p>')}
{grow('Run JMeter in GitHub Actions.', 'Fail the build with a gate.', 'Flag a 10 percent slowdown against the last good run.')}
<h3>A second example: the bridge for the forest railway</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A narrow gauge railway carries visitors through a forest, over a wooden bridge that is 90 years old. Once a year an engineer came and looked at it. In one year she said, &ldquo;Everything is fine,&rdquo; and in the next, &ldquo;Close it at once.&rdquo; Nobody could say when it had happened.</p>
<p>The new manager, Rosalind, does not want to have to wait for a whole year. Each morning before the first train the small shunting engine drives slowly over the bridge. A measuring rod under the middle shows how far the wood bends. It takes three minutes. For the full check with the heavy engine and sand-filled wagons they take the first Sunday of the month. And once a year the engineer comes for a whole day. Often and small, seldom and large.</p>
<p>In the first weeks Petr drives the engine. He comes back every morning and says, &ldquo;I have driven across.&rdquo; It is written in the book: &ldquo;Test done.&rdquo; After five weeks Rosalind asks, &ldquo;And how much did it bend?&rdquo; He does not know. He was supposed to drive across, and he had. This is JMeter&rsquo;s 0.</p>
<p>So there is a line on the measuring rod now, in red. 12 millimetres. The engineer had determined it, in winter, with a hot drink and without any hurry. If the wood goes below it, no train goes. Petr need not think about it, and neither can he be persuaded. One Saturday in August it is 13. There are 200 people on the platform. The owner calls, &ldquo;One millimetre!&rdquo; Rosalind points to the line. &ldquo;We agreed on this in January, and you were there.&rdquo; It is a swollen beam after a week of rain. By noon it is 11 again. The 200 have had ice cream in the meantime.</p>
<p>The line had been too strict at the beginning, by the way. In the first month the bridge had been closed four times, each time for nothing. In the damp morning the rod itself had swollen. They measured on ten mornings without changing anything, took the worst value and added a little. Since then &ldquo;closed&rdquo; has meant closed.</p>
<p>Rosalind&rsquo;s daughter enters the numbers on a sheet of squared paper on the wall. 7, 7, 8, 7, 8, 8, 9, 8, 9, 9. Every one of them is far below 12. In October she stands in front of it and says, &ldquo;It is going up.&rdquo; Nobody had seen it, since each morning had been good. They look at it and find a screw that has worked loose, on the third support. A new one costs 80 cents.</p>
<p>In the hut there is a folder with the sheets of each day, also those from the days on which it was closed. Rosalind insists on this. &ldquo;I do not need the good ones. If something happens, I want to see the bad ones.&rdquo;</p>
<p>A colleague from another railway visits them and is impressed. &ldquo;Can I have your plan?&rdquo; Rosalind gives it to him. He has a different engine, a different rod and a bridge made of iron. The five steps fit all the same.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Performance tests are too slow and too imprecise for a pipeline.&rdquo; The large ones are. But a small test that runs for two minutes with ten users finds the majority of all the real accidents: a forgotten index, a question inside a loop, a page that suddenly calls another service eleven times. These make something five times slower and not 5%. For this you do not need a precise computer. You only need somebody who looks every time.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a goal from your own life that you can check in one minute every day, for example, &ldquo;The kitchen table is empty in the evening.&rdquo; Write down the line, who looks, and what happens when it is red. Keep to it for five days. You will learn more about gates from this than from any documentation.</p>
<p>Then take the script from this chapter and a report of your own. Find out beforehand which rows will fail at 1% and 800 ms. Run it. After that change the line until exactly one row fails, and think about whether this would be a sensible line.</p>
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
