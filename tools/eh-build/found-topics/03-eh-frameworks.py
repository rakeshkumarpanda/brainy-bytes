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
{talk('A framework is a shared map. When a doctor says “fracture of the left wrist”, every other doctor knows exactly what is meant. Security frameworks do the same for attacks and defences. Instead of saying “the hacker did some stuff and then got in”, a defender can say “initial access through a phishing link, then credential access, then lateral movement”, and anyone in the world who knows MITRE ATT&CK understands. Frameworks also help with planning. NIST’s Cybersecurity Framework helps a company decide what to build, the CIS Controls tell a small team what to do first, and coverage maps show where the gaps are. In this chapter you will meet the main ones, see what each is for, and learn when to use which.')}
{table(['Framework', 'Made by', 'Answers the question'], [
    ['MITRE ATT&amp;CK', 'MITRE, since 2013 (public 2015)', 'What do real attackers do, step by step?'],
    ['MITRE D3FEND', 'MITRE, with NSA funding, 2021', 'Which defensive techniques counter which attacker behaviours?'],
    ['Cyber Kill Chain', 'Lockheed Martin, 2011', 'At which stage can we break an intrusion?'],
    ['Pyramid of Pain', 'David Bianco, 2013', 'Which indicators hurt the attacker most when we block them?'],
    ['Diamond Model', 'Caltagirone, Pendergast and Betz, 2013', 'How do the attacker, their tools, their infrastructure and the victim connect?'],
    ['NIST CSF 2.0', 'NIST, February 2024', 'What should our whole security programme cover?'],
    ['CIS Controls v8.1', 'Center for Internet Security, 2024', 'What should we do first, with limited time and money?']])}
''', kw=['framework', 'MITRE ATT&CK', 'D3FEND', 'Cyber Kill Chain', 'Pyramid of Pain', 'Diamond Model', 'NIST CSF', 'CIS Controls'])

K.lesson('attck', 'MITRE ATT&CK: the 15 tactics', f'''
{talk('MITRE ATT&CK is a free, public knowledge base of how real attackers behave, built from published incident reports. It is organised as a matrix. The columns are tactics, which are the attacker’s goals at each stage, such as getting in, staying in or stealing passwords. Under each tactic are techniques and sub techniques, which are the ways that goal is reached, each with an ID like T1078 for valid accounts. The Enterprise matrix now has 15 tactics, because the old Defense Evasion tactic was split into two: Stealth, which is about blending in and hiding, and Defense Impairment, which is about switching off or damaging the defender’s tools. Since the October 2025 release, ATT&CK also lists detection strategies and analytics for techniques, which tell defenders what to look for. Defenders use ATT&CK to describe incidents, plan purple exercises and measure coverage.')}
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
{viz('ehattck')}
{run('coverage')}
{note('Do not chase 100 percent coverage of every technique. Start with the techniques that the attackers who target your sector use most, which threat intelligence reports list.', 'tip')}
''', kw=['MITRE ATT&CK', 'tactic', 'technique', 'sub technique', 'T1078', 'Stealth', 'Defense Impairment', 'TA0112', 'TA0005', 'detection strategy', 'coverage map', 'Enterprise matrix'])

K.lesson('d3fend', 'MITRE D3FEND: the defender’s matrix', f'''
{talk('If ATT&CK lists what attackers do, D3FEND lists what defenders can do about it. It was released by MITRE in 2021 with funding from the US National Security Agency, and reached version 1.0 in 2025. Its tactics are Model, which means knowing what you have, Harden, Detect, Isolate, Deceive, Evict and Restore. Each defensive technique links to the attacker techniques it counters, so a team can start from an ATT&CK technique and find the defences, or start from a tool they own and see what it covers. In this subject every chapter ends its defence lessons with a small ATT&CK to D3FEND map like the one below.')}
{table(['D3FEND tactic', 'Meaning', 'Example'], [
    ['Model', 'Know your assets, users and data', 'Asset inventory, network map'],
    ['Harden', 'Make attacks harder before they happen', 'MFA, patching, secure configuration'],
    ['Detect', 'Notice attacks as they happen', 'Log analysis, EDR, network monitoring'],
    ['Isolate', 'Limit how far an attack can spread', 'Network segmentation, sandboxing'],
    ['Deceive', 'Mislead attackers with decoys', 'Honeypots, canary tokens'],
    ['Evict', 'Remove the attacker', 'Lock accounts, end sessions, remove malware'],
    ['Restore', 'Bring systems back safely', 'Restore from backup, rebuild from a clean image']])}
{attck([
    ['Initial Access: phishing (T1566)', 'Harden: email filtering and link rewriting. Detect: user reports and sandbox verdicts.'],
    ['Credential Access: brute force (T1110)', 'Harden: MFA and lockout. Detect: many failures then a success.'],
    ['Lateral Movement: remote services (T1021)', 'Isolate: segmentation. Detect: admin logins from unusual machines.'],
    ['Impact: data encrypted (T1486)', 'Restore: offline backups. Detect: many files renamed in minutes.']])}
