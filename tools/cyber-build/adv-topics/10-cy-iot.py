# Advanced 4.3: IoT and industrial control security. Checked against Antonakakis et al., "Understanding the Mirai
# Botnet" (USENIX Security 2017), KrebsOnSecurity and Dyn reports on the October 2016 attacks, the OWASP IoT Top 10
# (2018), the UK Product Security and Telecommunications Infrastructure regime (in force 29 April 2024), the EU Cyber
# Resilience Act (2024), California SB-327 (2020), Miller and Valasek's remote Jeep Cherokee research (2015, recall of
# 1.4 million vehicles), the Verkada camera breach (March 2021), NIST SP 800-82 Revision 3 (2023), IEC 62443, the
# Modbus Application Protocol and Modbus/TCP Security specifications, Langner and Symantec analyses of Stuxnet
# (2010 to 2013), the E-ISAC and SANS report on the Ukrainian grid attack of 23 December 2015, analyses of
# Industroyer (2016) and Triton/Trisis (2017), the Colonial Pipeline incident (May 2021) and NPCIL's statement on
# the Kudankulam malware (October 2019).
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, attack, safe

chapter('cy-iot')
K = Kit()

K.code('botnet_growth', r'''
# How fast does a worm fill the weak devices? A simple epidemic model of Mirai style spread
def spread(n_devices, weak_share, probes_per_round, rounds=12):
    weak = n_devices * weak_share
    infected = 1.0
    history = [infected]
    for _ in range(rounds):
        # each bot probes random addresses, a probe succeeds if it hits a weak device not yet infected
        new = infected * probes_per_round * (weak - infected) / n_devices
        infected = min(weak, infected + new)
        history.append(infected)
    return history

for share in (0.6, 0.2, 0.02):
    h = spread(100_000, share, probes_per_round=3)
    print(f"{share:4.0%} default passwords: " + "  ".join(f"{x:7.0f}" for x in h[::2]))

bots = 600_000
for upload_mbps in (1, 5):
    print(f"{bots:,} bots at {upload_mbps} Mbit/s each = {bots * upload_mbps / 1e6:.1f} Tbit/s of attack traffic")
''')

K.code('default_creds', r'''
# Audit your own device inventory for factory passwords (a defender's check, on a made up list)
DEFAULTS = {("admin", "admin"), ("root", "root"), ("admin", "1234"), ("root", "xc3511"),
            ("admin", "password"), ("user", "user"), ("root", "vizxv"), ("support", "support")}

inventory = [
    {"name": "lobby camera", "user": "admin", "password": "admin", "firmware": "2019.04", "telnet": True},
    {"name": "warehouse DVR", "user": "root", "password": "xc3511", "firmware": "2016.11", "telnet": True},
    {"name": "office router", "user": "admin", "password": "T7#qL9!vRm2", "firmware": "2026.09", "telnet": False},
    {"name": "smart TV", "user": "user", "password": "b4Kp!xw8", "firmware": "2025.12", "telnet": False},
]

for d in inventory:
    problems = []
    if (d["user"], d["password"]) in DEFAULTS:
        problems.append("factory password")
    if d["telnet"]:
        problems.append("telnet open (port 23)")
    if int(d["firmware"][:4]) < 2024:
        problems.append(f"old firmware {d['firmware']}")
    print(f"{d['name']:15s} {'; '.join(problems) if problems else 'ok'}")

print("\nThe real Mirai tried about 60 such pairs, including root / xc3511 used by many DVRs and cameras.")
''')

K.code('modbus_frame', r'''
# Reading a Modbus TCP frame byte by byte (a parser, as monitoring tools use, on a made up frame)
import struct

FUNCTIONS = {1: "read coils", 3: "read holding registers", 5: "write single coil",
             6: "write single register", 15: "write multiple coils", 16: "write multiple registers"}

def parse(frame):
    tid, proto, length, unit, func = struct.unpack(">HHHBB", frame[:8])
    body = frame[8:]
    out = {"transaction": tid, "protocol": proto, "length": length, "unit": unit,
           "function": f"{func:02d} {FUNCTIONS.get(func, 'unknown')}"}
    if func in (5, 6):
        addr, value = struct.unpack(">HH", body[:4])
        out["address"] = hex(addr)
        out["value"] = hex(value)
    return out

frame = bytes.fromhex("002A 0000 0006 01 05 0010 FF00".replace(" ", ""))
for k, v in parse(frame).items():
    print(f"{k:12s} {v}")

print("\nNo field holds a user name, password or signature. Any device that can reach port 502")
print("can send this. That is why plants allow writes only from known operator stations.")
''')

K.code('zone_rules', r'''
# Purdue levels and a firewall policy: which flows are allowed between zones?
LEVEL = {"internet": 5, "office_pc": 4, "erp": 4, "dmz_historian": 3.5, "dmz_jump": 3.5,
         "site_historian": 3, "hmi": 2, "scada": 2, "plc": 1}

ALLOW = {("office_pc", "dmz_historian"), ("erp", "dmz_historian"), ("site_historian", "dmz_historian"),
         ("office_pc", "dmz_jump"), ("dmz_jump", "hmi"), ("hmi", "plc"), ("scada", "plc")}

def allowed(src, dst):
    return (src, dst) in ALLOW

def check(path):
    for a, b in zip(path, path[1:]):
        if not allowed(a, b):
            return f"blocked at {a} -> {b}"
        if LEVEL[a] >= 4 and LEVEL[b] <= 3:
            return f"rule error: {a} (level {LEVEL[a]}) talks straight to {b} (level {LEVEL[b]})"
    return "path open"

for path in [["office_pc", "site_historian", "hmi", "plc"],
             ["office_pc", "dmz_historian", "plc"],
             ["office_pc", "dmz_jump", "hmi", "plc"],
             ["internet", "plc"]]:
    print(" -> ".join(path), ":", check(path))

print("\nThe jump host path is open by design, so it needs MFA, recording and approval for each session.")
''')

