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
<h3>The kettle that is a computer</h3>
<p>Look around the room. There is probably a television, a loudspeaker, perhaps a light bulb that one can switch on by telephone. In the hall there is a doorbell with a camera. None of these looks like a computer, and all of them are ones. Each has a processor, an operating system, a password and a cable to the world. Only nobody thinks of installing updates on the light bulb.</p>
<p>These things are called IoT, the internet of things. And then there is a second kind of small, inconspicuous computers. They sit in grey cabinets in water works, factories and lifts, and turn valves, motors and pumps. They are called OT, operational technology.</p>
<p>With an ordinary computer the worst thing that gets lost is data. If somebody turns a pump off or lets a furnace get too hot, then something happens in the real world. This is why this chapter has a different mood from all the others. The first question here is not, &ldquo;Who can read this?&rdquo; but, &ldquo;Can somebody get hurt?&rdquo;</p>
{risk('Devices with default passwords, old firmware or direct internet access can be taken over in bulk, and in OT a takeover can stop production or affect physical safety.')}
{wwh('IoT and OT defence means knowing every device, removing default passwords, updating firmware, keeping devices off the open internet, splitting networks into zones and watching traffic for anything new, always with safety first.',
     'These devices are many, long lived and often hard to patch, and in OT their mistakes have physical effects.',
     'Keep an inventory, change defaults, follow the Purdue model and IEC 62443 zones, put a DMZ between IT and OT, use jump hosts with MFA for remote access, and monitor passively.')}
<h3>Cameras that knocked down half the internet</h3>
<p>In 2016 there was a program called Mirai. It did something almost ridiculously simple. It went from device to device and tried out a short list of passwords, those that manufacturers set at the factory. Hundreds of thousands of cameras and recorders opened up. Together they then flooded a company that runs part of the telephone directory of the internet, and for hours well-known websites could not be reached. The owners of the cameras noticed nothing. Their picture was in order.</p>
<p>In December 2015 the lights went out for around 225,000 customers in Ukraine, since somebody had got into the control centres of several electricity suppliers. And in 2017 a program was discovered in a petrochemical plant, Triton, that was aimed at the safety system, that is to say at the part that is supposed to shut everything down if there is danger.</p>
<p>Between a camera with the password <code>admin</code> and a power station there seems to be a whole world. But the way in is often the same: something that is old, that nobody feels responsible for, and that can be reached from somewhere it need not be reached from.</p>
{viz('ehot')}
<h3>One path, two houses</h3>
<p>In the animation an office computer wants to talk directly to a controller in the works. Choose &ldquo;Flat&rdquo; first. Nothing stands in its way. No human being needs this connection, but it is possible, and so sooner or later something will use it, an infected email attachment, for example.</p>
<p>Switch to &ldquo;Zoned&rdquo;. Now a wall refuses it. And then look at the supplier who has to look after the machine from a distance. Their path still works, but it goes through a lobby. There they have to identify themselves, and somebody is looking over their shoulder. That is the skill in this chapter: not to forbid everything, but to give each necessary path a door with a doorman.</p>
''', kw=['IoT', 'OT', 'ICS', 'SCADA', 'Mirai', 'Dyn', 'Ukraine 2015', 'Triton', 'safety', 'physical effects'])

K.lesson('iot', 'Consumer and office IoT: the basics that stop most problems', f'''
<h3>The key that fits every bicycle</h3>
<p>Imagine that a manufacturer sells bicycles with a lock, and every lock in the entire world has the number 0000. It says in the instructions, on page 14, that one should change it. Who reads page 14?</p>
{run('passwords')}
<h3>Two out of three</h3>
<p>A camera and a recorder are still as they came out of the box. The program compares them with a list of factory passwords. This is precisely what Mirai did, only that here somebody is doing it for their own devices and with good intentions.</p>
<p>This mistake is one of the few that are slowly dying out, and that is thanks to laws. In Great Britain a device for private households may not have a universal standard password since April 2024. In addition the manufacturer has to say how long there will be updates. The European Union has decided on something similar, the largest part of it applies from December 2027. So the next time you buy something, ask one question: &ldquo;Until when will you look after this?&rdquo; If nobody in the shop knows, then that is an answer as well.</p>
{run('inventory')}
<h3>Growing old without anybody noticing</h3>
<p>The second program looks at the age. The camera in the lobby has software that is 69 months old, almost six years. The recorder has 103, more than eight and a half. For both there is no longer any support. No new password helps here, since every gap that is found from now on stays open for ever. <code>plan replacement</code>.</p>
<p>And the television in the meeting room, 47 months. Nobody would think of it in a list of computers. It has a microphone, a camera, and it hangs in the very room in which the things are discussed that nobody is supposed to hear.</p>
<p>The most difficult thing about this list is not the program. It is the list itself. Walk through the building once with a sheet of paper and look up at the ceiling. You will find devices that nobody knew about, that a predecessor of a predecessor screwed on.</p>
{table(['Rule', 'Why it matters', 'Where it comes from'], [
    ['No universal default passwords', 'Mirai needed only a short list of factory passwords', 'ETSI EN 303 645, UK PSTI'],
    ['A way to report vulnerabilities', 'Researchers can tell the maker before criminals find it', 'ETSI EN 303 645, UK PSTI, EU CRA'],
    ['A stated support period', 'Buyers know when updates stop', 'UK PSTI, EU CRA'],
    ['Secure updates', 'Fixes reach devices safely', 'ETSI EN 303 645, EU CRA'],
    ['Separate network for IoT', 'A weak device cannot reach laptops and servers', 'Common good practice']])}
