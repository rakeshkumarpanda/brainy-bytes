# Network and Systems 1.2: firewalls, intrusion detection, VPNs and zero trust. Checked against Cheswick and Bellovin
# (1994), Denning, An Intrusion-Detection Model (1987), Axelsson, The Base-Rate Fallacy (2000), Snort and Suricata rule
# docs, RFC 4301 and RFC 7296 (IPsec, IKEv2), Donenfeld, WireGuard (NDSS 2017), Ward and Beyer, BeyondCorp (2014) and
# NIST SP 800-207 (2020).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-firewall')
K = Kit()

K.code('firewall', r'''
# A tiny firewall: ordered rules, first match wins, default deny, plus a state table for replies
from ipaddress import ip_address, ip_network

RULES = [                                # (action, protocol, source network, destination port)
    ("allow", "tcp", "0.0.0.0/0", 443),     # anyone may reach the web server over HTTPS
    ("allow", "tcp", "10.0.0.0/8", 22),     # only the office network may use SSH
    ("deny",  "tcp", "0.0.0.0/0", 23),      # Telnet is never allowed (and logged)
]                                        # anything else falls to the default: deny

def stateless(proto, src, dport):
    for number, (action, p, net, port) in enumerate(RULES, start=1):
        if p == proto and ip_address(src) in ip_network(net) and port == dport:
            return action, f"rule {number}"
    return "deny", "default rule"

packets = [("tcp", "203.0.113.5", 443), ("tcp", "10.1.2.3", 22), ("tcp", "203.0.113.5", 22),
           ("tcp", "198.51.100.7", 23), ("udp", "203.0.113.5", 53)]
for proto, src, dport in packets:
    action, why = stateless(proto, src, dport)
    print(f"{proto} {src:14} -> port {dport:<4} {action.upper():5} ({why})")

# Stateful: remember connections we started, and let only their replies back in
state = set()
def outbound(src, sport, dst, dport):
    state.add((dst, dport, src, sport))  # the reply will come back with the addresses swapped

def inbound_allowed(src, sport, dst, dport):
    return (src, sport, dst, dport) in state

outbound("10.0.0.5", 51000, "192.0.2.80", 443)
print("reply from the web server allowed:", inbound_allowed("192.0.2.80", 443, "10.0.0.5", 51000))
print("unsolicited packet allowed:      ", inbound_allowed("203.0.113.9", 443, "10.0.0.5", 51000))
''', long=True)

K.code('ids', r'''
# Two ways an intrusion detection system decides: signatures (known bad) and anomalies (unusual)
import re
import statistics

# 1. Signature rules, in the spirit of Snort and Suricata: a port plus a pattern in the payload
SIGNATURES = [
    (80, re.compile(r"\.\./\.\./"), "path traversal attempt"),
    (80, re.compile(r"(?i)union\s+select"), "SQL injection attempt"),
    (22, re.compile(r"^SSH-1\."), "old SSH version 1"),
]
traffic = [
    (80, "GET /index.html HTTP/1.1"),
    (80, "GET /../../etc/passwd HTTP/1.1"),
    (80, "GET /item?id=1 UNION SELECT password FROM users"),
    (22, "SSH-2.0-OpenSSH_9.6"),
]
for port, payload in traffic:
    hits = [name for p, rx, name in SIGNATURES if p == port and rx.search(payload)]
    print(f"port {port}: {payload[:40]:40} -> {', '.join(hits) or 'no alert'}")

# 2. Anomaly detection: learn normal login failures per minute, alert when far from normal
normal = [3, 5, 4, 6, 2, 5, 4, 3, 6, 4, 5, 3]
mean, sd = statistics.mean(normal), statistics.pstdev(normal)
print(f"normal: mean {mean:.2f}, standard deviation {sd:.2f}")
for minute, failures in enumerate([4, 7, 41, 5], start=1):
    z = (failures - mean) / sd
    print(f"minute {minute}: {failures:3} failures, z = {z:5.1f} -> {'ALERT' if abs(z) > 3 else 'normal'}")

# 3. How good is the detector? Precision and recall from a labelled test
tp, fp, fn = 90, 10, 30
precision, recall = tp / (tp + fp), tp / (tp + fn)
print(f"precision {precision:.2f}, recall {recall:.2f}, F1 {2 * precision * recall / (precision + recall):.2f}")
''', long=True)

K.code('tunnel', r'''
# What a VPN tunnel does: wrap the whole inner packet, encrypted, inside a new outer packet
# Toy cipher built from SHA-256 so it runs anywhere. Real VPNs use ChaCha20-Poly1305 or AES-GCM.
import hashlib
import hmac
import secrets

KEY = secrets.token_bytes(32)            # agreed by a handshake (WireGuard uses Noise with X25519)

def keystream(nonce, length):
    out = b""
    counter = 0
    while len(out) < length:
        out += hashlib.sha256(KEY + nonce + counter.to_bytes(4, "big")).digest()
        counter += 1
    return out[:length]

def seal(inner):
    nonce = secrets.token_bytes(12)
    body = bytes(a ^ b for a, b in zip(inner, keystream(nonce, len(inner))))
    tag = hmac.new(KEY, nonce + body, hashlib.sha256).digest()[:16]
    return nonce + body + tag

def open_(sealed):
    nonce, body, tag = sealed[:12], sealed[12:-16], sealed[-16:]
    if not hmac.compare_digest(tag, hmac.new(KEY, nonce + body, hashlib.sha256).digest()[:16]):
        return None                      # tampered or wrong key: drop the packet
    return bytes(a ^ b for a, b in zip(body, keystream(nonce, len(body))))

inner = b"src=10.8.0.2 dst=10.20.0.15 | GET /payroll HTTP/1.1"
outer = {"src": "198.51.100.20", "dst": "203.0.113.1 (VPN gateway)", "udp_port": 51820, "payload": seal(inner)}
print("on the wire, anyone sees:", outer["src"], "->", outer["dst"], "udp", outer["udp_port"])
print("payload bytes look random:", outer["payload"][:16].hex(), "...")
print("gateway opens it:", open_(outer["payload"]))
tampered = bytearray(outer["payload"])
tampered[20] ^= 1                        # flip one bit on the way
print("a changed bit is caught:", open_(bytes(tampered)))

# The cost: every packet carries extra headers, so the inner packet must be smaller
for name, overhead in (("WireGuard over IPv4", 20 + 8 + 32), ("WireGuard over IPv6", 40 + 8 + 32)):
    print(f"{name}: overhead {overhead} bytes, inner MTU = 1500 - {overhead} = {1500 - overhead}")
''', long=True)

