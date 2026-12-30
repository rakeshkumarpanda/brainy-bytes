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
<h3>The rehearsal with everybody watching</h3>
<p>An orchestra rehearses with the curtain open. The conductor stops, explains, somebody asks a question, the lighting is tried out, a photographer walks about between the chairs. This is right, it is a rehearsal. But when a recording is to be made, all of this goes. The photographer leaves, the door is shut, a red lamp lights up. From now on there are only the orchestra and the microphone.</p>
<p>The window of JMeter is the open rehearsal. You build, look, stop, change. For the real measurement you shut the door. This is the command line, CLI for short. No window, no tree, no curves. The whole strength of the computer goes into the test.</p>
<h3>Three more reasons</h3>
<p>It is not only about strength. A server in the cloud has no screen. A build that runs at three in the morning has nobody who could press the green arrow. And a command can be written down. &ldquo;I clicked on something and then set 50&rdquo; cannot be repeated. A command can, word for word.</p>
{viz('jmcli')}
<h3>Building the command piece by piece</h3>
<p>In the animation the command grows by one word at each step. Let us go along.</p>
<p>jmeter. The name of the program.</p>
<p>-n. &ldquo;No window.&rdquo;</p>
<p>-t steady.jmx. &ldquo;This is the test.&rdquo;</p>
<p>-l results.jtl. &ldquo;Write the results here.&rdquo;</p>
<p>-Jusers=50. &ldquo;Today with 50.&rdquo;</p>
<p>-f. &ldquo;If there are old results lying about, throw them away.&rdquo;</p>
<p>-e -o report. &ldquo;When you have finished, make a report from it and put it into this folder.&rdquo;</p>
<p>Now take the second suggestion. The -f is missing, and the folder from yesterday still exists. JMeter refuses to begin. This is annoying, but it is meant well: otherwise you would have a report in which half is from yesterday.</p>
<p>The third does without the report. This is quicker, and you can still make up for it later from the results file.</p>
{steps('From GUI to command line', [
    'Build and debug the plan in the GUI with 1 or 2 threads and View Results Tree.',
    'Replace fixed numbers with properties: threads <code>${__P(users,5)}</code>, duration <code>${__P(secs,60)}</code>, host <code>${__P(host,localhost)}</code>.',
    'Disable View Results Tree and other heavy listeners. The <code>-l</code> file keeps every result anyway.',
    'Save the plan (Ctrl+S) as <b>steady.jmx</b>.',
    'Open a terminal (PowerShell on Windows, Terminal on macOS and Linux) in the folder of the plan.',
    'Run <code>jmeter -n -t steady.jmx -l results.jtl -Jusers=50</code>.'])}
<h3>The six steps before the first real run</h3>
<p>The second of these is the one that takes the most time and pays off the most. As long as there is a fixed 5 in the plan, you have to open the window for each change. With ${{__P(users,5)}} the plan remains untouched, perhaps for years.</p>
<p>Look at the third as well: switch off the listeners. In CLI mode, View Results Tree has no window, but it still collects every answer in the memory. It is like a photographer who goes on taking pictures in the dark.</p>
{table(['System', 'Command to start', 'Note'], [
    ['Windows', '<code>jmeter.bat -n -t steady.jmx -l results.jtl</code>', 'From bin, or add bin to PATH'],
    ['macOS and Linux', '<code>jmeter -n -t steady.jmx -l results.jtl</code>', 'bin/jmeter or bin/jmeter.sh'],
    ['Homebrew on macOS', '<code>jmeter -n -t steady.jmx -l results.jtl</code>', 'brew install jmeter puts it on PATH']])}
