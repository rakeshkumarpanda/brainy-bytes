# Security Operations 2.1: threat intelligence. Checked against the MITRE ATT&CK Enterprise matrix (15 tactics since version 19, 2026) and its
# history, Hutchins, Cloppert and Amin, Intelligence-Driven Computer Network Defense Informed by Analysis of Adversary
# Campaigns and Intrusion Kill Chains (Lockheed Martin, 2011), Caltagirone, Pendergast and Betz, The Diamond Model of
# Intrusion Analysis (2013), David Bianco, The Pyramid of Pain (2013), OASIS STIX 2.1 and TAXII 2.1, FIRST Traffic Light
# Protocol 2.0 (2022), the NATO Admiralty code (source reliability and information credibility), US ICD 203 analytic
# standards, MISP project documentation, the Conficker Working Group lessons learned report (2010), and public reports on
# the SolarWinds discovery by FireEye (December 2020).
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, safe

chapter('cy-threatintel')
K = Kit()

K.code('ioc_match', r'''
# Match our own logs against a feed of indicators of compromise (IOCs), and ignore indicators that have expired
from datetime import date

today = date(2026, 11, 15)
feed = [
    # value, type, date added, days it stays useful
    ("203.0.113.80", "ip", date(2026, 11, 10), 14),
    ("update-checker.example", "domain", date(2026, 10, 1), 90),
    ("198.51.100.66", "ip", date(2026, 9, 1), 14),          # old: probably reused by someone else now
    ("e3b0c44298fc1c149afbf4c8996fb924", "md5", date(2026, 11, 1), 365),
]
logs = [
    "10:01 fw ALLOW 10.0.0.22 -> 203.0.113.80:443",
    "10:02 dns QUERY update-checker.example from 10.0.0.31",
    "10:05 fw ALLOW 10.0.0.40 -> 198.51.100.66:80",
    "10:09 edr FILE written md5=e3b0c44298fc1c149afbf4c8996fb924 host PC-9",
    "10:12 dns QUERY flipkart.com from 10.0.0.22",
]

active = []
for value, kind, added, life in feed:
    age = (today - added).days
    if age <= life:
        active.append(value)
    else:
        print(f"expired, skipped: {value} ({kind}, {age} days old, useful for {life})")

print()
for line in logs:
    hits = [v for v in active if v in line]
    if hits:
        print("MATCH", hits[0], "|", line)
print("\nOld IP indicators cause false alarms, because cloud addresses are reused by new, innocent owners.")
''')

K.code('attack_coverage', r'''
# Map detection rules to MITRE ATT&CK tactics and find the gaps
TACTICS = ["Reconnaissance", "Resource Development", "Initial Access", "Execution", "Persistence",
           "Privilege Escalation", "Stealth", "Defense Impairment", "Credential Access", "Discovery",
           "Lateral Movement", "Collection", "Command and Control", "Exfiltration", "Impact"]

rules = {
    "Phishing attachment opened": ("T1566", "Initial Access"),
    "PowerShell encoded command": ("T1059.001", "Execution"),
    "New Run key": ("T1547.001", "Persistence"),
    "Event log cleared": ("T1685.005", "Defense Impairment"),
    "Brute force": ("T1110", "Credential Access"),
    "LSASS memory read": ("T1003.001", "Credential Access"),
    "Admin share login": ("T1021.002", "Lateral Movement"),
    "Beaconing to rare domain": ("T1071", "Command and Control"),
    "Mass file rename": ("T1486", "Impact"),
}

count = {t: 0 for t in TACTICS}
for name, (technique, tactic) in rules.items():
    count[tactic] += 1

for tactic in TACTICS:
    bar = "#" * count[tactic]
    print(f"{tactic:21} {count[tactic]}  {bar}")
covered = sum(1 for t in TACTICS if count[t] > 0)
print(f"\ncovered {covered} of {len(TACTICS)} tactics = {covered / len(TACTICS) * 100:.1f}%")
print("gaps:", ", ".join(t for t in TACTICS if count[t] == 0))
''')

K.code('stix_share', r'''
# Sharing an indicator in a STIX 2.1 style object, marked with a Traffic Light Protocol level
import json

TLP = {
    "TLP:RED": "only the people in the meeting or the named recipients",
    "TLP:AMBER+STRICT": "only inside the recipient's own organisation",
    "TLP:AMBER": "the recipient's organisation and its clients who need it",
    "TLP:GREEN": "the wider community, but not public websites",
    "TLP:CLEAR": "anyone, it can be published",
}

indicator = {
    "type": "indicator",
    "spec_version": "2.1",
    "id": "indicator--6d3f6a6c-0e3c-4d3b-9f1e-7a2b5c9d1e01",
    "name": "Payroll themed phishing C2 domain",
    "pattern": "[domain-name:value = 'update-checker.example']",
    "pattern_type": "stix",
    "valid_from": "2026-11-15T00:00:00Z",
    "valid_until": "2027-02-13T00:00:00Z",
    "labels": ["malicious-activity"],
    "kill_chain_phases": [{"kill_chain_name": "mitre-attack", "phase_name": "command-and-control"}],
    "x_tlp": "TLP:AMBER",
}

text = json.dumps(indicator, indent=2)
print("\n".join(text.splitlines()[:9]) + "\n  ...")
received = json.loads(text)
print(f"\nreceived: {received['name']}")
print(f"look for: {received['pattern']}")
print(f"share with: {TLP[received['x_tlp']]}")
''')

K.code('dga_detect', r'''
# Spot domains made up by malware (domain generation algorithms) from how random their letters look
import math
from collections import Counter

def entropy(s):
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in Counter(s).values())

def vowel_share(s):
    return sum(1 for ch in s if ch in "aeiou") / len(s)

def score(name):
    total = entropy(name)
    if vowel_share(name) < 0.2:
        total += 1          # real words need vowels
    if any(ch.isdigit() for ch in name):
        total += 1          # digits inside a word are unusual
    return total

THRESHOLD = 3.5
domains = ["google", "wikipedia", "xkqzvbtrwplm", "flipkart", "q7j2nd9vx0ra",
           "icicibank", "bwuzhfaiyeqo", "irctc", "zzqjxkwv", "timesofindia"]
for d in domains:
    s = score(d)
    print(f"{d + '.com':18} entropy {entropy(d):4.2f}  vowels {vowel_share(d):4.2f}  score {s:4.2f}  {'FLAG' if s > THRESHOLD else ''}")
''', long=True)

