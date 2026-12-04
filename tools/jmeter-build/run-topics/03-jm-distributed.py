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
{talk('One laptop can usually run a few hundred to a couple of thousand simple threads before its CPU, memory or network become the limit. A big sale or an exam result day can need tens of thousands. Then JMeter can control many load machines from one place. The machine you type on is the controller, sometimes called the client or master. The load machines run jmeter-server and are called servers, or workers. The controller sends the plan to every server, each server runs it, and the results flow back to the controller. In the animation, see how the user count grows with every server.')}
{viz('jmdist')}
{note('The manual says it in bold: JMeter does not distribute the load between servers, each runs the full test plan. So 1000 threads on 6 servers gives 6000 threads. Plan the threads per server, not in total.', 'warn')}
{run('users')}
''', kw=['distributed testing', 'remote testing', 'controller', 'jmeter-server', 'load generator', 'total users'])

K.lesson('setup', 'Set up the servers, step by step', f'''
{talk('Every machine needs the same JMeter version and the same Java version. The plan is sent by the controller, but data files like CSV are not, so copy them to every server, in the same folder path. Since JMeter 4.0 the connection between controller and servers uses RMI over SSL, so either create one keystore and copy it everywhere, or switch SSL off on a private test network. Fix the ports so firewalls can allow them.')}
{steps('Prepare each load server (Linux shown, Windows uses .bat)', [
    'Install the same Java and the same JMeter version as the controller. Check with <code>java -version</code> and <code>jmeter -v</code>.',
    'Copy CSV and other data files to the same path as on the controller.',
    'Pick fixed ports in <code>bin/user.properties</code>: <code>server_port=1099</code> and <code>server.rmi.localport=50000</code>.',
    'Choose SSL. Easy, private network only: add <code>server.rmi.ssl.disable=true</code> on every machine. Safer: run <code>bin/create-rmi-keystore.sh</code> once, answer <b>rmi</b> for the first and last name, and copy <code>rmi_keystore.jks</code> into bin of every machine.',
    'Open the firewall for ports 1099 and 50000 from the controller.',
    'Start the server: <code>bin/jmeter-server</code> (Windows <code>bin\\jmeter-server.bat</code>). It prints the port it listens on.'])}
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
''', kw=['jmeter-server', 'remote_hosts', 'server_port', 'server.rmi.localport', 'client.rmi.localport', 'RMI SSL', 'create-rmi-keystore', 'firewall'])

K.lesson('real', 'A real run: two servers on one machine', f'''
{talk('To try it without three computers, run two servers on one machine with different ports, as we did while building this chapter. Server one listens on 1099 and server two on 1100, both with SSL off. The controller sends the plan with minus capital R and both addresses, sets 3 users on every server with minus capital G, and stops the servers at the end with minus capital X. The plan has 3 samplers and 5 loops, so each server made 3 times 5 times 3, that is 45 samples, and the results file got 90. Thread names start with the server address, so you can tell them apart.')}
{jplan('dist', 'Distributed shoppers (users from a property)', DIST, notes=[
    ('Shoppers', 'Number of Threads ${__P(users,3)}. -Gusers=3 sets it on every server.'),
    ('Who am I', 'Logs the server port and thread number in the server jmeter.log.')], run=False)}
{term(SERVER, 'Terminal 1: server one (server two is the same with 1100 and 50002)')}
{term(CLIENT, 'Terminal 3: the controller')}
{table(['What we saw', 'Why'], [
    ['90 rows in dist.jtl, 45 per server', '2 servers &times; 3 users &times; 5 loops &times; 3 samplers'],
    ['Thread names like 127.0.0.1:1100-Shoppers 1-1', 'Each server adds its address in front'],
    ['summary + 87 in 00:00:00 = 2558.8/s', 'StrippedBatch mode sent the samples in one batch at the end, so this one window looks huge. Trust the = line and the results file'],
    ['Exiting remote servers', '-X asked both servers to stop']])}
