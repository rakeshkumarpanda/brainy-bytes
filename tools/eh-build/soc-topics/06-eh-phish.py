# SOC 2.2: phishing response. Checked against RFC 7208 (SPF, including the limit of 10 DNS lookups), RFC 6376 (DKIM),
# RFC 7489 (DMARC policies none, quarantine and reject, alignment, aggregate reports), the Google and Yahoo bulk sender
# requirements from February 2024 (SPF, DKIM and DMARC for senders of 5,000 or more messages a day, spam rate under
# 0.3 percent, one click unsubscribe), the FBI IC3 2024 Internet Crime Report (16.6 billion dollars of reported losses,
# about 2.77 billion of them from business email compromise), the Verizon 2024 DBIR (median 21 seconds to click and
# 28 more seconds to enter data), CISA guidance on phishing resistant MFA (2022), MITRE ATT&CK T1566 Phishing,
# T1114.003 Email Forwarding Rule and T1564.008 Email Hiding Rules, and the US Department of Justice case against
# Evaldas Rimasauskas, who tricked Google and Facebook with fake invoices between 2013 and 2015.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-phish')
K = Kit()

K.code('headers', r'''
# Read the Authentication-Results line that your mail server adds to every message (made up messages)
msgs = [("news@bank.example", "spf=pass dkim=pass dmarc=pass"),
        ("payroll@ourco.example", "spf=fail dkim=none dmarc=fail"),
        ("payroll@0urco.example", "spf=pass dkim=pass dmarc=pass"),
        ("hr@ourco.example", "spf=softfail dkim=pass dmarc=pass")]
for sender, line in msgs:
    r = dict(part.split("=") for part in line.split())
    domain = sender.split("@")[1]
    if r["dmarc"] == "fail":
        print(f"{sender:24} DMARC failed: quarantine or reject")
    else:
        print(f"{sender:24} authenticated as {domain}, now check it is the domain you expect")
print("DMARC passes when SPF or DKIM passes with a domain matching the From address. One is enough.")
''')

K.code('lookalike', r'''
# Spot domains that look like ones you trust (made up domains)
TRUSTED = ["ourco.example", "bank.example", "supplier.example"]
SWAPS = [("0", "o"), ("1", "l"), ("rn", "m"), ("vv", "w")]

def normal(d):
    for a, b in SWAPS:
        d = d.replace(a, b)
    return d

def one_off(a, b):          # same length and exactly one character different
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1

for d in ["ourco.example", "0urco.example", "bamk.example", "supp1ier.example", "weather.example"]:
    if d in TRUSTED:
        verdict = "trusted"
    elif normal(d) in TRUSTED:
        verdict = f"LOOKALIKE of {normal(d)} (swapped characters)"
    else:
        near = [t for t in TRUSTED if one_off(d, t)]
        verdict = f"LOOKALIKE of {near[0]} (one character different)" if near else "unrelated"
    print(f"{d:18} {verdict}")
''')

K.code('defang', r'''
# Defang links and addresses before pasting them into a ticket or chat, so nobody clicks them by accident
iocs = ["https://0urco.example/login?next=payroll", "http://203.0.113.7/a.html", "payroll@0urco.example"]

def defang(s):
    return s.replace("http", "hxxp").replace(".", "[.]").replace("@", "[@]")

def refang(s):
    return s.replace("hxxp", "http").replace("[.]", ".").replace("[@]", "@")

for x in iocs:
    print(defang(x))
print("round trip works:", all(refang(defang(x)) == x for x in iocs))
''')

K.code('scope', r'''
# Who needs what? Combine the mail log with proxy logs for visits to the fake site (made up users)
recipients = ["asha", "ben", "chen", "dev", "eli", "fay"]
proxy = [("ben", "GET"), ("chen", "GET"), ("chen", "POST"), ("fay", "GET")]   # requests to 0urco.example

clicked = sorted({user for user, method in proxy})
entered = sorted({user for user, method in proxy if method == "POST"})
print("received:", len(recipients), "people -> pull the email from every inbox")
print("clicked:", ", ".join(clicked), "-> check their devices with EDR")
print("sent a form:", ", ".join(entered), "-> reset password, revoke sessions, check MFA methods and inbox rules")
print("did not click:", ", ".join(u for u in recipients if u not in clicked), "-> thank them, no action")
''')