''', kw=['D3FEND', 'Model', 'Harden', 'Detect', 'Isolate', 'Deceive', 'Evict', 'Restore', 'defensive technique', 'NSA'])

K.lesson('killchain', 'The Cyber Kill Chain and the Diamond Model', f'''
{talk('In 2011 three Lockheed Martin researchers described intrusions as a chain of seven links, borrowing the military idea of a kill chain. The point for defenders is that breaking any one link stops the whole attack, and the earlier the better. The seven links are reconnaissance, weaponisation, delivery, exploitation, installation, command and control, and actions on objectives. The chain is simpler than ATT&CK and is good for explaining an incident to managers. The Diamond Model, published in 2013, is a different tool. It says every intrusion event has four corners: an adversary, a capability such as a tool, infrastructure such as servers and domains, and a victim. If you know two or three corners you can often discover the rest, which helps threat intelligence analysts link separate incidents to the same group.')}
{table(['Kill chain link', 'What happens', 'A chance to break it'], [
    ['Reconnaissance', 'The attacker researches the target', 'Publish less, watch for lookalike domains'],
    ['Weaponisation', 'They prepare a harmful file or link', 'Threat intelligence on new campaigns'],
    ['Delivery', 'It reaches the victim, often by email', 'Email filtering, web filtering'],
    ['Exploitation', 'A weakness is triggered', 'Patching, exploit protection'],
    ['Installation', 'Something is installed to stay', 'Application allow lists, EDR'],
    ['Command and control', 'The installed program calls home', 'Egress filtering, DNS monitoring'],
    ['Actions on objectives', 'Data stolen, files encrypted', 'Data loss prevention, backups']])}
{versus('Kill Chain or ATT&CK', ['', 'Cyber Kill Chain', 'MITRE ATT&amp;CK'], [
    ['Detail', '7 links', '15 tactics, hundreds of techniques'],
    ['Best for', 'Explaining an attack simply', 'Detailed detection and coverage work'],
    ['Inside the network', 'Little detail after installation', 'Rich detail on discovery and lateral movement'],
    ['Updated', 'Fixed since 2011', 'Updated twice a year']],
    'Use the kill chain to explain, and ATT&amp;CK to engineer defences.')}
''', kw=['Cyber Kill Chain', 'Lockheed Martin', 'weaponisation', 'delivery', 'actions on objectives', 'Diamond Model', 'adversary', 'capability', 'infrastructure', 'victim'])

K.lesson('pyramid', 'The Pyramid of Pain: block what hurts', f'''
{talk('In 2013 David Bianco drew a simple pyramid that changed how defenders think about indicators. At the bottom are hash values, the fingerprints of files. Blocking a hash is trivial for the attacker to get around, because changing one byte of the file gives a new hash. Above that are IP addresses, then domain names, which are easy and simple to change. Next are network and host artefacts, such as an unusual user agent string or a registry key, which are annoying to change. Then tools, which are challenging to replace. At the top are tactics, techniques and procedures, TTPs, the attacker’s actual behaviour. Detecting behaviour is tough for them to get around, because they would have to change how they work. Good detection engineering climbs the pyramid.')}
{table(['Level', 'Indicator', 'Pain for the attacker when blocked'], [
    ['1 (bottom)', 'Hash values', 'Trivial'],
    ['2', 'IP addresses', 'Easy'],
    ['3', 'Domain names', 'Simple'],
    ['4', 'Network and host artefacts', 'Annoying'],
    ['5', 'Tools', 'Challenging'],
    ['6 (top)', 'Tactics, techniques and procedures (TTPs)', 'Tough']])}
{run('pyramid')}
{scene('Around you', '<p>A shop that bans one shoplifter by photo stops one person. A shop that trains staff to notice the behaviour of hiding items in a bag stops every shoplifter who works that way. Hashes and IP addresses are the photos. TTPs are the behaviour.</p>')}
''', kw=['Pyramid of Pain', 'David Bianco', 'indicator of compromise', 'IOC', 'hash', 'IP address', 'domain', 'artefact', 'tool', 'TTP', 'behaviour detection'])

K.lesson('nist', 'NIST CSF 2.0 and the CIS Controls', f'''
{talk('The frameworks so far describe attacks. Two others describe a whole security programme. NIST’s Cybersecurity Framework version 2.0, published on 26 February 2024, has six functions. Govern, added in version 2.0, covers strategy, roles and risk decisions. Identify means knowing your assets and risks. Protect covers safeguards like access control and training. Detect means finding attacks. Respond means acting on them. Recover means getting back to normal. The Center for Internet Security publishes the CIS Critical Security Controls, now version 8.1, which list 18 controls in a sensible order, from keeping an inventory of devices and software at the top to penetration testing at the bottom. Their Implementation Group 1, with 56 safeguards, is described as essential cyber hygiene, the minimum every organisation should do.')}
{table(['NIST CSF 2.0 function', 'Question it answers'], [
    ['Govern', 'Who decides, what is our strategy and appetite for risk?'],
    ['Identify', 'What do we have and what could go wrong?'],
    ['Protect', 'How do we prevent it?'],
    ['Detect', 'How will we know it is happening?'],
    ['Respond', 'What do we do when it happens?'],
    ['Recover', 'How do we get back to normal and learn?']])}
{run('csf')}
{table(['First CIS Controls', 'Why they come first'], [
    ['1 Inventory of enterprise assets', 'You cannot protect devices you do not know about'],
    ['2 Inventory of software assets', 'Unknown software is unpatched software'],
    ['3 Data protection', 'Know where sensitive data lives'],
    ['4 Secure configuration', 'Defaults are often unsafe'],
    ['5 Account management', 'Remove old accounts, control admin accounts'],
    ['6 Access control management', 'MFA and least privilege']])}