<h3>A small folder for every run</h3>
<p>If you start a test from the command line, up to four things come into being: the results, the diary, the report and perhaps a screen full of lines. Whoever lets all of this fall into the same folder finds nothing any more after a week.</p>
<p>So make a folder of its own for each run, with a name that says something: 2026-12-29_search_200users. In it lies everything that belongs together. The command itself as well. Copy it into a file called command.txt. It takes five seconds.</p>
<p>In half a year somebody will ask, &ldquo;How did you test that back then?&rdquo; You open the folder. There is the plan, the exact command, the results, the report, and three lines about what was special. The answer takes one minute. Without the folder it takes a morning, and at the end you say, &ldquo;I think it was 200.&rdquo;</p>
<p>A good run is one that somebody else could repeat without asking you anything.</p>
''', kw=['CLI mode', 'non GUI', '-n', 'best practices', 'jmeter.bat', 'jmeter.sh'])

K.lesson('flags', 'Every flag you will use', f'''
<h3>The cockpit and the three levers</h3>
<p>A small aeroplane has 40 switches. A flying instructor says on the first day, &ldquo;These three, the rest I will explain when we need them.&rdquo; With JMeter it is the same. The help text fills a whole page. Learn eight.</p>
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
<h3>The eight, sorted by question</h3>
<p>What? -t. The plan.</p>
<p>How? -n, without a window. And -J, with these values.</p>
<p>Where to? -l, the results. -j, the diary. -o, the report.</p>
<p>In what order? -f, tidy up first. -e, at the end a report.</p>
<p>All the others are for special cases. -r and -R for several computers, with a chapter of their own. -H and -P if your company only lets you out through a certain door. And -g, if you only want a report and no test.</p>
{run('props')}
<h3>One plan, three tests</h3>
<p>The program shows how one and the same plan becomes three tests. Without any addition: 5 users, 12 seconds, on this computer. This is the emergency setting. With -Jusers=50: 50 users, the rest unchanged. And with three additions: 200 users for ten minutes against the test server.</p>
<p>Nobody opened the plan for this. If a colleague asks, &ldquo;With which version did you test?&rdquo;, there is only one answer. This is worth a lot, since otherwise after three weeks there are seven files that differ in one number.</p>
{gotcha('Without -f, a second run with the same -l file adds its lines to the old file, and the report then mixes both runs. Use -f, or a new file name with a date in it.')}
<h3>The file that grew</h3>
<p>This box describes something that happens to everybody once. On Monday you test with 50 users and write to results.jtl. On Tuesday with 100, into the same file. JMeter does not complain. It attaches the new rows at the bottom. The report on Tuesday now shows an average from both days, and it is right for neither of them.</p>
<p>There are two ways out. -f throws the old one away. This is good for trying things out. Or a name with a date and a time, which is better for everything that you want to keep. On Linux and on a Mac you can let the computer insert it: results-$(date +%Y%m%d-%H%M).jtl. Then no two are ever the same, and in the folder they are in the right order.</p>
<h3>A command you should be able to read</h3>
<p>Here is one as you will find it in a company: jmeter -n -t shop.jmx -q staging.properties -Jusers=200 -Jsecs=1800 -l out/results.jtl -j out/jmeter.log -f -e -o out/report</p>
<p>Take it apart. Without a window. The plan is shop.jmx. The settings for the staging system come from a file, so probably the address and the pause. Today with 200 users, for 1,800 seconds, so half an hour. The results, the diary and the report all go into the folder out. Before that, throw away what is old. At the end make a report.</p>
<p>If you can do this with every command that somebody shows you, you will also notice what is missing. No -f? Then there might be two runs in the file. No -J for the users? Then the emergency setting counts. No -l? Then in half an hour there will be nothing at all to look at. This last one is not so rare. JMeter does not remind you, and the half hour is gone.</p>
''', kw=['-t', '-l', '-j', '-J', '-G', '-D', '-q', '-f', '-e', '-o', '-g', 'properties'])

K.lesson('real', 'A real run: watch the summary lines', f'''
<h3>The taxi driver&rsquo;s meter</h3>
<p>In a taxi the meter is running. Every now and then the driver glances at it. He does not have to stop and calculate. JMeter also has such a meter in CLI mode. Every 30 seconds it prints a line, and at the end one for everything.</p>
{jplan('steady', 'Steady shoppers with users, duration and host from properties', STEADY, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,5)}, loop forever, Duration ${__P(secs,12)} seconds.'),
    ('HTTP Request Defaults', 'Server name ${__P(host,localhost)}.')], args=['-Jusers=5', '-Jsecs=10', '-Jsummariser.interval=5'], show_log=False)}
