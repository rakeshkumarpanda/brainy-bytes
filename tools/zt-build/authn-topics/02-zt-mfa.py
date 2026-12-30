# Authentication 1.2: MFA and one time codes. Checked against NIST SP 800-63B-4 (July 2025: authenticator assurance
# levels AAL1, AAL2, AAL3, a phishing resistant option must be offered at AAL2 and is required at AAL3, SMS and voice
# codes are restricted), RFC 4226 (HOTP, Dec 2005), RFC 6238 (TOTP, May 2011, test vectors in Appendix B), Microsoft's
# number matching for Authenticator push (enforced from 8 May 2023), CISA's fact sheet on phishing resistant MFA
# (Oct 2022) and public reporting on the Uber breach (September 2022, repeated push prompts). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, controls, detect, case

chapter('zt-mfa')
K = Kit()

K.code('factors', r'''
# Count factor TYPES, not factors: two passwords are still one type
KIND = {"password": "know", "PIN": "know", "security question": "know",
        "phone app code": "have", "security key": "have", "SMS code": "have",
        "fingerprint": "are", "face": "are"}

def is_mfa(used):
    kinds = {KIND[f] for f in used}
    return len(kinds) >= 2, sorted(kinds)

for used in [["password"], ["password", "PIN"], ["password", "phone app code"], ["security key", "fingerprint"]]:
    ok, kinds = is_mfa(used)
    print(f"{' + '.join(used):28} kinds={kinds} -> {'MFA' if ok else 'not MFA'}")
''')

K.lesson('what', 'Something you know, have or are', f'''
<h3>Two keys for one safe</h3>
<p>In the vault of a bank there are safe deposit boxes with two locks. The customer has one key, and the bank has the other. With one alone nothing opens. A thief who steals the key of the customer stands in front of a closed box.</p>
<p>Multi factor authentication transfers this idea to the login. One proof is not enough, there must be at least two. And they must be of different kinds, otherwise it does not help much. If both keys hung on the same ring, the thief would steal both at the same time.</p>
<p>There are three kinds. Something you know: a password, a PIN, the answer to a question. Something you have: your phone, a bank card, a small security key for the USB port. Something you are: your fingerprint, your face.</p>
{wwh('MFA asks for proof from at least two different factor kinds: know, have, are.',
     'A stolen password alone stops being enough. Microsoft has reported that MFA blocks well over 99 percent of automated account attacks.',
     'After the password, the user also shows a phone code, a push approval, a security key or a passkey, often unlocked with a fingerprint or face.')}
{scene('the cash machine', '<p>To take money out you need your card (have) and your PIN (know). If someone sees your PIN, they still need the card. If someone steals the card, they still need the PIN. Two kinds of proof protect you much better than one.</p>')}
<h3>Why the kinds must be different</h3>
<p>Each kind is lost in a different way. What you know can be told, guessed or read over your shoulder. What you have can be stolen, but then the thief has to come to where you are. What you are can hardly be stolen, but it also cannot be changed. If somebody has a copy of your fingerprint, you cannot get a new finger.</p>
<p>If you combine two different kinds, the attacker needs two completely different abilities. The person in another country who bought your password on the internet does not have your phone. The pickpocket in the bus who has your phone does not know your password. It rarely happens that both are the same person.</p>
{run('factors')}
<p>Look at the second line. A password and a PIN are two proofs, but both are of the kind &ldquo;know&rdquo;. The program says: not MFA. A page that asks for a password and then for your mother&rsquo;s maiden name does not have two factors. It has one, twice. In the last line a security key and a fingerprint are combined, have and are. There is no password in it at all, and it is real MFA.</p>
<h3>A second lock changes the calculation</h3>
<p>Why does this help so much? Think of the attacks from the previous chapter. Stuffing and spraying live from quantity. A program tries a million doors, and one in a thousand opens. If a second lock is on the door, the program stops at every single one, even at those for which the password was right. The attacker would now have to deal with each person individually. For most people this is not worth the effort.</p>
<p>Because of this Microsoft has reported again and again that more than 99 percent of automated attacks on accounts fail because of a second factor. Notice the word automated. Against somebody who really means you personally, the figure is less good, and then it depends on which second factor you have.</p>
''', kw=['MFA', 'multi factor authentication', '2FA', 'something you know', 'something you have', 'something you are', 'factor types'])

