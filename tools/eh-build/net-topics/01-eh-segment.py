# Network 1.1: segmentation, firewalls and zero trust. Checked against NIST SP 800-207 Zero Trust Architecture
# (August 2020), the CISA Zero Trust Maturity Model version 2.0 (April 2023, five pillars: Identity, Devices,
# Networks, Applications and Workloads, Data), NIST SP 800-41 Rev. 1 on firewall policy, the PCI DSS guidance on
# segmentation for scoping, US Senate Commerce Committee reporting on the 2013 Target breach (entry through
# credentials of an HVAC vendor, about 40 million payment cards), testimony by Colonial Pipeline's chief executive
# in June 2021 (entry through a legacy VPN account without multi factor authentication), the ufw and nftables
# manuals, Microsoft's New-NetFirewallRule documentation, and the Python ipaddress module documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-segment')
K = Kit()

K.code('first_match', r'''
# A firewall reads rules from the top and the first match decides (made up rules and addresses)
import ipaddress as ip

RULES = [  # (source network, destination network, port, action)
    ("0.0.0.0/0",     "10.0.1.0/24", 443,  "allow"),   # anyone to the web zone on HTTPS
    ("10.0.1.0/24",   "10.0.2.0/24", 8080, "allow"),   # web zone to app zone
    ("10.0.2.0/24",   "10.0.3.0/24", 5432, "allow"),   # app zone to database zone
    ("0.0.0.0/0",     "0.0.0.0/0",   None, "deny"),    # default deny, always last
]

def decide(src, dst, port):
    for i, (s, d, p, act) in enumerate(RULES, 1):
        if ip.ip_address(src) in ip.ip_network(s) and ip.ip_address(dst) in ip.ip_network(d) and p in (None, port):
            return f"rule {i}: {act}"

for flow in [("203.0.113.5", "10.0.1.10", 443), ("10.0.1.10", "10.0.2.20", 8080),
             ("10.0.9.7", "10.0.3.30", 5432), ("203.0.113.5", "10.0.3.30", 5432)]:
    print(f"{flow[0]:12} -> {flow[1]:10} :{flow[2]:<5} {decide(*flow)}")
''')

K.code('shadow', r'''
# Find "shadowed" rules: a later rule that can never match because an earlier, wider rule already decides
import ipaddress as ip

RULES = [
    ("10.0.0.0/16", "10.0.3.0/24", 5432, "allow"),
    ("10.0.9.0/24", "10.0.3.0/24", 5432, "deny"),     # meant to block the vendor zone, but too late
    ("0.0.0.0/0",   "0.0.0.0/0",   None, "deny"),
]

def covers(a, b):
    return (ip.ip_network(b[0]).subnet_of(ip.ip_network(a[0])) and ip.ip_network(b[1]).subnet_of(ip.ip_network(a[1]))
            and (a[2] is None or a[2] == b[2]))

for j, later in enumerate(RULES):
    for i in range(j):
        if covers(RULES[i], later) and RULES[i][3] != later[3]:
            print(f"rule {j+1} {later} is shadowed by rule {i+1}: move it above, or narrow rule {i+1}")
''')

K.code('egress', r'''
# Egress filtering: servers may only talk out to destinations on an allow list (made up flow log)
ALLOWED_OUT = {
    "web":  {("updates.vendor.example", 443)},
    "app":  {("payments.provider.example", 443), ("updates.vendor.example", 443)},
    "db":   set(),                                   # the database never needs the internet
}
flows = [("app", "payments.provider.example", 443), ("db", "files.unknown.example", 443),
         ("web", "updates.vendor.example", 443), ("web", "198.51.100.77", 4444)]
for zone, dest, port in flows:
    ok = (dest, port) in ALLOWED_OUT.get(zone, set())
    print(f"{zone:4} -> {dest}:{port:<5} {'allowed' if ok else 'BLOCKED and alerted'}")
''')

K.code('east_west', r'''
# Spot new internal (east west) connections that have never been seen before (made up flow logs)
baseline = {("web", "app", 8080), ("app", "db", 5432), ("office", "web", 443), ("admin", "app", 22)}
today = [("web", "app", 8080), ("app", "db", 5432), ("office", "db", 5432), ("office", "office", 445),
         ("web", "app", 8080), ("office", "office", 445), ("office", "office", 445)]
for flow in sorted(set(today)):
    if flow not in baseline:
        n = today.count(flow)
        print(f"NEW: {flow[0]} -> {flow[1]} port {flow[2]} x{n}", "-> investigate" if flow[1] == "db" or n >= 3 else "")
''')

