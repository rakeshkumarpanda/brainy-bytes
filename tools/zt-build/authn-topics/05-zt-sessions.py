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
{talk('Signing in happens once. After that, the website needs to remember it is you on every click, without asking for your passkey again. It does this with a session: the server makes a long random ID, stores it with your account, and sends it to your browser in a cookie. Your browser sends the cookie back with every request. Whoever holds that cookie looks like you. That is why strong sign in is only half the job. If someone steals the session cookie, they skip the passkey completely.')}
{wwh('A random ID the site gives your browser after sign in, so it remembers you on every page.',
     'Attackers who copy it become you, even if your sign in was a perfect passkey.',
     'Make it long and random, protect the cookie, end it on time, and bind it to the device where possible.')}
{scene('the wristband at a fair', '<p>At a fair, you show your ticket once at the gate and get a wristband. After that, every ride just looks at the wristband. If someone cuts it off and puts it on, the rides let them in too. A good wristband cannot be slipped off, changes colour each day, and only works on the person who got it.</p>')}
''', kw=['session', 'session ID', 'session cookie', 'stay signed in', 'session hijacking'])

K.lesson('cookie', 'Cookie settings that protect a session', f'''
{talk('Four cookie settings do most of the work. HttpOnly hides the cookie from JavaScript, so a script injected into the page cannot read it. Secure sends it only over HTTPS, so nobody on the café Wi-Fi can see it. SameSite stops the browser from sending it on requests started by other websites, which blocks cross site request forgery. The name prefix __Host- makes the browser refuse the cookie unless it is Secure, set by the same host, and has Path equal to slash with no Domain. The animation lets you switch each setting off and see which attack gets through.')}
{viz('ztsession')}
{run('cookie')}
{table(['Setting', 'Blocks', 'Remember'], [
    ['HttpOnly', 'Scripts reading the cookie after an XSS bug', 'Does not stop the script acting inside the page'],
    ['Secure', 'Reading the cookie on plain HTTP', 'Pair with HSTS'],
    ['SameSite=Lax or Strict', 'Requests started by other sites (CSRF)', 'Lax is the default in modern browsers'],
    ['__Host- prefix', 'Sub domains planting or overwriting the cookie', 'Needs Secure, Path=/ and no Domain'],
    ['Short Max-Age plus idle timeout', 'Old stolen cookies still working', 'Match NIST reauthentication times']])}
''', kw=['HttpOnly', 'Secure', 'SameSite', '__Host- prefix', 'Set-Cookie', 'CSRF', 'XSS', 'HSTS'])

K.lesson('time', 'How long a session should last', f'''
{talk('NIST SP 800-63B-4 sets clear limits. At AAL2, a person must sign in again at least every 24 hours, and after 1 hour without activity. At AAL3, every 12 hours, and after 15 minutes without activity. Many consumer apps keep people signed in for weeks on a phone, but they still ask again before sensitive actions, such as changing the email address or sending money. That is called step up. The program checks a session against these limits.')}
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
''', kw=['session timeout', 'idle timeout', 'reauthentication', 'AAL2 24 hours', 'AAL3 12 hours', 'step up authentication'])

K.lesson('theft', 'When session tokens are stolen', f'''
{talk('Criminals now steal sessions more than passwords, because a stolen session already passed MFA. Info stealer malware copies cookies straight out of the browser. In March 2023 the Linus Tech Tips YouTube channels were taken over after a staff member opened a fake sponsorship file, and the malware sent the session tokens away, so no password or second factor was needed. In October 2023 attackers got into Okta’s support case system and took session tokens from browser recording files (HAR files) that customers had uploaded for troubleshooting. 1Password, BeyondTrust and Cloudflare spotted the misuse and reported it.')}
{case('Okta support system', 'October 2023', 'HAR files uploaded to support cases contained live session tokens. Attackers used them to act as customer admins.', 'Strip cookies and tokens from HAR files before sharing, bind admin sessions to the device and IP, and alert on a session that jumps to a new place.')}
{case('Linus Tech Tips', 'March 2023', 'Malware hidden in a fake sponsor file stole browser session tokens, and the channels were renamed and used for a crypto scam.', 'Be careful with attachments, use a separate browser profile for admin work, and end all sessions quickly when something looks wrong.')}
{risk('Once a session cookie is copied, MFA and passkeys do not help, because the attacker never signs in. Defences must protect and watch the session itself.')}
''', kw=['session hijacking', 'token theft', 'info stealer', 'cookie theft', 'HAR file', 'Okta 2023', 'pass the cookie'])

K.lesson('bind', 'Binding sessions to the device', f'''
{talk('The strongest fix is to make a stolen cookie useless on another computer. Device Bound Session Credentials, or DBSC, does this. When a session starts, the browser makes a key pair whose private key is stored in hardware such as the TPM chip. The server then issues short lived cookies, and the browser must prove it holds the private key to get each new one. Malware can copy the cookie, but not the key, so the copy dies within minutes. Google shipped DBSC in Chrome 146 on Windows in April 2026, and it is being worked on in the W3C Web Application Security group. For APIs, OAuth has a similar idea called DPoP, which you meet in the OAuth section.')}
{flow('Device Bound Session Credentials, simplified', [
    ('Server', 'Browser', 'Please start a bound session'),
    ('Browser', 'TPM', 'Make a key pair. The private key never leaves the chip'),
    ('Browser', 'Server', 'Here is the public key, signed with it'),
    ('Server', 'Browser', 'Short lived cookie, for example 10 minutes'),
    ('Browser', 'Server', 'Cookie expiring: here is a fresh proof signed by the TPM key'),
    ('Server', 'Browser', 'New short cookie. A copied cookie on another PC cannot make this proof')])}
{table(['Other session defences', 'What it does'], [
    ['New session ID at sign in', 'Stops session fixation'],
    ['Log out everywhere', 'Ends all sessions after a password or passkey change'],
    ['Continuous checks (CAEP)', 'Identity provider tells apps to end a session when risk changes'],
    ['Anomaly alerts', 'Same session from two countries, new browser, impossible travel']])}
{ladder(
    '<p>A session is a wristband after sign in.</p>',
    '<p>Cookie settings, timeouts, step up.</p>',
    '<p>Token theft, HAR hygiene, session alerts, log out everywhere.</p>',
    '<p>DBSC, DPoP, CAEP signals, binding high risk sessions to managed devices.</p>')}
{grow('Explain the fair wristband.', 'Set safe cookie flags and timeouts.', 'Design device bound sessions.')}
{see('ethical-hacking', 'eh-auth', 'Authentication and session defence', 'Web app session hardening in more depth.')}
''', kw=['DBSC', 'Device Bound Session Credentials', 'TPM', 'Chrome 146', 'session fixation', 'log out everywhere', 'CAEP', 'DPoP'])

K.lesson('recap', 'Chapter summary', f'''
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
