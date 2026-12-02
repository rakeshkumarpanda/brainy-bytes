# Cloud 2.2: IoT and OT defence. Checked against reporting on the Mirai botnet (2016, default passwords on cameras and
# video recorders, the October 2016 attack on the DNS provider Dyn), ETSI EN 303 645 (consumer IoT baseline), the UK
# Product Security and Telecommunications Infrastructure (PSTI) regime in force from 29 April 2024 (no universal default
# passwords, a way to report vulnerabilities, a stated support period), the EU Cyber Resilience Act (in force December
# 2024, main duties from December 2027), the US Cyber Trust Mark programme of the FCC, NIST SP 800-82 Revision 3 (OT
# security, September 2023), the ISA/IEC 62443 zones and conduits model, the Purdue reference model, CISA advice on
# removing OT from the internet, the December 2015 attack on Ukrainian power distribution (about 225,000 customers
# without power for several hours) and the 2017 Triton malware that targeted a plant's safety system. Common industrial
# ports: Modbus TCP 502, S7comm 102, DNP3 20000, EtherNet/IP 44818, BACnet 47808.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-iot')
K = Kit()

K.code('inventory', r'''
# An IoT inventory check: default passwords, old firmware and support end (made up devices, dates as year and month)
TODAY = (2026, 12)
devices = [("lobby camera", True, (2021, 3), (2025, 6)), ("door controller", False, (2026, 9), (2030, 1)),
           ("meeting room TV", False, (2023, 1), (2027, 6)), ("old NVR", True, (2018, 5), (2022, 12))]
def months(a, b):
    return (b[0] - a[0]) * 12 + (b[1] - a[1])
for name, default_pw, firmware, support_end in devices:
    issues = []
    if default_pw: issues.append("default password")
    if months(firmware, TODAY) > 12: issues.append(f"firmware {months(firmware, TODAY)} months old")
    if months(TODAY, support_end) < 0: issues.append("out of support, plan replacement")
    print(f"{name:16}", "ok" if not issues else ", ".join(issues))
''')

K.code('exposure', r'''
# Which of our devices answer on industrial ports from the internet? (made up scan of our own addresses)
OT_PORTS = {502: "Modbus", 102: "S7comm", 20000: "DNP3", 44818: "EtherNet/IP", 47808: "BACnet"}
seen = [("198.51.100.10", 443), ("198.51.100.11", 502), ("198.51.100.12", 47808), ("198.51.100.13", 22)]
for ip, port in seen:
    if port in OT_PORTS:
        print(f"{ip:15} port {port:5} {OT_PORTS[port]:11} EXPOSED: remove from the internet, use VPN or a jump host")
    else:
        print(f"{ip:15} port {port:5} {'':11} review as normal IT")
''')

K.code('zones', r'''
# Check flows against a zoned design: no direct path between business IT and the control levels (made up flows)
LEVEL = {"office-pc": 4, "dmz-jump": 3.5, "dmz-copy": 3.5, "historian": 3, "hmi-1": 2, "plc-7": 1}
flows = [("office-pc", "dmz-copy"), ("historian", "dmz-copy"), ("dmz-jump", "hmi-1"),
         ("office-pc", "plc-7"), ("hmi-1", "plc-7"), ("office-pc", "historian")]
for a, b in flows:
    la, lb = LEVEL[a], LEVEL[b]
    crosses = (la >= 4 and lb <= 3) or (lb >= 4 and la <= 3)
    print(f"{a:10} -> {b:10}", "BLOCK: IT to OT must go through the DMZ" if crosses else "allowed by zone rules")
''')

K.code('baseline', r'''
# OT traffic is very regular. Learn the normal pattern, then alert on anything new (made up Modbus traffic)
normal = {("hmi-1", "plc-7", 3), ("hmi-1", "plc-7", 6), ("historian", "plc-7", 3)}   # (source, target, function code)
NAMES = {3: "read registers", 6: "write one register", 16: "write many registers", 8: "diagnostics"}
today = [("hmi-1", "plc-7", 3), ("historian", "plc-7", 3), ("eng-laptop", "plc-7", 16), ("hmi-1", "plc-7", 8)]
for src, dst, fc in today:
    known = (src, dst, fc) in normal
    print(f"{src:10} -> {dst} {NAMES[fc]:20}", "normal" if known else "NEW: check with the plant team before anything else")
''')