K.code('rules', r'''
# After a stolen password, look for inbox rules that forward or hide mail (made up rules)
rules = [("asha", "Move newsletters", "move to Newsletters", None),
         ("chen", ".", "forward", "chen.backup@freemail.example"),
         ("chen", "x", "move to RSS Feeds, mark as read", None),
         ("dev", "Boss mail", "forward", "dev.phone@ourco.example")]
for user, name, action, target in rules:
    flags = []
    if target and not target.endswith("@ourco.example"):
        flags.append("forwards outside the company")
    if "RSS" in action or "delete" in action:
        flags.append("hides mail where nobody looks")
    if len(name) <= 1:
        flags.append("one character name")
    print(f"{user:5} rule {name!r:20}", " + ".join(flags) if flags else "looks normal")
''')

DNSREC = '''ourco.example.                  TXT  "v=spf1 include:_spf.mailhost.example -all"
sel1._domainkey.ourco.example.  TXT  "v=DKIM1; k=rsa; p=MIIBIjANBgkqh...(public key)"
_dmarc.ourco.example.           TXT  "v=DMARC1; p=reject; rua=mailto:dmarc-reports@ourco.example"
parked.example.                 TXT  "v=spf1 -all"
_dmarc.parked.example.          TXT  "v=DMARC1; p=reject"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why phishing is still the front door', f'''
{talk('Phishing means tricking a person, usually by email, text or phone, into clicking a link, opening a file, typing a password or sending money. It works because it targets people, and people are busy and trusting. The FBI’s 2024 Internet Crime Report counted 16.6 billion dollars of reported losses, and business email compromise, where criminals pose as a boss or a supplier to redirect payments, made up about 2.77 billion of that. Verizon’s 2024 breach report found that when people fall for a phishing email, the median time to click is 21 seconds after opening it, and only 28 more seconds pass before they type their details. Big companies are not immune: between 2013 and 2015 one man sent fake invoices pretending to be a real hardware supplier and tricked Google and Facebook into paying more than 100 million dollars. He was caught, most of the money was recovered, and he went to prison. So defenders plan for some phishing to get through, and make it easy to report and quick to clean up.')}
{risk('A single convincing email can steal a password, plant malware or move money. Without fast reporting and response, one person’s mistake becomes a company wide incident.')}
{wwh('Phishing response is how a team stops fake messages before delivery, helps people spot and report the ones that arrive, and cleans up quickly when someone is caught.',
     'Phishing is the most common way intruders get their first foothold or steal money, and it needs both technical and human defences.',
     'Publish SPF, DKIM and DMARC, filter and check links, watch for lookalike domains, use phishing resistant MFA, give everyone a report button, and follow a tested playbook.')}
{viz('ehphish')}
''', kw=['phishing', 'business email compromise', 'BEC', 'IC3 2024', 'DBIR 2024', '21 seconds', 'fake invoices', 'Google', 'Facebook', 'report button'])

K.lesson('kinds', 'The many shapes of phishing', f'''
{talk('Phishing comes in many forms, and each needs a slightly different defence. Knowing the shapes helps you write playbooks and training that match what really arrives. Notice that several of these never touch email at all, so email filters alone cannot be the whole answer.')}
{table(['Kind', 'What it looks like', 'Main defence'], [
    ['Mass phishing', 'The same fake parcel or bank message sent to thousands', 'Mail filtering, link checks, reporting'],
    ['Spear phishing', 'A message tailored to one person, using their name, job or projects', 'Training with realistic examples, reporting, MFA'],
    ['Whaling', 'Spear phishing aimed at senior leaders', 'Extra protection and coaching for executives'],
    ['Business email compromise', 'A message from a real or faked boss or supplier asking for a payment or bank change', 'Call back rule using a number already on file, two person approval'],
    ['Smishing and vishing', 'Text messages or phone calls pretending to be the bank or IT support', 'Never act on inbound calls, call back on known numbers'],
    ['Quishing', 'A QR code in an email or on a poster leading to a fake sign in page', 'Treat QR codes like links, scan them with a link checker'],
    ['Callback phishing', 'An email with a phone number for a fake subscription renewal', 'Training, and checking the number on the company’s real site'],
    ['Fake pages in the middle', 'A fake site that passes your real sign in through and copies the session afterwards', 'Phishing resistant MFA such as passkeys, and checking unusual sessions']])}
{attck([['T1566.001', 'Phishing: spearphishing attachment', 'Mail filter detonation, attachment type rules'],
        ['T1566.002', 'Phishing: spearphishing link', 'Link rewriting and checking at click time, reporting'],
        ['T1566.004', 'Phishing: spearphishing voice', 'Call back rule, help desk identity checks']])}
