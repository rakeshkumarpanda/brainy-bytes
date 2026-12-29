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
<h3>The return address on the envelope</h3>
<p>On the back of an envelope there is a sender. &ldquo;Prof. Dr. Lindner, University Hospital.&rdquo; Who wrote this? Whoever had a pen. The post does not check it. For a hundred years nobody has found this odd, for one knows the handwriting, or one rings up.</p>
<p>Email was built in the same way, around 1980, by people who knew each other. In the line &ldquo;From&rdquo; there is whatever the sending program puts there. If somebody writes <code>boss@your-company.example</code> there, then it says so on your screen, with the photograph of the boss beside it, since your mail program is kind enough to look it up in the address book.</p>
{risk('Without email authentication, anyone can send mail that appears to come from your domain to your staff, customers and suppliers. Without control of DNS accounts and records, someone can quietly redirect your website or email.')}
{wwh('DNS and email defence means publishing SPF, DKIM and DMARC, protecting DNS accounts and records, and filtering harmful lookups.',
     'Forged email and redirected DNS lead to payment fraud, stolen passwords and lost trust, often without any malware at all.',
     'Publish SPF, sign with DKIM, move DMARC to p=reject, add MTA-STS, lock registrar accounts with MFA, watch records, and use protective DNS.')}
<h3>The most expensive letter</h3>
<p>In its yearly report the FBI counts how much money is lost through crimes on the internet. Right at the top there is regularly something that needs almost no technology. A letter. &ldquo;Please note that our bank details have changed.&rdquo; It comes from a supplier whom one has known for ten years, the invoice is genuine, the amount is right. Only the account is a different one. It is called business email compromise, and the sum is billions each year.</p>
<p>And then there is the address book itself. The DNS says to which machine a name belongs. In 2019 it became known that a group had changed the entries at the providers of such address books for quite a while. Whoever typed in the right address was sent to the wrong house. The American authority for cyber security issued an emergency directive, all agencies had to check their accounts within a few days.</p>
{viz('ehmail')}
<h3>Three checks and then nothing</h3>
<p>In the animation a letter from <code>billing@shop.example</code> arrives, which in truth comes from a completely strange server. First check failed. Second failed. Third failed. And then, &ldquo;Delivered to the inbox.&rdquo;</p>
<p>This surprises everybody. All the checks struck, and nothing happened! The owner of the shop had written into the address book, &ldquo;If something is wrong, please only tell me.&rdquo; This is what <code>p=none</code> means. Now choose <code>p=reject</code>, and the same letter is refused.</p>
<p>Then comes the third one, the letter from a look alike address. All the checks are green. Of course they are. It is a real address with a real owner, only not the one you think of. Against this other things help, and they come later.</p>
''', kw=['DNS', 'email', 'spoofing', 'business email compromise', 'BEC', 'FBI IC3', 'Sea Turtle', 'DNS hijacking', 'CISA ED 19-01'])

K.lesson('spf', 'SPF: which servers may send for you', f'''
<h3>The list at the post office</h3>
<p>Suppose that a company leaves a note at the post office. &ldquo;Our letters are only posted at branch 3 and at branch 7. If one with our sender comes from somewhere else, then it is not from us.&rdquo; It costs nothing, and everybody can look at it.</p>
<p>SPF is this note. It stands in the public address book, under the name of the company.</p>
{run('spf')}
<h3>Three letters</h3>
<p>The first comes from <code>192.0.2.5</code>, this is on the list. The second from another range that belongs to the newsletter service, it is on the list as well. The third from <code>203.0.113.9</code>, unknown, fail.</p>
<h3>The two gaps</h3>
<p>Every company forgets somebody. In the main office one thinks of the mail program and of the newsletter. Then the pay slips no longer arrive, for these are sent by the tax adviser&rsquo;s program. The invitations to job interviews come from a third. So first one collects for a few weeks, and only then does one put a full stop behind the list. The last word on the note is either <code>-all</code>, &ldquo;otherwise nobody&rdquo;, or <code>~all</code>, &ldquo;otherwise rather not&rdquo;.</p>
<p>The second gap is more subtle. There are two senders on an email. One is on the envelope, only machines read that. The other is on the letter paper, and people read that. SPF looks at the envelope. Somebody can write their own, perfectly correct address on the envelope and your boss&rsquo;s on the letter paper. SPF then says, &ldquo;Everything is fine.&rdquo; We need somebody who holds the two side by side.</p>
''', kw=['SPF', 'RFC 7208', 'TXT record', 'ip4', 'include', '-all', '~all', '10 lookup limit', 'envelope sender', 'Return-Path'])

K.lesson('dkim', 'DKIM: a signature on every message', f'''
<h3>The seal</h3>
<p>In the past one dropped wax on the envelope and pressed a ring into it. If the seal was whole and had the right pattern, then one knew two things. Nobody has opened it. And it comes from somebody who has the ring.</p>
<p>DKIM is this seal. The mail server calculates a number from the content and signs it with a secret key. The matching public half stands in the address book, so that everybody can check it.</p>
{run('dkim_idea')}
<h3>True and False</h3>
<p>The original letter: True. Then a single thing was changed, and it is False. Think of the invoice with the account number. If somebody intercepts it on the way and changes one digit, then the seal breaks.</p>
<p>Why does one need both, the list and the seal? Because letters are forwarded. Somebody has their post sent from the old address to the new one. Then it no longer comes from branch 3 but from the old post office, and the list says, &ldquo;Wrong branch!&rdquo; The seal does not mind the detour. As long as nobody changes the letter, it stays whole.</p>
<h3>Whose ring is it</h3>
<p>A trap in practice. You use a service for newsletters. It seals your letters, everything is green. But it does so with its own ring, not with yours. Then the seal proves that the newsletter service sent it. The service has 100,000 customers. In the settings there is almost always a point for this, &ldquo;Use your own domain&rdquo;, and it takes ten minutes. If it is forgotten, then the next check fails although everything appeared to be right.</p>
''', kw=['DKIM', 'RFC 6376', 'digital signature', 'selector', '_domainkey', 'public key', 'RSA 2048', 'Ed25519', 'key rotation', 'forwarding'])

K.lesson('dmarc', 'DMARC: tie it to the visible From address and set a policy', f'''
<h3>The third person at the desk</h3>
<p>At the post office there are now a list and a seal. What is missing is somebody who compares both with what is written at the top of the letter paper, and who knows what is to be done if it does not match. DMARC is this third person. Their instructions come from you.</p>
{run('dmarc')}
<h3>Three letters on the desk</h3>
<p>The first: list right, seal right, delivered. The second: the list does not fit, it was forwarded, but the seal is right. Delivered. One of the two is enough. The third: neither fits. In this example it says <code>quarantine</code>, so off into the spam folder.</p>
<p><code>aligned</code> is the most important word here. It means, &ldquo;right, and for the same name as on the letter paper&rdquo;. A letter from the newsletter service with its own ring is right but not aligned.</p>
{show('the DNS records for a well protected domain', RECORDS, {2: 'SPF: allowed senders, everyone else fails.', 3: 'DKIM public key under selector sel1.', 4: 'DMARC: reject failures, send reports, strict alignment.', 5: 'MTA-STS: mail to us must use verified TLS.', 8: 'A domain that never sends mail says so.'}, 'text')}
{steps('DMARC rollout', ['List every service that sends mail as your domain.',
       'Publish SPF and turn on DKIM for each service.',
       'Publish DMARC at p=none with a rua address for reports.',
       'Read reports for a few weeks with a free or paid DMARC report tool and fix every genuine sender.',
       'Move to p=quarantine, then to p=reject.',
       'Publish v=spf1 -all and p=reject for domains that never send mail.'])}
