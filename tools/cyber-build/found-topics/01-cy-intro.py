# Foundations 1.1: what cybersecurity is. Checked against NIST SP 800-12 Rev. 1 (An Introduction to Information
# Security) for the CIA definitions, NIST SP 800-207 (Zero Trust Architecture), the NIST glossary (threat,
# vulnerability, risk), the UK National Audit Office report on WannaCry and the NHS (2017), the US House report on
# Equifax (2018), IBM Cost of a Data Breach 2025 (global average USD 4.44 million), Saltzer and Schroeder, "The
# Protection of Information in Computer Systems" (1975), and Gordon and Loeb, ACM TISSEC 5(4) 2002.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from mlkit import link
from cykit import talk, safe, attack

chapter('cy-intro')
K = Kit()

K.code('cia_check', r'''
# Sort some incidents by the security goal they break.
# C = confidentiality (secret seen), I = integrity (data changed), A = availability (service down)
incidents = [
    ("Customer list copied and sold online", True, False, False),
    ("Student raises own marks in the school system", False, True, False),
    ("Ransomware locks and steals hospital files", True, True, True),
    ("Fake traffic takes a ticket site down", False, False, True),
    ("Account number changed on an emailed bill", False, True, False),
]

for name, conf, integ, avail in incidents:
    broken = []
    if conf:
        broken.append("confidentiality")
    if integ:
        broken.append("integrity")
    if avail:
        broken.append("availability")
    print(name)
    print("   breaks:", ", ".join(broken))
''')

K.code('integrity_hash', r'''
import hashlib

# A hash is a short fingerprint of data. Change one letter and the fingerprint changes completely.
bill = "Pay 5000 rupees to account 1234 5678"
changed = "Pay 5000 rupees to account 1234 5679"

fingerprint_1 = hashlib.sha256(bill.encode()).hexdigest()
fingerprint_2 = hashlib.sha256(changed.encode()).hexdigest()

print("original:", fingerprint_1)
print("changed: ", fingerprint_2)

same = 0
for a, b in zip(fingerprint_1, fingerprint_2):
    if a == b:
        same = same + 1
print("matching characters:", same, "of", len(fingerprint_1))
print("is the bill unchanged?", fingerprint_1 == fingerprint_2)
''')

K.code('layered_defence', r'''
import random

# Each layer has a chance to MISS an attack. An attack gets in only if every layer misses it.
layers = [("email filter", 0.3), ("user training", 0.5), ("antivirus", 0.4), ("MFA login", 0.1)]

chance = 1.0
for name, miss in layers:
    chance = chance * miss
print("chance one attack gets through:", round(chance, 4))
print("expected breaches out of 1000:", round(1000 * chance, 1))

# Check it by simulation: send 1000 pretend attacks through the layers
random.seed(7)
got_in = 0
for attack in range(1000):
    passed = True
    for name, miss in layers:
        if random.random() > miss:     # this layer caught it
            passed = False
            break
    if passed:
        got_in = got_in + 1
print("simulated breaches out of 1000:", got_in)
''', long=True)

K.code('at_least_one', r'''
# If each person clicks a phishing link with chance p, what is the chance that AT LEAST ONE of n people clicks?
# P(nobody clicks) = (1 - p) ** n, so P(at least one) = 1 - (1 - p) ** n

p = 0.03     # 3 people in 100 click

for n in [1, 10, 50, 100, 200]:
    nobody = (1 - p) ** n
    print(n, "people -> chance at least one clicks:", round(1 - nobody, 3))
''')

K.code('expected_loss', r'''
# Expected loss of a risk = chance it happens in a year x what it costs when it happens
risks = [
    ("laptop stolen", 0.20, 80000),
    ("ransomware", 0.05, 2500000),
    ("website down for a day", 0.30, 150000),
]

total = 0
for name, chance, cost in risks:
    loss = chance * cost
    total = total + loss
    print(name, "-> expected loss per year:", round(loss))
print("total expected loss per year:", round(total))

# Gordon and Loeb: it is rarely worth spending more than about 37% (1 / e) of the expected loss on protection
import math
print("rough upper limit for the security budget:", round(total / math.e))
''')

K.lesson('idea', 'What cybersecurity is', f'''
<h3>The ice cream kiosk by the lake</h3>
<p>At a small lake there is a wooden kiosk that sells ice cream. The woman who runs it, let us call her Marta, has three worries, although she would never put it like that. Her pistachio recipe is in a notebook, and it is the reason why people come from the next town. On the board outside are the prices, written in chalk. And on a hot Sunday the freezer has to work.</p>
<p>One day someone photographs the notebook. On another day a boy changes a 2 into a 9 on the board for fun, and people walk away shaking their heads. On a third day someone pulls out the plug of the freezer to charge a phone.</p>
<p>Three quite different days. Nobody broke down a door on any of them. And on each of them Marta lost something that was worth money to her.</p>
<p>Cybersecurity is the work of making such days rare, and making them less bad when they come, in a world in which the notebook, the board and the freezer are connected to a network. Someone on the other side of the earth can now reach for the plug.</p>
{wwh('<b>Cybersecurity</b> is the work of protecting computers, networks, programs and data from people who want to steal them, change them or stop them working. It includes tools (like passwords and firewalls), habits (like not clicking strange links) and plans (like backups and what to do after an attack).',
     'Our money, health records, photos, messages, jobs and even electricity and water now depend on computers. If an attacker steals or breaks them, real people get hurt: hospitals cancel operations, shops close, and families lose savings. Cybersecurity keeps these systems trustworthy.',
     'We first ask what we are protecting (the <b>assets</b>), from whom (the <b>threats</b>) and where we are weak (the <b>vulnerabilities</b>). Then we add <b>controls</b>, which are the things that block, spot or recover from an attack. We keep checking, because attackers keep changing.')}
<h3>Why this is different from a lock on a door</h3>
<p>A thief who steals bicycles has to be in your street. He can steal perhaps three in a night, and he can be seen doing it. Someone who attacks computers sits anywhere, tries a thousand doors a minute, and does not get tired. And if he copies something, it is still there afterwards. You do not notice an empty shelf.</p>
<p>These three things, distance, quantity and the missing trace, are the reason why there is a profession of its own for this.</p>
{src('NIST SP 800-12 Rev. 1, the NIST glossary, Saltzer and Schroeder (1975) and the UK National Audit Office report on WannaCry (2017).')}
{scene('the WannaCry attack on hospitals, May 2017', '<p>On 12 May 2017 a program called WannaCry spread across the world and locked the files on more than 200,000 computers in about 150 countries. It demanded payment in Bitcoin to unlock them. In England many hospitals and doctors had to cancel appointments and send ambulances to other hospitals. The program used a weakness in old Windows file sharing. Microsoft had released a fix two months before, in March 2017. The computers that were hit had simply not been updated. One missed update turned into a crisis for patients.</p>')}
<h3>Read the story once more, slowly</h3>
<p>The repair for this weakness had been there since March. The attack came in May. In between lay two months in which somebody in every one of these hospitals could have installed an update. They were not lazy people. A computer attached to an X-ray machine cannot just be restarted, and nobody had a list of which machines were still running the old system.</p>
<p>So the attack was made of code, but the hole was made of everyday life: no list, no time, no one responsible. You will meet this again and again in this subject. Behind almost every big story there is a small, dull one.</p>
<h3>Three legs of a stool</h3>
<p>Security stands on three legs. The first is people: do they recognise a trick, and do they dare to report a mistake? The second is process: who may approve a payment, how often is a backup tried out? The third is technology: encryption, firewalls, updates.</p>
<p>If you saw off one leg, the stool falls over, whichever one it is. An expensive tool is worthless if someone switches it off because it is annoying. And good people are powerless if the rule says that one person alone may transfer a million.</p>
{note('Cybersecurity is not only about hackers in hoodies. Most damage comes from ordinary gaps: a missed update, a reused password, a public storage folder, or a person tricked by a fake email.', 'tip')}
''', kw=['cybersecurity', 'definition', 'assets', 'threats', 'vulnerabilities', 'controls', 'people process technology', 'WannaCry'])

