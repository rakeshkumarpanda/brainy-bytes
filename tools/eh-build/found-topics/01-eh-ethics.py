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
{talk('Ethical hacking means looking for weaknesses in a computer system with the owner’s permission, so the owner can fix them before a criminal finds them. The skills can look the same as a criminal’s. The difference is permission, purpose and what you do with what you find. A criminal keeps the weakness secret and uses it. An ethical hacker writes it down, tells the owner, helps fix it, and keeps everything confidential. This subject looks at ethical hacking from the defender’s side. In every chapter you will first learn, in simple words, what an attack puts at risk, and then spend most of the time on how defenders stop it, spot it and recover from it. Think of the way a building is checked for fire safety. An inspector tests the alarms and the exits with the owner’s agreement, writes a report, and the owner fixes what is broken.')}
{wwh('Ethical hacking is security testing done with written permission from the system’s owner, to find weaknesses and help fix them.',
     'Every organisation has weaknesses it does not know about. It is far cheaper to find them in a planned test than to learn about them from a real breach.',
     'Get permission in writing, agree the scope and rules, test carefully, report everything to the owner only, help fix it, and check the fix.')}
{table(['Name you may hear', 'What it means'], [
    ['White hat', 'A person who tests only with permission and reports to the owner. This is ethical hacking.'],
    ['Black hat', 'A criminal who breaks in without permission for money, data or damage.'],
    ['Grey hat', 'Someone who tests without permission and then tells the owner. Good intentions do not make it legal.'],
    ['Penetration tester', 'A professional hired to test a defined set of systems in a fixed time and write a report.'],
    ['Red team', 'A team that copies a real attacker’s behaviour over weeks to test how well defenders notice and respond.'],
    ['Blue team', 'The defenders: they build protections, watch for attacks and respond to them.'],
    ['Purple team', 'Red and Blue working side by side, so every test turns straight into better defences.']])}
{scene('Around you', '<p>A bank hires a company to test its new mobile app before launch. The testers find that one screen shows another customer’s balance if a number is changed. They report it privately the same day. The bank fixes it before a single real customer installs the app. Nobody outside ever hears about it, and that quiet result is what success looks like.</p>')}
''', kw=['ethical hacking', 'white hat', 'black hat', 'grey hat', 'penetration testing', 'red team', 'blue team', 'purple team', 'permission'])

K.lesson('law', 'The law: why permission is everything', f'''
{talk('Almost every country has a law that makes it a crime to access a computer without permission. It does not matter whether you meant well, whether the system was badly protected, or whether you caused any damage. In India the Information Technology Act of 2000 covers it in section 43, which allows the owner to claim compensation, and section 66, which makes the same acts a crime when done dishonestly or fraudulently, with up to three years in prison, a fine of up to five lakh rupees, or both. In the United Kingdom the Computer Misuse Act of 1990 makes unauthorised access an offence. In the United States the Computer Fraud and Abuse Act, written in 1986, does the same. In 2021 the US Supreme Court, in a case called Van Buren, narrowed what exceeding authorised access means, and in May 2022 the US Department of Justice said it would not charge good faith security research. These are helpful, but they do not make testing without permission safe. The only real protection is clear, written permission from someone who has the right to give it.')}
{risk('Testing a system you do not own and were not allowed to test can be a crime in itself, even if you change nothing, steal nothing and report what you found. It can also break a service that real people rely on, such as a hospital or a payment system.')}
{table(['Country', 'Main law', 'What it says in plain words'], [
    ['India', 'Information Technology Act 2000, sections 43 and 66', 'Accessing, copying or damaging a computer without the owner’s permission. Section 66: up to 3 years in prison, a fine up to 5 lakh rupees, or both.'],
    ['India', 'Digital Personal Data Protection Act 2023', 'Rules for handling people’s personal data. Matters when a test touches customer records.'],
    ['United Kingdom', 'Computer Misuse Act 1990', 'Unauthorised access is an offence, with heavier penalties when there is intent to commit other crimes or to cause harm.'],
    ['United States', 'Computer Fraud and Abuse Act (18 U.S.C. 1030)', 'Accessing a computer without authorisation, or exceeding it, is a federal crime. Van Buren (2021) narrowed the second part.'],
    ['European Union', 'Directive 2013/40/EU and GDPR', 'Member states must punish illegal access. GDPR adds duties when personal data is involved.']])}
{note('This lesson is general education, not legal advice. Laws change and differ between countries. Before paid work, a company’s lawyer checks the contract.', 'warn')}
{scene('In the news', '<p>Several people have been prosecuted for “just looking” at a website by changing numbers in a link, even when they reported it. Courts usually ask one question first: did the owner allow it? If the answer is no, the good intentions come second.</p>')}
''', kw=['IT Act 2000', 'section 43', 'section 66', 'DPDP Act 2023', 'Computer Misuse Act', 'CFAA', 'Van Buren', 'Department of Justice 2022', 'GDPR', 'unauthorised access'])

K.lesson('authorise', 'Authorisation, scope and rules of engagement', f'''
{talk('Before any professional test begins, three documents are agreed. The statement of work describes the job, the price and the dates. The scope lists exactly which systems may be tested, usually by name and by network address, and just as importantly which ones may not. The rules of engagement say how the test will be done: which kinds of tests are allowed, the hours, who to call in an emergency, what to do if personal data is found, and how reports are protected. Testers also carry an authorisation letter, signed by someone with the right to approve it, so they can show it if questioned. In September 2019 two professional testers were arrested inside a courthouse in Dallas County, Iowa. The state court administration had hired them, but the county owned the building, and the two sides understood the scope differently. The charges were later dropped. The lesson every tester learned from it is that ownership, scope and contacts must be crystal clear before work starts.')}
{viz('ehauth')}
{steps('Before testing starts', ['Confirm who owns each system, including any cloud provider or outside company that runs it.',
       'Get a signed statement of work and an authorisation letter from someone who is allowed to approve it.',
       'Write the scope as an exact list of names and addresses, plus an out of scope list.',
       'Agree dates, hours, allowed test types and anything that is forbidden, such as denial of service.',
       'Swap emergency contacts on both sides, available at all hours during the test.',
       'Agree how findings, evidence and reports are stored, sent and destroyed afterwards.'])}
{run('scope_check')}
{run('window_check')}
{run('roe_check')}
{teams('Works only inside the written scope. Stops and asks the moment something is unclear, such as a server that turns out to belong to someone else.',
       'Knows a test is coming (or, in a surprise exercise, a named senior person knows). Has an emergency contact and a code word so a real attack is never mistaken for the test.',
       'Agrees the goals with both sides in advance, for example “can we detect a stolen password being used from a new country within 15 minutes?”')}
