# Network 1.2: network detection with Suricata and Zeek. Checked against the Suricata user guide (rules format, EVE
# JSON output, suricata-update, the -T test mode and -r offline pcap mode), the Suricata 8.0.0 release announcement
# (2025), the Zeek documentation (conn.log, dns.log, http.log, ssl.log, files.log, notice.log, zeek -r) and the
# Zeek 8.0.0 feature release (2025), the Community ID flow hashing specification, the Emerging Threats Open ruleset
# description, Security Onion documentation, and MITRE ATT&CK techniques T1071 (application layer protocol),
# T1071.004 (DNS), T1572 (protocol tunnelling) and T1048 (exfiltration over alternative protocol).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-nids')
K = Kit()

K.code('eve', r'''
# Read Suricata EVE JSON alerts and summarise them (made up lines in the real EVE format)
import json
from collections import Counter

eve = """
{"timestamp":"2026-12-02T09:01:12Z","event_type":"alert","src_ip":"10.0.4.21","dest_ip":"203.0.113.50","proto":"TCP","alert":{"signature_id":1000001,"signature":"LAB policy: internal host to blocked domain","severity":2}}
{"timestamp":"2026-12-02T09:02:40Z","event_type":"dns","src_ip":"10.0.4.21","dns":{"rrname":"updates.vendor.example"}}
{"timestamp":"2026-12-02T09:05:03Z","event_type":"alert","src_ip":"10.0.4.21","dest_ip":"203.0.113.50","proto":"TCP","alert":{"signature_id":1000001,"signature":"LAB policy: internal host to blocked domain","severity":2}}
{"timestamp":"2026-12-02T09:07:55Z","event_type":"alert","src_ip":"10.0.4.33","dest_ip":"10.0.3.30","proto":"TCP","alert":{"signature_id":1000002,"signature":"LAB policy: office zone to database port","severity":1}}
""".strip().splitlines()

alerts = [json.loads(l) for l in eve if json.loads(l)["event_type"] == "alert"]
for (sig, sev), n in Counter((a["alert"]["signature"], a["alert"]["severity"]) for a in alerts).most_common():
    print(f"severity {sev}  x{n}  {sig}")
print("Hosts with alerts:", sorted({a["src_ip"] for a in alerts}))
''')

K.code('conn_log', r'''
# Zeek conn.log style records: find long lived and very large outbound connections (made up records)
conns = [  # (uid, orig_h, resp_h, resp_p, duration_s, orig_bytes, resp_bytes)
    ("C1", "10.0.4.21", "198.51.100.9", 443, 2.1, 900, 52_000),
    ("C2", "10.0.4.21", "203.0.113.50", 443, 14_400.0, 3_200, 4_100),
    ("C3", "10.0.3.30", "192.0.2.80", 443, 610.0, 2_400_000_000, 9_000),
    ("C4", "10.0.4.40", "198.51.100.9", 443, 0.8, 700, 30_000),
]
for uid, src, dst, port, dur, out_b, in_b in conns:
    notes = []
    if dur > 3600:
        notes.append(f"long connection ({dur/3600:.1f} h)")
    if out_b > 100_000_000 and out_b > 10 * in_b:
        notes.append(f"large upload ({out_b/1e9:.1f} GB out)")
    if notes:
        print(uid, src, "->", f"{dst}:{port}", "|", ", ".join(notes))
''')

K.code('dns_entropy', r'''
# DNS tunnelling and odd lookups: long names with random looking labels (made up dns.log queries)
import math
from collections import Counter

def entropy(s):
    counts = Counter(s)
    return sum(n / len(s) * math.log2(len(s) / n) for n in counts.values())

queries = ["www.example.com", "mail.google.com", "updates.vendor.example",
           "a9f3k2l0qz8x7v6b5n4m1p0o9i8u7y6t5r.data.example.net",
           "q8w7e6r5t4y3u2i1o0p9a8s7d6f5g4h3j2k1.data.example.net"]
for q in queries:
    first = q.split(".")[0]
    e = entropy(first)
    flag = len(first) > 25 and e > 3.5
    print(f"{q[:48]:50} label_len={len(first):2} entropy={e:.2f}", "-> look closer" if flag else "")
''')

K.code('beacon', r'''
# Beacon detection from connection times: low spread in the gaps means a timer (made up times in seconds)
from statistics import mean, pstdev

hosts = {
    "10.0.4.21 -> 203.0.113.50": [5, 64, 125, 183, 244, 305, 364, 426, 485, 546, 604],
    "10.0.4.40 -> 198.51.100.9": [3, 6, 11, 140, 151, 152, 400, 610, 612, 880],
}
for pair, times in hosts.items():
    gaps = [b - a for a, b in zip(times, times[1:])]
    cv = pstdev(gaps) / mean(gaps)
    print(f"{pair}: mean gap {mean(gaps):.0f}s, spread {cv:.0%}", "-> possible beacon" if cv < 0.25 and len(gaps) >= 8 else "")
''')

