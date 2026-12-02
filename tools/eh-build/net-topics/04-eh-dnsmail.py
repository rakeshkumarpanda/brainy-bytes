# Network 2.2: DNS and email defence. Checked against RFC 7208 (SPF), RFC 6376 (DKIM), RFC 7489 (DMARC), RFC 8461
# (MTA-STS), RFC 8460 (SMTP TLS reporting), RFC 4033 to 4035 (DNSSEC), RFC 8484 (DNS over HTTPS) and RFC 7858 (DNS
# over TLS), Google's and Yahoo's bulk sender requirements in force from February 2024 (SPF, DKIM, DMARC of at
# least p=none for senders of more than 5,000 messages a day to Gmail, one click unsubscribe, low spam rates),
# CISA and NSA guidance on protective DNS, the CISA Emergency Directive 19-01 on DNS infrastructure tampering
# (January 2019), Cisco Talos reporting on the Sea Turtle DNS hijacking campaign (2019), and the FBI IC3 reporting
# that business email compromise causes some of the largest reported losses of any cybercrime type.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-dnsmail')
K = Kit()

K.code('spf', r'''
# A tiny SPF checker: is the sending server's address allowed by the domain's SPF record? (made up records)
import ipaddress as ip

DNS = {
    "shop.example": "v=spf1 ip4:192.0.2.0/28 include:_spf.mailhost.example -all",
    "_spf.mailhost.example": "v=spf1 ip4:198.51.100.0/24 -all",
}

def spf(domain, sender_ip, depth=0):
    record = DNS.get(domain, "")
    if depth > 10 or not record.startswith("v=spf1"):
        return "none"
    for term in record.split()[1:]:
        if term.startswith("ip4:") and ip.ip_address(sender_ip) in ip.ip_network(term[4:]):
            return "pass"
        if term.startswith("include:") and spf(term[8:], sender_ip, depth + 1) == "pass":
            return "pass"
        if term in ("-all", "~all"):
            return "fail" if term == "-all" else "softfail"
    return "neutral"

for addr in ["192.0.2.5", "198.51.100.40", "203.0.113.9"]:
    print(f"mail from {addr:15} for shop.example -> SPF {spf('shop.example', addr)}")
''')

K.code('dmarc', r'''
# Parse a DMARC record and decide what a receiver does when a message fails (made up record)
def parse(record):
    return dict(part.strip().split("=", 1) for part in record.split(";") if "=" in part)

rec = parse("v=DMARC1; p=quarantine; pct=100; rua=mailto:dmarc-reports@shop.example; adkim=s; aspf=r")
print("policy:", rec["p"], "| reports to:", rec["rua"], "| DKIM alignment:", "strict" if rec.get("adkim") == "s" else "relaxed")

def outcome(spf_aligned, dkim_aligned, policy):
    if spf_aligned or dkim_aligned:
        return "DMARC pass -> deliver"
    return {"none": "fail -> deliver, report only", "quarantine": "fail -> spam folder", "reject": "fail -> refuse"}[policy]

for s, d in [(True, True), (False, True), (False, False)]:
    print(f"spf aligned={s!s:5} dkim aligned={d!s:5} -> {outcome(s, d, rec['p'])}")
''')

K.code('dkim_idea', r'''
# The idea behind DKIM: sign with a private key, anyone can check with the public key published in DNS.
# Real DKIM uses RSA or Ed25519. This teaching version uses an HMAC only to show "changed content fails".
import hmac, hashlib, base64

SIGNING_KEY = b"held-only-by-the-shop"        # stands in for the private key

def sign(headers_and_body: str) -> str:
    return base64.b64encode(hmac.new(SIGNING_KEY, headers_and_body.encode(), hashlib.sha256).digest()).decode()

msg = "From: billing@shop.example\nSubject: Your invoice\n\nTotal: 1,250 rupees"
sig = sign(msg)
changed = msg.replace("1,250", "12,500")
print("original verifies:", hmac.compare_digest(sig, sign(msg)))
print("changed verifies :", hmac.compare_digest(sig, sign(changed)))
''')

