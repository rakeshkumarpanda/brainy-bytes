# Run 1.1: command line (CLI, non GUI) runs. Facts from the real output of jmeter -? in JMeter 5.6.3, bin/jmeter
# (HEAP default -Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m), the Getting Started page (jmeter.bat, jmeter.sh, setenv,
# shutdown and stoptest scripts, JVM_ARGS), the best practices page (CLI mode, few listeners, properties with __P),
# jmeter.properties (summariser.interval=30, jmeterengine.nongui.port=4445). The terminal outputs were captured from real
# runs while building this chapter: the summariser, shutdown.sh and the not empty report folder error.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-cli')
K = Kit()

K.code('summary', r'''
# Read a summariser line the way JMeter prints it every 30 seconds
import re
line = "summary +     74 in 00:00:05 =   13.6/s Avg:    21 Min:    21 Max:    25 Err:     0 (0.00%) Active: 5 Started: 5 Finished: 0"
m = re.search(r"(\d+) in (\d\d):(\d\d):(\d\d) =\s+([\d.]+)/s Avg:\s+(\d+).*Err:\s+(\d+) \(([\d.]+)%\) Active: (\d+)", line)
n, h, mi, s, rate, avg, err, pct, active = m.groups()
print("samples in this window :", n)
print("window length (s)      :", int(h) * 3600 + int(mi) * 60 + int(s))
print("throughput per second  :", rate)
print("average ms             :", avg)
print("errors                 :", err, f"({pct}%)")
print("threads running now    :", active)
''')

K.code('props', r'''
# One plan, many runs: the plan reads properties with defaults, the command line overrides them
defaults = {"users": "5", "secs": "12", "host": "localhost"}
def P(name, given):                 # like ${__P(name,default)}
    return given.get(name, defaults[name])
for cmd in ([], ["-Jusers=50"], ["-Jusers=200", "-Jsecs=600", "-Jhost=test.shop.local"]):
    given = dict(a[2:].split("=", 1) for a in cmd)
    print(" ".join(["jmeter -n -t steady.jmx"] + cmd))
    print("   users", P("users", given), " secs", P("secs", given), " host", P("host", given))
''')

STEADY = J.plan('Steady shoppers', [
    J.defaults('${__P(host,localhost)}', 8080),
    J.group('Shoppers', '${__P(users,5)}', ramp=2, loops=-1, duration='${__P(secs,12)}', kids=[
        J.http('Home', '/'), J.http('Search', '/api/products?q=o'), J.uniform_timer(200, 200)])])

SHUTDOWN = '''$ jmeter -n -t steady.jmx -l r3.jtl -Jsecs=60
Creating summariser <summary>
Created the tree successfully using steady.jmx
Starting standalone test @ <time>
Waiting for possible Shutdown/StopTestNow/HeapDump/ThreadDump message on port 4445
summary +      1 in 00:00:00 =    2.2/s Avg:    47 Min:    47 Max:    47 Err:     0 (0.00%) Active: 2 Started: 2 Finished: 0
Command: Shutdown received from /127.0.0.1
summary +     90 in 00:00:07 =   13.4/s Avg:    21 Min:    21 Max:    26 Err:     0 (0.00%) Active: 0 Started: 5 Finished: 5
summary =     91 in 00:00:07 =   12.6/s Avg:    22 Min:    21 Max:    47 Err:     0 (0.00%)
Tidying up ...    @ <time>
... end of run'''.split('\n')