K.code('zero_trust', r'''
# Zero trust: decide every request on identity, device and context, never on network location alone
def decide(req):
    reasons = []
    if not req["user_verified"]:
        return "deny", ["user not signed in"]
    if not req["device_managed"] or not req["disk_encrypted"] or req["os_patch_days"] > 30:
        return "deny", ["device fails health check"]
    if req["resource"] == "payroll" and req["role"] != "finance":
        return "deny", ["role not allowed for payroll"]
    if req["new_location"] or req["resource"] == "payroll":
        reasons.append("step up: ask for a passkey or MFA again")
        return "challenge", reasons
    return "allow", ["identity, device and role all fine"]

base = {"user_verified": True, "device_managed": True, "disk_encrypted": True, "os_patch_days": 5,
        "role": "engineer", "resource": "wiki", "new_location": False}
cases = {
    "engineer on a healthy laptop opens the wiki": {},
    "same engineer from a new country": {"new_location": True},
    "engineer tries payroll": {"resource": "payroll"},
    "finance user opens payroll": {"role": "finance", "resource": "payroll"},
    "unpatched laptop, even inside the office": {"os_patch_days": 90},
}
for label, change in cases.items():
    verdict, why = decide({**base, **change})
    print(f"{label:45} -> {verdict.upper():9} ({', '.join(why)})")
''', long=True)

K.lesson('idea', 'Defence in depth: layers between attacker and data', f'''
<h3>A school class at the swimming pool</h3>
<p>A teacher goes swimming with twenty eight children. She has read out the rules on the bus. Whoever cannot swim yet wears armbands. A rope with floats separates the shallow part from the deep one. A lifeguard sits on his high chair. And on the wall there is a ring with a rope.</p>
<p>Is this too much? Every single measure has holes. A child was not listening on the bus. An armband has a leak. A rope can be dived under. A lifeguard looks to the other side for ten seconds. But for something bad to happen, all of these have to fail in the same minute and for the same child.</p>
<p>This is called defence in depth. It does not mean that you build one very good wall. It means that you count on every wall having a hole, and put them up in such a way that the holes are not one behind the other.</p>
{wwh('<b>Network defences</b>: a firewall enforces a traffic policy, an IDS or IPS detects (and an IPS also blocks) attacks in traffic, a VPN gives an encrypted tunnel, and zero trust checks every request on identity and device instead of location.',
     'Each layer lowers risk in a different way: firewalls shrink what is reachable, IDS shortens the time attackers stay unnoticed, VPNs protect data in transit, and zero trust limits how far a stolen account can go.',
     'Firewalls match packet fields against ordered rules and track connection state. IDS match signatures or score anomalies. VPNs encapsulate and encrypt packets. Zero trust puts a policy decision point in front of every resource.')}
<h3>Why a wall around the outside was not enough</h3>
<p>For a long time companies built their networks like a castle. A thick wall on the outside, and inside everyone could go everywhere. That was simple, and it had one assumption: whoever is inside belongs here.</p>
<p>In 2013 people got into the network of a large American chain of shops with the access data of a company that looked after the ventilation. This company was allowed inside, for the ventilation. And from inside they reached the tills, because nothing stood between them. The wall was fine. There was only one wall.</p>
{table(['Layer', 'Question it answers', 'Typical products and tools'], [
    ['Perimeter firewall', 'Which traffic may enter or leave?', 'nftables, pf, cloud security groups, next generation firewalls'],
    ['DMZ and segmentation', 'If one zone falls, what else is reachable?', 'VLANs, subnets, microsegmentation'],
    ['IDS / IPS', 'Does this traffic look like an attack?', 'Snort, Suricata, Zeek'],
    ['VPN', 'Can we cross an untrusted network safely?', 'WireGuard, IPsec, OpenVPN'],
    ['Zero trust access', 'Should this user, on this device, reach this app now?', 'Identity aware proxies, BeyondCorp style gateways']])}
<h3>Five questions instead of five products</h3>
<p>Read the middle column. Each layer asks a different question, and that is the point. Two walls that ask the same question have the hole in the same place. The first asks where you come from. The second asks how far you get if one room is lost. The third watches how you behave. The fourth looks after the way. The fifth asks each time anew who you are.</p>
{src('Cheswick and Bellovin, Firewalls and Internet Security (1994), Denning (IEEE TSE 1987), Axelsson (ACM TISSEC 2000), Snort 3 and Suricata documentation, RFC 4301 (IPsec architecture), RFC 7296 (IKEv2), Donenfeld, WireGuard: Next Generation Kernel Network Tunnel (NDSS 2017), Ward and Beyer, BeyondCorp (login 2014), NIST SP 800-207 Zero Trust Architecture (2020), NIST SP 800-41 r1 (firewall policy).')}
''', kw=['defence in depth', 'perimeter', 'castle and moat', 'DMZ', 'Target breach', 'Operation Aurora', 'firewall', 'IDS', 'VPN', 'zero trust'])