<h3>Reading a line, word by word</h3>
<p>&ldquo;summary + 77 in 00:00:06 = 13.6/s Avg: 21 Min: 21 Max: 23 Err: 0 (0.00%) Active: 5 Started: 5 Finished: 0&rdquo;</p>
<p>The plus means &ldquo;since the last line&rdquo;. So in the last six seconds 77 requests, 13.6 per second. On average 21 ms. No errors. At the moment five users are active, five have been started, none has finished.</p>
<p>&ldquo;summary = 78 in 00:00:06 = 12.8/s&rdquo;. The equals sign means &ldquo;from the beginning until now&rdquo;.</p>
<p>This difference is the most important thing about these lines. Think of a test of two hours. After an hour and a half the server suddenly gets slow. In the line with the equals sign you hardly notice it, since the good 90 minutes pull the average down. In the line with the plus you see it at once. So during the run look at the plus. For the report take the equals.</p>
{run('summary')}
<p>The program takes such a line apart into its parts. You could do this as well if you wanted to send an alarm when the errors rise above a certain level.</p>
<h3>Does the number of samples make sense</h3>
<p>5 users, 10 seconds, and in the plan there are pauses. 139 samples. In the first seconds not all of them were there yet. In the last window there were 15.8 per second with five users, so each one makes about 3 requests per second. One request needs 21 ms, and the rest, about 300 ms, is pause. If you look at the plan, this is what the timer says. It fits.</p>
<p>Get into the habit of this little check. It takes half a minute, and it finds a wrong timer, a forgotten group or a ramp up that is too long before anybody else does.</p>
{note('The summariser prints every 30 seconds by default (summariser.interval in jmeter.properties). For a 2 hour soak test that is 240 lines, easy to scan. Set it with -Jsummariser.interval=10 for short tests.', 'tip')}
<h3>What the meter tells you about trouble</h3>
<p>Learn three pictures, since you will see them all sooner or later.</p>
<p>The first: with each line the average rises, 22, 40, 95, 210, while Active stays the same. The number of users is constant, and it is getting slower. Something is filling up. Let it run on for a few more minutes and note the time.</p>
<p>The second: Active is still rising, but the number per second is not. 50 users 400 per second, 100 users 410, 150 users 405. More and more people, but no more work is being done. This is the ceiling. You will get to know it as the knee in a later chapter.</p>
<p>The third: suddenly everything is very quick, 5 ms, and the errors jump to 100%. Quick because nobody is working any more. The server refuses at the door. Here you may take the friendly stop, since from now on you will not learn anything more, and you are only adding to the trouble.</p>
''', kw=['summariser', 'summary +', 'summary =', 'Active Started Finished', 'summariser.interval'])

K.lesson('stop', 'Stop a running test, and exit codes', f'''
<h3>Closing the shop at the end of the day</h3>
<p>There are two ways of closing a shop at six o&rsquo;clock. You lock the door and say, &ldquo;Whoever is still inside may finish shopping.&rdquo; Or you switch off the main fuse. With the second everybody stands in the dark, the tills forget what they were just doing, and in the evening the accounts do not add up.</p>
<p>If you press Ctrl and C or close the window, you are pulling out the fuse. The results that JMeter had not yet written into the file may be gone.</p>
<p>While a test is running, it listens at door 4445. From a second terminal you can send it a word.</p>
{term(['$ ./shutdown.sh', 'Sending Shutdown request to port 4445'], 'Second terminal')}
{term(SHUTDOWN, 'First terminal, the running test')}
<h3>What can be seen in it</h3>
<p>The test was meant to run for 60 seconds. After 8, a second terminal said, &ldquo;Shutdown.&rdquo; In the first there is the line &ldquo;Command: Shutdown received&rdquo;. Then no new requests begin, but those that are on their way are allowed to finish. 91 samples, no errors, and at the end properly &ldquo;end of run&rdquo;.</p>
<p>There are two commands. shutdown is the friendly one. stoptest is the quick one, it cuts off what is running. Always take the first, unless something is running wild.</p>
<p>It is worth having a second terminal open beforehand, in the bin folder, with the command already typed in and only Enter missing. If your test is doing damage to the server, you do not want to begin looking for the folder.</p>
{table(['Situation', 'Exit code we saw', 'What it means for CI'], [
    ['Test ran, some samples failed', '0', 'A pipeline will not notice failures by itself. Check the results'],
    ['Report folder not empty and no -f', '1', 'The run did not start'],
    ['Plan file missing or broken', 'not 0', 'The run did not start']])}
