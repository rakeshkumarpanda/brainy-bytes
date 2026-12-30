# SOC 1.3: threat hunting. Checked against the PEAK threat hunting framework from Splunk's SURGe team (2023:
# hypothesis driven, baseline and model assisted hunts, each in Prepare, Execute and Act phases), the Sqrrl hunting
# loop and Hunting Maturity Model (HMM0 to HMM4), Mandiant M-Trends 2024 (global median dwell time of 10 days in
# 2023), Microsoft's May 2023 report on Volt Typhoon and the joint CISA advisory AA24-038A (February 2024) on living
# off the land in critical infrastructure, the osquery and Velociraptor documentation, and ATT&CK entries T1059,
# T1071, T1547 and T1078.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-hunt')
K = Kit()

K.code('regular', r'''
# Hunting for regular check ins: very even gaps between connections look automated (made up proxy times, seconds)
import statistics

flows = {("LAPTOP-22", "updates.vendor.example"): [0, 3600, 7300, 10800, 14500],
         ("LAPTOP-31", "cdn.newsite.example"): [0, 300, 601, 899, 1200, 1501, 1800, 2099],
         ("LAPTOP-40", "mail.company.example"): [0, 40, 400, 410, 2000, 2600]}
for (host, dest), times in flows.items():
    gaps = [b - a for a, b in zip(times, times[1:])]
    mean, sd = statistics.mean(gaps), statistics.pstdev(gaps)
    cv = sd / mean                                   # coefficient of variation: small means very regular
    flag = "LOOK CLOSER" if cv < 0.1 and len(gaps) >= 5 else ""
    print(f"{host} -> {dest:24} gaps ~{mean:5.0f}s  cv {cv:.2f}  {flag}")
print("Updaters are regular too, so a low cv is a lead to check, not proof. LAPTOP-22 has too few gaps to judge.")
''')

K.code('first_seen', r'''
# Domains seen today that no computer in the company ever contacted before (made up DNS data)
history = {"office.example", "updates.vendor.example", "mail.company.example", "news.example"}
today = [("PC-1", "office.example"), ("PC-2", "news.example"), ("PC-3", "q7x-cdn.example"),
         ("PC-3", "q7x-cdn.example"), ("PC-9", "newpartner.example"), ("PC-4", "office.example")]
new = {}
for host, dom in today:
    if dom not in history:
        new.setdefault(dom, set()).add(host)
for dom, hosts in sorted(new.items()):
    print(f"first seen: {dom:20} from {sorted(hosts)} -> check who owns it and when it was registered")
''')

K.code('odd_hours', r'''
# Built in admin tools run outside working hours or by unusual accounts (made up process events)
ADMIN_TOOLS = {"wmic.exe", "ntdsutil.exe", "netsh.exe", "psexec.exe"}
events = [("09:15", "it_ravi", "DC01", "netsh.exe"), ("03:02", "svc_backup", "DC01", "ntdsutil.exe"),
          ("14:40", "it_meena", "SRV07", "wmic.exe"), ("03:05", "svc_backup", "DC01", "netsh.exe"),
          ("11:00", "asha", "PC-12", "chrome.exe")]
for t, user, host, image in events:
    if image in ADMIN_TOOLS:
        hour = int(t[:2])
        odd = hour < 7 or hour >= 20
        svc = user.startswith("svc_")
        why = ", ".join(w for w, on in (("outside hours", odd), ("service account", svc)) if on)
        print(f"{t} {user:10} {host:6} {image:13} {'REVIEW: ' + why if why else 'normal'}")
''')

K.code('pairs', r'''
# Long tail of parent and child process pairs across the fleet: the rarest pairs are where hunts start (made up counts)
from collections import Counter

pairs = Counter({("explorer.exe", "chrome.exe"): 41200, ("explorer.exe", "outlook.exe"): 9800,
                 ("services.exe", "svchost.exe"): 88000, ("winword.exe", "splwow64.exe"): 310,
                 ("excel.exe", "cmd.exe"): 2, ("w3wp.exe", "cmd.exe"): 1, ("svchost.exe", "taskhostw.exe"): 5200})
total = sum(pairs.values())
for (parent, child), n in sorted(pairs.items(), key=lambda kv: kv[1])[:2]:
    print(f"{parent:13} -> {child:13} {n:6} times ({n / total:.5%})  <- rare, investigate")
print("A web server process (w3wp.exe) starting cmd.exe is a well known warning sign.")
''')