<h3>A table for the children</h3>
<p>The last line is the one with the best effect for the least work. At a big family party there is a children&rsquo;s table. There they can spill things, and at the big table the tablecloth stays clean. Give these devices their own network. They may go out to the internet if they have to, but they may not get to the laptops and the servers. Then it is annoying if the camera is taken over. But it is no more than that.</p>
''', kw=['default passwords', 'firmware updates', 'ETSI EN 303 645', 'UK PSTI', '29 April 2024', 'EU Cyber Resilience Act', 'Cyber Trust Mark', 'IoT segment', 'support period', 'inventory'])

K.lesson('ot', 'OT is different: safety, uptime and old systems', f'''
<h3>Changing a tyre at 100 kilometres an hour</h3>
<p>If your laptop needs an update, then you restart it and fetch a coffee. Now imagine that you are to do the same with a cement kiln. It has been burning day and night for eleven months, inside it is 1,450 degrees hot, and if one lets it cool down, then the lining cracks and the repair takes three weeks. Next standstill: in seven weeks.</p>
{versus('IT and OT priorities', ['', 'Office IT', 'Plant OT'], [
    ['First priority', 'Confidentiality of data', 'Safety of people and the process'],
    ['Typical lifetime', '3 to 5 years', '15 to 30 years'],
    ['Patching', 'Monthly, often automatic', 'Planned outages, tested with the vendor'],
    ['Active scanning', 'Normal', 'Avoid on live systems, use passive monitoring'],
    ['Protocols', 'Mostly encrypted and authenticated', 'Often no authentication at all, such as Modbus']], 'Bring OT engineers into every security decision.')}
