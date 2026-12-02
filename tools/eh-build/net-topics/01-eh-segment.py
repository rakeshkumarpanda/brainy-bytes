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
{talk('Many networks grew up flat: once you were inside, every computer could talk to every other computer. That means one weak point, such as a single stolen password, can lead anywhere. Two well known cases show this. In the 2013 Target breach, reporting by a US Senate committee described how attackers first got in using credentials belonging to a heating and air conditioning vendor, and from there reached the systems that handle payment cards, affecting about 40 million cards. In May 2021, Colonial Pipeline’s chief executive told the US Senate that the ransomware attackers got in through an old VPN account that did not use multi factor authentication. The fuel pipeline was shut down for days as a precaution. Segmentation splits a network into zones with controlled doors between them, and zero trust checks every connection on its own merits instead of trusting the network location.')}
{risk('On a flat network, one compromised laptop, vendor account or server can reach every other system, including the most sensitive data, and the movement often looks like normal traffic.')}
{wwh('Segmentation divides a network into zones with firewall rules between them. Zero trust checks identity, device and context for every connection.',
     'It limits how far any single problem can spread, protects the most valuable systems, and makes unusual movement easier to see.',
     'Group systems by role and sensitivity, allow only needed flows with default deny, filter outbound traffic, and add identity and device checks for access.')}
{viz('ehseg')}
''', kw=['flat network', 'segmentation', 'zones', 'lateral movement', 'Target 2013', 'HVAC vendor', 'Colonial Pipeline', 'legacy VPN', 'MFA', 'zero trust'])

K.lesson('fw', 'Firewalls: rules, order and default deny', f'''
{talk('A firewall decides which connections may pass, using rules about where traffic comes from, where it goes and which port it uses. Most firewalls read their rules from the top and stop at the first match, so order matters. The last rule should always be default deny: anything not clearly allowed is refused. Stateful firewalls remember connections, so replies to allowed traffic come back automatically. Over years, rule lists grow messy. A rule placed too low can be shadowed by a wider rule above it, so it never takes effect, as the second program shows. Review rules regularly, give each one a written reason and an owner, and remove rules nobody can explain.')}
{run('first_match')}
{run('shadow')}
{table(['Firewall kind', 'Where it sits', 'Example'], [
    ['Host firewall', 'On each server or PC', 'nftables or ufw on Linux, Windows Defender Firewall'],
    ['Network firewall', 'Between zones or at the edge', 'OPNsense, pfSense, commercial next generation firewalls'],
    ['Cloud security groups', 'Around cloud servers', 'AWS security groups, Azure network security groups'],
    ['Web application firewall', 'In front of websites', 'ModSecurity with the CRS (chapter 3.3 of Section 2)']])}
''', kw=['firewall', 'rules', 'first match', 'default deny', 'stateful', 'rule shadowing', 'rule review', 'host firewall', 'network firewall', 'security groups', 'NIST SP 800-41'])

K.lesson('zones', 'Designing zones and egress filtering', f'''
{talk('Start by grouping systems by what they do and how sensitive they are. A common simple design has an internet facing zone, often called the DMZ, for web servers, an application zone, a data zone for databases, an office zone for staff computers, a management zone for admin tools, and separate zones for guests, vendors and devices such as cameras or printers. Then list the connections the business really needs and allow only those. Do not forget outbound traffic, called egress. A database almost never needs the internet, and a web server usually only needs to reach a few update servers. Blocking everything else outbound stops many kinds of data theft and stops infected servers from calling home.')}
{run('egress')}
{table(['Zone', 'Holds', 'Typical allowed flows'], [
    ['DMZ', 'Public web servers, reverse proxies', 'In from the internet on 443, out to the app zone'],
    ['Application', 'App servers, APIs', 'In from the DMZ, out to the data zone'],
    ['Data', 'Databases, file stores', 'In from the app zone only, no internet'],
    ['Office', 'Staff PCs', 'Out to the web and to approved internal apps'],
    ['Management', 'Admin jump hosts, monitoring', 'Out to systems on admin ports, in only from admins with MFA'],
    ['Guest and IoT', 'Visitors, cameras, printers', 'Internet only, nothing internal']])}
{note('PCI DSS lets organisations shrink the scope of a card data audit when the card data environment is properly segmented, which is a strong business reason to segment.', 'tip')}
''', kw=['zones', 'DMZ', 'application zone', 'data zone', 'management zone', 'guest network', 'IoT VLAN', 'egress filtering', 'outbound', 'VLAN', 'PCI DSS scope'])

K.lesson('zt', 'Zero trust: never trust the location, always check', f'''
{talk('Zero trust is a way of designing access, described by NIST in SP 800-207 in 2020. The idea is simple: being inside the network proves nothing. Every request to a resource is checked by a policy engine, using who is asking with strong authentication, which device they use and whether it is healthy, what they are asking for, and the context, such as time and place. Access is given per session, with the least privilege needed. CISA’s Zero Trust Maturity Model version 2.0, from 2023, groups the work into five pillars: identity, devices, networks, applications and workloads, and data. Zero trust does not replace segmentation, it builds on it, and it is a journey of many small steps, not a single product.')}
{run('zt_policy')}
{table(['CISA pillar', 'What it covers', 'First practical steps'], [
    ['Identity', 'Who is asking', 'Phishing resistant MFA for everyone, single sign on'],
    ['Devices', 'Which device and its health', 'Device inventory, management and patch checks'],
    ['Networks', 'How traffic flows', 'Segmentation, encrypted internal traffic, fewer flat areas'],
    ['Applications and workloads', 'What is being reached', 'Access through an identity aware proxy instead of a VPN'],
    ['Data', 'The information itself', 'Classify data, encrypt, control and log access']])}