K.code('hunt_metrics', r'''
# Measure the hunting programme by what it improves, not by how many intruders it finds (made up quarter)
hunts = [("lotl admin tools", "incident", 1), ("regular check ins", "hygiene", 1), ("autostart entries", "hygiene", 1),
         ("rare parent child", "none", 0), ("new domains", "detection", 2), ("odd sign in times", "detection", 1)]
new_rules = sum(r for _, outcome, r in hunts if outcome in ("detection", "incident"))
improved = sum(1 for _, outcome, _ in hunts if outcome != "none")
print(f"hunts: {len(hunts)}, hunts that improved something: {improved}, new detection rules: {new_rules}")
print(f"incidents found: {sum(1 for _, o, _ in hunts if o == 'incident')}")
''')

KQL = '''// Microsoft Defender XDR advanced hunting (KQL): rare parent and child pairs in the last 7 days
DeviceProcessEvents
| where Timestamp > ago(7d)
| summarize Count = count(), Devices = dcount(DeviceName) by InitiatingProcessFileName, FileName
| where Count < 5
| order by Count asc'''

OSQ = '''-- osquery: autostart entries on this machine, then stack the results from all machines in Fleet or the SIEM
SELECT name, path, source, status FROM startup_items;
-- Linux: services enabled at boot
SELECT id, description, unit_file_state FROM systemd_units WHERE unit_file_state = 'enabled';'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why hunt when you already have alerts', f'''
<h3>The mouse that nobody has seen</h3>
<p>In the pantry everything is quiet. The trap has not snapped shut. Nobody has seen a mouse. So there is none.</p>
<p>Or somebody takes a torch, kneels down and looks. Is there a hole in the bag of rice at the back? Are there small black crumbs behind the jars? Has the cardboard box been nibbled at the corner? They are not looking because something has happened. They are looking because they are asking themselves, &ldquo;Suppose there were a mouse here. What would I then see?&rdquo;</p>
<p>This is threat hunting. An alert waits until something rings. A hunter gets up although nothing has rung.</p>
{risk('Intruders who avoid known malware and use normal tools can stay hidden for weeks or years, quietly collecting credentials and data, unless someone actively looks for them.')}
{wwh('Threat hunting is a planned, hypothesis led search for signs of intrusion that existing alerts missed.',
     'Rules only find known patterns, and careful intruders use normal tools that rarely trigger alerts.',
     'Pick hypotheses from threat intelligence and ATT&CK, search with SIEM queries, osquery and stacking, and turn every hunt into new rules, hygiene fixes or incidents.')}
<h3>Guests who bring nothing with them</h3>
<p>In May 2023 Microsoft reported on a group called Volt Typhoon, and in February 2024 the American authorities warned about it. It had been sitting in the networks of energy and water suppliers, in some of them for years. No malware, no strange program. They used what was already there, and they logged in with accounts that existed. For the trap in the pantry it was nothing. Nobody had bitten into the cheese.</p>
<p>One finds such a thing only if one asks a different question. Not, &ldquo;Is there something bad here?&rdquo; but, &ldquo;Is somebody using something ordinary in an unusual way?&rdquo;</p>
<p>On average it took ten days in 2023 until an intruder was discovered, according to a large study. This has become better, it used to be months. But ten days is a long time if somebody may open every drawer.</p>
{viz('ehhunt')}
<h3>Once round</h3>
<p>In the animation choose the hypothesis about built in tools. Somebody asks, &ldquo;Is anybody using administrators&rsquo; tools outside working hours?&rdquo; They look at 30 days. Almost everything comes from the IT team during the day. And two runs at three o&rsquo;clock in the morning, by an account that belongs to the backup. It had never done anything like this.</p>
<p>Then choose the third one, about what starts by itself. There they find nobody. And nevertheless something comes out of it, look at the last step.</p>
''', kw=['threat hunting', 'proactive', 'hypothesis', 'dwell time', 'M-Trends 2024', 'Volt Typhoon', 'AA24-038A', 'living off the land', 'critical infrastructure'])

K.lesson('frameworks', 'How hunts are organised: PEAK and the hunting loop', f'''
<h3>Not simply wandering about</h3>
<p>Whoever goes into the forest without a plan in order to look for mushrooms has a lovely day and an empty basket. Whoever goes looking for a certain kind knows which trees it grows under.</p>
{table(['Kind of hunt', 'Starts from', 'Example'], [
    ['Hypothesis driven', 'A specific idea from threat intelligence or ATT&CK', 'Is anyone using admin tools from service accounts at night'],
    ['Baseline (exploratory)', 'Learning normal and looking for outliers', 'Which autostart entries exist on only one or two computers'],
    ['Model assisted', 'Statistics or machine learning', 'Which connections are far more regular than human browsing']])}
