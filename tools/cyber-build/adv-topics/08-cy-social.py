# Advanced 4.1: social engineering and phishing. Checked against Cialdini, "Influence" (1984), Mitnick and Simon,
# "The Art of Deception" (2002), the Verizon Data Breach Investigations Report 2024 (human element in 68% of
# breaches), FBI IC3 Internet Crime Report 2023 (business email compromise losses of about 2.9 billion dollars),
# RFC 7208 (SPF), RFC 6376 (DKIM), RFC 7489 (DMARC), RFC 3492 (punycode), the Gmail and Yahoo bulk sender rules
# (February 2024), Xudong Zheng's punycode demonstration (April 2017), Tischer et al., "Users Really Do Plug in USB
# Drives They Find" (IEEE S&P 2016), public reports on the Podesta phishing (2016), Twitter (15 July 2020), Uber
# (September 2022), MGM Resorts (September 2023), the deepfake voice fraud on a UK energy firm (2019) and the Arup
# deepfake video call in Hong Kong (2024), Google's security key result reported by KrebsOnSecurity (July 2018),
# and Indian government advisories on "digital arrest" scams, the 1930 helpline and cybercrime.gov.in.
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, attack, safe

chapter('cy-social')
K = Kit()

K.code('url_check', r'''
# A simple phishing link checker: the clues security teams teach, written as code
from urllib.parse import urlparse

BAIT = ("login", "verify", "secure", "update", "kyc", "account", "support")

def clues(url):
    u = urlparse(url)
    host = (u.hostname or "").lower()
    labels = host.split(".")
    found = []
    if u.scheme != "https":
        found.append("not https")
    if host.replace(".", "").isdigit():
        found.append("raw IP address instead of a name")
    if "@" in u.netloc:
        found.append("@ in the address hides the real host")
    if any(l.startswith("xn--") for l in labels):
        found.append("punycode: letters from another alphabet")
    if len(labels) > 3:
        found.append(f"{len(labels)} levels of subdomain")
    if any(b in host for b in BAIT):
        found.append("bait word in the host name")
    if "-" in labels[-2] if len(labels) > 1 else False:
        found.append("hyphen in the registered name")
    return host, found

for url in ["https://www.onlinesbi.sbi/",
            "http://sbi-kyc-update.co/login",
            "https://indiapost.gov.in.track-parcel.top/pay",
            "http://192.168.10.5/paytm",
            "https://www.google.com@evil.example/",
            "https://xn--pple-43d.com/"]:
    host, found = clues(url)
    print(f"{host:36s} {len(found)} clue(s): {', '.join(found) if found else 'none'}")
''')

K.code('lookalike', r'''
# Lookalike domains: swap confusable characters, then measure edit distance to known brands
CONFUSABLE = {"0": "o", "1": "l", "3": "e", "5": "s", "а": "a", "е": "e", "о": "o", "р": "p", "с": "c"}
BRANDS = ["google", "paypal", "amazon", "apple", "sbi", "hdfcbank", "icicibank", "flipkart", "paytm"]

def normalise(name):
    name = name.replace("rn", "m").replace("vv", "w")
    return "".join(CONFUSABLE.get(ch, ch) for ch in name)

def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]

def check(domain):
    name = domain.split(".")[0]
    norm = normalise(name)
    best = min(BRANDS, key=lambda b: edit_distance(norm, b))
    d = edit_distance(norm, best)
    if name == best:
        verdict = "genuine name"
    elif d <= 1:
        verdict = f"LOOKALIKE of {best}"
    elif d == 2:
        verdict = f"suspicious, close to {best}"
    else:
        verdict = "not near a known brand"
    return name, norm, best, d, verdict

for dom in ["paypa1.com", "arnazon.in", "hdfcbank.com", "flipkrt.com", "gooogle.com", "sunrise-tea.in", "аpple.com"]:
    name, norm, best, d, verdict = check(dom)
    print(f"{dom:15s} reads as {norm:10s} nearest {best:9s} distance {d}  -> {verdict}")
''', long=True)

K.code('spf_dmarc', r'''
# A small SPF and DMARC evaluator on made up DNS records (real ones live in DNS TXT records)
import ipaddress

DNS = {
    "bank.example": {"spf": "v=spf1 ip4:203.0.113.0/24 -all", "dmarc": "v=DMARC1; p=reject; rua=mailto:dmarc@bank.example"},
    "bank-example.com": {"spf": "v=spf1 ip4:192.0.2.0/24 -all", "dmarc": None},
}

def spf(domain, ip):
    rec = DNS.get(domain, {}).get("spf")
    if not rec:
        return "none"
    for part in rec.split()[1:]:
        if part.startswith("ip4:") and ipaddress.ip_address(ip) in ipaddress.ip_network(part[4:]):
            return "pass"
    return "fail"

def dmarc_policy(domain):
    rec = DNS.get(domain, {}).get("dmarc")
    if not rec:
        return None
    tags = dict(t.strip().split("=", 1) for t in rec.split(";") if "=" in t)
    return tags.get("p")

def deliver(header_from, envelope_domain, ip, dkim_domain):
    from_dom = header_from.split("@")[1]
    spf_ok = spf(envelope_domain, ip) == "pass" and envelope_domain == from_dom
    dkim_ok = dkim_domain == from_dom
    policy = dmarc_policy(from_dom)
    if spf_ok or dkim_ok:
        return "inbox (DMARC pass)"
    return {"reject": "rejected", "quarantine": "spam folder", "none": "inbox, report sent"}.get(policy, "inbox, no DMARC record")

cases = [("real bank mail", "alerts@bank.example", "bank.example", "203.0.113.25", "bank.example"),
         ("spoofed From", "alerts@bank.example", "evil.example", "198.51.100.66", None),
         ("lookalike domain", "alerts@bank-example.com", "bank-example.com", "192.0.2.10", "bank-example.com"),
         ("forwarded by a list", "alerts@bank.example", "bank.example", "233.252.0.5", "bank.example")]
for name, hf, env, ip, dk in cases:
    print(f"{name:20s} -> {deliver(hf, env, ip, dk)}")
''')

K.code('bec_verify', r'''
# Business email compromise: a payment change rule that would have stopped most cases
from datetime import date

vendors = {"Shakti Steel": {"account": "HDFC 5011 2233", "phone": "+91 22 4000 1111"}}

requests = [
    {"vendor": "Shakti Steel", "new_account": "HDFC 5011 2233", "amount": 450000, "via": "email", "urgent": False},
    {"vendor": "Shakti Steel", "new_account": "YES 9988 7766", "amount": 1850000, "via": "email", "urgent": True},
]

def check_payment(r, called_back=False):
    v = vendors[r["vendor"]]
    flags = []
    if r["new_account"] != v["account"]:
        flags.append("bank details changed")
    if r["urgent"]:
        flags.append("urgent or secret")
    if r["amount"] >= 1_000_000:
        flags.append("large amount")
    if "bank details changed" in flags and not called_back:
        return "HOLD: call the vendor on " + v["phone"] + " (from your records, never from the email)", flags
    return "pay", flags

for r in requests:
    decision, flags = check_payment(r)
    print(f"Rs {r['amount']:>9,}  flags {flags}  -> {decision}")

# the 2024 Hong Kong case: about 25 million US dollars sent after a deepfake video call
print("\nRule of thumb: a request to move money or change bank details is confirmed on a second channel")
print("you already trust, such as a known phone number, before anything is paid.")
''')