K.code('zt_policy', r'''
# A zero trust policy decision: every request is checked for who, which device, what, and context
def decide(req):
    reasons = []
    if not req["mfa"]:
        reasons.append("no strong sign in")
    if not req["device_managed"] or req["patch_days"] > 30:
        reasons.append("device not healthy")
    if req["resource"] == "payroll" and req["role"] != "hr":
        reasons.append("role not allowed")
    if req["country"] not in {"IN", "GB"}:
        reasons.append("unusual location, step up")
    return ("allow" if not reasons else "deny"), reasons

reqs = [
    {"user": "asha", "role": "hr", "mfa": True, "device_managed": True, "patch_days": 3, "resource": "payroll", "country": "IN"},
    {"user": "ravi", "role": "sales", "mfa": True, "device_managed": True, "patch_days": 2, "resource": "payroll", "country": "IN"},
    {"user": "meena", "role": "hr", "mfa": True, "device_managed": True, "patch_days": 64, "resource": "payroll", "country": "GB"},
]
for r in reqs:
    print(r["user"], "->", *decide(r))
''')

NFT = '''#!/usr/sbin/nft -f
# nftables on a Linux server: default deny inbound, allow only what this web server needs
flush ruleset
table inet filter {
  chain input {
    type filter hook input priority 0; policy drop;      # default deny
    ct state established,related accept                 # replies to our own traffic
    iif "lo" accept                                      # local loopback
    tcp dport 443 accept                                 # HTTPS from anywhere
    ip saddr 10.0.50.0/24 tcp dport 22 accept            # SSH only from the admin subnet
    log prefix "nft-drop: " limit rate 5/second          # log a sample of drops
  }
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why flat networks are dangerous', f'''
<h3>The ship with one single hold</h3>
<p>In former times ships had one large hold. If the hull got a hole anywhere, then the water ran in and spread, from the front to the back, until the ship was full. Then somebody had the idea of putting walls in. Today a ship consists of many chambers with doors that can be closed. If there is a hole at the front, then the first chamber fills up, and the ship sails home. It is lower in the water and it has a problem, but it is sailing.</p>
<p>A network without walls is the old ship. Whoever is inside can go everywhere. The printer can talk to the payroll, the camera in the car park to the customer database. Nobody has planned this. The devices were all plugged into the same network, one after the other, over fifteen years. Such a network is called flat.</p>
{risk('On a flat network, one compromised laptop, vendor account or server can reach every other system, including the most sensitive data, and the movement often looks like normal traffic.')}
{wwh('Segmentation divides a network into zones with firewall rules between them. Zero trust checks identity, device and context for every connection.',
     'It limits how far any single problem can spread, protects the most valuable systems, and makes unusual movement easier to see.',
     'Group systems by role and sensitivity, allow only needed flows with default deny, filter outbound traffic, and add identity and device checks for access.')}
<h3>The heating engineer and the 40 million cards</h3>
<p>In 2013 somebody got into the network of the American chain Target. They did not come through the front door. They had the access data of a company that looked after the heating and the air conditioning. This company really did need an access, for invoices and appointments. But from there it was possible to get further, step by step, to the tills. About 40 million payment cards.</p>
<p>The question is not how one prevents a heating engineer from ever losing their password. That cannot be prevented. The question is why there was a way from the heating to the tills.</p>
{viz('ehseg')}
<h3>Three designs, the same visitor</h3>
<p>In the animation the laptop of a vendor wants to go to the payment database. In the flat network there is one single rule, &ldquo;everybody may go everywhere&rdquo;. It fits, so he is let through.</p>
<p>Now choose the segmented one. There is no rule that allows vendors to go to the database. So the last one applies, &ldquo;everything else is forbidden&rdquo;, and in addition a line is written into the logbook. Then the third design, and with it the office computer that lacks updates. The zone would let it through. But somebody also looks at the state of the computer, and it stays outside until it has been updated.</p>
''', kw=['flat network', 'segmentation', 'zones', 'lateral movement', 'Target 2013', 'HVAC vendor', 'Colonial Pipeline', 'legacy VPN', 'MFA', 'zero trust'])

K.lesson('fw', 'Firewalls: rules, order and default deny', f'''
<h3>The list at the door</h3>
<p>At the door of a private party a woman is standing with a list. She reads it from top to bottom for each guest, and as soon as a line fits, she does what it says. She does not read on. At the very bottom it says, &ldquo;Everybody else, please, no.&rdquo;</p>
<p>A firewall works precisely like this. For each connection there are three questions, where from, where to and through which door. The doors have numbers, 443 for encrypted websites, 5432 for a particular kind of database.</p>
{run('first_match')}
<h3>Four guests</h3>
<p>A stranger from the internet to the web server on 443: line 1, welcome. The web server to the app: line 2, welcome. Then somebody from the vendors&rsquo; network to the database: no line fits, so the last one applies. And finally the stranger directly to the database: the same.</p>
<p>The last two were not forbidden by name. Nobody wrote, &ldquo;Vendors must not go to the database.&rdquo; Nobody thought of it, and it was not necessary. This is the strength of the last line. It catches everything that nobody thought of.</p>
{run('shadow')}
<h3>The line that nobody ever reads</h3>
<p>Now a line that is supposed to forbid something, but it stands below one that has already allowed it. The woman at the door reads, &ldquo;Family Berger, all of them welcome.&rdquo; Three lines further down, &ldquo;Except for Uncle Karl.&rdquo; She never gets there. Uncle Karl is already at the buffet.</p>
<p>This is called shadowed. The dangerous thing about it is that somebody wrote this line, is reassured, and has crossed off the task. In firewalls with 2,000 rules which 15 people have worked on, there are dozens of them. So such a small program as this one is worth running each month.</p>
{table(['Firewall kind', 'Where it sits', 'Example'], [
    ['Host firewall', 'On each server or PC', 'nftables or ufw on Linux, Windows Defender Firewall'],
    ['Network firewall', 'Between zones or at the edge', 'OPNsense, pfSense, commercial next generation firewalls'],
    ['Cloud security groups', 'Around cloud servers', 'AWS security groups, Azure network security groups'],
    ['Web application firewall', 'In front of websites', 'ModSecurity with the CRS (chapter 3.3 of Section 2)']])}