<h3>Three ways of beginning</h3>
<p>One begins with a sentence. &ldquo;Suppose somebody is using a service account by hand.&rdquo; Another begins with the normal. &ldquo;What does this pantry look like on an ordinary day?&rdquo; and then looks at what does not fit in. And the third lets a machine calculate and point at places.</p>
<p>For beginners the second is the best. One learns one&rsquo;s own house by it. After three such rounds you know things about your network that are in no document.</p>
{steps('A hunt, step by step', ['Prepare: choose the hypothesis, the ATT&CK techniques, the data you need and how long to spend.',
       'Check the data exists and is complete for the time range.',
       'Execute: run queries, stack and compare, follow leads, and keep notes.',
       'Act: open an incident for anything harmful, fix hygiene issues, and write new detection rules.',
       'Record the hunt: hypothesis, queries, results and lessons, so it can be repeated or automated.'])}
<h3>The most important word is &ldquo;suppose&rdquo;</h3>
<p>A good hypothesis is a sentence that can turn out to be wrong. &ldquo;Suppose somebody is copying data out through DNS. Then there would have to be a computer that asks for very many long names.&rdquo; One can check this. Either there is one or there is not.</p>
<p>A bad one goes, &ldquo;Suppose somebody is in our network.&rdquo; What would you look for? Everywhere and nowhere. After four hours you are tired and know nothing.</p>
<p>And write a time beside it. Two hours, then it is over. Without a limit each hunt goes on until the evening, and next week there is none.</p>
''', kw=['PEAK framework', 'SURGe', 'hypothesis driven', 'baseline hunt', 'model assisted hunt', 'hunting loop', 'Sqrrl', 'documentation', 'hunt plan'])

K.lesson('techniques', 'Core hunting techniques', f'''
<h3>Four questions that almost always lead somewhere</h3>
<p>Hunters have surprisingly few tricks. Four are enough for most days.</p>
{run('pairs')}
<h3>What is rare</h3>
<p>144,000 times one program started another. Twice Excel started the command line. Once <code>w3wp.exe</code> did. The last one is the web server. You know from the chapter on injection what it means if a web server suddenly opens a command line. In the great pile nobody would have found this one line. One does not find it by looking for it. One finds it by counting and turning the list upside down.</p>
{run('first_seen')}
<h3>What is new</h3>
<p>Two addresses that nobody in the company has ever visited before today. One is called <code>newpartner.example</code>. Sales probably has a new partner. The other is <code>q7x-cdn.example</code>. Nobody would name their company like this. Both are only one line in the list, and a person looking at them needs four seconds.</p>
{run('regular')}
<h3>What is too punctual</h3>
{eq('coefficient of variation = standard deviation / mean')}
<p>You know this number from the chapter on listening in networks. <code>LAPTOP-31</code> calls every 300 seconds precisely, variation 0.00. Closer look. <code>LAPTOP-22</code> also varies little, with an update service, but there are too few gaps to say anything. Read the last sentence of the output. The program itself says when it does not know. That is a good habit, for people as well.</p>
{run('odd_hours')}
<h3>What happens at the wrong time</h3>
<p>09:15, <code>it_ravi</code>, normal. 14:40, <code>it_meena</code>, normal. 03:02 and 03:05, <code>svc_backup</code>, twice. The backup works at night, that is right. But it copies files. It does not use tools for administrators. So two things are wrong about it, and one alone would perhaps not have been noticed.</p>
<p>Notice how these four questions fit together. Rare, new, punctual, at the wrong time. If something appears in two of the lists, then you have a lead. If it is in three, then you ring somebody up.</p>
<h3>One line, followed to its end</h3>
<p>What does one actually do with such a line? Take the web server that opened a command line. The hunter does not stop at &ldquo;rare&rdquo;. They ask the next question, and then the next.</p>
<p>What was typed into this command line? It was a command that shows the name of the computer. An administrator knows the name of their own server, so they would not ask. When was it? On Sunday at 04:12. What happened at the web server a minute before? A file was uploaded, through the form for job applications. And after that? Nothing more for two days.</p>
<p>After four questions the odd line has turned into a story with a beginning, a time and an open end. Now it is no longer a hunt. Now it is an incident, and it is handed over to the people from the next but one chapter. If on the other hand the answer to the first question had been, &ldquo;The command clears the cache, it belongs to the new version,&rdquo; then the hunter would have written this down as well, and the line would never have cost anybody any time again.</p>
''', kw=['stacking', 'long tail', 'first seen', 'time of day', 'beaconing', 'regularity', 'coefficient of variation', 'parent child', 'relationship analysis', 'outliers'])

K.lesson('tools', 'Hunting tools and queries', f'''
<h3>The torch</h3>
{show('Rare parent and child pairs in Microsoft Defender XDR', KQL, {2: 'Process creation events from every onboarded device.', 3: 'Only the last 7 days.', 4: 'Count each parent and child pair, and on how many devices.', 5: 'Keep only the rare ones.'}, 'text')}
<h3>Five lines that suffice</h3>
<p>Line 4 counts for each pair of parent and child how often it occurs and on how many computers. Line 5 keeps the rare ones. That is all. With this you can spend a whole afternoon.</p>
<p>It is not the tool that makes a hunter. A sieve, a list and somebody who asks, &ldquo;Why?&rdquo; have found more than the most expensive screen with moving dots.</p>
{show('Autostart entries with osquery', OSQ, {2: 'Everything set to start automatically on this machine.', 4: 'Enabled systemd services on Linux.'}, 'sql')}
<h3>Asking the living</h3>
<p>In the SIEM there stands what somebody decided to write down months ago. Sometimes one needs something that is not in it. Then one asks the computers themselves, with osquery for example. &ldquo;What starts with you by itself?&rdquo; 300 answers come back. 290 are the same. With the other ten one begins.</p>
<p>And keep a notebook. What did I ask, when, what came out of it? Not for the boss. In three weeks you will ask yourself, &ldquo;Have we not already looked at this?&rdquo; and without a notebook the answer is always, &ldquo;I think so.&rdquo;</p>
''', kw=['KQL', 'advanced hunting', 'Defender XDR', 'SPL', 'osquery', 'Velociraptor', 'Jupyter', 'pandas', 'notebooks', 'DeviceProcessEvents'])

K.lesson('outcomes', 'Turning hunts into lasting improvements', f'''
<h3>The walk through the pantry was worth it all the same</h3>
<p>You were on your knees, had a good look at everything and found no mouse. A wasted hour? You have seen that a jar is leaking. That the light in the corner is broken. That behind the shelf there is a hole through which a mouse could come. And you have thrown away the rice from 2021.</p>
{run('hunt_metrics')}
<h3>Five of six</h3>
<p>Six hunts, one real incident. And five that improved something. Four new rules came out of it. This means that these four questions will now be asked every night by a machine, and nobody ever has to ask them by hand again. This is the real yield. A hunter who does the same hunt three times has forgotten to turn it into a rule.</p>
{table(['Outcome', 'Example', 'Value'], [
    ['Incident', 'Admin tool run at 03:00 from a service account', 'Stops a real intrusion'],
    ['New detection rule', 'Rare parent and child pair saved as a Sigma rule', 'Automatic from now on'],
    ['Hygiene fix', 'Old remote support tool removed', 'Smaller attack surface'],
    ['Visibility gap', 'No DNS logs from one office', 'Better data for every future hunt'],
    ['Baseline', 'Known good autostart list', 'Makes future anomalies obvious']])}