K.code('confidence', r'''
# How sure are we? Update the chance that an IP is malicious as independent sources report it (Bayes with odds).
def to_odds(p):
    return p / (1 - p)

def to_prob(odds):
    return odds / (1 + odds)

prior = 0.20                   # before any report: 1 in 5 IPs on this list turn out to be bad
reports = [
    ("Feed A (reliable, B2 on the Admiralty scale)", 4.0),   # likelihood ratio: how much more likely if really bad
    ("Our own sandbox saw it as C2", 9.0),
    ("Feed C (unknown source, F6)", 1.0),                    # no information: ratio 1 changes nothing
]

odds = to_odds(prior)
print(f"start: P = {prior:.2f}, odds = {odds:.2f}")
for source, ratio in reports:
    odds = odds * ratio
    print(f"after {source}: odds x {ratio} = {odds:.2f}, P = {to_prob(odds):.3f}")
print("\nIndependent sources multiply. Two feeds that copy each other are really one source, so do not count them twice.")
''')

K.code('ioc_decay', r'''
# Indicators go stale. Model usefulness as halving every h days, and retire an indicator below 10%.
import math

HALF_LIFE = {"file hash": 180, "domain": 30, "ip": 7}     # rough values, tune them on your own data
RETIRE_BELOW = 0.10

for kind, h in HALF_LIFE.items():
    retire_day = h * math.log2(1 / RETIRE_BELOW)
    values = [2 ** (-t / h) for t in (0, 7, 30, 90)]
    print(f"{kind:9} half life {h:3} days | day 0, 7, 30, 90: " + ", ".join(f"{v:.2f}" for v in values) + f" | retire after {retire_day:.1f} days")
print("\nIP addresses change hands fastest, so their indicators age fastest. Behaviour (TTPs) ages slowest of all.")
''')

K.lesson('idea', 'What threat intelligence is, and the intelligence cycle', f'''
<h3>The note on the lamp post</h3>
<p>In a street with allotment gardens a note is hanging on a lamp post. &ldquo;On Tuesday somebody was here in a white van. He says he checks the water meters. He does not. He has a clipboard and is very friendly. Mrs. Brandl, plot 14.&rdquo; Nobody asked Mrs. Brandl to write it. But on Thursday a white van stops at plot 31, a friendly man gets out with a clipboard, and an old man says through the fence: &ldquo;I know about you.&rdquo; The van drives on.</p>
<p>What made the difference is not the fence of plot 31. It is what happened at plot 14.</p>
<p>Defending computers works the same way. An attack that hits one bank today may be at the next bank tomorrow, with the same mail, the same server, the same trick. Knowledge about attackers that helps you to defend yourself is called threat intelligence.</p>
{wwh('<b>Threat intelligence</b> is checked, explained knowledge about attackers, their tools and their methods, given to the people who need it to make a defence decision.',
     'Defenders cannot watch everything. Intelligence tells them which threats are likely, which clues to look for, and which weaknesses to fix first.',
     'Run the intelligence cycle: set questions, collect, process, analyse with confidence levels, share in standard formats, and get feedback.')}
<h3>A list is not yet knowledge</h3>
<p>Look at the note once more. It does not say &ldquo;white vans are dangerous&rdquo;. There are thousands of white vans. It says what the man claims, that it is not true, how he can be recognised, and who saw it. You can do something with that.</p>
<p>A file with a million addresses is a million white vans. It becomes knowledge when somebody has checked it, when it says where it comes from and how old it is, and when somebody can decide something with it: block this today, install that update first, warn the people in accounts.</p>
<p>So it goes round in a circle, and the circle has six stations. What do we want to know. Collect. Tidy up. Understand. Tell the right people. Ask whether it helped. Most of the time it is the first station that is skipped. Then you have a very good answer to a question that nobody asked.</p>
<h3>Four listeners, four languages</h3>
{table(['Level', 'Audience', 'Question it answers', 'Example'], [
    ['Strategic', 'Board and leaders', 'Who might attack us and why, what is the business risk?', 'Ransomware groups are targeting hospitals this year'],
    ['Operational', 'Security managers', 'What campaign is coming and how does it work?', 'A phishing wave with fake tax refund emails starts next week'],
    ['Tactical', 'SOC and hunters', 'Which techniques do they use?', 'They use PowerShell and scheduled tasks to persist'],
    ['Technical', 'Tools and SIEM', 'Which exact clues can we block?', 'Domain update-checker.example, file hash e3b0...']])}
<p>Read the table from the point of view of the listener. If you tell the board about a file hash, they will look at their watches. If you tell the firewall that &ldquo;ransomware groups are targeting hospitals this year&rdquo;, it does nothing. The same event has to be told four times, each time differently: for the board as a risk with a price, for the security manager as a wave that is coming, for the analysts as a way of working, and for the machine as an exact pattern.</p>
{safe('The programs use made up indicators from documentation address ranges such as 203.0.113.0/24 and example domains. Use real indicator feeds only on networks you are responsible for.')}
{src('Hutchins, Cloppert and Amin, Lockheed Martin (2011), Caltagirone, Pendergast and Betz, The Diamond Model of Intrusion Analysis (2013), David Bianco, The Pyramid of Pain (2013), MITRE ATT&amp;CK Enterprise matrix, OASIS STIX 2.1 and TAXII 2.1 standards, FIRST Traffic Light Protocol 2.0 (2022), US ICD 203, MISP project, Conficker Working Group Lessons Learned (2010), FireEye and Mandiant SolarWinds disclosures (December 2020).')}
''', kw=['threat intelligence', 'intelligence cycle', 'direction', 'collection', 'processing', 'analysis', 'dissemination', 'feedback', 'strategic', 'operational', 'tactical', 'technical', 'SolarWinds', 'FireEye'])

