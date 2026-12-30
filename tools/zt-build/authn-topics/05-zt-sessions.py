# Authentication 3.1: sessions after sign in. Checked against NIST SP 800-63B-4 (Jul 2025, reauthentication: AAL2 at
# least every 24 hours and after 1 hour of inactivity, AAL3 every 12 hours and after 15 minutes of inactivity),
# OWASP Session Management Cheat Sheet, MDN Set-Cookie (HttpOnly, Secure, SameSite, __Host- prefix), RFC 6265bis,
# Google Chrome Device Bound Session Credentials (shipped in Chrome 146 on Windows, April 2026), the Okta support
# system incident (October 2023, session tokens taken from uploaded HAR files) and the Linus Tech Tips channel takeover
# (March 2023, session tokens stolen by malware). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-sessions')
K = Kit()

K.code('cookie', r'''
# Build a safe session cookie header, then check one that is missing protections
GOOD = {"HttpOnly", "Secure", "SameSite=Lax", "Path=/"}

def make(name, value, max_age):
    parts = [f"{name}={value}", "Path=/", f"Max-Age={max_age}", "HttpOnly", "Secure", "SameSite=Lax"]
    return "; ".join(parts)

def missing(header):
    have = {p.strip() for p in header.split(";")[1:]}
    have = {h for h in have if not h.startswith("Max-Age")}
    return sorted(GOOD - have)

safe = make("__Host-sid", "k3Jv9...", 3600)
weak = "sid=k3Jv9...; Path=/"
print("Set-Cookie:", safe)
print("safe is missing:", missing(safe))
print("weak is missing:", missing(weak))
print("__Host- prefix ok:", safe.startswith("__Host-") and "Secure" in safe and "Path=/" in safe and "Domain" not in safe)
''')

K.lesson('what', 'What a session is', f'''
<h3>The wristband</h3>
<p>At the entrance to a fair you show your ticket. The person at the gate checks it carefully, tears off a corner and puts a paper band around your wrist. From then on nobody asks for the ticket any more. The ghost train, the big wheel, the bumper cars: a glance at the wrist is enough.</p>
{scene('the wristband at a fair', '<p>At a fair, you show your ticket once at the gate and get a wristband. After that, every ride just looks at the wristband. If someone cuts it off and puts it on, the rides let them in too. A good wristband cannot be slipped off, changes colour each day, and only works on the person who got it.</p>')}
<p>The ticket is your login. The wristband is the session. It must exist, because nobody wants to show their finger again with every click. But look at what has happened. All the effort at the gate, the passkey, the checking of the signature, has been turned into a strip of paper. Whoever has the strip counts as you.</p>
<p>In technical terms this is how it goes. After the login the server rolls the dice and gets a long random number, the session ID. In its table it notes: this number belongs to Ana, since 9:12. It sends the number to the browser as a cookie. A cookie is a small text that the browser stores and sends along with every further request to the same website. The server looks it up in the table and knows who is asking.</p>
{wwh('A random ID the site gives your browser after sign in, so it remembers you on every page.',
     'Attackers who copy it become you, even if your sign in was a perfect passkey.',
     'Make it long and random, protect the cookie, end it on time, and bind it to the device where possible.')}
<h3>Why it has to work like this</h3>
<p>Perhaps you are asking yourself why the server cannot simply remember that you are Ana. The reason lies in the way the web is built. Every request stands alone. For the server your second click is a completely new visitor. The protocol has no memory. The cookie is the memory.</p>
<p>The number must meet two requirements. It must be long, at least 16 random bytes, so that nobody can guess it. And it must come from a proper random source. A website that numbers its sessions consecutively, 1041, 1042, 1043, gives everyone the opportunity to become the next visitor.</p>
''', kw=['session', 'session ID', 'session cookie', 'stay signed in', 'session hijacking'])