<h3>How grown up is it</h3>
{table(['Hunting Maturity Model level', 'What it looks like'], [
    ['HMM0 Initial', 'Relies on automated alerts only'],
    ['HMM1 Minimal', 'Searches for indicators from threat intelligence'],
    ['HMM2 Procedural', 'Follows hunting procedures written by others'],
    ['HMM3 Innovative', 'Creates new hunting procedures'],
    ['HMM4 Leading', 'Automates successful hunts into detections']])}
<p>Most companies are at 0 or 1, and this is no disgrace. The jump from 1 to 2 costs no money. Take a procedure that somebody else has written down, follow it, and note what came out. Two hours, once a month. After a year this is twelve hunts, and nobody will understand any more why it was ever done differently.</p>
<h3>What belongs in the notebook</h3>
<p>A hunt that nobody wrote down did not take place. Five lines are enough. The sentence with &ldquo;suppose&rdquo;. Where I looked, and over what period of time. What I asked. What came out of it. And what follows from it, even if it is only, &ldquo;Nothing, but the logs from the branch in Pune are missing.&rdquo;</p>
<p>After a year you leaf through it and see something that no single hunt showed you. In seven of twelve hunts there is the remark that data was missing from the same place. So the most important step for the coming year is not a thirteenth hunt. It is a cable to this one place.</p>
''', kw=['hunt outcomes', 'detection rules', 'hygiene', 'visibility gaps', 'baseline', 'Hunting Maturity Model', 'HMM', 'metrics'])

K.lesson('detect', 'Hunting ideas mapped to ATT&CK', f'''
<h3>Five sentences to begin with</h3>
{detect('Starter hypotheses', [
    ['Built in admin tools run by service accounts or at night', 'Process events, EDR', 'Confirm with the account owner, open an incident if unexplained'],
    ['Connections on a precise timer to a new domain', 'Proxy and DNS logs', 'Identify the program, remove if unapproved'],
    ['Autostart entries on only one or two computers', 'osquery, Sysmon 12 and 13', 'Check each, record a baseline'],
    ['Accounts signing in at unusual times or from new places', 'Identity logs', 'Confirm with the user and their manager'],
    ['Web server processes starting shells', 'Process events on servers', 'Treat as urgent']])}
