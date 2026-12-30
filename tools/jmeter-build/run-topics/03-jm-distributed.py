# Run 2.1: distributed (remote) testing. Facts from the JMeter 5.6.3 page Remote (Distributed) Testing (same plan on every
# server, no load split, data files not sent, same JMeter and Java versions, jmeter-server, server.rmi.localport,
# SERVER_PORT, remote_hosts, -r, -R, -G, -X, RMI over SSL since 4.0 with create-rmi-keystore valid 7 days and password
# changeit, server.rmi.ssl.disable, client.rmi.localport, sample sender modes with StrippedBatch the default,
# num_sample_threshold 100, time_threshold 60 seconds). The terminal outputs come from a real run with two jmeter-server
# processes on one machine (ports 1099 and 1100) while building this chapter.
from cvkit import Kit, ladder, note, deep, table, viz, eq, steps
from coreaikit import recap
from pykit import chapter, run, files, grow
from cykit import talk
from jmkit import see, jplan, term, cfg, gotcha, show
import jmx as J

chapter('jm-distributed')
K = Kit()

CLIENT = ['$ jmeter -n -t dist.jmx -l dist.jtl -f -R 127.0.0.1:1099,127.0.0.1:1100 -Gusers=3 -Jserver.rmi.ssl.disable=true -X'] + ['Creating summariser <summary>', 'Created the tree successfully using dist.jmx', 'Configuring remote engine: 127.0.0.1:1099', 'Configuring remote engine: 127.0.0.1:1100', 'Starting distributed test with remote engines: [127.0.0.1:1100, 127.0.0.1:1099] @ <time>', 'Remote engines have been started:[127.0.0.1:1100, 127.0.0.1:1099]', 'Waiting for possible Shutdown/StopTestNow/HeapDump/ThreadDump message on port 4445', 'summary +      3 in 00:00:05 =    0.7/s Avg:    43 Min:    22 Max:    54 Err:     0 (0.00%) Active: 0 Started: 6 Finished: 6', 'summary +     87 in 00:00:00 = 2558.8/s Avg:    67 Min:     0 Max:  1005 Err:     0 (0.00%) Active: 0 Started: 6 Finished: 6', 'summary =     90 in 00:00:05 =   19.7/s Avg:    67 Min:     0 Max:  1005 Err:     0 (0.00%)', 'Tidying up remote @ <time>', 'Exiting remote servers:[ClientJMeterEngine [hostAndPort=127.0.0.1:1100], ClientJMeterEngine [hostAndPort=127.0.0.1:1099]]', 'Exiting remote server:ClientJMeterEngine [hostAndPort=127.0.0.1:1100]', 'Exiting remote server:ClientJMeterEngine [hostAndPort=127.0.0.1:1099]', '... end of run']
SERVER = ['$ SERVER_PORT=1099 jmeter-server -Jserver.rmi.ssl.disable=true -Jserver.rmi.localport=50001 -Djava.rmi.server.hostname=127.0.0.1'] + ['Using local port: 50001', 'Created remote object: UnicastServerRef2 [liveRef: [endpoint:[127.0.0.1:50001](local),objID:[...]]]', 'Starting the test on host 127.0.0.1:1099 @ <time>', 'Finished the test on host 127.0.0.1:1099 @ <time>']

K.code('users', r'''
# JMeter does not split the load: every server runs every thread of the plan
def total_users(servers, threads_in_plan):
    return servers * threads_in_plan
def threads_per_server(goal, servers):
    return -(-goal // servers)          # round up
print("6 servers, plan has 1000 threads ->", total_users(6, 1000), "users (the manual's own example)")
for goal, servers in [(600, 3), (1000, 4), (2500, 6)]:
    t = threads_per_server(goal, servers)
    print(f"want {goal} on {servers} servers -> -Gusers={t} gives {total_users(servers, t)}")
''')

K.code('merge', r'''
# Independent CLI runs on many machines, then one report: join the CSV files and keep one header
a = ["timeStamp,elapsed,label,success", "1000,21,Home,true", "1100,22,Search,true"]
b = ["timeStamp,elapsed,label,success", "1005,23,Home,true", "1120,800,Search,false"]
merged = a[:1] + a[1:] + b[1:]
for line in merged:
    print(line)
print("rows:", len(merged) - 1, "-> then: jmeter -g merged.jtl -o report")
''')