<h3>Why the priorities are turned round</h3>
<p>In the office the secret comes first. If in doubt, one switches something off so that nothing leaks out. In a works, switching something off can be the dangerous thing. A pump that is standing still can mean that something overheats. A screen that asks for a password in the middle of a disturbance costs seconds that nobody has.</p>
<p>So before you transfer a rule from the office to a works, ask the people there, &ldquo;What happens if this stops for one minute? And for one hour?&rdquo; They know. Usually nobody has ever asked them.</p>
<p>The lifetimes explain a lot too. The controller was built 22 years ago, when nobody had thought of connecting it to anything. The language in which it speaks, Modbus for example, has no word for &ldquo;Who are you?&rdquo; If somebody says, &ldquo;Open valve 7,&rdquo; then it opens valve 7. That was not careless. At that time there was one cable, and it went to the desk next door.</p>
<h3>Do not knock</h3>
<p>One thing you must remember, even if you forget everything else in this lesson. In the office one likes to look around the network with a scanner, which device is there, which doors are open. In a works you never do this. There are old controllers that stop when they receive a message that they do not understand. The well-meant test then becomes the disturbance itself. One only listens there, one does not speak. In the lesson on watching it says how.</p>
{note('Safety rule: in OT, never take an action that could change the physical process without the plant team. An outage caused by a well meant scan is still an outage.', 'warn')}
''', kw=['OT vs IT', 'safety first', 'availability', 'legacy systems', 'Modbus', 'NIST SP 800-82 Rev 3', 'ISA/IEC 62443', 'passive monitoring', 'planned outages'])

K.lesson('zones', 'The Purdue model, zones and conduits', f'''
<h3>The lock on the canal</h3>
<p>Between two stretches of a canal that are at different heights there is a lock. A boat goes in, the gate behind it closes, and only then does the front one open. There is never a moment at which both are open. The water of the upper part never gets to the lower one, although boats go back and forth all day long.</p>
<p>Between the office and the works one builds the same thing. The space in between is called a DMZ. Whoever wants to get something from the works into the office lays it down there, and somebody from the other side picks it up. The two sides never meet.</p>
<h3>The floors</h3>
<p>For works there is a well-known picture with floors, the Purdue model. At the very bottom is the process itself, water, steel, electricity. Above it the small controllers that turn the valves. Above them the screens on which people watch. Then the systems for the entire site, for example the one that records all measured values. Then the lock. And only above it the office, and above that the internet.</p>
{run('zones')}
<h3>Six connections</h3>
<p>An office computer fetches figures from the copy in the lock, allowed. The system with the measured values puts them there, allowed. The jump computer in the lock gets to a control screen, allowed. The screen talks to the controller, allowed, that is its job.</p>
<p>The two blocked ones are instructive. The office computer straight to the controller, of course not. But also the office computer to the measured values, although it would only like to read. Why so strict? Because &ldquo;only read&rdquo; needs an open path, and paths do not know what they are being used for. The office gets the same figures from the copy. It lacks nothing.</p>
{run('exposure')}
<h3>From outside</h3>
<p>The second program looks at one&rsquo;s own addresses from outside. Two of them answer in a language that one only speaks in works and buildings. Modbus at 502, BACnet at 47808. That means that somebody on another continent can say, &ldquo;Open valve 7,&rdquo; and the valve does not even know the question of who they are.</p>
<p>These things are hardly ever put on the internet on purpose. Somebody wanted to be able to look at the heating system from home on a Sunday, twelve years ago. Or a supplier built in a small modem and forgot to mention it. Look at your own addresses regularly from outside. And if you find something, then do not pull the plug immediately. First go to the people in the works and ask what depends on it.</p>
{steps('Secure remote access to OT', ['Remote users sign in to a VPN or access gateway with MFA.',
       'They reach only a jump host in the DMZ, never OT systems directly.',
       'Access is approved for a time window, then switched off again.',
       'Sessions are recorded and reviewed.',
       'Vendor accounts are named, never shared, and removed when not needed.'])}
<h3>The supplier with the suitcase</h3>
<p>The five steps in the box describe the path for somebody who has to help from outside. Compare it with a craftsman who comes to the building. They sign in at reception, are given a visitor&rsquo;s pass with their own name on it, somebody goes with them, and in the evening they hand it back. The opposite would be a key under the doormat, &ldquo;for the company&rdquo;. In many works there is precisely this, an account with the name <code>support</code> that eleven people at three companies know.</p>
''', kw=['Purdue model', 'levels 0 to 5', 'PLC', 'HMI', 'historian', 'DMZ', 'level 3.5', 'zones and conduits', 'IEC 62443', 'jump host', 'remote access', 'Shodan exposure', 'Modbus 502', 'BACnet 47808'])

K.lesson('monitor', 'Monitoring OT without disturbing it', f'''
<h3>The night nurse and the breathing</h3>
<p>In a quiet ward somebody who has been working there for years does not notice every sound. They notice when a sound is missing, or when a new one is added. The breathing of the patients is regular, so everything else stands out.</p>
<p>A works is just as regular. The same devices say the same things to each other, day and night, for years. In an office network there are a thousand new things every hour. In a works one single new sentence is an event. This is the great advantage of the defenders here, perhaps the only one.</p>
{run('baseline')}
<h3>Four sentences</h3>
<p>The screen reads values from controller 7, as always. The recording system does the same. And then <code>eng-laptop</code> writes several values to controller 7. NEW. This laptop has never written to it before.</p>
<p>What do you do now? In the office you would isolate the laptop. Here it says, &ldquo;Check with the plant team before anything else.&rdquo; Perhaps an engineer is standing there at this very moment and is setting a new value because something is running too hot. If you cut the connection now, then you will have caused precisely what you wanted to prevent. So pick up the telephone. &ldquo;Are you writing to number 7 right now?&rdquo; &ldquo;Yes.&rdquo; Good. &ldquo;No.&rdquo; Then you go there together.</p>
<p>The fourth line, a diagnosis by the screen, is new as well, and it is probably harmless. After one week you know everything that is normal and only hear the rest.</p>
<h3>Listening without breathing</h3>
<p>How does one listen without disturbing anybody? The switch through which all messages run is told to send a copy of everything to a certain socket. At this socket there is a device that only receives. It cannot send at all. Like somebody behind a one-way mirror. For old controllers that are frightened by an unknown message this is the only acceptable way.</p>
{attck([['T0883', 'Internet accessible device (ATT&CK for ICS)', 'Remove from the internet, use a DMZ jump host'],
        ['T0886', 'Remote services (ATT&CK for ICS)', 'MFA, approval windows, recorded sessions'],
        ['T0855', 'Unauthorized command message (ATT&CK for ICS)', 'Baseline function codes, alert on new writes']])}
