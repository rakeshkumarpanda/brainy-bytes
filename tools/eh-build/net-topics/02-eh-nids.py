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
{talk('Logs on computers can be switched off or deleted by an intruder, and some devices, such as cameras, printers and industrial controllers, cannot run security software at all. The network is different. Almost every attack has to talk over it at some point: to get in, to move around, to receive instructions, and to send data out. Network detection tools sit on a copy of the traffic and write down what they see. Two free, open source tools do most of this work in the defender world. Suricata, from the Open Information Security Foundation, compares traffic against rules and raises alerts, much like an antivirus for the network. Zeek, which started life at Berkeley Lab as Bro, writes rich records of every connection, DNS lookup, web request and certificate, which analysts search later. Both released major version 8 updates in 2025, and Security Onion bundles them together.')}
{risk('Without network visibility, unwanted programs calling home, movement between machines and large data transfers out of the network can continue for weeks without anyone noticing.')}
{wwh('Network detection watches a copy of traffic, raising alerts with Suricata and keeping searchable records with Zeek.',
     'Attackers cannot avoid the network, and network records keep working even when computer logs are wiped or missing.',
     'Mirror traffic to a sensor, run Suricata with tuned rules and Zeek logs, ship both to the SIEM, and hunt with timing, DNS and volume clues.')}
{versus('Suricata and Zeek', ['', 'Suricata', 'Zeek'], [
    ['Main job', 'Match rules and raise alerts', 'Record what happened in detail'],
    ['Output', 'EVE JSON alerts and protocol events', 'conn, dns, http, ssl, files, notice logs'],
    ['Strength', 'Fast known bad detection, can also block inline (IPS)', 'Context for investigations and hunting'],
    ['Written in', 'C and Rust', 'C++ with its own scripting language'],
    ['Typical use', 'Alerts to the SOC', 'Search, hunting and long term records']],
    'Most teams run both, joined by the Community ID of each flow.')}
''', kw=['network detection', 'NIDS', 'NDR', 'Suricata', 'Zeek', 'Bro', 'OISF', 'Security Onion', 'IDS', 'IPS', 'network visibility'])

K.lesson('sensor', 'Getting a copy of the traffic', f'''
{talk('A sensor needs to see traffic without getting in its way. The usual way is a mirror port, called SPAN, on a switch, which copies packets from chosen ports to the sensor. A network TAP is a small hardware device that does the same thing more reliably. Place sensors where traffic crosses important boundaries: at the internet edge, in front of data zones, and between offices and servers. In the cloud, providers offer traffic mirroring, and flow logs give a lighter summary. Remember that most web traffic is encrypted. Network tools can still see who talked to whom, when, how much, DNS lookups and certificate details, which is often enough to spot trouble.')}
{table(['Where to place a sensor', 'What it sees best'], [
    ['Internet edge, inside the firewall', 'All traffic in and out, calls home, data leaving'],
    ['In front of the data zone', 'Who reaches databases and file stores'],
    ['Between office and server zones', 'Movement from staff PCs towards servers'],
    ['Cloud VPC traffic mirroring', 'Cloud workloads, same tools as on premises']])}
{note('Encrypted traffic hides contents, not patterns. Timing, sizes, destinations, DNS and certificates still tell a lot.', 'tip')}
''', kw=['SPAN', 'mirror port', 'network TAP', 'sensor placement', 'traffic mirroring', 'encrypted traffic', 'TLS metadata'])

K.lesson('suricata', 'Suricata: rules, alerts and EVE JSON', f'''
{talk('Suricata reads traffic and checks it against rules. Each rule says what to look for and what message to raise. Most teams start with a free community ruleset, such as Emerging Threats Open, kept up to date by the suricata-update tool, and then add their own local rules. The most useful local rules are often policy rules: things that should never happen in your design, such as an office computer talking to the database port. Suricata writes everything to a file called eve.json, one JSON record per line, which is easy to send to a SIEM. Tune rules the same way as a WAF: review noisy ones, disable what does not apply to your network, and keep a record of why.')}
{show('local policy rules for a lab', RULES, {3: 'Office network to the database port should never happen.', 4: 'sid numbers from 1,000,000 up are for local rules.', 6: 'A DNS lookup for a domain on your own block list.'}, 'text')}
{run('eve')}
{table(['EVE event type', 'What it records'], [
    ['alert', 'A rule matched'],
    ['flow', 'A finished connection with byte and packet counts'],
    ['dns', 'DNS queries and answers'],
    ['http', 'Web requests seen in clear text'],
    ['tls', 'TLS handshake details such as server name and certificate'],
    ['fileinfo', 'Files seen in traffic, with hashes']])}