''', kw=['authorisation letter', 'statement of work', 'scope', 'out of scope', 'rules of engagement', 'emergency contact', 'testing window', 'Dallas County Iowa 2019', 'Coalfire'])

K.lesson('disclose', 'Reporting what you find: coordinated disclosure', f'''
{talk('Sometimes people find a weakness by accident, in normal use of an app or website. The ethical path is called coordinated vulnerability disclosure. You tell the owner privately, give them a fair amount of time to fix it, and only talk about it in public once users are protected. A common deadline is 90 days, used by Google’s Project Zero team, which also allows an extra 30 days after a fix so people can install it. Many organisations now publish a small file at slash dot well known slash security dot txt, defined in RFC 9116 in 2022, which says exactly where to send reports. Bug bounty programmes go further: they publish a scope and rules, and pay rewards for valid reports. Many include a safe harbour promise, saying they will not take legal action against people who follow the rules. Two international standards guide companies on their side of this: ISO 29147 for receiving reports and ISO 30111 for handling them.')}
{steps('If you spot a weakness by accident', ['Stop. Do not dig further, do not download data, and do not show it to friends.',
       'Write down what you saw, when, and how you came across it, using only normal use of the service.',
       'Look for the owner’s reporting channel: /.well-known/security.txt, a “responsible disclosure” page or a bug bounty programme.',
       'Report privately and clearly. Offer to answer questions.',
       'Wait for the fix. Agree any public write up with the owner.'])}
{run('disclosure_dates')}
{table(['Term', 'Meaning'], [
    ['Coordinated vulnerability disclosure (CVD)', 'Report privately, agree a timeline, publish only after a fix'],
    ['security.txt (RFC 9116)', 'A small text file that says where to report security problems'],
    ['Vulnerability disclosure programme (VDP)', 'A published promise to accept reports, usually without payment'],
    ['Bug bounty', 'A programme with a scope, rules and cash rewards for valid reports'],
    ['Safe harbour', 'The owner’s written promise not to take legal action against researchers who follow the rules'],
    ['ISO/IEC 29147 and 30111', 'Standards for receiving reports and for handling them inside a company']])}
{fxs(fx('Disclosure deadline', 'deadline = report date + 90 days', 'Project Zero’s default. A fixed bug may be published 30 days after the fix.', key=True))}
''', kw=['coordinated vulnerability disclosure', 'CVD', 'security.txt', 'RFC 9116', 'VDP', 'bug bounty', 'safe harbour', 'Project Zero', '90 days', 'ISO 29147', 'ISO 30111'])

K.lesson('data', 'Handling data and evidence with care', f'''
{talk('Testers and defenders see sensitive things: customer names, passwords, medical records, emails. Handling them carefully is part of ethics, and in India the Digital Personal Data Protection Act of 2023 and in Europe the GDPR make it a legal duty too. The rule is to see as little as possible, keep less, and protect what you keep. If a test shows that personal data can be read, the tester proves it with the smallest example, such as the count of records or one record with most fields hidden, and stops. Notes and reports are encrypted, shared only with named people, and deleted at the agreed time. Defenders follow the same rules when they collect logs and evidence during an incident.')}
{steps('Data rules for testers and defenders', ['Prove a problem with the least data possible. A record count is often enough.',
       'Never copy real personal data to your own laptop or a personal account.',
       'Mask what you must show in a report, for example ra****@example.com.',
       'Encrypt notes and reports, and share them only with the named contacts.',
       'Delete working copies on the agreed date and confirm it in writing.'])}
{detect('How a client knows the tester kept the rules', [
    ['Every action has a time and source address', 'Tester’s activity log and the client’s own logs', 'Match the two logs at the end of the test'],
    ['No unexpected data leaves the network', 'Firewall and proxy logs', 'Alert on large uploads from the test machines'],
    ['Reports arrive only through the agreed channel', 'Email gateway, secure file share', 'Reject anything sent another way']])}