K.lesson('kinds', 'The MFA methods, from weakest to strongest', f'''
<h3>Not every second lock is worth the same</h3>
<p>At a bicycle shop there is a thin cable for 200 rupees and a heavy chain for 5,000. Both are &ldquo;a lock&rdquo;. One stops a person passing by, the other also stops somebody with tools. It is the same with second factors.</p>
{viz('ztmfa')}
<p>In the animation the attacker already knows the password and tries four tricks, first against a code by text message. The stolen password alone is not enough, good. With the second trick, the SIM swap, the attacker gets through. They call the phone company, claim to be you and say they have lost their phone and need a new SIM card. If the employee believes it, your number moves to the attacker&rsquo;s phone, and from then on your codes arrive there.</p>
<p>The third trick, bombarding with prompts, does not work with codes. The fourth one does: a fake page asks for the password and then for the code. You type in both, and the page passes both on to the real one within seconds. The result is 2 of 4.</p>
<p>Choose the other methods one after another and note the results. You will see a clear line. With everything that you have to type in or tap on, the fake page gets through. Only with the passkey do all four fail.</p>
{table(['Method', 'Factor kind', 'Main weakness', 'Phishing resistant?'], [
    ['SMS or voice code', 'Have (phone number)', 'SIM swap, interception, fake pages', 'No'],
    ['Email code or link', 'Have (mailbox)', 'Mailbox takeover, fake pages', 'No'],
    ['Authenticator app code (TOTP)', 'Have (app secret)', 'Can be typed into a fake page', 'No'],
    ['Push approval', 'Have (phone)', 'Prompt bombing, fake pages', 'No, better with number matching'],
    ['Passkey (synced or device bound)', 'Have plus are or know', 'Account recovery paths', 'Yes'],
    ['Security key (FIDO2) or smart card (PIV)', 'Have plus know', 'Losing the key', 'Yes']])}
<h3>Why does the fake page always win</h3>
<p>Let us stay with this for a moment, for it is the key to the next two chapters. What do a text message, a code from an app and a tap on &ldquo;Approve&rdquo; have in common? A person decides whether they are on the right page. The method itself does not know where the code is typed in. A code 492 118 is just as valid when it goes by way of a fraudster.</p>
<p>And people make mistakes with this decision, all people, including experts. The page looks right, there is a lock in the address bar, it is Monday morning and there are three other things to do. An attack that depends on somebody not looking properly for once will always succeed at some point if you try it often enough.</p>
<p>A method is called resistant to phishing if this decision is not left to the person. The browser itself checks the name of the page. How this works is shown in the chapter on WebAuthn.</p>
''', kw=['SMS', 'SIM swap', 'TOTP app', 'push notification', 'prompt bombing', 'MFA fatigue', 'phishing resistant MFA', 'security key', 'FIDO2', 'PIV'])