K.code('lookalike', r'''
# Find look alike domains of your own name using a similarity score (made up list of new registrations)
from difflib import SequenceMatcher

ours = "shopexample"
newly_registered = ["shop-example.co", "shopexamp1e.com", "weather-today.net", "shopexampel.com", "shoppexample.com"]
for d in newly_registered:
    label = d.split(".")[0].replace("-", "")            # ignore hyphens when comparing
    score = SequenceMatcher(None, ours, label).ratio()  # 1.0 means identical
    print(f"{d:22} similarity {score:.2f}", "-> look alike, watch it and consider blocking" if score >= 0.85 else "")
''')

K.code('dns_watch', r'''
# Watch your own DNS records for unexpected changes (made up snapshots from yesterday and today)
yesterday = {("shop.example", "MX"): "10 mail.mailhost.example.", ("www.shop.example", "A"): "192.0.2.10",
             ("shop.example", "NS"): "ns1.dnsprovider.example."}
today = {("shop.example", "MX"): "10 mail.mailhost.example.", ("www.shop.example", "A"): "203.0.113.66",
         ("shop.example", "NS"): "ns1.unknown-dns.example."}
for key in sorted(set(yesterday) | set(today)):
    a, b = yesterday.get(key), today.get(key)
    if a != b:
        level = "CRITICAL" if key[1] in ("NS", "MX") else "HIGH"
        print(f"{level}: {key[0]} {key[1]} changed from {a} to {b}")
''')

RECORDS = '''; DNS records for shop.example (zone file style)
shop.example.               TXT  "v=spf1 ip4:192.0.2.0/28 include:_spf.mailhost.example -all"
sel1._domainkey.shop.example. TXT "v=DKIM1; k=rsa; p=MIIBIjANBgkqh...(public key)..."
_dmarc.shop.example.        TXT  "v=DMARC1; p=reject; rua=mailto:dmarc-reports@shop.example; adkim=s; aspf=s"
_mta-sts.shop.example.      TXT  "v=STSv1; id=20261202"
_smtp._tls.shop.example.    TXT  "v=TLSRPTv1; rua=mailto:tls-reports@shop.example"
; a domain that never sends mail should say so:
parked.example.             TXT  "v=spf1 -all"
_dmarc.parked.example.      TXT  "v=DMARC1; p=reject"'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why DNS and email are prime targets', f'''
{talk('DNS is the internet’s address book, and email is still how most work and most scams arrive. Both were designed decades ago without strong proof of who is who. Out of the box, anyone can send an email that claims to be from any address, much like writing any return address on a paper letter. The FBI’s Internet Crime Complaint Center reports every year that business email compromise, where criminals pose as a boss or supplier to redirect payments, is among the most costly kinds of cybercrime. DNS has its own risks. In 2019 Cisco Talos described a campaign it called Sea Turtle, in which attackers changed DNS records at registrars and DNS providers to redirect traffic, and CISA issued Emergency Directive 19-01 telling US agencies to protect their DNS accounts. The good news is that the defences are mostly DNS records and settings that any organisation can add.')}
{risk('Without email authentication, anyone can send mail that appears to come from your domain to your staff, customers and suppliers. Without control of DNS accounts and records, someone can quietly redirect your website or email.')}
{wwh('DNS and email defence means publishing SPF, DKIM and DMARC, protecting DNS accounts and records, and filtering harmful lookups.',
     'Forged email and redirected DNS lead to payment fraud, stolen passwords and lost trust, often without any malware at all.',
     'Publish SPF, sign with DKIM, move DMARC to p=reject, add MTA-STS, lock registrar accounts with MFA, watch records, and use protective DNS.')}
{viz('ehmail')}
''', kw=['DNS', 'email', 'spoofing', 'business email compromise', 'BEC', 'FBI IC3', 'Sea Turtle', 'DNS hijacking', 'CISA ED 19-01'])

K.lesson('spf', 'SPF: which servers may send for you', f'''
{talk('SPF, defined in RFC 7208, is a DNS text record that lists the servers allowed to send mail for your domain. When a message arrives, the receiving server checks whether the sending server is on that list. The record ends with an instruction for everyone else: minus all means fail, tilde all means soft fail. Keep the list tidy: every mail service you use, such as your office suite and your newsletter tool, needs to be included, and SPF allows at most ten DNS lookups while evaluating, so long chains of includes can break it. SPF alone has two gaps: forwarding often breaks it, and it checks a hidden envelope address rather than the From address people see. DMARC fixes the second gap.')}
{run('spf')}
''', kw=['SPF', 'RFC 7208', 'TXT record', 'ip4', 'include', '-all', '~all', '10 lookup limit', 'envelope sender', 'Return-Path'])

K.lesson('dkim', 'DKIM: a signature on every message', f'''
{talk('DKIM, defined in RFC 6376, adds a digital signature to each outgoing message, covering chosen headers and the body. The private key stays with your mail service, and the public key is published in DNS under a selector name. The receiver fetches the key and checks the signature, which proves the message was sent by someone holding your key and was not changed on the way. DKIM usually survives forwarding, which makes it the more reliable of the two for DMARC. Use keys of at least 2048 bits for RSA, rotate them from time to time using new selectors, and make sure every service that sends as your domain signs with your domain.')}
{run('dkim_idea')}
''', kw=['DKIM', 'RFC 6376', 'digital signature', 'selector', '_domainkey', 'public key', 'RSA 2048', 'Ed25519', 'key rotation', 'forwarding'])

K.lesson('dmarc', 'DMARC: tie it to the visible From address and set a policy', f'''
{talk('DMARC, defined in RFC 7489, does two things. First, it checks alignment: SPF or DKIM must pass for the same domain as the From address people actually see. Second, it lets you publish a policy telling receivers what to do with failures: p=none to only report, p=quarantine to send to spam, or p=reject to refuse. It also asks receivers to send you daily aggregate reports, which show every server sending as your domain. The usual journey is to start at p=none, read the reports, fix every genuine sender, then move to quarantine and finally reject. Since February 2024 Google and Yahoo require bulk senders, those sending more than 5,000 messages a day to Gmail, to have SPF, DKIM and at least a p=none DMARC record. Domains that never send mail should publish a reject policy too, so nobody can use them.')}
{run('dmarc')}
{show('the DNS records for a well protected domain', RECORDS, {2: 'SPF: allowed senders, everyone else fails.', 3: 'DKIM public key under selector sel1.', 4: 'DMARC: reject failures, send reports, strict alignment.', 5: 'MTA-STS: mail to us must use verified TLS.', 8: 'A domain that never sends mail says so.'}, 'text')}
{steps('DMARC rollout', ['List every service that sends mail as your domain.',
       'Publish SPF and turn on DKIM for each service.',
       'Publish DMARC at p=none with a rua address for reports.',
       'Read reports for a few weeks with a free or paid DMARC report tool and fix every genuine sender.',
       'Move to p=quarantine, then to p=reject.',
       'Publish v=spf1 -all and p=reject for domains that never send mail.'])}