<h3>Answers find their own way</h3>
<p>A question that everybody asks sooner or later: if everything from outside is forbidden, how do the answers of websites get to me? The firewall remembers who asked. If you call a page, then it notes this and lets the answer through, precisely this one and only for a while. This is called stateful. So you only ever have to write rules for the person who begins the conversation.</p>
''', kw=['firewall', 'rules', 'first match', 'default deny', 'stateful', 'rule shadowing', 'rule review', 'host firewall', 'network firewall', 'security groups', 'NIST SP 800-41'])

K.lesson('zones', 'Designing zones and egress filtering', f'''
<h3>Rooms with a purpose</h3>
<p>A hospital has an entrance hall, wards, an operating theatre and a pharmacy. Visitors get into the hall and onto the wards. In the operating theatre there are only people in green. The pharmacy hands things out through a window, and nobody goes in to help themselves. Nobody finds this unfriendly. Each room has a purpose, and from the purpose it follows who has business there.</p>
{table(['Zone', 'Holds', 'Typical allowed flows'], [
    ['DMZ', 'Public web servers, reverse proxies', 'In from the internet on 443, out to the app zone'],
    ['Application', 'App servers, APIs', 'In from the DMZ, out to the data zone'],
    ['Data', 'Databases, file stores', 'In from the app zone only, no internet'],
    ['Office', 'Staff PCs', 'Out to the web and to approved internal apps'],
    ['Management', 'Admin jump hosts, monitoring', 'Out to systems on admin ports, in only from admins with MFA'],
    ['Guest and IoT', 'Visitors, cameras, printers', 'Internet only, nothing internal']])}
<h3>How one draws the lines</h3>
<p>Take a sheet of paper and write down what there is. Then group it by the question, &ldquo;If this were taken over, how bad would it be?&rdquo; and by, &ldquo;Who has to talk to it?&rdquo; The web server is standing out in the rain, everybody can knock on it. The database lies at the very back. Between the two there is the app, and only it may go to the database.</p>
<p>The two last lines are the ones with the greatest effect in small companies. Put guests and devices such as cameras in a room of their own. A camera needs the internet or a recorder and nothing else. It will never get an update. It is best to treat it like somebody whom one does not know well.</p>
<h3>The way out</h3>
<p>Everybody thinks about who gets in. Hardly anybody thinks about what goes out.</p>
{run('egress')}
<p>The app may go to the payment provider, the web server to the updates. The database wants to go to some file store, blocked. And the web server wants to go to an address with the port 4444, blocked as well.</p>
<p>Consider the last two. A database never has a reason to talk to the internet. If it tries all the same, then either somebody has installed something, or somebody has got in and wants to carry something out. Both are worth a telephone call. An attacker who gets in but cannot get out with anything is in a bank vault without a door to the outside. So the rule for the way out is often what makes the difference between &ldquo;We had an incident&rdquo; and &ldquo;We had to write to all our customers&rdquo;.</p>
{note('PCI DSS lets organisations shrink the scope of a card data audit when the card data environment is properly segmented, which is a strong business reason to segment.', 'tip')}
''', kw=['zones', 'DMZ', 'application zone', 'data zone', 'management zone', 'guest network', 'IoT VLAN', 'egress filtering', 'outbound', 'VLAN', 'PCI DSS scope'])

K.lesson('zt', 'Zero trust: never trust the location, always check', f'''
<h3>The passport at every door</h3>
<p>In some office buildings one shows one&rsquo;s identity card at the entrance and after that one is &ldquo;inside&rdquo;. Whoever is inside belongs there. One holds the door open for them, one greets them. In others there is a reader on each door, and the card only opens what one needs. And if somebody left the company yesterday, then none of them opens any more.</p>
<p>Zero trust is the second building. The name is not very nice. It does not mean that one mistrusts people. It means that the place somebody is calling from does not prove anything. &ldquo;I am in the building&rdquo; is not an answer to the question &ldquo;Who are you?&rdquo;</p>
{run('zt_policy')}
<h3>Three colleagues want to go to the same place</h3>
<p>Asha: allowed, everything is right. Ravi: refused, his role does not permit it. Meena: refused as well, but for a different reason. She would be allowed to. Her computer is not healthy. Perhaps the updates are missing, or the encryption is switched off.</p>
<p>Meena is the interesting case, since here nobody suspects anybody of anything. If her computer has caught something, then she would be bringing it along without knowing. A good system tells her this. &ldquo;Your computer needs an update, then you may go in again. It takes ten minutes.&rdquo; If it only says, &ldquo;Access denied,&rdquo; then she calls the help desk, and after the third time everybody hates zero trust.</p>
{table(['CISA pillar', 'What it covers', 'First practical steps'], [
    ['Identity', 'Who is asking', 'Phishing resistant MFA for everyone, single sign on'],
    ['Devices', 'Which device and its health', 'Device inventory, management and patch checks'],
    ['Networks', 'How traffic flows', 'Segmentation, encrypted internal traffic, fewer flat areas'],
    ['Applications and workloads', 'What is being reached', 'Access through an identity aware proxy instead of a VPN'],
    ['Data', 'The information itself', 'Classify data, encrypt, control and log access']])}