K.lesson('totp', 'How a six digit code works', f'''
<h3>Two clocks with the same secret</h3>
<p>Two spies have agreed on a book. Every day the password is the first word on the page with the number of the day. On the 17th it is the word on page 17. Both have the same book and the same calendar, and so they always know the same word without ever having to speak to each other.</p>
<p>This is precisely how the app with the six digits works. The book is a secret number that the server and your phone share. It is transferred once, when you scan the square picture, the QR code. The calendar is the clock. But the page changes every 30 seconds and not every day.</p>
{fx('TOTP', 'code = Truncate(HMAC(secret, floor(unix time / 30))) mod 10<sup>digits</sup>', 'The time step is 30 seconds by default and the code is usually 6 digits. Truncate picks 4 bytes from the HMAC using its last 4 bits as the position.', key=True)}
<p>Let us follow the calculation. The time is expressed in seconds since the first of January 1970. If you divide by 30 and leave out the rest, you get a number that is the same for 30 seconds. Then it jumps by one. This number is the message. It is sealed with the shared secret, with an HMAC, as you know it from the chapter on cryptography. The result has 20 bytes, much too long for typing in. So one takes four bytes from it, turns them into a number and keeps only the last six digits.</p>
<p>Which four bytes are taken is decided by the last half byte of the result. It says a number between 0 and 15, and that is where one begins to read. This has been fixed so that every app in the world does it in the same way.</p>
{poly('totp', 'TOTP from RFC 6238, checked against its test vectors', py=r"""
import hmac, hashlib, struct

def totp(secret, unix_time, digits=8, step=30):
    counter = struct.pack(">Q", unix_time // step)          # 8 byte big endian counter
    mac = hmac.new(secret, counter, hashlib.sha1).digest()
    offset = mac[-1] & 0x0F                                  # dynamic truncation
    number = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10 ** digits).zfill(digits)

secret = b"12345678901234567890"                            # the RFC 6238 test secret
for t in [59, 1111111109, 1234567890, 2000000000]:
    print(t, totp(secret, t))
print("6 digit code at 59:", totp(secret, 59, digits=6))
""", js=r"""
async function totp(secret, unixTime, digits = 8, step = 30) {
  const counter = new Uint8Array(8);
  let c = Math.floor(unixTime / step);
  for (let i = 7; i >= 0; i--) { counter[i] = c % 256; c = Math.floor(c / 256); }
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-1" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, counter));
  const offset = mac[mac.length - 1] & 0x0f;
  const number = ((mac[offset] & 0x7f) * 2 ** 24) + (mac[offset + 1] << 16) + (mac[offset + 2] << 8) + mac[offset + 3];
  return String(number % 10 ** digits).padStart(digits, "0");
}

async function main() {
  const secret = "12345678901234567890";
  for (const t of [59, 1111111109, 1234567890, 2000000000]) console.log(t, await totp(secret, t));
  console.log("6 digit code at 59:", await totp(secret, 59, 6));
}
main();
""", ts=r"""
async function totp(secret: string, unixTime: number, digits = 8, step = 30): Promise<string> {
  const counter = new Uint8Array(8);
  let c = Math.floor(unixTime / step);
  for (let i = 7; i >= 0; i--) { counter[i] = c % 256; c = Math.floor(c / 256); }
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-1" }, false, ["sign"]);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", key, counter));
  const offset = mac[mac.length - 1] & 0x0f;
  const number = ((mac[offset] & 0x7f) * 2 ** 24) + (mac[offset + 1] << 16) + (mac[offset + 2] << 8) + mac[offset + 3];
  return String(number % 10 ** digits).padStart(digits, "0");
}

async function main(): Promise<void> {
  const secret = "12345678901234567890";
  for (const t of [59, 1111111109, 1234567890, 2000000000]) console.log(t, await totp(secret, t));
  console.log("6 digit code at 59:", await totp(secret, 59, 6));
}
main();
""", notes={2: 'RFC 6238 Appendix B lists 94287082, 07081804, 89005924 and 69279037 for these four times with SHA-1 and 8 digits. The output matches them exactly.'})}
<p>The program calculates four codes whose results are printed in the official standard. At second 59 it is 94287082. If you write such a program yourself, these test values are your best friends. If one of them is wrong, something about the order of the bytes is wrong. In the last line the same time with six digits gives 287082, exactly the last six digits of the long number.</p>
<h3>What you can see from this</h3>
<p>Three things follow from the way it works. First, the app does not need an internet connection. It only needs the clock and the secret. So it also works in an aeroplane. Second, if the clock of the phone is wrong, the codes are wrong. If a user writes that &ldquo;all codes are suddenly invalid&rdquo;, ask about the clock first.</p>
{note('A TOTP code is valid for about 30 seconds, and servers usually also accept one step before and after to allow for clock drift. A code typed into a fake page can be used by the attacker inside that window.', 'warn')}
<p>Third, the server knows the secret too. It has to, because otherwise it could not calculate the code. So if somebody steals the server&rsquo;s list of secrets, they can calculate the codes of all users. This is different from the passkey, where the server has nothing worth stealing. The list of these secrets must therefore be encrypted and well guarded.</p>
<p>One more thing is easily forgotten when building it: each code may only be accepted once. If somebody looks over your shoulder and types the code in ten seconds later, it must no longer work.</p>
''', kw=['TOTP', 'HOTP', 'RFC 6238', 'RFC 4226', 'time step', '30 seconds', 'dynamic truncation', 'shared secret', 'authenticator app'])