''', kw=['spear phishing', 'whaling', 'BEC', 'smishing', 'vishing', 'quishing', 'QR code', 'callback phishing', 'adversary in the middle', 'T1566'])

K.lesson('auth', 'SPF, DKIM and DMARC: proving where email came from', f'''
{talk('Email was designed long ago without any way to prove who sent it. Three checks were added later, and each one is a text record you publish in DNS. SPF lists which servers may send email for your domain. DKIM adds a digital signature to each message, and receivers check it with a public key you publish. DMARC ties them together: it checks that SPF or DKIM passed for the same domain the reader sees in the From line, which is called alignment, and it tells receivers what to do when the check fails. The policy p=none only collects reports, p=quarantine sends failures to spam, and p=reject refuses them. Since February 2024, Google and Yahoo require anyone sending 5,000 or more messages a day to their users to have SPF, DKIM and DMARC in place.')}
{show('Records for a company domain and a parked domain', DNSREC, {0: 'Only the mail host listed here may send for ourco.example. -all means everything else fails.', 1: 'The public half of the DKIM key. The private half stays on the mail server.', 2: 'Refuse mail that fails, and send daily summary reports to this mailbox.', 3: 'A domain that never sends email says so, so nobody can pretend to send from it.', 4: 'Parked domains should have p=reject too.'}, 'text')}
{run('headers')}
{note('These checks prove that the sender owns the domain in the From line. They do not prove the sender is honest. A criminal can buy 0urco.example and pass all three for that domain. That is why lookalike checks and people still matter.', 'warn')}
{deep('Moving safely to p=reject', '<p>Start with <code>p=none</code> and read the aggregate reports for a few weeks. They list every server sending as your domain, including forgotten ones such as a marketing tool or a ticket system. Add each real sender to SPF or set up DKIM for it. Then move to <code>p=quarantine</code>, watch again, and finally to <code>p=reject</code>. Remember SPF allows at most 10 DNS lookups, so long include lists can break it.</p>')}
''', kw=['SPF', 'DKIM', 'DMARC', 'RFC 7208', 'RFC 6376', 'RFC 7489', 'alignment', 'p=none', 'p=quarantine', 'p=reject', 'aggregate reports', 'Authentication-Results', 'Google Yahoo 2024', 'parked domains'])

K.lesson('lookalike', 'Lookalike domains and handling links safely', f'''
{talk('When a company protects its own domain with DMARC, criminals register a domain that looks almost the same: a zero instead of the letter o, rn instead of m, or an extra word such as ourco-payroll.example. Defenders watch new domain registrations and certificate logs for names close to their own, and mail filters can flag lookalikes of the company and its suppliers. Many companies also add a banner to emails from outside, so a message from a lookalike domain is clearly marked as external. When analysts share suspicious links in tickets or chat, they defang them first, for example hxxps and [.] instead of https and a dot, so nobody clicks by accident.')}
{run('lookalike')}
{run('defang')}
{steps('Checking a suspicious link safely', ['Do not click it on your normal computer.',
       'Hover or copy it, and read the real domain carefully from right to left.',
       'Look it up in your mail filter, URL reputation service or a sandbox your team has approved.',
       'Share it only in defanged form.',
       'Add confirmed fake domains to your block list and to the case notes.'])}
