# Foundations 1.3: the frameworks defenders use. Checked against the MITRE ATT&CK Enterprise tactics page
# (attack.mitre.org/tactics/enterprise, 15 tactics, content v20.1, read 2 December 2026), MITRE's October 2025
# release notes (v18: detection strategies and analytics replace technique detections), MITRE D3FEND 1.0 (tactics
# Model, Harden, Detect, Isolate, Deceive, Evict, Restore), Lockheed Martin's Intelligence Driven Computer Network
# Defense paper (Hutchins, Cloppert and Amin, 2011), David Bianco's Pyramid of Pain (2013), the Diamond Model of
# Intrusion Analysis (Caltagirone, Pendergast and Betz, 2013), NIST Cybersecurity Framework 2.0 (26 February 2024)
# and CIS Critical Security Controls v8.1 (June 2024, 18 controls, IG1 with 56 safeguards).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-frameworks')
K = Kit()

K.code('coverage', r'''
# Detection coverage per ATT&CK tactic: 2 = detect or block, 1 = logged only, 0 = blind (made up numbers)
TACTICS = ["Reconnaissance", "Resource Development", "Initial Access", "Execution", "Persistence",
           "Privilege Escalation", "Stealth", "Defense Impairment", "Credential Access", "Discovery",
           "Lateral Movement", "Collection", "Command and Control", "Exfiltration", "Impact"]
ours = {"Initial Access": 2, "Execution": 2, "Persistence": 2, "Privilege Escalation": 2,
        "Credential Access": 2, "Discovery": 1, "Lateral Movement": 1, "Command and Control": 2,
        "Exfiltration": 1, "Impact": 2, "Defense Impairment": 2}

good = [t for t in TACTICS if ours.get(t, 0) == 2]
logged = [t for t in TACTICS if ours.get(t, 0) == 1]
blind = [t for t in TACTICS if ours.get(t, 0) == 0]
print(f"detect or block: {len(good)}/15 = {len(good) / 15:.0%}")
print("logged only    :", ", ".join(logged))
print("blind          :", ", ".join(blind))
''')

K.code('pyramid', r'''
# Place an indicator on the Pyramid of Pain: the higher it is, the more it hurts an attacker when you block it
import re, ipaddress

def level(ind):
    if re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{40}|[0-9a-fA-F]{64}", ind):
        return 1, "hash value (trivial for the attacker to change)"
    try:
        ipaddress.ip_address(ind)
        return 2, "IP address (easy to change)"
    except ValueError:
        pass
    if re.fullmatch(r"([a-z0-9-]+\.)+[a-z]{2,}", ind.lower()):
        return 3, "domain name (simple to change)"
    if ind.startswith(("registry:", "file:", "useragent:")):
        return 4, "network or host artefact (annoying to change)"
    if ind.startswith("tool:"):
        return 5, "tool (challenging to replace)"
    return 6, "behaviour, a TTP (tough: they must change how they work)"

for ind in ["44d88612fea8a8f36de82e1278abb02f", "203.0.113.50", "login-update.example",
            "useragent:Mozilla/4.0 (compatible)", "tool:remote admin kit", "sign in, then new mail forwarding rule"]:
    n, what = level(ind)
    print(f"level {n}  {what:55s} {ind}")
''')