DIST = J.plan('Distributed shoppers', [
    J.defaults('localhost', 8080),
    J.group('Shoppers', '${__P(users,3)}', ramp=1, loops=5, kids=[
        J.http('Home', '/'), J.http('Search', '/api/products?q=${__P(word,o)}'),
        J.jsr_sampler('Who am I', 'log.info("server " + props.get("server_port") + " thread " + ctx.getThreadNum()); return "ok"'),
        J.timer(200)])])

K.lesson('why', 'When one machine is not enough', f'''
<h3>One caller is not enough</h3>
<p>A radio station wants to know whether its telephone system can stand the big prize draw. One person sits down and dials, again and again, as quickly as they can. After an hour their finger hurts, and the system has not even noticed. So they fetch friends. Ten people, each with a telephone, all with the same slip of paper: &ldquo;Dial this number 200 times.&rdquo;</p>
<p>One computer with JMeter is one person with one telephone. It gets astonishingly far, some hundred to a few thousand simple users. But at some point its own processor is at 100%, or its line is full, and then it is no longer measuring the server but itself.</p>
<p>Then you take several computers. One of them gives the orders, it is called the controller. The others do the work. On them a small program is running, jmeter-server, which waits for instructions.</p>
{viz('jmdist')}
<h3>The mistake with the slip of paper</h3>
<p>In the animation the plan says 200 users and there are three helpers. Each of them gets the complete slip, so 200 each.</p>
<p>3 × 200 = 600</p>
<p>Now take the second suggestion. Somebody wants 1,000 altogether, writes 1,000 into the plan, and takes five helpers. How many come? 5,000. JMeter does not divide. It copies.</p>
<p>Imagine the ten friends at the telephone. If &ldquo;2,000 calls&rdquo; is written on the slip and you hand it out to ten, then there will be 20,000 calls. Nobody will ask whether you meant altogether.</p>
<p>This mistake is really made, and it is expensive. Somebody wants to test carefully with 1,000 and brings a system down with 5,000.</p>
{note('The manual says it in bold: JMeter does not distribute the load between servers, each runs the full test plan. So 1000 threads on 6 servers gives 6000 threads. Plan the threads per server, not in total.', 'warn')}
{run('users')}
<h3>Calculating the other way round</h3>
<p>You know how many you want altogether, and you divide it yourself. 600 on 3 is 200 each. 1,000 on 4 is 250. 2,500 on 6 is 416.67, so 417 each, and then it is 2,502. Two too many do not hurt anybody. Write down the real number in the report and not the one you wanted.</p>
<h3>When do you need the second one</h3>
<p>There is a simple way of finding out, and you do not need any network for it. Run your test on one computer with half of the users and note the times. Then with all of them. Watch the processor and the memory of your own computer while you are doing so.</p>
<p>If your own processor stays under about 75% and the memory is not full, then the computer is not the problem. If the times rise all the same, then it is the server, and this is what you wanted to find out.</p>
<p>If your processor is at 100%, stop. From now on the numbers are no longer to be trusted, since the stopwatch itself is out of breath. First make the plan leaner: listeners off, heavy checks out. In many cases it falls from 100 to 40, and there is room again. If not, now is the time for a second one.</p>
''', kw=['distributed testing', 'remote testing', 'controller', 'jmeter-server', 'load generator', 'total users'])