''', kw=['DMARC', 'RFC 7489', 'alignment', 'p=none', 'p=quarantine', 'p=reject', 'rua', 'aggregate reports', 'Google Yahoo bulk sender requirements', 'parked domains'])

K.lesson('more', 'More email protections: MTA-STS, banners and look alike domains', f'''
{talk('Email travels between servers, and by default that hop can fall back to no encryption. MTA-STS, RFC 8461, lets you tell other servers that mail to you must use TLS with a valid certificate, and TLS reporting, RFC 8460, sends you reports when that fails. Inside your organisation, mark messages from outside with a clear banner, and flag ones whose display name matches a staff member but whose address is external. DMARC only protects your exact domain. Criminals often register look alike domains with a swapped or extra letter, so watch new registrations that resemble your name, as the program does, and for payment changes always confirm by phone using a number you already have, never one from the email.')}
{run('lookalike')}
{table(['Protection', 'Stops', 'Where it is set'], [
    ['SPF', 'Unlisted servers sending as you', 'DNS TXT record'],
    ['DKIM', 'Changed or unsigned messages', 'Mail service plus DNS key'],
    ['DMARC', 'Forged From addresses reaching inboxes', 'DNS record at _dmarc'],
    ['MTA-STS and TLS-RPT', 'Unencrypted or intercepted delivery to you', 'DNS plus a small policy file on HTTPS'],
    ['External banners', 'Staff trusting outside mail by habit', 'Mail gateway rules'],
    ['Look alike monitoring', 'Similar domains used for fraud', 'Registration monitoring, takedown requests'],
    ['Call back rule', 'Payment detail changes by email', 'Finance process']])}