<h3>Why one does not begin with the strictest</h3>
<p>Everybody wants to write <code>reject</code> straight away. Then on Monday the invoices of the accounting program are gone, and nobody receives an error message. So one begins with <code>none</code> and has the reports sent to one.</p>
<p>These reports are the real treasure. Each day the large mail providers send you a list, &ldquo;These servers have written in your name yesterday.&rdquo; In the first week one sits there and marvels. The booking tool. The alarm system. A server in a branch that was closed in 2019. And in between a few hundred letters from a country in which nobody of you has ever been.</p>
<p>One repairs what is genuine. After about two months only the strangers are left. Then one goes up to <code>quarantine</code>, and after that to <code>reject</code>. Since 2024 Google and Yahoo have demanded that whoever sends a great deal has at least to be on this path.</p>
<p>And do not forget the names that you own and never use. <code>shop-example-old.example</code>. Nobody sends from there, so nobody watches it. Two lines in the address book say, &ldquo;From here there is never any post.&rdquo;</p>
''', kw=['DMARC', 'RFC 7489', 'alignment', 'p=none', 'p=quarantine', 'p=reject', 'rua', 'aggregate reports', 'Google Yahoo bulk sender requirements', 'parked domains'])

K.lesson('more', 'More email protections: MTA-STS, banners and look alike domains', f'''
<h3>The neighbour with nearly the same name</h3>
<p>Now everything is sealed. Nobody can write as <code>shopexample.com</code> any more. So somebody buys <code>shopexarnple.com</code>. Look at it once more. In the middle there is an r and an n. In a narrow typeface that is an m.</p>
{run('lookalike')}
<h3>Five names compared</h3>
<p><code>shopexamp1e.com</code>, a one instead of an l. 0.91. <code>shopexampel.com</code>, two letters swapped, 0.91. <code>shoppexample.com</code>, one p too many, 0.96. <code>shop-example.co</code> has 1.00, since the comparison ignores the hyphen and the ending. And <code>weather-today.net</code> has nothing to do with us.</p>
<p>Such a comparison runs every night over the newly registered names. If something turns up, one does not have to panic. Perhaps it is a real shop in another country. But one can block it in one&rsquo;s own mail system, so that no letter from there reaches the accounts department. This takes a minute.</p>
{table(['Protection', 'Stops', 'Where it is set'], [
    ['SPF', 'Unlisted servers sending as you', 'DNS TXT record'],
    ['DKIM', 'Changed or unsigned messages', 'Mail service plus DNS key'],
    ['DMARC', 'Forged From addresses reaching inboxes', 'DNS record at _dmarc'],
    ['MTA-STS and TLS-RPT', 'Unencrypted or intercepted delivery to you', 'DNS plus a small policy file on HTTPS'],
    ['External banners', 'Staff trusting outside mail by habit', 'Mail gateway rules'],
    ['Look alike monitoring', 'Similar domains used for fraud', 'Registration monitoring, takedown requests'],
    ['Call back rule', 'Payment detail changes by email', 'Finance process']])}
