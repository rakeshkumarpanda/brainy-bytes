# Pro 3: tuning JMeter, the load generator. Facts: JMeter best practices 16.7 Reducing resource requirements (CLI mode,
# few listeners, CSV output, save only what you need, few assertions, the fastest scripting language), 16.9 and 16.12
# (JSR223 with Groovy, BeanShell and JavaScript are not Compilable), 16.14 (user.properties supersedes jmeter.properties).
# bin/jmeter of 5.6.3: HEAP -Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m, GC_ALGO -XX:+UseG1GC -XX:MaxGCPauseMillis=100
# -XX:G1ReservePercent=20, DUMP -XX:+HeapDumpOnOutOfMemoryError. jmeter.properties save service defaults (output_format
# csv, response_data false). Azure Load Testing guidance: engines healthy below 75 percent CPU and memory, under 250
# threads per engine. The MEASURED numbers come from real runs on a 4 core Linux machine while building this chapter.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-tuning')
K = Kit()

MEASURED = [  # name, samples, results file bytes, bytes per sample, peak memory MB, CPU seconds of the whole run
    ['CSV results (default)', 2196, 215581, 98, 196, 4.2],
    ['XML results', 2197, 503426, 229, 194, 4.9],
    ['XML with response data', 2205, 710321, 322, 198, 4.2],
    ['CSV, 5 assertions and View Results Tree', 2171, 213136, 98, 200, 5.2],
    ['100 threads, 3 s timer, 20 s', 541, 53395, 99, 204, 4.2],
    ['1000 threads, 3 s timer, 20 s', 5435, 551034, 101, 416, 8.5]]

K.code('size', r'''
# How big will the results file get? Real bytes per sample from this chapter's runs
per_sample = {"csv": 98, "xml": 229, "xml + response data": 322}
rate, hours = 500, 2                     # samples per second, test length
samples = rate * 3600 * hours
for fmt, b in per_sample.items():
    print(f"{fmt:<20} {samples * b / 1024**3:6.2f} GB for {samples:,} samples")
print("A real page body is often 20 to 200 KB, so saving response data can need 100 times more.")
''')

K.code('perthread', r'''
# Memory per thread from two real runs: 100 threads peaked at 204 MB, 1000 threads at 416 MB
mb_100, mb_1000 = 204, 416
per_thread = (mb_1000 - mb_100) / (1000 - 100)
base = mb_100 - 100 * per_thread
print(f"about {per_thread:.2f} MB per thread, JMeter base about {base:.0f} MB")
for heap_gb in (1, 2, 4):
    usable = heap_gb * 1024 * 0.75 - base
    print(f"heap {heap_gb} GB -> about {int(usable / per_thread):,} threads of this light plan at 75 percent")
''')

LEAN = '''# user.properties next to jmeter.properties in bin. It wins over jmeter.properties.
jmeter.save.saveservice.output_format=csv
jmeter.save.saveservice.response_data=false
jmeter.save.saveservice.response_data.on_error=false
jmeter.save.saveservice.samplerData=false
jmeter.save.saveservice.requestHeaders=false
jmeter.save.saveservice.responseHeaders=false
jmeter.save.saveservice.assertion_results_failure_message=true
jmeter.save.saveservice.url=true
jmeter.save.saveservice.thread_counts=true
summariser.interval=30'''.split('\n')

K.lesson('why', 'The load generator can be the bottleneck', f'''
{talk('JMeter is a program on a real machine with limited CPU, memory, network and open connections. If that machine is overloaded, the timings it records include its own delays, and the server looks slower than it is. A tuned JMeter machine stays calm while it makes the load. The cloud services say the same thing: Azure Load Testing calls an engine healthy when its average CPU and memory stay below 75 percent, and suggests fewer than 250 threads per engine. In the animation, budget one machine for your test.')}
{viz('jmheap')}
{table(['Sign that JMeter is the problem', 'Check'], [
    ['CPU of the JMeter machine near 100 percent', 'top or Task Manager during the run'],
    ['java.lang.OutOfMemoryError in jmeter.log', 'Heap too small, too much saved data or listeners'],
    ['Throughput lower than Little’s Law predicts', 'Threads are held back by the generator'],
    ['Connect time high while server metrics are calm', 'Ports, file handles or network of the generator'],
    ['Long pauses in the summary lines', 'Garbage collection, see the GC log']])}
''', kw=['load generator', 'bottleneck', '75 percent', 'OutOfMemoryError', 'engine health'])