''', kw=['MTA-STS', 'RFC 8461', 'TLS-RPT', 'RFC 8460', 'external sender banner', 'display name spoofing', 'look alike domain', 'typosquatting', 'call back verification', 'BIMI'])

K.lesson('dns', 'Protecting DNS itself', f'''
{talk('Your DNS records decide where your website and email go, so the accounts that control them are among your most valuable. Turn on MFA for your domain registrar and DNS provider, turn on registrar lock, and if your registrar offers it, registry lock, which needs extra manual checks before changes. Watch your records and alert on any change you did not make, especially name server and mail records. Remove dangling records that point at cloud services you no longer use, because someone else could claim that service and take over the name. DNSSEC signs DNS answers so resolvers can detect forged ones. For staff, protective DNS services block lookups of known harmful domains, and encrypted DNS over HTTPS or TLS protects lookups on untrusted networks.')}
{run('dns_watch')}
{table(['DNS protection', 'What it does'], [
    ['MFA and registrar lock', 'Stops unauthorised changes at the registrar'],
    ['Registry lock', 'Extra manual verification for the most important domains'],
    ['Record monitoring', 'Alerts when NS, MX, A or TXT records change'],
    ['Removing dangling records', 'Prevents takeover of forgotten subdomains'],
    ['DNSSEC', 'Signs answers so forged ones are detected'],
    ['Protective DNS', 'Blocks lookups of known malicious domains for users'],
    ['DNS over HTTPS or TLS', 'Encrypts lookups between device and resolver']])}
''', kw=['DNS security', 'registrar lock', 'registry lock', 'MFA', 'DNS monitoring', 'dangling DNS', 'subdomain takeover', 'DNSSEC', 'protective DNS', 'DoH', 'DoT', 'RFC 8484', 'RFC 7858'])

K.lesson('setup', 'Setting it up and checking it', f'''
{talk('These commands check what any domain publishes, and they are safe to run against any public domain, because the records are public by design. Use your own domain for changes.')}
{setup('Check and publish email and DNS protections', [
    ['Look up SPF', '<code>dig +short TXT shop.example</code> or <code>nslookup -type=txt shop.example</code> on Windows'],
    ['Look up DMARC', '<code>dig +short TXT _dmarc.shop.example</code>'],
    ['Look up a DKIM key', '<code>dig +short TXT sel1._domainkey.shop.example</code> (find the selector in a received message’s DKIM-Signature header, s= value)'],
    ['Read a message’s results', 'Open a received email’s original headers and find the Authentication-Results line'],
    ['Turn on DKIM', 'In Google Workspace or Microsoft 365 admin settings, generate a key, publish the TXT record, then turn signing on'],
    ['Check DNSSEC', '<code>dig +dnssec shop.example</code> and look for RRSIG records and the ad flag from a validating resolver'],
    ['Protective DNS at home', 'Point your router’s DNS at a filtering resolver such as Quad9 (9.9.9.9)']])}
''', kw=['setup', 'dig', 'nslookup', 'Authentication-Results', 'DKIM-Signature', 'Google Workspace', 'Microsoft 365', 'dig +dnssec', 'Quad9'])

K.lesson('detect', 'Detecting email and DNS abuse', f'''
{detect('Email and DNS signals', [
    ['DMARC reports show an unknown server sending as you', 'DMARC aggregate reports', 'Find out if it is a forgotten service or forgery'],
    ['Messages with display name of a manager from outside', 'Mail gateway rules', 'Banner or quarantine, warn the recipient'],
    ['Newly registered look alike domains', 'Domain monitoring services', 'Block on the mail gateway, request takedown'],
    ['Requests to change bank details by email', 'Finance process', 'Call back on a known number'],
    ['NS or MX records changed unexpectedly', 'DNS monitoring', 'Treat as an incident, check registrar account access'],
    ['Staff devices looking up known bad domains', 'Protective DNS logs', 'Find the device, check for infection or phishing clicks']])}
{attck([
    ['Initial Access: phishing (T1566)', 'Prevent: DMARC reject, banners, filtering. Detect: user reports and gateway alerts.'],
    ['Resource Development: acquire infrastructure, domains (T1583.001)', 'Detect: look alike registrations.'],
    ['Adversary in the middle, DNS changes (T1557 and DNS hijacking)', 'Prevent: registrar MFA and locks. Detect: record monitoring.']])}