K.lesson('pyramid', 'Indicators and the Pyramid of Pain', f'''
<h3>The thief who changes his cap</h3>
<p>A shoplifter is wearing a red cap. The shops in the street phone each other: watch out, red cap. The next day he comes with a blue one. That cost him nothing.</p>
<p>Then they notice that he always carries a certain bag that is lined with foil. That is better. He needs a new bag, and he has to make it.</p>
<p>Then somebody notices how he works. He always comes ten minutes before closing time, always lets a glass fall, and always reaches for the shelf while everybody is looking at the pieces. Now he has a problem. He can change his cap in a second. Unlearning in a week what he has been doing for eleven years is something he cannot do.</p>
<p>In 2013 David Bianco drew this thought as a pyramid. It is called the Pyramid of Pain, and what is meant is the pain of the attacker.</p>
{viz('cypyramid')}
<p>Leave it at hash values and play. At the bottom is the cap: a file has a fingerprint, the attacker changes one byte, it has a new one. One level up are addresses, a new server is rented in minutes. Then domain names, a few hundred rupees. Then traces he leaves in the system. Then his tools. Right at the top is the way he works, called TTPs, tactics, techniques and procedures. Now choose TTPs in the selection. To get past you now, he has to learn a new trade.</p>
<p>That does not mean that the caps are useless. They are quick, a machine can block ten thousand of them, and many thieves are lazy. But whoever only collects caps has the same work again tomorrow.</p>
<h3>Checking the list against your own log</h3>
<p>A single clue like this is called an indicator of compromise, IOC.</p>
{run('ioc_match')}
<p>The program compares a list with a log and finds three matches. A connection to 203.0.113.80, a lookup of the domain <code>update-checker.example</code>, and a file with a known fingerprint on PC-9. Three different machines, by the way. That would be the next question: what do 10.0.0.22, 10.0.0.31 and PC-9 have to do with each other.</p>
<p>And one clue was not used at all: 198.51.100.66 is 75 days old and was good for 14.</p>
<h3>Milk and honey</h3>
<p>Why does it throw something away? Because an address on the internet changes its tenant. The server from which somebody sent malware in September belongs to a flower shop in November. Whoever still blocks it annoys a flower shop.</p>
<p>So clues have a best before date, and it differs. The address is milk. The domain is cheese. The fingerprint of a file is honey, because the same file will always have the same fingerprint, no matter how old it is.</p>
{run('ioc_decay')}
<p>It calculates with half lives. For an address 7 days: after a week it is worth half, after 30 days 0.05. For a domain 30 days, for a file 180. If you throw out everything that has fallen below a tenth, addresses go after 23 days, domains after 100, files after almost 600. The half lives are estimates. You adjust them by looking at which old clues still found something real at your place.</p>
{fxs(fx('Indicator usefulness', 'U(t) = 2<sup>&minus;t / h</sup>', 'With a half life of h = 7 days, an IP indicator is worth 0.25 after 14 days.', key=True),
     fx('When to retire', 't = h &middot; log<sub>2</sub>(1 / U<sub>min</sub>)', 'For h = 7 and U<sub>min</sub> = 0.1: t &asymp; 23.3 days.', key=True))}
<p>The first card is a plain halving. Two half lives, half of a half, 0.25. The second turns it round and asks after how many halvings a tenth is left. That is about 3.3, and 3.3 times 7 days makes the 23.</p>
''', kw=['IOC', 'indicator of compromise', 'Pyramid of Pain', 'David Bianco', 'hash', 'IP address', 'domain', 'artefacts', 'tools', 'TTPs', 'indicator expiry', 'half life'])

K.lesson('models', 'Models of an attack: Kill Chain, Diamond and ATT&amp;CK', f'''
<h3>How do you describe a burglary?</h3>
<p>After a burglary three neighbours tell the policeman about it, and each one tells it differently. The first tells it as a sequence: first he looked at the house, then he got the ladder, then he was in. The second tells who was involved: the man, his ladder, his van, and the old lady. The third used to be a policeman himself and says: &ldquo;Entry through a tilted window, that is number 27 on the list.&rdquo;</p>
<p>All three are right. Three models of an attack do exactly these three things.</p>
<h3>The chain</h3>
<p>In 2011 three people at Lockheed Martin described the Cyber Kill Chain. An attack has seven links: scouting, building the tool, delivering it, letting it work, settling in, connecting home, and then what it was all about. The attacker needs every link. You need to break only one.</p>
{viz('cykillchain')}
<p>Leave the control that works at the mail filter. The chain breaks at link 3, nobody has even seen the mail, there is nothing to clean up. Then choose the DNS filter. Now it holds until link 6. The data stays in the house, but the laptop is infected and has to be set up again. Then choose none. The wages list is gone. The earlier it breaks, the cheaper it is.</p>
{fxs(fx('Breaking several links', 'P(attack succeeds) = &Pi; (1 &minus; b<sub>i</sub>)', 'Three independent controls that each stop 70%: 0.3<sup>3</sup> = 0.027. Layers multiply.', key=True),
     fx('Coverage', 'coverage = tactics with at least one rule / 15', '9 of 15 tactics = 60%. Count techniques too, not only tactics.'))}
<p>The first card shows why you do not put everything into one link. Three controls, each stops 70 percent. That sounds like three mediocre things. But an attack has to get past all three: 0.3 × 0.3 × 0.3 = 0.027. Not even 3 percent get through. This only holds if the three do not have the same weakness. If all of them read the same list, they are blind to the same thing.</p>
<h3>The four corners</h3>
<p>In 2013 Sergio Caltagirone, Andrew Pendergast and Christopher Betz added the Diamond Model. Every event has four corners: an attacker, a tool, the infrastructure he uses, and a victim. If you know one corner, you pull on it, and the others follow. You know the server. Who else has been talking to this server? There are two more victims who do not know it yet.</p>
<h3>The big list</h3>
<p>The third is the former policeman. MITRE ATT&CK is a free collection of everything that has really been observed in attacks. At the top are the tactics, which means what the attacker wants at the moment: get in, stay, hide, steal passwords. Below them are hundreds of techniques, which means how he does it, each with a number. T1110 is trying out passwords.</p>
{table(['Model', 'Year', 'Main idea', 'Good for'], [
    ['Cyber Kill Chain', '2011', 'Seven links, break any one', 'Explaining layered defence, planning controls'],
    ['Diamond Model', '2013', 'Adversary, capability, infrastructure, victim', 'Linking events, finding more of a campaign'],
    ['MITRE ATT&amp;CK', '2013 internal, 2015 public', '15 tactics, hundreds of techniques from real cases', 'Detection coverage, hunting, red and blue teams sharing words']])}
<p>The use of the number is that two people who have never met mean the same thing. And you can lay your own detection rules on top of it.</p>
{viz('cyattackmap')}
<p>At the beginning all the boxes are grey. Then nine rules come in one after another, and each colours a box. With rule 6 something happens that you should notice: the count does not go up. Rule 5 and rule 6 both belong to stealing passwords. Two guards at the same door. At the end 8 of 15 are coloured.</p>
{run('attack_coverage')}
<p>The program prints the same as a list, 53.3 percent, and underneath it the gaps by name: scouting, preparing resources, gaining more rights, staying hidden, looking around, collecting, and taking away. The first two hardly take place in your network at all, nobody can write a rule for that. The other five are the shopping list for the next months.</p>
<p>Until early 2026 the matrix had 14 tactics. Then MITRE split one of them, &ldquo;Defense Evasion&rdquo;, into two: Stealth, not being noticed, and Defense Impairment, damaging the guards. That makes sense. Tiptoeing past the dog and poisoning the dog are not the same thing. Numbers changed too. Clearing the Windows log used to be T1070.001 and is now T1685.005. If you have rules with old numbers, you have to go through them once.</p>
<p>And do not be too pleased about a full board. A box with one rule is coloured, but underneath it there may be thirty techniques.</p>
''', kw=['Cyber Kill Chain', 'Lockheed Martin', 'Diamond Model', 'adversary', 'capability', 'infrastructure', 'victim', 'MITRE ATT&CK', 'tactics', 'techniques', 'T1110', 'coverage'])