K.lesson('measured', 'Real measurements: what costs what', f'''
{talk('We measured these on a 4 core Linux machine with JMeter 5.6.3 against Brainy Shop. Each of the first four runs used 10 threads for 10 seconds on the small health check page. Look at the bytes per sample: XML is more than twice the size of CSV, and saving response data makes it bigger still, even though this page body is tiny. Five assertions and a View Results Tree writing to a file used about one second more CPU for the same number of samples. And 1000 waiting threads needed about 200 MB more memory than 100.')}
{table(['Run', 'Samples', 'Results file bytes', 'Bytes per sample', 'Peak memory MB', 'CPU seconds'], [[str(x) for x in r] for r in MEASURED])}
{run('size')}
{run('perthread')}
{note('These numbers are for a light plan with tiny responses. Your plan will be different. Measure your own with a short run of 100 and 1000 threads before the big test, the same way.', 'tip')}
''', kw=['CSV', 'XML', 'response data', 'memory per thread', 'measurement'])

K.lesson('lean', 'A lean plan and lean results', f'''
{talk('The JMeter best practices page has a short list that fixes most problems. Run in CLI mode. Use as few listeners as possible, because the minus l file already keeps every result. Never use View Results Tree or View Results in Table in a load test. Save results as CSV, not XML, and only save the fields you need. Use as few assertions as possible. Use the fastest scripting language, which means JSR223 with Groovy. And use one sampler in a loop with a CSV Data Set instead of many copies of the same sampler.')}
{steps('Make a plan lean before the big run', [
    'Disable View Results Tree, View Results in Table, graphs and every listener except what you really need.',
    'Keep assertions only where a wrong page would fool the test, for example one text check per page.',
    'Replace BeanShell elements and the __BeanShell function with JSR223 and Groovy, with Cache compiled script ticked.',
    'Inside Groovy, read variables with <code>vars.get("name")</code>, never <code>${name}</code>, so the cache works.',
    'Put the save settings below in <b>bin/user.properties</b>, which wins over jmeter.properties.',
    'Run with <code>jmeter -n -t plan.jmx -l results.jtl</code> and make the dashboard afterwards.'])}
{cfg('bin/user.properties', LEAN)}
{see('jmeter', 'jm-groovy', 'Groovy and the script cache', 'Data 2.1: why inline ${} compiles a new script each time.')}
''', kw=['best practices', 'listeners', 'CSV output', 'user.properties', 'Groovy', 'BeanShell', 'assertions'])

K.lesson('jvm', 'Java memory and garbage collection', f'''
{talk('The start script of JMeter 5.6.3 sets the heap to 1 GB, uses the G1 garbage collector with a goal of 100 millisecond pauses, and writes a heap dump file if memory runs out. For bigger tests raise the heap, but leave room for the operating system. Keep minimum and maximum the same, so Java does not waste time growing the heap during the test. If the summary lines show strange gaps, turn on the GC log and look for long pauses.')}
{table(['Setting in bin/jmeter (5.6.3)', 'Default', 'When to change'], [
    ['HEAP', '<code>-Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m</code>', 'More threads or big responses. Keep Xms equal to Xmx'],
    ['GC_ALGO', '<code>-XX:+UseG1GC -XX:MaxGCPauseMillis=100 -XX:G1ReservePercent=20</code>', 'Rarely. G1 suits most runs'],
    ['DUMP', '<code>-XX:+HeapDumpOnOutOfMemoryError</code>', 'Keep it, the dump shows what filled the memory'],
    ['VERBOSE_GC', 'empty', 'Set to <code>-Xlog:gc:gc.log</code> to log GC pauses'],
    ['JVM_ARGS', 'empty', 'Extra options added last, they override earlier ones']])}
{term(['$ export HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m"', '$ export VERBOSE_GC="-Xlog:gc:gc.log"', '$ jmeter -n -t plan.jmx -l results.jtl'], 'Linux and macOS, one terminal session')}
{note('On Windows put the same lines in <code>bin\\setenv.bat</code> as <code>set HEAP=-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m</code>. On Linux and macOS use <code>bin/setenv.sh</code> with export lines.', 'tip')}
''', kw=['HEAP', 'G1GC', 'MaxGCPauseMillis', 'heap dump', 'VERBOSE_GC', 'JVM_ARGS'])