K.code('community_id', r'''
# Community ID: one shared hash for a flow, so Suricata alerts and Zeek logs can be joined (version 1 algorithm)
import hashlib, base64, socket, struct

def community_id(saddr, daddr, sport, dport, proto=6, seed=0):
    s, d = socket.inet_aton(saddr), socket.inet_aton(daddr)
    if (s, sport) > (d, dport):                 # order the two ends so both directions give the same id
        s, d, sport, dport = d, s, dport, sport
    data = struct.pack("!H", seed) + s + d + struct.pack("!BBHH", proto, 0, sport, dport)
    return "1:" + base64.b64encode(hashlib.sha1(data).digest()).decode()

a = community_id("10.0.4.21", "203.0.113.50", 51515, 443)
b = community_id("203.0.113.50", "10.0.4.21", 443, 51515)
print(a)
print("same id for both directions:", a == b)
''')

RULES = '''# Local Suricata rules for a home lab (file: /etc/suricata/rules/local.rules)
# Policy alerts: things that should never happen in this network design.
alert tcp $OFFICE_NET any -> $DB_NET 5432 (msg:"LAB policy: office zone to database port"; \\
    flow:to_server; sid:1000002; rev:1; classtype:policy-violation;)

alert dns $HOME_NET any -> any any (msg:"LAB policy: lookup of a domain on our block list"; \\
    dns.query; content:"blocked.example"; endswith; nocase; sid:1000003; rev:1;)'''

ZEEK = '''# Zeek script: raise a notice when a host makes more than 100 DNS lookups in one minute
@load base/frameworks/sumstats
module LabDNS;
export { redef enum Notice::Type += { Many_DNS }; }

event dns_request(c: connection, msg: dns_msg, query: string, qtype: count, qclass: count)
    { SumStats::observe("dns.lookups", [$host=c$id$orig_h], [$num=1]); }

event zeek_init()
    {
    local r = SumStats::Reducer($stream="dns.lookups", $apply=set(SumStats::SUM));
    SumStats::create([$name="dns-burst", $epoch=1min, $reducers=set(r),
        $threshold=100.0, $threshold_val(key: SumStats::Key, result: SumStats::Result) = { return result["dns.lookups"]$sum; },
        $threshold_crossed(key: SumStats::Key, result: SumStats::Result) =
            { NOTICE([$note=Many_DNS, $src=key$host, $msg="more than 100 DNS lookups in a minute"]); }]);
    }'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why watch the network itself', f'''
<h3>The sound of water at night</h3>
<p>Somewhere in an old house there is a leaking pipe. In the daytime one does not hear it. There are people, a radio, the washing machine. The walls look dry. But in the cellar there is the water meter. If one goes down at three in the morning, when nobody is using anything, and the little wheel is turning, then one knows. One does not know where. But one knows that.</p>
<p>Computers can be made to keep quiet. Whoever has got into one may switch off its logbook. But whatever they do there, at some time they have to talk to somebody. They have to fetch instructions, visit the next machine, carry something out. All of this goes through the cable. And at the cable one can put a meter.</p>
{risk('Without network visibility, unwanted programs calling home, movement between machines and large data transfers out of the network can continue for weeks without anyone noticing.')}
{wwh('Network detection watches a copy of traffic, raising alerts with Suricata and keeping searchable records with Zeek.',
     'Attackers cannot avoid the network, and network records keep working even when computer logs are wiped or missing.',
     'Mirror traffic to a sensor, run Suricata with tuned rules and Zeek logs, ship both to the SIEM, and hunt with timing, DNS and volume clues.')}
<h3>Two very different listeners</h3>
<p>There are two free programs that nearly everybody uses for this, and they have different characters.</p>
{versus('Suricata and Zeek', ['', 'Suricata', 'Zeek'], [
    ['Main job', 'Match rules and raise alerts', 'Record what happened in detail'],
    ['Output', 'EVE JSON alerts and protocol events', 'conn, dns, http, ssl, files, notice logs'],
    ['Strength', 'Fast known bad detection, can also block inline (IPS)', 'Context for investigations and hunting'],
    ['Written in', 'C and Rust', 'C++ with its own scripting language'],
    ['Typical use', 'Alerts to the SOC', 'Search, hunting and long term records']],
    'Most teams run both, joined by the Community ID of each flow.')}
<p>Suricata is the guard dog. It knows a long list of things that are bad, and it barks if it sees one of them. Zeek is the lady at the window with the notebook. She never barks. She writes down who came past, when, for how long and with how much luggage. If one asks her on Thursday, &ldquo;Was there a green car here on Monday?&rdquo; she turns back a few pages.</p>
<p>If something happens, then the dog wakes you up. And after that you sit with the lady for hours, since only she can tell you how it began. So one takes both.</p>
''', kw=['network detection', 'NIDS', 'NDR', 'Suricata', 'Zeek', 'Bro', 'OISF', 'Security Onion', 'IDS', 'IPS', 'network visibility'])

K.lesson('sensor', 'Getting a copy of the traffic', f'''
<h3>Where one stands when one is watching</h3>
<p>Somebody wants to know who goes in and out of a village. They do not stand in each kitchen. They sit down on the bench by the bridge, since everybody has to come past there. But whoever only sits by the bridge does not see that the baker goes to the smith every night.</p>
{table(['Where to place a sensor', 'What it sees best'], [
    ['Internet edge, inside the firewall', 'All traffic in and out, calls home, data leaving'],
    ['In front of the data zone', 'Who reaches databases and file stores'],
    ['Between office and server zones', 'Movement from staff PCs towards servers'],
    ['Cloud VPC traffic mirroring', 'Cloud workloads, same tools as on premises']])}
