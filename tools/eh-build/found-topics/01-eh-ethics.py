# Foundations 1.1: ethics, law and authorisation. Checked against the Information Technology Act 2000 (India),
# sections 43 and 66, the Digital Personal Data Protection Act 2023 (India), the Computer Misuse Act 1990 (UK, as
# amended by the Police and Justice Act 2006), 18 U.S.C. 1030 (the US Computer Fraud and Abuse Act), Van Buren v.
# United States (US Supreme Court, 3 June 2021), the US Department of Justice policy on good faith security research
# (19 May 2022), RFC 9116 (security.txt, April 2022), ISO/IEC 29147:2018 and 30111:2019, Google Project Zero's
# disclosure policy (90 days plus a 30 day patch grace period), the ISC2 Code of Ethics canons, the disclose.io
# safe harbour terms, and news reports and Coalfire's statements on the Dallas County, Iowa arrests (September 2019,
# charges dropped January 2020).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ehkit import risk, teams, setup, detect, lab

chapter('eh-ethics')
K = Kit()

K.code('scope_check', r'''
# Is a target inside the written scope? (made up addresses from the documentation ranges)
import ipaddress

SCOPE = ["198.51.100.0/24", "203.0.113.10/32"]       # what the client signed
EXCLUDE = ["198.51.100.1/32"]                          # their router: never touch it

def in_scope(ip):
    addr = ipaddress.ip_address(ip)
    if any(addr in ipaddress.ip_network(n) for n in EXCLUDE):
        return "OUT (excluded by name in the contract)"
    if any(addr in ipaddress.ip_network(n) for n in SCOPE):
        return "IN scope"
    return "OUT (not listed, so not allowed)"

for ip in ["198.51.100.25", "198.51.100.1", "203.0.113.10", "203.0.113.11", "192.0.2.7"]:
    print(f"{ip:15s} {in_scope(ip)}")
''')

K.code('window_check', r'''
# Is right now inside the agreed testing window? Times are in the client's time zone.
from datetime import datetime

WINDOW_START = datetime(2026, 12, 7, 9, 0)
WINDOW_END = datetime(2026, 12, 11, 18, 0)
QUIET_HOURS = range(12, 14)          # the client asked for no testing over lunch

def allowed(now):
    if not (WINDOW_START <= now <= WINDOW_END):
        return "no: outside the agreed dates"
    if now.weekday() >= 5:
        return "no: weekend"
    if now.hour in QUIET_HOURS:
        return "no: quiet hours"
    return "yes"

for t in ["2026-12-06 10:00", "2026-12-08 10:30", "2026-12-08 12:15", "2026-12-12 10:00"]:
    now = datetime.strptime(t, "%Y-%m-%d %H:%M")
    print(t, now.strftime("%A"), "->", allowed(now))
''')

K.code('disclosure_dates', r'''
# Coordinated disclosure: when does the 90 day clock end, and when may details be published?
from datetime import date, timedelta

def plan(reported, fixed=None, days=90, grace=30):
    deadline = reported + timedelta(days=days)
    if fixed and fixed <= deadline:
        publish = fixed + timedelta(days=grace)      # give users time to install the fix
        return deadline, min(publish, deadline + timedelta(days=grace)), "fixed in time"
    return deadline, deadline, "not fixed by the deadline"

for reported, fixed in [(date(2026, 1, 5), date(2026, 2, 20)), (date(2026, 3, 1), None)]:
    d, p, why = plan(reported, fixed)
    print(f"reported {reported}  deadline {d}  publish on {p}  ({why})")
''')