K.lesson('cookie', 'Cookie settings that protect a session', f'''
<h3>Four small words with a great effect</h3>
<p>When the server sends a cookie, it can add instructions for the browser. Four of them decide whether your session is well protected. Each one closes a particular door, and it is best to get to know them by means of the attack against which they help.</p>
<p>HttpOnly closes the door against malicious scripts. Suppose that somebody manages to smuggle a piece of JavaScript into your page, for example through a comment. This script runs in the browser of all visitors and could read the cookies. With HttpOnly it cannot see them. The browser sends the cookie to the server but shows it to no script.</p>
<p>Secure closes the door against listeners. The cookie is only sent over an encrypted connection. Without this word a single unencrypted request in a café would be enough for the person at the next table to be able to read along.</p>
<p>SameSite closes the door against strangers who act through you. Imagine that you are logged in at your bank and open another website in the next tab. This contains a hidden form that sends &ldquo;transfer 10,000 rupees&rdquo; to your bank. Your browser would send along the cookie, and the bank would think that it was you. This is called cross site request forgery. With SameSite the browser does not send the cookie if the request was triggered by another website.</p>
<p>And the fourth is not a word but a beginning of a name. If the cookie is called <code>__Host-sid</code>, then the browser accepts it only if Secure is set and it applies to exactly this one server. This prevents a forgotten test page under the same domain from slipping in a cookie of its own.</p>
{viz('ztsession')}
<p>In the animation three of the four words are switched on, and four attacks take place. The script sees nothing, the listener in the café sees nothing, the forged form arrives without a login. Only the last one gets through: a malicious program on the computer itself copies the file with the cookies. No setting helps against this, because the program is not in the browser. It is beside it.</p>
<p>Switch off the settings one by one and watch which door opens each time. With the third suggestion everything is off, as on many websites from 2005. With the second the device binding is switched on, and we will come to that at the end of the chapter.</p>
{run('cookie')}
<p>The program builds a good cookie and examines two. The first lacks nothing. The second, <code>sid=...; Path=/</code>, lacks all three protections. This is not an invented example. If you set a cookie in most programming languages without thinking about it, it looks exactly like this. Protection does not come by itself.</p>
{table(['Setting', 'Blocks', 'Remember'], [
    ['HttpOnly', 'Scripts reading the cookie after an XSS bug', 'Does not stop the script acting inside the page'],
    ['Secure', 'Reading the cookie on plain HTTP', 'Pair with HSTS'],
    ['SameSite=Lax or Strict', 'Requests started by other sites (CSRF)', 'Lax is the default in modern browsers'],
    ['__Host- prefix', 'Sub domains planting or overwriting the cookie', 'Needs Secure, Path=/ and no Domain'],
    ['Short Max-Age plus idle timeout', 'Old stolen cookies still working', 'Match NIST reauthentication times']])}
<p>You can check this for yourself. Open the developer tools on any page on which you are logged in, choose Application or Storage, then Cookies. You will see columns for HttpOnly, Secure and SameSite. Look at how your favourite pages do it.</p>
''', kw=['HttpOnly', 'Secure', 'SameSite', '__Host- prefix', 'Set-Cookie', 'CSRF', 'XSS', 'HSTS'])