K.lesson('share', 'Sharing intelligence: STIX, TAXII, TLP and MISP', f'''
<h3>The recipe with a condition</h3>
<p>A neighbour gives you the recipe for her plum cake. &ldquo;But not to Gerda.&rdquo; You nod. Next week Gerda has the recipe. You will never get another one from this neighbour, and not only that: she will tell the others why.</p>
<p>Sharing warnings lives on trust, and trust needs two things. You have to understand each other, and you have to stick to who may know it.</p>
<h3>The same form for everyone</h3>
<p>For understanding there is STIX, a fixed form for describing an indicator, a malware, a group and how they are connected. It is looked after by the standards body OASIS. To send it, there is TAXII. And there is a free program in which many authorities and companies collect and exchange such reports, MISP.</p>
{run('stix_share')}
<p>You see the note on the lamp post as a machine reads it. <code>type</code> says that it is an indicator. <code>pattern</code> says what to look for, a certain domain name. <code>valid_from</code> and <code>valid_until</code> say from when until when, 15 November 2026 to 13 February 2027. That is 90 days, so the best before date is printed on it. And the receiver writes underneath with whom he may share it.</p>
<h3>Five colours</h3>
{table(['TLP 2.0 label', 'Who may receive it'], [
    ['TLP:RED', 'Only the people present or named, no further sharing'],
    ['TLP:AMBER+STRICT', 'Only the recipient’s own organisation'],
    ['TLP:AMBER', 'The recipient’s organisation and its clients, on a need to know basis'],
    ['TLP:GREEN', 'The wider community, but not public channels'],
    ['TLP:CLEAR', 'Anyone, it may be published']])}
<p>This is the Traffic Light Protocol, version 2.0 from the year 2022. Red: it stays in this room. Amber with STRICT: it stays in your organisation. Amber: your organisation and those customers who need it. Green: the community, but not on the internet. Clear: everybody.</p>
<p>The colour is chosen by the one who gives it, not by the one who gets it. And if you would like to pass it on further than allowed, you ask. That takes one mail and is almost always answered with yes.</p>
<p>Why does somebody mark a warning red at all? Because the attacker reads too. If it says on the internet that server X has been recognised, he moves out this evening. Sometimes you want him to stay there a little longer, because somebody is just looking at who else is talking to him.</p>
<h3>Who is in the circle</h3>
<p>Banks, hospitals, energy suppliers and others have groups in which they warn each other, often called ISACs. The national emergency teams such as CERT-In send out warnings to everybody. It works by giving and taking. Whoever only listens and never says &ldquo;it was at our place on Tuesday&rdquo; gets the plum cake without the recipe at some point.</p>
''', kw=['STIX 2.1', 'TAXII', 'OASIS', 'MISP', 'Traffic Light Protocol', 'TLP 2.0', 'TLP:RED', 'TLP:AMBER+STRICT', 'TLP:CLEAR', 'ISAC', 'FS-ISAC', 'CERT-In advisories', 'feed quality'])

