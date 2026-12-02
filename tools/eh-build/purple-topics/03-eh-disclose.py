# Purple 2.1: disclosure and bug bounty programmes from the defender's side. Checked against RFC 9116 (security.txt,
# April 2022: Contact and Expires are required fields, served at /.well-known/security.txt), ISO/IEC 29147
# (vulnerability disclosure) and ISO/IEC 30111 (vulnerability handling), CISA Binding Operational Directive 20-01
# (2020, US federal agencies must publish a vulnerability disclosure policy), the US Department of Justice policy of
# 19 May 2022 on not charging good faith security research under the CFAA, the disclose.io safe harbour templates,
# Google Project Zero's 90 day disclosure policy (with a 30 day grace after a fix), the EU Cyber Resilience Act duty to
# report actively exploited vulnerabilities from 11 September 2026, CERT-In's responsible vulnerability disclosure
# policy, the CVE Numbering Authority programme, CSAF advisories and VEX, and the US Department of Defense "Hack the
# Pentagon" pilot in 2016 (more than 1,400 participants and 138 valid reports).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-disclose')
K = Kit()

K.code('securitytxt', r'''
# Check a security.txt file against RFC 9116: Contact and Expires are required, and Expires must be in the future
from datetime import datetime, timezone
text = """Contact: mailto:security@shop.example
Contact: https://shop.example/report
Expires: 2027-06-30T00:00:00Z
Policy: https://shop.example/security-policy
Preferred-Languages: en, hi"""
fields = {}
for line in text.splitlines():
    name, value = line.split(":", 1)
    fields.setdefault(name.strip(), []).append(value.strip())
now = datetime(2026, 12, 2, tzinfo=timezone.utc)
expires = datetime.fromisoformat(fields["Expires"][0].replace("Z", "+00:00"))
print(f"Contact present: {'Contact' in fields} ({len(fields['Contact'])} ways to reach us)")
print("Expires in future:", expires > now, f"({(expires - now).days} days left)")
print("Policy link:", fields.get("Policy", ["missing"])[0])
''')

K.code('triage', r'''
# Triage: group incoming reports and spot duplicates (made up reports)
reports = [(101, "IDOR on /orders/{id}", "/orders"), (102, "Order numbers of other users visible", "/orders"),
           (103, "Missing HSTS header", "/"), (104, "Self XSS in own profile name", "/profile"),
           (105, "Access control bug in orders page", "/orders")]
seen = {}
for rid, title, path in reports:
    if path in seen:
        print(f"#{rid} duplicate of #{seen[path]} ({path})")
    else:
        seen[path] = rid
        print(f"#{rid} new: {title}")
print("Always check duplicates by the affected endpoint and behaviour, not only by the title.")
''')

K.code('slas', r'''
# Are we answering researchers on time? (made up reports, hours)
TARGETS = {"first reply": 48, "triage done": 120}
reports = [(101, 20, 70), (103, 50, 100), (104, 10, 200), (105, 30, 90)]
for rid, reply, triage in reports:
    late = []
    if reply > TARGETS["first reply"]: late.append(f"first reply {reply} h")
    if triage > TARGETS["triage done"]: late.append(f"triage {triage} h")
    print(f"#{rid}", "on time" if not late else "LATE: " + ", ".join(late))
''')

K.code('rewards', r'''
# A simple reward table for a bounty programme (made up amounts, in dollars)
TABLE = {"critical": 5000, "high": 2000, "medium": 500, "low": 100}
valid = [("#101 order access bug", "high", True), ("#103 missing header", "low", False),
         ("#107 account takeover", "critical", True), ("#108 info leak in error", "medium", True)]
total = 0
for name, sev, in_scope in valid:
    pay = TABLE[sev] if in_scope else 0
    total += pay
    print(f"{name:26} {sev:8} {'in scope' if in_scope else 'out of scope (thank, no reward)':32} ${pay}")
print("total paid this month: $" + str(total))
''')

K.code('deadline', r'''
# A coordinated disclosure date with a 90 day window and a 30 day grace after a fix (Project Zero style)
from datetime import date, timedelta
reported = date(2026, 9, 1)
fixed = date(2026, 11, 15)
deadline = reported + timedelta(days=90)
print("90 day deadline:", deadline)
if fixed <= deadline:
    print("fixed in time on", fixed, "-> details published by", fixed + timedelta(days=30), "at the latest")
else:
    print("not fixed in time -> details may be published on", deadline)
''')