K.lesson('time', 'How long a session should last', f'''
<h3>How long does the wristband last</h3>
<p>A wristband that is valid for ever is convenient. If it is lost, however, the finder has it for ever too. So a session must end. There are two clocks for this.</p>
<p>The first runs from the beginning: after 24 hours it is over, whatever you were doing. The second begins anew with every click: after one hour without activity it is over. The first limits how long a stolen session is of use. The second protects the computer that somebody left standing open.</p>
<p>NIST gives guide values. At AAL2 a session should last at most 24 hours and end after one hour without activity. At AAL3 it must end after 12 hours at the latest, and should end after a quarter of an hour without activity.</p>
{poly('timeout', 'Is this session still valid?', py=r"""
LIMITS = {"AAL2": (24 * 60, 60), "AAL3": (12 * 60, 15)}   # (total minutes, idle minutes)

def status(aal, started, last_active, now):
    total, idle = LIMITS[aal]
    if now - started >= total:
        return "sign in again: session too old"
    if now - last_active >= idle:
        return "sign in again: idle too long"
    return "ok"

for aal, s, a, n in [("AAL2", 0, 500, 530), ("AAL2", 0, 1430, 1440), ("AAL3", 0, 100, 120), ("AAL3", 0, 700, 710)]:
    print(aal, f"started {s}, active {a}, now {n} ->", status(aal, s, a, n))
""", js=r"""
const LIMITS = { AAL2: [24 * 60, 60], AAL3: [12 * 60, 15] }; // [total minutes, idle minutes]

function status(aal, started, lastActive, now) {
  const [total, idle] = LIMITS[aal];
  if (now - started >= total) return "sign in again: session too old";
  if (now - lastActive >= idle) return "sign in again: idle too long";
  return "ok";
}

for (const [aal, s, a, n] of [["AAL2", 0, 500, 530], ["AAL2", 0, 1430, 1440], ["AAL3", 0, 100, 120], ["AAL3", 0, 700, 710]]) {
  console.log(aal, `started ${s}, active ${a}, now ${n} ->`, status(aal, s, a, n));
}
""", ts=r"""
type Level = "AAL2" | "AAL3";
const LIMITS: Record<Level, [number, number]> = { AAL2: [24 * 60, 60], AAL3: [12 * 60, 15] }; // [total, idle] minutes

function status(aal: Level, started: number, lastActive: number, now: number): string {
  const [total, idle] = LIMITS[aal];
  if (now - started >= total) return "sign in again: session too old";
  if (now - lastActive >= idle) return "sign in again: idle too long";
  return "ok";
}

const cases: [Level, number, number, number][] = [["AAL2", 0, 500, 530], ["AAL2", 0, 1430, 1440], ["AAL3", 0, 100, 120], ["AAL3", 0, 700, 710]];
for (const [aal, s, a, n] of cases) {
  console.log(aal, `started ${s}, active ${a}, now ${n} ->`, status(aal, s, a, n));
}
""")}
<p>The program examines four cases. In the first a person was active at minute 500, and now it is minute 530. Half an hour, all right. In the second the session began at 0, and now it is minute 1,440, exactly 24 hours. It is over, although the person was active ten minutes ago. In the third, at AAL3, 20 minutes have passed since the last click, more than 15. And in the last one the 710 minutes are just below the 720 that are permitted.</p>
<h3>Comfort and safety need not fight</h3>
<p>Your music app does not throw you out every day, and that is sensible. What can happen? Someone listens to your songs. Your bank throws you out after a few minutes, and that is sensible too.</p>
<p>Many applications lie in between, and for these there is a third way that is better than either. The session lasts a long time, but before sensitive actions you have to prove yourself again. You can look at your orders for weeks. If you want to change the delivery address or the e-mail address, you have to put your finger on the sensor. This is called step up. The person is disturbed only when it matters, and a thief with a stolen session can look but cannot do any great harm.</p>
<p>Think in particular of all the actions with which somebody can keep the account permanently: changing the password, adding a new passkey, changing the e-mail address. For these three a fresh proof is always needed.</p>
''', kw=['session timeout', 'idle timeout', 'reauthentication', 'AAL2 24 hours', 'AAL3 12 hours', 'step up authentication'])