K.lesson('fatigue', 'Push fatigue and number matching', f'''
<h3>The child in the back seat</h3>
<p>&ldquo;Are we there yet?&rdquo; &ldquo;No.&rdquo; &ldquo;Are we there yet?&rdquo; &ldquo;No.&rdquo; After the thirtieth time most parents say yes, only so that it stops.</p>
<p>Push approvals are convenient. Your phone shows &ldquo;Do you want to log in?&rdquo;, and you tap on &ldquo;Yes&rdquo;. There is nothing to type. Exactly this convenience was turned into an attack. The attacker has the password and starts a login. Your phone rings. You tap on &ldquo;No&rdquo;. They try again. And again. At two in the morning, at ten past two, at quarter past two. Sooner or later you tap on &ldquo;Yes&rdquo;, because you want to sleep, because you believe it is an error, or simply by mistake.</p>
<p>This is called MFA fatigue or prompt bombing.</p>
{case('Uber', 'September 2022',
      '<p>An attacker who had bought a contractor’s stolen password sent repeated push prompts to the contractor’s phone, then messaged them on WhatsApp pretending to be Uber IT and said the prompts would stop if they accepted one. The contractor accepted, and the attacker got into Uber’s internal systems.</p>',
      'Push without number matching can be worn down. Use number matching, limit prompts, alert on bursts of denied prompts, and move staff to phishing resistant MFA.')}
<p>At Uber a second trick was added. After the many requests a friendly message arrived: &ldquo;This is the IT department. We have a problem. If you accept once, it will stop.&rdquo; This is well thought out. First the person is given a problem, and then somebody offers a solution. The attacker did not need any technical skill for this.</p>
<h3>A number between two screens</h3>
<p>The remedy is astonishingly simple. The login page shows a number, such as 47. The phone does not ask &ldquo;Yes or no?&rdquo; but &ldquo;Which number do you see?&rdquo;. If you have not started a login, you do not see any number. You cannot approve by mistake any more, and not half asleep either. This is called number matching. Microsoft made it compulsory for its app on 8 May 2023.</p>
<p>In addition the app should show from where the login is coming. &ldquo;Login from Lagos, Windows&rdquo; makes people think who are sitting in Pune with a Mac. And after three refusals no fourth request may come.</p>
<p>Be aware of the limit, though. Number matching helps against getting tired. It does not help against a fake page, since that page can simply show you the number that it has just received from the real one. So it is a good improvement, and not the destination.</p>
<h3>Every &ldquo;No&rdquo; is a message</h3>
{detect([
    ['Many push prompts denied in a short time', 'IdP MFA logs', 'Treat as an attack: reset the password, contact the user by a known channel'],
    ['MFA approved after several denials', 'IdP MFA logs', 'High risk: revoke sessions, investigate the device'],
    ['A new MFA method added right after sign in', 'IdP audit log', 'Confirm with the user. Attackers add their own phone'],
    ['MFA from a country the user never visits', 'Sign in logs', 'Step up or block, check impossible travel']])}
<p>When somebody taps on &ldquo;No&rdquo;, they have told you something important: &ldquo;Somebody has my password.&rdquo; Many systems throw this information away. It should be the other way round. Two refusals in a row are an alarm, the password is changed, and somebody calls the person. And give people a third button in addition to &ldquo;Yes&rdquo; and &ldquo;No&rdquo;: &ldquo;That was not me.&rdquo;</p>
<p>The third line of the table is worth remembering too. If an attacker gets in once, the first thing they do is add their own phone as an additional factor. Then they can come back at any time, even after the password has been changed. So whoever adds a new factor must prove once more who they are, and all other channels receive a notification.</p>
''', kw=['MFA fatigue', 'prompt bombing', 'push bombing', 'number matching', 'Uber 2022', 'help desk impersonation'])