''', kw=['lookalike domains', 'typosquatting', 'homoglyphs', 'certificate transparency', 'external banner', 'defang', 'hxxp', 'link check', 'sandbox', 'block list'])

K.lesson('respond', 'The phishing playbook: from one report to a clean mailbox', f'''
{talk('A good phishing response follows the same steps every time. First, confirm and scope: is it really phishing, and who else got it? Search the mail system for the same sender, subject or link. Then contain: pull the email from every inbox, block the sender and the fake site, and find who clicked by checking proxy or DNS logs. For anyone who typed a password, reset it, revoke their active sessions, because a reset alone may leave existing sign ins working, check for new MFA methods, and look for mailbox rules that forward or hide mail, which intruders often add to keep watching quietly. Finally, close the loop: thank the reporter, tell people what to look for, and note what would have stopped it sooner.')}
{run('scope')}
{run('rules')}
{attck([['T1114.003', 'Email collection: email forwarding rule', 'Alert on new rules forwarding outside the company'],
        ['T1564.008', 'Hide artefacts: email hiding rules', 'Alert on rules moving mail to RSS, Archive or Deleted folders'],
        ['T1078', 'Valid accounts', 'Sign in alerts for new countries or devices, session revocation']])}
''', kw=['phishing playbook', 'scope', 'purge', 'search and delete', 'proxy logs', 'DNS logs', 'password reset', 'revoke sessions', 'MFA methods', 'inbox rules', 'forwarding', 'T1114.003', 'T1564.008'])

K.lesson('people', 'People as the last layer: reporting, MFA and payment rules', f'''
{talk('People are not the weakest link if they have good tools and support. A report button in the mail client turns every employee into a sensor, and fast thanks keeps them reporting. Training works best when it is short, regular and realistic, and when clicking leads to a kind explanation rather than shame. Two technical steps protect people even when they are fooled. Phishing resistant MFA, such as passkeys and security keys, is tied to the real website’s address, so a fake page cannot use it, which is why CISA recommends it. And for money, a simple rule beats every filter: any request to change bank details or make an urgent payment must be confirmed by calling a phone number already on file, never one in the email.')}
{versus('Which second factor stops a fake page', ['', 'App codes and SMS', 'Passkeys and security keys'], [
    ['Can a person type it into a fake page', 'Yes', 'No, it only works on the real site'],
    ['Can a fake page in the middle reuse it', 'Yes, it passes the code on at once', 'No, it is tied to the real site’s address'],
    ['CISA view', 'Better than a password alone', 'Phishing resistant, recommended']], 'Roll out passkeys first for admins, finance and executives.')}
{steps('A healthy reporting culture', ['Put one clear Report button in every mail client.',
       'Thank every reporter quickly, even for false alarms.',
       'Share real examples, with personal details removed, in short monthly updates.',
       'Measure how many people report, not only how many click.',
       'Never punish someone for being caught. Punishment stops reporting.'])}
''', kw=['report button', 'security awareness', 'training', 'phishing simulation', 'phishing resistant MFA', 'passkeys', 'FIDO2', 'security keys', 'CISA', 'call back rule', 'payment verification'])

K.lesson('setup', 'Setting it up: email defences you can practise with', f'''
{setup('Practise email defence safely', [
    ['Read headers', 'In Gmail use Show original, in Outlook view message source, in Thunderbird View Source. Find Authentication-Results in your own real mail.'],
    ['Check records', 'Look up SPF and DMARC for domains you use with <code>nslookup -type=txt _dmarc.example.com</code> or <code>dig txt _dmarc.example.com</code>.'],
    ['Your own domain', 'If you own a small domain, publish SPF, DKIM through your mail provider and DMARC with p=none, then read the reports.'],
    ['Report parsing', 'Run the open source parsedmarc tool in your lab to turn DMARC XML reports into readable tables.'],
    ['Case tracking', 'Log each practice report as a case in TheHive or a simple ticket list, with defanged indicators.'],
    ['Simulations', 'Phishing simulations at work need written approval from leadership and HR, and must never collect real passwords.']])}
{lab('Open five emails in your own inbox, including one newsletter and one from a friend. For each, write down the spf, dkim and dmarc results and the domain they passed for. Then look up the DMARC policy of three well known domains and note which use reject.')}
''', kw=['setup', 'Show original', 'message source', 'nslookup', 'dig', 'parsedmarc', 'TheHive', 'phishing simulation', 'lab'])

K.lesson('teams', 'Red, Blue and Purple against phishing', f'''
{teams('With written approval, runs phishing simulations and awareness tests that never collect real passwords, to measure how people and filters respond.',
       'Runs the mail filters and DMARC, handles every report, purges and blocks, resets accounts and hunts for inbox rules and strange sign ins.',
       'Sends agreed test messages through each layer together, checks which layer caught them and how fast the SOC responded, and tunes filters and playbooks.')}
{detect('Signs of a phishing compromise', [
    ['New inbox rule forwarding outside', 'Mailbox audit log', 'Remove rule, reset account, review what was forwarded'],
    ['Sign in from a new country right after a click', 'Identity provider sign in logs', 'Revoke sessions, reset password'],
    ['Many people received the same link', 'Mail trace or search', 'Purge from all inboxes, block the domain'],
    ['Request to change supplier bank details', 'Finance process', 'Call back on the known number before any change'],
    ['New MFA method added unexpectedly', 'Identity audit log', 'Remove it, confirm with the user by phone']])}