K.lesson('theft', 'When session tokens are stolen', f'''
<h3>The thief who does not have to climb</h3>
<p>Imagine a house with the best door in the world. The burglar looks at it, shrugs and waits on the other side of the street. When you come home, you unlock the door, go in, and leave the window open. The burglar never tried to deal with the lock.</p>
<p>As logins become stronger, attackers move on to what comes after. A stolen session has already passed the second factor. The attacker never sees a login page. They put your cookie into their own browser, and they are you.</p>
{case('Okta support system', 'October 2023', 'HAR files uploaded to support cases contained live session tokens. Attackers used them to act as customer admins.', 'Strip cookies and tokens from HAR files before sharing, bind admin sessions to the device and IP, and alert on a session that jumps to a new place.')}
<p>This case is instructive because no password was stolen and because the people there know a great deal about technology. An employee opened a file that looked like an offer from a sponsor. This was their daily work. The program behind it copied the cookies of the browser and disappeared. An hour later the channels belonged to somebody else. And since the thief was already logged in, changing the password did not help at first. You have to end the sessions.</p>
{case('Linus Tech Tips', 'March 2023', 'Malware hidden in a fake sponsor file stole browser session tokens, and the channels were renamed and used for a crypto scam.', 'Be careful with attachments, use a separate browser profile for admin work, and end all sessions quickly when something looks wrong.')}
<p>Here the session was not stolen from a computer. Customers had handed it over themselves without knowing it. When something in the browser does not work, the support asks for a recording of all network traffic, a HAR file. It contains every request with every cookie. Whoever has the file has the session. Three customers noticed the misuse, since they had an eye on their logs, and they reported it.</p>
<p>What follows from this for you? If somebody asks you for such a file, remove the cookies and tokens from it beforehand. If you are the one asking, do it automatically on receipt. And above all log out before you send the file. Then what is in it is worthless.</p>
{risk('Once a session cookie is copied, MFA and passkeys do not help, because the attacker never signs in. Defences must protect and watch the session itself.')}
<h3>The first hour after a theft</h3>
<p>Suppose that you notice something is wrong: in your account there is a session from a country in which you have never been. What do you do, and in what order?</p>
<p>First, use a different device that you trust. If the malicious program is on your laptop, then you would only be giving it the new sessions as well. Second, end all sessions in the settings of the account. Third, look at whether something was added: a new passkey, a new telephone number, a forwarding rule in the mailbox, a connected app. Remove what you do not know. Fourth, only now change the password. Fifth, clean the infected computer, and that usually means setting it up from scratch.</p>
<p>If you are the one building the application, then this list is your specification. Is there a button for &ldquo;end all&rdquo;? Can one see what was added lately, with a date? Does a message come when something important changes? Every one of these points is an afternoon of work, and in a bad hour it is worth more than any other function.</p>
''', kw=['session hijacking', 'token theft', 'info stealer', 'cookie theft', 'HAR file', 'Okta 2023', 'pass the cookie'])