''', kw=['detection', 'DMARC reports', 'display name', 'look alike domains', 'payment fraud', 'DNS monitoring', 'protective DNS logs', 'T1566', 'T1583.001'])

K.lesson('teams', 'Red, Blue and Purple on DNS and email', f'''
{teams('With written permission, checks which of the organisation’s domains lack SPF, DKIM or DMARC reject, finds dangling DNS records, and reviews registrar account security.',
       'Publishes and maintains SPF, DKIM, DMARC, MTA-STS and DNS protections, reads DMARC reports, watches records and look alike domains, and runs the call back rule with finance.',
       'Sends an agreed, clearly marked test message from an unlisted lab server using a test subdomain set to p=reject, and checks it is refused and appears in the DMARC report.')}
{lab('Pick three well known public domains and look up their SPF and DMARC records with dig. Note which use p=reject. Then open the original headers of an email in your own inbox and find its Authentication-Results line, and match each part to this chapter.')}
''', kw=['red team', 'blue team', 'purple team', 'dig', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that the From address can be faked and checks payment requests by phone. A student reads SPF, DKIM and DMARC records and headers. A professional rolls out DMARC reject across many domains and protects DNS accounts. An expert runs email and DNS security for large organisations and handles abuse at scale.')}
{ladder(
    '<p>From addresses can be faked. Confirm payment changes by phone. Report odd emails.</p>',
    '<p>Read and write SPF, DKIM and DMARC records. Read Authentication-Results headers.</p>',
    '<p>DMARC rollout to reject, MTA-STS, registrar locks, DNS monitoring, look alike domain watch.</p>',
    '<p>Large scale email security, DNSSEC operations, protective DNS for whole organisations, abuse response.</p>')}
{grow('Spot forged and look alike senders.', 'Publish and check SPF, DKIM, DMARC.', 'Run domain and email security programmes.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: email and DNS lack built in proof. BEC losses are among the largest (FBI IC3). Sea Turtle 2019, CISA ED 19-01.',
    '<b>SPF</b>: allowed sending servers, -all, at most 10 lookups, breaks on forwarding.',
    '<b>DKIM</b>: signature with a key in DNS, survives forwarding, 2048 bit RSA or Ed25519, rotate with selectors.',
    '<b>DMARC</b>: alignment with the visible From, p=none to quarantine to reject, read rua reports. Google and Yahoo rules since February 2024.',
    '<b>More</b>: MTA-STS and TLS-RPT, external banners, look alike monitoring, call back rule.',
    '<b>DNS</b>: registrar MFA and locks, record monitoring, no dangling records, DNSSEC, protective DNS, DoH and DoT.'],
    'Section 4: identity and endpoint defence.')}
{files('Two tasks: an SPF checker and a DMARC record parser.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Can the From address of an email be faked without protections?', ['No, never', 'Yes, easily', 'Only on Sundays', 'Only for Gmail'], 1, 'Like a return address.', 'SPF, DKIM and DMARC fix this for your domain.')
K.quiz('e', 'What does SPF list?', ['Passwords', 'Servers allowed to send mail for a domain', 'Users', 'Websites'], 1, 'Allowed senders.', 'It is a DNS TXT record.')
K.quiz('e', 'Which DMARC policy refuses failing mail?', ['p=none', 'p=quarantine', 'p=reject', 'p=allow'], 2, 'Strongest.', 'Quarantine sends to spam, none only reports.')
K.quiz('e', 'Your supplier emails new bank details. What should you do?', ['Pay at once', 'Call them on a number you already have', 'Reply to ask', 'Forward to friends'], 1, 'Call back rule.', 'Never use contact details from the same email.')
K.quiz('m', 'What does DKIM add to each message?', ['A picture', 'A digital signature checked with a key in DNS', 'A password', 'A tracking pixel'], 1, 'Signature.', 'Proves the sender holds the key and nothing changed.')
K.quiz('m', 'What does DMARC alignment mean?', ['Text is centred', 'SPF or DKIM passes for the same domain as the visible From', 'Servers are in a line', 'Messages are sorted'], 1, 'Visible From.', 'This closes SPF’s envelope gap.')
K.quiz('m', 'Why does forwarding often break SPF but not DKIM?', ['DKIM is newer', 'The forwarder’s server is not in SPF, but the signature travels with the message', 'Forwarding deletes SPF', 'DKIM needs no DNS'], 1, 'Signature travels.', 'So signing all mail matters.')
K.quiz('m', 'What should a domain that never sends mail publish?', ['Nothing', 'v=spf1 -all and a DMARC p=reject record', 'An MX record', 'A website'], 1, 'Say so.', 'Then nobody can use it for forgery.')
K.quiz('m', 'Which protects the registrar account that controls your DNS?', ['A bigger website', 'MFA and registrar lock', 'More MX records', 'A new logo'], 1, 'Account security.', 'Registry lock adds manual checks.')
K.quiz('h', 'What is a dangling DNS record?', ['A long record', 'A record pointing at a service you no longer use, which someone else could claim', 'A DNSSEC key', 'An MX record'], 1, 'Forgotten pointer.', 'Remove it to prevent subdomain takeover.')
K.quiz('h', 'What does MTA-STS tell other mail servers?', ['Send faster', 'Mail to us must use TLS with a valid certificate', 'Use port 25 only', 'Skip spam checks'], 1, 'RFC 8461.', 'TLS-RPT reports failures.')
K.quiz('h', 'What is the SPF DNS lookup limit?', ['2', '5', '10', 'Unlimited'], 2, 'Ten.', 'Too many includes make SPF fail.')
K.quiz('x', 'From February 2024, Google requires senders of how many messages a day to Gmail to have SPF, DKIM and DMARC?', ['More than 500', 'More than 5,000', 'More than 50,000', 'All senders'], 1, 'Bulk senders.', 'DMARC can be p=none at minimum.')
K.quiz('x', 'Which 2019 campaign, described by Cisco Talos, hijacked DNS by tampering with registrars and DNS providers?', ['Sea Turtle', 'Mirai', 'NotPetya', 'Stuxnet'], 0, 'A sea animal.', 'CISA issued Emergency Directive 19-01 the same year.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A DMARC report shows 2,000 messages, 1,960 passing. How many failed?', '40', '2,000 &minus; 1,960.', ['Total: 2,000.', 'Passed: 1,960.', eq('40')], check=40)
K.calc('e', 'What percent of those messages failed?', '2', '40 / 2,000.', ['Failed: 40.', '40 / 2,000 = 0.02.', eq('2%')], check=2)
K.calc('e', 'An organisation owns 12 domains. 3 send mail. How many should publish v=spf1 -all because they never send?', '9', '12 &minus; 3.', ['Domains: 12.', 'Senders: 3.', eq('9')], check=9)
K.calc('m', 'SPF allows 10 lookups. A record uses 4 includes, and each include uses 2 more lookups inside it. Total lookups?', '12', '4 + 4 &times; 2.', ['Top level includes: 4.', 'Nested: 8.', eq('12, which breaks the limit')], check=12)
K.calc('m', 'A DKIM RSA key has 2048 bits. How many bytes is that?', '256', '2,048 / 8.', ['8 bits per byte.', '2,048 / 8.', eq('256 bytes')], check=256)
K.calc('m', 'A company sends 7,000 messages a day to Gmail. By how many does it exceed the bulk sender threshold of 5,000?', '2000', '7,000 &minus; 5,000.', ['Sent: 7,000.', 'Threshold: 5,000.', eq('2,000')], check=2000)
K.calc('h', 'The name "shopexample" has 11 letters. How many single character deletions are possible (some may give the same result)?', '11', 'One per position.', ['Positions: 11.', 'Delete one at each.', eq('11')], check=11)
K.calc('h', 'A finance team gets 30 payment change emails a month. 1 in 15 is fraud. The call back rule stops 100% of the fraud it checks. How many frauds stopped per year?', '24', '30 / 15 &times; 12.', ['Fraud per month: 2.', '&times; 12 months.', eq('24')], check=24)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('spfcheck', 'e', 'A small SPF checker',
         '<p>Write <code>spf_result(record, ip)</code>. record is a string like <code>"v=spf1 ip4:192.0.2.0/28 -all"</code>. Return "pass" if ip is inside any ip4 network in the record, "fail" if the record ends with -all, "softfail" if it ends with ~all, else "neutral". Ignore include terms.</p>',
         '''