K.lesson('why', 'Why real tests run without the GUI', f'''
{talk('The JMeter window is for building and debugging a plan. Drawing the window, the trees and the listeners costs memory and CPU, and that steals power from the load you want to make. So the JMeter team says it plainly in the best practices: use CLI mode for load tests. CLI means command line interface, and the switch is minus n, for non GUI. It is also how tests run on servers, in the cloud and in pipelines, where there is no screen at all. In the animation, build the usual command one flag at a time.')}
{viz('jmcli')}
{steps('From GUI to command line', [
    'Build and debug the plan in the GUI with 1 or 2 threads and View Results Tree.',
    'Replace fixed numbers with properties: threads <code>${__P(users,5)}</code>, duration <code>${__P(secs,60)}</code>, host <code>${__P(host,localhost)}</code>.',
    'Disable View Results Tree and other heavy listeners. The <code>-l</code> file keeps every result anyway.',
    'Save the plan (Ctrl+S) as <b>steady.jmx</b>.',
    'Open a terminal (PowerShell on Windows, Terminal on macOS and Linux) in the folder of the plan.',
    'Run <code>jmeter -n -t steady.jmx -l results.jtl -Jusers=50</code>.'])}
{table(['System', 'Command to start', 'Note'], [
    ['Windows', '<code>jmeter.bat -n -t steady.jmx -l results.jtl</code>', 'From bin, or add bin to PATH'],
    ['macOS and Linux', '<code>jmeter -n -t steady.jmx -l results.jtl</code>', 'bin/jmeter or bin/jmeter.sh'],
    ['Homebrew on macOS', '<code>jmeter -n -t steady.jmx -l results.jtl</code>', 'brew install jmeter puts it on PATH']])}
''', kw=['CLI mode', 'non GUI', '-n', 'best practices', 'jmeter.bat', 'jmeter.sh'])

K.lesson('flags', 'Every flag you will use', f'''
{talk('Here are the flags from the real help text of JMeter 5.6.3, which you can print yourself with jmeter minus question mark. You only need a handful every day: n, t, l, j, J, f, e and o. The rest are for proxies, remote servers and special logging.')}
{table(['Flag', 'Long form', 'What it does'], [
    ['<code>-n</code>', '--nongui', 'Run without the GUI'],
    ['<code>-t file.jmx</code>', '--testfile', 'The test plan to run. <code>-t LAST</code> loads the last used file'],
    ['<code>-l results.jtl</code>', '--logfile', 'Write every sample to this results file'],
    ['<code>-j run.log</code>', '--jmeterlogfile', 'Name of the run log, jmeter.log by default'],
    ['<code>-J name=value</code>', '--jmeterproperty', 'Set a JMeter property, read with ${__P(name)}'],
    ['<code>-G name=value</code>', '--globalproperty', 'A property sent to remote servers too'],
    ['<code>-D name=value</code>', '--systemproperty', 'A Java system property'],
    ['<code>-q extra.properties</code>', '--addprop', 'Load more properties from a file'],
    ['<code>-p my.properties</code>', '--propfile', 'Use this file instead of jmeter.properties'],
    ['<code>-f</code>', '--forceDeleteResultFile', 'Delete the results file and report folder before the start'],
    ['<code>-e</code>', '--reportatendofloadtests', 'Make the HTML dashboard after the test'],
    ['<code>-o folder</code>', '--reportoutputfolder', 'Folder for the dashboard, must be empty or missing'],
    ['<code>-g results.jtl</code>', '--reportonly', 'Make the dashboard from an old results file only'],
    ['<code>-L category=LEVEL</code>', '--loglevel', 'For example <code>-L jmeter.util=DEBUG</code>'],
    ['<code>-r</code> and <code>-R host1,host2</code>', '--runremote, --remotestart', 'Start remote servers'],
    ['<code>-X</code>', '--remoteexit', 'Stop the remote servers at the end'],
    ['<code>-H</code>, <code>-P</code>, <code>-N</code>, <code>-u</code>, <code>-a</code>', 'proxy settings', 'When JMeter must go through a company proxy'],
    ['<code>-v</code>', '--version', 'Print the version']])}
{run('props')}
{gotcha('Without -f, a second run with the same -l file adds its lines to the old file, and the report then mixes both runs. Use -f, or a new file name with a date in it.')}
''', kw=['-t', '-l', '-j', '-J', '-G', '-D', '-q', '-f', '-e', '-o', '-g', 'properties'])

K.lesson('real', 'A real run: watch the summary lines', f'''
{talk('This is a real command line run of a plan whose users, duration and host come from properties. The run sets 5 users for 10 seconds and asks the summariser to print every 5 seconds instead of 30. Read the console: summary plus is the last window only, summary equals is the total so far. Active, Started and Finished show the threads. Throughput, average, minimum, maximum and errors are there too, so you can watch the health of a long test without any listener.')}
{jplan('steady', 'Steady shoppers with users, duration and host from properties', STEADY, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,5)}, loop forever, Duration ${__P(secs,12)} seconds.'),
    ('HTTP Request Defaults', 'Server name ${__P(host,localhost)}.')], args=['-Jusers=5', '-Jsecs=10', '-Jsummariser.interval=5'], show_log=False)}
{run('summary')}
{note('The summariser prints every 30 seconds by default (summariser.interval in jmeter.properties). For a 2 hour soak test that is 240 lines, easy to scan. Set it with -Jsummariser.interval=10 for short tests.', 'tip')}
''', kw=['summariser', 'summary +', 'summary =', 'Active Started Finished', 'summariser.interval'])