K.lesson('firewall', 'Firewalls: rules, state and order', f'''
<h3>The warden at the campsite</h3>
<p>At the entrance of a campsite there is a barrier and a small hut. The warden has a sheet with rules, and he reads it from top to bottom. &ldquo;1. Guests with a wristband: in. 2. The baker&rsquo;s van between six and eight: in. 3. Dogs without a lead: no.&rdquo; If a rule fits, he does what it says and stops reading. At the very bottom there is a sentence printed in bold: &ldquo;Everybody else: no.&rdquo;</p>
<p>A firewall is this warden. Each packet that arrives has a few things written on it: where it comes from, where it wants to go, which kind it is, which door it is looking for. The warden compares this with his sheet.</p>
{viz('cyfirewall')}
<h3>Try all five</h3>
<p>&ldquo;TCP 22 from 203.0.113.5&rdquo; is chosen. Somebody on the internet wants to get to door 22, where the administrator logs in. Rule 1 is about 443, does not fit. Rule 2 is about 22, but only for people from the office, and he is not in the office. Rule 3 is about 23. Nothing fits. So the sentence at the bottom counts.</p>
<p>Now choose &ldquo;TCP 22 from 10.1.2.3 (office)&rdquo;. Rule 2 fits, he goes in, and rule 3 is not even read. And then &ldquo;UDP 53&rdquo;. There is no rule about that, nobody has thought of it. That is precisely where you see what the bold sentence is good for. What was forgotten stays outside.</p>
{wwh('<b>A firewall</b> enforces a policy on traffic between networks or hosts, using ordered rules over packet fields and, when stateful, a connection table.',
     'It reduces the attack surface: services that are not reachable cannot be attacked from outside, and outbound rules make it harder for malware to call home.',
     'Check rules top down, first match wins, default deny. A stateful firewall adds each outbound connection to a table and allows inbound packets only if they match an entry with addresses and ports swapped.')}
<h3>The order is part of the rule</h3>
<p>Suppose somebody writes a new first line: &ldquo;Everybody with a car: in.&rdquo; Below it there is still &ldquo;Dogs without a lead: no.&rdquo; Now a car comes with three dogs that are jumping about. The warden reads the first line, opens the barrier and stops reading. The rule about the dogs is still there, it is printed properly, and it will never be read again.</p>
<p>This is called shadowing. In real firewalls with a thousand lines there are dozens of such dead rules. Everyone thinks that they protect. That is why the narrow rules go to the top and the wide ones to the bottom.</p>
{run('firewall')}
<h3>The stamp on the hand</h3>
<p>Look at the last two lines of the output. &ldquo;Reply from the web server allowed: True. Unsolicited packet allowed: False.&rdquo; This is the most important invention since the barrier.</p>
<p>A guest goes out to buy bread. If he comes back, does he have to prove everything again? The warden gave him a stamp on the hand as he went out. Whoever has the stamp comes back in. Whoever claims to be coming back and has no stamp does not.</p>
<p>The firewall keeps a list: this computer inside has just asked something of that one outside. If the answer comes, it fits an entry in the list and goes through. If something comes that calls itself an answer and nobody asked, it stays outside. That is why your laptop at home can read any page in the world, and nobody from outside can simply get to your laptop.</p>
{table(['Type', 'Looks at', 'Strength', 'Weakness'], [
    ['Stateless packet filter', 'Header fields of each packet', 'Very fast, simple', 'No idea of connections, easy to get wrong'],
    ['Stateful firewall', 'Headers plus a connection table', 'Replies handled safely, default for hosts and clouds', 'State table can be flooded'],
    ['Application proxy / WAF', 'Application data such as HTTP', 'Blocks SQL injection and similar', 'Slower, must understand each protocol'],
    ['Next generation firewall', 'Applications, users, threats', 'One box with IPS, TLS inspection, identity', 'Cost, complexity, TLS inspection privacy issues'],
    ['Host firewall', 'Traffic of one machine', 'Protects inside the network too', 'Must be managed on every host']])}
{fxs(fx('First match', 'action = action of the smallest i with match(rule<sub>i</sub>, packet), else default', 'TCP 22 from 203.0.113.5 fails rules 1 and 2, so the default deny applies.', key=True),
     fx('State table size', 'entries &asymp; new connections per second &times; idle timeout', '2000 per second &times; 120 s = 240000 entries (Little’s law again).'))}
<h3>How big does the list get</h3>
<p>The second formula is the museum again: 2000 new conversations a second, and each entry is kept for 120 seconds. That makes 240,000 entries. If the list is full, no new conversation gets through, not even a genuine one. The firewall can be flooded itself, just like the reservation book in the last chapter.</p>
{note('Write rules from the most specific to the most general, log denies, and review the rule set regularly. Old allow rules for projects that ended are a common way in.', 'tip')}
''', kw=['firewall', 'packet filter', 'stateless', 'stateful', 'connection tracking', 'first match', 'default deny', 'shadowing', 'Check Point', 'next generation firewall', 'web application firewall', 'WAF', 'nftables', 'iptables', 'security groups', 'DMZ'])

K.lesson('ids', 'Intrusion detection and prevention', f'''
<h3>The ticket inspector and the grandmother</h3>
<p>A ticket inspector has twelve photos of well known fare dodgers in his pocket. If he sees one of the twelve, he is sure. If a new one comes, he does not notice anything, because there is no photo of him.</p>
<p>A grandmother is sitting in the kitchen, and the children are playing in the next room. She has no photos. She just knows what it normally sounds like. If it is suddenly completely quiet, she gets up. Sometimes they have only fallen asleep. Sometimes they are painting the sofa.</p>
<p>These are the two ways in which a system notices attacks. The first compares with known patterns, which are called signatures. The second learns what is normal and reports what is not, which is called an anomaly. The first makes few mistakes and never finds anything new. The second finds new things and gets up for nothing now and then.</p>
{wwh('<b>IDS</b> (detect and alert) and <b>IPS</b> (detect and block) inspect network traffic (NIDS) or host activity (HIDS) for attacks, using signatures, anomaly scores or both.',
     'Firewalls allow some traffic by design, and attacks hide inside allowed traffic. Detection shortens the time an attacker stays unnoticed, which reports put at days to months.',
     'Signatures: match fields and content patterns. Anomalies: model normal (mean and standard deviation, or machine learning) and alert beyond a threshold. Measure with a labelled test set: precision, recall, F1.')}
{run('ids')}
<h3>The inspector at the top</h3>
<p>The first four lines are the inspector. A normal page, nothing. A request that contains a strange path upwards: there is a photo of it. A request that tries to talk to the database: there is a photo of that too. A normal login, nothing.</p>
<h3>The grandmother below</h3>
<p>In normal minutes there were about 4 failed logins, sometimes 3, sometimes 6. Somebody always mistypes. The mean is 4.17, and the usual deviation is 1.21. Now each new minute is measured in units of this usual deviation. 7 failures: (7 − 4.17) / 1.21 = 2.3 units. That is a lot, but it happens. 41 failures: (41 − 4.17) / 1.21 = 30.4 units. That does not happen.</p>
<p>The line between &ldquo;happens&rdquo; and &ldquo;does not happen&rdquo; is set at 3 here. This is a decision that a person made, and you can make it yourself now.</p>
{viz('cyids')}
<h3>Move the slider</h3>
<p>At 3 the two bad minutes are found and nothing else is reported. Set it to 1. Now a minute with 8 failures also triggers an alarm, although only a few people came back from lunch. Set it to 6. The big attack is still caught. But somebody who tries only 15 times a minute would get through.</p>
<p>It is the same with a smoke alarm in the kitchen. If it is set too finely, it goes off with every slice of toast, and after two weeks somebody takes the battery out. If it is set too coarsely, it wakes you when the curtain is burning.</p>
{fxs(fx('z score', 'z = (x &minus; &mu;) / &sigma;, alert if z &gt; k', 'Normal failures: &mu; = 4.17, &sigma; = 1.21. 41 failures gives z &asymp; 30.4, an alert. With k = 3, about 0.27% of normal minutes still cross the line (two sided, for a normal distribution).', key=True),
     fx('Precision and recall', 'P = TP / (TP + FP), R = TP / (TP + FN), F1 = 2PR / (P + R)', 'TP = 90, FP = 10, FN = 30: P = 0.90, R = 0.75, F1 = 0.82.', key=True),
     fx('Base rate (Bayes)', 'P(attack | alert) = P(alert | attack) P(attack) / P(alert)', 'Detection 99.9%, false alarms 0.1%, attacks 1 in 100000 events: only about 1% of alerts are real.', key=True),
     fx('EWMA baseline', 'S<sub>t</sub> = &alpha;x<sub>t</sub> + (1 &minus; &alpha;)S<sub>t&minus;1</sub>', '&alpha; = 0.2, S = 100, x = 150: S = 110. The baseline follows slow change but not sudden bursts.'))}
<h3>The bottle tops on the beach</h3>
<p>The third formula is the one that surprises people most. Imagine somebody with a metal detector on the beach. The device is excellent, it finds 99.9 percent of all gold rings and beeps by mistake only once in a thousand times. It beeps. Is it a ring?</p>
<p>Count. Among 100,000 places there is one ring. The device finds it. For the other 99,999 it beeps falsely 100 times. So it beeps 101 times, and once it is a ring. An alarm from this very good device is right in one case out of a hundred.</p>
<p>It is no different in a network. Millions of harmless events, a handful of bad ones. The people who sit in front of the screens spend most of their day digging up bottle tops. A good system is not the one that beeps most. It is one whose beeping people still get up for after a year.</p>
{table(['Approach', 'Finds', 'False alarms', 'Example'], [
    ['Signature', 'Known attacks precisely', 'Few, if rules are good', 'Snort and Suricata rules, YARA for files'],
    ['Anomaly', 'New and unusual behaviour', 'More, needs tuning', 'Login burst, data leaving at night'],
    ['Network security monitoring', 'Evidence for investigation', 'Not an alarm by itself', 'Zeek logs, full packet capture'],
    ['Host IDS', 'File changes, suspicious processes', 'Moderate', 'OSSEC, Wazuh, EDR agents']])}
''', kw=['intrusion detection', 'IDS', 'IPS', 'NIDS', 'HIDS', 'signature', 'anomaly detection', 'Snort', 'Suricata', 'Zeek', 'Bro', 'Denning', 'z score', 'EWMA', 'precision', 'recall', 'F1', 'base rate fallacy', 'Axelsson'])