K.lesson('os', 'The operating system and the network', f'''
{talk('Every connection uses a file handle and a local port on the JMeter machine. Thousands of threads can run out of either. On Linux, check the open file limit with ulimit minus n and the port range in ip local port range. Our build machine showed 20000 open files and ports 32768 to 60999, which is 28232 ports. A closed connection waits in TIME WAIT for a while before its port can be used again, so very fast tests with new connections can run out. Keep alive in the HTTP Request, which is on by default, reuses connections and avoids most of this.')}
{table(['Limit', 'Check on Linux', 'Raise it'], [
    ['Open files', '<code>ulimit -n</code>', '<code>ulimit -n 65535</code> in the shell, or nofile in /etc/security/limits.conf'],
    ['Local ports', '<code>cat /proc/sys/net/ipv4/ip_local_port_range</code>', '<code>sysctl -w net.ipv4.ip_local_port_range="1024 65535"</code>'],
    ['Reuse ports in TIME_WAIT', '<code>sysctl net.ipv4.tcp_tw_reuse</code>', '<code>sysctl -w net.ipv4.tcp_tw_reuse=1</code>'],
    ['Network card', '<code>sar -n DEV 1</code> during the run', 'A faster network, or more machines']])}
{note('Windows uses the dynamic port range 49152 to 65535 by default. See it with <code>netsh int ipv4 show dynamicport tcp</code>.', 'tip')}
{gotcha('Use KeepAlive ticked in the HTTP Request (the default) unless you really want a new connection every time. New connections cost ports, CPU and TLS handshakes on both sides.')}
''', kw=['ulimit', 'file handles', 'ephemeral ports', 'TIME_WAIT', 'tcp_tw_reuse', 'KeepAlive'])