SECTXT = '''Contact: mailto:security@shop.example
Contact: https://shop.example/report
Expires: 2027-06-30T00:00:00Z
Encryption: https://shop.example/pgp-key.txt
Acknowledgments: https://shop.example/hall-of-fame
Policy: https://shop.example/security-policy
Preferred-Languages: en, hi
Canonical: https://shop.example/.well-known/security.txt'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why every organisation needs a way to hear about bugs', f'''
{talk('People outside your organisation will find bugs in your websites and apps, often by accident and often with good intentions. If they cannot find anyone to tell, or fear legal trouble, the bug stays open or appears on social media first. A vulnerability disclosure policy, called a VDP, fixes this: it says where to report, what is in scope, how you will respond and that you will not pursue good faith research. In 2016 the US Department of Defense ran a pilot called Hack the Pentagon, in which more than 1,400 people took part and 138 valid bugs were reported, and since 2020 all US federal agencies must publish a VDP. A bug bounty goes further and pays rewards for valid reports.')}
{risk('Without a reporting route, helpful finders give up or go public, and the organisation learns about its own bugs from the news or from attackers.')}
{wwh('A disclosure programme is the published way for outsiders to report vulnerabilities safely, and the internal process to triage, fix, credit and disclose them.',
     'Outside researchers find real bugs your own tests miss, and laws such as the EU Cyber Resilience Act now expect makers to handle vulnerability reports.',
     'Publish security.txt and a short VDP with safe harbour, staff triage, set reply targets, fix by priority, credit researchers, and add a bounty only when you can keep up.')}
{viz('ehdisclose')}
''', kw=['vulnerability disclosure', 'VDP', 'bug bounty', 'Hack the Pentagon', 'BOD 20-01', 'safe harbour', 'researchers', 'coordinated disclosure'])

K.lesson('vdp', 'Writing a VDP and security.txt', f'''
{talk('Start small. A security.txt file, defined in RFC 9116 in 2022, sits at /.well-known/security.txt on your website and tells finders how to reach you. It must include at least one Contact and an Expires date, so stale files are noticed. The policy page it links to should say: what is in scope and what is not, what testing is not allowed (such as denial of service, social engineering of staff or accessing other people’s data beyond what proves the bug), how fast you will reply, that you will not take legal action against good faith research that follows the rules, and how you will credit finders. The disclose.io project offers free templates, and ISO/IEC 29147 and 30111 describe the full process.')}
{show('A complete security.txt', SECTXT, {0: 'At least one Contact is required.', 2: 'Required. Renew before this date, or finders will doubt it is still watched.', 4: 'A public thank you page encourages good reports.', 7: 'Where the official copy lives, so copies elsewhere can be checked.'}, 'text')}
{run('securitytxt')}
''', kw=['security.txt', 'RFC 9116', '/.well-known', 'Contact', 'Expires', 'policy page', 'scope', 'safe harbour', 'disclose.io', 'ISO/IEC 29147', 'ISO/IEC 30111'])

K.lesson('triage', 'Triage: from inbox to ticket', f'''
{talk('Triage turns a stranger’s message into a prioritised ticket. Reply quickly to say the report arrived, even before you understand it. Then check whether it is in scope, whether it is a duplicate of a known issue, and whether you can reproduce it safely on a test system. Rate it, for example with CVSS, and hand it to the team that owns the code with a deadline from your vulnerability policy. Keep the researcher informed at each step. Many reports are not security bugs at all, such as a missing header with no real impact, and a polite explanation keeps good researchers coming back.')}
{run('triage')}
{run('slas')}
''', kw=['triage', 'acknowledge', 'scope check', 'duplicates', 'reproduce', 'CVSS', 'ticket', 'reply targets', 'researcher communication', 'informative reports'])

K.lesson('disclose', 'Fixing, crediting and disclosing', f'''
{talk('Once fixed, agree a disclosure date with the researcher. A common standard comes from Google Project Zero: details are published 90 days after the report, or 30 days after a fix if it is fixed in time, so users have time to update. For products other people run, publish an advisory, request a CVE ID, ideally as a CVE Numbering Authority yourself, and consider machine readable formats such as CSAF, with VEX statements to say which products are not affected. Credit the researcher by name if they wish. From 11 September 2026, the EU Cyber Resilience Act requires makers of products with digital elements to report actively exploited vulnerabilities to authorities quickly, so disclosure is becoming a legal process as well as a courtesy.')}
{run('deadline')}
{steps('After the fix', ['Confirm the fix with the researcher if they are willing.',
       'Agree the publication date.',
       'Publish an advisory: what, who is affected, how to fix, credit.',
       'Request a CVE ID for products others install or run.',
       'Add a test so the bug cannot quietly return.'])}
