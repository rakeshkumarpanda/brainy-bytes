# Web 3.1: authentication and session defence (OWASP A07:2025 Authentication Failures). Checked against the OWASP
# Top 10:2025 list, NIST SP 800-63B-4 (final, 2025: passwords of at least 15 characters when used alone and at
# least 8 with another factor, at least 64 characters allowed, no composition rules, no forced periodic changes,
# blocklist checks against breached and common values, rate limiting, phishing resistant authenticators), the OWASP
# Authentication, Session Management, Credential Stuffing Prevention and Forgot Password cheat sheets, the W3C
# WebAuthn Level 3 specification and the FIDO Alliance passkey material, the Have I Been Pwned Pwned Passwords range
# API (k-anonymity with the first 5 hex characters of a SHA-1 hash), RFC 6238 (TOTP), and Mandiant's June 2024
# report on the Snowflake customer campaign (UNC5537, about 165 organisations notified, stolen credentials from
# infostealer malware, accounts without MFA).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-auth')
K = Kit()

K.code('pw_policy', r'''
# A password check in the spirit of NIST SP 800-63B-4: length and a blocklist, no silly composition rules
BLOCKLIST = {"password", "password123", "123456789012345", "qwertyuiopasdfg", "letmeinletmein1"}

def check_password(pw, has_second_factor):
    min_len = 8 if has_second_factor else 15
    if len(pw) < min_len:
        return f"too short: at least {min_len} characters"
    if len(pw) > 256:
        return "too long: this site allows up to 256 characters, well above the 64 NIST asks for"
    if pw.lower() in BLOCKLIST:
        return "refused: this password is known from breaches or is too common"
    return "ok"

for pw, mfa in [("Tr0ub4dor&3", False), ("Tr0ub4dor&3", True), ("correct horse battery staple", False),
                ("password123", True), ("qwertyuiopasdfg", False)]:
    print(f"{pw!r:32} mfa={mfa!s:5} -> {check_password(pw, mfa)}")
''')

K.code('pwned_range', r'''
# How a breached password check can work without sending the password anywhere (k-anonymity, as used by the
# Have I Been Pwned range API). This demo uses a tiny made up "server" list instead of the real service.
import hashlib

def sha1(s):
    return hashlib.sha1(s.encode()).hexdigest().upper()

server_db = {sha1(p): n for p, n in [("password123", 2_500_000), ("sunshine2024", 9_000), ("letmein", 1_000_000)]}

def server_range(prefix):                       # the server only ever sees 5 hex characters
    return {h[5:]: n for h, n in server_db.items() if h.startswith(prefix)}

def times_seen(password):
    h = sha1(password)
    prefix, suffix = h[:5], h[5:]
    return server_range(prefix).get(suffix, 0)  # the match happens on the user's side

for pw in ["password123", "sunshine2024", "a long unique sentence of my own"]:
    n = times_seen(pw)
    print(f"{pw!r:36} -> {'seen ' + str(n) + ' times: choose another' if n else 'not found in breaches'}")
''')

K.code('totp', r'''
# One time codes (TOTP, RFC 6238) from first principles, with a made up shared secret
import hmac, hashlib, struct

def totp(secret: bytes, unix_time: int, step=30, digits=6):
    counter = unix_time // step                                  # changes every 30 seconds
    mac = hmac.new(secret, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F                                      # dynamic truncation
    code = (struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF) % 10 ** digits
    return str(code).zfill(digits)

secret = b"12345678901234567890"                                 # the RFC 6238 test secret
for t in [59, 1111111109, 1111111111]:
    print(f"time {t:>10} -> code {totp(secret, t, digits=8)}")
print("RFC 6238 lists 94287082, 07081804 and 14050471 for these times with SHA-1 and 8 digits.")
''')