''', kw=['personal data', 'DPDP Act', 'GDPR', 'data minimisation', 'masking', 'evidence', 'encryption', 'deletion'])

K.lesson('codes', 'Codes of ethics and professional conduct', f'''
{talk('Security professionals sign up to written codes of ethics. The ISC2 code, which every CISSP holder agrees to, has four canons. Protect society, the common good, necessary public trust and confidence, and the infrastructure. Act honourably, honestly, justly, responsibly and legally. Provide diligent and competent service to principals, meaning the people you work for. And advance and protect the profession. EC-Council, which runs the Certified Ethical Hacker exam, and other bodies have similar codes. Breaking them can cost a person their certification. The everyday version is simple: be honest about what you did and did not test, never use what you learn for yourself, keep secrets secret, and say no to work that is not clearly allowed.')}
{table(['ISC2 canon', 'In everyday work'], [
    ['Protect society and the infrastructure', 'Never cause harm to services people rely on. Stop a test that starts to break things.'],
    ['Act honourably, honestly, justly, responsibly and legally', 'Report everything you found, including your own mistakes during the test.'],
    ['Provide diligent and competent service', 'Only take work you are skilled to do. Check your findings before reporting.'],
    ['Advance and protect the profession', 'Share knowledge responsibly, mentor others, never brag about clients.']])}
{versus('Ethical or not', ['', 'Ethical', 'Not ethical'], [
    ['Permission', 'Written, from the owner', 'Assumed, verbal or from the wrong person'],
    ['Findings', 'Reported to the owner only', 'Sold, posted online or kept for later'],
    ['Data', 'Least possible, protected, deleted', 'Copied, kept or shared'],
    ['Honesty', 'Report covers what was not tested too', 'Overstates coverage to look good']],
    'The tools and skills can be the same. Permission, honesty and care with data are what make the work ethical.')}