''', kw=['red team', 'blue team', 'purple team', 'phishing simulation', 'detection'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the signs of phishing and uses the report button. A student reads headers and explains SPF, DKIM and DMARC. A professional runs the phishing playbook, scopes and purges campaigns and moves domains to p=reject. An expert designs company wide email security, BEC controls with finance, and measures how fast reports turn into blocks.')}
{ladder(
    '<p>Spot urgency, odd senders and strange links. Report, do not delete.</p>',
    '<p>Read Authentication-Results, explain SPF, DKIM and DMARC, defang links.</p>',
    '<p>Scope and purge campaigns, revoke sessions, find malicious inbox rules, run DMARC to reject.</p>',
    '<p>Email security architecture, phishing resistant MFA rollout, BEC controls, reporting culture metrics.</p>')}
{grow('Explain SPF, DKIM and DMARC.', 'Handle a reported phishing email end to end.', 'Design an organisation’s email defence.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: phishing is the most common front door. IC3 2024: 16.6 billion dollars lost, BEC about 2.77 billion. People click within seconds.',
    '<b>Kinds</b>: mass, spear, whaling, BEC, smishing, vishing, quishing, callback, fake pages in the middle.',
    '<b>Email checks</b>: SPF lists servers, DKIM signs, DMARC aligns and sets policy. Move from p=none to p=reject. They prove the domain, not honesty.',
    '<b>Lookalikes and links</b>: watch similar domains, mark external mail, defang links when sharing.',
    '<b>Respond</b>: scope, purge, block, reset, revoke sessions, check MFA methods and inbox rules, thank the reporter.',
    '<b>People</b>: report button, kind training, passkeys, call back rule for payments.'],
    'SOC 2.3: ransomware readiness.')}
{files('Two tasks: a link defanger and a DMARC record reader.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What should you do with a suspicious email at work?', ['Delete it quietly', 'Use the report button', 'Forward it to friends', 'Click to check'], 1, 'Report.', 'Reports let the SOC protect everyone else.')
K.quiz('e', 'What is business email compromise?', ['A virus', 'Posing as a boss or supplier to redirect payments', 'A spam filter', 'A backup'], 1, 'Money.', 'Often no link or attachment at all.')
K.quiz('e', 'What is quishing?', ['Phishing by QR code', 'A fishing game', 'A password manager', 'A firewall'], 0, 'QR codes.', 'Treat a QR code like a link.')
K.quiz('e', 'Why defang a link like hxxps://0urco[.]example?', ['To make it faster', 'So nobody clicks it by accident when it is shared', 'To encrypt it', 'To hide it from the SOC'], 1, 'Safe sharing.', 'Common in tickets and chat.')
K.quiz('m', 'What does SPF check?', ['The message signature', 'Whether the sending server is allowed to send for the domain', 'The spelling', 'The attachment'], 1, 'Allowed servers.', 'Published as a DNS TXT record.')
K.quiz('m', 'What does DKIM add?', ['A digital signature checked with a public key in DNS', 'A password', 'A QR code', 'A banner'], 0, 'Signature.', 'It also shows the message was not changed.')
K.quiz('m', 'What does DMARC p=none do?', ['Refuses failing mail', 'Only collects reports, delivery continues', 'Deletes all mail', 'Turns off SPF'], 1, 'Watch only.', 'A starting point, not the goal.')
K.quiz('m', 'An email from payroll@0urco.example passes SPF, DKIM and DMARC. What does that prove?', ['It is safe', 'The sender controls 0urco.example, nothing more', 'It came from ourco.example', 'It has no links'], 1, 'Domain, not honesty.', 'Lookalike checks catch this.')
K.quiz('m', 'Why revoke sessions as well as resetting a stolen password?', ['It is faster', 'Existing sign ins may keep working after a reset', 'Law requires it', 'To delete the mailbox'], 1, 'Live sessions.', 'Also check MFA methods and inbox rules.')
K.quiz('h', 'Why are passkeys called phishing resistant?', ['They are longer', 'They are tied to the real site’s address, so a fake page cannot use them', 'They use SMS', 'They change daily'], 1, 'Bound to origin.', 'CISA recommends them.')
K.quiz('h', 'What is the safest defence against a fake request to change supplier bank details?', ['A stronger spam filter', 'Calling the supplier on a number already on file', 'Replying to the email', 'Asking in the same thread'], 1, 'Call back.', 'Never use contact details from the request.')
K.quiz('h', 'An intruder adds a rule moving mail to RSS Feeds. Which ATT&CK technique is that?', ['T1566.001', 'T1564.008 email hiding rules', 'T1078', 'T1110'], 1, 'Hiding rules.', 'Alert on rules that move or delete mail.')
K.quiz('x', 'What did Google and Yahoo require from February 2024 for senders of 5,000 or more messages a day?', ['Nothing new', 'SPF, DKIM and DMARC, easy unsubscribe and low spam rates', 'Only SPF', 'Paid certificates'], 1, 'Bulk senders.', 'Spam rate kept under 0.3 percent.')
K.quiz('x', 'In the 2013 to 2015 fake invoice case, how did the criminal fool Google and Facebook?', ['By hacking servers', 'By posing as a real hardware supplier with fake invoices', 'With ransomware', 'With a QR code'], 1, 'BEC.', 'Over 100 million dollars, later mostly recovered.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In a simulation, 40 of 200 staff reported the email. What percent reported?', '20', '40 / 200.', ['40 / 200 = 0.2.', '&times; 100.', eq('20%')], check=20)
K.calc('e', 'What is the most DNS lookups an SPF check may make?', '10', 'RFC 7208.', ['SPF counts include, a, mx and similar terms.', 'The limit stops slow or looping checks.', eq('10 lookups')], check=10)
K.calc('e', 'Median 21 seconds to click, then 28 seconds to enter details. Total seconds?', '49', '21 + 28.', ['Click: 21 s.', 'Details: 28 s.', eq('49 seconds')], check=49)
K.calc('m', 'How many characters differ between ourco.example and 0urco.example?', '1', 'Compare position by position.', ['Same length.', 'Only the first character differs.', eq('1')], check=1)
K.calc('m', 'Twelve people got the email and 3 clicked. How many did not click?', '9', '12 &minus; 3.', ['Received: 12.', 'Clicked: 3.', eq('9')], check=9)
K.calc('m', 'A bulk sender sends 1,000,000 messages. At a 0.3 percent spam rate, how many complaints is that?', '3000', '1,000,000 &times; 0.003.', ['0.3% = 0.003.', 'Multiply.', eq('3,000')], check=3000)
K.calc('h', 'BEC losses were 2.77 billion of 16.6 billion dollars. What percent, to one decimal place?', '16.7', '2.77 / 16.6 &times; 100.', ['2.77 / 16.6 &asymp; 0.1669.', '&times; 100, round.', eq('16.7%')], check=16.7)
K.calc('h', 'Training raised the report rate from 20% to 60% among 500 staff. How many more people now report?', '200', '500 &times; 0.4.', ['Before: 100.', 'After: 300.', eq('200 more')], check=200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('defanger', 'e', 'A link defanger',
         '<p>Write <code>defang(text)</code> that replaces <code>http</code> with <code>hxxp</code>, every dot with <code>[.]</code> and every <code>@</code> with <code>[@]</code>.</p>',
         '''
