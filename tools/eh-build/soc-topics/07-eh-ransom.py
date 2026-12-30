# SOC 2.3: ransomware readiness. Checked against the joint CISA and partners #StopRansomware Guide (updated October
# 2023), NIST IR 8374 (Ransomware Risk Management, a CSF profile), the 3-2-1 backup rule and its common 3-2-1-1-0
# extension, MITRE ATT&CK T1486 Data Encrypted for Impact, T1490 Inhibit System Recovery, T1567 Exfiltration Over Web
# Service and T1133 External Remote Services, the US Treasury OFAC advisory on ransomware payments (September 2021),
# the No More Ransom project (Europol, Dutch police and industry partners, since 2016), reporting on Colonial Pipeline
# (May 2021, a VPN account without MFA, 75 bitcoin paid, 63.7 bitcoin later seized by the US Department of Justice),
# Maersk and NotPetya (June 2017, rebuilt with the help of one domain controller in Ghana that was offline during a
# power cut), and the ransomware attack on AIIMS New Delhi in November 2022.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-ransom')
K = Kit()

K.code('backup321', r'''
# Check backup plans against the 3-2-1-1-0 rule (made up organisations)
plans = {"small shop": {"copies": 2, "media": 1, "offsite": 0, "offline": 0, "tested": False},
         "school":     {"copies": 3, "media": 2, "offsite": 1, "offline": 0, "tested": False},
         "clinic":     {"copies": 3, "media": 2, "offsite": 1, "offline": 1, "tested": True}}
for name, p in plans.items():
    gaps = []
    if p["copies"] < 3: gaps.append("3 copies")
    if p["media"] < 2: gaps.append("2 kinds of storage")
    if p["offsite"] < 1: gaps.append("1 copy off site")
    if p["offline"] < 1: gaps.append("1 offline or immutable copy")
    if not p["tested"]: gaps.append("a test restore with 0 errors")
    print(f"{name:11}", "meets 3-2-1-1-0" if not gaps else "still needs " + ", ".join(gaps))
''')

K.code('rpo', r'''
# How much data could we lose (RPO), and how long would a restore take (RTO)? (made up systems)
SPEED = 0.25          # terabytes restored per hour
systems = [("payroll DB", 24, 4, 0.5, 8), ("file share", 24, 24, 8, 24), ("web shop", 1, 1, 0.2, 2)]
# name, backup every (h), RPO target (h), size (TB), RTO target (h)
for name, every, rpo, size, rto in systems:
    restore = size / SPEED
    a = "ok " if every <= rpo else "FIX"
    b = "ok" if restore <= rto else "FIX"
    print(f"{name:10} lose up to {every:2} h (target {rpo:2}) {a}   restore {restore:4.1f} h (target {rto:2}) {b}")
''')

K.code('renames', r'''
# Ransomware renames and rewrites files very fast. Count renames per minute on one server (made up numbers)
LIMIT = 100
per_minute = [(0, 3), (1, 2), (2, 4), (3, 180), (4, 950)]
decoy_touched_at = 3                    # a decoy file nobody should open, such as ~budget-2026.xlsx
for minute, n in per_minute:
    flags = []
    if n > LIMIT: flags.append("mass renames")
    if minute == decoy_touched_at: flags.append("decoy file changed")
    print(f"minute {minute}: {n:4} renames", "ALERT: " + " and ".join(flags) + ", isolate FILES-01" if flags else "")
''')

K.code('order', r'''
# Restore services in the right order: each one only after the things it needs (made up dependencies)
needs = {"web shop": ["SQL", "DNS"], "SQL": ["AD", "DNS"], "email": ["AD", "DNS"],
         "AD": [], "payroll app": ["SQL"], "DNS": ["AD"]}
done = []
while len(done) < len(needs):
    for service, deps in needs.items():
        if service not in done and all(d in done for d in deps):
            done.append(service)
            print(f"{len(done)}. restore {service}" + (f" (needs {', '.join(deps)})" if deps else " (needs nothing)"))
''')

K.code('entropy', r'''
# Encrypted data looks random. Shannon entropy measures that, in bits per byte (0 to 8)
import math, random
from collections import Counter

def entropy(data):
    n = len(data)
    return -sum(c / n * math.log2(c / n) for c in Counter(data).values())

text = b"Quarterly report: sales grew in every region. " * 4
random.seed(7)
scrambled = random.randbytes(len(text))        # stands in for an encrypted file (short, so below 8, big files get close to 8)
print(f"normal text:    {entropy(text):.2f} bits per byte")
print(f"encrypted-like: {entropy(scrambled):.2f} bits per byte")
print("Many files suddenly jumping to high entropy is a strong ransomware signal.")
''')