K.lesson('vpn', 'VPNs: IPsec, TLS VPNs and WireGuard', f'''
<h3>The works bus with the dark windows</h3>
<p>A factory lies at the edge of the town. The workers come from the station, and on the way there are people who look at who is going where. So the factory sends a bus with dark windows. Whoever is standing at the roadside sees: a bus is driving from the station to the factory gate. He does not see who is in it, and not in which hall the people will be working.</p>
<p>At the gate everybody gets off, and from there each goes to his own hall. For the last part of the way the bus does not help any more.</p>
<p>A VPN is this bus. Every packet of yours is locked, with address and everything, and put into a new packet. On the new one there is only: from the laptop to the gateway of the company. There it is unpacked, and it goes on.</p>
{viz('cyvpn')}
<h3>Three ways to send the same password</h3>
<p>Start with &ldquo;None&rdquo;. In the café somebody is listening, and he reads the name and the password. Then &ldquo;HTTPS&rdquo;. Now he sees a locked letter, but the address is still on the envelope: he knows which shop you are visiting. Then the tunnel. Now he only sees the bus.</p>
<p>Pay attention to the last step with the tunnel. Somebody still knows where you are going: whoever runs the bus. You have not made the watcher disappear. You have swapped him for another one, and you should ask yourself whether you trust this one more.</p>
{wwh('<b>A VPN</b> encapsulates packets inside encrypted, authenticated packets between two tunnel endpoints, giving confidentiality and integrity across an untrusted network.',
     'It protects traffic from local eavesdroppers, joins networks securely and gives remote staff access to internal services.',
     'A handshake authenticates both ends and agrees keys (IKEv2, TLS, or the Noise framework in WireGuard). Each packet is then sealed with an AEAD cipher and a counter that stops replay.')}
{run('tunnel')}
<h3>What is on the wire</h3>
<p>Line 1 is what everybody can see: from one address to the gateway. Line 2 is the content, and it looks like noise. Line 3 is what the gateway takes out: the real sender, the real destination and the question about the payroll. Line 4 shows what happens if somebody changes one single bit on the way. <code>None</code>. The whole packet is thrown away, nobody tries to guess what it meant.</p>
<h3>Thick walls cost seats</h3>
<p>The bus is as long as any other, but its walls are thicker. So fewer people fit in. A normal packet may be 1500 bytes long. The outer address, the small header and the seal need 60 of them, or 80 with the newer kind of address. That leaves 1440 or 1420.</p>
<p>This is not just a number for an exam. If somebody forgets this, small packets get through and big ones do not. Then the login works, the short text loads, and with the first big file everything stands still. Whoever knows the number 1420 finds this in five minutes. Whoever does not, looks for two days.</p>
{table(['VPN', 'Year', 'Crypto', 'Notes'], [
    ['IPsec (ESP with IKEv2)', '1998, IKEv2 2005', 'AES-GCM, SHA-2, DH or ECDH, configurable', 'Standard in routers and site to site links, complex'],
    ['OpenVPN', '2001', 'TLS with configurable ciphers', 'Runs over UDP or TCP 443, flexible'],
    ['WireGuard', '2017, Linux 5.6 in 2020', 'Curve25519, ChaCha20-Poly1305, BLAKE2s (fixed)', 'Small and fast, about 4000 lines'],
    ['SSL VPN appliances', '2000s', 'TLS', 'Common, and a frequent target when unpatched']])}
{fxs(fx('Tunnel MTU', 'inner MTU = link MTU &minus; outer IP &minus; UDP &minus; tunnel header and tag', 'WireGuard over IPv6: 1500 &minus; 40 &minus; 8 &minus; 32 = 1420, the default. Over IPv4: 1440.', key=True))}
<h3>The bus stop as a target</h3>
<p>A gateway stands directly on the internet, it has to. So everyone can knock on it. In the past years some of the worst break-ins came through exactly these devices, because nobody had installed the update. The device that was supposed to protect was the open door. If you run one, its updates come before all others.</p>
''', kw=['VPN', 'tunnel', 'encapsulation', 'IPsec', 'ESP', 'IKEv2', 'OpenVPN', 'WireGuard', 'Noise protocol', 'ChaCha20-Poly1305', 'site to site', 'remote access', 'MTU'])