''', kw=['coordinated disclosure', '90 days', 'Project Zero', 'advisory', 'CVE ID', 'CNA', 'CSAF', 'VEX', 'credit', 'EU CRA reporting', 'regression test'])

K.lesson('bounty', 'Running a bug bounty well', f'''
{talk('A bug bounty pays for valid reports, usually through a platform such as HackerOne, Bugcrowd or Intigriti that handles identities, payments and some triage. Bounties bring many skilled eyes, but also many reports, so start private with a small invited group and a narrow scope, and widen it as your triage and fixing keep up. Publish a clear reward table by severity, pay promptly, and be consistent. A bounty does not replace your own testing: it is a final layer that catches what everything else missed.')}
{run('rewards')}
{versus('VDP or bug bounty', ['', 'Vulnerability disclosure policy', 'Bug bounty programme'], [
    ['Cost', 'Staff time only', 'Staff time plus rewards and platform fees'],
    ['Reports', 'Fewer, often found by chance', 'Many more, from people actively searching'],
    ['When to start', 'Now, for every organisation', 'When triage and fixing are mature'],
    ['Key risk', 'Slow replies lose trust', 'Queue overload and duplicates']], 'Every organisation needs a VDP. A bounty is optional and comes later.')}
''', kw=['bug bounty', 'HackerOne', 'Bugcrowd', 'Intigriti', 'private programme', 'reward table', 'scope', 'VDP vs bounty', 'platform', 'payments'])

K.lesson('setup', 'Setting it up: a VDP in one afternoon', f'''
{setup('Practical steps', [
    ['Mailbox', 'Create security@ your domain, read by at least two people, with an auto reply that confirms receipt.'],
    ['Policy', 'Adapt a disclose.io template: scope, rules, reply targets, safe harbour, credit.'],
    ['security.txt', 'Publish it at /.well-known/security.txt with Contact, Expires and Policy, and set a reminder before it expires.'],
    ['Tracking', 'Create a private ticket queue for reports, with fields for severity, owner and disclosure date.'],
    ['Legal', 'Have your legal team approve the safe harbour wording once.'],
    ['Practice', 'Send a test report from a colleague and time each step.']])}
{lab('Write a security.txt and a one page VDP for a made up online shop, then triage the five sample reports in this chapter, marking each as valid, duplicate or informative, with a reply message for each.')}
''', kw=['setup', 'security mailbox', 'auto reply', 'disclose.io template', 'security.txt', 'ticket queue', 'legal review', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in disclosure', f'''
{teams('Outside researchers act as an unpaid or rewarded red team within the published rules, and internal testers check reports before they are closed.',
       'Owns the mailbox or platform, triages, routes fixes, tracks deadlines, writes advisories and watches for exploitation of reported bugs.',
       'Turns patterns in reports into new detections and tests, so the same kind of bug is caught internally next time.')}
{detect('Programme health signals', [
    ['First replies slower than target', 'Ticket timestamps', 'Add a second triager, use an auto reply'],
    ['security.txt about to expire', 'Calendar reminder or monitor', 'Renew the Expires date'],
    ['Same bug class reported repeatedly', 'Report categories', 'Fix the root cause, add a test'],
    ['Researcher goes public in frustration', 'Social media, news', 'Review communication, apologise, fix'],
    ['Exploit attempts for a reported bug', 'WAF or app logs', 'Raise priority, mitigate now']])}
