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
<h3>Grandma, it&rsquo;s me</h3>
<p>The telephone rings at half past ten in the morning. &ldquo;Grandma? It&rsquo;s me. I&rsquo;ve had an accident. Please don&rsquo;t tell Mum.&rdquo; The voice is crying, the line is bad. Within ten minutes an old lady, who has kept a household and a business going for fifty years and whom nobody ever cheated at the market, is on her way to the bank.</p>
<p>She is not stupid. For ten minutes she was a grandmother. Whoever called had not attacked her intelligence. They had taken three things and stirred them together: somebody she loves, something that is urgent, and a reason not to ask anybody.</p>
<p>Phishing works in exactly the same way, except that it arrives in thousands of mailboxes at once. Instead of the grandson it is the boss, the bank or the parcel service. Instead of the bad line it is a hurried email from a telephone. And instead of cash it is your password, a click or a bank transfer.</p>
{risk('A single convincing email can steal a password, plant malware or move money. Without fast reporting and response, one person’s mistake becomes a company wide incident.')}
{wwh('Phishing response is how a team stops fake messages before delivery, helps people spot and report the ones that arrive, and cleans up quickly when someone is caught.',
     'Phishing is the most common way intruders get their first foothold or steal money, and it needs both technical and human defences.',
     'Publish SPF, DKIM and DMARC, filter and check links, watch for lookalike domains, use phishing resistant MFA, give everyone a report button, and follow a tested playbook.')}
<h3>21 seconds and 28 more</h3>
<p>A large study from 2024 measured how long it takes. Among those who fall for such an email, half have clicked after 21 seconds. And after 28 further seconds they have typed in what was asked for. That is 49 seconds altogether, less time than you need for reading this paragraph and the next one.</p>
<p>Two things follow from this. One cannot rely on somebody noticing in time and intervening. And it does not hit the lazy ones, it hits the quick ones, those who are clearing out forty emails before a meeting.</p>
<p>Between 2013 and 2015 a man sent invoices to Google and Facebook which looked as if they came from a real supplier of theirs. They paid, more than 100 million dollars altogether. If it can happen there, then the sentence, &ldquo;That would not happen to me,&rdquo; is worth nothing. He was caught, and most of the money came back.</p>
{viz('ehphish')}
<h3>Five gates and one email</h3>
<p>In the animation you choose an email and how well the company is protected. Begin with the email that pretends to come from the company&rsquo;s own address, and with the weak protection. The first check notices something. The second notices something as well. And then the third says, &ldquo;My instructions are only to write it down,&rdquo; and lets it through. This is the state in which very many companies are living.</p>
<p>Switch over to the strong one, and the same email is refused at the door. But then choose the supplier invoice, still with the strong protection. Now all the technical gates are green, since the mailbox is a real one, somebody has taken it over. Only the very last gate helps, a person who picks up the telephone. Remember this case. It is the most expensive one of all, and there is no program against it.</p>
''', kw=['phishing', 'business email compromise', 'BEC', 'IC3 2024', 'DBIR 2024', '21 seconds', 'fake invoices', 'Google', 'Facebook', 'report button'])

K.lesson('kinds', 'The many shapes of phishing', f'''
<h3>The people at the door</h3>
<p>Somebody rings the bell. It can be a man who rings at every door in the street and says that he is from the water company. It can be somebody who knows your name and that your heating was repaired last week. It can be somebody who does not ring at all but puts a slip in the letter box, &ldquo;Please call this number urgently.&rdquo; All of them want to get in, and against each of them something different helps.</p>
{table(['Kind', 'What it looks like', 'Main defence'], [
    ['Mass phishing', 'The same fake parcel or bank message sent to thousands', 'Mail filtering, link checks, reporting'],
    ['Spear phishing', 'A message tailored to one person, using their name, job or projects', 'Training with realistic examples, reporting, MFA'],
    ['Whaling', 'Spear phishing aimed at senior leaders', 'Extra protection and coaching for executives'],
    ['Business email compromise', 'A message from a real or faked boss or supplier asking for a payment or bank change', 'Call back rule using a number already on file, two person approval'],
    ['Smishing and vishing', 'Text messages or phone calls pretending to be the bank or IT support', 'Never act on inbound calls, call back on known numbers'],
    ['Quishing', 'A QR code in an email or on a poster leading to a fake sign in page', 'Treat QR codes like links, scan them with a link checker'],
    ['Callback phishing', 'An email with a phone number for a fake subscription renewal', 'Training, and checking the number on the company’s real site'],
    ['Fake pages in the middle', 'A fake site that passes your real sign in through and copies the session afterwards', 'Phishing resistant MFA such as passkeys, and checking unusual sessions']])}