''', kw=['ISC2 code of ethics', 'canons', 'CISSP', 'EC-Council', 'CEH', 'professional conduct', 'honesty', 'confidentiality'])

K.lesson('lab1', 'Your first safe practice space', f'''
{talk('The best way to learn defence is in a lab that belongs to you. The next chapters build one step by step: a virtual machine program on your laptop, a few practice machines that are cut off from your home network, and defender tools that watch them. For now, you only need to know the rule. Practise on your own machines, on deliberately vulnerable training apps you install yourself, or on training websites whose rules invite you to practise there. Never practise on your school, your employer, your friend’s router or any website, even a broken looking one, without written permission.')}
{setup('a virtual machine program (VirtualBox)', [
    ['Windows or macOS:', 'download VirtualBox from virtualbox.org and run the installer with the default options. On Apple silicon Macs, UTM is a good alternative.'],
    ['Linux:', 'install it from your distribution’s packages, for example sudo apt install virtualbox on Ubuntu, or use the package from virtualbox.org.'],
    ['Check:', 'open VirtualBox and create a new empty machine to make sure it starts. You will add real machines in chapter 1.4.'],
    ['Networking:', 'learn the “Host only” and “Internal network” settings now. They keep practice machines away from your home network.']])}
{lab('Training apps such as OWASP Juice Shop and DVWA (Damn Vulnerable Web Application) are built to be broken and are installed on your own computer, so practising on them is legal. Training websites such as the PortSwigger Web Security Academy publish their own rules that invite you to practise on their labs. In this subject you will use them from the defender’s side: switch on logging, watch what a test looks like, and build the fix.')}
''', kw=['practice lab', 'VirtualBox', 'UTM', 'host only network', 'internal network', 'OWASP Juice Shop', 'DVWA', 'PortSwigger Web Security Academy'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that permission is everything and practises only in their own lab. A student can write a scope, read the main laws and report a finding responsibly. A professional runs engagements with contracts, rules of engagement and data handling plans, and runs a company’s disclosure programme. An expert shapes policy: they help write laws, safe harbour terms and industry standards.')}
{ladder(
    '<p>Only test what you own or have written permission to test. Practise in your own lab. If you see a problem by accident, stop and report it privately.</p>',
    '<p>The IT Act sections 43 and 66, the Computer Misuse Act and the CFAA, scope and rules of engagement, coordinated disclosure and security.txt.</p>',
    '<p>Run engagements: statements of work, authorisation letters, scope reviews with cloud providers, data handling plans, disclosure programmes and safe harbour terms.</p>',
    '<p>Shape the rules: advise on law reform, write industry disclosure standards, and design programmes that protect both researchers and the public.</p>')}
{grow('Explain why permission matters and practise only in your own lab.',
      'Write a scope and rules of engagement for a small test.',
      'Run a disclosure programme and guide engagements for a team.')}
''', kw=['beginner', 'expert', 'ethics career'])

K.lesson('recap', 'Chapter summary', f'''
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