<h3>The last line is the best</h3>
<p>&ldquo;Call back rule.&rdquo; If somebody writes that the bank details have changed, then one rings them up. On the number that has been in the file for years, and not on the one in the letter! Whoever forged the letter also forged the telephone number, and there a friendly person is sitting who confirms everything.</p>
<p>This rule costs three minutes per case and needs no technology. It works even if somebody has really broken into the supplier&rsquo;s mailbox and is writing from there, with a genuine seal and a genuine address. No other line in the table can do that. And it has to apply to everybody. &ldquo;But it was the boss, and it was urgent&rdquo; is precisely the sentence for which it was made.</p>
''', kw=['MTA-STS', 'RFC 8461', 'TLS-RPT', 'RFC 8460', 'external sender banner', 'display name spoofing', 'look alike domain', 'typosquatting', 'call back verification', 'BIMI'])

K.lesson('dns', 'Protecting DNS itself', f'''
<h3>Whoever holds the pen for the address book</h3>
<p>All of this, the list, the seal, the instructions, stands in the address book. And who may write in it? Whoever has the password for the provider at which the name was registered. In many small companies this is an account that belongs to the nephew who built the first website in 2011.</p>
{run('dns_watch')}
<h3>Two changes</h3>
<p><code>NS changed</code>, critical. This means that from now on somebody else keeps the address book. Everything that stands in it can be different tomorrow. The website, the mail, all of it. If nobody in the house planned this, then it is the most serious alert in the entire chapter.</p>
<p><code>www changed</code> is one step below. One entry points to a new address. Perhaps the website has moved. Ask. If nobody knows anything about it, then your customers are at this moment looking at a page that is not yours.</p>
<p>A comparison every ten minutes is sufficient. It is a small script, fetch, compare, report.</p>
{table(['DNS protection', 'What it does'], [
    ['MFA and registrar lock', 'Stops unauthorised changes at the registrar'],
    ['Registry lock', 'Extra manual verification for the most important domains'],
    ['Record monitoring', 'Alerts when NS, MX, A or TXT records change'],
    ['Removing dangling records', 'Prevents takeover of forgotten subdomains'],
    ['DNSSEC', 'Signs answers so forged ones are detected'],
    ['Protective DNS', 'Blocks lookups of known malicious domains for users'],
    ['DNS over HTTPS or TLS', 'Encrypts lookups between device and resolver']])}