K.code('stuffing', r'''
# Detect credential stuffing in sign in logs (made up log): one address, many accounts, mostly failures
from collections import defaultdict

log = [("203.0.113.9", f"user{i}", "fail") for i in range(40)] + [("203.0.113.9", "user7", "ok")]
log += [("198.51.100.4", "ravi", "fail"), ("198.51.100.4", "ravi", "ok"), ("192.0.2.20", "asha", "ok")]

by_ip = defaultdict(lambda: {"accounts": set(), "fail": 0, "ok": 0})
for ip, user, result in log:
    s = by_ip[ip]; s["accounts"].add(user); s[result] += 1
for ip, s in by_ip.items():
    rate = s["fail"] / (s["fail"] + s["ok"])
    alert = len(s["accounts"]) >= 10 and rate > 0.9
    print(f"{ip:14} accounts={len(s['accounts']):3} fail_rate={rate:.0%}", "-> ALERT: likely credential stuffing" if alert else "")
''')

K.code('session', r'''
# Session basics: random ids, rotation at sign in, idle and absolute timeouts (made up clock in minutes)
import secrets

SESSIONS = {}
IDLE, ABSOLUTE = 30, 8 * 60

def start(user, now):
    sid = secrets.token_urlsafe(32)                   # 256 random bits, unguessable
    SESSIONS[sid] = {"user": user, "created": now, "seen": now}
    return sid

def valid(sid, now):
    s = SESSIONS.get(sid)
    if not s:
        return False
    if now - s["seen"] > IDLE or now - s["created"] > ABSOLUTE:
        SESSIONS.pop(sid); return False
    s["seen"] = now; return True

anon = start(None, 0)
SESSIONS.pop(anon)                                    # rotate: throw away the pre sign in id
sid = start("ravi", 0)
print("old id still valid?", valid(anon, 1))
for now in [10, 35, 70]:
    print(f"minute {now:3}: session valid? {valid(sid, now)}")
''')

PASSKEY_JS = '''// Browser side of passkey sign in (WebAuthn). The server sends a fresh random challenge.
const options = await fetch("/webauthn/options").then(r => r.json());
const cred = await navigator.credentials.get({
  publicKey: {
    challenge: base64ToBytes(options.challenge),
    rpId: "shop.example",              // the passkey only works for this site
    userVerification: "required"       // fingerprint, face or device PIN
  }
});
await fetch("/webauthn/verify", { method: "POST", body: JSON.stringify(serialise(cred)) });'''