K.code('training_maths', r'''
# Phishing numbers: click rates, report rates and why technical controls still matter
staff = 2000
emails_per_person_per_year = 12          # real phishing that slips past the filter
for label, click, report in [("before training", 0.20, 0.07), ("after a year of practice", 0.05, 0.60)]:
    clicks = staff * emails_per_person_per_year * click
    print(f"{label:25s} click rate {click:4.0%}  report rate {report:4.0%}  -> about {clicks:,.0f} clicks a year")

# chance that at least one person clicks one campaign sent to n people
for n, p in [(10, 0.05), (50, 0.05), (200, 0.05)]:
    print(f"campaign to {n:3d} people, each clicks with {p:.0%}: P(at least one click) = {1 - (1 - p) ** n:.3f}")

# the first reporter matters: with 500 recipients and a 60% report rate, the first report comes fast
recipients, report_rate, minutes_to_open = 500, 0.6, 30
print(f"expected reporters in a campaign of {recipients}: {recipients * report_rate:.0f}")
print("so the defence is people who report quickly plus controls (passkeys, filters) for the few who click")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('idea', 'Social engineering: hacking the person instead of the computer', f'''
<h3>The man with the ladder</h3>
<p>If you want to get into a football stadium without a ticket, there is an old piece of advice: put on a yellow vest and carry a ladder. Look a bit annoyed, as if you were late. Somebody will hold the door open for you.</p>
<p>It works because everybody has seen a hundred men with ladders before, and all of them were real. It works because nobody wants to be the one who makes a workman wait. And it works because the steward at the door is a nice person.</p>
<p>All the locks that you have learned about so far were made of mathematics. This chapter is about the steward. Getting somebody to do something that helps the attacker is called social engineering. No program is broken for it. Kevin Mitnick, for years the most wanted hacker in America and later a consultant, wrote that he had obtained most of his access by asking for it on the phone.</p>
{wwh('<b>Social engineering</b> is manipulating people into giving up information, access or money. <b>Phishing</b> is social engineering by message: email, SMS, chat, calls or QR codes.',
     'It goes around firewalls and encryption by targeting the person who already has the access. It is cheap, it scales, and it was involved in most breaches.',
     'Slow down, check the sender, the link and the request, confirm unusual requests on a second channel, report anything odd, and use technical controls (passkeys, email authentication, filters) that still protect you when someone slips.')}
<p>The report by Verizon, which looks at thousands of real incidents each year, found in 2024 that a person was involved in about 68 percent of them. By mistake, or because somebody had tricked them.</p>
<h3>Six levers</h3>
<p>The psychologist Robert Cialdini went to car dealers, fundraisers and insurance salesmen for years and wrote down what makes people say yes. In 1984 he published six levers. They are not evil. Without them nobody would hold a door open for anybody. That is exactly what makes them so useful.</p>
{table(['Cialdini’s principle', 'What the scammer says', 'Your counter'], [
    ['Authority', '"This is the cyber police, you are under digital arrest"', 'Real police never arrest or collect money on a video call. Hang up and call 1930.'],
    ['Scarcity and urgency', '"Your account will be blocked in 2 hours"', 'Pressure is a red flag. Banks give time and use their own app.'],
    ['Reciprocity', '"We sent you a refund by mistake, please return it"', 'Check your real balance in the bank app, not the screenshot they send.'],
    ['Social proof', '"10,000 people already doubled their money"', 'Guaranteed returns are always a scam.'],
    ['Liking', 'A friendly new contact who slowly builds trust before an "investment"', 'Never send money to someone you only know online.'],
    ['Commitment', 'Small first task paid, then bigger "deposits" needed to withdraw', 'Stop as soon as you are asked to pay to get paid.']])}
<p>Try reading the middle column aloud. You have certainly received at least two of these sentences yourself. Then read the first row again. In India scammers have been calling since 2024 who sit in a police uniform in front of a flag and tell you that you are under &ldquo;digital arrest&rdquo; and must not leave the video call. This does not exist in any law. But it is hard to think of that when somebody in uniform is shouting at you.</p>
<p>The last row takes the longest and does the most damage. First you are paid a small amount for a small task. It really arrives. And then comes the day on which you first have to pay something in to get your money out.</p>
<p>What helps against all six is the same small sentence: &ldquo;I will call you back.&rdquo; Real people from a real office have nothing against it.</p>
{scene('Around you', '<p>A stranger in a delivery uniform carrying a heavy box asks you to hold the office door. Most people help. That is tailgating, and it beats a door lock without touching it. The same instinct to help makes people read out an OTP to a polite caller who says they are from the bank.</p>')}
{src('Cialdini (1984), Mitnick and Simon (2002), Verizon DBIR 2024, FBI IC3 2025, RFC 7208, RFC 6376, RFC 9989 (DMARC as an internet standard, May 2026, in place of RFC 7489), Gmail and Yahoo sender rules (2024), Zheng (2017), Tischer et al. (2016), public reports on Twitter (2020), Uber (2022), MGM Resorts (2023), the 2019 voice deepfake and the 2024 Arup deepfake call, and Indian government advisories.')}
''', kw=['social engineering', 'human element', 'Cialdini', 'principles of influence', 'authority', 'urgency', 'scarcity', 'reciprocity', 'social proof', 'Kevin Mitnick', 'Verizon DBIR', 'digital arrest scam', 'KYC scam', '1930 helpline'])

K.lesson('phishing', 'Phishing in all its forms: how to spot one', f'''
<h3>The angler&rsquo;s box</h3>
<p>An angler has a box with many small compartments. In one there is bread for the carp. In another there is something shiny for the pike. And if he has been watching one particular old trout under the bridge for three summers, then he ties a fly just for her.</p>
<p>This is called phishing, spelt like this because hackers used to like spelling things differently. The compartments of the box have names.</p>
{table(['Kind', 'Channel', 'Typical bait', 'Real example'], [
    ['Mass phishing', 'Email', 'Account blocked, prize won, parcel waiting', 'Fake bank and courier mails sent to millions'],
    ['Spear phishing and whaling', 'Email or chat', 'A message that knows your name, role and projects', 'Podesta fake Google alert, 2016'],
    ['Smishing', 'SMS, WhatsApp', 'KYC update, electricity bill, job offer', 'Fake bank KYC links in India'],
    ['Vishing', 'Phone call', 'IT support, bank fraud team, police', 'Twitter 2020, MGM Resorts 2023'],
    ['Quishing', 'QR code', 'Pay a small fee, scan to receive money', 'Fake parking and parcel QR stickers'],
    ['Clone phishing', 'Email', 'A copy of a real email with a new link', 'Resent invoices and shared document links']])}
<p>At the top is the bread: one message to a million people. If one in ten thousand bites, that is a hundred. In the second row is the fly for the trout. It knows what you are called, what you are working on, and that your boss is on holiday until Thursday. In March 2016 the head of an American election campaign received a warning, seemingly from Google, that he should change his password. An assistant looked at it and wrote back that it was genuine. He later said that he had left out two letters by mistake. It was a typing error with consequences for the whole world.</p>
<p>The kinds only differ in the way they reach you. By text message, by phone, or as a code to scan. That last one is unpleasant because you cannot see where a black and white pattern leads.</p>
<h3>Five questions</h3>
{viz('cyphishspot')}
<p>Go through the bank message step by step. Who is really writing? Not &ldquo;SBI&rdquo;, but <code>sbi-kyc-update.co</code>. Is it pushing me? &ldquo;Within 2 hours.&rdquo; Where does the link lead? What does it want from me? And how does it address me? Five out of five are red.</p>
<p>Now choose the message from the &ldquo;CEO&rdquo;. Here the third point is green, because there is no link at all. No filter in the world finds anything here. What gives it away is the request. No boss pays with gift cards.</p>
<p>Then the parcel with the code. And at the end be sure to play the message from HR as well. All five are green, and it is genuine. This is important. You are not supposed to become somebody who does not believe anybody any more. You are supposed to become somebody who looks for five seconds.</p>
{note('Scanning a QR code to <b>receive</b> money is always a scam. With UPI you only scan or enter your PIN to <b>pay</b>.', 'warn')}
<p>And if you are unsure, there is a way that always works: do not touch the message at all. Open the app of your bank the way you always do. If something is really wrong, it says so there.</p>
''', kw=['phishing', 'spear phishing', 'whaling', 'smishing', 'vishing', 'quishing', 'QR code scam', 'clone phishing', 'Podesta', 'Twitter 2020 hack', 'red flags', 'UPI PIN'])

K.lesson('lookalike', 'Reading links and lookalike domains', f'''
<h3>Paris is in Texas</h3>
<p>There is a town called Paris in the state of Texas. It has about 25,000 inhabitants and an Eiffel Tower with a red cowboy hat on it. If somebody sends you a postcard &ldquo;from Paris&rdquo; and you want to know which one, you look at what comes after it.</p>
<p>It is the same with web addresses. You read them from the wrong side, everybody does. In <code>indiapost.gov.in.track-parcel.top</code> you read &ldquo;India Post, government&rdquo; and are reassured. But what counts is right at the back: <code>track-parcel.top</code>. That is what somebody bought for a few dollars. What he writes in front of it is up to him. He could also have written <code>the-pope</code>.</p>
<p>So the rule is: from the right up to the second dot, and only up to the first slash. With some countries like <code>.co.in</code> it is one more.</p>
<h3>The trainers from the market</h3>
<p>At the market there are trainers with four stripes and the name &ldquo;Adibas&rdquo;. From two metres away they look right. Up close you laugh.</p>
<p>With letters it is harder to laugh. A 1 looks like an l. An r and an n next to each other look like an m. And in the Cyrillic alphabet there is a letter that looks exactly like our a. Not similar. The same. In 2017 the researcher Xudong Zheng registered an address made of such letters, and in several browsers &ldquo;apple.com&rdquo; stood at the top, perfect in every pixel.</p>
{viz('cyhomoglyph')}
<p>In the default example, first everything that does not count is removed. <code>paypa1-secure.com</code> is left. Then the disguise is taken off, the 1 becomes an l, the word &ldquo;secure&rdquo; goes. <code>paypal</code> is left. Distance to the real one: 0. So it is somebody who wants to look like it and is not.</p>
<p>Type in <code>hdfcbank.com</code>. That is really the bank. Then <code>arnazon.in</code>, and look closely, letter by letter. And then the address with the Cyrillic a. Your browser turns it into something that starts with <code>xn--</code>. If you ever see this at the top of an address that you know, then get out.</p>
{run('url_check')}
<p>The first program counts clues. With the real bank there are none. With <code>sbi-kyc-update.co</code> there are three. Now look at the address with the <code>@</code> in it. Everything in front of an <code>@</code> is ignored by the browser. So somebody can write the name of your bank there, and you land on <code>evil.example</code>. One clue only, but this one is enough.</p>
{run('lookalike')}
<p>The second one measures how far away a name is from the well known ones. <code>flipkrt</code> is one letter away. <code>gooogle</code> as well. <code>sunrise-tea</code> is 9 away from everything and probably really sells tea.</p>
{fxs(fx('Edit distance (Levenshtein)', 'd(a, b) = fewest insertions, deletions or substitutions turning a into b', 'd(flipkrt, flipkart) = 1. d(gooogle, google) = 1.', key=True),
     fx('Number of one edit typos of a name of length n over 26 letters', 'about 25n + 26(n + 1) + n', 'For "paytm" (n = 5): 125 + 156 + 5 = 286 possible lookalikes.'),
     fx('Reading order', 'scheme :// subdomains . registered name . ending / path', 'Only the registered name and ending tell you who owns the site.'))}
<p>The second card explains why there is no end to it. For a name with five letters there are 286 variants with just a single typing error. No company can buy them all. Many therefore have somebody check every day what has been newly registered, and look at everything that is 1 or 2 away.</p>
''', kw=['URL', 'domain name', 'registered domain', 'subdomain', 'typosquatting', 'homoglyph', 'IDN homograph attack', 'punycode', 'xn--', 'Xudong Zheng', 'edit distance', 'Levenshtein', 'brand monitoring'])

K.lesson('email', 'Email authentication: SPF, DKIM and DMARC', f'''
<h3>Flowers from your husband</h3>
<p>The doorbell rings. A stranger is holding a bunch of flowers, and on the card it says: &ldquo;With love, your Tom.&rdquo; Is it from Tom? Anybody can write &ldquo;Tom&rdquo; on a card. The flower shop does not ask.</p>
<p>Email was invented at a time when everybody on the network knew each other. You can enter whatever you like as the sender. To this day. So three checks have been added later, and with the flowers they are easy to explain.</p>
<p>The first asks about the messenger. Tom has told everybody: &ldquo;I always send flowers with the shop on the corner, with no one else.&rdquo; If somebody else is standing at the door, something is wrong. This is SPF, a public list of the servers that are allowed to send for a domain.</p>
<p>The second asks about the seal. Tom presses his ring into the wax. Nobody else has this ring, and if somebody has swapped the card on the way, the seal is broken. This is DKIM, a digital signature.</p>
<p>The third asks what the first two forget: does the name on the card match the messenger or the seal? Because a cheater can have a perfectly real shop and a perfectly real ring of his own, and write &ldquo;Tom&rdquo; on the card all the same. This is DMARC. And it also says what is to be done if it does not match.</p>
{viz('cydmarc')}
<p>The attacker writes that he is the bank. In step 2 his server is not on the list. In step 3 the seal is missing. In step 4 nothing matches the visible name. In step 5 the mail is refused, because the bank wanted it like this.</p>
<p>Now set the bank&rsquo;s policy to <code>p=none</code>. The same forgery, the same checks, all failed, and it lands in the inbox all the same. <code>none</code> means: &ldquo;Tell me about it, but let it in.&rdquo; Very many companies have stopped at this point and think that they are protected.</p>
<p>Then try the mailing list. The mail is passed on by somebody else, so the messenger is wrong, but the seal is still intact. Passed. And finally the lookalike domain. Everything is green. Because the attacker really owns this similar name. He has his own shop, his own ring, and his own name on the card. It is only not Tom but Torn.</p>
{run('spf_dmarc')}
<p>This is exactly what the third line of the output says: <code>lookalike domain -&gt; inbox (DMARC pass)</code>. DMARC proves that the mail really comes from the name that is written there. Whether this is the name you mean is up to you.</p>
{table(['Record', 'Lives in DNS at', 'Example', 'Proves'], [
    ['SPF', 'bank.example TXT', 'v=spf1 ip4:203.0.113.0/24 -all', 'This server may send for the envelope domain'],
    ['DKIM', 'selector._domainkey.bank.example TXT', 'v=DKIM1, k=rsa, p=(public key)', 'The domain signed the message and it was not changed'],
    ['DMARC', '_dmarc.bank.example TXT', 'v=DMARC1, p=reject, rua=mailto:reports@bank.example', 'The visible From domain matches a passing check, and what to do if not']])}
{steps('Rolling out DMARC safely for a company domain', ['List every service that sends mail as your domain: mail server, newsletters, ticketing, payroll.',
       'Publish SPF for them and turn on DKIM signing for each.',
       'Publish DMARC with p=none and collect the daily reports for a few weeks.',
       'Fix every legitimate sender that fails.',
       'Move to p=quarantine, then to p=reject once failures are only fakes.'])}
<p>The order is important, and so is the patience in between. Every company has some forgotten program that sends invoices in its name. If you start with <code>reject</code>, the invoices disappear, and nobody notices for three weeks.</p>
<p>Since February 2024 Gmail and Yahoo have required all three from everybody who sends large amounts. And in May 2026 DMARC became an official internet standard, RFC 9989. The old records still work. Only the setting <code>pct</code>, with which you could apply the rule to a part of the mails, no longer exists. Whoever has it in there should take it out.</p>
''', kw=['email authentication', 'SPF', 'DKIM', 'DMARC', 'alignment', 'p=reject', 'p=quarantine', 'p=none', 'DMARC reports', 'email spoofing', 'Gmail bulk sender rules', 'DNS TXT record', 'forwarding'])

K.lesson('bec', 'Business email compromise, voice cloning and deepfakes', f'''
<h3>The plumber&rsquo;s new account</h3>
<p>A plumber has repaired your heating. The invoice comes by email, as announced. Two days later another one comes: &ldquo;Sorry, we have changed our bank. Please use the new account number.&rdquo; The same logo, the same amount, the same friendly tone, even the joke about the cellar. You transfer it. Three weeks later the plumber calls and asks where his money is.</p>
<p>He did not send the second mail. Somebody had been sitting in his mailbox for a week and reading along. No link, no virus, no spelling mistake. Every check from the last lesson is green, because the mail really came from the plumber&rsquo;s account.</p>
<p>This is called business email compromise, or BEC for short, and it is one of the most expensive tricks there is. In the United States alone, companies and people reported losses of more than 3 billion dollars for 2025.</p>
{run('bec_verify')}
<p>The program is a tiny set of rules. The first payment is ordinary: <code>pay</code>. The second has three flags. The account changed, it is urgent, and it is a lot. <code>HOLD</code>. And then comes the most important part, in brackets: call the number from your own records, never the one from the email. If you call the one in the mail, a very nice person will pick up.</p>
{fxs(fx('Expected loss avoided by a callback rule', 'saving = P(request is fraud) &times; average loss &minus; cost of the calls', '1% of 500 change requests at Rs 20 lakh: 5 frauds, Rs 1 crore avoided for a few hours of calls.', key=True))}
<p>The calculation shows why this is worth the trouble. 500 changes of account per year, a few minutes each. If one in a hundred is false, that makes five, at 20 lakh rupees each. One crore, for a few hours on the phone.</p>
<h3>And if it is really his voice?</h3>
<p>In 2019 the head of an energy company in Britain received a call from his boss in Germany. The slight accent, the melody of the voice, everything was right. He transferred 220,000 euros. It was a computer.</p>
<p>At the beginning of 2024 an employee of the engineering company Arup in Hong Kong had doubts about a mail. So he did what you are supposed to do and joined a video conference. The finance director was there, and several colleagues whom he knew. Fifteen transfers, 25 million dollars. Apart from him, not a single person in this conference was real.</p>
<p>What do you do against that? You do not learn to look more closely at the ears. That may help today and will not help next year. You ask a different question. Not &ldquo;does it look genuine?&rdquo;, but &ldquo;which way did it come, and can I check it another way?&rdquo;.</p>
{attack([
    ('Email from a "supplier" with new bank details', 'Call the supplier on the number already on file, never one from the email, before changing anything'),
    ('Urgent, secret request from the "CEO"', 'A rule that no payment skips the normal approval, whoever asks'),
    ('Cloned voice of a manager or relative', 'Hang up and call back on a known number, or ask a pre agreed code word'),
    ('Deepfake video call with "colleagues"', 'Confirm large transfers in writing through the finance system and with a second approver'),
    ('Real supplier mailbox taken over', 'Watch for new mailbox forwarding rules, require MFA, and flag first time payee accounts')])}
<p>At home this is even simpler. Agree on a word with your family. A silly one, &ldquo;pineapple submarine&rdquo;. If grandma is called and a crying grandchild needs money, she asks for the word. No artificial intelligence knows it.</p>
''', kw=['business email compromise', 'BEC', 'CEO fraud', 'invoice fraud', 'vendor email compromise', 'FBI IC3', 'deepfake', 'voice cloning', 'Arup Hong Kong', 'callback verification', 'out of band verification', 'two person approval', 'code word'])

K.lesson('pretext', 'Pretexting, baiting, tailgating and MFA fatigue', f'''
<h3>Two coffees and a box</h3>
<p>It is Monday morning, somebody is standing in front of the glass door of the office with a cup of coffee in each hand and a box under the chin. &ldquo;First day,&rdquo; the person says and smiles apologetically. You have a badge. What do you do?</p>
<p>You open. Of course you open. The other possibility would be to say to a person with two hot cups: &ldquo;I am sorry, but I do not know you.&rdquo; This is exactly why there are two cups.</p>
<p>This is called tailgating. And a story that has been thought up so that somebody helps you is called a pretext. The best place for it is not the door but the telephone, more precisely the help desk. There sit people whose job is to help, who are measured by how quickly they help.</p>
{table(['Technique', 'Real example', 'Defence'], [
    ['Pretexting the help desk', 'MGM Resorts, 2023', 'Verify the caller through a known channel or their manager before any reset'],
    ['Baiting with USB drives', 'Illinois study, 2016: files opened on at least 45% of 297 drives', 'Never plug in found drives, block unknown USB storage on work machines'],
    ['Tailgating', 'Following staff through a badge door', 'Every person badges in, polite challenge culture, turnstiles at main doors'],
    ['MFA fatigue (push bombing)', 'Uber, 2022', 'Number matching, limits on push requests, passkeys'],
    ['Fake job offers', 'Ronin bridge engineer, 2022, malware in an "offer letter"', 'Open recruiter files only in a safe viewer, verify recruiters'],
    ['Shoulder surfing and dumpster diving', 'Reading screens and thrown away papers', 'Privacy screens, shred documents, clear desk rules']])}
<p>In September 2023 somebody called the help desk of the hotel group MGM Resorts, according to reports, and pretended to be an employee whom he had found on LinkedIn. After that the slot machines stood still and the room keys did not work for days. The damage was around 100 million dollars. The door had been opened by a friendly person who did their job.</p>
<p>The second row was an experiment. Researchers in Illinois dropped 297 USB sticks on the campus. Almost all were picked up, and with at least 45 percent somebody opened a file. Many wanted to find out whom it belonged to, to give it back. Niceness again.</p>
<h3>Can I have an ice cream?</h3>
<p>&ldquo;Can I have an ice cream?&rdquo; &ldquo;No.&rdquo; &ldquo;Can I have an ice cream?&rdquo; &ldquo;No.&rdquo; Any parent knows that at some point, around the thirtieth time, with a telephone at their ear and one shoe on, they will say &ldquo;yes, all right&rdquo;, just so that it stops.</p>
<p>This is MFA fatigue. The attacker already has the password. Now the question &ldquo;Was that you?&rdquo; appears on your phone. At eleven at night. And again. And again. In September 2022 this happened to somebody who was working for Uber. Then a message came: &ldquo;I am from IT. If you confirm it once, it stops.&rdquo; That was even true.</p>
{fxs(fx('Chance at least one person falls for a push bombing campaign', 'P = 1 &minus; (1 &minus; p)<sup>n</sup>', 'p = 2% per person, n = 100 targets: 1 &minus; 0.98<sup>100</sup> &asymp; 0.867.', key=True))}
<p>2 percent per person sounds like little. With 100 people it is 87 percent that at least one gives in. That is why you do not solve this with people who never get tired, there are none. You solve it by changing the question. If you have to type in a number that is on the other screen, you cannot say yes by accident. And with a passkey there is no question at all any more.</p>
<p>If such a question ever appears and it was not you: this is not a nuisance. It is an alarm. Somebody has your password. Change it, and tell somebody.</p>
''', kw=['pretexting', 'help desk social engineering', 'MGM Resorts', 'baiting', 'USB drop', 'tailgating', 'piggybacking', 'MFA fatigue', 'push bombing', 'Uber 2022', 'number matching', 'fake job offer', 'shoulder surfing', 'dumpster diving'])

K.lesson('defend', 'Defending people: training, reporting and phishing resistant login', f'''
<h3>Black ice</h3>
<p>In winter the path in front of the house is icy. You can put up a sign: &ldquo;Careful, slippery!&rdquo; That is right, and it does not cost anything. And every winter somebody breaks an arm next to the sign. Not because they cannot read. Because they were carrying a cake.</p>
<p>You can grit. Then there is less ice, but never none at all. You can wear shoes with spikes. Then you may even step on it. And the neighbour who slipped at seven in the morning can ring all the doorbells instead of limping home in embarrassment. After that nobody else slips.</p>
{versus('Three layers against social engineering', ['', 'Technical filters', 'Phishing resistant login', 'Trained people'], [
    ['Stops', 'Most bulk phishing and known bad links', 'Stolen passwords and OTPs on fake sites', 'Novel scams, BEC, phone pretexts'],
    ['Misses', 'New lookalikes, messages with no link', 'Payment fraud, voice scams', 'Tired or rushed moments'],
    ['Examples', 'Filters, sandboxes, DMARC, URL rewriting', 'Passkeys, FIDO2 keys, number matching', 'Practice campaigns, report button, callback rules']],
    'No layer is enough alone. Filters thin the flood, passkeys make stolen passwords useless, and people catch what is left and report it.')}
<p>The sign is on the right, the training. The grit is on the left, the filters that catch most of it before anybody sees it. In the middle are the shoes: a passkey only works on the real page. If you are standing on the fake one, then it simply does nothing, no matter how well you have been fooled. Google gave security keys to more than 85,000 employees at the beginning of 2017 and reported in 2018 that since then not a single work account had been taken over by phishing.</p>
<p>And the neighbour? This is where it gets interesting.</p>
{run('training_maths')}
<p>2,000 employees, 12 bad mails per year each. Before the training 20 percent click, so 4,800 times a year. Afterwards 5 percent, 1,200 times. That is a quarter. And it is still three times a day.</p>
{fxs(fx('At least one click in a campaign', 'P = 1 &minus; (1 &minus; p)<sup>n</sup>', 'p = 0.05, n = 50: 1 &minus; 0.95<sup>50</sup> &asymp; 0.923.', key=True),
     fx('Clicks a year', 'staff &times; phishing per person &times; click rate', '2,000 &times; 12 &times; 0.05 = 1,200.', key=True))}
<p>The lower part of the output shows why you cannot win with clicking alone. If 50 people get a mail and each one clicks with 5 percent, then the chance that somebody clicks is 92 percent. With 200 it is practically certain.</p>
<p>So look at the other number. The share of those who report it has risen from 7 to 60 percent. With 500 recipients that is 300 people who ring the doorbells. The first one often after a minute. Then somebody can pull the mail out of all the other mailboxes, before most people have even had their coffee.</p>
<p>From this follows a rule that many companies get wrong: never punish anybody who has clicked. Whoever is afraid will limp home and say nothing. Thank them. The best sentence that a boss can say in the morning is: &ldquo;I clicked on something stupid yesterday, and I reported it.&rdquo;</p>
{safe('Practise spotting phishing with free quizzes from Google (Jigsaw phishing quiz) or your bank’s awareness pages. Only run phishing simulations inside your own organisation with written approval, and never send fake messages to people outside it.')}
<p>If it has already happened, every hour counts. In India you call 1930 or go to cybercrime.gov.in, because money can often still be stopped in the first hours. Suspicious calls and messages can be reported with Chakshu on the website Sanchar Saathi. In other countries your bank is the first call, on the number that is on the back of your card.</p>
''', kw=['security awareness training', 'phishing simulation', 'click rate', 'report rate', 'report phishing button', 'passkeys', 'FIDO2', 'security keys', 'Google 85,000 employees', 'email filter', 'sandbox', 'external sender warning'])

K.lesson('levels', 'From beginner to expert', f'''
<p>You do not need any mathematics for this chapter, and that is why it is the one you can pass on best. Do it with the person who is most likely to be called.</p>
{ladder(
    '<p>Scammers pretend to be someone you trust and rush you. Stop, check the sender and link, never share an OTP or PIN, and ask someone you trust before paying anything.</p>',
    '<p>Cialdini’s six principles, kinds of phishing, reading the registered domain, edit distance, SPF, DKIM and DMARC alignment, BEC callback rules, 1 &minus; (1 &minus; p)<sup>n</sup>.</p>',
    '<p>Deploy DMARC to p=reject, run respectful phishing simulations, design help desk identity checks and payment controls, roll out passkeys, and handle reported phishing quickly.</p>',
    '<p>Research human factors and usable security, measure training effects with proper experiments, detect deepfakes and coordinated scam operations, and shape policy against scam centres.</p>')}
{grow('Spot and report phishing and scam calls.',
      'Explain the psychology and the email standards behind defences.',
      'Run an organisation wide programme against social engineering.')}
''', kw=['beginner', 'expert', 'usable security', 'human factors'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the boatyard in Whangārei</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Whangārei, in the north of New Zealand, Moana runs a small boatyard with six people. In March an engine for a fishing boat is due to arrive from a supplier in Denmark, 84,000 dollars, half in advance. The office is run by Pete, 61, who has been doing it for twenty two years and who types with two fingers.</p>
<p>On a Thursday a mail arrives from the supplier. It is a reply in the middle of the conversation that Pete has been having with a certain Mette for weeks. Below it are all the old messages. The account has changed, an audit, the usual, and if it is possible still today, because otherwise the engine will not make it onto the ship.</p>
<p>Pete has the form open. The boat owner has already asked twice. And Mette has always been nice.</p>
<p>On the edge of his screen there is a yellow note in Moana&rsquo;s handwriting. &ldquo;New account? Call. Number from the RED FOLDER.&rdquo; He had thought it was a bit silly when she stuck it there. He is annoyed by it now too. In Denmark it is two in the morning.</p>
<p>So he writes back that he can only ring tomorrow. The reply comes within four minutes. That is all right, but then the engine will be gone. Four minutes, thinks Pete. At two in the morning.</p>
<p>In the evening he rings the number in the red folder. Mette picks up, with coffee. She has not changed any account. She is silent for a moment. Then she says that she has to go and wake up somebody.</p>
<p>In the following week they find out that somebody had been in Mette&rsquo;s mailbox for nineteen days. Three other customers had received the same mail. One had paid.</p>
<p>At the Friday beer Moana wants to say something about Pete. He interrupts her. &ldquo;I would have done it,&rdquo; he says. &ldquo;If the note had not been there, I would have done it. I just want everybody to know that.&rdquo; It is quiet for a while. Then the apprentice, Aroha, says that something came on her phone on Tuesday, about a parcel, and that she had typed something in and has not told anybody.</p>
<p>They sort it out in ten minutes. The new card arrives on Wednesday.</p>
<p>There is a red folder at every workplace now. And at Pete&rsquo;s house there is one as well, next to the telephone, since his mother moved in with them. On the first page it says: &ldquo;Does he know the word?&rdquo;</p>
<h3>A wrong belief: &ldquo;Only stupid people fall for it&rdquo;</h3>
<p>This sentence is the best friend of the scammers. Whoever believes it does not check, because they do not consider themselves stupid. And whoever has fallen for it does not tell anybody, because now they do.</p>
<p>Doctors, judges, security experts and heads of large companies have been taken in. It does not depend on how clever you are. It depends on whether the message happens to match what you were waiting for anyway, on a day on which you are tired. If you order five parcels, one will match at some point.</p>
<p>So do not build on your being clever today. Build a habit that also works when you are carrying a cake.</p>
<h3>What you should take with you</h3>
<ul><li>Attackers use your good qualities. That is no reason to give them up. It is a reason to call back.</li><li>Pressure plus secrecy plus money: stop.</li><li>Read addresses from the right.</li><li>DMARC proves the name. It does not prove that it is the right name. And <code>p=none</code> does not protect anybody.</li><li>Never check a request by the same way on which it came.</li><li>If the same question keeps coming, it is an alarm.</li><li>Reporting is worth more than never clicking. Say thank you to anybody who does it.</li></ul>
<p>Something for today: agree on a word with the people who are close to you. Something that nobody would guess and that makes everybody laugh. It takes one minute, and it works against a technology that does not even exist yet.</p>
{recap([
    '<b>Why it works</b>: Cialdini’s authority, urgency, reciprocity, social proof, liking, commitment. Human element in about 68% of breaches (DBIR 2024).',
    '<b>Phishing</b>: mass, spear, whaling, smishing, vishing, quishing, clone. Check sender, urgency, real link, request, greeting.',
    '<b>Links</b>: read the registered domain from the right, typosquatting, homoglyphs, punycode xn--, edit distance.',
    '<b>Email authentication</b>: SPF (allowed servers), DKIM (signature), DMARC (alignment and policy none, quarantine, reject). Stops exact spoofing, not lookalikes.',
    '<b>BEC and deepfakes</b>: about 2.9 billion dollars in 2023 (IC3), the 2019 voice clone, Arup 2024. Defence is process: callback on a known number, two approvers.',
    '<b>Other tricks</b>: pretexting (MGM 2023), baiting (USB study), tailgating, MFA fatigue (Uber 2022).',
    '<b>Defence</b>: filters, passkeys and FIDO2, trained people who report fast, India 1930 and cybercrime.gov.in.'],
    'Advanced 4.2: mobile security, because the phone in your pocket is where most of these messages arrive.')}
{files('Three tasks: find the registered domain, compute edit distance, and decide DMARC delivery.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A caller says they are from your bank and asks for the OTP you just received. What should you do?', ['Read it out', 'Hang up. Banks never ask for an OTP, and call the number on your card', 'Send it by SMS instead', 'Read half of it'], 1, 'An OTP is a key.', 'Anyone with the OTP can complete a payment or login.')
K.quiz('e', 'What is smishing?', ['Phishing by SMS', 'Phishing by fax', 'A kind of malware', 'A firewall rule'], 0, 'SMS plus phishing.', 'Fake KYC update links by SMS are a common example.')
K.quiz('e', 'Which part of indiapost.gov.in.track-parcel.top shows who owns the site?', ['indiapost', 'gov.in', 'track-parcel.top', 'All of it'], 2, 'Read from the right.', 'The rest is a subdomain the owner can name anything.')
K.quiz('e', 'Someone asks you to scan a QR code to receive money on UPI. This is', ['Normal', 'A scam: you only scan or enter a PIN to pay', 'Faster than a transfer', 'Safe if the amount is small'], 1, 'Direction of money.', 'Scanning and entering a PIN sends money out.')
K.quiz('m', 'Which of Cialdini’s principles does a fake "digital arrest" call mostly use?', ['Liking', 'Authority and fear', 'Reciprocity', 'Social proof'], 1, 'Who do they pretend to be?', 'They pose as police or officials to frighten people.')
K.quiz('m', 'What does SPF check?', ['That the message was not changed', 'That the sending server is allowed to send for the domain', 'That the user is human', 'The spam score'], 1, 'Sender Policy Framework.', 'It lists permitted servers in DNS.')
K.quiz('m', 'Why can DMARC not stop a lookalike domain like bank-example.com?', ['DMARC is broken', 'The attacker owns that domain and can pass SPF and DKIM for it', 'Lookalikes are not real domains', 'It can stop them'], 1, 'Whose domain is it?', 'DMARC protects exact domains, not similar looking ones.')
K.quiz('m', 'A supplier emails new bank details for the next payment. The safest step is', ['Pay as asked', 'Reply to the email to confirm', 'Call the supplier on the number already in your records', 'Ask for a screenshot'], 2, 'A second channel you already trust.', 'Replying goes to the attacker if the mailbox is compromised.')
K.quiz('m', 'What is MFA fatigue?', ['Users forgetting passwords', 'Flooding someone with approval prompts until they accept', 'Slow logins', 'A broken token'], 1, 'Push bombing.', 'This was used against Uber in 2022.')
K.quiz('h', 'A forwarded genuine message fails SPF. Why can DMARC still pass?', ['DMARC ignores SPF', 'The DKIM signature survives forwarding and aligns with the From domain', 'Forwarders are trusted', 'It cannot pass'], 1, 'Either check is enough.', 'DMARC needs SPF or DKIM to pass and align.')
K.quiz('h', 'What does a domain starting with xn-- mean?', ['It is encrypted', 'It is punycode for a name with non ASCII letters', 'It is a government site', 'It is offline'], 1, 'Punycode.', 'Browsers show it to expose mixed alphabet lookalikes.')
K.quiz('h', 'Why do passkeys stop most phishing even when a user clicks?', ['They are long passwords', 'They sign in only to the real site’s domain, so a fake page gets nothing usable', 'They block email', 'They use SMS'], 1, 'Origin binding.', 'The browser will not use the passkey on a different domain.')
K.quiz('h', 'In the Arup case of 2024, what tricked the employee?', ['A virus', 'A video call where the other participants were deepfakes', 'A fake website', 'A USB drive'], 1, 'AI generated people.', 'About 25 million US dollars was transferred.')
K.quiz('x', 'In the style of a CMU usable security question: each of 50 people clicks a phish with probability 0.05, independently. P(at least one click)?', ['0.05', 'About 0.92', '0.5', '2.5'], 1, '1 &minus; (1 &minus; p)<sup>n</sup>.', '1 &minus; 0.95<sup>50</sup> &asymp; 0.923.')
K.quiz('x', 'In the style of an IIT Delhi network security exam: what is the edit distance between "paypa1" and "paypal"?', ['0', '1', '2', '6'], 1, 'One substitution.', 'Swap 1 for l.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Edit distance between "flipkrt" and "flipkart"?', '1', 'One insertion.', ['flipk_rt.', 'Insert a.', eq('1')], check=1)
K.calc('e', 'Clicks a year: 2,000 staff, 12 phishing emails each, 5% click rate?', '1200', 'Multiply.', ['2,000 &times; 12 = 24,000.', '&times; 0.05.', eq('1,200')], check=2000 * 12 * 0.05)
K.calc('e', 'Expected reporters among 500 recipients with a 60% report rate?', '300', 'n &times; rate.', ['500 &times; 0.6.', 'Expected value.', eq('300')], check=500 * 0.6)
K.calc('m', 'P(at least one click) with n = 50 and p = 0.05? Round to 3 decimals.', '0.923', '1 &minus; (1 &minus; p)<sup>n</sup>.', ['0.95<sup>50</sup> &asymp; 0.0769.', '1 &minus; 0.0769.', eq('&asymp; 0.923')], check=round(1 - 0.95 ** 50, 3))
K.calc('m', 'P(at least one approval) when 100 people get push bombed and each accepts with p = 0.02? Round to 3 decimals.', '0.867', '1 &minus; 0.98<sup>100</sup>.', ['0.98<sup>100</sup> &asymp; 0.1326.', 'Subtract from 1.', eq('&asymp; 0.867')], check=round(1 - 0.98 ** 100, 3))
K.calc('m', 'Click rate falls from 20% to 5%. Relative reduction in percent?', '75', '(old &minus; new) / old.', ['0.15 / 0.20.', '&times; 100.', eq('75%')], check=75)
K.calc('m', 'An IP is 203.0.113.25 and SPF allows 203.0.113.0/24. How many addresses does a /24 allow?', '256', '2<sup>32 &minus; 24</sup>.', ['32 &minus; 24 = 8 host bits.', '2<sup>8</sup>.', eq('256')], check=2 ** 8)
K.calc('h', 'One edit typos of a 5 letter name over 26 letters: 25n substitutions + 26(n + 1) insertions + n deletions. Total?', '286', 'Plug in n = 5.', ['25 &times; 5 = 125.', '26 &times; 6 = 156, plus 5.', eq('286')], check=25 * 5 + 26 * 6 + 5)
K.calc('h', 'BEC callback rule: 500 change requests a year, 1% fraudulent, average loss Rs 20 lakh. Expected loss avoided in lakh?', '100', 'n &times; p &times; loss.', ['500 &times; 0.01 = 5 frauds.', '&times; 20 lakh.', eq('100 lakh = Rs 1 crore')], check=500 * 0.01 * 20)
K.calc('h', 'In the USB study, files were opened on at least 45% of 297 drives. At least how many drives? (Round up)', '134', '0.45 &times; 297.', ['0.45 &times; 297 = 133.65.', 'Round up to a whole drive.', eq('134')], check=math.ceil(0.45 * 297))
K.calc('x', 'A team wants P(at least one click) below 50% for a campaign where p = 0.05. Largest n?', '13', 'Solve 0.95<sup>n</sup> &gt; 0.5.', ['n &lt; ln 0.5 / ln 0.95 &asymp; 13.51.', 'Largest whole n.', eq('13')], check=math.floor(math.log(0.5) / math.log(0.95)))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('registered_domain', 'e', 'Find the registered domain',
         '<p>Write <code>registered(host)</code> that returns the last two labels of a host name, or the last three when the last two are one of <code>co.in</code>, <code>gov.in</code>, <code>co.uk</code>. Make it lowercase.</p>',
         '''
def registered(host):
    # your code here
    pass
''', [('registered("indiapost.gov.in.track-parcel.top")', 'track-parcel.top'), ('registered("www.ONLINESBI.sbi")', 'onlinesbi.sbi'), ('registered("mail.example.co.in")', 'example.co.in'), ('registered("example.com")', 'example.com')],
         '''
def registered(host):
    labels = host.lower().split(".")
    tail = ".".join(labels[-2:])
    if tail in ("co.in", "gov.in", "co.uk") and len(labels) > 2:
        return ".".join(labels[-3:])
    return tail
''', 'Split on dots, join the last two, and check them against the short list.', '<p>Real tools use the Public Suffix List, which has thousands of endings like co.in, because the rule "last two labels" is wrong for many countries.</p>')
K.assign('edit_distance', 'm', 'Edit distance between two names',
         '<p>Write <code>edit_distance(a, b)</code> that returns the Levenshtein distance: the fewest single letter insertions, deletions or substitutions that turn a into b.</p>',
         '''
def edit_distance(a, b):
    # your code here
    pass
''', [('edit_distance("paypa1", "paypal")', 1), ('edit_distance("flipkrt", "flipkart")', 1), ('edit_distance("google", "google")', 0), ('edit_distance("kitten", "sitting")', 3)],
         '''
def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]
''', 'Dynamic programming: keep one row of distances. Each cell is the minimum of delete, insert and substitute.', '<p>This classic algorithm, from Vladimir Levenshtein in 1965, runs in time proportional to the product of the two lengths. Brand monitoring tools run it against every newly registered domain each day.</p>')
K.assign('dmarc_fate', 'h', 'Where does the email go?',
         '<p>Write <code>fate(from_domain, spf_domain, spf_pass, dkim_domain, policy)</code>. DMARC passes if (spf_pass and spf_domain == from_domain) or dkim_domain == from_domain. On pass return <code>"inbox"</code>. On fail return <code>"rejected"</code> for policy "reject", <code>"spam"</code> for "quarantine", and <code>"inbox"</code> for "none".</p>',
         '''