<h3>The forgotten signpost</h3>
<p>The fourth line is called a dangling record. For a summer party you had a page, <code>summer.shop.example</code>, with some cloud provider. The party is over, the page there was cancelled. The entry in the address book remained. It points to a place where nothing is any more. Somebody rents precisely this place, and now a page of theirs is running under your name.</p>
<p>So the order when dismantling is: first take down the signpost, then tear down the house. Almost everybody does it the other way round.</p>
''', kw=['DNS security', 'registrar lock', 'registry lock', 'MFA', 'DNS monitoring', 'dangling DNS', 'subdomain takeover', 'DNSSEC', 'protective DNS', 'DoH', 'DoT', 'RFC 8484', 'RFC 7858'])

K.lesson('setup', 'Setting it up and checking it', f'''
<h3>Five questions to the address book</h3>
<p>The entries are public, everybody may look at them. This is the purpose of an address book. So you can try the commands with any large name.</p>
{setup('Check and publish email and DNS protections', [
    ['Look up SPF', '<code>dig +short TXT shop.example</code> or <code>nslookup -type=txt shop.example</code> on Windows'],
    ['Look up DMARC', '<code>dig +short TXT _dmarc.shop.example</code>'],
    ['Look up a DKIM key', '<code>dig +short TXT sel1._domainkey.shop.example</code> (find the selector in a received message’s DKIM-Signature header, s= value)'],
    ['Read a message’s results', 'Open a received email’s original headers and find the Authentication-Results line'],
    ['Turn on DKIM', 'In Google Workspace or Microsoft 365 admin settings, generate a key, publish the TXT record, then turn signing on'],
    ['Check DNSSEC', '<code>dig +dnssec shop.example</code> and look for RRSIG records and the ad flag from a validating resolver'],
    ['Protective DNS at home', 'Point your router’s DNS at a filtering resolver such as Quad9 (9.9.9.9)']])}
<h3>A look at the results</h3>
<p>If you ask for <code>_dmarc.</code> followed by a name, then one line comes back or none. If it says <code>p=reject</code>, then somebody has been through the whole journey. If it says <code>p=none</code>, look at whether there is an address for reports beside it. If that is missing too, then somebody created the entry because a tool demanded it and has never looked at it again. If nothing comes at all, then anybody may write in this name.</p>
<p>Now look up your own name, or that of your school, your association, your employer. Do not write an indignant email if it is missing. Write a kind one, with the three lines that they would have to enter.</p>
''', kw=['setup', 'dig', 'nslookup', 'Authentication-Results', 'DKIM-Signature', 'Google Workspace', 'Microsoft 365', 'dig +dnssec', 'Quad9'])

K.lesson('detect', 'Detecting email and DNS abuse', f'''
<h3>Six signs</h3>
{detect('Email and DNS signals', [
    ['DMARC reports show an unknown server sending as you', 'DMARC aggregate reports', 'Find out if it is a forgotten service or forgery'],
    ['Messages with display name of a manager from outside', 'Mail gateway rules', 'Banner or quarantine, warn the recipient'],
    ['Newly registered look alike domains', 'Domain monitoring services', 'Block on the mail gateway, request takedown'],
    ['Requests to change bank details by email', 'Finance process', 'Call back on a known number'],
    ['NS or MX records changed unexpectedly', 'DNS monitoring', 'Treat as an incident, check registrar account access'],
    ['Staff devices looking up known bad domains', 'Protective DNS logs', 'Find the device, check for infection or phishing clicks']])}