''', kw=['red team', 'blue team', 'purple team', 'programme health', 'root cause'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that bugs should be reported privately to the owner. A student writes a security.txt and a VDP. A professional runs triage and coordinated disclosure. An expert runs bounty programmes, a CNA and regulatory reporting for a product company.')}
{ladder(
    '<p>Report privately, never test without permission, read the rules.</p>',
    '<p>security.txt, VDP contents, safe harbour, triage basics.</p>',
    '<p>Triage at scale, reply targets, advisories, CVE IDs, 90 day disclosure.</p>',
    '<p>Bounty programmes, CNA operations, CSAF and VEX, CRA reporting, legal coordination.</p>')}
{grow('Explain what a VDP is.', 'Triage a set of reports.', 'Run a disclosure programme for a product.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: finders need a safe, clear route, or bugs go public first. Hack the Pentagon 2016, BOD 20-01.',
    '<b>VDP</b>: security.txt (RFC 9116, Contact and Expires required), scope, rules, reply targets, safe harbour, credit.',
    '<b>Triage</b>: reply fast, check scope and duplicates, reproduce safely, rate, route with a deadline.',
    '<b>Disclose</b>: agreed dates (90 days, 30 day grace), advisories, CVE IDs, CSAF and VEX, CRA reporting from September 2026.',
    '<b>Bounty</b>: start private and narrow, clear rewards, only when triage and fixing keep up.'],
    'Purple 2.2: security metrics and reporting.')}
{files('Two tasks: a security.txt checker and a duplicate finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Where does security.txt live?', ['/security', '/.well-known/security.txt', '/robots.txt', '/admin'], 1, 'Well known path.', 'Defined in RFC 9116.')
K.quiz('e', 'What is a VDP?', ['A virus', 'A vulnerability disclosure policy telling finders how to report safely', 'A firewall', 'A payment'], 1, 'Policy.', 'Every organisation should have one.')
K.quiz('e', 'What is safe harbour?', ['A port', 'A promise not to pursue good faith research that follows the rules', 'A backup', 'A ship'], 1, 'Legal comfort.', 'Encourages reporting.')
K.quiz('e', 'Which fields does RFC 9116 require in security.txt?', ['Name and phone', 'Contact and Expires', 'Policy only', 'None'], 1, 'Two required.', 'Others are optional.')
K.quiz('m', 'What is the first thing to do when a report arrives?', ['Ignore it', 'Confirm receipt quickly', 'Call the police', 'Delete it'], 1, 'Acknowledge.', 'Then triage.')
K.quiz('m', 'What is a duplicate report?', ['A copy of the policy', 'A report of a bug already known or reported', 'A long report', 'A report in two languages'], 1, 'Already known.', 'Check by endpoint and behaviour.')
K.quiz('m', 'What is Project Zero’s standard disclosure window?', ['7 days', '30 days', '90 days', '1 year'], 2, '90 days.', 'Plus up to 30 days after a fix.')
K.quiz('m', 'What should a VDP say is not allowed?', ['Reporting', 'Things like denial of service, social engineering of staff or touching other people’s data beyond proof', 'Using a browser', 'Reading the policy'], 1, 'Rules of testing.', 'Clear rules protect everyone.')
K.quiz('m', 'When should an organisation start a bug bounty?', ['Before anything else', 'When triage and fixing are mature, usually after a VDP', 'Never', 'Only after a breach'], 1, 'VDP first.', 'Start private and narrow.')
K.quiz('h', 'What did BOD 20-01 require?', ['Bug bounties for everyone', 'US federal agencies to publish vulnerability disclosure policies', 'Daily scans', 'Encryption'], 1, 'VDPs.', 'From CISA, 2020.')
K.quiz('h', 'What is a CNA?', ['A network', 'A CVE Numbering Authority that can assign CVE IDs', 'A cipher', 'A firewall brand'], 1, 'Assigns CVEs.', 'Many vendors become one.')
K.quiz('h', 'What does a VEX statement tell users?', ['The price', 'Whether a product is affected by a given vulnerability', 'The developer’s name', 'The CVSS score only'], 1, 'Affected or not.', 'Reduces needless alarm.')
K.quiz('x', 'From when must makers report actively exploited vulnerabilities under the EU CRA?', ['2020', '11 September 2026', '2030', 'Never'], 1, 'September 2026.', 'Main duties follow in December 2027.')
K.quiz('x', 'What did the US DOJ announce in May 2022?', ['A ban on research', 'It would not charge good faith security research under the CFAA', 'A new bounty', 'A new CVE format'], 1, 'Good faith policy.', 'Supports safe harbour.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A report came on 1 September with a 90 day window. How many days in September, October and November add to 91?', '91', '30 + 31 + 30.', ['September 30, October 31, November 30.', 'Add.', eq('91 days')], check=91)
K.calc('e', '5 reports arrived and 2 were duplicates. How many were new?', '3', '5 &minus; 2.', ['Total 5.', 'Duplicates 2.', eq('3')], check=3)
K.calc('e', 'Target first reply 48 hours. A reply took 50. How many hours late?', '2', '50 &minus; 48.', ['Took 50.', 'Target 48.', eq('2 hours')], check=2)
K.calc('m', 'Rewards: high 2,000, critical 5,000, medium 500. Total for one of each?', '7500', '2000 + 5000 + 500.', ['Add.', '= 7,500.', eq('7,500 dollars')], check=7500)
K.calc('m', 'Hack the Pentagon had 138 valid reports from about 1,400 people. About how many people per valid report, rounded?', '10', '1400 / 138.', ['1400 / 138 &asymp; 10.1.', 'Round.', eq('about 10')], check=10)
K.calc('m', 'security.txt expires 2027-06-30. Today is 2026-12-02. How many days are left?', '210', 'Count the days.', ['Dec 2 to Jun 30.', '29 + 31 + 28 + 31 + 30 + 31 + 30.', eq('210 days')], check=210)
K.calc('h', '40 reports a month, 60% are not valid. Triage takes 30 minutes each. How many hours a month go on invalid reports?', '12', '40 &times; 0.6 &times; 0.5.', ['Invalid: 24.', '&times; 0.5 h.', eq('12 hours')], check=12)
K.calc('h', 'Reported 1 September, fixed 15 November. The 90 day deadline is 30 November. How many days early was the fix?', '15', '30 &minus; 15.', ['Deadline 30 Nov.', 'Fixed 15 Nov.', eq('15 days early')], check=15)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sectxtcheck', 'e', 'A security.txt checker',
         '<p>Write <code>check_txt(text)</code> that returns a list of problems: add <code>"no contact"</code> if no line starts with <code>Contact:</code> and <code>"no expires"</code> if no line starts with <code>Expires:</code>. Return an empty list when both exist.</p>',
         '''