<h3>Where to begin</h3>
<p>The table has five lines, and one does not do them at the same time. Begin at the top. Strong logins for everybody, that is most of it. Then know which devices there are at all. This sounds banal, but ask in any company how many laptops there are, and you will get three different numbers.</p>
<p>Nobody ever finishes with zero trust, and there is no box that one can buy it in, whatever it says on the box.</p>
''', kw=['zero trust', 'NIST SP 800-207', 'policy engine', 'policy decision point', 'CISA Zero Trust Maturity Model', 'five pillars', 'identity aware proxy', 'ZTNA', 'least privilege', 'device health'])

K.lesson('remote', 'Remote access: VPNs and their weak spots', f'''
<h3>The back entrance for the night shift</h3>
<p>A factory has a grand entrance with a barrier and a porter. And at the back there is a small door for the night shift, with a code that was given out in 2016. One of those who know it has been retired for four years.</p>
<p>In May 2021 Colonial Pipeline, the operator of the largest fuel pipeline on the east coast of the United States, had to stop. For days there were queues at the petrol stations. The way in had been an old VPN account. It was no longer used. It had a password and no second factor. The head of the company said this himself in front of the Senate.</p>
{steps('Remote access checklist', ['MFA on every remote account, phishing resistant where possible.',
       'Remove accounts for people and vendors who no longer need them, and review monthly.',
       'Patch VPN and remote access appliances quickly, watching CISA’s KEV catalogue.',
       'Limit what a remote user can reach, by application rather than by whole network.',
       'Log every remote sign in and alert on new countries, new devices and unusual hours.',
       'Give vendors separate, time limited access that is recorded.'])}