def defang(text):
    # your code here
    pass
''', [('defang("https://a.example/x")', 'hxxps://a[.]example/x'), ('defang("bob@b.example")', 'bob[@]b[.]example'), ('defang("plain")', 'plain')],
         '''
def defang(text):
    return text.replace("http", "hxxp").replace(".", "[.]").replace("@", "[@]")
''', 'Chain three replace calls.', '<p>Safe sharing of indicators is a daily SOC habit.</p>')
K.assign('dmarcread', 'm', 'A DMARC record reader',
         '<p>Write <code>policy(record)</code>. A record looks like <code>"v=DMARC1; p=reject; rua=mailto:r@x.example"</code>, made of tag=value parts separated by semicolons. Return the value of <code>p</code>, or <code>"missing"</code> if the record does not start with <code>v=DMARC1</code> or has no p tag.</p>',
         '''
def policy(record):
    # your code here
    pass
''', [('policy("v=DMARC1; p=reject; rua=mailto:r@x.example")', 'reject'), ('policy("v=DMARC1;p=none")', 'none'), ('policy("v=spf1 -all")', 'missing'), ('policy("v=DMARC1; rua=mailto:r@x.example")', 'missing')],
         '''
def policy(record):
    parts = [p.strip() for p in record.split(";") if p.strip()]
    if not parts or parts[0] != "v=DMARC1":
        return "missing"
    tags = dict(p.split("=", 1) for p in parts[1:] if "=" in p)
    return tags.get("p", "missing")