<h3>The copy</h3>
<p>The listener must not disturb anything. If they stood in the middle of the road and stopped every car, then there would be a traffic jam, and if they fell ill, then nobody would get through at all. So one makes a copy. In most switches one can set that everything that passes through these three sockets is sent to a fourth one as well. There the sensor listens. If it breaks down, then nobody in the company notices anything. This is an advantage and a disadvantage. For this reason somebody has to look each day whether it is still alive.</p>
<h3>But everything is encrypted</h3>
<p>This is the first objection that everybody makes, and it is right. Nearly all of the traffic is encrypted today. One cannot read what is in the letters.</p>
<p>But one still sees the envelopes. Who is writing to whom. At what time. How thick the envelope is. How often. If every night at 2:10 somebody sends a thick envelope to an address with which nobody in the company has ever had anything to do, then one does not have to read it in order to become curious. The larger part of this chapter is about envelopes.</p>
{note('Encrypted traffic hides contents, not patterns. Timing, sizes, destinations, DNS and certificates still tell a lot.', 'tip')}
''', kw=['SPAN', 'mirror port', 'network TAP', 'sensor placement', 'traffic mirroring', 'encrypted traffic', 'TLS metadata'])

K.lesson('suricata', 'Suricata: rules, alerts and EVE JSON', f'''
<h3>Three sentences for the dog</h3>
<p>A rule for Suricata is one line, and one can almost read it out aloud. &ldquo;Raise an alert if somebody from the office network talks to the database on port 5432, and call it so and so.&rdquo;</p>
{show('local policy rules for a lab', RULES, {3: 'Office network to the database port should never happen.', 4: 'sid numbers from 1,000,000 up are for local rules.', 6: 'A DNS lookup for a domain on your own block list.'}, 'text')}
<h3>Two kinds of rules</h3>
<p>The first kind one gets from others. There are lists with tens of thousands of rules for things that have already happened somewhere, and they are updated daily. Take them and be grateful.</p>
<p>The second kind one writes oneself, and this is the more valuable one. Nobody else in the world knows that in your company the office never talks to the database. You know it. A line that says, &ldquo;This never happens here,&rdquo; gives almost no false alarms, and if it strikes, then something is wrong. Even if it is only a colleague who has taken a short cut.</p>
<p>Look at line 4. Each rule has a number, and one&rsquo;s own begin at one million. This way they never collide with the ones that are supplied.</p>
{run('eve')}
<h3>Two alerts and two computers</h3>
<p><code>internal host to blocked domain</code>, twice. <code>office zone to database port</code>, once, and this one has the severity 1, which is the highest. Two computers are concerned, <code>10.0.4.21</code> and <code>10.0.4.33</code>.</p>
<p>Now one would like to know, &ldquo;Is the same computer behind both?&rdquo; This is precisely the question that one asks first. One computer with one alert is usually an accident. One computer with two different alerts on the same day is a story.</p>
{table(['EVE event type', 'What it records'], [
    ['alert', 'A rule matched'],
    ['flow', 'A finished connection with byte and packet counts'],
    ['dns', 'DNS queries and answers'],
    ['http', 'Web requests seen in clear text'],
    ['tls', 'TLS handshake details such as server name and certificate'],
    ['fileinfo', 'Files seen in traffic, with hashes']])}
''', kw=['Suricata', 'rules', 'local.rules', 'sid', 'classtype', 'Emerging Threats Open', 'suricata-update', 'EVE JSON', 'eve.json', 'tuning', 'policy rules'])

K.lesson('zeek', 'Zeek: logs that tell the story', f'''
<h3>The notebook</h3>
<p>Zeek does not say, &ldquo;This is bad.&rdquo; It says, &ldquo;At 9:14 computer 21 talked to this address for four hours.&rdquo; What you make of this is up to you.</p>
{run('conn_log')}
<h3>Two lines that stand out</h3>
<p>C2 is a connection that lasted four hours. Normally a visit to a website is over in seconds. Four hours, that can be a video conference. It can be a remote control. One looks at the address.</p>
<p>C3 is <code>10.0.3.30</code>, and it has sent 2.4 gigabytes out. Remember the last chapter, 10.0.3 is the zone with the databases. A database that sends more than two gigabytes to the internet! Perhaps it is the backup. Then it should be on the list of exceptions, with a name beside it. If nobody knows of any backup, then you have just found something that no dog would have barked at. No rule was broken. It was only a very thick envelope.</p>
{show('a small Zeek detection script', ZEEK, {6: 'Count every DNS request per source host.', 11: 'Add up the counts each minute.', 13: 'Raise a notice when a host passes 100 lookups in a minute.'}, 'text')}
<h3>A small script of one&rsquo;s own</h3>
<p>Zeek can also count. This script notes how often each computer looks up a name. Line 13 says, &ldquo;If it is more than 100 in a minute, make a note of it.&rdquo; A person who is surfing manages perhaps 30, since each page needs a few. 100 is a program.</p>
{table(['Zeek log', 'One line per', 'Good for'], [
    ['conn.log', 'Connection', 'Who talked to whom, how long, how much'],
    ['dns.log', 'DNS query', 'Odd domains, tunnelling, lookups of known bad names'],
    ['http.log', 'Web request', 'User agents, hosts, unusual paths'],
    ['ssl.log', 'TLS session', 'Server names, certificate problems, rare destinations'],
    ['files.log', 'File transfer', 'Hashes to check against threat intelligence'],
    ['notice.log', 'Script finding', 'Zeek’s own flagged events']])}