K.lesson('analysis', 'Analysis with confidence: sources, Bayes and hunting', f'''
<h3>Will it rain?</h3>
<p>You want to know whether to take the washing in. The weather app says rain. Your knee hurts. The neighbour, who always says that it will rain, says that it will rain. The swallows are flying low. What do you do with that?</p>
<p>You weigh it up. The app is right more often than not. The swallows too, a little. The neighbour says it every day, so his sentence contains nothing. And if the neighbour got his knowledge from the same app, he does not count a second time either.</p>
<p>In an analysis you do this openly, so that others can check it.</p>
<h3>Two marks for every report</h3>
<p>The first mark goes to the source, from A, completely reliable, to F, cannot be judged. The second goes to the information, from 1, confirmed by others, to 6, cannot be judged. This comes from the military and is called the Admiralty code.</p>
{table(['Admiralty source reliability', 'Information credibility'], [
    ['A completely reliable', '1 confirmed by other sources'],
    ['B usually reliable', '2 probably true'],
    ['C fairly reliable', '3 possibly true'],
    ['D not usually reliable', '4 doubtful'],
    ['E unreliable', '5 improbable'],
    ['F reliability cannot be judged', '6 truth cannot be judged']])}
<p>That the two are kept apart is the clever thing about it. A very reliable friend can pass on nonsense that he has heard somewhere: A4. An anonymous letter can be right and confirmed by three others: F1.</p>
<h3>Weighing with numbers</h3>
{run('confidence')}
<p>The question is whether an address is malicious. Before there is any report the chance is 20 percent, because one in five on this kind of list turned out to be bad. As odds that is 0.25, one to four. Then comes a reliable feed. Its report occurs four times as often with bad addresses as with good ones, so times 4: odds of 1, that is 50 percent. Then your own test environment sees how a malware calls exactly there. Times 9: odds of 9, that is 90 percent. Then comes a source about which nobody knows anything. Times 1. It stays at 90.</p>
<p>The neighbour who always says it will rain is a times 1.</p>
{fxs(fx('Bayes with odds', 'posterior odds = prior odds &times; LR<sub>1</sub> &times; LR<sub>2</sub> &times; ...', 'Prior 0.2 gives odds 0.25. After ratios 4 and 9: odds 9, so P = 0.9.', key=True),
     fx('Odds and probability', 'odds = p / (1 &minus; p), p = odds / (1 + odds)', 'odds 1 means p = 0.5.', key=True),
     fx('Letter entropy', 'H = &minus;&Sigma; p<sub>c</sub> log<sub>2</sub> p<sub>c</sub>', 'google: 1.918 bits per letter. 12 different letters: log<sub>2</sub> 12 &asymp; 3.585, the maximum for that length.'))}
<p>The cards show the two steps: change the chance into odds, multiply, change back. And the most frequent mistake is not in the calculation. It is in the word &ldquo;independent&rdquo;. Feed A and feed B both report the address. Later it turns out that B copies from A. Then you were not twice as sure. You read the same note on two lamp posts.</p>
<h3>Names that nobody would think up</h3>
<p>Some malware does not have its master&rsquo;s address written inside it. It calculates several hundred domain names every day, and the master registers one of them. If you block one, there is another tomorrow. This is called a domain generation algorithm, DGA. But such names look like it. People think up names that can be spoken.</p>
{viz('cydga')}
<p>The program measures how varied the letters are, the entropy, and adds a surcharge if vowels are almost missing or digits stand in between. <code>google.com</code> gets 1.92. <code>xkqzvbtrwplm.com</code> gets 4.58. With the threshold at 3.5 all four made up names are caught and none of the real ones.</p>
<p>Now push the threshold down to 3. <code>timesofindia.com</code> is caught, 3.19, a perfectly honest newspaper with a long name. Then push it up to 4.5. Two of the made up ones slip through, <code>bwuzhfaiyeqo.com</code> with 3.58 and <code>zzqjxkwv.com</code> with 3.75. There is no position at which everything is right for ever. You choose which mistake you would rather have.</p>
{run('dga_detect')}
<p>The table has the measurements of all ten names. Look at <code>bwuzhfaiyeqo.com</code>: 42 percent vowels, no digits, so no surcharge at all. It is caught with 3.58 against 3.5, by a hair&rsquo;s breadth. A real detector therefore also asks how old the domain is and how many machines in the house are asking for it. One single computer that wants to know two hundred names at night that do not exist needs no entropy.</p>
<h3>Going hunting</h3>
<p>With all this you can also go looking without there being an alarm. You begin with a guess: &ldquo;If somebody had settled in at our place the way it says in this report, then there would be a scheduled task with a random name.&rdquo; Then you go and look. If you find nothing, you have still gained something. You now know that you are able to see it, or you know that you are not.</p>
''', kw=['confidence', 'Admiralty code', 'source reliability', 'information credibility', 'ICD 203', 'estimative language', 'Bayes', 'likelihood ratio', 'odds', 'threat hunting', 'hypothesis', 'DGA', 'Conficker', 'entropy'])

K.lesson('versus', 'Kinds of intelligence sources compared', f'''
<h3>Whom do you ask when you are in a strange town?</h3>
<p>You can look out of the hotel window. That is most certainly right, but you only see one street. You can buy a travel guide. You can read what strangers write on the internet. You can go to the tourist office. Or you ask somebody who lives here. Nobody asks only one.</p>
{versus('Where intelligence comes from', ['', 'Own telemetry', 'Commercial feeds', 'Open source (OSINT)', 'Government and CERTs', 'Sharing groups (ISACs)'], [
    ['Relevance to you', 'Highest', 'Medium', 'Low to medium', 'Medium', 'High for your sector'],
    ['Cost', 'Staff time', 'High', 'Free', 'Free', 'Membership fee'],
    ['Speed', 'Real time', 'Fast', 'Varies', 'Can be slower', 'Fast within members'],
    ['Main risk', 'Sees only what reached you', 'False positives, duplicates', 'Noise, unverified claims', 'Broad, generic advice', 'Depends on members sharing']],
    'Start from your own logs, add CERT-In and sector sharing, and pay for commercial feeds only when you can show they produce detections you would otherwise miss.')}
<p>The first column is the window. What turned up in your own log concerns you, without any doubt. But it only shows what got as far as you. That is why the last row says it: every source has a blind spot, and they are in different places.</p>
<p>For the order there is a simple rule. First your own logs, because otherwise you cannot even check a warning. Then what is free and comes from people who know what they are doing: the national emergency team, the group of your branch. And bought feeds only when you can say what they would have found last quarter that the others did not find. This is easy to test. Most providers let you try for a month. Lay the list over your old logs and count.</p>
''', kw=['comparison', 'OSINT', 'commercial feeds', 'telemetry', 'CERT-In', 'ISAC'])