PLAN = '''Ransomware readiness checklist (review every quarter)
Prevent
  [ ] MFA on VPN, remote access, email and every admin account
  [ ] Internet facing systems patched, KEV list items within days
  [ ] Admin accounts separate from daily accounts (tier model)
Detect
  [ ] EDR on every server and laptop, alerts watched day and night
  [ ] Decoy files on file shares, alert on any change
  [ ] Alerts for shadow copy deletion and backup job changes
Recover
  [ ] 3-2-1-1-0 backups, one copy offline or immutable
  [ ] Backup console on separate accounts with MFA
  [ ] Restore test this quarter: ____ servers, ____ hours, 0 errors
  [ ] Restore order agreed: AD, DNS, databases, then apps
Respond
  [ ] Printed playbook and phone list, backup chat channel
  [ ] Insurer, legal, and law enforcement contacts ready'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why ransomware readiness is planned in calm times', f'''
<h3>All the locks have been changed</h3>
<p>You come home and your key does not fit. Not at the front door and not at the cellar. Through the window you can see that everything is still there, the table, the photographs, the folder with the insurance papers. On the door there is a slip of paper: &ldquo;Pay, then you will get the new key. By the way, we have copied your letters. If you do not pay, we will hang them up in the village.&rdquo;</p>
<p>Nobody has taken anything away from you. The things are simply no longer yours to use. And there is something unpleasant that only becomes clear at the second glance. Why should somebody who does something like this keep their word?</p>
<p>Ransomware is a program that does this with files. It turns them into something unreadable by means of a key which only the criminals have. The same encryption that otherwise protects your messages is turned round here. Mathematically it is perfectly good, so in general nobody can crack it. The second part of the slip, the threat to publish what has been stolen, has been added in recent years. It is called double extortion, and it works even against somebody who has good backups.</p>
{risk('Without readiness, ransomware can stop an entire organisation for weeks, destroy backups, leak stolen data and push leaders toward paying criminals with no guarantee of getting data back.')}
{wwh('Ransomware readiness is the set of preventions, detections, backups and plans that let an organisation survive a ransomware attack and recover without paying.',
     'Ransomware is one of the most damaging and common attacks, and recovery depends almost entirely on what was prepared before.',
     'Close the common entry points with MFA and patching, detect mass encryption early, keep offline or immutable backups, test restores, and rehearse the response.')}
<h3>Three houses</h3>
<p>In May 2021 the Colonial Pipeline, which brings petrol and heating oil to a large part of the American east coast, was at a standstill for several days. Somebody had got in through an old remote access account for which one password was enough. The company paid 75 bitcoins. The authorities later managed to get back 63.7 of them.</p>
<p>In November 2022 it hit AIIMS in Delhi, one of the largest hospitals in India. For days patients were registered with pen and paper, and laboratory results were carried through the corridors.</p>
<p>And in 2017 it hit the shipping company Maersk with NotPetya, a program that only pretended to want a ransom. There was no key at all. You know the story of the one surviving computer in Ghana from the chapter on the company directory.</p>
<p>Three houses, three questions. How did they get in? How far did they get? And was there somewhere a spare key that they had not found? The whole chapter is about these three.</p>
{viz('ehransom')}
<h3>Two switches</h3>
<p>In the animation there are only two decisions, and you should try all four combinations. With &ldquo;Late&rdquo; and &ldquo;Online, same admin password&rdquo; one server after another turns red, and finally the backup too. At the end there is nothing left with which one could begin.</p>
<p>Then only change the backup. All eight servers are still lost. But they come back. Then change the detection as well. After two servers it is over. Early detection decides how much breaks. The backup decides whether it can be mended. The first saves you days, and the second saves the company.</p>
''', kw=['ransomware', 'double extortion', 'Colonial Pipeline', 'AIIMS', 'Maersk', 'NotPetya', 'offline backups', 'readiness', '#StopRansomware'])

K.lesson('how', 'How a ransomware attack unfolds, and where to stop it', f'''
<h3>The last act is the loud one</h3>
<p>When a ceiling falls down, it takes one second. But for months before that there was a stain. It got a little bigger with every rain. Somebody had hung a picture over it.</p>
<p>With ransomware everybody talks about the morning on which the files were gone. At this point somebody had usually been in the house for days or weeks. They came in quietly, looked around, got themselves better keys, looked for the backups, carried out copies. Only when all of this was finished did they make a noise.</p>
{table(['Stage', 'What happens (in plain words)', 'Defences that help most'], [
    ['Getting in', 'Stolen passwords on VPN or remote desktop, unpatched servers, phishing', 'MFA everywhere, patching the KEV list fast, phishing defences'],
    ['Gaining control', 'Moving to more machines and getting admin rights', 'Tier model, LAPS, EDR, alerts on new admins'],
    ['Finding backups', 'Looking for backup servers and consoles', 'Separate backup accounts with MFA, immutable storage'],
    ['Stealing data', 'Copying files out to cloud storage', 'Egress monitoring, DLP, alerts on large uploads'],
    ['Encrypting', 'Deleting shadow copies, then encrypting files', 'Decoy files, mass rename alerts, automatic isolation']])}