K.lesson('cia', 'The three goals: confidentiality, integrity and availability', f'''
<h3>Three questions for every bad day</h3>
<p>Let us go back to the kiosk and give names to the three days. The photographed recipe: something secret was seen by the wrong person. This is a loss of confidentiality. The changed price: something was altered by someone who had no right to. This is a loss of integrity. The unplugged freezer: something was not there when it was needed. This is a loss of availability.</p>
<p>The first letters give CIA, and it has nothing to do with the agency. These three questions are asked at the beginning of every examination, every security report and every conversation after an incident, since each bad day in this field is one of these three or a mixture of them.</p>
{wwh('The <b>CIA triad</b> is the three goals of security. <b>Confidentiality</b>: only the right people can see the data. <b>Integrity</b>: the data is correct and nobody changed it without permission. <b>Availability</b>: the system and data work when the right people need them.',
     'A clear goal tells you what "safe" means. Without it, people argue about tools. With it, you can look at any system and ask three simple questions, and you can measure if a control really helps.',
     'For each asset we decide how much each goal matters. Medical records need high confidentiality and integrity. A news website needs high availability and integrity, but its articles are public. Then we pick controls: encryption for confidentiality, hashes and signatures for integrity, backups and spare servers for availability.')}
{viz('cycia')}
<h3>What the animation asks</h3>
<p>It takes an incident and puts the three questions to it, one after another. First the copy of a shop&rsquo;s customer list that turns up for sale. Seen by the wrong person? Yes. Changed? No, the list is still right. Not available? No, the shop can go on working with it. So exactly one letter is broken, and the last step names the medicine that belongs to it: encrypt, limit who may read, and write down who did.</p>
<p>Now choose ransomware. All three light up. This is why people are more afraid of it than of anything else. Then choose the flood of fake traffic. Nobody has read or changed anything, and still the shop is closed.</p>
{run('cia_check')}
<p>The program does the same for five incidents. Try to say the answer before you look. The account number on the emailed bill is the one that most people get wrong. The bill is not secret, and it arrives on time. But it was changed on the way, and the money lands with a stranger. This is integrity, the quietest of the three.</p>
{table(['Goal', 'Plain question', 'Attacks that break it', 'Controls that protect it'], [
    ['Confidentiality', 'Can the wrong person read it?', 'Data leaks, sniffing traffic, stolen passwords, shoulder surfing', 'Encryption, access control, MFA, need to know'],
    ['Integrity', 'Can someone change it without being caught?', 'Tampering, fake transactions, malware editing files, man in the middle', 'Hashes, digital signatures, change logs, input checks'],
    ['Availability', 'Does it work when needed?', 'DDoS floods, ransomware, deleted data, power or hardware failure', 'Backups, spare systems, DDoS filtering, patching, capacity planning']])}
<h3>How to notice that something was changed</h3>
<p>A leak is in the newspaper at some point. A failure is noticed within minutes. But a changed digit can sit in a file for years. For this reason there is a tool of its own for it.</p>
<p>A hash is a calculation that turns any text, however long, into a short fingerprint. Same text, same fingerprint. If one digit is different, the whole fingerprint is different.</p>
{run('integrity_hash')}
<p>Look at the two long rows. Between the two bills there is only one changed digit, and of the 64 characters just 2 are the same, by chance. So the fingerprint does not say how much was changed. It only says: this is not the same bill any more. That is all you need to stop a payment.</p>
{fxs(fx('Three more words that go with CIA', '<b>Authenticity</b>: it really comes from who it says. <b>Non repudiation</b>: the sender cannot later deny sending it. <b>Accountability</b>: every action can be traced to a person.', 'Some books add these to make five goals. The Parkerian hexad (Donn Parker, 1998) uses six: confidentiality, possession, integrity, authenticity, availability and utility.'),
     fx('AAA', '<b>Authentication</b> (who are you), <b>Authorisation</b> (what may you do), <b>Accounting</b> (what did you do)', 'The three steps every login system follows. Exam questions often mix them up.', key=True))}
<h3>When the three get in each other&rsquo;s way</h3>
<p>You lock the recipe in a safe and throw away the second key. It is now very secret. On the day you lose the first key it is so secret that you cannot get at it either.</p>
<p>More of one often costs something of another. A hospital will accept that a nurse sees too much in an emergency, since a blocked screen could cost a life. A bank will rather close for an hour than carry out a wrong transfer. There is no right mixture for everybody. There is only one for each thing that you protect, and somebody has to decide on it consciously.</p>
{note('Goals can pull against each other. Locking a file with a strong password raises confidentiality but can hurt availability if the password is lost. Good security balances all three for each asset.', 'exam')}
''', kw=['CIA triad', 'confidentiality', 'integrity', 'availability', 'AAA', 'authentication', 'authorisation', 'accounting', 'non repudiation', 'Parkerian hexad'])

K.lesson('words', 'The words every security person uses', f'''
<h3>The hens, the fox and the hole in the fence</h3>
<p>Someone keeps eight hens. That is what matters to them, and in our language it is called an asset. In the wood lives a fox. He is a threat, and he is one whether he comes tonight or not. In the fence behind the shed there is a hole. This is a vulnerability. It has been there since spring and has not hurt anyone.</p>
<p>If the fox squeezes through the hole, he uses it, and this way of using it is called an exploit. How likely it is that he comes, and how bad it would be, together make the risk. The wire with which the hole is mended is a control, and the dog is one as well.</p>
{table(['Word', 'Plain meaning', 'House example', 'Computer example'], [
    ['Asset', 'Something valuable we protect', 'Jewellery, your phone', 'Customer database, the website'],
    ['Threat', 'Anyone or anything that could cause harm', 'A burglar, a flood', 'A criminal gang, a careless insider'],
    ['Vulnerability', 'A weakness that a threat could use', 'A window that does not lock', 'Old software with a known bug'],
    ['Exploit', 'A way or a piece of code that uses a vulnerability', 'Climbing through the open window', 'A program that takes over the old software'],
    ['Risk', 'How likely harm is and how bad it would be', 'Chance of a break in and its cost', 'Chance of a data leak and the fine plus losses'],
    ['Control (safeguard)', 'Anything that lowers risk', 'Locks, alarm, a dog', 'Patches, firewall, MFA, backups'],
    ['Attack surface', 'All the places an attacker could try', 'Every door and window', 'Every open port, login page and API'],
    ['Zero day', 'A vulnerability the maker does not know about yet, so no fix exists', 'A secret way in that the builder forgot', 'A new bug sold on the black market'],
    ['CVE', 'A public ID number for a known vulnerability', '', 'CVE-2017-0144, the flaw WannaCry used'],
    ['Incident', 'An event that actually harms or threatens CIA', 'A real break in', 'Ransomware found on a server']])}
<h3>Which of the words you can change</h3>
<p>It is worth looking at the list with this question. You cannot abolish the fox. You will not give away the hens, as they are the reason for the whole thing. What is in your hands is the hole and the dog. So in reports you will read a lot about vulnerabilities and controls and comparatively little about threats. This is not because the fox is unimportant. It is because one can mend fences.</p>
<h3>A hole nobody knows about</h3>
<p>Two of the words need a little more. If the maker of a fence discovers a weak spot, he publishes it with a number so that everybody means the same one when they talk about it. This number is the CVE. From this day on everybody knows about it, the good and the bad, and a race begins between those who mend and those who look for unmended fences.</p>
<p>A zero day is a hole that the maker does not know about yet. He has had zero days to repair it. Such holes are rare and expensive. Most real damage comes from holes that have long had a number.</p>
{fxs(fx('Risk in one line', 'risk = likelihood &times; impact', 'Likelihood is how often it is expected to happen. Impact is how much damage one event does. Chapter 1.2 turns this into money with SLE, ARO and ALE.', key=True),
     fx('No threat or no weakness, no risk', 'risk exists only when a threat can use a vulnerability against an asset', 'A locked window with no burglars around, or burglars with no way in, gives little risk.'))}
<h3>No fox, no worry</h3>
<p>The second formula is more useful than it looks. A hole in the fence in a place where there are no foxes is an ugly fence and nothing more. A machine with an old bug that is connected to nothing is not urgent. And the other way round: a tiny gap in the login page that the whole world can see is urgent today.</p>
<p>So never ask only &ldquo;Is there a hole?&rdquo;. Ask: &ldquo;Who could get to it, and what is behind it?&rdquo; This sorts a list of 4,000 findings into 30 that count.</p>
{note('A vulnerability is the weakness, an exploit is the method that uses it, and a threat is who might use it. Students often swap these three in exams.', 'warn')}
''', kw=['asset', 'threat', 'vulnerability', 'exploit', 'risk', 'control', 'safeguard', 'attack surface', 'zero day', 'CVE', 'incident'])