JAVA_SESSION = '''// Java servlet: rotate the session id at sign in and set safe cookie flags
HttpSession old = request.getSession(false);
if (old != null) old.invalidate();                 // forget anything from before sign in
HttpSession session = request.getSession(true);    // brand new id
session.setAttribute("user", userId);
session.setMaxInactiveInterval(30 * 60);           // 30 minute idle timeout
// web.xml or framework config: cookie HttpOnly, Secure, SameSite=Lax'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'A07: why sign in is still where many breaches start', f'''
{talk('Authentication is how a site checks that you are who you say you are. In the OWASP Top 10 for 2025 it sits at A07, Authentication Failures. The biggest problem today is not clever tricks but reused and stolen passwords. When one site is breached, its passwords end up in huge lists, and other people try them on many more sites, which defenders call credential stuffing. Malware on home computers, called infostealers, also copies saved passwords from browsers. In 2024 this was the story behind the Snowflake customer breaches. Mandiant reported that about 165 organisations were notified after people signed in to their Snowflake accounts with passwords stolen by infostealers, and the affected accounts did not have multi factor authentication. Nothing about Snowflake’s own code was broken. The missing second factor was enough.')}
{risk('If a site accepts a password alone, allows unlimited guesses, or keeps sessions alive for ever, then passwords stolen or reused from elsewhere can take over accounts without any warning to the user.')}
{wwh('Authentication defence makes sure only the real person can sign in and keep a session, even when their password has leaked.',
     'Stolen and reused passwords are among the most common ways into systems, and a single missing second factor can expose an entire company’s data.',
     'Use modern password rules with breach checks, rate limits, multi factor authentication and ideally passkeys, safe sessions, and careful account recovery.')}
{viz('ehlogin')}
''', kw=['authentication', 'A07:2025', 'credential stuffing', 'password reuse', 'infostealer', 'Snowflake', 'UNC5537', 'Mandiant', 'account takeover', 'MFA'])

K.lesson('passwords', 'Passwords done right: NIST SP 800-63B-4', f'''
{talk('Password advice changed a lot, and the 2025 version of NIST’s guidance, SP 800-63B-4, is a good summary. Length matters most. A password used on its own should be at least 15 characters, and one used together with another factor at least 8. Allow long passwords, at least 64 characters, so people can use passphrases, and allow spaces and any characters. Do not force mixtures such as one capital and one symbol, because people respond with predictable patterns. Do not force regular changes, only change after a sign of compromise. Do compare new passwords against lists of breached and common passwords, and refuse matches. Store them only as slow, salted hashes, which chapter 4.1 covers in depth. Finally, let password managers paste, because they make long unique passwords easy.')}
{run('pw_policy')}
{run('pwned_range')}
{table(['Old habit', 'Current advice (NIST SP 800-63B-4)'], [
    ['8 characters minimum, mixed types required', '15 or more alone, 8 or more with MFA, no composition rules'],
    ['Change every 90 days', 'Change only when there is evidence of compromise'],
    ['Security questions', 'Do not use them'],
    ['Block pasting', 'Allow pasting and password managers'],
    ['Short maximum length', 'Allow at least 64 characters'],
    ['No breach check', 'Check against breached and common password lists']])}
{note('The breach check above uses k-anonymity. Only the first five characters of the password’s hash leave the computer, and the match happens locally, so the service never learns the password.', 'tip')}
''', kw=['NIST SP 800-63B-4', 'password length', 'passphrase', 'composition rules', 'password rotation', 'breached password', 'blocklist', 'Have I Been Pwned', 'k-anonymity', 'password manager'])

K.lesson('mfa', 'Second factors and passkeys', f'''
{talk('A second factor means the person must also prove they have something, such as a phone or a security key, or are something, such as a fingerprint. Not all factors are equal. Codes sent by SMS can be stolen through SIM swaps. Codes from an app, called TOTP, are better, and the program below calculates them exactly like an authenticator app does. Push approvals are convenient, but people can be worn down by repeated prompts, so use number matching. The strongest option is a passkey, based on the WebAuthn and FIDO2 standards. A passkey is a key pair kept on the person’s device. The site stores only the public half. At sign in the device signs a fresh challenge, and only for the real site’s address, so a look alike site gets nothing useful. NIST and CISA both call this phishing resistant. The animation shows each option against stolen passwords and look alike sites.')}
{run('totp')}
{show('passkey sign in in the browser', PASSKEY_JS, {3: 'The browser and device do the cryptography.', 6: 'Tied to this exact site, which is what stops phishing.', 7: 'The person unlocks with fingerprint, face or PIN.'}, 'javascript')}
{versus('Second factor options', ['', 'SMS code', 'App code (TOTP)', 'Push with number matching', 'Passkey or security key'], [
    ['Stops reused passwords', 'Yes', 'Yes', 'Yes', 'Yes'],
    ['Survives a look alike site', 'No', 'No', 'Mostly no', 'Yes'],
    ['Survives SIM swap', 'No', 'Yes', 'Yes', 'Yes'],
    ['Ease for users', 'Easy', 'Medium', 'Easy', 'Easiest once set up']],
    'Any second factor is far better than none. Passkeys are the goal.')}