''', kw=['passive monitoring', 'SPAN port', 'mirror port', 'Zeek', 'Malcolm', 'Idaho National Laboratory', 'baseline', 'function codes', 'ATT&CK for ICS', 'T0883', 'T0886', 'T0855'])

K.lesson('setup', 'Setting it up: a safe IoT and OT learning lab', f'''
<h3>A works on the laptop</h3>
{setup('Practise without touching real equipment', [
    ['Home IoT', 'List every connected device at home, change any default passwords and turn on automatic updates.'],
    ['Guest network', 'Put smart TVs and cameras on your router’s guest or IoT network, separate from laptops.'],
    ['Simulated OT', 'Run a Modbus simulator such as pymodbus’s server in a virtual machine, never a real controller.'],
    ['Passive capture', 'Capture the simulator’s traffic with Wireshark and look at the function codes.'],
    ['Monitoring', 'Try Malcolm in a lab VM and load your capture to see the inventory it builds.'],
    ['Rule', 'Never scan or test real plant or building systems. Even reading can upset old controllers.']])}
<p>The first two points are about your own home, and you should really do them. For the works you only need programs that imitate one. A pretend controller with pretend valves behaves in the same way, and if you get something wrong, then nothing gets wet.</p>
{lab('Write a one page OT security note for a made up water works: its Purdue levels, the DMZ, how vendors connect, which ports must never face the internet, and what the passive sensor should alert on.')}
<h3>The first sentence that you understand</h3>
<p>When you look at the recording for the first time, look for function code 3. It means, &ldquo;Read values.&rdquo; Then look for 16, &ldquo;Write several values.&rdquo; With these two numbers you can already tell who is only watching and who is intervening. It is a bit like listening in a foreign country and suddenly understanding two words. One then hears them everywhere.</p>
''', kw=['setup', 'guest network', 'pymodbus', 'Modbus simulator', 'Wireshark', 'Malcolm', 'lab', 'safety rule'])

K.lesson('teams', 'Red, Blue and Purple for IoT and OT', f'''
<h3>At a table with somebody in work boots</h3>
{teams('With written permission and the plant team present, reviews designs and test systems for paths into OT, using only safe, agreed methods and never live production equipment without approval.',
       'Keeps the inventory, enforces zones and remote access rules, watches passive sensors, and plans patching with engineers.',
       'Runs tabletop exercises with engineers, operators and IT, and tests detection on a lab copy of the control system.')}
<p>The best exercise in this area does without any computer. An engineer, somebody from the control room, somebody from IT and somebody from security sit down at one table. The first sheet says, &ldquo;On screen 3 all of the values have been frozen for four minutes.&rdquo;</p>
<p>IT says, &ldquo;We isolate the network.&rdquo; The engineer says, &ldquo;Then I have no picture of the boiler any more.&rdquo; IT is silent. &ldquo;How long can you do without?&rdquo; &ldquo;Ten minutes. After that I have to send somebody there who reads it off.&rdquo; &ldquo;And do you have somebody?&rdquo; &ldquo;During the day, yes.&rdquo;</p>
<p>At the end there is a sheet of paper which only these four could have written together. It says who decides, that it is always the shift leader, and what one may cut off without asking and what not. And there is a rota for the nights, so that there is somebody who can go to the boiler with a torch.</p>
{detect('IoT and OT warning signs', [
    ['New device appears on the control network', 'Passive sensor inventory', 'Identify it with the plant team'],
    ['Write command from an unusual host', 'Protocol baseline', 'Check with operators before any action'],
    ['OT port reachable from the internet', 'External exposure scan of own addresses', 'Remove exposure, use the DMZ'],
    ['Vendor session outside the approved window', 'Jump host logs', 'End it, review the recording'],
    ['Camera with factory password', 'Inventory check', 'Set a unique password, update firmware']])}