<h3>Three differences that matter</h3>
<p>It is worth looking for three questions in the table instead of learning eight names by heart.</p>
<p>How many people receive it? The false parcel message goes to a hundred thousand people. It contains your address but not your name, and a filter recognises it because it has seen it a hundred thousand times. The letter to the head of accounts exists precisely once. No filter has ever seen it.</p>
<p>By which way does it come? Half of the lines are not about email at all. A text message, a telephone call, a square code on a poster in the car park. If you spend all the money on the mail filter, then you have built a wonderful front door beside an open garage.</p>
<p>And what do they want to have? A password, a click, or money. If they want a password, then a second factor that cannot be passed on helps. If they want money, then it does not help at all, since the person who makes the transfer is logged in quite correctly.</p>
<h3>The page in the middle</h3>
<p>The last line in the table needs a moment. Imagine that somebody sets up a counter in front of the bank that looks just like the one inside. You say your password to the woman there. She turns round, goes to the real counter and says it there. The real bank sends you a code. You tell her the code, she carries it inside as well. You are logged in, everything looks normal, and she keeps the wristband that you were given for the day.</p>
<p>This is why a code by text message does not help against this kind. It was typed in correctly by the right person, only at the wrong counter.</p>
{attck([['T1566.001', 'Phishing: spearphishing attachment', 'Mail filter detonation, attachment type rules'],
        ['T1566.002', 'Phishing: spearphishing link', 'Link rewriting and checking at click time, reporting'],
        ['T1566.004', 'Phishing: spearphishing voice', 'Call back rule, help desk identity checks']])}