<h3>Five chances</h3>
<p>Read the table from this side: each line is an opportunity to notice something. If somebody is stopped in the first line, then you had an ordinary Tuesday. In the second you have a few hours of work. In the third it becomes tense. In the fourth you have to call the lawyers. Only in the fifth does it appear in the newspaper.</p>
<p>The third line surprises many people. Why does somebody who wants to lock files first look for the backups? Because a victim with a good backup does not pay. The backup is not something that is accidentally destroyed along with the rest. It is the first target. If your backup server is a normal computer in the normal network with the normal administrator password, then to the other side it is the most important address in the building.</p>
<h3>What is not in the table</h3>
<p>A secret weapon. Look through the right-hand column: second factor, updates, separate administrator accounts, watching who becomes an administrator, watching large uploads. You have already got to know all of this in the last thirty chapters. Ransomware is not a new kind of attack. It is what happens at the end if the small things were missing one after the other.</p>
{attck([['T1133', 'External remote services', 'MFA on VPN and remote access, close unused services'],
        ['T1567', 'Exfiltration over web service', 'Alert on large uploads to new cloud storage sites'],
        ['T1490', 'Inhibit system recovery', 'Alert on shadow copy deletion and backup changes'],
        ['T1486', 'Data encrypted for impact', 'Mass rename and entropy alerts, decoy files, isolation']])}
