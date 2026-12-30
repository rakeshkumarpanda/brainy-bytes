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
<h3>The referee who is out of breath</h3>
<p>In a race over five kilometres the referee runs alongside in order to measure the times. For the slow runners this is no problem. Then the quick ones come. The referee gasps, falls behind, and arrives at the finish 20 seconds after the winner. He presses the stopwatch. In the results it says that everybody was slow today. The only one who was slow was the referee.</p>
<p>JMeter is this referee. It runs on a quite ordinary computer, and this computer also has only so many arms and legs. If it has too much to do, then an answer comes in, lies there, and waits until somebody looks at the clock. This waiting is added to the time of the server. And nobody sees it in the numbers.</p>
<p>This is why this chapter is not about the server at all. It is about your own computer.</p>
{viz('jmheap')}
<h3>The budget in the animation</h3>
<p>You have a computer with four cores and 1 GB for JMeter. It is supposed to carry 1,000 users.</p>
<p>JMeter itself needs about 200 MB before anybody comes. Each user costs 0.25 MB: 250. Altogether 450 of 1,024 MB, 44%. Fine.</p>
<p>500 requests per second, each costs 1 ms of arithmetic: 500 ms per second. Spread over four cores 13%. Fine.</p>
<p>Now the second suggestion: 2,000 users with 2 MB each, since the pages are large and are being kept. 200 + 4,000 = 4,200 MB. It is four times too much. JMeter would die after a few minutes with OutOfMemoryError. Then slide the heap up until it fits. You need 6 GB for it to stay under 75%.</p>
<p>And the third: 2,000 per second on two cores. 2,000 ms of work, 2,000 ms available. 100%. It would work just about, and every single number would be wrong.</p>
{table(['Sign that JMeter is the problem', 'Check'], [
    ['CPU of the JMeter machine near 100 percent', 'top or Task Manager during the run'],
    ['java.lang.OutOfMemoryError in jmeter.log', 'Heap too small, too much saved data or listeners'],
    ['Throughput lower than Little’s Law predicts', 'Threads are held back by the generator'],
    ['Connect time high while server metrics are calm', 'Ports, file handles or network of the generator'],
    ['Long pauses in the summary lines', 'Garbage collection, see the GC log']])}