''', kw=['spear phishing', 'whaling', 'BEC', 'smishing', 'vishing', 'quishing', 'QR code', 'callback phishing', 'adversary in the middle', 'T1566'])

K.lesson('auth', 'SPF, DKIM and DMARC: proving where email came from', f'''
<h3>Who may fetch the child from school</h3>
<p>At a primary school there is a rule for the afternoon. For each child the parents have written down who may fetch it. That is the list. In addition each family has agreed on a word that only they know. That is the sign. And then there is an instruction to the teacher about what to do if somebody is standing at the gate who is not on the list and does not know the word. Write it down and let the child go anyway, ask the head, or do not hand it over.</p>
<p>Email has the same three things. SPF is the list of the servers that may send in the name of a domain. DKIM is the sign, a signature which only the real sender can make. And DMARC is the instruction to the teacher.</p>
<p>You already know the first two from the chapter on DNS and mail. Here we are interested in what somebody sees who has to judge a suspicious email.</p>
{show('Records for a company domain and a parked domain', DNSREC, {0: 'Only the mail host listed here may send for ourco.example. -all means everything else fails.', 1: 'The public half of the DKIM key. The private half stays on the mail server.', 2: 'Refuse mail that fails, and send daily summary reports to this mailbox.', 3: 'A domain that never sends email says so, so nobody can pretend to send from it.', 4: 'Parked domains should have p=reject too.'}, 'text')}
<h3>Reading the five lines</h3>
<p>Line 0 is the list, and <code>-all</code> at the end means, &ldquo;Nobody else.&rdquo; Line 1 is the public half of the sign, with which everybody can check the signature. In line 2 there is the instruction, <code>p=reject</code>, do not hand over.</p>
<p>Lines 3 and 4 belong to a domain from which nobody ever sends anything. Many companies own such ones, bought so that nobody else gets them. They need the strictest instructions of all: the list is empty, and anything that comes is false. If one forgets this, then precisely these are used, since they really do belong to the company.</p>
{run('headers')}
<h3>Four emails</h3>
<p>The first one, from the bank, is genuine. The second, <code>payroll@ourco.example</code>, has failed. Somebody has written the address on it without being allowed to.</p>
<p>The third is the interesting one. <code>payroll@0urco.example</code>, authenticated! With a zero instead of the letter O. Somebody bought this domain, set up a list and a signature, and everything is in perfect order. The program says honestly what it has found out: this email really does come from 0urco. Whether 0urco is the one that you mean is something it cannot know.</p>
<p>So these checks answer the question, &ldquo;Is it really from the person who is written on it?&rdquo; They do not answer, &ldquo;Is this person honest?&rdquo; A swindler with a genuine identity card is a swindler with a genuine identity card.</p>
{note('These checks prove that the sender owns the domain in the From line. They do not prove the sender is honest. A criminal can buy 0urco.example and pass all three for that domain. That is why lookalike checks and people still matter.', 'warn')}
{deep('Moving safely to p=reject', '<p>Start with <code>p=none</code> and read the aggregate reports for a few weeks. They list every server sending as your domain, including forgotten ones such as a marketing tool or a ticket system. Add each real sender to SPF or set up DKIM for it. Then move to <code>p=quarantine</code>, watch again, and finally to <code>p=reject</code>. Remember SPF allows at most 10 DNS lookups, so long include lists can break it.</p>')}
<h3>Why so many stop at the first step</h3>
<p><code>p=none</code> is meant to be a beginning. One switches it on and reads the reports for a few weeks. In them there are always surprises. The newsletter goes through a service that nobody had thought of. The machine for the pay slips sends by itself. If one switched over to <code>reject</code> straight away, then the pay slips would be gone.</p>
<p>So people wait until everything is clear. And then somebody changes jobs, and after three years it still says <code>none</code>. The teacher has been writing down for three years who took the child away without permission, very conscientiously. Put a date in the calendar on the same day on which you switch it on.</p>
''', kw=['SPF', 'DKIM', 'DMARC', 'RFC 7208', 'RFC 6376', 'RFC 7489', 'alignment', 'p=none', 'p=quarantine', 'p=reject', 'aggregate reports', 'Authentication-Results', 'Google Yahoo 2024', 'parked domains'])

K.lesson('lookalike', 'Lookalike domains and handling links safely', f'''
<h3>Shoes with four stripes</h3>
<p>At the market there are trainers for a quarter of the price. The name on them has six letters, and five of them are the right ones. From three metres away everything is fine. One only notices at home.</p>
<p>If a company protects its own name properly, then those who want to use it move one letter to the side. And here nothing stops them, for anybody may buy a name that does not belong to anybody yet.</p>
{run('lookalike')}
<h3>What the eye corrects by itself</h3>
<p><code>0urco</code> with a zero. <code>supp1ier</code> with a one instead of the L. <code>bamk</code> with an M. When you were reading, you probably put it right without noticing. This is a talent, without it we could not read quickly, and it is exactly what is being used here.</p>
<p>A program does not have this talent, and that is an advantage. It turns zeros into O and ones into L and then compares. Or it counts how many letters one would have to change in order to get from one word to the other. With <code>bamk</code> it is one. <code>weather.example</code> is far away from everything, so it is left in peace.</p>
<p>Run this list for your company&rsquo;s name and for those of your five most important suppliers. New registrations are public. Often one sees the false name two weeks before the first email comes from it.</p>
{run('defang')}
<h3>Unloading a link</h3>
<p>If analysts tell each other about a bad address, then they write it in such a way that nobody can click on it by mistake. <code>https</code> becomes <code>hxxps</code>, and dots are put in square brackets. It looks childish. But it has often happened that somebody opened the very page that they were warning about, because their chat program helpfully turned it into a link.</p>
{steps('Checking a suspicious link safely', ['Do not click it on your normal computer.',
       'Hover or copy it, and read the real domain carefully from right to left.',
       'Look it up in your mail filter, URL reputation service or a sandbox your team has approved.',
       'Share it only in defanged form.',
       'Add confirmed fake domains to your block list and to the case notes.'])}