<h3>One number for one conversation</h3>
<p>Each conversation gets a number, C2 for instance. If you find it in <code>conn.log</code>, then you can look up the same one in <code>ssl.log</code> and see what name was on the certificate, and in <code>files.log</code> whether a file was exchanged. Five notebooks and one page number. Whoever has once followed a conversation through all five no longer forgets how it works.</p>
''', kw=['Zeek', 'conn.log', 'dns.log', 'http.log', 'ssl.log', 'files.log', 'notice.log', 'uid', 'Zeek script', 'SumStats', 'NOTICE'])

K.lesson('hunt', 'Patterns worth hunting: beacons, DNS and big uploads', f'''
<h3>The heartbeat in the noise</h3>
<p>You are sitting in a café and hear many noises. Cups, voices, laughter, all mixed up. And in between, quite softly, tick, tick, tick. As soon as you have heard it, you can no longer ignore it. People make irregular noises. A clock does not.</p>
<p>A harmful program that has settled in somewhere calls home from time to time, &ldquo;Is there anything to do?&rdquo; It does this on a timer. The amounts are tiny, the address looks harmless. Only the rhythm gives it away. This is called beaconing.</p>
{viz('ehbeacon')}
<h3>Sixteen dots</h3>
<p>In the animation there are 16 connections in 15 minutes. Somebody has built in a little randomness, so that it is not noticed. The gaps are 58.6 seconds on average, and they vary by 8.3. This is 14 percent.</p>
<p>Now switch to a person who is surfing. Three pages in ten seconds, then four minutes of reading. The gaps vary enormously. Then push the wobble of the program to 60 percent. The picture becomes blurred. Whoever makes an effort can hide their rhythm. But they pay for it, and there are other signs left. The envelopes are all the same thickness, and nobody else in the whole company visits this address.</p>
{run('beacon')}
<h3>2 percent against 113 percent</h3>
<p>The first one has a gap of 60 seconds with a variation of 2 percent. The second of 97 with 113. The calculation is simple. One takes the average of the gaps, looks at how far they lie away from it on average, and divides the second by the first.</p>
<p>But before you ring anybody up, think of the honest clocks. The mail program looks every five minutes. The update service each hour. The weather in the corner of the screen. In a company there are hundreds of such rhythms. So one makes a list of the well known ones, and what is then left over is short.</p>
{run('dns_entropy')}
<h3>Names that nobody would think of</h3>
<p>Looking up a name is something that is allowed almost everywhere, even where everything else is blocked. So some people hide things in the names. <code>a9f3k2l0qz8x7v6b5n4m...</code> is not a name that a human being gave to a computer. It is a piece of a file, dressed up as a question.</p>
<p>The program measures two things. How long is the first part, and how mixed up is it. This second thing is called entropy. <code>www</code> consists of one single letter, entropy 0. <code>mail</code> consists of four different letters, entropy 2. The long one has 4.73. No normal name gets there.</p>
<p>And once more the honest exceptions. Some large providers and virus scanners use very long names for completely ordinary purposes. So look at the ending first. Whose is it?</p>
''', kw=['beaconing', 'command and control', 'C2', 'coefficient of variation', 'DNS tunnelling', 'entropy', 'long connections', 'data exfiltration', 'large upload', 'threat hunting'])

K.lesson('join', 'Joining it up: Community ID and the SIEM', f'''
<h3>The parcel number</h3>
<p>You have ordered something. The shop says, &ldquo;It left on Monday.&rdquo; The courier says, &ldquo;Delivered on Tuesday.&rdquo; The neighbour says, &ldquo;I took something in.&rdquo; Is it the same parcel? If everybody writes down the number that is printed on it, then the question takes one second. Without the number one compares times and descriptions, and in the end one is almost sure.</p>
{run('community_id')}
<h3>The same for there and back</h3>
<p>The program calculates a short number from the two addresses, the two doors and the kind of connection. And it takes care that it is the same in both directions, <code>True</code>. This is important, for one device sees the outward journey and the other perhaps the return.</p>
<p>Suricata writes it with each alert, Zeek with each line. So the dog barks, one copies the number, searches for it in the notebook and has the entire conversation. On good days one also has it from the computer itself, and there it says which program was speaking. Then you have the three sentences that you need for everything else. Who, with whom, by means of what.</p>
<h3>How long does one keep notebooks</h3>
<p>The barking is needed for a few days. The notebook for much longer. Between the first step of an intruder and the day on which somebody notices, there are often weeks. If your notebook only goes back seven days, then you will read the end of the story and never the beginning. The notes are small in comparison with the traffic. Keep at least a few weeks and, if you can, some months.</p>
''', kw=['Community ID', 'flow hash', 'SIEM', 'correlation', 'Elastic', 'Wazuh', 'retention', 'dashboards'])

K.lesson('setup', 'Setting up Suricata and Zeek in your lab', f'''
<h3>First on paper, then live</h3>
<p>One learns to read a map at the kitchen table and not in the fog. For the same reason one begins here with a recording. One listens to one&rsquo;s own laboratory network for ten minutes, saves it in a file, and then gives the file to both programs. If something goes wrong, then one starts again with the same file.</p>
{setup('Suricata and Zeek on Ubuntu', [
    ['Install Suricata', '<code>sudo add-apt-repository ppa:oisf/suricata-stable</code>, <code>sudo apt update</code>, <code>sudo apt install suricata</code>'],
    ['Get rules', '<code>sudo suricata-update</code> downloads the Emerging Threats Open ruleset'],
    ['Set your networks', 'In <code>/etc/suricata/suricata.yaml</code> set <code>HOME_NET</code> to your lab range, and add <code>local.rules</code> to <code>rule-files</code>'],
    ['Test the config', '<code>sudo suricata -T -c /etc/suricata/suricata.yaml -v</code>'],
    ['Capture lab traffic', '<code>sudo tcpdump -i eth0 -w lab.pcap</code> while you browse your own lab sites, then Ctrl+C'],
    ['Read it with Suricata', '<code>suricata -r lab.pcap -l ./out</code>, then look at <code>out/eve.json</code>'],
    ['Read it with Zeek', 'Install Zeek from the packages on zeek.org, or run <code>docker run --rm -v "$PWD":/pcap zeek/zeek zeek -C -r /pcap/lab.pcap</code>, then open <code>conn.log</code> and <code>dns.log</code>'],
    ['All in one', 'Security Onion installs Suricata, Zeek and dashboards together. It needs at least 8 GB of memory for evaluation and more for production']])}