<p>Take the fifth and think it through as an example. &ldquo;Suppose that somebody has broken into our web server. Then it would start a command line.&rdquo; Search in the last 30 days. If nothing comes, then you have learned two things. Probably nobody did. And you know that the query works, and so this evening it becomes a rule.</p>
<p>But be careful about one thing. If nothing comes, then first check whether the web server sends its diary at all. An empty answer from a silent device is the most dangerous kind of good news.</p>
{attck([
    ['Command and scripting interpreter (T1059)', 'Hunt: rare parent and child pairs, odd command lines.'],
    ['Application layer protocol (T1071)', 'Hunt: regular check ins, first seen domains.'],
    ['Boot or logon autostart execution (T1547)', 'Hunt: stacked autostart entries.'],
    ['Valid accounts (T1078)', 'Hunt: unusual times, places and hosts for each account.']])}
''', kw=['hunting hypotheses', 'T1059', 'T1071', 'T1547', 'T1078', 'service accounts', 'web shells'])

K.lesson('setup', 'Setting it up: a first hunt in your lab', f'''
<h3>Your first hunt with a stopwatch</h3>
{setup('Your first documented hunt', [
    ['Data', 'Use the Wazuh or Elastic lab from chapter 1.1 with Sysmon from Identity 2.2, collecting for at least a few days of normal use.'],
    ['Write the plan', 'In a notebook or a text file: hypothesis, ATT&CK technique, data sources, time range and a time limit of two hours.'],
    ['Stack', 'Query process creation events and count each parent and child pair. Note the ten rarest.'],
    ['Check each one', 'Is it a known program? Who ran it? Does its timing make sense?'],
    ['Live questions', 'Use osqueryi on a lab machine to check startup items and listening ports.'],
    ['Act', 'Write one Sigma rule from what you learned, using chapter 1.2.'],
    ['Record', 'Save the plan, queries, results and the new rule together.']])}
{lab('In your lab, add a harmless scheduled task that runs notepad.exe every five minutes. Then hunt for it without looking at the task list: find it through regular timing in process events, and through stacking of autostart and scheduled task entries. Remove it afterwards.')}
<h3>What makes it difficult</h3>
<p>In the laboratory you put the task there yourself, so you know that it is there. Even so it is not easy. You will find 30 other regular things, and with each of them you will ask yourself what it is. This is precisely the work. At the end of the two hours you know 30 things about your computer that you did not know before.</p>
<p>Many people stop after the first find. Do not. Whoever comes in one way usually lays out a second one for themselves.</p>
<h3>Why two hours and not two days</h3>
<p>The time limit in the plan looks strange. If one is on the trail of something, then surely one should go on. If you have a trail, then yes, and then it is no longer a hunt. The limit is meant for the other case, in which there is no trail and one simply cannot stop, since somewhere there might still be something. In this state people sit until late in the evening, get tired and overlook what is lying in front of them. Set an alarm clock. When it rings, write down the five lines, and next month take a different sentence.</p>
''', kw=['setup', 'first hunt', 'hunt plan', 'stacking', 'osqueryi', 'scheduled task', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in hunting', f'''
<h3>Easter eggs</h3>
{teams('With written permission, leaves agreed, harmless traces in a test environment, such as a scheduled task or an unusual login time, without telling hunters where.',
       'Hunters plan and run hunts, record everything, and hand findings to incident response, detection engineering and IT.',
       'Uses red team exercises and threat reports as a source of hypotheses, checks whether hunters found the planted traces, and improves data sources where they could not.')}