K.lesson('setup', 'Set up the servers, step by step', f'''
<h3>Preparing the helpers</h3>
<p>Before the friends come, somebody has to prepare the rooms. Each needs the same telephone, the same slip, the same list of numbers. And there has to be a line on which you can say, &ldquo;Now!&rdquo;</p>
{steps('Prepare each load server (Linux shown, Windows uses .bat)', [
    'Install the same Java and the same JMeter version as the controller. Check with <code>java -version</code> and <code>jmeter -v</code>.',
    'Copy CSV and other data files to the same path as on the controller.',
    'Pick fixed ports in <code>bin/user.properties</code>: <code>server_port=1099</code> and <code>server.rmi.localport=50000</code>.',
    'Choose SSL. Easy, private network only: add <code>server.rmi.ssl.disable=true</code> on every machine. Safer: run <code>bin/create-rmi-keystore.sh</code> once, answer <b>rmi</b> for the first and last name, and copy <code>rmi_keystore.jks</code> into bin of every machine.',
    'Open the firewall for ports 1099 and 50000 from the controller.',
    'Start the server: <code>bin/jmeter-server</code> (Windows <code>bin\\jmeter-server.bat</code>). It prints the port it listens on.'])}
<h3>Why each point is there</h3>
<p>The same version. If one of them has an older JMeter, it perhaps does not understand a part of the plan. The messages that come then are strange and do not mention the version. So check first.</p>
<p>The data files. The plan is sent, the lists are not. This is the most frequent reason for &ldquo;File not found&rdquo;. Put them into the same folder on each computer. And give each its own part, otherwise three times the same customer signs in.</p>
<p>Fixed ports. Normally Java chooses a door at random. A firewall does not like that. It wants to know which door it should open. So give the door a number.</p>
<p>SSL. The controller and the helpers talk to each other, and since version 4 this has been encrypted. For it they need a common key, which you make once and then copy to all of them. On a closed test network one may switch it off. On any other, one may not, since whoever can speak to a jmeter-server can have it carry out any script whatever. It is an open door into this computer. So never leave a jmeter-server running on a machine that can be reached from the internet, and switch it off after the test.</p>
{steps('Prepare and start from the controller', [
    'List the servers in <code>bin/user.properties</code> with the remote_hosts line shown below, or use -R on the command line.',
    'Use the same SSL choice as the servers.',
    'If the servers must connect back through a firewall, fix <code>client.rmi.localport</code> too. JMeter opens up to three ports starting there.',
    'Start: <code>jmeter -n -t shop.jmx -l results.jtl -r -Gusers=200 -X</code>. -r uses remote_hosts, -G sends a property to every server, -X stops the servers at the end.',
    'The results file and the report are made on the controller.'])}
{term(['remote_hosts=10.0.0.11,10.0.0.12,10.0.0.13'], 'bin/user.properties on the controller')}
{cfg('Distributed settings', [
    ('remote_hosts', '10.0.0.11,10.0.0.12', 'Controller. Same as -R on the command line'),
    ('server_port', '1099', 'Server. Or the SERVER_PORT environment variable'),
    ('server.rmi.localport', '50000', 'Server. Fixed port instead of a random one'),
    ('client.rmi.localport', '60000', 'Controller. Base port for results coming back'),
    ('server.rmi.ssl.disable', 'true', 'All machines. Only on a private test network'),
    ('server.rmi.ssl.keystore.file', 'rmi_keystore.jks', 'All machines, when SSL is on. The key from create-rmi-keystore is valid for 7 days, password changeit'),
    ('server.exitaftertest', 'true', 'Server stops after one test. Same as -X from the controller')])}
<h3>G and not J</h3>
<p>A small letter with large consequences. -Jusers=200 sets the value only on your own computer, the controller. It does not take part itself. The helpers do not hear about it and take the emergency setting from the plan, perhaps 1. You believe that you are testing with 600, and it is 3.</p>
<p>-Gusers=200 is &ldquo;global&rdquo;, it is sent to all of them. If your distributed test looks far too harmless, then look at this letter first.</p>
<h3>A rehearsal before the great day</h3>
<p>Do not try out all of this for the first time on the evening on which it counts. Make a rehearsal with one user per helper and one round. What you want to know is not how fast it is but whether everybody reports.</p>
<p>Go through four questions. Did each helper print a line saying that a test was starting? Do the names of all of them occur in the results? Is the number of samples the one you calculated? And are there any lines with &ldquo;File not found&rdquo;?</p>
<p>If all four are right, raise it to a tenth of the load. Now look at the controller. How busy is its processor? It is supposed to be bored. If it is already at half its strength with a tenth, then it will be overwhelmed with the whole.</p>
<p>Only then the full load. The rehearsal costs a quarter of an hour. The alternative is that at eight in the evening, with twelve people on the line, somebody asks, &ldquo;Why does number 7 not say anything?&rdquo;</p>
''', kw=['jmeter-server', 'remote_hosts', 'server_port', 'server.rmi.localport', 'client.rmi.localport', 'RMI SSL', 'create-rmi-keystore', 'firewall'])