''', kw=['attack stages', 'initial access', 'privilege escalation', 'exfiltration', 'encryption', 'T1133', 'T1567', 'T1490', 'T1486', 'KEV', 'MFA'])

K.lesson('backups', 'Backups that survive: 3-2-1-1-0, RPO and RTO', f'''
<h3>Grandmother&rsquo;s recipe book</h3>
<p>There is a recipe book in the family, handwritten, with stains. Everybody knows that one ought to copy it. So one son photographs it. The photographs are on his telephone. Now there are two, he thinks.</p>
<p>But if he deletes a photograph on the telephone by mistake, then it is gone from the cloud as well, because the two keep in step. If there is a fire in the kitchen, then the telephone is probably lying next to the book. And when he finally wants to bake the plum cake after three years, he notices that on page 14 his thumb is in the picture.</p>
<p>Each of the numbers in the rule stands for one of these mishaps.</p>
{run('backup321')}
<h3>Reading 3, 2, 1, 1, 0</h3>
<p>Three copies, since two like to break at the same time. Two kinds of storage, since the same model of disk has the same faults. One of them somewhere else, because of the kitchen. One that is asleep, that is, unplugged or cannot be changed by anybody, because of the mistakes that wander along and because of people who look for backups on purpose. And zero mistakes when trying it out, because of the thumb.</p>
<p>In the output the small shop has practically nothing. The school is good, it is lacking the sleeping copy and the test. And of all things these two decide, on that morning, whether one is lying in the first or in the fourth line of a newspaper article. The clinic has everything.</p>
<h3>Asleep</h3>
<p>What does &ldquo;cannot be changed&rdquo; mean? The storage is told, &ldquo;Keep this for 30 days, and do not let anybody delete it, not even me.&rdquo; Not even the chief administrator can take it back afterwards. This is called immutable. It feels strange, for otherwise we want to be able to undo everything. Here the strength lies in the fact that whoever has stolen all of the keys still cannot do anything.</p>
<p>The cheap version is a disk in a cupboard. No attacker in the world can reach a disk that is not plugged in. You only have to think of plugging it in once a week, and of taking it out again afterwards. The second part is forgotten more often.</p>
{run('rpo')}
<h3>Two questions to every department</h3>
<p>How much may be lost, and how long may it take? These two questions have ugly abbreviations. RPO is how far back you fall. RTO is how long you are standing still.</p>
<p>Look at the pay slips. They are backed up once a day, so in the worst case 24 hours are gone. The department had said that at most four are tolerable. FIX. Restoring them takes two hours, eight are allowed, good.</p>
<p>With the shared files it is the other way round. Losing one day is all right. But fetching everything back would take 32 hours, and only 24 are allowed. This is a surprise in almost every company. The backup is there, complete and healthy, and it is simply too large for the cable. You can calculate it beforehand: how much data, divided by how much per hour.</p>
{note('A backup that has never been restored is a hope, not a backup. Test restores every quarter, and time them, so your RTO is a measured number.', 'warn')}
''', kw=['3-2-1', '3-2-1-1-0', 'immutable backups', 'offline backups', 'air gap', 'RPO', 'RTO', 'restore test', 'backup console', 'separate credentials'])

K.lesson('detect', 'Detecting ransomware before it finishes', f'''
<h3>Somebody is turning round all the books</h3>
<p>Imagine a library. Every now and then somebody takes out a book, that is normal. Then one evening somebody walks along the shelf and turns round every single book, so that the spines face the wall. After the first three one could think it is a joke. After thirty one knows.</p>
<p>A program that locks files has the same problem. It has to touch every one. It can hide well beforehand, but at this moment it is fast, regular and loud.</p>
{run('renames')}
<h3>The third minute</h3>
<p>Three renamed files, two, four. This is an ordinary office. Then 180 in one minute, and the decoy among them. Nobody renames 180 files in a minute by hand.</p>
<p>Look at what comes after that: 950 in the fourth minute. It is getting faster. If the alert goes off in minute 3 and a person needs ten minutes to read it, then we are talking about many thousands of files. If the server isolates itself, then it is a few hundred. For this one rule almost everybody agrees that the machine may act without asking. If it was wrong, then somebody was cut off for ten minutes.</p>
{run('entropy')}
<h3>From words to noise</h3>
<p>Normal text contains a lot of E and hardly any Q, and after a Q there comes a U. Something encrypted has no such habits. Each character is as frequent as any other. This can be measured. In the example the text has 3.85 bits per character, and the version that looks encrypted 6.89. The highest possible value is 8.</p>
<p>One such file means nothing, photographs and archives look similar. But if on a server 400 files that had a value of 4 yesterday have a value of nearly 8 today, then there is only one explanation. It is not the value that raises the alarm but the jump.</p>
<h3>The sound just before</h3>
<p>There is a sign that comes a few minutes earlier still. Windows keeps small safety copies by itself, called shadow copies. Before the locking begins, somebody deletes all of them with a single command. Hardly anybody does this in everyday life. If you could only set up one alert tonight, then take this one.</p>
''', kw=['detection', 'mass renames', 'entropy', 'decoy files', 'canary files', 'shadow copies', 'EDR', 'automatic isolation'])

K.lesson('recover', 'Recovering: the restore order and the question of paying', f'''
<h3>Socks before shoes</h3>
<p>After the big power cut in a town one cannot switch everything on at the same time. First the power station, then the water, then the hospitals, then the traffic lights, and the ice-cream parlour last. Not because ice cream is unimportant, but because it needs water and light for its cooling.</p>
{run('order')}
<h3>Six steps</h3>
<p>The program works out the order from what needs what. At the top is AD, the company directory, since it needs nothing and everybody asks it. Then DNS, the telephone directory. Then the databases and the mail, and right at the end the shop.</p>
<p>In the emergency everybody calls you and wants their thing first. Sales wants the shop. The boss wants email. With this list on the wall you can say, &ldquo;The shop is number six. If I begin with it, then it will stand there and not know who anybody is.&rdquo; Nobody has to shout at anybody, it was agreed in the spring.</p>
{deep('Rebuilding identity first', '<p>Maersk’s 2017 recovery depended on one surviving domain controller. Today many teams keep an offline copy of Active Directory, or a documented forest recovery plan, so identity can be rebuilt first. Without it, nothing else can sign in.</p>')}
<h3>Before the first server</h3>
<p>And before you fetch anything back at all: are they still in the house? You know this from the washing machine in the chapter on incidents. Whoever restores a server while the stolen password still works is doing the work for the next attack. So first find the way in, close it, and exchange all the important keys. This costs a day during which nothing seems to happen, and everybody becomes nervous. Defend this day.</p>
<p>A second point is easily overlooked. If they were in the house for three weeks, then the backup from last week contains them as well. So you need copies that go back far enough, and you have to look at them before you use them.</p>
<h3>To pay or not</h3>
<p>This is not a question for technicians, and nobody should pretend that it is easy if there are patients waiting. But one should know the facts. The FBI advises against it. A key that works is not guaranteed, and often it is so slow that one uses the backups after all. Nobody can prove to you that the stolen copy has been deleted. In certain cases it is forbidden, if the recipient is on a sanctions list. And whoever has paid once is on another list.</p>
<p>Before all this take five minutes and look at the project No More Ransom. Police forces and security companies collect keys there that have been found for older programs. It is free, and sometimes yours is among them.</p>
''', kw=['recovery', 'restore order', 'dependencies', 'Active Directory first', 'krbtgt', 'paying ransom', 'OFAC', 'No More Ransom', 'decryptors', 'forest recovery'])

K.lesson('plan', 'A readiness checklist you can use', f'''
<h3>The card on the refrigerator</h3>
<p>On many refrigerators there is a card with the number of the doctor, the poison centre and the neighbour with the spare key. Nobody reads it. Its whole value lies in the fact that it is hanging there on the evening on which one&rsquo;s hands are shaking.</p>
{show('A quarterly readiness checklist', PLAN, {2: 'Missing MFA on remote access was the entry point at Colonial Pipeline.', 9: 'Shadow copy deletion is one of the loudest early warnings.', 11: 'The intruder should not be able to sign in to the backup console with stolen domain admin rights.', 13: 'Restore identity first, or nothing else can sign in.'}, 'text')}
<h3>A quarter of an hour, four times a year</h3>
<p>Line 2 is the case of Colonial Pipeline: is there any access from outside for which a password is enough? Not, &ldquo;In principle everywhere,&rdquo; but a list with names. Line 9 is the deleting of the safety copies. Line 11 asks a question at which most people hesitate: could somebody with the most powerful administrator account delete the backups? If the answer is yes, then you have one lock for two doors. And line 13 is the order from the last lesson.</p>
<p>Go through it with a pen, and only tick what somebody has seen with their own eyes since the last time. &ldquo;We have a backup&rdquo; does not get a tick. &ldquo;Meera got back the folder Invoices on Tuesday, it took 25 minutes&rdquo; gets one.</p>
''', kw=['readiness checklist', 'CISA', '#StopRansomware Guide', 'NIST IR 8374', 'MFA', 'patching', 'EDR', 'quarterly review'])

K.lesson('setup', 'Setting it up: practise backup and restore at home', f'''
<h3>Losing something on purpose</h3>
{setup('A safe ransomware readiness lab', [
    ['Lab machines', 'Two virtual machines in VirtualBox or Hyper-V on a host only network, never your real files.'],
    ['Backups', 'Use restic or Windows File History to back up a folder of sample files to a second virtual disk.'],
    ['Immutable copy', 'Try object lock in a free MinIO server in your lab, so a backup cannot be deleted for 7 days.'],
    ['Restore drill', 'Delete the sample folder, restore it, and time how long it takes. Record the result.'],
    ['Detection', 'Install Sysmon or osquery and watch file events while you rename 50 sample files with a script.'],
    ['Never', 'Do not download real ransomware samples. Rename and copy harmless files to practise detection.']])}