def fate(from_domain, spf_domain, spf_pass, dkim_domain, policy):
    # your code here
    pass
''', [('fate("bank.example", "bank.example", True, None, "reject")', 'inbox'),
      ('fate("bank.example", "evil.example", True, None, "reject")', 'rejected'),
      ('fate("bank.example", "list.example", False, "bank.example", "reject")', 'inbox'),
      ('fate("bank.example", "evil.example", False, None, "quarantine")', 'spam'),
      ('fate("bank.example", "evil.example", False, None, "none")', 'inbox')],
         '''
def fate(from_domain, spf_domain, spf_pass, dkim_domain, policy):
    aligned = (spf_pass and spf_domain == from_domain) or dkim_domain == from_domain
    if aligned:
        return "inbox"
    return {"reject": "rejected", "quarantine": "spam"}.get(policy, "inbox")
''', 'Compute one boolean for alignment, then map the policy with a small dictionary.', '<p>The second test is the key idea: SPF passed, but for the attacker’s own domain, not the one in the From line. Alignment is what makes DMARC useful.</p>')

K.must('Social engineering', 'Manipulating people for access, data or money. Cialdini’s six principles (authority, urgency and scarcity, reciprocity, social proof, liking, commitment). Human element in about 68% of breaches (DBIR 2024).')
K.must('Kinds of phishing', 'Mass, spear, whaling, smishing (SMS), vishing (voice), quishing (QR), clone. Five clues: sender, pressure, real link, what it asks for, greeting.')
K.must('Links and domains', 'Read the registered domain from the right. Typosquatting, homoglyphs (1 for l, rn for m, Cyrillic), punycode xn-- (Zheng 2017), Levenshtein edit distance.')
K.must('SPF, DKIM, DMARC', 'SPF lists allowed servers, DKIM signs messages, DMARC requires a passing check aligned with the From domain and sets p=none, quarantine or reject. Required by Gmail and Yahoo for bulk senders since February 2024. Lookalikes still pass.')
K.must('BEC and deepfakes', 'About 3.05 billion dollars of reported US losses in 2025 (IC3). Voice clone 2019 (220,000 euros), Arup deepfake call 2024 (about 25 million dollars). Callback on known numbers and two person approval.')
K.must('Other techniques', 'Pretexting help desks (MGM 2023), baiting USB drives (Illinois 2016, at least 45% opened), tailgating, MFA fatigue (Uber 2022), fake job offers.')
K.must('Defence', 'Filters and sandboxes, DMARC, passkeys and FIDO2 (no phishing takeovers among Google’s 85,000 staff), training that values fast reporting. India: 1930 helpline, cybercrime.gov.in, Chakshu on Sanchar Saathi for suspicious calls and SMS.')

T = K.topic(
    slug='cy-social', topic='cy-social', step=(4, 'Beyond the web', 'cy-a4', 'Security for people, phones, connected devices, industrial systems and the APIs that link them.', 'Advanced'),
    title='Social engineering and phishing: tricks, email authentication and defences', short='Social engineering', badge='4.1', minutes=80,
    lead='Why people are the most attacked part of any system and how to protect them: the psychology of influence, every kind of phishing, reading links and lookalike domains, SPF, DKIM and DMARC, business email compromise and deepfakes, pretexting, baiting and MFA fatigue, and the layered defences that work.',
    desc='social engineering, phishing, spear phishing, whaling, smishing, vishing, quishing, Cialdini, influence, authority, urgency, pretexting, baiting, tailgating, MFA fatigue, push bombing, business email compromise, BEC, deepfake, voice cloning, Arup, lookalike domain, typosquatting, homoglyph, punycode, edit distance, SPF, DKIM, DMARC, email authentication, security awareness training, phishing simulation, passkeys, FIDO2, digital arrest, 1930, cybercrime.gov.in',
    summary='Influence principles, kinds of phishing, reading links, lookalike domains, SPF, DKIM and DMARC, BEC and deepfakes, pretexting and MFA fatigue, and layered defences.',
    keywords=['social engineering', 'phishing', 'smishing', 'vishing', 'lookalike domain', 'SPF', 'DKIM', 'DMARC', 'business email compromise', 'deepfake'],
    recap='<p>Slow down when a message pushes you, read the real domain, confirm money requests on a channel you already trust, and let passkeys and email authentication protect you on the day you slip.</p>',
    added='2026-11-22')