K.code('csf', r'''
# A simple NIST CSF 2.0 self check: score each function from 0 (none) to 4 (optimised)
scores = {"Govern": 2, "Identify": 3, "Protect": 3, "Detect": 1, "Respond": 2, "Recover": 1}

for fn, s in scores.items():
    print(f"{fn:9s} {'#' * s}{'.' * (4 - s)}  {s}/4")
weakest = min(scores, key=scores.get)
print("average:", round(sum(scores.values()) / len(scores), 2))
print("start with:", [f for f, s in scores.items() if s == scores[weakest]])
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why defenders use frameworks', f'''
<h3>Two doctors and one word</h3>
<p>In the evening a doctor rings up a colleague in another town. &ldquo;Fracture of the left radius, not displaced.&rdquo; Four words, and the colleague knows what is to be done. If instead she had said, &ldquo;She fell and her arm is a bit funny,&rdquo; then a long conversation would have followed.</p>
<p>People who defend computers had this problem for a long time. After an attack one of them wrote, &ldquo;Somehow they got in, looked around, and then did something with the files.&rdquo; Somebody else in another company had experienced precisely the same thing and wrote it down completely differently. Nobody noticed that it was the same group.</p>
<p>A framework is the common language. Somebody has sat down, given each thing a name and put it on a map. Instead of &ldquo;somehow got in&rdquo; one now says &ldquo;initial access through phishing&rdquo;, and in Tokyo as well as in Lima people know what is meant.</p>
{table(['Framework', 'Made by', 'Answers the question'], [
    ['MITRE ATT&amp;CK', 'MITRE, since 2013 (public 2015)', 'What do real attackers do, step by step?'],
    ['MITRE D3FEND', 'MITRE, with NSA funding, 2021', 'Which defensive techniques counter which attacker behaviours?'],
    ['Cyber Kill Chain', 'Lockheed Martin, 2011', 'At which stage can we break an intrusion?'],
    ['Pyramid of Pain', 'David Bianco, 2013', 'Which indicators hurt the attacker most when we block them?'],
    ['Diamond Model', 'Caltagirone, Pendergast and Betz, 2013', 'How do the attacker, their tools, their infrastructure and the victim connect?'],
    ['NIST CSF 2.0', 'NIST, February 2024', 'What should our whole security programme cover?'],
    ['CIS Controls v8.1', 'Center for Internet Security, 2024', 'What should we do first, with limited time and money?']])}
<h3>Seven maps of the same town</h3>
<p>That is a lot at once. But you know this from a town. There is a map for the bus, one for walkers, one for the water pipes. It is the same town, and nobody would ask which map is the right one. You ask, &ldquo;What do I want to do?&rdquo;</p>
<p>If you want to know what attackers do, take ATT&CK. If you want to know what you can do against it, D3FEND. If you want to explain it to your boss, the Kill Chain. If you want to know which trace is worth following, the Pyramid. If you want to look at the whole company, NIST CSF. And if you have three people, no money, and want to know what you should do on Monday, the CIS Controls.</p>
''', kw=['framework', 'MITRE ATT&CK', 'D3FEND', 'Cyber Kill Chain', 'Pyramid of Pain', 'Diamond Model', 'NIST CSF', 'CIS Controls'])

K.lesson('attck', 'MITRE ATT&CK: the 15 tactics', f'''
<h3>The burglar&rsquo;s day, hour by hour</h3>
<p>The police in a town look at 500 burglaries. They notice that they always go through similar stages. Somebody looks at the house. Somebody gets hold of a ladder. They get in. They look for the bedroom. They look for the jewellery. They put it into a bag. They carry it out. How they do each of these things is different, through the window or the cellar. The stages are nearly always the same.</p>
<p>ATT&CK is this collection for computers. MITRE, an organisation that works for the common good, has been gathering what was seen in real incidents since 2013. The stages are called tactics. A tactic is a goal, a &ldquo;what for&rdquo;. The ways of reaching it are called techniques, a &ldquo;how&rdquo;. Each has a number. T1078 means &ldquo;uses real accounts&rdquo;, for example with a stolen password.</p>
{table(['ID', 'Tactic', 'The attacker’s goal in plain words', 'A key defence'], [
    ['TA0043', 'Reconnaissance', 'Learn about the target', 'Limit what you publish, watch for lookalike domains'],
    ['TA0042', 'Resource Development', 'Set up accounts, servers and tools', 'Brand and domain monitoring, threat intelligence'],
    ['TA0001', 'Initial Access', 'Get a first foothold', 'MFA, patching, email filtering'],
    ['TA0002', 'Execution', 'Run their code', 'Application allow lists, EDR'],
    ['TA0003', 'Persistence', 'Stay in after a reboot or password change', 'Watch new services, scheduled tasks, accounts'],
    ['TA0004', 'Privilege Escalation', 'Get admin rights', 'Least privilege, patching, privileged access management'],
    ['TA0005', 'Stealth', 'Blend in and hide', 'Behaviour based detection, integrity monitoring'],
    ['TA0112', 'Defense Impairment', 'Switch off or damage defences', 'Tamper protection, alert when logs or tools stop'],
    ['TA0006', 'Credential Access', 'Steal passwords and tokens', 'MFA, credential guard, phishing resistant sign in'],
    ['TA0007', 'Discovery', 'Learn the inside of the network', 'Detect unusual queries and scans from inside'],
    ['TA0008', 'Lateral Movement', 'Move to other machines', 'Segmentation, admin tiering, monitoring remote logins'],
    ['TA0009', 'Collection', 'Gather the data they want', 'Data loss prevention, access auditing'],
    ['TA0011', 'Command and Control', 'Talk to their own servers', 'Egress filtering, DNS and proxy monitoring'],
    ['TA0010', 'Exfiltration', 'Take data out', 'Egress limits, alerts on large uploads'],
    ['TA0040', 'Impact', 'Encrypt, wipe or disrupt', 'Offline backups, tested recovery']])}
<h3>Reading the fifteen lines</h3>
<p>Do not learn them by heart. Read them once as a story, from the top down. Look around, prepare, get in, do something, stay, get more rights, hide, switch off the alarm, collect passwords, look around inside, go into the next room, pack, talk to home, carry out, and possibly break everything.</p>
<p>There used to be 14. Then one was divided up, because two different things had been in it. To hide, that is, not to be noticed, is now called Stealth. To cut the wire of the alarm is Defense Impairment. For you as a defender these are two completely different tasks. Against the first you need good eyes. Against the second you need an alarm which reports when it has gone quiet.</p>
<p>In the last column there is a defence for each line. You will meet all of these again.</p>
{viz('ehattck')}
<h3>Colouring in your own map</h3>
<p>In the animation the company has a second step when logging in, updates, a program on each computer that watches, and a central place for the logs. Step by step the columns take on colour. In the end 9 of 15 are green, 4 yellow, 2 grey. Grey are the first two: looking around and preparing. This all happens outside, before anybody has even knocked. Hardly anyone sees it.</p>
<p>Now choose only the first two, second step and updates. The front door is strong. But behind it nearly everything is grey. If somebody gets in nevertheless, they can move about without anyone noticing. Many small companies look precisely like this.</p>
{run('coverage')}
<p>The program does the same with a different company. 8 of 15, 53 percent. And it lists what is grey and what is only logged. The percentage is nice for a slide. The two lists are for Monday.</p>
{note('Do not chase 100 percent coverage of every technique. Start with the techniques that the attackers who target your sector use most, which threat intelligence reports list.', 'tip')}
''', kw=['MITRE ATT&CK', 'tactic', 'technique', 'sub technique', 'T1078', 'Stealth', 'Defense Impairment', 'TA0112', 'TA0005', 'detection strategy', 'coverage map', 'Enterprise matrix'])

K.lesson('d3fend', 'MITRE D3FEND: the defender’s matrix', f'''
<h3>The other half of the book</h3>
<p>Imagine a book with all the illnesses in it but no treatments. One would know precisely what one is suffering from. ATT&CK was a little like this. In 2021 MITRE wrote the second half, with money from the American NSA. For each behaviour there are the defences that help against it.</p>
{table(['D3FEND tactic', 'Meaning', 'Example'], [
    ['Model', 'Know your assets, users and data', 'Asset inventory, network map'],
    ['Harden', 'Make attacks harder before they happen', 'MFA, patching, secure configuration'],
    ['Detect', 'Notice attacks as they happen', 'Log analysis, EDR, network monitoring'],
    ['Isolate', 'Limit how far an attack can spread', 'Network segmentation, sandboxing'],
    ['Deceive', 'Mislead attackers with decoys', 'Honeypots, canary tokens'],
    ['Evict', 'Remove the attacker', 'Lock accounts, end sessions, remove malware'],
    ['Restore', 'Bring systems back safely', 'Restore from backup, rebuild from a clean image']])}
<h3>Seven things that one can do</h3>
<p>You can sort every defence that you will ever buy or build into one of these seven drawers. Try it with your flat. You have a list of what is in it, for the insurance: Model. A good lock: Harden. A camera: Detect. A safe within the flat, so that somebody who gets in still does not have everything: Isolate. A light with a timer, which makes it look as if somebody were at home: Deceive. Getting the person out and changing the lock: Evict. The insurance pays, and you buy a new television: Restore.</p>
<p>You notice that most people have two of the seven, a lock and an insurance. With companies it is the same. They have a lot of Harden, a little Detect, and in the drawer &ldquo;Evict&rdquo; there is nothing at all. This only becomes noticeable on the day on which one needs it.</p>
{attck([
    ['Initial Access: phishing (T1566)', 'Harden: email filtering and link rewriting. Detect: user reports and sandbox verdicts.'],
    ['Credential Access: brute force (T1110)', 'Harden: MFA and lockout. Detect: many failures then a success.'],
    ['Lateral Movement: remote services (T1021)', 'Isolate: segmentation. Detect: admin logins from unusual machines.'],
    ['Impact: data encrypted (T1486)', 'Restore: offline backups. Detect: many files renamed in minutes.']])}
<h3>How to read such a table</h3>
<p>At the end of many chapters there is one like this. On the left there is what somebody does, with its number. On the right what helps. Read the last line. &ldquo;Data encrypted.&rdquo; There, a stronger door is of no use any longer. What helps is a copy that lies somewhere else. For each line on the left, there should be at least two things on the right with you, from two different drawers. If the first fails, the second is still there.</p>
''', kw=['D3FEND', 'Model', 'Harden', 'Detect', 'Isolate', 'Deceive', 'Evict', 'Restore', 'defensive technique', 'NSA'])

K.lesson('killchain', 'The Cyber Kill Chain and the Diamond Model', f'''
<h3>The chain of the domino stones</h3>
<p>Seven domino stones stand in a row. If you take one of them out, no matter which one, then the last one remains standing. You do not have to hold on to all seven.</p>
<p>In 2011 three people at Lockheed Martin described attacks in this manner. Seven links in a chain, and if one breaks, then the whole thing is over. This was a new way of thinking. Before that people used to say, &ldquo;The attacker has to be right only once, the defender always.&rdquo; The chain turns it round. The attacker has to succeed seven times in a row, and you only have to break one link.</p>
{table(['Kill chain link', 'What happens', 'A chance to break it'], [
    ['Reconnaissance', 'The attacker researches the target', 'Publish less, watch for lookalike domains'],
    ['Weaponisation', 'They prepare a harmful file or link', 'Threat intelligence on new campaigns'],
    ['Delivery', 'It reaches the victim, often by email', 'Email filtering, web filtering'],
    ['Exploitation', 'A weakness is triggered', 'Patching, exploit protection'],
    ['Installation', 'Something is installed to stay', 'Application allow lists, EDR'],
    ['Command and control', 'The installed program calls home', 'Egress filtering, DNS monitoring'],
    ['Actions on objectives', 'Data stolen, files encrypted', 'Data loss prevention, backups']])}
<h3>Playing it through with one email</h3>
<p>An employee gets an email with a false invoice attached. If the filter catches it, then it ends at link three. It gets through, but the program with which it is opened is up to date: end at link four. It is out of date, but on this computer only known programs may start: end at five. Even this does not hold, but the thing cannot reach its home, because the firewall lets only known connections out: end at six.</p>
<p>Four chances, and none of them has to be perfect. If each catches only 70 percent, then 30 percent get through the first, 9 through the second, 2.7 through the third and 0.8 through the fourth. Of 1,000 attempts, 8. Four mediocre nets are better than one good one with 95 percent, through which 50 would get.</p>
{versus('Kill Chain or ATT&CK', ['', 'Cyber Kill Chain', 'MITRE ATT&amp;CK'], [
    ['Detail', '7 links', '15 tactics, hundreds of techniques'],
    ['Best for', 'Explaining an attack simply', 'Detailed detection and coverage work'],
    ['Inside the network', 'Little detail after installation', 'Rich detail on discovery and lateral movement'],
    ['Updated', 'Fixed since 2011', 'Updated twice a year']],
    'Use the kill chain to explain, and ATT&amp;CK to engineer defences.')}
<h3>The diamond</h3>
<p>The second model in the title has a different question. For each incident it knows four corners: who, with what, from where, against whom. If you find an address in one incident, &ldquo;from where&rdquo;, and the same one appears in a second one at another company, then the two diamonds are touching at one corner. Perhaps it is the same &ldquo;who&rdquo;. In this way people whose profession this is link cases with each other, just as the police do with a tyre track.</p>
''', kw=['Cyber Kill Chain', 'Lockheed Martin', 'weaponisation', 'delivery', 'actions on objectives', 'Diamond Model', 'adversary', 'capability', 'infrastructure', 'victim'])

K.lesson('pyramid', 'The Pyramid of Pain: block what hurts', f'''
<h3>The shoplifter with the red cap</h3>
<p>A shop has a photo of a thief on the wall, with a red cap. The next day he comes with a blue one. The photo was worthless. Then they write down the number plate of his car. He comes with a different one, that takes him an hour. Then somebody notices how he works. He always goes to the till with a large bag and buys a single chewing gum. If the staff look out for this, he can change caps as much as he wants. He would have to learn his trade anew.</p>
<p>In 2013 David Bianco drew this as a pyramid. At the bottom there are traces that the other side changes in a second. At the top there is what they can hardly change. He called it the Pyramid of Pain, and what is meant is the pain of the attacker.</p>
{table(['Level', 'Indicator', 'Pain for the attacker when blocked'], [
    ['1 (bottom)', 'Hash values', 'Trivial'],
    ['2', 'IP addresses', 'Easy'],
    ['3', 'Domain names', 'Simple'],
    ['4', 'Network and host artefacts', 'Annoying'],
    ['5', 'Tools', 'Challenging'],
    ['6 (top)', 'Tactics, techniques and procedures (TTPs)', 'Tough']])}
<h3>From the bottom to the top</h3>
<p>A hash is the fingerprint of a file. If one single letter in the file changes, then it is a completely different one. The other side does this automatically, a new one for each victim. A list with a million hashes only ever catches yesterday.</p>
<p>An address is changed in a few minutes. A domain costs a few dollars and a little waiting. A particular odd way in which a program introduces itself is annoying to change. A tool that somebody has used for years, that hurts. And at the top there are habits. &ldquo;Logs in, and two minutes later sets up a rule that forwards all the emails.&rdquo;</p>
{run('pyramid')}
<p>The program sorts six traces by it. Imagine you had one afternoon. With the lowest one you block one file. With the top one you write a rule that catches everybody who does it like this, also those whom nobody knows yet.</p>
{scene('Around you', '<p>A shop that bans one shoplifter by photo stops one person. A shop that trains staff to notice the behaviour of hiding items in a bag stops every shoplifter who works that way. Hashes and IP addresses are the photos. TTPs are the behaviour.</p>')}
<h3>So throw away the bottom?</h3>
<p>No. Lists with hashes and addresses cost nothing and work by themselves. They catch the lazy ones, and these are many. Only do not spend your best people&rsquo;s time on them. The machine does the bottom, people do the top.</p>
''', kw=['Pyramid of Pain', 'David Bianco', 'indicator of compromise', 'IOC', 'hash', 'IP address', 'domain', 'artefact', 'tool', 'TTP', 'behaviour detection'])

K.lesson('nist', 'NIST CSF 2.0 and the CIS Controls', f'''
<h3>The health check and the list on the fridge</h3>
<p>There are two ways of dealing with your health. Once a year you go for a check. Heart, blood, teeth, movement, sleep, how is everything as a whole? Then there is the list on the fridge: drink water, go for a walk, brush your teeth. One is for the overview, the other for today.</p>
<p>The NIST Cybersecurity Framework is the check. Version 2.0 appeared on 26 February 2024 and has six areas.</p>
{table(['NIST CSF 2.0 function', 'Question it answers'], [
    ['Govern', 'Who decides, what is our strategy and appetite for risk?'],
    ['Identify', 'What do we have and what could go wrong?'],
    ['Protect', 'How do we prevent it?'],
    ['Detect', 'How will we know it is happening?'],
    ['Respond', 'What do we do when it happens?'],
    ['Recover', 'How do we get back to normal and learn?']])}
<p>The first was newly added, Govern, and it has a reason. In many companies everything was there, tools and people, but nobody could say who decides. How much risk do we want to take? Who may switch off the shop if there is a suspicion? If the answer is given only on the day itself, it costs hours.</p>
{run('csf')}
<p>Here a company has given itself marks from 0 to 4. The average is 2.0, and this says nearly nothing. It becomes interesting further down: Detect 1, Recover 1. They have good locks, but they would not notice if somebody was in, and they would not know how to get back up again. This is precisely the profile of the companies that you read about in the newspaper. So these two first, and not the 3 to a 4, although the latter would be easier.</p>
{table(['First CIS Controls', 'Why they come first'], [
    ['1 Inventory of enterprise assets', 'You cannot protect devices you do not know about'],
    ['2 Inventory of software assets', 'Unknown software is unpatched software'],
    ['3 Data protection', 'Know where sensitive data lives'],
    ['4 Secure configuration', 'Defaults are often unsafe'],
    ['5 Account management', 'Remove old accounts, control admin accounts'],
    ['6 Access control management', 'MFA and least privilege']])}
<h3>The list on the fridge</h3>
<p>The CIS Controls, version 8.1, are 18 points in an order that makes sense. Of the many small steps under them, 56 are marked as the minimum for everybody.</p>
<p>Nobody is pleased when they see number 1. &ldquo;Make a list of all your devices.&rdquo; How boring. But think of it. In a company with 200 computers the program that installs updates runs on 187. Everybody is content, 100 percent of the 187 are up to date. The other 13 are not on any list. One of them stands in the storeroom, still runs, and has not had an update for four years. One cannot protect what one does not know about.</p>
''', kw=['NIST CSF 2.0', 'Govern', 'Identify', 'Protect', 'Detect', 'Respond', 'Recover', 'CIS Controls v8.1', 'Implementation Group 1', 'IG1', 'cyber hygiene', 'inventory'])

K.lesson('use', 'Putting frameworks to work', f'''
<h3>Cooking from several books</h3>
<p>Somebody has seven cookery books and never cooks. Somebody else has a stained slip of paper and there is dinner every evening. Frameworks have this danger. One can fill whole years with sorting everything into tables. A table has never stopped an intruder.</p>
{steps('A yearly cycle', ['Score each NIST CSF function from 0 to 4 with your managers.',
       'Pick the weakest areas and match them to CIS safeguards.',
       'From threat reports, list the ATT&amp;CK techniques used against your sector.',
       'For each, choose defences from D3FEND and build them.',
       'Test each technique in a purple exercise and colour the coverage map.',
       'Report coverage, MTTD and MTTR, then repeat.'])}
<h3>One round, told briefly</h3>
<p>A transport company with 90 people. In January they sit down for two hours and give themselves the six marks. Detect is at 1. They look in the CIS list for what belongs to it: collect logs in one place. In February they do this for the three most important systems, not for all.</p>
<p>In March somebody reads a report: companies in transport are mostly attacked with stolen passwords and then by email with changed account numbers. Two techniques. For the first they already have the second step when logging in. For the second they write a rule, &ldquo;tell us when somebody sets up forwarding&rdquo;.</p>
<p>In April they try it out, with a test account. The first time nothing happens, since the log for emails was not even switched on. They switch it on. Second attempt, alert after three minutes. On the map one field goes from grey to green. In May the next one.</p>
<p>After a year eleven fields have changed colour. This is not much, and it is more than most achieve. In the report for the management there are three pictures: the marks before and after, the map before and after, and the minutes until somebody noticed.</p>
{teams('Chooses which ATT&amp;CK techniques to emulate based on real threat reports.',
       'Owns the coverage map and builds the defences D3FEND suggests.',
       'Runs the tests, updates the map after each loop and reports progress.')}
''', kw=['coverage map', 'threat informed defence', 'purple exercise', 'yearly cycle', 'prioritisation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Frameworks are shared maps. ATT&amp;CK lists what attackers do, D3FEND what defenders do, NIST CSF what a programme needs.</p>',
    '<p>15 ATT&amp;CK tactics with Stealth and Defense Impairment, the seven kill chain links, the Pyramid of Pain levels, the Diamond Model corners, CSF 2.0 functions.</p>',
    '<p>Build coverage maps from purple exercises, prioritise with CIS IG1 to IG3, write threat informed detection plans.</p>',
    '<p>Publish new technique research, contribute to ATT&amp;CK and D3FEND, design sector wide threat informed defence programmes.</p>')}
{grow('Name the main frameworks and what each answers.', 'Map an incident to ATT&amp;CK and choose D3FEND defences.', 'Run a threat informed defence programme with coverage reporting.')}
<h3>Does green really mean green</h3>
<p>A company says, &ldquo;We cover 80 percent of ATT&CK.&rdquo; Ask what this means. Do they have a rule for one technique under each tactic? There are hundreds. If under &ldquo;stay in the house&rdquo; there are 20 ways and you see one of them, is the field green then?</p>
<p>Calculate it for one tactic. 20 techniques. For 8 there is a rule. 5 of them have been tested, and 3 of these really fired. So one could say 40 percent, or 25, or 15. All three are true, and the third is the honest one.</p>
<p>And not all are equally important. If three of the 20 make up 70 percent of all the cases seen in your industry, then these three, tested, are worth more than the other 17 on paper. So do not colour in fields in order to have a colourful map. Colour in those through which people really come to you.</p>
<h3>A second example: the beekeepers in the Black Forest</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Around Triberg there are 14 beekeepers, and for years each had their own words. &ldquo;Something was at the hive.&rdquo; &ldquo;The bees were funny.&rdquo; When in one autumn eleven colonies were lost, each believed that they were the only one.</p>
<p>Annegret Faller, who used to be a nurse, sat down with all of them one evening with a large sheet of paper. &ldquo;What precisely happened? In which order?&rdquo; After two hours there were seven columns on it. Somebody looks for the hive. Gets in. Settles down. Multiplies. Takes honey. Weakens the colony. Spreads to the next one. Underneath each one wrote what they had seen. With wasps and with mites completely different things stood there, but the columns fitted for both.</p>
<p>Now they could speak on the phone. &ldquo;I have something in column two, small, brown, at the entrance hole.&rdquo; And the other said, &ldquo;I had that last week.&rdquo;</p>
<p>On the second sheet Annegret wrote what one can do. Know how many hives one has. Make the entrance hole smaller. Look underneath on Sundays. Put new colonies on their own for four weeks. Hang up a bottle with sugared water as a trap. Remove what is infested. Have a young colony in reserve. For each beekeeper they looked at what was there. All of them had made the entrance small. Nobody looked underneath.</p>
<p>Old Wendelin fought against the wasps by swatting them. Every day 30, for weeks. &ldquo;You are very hard working,&rdquo; said Annegret. &ldquo;But there are 3,000 of them.&rdquo; Together they looked at how they came. Always in the late afternoon, always from below, always when the fallen plums were lying there. He gathered up the plums. &ldquo;Now they would have to learn something new,&rdquo; she said.</p>
<p>A young beekeeper came with a printed scheme from an association with 164 points. He wanted to work through all of them. After four months he had ticked off 31, and three of his colonies were dead, because he had been inside writing. Annegret took a pencil and marked six points. &ldquo;These this year. And the first one is that you count your hives. How many do you have?&rdquo; &ldquo;Nine,&rdquo; he said. They walked through his garden. There were eleven.</p>
<p>At the end of the winter they meet and colour in the big sheet. Green is where somebody has really tried it out and it worked, not where somebody believes that it would work. In the first year that was a small patch. They have hung the sheet in the inn, and strangers sometimes think that it is a map of the hiking paths.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If we fulfil the framework, then we are safe.&rdquo; A map is not the landscape. Companies with every certificate on the wall have been broken into, because between &ldquo;we have a process for this&rdquo; and &ldquo;it worked on Sunday at four o&rsquo;clock&rdquo; there is a gap. The framework tells you where to look. Whether something is really there is only shown by trying it out.</p>
''', kw=['beginner', 'expert', 'frameworks career'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a burglary from a film that you know well and tell it in the words of ATT&CK. Which of the 15 columns come up? Where could one have broken the chain with little effort?</p>
<p>Then sort the protection of your own flat or your bicycle into the seven drawers of D3FEND. Which drawer is empty? And one last thing for everyday life: write down how many devices are in your WiFi at home, from memory. After that look in the router. Most people are out by at least two. This was number 1 of the CIS list.</p>
{recap([
    '<b>ATT&amp;CK</b>: 15 Enterprise tactics from Reconnaissance to Impact. Defense Evasion split into Stealth (TA0005) and Defense Impairment (TA0112). Detection strategies since v18 (October 2025).',
    '<b>D3FEND</b>: Model, Harden, Detect, Isolate, Deceive, Evict, Restore, linked to ATT&amp;CK techniques.',
    '<b>Kill Chain</b>: seven links (Lockheed Martin 2011). Break any link. <b>Diamond</b>: adversary, capability, infrastructure, victim.',
    '<b>Pyramid of Pain</b>: hashes, IPs, domains, artefacts, tools, TTPs. Detect behaviour, not just indicators.',
    '<b>NIST CSF 2.0</b>: Govern, Identify, Protect, Detect, Respond, Recover. <b>CIS Controls v8.1</b>: 18 controls, IG1 = 56 safeguards.'],
    'Foundations 1.4: build your own home defence lab.')}
{files('Two tasks: tactic coverage as a percentage and a Pyramid of Pain classifier.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does MITRE ATT&amp;CK describe?', ['Laws', 'How real attackers behave, stage by stage', 'Firewall prices', 'Programming languages'], 1, 'Attacker behaviour.', 'Tactics are goals, techniques are the ways to reach them.')
K.quiz('e', 'How many tactics does the current ATT&amp;CK Enterprise matrix have?', ['7', '12', '14', '15'], 3, 'After a recent split.', 'Defense Evasion became Stealth and Defense Impairment.')
K.quiz('e', 'Which NIST CSF 2.0 function was newly added in version 2.0?', ['Protect', 'Detect', 'Govern', 'Recover'], 2, 'Strategy and roles.', 'Govern joined the original five functions.')
K.quiz('e', 'On the Pyramid of Pain, which indicator is easiest for an attacker to change?', ['TTPs', 'Tools', 'Hash values', 'Domain names'], 2, 'Bottom of the pyramid.', 'Change one byte and the hash changes.')
K.quiz('m', 'Which ATT&amp;CK tactic covers switching off or damaging the defender’s tools?', ['Stealth', 'Defense Impairment', 'Discovery', 'Collection'], 1, 'TA0112.', 'It was split out of the old Defense Evasion tactic.')
K.quiz('m', 'Which D3FEND tactic includes restoring from offline backups?', ['Harden', 'Detect', 'Deceive', 'Restore'], 3, 'Getting back to normal.', 'Restore brings systems back safely.')
K.quiz('m', 'What are the four corners of the Diamond Model?', ['CIA plus risk', 'Adversary, capability, infrastructure, victim', 'Plan, do, check, act', 'Red, blue, purple, white'], 1, 'Who, with what, from where, against whom.', 'Knowing some corners helps find the others.')
K.quiz('m', 'Why is detecting a TTP better than blocking an IP address?', ['It is cheaper', 'The attacker must change how they work, not just switch servers', 'IPs are private', 'TTPs are shorter'], 1, 'Top of the pyramid.', 'Behaviour is tough to change.')
K.quiz('m', 'Which CIS Control comes first?', ['Penetration testing', 'Inventory of enterprise assets', 'Malware defences', 'Data recovery'], 1, 'Know what you have.', 'You cannot protect devices you do not know about.')
K.quiz('h', 'An incident: phishing email, password stolen, admin login on a second server, files encrypted. Which ATT&amp;CK tactics in order?', ['Impact, Discovery, Execution', 'Initial Access, Credential Access, Lateral Movement, Impact', 'Reconnaissance only', 'Exfiltration, Collection'], 1, 'Follow the story.', 'Map each step to the attacker’s goal at that moment.')
K.quiz('h', 'Which kill chain link does patching mainly break?', ['Reconnaissance', 'Delivery', 'Exploitation', 'Actions on objectives'], 2, 'The weakness is triggered.', 'No weakness, no exploitation.')
K.quiz('h', 'What changed in ATT&amp;CK v18 (October 2025) for defenders?', ['Tactics were removed', 'Detection strategies and analytics replaced the old detection text on techniques', 'It became paid', 'Mobile was removed'], 1, 'The defensive side.', 'Data sources were deprecated in favour of detection strategies.')
K.quiz('x', 'In the style of a SANS exam: a team blocks 500 malware hashes a week but keeps getting reinfected. Best advice?', ['Block more hashes', 'Move up the Pyramid of Pain to detect the behaviour behind the files', 'Turn off logging', 'Buy a faster firewall'], 1, 'Climb the pyramid.', 'Repacked files dodge hash blocks but not behaviour rules.')
K.quiz('x', 'How many safeguards make up CIS Controls v8.1 Implementation Group 1?', ['18', '56', '130', '153'], 1, 'Essential cyber hygiene.', 'IG1 has 56 safeguards, the minimum for every organisation.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A team detects or blocks 9 of the 15 ATT&amp;CK tactics. What percent is that?', '60', '9 / 15.', ['9 / 15 = 0.6.', 'Times 100.', eq('60%')], check=9 / 15 * 100)
K.calc('e', 'The Pyramid of Pain has 6 levels. Tools are level 5. How many levels are above tools?', '1', '6 &minus; 5.', ['Levels are 1 to 6.', 'Above 5 is only 6.', eq('1 level (TTPs)')], check=6 - 5)
K.calc('e', 'CSF scores are 2, 3, 3, 1, 2, 1. What is the average? Round to 2 decimals.', '2', 'Sum / 6.', ['Sum = 12.', '12 / 6.', eq('2.00')], check=12 / 6)
K.calc('m', 'A team covers 6 tactics and wants 80% of 15. How many more tactics must it cover?', '6', '0.8 &times; 15 &minus; 6.', ['80% of 15 = 12.', '12 &minus; 6.', eq('6 more tactics')], check=0.8 * 15 - 6)
K.calc('m', 'Changing one byte in a 1 MB file changes its SHA-256 hash. With 256 possible values for one chosen byte, how many different hashes can the attacker make by changing just that byte (including the original)?', '256', 'One byte has 2<sup>8</sup> values.', ['A byte has 8 bits.', '2<sup>8</sup> = 256.', eq('256 different files, so 256 hashes')], check=256)
K.calc('m', 'A purple exercise moved 4 tactics from blind to detected and 2 from logged only to detected. Starting at 7 detected, how many now?', '13', '7 + 4 + 2.', ['Start: 7.', 'Add 4 and 2.', eq('13 of 15')], check=7 + 4 + 2)
K.calc('h', 'CIS IG1 has 56 safeguards and a team has done 42. What percent remains? Round to 1 decimal.', '25', '(56 &minus; 42) / 56.', ['Remaining = 14.', '14 / 56 = 0.25.', eq('25.0%')], check=round(14 / 56 * 100, 1))
K.calc('h', 'A kill chain has 7 links. If each link independently has a 40% chance of being broken by defences, what is the chance an attack gets through all 7? Round to 4 decimals.', '0.028', '0.6<sup>7</sup>.', ['Pass one link: 0.6.', 'All 7: 0.6<sup>7</sup>.', eq('&asymp; 0.0280, about 2.8%')], check=round(0.6 ** 7, 4))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cov', 'e', 'Tactic coverage',
         '<p>Write <code>coverage(scores)</code>. scores maps tactic names to 0 (blind), 1 (logged only) or 2 (detect or block). Return the percent of the 15 Enterprise tactics that score 2, rounded to 1 decimal. Tactics missing from the dict count as 0.</p>',
         '''
def coverage(scores):
    # your code here
    pass
''', [('coverage({"Initial Access": 2, "Impact": 2, "Discovery": 1})', 13.3), ('coverage({})', 0.0),
      ('coverage({t: 2 for t in "abcdefghijklmno"})', 100.0)],
         '''
def coverage(scores):
    good = sum(1 for v in scores.values() if v == 2)
    return round(good / 15 * 100, 1)
''', 'Count the values equal to 2 and divide by 15.', '<p>Coverage maps are the simplest way to show managers where the blind spots are.</p>')
K.assign('pain', 'm', 'Pyramid of Pain levels',
         '<p>Write <code>pain(ind)</code> that returns 1 for a hex hash of length 32, 40 or 64, 2 for an IPv4 address (four numbers 0 to 255 joined by dots), 3 for a domain (letters, digits and hyphens with at least one dot, ending in letters), and 6 for anything else.</p>',
         '''
import re

def pain(ind):
    # your code here
    pass
''', [('pain("44d88612fea8a8f36de82e1278abb02f")', 1), ('pain("203.0.113.50")', 2), ('pain("login-update.example")', 3),
      ('pain("sign in then forward mail")', 6), ('pain("300.1.1.1")', 6)],
         '''
import re

def pain(ind):
    if re.fullmatch(r"[0-9a-fA-F]+", ind) and len(ind) in (32, 40, 64):
        return 1
    parts = ind.split(".")
    if len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return 2
    if re.fullmatch(r"([A-Za-z0-9-]+\\.)+[A-Za-z]{2,}", ind):
        return 3
    return 6
''', 'Check hashes first, then IPs (each part 0 to 255), then domains.', '<p>Tools that sort indicators this way help analysts see quickly when they are only blocking the bottom of the pyramid.</p>')

K.must('MITRE ATT&amp;CK', '15 Enterprise tactics: Reconnaissance, Resource Development, Initial Access, Execution, Persistence, Privilege Escalation, Stealth, Defense Impairment, Credential Access, Discovery, Lateral Movement, Collection, Command and Control, Exfiltration, Impact.')
K.must('D3FEND', 'Defender matrix (MITRE, 2021, v1.0 2025): Model, Harden, Detect, Isolate, Deceive, Evict, Restore, linked to ATT&amp;CK.')
K.must('Kill Chain and Diamond', 'Lockheed Martin 2011: recon, weaponisation, delivery, exploitation, installation, C2, actions on objectives. Diamond 2013: adversary, capability, infrastructure, victim.')
K.must('Pyramid of Pain', 'Bianco 2013: hashes (trivial), IPs (easy), domains (simple), artefacts (annoying), tools (challenging), TTPs (tough).')
K.must('Programmes', 'NIST CSF 2.0 (Feb 2024): Govern, Identify, Protect, Detect, Respond, Recover. CIS Controls v8.1: 18 controls, IG1 has 56 safeguards.')

T = K.topic(
    slug='eh-frameworks', topic='eh-frameworks', step=(2, 'Maps and a safe lab', 'eh-f2', 'The frameworks defenders plan with, and a safe lab of your own to practise in.', 'Foundations of defence'),
    title='Defence frameworks: MITRE ATT&CK, D3FEND, the Kill Chain, the Pyramid of Pain and NIST CSF 2.0', short='Defence frameworks', badge='2.1', minutes=70,
    lead='The shared maps defenders use: the 15 ATT&CK tactics, D3FEND’s defensive techniques, the Cyber Kill Chain, the Diamond Model, the Pyramid of Pain, NIST CSF 2.0 and the CIS Controls, and how to use them together.',
    desc='MITRE ATT&CK, 15 tactics, Stealth, Defense Impairment, D3FEND, Cyber Kill Chain, Lockheed Martin, Diamond Model, Pyramid of Pain, David Bianco, TTP, indicator of compromise, NIST CSF 2.0, Govern, CIS Controls v8.1, Implementation Group 1, coverage map, threat informed defence',
    summary='ATT&CK tactics, D3FEND, the Kill Chain and Diamond Model, the Pyramid of Pain, NIST CSF 2.0 and CIS Controls, and a yearly cycle that uses them together.',
    keywords=['ATT&CK', 'D3FEND', 'Kill Chain', 'Diamond Model', 'Pyramid of Pain', 'NIST CSF 2.0', 'CIS Controls'],
    recap='<p>Use ATT&amp;CK to describe attacks, D3FEND to pick defences, the Pyramid of Pain to aim high, and NIST CSF and the CIS Controls to plan the whole programme.</p>',
    added='2026-12-02')