<h3>From right to left</h3>
<p>The second point in the list contains a trick for life. Take <code>login.ourco.example.secure-check.example</code>. If you read from left to right, then you see your company. If you read from the end, then you see <code>secure-check.example</code>, and that is the owner. Everything in front of it was put there by the owner to please you. It is like a letterhead, &ldquo;Office of the Mayor, c/o Miller, garage 14&rdquo;. What counts is the garage.</p>
''', kw=['lookalike domains', 'typosquatting', 'homoglyphs', 'certificate transparency', 'external banner', 'defang', 'hxxp', 'link check', 'sandbox', 'block list'])

K.lesson('respond', 'The phishing playbook: from one report to a clean mailbox', f'''
<h3>The potato salad at the summer party</h3>
<p>On the Monday after the summer party somebody calls and says that they have a stomach ache, and that the potato salad tasted strange. What do you do?</p>
<p>You do not wait to see whether a second person calls. You throw away the rest that is still in the refrigerator. You find out who was there. You ask everyone, did you have some of it? Those who did not are glad. Those who tried a little should keep an eye on themselves. Those who had two platefuls should see a doctor today. And you thank the one who called, for without them you would still be offering the salad to the caretaker.</p>
{run('scope')}
<h3>Three groups</h3>
<p>In the output there are precisely these three. Asha, Dev and Eli received the email and did not click. They get a thank you. Ben, Chen and Fay clicked, so somebody looks at their computers. And Chen also typed something in. This is the one with the two platefuls.</p>
<p>For Chen it is not enough to change the password. Think of the woman at the false counter, she has kept the wristband. As long as this session runs, she is still inside even with the new password. So first throw out all the open sessions, and then the new password. After that look at whether she has added her own telephone as a second factor in the meantime. And then look at the mailbox rules.</p>
{run('rules')}
<h3>The rule with the name &ldquo;.&rdquo;</h3>
<p>Dev has a rule called &ldquo;Boss mail&rdquo;, Asha has one for newsletters. Chen has two that they never created. One is called simply <code>.</code> and sends copies to an address outside. The other one is called <code>x</code> and moves certain messages to a folder which nobody ever opens.</p>
<p>Why does somebody hide emails? So that Chen does not notice when a colleague asks, &ldquo;Did you really want to change the account number for the invoice?&rdquo; The answer is written by somebody else, and Chen never gets to see the question. Whoever finds such a rule has not found a leftover. They have found out what it was all about.</p>
<p>A name that consists of a single character is noticed in a list by hardly anyone, and that is why it was chosen. For a program it is the easiest thing in the world to look for.</p>
{attck([['T1114.003', 'Email collection: email forwarding rule', 'Alert on new rules forwarding outside the company'],
        ['T1564.008', 'Hide artefacts: email hiding rules', 'Alert on rules moving mail to RSS, Archive or Deleted folders'],
        ['T1078', 'Valid accounts', 'Sign in alerts for new countries or devices, session revocation']])}
''', kw=['phishing playbook', 'scope', 'purge', 'search and delete', 'proxy logs', 'DNS logs', 'password reset', 'revoke sessions', 'MFA methods', 'inbox rules', 'forwarding', 'T1114.003', 'T1564.008'])

K.lesson('people', 'People as the last layer: reporting, MFA and payment rules', f'''
<h3>The vase</h3>
<p>A child has broken a vase. In one family there is shouting. In the other one somebody says, &ldquo;Good that you told me, mind the splinters.&rdquo; Three weeks later the child in each of the two families leaves the tap in the bathroom running. In which one will the parents hear about it before the ceiling is wet?</p>
<p>In a company this is the difference between 30 seconds and three weeks. If somebody has clicked and immediately calls, then hardly anything has happened. If they are ashamed and hope that nobody notices, then somebody else has three weeks.</p>
<p>This is why one should be careful with a certain kind of training. If the company sends its own false emails and publishes a list of those who clicked, then everybody learns something from it, namely to keep quiet. Count something else instead. How many people reported it, and after how many minutes did the first one do so? A single report after two minutes protects the other 900.</p>
{versus('Which second factor stops a fake page', ['', 'App codes and SMS', 'Passkeys and security keys'], [
    ['Can a person type it into a fake page', 'Yes', 'No, it only works on the real site'],
    ['Can a fake page in the middle reuse it', 'Yes, it passes the code on at once', 'No, it is tied to the real site’s address'],
    ['CISA view', 'Better than a password alone', 'Phishing resistant, recommended']], 'Roll out passkeys first for admins, finance and executives.')}
<h3>A key that can read the address</h3>
<p>The right-hand column looks like magic, and the idea is simple. An ordinary code is a word that you can say to anybody. A passkey is an answer that your device gives, and it only gives it if the address in the browser is precisely the right one. <code>0urco</code> is not <code>ourco</code>. The device does not correct any letters by itself. It does not know this address and stays silent, even if you beg it to help.</p>
<p>So the person may be fooled completely, on a Friday at five, tired and in a hurry, and still nothing happens. This is the best kind of protection, one that does not depend on somebody being attentive.</p>
{steps('A healthy reporting culture', ['Put one clear Report button in every mail client.',
       'Thank every reporter quickly, even for false alarms.',
       'Share real examples, with personal details removed, in short monthly updates.',
       'Measure how many people report, not only how many click.',
       'Never punish someone for being caught. Punishment stops reporting.'])}