K.lesson('who', 'Who attacks and why: real incidents', f'''
<h3>Who takes the apples</h3>
<p>An orchard owner finds that apples are missing. One time it was two children on a dare. Another time somebody came at night with a van and took 400 kilos. Once it was a neighbour who has been arguing about the boundary for years and cut off a branch. And once it was the helper who had the key to the gate.</p>
<p>Against children a friendly word helps. Against the van a barrier on the track. Against the neighbour neither of the two. And the helper walks through everything you put up, as you opened it for him yourself. If you want to protect something, first ask yourself who you are protecting it from.</p>
{table(['Who', 'What they want', 'Skill and money', 'Example'], [
    ['Script kiddies', 'Fun, fame, curiosity', 'Low. They run tools made by others', 'Defacing a school website'],
    ['Cyber criminals', 'Money', 'Medium to high. Run like a company', 'Ransomware gangs, card fraud, scam call centres'],
    ['Hacktivists', 'A political or social message', 'Low to medium', 'Floods of traffic against a government site'],
    ['Nation states (APTs)', 'Spying, sabotage, power', 'Very high, long term, well funded', 'Stuxnet damaging uranium centrifuges (found in 2010)'],
    ['Insiders', 'Revenge, money, or an honest mistake', 'They already have access', 'An employee copying files before leaving'],
    ['Competitors', 'Secrets and an edge in business', 'Medium', 'Stealing designs or price lists']])}
<h3>Most of them are at work</h3>
<p>People like to imagine a lonely genius. The largest group are people who do this as a job, from nine to five, with colleagues, targets and even a helpdesk for victims who do not know how to pay. They calculate as every business does: how much effort, how much return? This is good news for you. You do not have to be unassailable. You have to be more trouble than you are worth.</p>
<p>It does not apply to a state that wants precisely you. But this affects very few, and they know it.</p>
{table(['Year', 'Incident', 'What happened', 'Lesson learned'], [
    ['1988', 'Morris worm', 'A self copying program slowed about 6,000 computers, around one in ten on the internet then', 'One bug can spread to everything that is connected'],
    ['2013', 'Target', 'Attackers entered through a heating and cooling supplier’s login and stole about 40 million card numbers', 'Your suppliers are part of your attack surface'],
    ['2017', 'WannaCry', 'Ransomware hit more than 200,000 computers in about 150 countries, including UK hospitals', 'Install updates quickly. The fix existed two months earlier'],
    ['2017', 'Equifax', 'An unpatched web framework (Apache Struts) let attackers take data on about 147 million people', 'Know every system you run and patch it'],
    ['2020', 'SolarWinds', 'Attackers hid a back door inside a real software update used by about 18,000 customers', 'Even trusted updates can be poisoned (supply chain attack)'],
    ['2021', 'Colonial Pipeline', 'Ransomware entered through an old VPN account with no second factor. Fuel supply on the US east coast stopped for days', 'Use MFA everywhere and remove unused accounts'],
    ['2022', 'AIIMS Delhi', 'Ransomware took down the servers of India’s top public hospital for about two weeks', 'Hospitals need tested offline backups and network separation'],
    ['2024', 'CrowdStrike outage', 'A faulty security software update crashed about 8.5 million Windows computers. It was not an attack', 'Availability can fail without any attacker. Test updates in stages']])}
<h3>Eight rows, and the last column</h3>
<p>Do not learn the numbers by heart. Read only the last column from top to bottom. Install updates. Know what you have. Look at your suppliers. A second factor. Remove old accounts. Test the backup. These are not eight different lessons, it is always the same handful.</p>
<p>And the last row is there on purpose. In July 2024 a faulty file from a security company brought 8.5 million computers down. There was no attacker at all. Whoever only thinks of enemies overlooks that things also break by themselves.</p>
<h3>A call to the help desk</h3>
<p>In the spring of 2025 the British retailer Marks and Spencer could not accept any online orders for weeks. According to the company it did not begin with a technical trick but with someone who pretended to be somebody else and talked their way in through a service provider. The next story shows the same thing on a small scale.</p>
{scene('a fake call from the bank', '<p>Riya gets a call: "Madam, this is your bank. Your card is blocked. Please tell me the OTP we just sent so we can unblock it." The caller knows her name and the last four digits of her card, so it feels real. The OTP was really for a payment the caller started. Nothing was hacked in the computer sense. The attacker hacked a person. This is <b>social engineering</b>, and it is behind a huge share of real fraud. Banks never ask for your OTP, PIN or password on a call.</p>')}
<h3>What was hacked here</h3>
<p>No program, no password, no computer. A person was in a hurry, frightened, and friendly. The caller had prepared exactly this mixture: a name, four real digits, and a problem that has to be solved immediately.</p>
<p>Remember the pattern and not the wording: someone calls you, it is urgent, and you are supposed to hand over something. If all three come together, hang up and call back yourself, using the number on your card.</p>
{note('Attackers usually pick the easiest way in, not the cleverest. That is why boring basics (updates, MFA, backups, training) stop most real attacks.', 'tip')}
''', kw=['attackers', 'threat actors', 'script kiddies', 'cyber criminals', 'hacktivists', 'nation state', 'APT', 'insider threat', 'Morris worm', 'Equifax', 'SolarWinds', 'Colonial Pipeline', 'social engineering'])