<p>It is a strange feeling to delete a folder on purpose. In your own small laboratory with sample files nothing can happen, and all the same one hesitates. This is precisely the hesitation that you want to have behind you when it matters.</p>
{lab('Write a one page readiness report for a made up 50 person company: which 3-2-1-1-0 items it has, its RPO and RTO for three systems, the restore order, and three fixes for next quarter.')}
<h3>Write down the first time</h3>
<p>Take a stopwatch for the first restore, and be honest. In most cases the copying itself takes three minutes, and before that you look for the password of the backup for twenty. So the twenty minutes are your result. Put the password in a sealed envelope and do it again. Now it takes four.</p>
''', kw=['setup', 'lab', 'restic', 'File History', 'MinIO', 'object lock', 'restore drill', 'Sysmon', 'osquery'])

K.lesson('teams', 'Red, Blue and Purple against ransomware', f'''
<h3>A visit to the backup</h3>
{teams('With written permission, tests the paths ransomware groups use to get in and gain admin rights, and checks whether backups can be reached from a normal admin account, without running any harmful software.',
       'Hardens remote access, watches EDR and decoy alerts, keeps and tests backups, and leads the recovery.',
       'Runs agreed, harmless simulations such as mass renames of test files, and measures how fast alerts fire and isolation happens.')}
<p>There is an exercise that needs no harmful program and at which many companies turn pale. Red is given an ordinary administrator account, in writing and with permission, and one task: &ldquo;Show us how far you get towards the backups. Do not touch anything, only take a picture of the door.&rdquo;</p>
<p>In one such exercise it took 50 minutes. The backup server was in the same directory as everything else. The account was allowed in. On the page with the settings there was a button, &ldquo;Delete all&rdquo;. Nobody pressed it. The photograph of this button was then shown in the management meeting, and the separate storage for which there had been no money for two years was ordered on the same afternoon.</p>
{detect('Early warnings of a ransomware attack', [
    ['VPN sign in without MFA from a new country', 'VPN and identity logs', 'Block, reset, enforce MFA'],
    ['New domain admin added', 'Directory audit log', 'Confirm with a change ticket, remove if unknown'],
    ['Shadow copies deleted', 'EDR, Windows event logs', 'Isolate the device at once'],
    ['Large upload to unknown cloud storage', 'Proxy or firewall logs', 'Block, investigate the account'],
    ['Decoy file changed or mass renames', 'File server audit, EDR', 'Isolate server, start the playbook']])}