<p>The first line needs patience. If a server appears in the reports that you do not know, then in eight out of ten cases it is something of your own. Somebody in marketing has tried out a tool. Ask around for a week before you call it an attack.</p>
<p>The fourth has nothing to do with computers and is still in the right place here. The people in accounts are part of the alarm system. They see each day what is normal. If one of them says, &ldquo;This supplier usually writes in a different way,&rdquo; then this is worth more than any filter. But she only says it if she was thanked the last time, including the time when it was a false alarm.</p>
{attck([
    ['Initial Access: phishing (T1566)', 'Prevent: DMARC reject, banners, filtering. Detect: user reports and gateway alerts.'],
    ['Resource Development: acquire infrastructure, domains (T1583.001)', 'Detect: look alike registrations.'],
    ['Adversary in the middle, DNS changes (T1557 and DNS hijacking)', 'Prevent: registrar MFA and locks. Detect: record monitoring.']])}
''', kw=['detection', 'DMARC reports', 'display name', 'look alike domains', 'payment fraud', 'DNS monitoring', 'protective DNS logs', 'T1566', 'T1583.001'])

K.lesson('teams', 'Red, Blue and Purple on DNS and email', f'''
<h3>A letter to oneself</h3>
{teams('With written permission, checks which of the organisation’s domains lack SPF, DKIM or DMARC reject, finds dangling DNS records, and reviews registrar account security.',
       'Publishes and maintains SPF, DKIM, DMARC, MTA-STS and DNS protections, reads DMARC reports, watches records and look alike domains, and runs the call back rule with finance.',
       'Sends an agreed, clearly marked test message from an unlisted lab server using a test subdomain set to p=reject, and checks it is refused and appears in the DMARC report.')}