K.lesson('layers', 'Defence in depth: many layers, not one wall', f'''
<h3>The bottle under the sink</h3>
<p>Under the sink there is a bottle of drain cleaner, and in the flat there is a two-year-old. What do you do? You put the bottle on the top shelf. The cupboard gets a catch. The bottle has a cap that children cannot open. And if everything goes wrong, the number of the poison centre hangs on the fridge.</p>
<p>None of these is perfect. Somebody leaves the cupboard open. Somebody puts the bottle down &ldquo;just for a moment&rdquo;. But for something to happen, everything has to go wrong on the same day.</p>
{wwh('<b>Defence in depth</b> means putting several different controls one behind another, so that an attacker must beat all of them.',
     'No control is perfect. If you rely on one, its single failure is a full breach. Layers turn one big failure into several small chances that must all go wrong together.',
     'An attack gets through only if every layer misses it. If layer i misses with chance m<sub>i</sub>, and the layers fail independently, the chance of a breach is m<sub>1</sub> &times; m<sub>2</sub> &times; ... &times; m<sub>k</sub>.')}
{viz('cylayers')}
<h3>A thousand emails arrive</h3>
<p>The animation sends a thousand fraudulent emails against four layers. The filter lets 30 percent through, so 300. Of the people half fall for it: 150. The antivirus program misses 40 percent: 60. The second factor at login still lets through one in ten: 6.</p>
<p>None of the four was good. Two of them were frankly miserable. And nevertheless only 6 of a thousand get through. Now delete the line with the second factor and play it again. It is 60, ten times as many. This shows you which layer to get first.</p>
{run('layered_defence')}
<p>The program calculates it once with multiplication, 6 of 1000, and once by really sending a thousand and tossing a coin at each layer. There 8 came out. It is not a mistake. Chance does not deliver exactly the average every time, just as ten throws of a coin do not always give five heads.</p>
{fxs(fx('Chance that an attack passes every layer', 'P(breach) = m<sub>1</sub> &times; m<sub>2</sub> &times; ... &times; m<sub>k</sub>', 'm<sub>i</sub> is the chance that layer i misses. Only true when the layers fail independently.', key=True),
     fx('Chance that at least one of many attempts succeeds', 'P(at least one) = 1 &minus; (1 &minus; p)<sup>n</sup>', 'p is the chance one attempt works, n is the number of attempts. Attackers only need to win once.', key=True))}
<h3>The other side of the same calculation</h3>
<p>So far the multiplication has been on your side. Now it changes sides. If one person clicks with a chance of only 3 percent, this sounds harmless. But you do not have one person, you have a hundred.</p>
{run('at_least_one')}
<p>With one person 3 percent, with ten 26, with fifty 78, with a hundred 95. So in a company with a hundred people someone clicks. Not perhaps. Practically always.</p>
{steps('Worked example: why one click in a big company is almost certain', [
    'A company has 100 staff. A phishing email fools each person with chance p = 0.03.',
    'Chance one person does not click: 1 &minus; 0.03 = 0.97.',
    'Chance nobody clicks, if people act independently: 0.97<sup>100</sup> &asymp; 0.048.',
    eq('P(at least one click) = 1 &minus; 0.048 &asymp; 0.952'),
    'So there is about a 95% chance someone clicks. The defender cannot rely on "nobody will click". There must be layers after the click: MFA, antivirus, network limits and monitoring.'])}
<p>This calculation should change how you talk about it. &ldquo;Our people must not click&rdquo; is not a plan, it is a wish. A plan begins with the sentence: &ldquo;Somebody has clicked. What happens now?&rdquo;</p>
{attack([
    ['Sends a phishing email', 'Email filter blocks known bad links and attachments'],
    ['The email gets through and someone clicks', 'Training helps people report it, the browser warns about fake sites'],
    ['The person types their password into a fake page', 'MFA means the stolen password alone does not log in'],
    ['Malware runs on the laptop', 'Antivirus and EDR stop or flag it, the user has no admin rights'],
    ['Malware tries to spread', 'The network is split into zones, so it cannot reach the servers'],
    ['Data is copied out', 'Monitoring spots the large upload, and the data is encrypted at rest']])}
<h3>When two layers are really one</h3>
<p>The multiplication has a condition that is often forgotten: the layers must fail for different reasons. Two locks for which the same key fits are one lock. If the backup hangs on the same network with the same password as the computer that it is supposed to rescue, then both are gone on the same evening.</p>
<p>So with each pair ask: is there one single thing that would bring down both? A password, a supplier, a person on holiday, a power socket.</p>
{note('The attacker needs to win once. The defender needs to win every time. Layers change this: now the attacker must win at every layer, every time.', 'exam')}
''', kw=['defence in depth', 'layered security', 'layers', 'probability of breach', 'at least one', 'phishing', 'castle'])

K.lesson('principles', 'Design principles that last', f'''
<h3>The equipment room of a volunteer fire brigade</h3>
<p>In the equipment room of a village fire brigade everything hangs in its place. The youth group has the key for the hoses but not for the motor saws. Whoever takes something signs for it. The big compressor can only be started when two people are there. And the most important door opens in the direction in which one runs away.</p>
<p>Nobody there has read a book on computer security. But they have had bad experiences for 90 years and have made rules out of them. The rules in this lesson came about in the same way, and most have been written down since 1975.</p>
{table(['Principle', 'Plain meaning', 'Everyday picture'], [
    ['Least privilege', 'Give each user and program only the access it needs, and only for as long as needed', 'A hotel key card opens only your room, and only until you check out'],
    ['Fail safe defaults', 'If unsure, say no. Access is denied unless it is allowed', 'A new employee gets no access until a manager approves it'],
    ['Complete mediation', 'Check permission on every request, not only the first', 'A cinema checks your ticket at the door of each screen'],
    ['Economy of mechanism', 'Keep the design small and simple so it can be checked', 'A simple lock has fewer ways to break'],
    ['Open design', 'Security must not depend on hiding how it works. Only the key is secret', 'Everyone knows how a padlock works, yet it is safe without the key'],
    ['Separation of privilege', 'Need two conditions or two people for important actions', 'A bank locker needs both your key and the bank’s key'],
    ['Least common mechanism', 'Do not share the same thing between users unless needed', 'Separate towels for each guest'],
    ['Psychological acceptability', 'Security must be easy enough that people really use it', 'If the door is too hard to lock, people prop it open'],
    ['Zero trust', 'Never trust because of location. Always verify the user, the device and the request', 'Office staff still show ID at every floor, not only at the front gate']])}
<h3>Three that you will need every week</h3>
<p>Least privilege is the one that prevents the most damage and annoys people the most. Everybody gets only what they need for their work. Not because one distrusts them. But because one day somebody else will be sitting at their keyboard, and then it matters what this keyboard can do.</p>
<p>Fail safe defaults means: when in doubt, no. If a program cannot reach the list of permissions, it should not say &ldquo;Then come in&rdquo; but &ldquo;Please wait&rdquo;. The door of an office stays closed when there is a power cut. The fire door opens. Both are safe defaults, for in one case it is about papers and in the other about people. You have to know which one you are standing in front of.</p>
<p>And psychological acceptability is the one that is laughed at and that decides everything. If the rule is so awkward that people wedge the door open with a chair, then your security consists of a chair.</p>
{deep('Zero trust in NIST SP 800-207', '<p>NIST SP 800-207 (2020) describes zero trust as moving defences from a fixed network edge to users, devices and resources. Every request is checked by a <b>policy decision point</b> using who the user is, how healthy the device is and how sensitive the resource is, and it is enforced by a <b>policy enforcement point</b> in front of the resource. Being on the office network gives no extra trust. The old model is often called the castle and moat model: hard outside, soft inside. Zero trust exists because attackers who get inside the moat (through phishing or a stolen VPN password) used to move freely.</p>')}
{note('Open design is also called Kerckhoffs’s principle (1883): a cipher should stay safe even if the enemy knows everything about it except the key. Hiding the method is called security through obscurity, and it is not enough on its own.', 'exam')}
''', kw=['least privilege', 'fail safe defaults', 'complete mediation', 'economy of mechanism', 'open design', 'separation of privilege', 'Saltzer Schroeder', 'zero trust', 'Kerckhoffs', 'security through obscurity'])

