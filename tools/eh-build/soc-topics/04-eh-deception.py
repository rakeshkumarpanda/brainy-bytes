# SOC 1.4: deception, honeypots and honeytokens. Checked against Clifford Stoll's account in The Cuckoo's Egg (1989)
# of tracing an intruder at Lawrence Berkeley Laboratory in 1986 after a 75 cent accounting difference, using decoy
# files to keep the intruder connected, the Honeynet Project (founded 1999), MITRE Engage (2022, the successor to
# MITRE Shield), Thinkst's free Canarytokens service and the open source OpenCanary, the Cowrie SSH and Telnet
# honeypot, Deutsche Telekom Security's T-Pot platform, Microsoft guidance on honey accounts and Defender for
# Identity honeytoken tags, and ATT&CK entries T1021, T1552, T1087 and T1018.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-deception')
K = Kit()

K.code('odds', r'''
# If an intruder looks at m of N hosts at random and d of them are decoys, what is the chance they touch at least one?
from math import comb

N = 200                      # hosts on the network, decoys included
for d in (0, 2, 5, 10):
    row = []
    for m in (5, 20, 50):
        p_miss = comb(N - d, m) / comb(N, m)       # every visited host is a real one
        row.append(f"m={m:2}: {1 - p_miss:6.1%}")
    print(f"{d:2} decoys  ", "   ".join(row))
''')

K.code('tokens', r'''
# Honeytokens: give every placement its own unique fake secret, so an alert also says WHERE it was found (made up)
import hashlib

places = ["finance share /Q4/passwords.xlsx", "laptop PC-12 browser bookmarks", "old wiki page 'server list'",
          "git repo infra-scripts config.yml"]
tokens = {}
for p in places:
    tok = "AKIAFAKE" + hashlib.sha256(p.encode()).hexdigest()[:12].upper()      # looks like a cloud key, works nowhere
    tokens[tok] = p
    print(f"{tok}  placed in: {p}")

seen_in_cloud_log = "AKIAFAKE" + hashlib.sha256(b"git repo infra-scripts config.yml").hexdigest()[:12].upper()
print("\nALERT: someone tried", seen_in_cloud_log)
print("It was planted in:", tokens[seen_in_cloud_log], "-> that repository has leaked or been read by an intruder")
''')

K.code('honey_account', r'''
# A honey account in Active Directory: attractive name, never used, so any event about it is an alert (made up events)
HONEY = {"svc_sql_admin_old"}
events = [("4624", "asha", "PC-12"), ("4768", "svc_sql_admin_old", "PC-31"), ("4625", "ravi", "PC-07"),
          ("4769", "svc_sql_admin_old", "PC-31"), ("4624", "it_meena", "SRV07")]
NAMES = {"4624": "sign in", "4625": "failed sign in", "4768": "Kerberos ticket requested", "4769": "service ticket requested"}
for eid, acct, host in events:
    if acct in HONEY:
        print(f"ALERT {eid} {NAMES[eid]} for honey account {acct} from {host} -> investigate {host} now")
print("Normal work never touches this account, so false alarms are very rare.")
''')

K.code('honeypot_log', r'''
# What an internet facing SSH honeypot records (made up Cowrie style events, documentation addresses)
import json
from collections import Counter

lines = [
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "root"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "admin"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "198.51.100.9", "username": "pi"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "192.0.2.15", "username": "root"}',
    '{"eventid": "cowrie.login.failed", "src_ip": "203.0.113.7", "username": "ubuntu"}',
]
events = [json.loads(l) for l in lines]
users = Counter(e["username"] for e in events)
ips = Counter(e["src_ip"] for e in events)
print("usernames tried:", users.most_common())
print("busiest sources:", ips.most_common(2))
print("Lesson for your real servers: no root sign in, no default accounts such as pi, keys only.")
''')