K.lesson('bind', 'Binding sessions to the device', f'''
<h3>A wristband that only fits one wrist</h3>
<p>Let us return to the fair. How could one prevent a wristband from being passed on? You could write the name on it. Or you could make it so that it has to be shown again every ten minutes together with something that cannot be handed over, such as a fingerprint.</p>
<p>The second idea is precisely what Device Bound Session Credentials do, DBSC for short. At the beginning of the session the browser makes a pair of keys. The private key is put into a special chip of the computer, the TPM. This chip can sign, but it never gives the key away, not even to the operating system.</p>
<p>The cookie now lives for only a few minutes. When it expires, the browser fetches a new one, and for this it has to show a fresh signature from the chip.</p>
{flow('Device Bound Session Credentials, simplified', [
    ('Server', 'Browser', 'Please start a bound session'),
    ('Browser', 'TPM', 'Make a key pair. The private key never leaves the chip'),
    ('Browser', 'Server', 'Here is the public key, signed with it'),
    ('Server', 'Browser', 'Short lived cookie, for example 10 minutes'),
    ('Browser', 'Server', 'Cookie expiring: here is a fresh proof signed by the TPM key'),
    ('Server', 'Browser', 'New short cookie. A copied cookie on another PC cannot make this proof')])}
<p>The malicious program can still copy the cookie. But the copy expires after a few minutes, and on the thief&rsquo;s computer there is no chip with the right key. They cannot get a new one. They would have to do everything on your computer while you are using it, and that is much more difficult and much more noticeable.</p>
<p>Google delivered this with Chrome 146 on Windows in April 2026. On other systems and in other browsers it is not yet available everywhere. So build it as an addition: whoever has it is better protected, and for everybody else the good old rules apply. For programs that talk to each other there is a related idea with the name DPoP, which you will meet in the part on OAuth.</p>
<h3>Four things that you can do today</h3>
{table(['Other session defences', 'What it does'], [
    ['New session ID at sign in', 'Stops session fixation'],
    ['Log out everywhere', 'Ends all sessions after a password or passkey change'],
    ['Continuous checks (CAEP)', 'Identity provider tells apps to end a session when risk changes'],
    ['Anomaly alerts', 'Same session from two countries, new browser, impossible travel']])}
<p>The first line needs an explanation. Suppose that an attacker gives you a session number before you log in, for instance through a prepared link. You log in, and if the server keeps the number, the attacker now knows the number of a logged in session. This is called session fixation. The remedy is one line in the program: after every login a new number. Most frameworks do this by themselves, but not all.</p>
<p>And build a page on which people can see their sessions: &ldquo;Chrome on Windows, Pune, now active. Safari on iPhone, Mumbai, two days ago.&rdquo; With a button to end each one of them. Many break-ins are not discovered by an alarm but by a person who wonders: &ldquo;I have never been to Mumbai.&rdquo;</p>
{ladder(
    '<p>A session is a wristband after sign in.</p>',
    '<p>Cookie settings, timeouts, step up.</p>',
    '<p>Token theft, HAR hygiene, session alerts, log out everywhere.</p>',
    '<p>DBSC, DPoP, CAEP signals, binding high risk sessions to managed devices.</p>')}
<p>A wrong belief: I have changed my password, so now everything is all right. If your application does not end the old sessions when the password is changed, then the thief is still sitting inside. Try it with your own application. Log in with two browsers, change the password in one, and click on in the other.</p>
{grow('Explain the fair wristband.', 'Set safe cookie flags and timeouts.', 'Design device bound sessions.')}
{see('ethical-hacking', 'eh-auth', 'Authentication and session defence', 'Web app session hardening in more depth.')}
''', kw=['DBSC', 'Device Bound Session Credentials', 'TPM', 'Chrome 146', 'session fixation', 'log out everywhere', 'CAEP', 'DPoP'])