<h3>What you will see</h3>
<p>In <code>eve.json</code> there will be far fewer alerts than you hoped. This is a good sign, there is nothing going on in your laboratory. In <code>conn.log</code> there will be far more lines than you expected. You opened three pages, and there are 180 connections. Look up a few of them. A font. A counter. Advertising. Something that belongs to your operating system.</p>
<p>Do this for half an hour. After it you have a feeling for what normal looks like, and nobody can teach you this from a book. The whole art of this subject is to know the normal so well that the other thing hurts one&rsquo;s eyes.</p>
<p>One rule stands above everything else. Only listen to networks that belong to you or for which you have written permission. In many countries listening in on others is a crime, even if you only wanted to learn.</p>
''', kw=['setup', 'install Suricata', 'PPA', 'suricata-update', 'suricata.yaml', 'HOME_NET', 'suricata -T', 'tcpdump', 'pcap', 'zeek -r', 'Docker', 'Security Onion'])

K.lesson('detect', 'Network detections that work well', f'''
<h3>Six things worth listening for</h3>
{detect('Network detections', [
    ['Regular check ins to a rare outside address', 'Zeek conn.log timing', 'Find the process on the host, check the destination, isolate if unexplained'],
    ['Long, random looking DNS names to one domain', 'Zeek dns.log, Suricata dns events', 'Block the domain, check the host'],
    ['Very large upload to an unfamiliar destination', 'Zeek conn.log bytes, flow logs', 'Confirm with the data owner, block if unexpected'],
    ['Office host to database or admin ports', 'Suricata policy rule', 'Investigate as possible lateral movement'],
    ['TLS to servers with self signed or expired certificates', 'Zeek ssl.log', 'Check whether the destination is known'],
    ['Lookups of known bad domains', 'DNS logs against threat intelligence', 'Block, find which host and process asked']])}
<p>If you only want to begin with one, then take the fourth. It is a line that you write yourself, it is hardly ever wrong, and it shows you right away whether your sensor is standing in the right place. If you test it by going from the office to the database port yourself, and nothing happens, then your sensor does not see this road at all.</p>
<p>The first one is the finest. It needs no list of bad addresses and also finds what nobody has ever seen before. But it needs care. For each hit there are three questions. Whose address is this? Which program on the computer is it? Does anybody else in the company do it as well? If 300 computers do it, then it is an update. If one does it, then get up.</p>
{attck([
    ['Command and Control: application layer protocol (T1071)', 'Detect: beaconing, rare destinations, unusual user agents.'],
    ['Command and Control: DNS (T1071.004) and protocol tunnelling (T1572)', 'Detect: long, high entropy names, many lookups to one domain.'],
    ['Exfiltration over alternative protocol (T1048)', 'Prevent: egress allow lists. Detect: large uploads.'],
    ['Lateral Movement (TA0008)', 'Detect: policy rules between zones, new internal pairs.']])}
''', kw=['detection', 'T1071', 'T1071.004', 'T1572', 'T1048', 'TA0008', 'threat intelligence', 'self signed certificate'])

K.lesson('teams', 'Red, Blue and Purple on network detection', f'''
<h3>A clock is hidden</h3>
{teams('With written permission, generates agreed test traffic, such as a harmless timed check in from a lab host to a lab server, and records exactly when it happened.',
       'Runs Suricata and Zeek sensors, tunes rules, ships logs to the SIEM, and hunts for beacons, DNS oddities and large uploads.',
       'Compares the Red team’s timeline with what the sensors recorded, and fixes blind spots, such as a sensor that could not see one zone.')}