<h3>Why 75 and not 100</h3>
<p>A computer that is at 75% on average is at 100% now and then for a moment. In these moments something is already waiting. Above 75 these moments get more and more frequent. It is like a road: at three quarters full traffic still flows, and then one person brakes. Azure, which runs such machines as a business, uses the same number. Up to 75% they call an engine healthy.</p>
''', kw=['load generator', 'bottleneck', '75 percent', 'OutOfMemoryError', 'engine health'])

K.lesson('measured', 'Real measurements: what costs what', f'''
<h3>Weighing the luggage at home</h3>
<p>Before a flight you can guess how heavy the suitcase is, or you can put it on the scales. Guessing is quicker, and at the counter it gets expensive.</p>
<p>Everybody has an opinion about what makes JMeter slow. &ldquo;XML is slow.&rdquo; &ldquo;Assertions cost a lot.&rdquo; Here it was put on the scales. The same computer, the same page, ten users for ten seconds, each time with one thing changed.</p>
{table(['Run', 'Samples', 'Results file bytes', 'Bytes per sample', 'Peak memory MB', 'CPU seconds'], [[str(x) for x in r] for r in MEASURED])}
<h3>Six rows, read slowly</h3>
<p>The first is the normal case: 2,196 samples, 98 bytes each, 196 MB, 4.2 seconds of processor time.</p>
<p>XML: 229 bytes. More than double. The number of samples is the same, so with ten users it does not get any slower yet. But the file grows, and the processor had a bit more to do as well, 4.9 seconds.</p>
<p>XML with the content of the answers: 322. And this was a tiny page of about a hundred characters. With a real page of 100 KB it would not be 322 but over 100,000 bytes each.</p>
<p>Five checks and a View Results Tree: 98 bytes as before, but 5.2 seconds in place of 4.2. One second more of work for the same 2,171 samples, about a quarter. With ten users nobody notices. With a thousand it is the quarter that you are short of.</p>
<p>100 waiting users: 204 MB. 1,000 waiting users: 416 MB. So 900 more users cost 212 MB. This is the most useful line of all.</p>
<h3>What the results file weighs</h3>
{run('size')}
<p>3.6 million samples, this is an hour with 1,000 per second. As CSV 0.33 GB. As XML 0.77. With the contents 1.08, for the tiny page. For real pages multiply by a hundred. Then the hard disk is full, and a test that was supposed to run overnight stops at half past two.</p>
<h3>What a user weighs</h3>
{run('perthread')}
<p>212 MB ÷ 900 = about 0.24 MB per user. Then JMeter without any users is about 180 MB.</p>
<p>With 1 GB of heap, of which one uses 75%, so 768 MB: 768 minus 180 leaves 588, divided by 0.24 gives about 2,500 users. With 2 GB 5,754, with 4 GB 12,275.</p>
<p>Do not copy these numbers. They are for a plan with one small page. Copy the way: measure with 100, measure with 1,000, subtract, divide. This takes five minutes and gives you the number for your plan.</p>
{note('These numbers are for a light plan with tiny responses. Your plan will be different. Measure your own with a short run of 100 and 1000 threads before the big test, the same way.', 'tip')}
<h3>What the processor says about a single request</h3>
<p>You can get a second useful number out of the table. In the first row there were 2,196 samples and 4.2 seconds of processor time. But a good part of it is only the starting of Java, which costs about the same each time, whether the test is small or large.</p>
<p>So take the last two rows, in the same way as with the memory. 5,435 samples cost 8.5 seconds, 541 cost 4.2. The difference: 4,894 samples and 4.3 seconds. This is about 0.9 ms per sample.</p>
<p>Now you can calculate in advance. One core has 1,000 ms per second. At 0.9 ms each, it manages about 1,100 requests per second, four cores about 4,400, and with 75% of that you are at 3,300. A plan with long scripts may need 5 ms each, and then it is only 600. Put your own number into the animation at &ldquo;CPU ms per sample&rdquo;, and you get your own answer.</p>
''', kw=['CSV', 'XML', 'response data', 'memory per thread', 'measurement'])

K.lesson('lean', 'A lean plan and lean results', f'''
<h3>The rucksack for the mountain</h3>
<p>Before a long hike an experienced walker empties the rucksack on to the floor. Everything. Then she picks up each thing and asks, &ldquo;Do I need you up there?&rdquo; The hairdryer, the second book, three jars of jam. It is not each single thing that is heavy. It is all of them together.</p>
<p>A plan that you have built and tested for weeks is full of jam jars. The View Results Tree with which you looked for errors. The table. The graph that somebody once wanted to see. Five checks on each page. For building they were right. For the big run they have to go.</p>
{steps('Make a plan lean before the big run', [
    'Disable View Results Tree, View Results in Table, graphs and every listener except what you really need.',
    'Keep assertions only where a wrong page would fool the test, for example one text check per page.',
    'Replace BeanShell elements and the __BeanShell function with JSR223 and Groovy, with Cache compiled script ticked.',
    'Inside Groovy, read variables with <code>vars.get("name")</code>, never <code>${name}</code>, so the cache works.',
    'Put the save settings below in <b>bin/user.properties</b>, which wins over jmeter.properties.',
    'Run with <code>jmeter -n -t plan.jmx -l results.jtl</code> and make the dashboard afterwards.'])}