K.code('precision', r'''
# Why decoy alerts are so valuable: compare their precision with a normal behaviour rule (worked example)
rules = {"behaviour rule: odd admin tool use": (400, 6), "decoy file server touched": (3, 3), "honey account used": (2, 2)}
for name, (alerts, real) in rules.items():
    print(f"{name:38} alerts {alerts:3}, real {real}, precision {real / alerts:.0%}")
print("Decoys do not replace rules, but almost every decoy alert deserves immediate attention.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why set traps for intruders', f'''
<h3>Flour on the lid of the biscuit tin</h3>
<p>Every evening biscuits are missing. Nobody was there. The father could sit up all night and watch the kitchen. Everybody goes into the kitchen, for water, for the cat. He would have to think about each one, &ldquo;Is it this one?&rdquo;</p>
<p>Instead he dusts a little flour on the lid. In the morning somebody has white fingers. The flour asks no questions, and it does not make mistakes. Nobody has any reason for touching this lid at night other than the one.</p>
<p>This is the whole idea of deception. Everywhere else one searches for something bad among a million good things. Here one puts something down with which nobody has any honest business. After that every touch counts.</p>
{risk('Without deception, an intruder who moves quietly using normal tools can explore for days. Decoys give defenders a high confidence alarm early in that exploration, before real data is reached.')}
{wwh('Deception means placing decoys, such as fake servers, files, credentials and accounts, that raise an alert when touched.',
     'Honest users never touch them, so alerts are almost never false, and intruders exploring a network often trip them early.',
     'Place a few realistic decoys and honeytokens where an intruder would look, connect them to the SIEM, keep them believable, and practise the response.')}
<h3>75 cents</h3>
<p>In 1986 the astronomer Clifford Stoll was looking after computers at a laboratory in Berkeley, because there was no money for astronomy just then. In the accounts 75 cents were missing. He could have rounded it up. Instead he looked for it, and at the end of it there was somebody who had been going in and out at night and was looking for military documents.</p>
<p>One wanted to trace the line, but he always hung up too soon. So Stoll wrote stories. A made-up project with a secretary, forms, and long, boring reports. The stranger was delighted and read for hours. That was long enough. The trail led to Hanover. He had read his way into a trap that was made of nothing but dull office paper.</p>
{viz('ehdecoy')}
<h3>Which visit is it</h3>
<p>In the animation somebody is sitting on a laptop and is looking around. PC-03, SQL-TEST, PC-02. Each of these visits looks like ordinary work. No rule strikes, and it is right not to. With the fifth he gets to <code>FS-OLD</code>. This one is made of cardboard. At this moment it is clear that somebody is walking around here.</p>
<p>Move the regulator to zero. He reaches the real data, and nobody knows anything. Then to three. The second visit already hits. The decoys have not become better, there are only more of them.</p>
''', kw=['deception', 'decoys', 'honeypot', 'honeytoken', 'honey account', 'Clifford Stoll', 'The Cuckoo’s Egg', 'Lawrence Berkeley Laboratory', 'high confidence alerts'])

K.lesson('kinds', 'Kinds of deception', f'''
<h3>From the scarecrow to the dummy flat</h3>
{table(['Kind', 'Example', 'Effort', 'What an alert means'], [
    ['Low interaction honeypot', 'OpenCanary pretending to be a file server', 'Low', 'Something on the network is exploring'],
    ['High interaction honeypot', 'A real, isolated server watched closely', 'High', 'Detailed view of an intruder’s actions'],
    ['Honeytoken: fake cloud key', 'A key in a config file that works nowhere', 'Very low', 'That file was read by someone it should not have been'],
    ['Honeytoken: document', 'A Word file that contacts a server when opened', 'Very low', 'Someone opened a file they had no reason to'],
    ['Honey account', 'An AD account with an attractive name, never used', 'Low', 'Someone is using or testing stolen or listed credentials'],
    ['Internet honeypot', 'Cowrie on a public address', 'Medium', 'Who scans the internet, and what they try']])}
<h3>Little effort first</h3>
<p>One can build a complete false flat with furniture, letters in the letter box and a light that goes on in the evening. This teaches you a lot about the burglar, how he goes about it, what he looks at first. But one has to make sure that he cannot get from there into the real flat, and somebody has to be watching all the time. This is for people whose profession it is.</p>
<p>Or one puts an envelope in a drawer, on which there stands &ldquo;Bank details&rdquo;, and if it is opened, a bell rings at your place. This takes five minutes. In the table it is the honeytoken. For most companies the second and the fourth line are all they will ever need.</p>
<p>The nicest thing about a false key for the cloud is that it cannot do anything. It opens nothing. Whoever tries it out has done no damage and has told you that they are there, and from where.</p>
''', kw=['honeypot', 'low interaction', 'high interaction', 'honeytoken', 'canary token', 'honey account', 'honeynet', 'Honeynet Project', 'OpenCanary', 'Cowrie'])

K.lesson('place', 'Where to place decoys', f'''
<h3>Where would you look</h3>
<p>You are in a strange house and are looking for the jewellery. Not in the garage. In the bedroom, second drawer. Everybody looks there. So the flour has to be there.</p>
<p>In a network somebody first looks at the list of all servers. Then the shared folders. Then everything that has &ldquo;password&rdquo;, &ldquo;admin&rdquo; or &ldquo;backup&rdquo; in its name. Then small scripts, in which people are fond of forgetting keys. Put your decoys there, where a curious person comes past, and not where there is room.</p>
{run('odds')}
<h3>How probable is a hit</h3>
<p>A network with 200 computers, and five of them are decoys. If somebody visits 20 of the 200 by chance, then they touch at least one with a probability of 41 percent. With 50 it is 77.</p>
{eq('P(touch at least one decoy) = 1 &minus; C(N &minus; d, m) / C(N, m)')}
<p>The formula calculates the opposite and subtracts it from one. &ldquo;How probable is it that all the visits go past the decoys?&rdquo; With ten decoys and 50 visits this is only 5 percent.</p>
<p>And this is the bad case, in which he goes about it blindfolded. Nobody does. If a decoy is called <code>FS-FINANCE-OLD</code>, then he will not visit it as his fiftieth but as his third.</p>
{run('tokens')}
<h3>Each envelope has a number</h3>
<p>Four false keys, and each is a different one. One lies in a table for the finance department, one in the browser of a laptop, one on an old page of the wiki, one in a repository. Beside each it is noted where it lies.</p>
<p>Then somebody tries out the one with <code>06E9</code>. Now one does not only know that somebody is there. One knows where they have been reading, in the repository with the scripts. If one had used the same key four times, one would now be standing there and guessing. This little bit of bookkeeping turns an alarm into a signpost.</p>
{steps('Placing a decoy well', ['Pick a spot an intruder would explore, such as a server list, a share or a script.',
       'Make the decoy believable: realistic name, contents and age.',
       'Give each placement a unique token, so an alert also tells you where it was found.',
       'Connect the alert to the SIEM with a high priority.',
       'Tell only the people who need to know, and record every decoy in a private register.'])}
<h3>It has to look tired</h3>
<p>A new folder called <code>TOP SECRET PASSWORDS</code> with today&rsquo;s date is not believed by anybody. Real things are boring. <code>backup_old_2</code>, last changed in 2021, with a spelling mistake in it. Take a real example from your own house and copy its shabbiness.</p>
<h3>Looking after them</h3>
<p>A decoy that was placed three years ago and that nobody has thought of since is probably dead. The server was moved, the alert goes to somebody who has left, the certificate has expired. It is still standing there and gives everybody a good feeling.</p>
<p>So once a quarter somebody goes round and touches each of them on purpose. Does the bell ring? With whom? How long did it take? This is ten minutes for each decoy. Do not announce it to the people who receive the alerts. Then you find out two things at the same time, whether the flour is still on the lid, and whether anybody looks at the fingers in the morning.</p>
''', kw=['decoy placement', 'believability', 'unique tokens', 'probability', 'combinations', 'lateral movement', 'discovery', 'decoy register'])

K.lesson('accounts', 'Honey accounts and credentials in Active Directory', f'''
<h3>The colleague who does not exist</h3>
<p>In the staff list there is a Mr Petersen. Technician, second floor, extension 219. Nobody has ever seen him, for he does not exist. If somebody calls and says, &ldquo;I spoke with Mr Petersen yesterday,&rdquo; then one knows a great deal about this caller.</p>
<p>In the register of the company one creates such an account. It gets a name that sounds promising, <code>svc_sql_admin_old</code>. A password that nobody knows. And no rights at all, so that nothing happens even if everything goes wrong.</p>
{run('honey_account')}
<h3>Two lines from PC-31</h3>
<p>Somebody has asked for a ticket for this account. Nobody works with it. So <code>PC-31</code> is the place where somebody is sitting, or where something is running that does not belong there. One does not have to look for anything else first. One goes to PC-31.</p>
<p>There is one harmless possibility that one should know. Some programs for tidying up go through all the accounts in turn, once a quarter. Then it rings as well. Write down these programs beforehand, otherwise in March you will wake up half of the department.</p>
<p>And tell the two or three people who look after the register. Not everybody. But if nobody knows, then one day a diligent colleague will tidy up Mr Petersen.</p>
''', kw=['honey account', 'Active Directory', 'event 4768', 'event 4769', 'event 4625', 'Defender for Identity honeytoken', 'fake credentials', 'no rights'])

K.lesson('internet', 'Internet facing honeypots and what they teach', f'''
<h3>A letter box on the main road</h3>
<p>One can also put a decoy outside, on the open internet, where everybody comes past. There it is no use as an alarm. It rings all the time. But it teaches you what the weather is like out there.</p>
{run('honeypot_log')}
<h3>What they try</h3>
<p><code>root</code> twice, <code>admin</code>, <code>pi</code>, <code>ubuntu</code>. These are the names that everybody tries who tries doors. <code>pi</code> is the user of a small hobby computer. So somewhere there are enough of them on which nobody has changed anything for it to be worthwhile.</p>
<p>This list is the most honest consultant that you can have, and it costs nothing. It says, &ldquo;This is precisely what is being tried on your real servers as well, tonight.&rdquo; If root cannot log in with you and there are only keys, then the whole list is noise.</p>
{note('A honeypot must never be used to attack back, and data it records may include personal data about the people connecting. Ask your legal or privacy team before running one, and keep it isolated from everything else.', 'warn')}
<h3>Never in your own house</h3>
<p>Such a thing belongs with some provider, on a machine of its own, that has nothing to do with yours. You are inviting burglars to come in. You do not do that in your own hallway, not even if the hallway is made of cardboard. And ask the provider beforehand. Some of them do not allow it.</p>
''', kw=['internet honeypot', 'Cowrie', 'T-Pot', 'SSH honeypot', 'scanning', 'default accounts', 'isolation', 'no hack back', 'privacy', 'legal'])

K.lesson('engage', 'MITRE Engage and planning deception', f'''
<h3>What does one actually want to achieve</h3>
<p>One can lay a trap in order to scare somebody off, in order to notice them, or in order to observe them. These are three different traps. For the first a sign is enough. For the second a bell. For the third one needs patience, a lawyer and a very good lock on the door behind.</p>
{run('precision')}
<h3>Two percent and one hundred</h3>
<p>A good behaviour rule, 400 alerts, six real. The decoy server, three alerts, all three real. The honey account, two of two.</p>
<p>With the first one somebody sits there all day long and sorts. With the others one jumps up. Both are needed, since the decoy only sees somebody who touches it. Whoever happens to go straight to the goal gets past it. But for the ratio of effort to benefit there is nothing better in this whole section.</p>
{versus('Detection rules and decoys', ['', 'Behaviour rules', 'Decoys'], [
    ['False alarms', 'Some, needs tuning', 'Almost none'],
    ['What they cover', 'Many kinds of activity', 'Only what touches the decoy'],
    ['Effort', 'Ongoing writing and tuning', 'Small setup, occasional refresh'],
    ['Best use', 'Broad coverage', 'High confidence early warning']],
    'Use both. Decoys are a cheap, reliable extra layer.')}
<h3>Is that allowed</h3>
<p>In one&rsquo;s own network, yes. One is not luring anybody in, they are already inside. One does not write anything on it that would be a trap for honest people. A folder &ldquo;Christmas bonuses 2026&rdquo; is opened by half of the staff, and then you have caught 40 people who were curious and nobody who was dangerous. That was not flour on the biscuit tin, it was flour on the door handle.</p>
<h3>Curiosity is not a crime</h3>
<p>Sooner or later one of your own people will touch a decoy. Somebody was looking for an old file and clicked their way through the folders. The alert is loud, and two people from security are standing beside the desk.</p>
<p>How this conversation goes decides a lot. &ldquo;This is a trap that we set for burglars. You have just shown us that it works, thank you. How did you come across it?&rdquo; Then the colleague laughs and tells everybody at lunch, and nobody knows precisely where the others are. If on the other hand somebody is treated like a suspect, then from the next day onwards half of the company will be afraid of opening a folder. Then you have caught nobody and have lost something.</p>
''', kw=['MITRE Engage', 'MITRE Shield', 'adversary engagement', 'denial', 'deception planning', 'precision', 'early warning'])

K.lesson('detect', 'Deception signals', f'''
<h3>Five bells of the best kind</h3>
{detect('Decoy alerts', [
    ['Connection to a decoy server', 'OpenCanary or a commercial decoy, SIEM', 'Find the source host and isolate it'],
    ['Honeytoken key used', 'Cloud audit logs, Canarytokens alert', 'Find where that token was placed and how it leaked'],
    ['Decoy document opened', 'Canarytokens alert', 'Check who had access to that folder'],
    ['Honey account sign in or ticket request', 'Domain controllers, Defender for Identity', 'Investigate the source host'],
    ['Decoy database row read', 'Database audit logs', 'Check the application or user that read it']])}
<p>With all the five the first action is the same. Do not think about whether it is real. Find out from where it came, and look at that computer. This is what is so relaxing about it.</p>
<p>But do not immediately cut off everything that you see. If he touched the decoy, then he has been there for a while. Take ten minutes to ask what else this computer did today. Otherwise you catch one hand and do not see the other one.</p>
{attck([
    ['Remote services (T1021)', 'Detect: connections to decoy hosts.'],
    ['Unsecured credentials (T1552)', 'Detect: use of planted fake credentials and keys.'],
    ['Account discovery (T1087)', 'Detect: honey accounts queried or used.'],
    ['Remote system discovery (T1018)', 'Detect: decoys scanned or listed.']])}
''', kw=['decoy alerts', 'Canarytokens', 'T1021', 'T1552', 'T1087', 'T1018'])

K.lesson('setup', 'Setting it up: decoys in your lab', f'''
<h3>Flour for the evening</h3>
<p>The first of these decoys is finished before your tea is cold.</p>
{setup('Free deception in a home lab', [
    ['A honeytoken in minutes', 'Visit canarytokens.org, choose a token type such as a Word document or a fake AWS key, enter your email address for alerts, and place the token in a lab folder.'],
    ['OpenCanary', 'On a lab Linux machine: <code>pip install opencanary</code>, then <code>opencanary --copyconfig</code> to create <code>/etc/opencanaryd/opencanary.conf</code>. Turn on a few services such as SMB or HTTP, and start it with <code>opencanaryd --start</code>.'],
    ['Send alerts to your SIEM', 'Configure OpenCanary’s logger to write JSON to a file that your Wazuh or Elastic agent reads.'],
    ['Honey account', 'In your lab domain from Identity 2.1: <code>New-ADUser -Name svc_sql_admin_old -AccountPassword (Read-Host -AsSecureString) -Enabled $true</code>, then a SIEM rule for any event that names it.'],
    ['Record your decoys', 'Keep a private list of every decoy, where it is and who knows about it.']])}
{lab('In your lab, start OpenCanary on one machine, then from another lab machine connect to it with a browser or a file share. Find the alert in your SIEM and note how long it took to appear. Then open your Canarytokens document and check the email alert.')}
<h3>The list in the safe</h3>
<p>The last point in the instructions is taken seriously by nobody and is regretted by everybody. Write down where which decoy is. Otherwise the following happens. In three years there is an alert, everybody is running, and after two hours somebody says, &ldquo;Wait, wasn&rsquo;t that ours?&rdquo; Or a new colleague finds the false key, takes it for a real one, and starts a big investigation into how it got there. With a list these are both a short telephone call.</p>
''', kw=['setup', 'canarytokens.org', 'OpenCanary', 'opencanaryd', 'opencanary.conf', 'New-ADUser', 'honey account', 'SIEM integration', 'lab'])

K.lesson('teams', 'Red, Blue and Purple with deception', f'''
<h3>The visitor who does not know</h3>
{teams('With written permission and without being told where decoys are, explores the test network as an intruder would, so defenders learn which decoys get touched first.',
       'Places, maintains and refreshes decoys, keeps the register private, and responds to every decoy alert at once.',
       'Reviews which decoys were found, which were ignored, and how fast the response was, then moves or redesigns decoys to sit on likely paths.')}
<p>In this exercise Red really does not know anything. They are told, &ldquo;There may be decoys. Behave as usual.&rdquo; Then one watches.</p>
<p>In one company there were eight. Two were found within the first hour. Six never. All six were on a network that nobody had come upon, because Red had found the way through the printers. So they were put in the wrong place. Now two of them are standing next to the printers.</p>
<p>And afterwards one asks Red, &ldquo;Did you suspect anything?&rdquo; &ldquo;With the one, yes,&rdquo; they said. &ldquo;It answered too quickly. Real servers from 2015 are slow.&rdquo; So this one was given a small pause.</p>
''', kw=['red team', 'blue team', 'purple team', 'decoy testing'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>What decoys are, The Cuckoo’s Egg, why false alarms are rare.</p>',
    '<p>Canarytokens, OpenCanary, a honey account, SIEM alerts.</p>',
    '<p>Decoy placement on likely paths, unique tokens, a private register, response playbooks.</p>',
    '<p>MITRE Engage planning, high interaction environments with legal review, research honeynets.</p>')}
{grow('Explain why decoys give trustworthy alerts.', 'Set up honeytokens and a decoy server.', 'Run a deception programme.')}
<h3>A calculation with five envelopes</h3>
<p>Setting up five decoys costs a day, let us say 600 dollars, and then an hour a month for looking whether they are still alive.</p>
<p>Somebody gets in. Without decoys he is noticed after ten days on average. With five he touches one with a probability of 41 percent as soon as he has visited 20 computers. That is on the first or the second day. And if not on the first 20, then on the next. After 50 it is 77.</p>
{f"Average with decoys, roughly: {0.77*2 + 0.23*10:.1f} days instead of 10"}
<p>This is a rough estimate, and it is on the cautious side, since people do not look around by chance. Even so it is six days fewer for 600 dollars. Hardly any other line in the budget can do this.</p>
<h3>A second example: the orchid house in Loja</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Loja, in the mountains in the south of Ecuador, grow more species of orchid than almost anywhere else. In a private garden there Marisol Quizhpe looks after a glasshouse with 900 plants. Some of them exist only on one single mountain. Collectors pay for such a plant what a teacher earns in a year.</p>
<p>Every few months one was missing. On Sundays there were 300 visitors, all of them bending over plants, for that is what they come for. &ldquo;I could not watch 300 people bending over,&rdquo; says Marisol. &ldquo;Everybody looks as if they were about to pinch something.&rdquo;</p>
<p>Her nephew studies botany and had an idea. In a corner in which one can hardly be seen they put a plant that looked shabby. An ordinary orchid, there are thousands of them. On the small sign they wrote a Latin name that does not exist, and below it in small letters, &ldquo;Only known specimen, not yet described. Please do not photograph.&rdquo; No visitor would notice it. It was not even beautiful. Only somebody who knows about such things would stop there.</p>
<p>Beneath the pot there was a small switch from an old doorbell.</p>
<p>At first they had put it near the entrance. There a child picked it up on the very first Sunday. So they learned something about places. Then the sign had been too beautiful, freshly printed. The nephew left it lying outside in the rain for a week.</p>
<p>On the fifth Sunday it rang in Marisol&rsquo;s office. A gentleman in a light coloured suit, very cultivated. He had discussed soil with her half an hour before. The plant was in an umbrella. She did not run after him at once. She first looked at which way he took, and who was waiting outside. There were two of them, with a cool box, and in it there were four plants from another garden.</p>
<p>There are now three of these pots, each with a different invented name. Marisol has the list at home. When someone writes to her from abroad and asks about a certain Lepanthes, she looks it up. If it is the one from the third pot, then she knows that he has spoken to somebody who was standing in the corner behind the ferns.</p>
<p>Last year a professor from Quito nearly wrote an article about one of the three. He was very excited on the telephone. &ldquo;It was hard for me to tell him,&rdquo; says Marisol. Since then the owner of the garden has also had a copy of the list.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If somebody notices that it is a decoy, then it has failed.&rdquo; On the contrary. Somebody who knows that one of the drawers is dusted with flour becomes slow. They open none without looking at it three times. They no longer dare to try out the key that they have found, since it might be the wrong one. Many attackers are used to nobody watching. Merely the possibility makes the house a different one.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Find a place in your home that nobody except you has any reason to touch. Lay a hair across the crack of a drawer, like in old films. After a week look at whether it is still there. If yes, then you have learned how it feels when a decoy is quiet. If not, then you have an interesting conversation ahead of you, probably with the cat.</p>
<p>Then look at canarytokens.org. In five minutes you can create a document there that sends you an email if somebody opens it. Put it into a folder and call it something tired. And then write on a sheet of paper where it is.</p>
{recap([
    '<b>Why</b>: honest users never touch decoys, so alerts are trustworthy. Clifford Stoll used decoy files in 1986.',
    '<b>Kinds</b>: low and high interaction honeypots, honeytokens, honey accounts, honeynets.',
    '<b>Place</b>: on likely paths, believable, unique per placement, connected to the SIEM, recorded privately.',
    '<b>Accounts</b>: unused AD accounts with attractive names and no rights, alerts on 4624, 4625, 4768, 4769.',
    '<b>Internet honeypots</b>: Cowrie and T-Pot teach what scanners try. Isolate them, never hack back, check privacy rules.',
    '<b>Plan</b>: MITRE Engage. Decoys add to rules, they do not replace them.'],
    'SOC 2.1: incident response.')}
{files('Two tasks: a decoy odds calculator and a honeytoken lookup.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a honeypot?', ['A sweet jar', 'A decoy system that records anyone who touches it', 'A backup server', 'A firewall'], 1, 'Decoy.', 'Honest users have no reason to use it.')
K.quiz('e', 'Why are decoy alerts usually trustworthy?', ['They are loud', 'Nobody honest ever needs to touch a decoy', 'They use AI', 'They are expensive'], 1, 'No legitimate use.', 'False alarms are very rare.')
K.quiz('e', 'What is a honeytoken?', ['A cryptocurrency', 'A small bait item such as a fake key or document that alerts when used', 'A password manager', 'A VPN'], 1, 'Bait.', 'Canarytokens.org makes them free.')
K.quiz('e', 'What did Clifford Stoll first notice in 1986?', ['A virus', 'A 75 cent difference in computer accounts', 'A broken disk', 'A power cut'], 1, 'Small difference.', 'It led to an international intruder.')
K.quiz('m', 'What is a honey account?', ['A shared admin account', 'A directory account nobody uses, so any use is an alert', 'A guest account', 'A service account in daily use'], 1, 'Unused.', 'Give it no real rights.')
K.quiz('m', 'Why give every honeytoken placement a unique value?', ['For fun', 'So the alert also tells you where the token was found', 'To use more disk', 'It is required by law'], 1, 'Location.', 'Shows which file or share leaked.')
K.quiz('m', 'Where should internet honeypots run?', ['On the company network', 'On separate, isolated machines or cloud accounts', 'On laptops', 'On domain controllers'], 1, 'Isolated.', 'They attract attackers by design.')
K.quiz('m', 'What is the difference between low and high interaction honeypots?', ['Price only', 'Low pretends and records attempts, high is a real system that lets intruders do more', 'None', 'High is faster'], 1, 'Depth.', 'High interaction needs careful isolation.')
K.quiz('m', 'What is OpenCanary?', ['A bird', 'An open source low interaction honeypot', 'A SIEM', 'An antivirus'], 1, 'Open source decoy.', 'From Thinkst.')
K.quiz('h', 'With 10 decoys in 200 hosts, does visiting more hosts make detection more or less likely?', ['Less', 'More', 'No change', 'Impossible to say'], 1, 'More chances.', 'The odds program shows it.')
K.quiz('h', 'Which framework helps plan deception and denial activities?', ['OWASP Top 10', 'MITRE Engage', 'PCI DSS', 'ISO 9001'], 1, 'MITRE.', 'Successor to MITRE Shield.')
K.quiz('h', 'Should a honeypot be used to attack the attacker back?', ['Yes, always', 'No, never, and check legal and privacy rules first', 'Only on weekends', 'Only if they attack first'], 1, 'No hack back.', 'It is illegal in most places.')
K.quiz('x', 'What lesson do internet honeypots give for real servers?', ['Use short passwords', 'Disable root and default accounts and use keys only, because those are guessed constantly', 'Open more ports', 'Turn off logging'], 1, 'Constant guessing.', 'Cowrie logs show root, admin and pi tried all day.')
K.quiz('x', 'Which book tells the story of the 1986 Berkeley intrusion?', ['The Phoenix Project', 'The Cuckoo’s Egg', 'Hamlet', 'Snow Crash'], 1, 'A bird’s egg.', 'Written by Clifford Stoll, 1989.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A decoy alerted 3 times and all 3 were real. What is its precision as a percent?', '100', '3 / 3.', ['Real: 3.', 'Alerts: 3.', eq('100%')], check=100)
K.calc('e', 'A company places 4 honeytokens in each of 5 departments. How many tokens?', '20', '4 &times; 5.', ['Per department: 4.', 'Departments: 5.', eq('20 tokens')], check=20)
K.calc('e', '10 decoys among 200 hosts. What percent of hosts are decoys?', '5', '10 / 200.', ['Decoys: 10.', '/ 200 = 0.05.', eq('5%')], check=5)
K.calc('m', 'With 1 decoy in 10 hosts, an intruder visits 1 host at random. Chance it is the decoy, as a percent?', '10', '1 / 10.', ['Decoys: 1.', 'Hosts: 10.', eq('10%')], check=10)
K.calc('m', 'With 1 decoy in 10 hosts and 2 random visits (no repeats), chance of missing it? Give a percent.', '80', '(9/10) &times; (8/9).', ['First visit misses: 9/10.', 'Second misses: 8/9.', eq('8/10 = 80%')], check=80)
K.calc('m', 'So the chance of touching the decoy in those 2 visits is what percent?', '20', '100 &minus; 80.', ['Miss: 80%.', 'Touch: the rest.', eq('20%')], check=20)
K.calc('h', 'N = 200, d = 10, m = 20 random visits. Chance of touching at least one decoy, as a whole percent?', '66', '1 &minus; C(190, 20) / C(200, 20).', ['Compute C(190, 20) / C(200, 20) &asymp; 0.34.', 'Subtract from 1.', eq('&asymp; 66%')], check=round((1 - __import__('math').comb(190, 20) / __import__('math').comb(200, 20)) * 100))
K.calc('h', 'A behaviour rule raised 400 alerts with 6 real. Decoys raised 5 with 5 real. Together, what share of all alerts were real? Round to a whole percent.', '3', '11 / 405.', ['Real: 6 + 5 = 11.', 'Alerts: 405.', eq('11 / 405 &asymp; 2.7%, about 3%')], check=round(11 / 405 * 100))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('decoyodds', 'e', 'A decoy odds calculator',
         '<p>Write <code>chance(N, d, m)</code> that returns the probability, rounded to 3 decimals, that m distinct hosts chosen at random from N include at least one of the d decoys. Use <code>math.comb</code>.</p>',
         '''
import math

def chance(N, d, m):
    # your code here
    pass
''', [('chance(10, 1, 1)', 0.1), ('chance(10, 1, 2)', 0.2), ('chance(10, 0, 5)', 0.0), ('chance(200, 10, 20)', 0.66)],
         '''
import math

def chance(N, d, m):
    return round(1 - math.comb(N - d, m) / math.comb(N, m), 3)
''', 'The chance of missing every decoy is C(N &minus; d, m) / C(N, m).', '<p>Use it to decide how many decoys are worth placing.</p>')
K.assign('tokenlookup', 'm', 'A honeytoken lookup',
         '<p>Write <code>where(tokens, log_lines)</code>. tokens maps token strings to placement descriptions. Return a list of placements, in log order and without repeats, for every token that appears anywhere inside a log line.</p>',
         '''
def where(tokens, log_lines):
    # your code here
    pass
''', [('where({"TOK1": "share A", "TOK2": "repo B"}, ["x TOK2 y", "nothing", "TOK2 again", "TOK1"])', ['repo B', 'share A']),
      ('where({"TOK1": "share A"}, ["clean"])', []),
      ('where({}, ["TOK1"])', [])],
         '''
def where(tokens, log_lines):
    out = []
    for line in log_lines:
        for tok, place in tokens.items():
            if tok in line and place not in out:
                out.append(place)
    return out
''', 'Check every token against every line, and keep a list of places already added.', '<p>This is how a unique token tells you exactly which copy leaked.</p>')

K.must('Why', 'Decoys have no honest use, so alerts are trustworthy. Clifford Stoll, 1986, 75 cents, decoy files, The Cuckoo’s Egg.')
K.must('Kinds', 'Low and high interaction honeypots, honeytokens (fake keys, documents, rows), honey accounts, honeynets.')
K.must('Placement', 'On likely intruder paths, believable, unique per placement, wired to the SIEM, recorded in a private register. Odds: 1 &minus; C(N &minus; d, m) / C(N, m).')
K.must('Tools', 'Canarytokens, OpenCanary, Defender for Identity honeytokens, Cowrie and T-Pot for internet honeypots, isolated and legal.')
K.must('Plan', 'MITRE Engage. Never hack back. Decoys add to behaviour rules, not replace them.')

T = K.topic(
    slug='eh-deception', topic='eh-deception', step=(1, 'Seeing and detecting', 'eh-s1', 'Collecting logs in a SIEM, writing detection rules with Sigma, hunting for threats and setting traps with deception.', 'Security operations'),
    title='Deception: honeypots, honeytokens and honey accounts that catch intruders early', short='Deception', badge='1.4', minutes=70,
    lead='How defenders set traps that honest users never touch: the Cuckoo’s Egg story, kinds of decoys, where to place them and the maths of being found, honey accounts, internet honeypots, MITRE Engage and a free decoy lab.',
    desc='deception, honeypot, honeytoken, canary token, honey account, OpenCanary, Canarytokens, Cowrie, T-Pot, MITRE Engage, Clifford Stoll, Cuckoo’s Egg, decoy placement, high confidence alerts',
    summary='Why deception works, kinds of decoys, placement and odds, honey accounts, internet honeypots, MITRE Engage, a lab and team roles.',
    keywords=['deception', 'honeypot', 'honeytoken', 'honey account', 'OpenCanary', 'MITRE Engage'],
    recap='<p>Place believable, unique decoys on likely paths, wire them to the SIEM, respond to every touch at once, and keep internet honeypots isolated and legal.</p>',
    added='2026-12-02')