<p>Red hides a clock. On one of the test computers a small, harmless script calls a page in the laboratory every 60 seconds. It is noted down at 10:00 on a slip of paper that goes into an envelope. Then Blue has until the evening.</p>
<p>In the first round Blue finds it at 16:20. In the second Red builds in 30 percent of randomness, and it takes two days. In the third Red puts the computer into the zone with the printers. Blue does not find it at all. Not because the clock was cleverly hidden. No sensor was listening in this zone. &ldquo;There are only printers there,&rdquo; somebody had said.</p>
<p>This was the most important result of the three weeks. Not how good the ears are, but where one has none.</p>
{lab('On a lab machine, run a small script that fetches a page from your own lab web server every 60 seconds for 15 minutes while tcpdump records. Read the capture with Zeek, export the connection times from conn.log, and paste them into the beacon program in this chapter to see the low spread.')}
''', kw=['red team', 'blue team', 'purple team', 'lab', 'test traffic'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Every attack talks over the network. Alerts come from rules, records come from logs.</p>',
    '<p>Install Suricata and Zeek, read eve.json and conn.log, write a local policy rule.</p>',
    '<p>Sensor placement, rule tuning, Community ID joins, beacon and DNS hunting in the SIEM.</p>',
    '<p>Visibility across clouds and encrypted traffic, custom Zeek frameworks, detection research.</p>')}
{grow('Read an alert and a conn.log line.', 'Run and tune both tools in a lab.', 'Operate network detection at scale.')}
<h3>How much paper does the notebook need</h3>
<p>A small company has 100 computers. Each makes about 3,000 connections a day. That is 300,000 lines, each with around 200 characters. So 60 megabytes a day. Compressed perhaps 8. In three months this is 720 megabytes, less than a film.</p>
<p>The traffic itself would be something else. 100 computers with 2 gigabytes each are 200 gigabytes a day. In three months 18 terabytes. So nobody records everything. One keeps the envelopes and throws away the letters.</p>
{f"Notebook for 90 days: {90*8} MB, everything recorded: {90*200/1000:.0f} TB, a ratio of 1 to {90*200*1000//(90*8):,}"}
<p>For one twenty-five thousandth of the space one gets most of the answers that one needs in an emergency. There are few such good bargains in this field.</p>
<h3>A second example: the lock at the Göta Canal</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Göta Canal runs across Sweden, from one side to the other, with 58 locks. In summer the holidaymakers come through with their boats. At one of the locks near Töreboda works Elsa Nyström. She opens the gates, takes the ropes, and writes. Name of the boat, time, direction, how deep it lies in the water.</p>
<p>&ldquo;Why do you write this down?&rdquo; a trainee once asked. &ldquo;Nobody reads it.&rdquo; &ldquo;Nobody reads it today,&rdquo; said Elsa.</p>
<p>She has a list from the canal company, with boats to look out for. Stolen ones, some that have not paid. If one of these comes, then she calls. This happens three times a summer. &ldquo;For this I would not need a notebook,&rdquo; she says. &ldquo;A photo on the wall is enough for that.&rdquo;</p>
<p>The notebook is for everything else. One July she was leafing through it in the evening, as it was raining. A small grey boat. It had come through on Tuesday at 21:40. On the Tuesday before at 21:40 as well. She turned back. Seven Tuesdays. Holidaymakers are never punctual. They oversleep, they quarrel, they stop for an ice cream. &ldquo;Nobody on holiday is at the same place at 21:40 on seven Tuesdays.&rdquo;</p>
<p>The next time she looked more closely. Eastbound the boat sat high in the water. On Wednesday morning when it came back it lay deep. Elsa did not say anything. She did not know what was in it, and she did not claim to. But she called her colleague at the next lock. &ldquo;Do you have the grey one?&rdquo; He had it as well, but under a different name. In his book it was called Svanen, in hers Lydia. It took a while until they were sure that it was the same boat. Since then all the locks have also written down the number on the hull and not only the name.</p>
<p>It was cigarettes, untaxed, a few thousand cartons per summer. In the newspaper it said that customs had received a tip.</p>
<p>The trainee is now in his third summer. There is one thing that he has added himself. At the old mill there is a side arm that leads around the lock, narrow, only for rowing boats, people used to say. He put up a folding chair there for one evening and counted. &ldquo;Eleven,&rdquo; he said on the next morning. Elsa was silent for a moment. &ldquo;Then we have had a hole for thirty years,&rdquo; she said, and got out a second notebook.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If the dog does not bark, then everything is fine.&rdquo; The dog knows what has already happened somewhere. The first time that somebody does something new, it lies there and sleeps. This is no reproach to the dog. But silence means only that nothing known was there. Whoever wants to know more has to sit down with the notebook from time to time without there being any reason to. An hour a week is enough. Often one finds nothing, and then one at least knows the normal a little better.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Sit down at a window for ten minutes and write down who comes past. Only that, no opinions. Man with a dog, 8:02. Post, 8:05. The same man with the dog, 8:11. Do it again on the next day at the same time.</p>
<p>On the third day you will be waiting for the man with the dog, and if he does not come, then you will notice. Nobody has given you a rule for this. This is what an analyst does with the notebook, only with a few more dogs.</p>
{recap([
    '<b>Why</b>: attacks must use the network, and network records survive when host logs do not.',
    '<b>Sensors</b>: SPAN or TAP at the edge and in front of data zones, cloud traffic mirroring.',
    '<b>Suricata</b>: rules (ET Open plus local policy rules), suricata-update, EVE JSON, can run inline as IPS.',
    '<b>Zeek</b>: conn, dns, http, ssl, files and notice logs, scripts for custom detections.',
    '<b>Patterns</b>: beacons (low spread in gaps), DNS tunnelling (long, random names), long connections, big uploads.',
    '<b>Join</b>: Community ID across tools, everything into the SIEM.'],
    'Network 2.1: WiFi defence.')}
{files('Two tasks: a beacon detector and a DNS label checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does Suricata mainly do?', ['Edit photos', 'Check network traffic against rules and raise alerts', 'Manage passwords', 'Back up files'], 1, 'Rules and alerts.', 'It can also run inline to block.')
K.quiz('e', 'What does Zeek mainly produce?', ['Passwords', 'Detailed logs of network activity', 'Firewall rules', 'Antivirus scans'], 1, 'Records.', 'conn.log, dns.log and more.')
K.quiz('e', 'What is a SPAN port?', ['A broken port', 'A switch port that copies traffic to a sensor', 'A WiFi channel', 'A USB port'], 1, 'Mirror.', 'A TAP is the hardware alternative.')
K.quiz('e', 'Can network tools learn anything from encrypted traffic?', ['Nothing', 'Yes: who, when, how much, DNS and certificate details', 'Everything inside', 'Only colours'], 1, 'Patterns.', 'Contents are hidden, patterns are not.')
K.quiz('m', 'Which Zeek log has one line per connection?', ['dns.log', 'conn.log', 'files.log', 'notice.log'], 1, 'Connections.', 'It has duration and bytes each way.')
K.quiz('m', 'What is beaconing?', ['A lighthouse', 'A program checking in with a controller at regular times', 'A WiFi signal', 'A backup'], 1, 'Timer.', 'Low spread in the gaps between connections.')
K.quiz('m', 'What file does Suricata write its alerts and events to by default?', ['alerts.txt', 'eve.json', 'conn.log', 'syslog only'], 1, 'EVE.', 'One JSON record per line.')
K.quiz('m', 'Which tool keeps Suricata rules up to date?', ['apt only', 'suricata-update', 'zeekctl', 'git'], 1, 'Update.', 'It downloads ET Open by default.')
K.quiz('m', 'Why are long, random looking DNS names suspicious?', ['They are slow', 'Data may be hidden inside DNS lookups (tunnelling)', 'They are always ads', 'They break browsers'], 1, 'Tunnelling.', 'Check length and entropy.')
K.quiz('h', 'What does the Community ID do?', ['Names a community', 'Gives one flow the same hash in every tool so records can be joined', 'Encrypts traffic', 'Assigns IP addresses'], 1, 'Join key.', 'Built from addresses, ports and protocol.')
K.quiz('h', 'Why is a regular check in pattern only a lead, not proof?', ['It never happens', 'Honest software such as updaters also checks in regularly', 'It is always malware', 'Zeek cannot see it'], 1, 'False positives.', 'Check the destination and process.')
K.quiz('h', 'Which ATT&CK technique covers command and control over DNS?', ['T1071.004', 'T1110', 'T1021', 'T1486'], 0, 'Application layer protocol, DNS.', 'T1572 covers protocol tunnelling.')
K.quiz('x', 'What sid range is conventionally used for your own local Suricata rules?', ['1 to 100', '1,000,000 to 1,999,999', '2,000,000 and up only', 'Any number'], 1, 'Local range.', 'Higher ranges are used by published rulesets.')
K.quiz('x', 'In the style of a network security exam: what does the -T flag do for Suricata?', ['Runs in turbo mode', 'Tests the configuration and rules, then exits', 'Turns on TLS', 'Captures traffic'], 1, 'Test mode.', 'Run it after every change.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A program checks in every 60 seconds. How many check ins per day?', '1440', '86,400 / 60.', ['Seconds per day: 86,400.', '/ 60.', eq('1,440')], check=1440)
K.calc('e', 'Gaps of 58, 61, 60, 59, 62 seconds. What is the mean gap?', '60', 'Sum / 5.', ['Sum: 300.', '/ 5.', eq('60 seconds')], check=60)
K.calc('e', 'A sensor sees 2 Gbit per second. How many GB per second, using 8 bits per byte?', '0.25', '2 / 8.', ['Gbit to GB: divide by 8.', '2 / 8.', eq('0.25 GB per second')], check=0.25)
K.calc('m', 'Gaps have mean 60 s and standard deviation 6 s. What is the coefficient of variation as a percent?', '10', '6 / 60.', ['Spread / mean.', '6 / 60 = 0.1.', eq('10%')], check=10)
K.calc('m', 'Zeek writes 3 GB of logs per day. How much for 90 days of retention, in GB?', '270', '3 &times; 90.', ['Per day: 3 GB.', '90 days.', eq('270 GB')], check=270)
K.calc('m', 'A DNS label has 32 characters, all different. What is its entropy in bits per character?', '5', 'log2(32).', ['All characters equally likely.', 'Entropy = log2(32).', eq('5 bits')], check=5)
K.calc('h', 'A host uploads 2.4 GB in 610 seconds. Average upload speed in MB per second, using 1 GB = 1,000 MB? 1 decimal.', '3.9', '2,400 / 610.', ['MB: 2,400.', '/ 610 &asymp; 3.93.', eq('&asymp; 3.9 MB/s')], check=3.9)
K.calc('h', 'Gaps: 50, 70, 60, 60. Population standard deviation, to 2 decimals?', '7.07', 'sqrt(mean of squared differences).', ['Mean 60. Differences: &minus;10, 10, 0, 0.', 'Squares: 100, 100, 0, 0. Mean 50.', eq('sqrt(50) &asymp; 7.07')], check=7.07)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('beacons', 'e', 'Beacon detector',
         '<p>Write <code>is_beacon(times, max_cv=0.25, min_gaps=8)</code>. times is a sorted list of connection times in seconds. Work out the gaps. Return True only if there are at least min_gaps gaps and the population standard deviation divided by the mean gap is below max_cv.</p>',
         '''