''', kw=['MFA', 'multi factor authentication', 'SMS', 'SIM swap', 'TOTP', 'RFC 6238', 'authenticator app', 'push fatigue', 'number matching', 'passkey', 'WebAuthn', 'FIDO2', 'security key', 'phishing resistant'])

K.lesson('throttle', 'Throttling, lockout and bot defence', f'''
{talk('Guessing and stuffing need many attempts, so limit them. Count failures per account and per address, and slow down or add a challenge as they grow. Be careful with hard lockouts, because anyone could lock a real person out by typing wrong passwords on purpose. A good pattern is a growing delay and a check such as a CAPTCHA after a few failures, plus an alert. Credential stuffing spread across many addresses needs wider signals: the site wide failure rate, many accounts tried from one device fingerprint, and sign ins from unusual places. Always give the same error message for a wrong user name and a wrong password, so the sign in page does not reveal which accounts exist.')}
{run('stuffing')}
{steps('Sign in throttling plan', ['Count failures per account and per address over sliding windows.',
       'After a few failures, add a growing delay and a challenge, not a permanent lock.',
       'Alert on one address trying many accounts, and on site wide failure spikes.',
       'Use the same message for unknown user and wrong password.',
       'Tell users about failed attempts and new device sign ins by email or app notification.',
       'Feed sign in events to the SIEM for the SOC to watch.'])}
''', kw=['rate limiting', 'throttling', 'lockout', 'CAPTCHA', 'credential stuffing', 'device fingerprint', 'user enumeration', 'generic error message', 'new device alert'])

K.lesson('sessions', 'Sessions: ids, rotation and timeouts', f'''
{talk('After sign in, a session id in a cookie stands in for the password on every request, so it must be protected just as well. Make it long and random, at least 128 bits from a secure random source. Issue a brand new id at sign in and throw away any id from before, which stops session fixation. Set the cookie flags HttpOnly, Secure and SameSite. End sessions after a period of no activity and after an absolute maximum, and give users a sign out button that really ends the session on the server. For very sensitive actions, ask for the password or passkey again. If you use tokens such as JWTs instead of cookies, keep them short lived, check the signature and algorithm every time, and have a way to revoke them.')}
{run('session')}
{show('rotating the session at sign in, in Java', JAVA_SESSION, {3: 'Invalidate the old session: no fixation.', 4: 'A fresh random id.', 6: 'Idle timeout.'}, 'java')}
{table(['Session control', 'Typical setting'], [
    ['Id strength', 'At least 128 random bits from a secure generator'],
    ['Rotation', 'New id at sign in and on privilege change'],
    ['Cookie flags', 'HttpOnly, Secure, SameSite=Lax, __Host- prefix'],
    ['Idle timeout', '15 to 30 minutes for sensitive apps, longer for low risk apps'],
    ['Absolute timeout', 'For example 8 to 12 hours, then sign in again'],
    ['Sign out', 'Delete the session on the server, not only the cookie'],
    ['JWT', 'Short expiry, fixed allowed algorithm, signature checked every time, revocation list']])}
''', kw=['session', 'session id', 'session fixation', 'rotation', 'idle timeout', 'absolute timeout', 'sign out', 'JWT', 'token revocation', 'HttpOnly', 'Secure', 'SameSite'])

K.lesson('recovery', 'Account recovery and help desk safety', f'''
{talk('Every strong front door has a back door: the forgot password flow and the help desk. If they are weak, attackers simply use them instead. Reset links should be single use, expire quickly and be sent only to an address already on the account. Always show the same message whether or not the email exists. After a reset, end all other sessions and notify the user. Help desks are a frequent target of social engineering, where someone phones in pretending to be an employee who lost their phone. Give help desk staff a strict verification process, such as a video call with ID or approval from the person’s manager, before they reset passwords or MFA.')}
{steps('A safe forgot password flow', ['User asks for a reset. Show the same message whether the account exists or not.',
       'Send a single use link with a long random token to the email already on file.',
       'The token expires after a short time, for example 15 to 60 minutes.',
       'On use, ask for the new password and check it against the breach list.',
       'End every other session and notify the user on all known channels.',
       'Log the reset, and alert if many resets happen for one account or from one address.'])}