<h3>An account that belongs to nobody</h3>
<p>Look at the second point. How do you find old accounts? Ask the list and not the people. Which accounts have not logged in for 90 days? Which belong to somebody who is no longer on the payroll? Compare the two lists once a month, a small script is sufficient. In almost every company the first run produces a number that nobody would have believed.</p>
<p>With vendors it is best to turn it round. The access is always off. If the heating engineer needs it, then they call, and it is switched on for four hours. After that it goes off by itself. It costs one phone call per visit. For Target it would have been one phone call.</p>
<h3>One tunnel or one door</h3>
<p>A VPN is a tunnel into the building. Whoever has crawled through is standing in the corridor and can rattle at all the doors. More and more companies replace this by a way in which one only reaches the one application that one needs. One does not even see that there is a corridor. If you have to stay with a VPN, then build a small room of its own at the end of the tunnel, with rules about where one can go from there.</p>
''', kw=['VPN', 'remote access', 'MFA', 'stale accounts', 'vendor access', 'ZTNA', 'KEV', 'CISA', 'appliance patching'])

K.lesson('setup', 'Setting up host and network firewalls', f'''
<h3>Hands on, but with a second way in</h3>
<p>A warning that every administrator has learned the hard way. Whoever sets up a firewall on a distant server and forgets the rule for their own connection has locked themselves out. The door closes, and the key is inside. So practise on your own machine in the laboratory, and always allow your own way in first, and only then switch it on.</p>
{setup('Firewall setup', [
    ['Ubuntu with ufw', '<code>sudo ufw default deny incoming</code>, <code>sudo ufw default allow outgoing</code>, <code>sudo ufw allow 443/tcp</code>, <code>sudo ufw allow from 10.0.50.0/24 to any port 22 proto tcp</code>, then <code>sudo ufw enable</code> and <code>sudo ufw status verbose</code>'],
    ['Linux with nftables', 'Save the file below as <code>/etc/nftables.conf</code>, check it with <code>sudo nft -c -f /etc/nftables.conf</code>, then <code>sudo systemctl enable --now nftables</code>'],
    ['Windows', '<code>New-NetFirewallRule -DisplayName "HTTPS in" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow</code> in an admin PowerShell, and keep all three profiles on'],
    ['Home lab network firewall', 'Install OPNsense in a virtual machine with two network cards, one for the lab and one for the outside, and default deny between them'],
    ['Check', 'From another lab machine, list which ports answer, and compare with your intended rules. Do this only on machines you own']])}
{show('a default deny nftables policy', NFT, {6: 'policy drop makes everything not accepted below a deny.', 7: 'Replies to connections we started are allowed.', 10: 'SSH only from the admin subnet.', 11: 'Log a sample of dropped packets for the SIEM.'}, 'text')}
<h3>Reading twelve lines</h3>
<p>Line 6 is the woman&rsquo;s last sentence, &ldquo;Everybody else, please, no,&rdquo; only it stands at the top here. <code>policy drop</code> applies to everything for which nothing is found below. Line 7: answers to our own questions. If you forget it, nothing works any more, and you search for hours. Line 10: remote access only from the network of the administrators. Line 11 writes down a part of what was rejected. Not all of it, since on a server on the internet somebody knocks every few seconds, and the log would be full by the evening.</p>
<p>Check the file before you switch it on, with the option <code>-c</code>. It only reads and changes nothing.</p>
''', kw=['setup', 'ufw', 'nftables', 'nft', 'New-NetFirewallRule', 'Windows Defender Firewall', 'OPNsense', 'pfSense', 'lab'])

K.lesson('detect', 'Detecting movement between zones', f'''
<h3>The neighbour who suddenly visits everybody</h3>
<p>In an apartment building everybody nods to each other on the stairs. But nobody rings at each door on a Tuesday evening, one after the other. If somebody does, then they are selling something, or they are looking to see who is at home.</p>
<p>Office computers behave in the same way. They talk to servers. They hardly ever talk to each other. If one of them suddenly starts to visit its neighbours, on the doors that are for file sharing and remote control, then this is one of the clearest signs there are.</p>
{run('east_west')}
<h3>Two new acquaintances</h3>
<p>The program knows who talks to whom normally. This was learned over a few weeks. Then today comes: office to database, once. New. And office to office on port 445, three times. New as well.</p>
<p>Neither has to be bad. Perhaps a colleague has shared a folder. But it is so rare that one can afford to look at every case. For comparison: if one wanted to look at every connection that comes in from the internet, one would be busy for the rest of one&rsquo;s life. Inside there are few surprises, and so each one says a lot.</p>
{detect('Signals at the zone boundaries', [
    ['Denied connections from office or vendor zones to the data zone', 'Firewall logs', 'Alert, find the source device, check the account'],
    ['New internal connection pairs never seen before', 'Flow logs (NetFlow, IPFIX, VPC flow logs)', 'Review, add to the baseline only if expected'],
    ['PC to PC traffic on SMB 445, RDP 3389 or WinRM 5985', 'Flow logs, EDR', 'Possible lateral movement, investigate quickly'],
    ['Server connecting out to an unknown address', 'Egress firewall logs, DNS logs', 'Block, check the server for compromise'],
    ['Remote access sign in from a new country or device', 'VPN or ZTNA logs', 'Step up verification, contact the user']])}
{attck([
    ['Lateral Movement: remote services (T1021)', 'Prevent: segmentation, admin access only from a management zone. Detect: PC to PC admin ports.'],
    ['Initial Access: external remote services (T1133)', 'Prevent: MFA, patching, removing stale accounts. Detect: unusual remote sign ins.'],
    ['Exfiltration over unusual paths (TA0010)', 'Prevent: egress allow lists. Detect: unknown outbound destinations.']])}
''', kw=['detection', 'flow logs', 'NetFlow', 'IPFIX', 'VPC flow logs', 'east west traffic', 'lateral movement', 'SMB', 'RDP', 'WinRM', 'T1021', 'T1133', 'egress alerts'])

K.lesson('teams', 'Red, Blue and Purple on segmentation', f'''
<h3>Drawing the plan and then trying it out</h3>
{teams('With written permission and an agreed scope, checks from each zone which other zones can be reached, and reports any path that breaks the intended design, such as office to database.',
       'Designs zones, writes default deny rules with owners and reasons, filters egress, rolls out zero trust checks, and watches flow and firewall logs.',
       'Agrees a harmless connection test from a test machine in the office zone to the data zone, and checks it is refused, logged and alerted within the expected time.')}