''', kw=['real distributed run', '-R', '-G', '-X', 'SERVER_PORT', 'thread names'])

K.lesson('modes', 'How results come back: sender modes', f'''
{talk('Every sample made on a server has to travel back to the controller. With many servers that is a lot of data, and the controller can become the slowest part of the test. The mode property on the controller decides how. The default since JMeter 2.9 is StrippedBatch: the response body of good samples is dropped and samples are sent in batches of 100 or every 60 seconds. That is why live summary lines can look jumpy in distributed runs.')}
{table(['mode', 'What it does', 'Use it'], [
    ['StrippedBatch (default)', 'Drops bodies of good samples, sends batches by count or time', 'Almost always'],
    ['Standard', 'Sends every sample at once with all data', 'Small tests, debugging'],
    ['Batch', 'Batches with bodies kept', 'Rarely'],
    ['Statistical', 'Sends summaries per thread group and label', 'Huge tests where only totals matter'],
    ['Asynch, StrippedAsynch', 'A queue and a worker thread send results, threads do not wait', 'Fast tests with many samples'],
    ['Hold, DiskStore', 'Keep results until the end', 'Hold is discouraged, it uses a lot of memory']])}
{cfg('Batch thresholds (set on the servers)', [
    ('num_sample_threshold', '100', 'Samples per batch'),
    ('time_threshold', '60000', 'Or send after this many ms')])}
{gotcha('Stripped modes remove the response body of successful samples. Anything that reads a response on the controller side, like View Results Tree, sees no body for good samples. Extractors and assertions still work, because they run on the servers.')}
''', kw=['mode', 'StrippedBatch', 'Standard', 'Statistical', 'Asynch', 'num_sample_threshold', 'time_threshold'])

K.lesson('alt', 'Pitfalls, and the simpler alternative', f'''
{talk('Distributed mode is handy, but the manual also says remote mode uses more resources than running the same number of independent CLI tests. Many teams therefore start the same CLI command on every load machine at the same time, each writing its own results file, then join the files and build one report with minus g. Tools like Docker, Kubernetes or a cloud service do exactly that for you.')}
{table(['Problem', 'Cause', 'Fix'], [
    ['Connection refused to server', 'jmeter-server not running, wrong port, firewall', 'Check the port printed by jmeter-server, open 1099 and server.rmi.localport'],
    ['Server answers, but results never arrive', 'Return connection blocked, or wrong address on servers with two network cards', 'Fix client.rmi.localport, set -Djava.rmi.server.hostname=its own IP on each server'],
    ['SSL handshake or keystore errors', 'Keystore missing or expired after 7 days', 'Recreate rmi_keystore.jks and copy it, or disable SSL on a private network'],
    ['Far more load than planned', 'Threads multiplied by servers', 'Threads per server with -Gusers'],
    ['File not found on a server', 'CSV files are not sent', 'Copy data files to every server'],
    ['Controller slow or out of memory', 'Too many results coming back', 'Keep StrippedBatch, fewer listeners, or independent CLI runs']])}
{run('merge')}
{term(['$ head -1 run1.jtl > merged.jtl', '$ tail -q -n +2 run1.jtl run2.jtl run3.jtl >> merged.jtl', '$ jmeter -g merged.jtl -o report'], 'Join results from three machines on Linux or macOS')}
{see('jmeter', 'jm-cloud', 'JMeter in containers and the cloud', 'Pro 4: Docker, Kubernetes and cloud load services.')}
''', kw=['independent CLI runs', 'merge results', 'java.rmi.server.hostname', 'pitfalls', 'connection refused'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs two servers on one machine and sees the user count double. A student sets ports, SSL and data files on real machines. A professional plans threads per server, keeps the controller light and checks every server is healthy. An expert decides between remote mode and independent runs, and automates the whole fleet with containers.')}
{ladder(
    '<p>Two local servers, -R, -G, -X.</p>',
    '<p>Same versions, fixed ports, keystore or SSL off, data files copied.</p>',
    '<p>Threads per server, StrippedBatch, watched load machines, no heavy listeners.</p>',
    '<p>Remote mode or independent runs by need, containers and cloud fleets.</p>')}
{grow('Run two servers locally.', 'Run one test on three real machines.', 'Run independent CLI tests and merge the reports.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