K.lesson('versus', 'Cybersecurity compared with similar ideas', f'''
<h3>Four people look at one letterbox</h3>
<p>A letterbox hangs on a house. The first person looks at whether the flap is wide enough to pull a letter out. The second asks who can find out remotely, through the new electronic lock, when the owner is on holiday. The third asks why the postman notes down who writes to whom at all. The fourth sees that the screws are rusty and that the thing will fall on somebody&rsquo;s foot.</p>
<p>All four are talking about the letterbox. All four are right. And if you only hire one of them, you will miss three things.</p>
{versus('Security and its neighbours', ['', 'Information security', 'Cybersecurity', 'Privacy', 'Safety and reliability'], [
    ['Protects', 'Information in any form, paper or digital', 'Connected systems, networks, devices and their data', 'People’s personal data and their choices about it', 'People and machines from accidents and faults'],
    ['Main enemy', 'Anyone who misuses information', 'Attackers who come through networks and code', 'Over collection and misuse, even by the company itself', 'Chance failures, wear, human error'],
    ['Typical tools', 'Policies, locked cabinets, encryption, access control', 'Firewalls, patching, MFA, monitoring, incident response', 'Consent, data minimisation, anonymisation, laws such as GDPR', 'Redundancy, testing, safety checks'],
    ['Question it asks', 'Is the information protected?', 'Can an attacker get in through the network?', 'Should we collect and use this data at all?', 'What if this part fails by itself?']],
    'Information security is the widest circle. Cybersecurity is the part about connected systems. Privacy asks whether data should be used at all, so a perfectly secure system can still break privacy. Safety plans for accidents, security plans for enemies, and modern systems such as cars and power grids need both.')}
<h3>A safe that one should not have</h3>
<p>The most surprising of these is privacy. You can lock up a list with the illnesses of all employees perfectly well. No outsider will ever see it. And it may still be wrong that this list exists. Security asks whether something is well protected. Privacy asks first whether one may have it at all.</p>
<p>This also gives you the cheapest protection measure there is: do not collect it. Nobody can steal from you what you do not have.</p>
{table(['Approach', 'How it works', 'Strength', 'Weakness'], [
    ['One strong wall (perimeter only)', 'Protect the network edge and trust everything inside', 'Simple and cheap', 'One stolen password or bad laptop exposes everything'],
    ['Defence in depth', 'Several different layers', 'One failure is not a breach', 'More to manage, layers can share a weakness'],
    ['Zero trust', 'Verify every request, everywhere', 'Stops attackers moving around inside', 'Needs good identity data and takes time to roll out'],
    ['Security through obscurity alone', 'Hide how it works', 'Slows a casual attacker', 'Breaks completely once the secret leaks']])}
<h3>Four ways to build, from the oldest to the newest</h3>
<p>The first is the town wall: hard outside, soft inside. It was enough as long as everybody sat inside. Today half of them work from the kitchen table. The second is the layers from the last lesson. The third checks at every door, inside too. And the fourth, hiding how something works, is not a method but a hope. It is allowed to hide something. One must not rely on it.</p>
''', kw=['information security', 'cybersecurity', 'privacy', 'safety', 'perimeter security', 'comparison', 'zero trust vs perimeter'])

K.lesson('maths', 'The maths of security decisions', f'''
<h3>Is a spare tube worth carrying</h3>
<p>You cycle to work. Four times a year you have a flat tyre. Each time you walk for an hour and are late. A repair kit costs little and weighs little. You will carry it. A second complete bicycle in the office would help as well. You will not buy it.</p>
<p>You have just compared two numbers without writing them down: what does it cost me if I do nothing, and what does the protection cost? This is the entire calculation of this lesson.</p>
{fxs(fx('Expected loss', 'expected loss = probability &times; cost', 'The average loss per year if the same risk is faced many years. Used to compare risks of very different kinds.', key=True),
     fx('Independent events, all happen', 'P(A and B) = P(A) &times; P(B)', 'Used for layers that must all fail.'),
     fx('Complement', 'P(not A) = 1 &minus; P(A)', 'Often it is easier to work out the chance that nothing goes wrong, then subtract from 1.'),
     fx('Gordon and Loeb bound', 'best spend &le; (1 / e) &times; expected loss &asymp; 0.368 &times; expected loss', 'For the classes of breach probability functions studied by Gordon and Loeb (2002). A rule of thumb, not a law.', key=True))}
<h3>Three risks in one list</h3>
{run('expected_loss')}
<p>The program takes three risks and multiplies the chance per year by the damage. The stolen laptop: 16,000. The ransomware: 125,000. A day without the website: 45,000. Together 186,000.</p>
<p>Now you can put a laptop next to a website, although they have nothing in common. Both are now an amount per year. And the last line says up to where it makes sense at all to spend something: about 68,000, a good third of the expected loss.</p>
{steps('Worked example: is this security tool worth buying?', [
    'Ransomware has a 5% chance per year of hitting a school. One attack would cost 20 lakh rupees (lost days, recovery, new machines).',
    eq('expected loss = 0.05 &times; 20,00,000 = 1,00,000 rupees per year'),
    'A backup system costs 30,000 rupees a year and would cut the cost of an attack to 2 lakh rupees.',
    eq('new expected loss = 0.05 &times; 2,00,000 = 10,000 rupees per year'),
    'Saving per year = 1,00,000 &minus; 10,000 = 90,000 rupees, for a cost of 30,000. The tool is worth it. Its cost is also well below the Gordon and Loeb limit of about 36,800 rupees.'])}
<p>Do the division once yourself. A 5 percent chance and a damage of 20 lakh makes one lakh a year. With a backup only 10,000 remain. It costs 30,000. So every year 60,000 more stay in the school than without it.</p>
<h3>What the third means</h3>
<p>It seems strange at first. If the expected loss is 186,000, why not spend 150,000 on protection? Then one would still have saved 36,000.</p>
<p>The reason is that protection becomes more and more expensive the more of it you already have. The first lock keeps out nearly everybody. The fifth keeps out hardly anyone in addition. If you spent 150,000, you would not have pushed the loss down to zero. You would have paid 150,000 and still have a remainder.</p>
{deep('Where the 1 / e comes from', '<p>Gordon and Loeb model a firm with a potential loss L, a vulnerability v (the chance of a breach with no spending) and a breach probability S(z, v) after spending z. For the two families of S they studied, with S falling smoothly and with diminishing returns as z grows, they proved that the best spend z* satisfies z* &lt; (1/e) v L. In words: spend less than about 37% of the expected loss v L. They also showed that the best spend does not always rise with v. For very vulnerable assets it can be better to spend less and accept the loss, because each rupee buys too little protection.</p>')}
<p>A warning about it: the chances in this calculation are estimated. Nobody knows whether it is 5 percent or 8. Use the numbers in order to compare risks with one another. Do not use them to tell someone that the loss will be exactly 125,000.</p>
''', kw=['expected loss', 'probability', 'complement rule', 'independent events', 'Gordon Loeb', 'security investment', 'one over e'])