<p>For the test one takes a name of one&rsquo;s own that is not used for anything else, sets it to <code>reject</code>, and sends a letter in this name from a computer that is on no list. In the text there is, &ldquo;Test of the security department, please ignore.&rdquo; To one&rsquo;s own mailbox.</p>
<p>It should be refused. On the next day it should stand in the report. In one company it had been refused by Google and accepted by the own mail server. The own one had been told years ago, &ldquo;Let everything through from the internal network.&rdquo; The test computer was standing in the internal network. So the letters that pretend to be from the boss would have come through from inside. One line was changed, and the next test was green.</p>
{lab('Pick three well known public domains and look up their SPF and DMARC records with dig. Note which use p=reject. Then open the original headers of an email in your own inbox and find its Authentication-Results line, and match each part to this chapter.')}
''', kw=['red team', 'blue team', 'purple team', 'dig', 'lab'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>From addresses can be faked. Confirm payment changes by phone. Report odd emails.</p>',
    '<p>Read and write SPF, DKIM and DMARC records. Read Authentication-Results headers.</p>',
    '<p>DMARC rollout to reject, MTA-STS, registrar locks, DNS monitoring, look alike domain watch.</p>',
    '<p>Large scale email security, DNSSEC operations, protective DNS for whole organisations, abuse response.</p>')}
{grow('Spot forged and look alike senders.', 'Publish and check SPF, DKIM, DMARC.', 'Run domain and email security programmes.')}
<h3>What a forged invoice costs</h3>
<p>A company pays 300 invoices a month. Twice a year a supplier really does change their account. And let us say that twice a year a forged letter comes, over 40,000 each time.</p>
<p>The call back rule costs 4 telephone calls of ten minutes, 40 minutes a year. Even if one adds the time for explaining it to new colleagues, it stays under a day.</p>
<p>And without it? Suppose people notice the forgery in three out of four cases by themselves, since they are attentive. Then every second year one gets through. This is 20,000 a year on average. So one day of work against 20,000. And here the anger, the conversation with the bank and the look on the face of the colleague who pressed the button are not yet included.</p>
{f"Expected loss without the rule: {2*0.25*40000:,.0f} a year"}
<h3>A second example: the silk weavers of Kanchipuram</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kanchipuram in the south of India silk saris have been woven for centuries. In the house of the weaver Selvam there stand four looms, and his wife Vasanthi does the accounts. Orders come by letter and by telephone from Chennai, Bengaluru, and two from Singapore. For a wedding sari one weaves for two to three weeks.</p>
<p>In one season an order came from a shop in Chennai that they had known for a long time. Twelve saris, the letterhead was right, and at the bottom it said, &ldquo;Please deliver to our new branch.&rdquo; Selvam delivered. The branch did not exist. The shop had never ordered anything. Twelve saris, that was most of a year.</p>
<p>&ldquo;The letterhead was right,&rdquo; said Selvam. &ldquo;Anybody can print that,&rdquo; said Vasanthi.</p>
<p>She sat down with the four shops that order most. Together they agreed on three things. First, each told her which couriers they send letters with. If one came by a different one, then she would put it aside. Second, each shop has a stamp with its own pattern which goes across the last line of the order, so that nobody can write anything beneath it. And third, what happens if something is not right. One shop said, &ldquo;Then call us.&rdquo; The other three said, &ldquo;Then throw it away.&rdquo; Vasanthi wrote this down beside each of the names.</p>
<p>At first she only collected, for one season. There were several letters that did not fit, and almost all of them were genuine. The nephew of one of the dealers had simply taken his own courier. After that it was clear.</p>
<p>The next year somebody wrote whose name was the same except for one letter. Everything was in order, courier, stamp. It was only a different shop. Since then their daughter Kavya has kept a list of all the names that sound similar. She is fourteen and very strict.</p>
<p>In the temple street there is a board on which it says who weaves in which house. Many customers from outside only find their way with this board. One morning beside Selvam&rsquo;s name there was the number of a house three streets further on. Nobody knew who had done it. For two days people had been buying cheap goods there in the belief that they were his. Now the board hangs behind glass, and the key is with the old priest. Each morning on her way to school Kavya looks at it. It takes her three seconds.</p>
<p>And if an address changes, or an account, then Vasanthi telephones. She does not take the number from the letter. She takes it from the small blue book that her mother-in-law had already used. A dealer from Bengaluru was once annoyed about it. &ldquo;Don&rsquo;t you trust me?&rdquo; &ldquo;I trust you,&rdquo; she said. &ldquo;I am calling to find out whether it is you.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our spam filter will catch it.&rdquo; The filter catches what looks like spam. A good forged letter does not look like that. It is short, polite, contains no link, and asks for something that is asked for every day. What betrays it is only that the sender is not the sender. To notice this one needs the list, the seal and the person at the desk. And for the case in which all three are green, the telephone.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open an email in your mailbox and look for the point &ldquo;Show original&rdquo; or &ldquo;Show headers&rdquo;. Somewhere in there is a line with <code>Authentication-Results</code>. In it there are the three words, <code>spf=pass</code>, <code>dkim=pass</code>, <code>dmarc=pass</code>. Then do the same with a letter from the spam folder.</p>
<p>In a few minutes you have read what a mail server reads. And the next time that a letter comes in which something is urgent and somebody&rsquo;s account has changed, you know what the three checks can do and what they cannot. Then you pick up the telephone.</p>
<p>You have finished the section about networks. From walls to notebooks, from balconies to letters, it was always about the same thing. Who is speaking there, and how do I know?</p>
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