import ipaddress

def spf_result(record, ip):
    # your code here
    pass
''', [('spf_result("v=spf1 ip4:192.0.2.0/28 -all", "192.0.2.5")', 'pass'), ('spf_result("v=spf1 ip4:192.0.2.0/28 -all", "203.0.113.9")', 'fail'),
      ('spf_result("v=spf1 ip4:10.0.0.0/8 ~all", "192.0.2.1")', 'softfail'), ('spf_result("v=spf1 ip4:10.0.0.0/8", "192.0.2.1")', 'neutral')],
         '''
import ipaddress

def spf_result(record, ip):
    terms = record.split()[1:]
    for t in terms:
        if t.startswith("ip4:") and ipaddress.ip_address(ip) in ipaddress.ip_network(t[4:]):
            return "pass"
    if terms and terms[-1] == "-all":
        return "fail"
    if terms and terms[-1] == "~all":
        return "softfail"
    return "neutral"
''', 'Check every ip4 term, then look at the final all term.', '<p>Real SPF also follows include, a and mx terms with the ten lookup limit.</p>')
K.assign('dmarcparse', 'm', 'DMARC record parser',
         '<p>Write <code>dmarc_policy(record)</code>. record is a DMARC TXT value like <code>"v=DMARC1; p=quarantine; rua=mailto:r@x"</code>. Return a dict with keys "p" (default "none" if missing) and "reports" (True if a rua tag exists). Return None if the record does not start with "v=DMARC1".</p>',
         '''