K.code('roe_check', r'''
# A rules of engagement checklist: every box must be filled before work starts
roe = {
    "client legal name": "Example Shop Pvt Ltd",
    "who signed (name and role)": "A. Rao, Head of IT",
    "scope list attached": True,
    "out of scope list attached": True,
    "testing dates and hours": "7 to 11 Dec, 09:00 to 18:00",
    "allowed test types": "web app only, no denial of service",
    "emergency contact (24 hours)": "",
    "what to do with personal data found": "stop, record the location, do not copy",
    "how reports are sent": "encrypted, to the security team only",
}

missing = [k for k, v in roe.items() if v in ("", None, False)]
if missing:
    print("NOT READY. Fill these first:")
    for k in missing:
        print("  -", k)
else:
    print("Ready to start.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'What ethical hacking is, and why defenders need it', f'''
<h3>The woman who tests the smoke detectors</h3>
<p>Once a year somebody rings at the door of a block of flats. She has a ladder with her and a thing that looks like a cup on a long pole. She holds the cup over each smoke detector, lets a little test smoke into it, and waits. In flat 7 nothing beeps. She writes it down, tells the owner, and in the same week there is a new detector on the ceiling.</p>
<p>Now look at what she did. She came into the flats of strangers. She made smoke. She found out which family would not have been warned in a fire. If somebody had done all of this secretly, at night, without having been asked, one would have called the police. She was asked, she had a letter from the owner, and she told him what she found and nobody else.</p>
<p>This is ethical hacking. Somebody looks for the weak places in a computer system, with the permission of the owner, so that they can be repaired before anybody uses them. What the person knows is often the same as what a criminal knows. The difference is in three things: whether they were allowed, what they wanted, and what they did with what they found.</p>
{wwh('Ethical hacking is security testing done with written permission from the system’s owner, to find weaknesses and help fix them.',
     'Every organisation has weaknesses it does not know about. It is far cheaper to find them in a planned test than to learn about them from a real breach.',
     'Get permission in writing, agree the scope and rules, test carefully, report everything to the owner only, help fix it, and check the fix.')}
<h3>What this subject is about and what it is not</h3>
<p>This subject stands on the side of the owner of the house. In each chapter you first learn in simple words what is in danger. Then comes the larger part: how one prevents it, how one notices it, and how one gets back on one&rsquo;s feet afterwards. There are no instructions for breaking in anywhere. You do not need them either. The woman with the ladder does not have to be able to set fire to a house. She has to know where smoke collects, how a detector works, and what a family needs so that they wake up.</p>
<p>There are ten times more jobs in this part than in the other one. For each person who tests, there are many who build, watch and repair.</p>
<h3>The colours of the hats</h3>
<p>In old films the good ones wear white hats and the bad ones black ones. This has stuck.</p>
{table(['Name you may hear', 'What it means'], [
    ['White hat', 'A person who tests only with permission and reports to the owner. This is ethical hacking.'],
    ['Black hat', 'A criminal who breaks in without permission for money, data or damage.'],
    ['Grey hat', 'Someone who tests without permission and then tells the owner. Good intentions do not make it legal.'],
    ['Penetration tester', 'A professional hired to test a defined set of systems in a fixed time and write a report.'],
    ['Red team', 'A team that copies a real attacker’s behaviour over weeks to test how well defenders notice and respond.'],
    ['Blue team', 'The defenders: they build protections, watch for attacks and respond to them.'],
    ['Purple team', 'Red and Blue working side by side, so every test turns straight into better defences.']])}
<p>The most interesting one is the grey hat. They try the door handle of a stranger, find out that it is open, and ring the bell to say so. They mean it well. And yet nobody asked them to try the handle, and the family in the house cannot know what they would have done if nobody had been at home. In the law it says &ldquo;without permission&rdquo;, and it does not say &ldquo;with bad intentions&rdquo;. So grey is not a light sort of white.</p>
{scene('Around you', '<p>A bank hires a company to test its new mobile app before launch. The testers find that one screen shows another customer’s balance if a number is changed. They report it privately the same day. The bank fixes it before a single real customer installs the app. Nobody outside ever hears about it, and that quiet result is what success looks like.</p>')}
''', kw=['ethical hacking', 'white hat', 'black hat', 'grey hat', 'penetration testing', 'red team', 'blue team', 'purple team', 'permission'])

K.lesson('law', 'The law: why permission is everything', f'''
<h3>The open garden gate</h3>
<p>A garden gate stands open. A person walks in, looks at the roses, and leaves again. Nothing was broken, nothing is missing. The owner sees it from the window and is frightened. Were they really only looking at the roses?</p>
<p>With computers nearly every country has decided this question in the same way. Whoever goes into a system without permission has done something forbidden. It does not matter whether the gate was open. It does not matter whether something was taken. And it does not matter whether one wanted to help.</p>
{risk('Testing a system you do not own and were not allowed to test can be a crime in itself, even if you change nothing, steal nothing and report what you found. It can also break a service that real people rely on, such as a hospital or a payment system.')}
{table(['Country', 'Main law', 'What it says in plain words'], [
    ['India', 'Information Technology Act 2000, sections 43 and 66', 'Accessing, copying or damaging a computer without the owner’s permission. Section 66: up to 3 years in prison, a fine up to 5 lakh rupees, or both.'],
    ['India', 'Digital Personal Data Protection Act 2023', 'Rules for handling people’s personal data. Matters when a test touches customer records.'],
    ['United Kingdom', 'Computer Misuse Act 1990', 'Unauthorised access is an offence, with heavier penalties when there is intent to commit other crimes or to cause harm.'],
    ['United States', 'Computer Fraud and Abuse Act (18 U.S.C. 1030)', 'Accessing a computer without authorisation, or exceeding it, is a federal crime. Van Buren (2021) narrowed the second part.'],
    ['European Union', 'Directive 2013/40/EU and GDPR', 'Member states must punish illegal access. GDPR adds duties when personal data is involved.']])}
<h3>Going through the table with one case</h3>
<p>Take a student who is looking at their own exam results. In the address there is a number at the end. Out of curiosity they change it, and see somebody else&rsquo;s marks. At that moment they have, in many countries, already looked at data that they were not allowed to look at.</p>
<p>What now? If they stop, write down what happened and tell the university, then they have a good chance that people will thank them. If they try out another 200 numbers &ldquo;to see how bad it is&rdquo;, then they have fetched the marks of 200 people. In India this can fall under section 66, with up to three years in prison or a fine of up to five lakh rupees. In Great Britain under the law of 1990. The number of times one tried is often what a court looks at.</p>
<p>The judgement in the case Van Buren in 2021 and the promise of the American Department of Justice of May 2022 not to charge people who are doing research in good faith have made things a little easier. But both are about the United States, and neither is a permit. An owner can still claim damages.</p>
{note('This lesson is general education, not legal advice. Laws change and differ between countries. Before paid work, a company’s lawyer checks the contract.', 'warn')}
<h3>The one sentence that protects</h3>
<p>So the only real protection is a yes. A clear yes, in writing, from somebody who is allowed to say it. &ldquo;My friend works there and said it was all right&rdquo; is not such a yes. The friend does not own the company. In the next lesson we look at what such a yes has to look like.</p>
{scene('In the news', '<p>Several people have been prosecuted for “just looking” at a website by changing numbers in a link, even when they reported it. Courts usually ask one question first: did the owner allow it? If the answer is no, the good intentions come second.</p>')}
''', kw=['IT Act 2000', 'section 43', 'section 66', 'DPDP Act 2023', 'Computer Misuse Act', 'CFAA', 'Van Buren', 'Department of Justice 2022', 'GDPR', 'unauthorised access'])

K.lesson('authorise', 'Authorisation, scope and rules of engagement', f'''
<h3>The kitchen fitter with the order in his hand</h3>
<p>A fitter comes to rebuild a kitchen. Before he takes the first cupboard off the wall, there is a piece of paper on the table. Which kitchen? In which flat? What is to be taken out, and what must stay by all means, the old stove of the grandmother for instance? When does he come? Whom does he ring up if water comes out of the wall? And who signed it, the owner or the tenant?</p>
<p>If only one of these points is missing, it can go wrong. He takes out the kitchen on the wrong floor. He throws away the stove. He turns off the water while upstairs somebody is in the shower.</p>
<p>With a security test there are three such papers. The statement of work says what is to be done, for how much and when. The scope is a list of precisely those systems that may be tested, and also of those that may not. The rules of engagement say how: which kinds of tests, at what hours, whom to call in an emergency, what happens with personal data. In addition the tester has a letter with a signature on it in their pocket.</p>
{viz('ehauth')}
<h3>Playing through the cases</h3>
<p>In the animation there is a customer&rsquo;s server with a signed contract. Four questions, one after the other. Who owns it? Is there a written permission? Is it on the list? Do time and method fit? All four are green, and only then does it begin.</p>
<p>Now choose &ldquo;Friend says go ahead in chat&rdquo;. It fails right at the front. Then &ldquo;Client uses it, provider owns it&rdquo;. The customer rents a computer from a large provider. The customer has said yes, but it is not their computer. One has to ask the provider as well, or look up what they allow. This is the case at which most beginners hesitate, and it comes up in nearly every real test.</p>
<p>Then the courthouse case. In September 2019 two professional testers were in a courthouse in Iowa at night. They had an order. But the order came from the administration of the courts of the state, and the building belonged to the county. They were arrested. Months later the charges were dropped. They had done nothing bad, and still they spent a night in a cell, because of the question &ldquo;Who owns it?&rdquo;.</p>
{steps('Before testing starts', ['Confirm who owns each system, including any cloud provider or outside company that runs it.',
       'Get a signed statement of work and an authorisation letter from someone who is allowed to approve it.',
       'Write the scope as an exact list of names and addresses, plus an out of scope list.',
       'Agree dates, hours, allowed test types and anything that is forbidden, such as denial of service.',
       'Swap emergency contacts on both sides, available at all hours during the test.',
       'Agree how findings, evidence and reports are stored, sent and destroyed afterwards.'])}
<h3>Three small programs that ask for you</h3>
<p>Before each single step, a careful tester asks, &ldquo;Is this address on my list?&rdquo; The first program does this.</p>
{run('scope_check')}
<p>Look at the second line. 198.51.100.1 lies in the middle of the range that was allowed, and is OUT nevertheless. It has been excluded by name in the contract. Perhaps it is the device on which the telephone system of a clinic depends. What is excluded always wins over what is included. And 192.0.2.7 is out simply because it is not on the list. Nobody had to forbid it. Everything that is not expressly allowed is forbidden.</p>
{run('window_check')}
<p>The second looks at the clock. The Sunday lies before the agreed dates. Tuesday at 10:30 is fine. On the same day at 12:15 it is not, because of quiet hours, perhaps the time at which the shop has the most customers. Saturday is again outside.</p>
{run('roe_check')}
<p>And the third goes through the paper itself. NOT READY, because one line is empty, the emergency contact. This may seem fussy. But the moment in which one needs it is two in the morning, when the test has brought something to a standstill. If one only then begins to look for a telephone number, it is too late. No number, no start.</p>
{teams('Works only inside the written scope. Stops and asks the moment something is unclear, such as a server that turns out to belong to someone else.',
       'Knows a test is coming (or, in a surprise exercise, a named senior person knows). Has an emergency contact and a code word so a real attack is never mistaken for the test.',
       'Agrees the goals with both sides in advance, for example “can we detect a stolen password being used from a new country within 15 minutes?”')}
''', kw=['authorisation letter', 'statement of work', 'scope', 'out of scope', 'rules of engagement', 'emergency contact', 'testing window', 'Dallas County Iowa 2019', 'Coalfire'])

K.lesson('disclose', 'Reporting what you find: coordinated disclosure', f'''
<h3>The wallet on the bench</h3>
<p>You are sitting on a bench, and beside you there is a wallet. You open it just far enough to see the name. You do not read the letters. You do not count the money. You do not put a photo of it on the internet with &ldquo;Look what I have found!&rdquo; You bring it to the person or to the lost property office.</p>
<p>Sometimes one stumbles over a weak place without having looked for it, just as one stumbles over a wallet. For this case there is a path that has proved itself. It is called coordinated vulnerability disclosure. One tells the owner quietly, gives them time, and speaks about it openly only when nobody can be harmed any longer.</p>
{steps('If you spot a weakness by accident', ['Stop. Do not dig further, do not download data, and do not show it to friends.',
       'Write down what you saw, when, and how you came across it, using only normal use of the service.',
       'Look for the owner’s reporting channel: /.well-known/security.txt, a “responsible disclosure” page or a bug bounty programme.',
       'Report privately and clearly. Offer to answer questions.',
       'Wait for the fix. Agree any public write up with the owner.'])}
<h3>Whom does one tell</h3>
<p>This used to be the hardest part. People wrote to info@ and never heard anything. Since 2022 there is a standard for it, RFC 9116. On the web page there is a small text file at a fixed place, <code>/.well-known/security.txt</code>, and in it there is an address. It is like the sign on a lift: &ldquo;In case of a fault call this number.&rdquo;</p>
<p>Some companies go further. They publish a scope and rules and pay a reward. This is a bug bounty. Often there is also a promise, &ldquo;whoever follows these rules has nothing to fear from us&rdquo;, the safe harbour. Read the rules before you do anything, since the promise only applies to what is written in them.</p>
{table(['Term', 'Meaning'], [
    ['Coordinated vulnerability disclosure (CVD)', 'Report privately, agree a timeline, publish only after a fix'],
    ['security.txt (RFC 9116)', 'A small text file that says where to report security problems'],
    ['Vulnerability disclosure programme (VDP)', 'A published promise to accept reports, usually without payment'],
    ['Bug bounty', 'A programme with a scope, rules and cash rewards for valid reports'],
    ['Safe harbour', 'The owner’s written promise not to take legal action against researchers who follow the rules'],
    ['ISO/IEC 29147 and 30111', 'Standards for receiving reports and for handling them inside a company']])}
<h3>How long does one wait</h3>
<p>If one waits for ever, some companies never do anything. If one speaks about it after two days, all the customers are standing there without protection. In practice 90 days have become the custom, above all because a team at Google called Project Zero does it like this. After the repair there are often another 30 days, so that people have time to install it.</p>
{fxs(fx('Disclosure deadline', 'deadline = report date + 90 days', 'Project Zero’s default. A fixed bug may be published 30 days after the fix.', key=True))}
{run('disclosure_dates')}
<p>Calculate the first line yourself. Reported on 5 January. 90 days later is 5 April: 26 days are left in January, 28 in February, 31 in March, together 85, and 5 more. The repair came in time, on 20 February, and so the report may appear 30 days later, on 22 March. In the second line nothing was repaired. Then the 90 days apply, 30 May. The date was known to the company from the first day on. This is what makes it fair. It is no threat but an appointment.</p>
''', kw=['coordinated vulnerability disclosure', 'CVD', 'security.txt', 'RFC 9116', 'VDP', 'bug bounty', 'safe harbour', 'Project Zero', '90 days', 'ISO 29147', 'ISO 30111'])

K.lesson('data', 'Handling data and evidence with care', f'''
<h3>The cleaner in the doctor&rsquo;s surgery</h3>
<p>In the evening somebody cleans the rooms of a doctor. On the desk there is a file. They could read it. A good cleaner wipes around it, turns the page with the name face down if necessary, and tells the practice, &ldquo;There was a file lying open.&rdquo; They do not say what was in it.</p>
<p>Whoever tests or defends sees such files each day. Names, addresses, illnesses, messages. In India the Digital Personal Data Protection Act of 2023 and in Europe the GDPR make careful handling a duty. But even without a law it would be right.</p>
{steps('Data rules for testers and defenders', ['Prove a problem with the least data possible. A record count is often enough.',
       'Never copy real personal data to your own laptop or a personal account.',
       'Mask what you must show in a report, for example ra****@example.com.',
       'Encrypt notes and reports, and share them only with the named contacts.',
       'Delete working copies on the agreed date and confirm it in writing.'])}
<h3>How much is enough as proof</h3>
<p>Suppose that a tester notices that in a system one can read the data of other customers. How do they prove this to the owner?</p>
<p>They could download all 40,000 records. Then they would have 40,000 strangers on their laptop, and if this laptop is stolen on the train, there has been a real data leak, caused by the test. Or they write, &ldquo;With my test account I can see that there are 40,000 records, and here is one of them, with everything blacked out except for the first two letters.&rdquo; For the owner this is just as convincing. One tooth is enough to prove that there is a dog.</p>
<p>The rule is: see as little as possible, keep even less, and delete the rest on the agreed day.</p>
{detect('How a client knows the tester kept the rules', [
    ['Every action has a time and source address', 'Tester’s activity log and the client’s own logs', 'Match the two logs at the end of the test'],
    ['No unexpected data leaves the network', 'Firewall and proxy logs', 'Alert on large uploads from the test machines'],
    ['Reports arrive only through the agreed channel', 'Email gateway, secure file share', 'Reject anything sent another way']])}
<h3>Trust and a second log</h3>
<p>The table shows how the client can check it. The tester writes down each step with the time. The client&rsquo;s own logs also write down each step. At the end one lays the two beside each other. If in the client&rsquo;s log there is something from the tester&rsquo;s computer that is not in the tester&rsquo;s list, then somebody has to explain something. For honest people this is no insult. It protects them as well. If three weeks later something breaks, they can show that it was not them.</p>
''', kw=['personal data', 'DPDP Act', 'GDPR', 'data minimisation', 'masking', 'evidence', 'encryption', 'deletion'])

K.lesson('codes', 'Codes of ethics and professional conduct', f'''
<h3>What a doctor promises</h3>
<p>Doctors make a promise at the beginning of their working life. It does not say which medicine to give. It says what sort of person one wants to be while doing it. First of all do no harm. Keep to yourself what you learn.</p>
<p>In security there are such promises too. The best known one comes from ISC2, the organisation behind the CISSP certificate, and consists of four sentences.</p>
{table(['ISC2 canon', 'In everyday work'], [
    ['Protect society and the infrastructure', 'Never cause harm to services people rely on. Stop a test that starts to break things.'],
    ['Act honourably, honestly, justly, responsibly and legally', 'Report everything you found, including your own mistakes during the test.'],
    ['Provide diligent and competent service', 'Only take work you are skilled to do. Check your findings before reporting.'],
    ['Advance and protect the profession', 'Share knowledge responsibly, mentor others, never brag about clients.']])}
<h3>When two of them pull in different directions</h3>
<p>The four stand in an order, and this order means something. Society comes first, the client only third. Imagine that you are testing the control of a waterworks and find something that could endanger people. The client says, &ldquo;Leave this out of the report, otherwise the mayor will get nervous.&rdquo; The third sentence says, serve your client well. The first says, protect society. The first wins. You write it in.</p>
<p>It rarely gets this dramatic. In everyday life it is about smaller things. You were supposed to look at twenty systems and only managed seventeen. Do you write this down? Whoever keeps quiet about it lets the client believe that three systems are safe at which nobody has looked. The most valuable sentence in many reports is, &ldquo;This we did not test.&rdquo;</p>
{versus('Ethical or not', ['', 'Ethical', 'Not ethical'], [
    ['Permission', 'Written, from the owner', 'Assumed, verbal or from the wrong person'],
    ['Findings', 'Reported to the owner only', 'Sold, posted online or kept for later'],
    ['Data', 'Least possible, protected, deleted', 'Copied, kept or shared'],
    ['Honesty', 'Report covers what was not tested too', 'Overstates coverage to look good']],
    'The tools and skills can be the same. Permission, honesty and care with data are what make the work ethical.')}
<h3>Saying no</h3>
<p>At some point somebody will ask you, &ldquo;You know about computers. Can you have a look at what my wife is writing?&rdquo; Or a small company wants you to &ldquo;just quickly check&rdquo; a competitor. Prepare the answer now. &ldquo;I do not do that, and it is not allowed either.&rdquo; It is easier to say it if one has thought about it beforehand.</p>
''', kw=['ISC2 code of ethics', 'canons', 'CISSP', 'EC-Council', 'CEH', 'professional conduct', 'honesty', 'confidentiality'])

K.lesson('lab1', 'Your first safe practice space', f'''
<h3>The practice kitchen</h3>
<p>Whoever learns to cook does not do so in a restaurant that is full of guests. There is a practice kitchen. If something burns there, one opens the window. Nobody has gone hungry.</p>
<p>You need such a kitchen too. A place that belongs to you, that is cut off from everything else, and in which you may break everything. You build it on your own computer, with a program that makes a pretended computer inside the real one. It is called a virtual machine. In it there is a second Windows or Linux that believes it is alone in the world.</p>
{setup('a virtual machine program (VirtualBox)', [
    ['Windows or macOS:', 'download VirtualBox from virtualbox.org and run the installer with the default options. On Apple silicon Macs, UTM is a good alternative.'],
    ['Linux:', 'install it from your distribution’s packages, for example sudo apt install virtualbox on Ubuntu, or use the package from virtualbox.org.'],
    ['Check:', 'open VirtualBox and create a new empty machine to make sure it starts. You will add real machines in chapter 1.4.'],
    ['Networking:', 'learn the “Host only” and “Internal network” settings now. They keep practice machines away from your home network.']])}
<h3>What to look at on the first day</h3>
<p>You do not have to understand everything today. Install the program, make an empty machine, start it. Then look for one single setting, the network. &ldquo;Host only&rdquo; means that this machine can only speak to your own computer. &ldquo;Internal network&rdquo; means that these machines only speak to each other. In the chapter on the home lab we will come to why this is the most important switch in the entire building.</p>
{lab('Training apps such as OWASP Juice Shop and DVWA (Damn Vulnerable Web Application) are built to be broken and are installed on your own computer, so practising on them is legal. Training websites such as the PortSwigger Web Security Academy publish their own rules that invite you to practise on their labs. In this subject you will use them from the defender’s side: switch on logging, watch what a test looks like, and build the fix.')}
<h3>Where one never practises</h3>
<p>Not at school. Not at your employer&rsquo;s. Not on your neighbour&rsquo;s router, even if they say, &ldquo;Go on, try it.&rdquo; Not on a page that looks old and broken. The rule is so simple that one can remember it for a lifetime. Does it belong to me, or do I have it in writing? If neither is true, then hands off.</p>
''', kw=['practice lab', 'VirtualBox', 'UTM', 'host only network', 'internal network', 'OWASP Juice Shop', 'DVWA', 'PortSwigger Web Security Academy'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Only test what you own or have written permission to test. Practise in your own lab. If you see a problem by accident, stop and report it privately.</p>',
    '<p>The IT Act sections 43 and 66, the Computer Misuse Act and the CFAA, scope and rules of engagement, coordinated disclosure and security.txt.</p>',
    '<p>Run engagements: statements of work, authorisation letters, scope reviews with cloud providers, data handling plans, disclosure programmes and safe harbour terms.</p>',
    '<p>Shape the rules: advise on law reform, write industry disclosure standards, and design programmes that protect both researchers and the public.</p>')}
{grow('Explain why permission matters and practise only in your own lab.',
      'Write a scope and rules of engagement for a small test.',
      'Run a disclosure programme and guide engagements for a team.')}
<h3>Working out whether a test is worth it</h3>
<p>A shop with an annual turnover of 2 million wants to know whether it should pay 12,000 for a test. One way of thinking about it: how likely is a serious incident per year, say 5 in 100, and what would it cost? Three days without the shop are about 16,000 in turnover. Then lawyers, letters to the customers, overtime, repair, together perhaps 180,000. 5 percent of 196,000 are 9,800 per year.</p>
<p>If the test and the repairs afterwards halve the risk, they save 4,900 per year. In the first year this does not pay. After two and a half years it does, if the repairs last. But two things are not in the calculation. Some customers never come back. And there are three cheap things that should happen beforehand: updates, a second step when logging in, a tested backup. Whoever has not done these does not need a tester to tell them. They need a free afternoon.</p>
<p>This is an estimate and not a law. But it is a better conversation than &ldquo;security is important&rdquo;.</p>
<h3>A second example: the lifeguard of Lake Balaton</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Balatonfüred Réka Szalai teaches lifeguards. Once a month she lies down in the water, in the middle of a normal day, and goes under. She waves the way people who are drowning really wave, which is hardly at all. On the beach nobody knows about it except for the head of the resort. A slip of paper with his signature lies in a waterproof bag under her swimsuit. Then she counts. After how many seconds does somebody see her?</p>
<p>The first time she did it she had asked a friend at the resort beforehand, &ldquo;Is that all right?&rdquo; He had said, &ldquo;Sure, great idea.&rdquo; When the ambulance arrived, it turned out that he sold the ice cream. He had meant it well, but it was not up to him to allow it. Since then there is the slip. On it there are the day, the hours, the stretch of beach, and also where she does not do it: not at the children&rsquo;s pool, and never when it is over 35 degrees, since then the lifeguards have real work.</p>
<p>There is a word. If she calls out &ldquo;pineapple&rdquo;, then it stops at once and everybody goes to where they are needed. Once, while she was lying there, a man really did have a cramp fifty metres further on. &ldquo;Pineapple,&rdquo; she called, and within four seconds nobody was looking at her any more.</p>
<p>In the evening she sits down with the team. &ldquo;It took 95 seconds,&rdquo; she says. &ldquo;From the tower the pedal boats are in the way.&rdquo; She does not say who was on the tower. The young man knows it himself, and he is very pale. They move the tower four metres. In the following month it takes 30.</p>
<p>She writes a report. In it there is also what she did not test: the eastern jetty, since there had been too much wind. A newspaper once wanted to know which beach was the slowest. &ldquo;Ask in four weeks,&rdquo; she said. After four weeks there was nothing left to write about.</p>
<p>Her nephew thought that this was the best job in the world and tried it himself at another lake, without asking anybody. He wanted to help. 20 people jumped into the water, an old man slipped on the jetty and broke his wrist. The nephew had done precisely the same thing as his aunt. &ldquo;No,&rdquo; said Réka. &ldquo;You did not do the same thing at all.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Whoever wants to defend first has to learn how to attack.&rdquo; One has to understand what is in danger and how it happens, that is true. But nobody has to be able to break a lock in order to fit a good one. Most of the people who protect hospitals, banks and power stations have never broken into anything in their lives. They know their own building better than anyone else does. This is what makes them good.</p>
''', kw=['beginner', 'expert', 'ethics career'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your day and look for people who test something with permission. The driving examiner, somebody who tries out the brakes of a lift, the restaurant critic perhaps. For each one, answer the four questions from the animation. To whom does it belong? Who said yes? What precisely? When and how?</p>
<p>And think about where the paper is that protects them. With one of them you will notice that there is none. What could go wrong there?</p>
{recap([
    '<b>Ethical hacking</b>: testing with the owner’s written permission, to find and fix weaknesses. White, black and grey hats. Red, Blue and Purple teams.',
    '<b>Law</b>: India IT Act 2000 sections 43 and 66 (up to 3 years, fine up to 5 lakh), DPDP Act 2023, UK Computer Misuse Act 1990, US CFAA. Good intentions are not permission.',
    '<b>Authorisation</b>: statement of work, signed letter, exact scope and out of scope lists, rules of engagement, emergency contacts. Dallas County, Iowa 2019.',
    '<b>Disclosure</b>: report privately, 90 day deadline plus 30 days after a fix, security.txt (RFC 9116), VDPs, bug bounties and safe harbour.',
    '<b>Data</b>: see less, keep less, mask, encrypt and delete on schedule.',
    '<b>Ethics codes</b>: ISC2’s four canons. Honest reports, competent work, no personal gain.'],
    'Foundations 1.2: Red, Blue and Purple teams in real time.')}
{files('Two tasks: a scope checker for IP addresses and a disclosure deadline calculator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What makes security testing “ethical”?', ['Using only free tools', 'Written permission from the owner, and reporting findings to them', 'Not changing anything', 'Testing only at night'], 1, 'Permission first.', 'Skills can be the same. Permission and honest reporting make it ethical.')
K.quiz('e', 'Your friend says in a chat “sure, test our office WiFi”. What should you do?', ['Start, you have permission', 'Ask to speak to the person responsible for the network and get written approval', 'Test quietly so nobody notices', 'Test only for five minutes'], 1, 'Who owns the network?', 'The employer owns it, and a chat message from the wrong person is not permission.')
K.quiz('e', 'Where do many websites say how to report a security problem?', ['robots.txt', '/.well-known/security.txt', 'index.html', 'The footer only'], 1, 'RFC 9116.', 'security.txt lists the contact and policy for reports.')
K.quiz('e', 'Which team watches for attacks and responds to them?', ['Red team', 'Blue team', 'Black hats', 'Grey team'], 1, 'Defenders.', 'Blue teams defend. Red teams act like attackers. Purple teams combine both.')
K.quiz('m', 'Which document lists exactly which systems may and may not be tested?', ['The invoice', 'The scope (with an out of scope list)', 'The privacy policy', 'The final report'], 1, 'What is in and what is out.', 'Scope is written as exact names and addresses.')
K.quiz('m', 'In India, which section of the IT Act 2000 makes dishonest or fraudulent unauthorised access a crime?', ['Section 10', 'Section 43 only', 'Section 66', 'Section 80'], 2, 'Section 43 is about compensation.', 'Section 66 adds criminal penalties when done dishonestly or fraudulently.')
K.quiz('m', 'What is a common coordinated disclosure deadline used by Google Project Zero?', ['7 days', '30 days', '90 days', '1 year'], 2, 'About three months.', '90 days, with up to 30 more after a fix so users can patch.')
K.quiz('m', 'During a test you find you can read customer records. What is the right next step?', ['Download them as proof', 'Prove it with the least data, such as a count, stop and report', 'Post a screenshot online', 'Keep testing deeper'], 1, 'See less, keep less.', 'Minimal proof protects the people in the data.')
K.quiz('m', 'What is a safe harbour statement in a bug bounty?', ['A server', 'A promise not to take legal action against researchers who follow the rules', 'A type of firewall', 'A payment method'], 1, 'Legal protection.', 'It protects good faith researchers who stay in scope.')
K.quiz('h', 'A client asks you to test a server hosted by their cloud provider. What must you check first?', ['Nothing, the client pays', 'That the target is in written scope and the provider’s own testing policy allows it', 'Only the price', 'That it is fast'], 1, 'Two owners.', 'The client cannot approve testing of systems another company owns and runs.')
K.quiz('h', 'What did the 2019 Dallas County, Iowa case teach testers?', ['Never test buildings', 'Ownership and scope must be clear to every party before work starts', 'Testing at night is always fine', 'Contracts are not needed'], 1, 'Two bodies, two views.', 'The state signed, the county owned the building, and scope was understood differently.')
K.quiz('h', 'Which ISC2 canon is about doing only work you are skilled to do?', ['Protect society', 'Act honourably', 'Provide diligent and competent service to principals', 'Advance the profession'], 2, 'Service to the people you work for.', 'Competence is part of diligent service.')
K.quiz('x', 'In the style of a law and ethics exam: what did Van Buren v. United States (2021) change?', ['It banned penetration testing', 'It narrowed what “exceeds authorised access” means under the CFAA', 'It created bug bounties', 'It replaced the CFAA'], 1, 'One phrase in the law.', 'The Supreme Court read “exceeds authorised access” narrowly, about areas you may not enter at all.')
K.quiz('x', 'Which pair of standards guides how organisations receive and handle vulnerability reports?', ['ISO 27001 and 27002', 'ISO/IEC 29147 and 30111', 'PCI DSS and HIPAA', 'NIST 800-53 and 800-171'], 1, 'Disclosure standards.', '29147 covers receiving reports, 30111 covers handling them.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Scope is 198.51.100.0/24, which has 256 addresses. The router 198.51.100.1 is excluded. How many addresses may be tested?', '255', '256 minus the excluded one.', ['A /24 holds 2<sup>8</sup> = 256 addresses.', 'Remove 1 excluded address.', eq('255')], check=256 - 1)
K.calc('e', 'A bug is reported on day 0. With a 90 day deadline and a fix on day 40, the 30 day grace period ends on which day?', '70', 'Fix day + 30.', ['Fixed on day 40.', 'Add 30 days.', eq('day 70')], check=40 + 30)
K.calc('e', 'A testing window runs 09:00 to 18:00 on 5 weekdays, with no testing 12:00 to 14:00. How many testing hours in total?', '35', '9 hours minus 2 per day.', ['9 hours a day.', 'Minus 2 quiet hours = 7.', eq('7 &times; 5 = 35 hours')], check=7 * 5)
K.calc('m', 'Scope has two /24 networks and one /28 network. How many addresses in total?', '528', '256 + 256 + 16.', ['A /28 has 2<sup>4</sup> = 16 addresses.', 'Two /24 networks = 512.', eq('512 + 16 = 528')], check=256 * 2 + 16)
K.calc('m', 'A report arrives on 5 January (day 5 of the year). On which day of the year does a 90 day deadline fall, in a non leap year?', '95', '5 + 90.', ['Day 5 is the report.', 'Add 90.', eq('day 95, which is 5 April')], check=5 + 90)
K.calc('m', 'Under IT Act section 66 the fine can reach 5 lakh rupees. How many rupees is that?', '500000', '1 lakh = 100,000.', ['1 lakh = 1,00,000 rupees.', 'Multiply by 5.', eq('5,00,000 rupees')], check=5 * 100000)
K.calc('h', 'A data breach exposes 2,000 records. Proving it with one masked record instead of all of them reduces the records a tester handles by what percent? Round to 2 decimals.', '99.95', '(2000 &minus; 1) / 2000.', ['Records not handled = 1,999.', '1,999 / 2,000 = 0.9995.', eq('99.95%')], check=round(1999 / 2000 * 100, 2))
K.calc('h', 'A bounty programme answers 80% of reports within 5 days. Out of 45 reports, how many are answered within 5 days?', '36', '0.8 &times; 45.', ['Take 80% of 45.', '0.8 &times; 45.', eq('36 reports')], check=0.8 * 45)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('in_scope', 'e', 'A scope checker',
         '<p>Write <code>in_scope(ip, scope, exclude)</code>. scope and exclude are lists of networks such as <code>"10.0.0.0/24"</code>. Return <code>"excluded"</code> if ip is in any excluded network, <code>"in"</code> if it is in any scope network, and <code>"out"</code> otherwise. Use the ipaddress module.</p>',
         '''
import ipaddress

def in_scope(ip, scope, exclude):
    # your code here
    pass
''', [('in_scope("10.0.0.5", ["10.0.0.0/24"], [])', 'in'),
      ('in_scope("10.0.0.1", ["10.0.0.0/24"], ["10.0.0.1/32"])', 'excluded'),
      ('in_scope("10.0.1.5", ["10.0.0.0/24"], [])', 'out')],
         '''
import ipaddress

def in_scope(ip, scope, exclude):
    a = ipaddress.ip_address(ip)
    if any(a in ipaddress.ip_network(n) for n in exclude):
        return "excluded"
    if any(a in ipaddress.ip_network(n) for n in scope):
        return "in"
    return "out"
''', 'Check the exclude list first, because an excluded address may also sit inside a scope network.', '<p>Real teams load the signed scope into their tools so a typo cannot send a test to the wrong address.</p>')
K.assign('deadline', 'm', 'A disclosure deadline',
         '<p>Write <code>publish_day(reported, fixed, days=90, grace=30)</code> where all values are day numbers. If fixed is not None and fixed &lt;= reported + days, return fixed + grace. Otherwise return reported + days.</p>',
         '''
def publish_day(reported, fixed, days=90, grace=30):
    # your code here
    pass
''', [('publish_day(0, 40)', 70), ('publish_day(10, None)', 100), ('publish_day(0, 120)', 90)],
         '''
def publish_day(reported, fixed, days=90, grace=30):
    deadline = reported + days
    if fixed is not None and fixed <= deadline:
        return fixed + grace
    return deadline
''', 'Work out the deadline first, then decide which rule applies.', '<p>Clear dates help both sides. The owner knows how long they have, and users are protected before details become public.</p>')

K.must('Ethical hacking', 'Testing with the owner’s written permission, reporting only to them, helping fix. White, black and grey hats. Red attacks, Blue defends, Purple combines.')
K.must('Law', 'India IT Act 2000 s43 (compensation) and s66 (crime, up to 3 years, fine up to 5 lakh). DPDP Act 2023. UK CMA 1990. US CFAA, Van Buren 2021, DOJ policy May 2022.')
K.must('Authorisation', 'Statement of work, signed authorisation letter, exact scope and out of scope lists, rules of engagement, testing window, emergency contacts. Dallas County, Iowa 2019.')
K.must('Disclosure', 'Report privately. 90 day deadline, publish 30 days after a fix. security.txt (RFC 9116). VDP, bug bounty, safe harbour. ISO/IEC 29147 and 30111.')
K.must('Data and ethics', 'Least data, mask, encrypt, delete on schedule. ISC2 four canons: society, honour, competent service, the profession.')

T = K.topic(
    slug='eh-ethics', topic='eh-ethics', step=(1, 'The rules and the teams', 'eh-f1', 'Why permission matters, what the law says, and who does what in a security team.', 'Foundations of defence'),
    title='Ethics, law and authorisation: testing only what you are allowed to', short='Ethics, law and authorisation', badge='1.1', minutes=60,
    lead='What ethical hacking is, the laws in India, the UK and the US, how scope and rules of engagement keep tests legal, how to report a weakness you find, and how to handle data with care.',
    desc='ethical hacking, white hat, black hat, grey hat, IT Act 2000, section 43, section 66, DPDP Act 2023, Computer Misuse Act, CFAA, Van Buren, authorisation letter, scope, rules of engagement, statement of work, coordinated vulnerability disclosure, security.txt, RFC 9116, bug bounty, safe harbour, ISO 29147, ISO 30111, ISC2 code of ethics, Dallas County Iowa',
    summary='Ethical hacking and the hats, the main laws, authorisation and scope, coordinated disclosure and security.txt, data handling and codes of ethics.',
    keywords=['ethics', 'law', 'authorisation', 'scope', 'rules of engagement', 'disclosure', 'security.txt', 'bug bounty'],
    recap='<p>Permission in writing from the real owner, an exact scope, honest private reports and careful handling of data are what make security work ethical.</p>',
    added='2026-12-02')