''', kw=['account recovery', 'forgot password', 'reset token', 'help desk', 'social engineering', 'MFA reset', 'verification', 'notification'])

K.lesson('setup', 'Setting it up', f'''
{talk('Most of this is available ready made. Identity providers and frameworks implement it well, which is usually safer than writing your own.')}
{setup('Authentication building blocks', [
    ['Identity provider', 'Keycloak (open source, run with <code>docker run -p 8080:8080 quay.io/keycloak/keycloak start-dev</code> in a lab), or a cloud provider such as Entra ID, Okta or Auth0'],
    ['Passkeys in Python', '<code>pip install webauthn</code> (the py_webauthn library) for registration and verification'],
    ['Passkeys in Node.js', '<code>npm install @simplewebauthn/server @simplewebauthn/browser</code>'],
    ['Breach check', 'Have I Been Pwned Pwned Passwords range API: send the first 5 hex characters of the SHA-1 hash to <code>https://api.pwnedpasswords.com/range/ABCDE</code>'],
    ['Rate limiting', 'Django: django-axes. Express: express-rate-limit. Nginx: <code>limit_req_zone</code> on the sign in path'],
    ['Check it', 'Sign in, then look at the cookie flags in browser developer tools. Try a wrong password six times and confirm the delay and the alert']])}
''', kw=['setup', 'Keycloak', 'Entra ID', 'Okta', 'py_webauthn', 'SimpleWebAuthn', 'Pwned Passwords API', 'django-axes', 'express-rate-limit', 'limit_req_zone'])

K.lesson('detect', 'Detecting account attacks', f'''
{talk('Sign in logs are one of the richest sources for a SOC. Watch for one address trying many accounts, many failures followed by a success, impossible travel where one account signs in from two far apart places too quickly, new devices, MFA prompts the user denied, and MFA methods being changed. After a confirmed takeover, end all sessions, reset the password, review and re-register MFA, and check what the account did while it was taken.')}
{detect('Signals of account attacks', [
    ['One address, many accounts, mostly failures', 'Sign in logs, WAF, SIEM', 'Block or challenge the address, alert'],
    ['Many failures then a success for one account', 'Sign in logs', 'Treat as possible takeover, step up verification'],
    ['Impossible travel or new country and device', 'Identity provider risk reports', 'Require MFA again, notify the user'],
    ['Repeated MFA push denials', 'Identity provider logs', 'Contact the user, suspect password theft'],
    ['MFA method or recovery email changed', 'Account audit log', 'Notify on old channels, hold for review'],
    ['Many password resets from one address', 'Application logs', 'Rate limit and investigate']])}
{attck([
    ['Credential Access: brute force, credential stuffing (T1110.004)', 'Prevent: MFA, breach checks, throttling. Detect: failure patterns per address.'],
    ['Initial Access: valid accounts (T1078)', 'Prevent: passkeys. Detect: new device, impossible travel.'],
    ['Credential Access: MFA request generation (T1621)', 'Prevent: number matching, passkeys. Detect: repeated denials.'],
    ['Credential Access: steal web session cookie (T1539)', 'Prevent: HttpOnly, short sessions, device bound sessions where available.']])}