''', kw=['red team', 'blue team', 'purple team', 'tabletop', 'plant team'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Change default passwords, update firmware, separate IoT on a guest network.</p>',
    '<p>IT and OT differences, Purdue levels, common industrial ports, consumer IoT rules.</p>',
    '<p>IEC 62443 zones and conduits, DMZ design, remote access controls, passive monitoring.</p>',
    '<p>OT security programmes, safety and security together, incident response for plants, regulation.</p>')}
{grow('Explain why OT puts safety first.', 'Design a zoned OT network.', 'Lead OT security for a critical site.')}
<h3>Counting doors</h3>
<p>A works has 300 devices in the control network and 700 computers in the office. If everything hangs on one network, then every office computer can reach every device.</p>
{f"Flat: {700*300:,} possible paths. With a lock and one jump computer that may reach 12 screens: {12} paths"}
<p>Think of it from the other direction. For 210,000 paths nobody can say which of them are being used at this moment and whether that is right. For 12 one can. One can record them, look at them in the evening, and switch them off if nobody needs them. The protection does not come from the wall alone. It comes from there being so little left that a human being can keep an overview.</p>
<p>And one more number. If one single office computer in a hundred catches something in a year, then with 700 there are seven a year. With the flat network each of these seven cases could reach the boiler. With the lock none of them has a way there.</p>
<h3>A second example: the little power station above Ghandruk</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the mountains of Nepal many villages make their own electricity. A stream is led into a pipe, falls 60 metres, and at the bottom it drives a turbine in a stone hut that is hardly bigger than a garage. In one of these villages, not far from Ghandruk, Hari Gurung looks after it. It supplies 190 households, a school and the guest houses.</p>
<p>For years everything had been done with a handwheel. More water, more current. Then an aid project gave them a small controller which does it by itself, and with it came a box with an aerial. &ldquo;So that the engineers in Pokhara can have a look when something is wrong,&rdquo; it was said. That was practical. Hari got a telephone call, &ldquo;Bearing 2 is getting warm,&rdquo; before he had noticed it himself.</p>
<p>One evening in the trekking season the light was flickering in the entire village. Then it became very bright, and in three guest houses the lamps burst. Hari ran up the hill in his slippers. The valve was wide open. He turned it back by hand, and the handwheel was still there because he had refused to have it removed. &ldquo;They said that I would not need it any more,&rdquo; he says.</p>
<p>It had not been an evil person. In Pokhara a trainee had wanted to test another station with the same password and had confused the two. He had typed 90 instead of 40, in the wrong valley.</p>
<p>They changed four things, and they wrote them on the inside of the hut&rsquo;s door. The box with the aerial can now only read. If somebody in Pokhara wants to change something, then they call, and Hari lays the small lever over. After an hour he lays it back again. Each engineer has a name of their own in the system, and no longer &ldquo;engineer&rdquo;. And the valve has got a piece of steel welded on, from the village smith, so that it cannot open more than to 60. &ldquo;The computer can say what it likes,&rdquo; says Hari. &ldquo;The steel does not listen.&rdquo;</p>
<p>He keeps a notebook in which he writes three numbers every morning and evening. Pressure, temperature, the sound. For the sound he has words of his own. &ldquo;Bees&rdquo; is good. &ldquo;Many bees&rdquo; is in the monsoon. One morning it said &ldquo;Bees and a spoon&rdquo;, and he took it apart. It was a small stone.</p>
<p>The engineers offered to install a program for him which would test all of the devices at night and see whether they answer. He asked what would happen if the controller was startled. They looked it up. It had a note in the manual, page 212, &ldquo;Do not scan.&rdquo; Hari went back to his bees.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our works is not connected to the internet, so nothing can happen to us.&rdquo; Sit down with somebody from the works and ask how the last update got into the controller. On a USB stick. How does the supplier look in on a Sunday? There is a small router in the cabinet. Where do the figures for the monthly report come from? Each of these answers is a connection. The gap of air between works and world is usually a story that was true once upon a time.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your home and count everything that has a plug and a network. Most people guess eight and find twenty. Write next to each of them two things: when it last received an update, and whether it still has the password from the box. Those that you cannot find anything out about go to the children&rsquo;s table, the guest network of your router.</p>
<p>Then look for the small steel plate in your surroundings, something that works even if all of the electronics go mad. The lift has a brake. The boiler has a valve that opens by itself. The car has a handbrake with a cable, or it used to have one. Good safety always has one part that does not listen to any computer.</p>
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