<p>Red hides three things in the test network. A task that starts at night. An account that logs in at an odd hour. A small program that is called almost like a genuine one. Then the hunters have one day.</p>
<p>Parents know the difficulty. At Easter somebody has to have written down where the eggs are. In August one finds one behind the radiator. So Red&rsquo;s list lies in an envelope, and in the evening everything is removed, including what was not found.</p>
<p>If they found two out of three, then the third is the most interesting. Why not? Was it hidden well, or was there no diary for this corner? With the first one the hunters have learned something. With the second the company has.</p>
''', kw=['red team', 'blue team', 'purple team', 'hunt exercises'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>What hunting is, dwell time, why hypotheses matter.</p>',
    '<p>Stacking, first seen, time of day, regularity, a documented hunt.</p>',
    '<p>PEAK hunts every week, KQL or SPL fluency, osquery and Velociraptor, rules from every hunt.</p>',
    '<p>Model assisted hunting, hunting programme metrics, HMM4 automation, sharing hunts with the community.</p>')}
{grow('Explain why hunting finds what alerts miss.', 'Plan and run a hunt.', 'Lead a hunting programme.')}
<h3>What is an hour worth</h3>
<p>One person hunts for two hours a week. That is about 100 hours a year, let us say 6,000 dollars. In return there are perhaps 40 hunts. 30 improve something small. 15 become rules. And every two years they find somebody who was there.</p>
<p>What does one of these save? If somebody is found after ten days instead of after a hundred, then they have seen a tenth. Studies put the difference between an early and a late discovery at far more than a million dollars for large companies. Even if with you it is only 50,000, then it is</p>
{f"{50000/2:,.0f} dollars a year against {6000:,} dollars"}
<p>and the 15 rules, the leaking jar and the hole behind the shelf are not yet included.</p>
<h3>A second example: the cellars of Tokaj</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Tokaj in Hungary the wine lies in cellars that were dug into the rock 400 years ago. Low passages, kilometres long, and on the walls there grows a black, soft mould that is good for the wine. In one of these cellars Zsófia Lakatos is responsible for 1,100 barrels.</p>
<p>There are instruments. If the temperature rises, then a lamp lights up in the office. If a barrel leaks badly, then the floor becomes wet and somebody slips. &ldquo;This is all well and good,&rdquo; says Zsófia. &ldquo;It tells me what somebody has thought of.&rdquo;</p>
<p>Each Thursday she goes down without there being any reason to. With a lamp, a small hammer and a sentence. She thinks up the sentence in the morning over coffee. &ldquo;Suppose that somewhere a barrel is leaking so slowly that nobody notices.&rdquo; What would one then see? Not a puddle. But the mould would be lighter at that place, as it does not like alcohol dripping on it. So on this day she looks only at the mould. &ldquo;If I looked at everything, I would see nothing.&rdquo;</p>
<p>One Thursday the sentence was, &ldquo;Suppose somebody is taking wine.&rdquo; No barrel was missing. The lists were right. What would one then see? She tapped on the barrels in the last passage. A full one sounds different from one of which a hand&rsquo;s breadth is missing. Eleven sounded wrong, all of them at the same height. And in front of these eleven the floor was a little smoother than elsewhere. She had walked past it a hundred times.</p>
<p>It was no thief. It was the old cellar hand Béla, who had been topping up other barrels from them for years, because his master had done it like that. He had never told anybody. He was surprised that anybody was surprised. &ldquo;So I did not find what I was looking for,&rdquo; says Zsófia. &ldquo;I found out how our cellar works.&rdquo;</p>
<p>Since then there has been a rule. Every quarter two apprentices tap on all of the barrels and write down the note. She no longer has to do this herself. She has a notebook full of such sentences. Behind each one it says what came of it. Behind most of them, &ldquo;nothing&rdquo;. Behind some of them, &ldquo;lamp in passage 4 broken&rdquo;, or, &ldquo;ask the fire brigade about the door&rdquo;.</p>
<p>Once a young colleague from the office asked how many thieves she had caught in twelve years. &ldquo;None,&rdquo; said Zsófia. &ldquo;And how do you know that it is worth it?&rdquo; She gave him the lamp and the hammer. &ldquo;Think up a sentence,&rdquo; she said. He came back after two hours, his jacket was black with mould, and he had 14 lines in the notebook.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Hunting is for large companies with specialists.&rdquo; It begins with a sentence and a list that one sorts the other way round. The person who has been looking after the server for eight years and says, &ldquo;That&rsquo;s funny, it has never done that,&rdquo; is already a hunter. They only need two hours in the calendar that nobody may take away from them.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a torch and go to a corner of your home in which you have not looked for half a year. Think up a sentence beforehand. &ldquo;Suppose that water is getting in here.&rdquo; What would one see? Then look for precisely this, for ten minutes, and write down what you found, including what you were not looking for.</p>
<p>Then do the same with your telephone. &ldquo;Suppose that an app is using my location without my knowing.&rdquo; Under the settings for privacy there is a list. Sort it by time. Almost everybody finds one that they had forgotten about.</p>
{recap([
    '<b>Why</b>: rules catch only known patterns. Median dwell time 10 days in 2023 (M-Trends 2024). Volt Typhoon used built in tools.',
    '<b>Organise</b>: the hunting loop and PEAK: hypothesis driven, baseline and model assisted hunts, Prepare, Execute, Act.',
    '<b>Techniques</b>: stacking, first seen, time of day, regularity (coefficient of variation), relationships.',
    '<b>Tools</b>: SIEM queries, EDR advanced hunting, osquery, Velociraptor, notebooks.',
    '<b>Outcomes</b>: incidents, new rules, hygiene fixes, visibility gaps, baselines. Measure improvements, not only intruders found.'],
    'SOC 1.4: deception and honeypots.')}
{files('Two tasks: a regularity scorer and a first seen finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is threat hunting?', ['Waiting for alerts', 'A proactive search for intruders that existing alerts missed', 'Buying tools', 'Deleting logs'], 1, 'Proactive.', 'It starts from a hypothesis.')
K.quiz('e', 'What is dwell time?', ['Office hours', 'Time from break in to discovery', 'Download speed', 'Lunch break'], 1, 'Hidden time.', 'Hunting tries to shorten it.')
K.quiz('e', 'What does a hunt start with?', ['A hypothesis about what an intruder might be doing', 'A reboot', 'A new laptop', 'A password reset'], 0, 'An idea.', 'Then the data proves or disproves it.')
K.quiz('e', 'Is a hunt that finds no intruder wasted?', ['Yes', 'No, it can find gaps, old software and baselines', 'Only on Mondays', 'Always'], 1, 'Still useful.', 'And may become a rule.')
K.quiz('m', 'What does stacking look for?', ['The most common values', 'Rare values that appear on few machines', 'Bigger files', 'New users'], 1, 'Long tail.', 'Rare is not always bad, but worth a look.')
K.quiz('m', 'Why look for very regular connection times?', ['People are very regular', 'Software on a timer is regular, people are not', 'It is faster', 'Firewalls need it'], 1, 'Automation.', 'Measured with the coefficient of variation.')
K.quiz('m', 'What are the three kinds of hunt in PEAK?', ['Red, blue, purple', 'Hypothesis driven, baseline and model assisted', 'Small, medium, large', 'Daily, weekly, monthly'], 1, 'PEAK.', 'From Splunk SURGe, 2023.')
K.quiz('m', 'What did Volt Typhoon mostly rely on?', ['Custom malware only', 'Tools already present on systems, living off the land', 'USB sticks', 'Phone calls'], 1, 'Built in tools.', 'Hunting how tools are used helps here.')
K.quiz('m', 'What is the best outcome of a successful hunt?', ['A report nobody reads', 'A new detection rule so it runs automatically', 'Deleting logs', 'A new laptop'], 1, 'Automate.', 'The hunter can move on.')
K.quiz('h', 'What does a web server process starting cmd.exe suggest?', ['Normal browsing', 'A possible web shell, treat as urgent', 'A printer', 'An update'], 1, 'Server spawning a shell.', 'A classic rare pair.')
K.quiz('h', 'At HMM4 in the Hunting Maturity Model, what happens?', ['No hunting', 'Successful hunts are automated into detections', 'Only indicators are searched', 'Hunts are outsourced'], 1, 'Leading.', 'HMM0 relies only on alerts.')
K.quiz('h', 'What should every hunt record?', ['Only the result', 'Hypothesis, data, queries, findings and outcome', 'Nothing', 'Only the hunter’s name'], 1, 'Repeatable.', 'Others can repeat or improve it.')
K.quiz('x', 'What median dwell time did M-Trends 2024 report for 2023?', ['1 day', '10 days', '100 days', '1 year'], 1, 'Days.', 'It has fallen a lot over the past decade.')
K.quiz('x', 'Which joint US advisory described Volt Typhoon in February 2024?', ['AA24-038A', 'MS17-010', 'CVE-2024-3094', 'RFC 6238'], 0, 'AA prefix.', 'It included hunting guidance.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A hunt plan allows 2 hours. The hunter spent 95 minutes. How many minutes are left?', '25', '120 &minus; 95.', ['2 hours = 120 minutes.', 'Minus 95.', eq('25 minutes')], check=25)
K.calc('e', 'Of 6 hunts, 5 improved something. What percent?', '83', '5 / 6.', ['5 / 6 = 0.833.', 'As a percent.', eq('&asymp; 83%')], check=round(5 / 6 * 100))
K.calc('e', 'A pair appears 2 times in 144,513 process starts. About how many per 100,000?', '1.38', '2 / 144,513 &times; 100,000.', ['2 / 144,513 = 0.0000138.', '&times; 100,000.', eq('&asymp; 1.38')], check=round(2 / 144513 * 100000, 2))
K.calc('m', 'Gaps of 300, 301, 298, 301, 300 seconds. What is the mean?', '300', 'Sum / 5.', ['Sum: 1,500.', 'Count: 5.', eq('300 seconds')], check=300)
K.calc('m', 'If the standard deviation is 1.1 seconds and the mean is 300, what is the coefficient of variation, to 4 decimals?', '0.0037', '1.1 / 300.', ['Divide.', '1.1 / 300 = 0.003667.', eq('&asymp; 0.0037')], check=round(1.1 / 300, 4))
K.calc('m', 'Dwell time drops from 10 days to 4 days. By what percent?', '60', '(10 &minus; 4) / 10.', ['Drop: 6 days.', '6 / 10.', eq('60%')], check=60)
K.calc('h', 'A team runs 2 hunts a week, and 1 in 4 hunts produces a new rule. How many new rules in a 52 week year?', '26', '2 &times; 52 / 4.', ['Hunts: 104.', 'A quarter of them.', eq('26 rules')], check=26)
K.calc('h', 'A hunter reviews the 5 rarest parent and child pairs every working day. How many reviews in a month of 20 working days?', '100', '5 &times; 20.', ['Per day: 5.', 'Days: 20.', eq('100 checks')], check=100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cvscore', 'e', 'A regularity scorer',
         '<p>Write <code>cv(times)</code>. times is a sorted list of connection times in seconds with at least 3 entries. Compute the gaps between neighbours and return their population standard deviation divided by their mean, rounded to 3 decimals.</p>',
         '''