''', kw=['Suricata', 'rules', 'local.rules', 'sid', 'classtype', 'Emerging Threats Open', 'suricata-update', 'EVE JSON', 'eve.json', 'tuning', 'policy rules'])

K.lesson('zeek', 'Zeek: logs that tell the story', f'''
{talk('Zeek does not mainly raise alerts. It writes down what happened, one log per kind of activity. conn.log has one line per connection, with addresses, ports, duration and bytes each way. dns.log has every lookup and answer. http.log, ssl.log and files.log describe web traffic, encrypted sessions and files. notice.log holds things Zeek scripts flagged. Each connection has a unique id, so you can follow one connection across all the logs. Analysts use these records to answer questions such as which machines talked to this address last week, or which hosts made unusual DNS lookups. Zeek’s own scripting language lets you add detections, such as the DNS burst counter below.')}
{run('conn_log')}
{show('a small Zeek detection script', ZEEK, {6: 'Count every DNS request per source host.', 11: 'Add up the counts each minute.', 13: 'Raise a notice when a host passes 100 lookups in a minute.'}, 'text')}
{table(['Zeek log', 'One line per', 'Good for'], [
    ['conn.log', 'Connection', 'Who talked to whom, how long, how much'],
    ['dns.log', 'DNS query', 'Odd domains, tunnelling, lookups of known bad names'],
    ['http.log', 'Web request', 'User agents, hosts, unusual paths'],
    ['ssl.log', 'TLS session', 'Server names, certificate problems, rare destinations'],
    ['files.log', 'File transfer', 'Hashes to check against threat intelligence'],
    ['notice.log', 'Script finding', 'Zeek’s own flagged events']])}
''', kw=['Zeek', 'conn.log', 'dns.log', 'http.log', 'ssl.log', 'files.log', 'notice.log', 'uid', 'Zeek script', 'SumStats', 'NOTICE'])

K.lesson('hunt', 'Patterns worth hunting: beacons, DNS and big uploads', f'''
{talk('Some of the most useful network detections need no signature at all, only patterns. Unwanted programs often check in with their controller on a timer, called beaconing. The animation shows how regular gaps stand out from a person’s uneven clicking. DNS is another rich source: very long, random looking names can mean data is being smuggled inside DNS lookups, which is called tunnelling. Very long connections and very large uploads to unfamiliar places can mean data theft. Each of these is a lead, not proof. Update services also check in regularly and backups also upload a lot, so always check the destination, the process and whether the behaviour is expected.')}
{viz('ehbeacon')}
{run('beacon')}
{run('dns_entropy')}
''', kw=['beaconing', 'command and control', 'C2', 'coefficient of variation', 'DNS tunnelling', 'entropy', 'long connections', 'data exfiltration', 'large upload', 'threat hunting'])

K.lesson('join', 'Joining it up: Community ID and the SIEM', f'''
{talk('Suricata alerts are more useful when an analyst can see Zeek’s full record of the same connection, and the endpoint’s record of which program made it. The Community ID standard gives each flow the same short hash in every tool, calculated from the two addresses, the two ports and the protocol, so records can be joined with one search. Suricata and Zeek both support it, and so do many SIEMs. Send EVE JSON and Zeek logs to the SIEM, keep at least weeks of Zeek logs for investigations, and build dashboards for top talkers, rare destinations and alert trends.')}
{run('community_id')}
''', kw=['Community ID', 'flow hash', 'SIEM', 'correlation', 'Elastic', 'Wazuh', 'retention', 'dashboards'])

K.lesson('setup', 'Setting up Suricata and Zeek in your lab', f'''
{talk('These steps install both tools on an Ubuntu lab machine. The safest way to practise is to capture your own lab traffic to a file with tcpdump, then read the file with each tool offline. Only capture traffic on networks you own.')}
{setup('Suricata and Zeek on Ubuntu', [
    ['Install Suricata', '<code>sudo add-apt-repository ppa:oisf/suricata-stable</code>, <code>sudo apt update</code>, <code>sudo apt install suricata</code>'],
    ['Get rules', '<code>sudo suricata-update</code> downloads the Emerging Threats Open ruleset'],
    ['Set your networks', 'In <code>/etc/suricata/suricata.yaml</code> set <code>HOME_NET</code> to your lab range, and add <code>local.rules</code> to <code>rule-files</code>'],
    ['Test the config', '<code>sudo suricata -T -c /etc/suricata/suricata.yaml -v</code>'],
    ['Capture lab traffic', '<code>sudo tcpdump -i eth0 -w lab.pcap</code> while you browse your own lab sites, then Ctrl+C'],
    ['Read it with Suricata', '<code>suricata -r lab.pcap -l ./out</code>, then look at <code>out/eve.json</code>'],
    ['Read it with Zeek', 'Install Zeek from the packages on zeek.org, or run <code>docker run --rm -v "$PWD":/pcap zeek/zeek zeek -C -r /pcap/lab.pcap</code>, then open <code>conn.log</code> and <code>dns.log</code>'],
    ['All in one', 'Security Onion installs Suricata, Zeek and dashboards together. It needs at least 8 GB of memory for evaluation and more for production']])}