K.lesson('recap', 'Chapter summary', f'''
<p>After the login a random number in a cookie stands for you, and whoever has it counts as you. HttpOnly, Secure, SameSite and the beginning of the name <code>__Host-</code> each close one door. Two clocks end the session, one from the beginning and one from the last click, and before sensitive actions a fresh proof is demanded. Malicious programs and carelessly sent recordings steal sessions and bypass every second factor. DBSC binds the cookie to a chip in the computer. After a change of password all old sessions must be ended.</p>
{recap([
    '<b>Session</b>: a random ID in a cookie. Whoever holds it is treated as you.',
    '<b>Cookie</b>: HttpOnly, Secure, SameSite, __Host- prefix, short lifetime.',
    '<b>Timeouts</b> (NIST 800-63B-4): AAL2 24 hours and 1 hour idle, AAL3 12 hours and 15 minutes idle.',
    '<b>Theft</b>: info stealers and leaked HAR files skip MFA. Okta 2023, Linus Tech Tips 2023.',
    '<b>Binding</b>: DBSC (Chrome 146 on Windows, Apr 2026) ties cookies to a TPM key.'],
    'Authentication 3.2: identity proofing and account recovery.')}
{files('Two tasks: check cookie flags and decide when to sign in again.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does a session cookie let the website do?', ['Store your password', 'Remember it is you on every page after sign in', 'Show ads', 'Make the page faster'], 1, 'Remember.', 'Whoever has it looks like you.')
K.quiz('e', 'HttpOnly on a cookie means', ['Only HTTP, no HTTPS', 'Page scripts cannot read it', 'It never expires', 'It is shared'], 1, 'Hidden from JavaScript.', 'It limits damage from XSS.')
K.quiz('e', 'Secure on a cookie means', ['It is encrypted on disk', 'It is only sent over HTTPS', 'It needs MFA', 'It is a passkey'], 1, 'Transport.', 'Pair with HSTS.')
K.quiz('m', 'SameSite mainly protects against', ['SQL injection', 'Cross site request forgery', 'Weak passwords', 'Lost phones'], 1, 'Other sites.', 'The browser does not attach it to cross site requests.')
K.quiz('m', 'NIST AAL2 idle timeout is', ['15 minutes', '1 hour', '24 hours', 'Never'], 1, 'AAL2.', 'AAL3 is 15 minutes.')
K.quiz('m', 'Why issue a new session ID right after sign in?', ['Speed', 'To stop session fixation', 'Cookies expire', 'For logs'], 1, 'Fixation.', 'An ID chosen before sign in must not survive.')
K.quiz('m', 'Why can stolen session cookies skip MFA?', ['MFA is broken', 'The session was created after MFA already passed', 'Cookies hold passwords', 'They cannot'], 1, 'After the check.', 'Protect and watch the session itself.')
K.quiz('h', 'In the Okta 2023 incident, tokens came from', ['Phishing', 'HAR files uploaded to support cases', 'SIM swap', 'Guessing'], 1, 'Troubleshooting files.', 'Strip tokens before sharing HAR files.')
K.quiz('h', 'DBSC makes a stolen cookie useless because', ['It is encrypted', 'Refreshing it needs a proof from a private key held in the TPM', 'It is longer', 'It has no name'], 1, 'Hardware key.', 'Short lived cookies plus proof of possession.')
K.quiz('h', 'The __Host- prefix requires', ['Domain set', 'Secure, Path=/ and no Domain attribute', 'SameSite=None', 'HttpOnly only'], 1, 'Host only.', 'Sub domains cannot plant it.')
K.quiz('x', 'Interview: users stay signed in for 30 days on mobile. How do you keep that safe?', ['Remove MFA', 'Use refresh with device binding, step up before sensitive actions, revoke on risk signals, and offer log out everywhere', 'Make it 1 year', 'Store the password'], 1, 'Layers.', 'Long sessions need binding and step up.')

K.calc('e', 'AAL2 says sign in again at least every 24 hours. How many minutes is that?', '1440', 'Hours to minutes.', ['24 &times; 60.', 'Multiply.', eq('1440 minutes')], check=1440)
K.calc('e', 'AAL3 sessions last at most 12 hours. How many sign ins does a 36 hour shift need at least?', '3', 'Divide.', ['36 / 12.', 'Each block needs a sign in.', eq('3')], check=3)
K.calc('m', 'A session ID has 128 random bits. Base64url uses 6 bits per character. How many characters, rounded up?', '22', '128 / 6.', ['128 / 6 = 21.33.', 'Round up.', eq('22 characters')], check=22)
K.calc('m', 'Last activity at minute 410, now minute 430, AAL3 idle limit 15. How many minutes over the limit?', '5', 'Idle time minus limit.', ['430 - 410 = 20 idle.', '20 - 15.', eq('5 minutes over')], check=5)
K.calc('h', 'With DBSC, cookies live 10 minutes. How many refresh proofs does an 8 hour day need?', '48', 'Minutes over lifetime.', ['8 &times; 60 = 480 minutes.', '480 / 10.', eq('48 proofs')], check=48)
K.calc('h', 'An attacker steals a DBSC cookie with 7 minutes left. Without the key, how many minutes can they use it at most?', '7', 'Until it expires.', ['They cannot refresh it.', 'Only the time left.', eq('7 minutes')], check=7)

K.assign('flags', 'e', 'Check cookie flags',
         '<p>Write <code>missing(header)</code> for a Set-Cookie value such as <code>sid=x; Path=/; Secure</code>. Return a sorted list of which of "HttpOnly", "SameSite", "Secure" are missing. Count any SameSite=... as present.</p>',
         '''
def missing(header):
    # your code here
    pass
''', [('missing("sid=x; Path=/; Secure")', ['HttpOnly', 'SameSite']), ('missing("sid=x; HttpOnly; Secure; SameSite=Lax")', []), ('missing("sid=x")', ['HttpOnly', 'SameSite', 'Secure'])],
         '''
def missing(header):
    parts = [p.strip() for p in header.split(";")[1:]]
    have = set()
    for p in parts:
        have.add(p.split("=")[0])
    return sorted(n for n in ("HttpOnly", "SameSite", "Secure") if n not in have)
''', 'Split on semicolon, then on equals.', '<p>Security scanners run this check on every response.</p>')
K.assign('again', 'm', 'When to sign in again',
         '<p>Write <code>again(aal, started, last, now)</code> with times in minutes. AAL2 limits are 1440 total and 60 idle, AAL3 are 720 and 15. Return "old", "idle" or "ok", checking total first.</p>',
         '''
def again(aal, started, last, now):
    # your code here
    pass
''', [('again("AAL2", 0, 10, 50)', 'ok'), ('again("AAL2", 0, 1400, 1440)', 'old'), ('again("AAL3", 0, 100, 120)', 'idle'), ('again("AAL3", 0, 700, 710)', 'ok')],
         '''
def again(aal, started, last, now):
    total, idle = {"AAL2": (1440, 60), "AAL3": (720, 15)}[aal]
    if now - started >= total:
        return "old"
    if now - last >= idle:
        return "idle"
    return "ok"
''', 'A small table, then two comparisons.', '<p>These are the NIST SP 800-63B-4 limits.</p>')

K.must('Session', 'After sign in, a random ID in a cookie stands in for you. Stealing it skips passwords, MFA and passkeys.')
K.must('Cookie flags', 'HttpOnly (no script access), Secure (HTTPS only), SameSite (blocks CSRF), __Host- prefix (Secure, Path=/, no Domain).')
K.must('Timeouts', 'NIST SP 800-63B-4: AAL2 every 24 hours and 1 hour idle. AAL3 every 12 hours and 15 minutes idle. Step up before sensitive actions.')
K.must('Token theft', 'Info stealers and leaked HAR files. Okta support system (Oct 2023), Linus Tech Tips (Mar 2023).')
K.must('Binding', 'DBSC ties short lived cookies to a TPM key (Chrome 146 on Windows, Apr 2026). New ID at sign in, log out everywhere, CAEP signals.')

T = K.topic(
    slug='zt-sessions', topic='zt-sessions', step=(3, 'Sessions and recovery', 'zt-a3', 'What happens after sign in, and how to get back in safely.', 'Authentication and passkeys'),
    title='Sessions after sign in: cookies, timeouts, token theft and device binding', short='Sessions', badge='3.1', minutes=45,
    lead='What a session is, the cookie settings that protect it, NIST reauthentication times, real token theft incidents, and how Device Bound Session Credentials make a stolen cookie useless.',
    desc='session, session cookie, HttpOnly, Secure, SameSite, __Host- prefix, idle timeout, reauthentication, step up, session fixation, token theft, info stealer, HAR file, Okta 2023, DBSC, TPM, CAEP',
    summary='Session cookies, timeouts, token theft and device bound sessions.',
    keywords=['session', 'cookie', 'timeout', 'token theft', 'DBSC'],
    recap='<p>Strong sign in starts the session. Good cookies, short lifetimes and device binding keep it yours.</p>',
    added='2026-12-07')