import statistics

def cv(times):
    # your code here
    pass
''', [('cv([0, 300, 600, 900])', 0.0), ('cv([0, 100, 300])', 0.333), ('cv([0, 10, 20, 40])', 0.354)],
         '''
import statistics

def cv(times):
    gaps = [b - a for a, b in zip(times, times[1:])]
    return round(statistics.pstdev(gaps) / statistics.mean(gaps), 3)
''', 'zip(times, times[1:]) gives neighbour pairs.', '<p>Low values mean very regular timing, a classic hunting lead.</p>')
K.assign('firstseen', 'm', 'A first seen finder',
         '<p>Write <code>first_seen(history, today)</code>. history is a set of domains. today is a list of (host, domain). Return a dict mapping each domain not in history to a sorted list of the distinct hosts that contacted it.</p>',
         '''
def first_seen(history, today):
    # your code here
    pass
''', [('first_seen({"a.example"}, [("h1", "a.example"), ("h2", "b.example"), ("h1", "b.example")])', {'b.example': ['h1', 'h2']}),
      ('first_seen({"a.example"}, [("h1", "a.example")])', {}),
      ('first_seen(set(), [("h2", "x.example"), ("h2", "x.example")])', {'x.example': ['h2']})],
         '''
def first_seen(history, today):
    out = {}
    for host, dom in today:
        if dom not in history:
            out.setdefault(dom, set()).add(host)
    return {d: sorted(h) for d, h in out.items()}