K.lesson('aal', 'Assurance levels: AAL1, AAL2 and AAL3', f'''
<h3>How strong is strong enough</h3>
<p>For the library you need a card. For the airport you need a passport. For the vault of the central bank more is needed. Nobody would demand the same everywhere. NIST has therefore defined three levels for the strength of a login. They are called AAL, authenticator assurance level.</p>
<p>Level 1 is satisfied with one proof, such as a password alone. This is all right where little can happen, for example in a forum about recipes.</p>
<p>Level 2 demands two proofs. In addition the page must at least offer a method that is resistant to phishing. For everything that contains personal data this is the level at which you should begin.</p>
<p>Level 3 demands a method that is resistant to phishing and whose key is in a piece of hardware from which it cannot be copied. That is a security key or a smart card. A passkey that is synchronised between your devices does not count here, precisely because it can be copied.</p>
{table(['Level', 'What it needs', 'Examples', 'Session limits (SP 800-63B-4)'], [
    ['AAL1', 'One factor', 'Password alone', 'Reauthenticate at least every 30 days'],
    ['AAL2', 'Two factors, phishing resistant option offered', 'Password plus app code, or a synced passkey', 'Should be at most 24 hours, inactivity about 1 hour'],
    ['AAL3', 'Phishing resistant, non exportable hardware key', 'Security key with PIN, PIV smart card', 'At most 12 hours, inactivity about 15 minutes']])}
<p>The last column shows a second side of the matter. The more there is at stake, the sooner you have to prove yourself again. At level 3 the session ends after 12 hours at the latest, and it should end after about a quarter of an hour without activity. If an administrator gets coffee and leaves their screen open, this should not be an invitation.</p>
<h3>An order for the introduction</h3>
<p>If you want to introduce MFA in a company, do not begin with everybody at the same time.</p>
{controls([
    ['Phishing resistant MFA for admins first', 'Protects the accounts that can change everything', 'IdP conditional access'],
    ['Number matching and prompt limits', 'Stops push fatigue', 'Authenticator settings'],
    ['No SMS for high value accounts', 'Avoids SIM swap and interception', 'IdP method policy'],
    ['Strong checks before adding a new method', 'Stops attackers registering their own phone', 'Security info registration policy'],
    ['Alert on MFA anomalies', 'Finds attacks in progress', 'SIEM rules on IdP logs']])}
<p>Begin with the administrators and with the people who can transfer money. Those are perhaps twenty people, and with them you can talk personally. Give them security keys, two each. Then take the IT department, because it will have to help the others later. Then department by department, with a fixed date and somebody on site in the first days.</p>
<p>Expect three objections. &ldquo;I do not want to use my private phone for work.&rdquo; This is a legitimate wish, so have a few security keys ready. &ldquo;I have no phone reception in the warehouse.&rdquo; An app with codes needs no reception. &ldquo;That takes too long.&rdquo; Then show them a passkey, because it is faster than the password that they typed in before.</p>
<p>And do not forget the old entrances. In many companies the new login is wonderful, and next to it there is an old protocol for e-mails that only knows a password. Attackers look for precisely this door. As long as it is open, the new one is only decoration.</p>
{see('cyber-security', 'cy-authn', 'Authentication: passwords, MFA, passkeys and single sign on', 'A shorter overview of the same methods in the Cybersecurity subject.')}
''', kw=['AAL1', 'AAL2', 'AAL3', 'authenticator assurance level', 'NIST SP 800-63B-4', 'session limits', 'admins first'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the first step to the last password</h3>
<p>Switch on the second factor for your own accounts today, first for e-mail, then for the bank. An app is better than a text message, and a passkey is better than both. But a text message is much better than nothing. If somebody tells you that text messages are insecure and so it is better to do without, then they have misunderstood the comparison.</p>
<p>Later you will not only introduce MFA but also measure it. What share of the logins really used a second factor yesterday? Not &ldquo;how many have set it up&rdquo;. The difference between the two numbers is the list of the gaps.</p>
{ladder(
    '<p>Two different kinds of proof. Turn on MFA everywhere.</p>',
    '<p>Know, have, are. SMS against app against push against passkey. How TOTP works.</p>',
    '<p>MFA rollout, number matching, registration policy, AAL mapping, detection rules.</p>',
    '<p>Phishing resistant MFA at scale, AAL3 for privileged roles, passwordless programmes.</p>')}
<p>A wrong belief: with MFA the subject is finished. MFA protects the moment of the login. After it a session begins, and whoever steals it no longer needs any factor at all. There is a separate chapter for this in this part.</p>
{grow('Turn on MFA.', 'Compute a TOTP code.', 'Roll out phishing resistant MFA.')}
''', kw=['beginner', 'expert', 'MFA rollout'])

K.lesson('recap', 'Chapter summary', f'''
<p>MFA demands two proofs of different kinds: something you know, have or are. Codes by text message can be diverted, codes from an app can be passed on by a fake page, and prompts can wear people down. Only methods in which the browser checks the name of the page are resistant to phishing. The six digits are made from a shared secret and the time by means of an HMAC. Number matching ends the approval by mistake. The three levels AAL1 to AAL3 say how strong a login is, and administrators come first.</p>
{recap([
    '<b>MFA</b>: two different kinds: know, have, are. Two passwords are still one kind.',
    '<b>Methods</b>: SMS, email, TOTP, push, passkeys, security keys. Only the last two are phishing resistant.',
    '<b>TOTP</b>: HMAC of the secret and floor(time / 30), truncated to 6 digits (RFC 6238).',
    '<b>Push fatigue</b>: Uber 2022. Fix with number matching (Microsoft from 8 May 2023) and prompt limits.',
    '<b>AAL1, AAL2, AAL3</b>: one factor, two factors with a phishing resistant option offered, non exportable phishing resistant hardware.'],
    'Authentication 2.1: WebAuthn, the standard behind passkeys.')}
{files('Two tasks: count factor kinds and compute a TOTP code.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which pair is real MFA?', ['Password and PIN', 'Password and a code from a phone app', 'Two passwords', 'Username and password'], 1, 'Different kinds.', 'Know plus have.')
K.quiz('e', 'A fingerprint is something you', ['Know', 'Have', 'Are', 'Want'], 2, 'Your body.', 'Biometrics are the are factor.')
K.quiz('e', 'A TOTP code usually changes every', ['5 seconds', '30 seconds', '1 hour', '1 day'], 1, 'Time step.', 'RFC 6238 default step is 30 seconds.')
K.quiz('m', 'SIM swapping attacks which method?', ['Security keys', 'SMS codes', 'Passkeys', 'Smart cards'], 1, 'Phone number.', 'The code goes to the attacker’s SIM.')
K.quiz('m', 'Number matching stops', ['SIM swaps', 'Approving a push you are not looking at', 'Password reuse', 'Clock drift'], 1, 'Prompt bombing.', 'You must type the number shown on the real login page.')
K.quiz('m', 'Which methods are phishing resistant?', ['SMS and email', 'Passkeys and FIDO2 security keys', 'TOTP and push', 'Security questions'], 1, 'Bound to the real site.', 'A fake site gets nothing useful.')
K.quiz('m', 'TOTP needs the phone and server to share', ['A password', 'A secret and a roughly matching clock', 'An internet link at login', 'A certificate'], 1, 'Secret plus time.', 'No network is needed on the phone.')
K.quiz('h', 'AAL3 in SP 800-63B-4 needs', ['Any two factors', 'A phishing resistant authenticator with a non exportable key', 'SMS', 'A long password'], 1, 'Hardware bound.', 'Synced passkeys are not allowed at AAL3.')
K.quiz('h', 'Why alert when a new MFA method is added right after a sign in?', ['It is slow', 'Attackers who get in often add their own phone to keep access', 'It costs money', 'It breaks TOTP'], 1, 'Persistence.', 'Confirm through a known channel.')
K.quiz('h', 'In the Uber 2022 breach, what tipped the contractor into approving?', ['A virus', 'Repeated prompts plus a WhatsApp message pretending to be IT', 'A weak password rule', 'A broken app'], 1, 'Fatigue plus social engineering.', 'Number matching and phishing resistant MFA help.')
K.quiz('x', 'Interview: your company uses SMS codes for everyone. Plan the next 12 months.', ['Keep SMS', 'Move admins and high risk roles to security keys or device bound passkeys first, offer passkeys to all staff, move remaining users to app push with number matching, remove SMS where possible, protect method registration, add MFA anomaly alerts, and track coverage monthly', 'Turn off MFA', 'Use email codes'], 1, 'Phased by risk.', 'Admins first is the common winning order.')

K.calc('e', 'How many kinds of factor are there?', '3', 'Know, have, are.', ['Know.', 'Have and are.', eq('3 kinds')], check=3)
K.calc('e', 'A 6 digit code has how many possible values?', '1000000', '10 to the power 6.', ['10 choices per digit.', '6 digits.', eq('1,000,000 values')], check=10 ** 6)
K.calc('m', 'Unix time is 1,111,111,109. What is the TOTP counter with a 30 second step?', '37037036', 'Divide and drop the remainder.', ['1,111,111,109 / 30 = 37,037,036.97.', 'Floor it.', eq('37,037,036')], check=1111111109 // 30)
K.calc('m', 'A server accepts the current code plus one step before and after. How many codes are valid at once?', '3', 'Count the windows.', ['One before.', 'Now and one after.', eq('3 codes')], check=3)
K.calc('h', 'An attacker guesses 6 digit codes and gets 5 tries before lockout. What is the chance of success, as a percent with 4 decimals, if 3 codes are valid?', '0.0015', 'Valid codes times tries over all codes.', ['3 valid &times; 5 tries = 15.', '15 / 1,000,000 = 0.000015.', eq('0.0015 percent')], check=0.0015, tol=0.00001)
K.calc('h', 'At AAL3 a session may last at most 12 hours. How many times must a user sign in during a 36 hour on call shift (count the first)?', '3', 'Shift over limit.', ['36 / 12 = 3 sessions.', 'Each starts with a sign in.', eq('3 sign ins')], check=3)

K.assign('mfa', 'e', 'Is it MFA?',
         '<p>Write <code>is_mfa(kinds)</code>. kinds is a list of words like "know", "have", "are". Return True if there are at least two different kinds.</p>',
         '''
def is_mfa(kinds):
    # your code here
    pass
''', [('is_mfa(["know", "have"])', True), ('is_mfa(["know", "know"])', False), ('is_mfa([])', False), ('is_mfa(["are", "have", "have"])', True)],
         '''
def is_mfa(kinds):
    return len(set(kinds)) >= 2
''', 'Use a set to remove repeats.', '<p>Counting kinds, not items, is the whole rule.</p>')
K.assign('totp', 'h', 'Compute a TOTP code',
         '<p>Write <code>totp(secret, t, digits)</code> with secret as bytes, using HMAC-SHA1, a 30 second step, an 8 byte big endian counter and dynamic truncation, as in the lesson. Return the code as a string padded with zeros.</p>',
         '''
import hmac, hashlib, struct

def totp(secret, t, digits):
    # your code here
    pass
''', [('totp(b"12345678901234567890", 59, 8)', '94287082'), ('totp(b"12345678901234567890", 1111111109, 8)', '07081804'), ('totp(b"12345678901234567890", 59, 6)', '287082')],
         '''
import hmac, hashlib, struct

def totp(secret, t, digits):
    mac = hmac.new(secret, struct.pack(">Q", t // 30), hashlib.sha1).digest()
    o = mac[-1] & 0x0F
    n = int.from_bytes(mac[o:o + 4], "big") & 0x7FFFFFFF
    return str(n % 10 ** digits).zfill(digits)
''', 'Counter, HMAC, offset from the last byte, 31 bits, modulo.', '<p>Your code now matches RFC 6238 Appendix B.</p>')

K.must('MFA', 'At least two different kinds: something you know, have, are. Two passwords are one kind.')
K.must('Methods by strength', 'SMS and email (SIM swap, fake pages), TOTP app, push (fatigue), then phishing resistant passkeys and FIDO2 or PIV keys.')
K.must('TOTP', 'RFC 6238 on HOTP (RFC 4226): HMAC-SHA1(secret, floor(time / 30)), dynamic truncation, 6 digits. Test value: 94287082 at time 59.')
K.must('Push fatigue', 'Uber Sept 2022: repeated prompts plus fake IT message. Number matching (Microsoft mandatory from 8 May 2023), prompt limits, alerts on denied bursts.')
K.must('AAL levels', 'AAL1 one factor. AAL2 two factors and a phishing resistant option must be offered. AAL3 phishing resistant non exportable hardware, sessions at most 12 hours.')

T = K.topic(
    slug='zt-mfa', topic='zt-mfa', step=(1, 'Passwords and codes', 'zt-a1', 'Good passwords, safe storage, and second factors.', 'Authentication and passkeys'),
    title='MFA and one time codes: factors, TOTP, push fatigue and assurance levels', short='MFA and TOTP', badge='1.2', minutes=50,
    lead='The three factor kinds, every MFA method from SMS to security keys, how a TOTP code is made (with the RFC 6238 test values), push fatigue and number matching, and the NIST AAL1, AAL2 and AAL3 levels.',
    desc='MFA, multi factor authentication, 2FA, factors, SMS, SIM swap, TOTP, HOTP, RFC 6238, RFC 4226, authenticator app, push notification, MFA fatigue, number matching, Uber 2022, phishing resistant MFA, AAL1, AAL2, AAL3',
    summary='Factor kinds, MFA methods, TOTP, push fatigue and assurance levels.',
    keywords=['MFA', 'TOTP', 'number matching', 'AAL2', 'phishing resistant'],
    recap='<p>Two different kinds of proof. Prefer phishing resistant methods, and never let one tired tap open the door.</p>',
    added='2026-12-07')