<h3>The one rule about money</h3>
<p>For invoices there is one rule which is so simple that nobody believes in it. If somebody writes that the account number has changed, then you call. And not the number in the email, but the one that has been in your files for years. Always, for everybody, also if it was the boss, also if it is urgent, and especially if it says, &ldquo;Please do not call, I am in a meeting.&rdquo;</p>
<p>The rule has to be known to everybody. Then the person who calls does not have to apologise for being mistrustful. &ldquo;You know our rule.&rdquo; The real supplier is pleased about it.</p>
''', kw=['report button', 'security awareness', 'training', 'phishing simulation', 'phishing resistant MFA', 'passkeys', 'FIDO2', 'security keys', 'CISA', 'call back rule', 'payment verification'])

K.lesson('setup', 'Setting it up: email defences you can practise with', f'''
<h3>Looking at your own post</h3>
{setup('Practise email defence safely', [
    ['Read headers', 'In Gmail use Show original, in Outlook view message source, in Thunderbird View Source. Find Authentication-Results in your own real mail.'],
    ['Check records', 'Look up SPF and DMARC for domains you use with <code>nslookup -type=txt _dmarc.example.com</code> or <code>dig txt _dmarc.example.com</code>.'],
    ['Your own domain', 'If you own a small domain, publish SPF, DKIM through your mail provider and DMARC with p=none, then read the reports.'],
    ['Report parsing', 'Run the open source parsedmarc tool in your lab to turn DMARC XML reports into readable tables.'],
    ['Case tracking', 'Log each practice report as a case in TheHive or a simple ticket list, with defanged indicators.'],
    ['Simulations', 'Phishing simulations at work need written approval from leadership and HR, and must never collect real passwords.']])}
<p>You do not need a laboratory for the first two points, only your own mailbox. Open an email from your bank and have the original text shown. You will see a wall of lines which you normally never get to see. Look for the word <code>Authentication-Results</code>. Behind it there are three small words, and now you can read them.</p>
{lab('Open five emails in your own inbox, including one newsletter and one from a friend. For each, write down the spf, dkim and dmarc results and the domain they passed for. Then look up the DMARC policy of three well known domains and note which use reject.')}
<h3>A warning about practising on others</h3>
<p>Do not send any &ldquo;harmless&rdquo; false emails to your friends or colleagues in order to test them. Without written permission this is not an exercise. It is the thing itself. In companies such a test is only allowed if management and the staff office have agreed, and it never stores real passwords.</p>
''', kw=['setup', 'Show original', 'message source', 'nslookup', 'dig', 'parsedmarc', 'TheHive', 'phishing simulation', 'lab'])

K.lesson('teams', 'Red, Blue and Purple against phishing', f'''
<h3>Three messages on a Wednesday</h3>
{teams('With written approval, runs phishing simulations and awareness tests that never collect real passwords, to measure how people and filters respond.',
       'Runs the mail filters and DMARC, handles every report, purges and blocks, resets accounts and hunts for inbox rules and strange sign ins.',
       'Sends agreed test messages through each layer together, checks which layer caught them and how fast the SOC responded, and tunes filters and playbooks.')}
<p>In a good joint exercise Red sends three harmless test messages to a test mailbox and says so beforehand. One uses the company&rsquo;s own address. One a lookalike. One comes from a perfectly normal mailbox with a request for a bank change.</p>
<p>Then everybody watches the way that they take. The first is refused, good. The second arrives, without a warning. In the list of lookalike names the domain had been there for nine days, and nobody had been told. The third arrives as well, that was to be expected, and lands with a colleague in accounts, who picks up the telephone. It was the only one of the three that was stopped by a human being, and she got a box of chocolates in front of everybody.</p>
{detect('Signs of a phishing compromise', [
    ['New inbox rule forwarding outside', 'Mailbox audit log', 'Remove rule, reset account, review what was forwarded'],
    ['Sign in from a new country right after a click', 'Identity provider sign in logs', 'Revoke sessions, reset password'],
    ['Many people received the same link', 'Mail trace or search', 'Purge from all inboxes, block the domain'],
    ['Request to change supplier bank details', 'Finance process', 'Call back on the known number before any change'],
    ['New MFA method added unexpectedly', 'Identity audit log', 'Remove it, confirm with the user by phone']])}