K.lesson('real', 'A real run: two servers on one machine', f'''
<h3>Two helpers in the same room</h3>
<p>To try it out you do not need three computers. You can start two helpers on one and the same, with different doors. As a real test it is worthless, since both share the same strength. As a rehearsal it is perfect. You learn all the steps and see all the messages.</p>
{jplan('dist', 'Distributed shoppers (users from a property)', DIST, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,3)}. -Gusers=3 sets it on every server.'),
    ('Who am I', 'Logs the server port and thread number in the server jmeter.log.')], run=False)}
{term(SERVER, 'Terminal 1: server one (server two is the same with 1100 and 50002)')}
{term(CLIENT, 'Terminal 3: the controller')}
<h3>Going through the messages</h3>
<p>In the first window a helper reports, &ldquo;I am listening at port 1099.&rdquo; In the second, not shown here, the other one at 1100. In the third you give the command, with both addresses after -R.</p>
<p>Now calculate beforehand. 2 helpers, 3 users each, 5 rounds, 3 requests:</p>
<p>2 × 3 × 5 × 3 = 90</p>
<p>And it says 90. If it says 45, one of the two did not take part.</p>
{table(['What we saw', 'Why'], [
    ['90 rows in dist.jtl, 45 per server', '2 servers &times; 3 users &times; 5 loops &times; 3 samplers'],
    ['Thread names like 127.0.0.1:1100-Shoppers 1-1', 'Each server adds its address in front'],
    ['summary + 87 in 00:00:00 = 2558.8/s', 'StrippedBatch mode sent the samples in one batch at the end, so this one window looks huge. Trust the = line and the results file'],
    ['Exiting remote servers', '-X asked both servers to stop']])}
<h3>The strange line</h3>
<p>&ldquo;summary + 87 in 00:00:00 = 2558.8/s&rdquo;. 2,558 per second! From two helpers with three users each?</p>
<p>It is a mistake in seeing and not in measuring. The helpers did not report each result individually. They collected them and sent them in one parcel at the end. The controller got 87 results in the same instant and calculated, &ldquo;87 in 0.03 seconds.&rdquo; It is like the post office on the day after a holiday. 87 letters arrive at once, but nobody wrote them all at once.</p>
<p>The line with the equals sign says 19.7 per second over the 5 seconds. This is plausible. And even more precise is the file, in which each result has the time at which it really happened.</p>
<p>So with distributed tests: do not get nervous about the lines during the run. They come in bursts.</p>
<h3>Who was it</h3>
<p>In the results the names look like this: &ldquo;127.0.0.1:1100-Shoppers 1-1&rdquo;. In front there is the address of the helper. This is worth a lot. If one of the ten has a bad line, all its times are slow, and you can see from the name that it is always the same one. Without this you would think that a tenth of the requests were slow, and look for the reason on the server.</p>
''', kw=['real distributed run', '-R', '-G', '-X', 'SERVER_PORT', 'thread names'])