def is_beacon(times, max_cv=0.25, min_gaps=8):
    # your code here
    pass
''', [('is_beacon([0, 60, 120, 180, 240, 300, 360, 420, 480])', True), ('is_beacon([0, 5, 200, 210, 600, 601, 900, 1000, 1300])', False), ('is_beacon([0, 60, 120])', False)],
         '''
from statistics import mean, pstdev

def is_beacon(times, max_cv=0.25, min_gaps=8):
    gaps = [b - a for a, b in zip(times, times[1:])]
    if len(gaps) < min_gaps:
        return False
    return pstdev(gaps) / mean(gaps) < max_cv
''', 'Gaps from neighbours, then spread divided by mean.', '<p>Real hunts add destination rarity and data sizes to cut false positives.</p>')
K.assign('dnslabel', 'm', 'DNS label checker',
         '<p>Write <code>odd_queries(queries, min_len=25, min_entropy=3.5)</code>. For each query, take the first label (text before the first dot). Return the list of queries, in order, whose first label is longer than min_len and has Shannon entropy above min_entropy bits per character.</p>',
         '''
import math
from collections import Counter

def odd_queries(queries, min_len=25, min_entropy=3.5):
    # your code here
    pass
''', [('odd_queries(["www.example.com", "a9f3k2l0qz8x7v6b5n4m1p0o9i8u7.d.example"])', ['a9f3k2l0qz8x7v6b5n4m1p0o9i8u7.d.example']),
      ('odd_queries(["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa.example"])', []), ('odd_queries([])', [])],
         '''