''', kw=['setup', 'install Suricata', 'PPA', 'suricata-update', 'suricata.yaml', 'HOME_NET', 'suricata -T', 'tcpdump', 'pcap', 'zeek -r', 'Docker', 'Security Onion'])

K.lesson('detect', 'Network detections that work well', f'''
{detect('Network detections', [
    ['Regular check ins to a rare outside address', 'Zeek conn.log timing', 'Find the process on the host, check the destination, isolate if unexplained'],
    ['Long, random looking DNS names to one domain', 'Zeek dns.log, Suricata dns events', 'Block the domain, check the host'],
    ['Very large upload to an unfamiliar destination', 'Zeek conn.log bytes, flow logs', 'Confirm with the data owner, block if unexpected'],
    ['Office host to database or admin ports', 'Suricata policy rule', 'Investigate as possible lateral movement'],
    ['TLS to servers with self signed or expired certificates', 'Zeek ssl.log', 'Check whether the destination is known'],
    ['Lookups of known bad domains', 'DNS logs against threat intelligence', 'Block, find which host and process asked']])}
{attck([
    ['Command and Control: application layer protocol (T1071)', 'Detect: beaconing, rare destinations, unusual user agents.'],
    ['Command and Control: DNS (T1071.004) and protocol tunnelling (T1572)', 'Detect: long, high entropy names, many lookups to one domain.'],
    ['Exfiltration over alternative protocol (T1048)', 'Prevent: egress allow lists. Detect: large uploads.'],
    ['Lateral Movement (TA0008)', 'Detect: policy rules between zones, new internal pairs.']])}
''', kw=['detection', 'T1071', 'T1071.004', 'T1572', 'T1048', 'TA0008', 'threat intelligence', 'self signed certificate'])

K.lesson('teams', 'Red, Blue and Purple on network detection', f'''
{teams('With written permission, generates agreed test traffic, such as a harmless timed check in from a lab host to a lab server, and records exactly when it happened.',
       'Runs Suricata and Zeek sensors, tunes rules, ships logs to the SIEM, and hunts for beacons, DNS oddities and large uploads.',
       'Compares the Red team’s timeline with what the sensors recorded, and fixes blind spots, such as a sensor that could not see one zone.')}
{lab('On a lab machine, run a small script that fetches a page from your own lab web server every 60 seconds for 15 minutes while tcpdump records. Read the capture with Zeek, export the connection times from conn.log, and paste them into the beacon program in this chapter to see the low spread.')}
''', kw=['red team', 'blue team', 'purple team', 'lab', 'test traffic'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that the network records what computers do. A student reads Suricata alerts and Zeek logs from a capture. A professional runs tuned sensors and hunts with patterns. An expert designs visibility for large, encrypted, cloud heavy networks.')}
{ladder(
    '<p>Every attack talks over the network. Alerts come from rules, records come from logs.</p>',
    '<p>Install Suricata and Zeek, read eve.json and conn.log, write a local policy rule.</p>',
    '<p>Sensor placement, rule tuning, Community ID joins, beacon and DNS hunting in the SIEM.</p>',
    '<p>Visibility across clouds and encrypted traffic, custom Zeek frameworks, detection research.</p>')}
{grow('Read an alert and a conn.log line.', 'Run and tune both tools in a lab.', 'Operate network detection at scale.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