K.lesson('scale', 'How many threads per machine', f'''
{talk('There is no fixed number. A light plan with think time can run a few thousand threads on one machine. A heavy plan with big pages, many assertions and no think time may manage only a few hundred. The honest way is to measure. Run 10 minutes with a part of the load on one machine, watch CPU, memory and GC, and compare the response times with a tiny run of a few threads. If they match and the machine stays under 75 percent, add threads. When it stops being calm, that is your number per machine, and the rest goes to more machines.')}
{steps('Find the number for your plan', [
    'Run 10 threads and note the median response time of each label.',
    'Run 25 percent of the target load on one machine for 10 minutes. Watch CPU, memory and GC.',
    'Raise the threads in steps while the machine stays under 75 percent CPU and memory.',
    'If medians grow while server metrics stay calm, the generator is the limit. Stop there.',
    'Divide the total users by this number to know how many machines you need.'])}
{see('jmeter', 'jm-distributed', 'More machines', 'Run 2.1: one controller and many load servers.')}
{see('jmeter', 'jm-cloud', 'Cloud load generators', 'Pro 4: Docker, Kubernetes and managed services.')}
''', kw=['threads per machine', 'calibration', 'scale out'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs a heavy plan in the GUI and trusts the numbers. A student uses CLI mode and drops View Results Tree. A professional sets HEAP, saves lean CSV results, uses Groovy with the cache and watches the generator during the run. An expert measures the cost per thread and per sample, tunes the operating system, and knows exactly how many threads one machine can drive honestly.')}
{ladder(
    '<p>CLI mode instead of the GUI.</p>',
    '<p>No heavy listeners, CSV results, few assertions.</p>',
    '<p>HEAP, GC log, Groovy with cache, user.properties for save settings.</p>',
    '<p>Measured cost per thread and sample, OS limits raised, calibrated threads per machine.</p>')}
{grow('Disable heavy listeners and run in CLI.', 'Move the save settings to user.properties.', 'Measure 100 and 1000 threads and find your number per machine.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The generator</b> must stay under about 75 percent CPU and memory, or its delays end up in your results.',
    '<b>Lean</b>: CLI, few listeners, CSV results with only needed fields, few assertions, Groovy with cache.',
    '<b>Measured</b>: XML 229 bytes per sample against CSV 98, and about 0.24 MB per extra thread for a light plan.',
    '<b>JVM</b>: HEAP with Xms equal to Xmx, G1 by default, GC log for strange pauses.',
    '<b>OS</b>: open files, local ports, TIME_WAIT, and KeepAlive.'],
    'Pro 4: JMeter in the cloud.')}
{files('Two tasks: size the results file, and count threads for a heap.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which listener must never be used in a load test?', ['Simple Data Writer', 'View Results Tree', 'Backend Listener', 'None'], 1, 'View Results Tree.', 'It keeps every response.')
K.quiz('e', 'Which result format is smaller?', ['XML', 'CSV', 'Both same', 'JSON'], 1, 'CSV.', '98 against 229 bytes per sample here.')
K.quiz('e', 'Where should your own save settings go?', ['jmeter.properties', 'bin/user.properties', 'The jmx', 'system.properties only'], 1, 'user.properties.', 'It wins over jmeter.properties.')
K.quiz('m', 'Why Groovy instead of BeanShell?', ['Nicer name', 'Groovy scripts can be compiled and cached, BeanShell cannot', 'BeanShell is not installed', 'No reason'], 1, 'Compilable.', 'Best practices 16.12.')
K.quiz('m', 'The default garbage collector in the 5.6.3 start script is', ['Serial', 'G1', 'ZGC', 'None'], 1, 'G1.', 'With MaxGCPauseMillis=100.')
K.quiz('m', 'Why keep -Xms equal to -Xmx?', ['It is shorter', 'Java does not spend time growing the heap during the test', 'It saves disk', 'It is required'], 1, 'No growing.', 'Steady memory.')
K.quiz('m', 'Healthy load engine CPU and memory, as Azure Load Testing puts it', ['Under 100 percent', 'Under 75 percent on average', 'Over 90 percent', 'Exactly 50 percent'], 1, '75 percent.', 'A good rule for any generator.')
K.quiz('h', 'Connect times are high, server is calm, thousands of new connections per second. Suspect', ['The database', 'Running out of local ports or file handles on the generator', 'Think time', 'APDEX'], 1, 'Ports and handles.', 'Use KeepAlive, raise limits.')
K.quiz('h', 'Median response grows when you add threads, but server CPU is low. Most likely', ['Server is slow', 'The JMeter machine is the limit', 'Network is perfect', 'The plan is wrong'], 1, 'Generator.', 'Calibrate threads per machine.')
K.quiz('h', 'Inside a cached Groovy script, read a variable with', ['${name}', 'vars.get("name")', '%name%', '$name'], 1, 'vars.get.', 'Inline ${} breaks the cache.')
K.quiz('x', 'Interview: how do you make sure JMeter is not the bottleneck?', ['Use the GUI', 'CLI mode, lean listeners and results, Groovy, enough heap, OS limits, and watch the generator under 75 percent while comparing with a small baseline run', 'Buy a big server', 'Ignore it'], 1, 'Tune and watch.', 'Measure per machine.')

K.calc('e', '500 samples per second for 2 hours. How many samples?', '3600000', 'Rate × seconds.', ['2 hours = 7200 s.', '500 × 7200.', eq('3,600,000 samples')], check=3600000)
K.calc('e', 'CSV is 98 bytes per sample, XML 229. How many times bigger is XML?', '2.34', 'Divide.', ['229 ÷ 98.', '= 2.34.', eq('about 2.3 times')], check=2.34)
K.calc('m', '100 threads used 204 MB, 1000 threads 416 MB. MB per extra thread?', '0.236', 'Difference ÷ difference.', ['416 minus 204 = 212 MB.', '1000 minus 100 = 900 threads.', eq('212 ÷ 900 = 0.236 MB')], check=0.236)
K.calc('m', 'Heap 4 GB, use 75 percent, base 180 MB, 0.236 MB per thread. Threads?', '12254', '(heap × 0.75 minus base) ÷ per thread.', ['4096 × 0.75 = 3072 MB.', '3072 minus 180 = 2892.', eq('2892 ÷ 0.236 = about 12254')], check=12254)
K.calc('h', '2000 samples per second, 1.5 ms CPU each, 4 cores. CPU percent?', '75', 'rate × ms ÷ (1000 × cores).', ['2000 × 1.5 = 3000 ms of CPU each second.', '4 cores give 4000 ms.', eq('3000 ÷ 4000 = 75 percent')], check=75)
K.calc('h', 'Ports 32768 to 60999. How many local ports?', '28232', 'Count both ends.', ['60999 minus 32768 = 28231.', 'Add 1 to count both ends.', eq('28232 ports')], check=28232)

K.assign('size', 'e', 'Size the results file',
         '<p>Write <code>gigabytes(rate, hours, bytes_per_sample)</code>. Return the size of the results file in GB (1 GB = 1024<sup>3</sup> bytes), rounded to 2 decimals.</p>',
         '''
def gigabytes(rate, hours, bytes_per_sample):
    # your code here
    pass
''', [('gigabytes(500, 2, 98)', 0.33), ('gigabytes(500, 2, 229)', 0.77), ('gigabytes(1000, 10, 322)', 10.8)],
         '''
def gigabytes(rate, hours, bytes_per_sample):
    return round(rate * hours * 3600 * bytes_per_sample / 1024 ** 3, 2)
''', 'Samples times bytes.', '<p>Check the disk before a long soak test.</p>')
K.assign('threads', 'm', 'Threads for a heap',
         '<p>Write <code>max_threads(heap_gb, base_mb, mb_per_thread)</code>. Use 75 percent of the heap, take away the base, and return how many whole threads fit.</p>',
         '''
def max_threads(heap_gb, base_mb, mb_per_thread):
    # your code here
    pass
''', [('max_threads(1, 180, 0.236)', 2491), ('max_threads(4, 180, 0.236)', 12254), ('max_threads(2, 200, 2)', 668)],
         '''
def max_threads(heap_gb, base_mb, mb_per_thread):
    usable = heap_gb * 1024 * 0.75 - base_mb
    return int(usable / mb_per_thread)
''', 'Usable memory divided by the cost of one thread.', '<p>Then confirm with a real run.</p>')

K.must('Generator health', 'Keep JMeter CPU and memory under about 75 percent. Compare with a small baseline run to spot generator delays.')
K.must('Lean plan', 'CLI, no View Results Tree, few listeners and assertions, CSV results, only needed fields, Groovy with cache.')
K.must('user.properties', 'Own settings in bin/user.properties, which supersedes jmeter.properties. jmeter.save.saveservice.* for results.')
K.must('JVM', 'HEAP default -Xms1g -Xmx1g. G1 with MaxGCPauseMillis=100. Xms = Xmx. VERBOSE_GC for a GC log. Heap dump on OOM.')
K.must('OS', 'ulimit -n, ip_local_port_range, tcp_tw_reuse, KeepAlive on. Calibrate threads per machine by measuring.')

T = K.topic(
    slug='jm-tuning', topic='jm-tuning', step=(3, 'Tune the load generator', 'jm-p3', 'Keep JMeter itself fast and honest: lean plans, results, Java memory, the operating system and threads per machine.', 'Analysis and pro skills'),
    title='Tuning JMeter: lean plans, memory, OS limits', short='Tuning', badge='3.1', minutes=35,
    lead='When JMeter becomes the bottleneck, real measurements of what costs what, the best practices list, user.properties, HEAP and G1, OS limits for ports and files, and calibrating threads per machine.',
    desc='JMeter tuning, best practices, reduce resource requirements, CSV vs XML results, user.properties, saveservice, HEAP, G1GC, heap dump, ulimit, ephemeral ports, TIME_WAIT, threads per machine',
    summary='Make one JMeter machine produce honest load, and know how many threads it can drive.',
    keywords=['tuning', 'best practices', 'HEAP', 'user.properties', 'threads per machine'],
    recap='<p>Lean plans and results, Groovy with cache, enough heap, raised OS limits, and a measured number of threads per machine kept under 75 percent.</p>',
    added='2026-12-04')