K.lesson('zerotrust', 'Zero trust and segmentation', f'''
<h3>The white coat in the hospital</h3>
<p>In a hospital a person in a white coat walks down the corridor. Nobody stops them, everybody greets them. The coat says: belongs here. If the medicine cabinet were opened to everyone with a coat, a coat from a costume shop would be enough.</p>
<p>So the cabinet asks. Each time. Who are you, card please. Are you on duty on this ward today? For this medicine there have to be two of you. It does not matter that the same person was here ten minutes ago, and that they are standing in the middle of the hospital.</p>
<p>This is what zero trust means. The place where you are standing is not a proof. Each door asks for itself.</p>
{wwh('<b>Zero trust</b>: never trust, always verify. Every access is decided on identity, device health and context, with least privilege, no matter where the request comes from.',
     'Perimeters fail through phishing, stolen VPN credentials and suppliers. Zero trust limits what a stolen account or a hacked laptop can reach.',
     'A policy decision point evaluates each request using identity, device posture, resource sensitivity and signals such as location. A policy enforcement point allows, denies or asks for step up authentication.')}
{run('zero_trust')}
<h3>Five times at the cabinet</h3>
<p>First: the right person, a healthy device, the right task. Go ahead. Second: the same person, but suddenly from another country. Perhaps on holiday, perhaps not. So not a no, but &ldquo;show me your key again&rdquo;. Third: the engineer would like to see the salaries. Everything about him is genuine, it is just not his task.</p>
<p>The fourth line is interesting: somebody from finance who is allowed to see the payroll is asked once more all the same. The matter is delicate enough to ask twice. The fifth is the real break with the past: somebody is sitting in the middle of the office, on the company&rsquo;s cable, and is refused because the laptop has not had an update. In the castle he would have been inside long ago.</p>
{steps('Moving towards zero trust', [
    'List your users, devices, applications and data, and mark the most valuable.',
    'Make identity strong: single sign on, MFA or passkeys for everyone.',
    'Check device health: managed, patched, disk encrypted, endpoint protection running.',
    'Put applications behind an identity aware proxy instead of a flat VPN.',
    'Segment the network so each workload reaches only what it needs.',
    'Log every decision and watch for unusual access.'])}
<h3>In small steps</h3>
<p>Nobody rebuilds a hospital in a week. The first step in the box is a list, and it is the one that is most often skipped. You cannot put a lock on a cupboard that you do not know exists.</p>
<h3>Between the rooms</h3>
<p>The second half of the idea is called segmentation: walls inside too. With 50 machines there are 50 × 49 = 2450 possible connections from each one to every other. If you look at which ones are really needed, there are perhaps 60. The other 2390 have only one use, namely for somebody who has got into one machine and is looking for the next.</p>
{fxs(fx('Microsegmentation pairs', 'possible directed flows = n(n &minus; 1)', '50 workloads: 2450 possible flows. Allowing only the few dozen that are needed removes most paths for lateral movement.', key=True))}
''', kw=['zero trust', 'BeyondCorp', 'NIST SP 800-207', 'Kindervag', 'policy decision point', 'policy enforcement point', 'device posture', 'least privilege', 'segmentation', 'microsegmentation', 'lateral movement', 'identity aware proxy'])