''', kw=['zero trust', 'NIST SP 800-207', 'policy engine', 'policy decision point', 'CISA Zero Trust Maturity Model', 'five pillars', 'identity aware proxy', 'ZTNA', 'least privilege', 'device health'])

K.lesson('remote', 'Remote access: VPNs and their weak spots', f'''
{talk('Remote access is one of the busiest doors into any network, and the Colonial Pipeline case shows how much rides on it. Every remote access account must use multi factor authentication, ideally phishing resistant. Old and unused accounts must be removed, which is exactly what was missing in that case. VPN appliances themselves are internet facing products, and several brands have had serious flaws listed in CISA’s Known Exploited Vulnerabilities catalogue, so patch them quickly. A VPN usually drops a user into a large part of the network, so many organisations now prefer identity aware access to single applications, often called zero trust network access, which fits the zero trust idea better.')}
{steps('Remote access checklist', ['MFA on every remote account, phishing resistant where possible.',
       'Remove accounts for people and vendors who no longer need them, and review monthly.',
       'Patch VPN and remote access appliances quickly, watching CISA’s KEV catalogue.',
       'Limit what a remote user can reach, by application rather than by whole network.',
       'Log every remote sign in and alert on new countries, new devices and unusual hours.',
       'Give vendors separate, time limited access that is recorded.'])}
''', kw=['VPN', 'remote access', 'MFA', 'stale accounts', 'vendor access', 'ZTNA', 'KEV', 'CISA', 'appliance patching'])

K.lesson('setup', 'Setting up host and network firewalls', f'''
{talk('Here are concrete commands for the firewalls you are most likely to meet. Try them only on your own lab machines, and keep a console open, because a wrong rule can lock you out of a remote server.')}
{setup('Firewall setup', [
    ['Ubuntu with ufw', '<code>sudo ufw default deny incoming</code>, <code>sudo ufw default allow outgoing</code>, <code>sudo ufw allow 443/tcp</code>, <code>sudo ufw allow from 10.0.50.0/24 to any port 22 proto tcp</code>, then <code>sudo ufw enable</code> and <code>sudo ufw status verbose</code>'],
    ['Linux with nftables', 'Save the file below as <code>/etc/nftables.conf</code>, check it with <code>sudo nft -c -f /etc/nftables.conf</code>, then <code>sudo systemctl enable --now nftables</code>'],
    ['Windows', '<code>New-NetFirewallRule -DisplayName "HTTPS in" -Direction Inbound -Protocol TCP -LocalPort 443 -Action Allow</code> in an admin PowerShell, and keep all three profiles on'],
    ['Home lab network firewall', 'Install OPNsense in a virtual machine with two network cards, one for the lab and one for the outside, and default deny between them'],
    ['Check', 'From another lab machine, list which ports answer, and compare with your intended rules. Do this only on machines you own']])}
{show('a default deny nftables policy', NFT, {6: 'policy drop makes everything not accepted below a deny.', 7: 'Replies to connections we started are allowed.', 10: 'SSH only from the admin subnet.', 11: 'Log a sample of dropped packets for the SIEM.'}, 'text')}
''', kw=['setup', 'ufw', 'nftables', 'nft', 'New-NetFirewallRule', 'Windows Defender Firewall', 'OPNsense', 'pfSense', 'lab'])

K.lesson('detect', 'Detecting movement between zones', f'''
{talk('Segmentation gives defenders clear lines to watch. Logs of denied connections show attempts to cross zones that should not be crossed. Flow logs, such as NetFlow, IPFIX or cloud VPC flow logs, show which systems talk to which, so a connection never seen before stands out, as the program shows. Staff PCs talking directly to each other on file sharing or remote admin ports is a common sign of movement inside a network, because ordinary users rarely do that. Outbound connections from servers to unknown internet addresses are another strong signal.')}
{run('east_west')}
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
{teams('With written permission and an agreed scope, checks from each zone which other zones can be reached, and reports any path that breaks the intended design, such as office to database.',
       'Designs zones, writes default deny rules with owners and reasons, filters egress, rolls out zero trust checks, and watches flow and firewall logs.',
       'Agrees a harmless connection test from a test machine in the office zone to the data zone, and checks it is refused, logged and alerted within the expected time.')}
{lab('In your home lab, put the Ubuntu server and the Kali or other test machine on two different virtual networks with an OPNsense virtual machine between them. Write default deny rules, allow only HTTPS to the server, and watch the OPNsense live log while you browse the server from the other machine.')}
''', kw=['red team', 'blue team', 'purple team', 'OPNsense', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that one network for everything is risky. A student writes default deny rules and separates a few zones. A professional designs zones for a whole organisation, filters egress and runs zero trust projects. An expert architects identity based access across clouds and offices.')}
{ladder(
    '<p>Separate guest and IoT devices from your own. Use a host firewall with default deny.</p>',
    '<p>Zones with documented flows, first match rule order, egress allow lists, MFA on remote access.</p>',
    '<p>Firewall rule reviews, flow log baselines, management zones, ZTNA rollout, CISA maturity model.</p>',
    '<p>Organisation wide zero trust architecture, microsegmentation of workloads, policy as code.</p>')}
{grow('Explain zones and default deny.', 'Write and review firewall rules.', 'Lead segmentation and zero trust programmes.')}
''', kw=['beginner', 'expert', 'microsegmentation', 'policy as code'])

K.lesson('recap', 'Chapter summary', f'''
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