''', kw=['NIST CSF 2.0', 'Govern', 'Identify', 'Protect', 'Detect', 'Respond', 'Recover', 'CIS Controls v8.1', 'Implementation Group 1', 'IG1', 'cyber hygiene', 'inventory'])

K.lesson('use', 'Putting frameworks to work', f'''
{talk('Frameworks are only useful when they change what you do. A practical way to use them together: use NIST CSF 2.0 once a year to check the whole programme and choose priorities. Use the CIS Controls to turn those priorities into concrete tasks. Use ATT&CK with threat intelligence to pick the attacker behaviours that matter for your sector, and D3FEND to pick defences for them. Then use purple exercises to test those behaviours and colour in the coverage map. Report progress with the map and with MTTD and MTTR.')}
{steps('A yearly cycle', ['Score each NIST CSF function from 0 to 4 with your managers.',
       'Pick the weakest areas and match them to CIS safeguards.',
       'From threat reports, list the ATT&amp;CK techniques used against your sector.',
       'For each, choose defences from D3FEND and build them.',
       'Test each technique in a purple exercise and colour the coverage map.',
       'Report coverage, MTTD and MTTR, then repeat.'])}
{teams('Chooses which ATT&amp;CK techniques to emulate based on real threat reports.',
       'Owns the coverage map and builds the defences D3FEND suggests.',
       'Runs the tests, updates the map after each loop and reports progress.')}
''', kw=['coverage map', 'threat informed defence', 'purple exercise', 'yearly cycle', 'prioritisation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name the six NIST functions and explain that ATT&CK lists attacker behaviour. A student can map an incident to ATT&CK tactics and place indicators on the Pyramid of Pain. A professional builds coverage maps and uses D3FEND and the CIS Controls to plan work. An expert contributes to these frameworks, for example by publishing research that MITRE adds to ATT&CK.')}
{ladder(
    '<p>Frameworks are shared maps. ATT&amp;CK lists what attackers do, D3FEND what defenders do, NIST CSF what a programme needs.</p>',
    '<p>15 ATT&amp;CK tactics with Stealth and Defense Impairment, the seven kill chain links, the Pyramid of Pain levels, the Diamond Model corners, CSF 2.0 functions.</p>',
    '<p>Build coverage maps from purple exercises, prioritise with CIS IG1 to IG3, write threat informed detection plans.</p>',
    '<p>Publish new technique research, contribute to ATT&amp;CK and D3FEND, design sector wide threat informed defence programmes.</p>')}
{grow('Name the main frameworks and what each answers.', 'Map an incident to ATT&amp;CK and choose D3FEND defences.', 'Run a threat informed defence programme with coverage reporting.')}
''', kw=['beginner', 'expert', 'frameworks career'])

K.lesson('recap', 'Chapter summary', f'''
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