''', kw=['red team', 'blue team', 'purple team', 'phishing simulation', 'detection'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Spot urgency, odd senders and strange links. Report, do not delete.</p>',
    '<p>Read Authentication-Results, explain SPF, DKIM and DMARC, defang links.</p>',
    '<p>Scope and purge campaigns, revoke sessions, find malicious inbox rules, run DMARC to reject.</p>',
    '<p>Email security architecture, phishing resistant MFA rollout, BEC controls, reporting culture metrics.</p>')}
{grow('Explain SPF, DKIM and DMARC.', 'Handle a reported phishing email end to end.', 'Design an organisation’s email defence.')}
<h3>How many get through</h3>
<p>Every month 20,000 false emails reach a company of 1,000 people. The filter stops 98 out of 100. That sounds excellent.</p>
<p>20,000 times 0.02 is 400 that arrive all the same. Of those, let us say, three in a hundred are clicked on, so 12. And of the people who click, half type something in, that is 6. Six passwords a month, 72 a year, with a filter that stops 98 percent.</p>
{f"Arriving: {20000*0.02:.0f}. Clicked: {20000*0.02*0.03:.0f}. Passwords typed in: {20000*0.02*0.03*0.5:.0f} a month"}
<p>Now you can compare what is worth how much. A better filter with 99 percent halves everything, then it is three passwords. Passkeys for everybody make it zero usable ones, even with the old filter. And the first person who reports one within two minutes makes it possible to take the remaining 399 out of the mailboxes again before most people have come back from lunch.</p>
<h3>A second example: the rose farm at Lake Naivasha</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At Lake Naivasha in Kenya roses grow in long greenhouses, and in the evening they fly to Amsterdam. Wanjiru Kamau does the accounts for a farm with 140 employees. A few weeks before Valentine&rsquo;s Day it is as busy there as in a beehive before the summer. Boxes, labels, freight papers, and in between, 60 emails an hour.</p>
<p>One Thursday their supplier of packaging wrote. It was the right name and the right address. The email was the answer to an old one, below it there stood the entire conversation about the boxes from December. &ldquo;By the way,&rdquo; it said, &ldquo;our bank has changed our account. Please use the new number for the current invoice. We urgently need the payment today, otherwise I cannot guarantee the boxes for next week.&rdquo;</p>
<p>&ldquo;No boxes means no Valentine&rsquo;s Day,&rdquo; says Wanjiru. The invoice was genuine, the amount was right, 18,400 dollars. She already had the transfer open on her screen.</p>
<p>On the edge of her monitor there is a yellow slip with a telephone number on it and the words &ldquo;New number? Old number!&rdquo; She had put it there herself a year before, after a training session at which there had been good samosas. She was annoyed by it. She had no time. She called all the same, the number from the folder and not the one from the email.</p>
<p>Mr Otieno at the packaging company picked up while chewing. No, he said, nothing had changed. And then after a pause, &ldquo;Which email?&rdquo; He had not written one. Somebody had been in his mailbox for eleven days, and had read along until a large invoice came. A rule moved every answer from Wanjiru to a folder called &ldquo;RSS&rdquo;. Mr Otieno did not know that he had such a folder.</p>
<p>Wanjiru then called three other farms which also buy their boxes there. One had paid the evening before. Because it was only fourteen hours earlier, the bank was able to stop most of it.</p>
<p>Today there is the same slip on every desk in the office, and Wanjiru no longer laughs about it. When somebody new begins, then in the first week she sends them an email herself, with a new account number. It says at the bottom that it is an exercise, in small letters. Whoever calls her gets samosas. Whoever does not call gets samosas too, and a conversation. &ldquo;I nearly did it as well,&rdquo; she tells them. &ldquo;I had the finger on the key.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I recognise false emails by the spelling mistakes.&rdquo; That used to work. Today a machine writes every one of them without any mistake, in any language, in the tone of your boss if it has read three of their emails. So do not look at how it is written. Look at what it wants. If something is supposed to be urgent, secret and unusual at the same time, then stop, however beautiful the sentences are.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Open your mailbox and look for the last message that made you click quickly. Perhaps it was quite genuine. What was in it? &ldquo;Only today&rdquo;, &ldquo;your account&rdquo;, &ldquo;last reminder&rdquo;? Write down the three words. These are your words, with these one could get you too. Everybody has some.</p>
<p>Then talk to somebody older in your family on the telephone, and agree on a word. If somebody ever calls in tears and needs money, then ask for this word. It takes two minutes. It is the same idea as the passkey, and one can explain it over a piece of cake.</p>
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