<h3>The number at the end that says too little</h3>
<p>Every program says a number when it finishes. 0 means &ldquo;everything went well&rdquo;. Computers go by it, for example a pipeline that decides whether to go on.</p>
<p>JMeter also says 0 if half of the requests have failed. This is not a mistake but its way of looking at things: &ldquo;I was supposed to run a test, and I did.&rdquo; Whether the result is good is not its business. It is like a thermometer. If you have a temperature of 40, the thermometer is not broken.</p>
{term(["$ jmeter -n -t steady.jmx -l results.jtl -e -o report", "An error occurred: Cannot write to '/tmp/cli/report' as folder is not empty", "$ echo $?", "1"], 'Real error')}
<p>Here is a real 1: the folder for the report was not empty. The test did not even begin. After such an error look first at whether there are any results at all, before you read yesterday&rsquo;s.</p>
{gotcha('JMeter exits with 0 even when half of the samples fail. In a pipeline you must check the error rate yourself, for example from statistics.json of the report, or with a plugin or a small script. Run 2.3 shows how.')}
{see('jmeter', 'jm-ci', 'Fail the build on bad numbers', 'Run 2.3: pipelines with Jenkins, GitHub Actions and Docker.')}
''', kw=['shutdown.sh', 'stoptest.sh', 'port 4445', 'exit code', 'graceful stop'])

K.lesson('jvm', 'Memory and Java settings for big runs', f'''
<h3>The suitcase for the long journey</h3>
<p>For a weekend a small suitcase is enough. For three weeks you need a larger one. It is no use to stuff more and more in and sit on it. You know this picture from the chapter on installation, where it was a table. 1 gigabyte is what JMeter takes if you do not say anything.</p>
{table(['System', 'Set 4 GB for this run'], [
    ['macOS and Linux', '<code>HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m" jmeter -n -t steady.jmx -l r.jtl</code>'],
    ['Windows PowerShell', '<code>$env:HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m"; jmeter.bat -n -t steady.jmx -l r.jtl</code>'],
    ['Windows cmd', '<code>set HEAP=-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m</code> then <code>jmeter.bat ...</code>'],
    ['Every run, Linux and macOS', '<code>bin/setenv.sh</code> with <code>export HEAP="-Xms4g -Xmx4g"</code>'],
    ['Every run, Windows', '<code>bin\\setenv.bat</code> with <code>set HEAP=-Xms4g -Xmx4g</code>']])}