K.lesson('versus', 'Network defences compared', f'''
<h3>Who does what</h3>
<p>These words are often mixed up, because all of these things sit on the same cable. Go back to the campsite. The warden with the sheet is the firewall. Somebody who walks around and notes what looks strange is the detection system. If he may also throw people out at once, he is the prevention system. The bus with the dark windows is the VPN. And if each caravan has its own lock which asks, that is zero trust.</p>
{versus('Network defences side by side', ['', 'Firewall', 'IDS', 'IPS', 'VPN', 'Zero trust'], [
    ['Main job', 'Allow or block by policy', 'Detect and alert', 'Detect and block in line', 'Encrypt traffic across untrusted networks', 'Decide each request on identity and device'],
    ['Placement', 'Network edges, hosts, cloud', 'Copy of traffic (tap or span port)', 'In the traffic path', 'Endpoints and gateways', 'In front of every application'],
    ['Risk if wrong', 'Open holes, or blocked business', 'Missed attacks, alert fatigue', 'Blocking real users', 'Gateway flaws expose the network', 'Complex rollout, user friction'],
    ['Stops', 'Unwanted connections', 'Nothing by itself', 'Known attacks in traffic', 'Eavesdropping and tampering', 'Stolen account moving laterally'],
    ['Examples', 'nftables, security groups', 'Zeek, Suricata in IDS mode', 'Suricata inline, NGFW', 'WireGuard, IPsec', 'BeyondCorp, identity aware proxies']],
    'Use all of them: default deny firewalls, monitoring with tuned alerts, modern VPNs kept patched, and a steady move to zero trust access.')}
<h3>The row with the risks</h3>
<p>Read the row &ldquo;Risk if wrong&rdquo;. With the detection system, a mistake costs a night&rsquo;s sleep. With the prevention system it costs customers, as it throws them out. That is why many let a new rule only watch for a few weeks before it is allowed to act. That is a good habit for every machine that decides about people.</p>
''', kw=['comparison', 'firewall versus IDS', 'IDS versus IPS', 'VPN', 'zero trust'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The apprentice at the border of the field</h3>
<p>Somebody who learns to build fences first learns that a fence keeps the sheep in. Then he learns that it is only as good as its gate. Later that a fox comes underneath and a deer over the top. And at the end that a good dog and a look at the flock every evening are worth more than another row of wire.</p>
{ladder(
    '<p>Firewalls block, IDS watch, VPNs encrypt, and zero trust checks every request. No single tool is enough.</p>',
    '<p>First match rules with default deny, stateful tables, DMZ design, signature and anomaly detection, precision, recall and the base rate, and VPN encapsulation with MTU maths.</p>',
    '<p>Rule set analysis (shadowing and redundancy), IDS evasion (fragmentation, Ptacek and Newsham 1998), Zeek scripting, IKEv2 and the Noise framework, zero trust architecture per SP 800-207, microsegmentation.</p>',
    '<p>Encrypted traffic classification, adversarial ML against detectors, hardware pattern matching (Aho-Corasick at line rate), verified implementations of WireGuard and TLS, and formal models of policy.</p>')}
{grow('Say what each defence does and where it sits.',
      'Write rules, read alerts with precision and recall, and set up a tunnel in a lab.',
      'Design layered architectures and measure their effect.')}
<p>If you are on the first step, write down the rules for an imaginary campsite, with the bold sentence at the bottom. Then let somebody else play guests who try to get in. After ten minutes you will have understood what order means.</p>
''', kw=['beginner', 'expert', 'IDS evasion', 'Ptacek and Newsham', 'Aho-Corasick', 'encrypted traffic analysis'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the museums of Visby</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of Gotland three small museums share one office and one network. In the network there are the two computers in the office, three tills, four screens with films, a box for the heating, a printer and a server with the pictures of the collection. Twelve devices.</p>
<p>Ingrid does the bookkeeping. Elias, who is studying computing, helps in the summer. He asks her who can get to what. &ldquo;Everybody to everything,&rdquo; says Ingrid, &ldquo;it is all our own.&rdquo; He draws twelve dots on a sheet and does the sum: 12 × 11 = 132 possible directions.</p>
<p>Then they go through together what is really needed. The tills have to reach the server with the prices. The screens fetch films from the picture server. The office reaches the printer, the server and the tills. The heating only has to talk to the company that looks after it. In the end there are 14 arrows on the sheet.</p>
<p>&ldquo;And the heating company,&rdquo; asks Elias, &ldquo;can it get in?&rdquo; It can. There is a password for it that has been the same for six years. From the heating box you can get to the tills. Ingrid remembers the story of the American shops and puts down her coffee.</p>
<p>In one afternoon they divide the network into four parts: office, tills, exhibition, building. Between them there is a sheet with 14 lines, and at the bottom the bold sentence. The first morning one screen stays black. It had also been fetching the time from the server, which nobody knew. That becomes line 15.</p>
<p>In August the heating company reports that it has had a break-in, and that all its customers should change their passwords. Ingrid changes it. Then she looks at the sheet. From the heating you can get to the heating, and nowhere else.</p>
<h3>A wrong belief: &ldquo;With a VPN I am safe on the internet&rdquo;</h3>
<p>Advertisements like to put it that way. Go back to the bus. It protects the way from the café to the gate, from people at the roadside. It does not check whether the shop at the end is honest. It does not check whether you type your password into a false page. If you open a bad attachment, it is brought to you through a very well protected tunnel.</p>
<p>And most of what the bus does, the padlock in the browser already does today. A VPN is good for getting into the network of your company from outside, or if you do not trust the network you are sitting in. It is a bus. It is not a doctor and not a bodyguard.</p>
<h3>What you should take with you</h3>
<ul><li>Every wall has a hole. Several walls that ask different questions do not have it in the same place.</li><li>The first rule that fits decides. Narrow rules to the top, and at the very bottom: everybody else, no.</li><li>Patterns find what is known, deviations find what is new. With rare events most alarms are false even with a very good device.</li><li>A tunnel hides the content and the destination from the people along the way. Whoever runs the tunnel sees it.</li><li>The place where somebody is standing is not a proof. n machines have n × (n − 1) directions, and very few of them are needed.</li></ul>
<p>Something for today: draw the devices in your home as dots on a sheet, including the television, the vacuum cleaner and the light bulbs that have an app. Draw an arrow for everything that really needs to talk to something else. Then look whether your router has a guest network. Whatever has no arrow to your laptop can move over there tonight.</p>
{recap([
    '<b>Defence in depth</b>: firewalls, IDS and IPS, VPNs and zero trust, each covering others’ gaps. Perimeters alone failed (Target 2013).',
    '<b>Firewall</b>: ordered rules, first match wins, default deny. Stateful tables let replies in. Watch for shadowed rules.',
    '<b>Types</b>: stateless filter, stateful, application proxy and WAF, NGFW, host firewall. DMZ for public servers.',
    '<b>IDS and IPS</b>: signatures (Snort 1998, Suricata 2010) versus anomalies (Denning 1987). Zeek logs everything for analysis.',
    '<b>Maths</b>: z = (x &minus; &mu;)/&sigma;, P = TP/(TP + FP), R = TP/(TP + FN), F1 = 2PR/(P + R). Base rate: most alerts can be false.',
    '<b>VPN</b>: encrypted encapsulation. IPsec with IKEv2, OpenVPN, WireGuard (Curve25519, ChaCha20-Poly1305, 1420 byte MTU).',
    '<b>Zero trust</b>: BeyondCorp 2014, NIST SP 800-207. Identity, device health, least privilege, per request decisions, microsegmentation.'],
    'Next, Network and Systems 1.3: wireless security, from WEP’s failure to WPA3.')}
{files('Three tasks: a first match port filter, a CIDR aware packet filter, and z score anomaly alerts.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does "default deny" mean in a firewall?', ['Deny the first packet', 'Anything not clearly allowed by a rule is blocked', 'Deny only Telnet', 'Turn the firewall off by default'], 1, 'Last rule.', 'It is the safe default: forgotten services stay unreachable.')
K.quiz('e', 'What is the main difference between an IDS and an IPS?', ['An IDS is faster', 'An IPS sits in the traffic path and can block, an IDS only alerts', 'An IDS encrypts traffic', 'There is none'], 1, 'Prevention.', 'IPS is inline, IDS usually watches a copy of the traffic.')
K.quiz('e', 'On café Wi-Fi with HTTPS but no VPN, what can the watcher still see?', ['Your password', 'Which server you connect to, and usually its name', 'Nothing at all', 'The page contents'], 1, 'Headers.', 'IP headers stay readable, and the server name often appears in DNS or the TLS handshake.')
K.quiz('e', 'Zero trust means', ['Trust no one, so block everything', 'Do not trust a request because of network location, verify identity and device every time', 'Use zero passwords', 'Remove all firewalls'], 1, 'Verify.', 'Location inside the office is no longer proof of trust.')
K.quiz('m', 'Rule 1: allow TCP from any to any port. Rule 2: deny TCP to port 23. What happens to Telnet?', ['Denied', 'Allowed, because rule 1 matches first and rule 2 is shadowed', 'Logged and denied', 'Dropped by default'], 1, 'Order.', 'First match wins, so put specific rules above general ones.')
K.quiz('m', 'Why does a stateful firewall not need a rule allowing every inbound reply?', ['Replies are never sent', 'It records outbound connections and allows only packets that match them', 'It trusts port 443', 'It decrypts replies'], 1, 'State table.', 'The reply matches an entry with the addresses and ports swapped.')
K.quiz('m', 'Signature based detection is weak against', ['Known attacks', 'New attacks with no signature yet', 'Port scans', 'Any attack'], 1, 'Zero day.', 'Anomaly detection or behaviour analysis helps there.')
K.quiz('m', 'Which algorithms does WireGuard use?', ['RSA and 3DES', 'Curve25519, ChaCha20-Poly1305 and BLAKE2s', 'MD5 and RC4', 'Any the user picks'], 1, 'Fixed set.', 'No negotiation means less code and no downgrade attacks. A flaw would mean a new version.')
K.quiz('m', 'What does a DMZ protect against?', ['Viruses on laptops', 'A hacked public server reaching the internal network directly', 'Power cuts', 'Phishing'], 1, 'Separate zone.', 'Public servers sit between two firewalls with tight rules into the inside.')
K.quiz('h', 'An IDS has 99.9% detection and 0.1% false alarms, and 1 in 100000 events is an attack. Roughly what fraction of alerts are real?', ['99.9%', 'About 1%', '50%', '0.1%'], 1, 'Axelsson 2000.', '0.999 &times; 10<sup>&minus;5</sup> against 0.001 &times; 0.99999: about 1 real alert in 101.')
K.quiz('h', 'Precision 0.9 and recall 0.75 give an F1 score of about', ['0.83', '0.82', '0.675', '0.9'], 1, 'Harmonic mean.', '2 &times; 0.9 &times; 0.75 / 1.65 = 0.818.')
K.quiz('h', 'Why is the inner MTU of a tunnel smaller than 1500?', ['Encryption compresses data', 'Outer headers and the authentication tag take room in each 1500 byte packet', 'VPNs are slow', 'IPv6 needs it'], 1, 'Overhead.', 'WireGuard over IPv6 adds 80 bytes, so 1420 bytes are left.')
K.quiz('h', 'What is lateral movement?', ['Moving a server rack', 'An attacker using one compromised machine to reach others inside the network', 'Load balancing', 'DNS failover'], 1, 'Hopping.', 'Segmentation and zero trust limit it.')
K.quiz('x', 'In the style of a CMU 18-731 question: Ptacek and Newsham (1998) showed IDS evasion by insertion and evasion. What is the root cause?', ['Weak encryption', 'The IDS reassembles traffic differently from the target host, so they see different data', 'Slow hardware', 'Too many rules'], 1, 'Ambiguity.', 'Overlapping fragments and TTL tricks exploit differences. Normalisation and target based reassembly are the fixes.')
K.quiz('x', 'In the style of an IISc security exam: a firewall rule set has rules r<sub>1</sub> to r<sub>n</sub>. When is r<sub>j</sub> redundant?', ['When it is longer', 'When removing it does not change the decision for any packet', 'When it is a deny rule', 'When it is the last rule'], 1, 'Same function.', 'Shadowed rules are one kind: an earlier rule matches all its packets with a different action, so r<sub>j</sub> never fires.')

K.calc('e', 'Rule 1 allows TCP 443 from anyone, rule 2 allows TCP 22 from 10.0.0.0/8, rule 3 denies TCP 23, rule 4 is default deny. Which rule decides a TCP 22 packet from 203.0.113.5?', '4', 'Check in order.', ['Rule 1: port 443 only.', 'Rule 2: source not in 10.0.0.0/8. Rule 3: port 23 only.', eq('rule 4, default deny')], check=4)
K.calc('e', 'How many addresses does 10.0.0.0/8 contain?', '16777216', '2<sup>32 &minus; 8</sup>.', ['32 &minus; 8 = 24 host bits.', '2<sup>24</sup> = 16777216.', eq('16777216')], check=2 ** 24)
K.calc('e', 'An IDS raised 100 alerts: 90 real attacks, 10 false alarms. What is its precision in percent?', '90', 'TP / (TP + FP).', ['90 / 100.', '= 0.90.', eq('90%')], check=round(100 * 90 / 100))
K.calc('m', 'Same IDS missed 30 attacks. What is its recall in percent?', '75', 'TP / (TP + FN).', ['90 / (90 + 30) = 90 / 120.', '= 0.75.', eq('75%')], check=round(100 * 90 / 120))
K.calc('m', 'With P = 0.9 and R = 0.75, what is F1 in percent? Round to a whole number.', '82', '2PR / (P + R).', ['2 &times; 0.675 = 1.35.', '1.35 / 1.65 = 0.818.', eq('82%')], check=round(100 * 2 * 0.9 * 0.75 / 1.65))
K.calc('m', 'Normal traffic: mean 100 requests per minute, standard deviation 15. A minute has 160. What is the z score?', '4', '(x &minus; &mu;) / &sigma;.', ['160 &minus; 100 = 60.', '60 / 15 = 4.', eq('z = 4')], check=(160 - 100) // 15)
K.calc('m', 'WireGuard over IPv6 adds 40 + 8 + 32 bytes. What inner MTU is left on a 1500 byte link?', '1420', 'Subtract.', ['40 + 8 + 32 = 80.', '1500 &minus; 80.', eq('1420')], check=1500 - 80)
K.calc('m', 'A firewall sees 2000 new connections per second and keeps idle entries for 120 seconds. About how many state table entries does it hold?', '240000', 'Little’s law.', ['L = &lambda;W.', '2000 &times; 120.', eq('240000')], check=2000 * 120)
K.calc('h', 'A SIEM gets 10<sup>9</sup> events a day, and a rule fires falsely on 0.01% of them. How many false alerts a day?', '100000', '10<sup>9</sup> &times; 10<sup>&minus;4</sup>.', ['0.01% = 0.0001.', '10<sup>9</sup> &times; 0.0001 = 10<sup>5</sup>.', eq('100000 false alerts')], check=10 ** 9 // 10 ** 4)
K.calc('h', 'EWMA baseline with &alpha; = 0.2: previous S = 100, new value x = 150. What is the new S?', '110', '&alpha;x + (1 &minus; &alpha;)S.', ['0.2 &times; 150 = 30.', '0.8 &times; 100 = 80.', eq('S = 110')], check=round(0.2 * 150 + 0.8 * 100))
K.calc('h', 'For normal data, about 0.27% of values lie more than 3 standard deviations from the mean. In 10000 normal minutes, about how many false alarms does a 3 sigma rule give?', '27', '10000 &times; 0.0027.', ['0.27% = 0.0027.', '10000 &times; 0.0027 = 27.', eq('about 27')], check=round(10000 * 0.0027))
K.calc('h', 'Detection 99.9%, false alarms 0.1%, attacks 1 in 100000 events. What percent of alerts are real? Round to a whole number.', '1', 'Bayes.', ['True: 0.999 &times; 0.00001 = 0.00000999.', 'False: 0.001 &times; 0.99999 = 0.00099999.', eq('0.00000999 / 0.00100998 &asymp; 1%')], check=round(100 * 0.999e-5 / (0.999e-5 + 0.001 * 0.99999)))
K.calc('x', 'Microsegmentation: how many possible directed flows exist between 50 workloads?', '2450', 'n(n &minus; 1).', ['Each of 50 can talk to 49 others.', '50 &times; 49.', eq('2450')], check=50 * 49)
K.calc('x', 'WireGuard over IPv4 adds 20 + 8 + 32 bytes. What inner MTU is left on a 1500 byte link?', '1440', 'Subtract.', ['20 + 8 + 32 = 60.', '1500 &minus; 60.', eq('1440')], check=1500 - 60)

K.assign('first_match', 'e', 'A first match port filter',
         '<p>Write <code>first_match(rules, port)</code>. Each rule is [port, action], where port is a number or the text "any". Return the action of the first rule that matches the port, or "deny" if none matches.</p>',
         '''
def first_match(rules, port):
    # your code here
    pass
''', [('first_match([[443, "allow"], [23, "deny"]], 443)', 'allow'), ('first_match([[443, "allow"], [23, "deny"]], 22)', 'deny'), ('first_match([["any", "allow"], [23, "deny"]], 23)', 'allow')],
         '''
def first_match(rules, port):
    for rule_port, action in rules:
        if rule_port == "any" or rule_port == port:
            return action
    return "deny"
''', 'Loop over the rules in order and return as soon as one matches. After the loop, return "deny".', '<p>The third test shows shadowing: the deny for port 23 is never reached because "any" matches first.</p>')
K.assign('cidr_filter', 'm', 'A packet filter with networks',
         '<p>Write <code>cidr_filter(rules, src, port)</code>. Each rule is [action, network, port] such as ["allow", "10.0.0.0/8", 22]. A rule matches if <code>src</code> is inside the network and the port is equal. Return the first matching action, or "deny". Use <code>ipaddress.ip_address</code> and <code>ipaddress.ip_network</code>.</p>',
         '''
from ipaddress import ip_address, ip_network

def cidr_filter(rules, src, port):
    # your code here
    pass
''', [('cidr_filter([["allow", "10.0.0.0/8", 22]], "10.1.2.3", 22)', 'allow'), ('cidr_filter([["allow", "10.0.0.0/8", 22]], "203.0.113.5", 22)', 'deny'), ('cidr_filter([["deny", "192.168.1.0/24", 80], ["allow", "0.0.0.0/0", 80]], "192.168.1.9", 80)', 'deny'), ('cidr_filter([["deny", "192.168.1.0/24", 80], ["allow", "0.0.0.0/0", 80]], "192.168.2.9", 80)', 'allow')],
         '''
from ipaddress import ip_address, ip_network

def cidr_filter(rules, src, port):
    for action, net, rule_port in rules:
        if ip_address(src) in ip_network(net) and port == rule_port:
            return action
    return "deny"
''', 'ip_address(src) in ip_network(net) tests whether an address is inside a network.', '<p>0.0.0.0/0 contains every IPv4 address, so it is the usual way to write "from anyone".</p>')
K.assign('z_alerts', 'h', 'Z score anomaly alerts',
         '<p>Write <code>z_alerts(counts, k)</code> that returns the list of positions i where |counts[i] &minus; mean| / sd is greater than k. Use the population standard deviation (<code>statistics.pstdev</code>). If the standard deviation is 0, return an empty list.</p>',
         '''
import statistics

def z_alerts(counts, k):
    # your code here
    pass
''', [('z_alerts([4, 5, 3, 6, 4, 5, 4, 3, 6, 4, 40], 3)', [10]), ('z_alerts([1, 2, 3, 4, 5], 1)', [0, 4]), ('z_alerts([5, 5, 5, 5], 2)', [])],
         '''
import statistics

def z_alerts(counts, k):
    mean = statistics.mean(counts)
    sd = statistics.pstdev(counts)
    if sd == 0:
        return []
    return [i for i, x in enumerate(counts) if abs(x - mean) / sd > k]
''', 'Compute mean and pstdev once, guard against sd = 0, then use a list comprehension with enumerate.', '<p>Including the attack in the data raises the mean and sd, which can hide it. Real detectors learn the baseline from clean training data, as the animation does.</p>')

K.must('Layers', 'Defence in depth: firewall, IDS/IPS, VPN, zero trust. Perimeter alone fails (Target 2013, Aurora 2009 led to BeyondCorp).')
K.must('Firewall', 'Ordered rules, first match, default deny, shadowing. Stateless versus stateful (Check Point 1994). WAF, NGFW, DMZ, security groups, nftables.')
K.must('IDS and IPS', 'Signature (Snort 1998, Suricata 2010) versus anomaly (Denning 1987). Zeek logs. IPS inline. Evasion by ambiguous reassembly.')
K.must('Metrics', 'z = (x &minus; &mu;)/&sigma;. P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2PR/(P+R). Base rate: 99.9% detector, 1 in 10<sup>5</sup> attacks, 1% real.')
K.must('VPN', 'Encapsulate and encrypt. IPsec ESP with IKEv2, OpenVPN, WireGuard (Curve25519, ChaCha20-Poly1305, BLAKE2s). MTU 1500 &minus; 80 = 1420.')
K.must('Zero trust', 'Never trust location. Identity, device health, least privilege, per request. NIST SP 800-207 (2020). Microsegmentation limits lateral movement.')

T = K.topic(
    slug='cy-firewall', topic='cy-firewall', step=(1, 'Defending the network', 'cy-s1', 'Network attacks and how to stop them, firewalls, intrusion detection and VPNs, and the security of wireless networks.', 'Intermediate'),
    title='Firewalls, intrusion detection, VPNs and zero trust', short='Firewalls and IDS', badge='1.2', minutes=80,
    lead='The layers that defend a network: firewall rules with first match and default deny, stateful inspection, DMZs and WAFs, signature and anomaly intrusion detection with z scores, precision, recall and the base rate fallacy, VPN tunnels from IPsec to WireGuard with MTU maths, and zero trust access with segmentation.',
    desc='firewall, packet filter, stateful firewall, connection tracking, first match, default deny, rule shadowing, DMZ, web application firewall, WAF, next generation firewall, nftables, iptables, security groups, intrusion detection system, IDS, IPS, Snort, Suricata, Zeek, signature detection, anomaly detection, z score, EWMA, precision, recall, F1, base rate fallacy, VPN, IPsec, IKEv2, ESP, OpenVPN, WireGuard, tunnel MTU, zero trust, BeyondCorp, NIST SP 800-207, microsegmentation, lateral movement, defence in depth',
    summary='firewall rules and state, IDS and IPS with detection maths, VPNs from IPsec to WireGuard, and zero trust.',
    keywords=['firewall', 'stateful', 'default deny', 'IDS', 'IPS', 'Snort', 'Zeek', 'VPN', 'WireGuard', 'zero trust'],
    recap='<p>Firewalls decide, detectors notice, tunnels protect, and zero trust checks every request. Each covers gaps in the others.</p>',
    added='2026-11-15')