K.code('passwords', r'''
# Mirai spread by trying a short list of factory passwords. Check your own devices against such a list (made up data)
FACTORY_DEFAULTS = {("admin", "admin"), ("root", "12345"), ("admin", "password"), ("user", "user")}
fleet = [("cam-01", "admin", "admin"), ("cam-02", "admin", "Q7!lake-river-19"), ("dvr-01", "root", "12345")]
weak = [d for d, u, p in fleet if (u, p) in FACTORY_DEFAULTS]
print("devices still on factory passwords:", ", ".join(weak) if weak else "none")
print(f"{len(weak)} of {len(fleet)} need a unique password today")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why IoT and OT defence matters', f'''
{talk('IoT means everyday connected devices: cameras, smart TVs, door locks and sensors. OT, operational technology, means the systems that run physical processes, such as pumps in a water works, machines in a factory or switches in a power grid. In 2016, the Mirai malware took over hundreds of thousands of cameras and video recorders simply by trying factory passwords, then used them to flood the DNS provider Dyn, making many big websites hard to reach for hours. In December 2015, attackers switched off power for about 225,000 customers in Ukraine, and in 2017 the Triton malware targeted the safety system of a petrochemical plant. When OT goes wrong, the result is not lost data but a physical effect, so safety comes first in every decision.')}
{risk('Devices with default passwords, old firmware or direct internet access can be taken over in bulk, and in OT a takeover can stop production or affect physical safety.')}
{wwh('IoT and OT defence means knowing every device, removing default passwords, updating firmware, keeping devices off the open internet, splitting networks into zones and watching traffic for anything new, always with safety first.',
     'These devices are many, long lived and often hard to patch, and in OT their mistakes have physical effects.',
     'Keep an inventory, change defaults, follow the Purdue model and IEC 62443 zones, put a DMZ between IT and OT, use jump hosts with MFA for remote access, and monitor passively.')}
{viz('ehot')}
''', kw=['IoT', 'OT', 'ICS', 'SCADA', 'Mirai', 'Dyn', 'Ukraine 2015', 'Triton', 'safety', 'physical effects'])

K.lesson('iot', 'Consumer and office IoT: the basics that stop most problems', f'''
{talk('Most IoT incidents come from three mistakes: a factory password nobody changed, firmware nobody updated, and a device reachable from the internet that did not need to be. Laws now push makers to fix the first one. Since 29 April 2024, the UK PSTI rules ban universal default passwords on consumer connected products, require a way to report security issues and require makers to say how long updates will last. The EU Cyber Resilience Act brings similar duties across Europe, with most of them applying from December 2027, and the US Cyber Trust Mark labels devices that meet a baseline. In an office, put IoT devices on their own network segment, keep a list of them, and replace devices whose support has ended.')}
{run('passwords')}
{run('inventory')}
{table(['Rule', 'Why it matters', 'Where it comes from'], [
    ['No universal default passwords', 'Mirai needed only a short list of factory passwords', 'ETSI EN 303 645, UK PSTI'],
    ['A way to report vulnerabilities', 'Researchers can tell the maker before criminals find it', 'ETSI EN 303 645, UK PSTI, EU CRA'],
    ['A stated support period', 'Buyers know when updates stop', 'UK PSTI, EU CRA'],
    ['Secure updates', 'Fixes reach devices safely', 'ETSI EN 303 645, EU CRA'],
    ['Separate network for IoT', 'A weak device cannot reach laptops and servers', 'Common good practice']])}
''', kw=['default passwords', 'firmware updates', 'ETSI EN 303 645', 'UK PSTI', '29 April 2024', 'EU Cyber Resilience Act', 'Cyber Trust Mark', 'IoT segment', 'support period', 'inventory'])

K.lesson('ot', 'OT is different: safety, uptime and old systems', f'''
{talk('Office IT protects data first. OT protects people, equipment and the process first, then uptime, and data comes after. Many OT systems run for 20 years or more, use protocols such as Modbus that have no passwords at all, and cannot be restarted for updates whenever IT would like. So OT defence relies more on design and watching than on quick patching. NIST’s OT security guide, SP 800-82 Revision 3 from September 2023, and the ISA/IEC 62443 standards are the main references. Never scan or test live OT networks with normal IT tools, because some old controllers can stop when they receive unexpected traffic.')}
{versus('IT and OT priorities', ['', 'Office IT', 'Plant OT'], [
    ['First priority', 'Confidentiality of data', 'Safety of people and the process'],
    ['Typical lifetime', '3 to 5 years', '15 to 30 years'],
    ['Patching', 'Monthly, often automatic', 'Planned outages, tested with the vendor'],
    ['Active scanning', 'Normal', 'Avoid on live systems, use passive monitoring'],
    ['Protocols', 'Mostly encrypted and authenticated', 'Often no authentication at all, such as Modbus']], 'Bring OT engineers into every security decision.')}
{note('Safety rule: in OT, never take an action that could change the physical process without the plant team. An outage caused by a well meant scan is still an outage.', 'warn')}
''', kw=['OT vs IT', 'safety first', 'availability', 'legacy systems', 'Modbus', 'NIST SP 800-82 Rev 3', 'ISA/IEC 62443', 'passive monitoring', 'planned outages'])

K.lesson('zones', 'The Purdue model, zones and conduits', f'''
{talk('The Purdue model describes OT networks in levels: the physical process at level 0, controllers such as PLCs at level 1, control screens (HMIs) at level 2, site operations such as the historian at level 3, then the business network at level 4 and the internet above. IEC 62443 adds the idea of zones, groups of systems with the same security needs, and conduits, the few controlled paths between them. The key design rule is a DMZ, often called level 3.5, between IT and OT: nothing talks straight across it. Data is copied up into the DMZ for office use, and remote support comes in through a jump host there, with MFA, approval and recording.')}
{run('zones')}
{run('exposure')}
{steps('Secure remote access to OT', ['Remote users sign in to a VPN or access gateway with MFA.',
       'They reach only a jump host in the DMZ, never OT systems directly.',
       'Access is approved for a time window, then switched off again.',
       'Sessions are recorded and reviewed.',
       'Vendor accounts are named, never shared, and removed when not needed.'])}
''', kw=['Purdue model', 'levels 0 to 5', 'PLC', 'HMI', 'historian', 'DMZ', 'level 3.5', 'zones and conduits', 'IEC 62443', 'jump host', 'remote access', 'Shodan exposure', 'Modbus 502', 'BACnet 47808'])

K.lesson('monitor', 'Monitoring OT without disturbing it', f'''
{talk('Because OT traffic is so regular, the same devices talking in the same way all day, anything new stands out. Defenders copy traffic from a switch mirror port to a passive sensor, so nothing is sent onto the control network. Tools such as Zeek with industrial protocol parsers, or the free Malcolm suite from Idaho National Laboratory, build an inventory and learn normal patterns. Alerts then fire on new devices, new connections, or new commands, such as a write to a controller from a laptop that has never written before.')}
{run('baseline')}
{attck([['T0883', 'Internet accessible device (ATT&CK for ICS)', 'Remove from the internet, use a DMZ jump host'],
        ['T0886', 'Remote services (ATT&CK for ICS)', 'MFA, approval windows, recorded sessions'],
        ['T0855', 'Unauthorized command message (ATT&CK for ICS)', 'Baseline function codes, alert on new writes']])}
''', kw=['passive monitoring', 'SPAN port', 'mirror port', 'Zeek', 'Malcolm', 'Idaho National Laboratory', 'baseline', 'function codes', 'ATT&CK for ICS', 'T0883', 'T0886', 'T0855'])

K.lesson('setup', 'Setting it up: a safe IoT and OT learning lab', f'''
{setup('Practise without touching real equipment', [
    ['Home IoT', 'List every connected device at home, change any default passwords and turn on automatic updates.'],
    ['Guest network', 'Put smart TVs and cameras on your router’s guest or IoT network, separate from laptops.'],
    ['Simulated OT', 'Run a Modbus simulator such as pymodbus’s server in a virtual machine, never a real controller.'],
    ['Passive capture', 'Capture the simulator’s traffic with Wireshark and look at the function codes.'],
    ['Monitoring', 'Try Malcolm in a lab VM and load your capture to see the inventory it builds.'],
    ['Rule', 'Never scan or test real plant or building systems. Even reading can upset old controllers.']])}
{lab('Write a one page OT security note for a made up water works: its Purdue levels, the DMZ, how vendors connect, which ports must never face the internet, and what the passive sensor should alert on.')}
''', kw=['setup', 'guest network', 'pymodbus', 'Modbus simulator', 'Wireshark', 'Malcolm', 'lab', 'safety rule'])

K.lesson('teams', 'Red, Blue and Purple for IoT and OT', f'''
{teams('With written permission and the plant team present, reviews designs and test systems for paths into OT, using only safe, agreed methods and never live production equipment without approval.',
       'Keeps the inventory, enforces zones and remote access rules, watches passive sensors, and plans patching with engineers.',
       'Runs tabletop exercises with engineers, operators and IT, and tests detection on a lab copy of the control system.')}
{detect('IoT and OT warning signs', [
    ['New device appears on the control network', 'Passive sensor inventory', 'Identify it with the plant team'],
    ['Write command from an unusual host', 'Protocol baseline', 'Check with operators before any action'],
    ['OT port reachable from the internet', 'External exposure scan of own addresses', 'Remove exposure, use the DMZ'],
    ['Vendor session outside the approved window', 'Jump host logs', 'End it, review the recording'],
    ['Camera with factory password', 'Inventory check', 'Set a unique password, update firmware']])}
''', kw=['red team', 'blue team', 'purple team', 'tabletop', 'plant team'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner changes default passwords at home and keeps devices updated. A student explains the Purdue model and why OT puts safety first. A professional builds zoned OT networks and passive monitoring with engineers. An expert leads OT security programmes for critical infrastructure and works with regulators.')}
{ladder(
    '<p>Change default passwords, update firmware, separate IoT on a guest network.</p>',
    '<p>IT and OT differences, Purdue levels, common industrial ports, consumer IoT rules.</p>',
    '<p>IEC 62443 zones and conduits, DMZ design, remote access controls, passive monitoring.</p>',
    '<p>OT security programmes, safety and security together, incident response for plants, regulation.</p>')}
{grow('Explain why OT puts safety first.', 'Design a zoned OT network.', 'Lead OT security for a critical site.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: devices are many and long lived, OT has physical effects. Mirai 2016, Ukraine 2015, Triton 2017.',
    '<b>IoT basics</b>: no default passwords, updates, no needless internet exposure, separate segment. UK PSTI 2024, EU CRA, ETSI EN 303 645.',
    '<b>OT is different</b>: safety first, long lifetimes, unauthenticated protocols, no active scanning of live systems. NIST SP 800-82 Rev 3.',
    '<b>Design</b>: Purdue levels, IEC 62443 zones and conduits, IT/OT DMZ, jump hosts with MFA and recording.',
    '<b>Monitor</b>: passive sensors, baselines, alerts on new devices, connections and commands. ATT&CK for ICS.'],
    'Cloud 2.3: cryptographic failure defence.')}
{files('Two tasks: a default password finder and a zone checker.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'How did Mirai take over so many devices?', ['A zero day', 'By trying factory default passwords', 'By phishing', 'Through USB sticks'], 1, 'Defaults.', 'Change them on every device.')
K.quiz('e', 'What does OT mean?', ['Office tools', 'Operational technology that runs physical processes', 'Online training', 'Open tickets'], 1, 'Physical processes.', 'Pumps, machines, grids.')
K.quiz('e', 'Where should smart TVs and cameras go on a home or office network?', ['On the same network as laptops', 'On a separate guest or IoT network', 'Directly on the internet', 'Nowhere'], 1, 'Separate.', 'A weak device then cannot reach laptops.')
K.quiz('e', 'What comes first in OT security?', ['Data secrecy', 'Safety of people and the process', 'Speed', 'Cost'], 1, 'Safety.', 'Then availability.')
K.quiz('m', 'What did the UK PSTI rules ban from 29 April 2024?', ['All cameras', 'Universal default passwords on consumer connected products', 'WiFi', 'Firmware updates'], 1, 'Defaults.', 'Also requires a support period and a reporting route.')
K.quiz('m', 'What sits at Purdue level 1?', ['The internet', 'Controllers such as PLCs', 'Office PCs', 'Pumps'], 1, 'Controllers.', 'Level 0 is the physical process.')
K.quiz('m', 'What is the IT/OT DMZ for?', ['Games', 'A buffer zone so nothing talks straight between IT and OT', 'Backups only', 'Printing'], 1, 'Level 3.5.', 'Data copies and jump hosts live there.')
K.quiz('m', 'Which port is Modbus TCP?', ['22', '443', '502', '3389'], 2, '502.', 'It should never face the internet.')
K.quiz('m', 'Why monitor OT passively?', ['It is cheaper', 'Sending traffic can upset old controllers', 'It is faster', 'Law requires it'], 1, 'Do no harm.', 'Use a mirror port and a sensor.')
K.quiz('h', 'What are zones and conduits in IEC 62443?', ['Cable types', 'Groups of systems with similar needs, and the controlled paths between them', 'Fire exits', 'Backup sites'], 1, 'Zones and paths.', 'Few, controlled conduits.')
K.quiz('h', 'How should a vendor reach an HMI for support?', ['Direct internet access', 'Through a DMZ jump host with MFA, approval and recording', 'Using a shared password', 'Through email'], 1, 'Jump host.', 'Time limited and recorded.')
K.quiz('h', 'Which NIST guide covers OT security, revised in September 2023?', ['SP 800-53', 'SP 800-82 Rev 3', 'SP 800-61', 'SP 800-63'], 1, '800-82.', 'Operational technology security.')
K.quiz('x', 'What did the Triton malware (2017) target?', ['Web servers', 'A plant’s safety instrumented system', 'Phones', 'Printers'], 1, 'Safety system.', 'Showed attackers may aim at safety itself.')
K.quiz('x', 'Why is a new Modbus write from an engineering laptop worth an alert?', ['Writes are illegal', 'OT traffic is regular, so a new writer is unusual and could change the process', 'Laptops are slow', 'Modbus is encrypted'], 1, 'Baseline.', 'Check with operators first.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Two of 3 cameras still use factory passwords. How many need fixing?', '2', 'Count them.', ['cam-01 and dvr-01.', 'cam-02 is fine.', eq('2')], check=2)
K.calc('e', 'Firmware from March 2021, today December 2026. How many months old?', '69', '(2026 &minus; 2021) &times; 12 + (12 &minus; 3).', ['5 years = 60 months.', '+ 9.', eq('69 months')], check=69)
K.calc('e', 'Purdue levels 0 to 5 plus the DMZ at 3.5. How many levels in total?', '7', '6 + 1.', ['0, 1, 2, 3, 4, 5.', 'Plus 3.5.', eq('7')], check=7)
K.calc('m', 'Ukraine 2015: about 225,000 customers lost power. If 3 areas were hit equally, how many per area?', '75000', '225,000 / 3.', ['Divide by 3.', '= 75,000.', eq('75,000')], check=75000)
K.calc('m', 'An OT controller lives 25 years and an office laptop 4. How many laptop lifetimes fit, rounded down?', '6', '25 / 4.', ['25 / 4 = 6.25.', 'Round down.', eq('6')], check=6)
K.calc('m', 'A vendor window opens at 14:00 for 90 minutes. When does it close (hhmm)?', '1530', '14:00 + 1:30.', ['Add 90 minutes.', '= 15:30.', eq('15:30')], check=1530)
K.calc('h', 'Support for a device ends in June 2025 and today is December 2026. How many months out of support?', '18', '(2026 &minus; 2025) &times; 12 + (12 &minus; 6).', ['12 + 6.', 'Out of support.', eq('18 months')], check=18)
K.calc('h', 'A plant has 40 PLCs. If 15% are exposed on the internet, how many must be removed from exposure?', '6', '40 &times; 0.15.', ['0.15 &times; 40.', '= 6.', eq('6 PLCs')], check=6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('defaultfinder', 'e', 'A default password finder',
         '<p>Write <code>weak(fleet, defaults)</code>. fleet is a list of (device, user, password) and defaults is a set of (user, password) pairs. Return the list of device names that still use a default pair, in order.</p>',
         '''
def weak(fleet, defaults):
    # your code here
    pass
''', [('weak([("a", "admin", "admin"), ("b", "admin", "x9!long")], {("admin", "admin")})', ['a']), ('weak([], {("root", "1")})', []), ('weak([("c", "root", "1"), ("d", "root", "1")], {("root", "1")})', ['c', 'd'])],
         '''
def weak(fleet, defaults):
    return [d for d, u, p in fleet if (u, p) in defaults]
''', 'One list comprehension with a membership test.', '<p>Checking your own fleet is how you stay out of the next Mirai.</p>')
K.assign('zonecheck', 'm', 'A zone checker',
         '<p>Write <code>blocked(level_a, level_b)</code> for a flow between two Purdue levels (numbers such as 4, 3.5, 2). Return True if one side is 4 or above and the other is 3 or below, because IT must never talk straight to OT.</p>',
         '''
def blocked(level_a, level_b):
    # your code here
    pass
''', [('blocked(4, 1)', True), ('blocked(4, 3.5)', False), ('blocked(3.5, 2)', False), ('blocked(2, 5)', True), ('blocked(3, 2)', False)],
         '''
def blocked(level_a, level_b):
    return (level_a >= 4 and level_b <= 3) or (level_b >= 4 and level_a <= 3)
''', 'Check both directions, and remember the DMZ at 3.5 sits between the two.', '<p>This one rule is the heart of IT/OT separation.</p>')

K.must('Why', 'Devices are many and long lived, OT has physical effects. Mirai 2016, Ukraine 2015, Triton 2017.')
K.must('IoT basics', 'No default passwords, updates, no needless internet exposure, separate segment. UK PSTI 2024, EU CRA, ETSI EN 303 645.')
K.must('OT is different', 'Safety first, long lifetimes, unauthenticated protocols, passive not active checks. NIST SP 800-82 Rev 3, IEC 62443.')
K.must('Design', 'Purdue levels, zones and conduits, IT/OT DMZ at level 3.5, jump hosts with MFA, approval and recording.')
K.must('Monitor', 'Passive sensors, inventory, baselines of connections and function codes, ATT&CK for ICS.')

T = K.topic(
    slug='eh-iot', topic='eh-iot', step=(2, 'Devices and data', 'eh-c2', 'Defending mobile apps, IoT and OT devices, and using cryptography correctly.', 'Cloud, devices and crypto'),
    title='IoT and OT defence: default passwords, the Purdue model, zones and passive monitoring', short='IoT and OT defence', badge='2.2', minutes=80,
    lead='How defenders protect connected devices and industrial systems: the basics that stopped Mirai, new IoT laws, why OT puts safety first, the Purdue model with an IT/OT DMZ, secure remote access and passive monitoring.',
    desc='IoT, OT, ICS, SCADA, Mirai, default passwords, UK PSTI, EU Cyber Resilience Act, ETSI EN 303 645, Purdue model, IEC 62443, zones and conduits, DMZ, jump host, Modbus, NIST SP 800-82, passive monitoring, Malcolm, ATT&CK for ICS, Ukraine 2015, Triton',
    summary='Why IoT and OT matter, IoT basics and laws, how OT differs, Purdue zones and remote access, passive monitoring, a safe lab and team roles.',
    keywords=['IoT', 'OT', 'Purdue model', 'IEC 62443', 'default passwords', 'Modbus'],
    recap='<p>Know every device, remove default passwords, keep OT off the internet, split IT and OT with a DMZ, give vendors jump hosts with MFA, and watch traffic passively, with safety first.</p>',
    added='2026-12-02')