<h3>How to find out whether it is too small</h3>
<p>There are three signs. The clear one is the sentence &ldquo;OutOfMemoryError&rdquo;. Then it is too late, and the test is lost.</p>
<p>The second is more subtle: the lines on the screen come unevenly. For 30 seconds nothing, then two at once. JMeter was tidying up, and while it is tidying up, all the stopwatches stand still.</p>
<p>The third: the times of all requests rise at the same moment, even of those that have nothing to do with each other. If the start page and an interface on a different server become slow in the same second, then it is probably not the servers. It is you.</p>
<h3>How much one gives</h3>
<p>Not more than three quarters of what the computer has. The rest is for the operating system, the network, and the memory that Java needs for itself apart from the heap. With 8 GB, 4 to 6 are reasonable.</p>
<p>And write it into setenv, not into the command. On the day of the big test you will be nervous. You will forget the long line. What is in the file is not forgotten.</p>
{note('JVM_ARGS overrides most of the predefined settings, as the Getting Started page says. If you see java.lang.OutOfMemoryError: Java heap space in jmeter.log, raise HEAP, remove heavy listeners and turn off saving response data.', 'warn')}
{see('jmeter', 'jm-tuning', 'Tune the load generator', 'Pro 3: heap, listeners, threads per machine and the operating system.')}
<h3>Setting it once, step by step</h3>
<p>Go into the folder bin of your JMeter. Create a new file there, on Linux and Mac with the name setenv.sh, on Windows setenv.bat. Write one line into it, the one from the table. Save it.</p>
<p>Now you want to know whether it was accepted. Start any small test and look at the beginning of jmeter.log. There it says how much memory it has, with the words &ldquo;Max memory&rdquo;. If you see about 4 billion bytes there, it worked. If there are still about 1 billion, the file has the wrong name, is in the wrong folder, or on Linux lacks the word export in front.</p>
<p>It is a check that nearly nobody makes. In many companies there is a setenv in which it says 8 GB, and which has never been read, since it has been lying in the wrong folder for three years.</p>
''', kw=['HEAP', 'Xmx', 'JVM_ARGS', 'setenv.sh', 'setenv.bat', 'OutOfMemoryError'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>jmeter -n -t plan.jmx -l results.jtl.</p>',
    '<p>Properties with __P and -J, summariser lines, -f, -e -o.</p>',
    '<p>Graceful stop, HEAP in setenv, no GUI listeners in load runs.</p>',
    '<p>Scripted runs with dated output, own pass or fail checks, one plan for every environment.</p>')}
{grow('Run a plan in CLI mode.', 'Change users and duration with -J only.', 'Stop a run with shutdown.sh and make a report with -f -e -o.')}
<h3>A second example: the night baker</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Tomasz has a bakery. At first he does everything by hand and with his eyes. He stands next to the oven, opens the door, presses the dough, changes the temperature. This is how his best recipe came into being. It took two months.</p>
<p>But now he wants to sleep at night. The oven has a control panel, and one can enter a program. So for the first time he has to say exactly what he has always done by feel. &ldquo;Which rolls? How many? What temperature? How long? Where should the tray go?&rdquo; These are the letters behind the command.</p>
<p>He writes it on a slip: &ldquo;Recipe 4, 200 pieces, 230 degrees, 18 minutes, tray 2.&rdquo; When he changes only the number, 200 to 350 before the holidays, everything else stays the same. The recipe itself is not touched any more. In the past, he had written a new recipe for each number, and once somebody had baked &ldquo;rolls 200 new&rdquo; with the salt from &ldquo;rolls 350 old&rdquo;.</p>
<p>During the night the oven writes a line every half hour. &ldquo;02:30: temperature 230, pieces so far 120, in the last half hour 60.&rdquo; Tomasz only looks at the last part when he wakes up. The total says little. If it says &ldquo;in the last half hour 12&rdquo;, something is stuck.</p>
<p>One night there is a smell of burning. His nephew runs into the bakery and turns off the main switch. The oven is out, but the lift with the 40 trays stops halfway, and the counter shows nothing. Nobody knows how many rolls were finished. After that there is a red button next to the door: &ldquo;Finish this tray, then stop.&rdquo; This is shutdown.</p>
<p>And then there is the thing with the green lamp. When the program has ended, a green lamp lights up. For a week the lamp was green each morning, and each morning Tomasz&rsquo;s wife put the rolls straight into the baskets. On Friday a customer said that they tasted of nothing. The salt container had been empty since Tuesday. The oven had done its program from beginning to end. The green lamp had never meant, &ldquo;The rolls are good.&rdquo; It meant, &ldquo;I have finished.&rdquo; Since then the first one out of each batch has been cut open and tasted.</p>
<p>He also learned about the trays the hard way. One evening yesterday&rsquo;s tray was still in the oven, and the fresh rolls landed on top of the old ones. Now the program begins with, &ldquo;Is it empty?&rdquo;, and if not, it does not even start. At first this annoyed him. Then he understood what it was saving him from.</p>
<h3>A wrong belief</h3>
<p>&ldquo;In the window I can see more, so the results are better there.&rdquo; You see more pictures, but the numbers are worse, since drawing the pictures takes away the time that is being measured. With many users the same plan can show double the time in the window. If two people get different results from the same plan, then the first question is, &ldquo;Did one of you run it in the window?&rdquo;</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take your plan from the first chapters, and write a command for each of these three wishes, on paper, before you type it. First: 20 users for one minute, results in a file with today&rsquo;s date. Second: the same, and a report at the end. Third: only a report, from yesterday&rsquo;s file.</p>
<p>Then start one of them, open a second terminal, and stop it in a friendly way after 15 seconds. Look at the last lines, and count whether the number of samples in the file fits the line with the equals sign.</p>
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