''', kw=['red team', 'blue team', 'purple team', 'simulation', 'early warnings'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Back up your own files, keep one copy disconnected, report strange messages.</p>',
    '<p>3-2-1-1-0, RPO and RTO, attack stages, detection signals, restore order.</p>',
    '<p>Immutable backups, isolated backup consoles, EDR rules, tabletop exercises, tested recovery plans.</p>',
    '<p>Enterprise recovery leadership, identity forest recovery, crisis decisions, insurer and law enforcement liaison.</p>')}
{grow('Explain the 3-2-1-1-0 rule.', 'Run a timed restore drill.', 'Lead a ransomware recovery programme.')}
<h3>Will it fit through the cable</h3>
<p>A company has 12 terabytes of data. Its backup lies with a provider on the internet, and the line manages 200 megabits per second. How long does it take to get everything back?</p>
<p>12 terabytes are 12,000,000 megabytes. 200 megabits are 25 megabytes per second. So 480,000 seconds.</p>
{f"{12_000_000/25:,.0f} seconds are {12_000_000/25/3600:.0f} hours, or {12_000_000/25/86400:.1f} days"}
<p>Five and a half days in which the line does nothing else, and nobody can use the internet for anything. On paper this company had a perfect backup. The solution is not expensive: an additional disk in the building next door, unplugged, with the two terabytes that are needed first. From there it takes an evening. But one has to have done this calculation before, and it takes two minutes.</p>
<h3>A second example: the weekly newspaper of Klaksvík</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Klaksvík is a town on the Faroe Islands, between two mountains, and it rains there on most days of the year. There is a small weekly newspaper with five people. It comes out on Friday. The editor in charge is called Rannvá Joensen, and she likes to tell the story of the week in which the stream came through the wall.</p>
<p>It was a Tuesday in November. During the night a meadow above the town had started to slide, and in the morning there was water up to the knees in the cellar. In the cellar there were the computer with the archive, the printer for the plates, and a disk with the backup. The disk was in a very good metal box. The box stood next to the computer.</p>
<p>&ldquo;We had been so proud of this box,&rdquo; says Rannvá.</p>
<p>What saved them was something that nobody had thought of as a backup. Old Jákup, who had set the type until 1994, took a copy of the finished pages home with him every Friday, on a stick, to read them again in peace and to get annoyed about mistakes. In a biscuit tin there were 160 sticks. The most recent one was from last Friday.</p>
<p>So they had the last issue, and with it the layout, the headlines, the advertisements that run every week. What was missing were four days. &ldquo;That was how we found out how much we can bear to lose,&rdquo; she says. Four days was not nice, but it was all right. Four months would have been the end.</p>
<p>Then everybody wanted something at the same time. The advertising man wanted his list of customers. The reporter wanted her photographs. Rannvá wrote on the back of a poster what needs what. First electricity. Then one computer. Then Jákup&rsquo;s stick with the layout. Then the texts. The photographs last, since a newspaper can appear without photographs, and one without a front page cannot. The paper appeared on Friday, with four pages instead of sixteen, and on the front there was a picture of the cellar after all.</p>
<p>Today there are three places. The computer, a disk upstairs, and Jákup&rsquo;s tin, which is now an official part of the plan. On the stick he pulls out the small switch at the side, then nothing can be written on it any more. Once a year, on a Tuesday in November, Rannvá sends everybody home from their desks after breakfast and says, &ldquo;Cellar is full.&rdquo; Then they have to make one page with what is in the tin. The first time it took until ten in the evening, because nobody could remember the password for the layout program. Now it is stuck to the inside of the lid, in an envelope.</p>
<p>A friend asked her once whether it was not exaggerated, a flood like that comes only every hundred years. &ldquo;I do not practise for the flood,&rdquo; said Rannvá. &ldquo;I practise for the Tuesday.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have a backup, so ransomware cannot do anything to us.&rdquo; There are three objections, and you now know all of them. Can the backup be reached with the same keys as everything else? Has anybody ever tried to get something back from it? And what if they do not want to lock your files at all but only to publish them? Against the last one no backup helps. Against that it only helps to notice them before they have carried anything out, and not to keep data that you no longer need.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your own things with the numbers 3, 2, 1, 1, 0. Take only one thing, the photographs of the last ten years, for example. How many copies are there? Do they all depend on the same account? Is there one that nobody could delete who has your password?</p>
<p>With most people there is precisely one missing, the one that is asleep. A small external disk, one evening of copying, and then into a drawer, best of all with somebody else. Write the date on it with a felt pen. And in a year, on a Tuesday in November, take it out again.</p>
<p>You have now finished the section on detecting and responding. In the next one the walls disappear. The computers no longer belong to you and are somewhere else, and nevertheless you are responsible for them.</p>
{recap([
    '<b>Why</b>: ransomware can stop a whole organisation. Colonial Pipeline 2021, AIIMS 2022, Maersk 2017. Double extortion steals data too.',
    '<b>Stages</b>: get in, gain control, find backups, steal data, encrypt. Stop it early. T1133, T1567, T1490, T1486.',
    '<b>Backups</b>: 3-2-1-1-0, one offline or immutable copy, separate backup accounts, RPO and RTO, tested restores.',
    '<b>Detect</b>: mass renames, high entropy, decoy files, shadow copy deletion, automatic isolation.',
    '<b>Recover</b>: remove the intruder first, restore identity then DNS then data then apps. Avoid paying, check No More Ransom.',
    '<b>Plan</b>: a short quarterly checklist based on the #StopRansomware Guide and NIST IR 8374.'],
    'Section 6: cloud, container and device defence.')}
{files('Two tasks: a 3-2-1-1-0 checker and a restore order planner.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does ransomware do?', ['Speeds up computers', 'Encrypts files and demands money for the key', 'Backs up data', 'Blocks spam'], 1, 'Locks files.', 'Many groups also steal data first.')
K.quiz('e', 'What is double extortion?', ['Asking twice', 'Encrypting data and also threatening to publish a stolen copy', 'Two ransom notes', 'Two attackers'], 1, 'Encrypt plus leak.', 'Backups alone do not solve the leak.')
K.quiz('e', 'In 3-2-1, how many copies should be off site?', ['0', '1', '2', '3'], 1, 'One.', 'Plus one offline or immutable in 3-2-1-1-0.')
K.quiz('e', 'What is an immutable backup?', ['A slow backup', 'A copy that cannot be changed or deleted for a set time', 'A printed copy', 'A copy on the same server'], 1, 'Locked.', 'Even stolen admin rights cannot delete it.')
K.quiz('m', 'What is RPO?', ['How long you can be down', 'How much data you can afford to lose', 'A type of malware', 'A firewall'], 1, 'Data loss.', 'Set by backup frequency.')
K.quiz('m', 'What is RTO?', ['How long you can afford to be down', 'How much data you lose', 'A backup format', 'A log'], 0, 'Downtime.', 'Measure it with restore drills.')
K.quiz('m', 'How did attackers get into Colonial Pipeline in 2021?', ['A USB stick', 'A VPN account without MFA', 'A QR code', 'A printer'], 1, 'No MFA.', 'MFA on remote access is a top control.')
K.quiz('m', 'Why is deleting shadow copies a warning sign?', ['It saves space', 'Ransomware often removes them so files cannot be restored', 'It is a normal update', 'It speeds up the disk'], 1, 'T1490.', 'Alert and isolate at once.')
K.quiz('m', 'Why does encrypted data have high entropy?', ['It is bigger', 'It looks random, using all byte values evenly', 'It is compressed text', 'It has more words'], 1, 'Randomness.', 'Close to 8 bits per byte for large files.')
K.quiz('h', 'What should be restored first after a domain wide attack?', ['The web shop', 'Identity, such as Active Directory', 'Printers', 'Email newsletters'], 1, 'Identity.', 'Nothing else can sign in without it.')
K.quiz('h', 'What saved Maersk’s recovery after NotPetya?', ['Paying the ransom', 'One domain controller in Ghana that was offline during a power cut', 'A cloud backup', 'A decryptor'], 1, 'Offline by luck.', 'Plan for it instead of relying on luck.')
K.quiz('h', 'Why should the backup console use separate accounts with MFA?', ['It is cheaper', 'So stolen domain admin rights cannot reach and delete backups', 'For speed', 'Law requires it'], 1, 'Separation.', 'Attackers hunt for backups before encrypting.')
K.quiz('x', 'Why can paying a ransom create legal risk in the US?', ['It is always legal', 'Paying sanctioned groups can break sanctions rules, as OFAC warned in 2021', 'Banks forbid bitcoin', 'Insurance bans it'], 1, 'Sanctions.', 'Legal must be involved in any payment discussion.')
K.quiz('x', 'What does the No More Ransom project offer?', ['Insurance', 'Free decryption tools for many ransomware families', 'Backups', 'Lawyers'], 1, 'Free decryptors.', 'Check it before anything else.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In the 3-2-1 rule, how many copies of the data should exist in total?', '3', 'The first number.', ['3 copies.', '2 kinds of storage, 1 off site.', eq('3')], check=3)
K.calc('e', 'Backups run every 24 hours. Ransomware hits 23 hours after the last one. How many hours of changes are lost?', '23', 'Time since the last backup.', ['Last backup: 23 hours ago.', 'Everything after it is lost.', eq('23 hours')], check=23)
K.calc('e', 'Eight servers. Isolation happened after 2 were encrypted. How many were saved?', '6', '8 &minus; 2.', ['Total: 8.', 'Encrypted: 2.', eq('6 saved')], check=6)
K.calc('m', 'Restoring 6 TB at 0.25 TB per hour takes how many hours?', '24', '6 / 0.25.', ['6 / 0.25.', '= 24.', eq('24 hours')], check=24)
K.calc('m', '900 files are renamed in one minute. How many per second?', '15', '900 / 60.', ['One minute = 60 seconds.', '900 / 60.', eq('15 per second')], check=15)
K.calc('m', 'The RPO target is 4 hours. At least how many backups per day are needed?', '6', '24 / 4.', ['A day has 24 hours.', '24 / 4.', eq('6 backups')], check=6)
K.calc('h', 'Colonial Pipeline paid 75 bitcoin and 63.7 were seized back. What percent was recovered, to one decimal place?', '84.9', '63.7 / 75 &times; 100.', ['63.7 / 75 &asymp; 0.8493.', '&times; 100, round.', eq('84.9%')], check=84.9)
K.calc('h', 'Downtime costs 20,000 per hour. Readiness cut recovery from 5 days to 1 day. How much was saved?', '1920000', '(120 &minus; 24) &times; 20,000.', ['5 days = 120 h, 1 day = 24 h.', 'Saved 96 h &times; 20,000.', eq('1,920,000')], check=1920000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rule32110', 'e', 'A 3-2-1-1-0 checker',
         '<p>Write <code>missing(copies, media, offsite, offline, errors)</code> that returns a list of the rules not met, using these labels in this order: <code>"3 copies"</code>, <code>"2 media"</code>, <code>"1 offsite"</code>, <code>"1 offline"</code>, <code>"0 errors"</code>.</p>',
         '''