<h3>Going through the six points</h3>
<p>The listeners first, since they bring the most. The results are in the file anyway. Switching off is enough, right mouse button, &ldquo;Disable&rdquo;. You need not delete them. Next month you will want them again.</p>
<p>Then the checks. Not all of them! One per page has to stay, one which notices whether it is the right page. Otherwise you may measure how quickly the server says &ldquo;Error&rdquo;, and be pleased. But &ldquo;contains A&rdquo;, &ldquo;contains B&rdquo; and &ldquo;contains C&rdquo; on the same page are two too many.</p>
<p>BeanShell out, Groovy in. BeanShell reads and translates its script afresh every time. Groovy does it once and remembers it.</p>
<p>And inside Groovy never write ${{name}}. JMeter would put the value in before the script is translated. So with every user it is a new script for Groovy, and the memory for the finished ones is of no use. With vars.get(&ldquo;name&rdquo;) the script always stays the same.</p>
{cfg('bin/user.properties', LEAN)}
<h3>What is in the small file</h3>
<p>It says what is to be written into the results. Format CSV. No contents of the answers. No headers. Yes to the time, the name, the code, success, the bytes, the number of threads. This is what the report needs, and nothing more.</p>
<p>Write it into user.properties and not into jmeter.properties. The latter belongs to the makers and is overwritten with each new version. The first is yours.</p>
{see('jmeter', 'jm-groovy', 'Groovy and the script cache', 'Data 2.1: why inline ${} compiles a new script each time.')}
<h3>Before and after</h3>
<p>Do not just believe that a plan has become leaner. Measure it. Run the old one for one minute with 50 users and note down three numbers from the task manager: processor, memory, size of the results file. Then switch off one thing, and run it again.</p>
<p>You will be surprised, and in both directions. Some things that everybody complains about bring hardly anything. And then there is the one innocent-looking element, a script that reads a file afresh for each user, or a check with a complicated regular expression over a page of 2 MB, and it alone eats up half the processor.</p>
<p>Write the three numbers next to each version. Three lines in a notebook, and next year you will still know why the checks were taken out.</p>
''', kw=['best practices', 'listeners', 'CSV output', 'user.properties', 'Groovy', 'BeanShell', 'assertions'])

K.lesson('jvm', 'Java memory and garbage collection', f'''
<h3>The table in the workshop</h3>
<p>A carpenter works at a table. During work shavings and offcuts pile up. From time to time she stops and sweeps the table clean. With a small table she has to sweep every five minutes. With a large one every hour, but then it takes longer. And while she is sweeping, she does not saw.</p>
<p>Java works like this. The table is the heap. The sweeping is called garbage collection. While it is going on, everything stands still for a moment, and an answer that arrives at just this moment has to wait. In your numbers it looks as if the server had been slow.</p>
{table(['Setting in bin/jmeter (5.6.3)', 'Default', 'When to change'], [
    ['HEAP', '<code>-Xms1g -Xmx1g -XX:MaxMetaspaceSize=256m</code>', 'More threads or big responses. Keep Xms equal to Xmx'],
    ['GC_ALGO', '<code>-XX:+UseG1GC -XX:MaxGCPauseMillis=100 -XX:G1ReservePercent=20</code>', 'Rarely. G1 suits most runs'],
    ['DUMP', '<code>-XX:+HeapDumpOnOutOfMemoryError</code>', 'Keep it, the dump shows what filled the memory'],
    ['VERBOSE_GC', 'empty', 'Set to <code>-Xlog:gc:gc.log</code> to log GC pauses'],
    ['JVM_ARGS', 'empty', 'Extra options added last, they override earlier ones']])}
<h3>What it says there</h3>
<p>HEAP: the size of the table. 1 GB is preset. Xms is the size at the start, Xmx the greatest size. Set both to the same value. Otherwise Java begins small and gets a larger table every few minutes in the middle of the test, and carrying it in costs time.</p>
<p>GC_ALGO: how one sweeps. The kind called G1 sweeps often and briefly and tries not to need more than 100 ms at a time. Leave it as it is.</p>
<p>DUMP: if the memory is full, then a picture of it is saved. Afterwards one can look at what was lying on the table. It is nearly always the contents of answers that a listener has kept.</p>
<p>VERBOSE_GC: write down when you sweep and for how long.</p>
{term(['$ export HEAP="-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m"', '$ export VERBOSE_GC="-Xlog:gc:gc.log"', '$ jmeter -n -t plan.jmx -l results.jtl'], 'Linux and macOS, one terminal session')}
<h3>Three lines for the big day</h3>
<p>4 GB, both values the same. A log of the sweeping. Then the test.</p>
<p>Afterwards look into gc.log. Each line is one pause. If it says &ldquo;3.2ms&rdquo;, &ldquo;5.1ms&rdquo;, &ldquo;4.8ms&rdquo;, everything is fine. If there is a &ldquo;1,850ms&rdquo; in between, then your whole test stood still for nearly two seconds, and you will find a peak in the dashboard at just this moment which has nothing to do with the server.</p>
<h3>Bigger is not always better</h3>
<p>If your computer has 8 GB, do not give 8 to JMeter. The operating system needs some, and so do the browser and the network. If there is too little, the computer begins to put things on the hard disk, and then everything becomes a hundred times slower. Half is a good value. 4 of 8, 8 of 16.</p>
{note('On Windows put the same lines in <code>bin\\setenv.bat</code> as <code>set HEAP=-Xms4g -Xmx4g -XX:MaxMetaspaceSize=256m</code>. On Linux and macOS use <code>bin/setenv.sh</code> with export lines.', 'tip')}
''', kw=['HEAP', 'G1GC', 'MaxGCPauseMillis', 'heap dump', 'VERBOSE_GC', 'JVM_ARGS'])

K.lesson('os', 'The operating system and the network', f'''
<h3>The hotel with 28,000 room keys</h3>
<p>A hotel has a board with keys. Each guest gets one. When they leave, the room has to be aired for a minute before the key is hung up again. With 28,000 keys this is never a problem, one would think. Until a coach company lets a new group come every second, and each guest stays for only ten seconds. At some point the board is empty, although hardly anybody is in the hotel. All the rooms are being aired.</p>
<p>Each connection that JMeter opens needs such a number, a port. On the computer on which this was built there are the ones from 32768 to 60999, so 28,232. After a connection has been closed, the number is blocked for a while, usually for 60 seconds. This is called TIME_WAIT.</p>
<h3>Calculating it once</h3>
<p>28,232 numbers, 60 seconds of airing: 28,232 ÷ 60 = 470 new connections per second. More is not possible in the long run to the same address. With 500 per second it goes well for the first minute, and then the errors begin, &ldquo;Cannot assign requested address&rdquo;. Everybody looks at the server. It is bored.</p>
{table(['Limit', 'Check on Linux', 'Raise it'], [
    ['Open files', '<code>ulimit -n</code>', '<code>ulimit -n 65535</code> in the shell, or nofile in /etc/security/limits.conf'],
    ['Local ports', '<code>cat /proc/sys/net/ipv4/ip_local_port_range</code>', '<code>sysctl -w net.ipv4.ip_local_port_range="1024 65535"</code>'],
    ['Reuse ports in TIME_WAIT', '<code>sysctl net.ipv4.tcp_tw_reuse</code>', '<code>sysctl -w net.ipv4.tcp_tw_reuse=1</code>'],
    ['Network card', '<code>sar -n DEV 1</code> during the run', 'A faster network, or more machines']])}