K.lesson('stop', 'Stop a running test, and exit codes', f'''
{talk('A command line run listens on port 4445 for commands. From a second terminal in the bin folder, shutdown dot sh asks for a graceful stop: threads finish what they are doing and the results are saved. stoptest dot sh stops at once. On Windows use shutdown dot cmd and stoptest dot cmd. Never close the window or press Control C on a long test if you can avoid it, because the last results may be lost. Below is the real output of a 60 second run that was stopped after 8 seconds with shutdown dot sh.')}
{term(['$ ./shutdown.sh', 'Sending Shutdown request to port 4445'], 'Second terminal')}
{term(SHUTDOWN, 'First terminal, the running test')}
{table(['Situation', 'Exit code we saw', 'What it means for CI'], [
    ['Test ran, some samples failed', '0', 'A pipeline will not notice failures by itself. Check the results'],
    ['Report folder not empty and no -f', '1', 'The run did not start'],
    ['Plan file missing or broken', 'not 0', 'The run did not start']])}
{term(["$ jmeter -n -t steady.jmx -l results.jtl -e -o report", "An error occurred: Cannot write to '/tmp/cli/report' as folder is not empty", "$ echo $?", "1"], 'Real error')}
{gotcha('JMeter exits with 0 even when half of the samples fail. In a pipeline you must check the error rate yourself, for example from statistics.json of the report, or with a plugin or a small script. Run 2.3 shows how.')}
{see('jmeter', 'jm-ci', 'Fail the build on bad numbers', 'Run 2.3: pipelines with Jenkins, GitHub Actions and Docker.')}
''', kw=['shutdown.sh', 'stoptest.sh', 'port 4445', 'exit code', 'graceful stop'])