<p>On the plan there are coloured boxes with arrows, very tidy. Red sits down with a test computer in the office network and tries out each arrow, and also everywhere where there is none. It is a dull day&rsquo;s work and very worthwhile.</p>
<p>A typical result: &ldquo;From the office one gets to the database. Not directly. But the backup server is allowed to go there, and the backup server can be reached from the office.&rdquo; On the plan the backup server was in a corner with the remark &ldquo;internal&rdquo;. Nobody had drawn a box around it, as it belongs to everybody.</p>
<p>Such helpers that are allowed to go everywhere are in every company. Backup, monitoring, software distribution. They need the best walls of all, because they have all the keys.</p>
{lab('In your home lab, put the Ubuntu server and the Kali or other test machine on two different virtual networks with an OPNsense virtual machine between them. Write default deny rules, allow only HTTPS to the server, and watch the OPNsense live log while you browse the server from the other machine.')}
''', kw=['red team', 'blue team', 'purple team', 'OPNsense', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Separate guest and IoT devices from your own. Use a host firewall with default deny.</p>',
    '<p>Zones with documented flows, first match rule order, egress allow lists, MFA on remote access.</p>',
    '<p>Firewall rule reviews, flow log baselines, management zones, ZTNA rollout, CISA maturity model.</p>',
    '<p>Organisation wide zero trust architecture, microsegmentation of workloads, policy as code.</p>')}
{grow('Explain zones and default deny.', 'Write and review firewall rules.', 'Lead segmentation and zero trust programmes.')}
<h3>How many ways are there</h3>
<p>A flat network with 200 devices. Each one can talk to each other one. That makes 200 times 199, that is 39,800 possible ways, and all of them are open.</p>
<p>Now six zones. Between them 6 times 5 are 30 possible arrows. Of these one really needs perhaps eight. Everybody can keep eight arrows in their head, and one can write beside each of them why it exists.</p>
{f"From {200*199:,} possible ways to 8 that somebody has thought about"}
<p>And if a computer in the office is taken over? In the flat network 199 others are within reach. In the divided one there are 60 in the same zone. If in addition office computers may not talk to each other, then it is none. This last rule costs one line and is one of the best there are.</p>
<h3>A second example: the tomato houses in the Westland</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Between The Hague and Rotterdam there is a landscape made of glass. In the greenhouses of the Westland they grow tomatoes, peppers and flowers. Femke de Wit runs one of them, eleven hectares. She grew up in it. &ldquo;When I was a child it was one hall,&rdquo; she says. &ldquo;You could see from one end to the other. It was beautiful.&rdquo;</p>
<p>Then came a virus that attacks tomatoes. It does nothing to people, but the plants stop bearing properly. It is carried by hands, knives and jackets. In a neighbouring business it came in through a crate in the first row. After nine days it had got to the last one. Four hectares had to be cleared.</p>
<p>Femke had walls put in. There are now eight compartments, each with its own door, its own knives and its own coats. The coats have colours. Somebody in a green coat in the yellow compartment is noticed at once, by everybody, without any technology.</p>
<p>It was not popular. &ldquo;I have to change four times a day,&rdquo; said Marek, who has been there for twelve years. So they sat down and looked at who really had to go where. It turned out that most people only needed one compartment, if one planned the work differently. In the end there were two people who go everywhere. The technician and Femke. &ldquo;And these two of all people,&rdquo; said Marek, &ldquo;always had the dirtiest boots.&rdquo; Since then the two have had to go through the disinfection each time, and always in the same order, from the healthiest compartment to the most doubtful one.</p>
<p>Visitors come into a compartment of their own, with a few beautiful plants that nobody sells. The man who maintains the heating used to have a key for everything. Now he calls, somebody opens for him, and afterwards it is closed again. He was offended for a week.</p>
<p>What goes out counts as well. The crates for the wholesale market used to come back and go straight into the hall. Now they are washed in front of it. &ldquo;The crates have seen more of the world than I have,&rdquo; says Femke.</p>
<p>Two years ago it did get in. In compartment six, probably with a plant from the nursery. They saw it on the third day, since one woman noticed yellow leaves in a row where there had never been any. They closed the door, cleared out six and cleaned it for a month. The other seven went on. That year Femke earned less than usual. The year before, her neighbour had earned nothing at all.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have a good firewall at the entrance, inside everybody is one of us.&rdquo; At Target and at Colonial Pipeline somebody walked in with a valid key. The wall around the outside was intact. A wall at the entrance is necessary, but it divides the world into two halves, and everything that has ever got into the good half is treated as good. So ask not only how somebody gets in. Ask how far they get after that.</p>
''', kw=['beginner', 'expert', 'microsegmentation', 'policy as code'])