K.lesson('careers', 'Roles and the certification path', f'''
<h3>Who does what at a fire</h3>
<p>At a fire one person drives. One goes in with breathing apparatus. One sits by the radio and writes down the time of everything. One comes the next day and looks for the cause. One has gone through the building a year before and complained about the blocked staircase. And someone wrote the rule for how wide a staircase has to be.</p>
<p>If a child says &ldquo;I want to join the fire brigade&rdquo;, they see the one with the breathing apparatus. In security they see the one in front of the green letters. The others are just as important, and often it is the others who are being looked for.</p>
{table(['Role', 'What they do every day', 'Good first certification', 'Advanced certification'], [
    ['SOC analyst (blue team)', 'Watch alerts, check if they are real, start the response', 'CompTIA Security+', 'CompTIA CySA+, GIAC GCIH'],
    ['Penetration tester (red team)', 'Attack systems with written permission and report the gaps', 'CompTIA PenTest+, EC-Council CEH', 'OffSec OSCP'],
    ['Incident responder and forensics', 'Contain attacks, collect evidence, find the cause', 'CompTIA Security+', 'GIAC GCFA, GCIH'],
    ['Security engineer and architect', 'Design and build secure networks, clouds and apps', 'CompTIA Security+', 'ISC2 CISSP, cloud provider security certifications'],
    ['Governance, risk and compliance', 'Write policies, assess risk, prepare for audits and laws', 'ISC2 CC (Certified in Cybersecurity)', 'ISACA CISM, CISA, ISC2 CISSP'],
    ['Cryptographer and researcher', 'Design and break ciphers and protocols, publish research', 'A strong maths and computer science degree', 'A masters or PhD']])}
<h3>Which one suits you</h3>
<p>Do you like quiet, thorough work, and do you get annoyed if a number is not right? Then look at forensics. Can you explain to angry people why something does not work, without getting angry yourself? Governance and risk needs exactly this. Do you like taking things apart? Then testing, always with written permission. Do you like it when something is happening and can you still think clearly while it is? Then the operations centre, where most people begin.</p>
<p>You do not have to decide today. You should only know that there is more than one door.</p>
{table(['Section of this subject', 'Matches these exam areas'], [
    ['Foundations', 'Security+ general security concepts, CISSP security and risk management'],
    ['Cryptography', 'Security+ cryptography objectives, CISSP security architecture and engineering'],
    ['Network and Systems', 'Security+ threats and architecture, CISSP communication and network security, identity and access management'],
    ['Application Security', 'CEH and OSCP web attacks, CISSP software development security'],
    ['Security Operations', 'Security+ security operations, CySA+, CISSP security operations, governance and law'],
    ['Advanced', 'Research level topics: attacks on machine learning, federated learning, differential privacy, post quantum crypto']])}
{safe('Every attack in this subject runs on made up data inside this page or on your own computer. Testing a system you do not own without written permission is a crime in most countries, including under the Information Technology Act 2000 in India and the Computer Misuse Act 1990 in the UK. Practise on your own machines and on legal training sites built for it.')}
<h3>What a certificate does and what it does not</h3>
<p>It opens the first door, as it tells somebody who does not know you that you know the words. It does not replace the evening on which you built a little network at home, broke it and repaired it. When both people have the certificate, the one who can talk about this evening gets the job.</p>
{note('Exam details (number of questions, time, passing score, price) change every few years. Always check the official page of CompTIA, EC-Council, ISC2 or OffSec before you book. The revision chapter at the end of this subject lists them as checked when it was written.', 'warn')}
''', kw=['careers', 'SOC analyst', 'penetration tester', 'red team', 'blue team', 'forensics', 'GRC', 'certifications', 'Security+', 'CEH', 'CISSP', 'OSCP', 'legal'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The same question at four ages</h3>
<p>A child asks why the ship floats. The father says: &ldquo;Because the water holds it.&rdquo; In year eight there is a formula for it. A shipbuilder calculates what happens when the load slides. And somebody at a university is working on why the calculation with very large waves is not quite right.</p>
<p>Nobody of the four is wrong. The answer has only become more exact. In security it is the same. Read the first tab, and if it seems boring to you, go on to the next. If you do not understand a word in one, you have found the place where this subject begins for you.</p>
{ladder(
    '<p>Cybersecurity keeps your computer, phone and accounts safe. It keeps secrets secret, stops people changing your data, and keeps things working. Use strong passwords, turn on updates and never share an OTP.</p>',
    '<p>Security protects confidentiality, integrity and availability of assets against threats that use vulnerabilities. Risk is likelihood times impact. Controls are preventive, detective or corrective, and defence in depth stacks them so one failure is not a breach.</p>',
    '<p>Security engineering starts with a <b>threat model</b>: the assets, the attacker’s goals, what the attacker can do (read the network, run code, bribe an insider) and the trust boundaries. Tools such as STRIDE (spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege) and attack trees check each part of a design against that model. Risk is managed with expected loss and the economics of controls.</p>',
    '<p>Research formalises security as a game between a challenger and an adversary with bounded resources. A scheme is secure if every efficient adversary wins with only negligible advantage, proved by reduction to a hard problem (factoring, discrete log, lattice problems). The Dolev and Yao model (1983) lets the attacker control the whole network but not break cryptography. Security economics (Anderson, 2001) explains why systems stay insecure: those who could fix a problem often are not the ones who suffer from it.</p>')}
<h3>The jump from the second to the third</h3>
<p>There is a point at which many get stuck. Up to the second level you learn what protective measures exist. From the third on you first write down what the attacker can do. Can he read along on the line? Can he change something on it? Is he sitting inside? Only then can one say whether a system is safe. &ldquo;Safe&rdquo; on its own means nothing. It always means: safe against somebody who can do this and not that.</p>
<p>If you take only one habit from this chapter, take this one. When someone says &ldquo;It is safe&rdquo;, ask: &ldquo;Against whom?&rdquo;</p>
{grow('Name the CIA goals, spot threat, vulnerability and risk in a story, and list daily habits that keep you safe.',
      'Use risk = likelihood &times; impact, compute layered breach chances and at least one probabilities, and explain the Saltzer and Schroeder principles.',
      'Write a threat model with STRIDE, reason about security investment with Gordon and Loeb, and explain the Dolev and Yao attacker and reduction proofs.')}
''', kw=['beginner', 'expert', 'threat model', 'STRIDE', 'attack tree', 'Dolev Yao', 'security economics', 'reduction proof'])

K.lesson('pylink', 'Python for this subject', f'''
<h3>A little Python, like a screwdriver</h3>
<p>One does not have to be a carpenter to own a screwdriver. In nearly every chapter there are small programs that you can start, go through line by line, change and download. For this you need variables, loops, lists, dictionaries and functions. That is all.</p>
<p>If you have never programmed, then first read the programs like a recipe: what goes in, what comes out? You will be surprised at how much one understands. And if you want to be able to do it yourself, there is a subject of its own for that. The third step of these foundations adds what security needs in particular: bytes, fingerprints and reading log files.</p>
{link('python', 'Complete Python', 'All of Python from print() to classes, files, regular expressions, sockets, Flask, Django and APIs, with runnable code and downloads.')}
''', kw=['Python', 'Complete Python subject', 'prerequisites'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What one afternoon is worth</h3>
<p>An example with small numbers. A workshop with 12 people. The chance that a fraudulent email leads to a locked system is estimated at 4 percent a year, and it would cost 90,000: two weeks of standstill, new machines, lost orders. That is 3,600 a year.</p>
<p>A second factor for all accounts takes one afternoon and then ten seconds each morning. A backup disk that is unplugged after each backup costs 120. Suppose that together they bring the chance down to 1 percent and the damage to 20,000. Then 200 a year remain. For an afternoon and a disk that is 3,400 saved, every year.</p>
<h3>A second example: the rice mill of Battambang</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Near Battambang in Cambodia 140 farmers bring their rice to a mill that belongs to all of them. In the office there is one computer, with the weights, the prices and the accounts of the farmers. Sokha Chan looked after the books and, since nobody else did it, after the computer.</p>
<p>At a meeting in January she put three sheets of paper on the wall. On the first she had written: &ldquo;What must nobody see?&rdquo; The farmers called out: how much each person owes. On the second: &ldquo;What must nobody change?&rdquo; Silence, and then an old man, Mr Vuthy, said: &ldquo;The weight.&rdquo; On the third: &ldquo;What must not be missing?&rdquo; Everyone at once: the computer, at harvest time.</p>
<p>She had wanted to buy an antivirus program. After this evening she did something else first. The weight was now written on a slip of paper as well, twice, one for the farmer. That cost a pad of carbon paper.</p>
<p>She asked who all had the password. It was on the edge of the monitor. Eleven people used it. One of them had moved to Phnom Penh two years ago. She made four accounts. The nephew of the manager was offended, as he now could only see the weights and not the debts.</p>
<p>In March an email came from the bank. Their account number had changed, and the money for the diesel was to go to the new one. It had the right logo. She was tired, it was a quarter to six, and it was urgent. Then she remembered the thing with &ldquo;urgent&rdquo; and called, on the number from the old letter. The bank knew nothing about it.</p>
<p>She told the story at the next meeting, including the fact that she had already typed in the first four digits. Some laughed. Mr Vuthy did not. He asked if it could be written in large letters on a fourth sheet that one always calls first.</p>
<p>In October, in the middle of the harvest, lightning struck. The computer was dead. In the drawer lay a disk from the previous evening, and there were the carbon copies. After five hours they were working again, with a borrowed laptop on a rice sack.</p>
<p>Nobody at the mill ever used the word cybersecurity. But three sheets of paper still hang there, and the fourth.</p>
<h3>A wrong belief: nobody is interested in me</h3>
<p>&ldquo;I have only got a few photos and a small shop. Who would want to attack me?&rdquo; This is the sentence behind which more damage has been done than behind any bad program.</p>
<p>It is true that nobody is interested in you. That is precisely the point. Nobody chose you. A program tries every address on the internet, one after another, all night long, and notes down where a door is open. In the morning somebody looks at the list. You are not a target, you are a line.</p>
<p>It follows that you do not have to be important to be hit. But also that you do not need a fortress. Whoever has updates, a second factor and a backup is simply not on the list next morning.</p>
<h3>What you should take with you</h3>
<p>Three questions for each bad day: was it seen, was it changed, is it missing? The fox you cannot abolish, but the hole you can mend. First ask who takes the apples. Several poor layers beat one good one, if they do not hang from the same nail. Someone will click. And if somebody says that something is safe, ask against whom.</p>
<p>Something for today: take a sheet of paper and write down the three things on your phone that matter most to you. Next to each write what would be worst: if someone saw it, if someone changed it, or if it were gone. You have just made your first risk analysis.</p>
{recap([
    '<b>Cybersecurity</b> protects computers, networks, programs and data from people who want to steal, change or stop them. It needs people, process and technology together.',
    'The <b>CIA triad</b>: confidentiality (only the right people read it), integrity (nobody changes it unnoticed), availability (it works when needed). Every attack breaks at least one.',
    '<b>AAA</b>: authentication (who you are), authorisation (what you may do), accounting (what you did).',
    'An asset is what we protect, a threat is who may harm it, a vulnerability is the weakness, an exploit uses the weakness, and <b>risk = likelihood &times; impact</b>.',
    'Attackers range from script kiddies to criminal gangs, hacktivists, nation states and insiders. Most real breaches use easy gaps: missed patches, no MFA, phishing.',
    '<b>Defence in depth</b>: with independent layers, P(breach) is the product of the miss chances. With many attempts, P(at least one success) = 1 &minus; (1 &minus; p)<sup>n</sup>.',
    'Saltzer and Schroeder principles (least privilege, fail safe defaults, complete mediation, open design and others) and <b>zero trust</b> guide good design.',
    'Expected loss = probability &times; cost. Gordon and Loeb: spend less than about 37% (1/e) of the expected loss.'],
    'Foundations 1.2 turns risk into numbers with SLE, ARO and ALE, sorts controls by type, and builds a full risk register.')}
{files('Three tasks: the chance an attack passes every layer, the chance at least one of many attempts succeeds, and naming which CIA goals an incident breaks.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which goal is broken when a stranger reads your private messages?', ['Integrity', 'Confidentiality', 'Availability', 'Accounting'], 1, 'Secret seen by the wrong person.', 'Reading secrets breaks confidentiality.')
K.quiz('e', 'A website is flooded with fake traffic and real users cannot open it. Which goal is broken?', ['Confidentiality', 'Integrity', 'Availability', 'Non repudiation'], 2, 'Does it work when needed?', 'A service that cannot be reached has lost availability.')
K.quiz('e', 'A window in your house that does not lock is best called', ['A threat', 'A vulnerability', 'An exploit', 'A control'], 1, 'It is the weakness.', 'A weakness that a threat could use is a vulnerability.')
K.quiz('e', 'What should you do if a caller says they are from your bank and asks for your OTP?', ['Tell them quickly', 'Refuse and call the bank on the number on your card', 'Share only half of it', 'Send it by SMS instead'], 1, 'Banks never ask for it.', 'This is social engineering. Hang up and call a number you already trust.')
K.quiz('m', 'Which of these is an integrity control?', ['A backup copy', 'A hash or digital signature', 'A DDoS filter', 'A screen privacy filter'], 1, 'It detects changes.', 'Hashes and signatures show if data was changed.')
K.quiz('m', 'In AAA, checking that you are allowed to open the payroll folder is', ['Authentication', 'Authorisation', 'Accounting', 'Availability'], 1, 'What may you do?', 'Authorisation decides what an identified user may do.')
K.quiz('m', 'Ransomware that copies files before locking them breaks', ['Only availability', 'Confidentiality, integrity and availability', 'Only integrity', 'None, if you pay'], 1, 'Copied, changed and locked.', 'Copying breaks confidentiality, encrypting changes the files and locking stops use.')
K.quiz('m', 'A hotel key card that opens only your own room is an example of', ['Open design', 'Least privilege', 'Security through obscurity', 'Complete mediation'], 1, 'Only what you need.', 'Each guest gets only the access they need.')
K.quiz('m', 'Kerckhoffs’s principle says a cipher should be safe even if the attacker knows', ['The key', 'Everything except the key', 'Nothing at all', 'Only the plaintext'], 1, 'What must stay secret?', 'Only the key should need to be secret. The method can be public.')
K.quiz('h', 'Three independent layers miss an attack with chances 0.5, 0.2 and 0.1. What is the chance an attack passes all three?', ['0.8', '0.01', '0.1', '0.5'], 1, 'Multiply.', '0.5 &times; 0.2 &times; 0.1 = 0.01.')
K.quiz('h', 'Why is the layered breach formula a best case in real life?', ['Layers are always perfect', 'Layers may fail together for the same reason, so they are not independent', 'Attackers never try twice', 'Multiplication is not allowed for chances'], 1, 'Independence.', 'A clever attacker can beat two layers at once, so real chances are higher than the product.')
K.quiz('h', 'Which STRIDE threat matches a user denying they sent a payment order?', ['Spoofing', 'Tampering', 'Repudiation', 'Elevation of privilege'], 2, 'Denying an action.', 'Repudiation is denying an action. Signatures and logs give non repudiation.')
K.quiz('x', 'In the style of an MIT 6.858 exam: zero trust mainly removes which assumption of the castle and moat model?', ['That encryption is needed', 'That a request is trustworthy because it comes from inside the network', 'That users need passwords', 'That servers need updates'], 1, 'Location based trust.', 'Zero trust verifies every request by identity, device and policy, never by network location.')
K.quiz('x', 'In the style of a Cambridge security economics question: with expected loss v L = 10 lakh, what is the Gordon and Loeb upper limit on the best spend?', ['10 lakh', 'About 3.68 lakh', 'About 1 lakh', 'There is no limit'], 1, 'Multiply by 1/e.', '10 / e &asymp; 3.68 lakh.')

K.calc('e', 'A layer misses 30% of attacks. Out of 200 attacks, how many get past it?', '60', 'Attacks &times; miss chance.', ['Miss chance 0.3.', '200 attacks.', eq('200 &times; 0.3 = 60')], check=200 * 0.3)
K.calc('e', 'Two independent layers miss with chances 0.4 and 0.5. What is the chance an attack passes both?', '0.2', 'Multiply.', ['First layer 0.4.', 'Second layer 0.5.', eq('0.4 &times; 0.5 = 0.2')], check=0.4 * 0.5)
K.calc('e', 'A risk happens with chance 0.1 per year and costs 50,000 rupees. What is the expected loss per year in rupees?', '5000', 'Probability &times; cost.', ['Chance 0.1.', 'Cost 50,000.', eq('0.1 &times; 50,000 = 5,000')], check=0.1 * 50000)
K.calc('m', 'Four layers miss with 0.3, 0.5, 0.4 and 0.1. What is P(breach)?', '0.006', 'Multiply all four.', ['0.3 &times; 0.5 = 0.15.', '0.15 &times; 0.4 = 0.06.', eq('0.06 &times; 0.1 = 0.006')], check=0.3 * 0.5 * 0.4 * 0.1, tol=1e-9)
K.calc('m', 'With the four layers above, how many of 10,000 attacks are expected to get through?', '60', 'Attacks &times; P(breach).', ['P(breach) = 0.006.', 'Attacks = 10,000.', eq('10,000 &times; 0.006 = 60')], check=10000 * 0.006)
K.calc('m', 'Each of 2 people clicks a phishing link with chance 0.1, independently. What is the chance at least one clicks?', '0.19', '1 &minus; (1 &minus; p)<sup>n</sup>.', ['Nobody clicks: 0.9 &times; 0.9 = 0.81.', 'Complement.', eq('1 &minus; 0.81 = 0.19')], check=1 - 0.9 ** 2, tol=1e-9)
K.calc('m', 'A password guess works with chance 0.001. What is the chance that at least one of 10 guesses works? Round to 4 decimal places.', '0.01', '1 &minus; 0.999<sup>10</sup>.', ['0.999<sup>10</sup> &asymp; 0.99004.', '1 &minus; 0.99004 = 0.00996.', eq('&asymp; 0.0100')], check=round(1 - 0.999 ** 10, 4))
K.calc('h', 'An MFA layer misses with chance 0.1. Adding it to a system with P(breach) = 0.05 gives what new P(breach)?', '0.005', 'Multiply by the new miss chance.', ['Old chance 0.05.', 'MFA miss 0.1.', eq('0.05 &times; 0.1 = 0.005')], check=0.05 * 0.1, tol=1e-12)
K.calc('h', 'Each of n staff clicks with chance 0.03. What is the smallest n for which P(at least one click) is above 0.5?', '23', 'Solve 0.97<sup>n</sup> &lt; 0.5.', ['n &gt; ln 0.5 / ln 0.97 = 0.6931 / 0.03046 &asymp; 22.76.', 'n must be a whole number.', eq('n = 23')], check=next(n for n in range(1, 100) if 1 - 0.97 ** n > 0.5))
K.calc('h', 'Expected loss is 2,71,828 rupees. What is the Gordon and Loeb limit 1/e &times; loss, rounded to the nearest rupee?', '100000', 'e &asymp; 2.71828.', ['Limit = loss / e.', '2,71,828 / 2.718281828.', eq('&asymp; 1,00,000')], check=round(271828 / 2.718281828459045))
K.calc('x', 'In the style of a CMU 18-730 question: a defender can either raise one layer from miss 0.2 to 0.1, or add a new independent layer with miss 0.6. The other layers give P = 0.2 &times; 0.5 = 0.1 now. Which choice gives the smaller P(breach)? Answer with the new P(breach) of the better choice.', '0.05', 'Work out both.', ['Option 1: 0.1 &times; 0.5 = 0.05.', 'Option 2: 0.2 &times; 0.5 &times; 0.6 = 0.06.', eq('better: option 1 with 0.05')], check=min(0.1 * 0.5, 0.2 * 0.5 * 0.6))

K.assign('layers', 'e', 'Chance an attack passes every layer',
         '<p>Write <code>breach_chance(miss)</code>. It gets a list of miss chances, one per layer, and returns the chance an attack passes all of them (their product). An empty list means there is no defence, so return 1.</p>',
         '''
def breach_chance(miss):
    # your code here
    pass
''', [('breach_chance([0.5, 0.2])', 0.1), ('breach_chance([])', 1), ('round(breach_chance([0.3, 0.5, 0.4, 0.1]), 6)', 0.006)],
         '''
def breach_chance(miss):
    chance = 1
    for m in miss:
        chance = chance * m
    return chance
''', 'Start with 1 and multiply by each miss chance in a loop.', '<p>This is the defence in depth formula. It assumes the layers fail independently, so in real life it is the best case.</p>')
K.assign('atleast', 'e', 'At least one success in many tries',
         '<p>Write <code>at_least_one(p, n)</code> that returns the chance that at least one of n independent tries succeeds, when each succeeds with chance p. Round the answer to 4 decimal places.</p>',
         '''
def at_least_one(p, n):
    # your code here
    pass
''', [('at_least_one(0.1, 2)', 0.19), ('at_least_one(0.03, 100)', 0.9524), ('at_least_one(0.5, 0)', 0.0)],
         '''
def at_least_one(p, n):
    nobody = (1 - p) ** n
    return round(1 - nobody, 4)
''', 'Work out the chance that every try fails, (1 &minus; p) to the power n, then take it away from 1.', '<p>Attackers only need one success. This formula shows why a big company almost always has someone who clicks a phishing link.</p>')
K.assign('cia', 'm', 'Which goals does an incident break?',
         '<p>Write <code>goals_broken(read, changed, down)</code>. The three inputs are True or False: was secret data read, was data changed, was the service down. Return a list of the broken goals in the order "C", "I", "A". For example, data read and service down gives ["C", "A"].</p>',
         '''
def goals_broken(read, changed, down):
    # your code here
    pass
''', [('goals_broken(True, False, True)', ['C', 'A']), ('goals_broken(False, False, False)', []), ('goals_broken(True, True, True)', ['C', 'I', 'A'])],
         '''
def goals_broken(read, changed, down):
    broken = []
    if read:
        broken.append("C")
    if changed:
        broken.append("I")
    if down:
        broken.append("A")
    return broken
''', 'Start with an empty list and add a letter for each True input, in the order C, I, A.', '<p>Analysts tag every incident with the goals it broke. This decides who must be told (a confidentiality breach of personal data often must be reported by law) and which controls to improve.</p>')

K.must('Cybersecurity', 'Protects systems and data from people who want to steal, change or stop them. People, process and technology together.')
K.must('CIA triad', 'Confidentiality (right people read), integrity (no unnoticed change), availability (works when needed). AAA: authentication, authorisation, accounting.')
K.must('Words', 'Asset, threat, vulnerability (weakness), exploit (method), risk = likelihood &times; impact, control, attack surface, zero day, CVE.')
K.must('Defence in depth', 'Independent layers: P(breach) = product of miss chances. Many tries: P(at least one) = 1 &minus; (1 &minus; p)<sup>n</sup>.')
K.must('Principles', 'Least privilege, fail safe defaults, complete mediation, economy of mechanism, open design (Kerckhoffs), separation of privilege, zero trust.')
K.must('Money', 'Expected loss = probability &times; cost. Gordon and Loeb: best spend under about 37% (1/e) of expected loss.')

T = K.topic(
    slug='cy-intro', topic='cy-intro', step=(1, 'Start here', 'cy-f1', 'What security protects and from whom, how risk is measured, and the maths every security decision uses.', 'Beginner'),
    title='What cybersecurity is: goals, threats and layers', short='What cybersecurity is', badge='1.1', minutes=60,
    lead='Learn what cybersecurity protects, the CIA triad and AAA, the words every security person uses, who attacks and why with real incidents, defence in depth with the maths of layers, the design principles that last, and the career and certification path.',
    desc='definition of cybersecurity, people process technology, CIA triad, confidentiality, integrity, availability, AAA, non repudiation, Parkerian hexad, asset, threat, vulnerability, exploit, risk, attack surface, zero day, CVE, threat actors, real incidents WannaCry Equifax SolarWinds Colonial Pipeline AIIMS, social engineering, defence in depth, probability of breach, at least one success, Saltzer and Schroeder principles, zero trust, Kerckhoffs, information security vs cybersecurity vs privacy vs safety, expected loss, Gordon Loeb, STRIDE, Dolev Yao, careers and certifications.',
    summary='the CIA triad, the words of security, attackers and real incidents, defence in depth with its maths, design principles, zero trust and careers.',
    keywords=['cybersecurity', 'CIA triad', 'confidentiality', 'integrity', 'availability', 'threat', 'vulnerability', 'risk', 'defence in depth', 'zero trust'],
    recap='<p>Security protects confidentiality, integrity and availability. Layers multiply the attacker’s chance of failure, and simple maths guides how much to spend.</p>',
    added='2026-11-14')