def dmarc_policy(record):
    # your code here
    pass
''', [('dmarc_policy("v=DMARC1; p=reject; rua=mailto:a@b")', {'p': 'reject', 'reports': True}),
      ('dmarc_policy("v=DMARC1")', {'p': 'none', 'reports': False}), ('dmarc_policy("v=spf1 -all")', None)],
         '''
def dmarc_policy(record):
    if not record.strip().startswith("v=DMARC1"):
        return None
    tags = {}
    for part in record.split(";"):
        if "=" in part:
            k, v = part.strip().split("=", 1)
            tags[k] = v
    return {"p": tags.get("p", "none"), "reports": "rua" in tags}
''', 'Split on the separator, then on the first equals sign.', '<p>Run this over all your domains to find any still at p=none.</p>')

K.must('Why', 'From addresses and DNS answers have no built in proof. BEC is among the costliest cybercrimes (FBI IC3). Sea Turtle DNS hijacking 2019, CISA ED 19-01.')
K.must('SPF and DKIM', 'SPF (RFC 7208): allowed servers, -all, 10 lookup limit, breaks on forwarding. DKIM (RFC 6376): signature, key in DNS under a selector, survives forwarding.')
K.must('DMARC', 'RFC 7489: alignment with the visible From, p=none to quarantine to reject, rua reports. Parked domains get v=spf1 -all and p=reject. Google and Yahoo bulk rules February 2024.')
K.must('More email', 'MTA-STS (RFC 8461) and TLS-RPT (RFC 8460), external banners, look alike domain monitoring, call back rule for payment changes.')
K.must('DNS', 'Registrar MFA, registrar and registry lock, record change alerts, remove dangling records, DNSSEC, protective DNS, DoH and DoT.')

T = K.topic(
    slug='eh-dnsmail', topic='eh-dnsmail', step=(2, 'Air and messages', 'eh-n2', 'WiFi security, DNS protection and email authentication: defending the networks people use every day.', 'Network, wireless and email defence'),
    title='DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains', short='DNS and email defence', badge='2.2', minutes=80,
    lead='How defenders stop forged email and DNS tampering: SPF, DKIM and DMARC step by step, a safe DMARC rollout, MTA-STS, banners and look alike domains, registrar locks, record monitoring, DNSSEC and protective DNS, with dig commands to check any domain.',
    desc='DNS, email, SPF, RFC 7208, DKIM, RFC 6376, DMARC, RFC 7489, alignment, p=reject, rua reports, MTA-STS, TLS-RPT, business email compromise, look alike domain, typosquatting, registrar lock, registry lock, DNS hijacking, Sea Turtle, dangling DNS, subdomain takeover, DNSSEC, protective DNS, DoH, DoT, dig, Authentication-Results',
    summary='Why email and DNS are targeted, SPF, DKIM, DMARC, extra email protections, DNS protection, setup, detection and team roles.',
    keywords=['SPF', 'DKIM', 'DMARC', 'MTA-STS', 'DNSSEC', 'business email compromise'],
    recap='<p>Publish SPF and DKIM, move DMARC to reject, protect registrar accounts and watch DNS records, and confirm payment changes by phone.</p>',
    added='2026-12-02')