<h3>The simplest solution is already switched on</h3>
<p>Keep-Alive: the guest keeps the key and goes in and out as often as they like. A connection is opened once and used for a hundred requests. In JMeter the tick is set by default. Leave it there.</p>
{gotcha('Use KeepAlive ticked in the HTTP Request (the default) unless you really want a new connection every time. New connections cost ports, CPU and TLS handshakes on both sides.')}
<h3>The other limit</h3>
<p>&ldquo;Open files&rdquo;. On Linux nearly everything is a file, also a connection. ulimit -n tells you how many you may have at the same time. On some systems it says 1024 there. With 2,000 users the half of them get &ldquo;Too many open files&rdquo;. On the computer here there were 20,000.</p>
<p>This has to be checked before the test and not in the middle of it. Two commands, ulimit -n and the one for the ports, ten seconds. Put them on to your list for the day.</p>
{note('Windows uses the dynamic port range 49152 to 65535 by default. See it with <code>netsh int ipv4 show dynamicport tcp</code>.', 'tip')}
''', kw=['ulimit', 'file handles', 'ephemeral ports', 'TIME_WAIT', 'tcp_tw_reuse', 'KeepAlive'])

K.lesson('scale', 'How many threads per machine', f'''
<h3>How many people does the lift carry</h3>
<p>In the lift it says, &ldquo;8 persons or 630 kg.&rdquo; Somebody determined this. They did not guess, and they did not ask in a forum, &ldquo;How many people does a lift carry?&rdquo; They tried it out with weights, with this lift.</p>
<p>&ldquo;How many users can JMeter do on one computer?&rdquo; is asked every day, and every day somebody answers &ldquo;500&rdquo; or &ldquo;10,000&rdquo;. Both are right, for them. For you only one thing helps: trying it out with your plan on your computer.</p>
{steps('Find the number for your plan', [
    'Run 10 threads and note the median response time of each label.',
    'Run 25 percent of the target load on one machine for 10 minutes. Watch CPU, memory and GC.',
    'Raise the threads in steps while the machine stays under 75 percent CPU and memory.',
    'If medians grow while server metrics stay calm, the generator is the limit. Stop there.',
    'Divide the total users by this number to know how many machines you need.'])}