K.lesson('levels', 'From beginner to expert', f'''
<p>A child learns: do not go with a stranger, not even if he has a puppy. That is threat intelligence of the best kind. It does not describe the man, it describes the trick.</p>
{ladder(
    '<p>Defenders tell each other about tricks and bad websites they have seen, so others can block them early, like neighbours warning each other about a thief in the area.</p>',
    '<p>The intelligence cycle and four levels, IOCs and their decay, Pyramid of Pain, Kill Chain, Diamond Model, ATT&amp;CK coverage, STIX and TLP 2.0, Admiralty code, Bayes with odds, DGA scoring.</p>',
    '<p>Run a threat intelligence programme: collection plans, MISP, feed scoring, hunts from hypotheses, finished reports with estimative language, and sharing with ISACs and CERT-In.</p>',
    '<p>Attribution and its limits, campaign clustering, graph analytics over infrastructure, measuring the value of intelligence, and machine learning for domain and URL classification that resists evasion.</p>')}
{grow('Explain why sharing warnings about attackers helps everyone.',
      'Match indicators, map coverage and judge confidence with numbers.',
      'Run an intelligence and hunting programme for an organisation.')}
''', kw=['beginner', 'expert', 'attribution', 'campaign tracking'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the ferry offices of Nafplio</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Nafplio in Greece there are nine small offices that sell boat trips and tickets for the islands. They are competitors. They greet each other, and that is all. In May at the office of Despina a mail comes in: a travel agency from Vienna is asking for a group booking, 38 people, list attached. Despina opens the list. It does not open properly. In the evening somebody has sent invoices with a different account number from her mailbox.</p>
<p>Her nephew Aris cleans it up over the weekend. Then he says: &ldquo;They wrote to all nine of you.&rdquo; &ldquo;I am not telling Kostas that this happened to me,&rdquo; says Despina. Aris makes a suggestion. She only says what came, not what happened.</p>
<p>On Monday she stands in Kostas&rsquo;s office with a sheet of paper. A travel agency from Vienna. 38 people. The list does not open. Kostas goes pale. He has the mail in his inbox and wanted to answer it after his coffee.</p>
<p>The nine agree on a sheet that is passed on. At first it says only &ldquo;Vienna, 38 people&rdquo;. Two weeks later comes a mail from Lyon, 42 people. Nobody recognises it. The office by the fountain is caught. Aris crosses out &ldquo;Vienna&rdquo; and writes: &ldquo;A group that we do not know, that is in a hurry, and a list as an attachment that has to be opened to see the names.&rdquo; After that come Turin, Kraków and Bristol. None of them gets through.</p>
<p>Then they argue. Kostas has shown the sheet to his brother in law, who has an office in another port and tells it to everybody. Two days later the mails have a link instead of an attachment. It may be a coincidence. Despina draws two boxes on the sheet: &ldquo;only us nine&rdquo; and &ldquo;may be passed on&rdquo;. From then on somebody ticks one every time.</p>
<p>In July, somebody reports a telephone number from which strange calls come. Three offices block it. In September a regular customer from Patras complains that he cannot get through any more. He has a new number, and it is this one. Aris adds a column for the date. Numbers are crossed out after a month.</p>
<p>In the autumn, Despina tells the others what happened to her in May. Kostas says nothing for a moment. Then he tells what happened to him in the year before.</p>
<h3>A wrong belief: &ldquo;We need more feeds&rdquo;</h3>
<p>A company subscribes to five lists with four million clues. The SIEM reports 900 matches a day. 890 of them are flower shops. The analysts close them unread. Among the remaining ten was the real one.</p>
<p>More caps do not help. What helps is a question (&ldquo;How would somebody get at our payments?&rdquo;), a few sources that are checked, a date on every clue, and somebody who counts at the end of the month what it was good for. If a source has not found anything real in three months, you cancel it, no matter how impressive its number is.</p>
<h3>What you should take with you</h3>
<ul><li>Knowledge is what helps somebody decide. Everything else is a list.</li><li>The higher up in the pyramid, the more it hurts him. Describe the trick, not the cap.</li><li>Clues go off. Addresses in weeks, files in years.</li><li>An early link that breaks is a cheap one.</li><li>Numbers from ATT&CK make sure that everybody means the same thing. A coloured box is a start.</li><li>Say how sure you are, and do not count the same source twice.</li><li>The one who gives decides who may know it.</li></ul>
<p>Something for today: think of the last false message you received, the parcel, the bank, the grandchild with a new number. Write one sentence for your family that would also fit the next one, although it will look quite different. If a name or a number appears in it, it is still a cap.</p>
{recap([
    '<b>Intelligence</b>: checked knowledge that supports a decision. Cycle: direction, collection, processing, analysis, dissemination, feedback. Levels: strategic, operational, tactical, technical.',
    '<b>Indicators</b>: hashes, IPs, domains, artefacts, tools, TTPs. Pyramid of Pain (Bianco 2013): higher hurts the attacker more. Decay U = 2<sup>&minus;t/h</sup>, give expiry dates.',
    '<b>Models</b>: Kill Chain (2011, 7 links), Diamond (2013, 4 corners), ATT&amp;CK (15 tactics, technique IDs). Layers multiply: &Pi;(1 &minus; b<sub>i</sub>).',
    '<b>Sharing</b>: STIX 2.1 objects over TAXII, MISP, TLP 2.0 (RED, AMBER+STRICT, AMBER, GREEN, CLEAR), ISACs, CERT-In.',
    '<b>Analysis</b>: Admiralty A to F and 1 to 6, estimative words, Bayes with odds and likelihood ratios, no double counting. Hunting from hypotheses. DGA scoring (Conficker).'],
    'Security Operations 2.2: cloud security, the shared responsibility model and the mistakes behind most cloud breaches.')}
{files('Three tasks: count log lines that match indicators, tactic coverage, and Bayes updating with likelihood ratios.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which indicator is easiest for an attacker to change?', ['Their TTPs', 'A file hash', 'Their tools', 'Their way of working'], 1, 'Bottom of the pyramid.', 'Changing one byte of a file gives a new hash.')
K.quiz('e', 'How many tactics does the MITRE ATT&amp;CK Enterprise matrix have?', ['7', '10', '15', '20'], 2, 'From reconnaissance to impact.', 'Hundreds of techniques sit under those 15 tactics. It was 14 until 2026, when Defense Evasion was split into Stealth and Defense Impairment.')
K.quiz('e', 'What does TLP:CLEAR mean?', ['Do not share', 'Anyone may see it, it can be published', 'Only your team', 'Only the police'], 1, 'Open.', 'It replaced TLP:WHITE in TLP 2.0.')
K.quiz('e', 'Raw data becomes intelligence when', ['It is large', 'It is checked, explained and useful for a decision', 'It is encrypted', 'It is old'], 1, 'Decision.', 'A list of a million IPs is data, not intelligence.')
K.quiz('m', 'In the Cyber Kill Chain, why is breaking an early link better?', ['It is required by law', 'Less of the attack has happened, so there is less harm and clean up', 'Later links cannot be broken', 'It is cheaper to buy'], 1, 'Earlier, less harm.', 'Stopping delivery means nothing was installed.')
K.quiz('m', 'What are the four corners of the Diamond Model?', ['CIA plus audit', 'Adversary, capability, infrastructure, victim', 'Detect, protect, respond, recover', 'Hash, IP, domain, tool'], 1, 'Four corners.', 'Knowing one corner helps find the others.')
K.quiz('m', 'Why give IP address indicators a short expiry?', ['IPs are long', 'Cloud addresses are reused by innocent owners within days', 'IPs are encrypted', 'Feeds cost money'], 1, 'Reuse.', 'Old IP indicators cause false alarms.')
K.quiz('m', 'On the Admiralty scale, what does B2 mean?', ['Unreliable, false', 'Usually reliable source, probably true information', 'Confirmed by the government', 'Second hand rumour'], 1, 'Letter for source, number for information.', 'A to F for the source, 1 to 6 for the information.')
K.quiz('m', 'What format is STIX 2.1 written in?', ['XML only', 'JSON', 'CSV', 'PDF'], 1, 'Modern web format.', 'STIX 1.x used XML. TAXII carries STIX over HTTPS.')
K.quiz('h', 'Two feeds both report an IP, but feed B copies feed A. How should Bayes treat them?', ['Multiply both ratios', 'As one source, because they are not independent', 'Ignore both', 'Add the ratios'], 1, 'Independence.', 'Double counting makes you far too confident.')
K.quiz('h', 'Three independent controls each stop 70% of attacks. What share gets past all three?', ['30%', '2.7%', '0.9%', '70%'], 1, 'Multiply the passes.', '0.3 &times; 0.3 &times; 0.3 = 0.027.')
K.quiz('h', 'Why does detecting TTPs cause the attacker more pain than blocking IPs?', ['TTPs are secret', 'Changing how they work takes much more time and money than renting a new server', 'IPs cannot be blocked', 'TTPs are hashed'], 1, 'Cost to change.', 'Top of the Pyramid of Pain.')
K.quiz('h', 'Conficker made up to 50000 domains a day. How did defenders block it?', ['Blocked each domain after it was used', 'Reverse engineered the algorithm and blocked or registered future domains in advance', 'Turned off DNS', 'Paid the authors'], 1, 'Predict.', 'The Conficker Working Group coordinated with registries worldwide.')
K.quiz('x', 'In the style of a CMU 18-731 question: prior 1%, a source reports malicious with P(report | bad) = 0.9 and P(report | benign) = 0.1. Posterior?', ['90%', 'About 8.3%', '50%', '1%'], 1, 'LR = 9.', 'odds 1/99 &times; 9 = 0.0909, p = 0.0833. A good source on a rare event still leaves doubt.')
K.quiz('x', 'In the style of an Oxford security question: the highest letter entropy a 12 character string can have is', ['12 bits per letter', 'log<sub>2</sub> 12 &asymp; 3.585 bits per letter', '8 bits per letter', '1 bit per letter'], 1, 'All letters different.', 'Maximum entropy is log<sub>2</sub> n when all n symbols differ.')

K.calc('e', 'Rules cover 9 of 15 ATT&amp;CK tactics. Coverage as a percent?', '60', 'Divide and times 100.', ['9 / 15 = 0.6.', 'Times 100.', eq('60%')], check=60)
K.calc('e', 'Prior chance 0.2. What are the odds?', '0.25', 'p / (1 &minus; p).', ['1 &minus; 0.2 = 0.8.', '0.2 / 0.8.', eq('0.25')], check=0.25)
K.calc('e', 'Letter entropy of "abcd"?', '2', 'log<sub>2</sub> 4.', ['Four different letters, each p = 1/4.', 'H = log<sub>2</sub> 4.', eq('2 bits per letter')], check=2)
K.calc('m', 'Prior 0.2, then one report with likelihood ratio 4. Posterior probability?', '0.5', 'Odds times ratio.', ['Prior odds 0.25.', '0.25 &times; 4 = 1.', eq('p = 1 / 2 = 0.5')], check=0.5)
K.calc('m', 'Then a second independent report with ratio 4. Posterior probability?', '0.8', 'Odds 4.', ['Odds 1 &times; 4 = 4.', 'p = 4 / 5.', eq('0.8')], check=0.8)
K.calc('m', 'An IP indicator has a half life of 7 days. Usefulness after 14 days?', '0.25', 'Two halvings.', ['14 / 7 = 2 half lives.', '2<sup>&minus;2</sup>.', eq('0.25')], check=0.25)
K.calc('m', 'Half life 7 days. After how many days is usefulness below 0.1? Round to 2 decimals.', '23.25', 'h log<sub>2</sub> 10.', ['Solve 2<sup>&minus;t/7</sup> = 0.1.', 't = 7 &times; log<sub>2</sub> 10 = 7 &times; 3.3219.', eq('&asymp; 23.25 days')], check=round(7 * math.log2(10), 2))
K.calc('m', 'A DGA makes 50000 domains a day. How many in a year of 365 days?', '18250000', 'Multiply.', ['50000 &times; 365.', 'Each one would need blocking.', eq('18250000')], check=50000 * 365)
K.calc('m', 'Three independent controls stop 70% each. Chance an attack passes all? Round to 3 decimals.', '0.027', '0.3<sup>3</sup>.', ['Each lets through 0.3.', 'All three: 0.3 &times; 0.3 &times; 0.3.', eq('0.027')], check=0.027)
K.calc('h', 'Letter entropy of "google"? Round to 3 decimals.', '1.918', 'g and o twice, l and e once.', ['p = 1/3, 1/3, 1/6, 1/6.', 'H = 2 &times; (1/3)(1.585) + 2 &times; (1/6)(2.585).', eq('&asymp; 1.057 + 0.862 = 1.918')], check=round(1.9182958340544896, 3))
K.calc('h', 'A feed of 10000 IPs, 2% belong to shared hosting used by many good sites. How many blocks could hit good sites?', '200', 'Share of the feed.', ['2% = 0.02.', '0.02 &times; 10000.', eq('200 risky blocks')], check=200)
K.calc('h', 'Prior odds 0.25 and ratios 4, 9 and 1. Final probability? Round to 2 decimals.', '0.9', 'Multiply the odds.', ['0.25 &times; 4 &times; 9 &times; 1 = 9.', 'p = 9 / 10.', eq('0.9')], check=0.9)
K.calc('x', 'Prior 0.01, P(report | bad) = 0.9, P(report | benign) = 0.1. Posterior? Round to 4 decimals.', '0.0833', 'Bayes.', ['Top: 0.9 &times; 0.01 = 0.009.', 'Bottom: 0.009 + 0.1 &times; 0.99 = 0.108.', eq('0.009 / 0.108 &asymp; 0.0833')], check=round(0.009 / 0.108, 4))
K.calc('x', 'Maximum letter entropy for a 12 letter string? Round to 3 decimals.', '3.585', 'log<sub>2</sub> 12.', ['All 12 letters different.', 'Each p = 1/12.', eq('log<sub>2</sub> 12 &asymp; 3.585')], check=round(math.log2(12), 3))

K.assign('count_matches', 'e', 'Count log lines that match indicators',
         '<p>Write <code>count_matches(lines, iocs)</code> that returns how many lines contain at least one of the indicator strings.</p>',
         '''
def count_matches(lines, iocs):
    # your code here
    pass
''', [('count_matches(["a 1.2.3.4", "b evil.example", "c ok"], ["1.2.3.4", "evil.example"])', 2), ('count_matches(["x 1.2.3.4 evil.example"], ["1.2.3.4", "evil.example"])', 1), ('count_matches([], ["1.2.3.4"])', 0), ('count_matches(["clean"], [])', 0)],
         '''
def count_matches(lines, iocs):
    count = 0
    for line in lines:
        for ioc in iocs:
            if ioc in line:
                count += 1
                break
    return count
''', 'For each line, stop at the first indicator found, so a line counts once.', '<p>Real SIEMs match on parsed fields, not raw text, so that an IP inside a longer number does not match by mistake.</p>')
K.assign('tactic_coverage', 'm', 'ATT&amp;CK tactic coverage',
         '<p>rules is a list of tactic names, one per rule (a tactic may repeat). Write <code>tactic_coverage(rules, total=15)</code> that returns the percent of tactics with at least one rule, rounded to 1 decimal.</p>',
         '''
def tactic_coverage(rules, total=15):
    # your code here
    pass
''', [('tactic_coverage(["Execution", "Impact"])', 13.3), ('tactic_coverage(["Execution", "Execution"])', 6.7), ('tactic_coverage([])', 0.0), ('tactic_coverage(["A", "B", "C", "D"], total=4)', 100.0)],
         '''
def tactic_coverage(rules, total=15):
    covered = len(set(rules))
    return round(covered / total * 100, 1)
''', 'A set removes repeats. Divide by the total and turn it into a percent.', '<p>Counting techniques gives a much harder and more honest picture, since a tactic can have dozens of techniques.</p>')
K.assign('posterior', 'h', 'Bayes with likelihood ratios',
         '<p>Write <code>posterior(prior, ratios)</code> that turns the prior probability into odds, multiplies by every likelihood ratio, turns the odds back into a probability and returns it rounded to 4 decimals.</p>',
         '''
def posterior(prior, ratios):
    # your code here
    pass
''', [('posterior(0.2, [4])', 0.5), ('posterior(0.2, [4, 4])', 0.8), ('posterior(0.2, [4, 9, 1])', 0.9), ('posterior(0.01, [9])', 0.0833), ('posterior(0.5, [])', 0.5)],
         '''
def posterior(prior, ratios):
    odds = prior / (1 - prior)
    for ratio in ratios:
        odds = odds * ratio
    return round(odds / (1 + odds), 4)
''', 'odds = p / (1 &minus; p), multiply, then p = odds / (1 + odds).', '<p>Working in odds turns Bayes’ rule into plain multiplication, which is why analysts and spam filters like it.</p>')

K.must('Intelligence', 'Checked knowledge for a decision. Cycle: direction, collection, processing, analysis, dissemination, feedback. Strategic, operational, tactical, technical. FireEye found SolarWinds (Dec 2020).')
K.must('Indicators', 'IOCs: hash, IP, domain, artefacts, tools, TTPs. Pyramid of Pain (Bianco 2013): higher costs the attacker more. U(t) = 2<sup>&minus;t/h</sup>, retire at t = h log<sub>2</sub>(1/U<sub>min</sub>).')
K.must('Models', 'Kill Chain (Lockheed Martin 2011): recon, weaponise, deliver, exploit, install, C2, actions. Diamond (2013): adversary, capability, infrastructure, victim. ATT&amp;CK: 15 tactics, IDs like T1110.')
K.must('Sharing', 'STIX 2.1 (JSON) over TAXII, MISP. TLP 2.0 (FIRST 2022): RED, AMBER+STRICT, AMBER, GREEN, CLEAR. ISACs, CERT-In. Test feeds before auto blocking.')
K.must('Confidence', 'Admiralty A to F source, 1 to 6 information. ICD 203 words. Posterior odds = prior odds &times; &Pi; LR. Independent sources only. Layers: P(pass) = &Pi;(1 &minus; b<sub>i</sub>).')
K.must('Hunting and DGA', 'Hypothesis from intel, search, then a new rule. DGA: entropy, few vowels, digits, domain age. Conficker up to 50000 domains a day, blocked by predicting the algorithm.')

T = K.topic(
    slug='cy-threatintel', topic='cy-threatintel', step=(2, 'Intelligence, cloud and governance', 'cy-o2', 'Learning about attackers before they arrive, securing the cloud, and the rules, risk methods and laws that guide security work.', 'Advanced'),
    title='Threat intelligence: knowing the attacker', short='Threat intelligence', badge='2.1', minutes=70,
    lead='How defenders learn about attackers and use that knowledge: the intelligence cycle and its four levels, indicators and the Pyramid of Pain, the Cyber Kill Chain, the Diamond Model and MITRE ATT&amp;CK, sharing with STIX, TAXII and TLP 2.0, judging confidence with the Admiralty code and Bayes, and hunting, including spotting machine made domains.',
    desc='threat intelligence, intelligence cycle, strategic, operational, tactical, technical, IOC, indicator of compromise, Pyramid of Pain, Bianco, TTPs, Cyber Kill Chain, Lockheed Martin, Diamond Model, MITRE ATT&CK, tactics, techniques, coverage, STIX 2.1, TAXII, MISP, TLP 2.0, ISAC, CERT-In, Admiralty code, ICD 203, Bayes, likelihood ratio, odds, threat hunting, DGA, Conficker, entropy, indicator decay',
    summary='The intelligence cycle, IOCs and the Pyramid of Pain, Kill Chain, Diamond and ATT&amp;CK, STIX and TLP, confidence with Bayes, hunting and DGAs.',
    keywords=['threat intelligence', 'IOC', 'Pyramid of Pain', 'Kill Chain', 'Diamond Model', 'MITRE ATT&CK', 'STIX', 'TLP', 'Admiralty', 'Bayes', 'DGA'],
    recap='<p>Turn data into decisions, detect behaviour rather than throwaway clues, describe attacks in shared words, share under clear rules, and always say how sure you are.</p>',
    added='2026-11-15')