''', 'Split on the semicolon, strip spaces, check the first part, then build a dictionary.', '<p>Reading DMARC records is the first step in every email security review.</p>')

K.must('Why', 'Phishing is the most common front door. IC3 2024: 16.6 billion dollars lost, BEC about 2.77 billion. Median 21 seconds to click.')
K.must('Kinds', 'Mass, spear, whaling, BEC, smishing, vishing, quishing, callback, fake pages in the middle. T1566.')
K.must('Email checks', 'SPF allowed servers (10 lookup limit), DKIM signatures, DMARC alignment and policy none, quarantine, reject. Proves domain, not honesty.')
K.must('Respond', 'Scope, purge, block, find clickers, reset and revoke sessions, check MFA methods and inbox rules (T1114.003, T1564.008), thank the reporter.')
K.must('People', 'Report button, kind training, passkeys, call back rule for payment changes, defang links when sharing.')

T = K.topic(
    slug='eh-phish', topic='eh-phish', step=(2, 'Responding', 'eh-s2', 'Handling incidents from first alert to lessons learned: response playbooks, phishing and ransomware.', 'Security operations'),
    title='Phishing response: SPF, DKIM, DMARC, lookalikes, the playbook and people', short='Phishing response', badge='2.2', minutes=80,
    lead='How defenders handle phishing: the many shapes of it, proving senders with SPF, DKIM and DMARC, catching lookalike domains, scoping and cleaning up a campaign, and helping people with reporting, passkeys and payment rules.',
    desc='phishing, spear phishing, BEC, smishing, vishing, quishing, SPF, DKIM, DMARC, p=reject, alignment, lookalike domains, defang, purge, revoke sessions, inbox rules, T1566, T1114.003, T1564.008, passkeys, phishing resistant MFA, report button, IC3 2024',
    summary='Why phishing matters, its kinds, SPF, DKIM and DMARC, lookalikes and safe links, the response playbook, people and MFA, setup and team roles.',
    keywords=['phishing', 'DMARC', 'SPF', 'DKIM', 'business email compromise', 'report button'],
    recap='<p>Publish SPF, DKIM and DMARC and move to reject, watch lookalikes, make reporting easy, purge and reset fast, check inbox rules, and confirm payment changes by phone.</p>',
    added='2026-12-02')