<h3>An example of the way</h3>
<p>You need 5,000 users. With 10 threads the search takes 40 ms in the median. Note this number, it is your ruler.</p>
<p>Then 1,250 for ten minutes. Processor 30%, memory 40%, search 41 ms. Good. 2,000: processor 48%, 41 ms. Good. 2,500: 61%, 42 ms. 3,000: 78%, 47 ms. The server says that it has not become any slower. So the 5 additional ms come from you. Stop. Your number is 2,500.</p>
<p>5,000 ÷ 2,500 = 2 computers. Better take three. Then each of them is at 40%, and if one fails, you can still finish the test.</p>
<h3>The trick with the second small test</h3>
<p>There is a very elegant way of checking during the big test whether the referee is out of breath. Take a second, bored computer and let it run the same plan with a single user at the same time. If the big one says 900 ms and the small one also says 900, then the server really is slow. If the small one says 45, then the server is quick, and the big one is lying.</p>
<p>This costs you nothing but an old laptop. In arguments between those who test and those who run the server it is worth more than any dashboard.</p>
{see('jmeter', 'jm-distributed', 'More machines', 'Run 2.1: one controller and many load servers.')}
{see('jmeter', 'jm-cloud', 'Cloud load generators', 'Pro 4: Docker, Kubernetes and managed services.')}
''', kw=['threads per machine', 'calibration', 'scale out'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>CLI mode instead of the GUI.</p>',
    '<p>No heavy listeners, CSV results, few assertions.</p>',
    '<p>HEAP, GC log, Groovy with cache, user.properties for save settings.</p>',
    '<p>Measured cost per thread and sample, OS limits raised, calibrated threads per machine.</p>')}
{grow('Disable heavy listeners and run in CLI.', 'Move the save settings to user.properties.', 'Measure 100 and 1000 threads and find your number per machine.')}
<h3>A second example: Mrs Tanaka counts passengers</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A transport company wants to know how many people get on at the central station. Mrs Tanaka gets a folding chair, a clipboard and a pencil. For each person a stroke. In the morning at six it is easy. At half past seven a train comes with 900 people. She makes strokes, does not look up any more, makes strokes. In the evening it says, &ldquo;07:30 to 07:35: 212 people.&rdquo;</p>
<p>In the office they are surprised. &ldquo;Only 212? Then we can shorten the train.&rdquo; The driver of this train laughs so loudly that he can be heard in the corridor.</p>
<p>Mrs Tanaka is annoyed. She had worked as fast as she could, and this was precisely the mistake. The number did not say how many had come. It said how quickly she can draw strokes.</p>
<p>On the next day she thinks about it. What was she carrying around with her? On the form there were eight columns: man, woman, child, luggage, hat, umbrella, direction, time. &ldquo;Who needs the hats?&rdquo; Nobody knew. It had been there since 1987. She crosses out six columns. Only the stroke and the time remain. Now she manages 70 per minute in place of 42.</p>
<p>Next, the pencil. It broke, she sharpened it, and in the meantime 30 people went past. This happened every ten minutes. In the results there were small holes, very regular ones, and somebody in the office had made a theory out of them, &ldquo;The passengers come in waves.&rdquo; She puts five sharpened pencils next to her and sharpens in the break.</p>
<p>And the paper: one sheet had room for 400 strokes, and then she had to fetch a new one from the cupboard. She lays out 20 sheets.</p>
<p>Then she wants to know for certain. She asks her nephew Kenji to sit beside her for an hour with a small clicker which he only has to press. Up to 90 per minute they have the same number. At 110 Kenji has 110 and she has 96. &ldquo;Ninety,&rdquo; she writes on the first page of her pad and underlines it. &ldquo;One person can do 90 per minute. Above that, two.&rdquo;</p>
<p>At half past seven 180 people come per minute. So she asks for two colleagues, and on the third day they are sitting there, each at one staircase, and each is well below 90. Together they count 871.</p>
<p>In the office a young man says, &ldquo;Yesterday it was 212, and today 871. The number of passengers has quadrupled!&rdquo; Mrs Tanaka puts on her coat. &ldquo;No,&rdquo; she says. &ldquo;The pencil has got better.&rdquo;</p>
<p>The train was not shortened. In the following year it got two more carriages.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The computer has 64 GB, it can take anything.&rdquo; The memory is only one of four things. The processor, the ports, and the network card are the others, and the smallest one decides. A strong computer with a limit of 1,024 open files is a computer for 1,000 users. And a computer in a home office with a slow line reaches its limit after 40 users, if each loads 200 KB, no matter how much memory it has. Calculate all four, and do it before you buy anything.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Measure the weight of a user in your own plan. Run it with 100 threads and look at the memory, then with 1,000. Subtract, divide by 900. Then calculate for 75% of your heap how many would fit.</p>
<p>After that ask your computer two questions: how many open files are allowed, and how many ports are there? On Windows the command for the second is netsh int ipv4 show dynamicport tcp. Which of the three numbers, memory, files or ports, is the smallest for you? This one is your real limit.</p>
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