K.code('sensor_anomaly', r'''
# Watching the process itself: flag readings that do not fit what the physics says should happen
import statistics

level = [40, 41, 40, 42, 41, 40, 41, 42, 41, 40, 47, 55, 63, 71, 79]   # tank level %, one reading a minute
valve_cmd = [0] * 15                                                  # the HMI says the inlet valve is shut

window = level[:10]
mean, sd = statistics.mean(window), statistics.pstdev(window)
print(f"normal level {mean:.1f} +/- {sd:.2f}")
for t in range(10, len(level)):
    z = (level[t] - mean) / sd
    rise = level[t] - level[t - 1]
    flags = []
    if abs(z) > 3:
        flags.append(f"z score {z:.1f}")
    if rise > 3 and valve_cmd[t] == 0:
        flags.append("level rising while the valve is commanded shut")
    print(f"minute {t:2d}: level {level[t]:3d}%  {'; '.join(flags) if flags else 'normal'}")

print("\nA change in the physical process that no operator ordered is the strongest sign of tampering,")
print("even when the network traffic looks normal.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('idea', 'Computers in everything: IoT and industrial systems', f'''
<h3>How many computers does grandmother have?</h3>
<p>&ldquo;One,&rdquo; says grandmother. &ldquo;The laptop from your uncle. I do not use it.&rdquo;</p>
<p>Her granddaughter goes through the flat with a piece of paper. The router. The television. The telephone. The heating thermostat that her son in law has given her. The robot vacuum cleaner. The scales that send the weight to an app that nobody looks at. The doorbell with the camera. The electricity meter in the hall. The hearing aid. The watch that calls for help if she falls. In the end there are thirteen.</p>
<p>Every one of these things has a processor, a program and a connection to the network. This is called the Internet of Things, IoT. There are far more than fifteen billion of them worldwide. And if you ask the owner when they last installed an update on their vacuum cleaner, they look at you as if you had asked about its feelings.</p>
{wwh('<b>IoT security</b> protects connected everyday devices. <b>Industrial control system (ICS) or operational technology (OT) security</b> protects the computers that control physical processes, such as PLCs, SCADA systems and safety systems.',
     'These devices are many, cheap, long lived and hard to patch, and attacks on them can cause physical harm, from botnets that take down websites to power cuts and explosions.',
     'Unique passwords and automatic updates for devices, network segmentation, allow lists for industrial commands, independent safety systems, monitoring of both the network and the physical process, and laws that set minimum standards.')}
<p>And then there is an older family that you do not see. The computer that keeps the pressure in the waterworks. The one that switches the points on the railway. The one that makes sure that the furnace does not get too hot. These are called industrial control systems. They were there long before the internet, and at some point somebody connected them to it, because that was practical.</p>
{table(['Where', 'Example devices', 'Worst realistic outcome'], [
    ['Home', 'Routers, cameras, smart locks, baby monitors', 'Spying, joining a botnet, opening a door'],
    ['Health', 'Infusion pumps, pacemakers, hospital networks', 'Wrong dose, delayed treatment'],
    ['Vehicles', 'Connected cars, EV chargers', 'Remote control of a car, charging network outages'],
    ['Industry and utilities', 'PLCs, SCADA, safety controllers', 'Power cuts, floods, toxic releases, explosions']])}
<p>Look at the last column. Up to now, in this course it was always about data. Data was stolen, encrypted, falsified. Here for the first time there are words like &ldquo;wrong dose&rdquo; and &ldquo;explosion&rdquo;. A computer that can move something can also hurt somebody.</p>
<p>In 2015 two researchers in the United States showed what that means. They sat on a sofa with a laptop, and many kilometres away the brakes of a jeep with a journalist in it stopped doing what he wanted. That had been agreed with him. The manufacturer recalled 1.4 million cars. And in 2021 somebody found a password lying around openly on the internet, and could look through around 150,000 cameras belonging to a single company, in hospitals, schools and prisons.</p>
{scene('Around you', '<p>Every traffic signal at a big junction is run by a controller in a roadside box. If someone could change its timing from the internet, they could turn every light green at once. Engineers design these so that a hardware safety circuit refuses conflicting greens, whatever the software says. That idea, a safety layer that does not trust the computer, runs through this whole chapter.</p>')}
<p>The example with the traffic lights contains the most important idea of the whole chapter. Remember it: there is a safety layer that does not believe the computer.</p>
{src('Antonakakis et al. (2017), OWASP IoT Top 10 (2018), UK PSTI regime (2024), EU Cyber Resilience Act (2024), Miller and Valasek (2015), Verkada (2021), NIST SP 800-82 Rev. 3, IEC 62443, Modbus specifications, Stuxnet analyses, E-ISAC and SANS (2016), Industroyer and Triton analyses, Colonial Pipeline (2021), NPCIL (2019), CERT Polska on the attacks of 29 December 2025, Cloudflare on the 31.4 Tbit/s attack (2025).')}
''', kw=['IoT', 'Internet of Things', 'industrial control systems', 'ICS', 'operational technology', 'OT', 'SCADA', 'PLC', 'Jeep Cherokee hack', 'Miller Valasek', 'Verkada', 'physical consequences'])

K.lesson('mirai', 'Default passwords and the Mirai botnet', f'''
<h3>The key of the neighbour&rsquo;s caravan</h3>
<p>At a campsite a man comes back from the beach, a bit tired, unlocks his caravan, and sees a strange woman drinking tea. It was the wrong caravan. The key had fitted.</p>
<p>This happens more often than you would think. For cheap doors, manufacturers do not make a different key for each one. There are perhaps a few dozen. That saves money, and nobody talks about it.</p>
<p>In exactly the same way, millions of cameras and video recorders were delivered with the same password. <code>admin</code>, <code>admin</code>. In September 2016 somebody made use of it. The program was called Mirai. It contained no brilliant idea. It walked through the internet, rattled every door, and tried a list of about sixty factory passwords. If one fitted, the camera then joined in the rattling.</p>
{viz('cymirai')}
<p>120 devices, 80 of them with a factory password. One is infected. After the first round there are 3, then 9, then 27, then 53. After seven rounds it has all 80. The owners do not notice anything, the camera goes on filming the garage as before.</p>
<p>Now set it to 2 percent, as if every device had its own password. Play it again. And with the second selection you can decide how eagerly each one rattles.</p>
{run('botnet_growth')}
<p>These are the same three cases with 100,000 devices. With 60 percent the last column says 60,000. With 20 percent 279. With 2 percent: 2. Read this again. The number of weak devices has become thirty times smaller, but the number of the infected not thirty times but thirty thousand times. A plague needs density. If the next weak one is too far away, it dies out.</p>
{fxs(fx('Epidemic growth of a worm', 'I<sub>t+1</sub> = I<sub>t</sub> + I<sub>t</sub> &times; k &times; (W &minus; I<sub>t</sub>) / N', 'k probes per bot, W weak devices out of N. Fast at first, then slows as weak devices run out.', key=True),
     fx('Botnet attack size', 'traffic = bots &times; upload speed per bot', '600,000 &times; 1 Mbit/s = 0.6 Tbit/s.', key=True),
     fx('Effect of unique passwords', 'W = N &times; share on defaults', 'From 60% to 2% shrinks the target pool 30 times.'))}
<p>That is why it is worth so much if you change one password, even if your own camera is of no interest to anybody. You are not only protecting yourself. You are a gap in the chain.</p>
<p>On 21 October 2016 hundreds of thousands of cameras asked one single company at the same time, one that acts as a telephone directory for many large websites. For hours you could not reach Twitter, Netflix and GitHub in half of America. Three young men had built it, originally to earn money with it in connection with a computer game.</p>
{run('default_creds')}
<p>The second program is meant for you. It goes through a list of devices, your own ones, and marks what is wrong. The camera in the lobby has three things at once: a factory password, an open remote access, and a program from 2019.</p>
<h3>And today?</h3>
<p>The idea is ten years old and has not gone away. It has moved. In November 2025 a network called Aisuru or Kimwolf set a record: 31.4 terabits per second, for 35 seconds. That is around fifty times as much as Mirai at the beginning. It consisted to a large extent of cheap television boxes, more than two million of them. Often the way in was an app that the people had installed themselves.</p>
<p>At least the caravans now get different keys. In the United Kingdom, devices with a standard password have not been allowed to be sold since April 2024. In the European Union the Cyber Resilience Act applies. Since 11 September 2026 manufacturers have had to report within 24 hours if a gap in their product is being exploited, and from December 2027 they have to supply security updates.</p>
''', kw=['Mirai', 'botnet', 'DDoS', 'default password', 'telnet', 'Krebs', 'OVH', 'Dyn', 'October 2016', 'epidemic model', 'UK PSTI', 'California SB-327', 'Cyber Resilience Act'])

K.lesson('design', 'Building safer devices: the OWASP IoT Top 10', f'''
<h3>Boots that can be resoled</h3>
<p>There are boots for 40 in which the sole is glued on. After two winters it is through, and you throw them away. And there are boots for 200 in which it is sewn on. The shoemaker takes it off and puts on a new one, four times, five times. Ask somebody who hikes a lot which are the cheaper ones.</p>
<p>With devices the sole is the software. It wears out, not from walking, but because every month somebody finds a new hole. The question when buying is therefore not &ldquo;does it have a hole?&rdquo;. Of course it has one. The question is: can it be resoled, by whom, and for how long?</p>
{table(['OWASP IoT Top 10 (2018)', 'What it means', 'Good practice'], [
    ['I1 Weak, guessable or hard coded passwords', 'admin and admin, or a password built into the firmware', 'A unique password per device, forced change at setup'],
    ['I2 Insecure network services', 'Telnet, open debug services', 'Turn off everything not needed, close ports'],
    ['I3 Insecure ecosystem interfaces', 'Weak web, mobile app or cloud APIs', 'Authentication and authorisation on every call'],
    ['I4 Lack of secure update mechanism', 'No updates, or unsigned updates', 'Signed, automatic updates over TLS'],
    ['I5 Use of insecure or outdated components', 'Old libraries and kernels', 'Track components with an SBOM and patch them'],
    ['I6 Insufficient privacy protection', 'Collecting too much personal data', 'Collect less, store it safely'],
    ['I7 Insecure data transfer and storage', 'Plain text traffic and files', 'Encrypt in transit and at rest'],
    ['I8 Lack of device management', 'No way to see or fix devices in a fleet', 'Inventory, monitoring, remote update'],
    ['I9 Insecure default settings', 'Everything open out of the box', 'Secure by default'],
    ['I10 Lack of physical hardening', 'Debug ports, easy to open', 'Disable UART and JTAG, tamper evidence']])}
<p>The most important row for you is the fourth one, updates. A device without updates keeps every mistake for the whole of its life. And a device that takes any update is even worse, because then the attacker can be the shoemaker. So the update has to be signed. You know this from the chapter on phones, from Aunt Hedwig&rsquo;s handwriting.</p>
<p>The last row often gets forgotten. Whoever buys a camera second hand and unscrews it often finds four little contacts on the board. They are left over from development. If you hold a cable to them, some devices greet you as administrator, without asking anything. The manufacturer has to switch this off before the box is glued up.</p>
<h3>At home, on a Sunday</h3>
{steps('Making a smart home safer, today', ['Change every default password to a unique one, kept in a password manager.',
       'Turn on automatic updates, and replace devices that no longer get them.',
       'Put IoT devices on a separate guest network.',
       'Switch off UPnP and remote access features you do not use.',
       'Check the router’s list of connected devices now and then.'])}
<p>The third step is the one with the best ratio of effort to effect. Nearly every router can do a guest network. Put everything into it that has no keyboard. Then the vacuum cleaner may still talk to its manufacturer, but if it catches something one day, it is sitting in a room without a door to your laptop.</p>
<p>And for the second step you need a bit of courage. &ldquo;Replace devices that no longer get them&rdquo; means: throw away a camera that still works. That hurts. The boots with the hole in the sole still look good from above too.</p>
''', kw=['OWASP IoT Top 10', 'hard coded password', 'secure update', 'firmware signing', 'secure boot', 'secure element', 'UART', 'JTAG', 'SBOM', 'guest network', 'UPnP', 'secure by default'])

K.lesson('ics', 'Industrial control systems: when safety comes first', f'''
<h3>The furnace that never goes out</h3>
<p>In a glassworks there is a furnace. It was lit, and it will burn for fifteen years, day and night, at Christmas and during strikes. If it goes out, the glass inside turns solid, and you have several hundred tonnes of one single lump. Then you build a new one.</p>
<p>Go to the foreman there and say: &ldquo;I just have to restart the computer quickly, an update.&rdquo; Watch his face.</p>
<p>This is the world of operational technology, OT for short, in contrast to the IT in the office. The rules that you have learned so far are not wrong here. They are only in a different order.</p>
{versus('Office IT and industrial OT', ['', 'Office IT', 'Industrial OT'], [
    ['Top priority', 'Confidentiality of data', 'Safety of people, then availability'],
    ['Lifetime', '3 to 5 years', '15 to 30 years'],
    ['Patching', 'Monthly, automatic', 'Planned outages, sometimes once a year or never'],
    ['Downtime', 'Annoying', 'Lost production, blackouts, danger'],
    ['Protocols', 'Modern, encrypted (HTTPS, TLS)', 'Old, often no authentication (Modbus, DNP3, Profinet)'],
    ['Scanning', 'Routine', 'Can crash fragile controllers, done passively or with care'],
    ['Standards', 'ISO 27001, NIST CSF', 'IEC 62443, NIST SP 800-82']],
    'Treat the plant network as a separate world with its own rules, and design so that even a fully hacked control system cannot cause a disaster, because an independent safety layer will stop it.')}
<p>The first row turns everything upside down. In the office a leaked document is the catastrophe, and a computer that does not work for an hour is annoying. In the waterworks anybody may know how full the tank is. But the pump has to run. And above everything else, even above the running, there is: nobody gets hurt.</p>
<p>The second row explains the rest. An office computer is young. The controller on the furnace may have been installed in 2004 and has never seen an update, because there was never a moment for one. And in the row &ldquo;Scanning&rdquo; there is a trap in which many good people from IT have been caught. What is a harmless question in the office can be too much for such an old device. It gets a packet that it does not know, and stops.</p>
<h3>Who sits where?</h3>
<p>At the bottom are the things themselves: pumps, valves, motors. Above them sits the PLC, a tough little computer that does only one thing, many times a second: look at the sensors, think briefly, switch. Above that are the screens at which people sit, called HMI. The whole thing together is often called SCADA. And next to it, with its own sensors and its own cables, sits one that does not talk to anybody, the safety system. It has one single sentence in its head: &ldquo;If the pressure is above 12, then shut.&rdquo; It does not care who gave which order.</p>
''', kw=['PLC', 'SCADA', 'HMI', 'historian', 'safety instrumented system', 'SIS', 'AIC triad', 'availability first', 'IEC 62443', 'NIST SP 800-82', 'patching in OT', 'legacy systems'])

K.lesson('protocols', 'Industrial protocols with no passwords: Modbus and friends', f'''
<h3>The speaking tube</h3>
<p>On old steamships a brass tube ran from the bridge down to the engine room. The captain blew into it, below it whistled, and he called: &ldquo;Full speed ahead!&rdquo; The engineer pulled the lever.</p>
<p>Did the engineer check who was talking? Why should he. Only the captain stood at the top. The ship was the whole world, and nobody else was in it.</p>
<p>Many machines still talk through tubes like this. Modbus, from the year 1979, is the best known. An order consists of a few bytes: for whom, what, where, how much. Who is speaking is not in it. There is not even a field for it.</p>
{viz('cymodbus')}
<p>A tank, 40 percent full, the valve closed. Somebody who is not the operator sends an order. In step 3 you see the bytes: address of the valve, value <code>FF00</code>, which means &ldquo;open&rdquo;. Look for a name, a password, a signature. In step 4 the controller checks whether the order is properly spelt, and obeys. Three steps later the water is running over the edge.</p>
<p>Now choose the firewall. It knows this language and lets write orders through only from the operator&rsquo;s screen. And then the third option, the most instructive one, because it goes wrong at first: the order gets through, the valve opens, the water rises. And then a second valve closes, one that nobody had given an order to. The safety system has not discovered any attack. It has only seen that the tank is full.</p>
{run('modbus_frame')}
<p>The program takes an order like this apart, byte by byte. This is how the monitoring tools read along too. Function 05 means &ldquo;switch something&rdquo;, address 0x10 is the valve. And underneath is the sentence that everything is about: any device that can reach the thing can send this.</p>
{table(['Protocol', 'Used in', 'Built in security', 'Secure version'], [
    ['Modbus', 'Factories, water, buildings', 'None', 'Modbus TCP Security (TLS)'],
    ['DNP3', 'Electricity and water utilities', 'None originally', 'DNP3 Secure Authentication'],
    ['IEC 61850', 'Electrical substations', 'Limited', 'IEC 62351 security extensions'],
    ['Profinet and EtherNet/IP', 'Factory automation', 'Very limited', 'Newer security profiles, not yet common'],
    ['OPC UA', 'Modern plant data exchange', 'Designed in: signing, encryption, users', 'Use the secure modes, not "None"']])}
<p>There are new versions with encryption and proof of identity. But the tube is made of brass, it will last for another twenty years. Until then the only thing left is to pay careful attention to who is allowed to stand on the bridge.</p>
''', kw=['Modbus', 'Modicon', 'Modbus TCP', 'port 502', 'function code', 'write coil', 'DNP3', 'IEC 61850', 'Profinet', 'OPC UA', 'industrial firewall', 'deep packet inspection', 'Modbus TCP Security'])

K.lesson('purdue', 'The Purdue model and network segmentation', f'''
<h3>The butterfly house</h3>
<p>At the entrance of a butterfly house there are two doors with a small room in between. You go in through the first. Then you wait until it is closed behind you. Only then does the second one open. The two are never open at the same time. That is why the butterflies stay inside and the winter stays outside.</p>
<p>This is what the Purdue model demands of a factory. At the very top is the internet, below it the office, right at the bottom the pumps. And in between a small room with two doors, called the DMZ. Nobody walks straight through from the office to the pumps. If the boss wants to know how much was produced, then the factory puts the number down in the small room, and he collects it there.</p>
{viz('cypurdue')}
<p>Play the flat version first. Somebody opens an attachment in the office. In step 2 the attacker is on the server with the measurements, in step 3 on the operator&rsquo;s screens, in step 4 at the switches. In step 5 it goes dark. This is not a horror story. This is how it was on 23 December 2015 in Ukraine, for about 225,000 customers.</p>
<p>Then add the small room. The attacker is in the office and stays in the office. That is bad enough for the office. But the light is on.</p>
<p>And finally the data diode. Think of a laundry chute in an old house. The washing falls down, and no matter how much you call, nothing comes up. The diode is a glass fibre with only a lamp on one side and only an eye on the other. That is no rule that somebody could change. It is physics.</p>
{run('zone_rules')}
<p>Four paths, and three are blocked. But the third says <code>path open</code>. This is not a mistake. Somebody has to be able to repair something from outside. This door is called the jump host, and the last line says what belongs to it: a second factor, a recording, and somebody who gives permission beforehand. Everybody looks at the walls. Attackers look for this door.</p>
{fxs(fx('Attack path through independent layers', 'P(reach the plant) = p<sub>1</sub> &times; p<sub>2</sub> &times; &hellip; &times; p<sub>k</sub>', 'Three layers each beaten with probability 0.3: 0.3<sup>3</sup> = 0.027.', key=True),
     fx('Data diode', 'traffic in = 0, by physics', 'A fibre with a transmitter on one side and only a receiver on the other.'))}
<p>Three doors, each of which gives way in 3 out of 10 cases: together 2.7 percent. But only if they are really different. If the same password opens all three, then it is one door with a lot of paint.</p>
''', kw=['Purdue model', 'PERA', 'levels', 'industrial DMZ', 'segmentation', 'jump host', 'data diode', 'unidirectional gateway', 'IEC 62443', 'zones and conduits', 'flat network'])

K.lesson('cases', 'Real attacks on industry: Stuxnet to Colonial Pipeline', f'''
<h3>The dial says off</h3>
<p>You are cooking pasta. The dial of the cooker is at &ldquo;off&rdquo;. The water is boiling over. What do you believe?</p>
<p>The water, of course. You do not discuss it with the dial. But if the cooker is three kilometres away and you only see the dial, on a screen, then you believe the dial.</p>
<p>Whoever built Stuxnet had understood this. In 2010 this worm was found. It had come on USB sticks into a plant in Iran that was not connected to any network. It made the centrifuges turn too fast and then too slowly, until they broke. And meanwhile it showed the people at the screens recordings from a good day. Everything green.</p>
{run('sensor_anomaly')}
<p>This is the answer to that. The program does not look at the network at all. It looks at the tank. Ten minutes long the level is around 40.8. The valve is closed, says the screen. In minute 10 the level is 47. In minute 14 it is 79. Water that rises although the valve is closed does not exist. So one of the two is lying, and it is not the water.</p>
<p>The number next to it says how unusual it is. Above 3 you usually sit up and take notice. Here it is 8.3 straight away, and in the end 51.</p>
<h3>Seven stories</h3>
{table(['Incident', 'Year', 'Way in', 'Effect', 'Lesson'], [
    ['Stuxnet', '2010', 'USB drives, four zero day bugs', 'Centrifuges damaged, readings faked', 'Air gaps leak, watch the physical process'],
    ['Ukraine grid', '2015', 'Phishing, stolen credentials, remote access tools', 'About 225,000 customers without power', 'Segment, protect remote access, plan manual operation'],
    ['Industroyer', '2016', 'Malware speaking grid protocols', 'Blackout in part of Kyiv', 'Monitor protocol commands'],
    ['Triton or Trisis', '2017', 'Into the safety controller’s network', 'Plant tripped, safety system targeted', 'Isolate safety systems, keep their key switch in RUN'],
    ['Colonial Pipeline', '2021', 'Ransomware via an old VPN password without MFA', 'Pipeline shut for days', 'IT outages hit OT too, MFA on remote access'],
    ['Kudankulam', '2019', 'Malware on an administrative network', 'Control systems reported unaffected', 'Separation between IT and plant works'],
    ['Polish wind and solar farms', '2025', 'Into the networks of more than 30 grid connection points, wiper malware', 'Remote control lost, electricity and heat kept flowing', 'Small sites need protection too, plan to run without remote control']])}
<p>Read the column &ldquo;Way in&rdquo; from top to bottom. A USB stick. A mail. A password for a remote access that nobody used any more. Almost never something that would make you say: I would never have thought of that.</p>
<p>Two rows deserve an extra sentence. With Triton in 2017, somebody was sitting in the network of the safety system itself, the one that would shut everything down in an emergency. It was discovered only because the attackers had made a mistake and the plant stopped. The people there were lucky. And with Colonial Pipeline the control system was not affected at all. The office was encrypted. But nobody could write invoices any more, so they shut the pipeline, and at the petrol stations there was nothing left.</p>
<p>The last row happened at the end of December 2025, in the middle of winter. More than thirty wind and solar farms and a large heating plant in Poland were attacked at the same time, with programs that delete everything. The operators lost the connection to their systems. But the electricity flowed, and it stayed warm. In the heating plant a protection program had stopped the deleting.</p>
''', kw=['Stuxnet', 'Natanz', 'Siemens', 'zero day', 'Ukraine power grid attack', 'BlackEnergy', 'Industroyer', 'CrashOverride', 'Triton', 'Trisis', 'safety system attack', 'Colonial Pipeline', 'Kudankulam', 'process anomaly detection'])

K.lesson('defend', 'Defending plants: monitor, separate and fail safe', f'''
<h3>Counting cows</h3>
<p>Every morning at five a farmer counts his cows. There are always thirty eight. For forty years there have been thirty eight, or so. His son from the city finds this touching and buys him sensors.</p>
<p>One morning there are thirty seven. The farmer finds her in a ditch, alive. If he had not known the number, he would have found out in the evening.</p>
<p>The first thing you do in a factory is therefore something boring. You count. Which controllers are there, which version, who talks to whom? In most plants there are a few devices that nobody knows about any more. And often one that somebody connected himself in 2015, so that he could look in from home at the weekend.</p>
{steps('An OT security programme in order', ['Build an asset inventory: every controller, HMI, firmware version and network link.',
       'Draw zones and conduits (IEC 62443) and put a DMZ between IT and OT.',
       'Lock down remote access: jump host, MFA, approval and recording.',
       'Deploy passive network monitoring and alerts on new devices and write commands.',
       'Monitor the physical process for changes nobody ordered.',
       'Patch in maintenance windows and add compensating controls for the rest.',
       'Keep safety systems independent, with key switches in RUN.',
       'Exercise manual operation and incident recovery every year.'])}
<p>Notice how late the word &ldquo;patch&rdquo; comes up in this list. In the office it would be at the top. Here it is in sixth place, because it only works when the furnace is being serviced anyway. Until then you put something in front of it.</p>
<p>And notice how the listening works: passively. You get a copy of the conversations and are silent yourself. Old devices are like old dogs, you do not startle them. After a few weeks the tool knows who normally talks to whom. If a new voice then calls down the tube, it stands out immediately.</p>
<p>The last step is the one that gets cut when money is short. Can you still do it by hand? In 2015 people in Ukraine got into cars, drove to the substations and turned the switches themselves. That is why the electricity was back after a few hours. They were still able to do it because their technology was old. Many more modern networks would have to learn it again first.</p>
{safe('Never scan or probe industrial or utility systems you do not own, even if they appear on the internet. Doing so can break real equipment and is a crime. Practise with simulators and virtual labs such as GRFICSv2, or with a cheap PLC trainer kit on your own desk.')}
''', kw=['asset inventory', 'passive monitoring', 'OT network monitoring', 'anomaly detection', 'remote access', 'jump host', 'maintenance window', 'compensating controls', 'safety key switch', 'manual operation', 'incident exercises', 'GRFICS'])

K.lesson('levels', 'From beginner to expert', f'''
<p>For a child the brass tube is the best start. Ask it to play engineer, and shout orders from the kitchen in a disguised voice. After three wrong ones it asks by itself: &ldquo;Who is there?&rdquo;</p>
{ladder(
    '<p>Smart devices are small computers. Change their passwords, keep them updated, and remember that factories and power stations use computers too, which need extra protection because they control real machines.</p>',
    '<p>Mirai and default passwords, worm growth, OWASP IoT Top 10, PLC, SCADA, HMI and SIS, safety first priorities, Modbus frames with no authentication, Purdue levels and DMZs.</p>',
    '<p>Run IEC 62443 risk assessments, design zones and conduits, deploy passive monitoring, manage remote access and patching in OT, and coordinate with safety engineers.</p>',
    '<p>Reverse engineer industrial malware, design secure by design controllers and protocols, research cyber physical anomaly detection, and work on national infrastructure resilience.</p>')}
{grow('Secure your own smart devices.',
      'Explain how IoT and industrial attacks work and what stops them.',
      'Design and run security for plants and device fleets.')}
''', kw=['beginner', 'expert', 'critical infrastructure', 'cyber physical systems'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the waterworks of Banská Štiavnica</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Around Banská Štiavnica in Slovakia there are old lakes that miners dug in the eighteenth century. Suppose a small waterworks like this one: a spring, two pumps, one tank above the town, four employees. Milan has been there for thirty eight years. Zuzana took over the management in the spring. She comes from an office in Bratislava.</p>
<p>In her first week she wants to know what there is. Milan takes her around for three hours. At the second pump there is a small grey box with an aerial that she cannot find in any plan. &ldquo;That is from the company that installed the pump,&rdquo; says Milan. &ldquo;2016. In case there is something wrong. They can then have a look.&rdquo; &ldquo;And has there ever been something wrong?&rdquo; &ldquo;No.&rdquo;</p>
<p>They ring the company. It no longer exists. Somebody bought it, and somebody else after that. Nobody there knows who has the access. Zuzana would like to pull out the plug at once. Milan puts his hand on her arm. &ldquo;Not now. At five everybody comes home and showers. At two in the night.&rdquo;</p>
<p>So they stand there at two in the night with a torch and a thermos flask. Milan switches the pump over to manual, just in case. Zuzana pulls the plug. Nothing happens. They wait for another half hour and drink the tea.</p>
<p>The next thing that they build is two doors. The office gets its numbers from a small computer in between. Whoever wants to get to the pumps from outside rings Milan, he unlocks it for one hour, and then it is locked again. He finds that a bit much. Then one evening his phone rings, somebody from &ldquo;the software&rdquo;, he should unlock it quickly. He asks for the name. The person hangs up.</p>
<p>In November the screen says that the tank is 80 percent full. It has said this since the morning. Milan looks at it, goes to the window, looks at the hill, and puts on his jacket. &ldquo;What is it?&rdquo; &ldquo;On a washing day it is never at 80 at eleven.&rdquo; Up there it is at 31. A sensor has frozen, nobody attacked anything. It just went on reporting its last good day.</p>
<p>Zuzana writes a rule into the system: if the pump is running and the level does not move for half an hour, then it beeps. Milan has been that rule for thirty eight years. She asks him what other ones he has in his head. They need a whole exercise book.</p>
<h3>A wrong belief: &ldquo;It is not connected to the internet, so nothing can happen&rdquo;</h3>
<p>Stuxnet came on a stick. The maintenance company comes with a laptop on which last week there was something from the previous customer. And then there is almost always a grey box with an aerial.</p>
<p>A real separation is good, and worth the trouble. But &ldquo;not connected&rdquo; is a statement about the plan, not about the building. Whoever believes it does not look any more. So the sentence should be: &ldquo;It is supposed not to be connected. When did somebody last walk around with a torch?&rdquo;</p>
<h3>What you should take with you</h3>
<ul><li>Everything with a plug and an app is a computer. Count yours.</li><li>Change the factory password. You are protecting the others as well.</li><li>Only buy what can be resoled, and ask for how long.</li><li>In the factory people come first, then the running, then the data.</li><li>Old machines obey any voice. So take care who gets to the speaking tube.</li><li>Two doors, never both open.</li><li>If the water and the dial disagree, believe the water.</li><li>Somebody has to be able to do it by hand.</li></ul>
<p>Something for today: open the page of your router and look at the list of connected devices. Go through it one by one and say aloud what each one is. With one of them you will not know. Find out.</p>
{recap([
    '<b>IoT</b>: billions of small, long lived, hard to patch computers. Jeep 2015, Verkada 2021.',
    '<b>Mirai</b>: about 60 default passwords, about 600,000 devices, Krebs, OVH and Dyn attacks in 2016. Worm growth I + I k (W &minus; I)/N. UK default password ban from April 2024.',
    '<b>Safer devices</b>: OWASP IoT Top 10, unique passwords, signed updates, secure boot, no debug ports, guest networks.',
    '<b>ICS</b>: PLC, SCADA, HMI, historian, independent safety system. Safety and availability first. IEC 62443, NIST SP 800-82.',
    '<b>Protocols</b>: Modbus (1979, port 502) has no authentication. Industrial firewalls, OPC UA secure modes, Modbus TCP Security.',
    '<b>Purdue</b>: levels 0 to 5, DMZ at 3.5, no direct IT to OT, jump hosts, data diodes.',
    '<b>Incidents</b>: Stuxnet 2010, Ukraine 2015, Industroyer 2016, Triton 2017, Colonial 2021, Kudankulam 2019. Watch the process, protect remote access.'],
    'Advanced 4.4: API security, because the apps, devices and clouds in this step all talk to each other through APIs.')}
{files('Three tasks: find default credentials, parse a Modbus function code, and check a zone path.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the first thing to do with a new smart camera?', ['Put it on the internet', 'Change the default password to a unique one and update it', 'Turn on telnet', 'Share its password'], 1, 'Mirai’s door.', 'Default passwords are how Mirai built its botnet.')
K.quiz('e', 'What did the Mirai botnet use to break into devices?', ['A new zero day', 'A list of factory usernames and passwords', 'Phishing emails', 'Bluetooth'], 1, 'admin and admin.', 'About 60 default pairs were enough.')
K.quiz('e', 'In a factory, which goal usually comes first?', ['Confidentiality', 'Safety of people, then availability', 'Speed', 'Cost'], 1, 'Physical processes.', 'Stopping or breaking a process can hurt people.')
K.quiz('e', 'Where should smart home devices sit on your home network?', ['On the same network as your work laptop', 'On a separate guest network', 'Directly on the internet', 'Nowhere'], 1, 'Separation.', 'A hacked device then cannot reach your laptops easily.')
K.quiz('m', 'What does a PLC do?', ['Sends emails', 'Reads sensors and switches outputs to control machines', 'Stores web pages', 'Runs the office network'], 1, 'Programmable logic controller.', 'It follows simple logic many times a second.')
K.quiz('m', 'Why is Modbus risky on a network attackers can reach?', ['It is slow', 'Commands carry no username, password or signature', 'It is encrypted', 'It uses too many ports'], 1, 'Designed for closed networks.', 'Any device reaching port 502 can send commands.')
K.quiz('m', 'In the Purdue model, which level holds the industrial DMZ?', ['Level 0', 'Level 2', 'Level 3.5', 'Level 5'], 2, 'Between business and operations.', 'It brokers data so IT never talks straight to OT.')
K.quiz('m', 'What is a data diode?', ['A fast router', 'Hardware that lets data travel in only one direction', 'An antivirus', 'A kind of PLC'], 1, 'One way by physics.', 'Data can leave the plant but nothing can come in.')
K.quiz('m', 'What is the job of a safety instrumented system?', ['Display graphs', 'Independently shut the process down safely when something dangerous happens', 'Send billing data', 'Run the HMI'], 1, 'Last line of defence.', 'It does not trust the control system.')
K.quiz('h', 'How did Stuxnet hide its sabotage from operators?', ['It turned the screens off', 'It replayed normal readings while changing centrifuge speeds', 'It encrypted the plant', 'It did not hide'], 1, 'Fake normal.', 'This is why watching the physical process matters.')
K.quiz('h', 'What was unusual about the Triton malware of 2017?', ['It stole credit cards', 'It targeted a plant’s safety instrumented system', 'It was a phishing kit', 'It mined cryptocurrency'], 1, 'The last line of defence.', 'A bug in it tripped the plant safely and exposed it.')
K.quiz('h', 'Why did Colonial Pipeline stop the pipeline in 2021 though OT was not infected?', ['A court ordered it', 'Ransomware on IT systems meant it could not run billing and operations safely', 'A flood', 'The PLCs failed'], 1, 'IT and OT depend on each other.', 'The shutdown was a precaution.')
K.quiz('h', 'Why do OT teams prefer passive network monitoring?', ['It is cheaper', 'It only listens, so it cannot crash fragile controllers', 'It blocks all traffic', 'It needs no sensors'], 1, 'Do not touch.', 'Active scans can upset old devices.')
K.quiz('x', 'In the style of a Georgia Tech CPS security question: three independent defence layers, each beaten with probability 0.3. P(attacker passes all three)?', ['0.9', '0.3', '0.027', '0.09'], 2, 'Multiply.', '0.3 &times; 0.3 &times; 0.3 = 0.027.')
K.quiz('x', 'In the style of an IIT Kharagpur SCADA exam: in a Modbus TCP frame, function code 05 means', ['Read coils', 'Write single coil', 'Read holding registers', 'Write multiple registers'], 1, 'A single output.', '05 switches one coil on (FF00) or off (0000).')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '600,000 bots each send 1 Mbit/s. Attack size in Tbit/s?', '0.6', 'Multiply, then convert.', ['600,000 Mbit/s.', '1 Tbit/s = 1,000,000 Mbit/s.', eq('0.6 Tbit/s')], check=600000 / 1e6)
K.calc('e', '120 devices, 60% on default passwords. How many weak devices?', '72', 'N &times; share.', ['120 &times; 0.6.', 'Whole devices.', eq('72')], check=120 * 0.6)
K.calc('e', 'Three layers each beaten with probability 0.3. P(all three beaten)?', '0.027', 'Multiply.', ['0.3 &times; 0.3 = 0.09.', '&times; 0.3.', eq('0.027')], check=round(0.3 ** 3, 3))
K.calc('m', 'Worm step: I = 10 bots, k = 3 probes each, W = 600 weak of N = 1,000. New infections this round?', '17.7', 'I k (W &minus; I) / N.', ['10 &times; 3 = 30 probes.', '30 &times; 590 / 1000.', eq('17.7')], check=10 * 3 * (600 - 10) / 1000)
K.calc('m', 'Weak share falls from 60% to 2%. By what factor does the pool of targets shrink?', '30', '0.6 / 0.02.', ['Ratio of shares.', '60 / 2.', eq('30 times')], check=round(0.6 / 0.02))
K.calc('m', 'A Modbus TCP header is 7 bytes and a write single coil body is 5 bytes. Total frame length?', '12', '7 + 5.', ['Header: transaction, protocol, length, unit.', 'Body: function, address (2), value (2).', eq('12 bytes')], check=12)
K.calc('m', 'Modbus coil value FF00 in hex. Decimal?', '65280', '255 &times; 256.', ['FF = 255, 00 = 0.', '255 &times; 256 + 0.', eq('65,280')], check=0xFF00)
K.calc('h', 'Tank level readings have mean 40.8 and standard deviation 0.75. A reading of 47: z score? Round to 2 decimals.', '8.27', '(x &minus; mean) / sd.', ['47 &minus; 40.8 = 6.2.', '6.2 / 0.75.', eq('&asymp; 8.27')], check=round((47 - 40.8) / 0.75, 2))
K.calc('h', 'A plant patches its PLCs once a year. A fix comes out at a random time. Average wait in months until it is installed?', '6', 'Uniform over 12 months.', ['The fix arrives anywhere in the year.', 'Mean of uniform(0, 12).', eq('6 months')], check=6)
K.calc('h', 'Ukraine 2015: about 225,000 customers lost power for about 3 hours. Customer hours lost?', '675000', 'Multiply.', ['225,000 &times; 3.', 'Customer hours.', eq('675,000')], check=225000 * 3)
K.calc('x', 'An IDS sees 2,000 Modbus writes a day, 1 of them malicious. It flags 99% of bad writes and 0.5% of good ones. P(malicious | flagged)? Round to 3 decimals.', '0.09', 'Bayes.', ['True alerts: 0.99.', 'False alerts: 1,999 &times; 0.005 = 9.995.', eq('0.99 / 10.985 &asymp; 0.090')], check=round(0.99 / (0.99 + 1999 * 0.005), 3))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('find_defaults', 'e', 'Find devices with factory passwords',
         '<p>devices is a list of (name, user, password) tuples and defaults is a set of (user, password) pairs. Write <code>weak(devices, defaults)</code> that returns the sorted list of names whose login is in defaults.</p>',
         '''
def weak(devices, defaults):
    # your code here
    pass
''', [('weak([("cam", "admin", "admin"), ("dvr", "root", "xc3511"), ("tv", "u", "Qx!9")], {("admin", "admin"), ("root", "xc3511")})', ['cam', 'dvr']), ('weak([], {("a", "b")})', []), ('weak([("x", "admin", "Admin")], {("admin", "admin")})', [])],
         '''
def weak(devices, defaults):
    return sorted(name for name, user, pw in devices if (user, pw) in defaults)
''', 'Unpack each tuple and test (user, pw) in defaults.', '<p>The third test matters: passwords are case sensitive, so "Admin" is not "admin". Real audits also try common variants, because attackers do.</p>')
K.assign('modbus_func', 'm', 'Name a Modbus function code',
         '<p>Write <code>func_name(frame_hex)</code>. frame_hex is a Modbus TCP frame as a hex string (spaces allowed). The function code is byte 8 (index 7). Return <code>"read"</code> for codes 1, 2, 3, 4, <code>"write"</code> for 5, 6, 15, 16, and <code>"other"</code> otherwise.</p>',
         '''
def func_name(frame_hex):
    # your code here
    pass
''', [('func_name("002A 0000 0006 01 05 0010 FF00")', 'write'), ('func_name("0001 0000 0006 01 03 0000 000A")', 'read'), ('func_name("0001 0000 0002 01 2B")', 'other')],
         '''
def func_name(frame_hex):
    data = bytes.fromhex(frame_hex.replace(" ", ""))
    code = data[7]
    if code in (1, 2, 3, 4):
        return "read"
    if code in (5, 6, 15, 16):
        return "write"
    return "other"
''', 'bytes.fromhex turns the string into bytes. data[7] is the function code as an integer.', '<p>Industrial firewalls and monitors make exactly this decision on every packet: reads are usually fine from many places, writes only from the operator stations.</p>')
K.assign('zone_path', 'h', 'Is there an allowed path into the plant?',
         '<p>allow is a set of (from, to) pairs. Write <code>reachable(allow, start, goal)</code> that returns True if goal can be reached from start by following allowed pairs (breadth first search).</p>',
         '''
from collections import deque

def reachable(allow, start, goal):
    # your code here
    pass
''', [('reachable({("office", "dmz"), ("dmz", "hmi"), ("hmi", "plc")}, "office", "plc")', True),
      ('reachable({("office", "dmz"), ("hmi", "plc")}, "office", "plc")', False),
      ('reachable(set(), "plc", "plc")', True)],
         '''
from collections import deque

def reachable(allow, start, goal):
    seen = {start}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            return True
        for a, b in allow:
            if a == node and b not in seen:
                seen.add(b)
                queue.append(b)
    return False
''', 'Keep a queue and a seen set. For each node, add every allowed next hop you have not visited.', '<p>Auditors run this kind of search over real firewall rules to find forgotten paths from the office network into control systems.</p>')

K.must('IoT and OT', 'Small, long lived, hard to patch computers in homes, cars, hospitals and plants. Attacks can cause physical harm. Jeep 2015 (1.4 million recalled), Verkada 2021.')
K.must('Mirai', 'About 60 default telnet passwords, about 600,000 bots, Krebs (about 620 Gbit/s), OVH, Dyn on 21 October 2016. Worm growth I k (W &minus; I)/N. UK ban on default passwords from 29 April 2024, EU Cyber Resilience Act.')
K.must('Safer devices', 'OWASP IoT Top 10: I1 weak passwords, I2 network services, I3 interfaces, I4 updates, I5 components, I6 privacy, I7 data, I8 management, I9 defaults, I10 physical. Signed updates, secure boot, guest networks.')
K.must('ICS basics', 'Levels: sensors and actuators, PLCs, HMI and SCADA, historian, independent safety instrumented system. Safety and availability first. IEC 62443, NIST SP 800-82 Rev. 3.')
K.must('Protocols', 'Modbus (Modicon 1979, TCP port 502) and DNP3 have no authentication. Function 05 writes a coil. Industrial firewalls, OPC UA secure modes, Modbus TCP Security, DNP3 SA.')
K.must('Purdue and segmentation', 'Levels 0 to 5, DMZ at 3.5, no direct IT to OT, jump host with MFA, data diodes, zones and conduits.')
K.must('Incidents', 'Stuxnet (2010, faked readings), Ukraine (23 December 2015, about 225,000 customers), Industroyer (2016), Triton (2017, safety system), Colonial (2021, IT ransomware stopped OT), Kudankulam (2019, admin network only).')

T = K.topic(
    slug='cy-iot', topic='cy-iot', step=(4, 'Beyond the web', 'cy-a4', 'Security for people, phones, connected devices, industrial systems and the APIs that link them.', 'Advanced'),
    title='IoT and industrial control security: Mirai, Modbus, Purdue and Stuxnet', short='IoT and ICS security', badge='4.3', minutes=85,
    lead='How connected gadgets and the computers that run factories and power grids are attacked and protected: default passwords and the Mirai botnet, safer device design, PLCs, SCADA and safety systems, Modbus with no passwords, the Purdue model and segmentation, and the incidents from Stuxnet to Colonial Pipeline.',
    desc='IoT security, Internet of Things, Mirai, botnet, DDoS, default password, telnet, OWASP IoT Top 10, firmware update, secure boot, industrial control systems, ICS, OT, SCADA, PLC, HMI, historian, safety instrumented system, Modbus, DNP3, OPC UA, Purdue model, DMZ, data diode, IEC 62443, NIST SP 800-82, Stuxnet, Ukraine power grid, Industroyer, Triton, Colonial Pipeline, Kudankulam, Jeep Cherokee, Verkada',
    summary='IoT risks and Mirai, OWASP IoT Top 10, ICS components and priorities, Modbus without authentication, the Purdue model and segmentation, major industrial incidents, and OT defence.',
    keywords=['IoT', 'Mirai', 'default password', 'ICS', 'SCADA', 'PLC', 'Modbus', 'Purdue model', 'Stuxnet', 'safety system'],
    recap='<p>Give every device a unique password and signed updates, keep the office and the plant on separate networks, allow only known writers to controllers, and let an independent safety system have the last word.</p>',
    added='2026-11-22')