def missing(copies, media, offsite, offline, errors):
    # your code here
    pass
''', [('missing(3, 2, 1, 1, 0)', []), ('missing(2, 1, 0, 0, 3)', ['3 copies', '2 media', '1 offsite', '1 offline', '0 errors']), ('missing(3, 2, 1, 0, 0)', ['1 offline'])],
         '''
def missing(copies, media, offsite, offline, errors):
    out = []
    if copies < 3: out.append("3 copies")
    if media < 2: out.append("2 media")
    if offsite < 1: out.append("1 offsite")
    if offline < 1: out.append("1 offline")
    if errors != 0: out.append("0 errors")
    return out
''', 'One if statement per rule, in order.', '<p>A quick check like this belongs in every quarterly review.</p>')
K.assign('restoreorder', 'm', 'A restore order planner',
         '<p>Write <code>plan(needs)</code>, where needs maps each service to the list of services it depends on. Return a list in which every service comes after everything it needs. When several are ready at once, take them in alphabetical order. Return <code>None</code> if the dependencies form a loop.</p>',
         '''
def plan(needs):
    # your code here
    pass
''', [('plan({"app": ["db"], "db": ["ad"], "ad": []})', ['ad', 'db', 'app']), ('plan({"b": [], "a": []})', ['a', 'b']), ('plan({"x": ["y"], "y": ["x"]})', None)],
         '''