K.lesson('modes', 'How results come back: sender modes', f'''
<h3>Postcards or a parcel</h3>
<p>Your children are at a holiday camp. They could ring you after every single experience. &ldquo;I am now eating an apple.&rdquo; The line would always be busy, and they would hardly have any time left for the camp. Or they write a letter once a week. Or they tell you everything when they come home.</p>
<p>The helpers are in the same position. Each result has to go to the controller. With 10 helpers and 500 results per second each, this is 5,000 messages every second. Then the controller is doing nothing but opening letters.</p>
{table(['mode', 'What it does', 'Use it'], [
    ['StrippedBatch (default)', 'Drops bodies of good samples, sends batches by count or time', 'Almost always'],
    ['Standard', 'Sends every sample at once with all data', 'Small tests, debugging'],
    ['Batch', 'Batches with bodies kept', 'Rarely'],
    ['Statistical', 'Sends summaries per thread group and label', 'Huge tests where only totals matter'],
    ['Asynch, StrippedAsynch', 'A queue and a worker thread send results, threads do not wait', 'Fast tests with many samples'],
    ['Hold, DiskStore', 'Keep results until the end', 'Hold is discouraged, it uses a lot of memory']])}
<h3>The usual setting and what it leaves out</h3>
<p>StrippedBatch has two halves. Batch: in parcels, after 100 results or after a minute. Stripped: the content of good answers is thrown away. You only find out, &ldquo;200, 22 ms, 520 bytes.&rdquo; With bad ones the content stays, since you want to read it.</p>
{cfg('Batch thresholds (set on the servers)', [
    ('num_sample_threshold', '100', 'Samples per batch'),
    ('time_threshold', '60000', 'Or send after this many ms')])}
{gotcha('Stripped modes remove the response body of successful samples. Anything that reads a response on the controller side, like View Results Tree, sees no body for good samples. Extractors and assertions still work, because they run on the servers.')}
<p>This box answers a question that comes up every time. &ldquo;In View Results Tree I see nothing in the answer!&rdquo; You cannot. It has been thrown away on the way. The extractors work all the same, since they run with the helpers, and the helpers have the complete answer.</p>
<h3>When to change it</h3>
<p>Hardly ever. &ldquo;Standard&rdquo; when you are looking for a fault with one or two users, since then you see everything. &ldquo;Statistical&rdquo; with very large tests, when only totals are sent. You then lose the individual values and with them the exact percentiles.</p>
<p>And do not take &ldquo;Hold&rdquo;, although it sounds good. Everything stays in the memory until the end, and if a helper breaks down after two hours, everything is gone.</p>
<h3>A calculation about the post</h3>
<p>Let us work out how much post there is. 10 helpers with 500 results each per second are 5,000 per second. A result without its content has about 300 bytes on the way, so 1.5 MB per second. Any network can do this.</p>
<p>With content, so in Standard mode, and pages of 100 KB it is 5,000 × 100 KB = 500 MB per second. No ordinary network can do this, and the controller cannot either.</p>
<p>So with the wrong setting the test would slow itself down, long before the server has anything to do. And you would see the times rising and look for the reason in the wrong place. This is why the makers changed the usual setting to &ldquo;stripped&rdquo; years ago. If you find an old instruction that recommends Standard, then look at how old it is.</p>
''', kw=['mode', 'StrippedBatch', 'Standard', 'Statistical', 'Asynch', 'num_sample_threshold', 'time_threshold'])