def check_txt(text):
    # your code here
    pass
''', [('check_txt("Contact: mailto:a@b.example\\nExpires: 2027-01-01T00:00:00Z")', []), ('check_txt("Policy: https://x.example")', ['no contact', 'no expires']), ('check_txt("Contact: mailto:a@b.example")', ['no expires'])],
         '''
def check_txt(text):
    lines = [l.strip() for l in text.splitlines()]
    out = []
    if not any(l.startswith("Contact:") for l in lines): out.append("no contact")
    if not any(l.startswith("Expires:") for l in lines): out.append("no expires")
    return out
''', 'Split into lines and use any() with startswith.', '<p>Two required fields, two checks.</p>')
K.assign('dupfinder', 'm', 'A duplicate finder',
         '<p>Write <code>dups(reports)</code>. Each report is (id, path). Return a dictionary mapping each duplicate id to the id of the first report with the same path.</p>',
         '''
def dups(reports):
    # your code here
    pass
''', [('dups([(1, "/a"), (2, "/b"), (3, "/a")])', {3: 1}), ('dups([])', {}), ('dups([(5, "/x"), (6, "/x"), (7, "/x")])', {6: 5, 7: 5})],
         '''
def dups(reports):
    first, out = {}, {}
    for rid, path in reports:
        if path in first:
            out[rid] = first[path]
        else:
            first[path] = rid
    return out
''', 'Remember the first id for each path in a dictionary.', '<p>Fast duplicate handling keeps triage queues short.</p>')

K.must('Why', 'Finders need a safe route or bugs go public first. Hack the Pentagon 2016, BOD 20-01, EU CRA.')
K.must('VDP', 'security.txt at /.well-known (RFC 9116, Contact and Expires required), scope, rules, reply targets, safe harbour, credit.')
K.must('Triage', 'Acknowledge fast, scope, duplicates, reproduce safely, rate, route with a deadline, keep the researcher informed.')
K.must('Disclose', '90 days plus 30 day grace, advisories, CVE IDs and CNAs, CSAF and VEX, CRA reporting from 11 September 2026.')
K.must('Bounty', 'After a VDP, start private and narrow, clear reward table, pay promptly, only when triage keeps up.')

T = K.topic(
    slug='eh-disclose', topic='eh-disclose', step=(2, 'Programmes and people', 'eh-p2', 'Running disclosure and bug bounty programmes, measuring security, and building a career in defence.', 'Purple teaming and programmes'),
    title='Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure', short='Disclosure and bug bounty', badge='2.1', minutes=75,
    lead='How defenders hear about and handle bugs found by outsiders: security.txt and a vulnerability disclosure policy with safe harbour, triage, fixing and crediting, coordinated disclosure, and running a bug bounty well.',
    desc='vulnerability disclosure policy, VDP, security.txt, RFC 9116, safe harbour, disclose.io, ISO 29147, ISO 30111, triage, duplicates, coordinated disclosure, 90 days, CVE, CNA, CSAF, VEX, bug bounty, HackerOne, Bugcrowd, BOD 20-01, EU CRA',
    summary='Why a reporting route matters, writing a VDP and security.txt, triage, disclosure, running a bounty, a one afternoon setup and team roles.',
    keywords=['VDP', 'security.txt', 'bug bounty', 'triage', 'coordinated disclosure', 'safe harbour'],
    recap='<p>Publish security.txt and a VDP with safe harbour, reply fast, triage carefully, fix by priority, credit finders, disclose together, and add a bounty only when you can keep up.</p>',
    added='2026-12-02')