def plan(needs):
    done = []
    while len(done) < len(needs):
        ready = sorted(s for s, d in needs.items() if s not in done and all(x in done for x in d))
        if not ready:
            return None
        done.append(ready[0])
    return done
''', 'Repeatedly pick the alphabetically first service whose needs are all done. If none is ready, there is a loop.', '<p>This is a topological sort, and it is exactly how recovery plans are ordered.</p>')

K.must('Why', 'Ransomware encrypts and often steals data (double extortion). Colonial Pipeline 2021, AIIMS 2022, Maersk 2017.')
K.must('Stages', 'Get in, gain control, find backups, steal data, encrypt. Stop it early with MFA, patching, tiering. T1133, T1567, T1490, T1486.')
K.must('Backups', '3-2-1-1-0 with an offline or immutable copy, separate backup accounts with MFA, RPO and RTO, quarterly restore tests.')
K.must('Detect', 'Mass renames, high entropy, decoy files, shadow copy deletion, automatic isolation by EDR.')
K.must('Recover', 'Remove the intruder first, restore identity then DNS then data then apps, reset privileged passwords. Avoid paying, check No More Ransom, involve legal.')

T = K.topic(
    slug='eh-ransom', topic='eh-ransom', step=(2, 'Responding', 'eh-s2', 'Handling incidents from first alert to lessons learned: response playbooks, phishing and ransomware.', 'Security operations'),
    title='Ransomware readiness: prevention, backups, early detection and recovery', short='Ransomware readiness', badge='2.3', minutes=80,
    lead='How defenders prepare for ransomware: the stages of an attack and where to stop it, 3-2-1-1-0 backups with RPO and RTO, detecting mass encryption early, recovering in the right order, and a quarterly readiness checklist.',
    desc='ransomware, double extortion, Colonial Pipeline, AIIMS, Maersk NotPetya, 3-2-1-1-0, immutable backups, RPO, RTO, mass renames, entropy, decoy files, shadow copies, T1486, T1490, restore order, No More Ransom, OFAC, #StopRansomware, NIST IR 8374',
    summary='Why readiness matters, attack stages, backups, detection, recovery and paying, a readiness checklist, a home lab and team roles.',
    keywords=['ransomware', 'backups', '3-2-1', 'RPO', 'RTO', 'recovery'],
    recap='<p>Use MFA and patch fast, separate admin and backup accounts, keep offline or immutable backups and test them, detect mass encryption early, and restore identity first.</p>',
    added='2026-12-02')