K.lesson('alt', 'Pitfalls, and the simpler alternative', f'''
<h3>Ten friends without a telephone conference</h3>
<p>After the third prize draw the radio station has noticed something. Holding ten people together in a telephone conference is more difficult than the calling itself. One falls out of the line, one cannot hear anything, one has a different time zone. So they do it differently. Each gets the slip and a time: &ldquo;Begin at 20:00.&rdquo; Each writes their own list. The next morning somebody puts the ten lists on top of each other.</p>
<p>Many teams do precisely this with JMeter. No controller, no ports, no keys. On every computer the same normal command, started at the same time. Afterwards the files are put together.</p>
{table(['Problem', 'Cause', 'Fix'], [
    ['Connection refused to server', 'jmeter-server not running, wrong port, firewall', 'Check the port printed by jmeter-server, open 1099 and server.rmi.localport'],
    ['Server answers, but results never arrive', 'Return connection blocked, or wrong address on servers with two network cards', 'Fix client.rmi.localport, set -Djava.rmi.server.hostname=its own IP on each server'],
    ['SSL handshake or keystore errors', 'Keystore missing or expired after 7 days', 'Recreate rmi_keystore.jks and copy it, or disable SSL on a private network'],
    ['Far more load than planned', 'Threads multiplied by servers', 'Threads per server with -Gusers'],
    ['File not found on a server', 'CSV files are not sent', 'Copy data files to every server'],
    ['Controller slow or out of memory', 'Too many results coming back', 'Keep StrippedBatch, fewer listeners, or independent CLI runs']])}
<h3>Going through the table of problems</h3>
<p>Each line in it is an afternoon that somebody has lost.</p>
<p>&ldquo;Connection refused&rdquo;: the helper is not running, the door is wrong, or the firewall says no. In this order.</p>
<p>&ldquo;The server answers, but no results come&rdquo;: the way there is open, the way back is not. The controller has a door of its own for the results, and it has to be open as well. With computers that have two network cards, the helper sometimes gives the wrong address as its own.</p>
<p>&ldquo;Keystore&rdquo;: the key is valid for seven days. A test that worked last week fails today, and nobody has changed anything.</p>
<p>&ldquo;Far more load than planned&rdquo;: the slip of paper.</p>
{run('merge')}
{term(['$ head -1 run1.jtl > merged.jtl', '$ tail -q -n +2 run1.jtl run2.jtl run3.jtl >> merged.jtl', '$ jmeter -g merged.jtl -o report'], 'Join results from three machines on Linux or macOS')}
<h3>Putting the lists together</h3>
<p>Each file has a heading. If you simply put them together, there would be a heading in the middle, and the accountant would stumble over it. So take the first file completely, and from the others everything except the first line. Then one single report from the big one.</p>
<p>The order does not matter. In the output you see that the rows are not sorted by time: 1000, 1100, 1005, 1120. The report sorts them itself.</p>
<p>But the clocks of the computers have to be the same. If one is three minutes slow, then in the report it looks as if there were two waves. On modern systems the clocks set themselves, but look at it once.</p>
{see('jmeter', 'jm-cloud', 'JMeter in containers and the cloud', 'Pro 4: Docker, Kubernetes and cloud load services.')}
<h3>Which of the two ways</h3>
<p>Take the controller if you have two or three computers on the same network and want to see something during the run. Take the independent runs if you have more, if they are far away from one another, or if they are containers. Every service in the cloud does it in the second way.</p>
<p>And before either of them, ask yourself whether you need several at all. Look at the processor of your one computer during the test. If it is at 40%, then a second one brings you nothing.</p>
''', kw=['independent CLI runs', 'merge results', 'java.rmi.server.hostname', 'pitfalls', 'connection refused'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Two local servers, -R, -G, -X.</p>',
    '<p>Same versions, fixed ports, keystore or SSL off, data files copied.</p>',
    '<p>Threads per server, StrippedBatch, watched load machines, no heavy listeners.</p>',
    '<p>Remote mode or independent runs by need, containers and cloud fleets.</p>')}
{grow('Run two servers locally.', 'Run one test on three real machines.', 'Run independent CLI tests and merge the reports.')}
<h3>A second example: the beach clean-up</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>An environmental group wants to clean a stretch of coast, 12 kilometres. Priyanka organises it. In the first year she writes a sheet: &ldquo;Collect 1,000 bags of rubbish,&rdquo; and sends it to five groups along the coast. In her head she divides it, 200 each. On the sheet it does not say so.</p>
<p>In the evening the calls come in. Each group had tried to fill 1,000 bags. Two are completely exhausted, one had driven to the next town to buy more bags, and at the collection point there are 3,800 of them where there was room for 1,000. &ldquo;But it said so on the sheet,&rdquo; says everyone, and they are right.</p>
<p>In the second year it says, &ldquo;200 bags per group.&rdquo; And because she had learned from that, she sends the number separately, by a message to all the leaders, at seven in the morning: &ldquo;Today 150.&rdquo; Once she wrote it only in her own notebook and wondered why everybody still collected 200. This is the difference between -J and -G.</p>
<p>Each group needs its own map with its own stretch. In the first year they had all received the same one. Three groups met on the first kilometre, and nobody went to the last. This is the list that has to be divided.</p>
<p>At first she had asked them to ring her after each bag. After ten minutes her line was busy and stayed busy. The groups were standing on the beach with the telephone at their ear, listening to the engaged tone, and not collecting. Now they send a message every hour: &ldquo;42 bags, no accidents.&rdquo; Only if something special is found, an anchor, a dead seal, do they send a picture at once. This is the parcel, with the full content only for the unusual.</p>
<p>At eleven o&rsquo;clock there are five messages in the same minute. &ldquo;190 bags in one minute!&rdquo; shouts her son. Priyanka laughs. &ldquo;In one hour. They only arrived in one minute.&rdquo;</p>
<p>In the third year there are 30 groups, in three countries. She gives up directing them. Everybody gets the sheet a week before, with a time: Saturday at nine. Nobody rings. In the evening each group sends its list. Her son puts them one under another, removes 29 headings, and adds up. 4,380 bags. On one list the times do not fit, the group had apparently begun before sunrise. It was in Portugal, and there the clocks are different.</p>
<p>In the evening a journalist asks whether it might not have been possible with one large group in one bus. &ldquo;It would have been,&rdquo; says Priyanka, &ldquo;up to about three kilometres.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;With ten computers I get ten times as good a result.&rdquo; You get ten times as much load. The result only becomes better if one computer was too weak before. And ten computers bring ten new sources of errors: versions, clocks, lists, firewalls. Many tests which are run on ten machines would have fitted on one that is well set up. So first make the one good, as you will see in the chapter on tuning. Only then fetch the friends.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Start two helpers on your own computer as in this chapter, and run the small plan. Beforehand write down how many samples there will be. Then set it to 4 users and 10 rounds with -G, and calculate it again. After that make the mistake on purpose: take -J in place of -G. What comes out, and why?</p>
<p>At the end run the same plan twice as two independent commands, put the two files together, and make one report from them. Compare: which of the two ways took you less time to set up?</p>
{recap([
    '<b>Roles</b>: one controller (jmeter -n -R or -r), many servers (jmeter-server).',
    '<b>No split</b>: each server runs all threads. Use -Gusers for threads per server.',
    '<b>Setup</b>: same JMeter and Java, data files copied, fixed ports, keystore or SSL off.',
    '<b>Modes</b>: StrippedBatch by default, batches of 100 or 60 seconds.',
    '<b>Alternative</b>: independent CLI runs, then join files and use -g.'],
    'Run 2.2: live monitoring with InfluxDB and Grafana.')}
{files('Two tasks: users per server and joining results.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The program on each load machine is', ['jmeter-gui', 'jmeter-server', 'rmiregistry only', 'shutdown.sh'], 1, 'Server.', 'jmeter-server.bat on Windows.')
K.quiz('e', 'A plan with 1000 threads on 6 servers makes', ['1000 users', '6000 users', '166 users each', '1006'], 1, 'Multiply.', 'The manual uses this example.')
K.quiz('e', 'Which flag lists the servers on the command line?', ['-r', '-R host1,host2', '-S', '-H'], 1, '-R.', '-r uses remote_hosts.')
K.quiz('m', 'Are CSV files sent to the servers?', ['Yes', 'No, copy them to every server', 'Only small ones', 'Only with -G'], 1, 'Not sent.', 'Same path on every server.')
K.quiz('m', 'Which flag sets a property on every server?', ['-J', '-G', '-D', '-p'], 1, 'Global.', '-Gusers=200.')
K.quiz('m', 'The default sample sender mode is', ['Standard', 'StrippedBatch', 'Hold', 'Statistical'], 1, 'StrippedBatch.', 'Since JMeter 2.9.')
K.quiz('m', 'RMI over SSL is on by default since', ['JMeter 2.0', 'JMeter 4.0', 'JMeter 5.6', 'Never'], 1, '4.0.', 'Create a keystore or disable it.')
K.quiz('h', 'Two jmeter-server processes on one machine need', ['Nothing', 'Different RMI ports, like SERVER_PORT 1099 and 1100', 'Two Java versions', 'Two shops'], 1, 'Ports.', 'As in the real run.')
K.quiz('h', 'Results never come back from a server with two network cards. Try', ['More threads', 'Set -Djava.rmi.server.hostname to the right IP and fix client.rmi.localport', 'Reinstall Java', 'Remove assertions'], 1, 'Address and ports.', 'RMI needs a return path.')
K.quiz('h', 'A summary line shows 2558.8/s for 0 seconds in a distributed run. Why?', ['A bug in the server', 'A batch of samples arrived at once, the window math looks odd', 'The shop was very fast', 'An error'], 1, 'Batching.', 'Trust the = line and the results file.')
K.quiz('x', 'Interview: remote mode or independent CLI runs?', ['Always remote', 'Remote mode for convenience at moderate scale, independent CLI runs with merged results when the controller or network becomes the limit, as the manual notes remote mode costs more', 'Never distribute', 'Use the GUI'], 1, 'Trade off.', 'Containers often run the independent way.')

K.calc('e', '2 servers, 3 users each, 5 loops, 3 samplers. Samples?', '90', 'Multiply.', ['2 &times; 3 &times; 5 &times; 3.', '= 90.', eq('90, as in the real run')], check=90)
K.calc('e', 'Goal 600 users on 3 servers. Threads per server?', '200', 'Divide.', ['600 / 3.', '= 200.', eq('-Gusers=200')], check=200)
K.calc('m', 'Goal 1000 users on 3 servers, rounded up. Threads per server?', '334', 'Round up.', ['1000 / 3 = 333.3.', 'Round up.', eq('334, giving 1002 users')], check=334)
K.calc('m', '50,000 samples per minute in StrippedBatch with batches of 100. Batches per minute?', '500', 'Divide.', ['50000 / 100.', '= 500.', eq('500 batches')], check=500)
K.calc('h', 'Each server handles 1500 threads well. Goal 20,000 users. Servers needed?', '14', 'Divide and round up.', ['20000 / 1500 = 13.3.', 'Round up.', eq('14 servers')], check=14)
K.calc('h', 'Each result is about 300 bytes without bodies. 5,000 samples per second come back. KB per second to the controller?', '1500', 'Multiply.', ['5000 &times; 300 = 1,500,000 bytes.', '/ 1000.', eq('about 1,500 KB per second')], check=1500)

K.assign('per', 'e', 'Threads per server',
         '<p>Write <code>plan(goal, servers)</code>. Return a pair: threads per server, rounded up, and the real total users that gives.</p>',
         '''
def plan(goal, servers):
    # your code here
    pass
''', [('plan(600, 3)', (200, 600)), ('plan(1000, 3)', (334, 1002))],
         '''
def plan(goal, servers):
    per = -(-goal // servers)
    return per, per * servers
''', 'Ceiling division.', '<p>Pass the first number as -Gusers.</p>')
K.assign('join', 'm', 'Join results files',
         '<p>Write <code>join(files)</code>. files is a list of lists of CSV lines, each starting with the same header. Return one list with the header once, then every data line in order.</p>',
         '''
def join(files):
    # your code here
    pass
''', [('join([["h", "a"], ["h", "b", "c"]])', ['h', 'a', 'b', 'c']), ('join([["h"]])', ['h'])],
         '''
def join(files):
    out = files[0][:1]
    for f in files:
        out += f[1:]
    return out
''', 'Keep the first header only.', '<p>Then build one report with jmeter -g.</p>')

K.must('Roles', 'Controller runs jmeter -n -t plan -R hosts (or -r with remote_hosts). Servers run jmeter-server.')
K.must('No split', 'Every server runs the whole plan. Threads per server with ${__P(users)} and -Gusers.')
K.must('Setup', 'Same JMeter and Java, data files copied, server_port and server.rmi.localport fixed, keystore or server.rmi.ssl.disable.')
K.must('Results', 'mode=StrippedBatch default, batches of 100 or 60 s, bodies of good samples dropped. -X stops servers.')
K.must('Alternative', 'Independent CLI runs, join CSV files with one header, then jmeter -g merged.jtl -o report.')

T = K.topic(
    slug='jm-distributed', topic='jm-distributed', step=(2, 'Scale and automate', 'jm-r2', 'Spread load over many machines, watch tests live, and run them in pipelines.', 'Running at scale'),
    title='Distributed testing', short='Distributed', badge='2.1', minutes=40,
    lead='One controller and many jmeter-server machines: why the load is not split, ports, SSL keystores and data files, sender modes, pitfalls, and independent runs with merged results, with a real two server run.',
    desc='JMeter distributed testing, remote testing, controller, jmeter-server, remote_hosts, -R, -r, -G, -X, server_port, server.rmi.localport, client.rmi.localport, RMI SSL, create-rmi-keystore, server.rmi.ssl.disable, StrippedBatch, sample sender mode, merge results',
    summary='Run one plan on many load machines and get one set of results.',
    keywords=['distributed testing', 'jmeter-server', 'remote_hosts', 'RMI', 'StrippedBatch'],
    recap='<p>Every server runs the whole plan, so plan threads per server, keep versions, ports, keys and data files the same everywhere, and keep the controller light.</p>',
    added='2026-12-04')