K.lesson('recap', 'Chapter summary', f'''
<p>Draw your own home network on a sheet of paper. The router in the middle, and around it everything that hangs on it. Most people come to 15 devices and are astonished. The television. The robot vacuum cleaner. The old tablet in the drawer that is still switched on.</p>
<p>Now put a cross on everything that you would not trust with your tax return. And then look up whether your router can do a guest network. If everything with a cross moves into it, then you have built two chambers in your ship. It takes a quarter of an hour, most of which you will spend looking for the password of the vacuum cleaner.</p>
{recap([
    '<b>Flat networks</b>: one foothold reaches everything. Target 2013 (vendor credentials), Colonial Pipeline 2021 (VPN account without MFA).',
    '<b>Firewalls</b>: first match wins, default deny last, review for shadowed and unexplained rules.',
    '<b>Zones</b>: DMZ, application, data, office, management, guest and IoT, with egress allow lists.',
    '<b>Zero trust</b>: NIST SP 800-207, check identity, device and context per request. CISA ZTMM 2.0 five pillars.',
    '<b>Remote access</b>: MFA, remove stale accounts, patch appliances, per application access.',
    '<b>Detect</b>: denied cross zone attempts, new east west pairs, PC to PC admin ports, unknown outbound destinations.'],
    'Network 1.2: network detection with Suricata and Zeek.')}
{files('Two tasks: a first match firewall and a new connection detector.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a flat network?', ['A network with no cables', 'A network where every system can reach every other system', 'A wireless network', 'A slow network'], 1, 'No inside walls.', 'One foothold can reach everything.')
K.quiz('e', 'What should the last firewall rule normally be?', ['Allow everything', 'Default deny', 'Allow port 80', 'Nothing'], 1, 'Refuse what is not allowed.', 'Anything not clearly allowed is refused.')
K.quiz('e', 'Should a database server be able to browse the internet?', ['Yes, always', 'Almost never, block its outbound traffic', 'Only at night', 'Only for email'], 1, 'Egress filtering.', 'It stops data theft and calling home.')
K.quiz('e', 'What does zero trust mean?', ['Trust nobody ever and block all', 'Being inside the network proves nothing, check every request', 'Remove all passwords', 'Turn off firewalls'], 1, 'Location is not trust.', 'Identity, device and context are checked each time.')
K.quiz('m', 'Most firewalls stop reading rules when?', ['At the last rule', 'At the first rule that matches', 'After ten rules', 'Never'], 1, 'First match.', 'So order matters.')
K.quiz('m', 'What is a shadowed rule?', ['A rule with a comment', 'A rule that can never match because a wider rule above it decides first', 'A hidden admin rule', 'A deleted rule'], 1, 'Order problem.', 'Move it up or narrow the rule above.')
K.quiz('m', 'How did attackers first get in during the 2021 Colonial Pipeline incident, according to its chief executive?', ['A phishing email to the CEO', 'An old VPN account without MFA', 'A USB stick', 'A cloud bucket'], 1, 'Remote access.', 'MFA and removing stale accounts are the lessons.')
K.quiz('m', 'Which document describes Zero Trust Architecture for NIST?', ['SP 800-53', 'SP 800-207', 'SP 800-61', 'SP 800-63'], 1, '207.', 'Published in August 2020.')
K.quiz('m', 'Which zone should hold staff remote admin tools?', ['Guest', 'Management', 'DMZ', 'IoT'], 1, 'Admin only.', 'Only admins with MFA reach it.')
K.quiz('h', 'Which traffic pattern often suggests lateral movement?', ['PCs browsing websites', 'Staff PCs connecting to each other on SMB or RDP ports', 'Servers getting updates', 'Printers printing'], 1, 'East west admin ports.', 'Ordinary users rarely do this.')
K.quiz('h', 'What are the five pillars in CISA’s Zero Trust Maturity Model 2.0?', ['People, process, technology, data, money', 'Identity, devices, networks, applications and workloads, data', 'Prevent, detect, respond, recover, learn', 'Red, blue, purple, white, green'], 1, 'Five pillars.', 'Published in April 2023.')
K.quiz('h', 'Why can segmentation reduce PCI DSS audit effort?', ['It encrypts cards', 'Systems properly separated from card data can be out of scope', 'It removes the need for audits', 'It is faster'], 1, 'Scope.', 'Only the card data environment and connected systems are assessed.')
K.quiz('x', 'Which ATT&CK technique covers using remote services such as RDP to move between machines?', ['T1021', 'T1566', 'T1110', 'T1486'], 0, 'Lateral movement.', 'T1133 is external remote services such as VPNs.')
K.quiz('x', 'In the style of a network security exam: a firewall must allow replies to outbound connections without opening inbound ports. Which feature makes that work?', ['NAT', 'Stateful connection tracking', 'DNS', 'VLAN tagging'], 1, 'It remembers connections.', 'ct state established,related in nftables.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A /24 network has how many addresses in total?', '256', '2^(32 &minus; 24).', ['Host bits: 8.', '2^8.', eq('256')], check=256)
K.calc('e', 'A firewall has 120 rules, 18 without an owner. What percent have no owner?', '15', '18 / 120.', ['No owner: 18.', '18 / 120 = 0.15.', eq('15%')], check=15)
K.calc('e', 'An office has 6 zones and each pair could need a rule in each direction. How many directed zone pairs?', '30', '6 &times; 5.', ['From any of 6 zones.', 'To any of the other 5.', eq('30')], check=30)
K.calc('m', 'A /22 network holds how many addresses?', '1024', '2^(32 &minus; 22).', ['Host bits: 10.', '2^10.', eq('1,024')], check=1024)
K.calc('m', 'Before segmentation, 400 servers could reach the database. After, 6 can. By what percent did the exposed group shrink?', '98.5', '(400 &minus; 6) / 400.', ['Removed: 394.', '394 / 400 = 0.985.', eq('98.5%')], check=98.5)
K.calc('m', 'Flow logs show 12,000 internal connection pairs a day. 0.05% are new. How many new pairs to review?', '6', '12,000 &times; 0.0005.', ['New share: 0.05%.', '12,000 &times; 0.0005.', eq('6')], check=6)
K.calc('h', 'A vendor account is used by an attacker with chance 1% per year. With MFA the chance drops by 99%. New yearly chance, as a percent?', '0.01', '1% &times; 0.01.', ['Remaining share: 1%.', '1% &times; 0.01.', eq('0.01%')], check=0.01)
K.calc('h', 'A network of 50 zones would need how many undirected zone pairs to review?', '1225', '50 &times; 49 / 2.', ['Directed: 50 &times; 49 = 2,450.', 'Undirected: / 2.', eq('1,225')], check=1225)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fw', 'e', 'A first match firewall',
         '<p>Write <code>decide(rules, src_zone, dst_zone, port)</code>. rules is a list of <code>(src, dst, port, action)</code> where any field may be <code>"any"</code>. Return the action of the first matching rule, or <code>"deny"</code> if none match.</p>',
         '''
def decide(rules, src_zone, dst_zone, port):
    # your code here
    pass
''', [('decide([("web", "app", 8080, "allow")], "web", "app", 8080)', 'allow'),
      ('decide([("any", "db", "any", "deny"), ("app", "db", 5432, "allow")], "app", "db", 5432)', 'deny'),
      ('decide([], "x", "y", 1)', 'deny')],
         '''
def decide(rules, src_zone, dst_zone, port):
    for s, d, p, act in rules:
        if s in ("any", src_zone) and d in ("any", dst_zone) and p in ("any", port):
            return act
    return "deny"
''', 'Walk the list in order and return at the first match. Default deny when nothing matches.', '<p>The second test shows why rule order matters.</p>')
K.assign('newflows', 'm', 'New connection detector',
         '<p>Write <code>new_pairs(baseline, today)</code>. Both are lists of <code>(src, dst, port)</code>. Return a sorted list of distinct flows in today that are not in baseline.</p>',
         '''
def new_pairs(baseline, today):
    # your code here
    pass
''', [('new_pairs([("a", "b", 1)], [("a", "b", 1), ("c", "d", 2), ("c", "d", 2)])', [('c', 'd', 2)]),
      ('new_pairs([], [])', []), ('new_pairs([("a", "b", 1)], [("a", "b", 2)])', [('a', 'b', 2)])],
         '''
def new_pairs(baseline, today):
    seen = set(baseline)
    return sorted({f for f in today if f not in seen})
''', 'Use sets for the baseline and for distinct results.', '<p>Flow baselining is one of the most useful network detections.</p>')

K.must('Why', 'Flat networks let one foothold reach everything. Target 2013 via vendor credentials, Colonial Pipeline 2021 via a VPN account without MFA.')
K.must('Firewalls', 'First match wins, default deny last, stateful replies, review for shadowed rules, every rule with an owner and a reason.')
K.must('Zones', 'DMZ, app, data, office, management, guest and IoT. Allow only needed flows. Egress allow lists. Segmentation shrinks PCI DSS scope.')
K.must('Zero trust', 'NIST SP 800-207: check identity, device health and context on every request, least privilege per session. CISA ZTMM 2.0 five pillars.')
K.must('Detect', 'Denied cross zone attempts, new east west pairs from flow logs, PC to PC SMB, RDP or WinRM, unknown outbound destinations, unusual remote sign ins.')

T = K.topic(
    slug='eh-segment', topic='eh-segment', step=(1, 'Walls and watchers', 'eh-n1', 'Segmenting networks, writing firewall rules, zero trust, and watching traffic with network detection tools.', 'Network, wireless and email defence'),
    title='Segmentation, firewalls and zero trust: stopping one problem from spreading', short='Segmentation and zero trust', badge='1.1', minutes=80,
    lead='How defenders limit how far an intruder can move: zones and default deny firewall rules, egress filtering, zero trust checks on every request, safer remote access, setup with ufw, nftables and Windows, and watching zone boundaries.',
    desc='segmentation, flat network, firewall, first match, default deny, stateful, rule shadowing, DMZ, zones, egress filtering, zero trust, NIST SP 800-207, CISA Zero Trust Maturity Model, ZTNA, VPN, MFA, Target 2013, Colonial Pipeline, ufw, nftables, New-NetFirewallRule, OPNsense, flow logs, lateral movement',
    summary='Why flat networks fail, firewall rules, zone design and egress, zero trust, remote access, setup, detection and team roles.',
    keywords=['segmentation', 'firewall', 'default deny', 'zero trust', 'egress filtering', 'lateral movement'],
    recap='<p>Split networks into zones, allow only needed flows with default deny in and out, check identity and device for every request, and watch the boundaries.</p>',
    added='2026-12-02')