import math
from collections import Counter

def odd_queries(queries, min_len=25, min_entropy=3.5):
    out = []
    for q in queries:
        label = q.split(".")[0]
        if len(label) <= min_len:
            continue
        counts = Counter(label)
        e = -sum(n / len(label) * math.log2(n / len(label)) for n in counts.values())
        if e > min_entropy:
            out.append(q)
    return out
''', 'Length first, then entropy from character counts.', '<p>The second test shows why length alone is not enough.</p>')

K.must('Why', 'Attacks must use the network, devices without agents still talk, and network records survive host log wiping.')
K.must('Suricata', 'Rule based alerts, ET Open via suricata-update, local policy rules (sid 1,000,000 up), EVE JSON, suricata -T to test, can run inline as IPS. Version 8 in 2025.')
K.must('Zeek', 'conn, dns, http, ssl, files, notice logs with a uid per connection, scripts for detections, zeek -r for captures. Version 8 in 2025.')
K.must('Patterns', 'Beacons (coefficient of variation of gaps), DNS tunnelling (long, high entropy labels), long connections, large uploads, rare TLS destinations.')
K.must('Operate', 'SPAN or TAP placement, Community ID joins, logs to the SIEM, Security Onion bundles both, practise on your own captures.')

T = K.topic(
    slug='eh-nids', topic='eh-nids', step=(1, 'Walls and watchers', 'eh-n1', 'Segmenting networks, writing firewall rules, zero trust, and watching traffic with network detection tools.', 'Network, wireless and email defence'),
    title='Network detection with Suricata and Zeek: alerts, logs and hunting patterns', short='Suricata and Zeek', badge='1.2', minutes=85,
    lead='How defenders watch the network: sensor placement, Suricata rules and EVE JSON, Zeek logs and scripts, hunting for beacons, DNS tunnelling and big uploads, Community ID, and a lab using your own captures.',
    desc='network detection, NIDS, NDR, Suricata, Zeek, Bro, OISF, SPAN, TAP, sensor, rules, local.rules, sid, Emerging Threats Open, suricata-update, EVE JSON, conn.log, dns.log, ssl.log, notice.log, Zeek script, beaconing, coefficient of variation, DNS tunnelling, entropy, exfiltration, Community ID, Security Onion, tcpdump, pcap',
    summary='Why network visibility matters, sensors, Suricata, Zeek, hunting patterns, Community ID, setup, detections and team roles.',
    keywords=['Suricata', 'Zeek', 'network detection', 'beaconing', 'DNS tunnelling', 'EVE JSON'],
    recap='<p>Copy traffic to a sensor, alert with Suricata, record with Zeek, join them with Community ID, and hunt for regular check ins, odd DNS and big uploads.</p>',
    added='2026-12-02')