''', kw=['detection', 'impossible travel', 'new device', 'MFA fatigue', 'T1110.004', 'T1078', 'T1621', 'T1539', 'identity provider', 'SIEM'])

K.lesson('teams', 'Red, Blue and Purple on authentication', f'''
{teams('With written permission, reviews password rules, throttling, MFA coverage, session handling and recovery flows, and reports gaps such as accounts without MFA or reset tokens that never expire.',
       'Rolls out MFA and passkeys, breach checks and throttling, watches sign in signals in the SIEM, and runs a clear takeover response.',
       'Agrees a test, such as ten failed sign ins for a test account from a lab address, and checks the delay, the alert, the user notification and the SOC ticket all happen.')}
{lab('In Juice Shop, look at its sign in and forgot password pages with the developer tools open, and list which controls from this chapter you can see, such as cookie flags and error messages. Then run Keycloak in Docker in your lab, turn on OTP and WebAuthn in a test realm, and sign in with an authenticator app.')}
''', kw=['red team', 'blue team', 'purple team', 'Juice Shop', 'Keycloak'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner uses long unique passwords and turns on MFA. A student builds sign in with breach checks, throttling and safe sessions. A professional rolls out passkeys and watches identity signals. An expert designs passwordless identity for whole organisations.')}
{ladder(
    '<p>Long unique passwords in a password manager. MFA on, passkeys where offered.</p>',
    '<p>NIST style rules, breach checks, throttling with delays, session rotation and timeouts, safe resets.</p>',
    '<p>Passkey rollout, identity provider risk signals, SIEM rules for stuffing and MFA fatigue, help desk verification.</p>',
    '<p>Passwordless, phishing resistant identity for every user and admin, device bound sessions, continuous risk based access.</p>')}
{grow('Turn on MFA everywhere you can.', 'Build safe sign in, sessions and recovery.', 'Lead a passkey rollout and identity monitoring.')}
''', kw=['beginner', 'expert', 'passwordless'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>A07:2025</b>: authentication failures. Reused and stolen passwords drive takeovers. Snowflake 2024: about 165 organisations, no MFA.',
    '<b>Passwords</b>: NIST SP 800-63B-4: 15 alone, 8 with MFA, 64 or more allowed, no composition or forced rotation, breach checks.',
    '<b>MFA</b>: any second factor beats none. Passkeys (WebAuthn, FIDO2) are phishing resistant. TOTP per RFC 6238.',
    '<b>Throttling</b>: delays and challenges, not hard lockouts. Same error for unknown user and wrong password.',
    '<b>Sessions</b>: 128 plus random bits, new id at sign in, cookie flags, idle and absolute timeouts, real sign out.',
    '<b>Recovery and detection</b>: single use expiring reset links, help desk checks, alerts for stuffing, impossible travel and MFA fatigue.'],
    'Web 3.2: insecure design, integrity, logging and error handling.')}
{files('Two tasks: a password rule checker and a credential stuffing detector.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is credential stuffing?', ['Making a password longer', 'Trying passwords leaked from one site on many other sites', 'Storing passwords in a file', 'A type of firewall'], 1, 'Reused passwords.', 'It works because people reuse passwords.')
K.quiz('e', 'Which is the strongest sign in protection against look alike sites?', ['SMS code', 'Security question', 'Passkey', 'Longer user name'], 2, 'Bound to the real site.', 'Passkeys only answer the real site’s address.')
K.quiz('e', 'Should a site force everyone to change passwords every 90 days?', ['Yes, always', 'No, only when there is evidence of compromise', 'Every week', 'Only for admins'], 1, 'NIST changed this.', 'Forced changes lead to predictable patterns.')
K.quiz('e', 'What should a sign in page say for a wrong user name?', ['User not found', 'The same message as for a wrong password', 'Nothing', 'The correct user name'], 1, 'No hints.', 'Different messages reveal which accounts exist.')
K.quiz('m', 'Under NIST SP 800-63B-4, how long must a password used on its own be?', ['6', '8', '12', '15'], 3, 'Single factor.', 'At least 8 when used with another factor.')
K.quiz('m', 'Why is a hard lockout after 5 failures risky?', ['It is slow', 'Anyone can lock real users out on purpose', 'It costs money', 'It needs a database'], 1, 'Denial of service.', 'Use growing delays and challenges instead.')
K.quiz('m', 'What is session fixation and its fix?', ['A slow session, fixed by caching', 'Keeping a pre sign in session id, fixed by issuing a new id at sign in', 'A cookie colour, fixed by CSS', 'A long password'], 1, 'Rotate.', 'A fresh id at sign in breaks any planted id.')
K.quiz('m', 'In the breach check using k-anonymity, what leaves the user’s computer?', ['The password', 'The full hash', 'The first 5 characters of the hash', 'Nothing at all'], 2, 'A short prefix.', 'Matching happens locally.')
K.quiz('m', 'Which ties together the Snowflake customer breaches of 2024?', ['A bug in Snowflake', 'Stolen passwords used on accounts without MFA', 'A power cut', 'A DNS outage'], 1, 'Infostealers and no MFA.', 'Mandiant reported about 165 notified organisations.')
K.quiz('h', 'Why is number matching added to push MFA?', ['It is faster', 'It stops people approving prompts they did not start', 'It saves battery', 'It replaces passwords'], 1, 'MFA fatigue.', 'The user must type the number shown at sign in.')
K.quiz('h', 'Which ATT&CK technique describes credential stuffing?', ['T1110.004', 'T1059', 'T1190', 'T1505.003'], 0, 'Brute force sub technique.', 'T1110.004 is credential stuffing.')
K.quiz('h', 'What should happen after a password reset is completed?', ['Nothing', 'End all other sessions and notify the user', 'Email the new password', 'Turn off MFA'], 1, 'Kick out anyone else.', 'Any attacker session must end too.')
K.quiz('x', 'In the style of an identity exam: what makes a passkey phishing resistant?', ['It is long', 'The signature is bound to the site’s origin and nothing typed can be relayed', 'It uses SMS', 'It changes daily'], 1, 'Origin binding.', 'The browser enforces the relying party id.')
K.quiz('x', 'What does TOTP use to make each code?', ['The user’s name', 'A shared secret and the current 30 second time step through HMAC', 'A random server message', 'The IP address'], 1, 'RFC 6238.', 'Both sides compute the same code.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A site has 2,000 accounts, 1,400 with MFA. What percent have no MFA?', '30', '600 / 2,000.', ['Without MFA: 600.', '600 / 2,000 = 0.3.', eq('30%')], check=30)
K.calc('e', 'A session id has 32 random bytes. How many random bits?', '256', '32 &times; 8.', ['One byte = 8 bits.', '32 &times; 8.', eq('256 bits')], check=256)
K.calc('e', 'TOTP codes change every 30 seconds. How many codes in one hour?', '120', '3,600 / 30.', ['Seconds in an hour: 3,600.', '/ 30.', eq('120')], check=120)
K.calc('m', 'A 6 digit code has how many possible values?', '1000000', '10^6.', ['Each digit: 10 choices.', '6 digits.', eq('1,000,000')], check=1000000)
K.calc('m', 'With 5 tries allowed per code, what is the chance of guessing a 6 digit code? Give it as a decimal.', '0.000005', '5 / 1,000,000.', ['Values: 1,000,000.', 'Tries: 5.', eq('0.000005')], check=0.000005)
K.calc('m', 'One address tried 600 accounts with a 99% failure rate. How many successes?', '6', '600 &times; 0.01.', ['Failures: 99%.', 'Successes: 1%.', eq('6')], check=6)
K.calc('h', 'A delay doubles after each failure, starting at 1 second after the first. Total waiting after 10 failures, in seconds?', '1023', '1 + 2 + ... + 512.', ['Delays: 2^0 to 2^9.', 'Sum = 2^10 &minus; 1.', eq('1,023 seconds')], check=1023)
K.calc('h', 'A 15 character password from 26 lower case letters only. How many bits is that, to 1 decimal place?', '70.5', '15 &times; log2(26).', ['log2(26) &asymp; 4.7004.', '&times; 15 &asymp; 70.51.', eq('&asymp; 70.5 bits')], check=70.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('nist_pw', 'e', 'A NIST style password checker',
         '<p>Write <code>ok_password(pw, has_mfa, blocklist)</code>. Return False if pw is shorter than 15 characters without MFA or shorter than 8 with MFA, or if pw lower cased is in blocklist. Otherwise True. Do not require digits or symbols.</p>',
         '''
def ok_password(pw, has_mfa, blocklist):
    # your code here
    pass
''', [('ok_password("short pw", True, set())', True), ('ok_password("short pw", False, set())', False),
      ('ok_password("Password123", True, {"password123"})', False), ('ok_password("a long sentence i like", False, set())', True)],
         '''
def ok_password(pw, has_mfa, blocklist):
    if len(pw) < (8 if has_mfa else 15):
        return False
    return pw.lower() not in blocklist
''', 'Pick the minimum by whether MFA is on, then check the blocklist.', '<p>Length and breach checks beat composition rules.</p>')
K.assign('stuff', 'm', 'Credential stuffing detector',
         '<p>Write <code>stuffers(events, min_accounts)</code>. events is a list of <code>(ip, user, ok)</code> where ok is True or False. Return the sorted list of IPs that tried at least min_accounts different users and had more failures than successes.</p>',
         '''
def stuffers(events, min_accounts):
    # your code here
    pass
''', [('stuffers([("a", "u1", False), ("a", "u2", False), ("a", "u3", True)], 3)', ['a']),
      ('stuffers([("b", "u1", True), ("b", "u2", True)], 2)', []), ('stuffers([], 1)', [])],
         '''
def stuffers(events, min_accounts):
    users, fails, oks = {}, {}, {}
    for ip, user, ok in events:
        users.setdefault(ip, set()).add(user)
        if ok:
            oks[ip] = oks.get(ip, 0) + 1
        else:
            fails[ip] = fails.get(ip, 0) + 1
    return sorted(ip for ip in users if len(users[ip]) >= min_accounts and fails.get(ip, 0) > oks.get(ip, 0))
''', 'Track distinct users, failures and successes per IP.', '<p>This is the core of a common SIEM rule for credential stuffing.</p>')

K.must('A07:2025', 'Authentication failures. Credential stuffing and infostealers. Snowflake 2024: about 165 organisations notified, accounts without MFA.')
K.must('Passwords', 'NIST SP 800-63B-4: at least 15 alone, 8 with MFA, allow 64 or more, no composition rules, no forced rotation, breach and common list checks, paste allowed.')
K.must('MFA', 'Any second factor beats none. SMS weakest (SIM swap). TOTP per RFC 6238. Push with number matching. Passkeys (WebAuthn, FIDO2) are phishing resistant.')
K.must('Sessions', '128 plus random bits, new id at sign in, HttpOnly Secure SameSite, idle and absolute timeouts, server side sign out, short lived JWTs with fixed algorithm.')
K.must('Detect and recover', 'Stuffing per address, failures then success, impossible travel, MFA denials, MFA changes. Single use expiring reset links, help desk verification, end all sessions after reset.')

T = K.topic(
    slug='eh-auth', topic='eh-auth', step=(3, 'Logins, design and watching', 'eh-w3', 'Authentication, secure design, integrity, logging, error handling and watching applications in production.', 'Defending web applications'),
    title='Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)', short='Authentication defence', badge='3.1', minutes=80,
    lead='How defenders keep accounts safe when passwords leak: NIST SP 800-63B-4 password rules, breach checks, MFA and passkeys, throttling, safe sessions, account recovery, setup with ready made tools, and detecting account attacks.',
    desc='authentication, A07:2025, credential stuffing, infostealer, Snowflake, NIST SP 800-63B-4, password length, breached passwords, Have I Been Pwned, k-anonymity, MFA, TOTP, RFC 6238, SMS, SIM swap, push fatigue, number matching, passkey, WebAuthn, FIDO2, throttling, lockout, session fixation, session timeout, JWT, account recovery, help desk, Keycloak, impossible travel',
    summary='Why sign in is targeted, modern password rules, MFA and passkeys, throttling, sessions, recovery, setup, detection and team roles.',
    keywords=['authentication', 'MFA', 'passkey', 'credential stuffing', 'session', 'NIST SP 800-63B-4'],
    recap='<p>Assume passwords leak: check them against breaches, add MFA and passkeys, throttle guesses, rotate and expire sessions, guard recovery, and watch sign in signals.</p>',
    added='2026-12-02')