''', 'Collect hosts in sets first, then sort them at the end.', '<p>First seen domains are one of the most productive daily hunts.</p>')

K.must('Why', 'Alerts catch only known patterns. Median dwell 10 days in 2023 (M-Trends 2024). Volt Typhoon used built in tools, AA24-038A.')
K.must('Organise', 'Hunting loop and PEAK: hypothesis driven, baseline, model assisted. Prepare, Execute, Act. Record everything.')
K.must('Techniques', 'Stacking, first seen, time of day, regularity with coefficient of variation, relationships between processes, accounts and hosts.')
K.must('Tools', 'SIEM queries, EDR advanced hunting KQL, osquery, Velociraptor, notebooks.')
K.must('Outcomes', 'Incidents, new rules, hygiene fixes, visibility gaps, baselines. Hunting Maturity Model HMM0 to HMM4.')

T = K.topic(
    slug='eh-hunt', topic='eh-hunt', step=(1, 'Seeing and detecting', 'eh-s1', 'Collecting logs in a SIEM, writing detection rules with Sigma, hunting for threats and setting traps with deception.', 'Security operations'),
    title='Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections', short='Threat hunting', badge='1.3', minutes=80,
    lead='How defenders search for intruders that alerts missed: dwell time and living off the land, the hunting loop and PEAK, stacking, first seen, time of day and regularity, hunting queries, and turning every hunt into an improvement.',
    desc='threat hunting, hypothesis, PEAK, hunting loop, Hunting Maturity Model, dwell time, M-Trends, Volt Typhoon, living off the land, stacking, first seen, beaconing, coefficient of variation, KQL advanced hunting, osquery, Velociraptor',
    summary='Why hunt, frameworks, core techniques, tools and queries, outcomes, starter hypotheses, a first lab hunt and team roles.',
    keywords=['threat hunting', 'PEAK', 'stacking', 'dwell time', 'living off the land', 'hypothesis'],
    recap='<p>Start from a written hypothesis, search with stacking, first seen, timing and relationships, record everything, and turn each hunt into a rule, a fix or an incident.</p>',
    added='2026-12-02')