K.lesson('jvm', 'Memory and Java settings for big runs', f'''
{talk('JMeter is a Java program, and Java gets a fixed amount of memory when it starts. In JMeter 5.6.3 the start script sets HEAP to minus Xms1g minus Xmx1g, which means one gigabyte. That is enough for a few hundred threads with simple plans. For more, raise it, but keep it below about three quarters of the memory of the machine. Set it in the environment before you start, or in a file named setenv dot sh or setenv dot bat in the bin folder, so every run gets it.')}
{table(['System', 'Set 4 GB for this run'], [
    ['macOS and Linux', '<code>HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m" jmeter -n -t steady.jmx -l r.jtl</code>'],
    ['Windows PowerShell', '<code>$env:HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m"; jmeter.bat -n -t steady.jmx -l r.jtl</code>'],
    ['Windows cmd', '<code>set HEAP=-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m</code> then <code>jmeter.bat ...</code>'],
    ['Every run, Linux and macOS', '<code>bin/setenv.sh</code> with <code>export HEAP="-Xms4g -Xmx4g"</code>'],
    ['Every run, Windows', '<code>bin\\setenv.bat</code> with <code>set HEAP=-Xms4g -Xmx4g</code>']])}
{note('JVM_ARGS overrides most of the predefined settings, as the Getting Started page says. If you see java.lang.OutOfMemoryError: Java heap space in jmeter.log, raise HEAP, remove heavy listeners and turn off saving response data.', 'warn')}
{see('jmeter', 'jm-tuning', 'Tune the load generator', 'Pro 3: heap, listeners, threads per machine and the operating system.')}
''', kw=['HEAP', 'Xmx', 'JVM_ARGS', 'setenv.sh', 'setenv.bat', 'OutOfMemoryError'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs jmeter minus n minus t minus l. A student moves numbers into properties and reads the summary lines. A professional uses minus f and minus e minus o, stops tests gracefully, and sets the heap. An expert scripts runs with dated folders, checks error rates after every run, and never trusts the exit code alone.')}
{ladder(
    '<p>jmeter -n -t plan.jmx -l results.jtl.</p>',
    '<p>Properties with __P and -J, summariser lines, -f, -e -o.</p>',
    '<p>Graceful stop, HEAP in setenv, no GUI listeners in load runs.</p>',
    '<p>Scripted runs with dated output, own pass or fail checks, one plan for every environment.</p>')}
{grow('Run a plan in CLI mode.', 'Change users and duration with -J only.', 'Stop a run with shutdown.sh and make a report with -f -e -o.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>CLI mode</b> (-n) for every load test. The GUI is for building and debugging.',
    '<b>Daily flags</b>: -t plan, -l results, -j log, -J property, -f fresh start, -e -o report.',
    '<b>Properties</b> with ${__P(name,default)} make one plan fit every run.',
    '<b>Summary lines</b>: + for the last window, = for the total, every 30 s by default.',
    '<b>Stop</b> with shutdown or stoptest. <b>Exit code 0</b> even with failed samples.'],
    'Run 1.2: the HTML dashboard.')}
{files('Two tasks: read a summary line, and build a command.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which flag runs JMeter without the GUI?', ['-g', '-n', '-t', '-l'], 1, 'Non GUI.', 'Always for load tests.')
K.quiz('e', 'Which flag names the results file?', ['-j', '-l', '-o', '-p'], 1, '-l.', '-j is the run log.')
K.quiz('e', 'How does a plan read -Jusers=50?', ['${users}', '${__P(users,5)}', '$users', '%users%'], 1, '__P.', 'The second value is the default.')
K.quiz('m', 'summary + and summary = differ how?', ['They are the same', '+ is the last window, = is the total so far', '+ is errors', '= is the GUI'], 1, 'Window and total.', 'Every 30 seconds by default.')
K.quiz('m', 'The report folder has old files and you forgot -f. What happens?', ['It overwrites', 'JMeter stops with an error before the test, exit code 1', 'It makes report2', 'Nothing'], 1, 'Must be empty.', 'The real run showed it.')
K.quiz('m', 'The graceful way to stop a CLI run is', ['Close the window', 'shutdown.sh or shutdown.cmd from bin', 'Delete the jmx', 'Kill the server'], 1, 'Shutdown client.', 'It talks to port 4445.')
K.quiz('m', 'The default heap in JMeter 5.6.3 is', ['256 MB', '1 GB', '8 GB', 'All memory'], 1, '-Xmx1g.', 'Set HEAP for more.')
K.quiz('h', 'Half the samples failed. The exit code of jmeter -n is', ['1', '0', '2', '-1'], 1, 'Zero.', 'Check results yourself in CI.')
K.quiz('h', 'A second run uses the same -l file without -f. Result?', ['Replaced', 'New samples are added to the old file', 'Error', 'Empty file'], 1, 'Appended.', 'Reports then mix runs.')
K.quiz('h', 'Best place to set HEAP for every run on Linux?', ['jmeter.properties', 'bin/setenv.sh', 'The jmx', 'user.properties'], 1, 'setenv.', 'The start script reads it.')
K.quiz('x', 'Interview: why should load tests not run in the GUI?', ['The GUI is ugly', 'The GUI and its listeners use memory and CPU, which skews results and limits load, so the best practices say CLI mode', 'It is not allowed', 'It has no graphs'], 1, 'Resources.', 'Build in GUI, run in CLI.')

K.calc('e', 'summariser.interval is 30 s. Lines of summary + in a 1 hour test?', '120', 'Divide.', ['3600 / 30.', '= 120.', eq('120')], check=120)
K.calc('e', 'A window shows 74 samples in 5 s. Throughput?', '14.8', 'Divide.', ['74 / 5.', '= 14.8.', eq('14.8 per second')], check=14.8)
K.calc('m', '5 users. Each loop has Home and Search of about 21 ms each. The Uniform Random Timer (200 ms plus up to 200, average 300) runs before each of the 2 samplers. Loops per second?', '7.79', 'A timer runs before every sampler in its scope.', ['Loop about 2 &times; (0.3 + 0.021) = 0.642 s.', '5 / 0.642.', eq('about 7.79 loops per second')], check=7.79)
K.calc('m', 'Same plan. Samples per second? Compare with the real run, which showed 13.6 to 15.8.', '15.58', 'Two samples per loop.', ['7.79 &times; 2.', '= 15.58.', eq('about 15.6 per second')], check=15.58)
K.calc('h', 'A machine has 16 GB. Three quarters for the heap, in GB?', '12', 'Multiply.', ['16 &times; 0.75.', '= 12.', eq('-Xmx12g at most')], check=12)
K.calc('h', '1 GB heap, each thread needs about 2 MB with this plan. Threads before trouble, roughly?', '500', 'Divide.', ['1024 / 2 = 512.', 'Leave room for JMeter itself.', eq('about 500')], check=500)

K.assign('read', 'e', 'Read a summary line',
         '<p>Write <code>parse(line)</code> for a JMeter summary line. Return a dictionary with <code>samples</code> (int), <code>rate</code> (float), <code>avg</code> (int) and <code>err_pct</code> (float).</p>',
         '''
import re

def parse(line):
    # your code here
    pass
''', [('parse("summary =    169 in 00:00:12 =   14.2/s Avg:    22 Min:    21 Max:    52 Err:     0 (0.00%)")', {'samples': 169, 'rate': 14.2, 'avg': 22, 'err_pct': 0.0}),
      ('parse("summary +     10 in 00:00:05 =    2.0/s Avg:   100 Min:    90 Max:   140 Err:     1 (10.00%) Active: 2 Started: 2 Finished: 0")', {'samples': 10, 'rate': 2.0, 'avg': 100, 'err_pct': 10.0})],
         '''
import re

def parse(line):
    m = re.search(r"(\\d+) in [\\d:]+ =\\s+([\\d.]+)/s Avg:\\s+(\\d+).*?\\(([\\d.]+)%\\)", line)
    return {"samples": int(m.group(1)), "rate": float(m.group(2)), "avg": int(m.group(3)), "err_pct": float(m.group(4))}
''', 'One regex with four groups.', '<p>Handy for a quick check in a pipeline log.</p>')
K.assign('cmd', 'm', 'Build the command',
         '<p>Write <code>command(plan, users, report)</code>. Return the text <code>jmeter -n -t PLAN -l results.jtl -Jusers=USERS</code>, and when report is True add <code> -f -e -o report</code> at the end.</p>',
         '''
def command(plan, users, report):
    # your code here
    pass
''', [('command("shop.jmx", 50, False)', 'jmeter -n -t shop.jmx -l results.jtl -Jusers=50'), ('command("a.jmx", 5, True)', 'jmeter -n -t a.jmx -l results.jtl -Jusers=5 -f -e -o report')],
         '''
def command(plan, users, report):
    c = f"jmeter -n -t {plan} -l results.jtl -Jusers={users}"
    return c + " -f -e -o report" if report else c
''', 'Join the parts.', '<p>The same command the animation builds.</p>')

K.must('CLI', '-n for every load test. Build and debug in the GUI with few threads, then disable heavy listeners.')
K.must('Flags', '-t plan, -l results, -j log, -J property, -G global, -q extra file, -f fresh, -e -o report, -g report only.')
K.must('Properties', '${__P(name,default)} in the plan, -Jname=value on the command line. One plan for every run.')
K.must('Watch and stop', 'summary + window, summary = total, every 30 s. shutdown.sh graceful, stoptest.sh at once, port 4445.')
K.must('Exit and memory', 'Exit code 0 even with failed samples. Default HEAP -Xms1g -Xmx1g. Set HEAP in setenv.sh or setenv.bat.')

T = K.topic(
    slug='jm-cli', topic='jm-cli', step=(1, 'Run from the command line', 'jm-r1', 'Run tests without the GUI, read the live summary, and turn results into the HTML dashboard.', 'Running at scale'),
    title='Command line runs (CLI mode)', short='CLI runs', badge='1.1', minutes=35,
    lead='Why load tests run without the GUI, every command line flag, properties for one plan in every run, the live summary lines, graceful stop, exit codes and heap settings, with a real run.',
    desc='JMeter CLI mode, non GUI, jmeter -n -t -l, -J properties, __P, -f, -e -o, summariser, summary lines, shutdown.sh, stoptest.sh, exit code, HEAP, setenv.sh, JVM_ARGS',
    summary='Run every load test from the command line with properties, live summaries and a clean stop.',
    keywords=['CLI mode', 'non GUI', 'command line flags', 'summariser', 'HEAP'],
    recap='<p>Build in the GUI, run with jmeter -n, drive every number through properties, watch the summary lines, stop gracefully, and never trust the exit code alone.</p>',
    added='2026-12-03')
