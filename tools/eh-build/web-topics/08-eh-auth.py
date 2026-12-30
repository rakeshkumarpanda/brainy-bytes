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
<h3>One key for everything</h3>
<p>Somebody has a very practical idea. For the front door, the bicycle, the cellar, the garden shed and the locker at the swimming pool they have locks fitted that all open with the same key. Only one on the key ring! Then the swimming pool has a break-in, and somebody makes copies of all the keys in the locker room. Nobody has touched the front door. And still it is open.</p>
<p>This is the most frequent story in this field, and it has nothing to do with clever people in hoods. A small forum about aquariums is robbed. In its list there is, &ldquo;ravi, sunshine2024.&rdquo; Then somebody tries this pair at 200 other places. The bank, the mailbox, the shop. At three of them it fits. This is called credential stuffing.</p>
<p>In 2024 it hit customers of a large data company, Snowflake. About 165 organisations were informed. The passwords had been collected by malicious programs on private computers. At Snowflake itself nothing was broken. The accounts concerned simply had only one lock, and somebody had the key.</p>
{risk('If a site accepts a password alone, allows unlimited guesses, or keeps sessions alive for ever, then passwords stolen or reused from elsewhere can take over accounts without any warning to the user.')}
{wwh('Authentication defence makes sure only the real person can sign in and keep a session, even when their password has leaked.',
     'Stolen and reused passwords are among the most common ways into systems, and a single missing second factor can expose an entire company’s data.',
     'Use modern password rules with breach checks, rate limits, multi factor authentication and ideally passkeys, safe sessions, and careful account recovery.')}
{viz('ehlogin')}
<h3>Is this Ravi</h3>
<p>In the animation somebody tries to log in as Ravi, with the right password. Four checks. With &ldquo;Password only&rdquo; the first one says nothing, because the attempts come from many addresses, one from each. The second says, &ldquo;The password is right.&rdquo; This is true! The third is not there. The fourth hands out a session. In the end somebody who is not Ravi is in Ravi&rsquo;s account, and no rule was broken.</p>
<p>This is a hard insight. A password does not prove who somebody is. It proves that they know a word. For a long time this was considered to be the same thing.</p>
<p>Now choose a one time code, and the attempt gets stuck at the third station. Then the most difficult case, a page that looks like the real one. The typed code gets passed on and is worthless. With the passkey it holds. Why this is so comes in the lesson after next.</p>
''', kw=['authentication', 'A07:2025', 'credential stuffing', 'password reuse', 'infostealer', 'Snowflake', 'UNC5537', 'Mandiant', 'account takeover', 'MFA'])

K.lesson('passwords', 'Passwords done right: NIST SP 800-63B-4', f'''
<h3>The advice that turned out to be wrong</h3>
<p>For twenty years it was said, &ldquo;At least eight characters, one capital letter, one digit, one special character, and a new one every 90 days.&rdquo; Everybody obeyed. And everybody did it in the same way. <code>Summer2023!</code>, and three months later <code>Autumn2023!</code>. Whoever wants to guess this does not have to be clever, they need a calendar.</p>
<p>The American standards institute NIST has reversed its advice, and in the version of 2025 it is stated clearly. Long is good. Complicated is unnecessary. Do not change it unless something has happened. And compare it with the lists of passwords that are already known.</p>
{run('pw_policy')}
<h3>Five passwords before the judge</h3>
<p><code>Tr0ub4dor&amp;3</code> looks impressive. On its own it is too short, eleven characters instead of fifteen. With a second factor it is all right. <code>correct horse battery staple</code> has no special character and no digit and gets through with ease. Four words, 28 characters, and one can remember it because one sees a horse.</p>
<p><code>password123</code> is refused although it is used with a second factor, since it is on the list. And <code>qwertyuiopasdfg</code> has fifteen characters, just enough. But it is the upper row of the keyboard and a piece of the middle one. Length does not help if somebody else has already had the same idea.</p>
{run('pwned_range')}
<h3>Asking without giving anything away</h3>
<p>How can one find out whether a password is on a list of stolen ones without telling the list the password? It is done like this. One turns the password into a long number that cannot be reversed. Of this number one sends only the first five characters. Back come all of the entries that begin with these five, several hundred of them. And one looks for oneself whether one&rsquo;s own is among them.</p>
<p>It is like ringing up a hotel and asking, &ldquo;Which guests do you have whose name begins with Ko?&rdquo; The hotel then does not know whom you are looking for.</p>
<p>In the example <code>password123</code> has been seen two and a half million times. These numbers are made up for the exercise, but the order of magnitude is realistic. <code>sunshine2024</code> 9,000 times. The long sentence at the bottom does not occur.</p>
{table(['Old habit', 'Current advice (NIST SP 800-63B-4)'], [
    ['8 characters minimum, mixed types required', '15 or more alone, 8 or more with MFA, no composition rules'],
    ['Change every 90 days', 'Change only when there is evidence of compromise'],
    ['Security questions', 'Do not use them'],
    ['Block pasting', 'Allow pasting and password managers'],
    ['Short maximum length', 'Allow at least 64 characters'],
    ['No breach check', 'Check against breached and common password lists']])}
<h3>Paste should be allowed</h3>
<p>One line of the table annoys people every day. Some pages forbid pasting into the password field, &ldquo;for reasons of security&rdquo;. What does this achieve? Whoever has a password manager with 30 random characters now has to type them in. After the second time they take <code>Summer2023!</code>. A well meant rule has made things worse. When you make a rule, always ask what people will do in order to get around it.</p>
{note('The breach check above uses k-anonymity. Only the first five characters of the password’s hash leave the computer, and the match happens locally, so the service never learns the password.', 'tip')}
''', kw=['NIST SP 800-63B-4', 'password length', 'passphrase', 'composition rules', 'password rotation', 'breached password', 'blocklist', 'Have I Been Pwned', 'k-anonymity', 'password manager'])

K.lesson('mfa', 'Second factors and passkeys', f'''
<h3>The bank card and the PIN</h3>
<p>At the cash machine you need two things, a card and a number. If somebody has only looked over your shoulder, then they lack the card. If somebody has only stolen the card, then they lack the number. This is what a second factor means. Something you know, and something you have.</p>
{run('totp')}
<h3>Where the six digits come from</h3>
<p>Many people think that the app on the telephone gets the code from the internet. It does not. It works on an aeroplane as well. When you set it up, a secret was exchanged, that was the square picture. Since then both sides have the same secret and the same clock. Every 30 seconds they calculate the same thing out of the two and arrive at the same digits.</p>
<p>The program does precisely this. For second 59 it gets 94287082. This is the number that is printed in the standard, and so we know that it is right. The example in the standard has eight digits, the apps on most telephones show six of them. A code that is valid for 30 seconds is worthless tomorrow. Whoever has stolen a list with it has stolen yesterday&rsquo;s newspaper.</p>
{show('passkey sign in in the browser', PASSKEY_JS, {3: 'The browser and device do the cryptography.', 6: 'Tied to this exact site, which is what stops phishing.', 7: 'The person unlocks with fingerprint, face or PIN.'}, 'javascript')}
<h3>Why a passkey does not fall for it</h3>
<p>Now comes the look alike page. Ravi gets an email, clicks, and sees a page that looks precisely like his bank. The address is slightly different. He types in his password, and then the six digits. The page passes on both to the real bank in the same second. The code was genuine and fresh. Ravi himself handed it over.</p>
<p>With a passkey this does not work, because Ravi does not have to notice anything. On his telephone there is a key that belongs to one address. The browser, not Ravi, says to the telephone, "We are at <code>ravis-bank.example.other</code>.&ldquo; And the telephone replies, &rdquo;I have nothing for that." It does not even ask. A human being can be deceived by a pretty page. The comparison of two addresses cannot.</p>
<p>And nothing that could be stolen is lying at the bank. There they only have the public half. If the bank is robbed, then the thief has a pile of locks without keys.</p>
{versus('Second factor options', ['', 'SMS code', 'App code (TOTP)', 'Push with number matching', 'Passkey or security key'], [
    ['Stops reused passwords', 'Yes', 'Yes', 'Yes', 'Yes'],
    ['Survives a look alike site', 'No', 'No', 'Mostly no', 'Yes'],
    ['Survives SIM swap', 'No', 'Yes', 'Yes', 'Yes'],
    ['Ease for users', 'Easy', 'Medium', 'Easy', 'Easiest once set up']],
    'Any second factor is far better than none. Passkeys are the goal.')}
<h3>Which one tomorrow</h3>
<p>If you have nothing today, then take what you can introduce quickest. A code by text message is not ideal, somebody can persuade the telephone company to hand over a number. And nevertheless it stops the great mass, because it cannot be done for 200 pages at the same time. Then work your way to the right, beginning with those who are allowed to do most.</p>
''', kw=['MFA', 'multi factor authentication', 'SMS', 'SIM swap', 'TOTP', 'RFC 6238', 'authenticator app', 'push fatigue', 'number matching', 'passkey', 'WebAuthn', 'FIDO2', 'security key', 'phishing resistant'])

K.lesson('throttle', 'Throttling, lockout and bot defence', f'''
<h3>The door that gets heavier</h3>
<p>Somebody is standing in front of a combination lock with four digits. 10,000 possibilities. If one can try one per second, then it takes less than three hours. If after three mistakes one has to wait for a minute, and then two, and then four, then it takes longer than a life.</p>
<p>This is throttling. It costs the honest person almost nothing. They have mistyped once, perhaps twice.</p>
{run('stuffing')}
<h3>40 accounts from one address</h3>
<p>Look at the first line. One address, 40 different accounts, 98 percent wrong. This is not an office in which 40 people have forgotten their password on the same morning. Somebody is working through a list there. ALERT.</p>
<p>In the second line is somebody with one single account and half of the attempts wrong. They are tired. The third gets it right each time. Notice that it is not the number of errors that decides but the number of accounts. Whoever only counts errors per account sees one error in each of the 40 accounts and thinks that everything is fine.</p>
{steps('Sign in throttling plan', ['Count failures per account and per address over sliding windows.',
       'After a few failures, add a growing delay and a challenge, not a permanent lock.',
       'Alert on one address trying many accounts, and on site wide failure spikes.',
       'Use the same message for unknown user and wrong password.',
       'Tell users about failed attempts and new device sign ins by email or app notification.',
       'Feed sign in events to the SIEM for the SOC to watch.'])}
<h3>Do not lock people out</h3>
<p>Someone could have the idea of closing an account completely after five errors. It sounds strict and safe. Now imagine somebody who does not want to break in but only to annoy. They type in a wrong password five times for each employee of a company. On Monday morning at eight nobody can work. The protection has become the weapon.</p>
<p>So make it heavier and not impossible. And the same message in every case. &ldquo;User name or password wrong.&rdquo; If with an unknown name it says, &ldquo;This user does not exist,&rdquo; then somebody can find out within an hour who is a customer with you. For a shop for shoes this is harmless. For an advice centre for addicts it is not.</p>
''', kw=['rate limiting', 'throttling', 'lockout', 'CAPTCHA', 'credential stuffing', 'device fingerprint', 'user enumeration', 'generic error message', 'new device alert'])

K.lesson('sessions', 'Sessions: ids, rotation and timeouts', f'''
<h3>The wristband at the festival</h3>
<p>At the entrance you show your ticket and your identity card. This takes a while. Then you get a wristband, and from then on nobody asks any more. The band replaces everything that you have shown before.</p>
<p>A session is this wristband. So it has to be as well protected as the password, for whoever has it is you.</p>
{run('session')}
<h3>An hour with a band</h3>
<p><code>old id still valid? False</code>. When logging in, there is a new band. Why? Because it could be that somebody gave you one beforehand. Imagine that somebody ties a band round your wrist in the queue whose number they know. If the checkpoint now only says, &ldquo;Ah, you already have one, I will activate it,&rdquo; then two people have the same band. So the old one is always cut off.</p>
<p>Then three points in time. Minute 10: valid. Minute 35: valid, since at 10 there was still movement. Minute 70: 35 minutes of nothing, the limit is 30. Over. Somebody has gone home and has left the computer in the library switched on.</p>
{show('rotating the session at sign in, in Java', JAVA_SESSION, {3: 'Invalidate the old session: no fixation.', 4: 'A fresh random id.', 6: 'Idle timeout.'}, 'java')}
{table(['Session control', 'Typical setting'], [
    ['Id strength', 'At least 128 random bits from a secure generator'],
    ['Rotation', 'New id at sign in and on privilege change'],
    ['Cookie flags', 'HttpOnly, Secure, SameSite=Lax, __Host- prefix'],
    ['Idle timeout', '15 to 30 minutes for sensitive apps, longer for low risk apps'],
    ['Absolute timeout', 'For example 8 to 12 hours, then sign in again'],
    ['Sign out', 'Delete the session on the server, not only the cookie'],
    ['JWT', 'Short expiry, fixed allowed algorithm, signature checked every time, revocation list']])}
<h3>Signing out</h3>
<p>Try it out with your own app. Copy the cookie, sign out, put the cookie back in. If you are inside again, then the button only cut the band off your wrist and did not strike the number off the list at the gate. This is more frequent than one would think.</p>
<p>With JWT it is a problem of its own. This is a band on which everything is printed, with a seal, and at the gate only the seal is looked at. There is no list. It is fast, and it has the disadvantage that one cannot call back a band. So let them be valid for only a quarter of an hour and hand out new ones.</p>
''', kw=['session', 'session id', 'session fixation', 'rotation', 'idle timeout', 'absolute timeout', 'sign out', 'JWT', 'token revocation', 'HttpOnly', 'Secure', 'SameSite'])

K.lesson('recovery', 'Account recovery and help desk safety', f'''
<h3>The spare key under the flowerpot</h3>
<p>A door with three locks, and under the flowerpot there is the key, in case somebody forgets theirs. Everybody has such a flowerpot. On the web it is called &ldquo;Forgot password&rdquo;.</p>
{steps('A safe forgot password flow', ['User asks for a reset. Show the same message whether the account exists or not.',
       'Send a single use link with a long random token to the email already on file.',
       'The token expires after a short time, for example 15 to 60 minutes.',
       'On use, ask for the new password and check it against the breach list.',
       'End every other session and notify the user on all known channels.',
       'Log the reset, and alert if many resets happen for one account or from one address.'])}
<h3>Walk along the way</h3>
<p>The link has a long random number, is only valid once, and after an hour not at all. It goes to the address that has been known for a long time, and never to one that has just been entered. And the page always says, &ldquo;If there is an account, then we have sent an email.&rdquo; No matter whether there is one.</p>
<p>The fifth step is often forgotten. If somebody had been in the account and you set a new password, then they are still in it! Their wristband is still valid. So a new password always cuts off all the bands.</p>
<h3>The friendly voice on the telephone</h3>
<p>&ldquo;Hello, this is Tom from sales. I am at the airport, my telephone is broken, and in ten minutes I have the most important presentation of the year. Could you quickly reset my code?&rdquo; In the background one hears announcements. The person at the help desk is a kind person. This is what they were hired for.</p>
<p>Several large companies have been hurt in this way in the last few years, with one single telephone call. No amount of training helps against kindness, and one should not want that either. What helps is a rule that takes the decision away from the person. &ldquo;I would like to help you. I am calling your manager now, she will confirm it to me, then it takes two minutes.&rdquo; It is always done like this, with the director as well. Then nobody has to be brave and nobody is offended.</p>
''', kw=['account recovery', 'forgot password', 'reset token', 'help desk', 'social engineering', 'MFA reset', 'verification', 'notification'])

K.lesson('setup', 'Setting it up', f'''
<h3>Do not build it yourself</h3>
<p>One builds a kitchen oneself, perhaps. One does not build a gas pipe oneself. Logging in is the gas pipe. There are finished ones, free of charge as well, which have been examined by thousands of people.</p>
{setup('Authentication building blocks', [
    ['Identity provider', 'Keycloak (open source, run with <code>docker run -p 8080:8080 quay.io/keycloak/keycloak start-dev</code> in a lab), or a cloud provider such as Entra ID, Okta or Auth0'],
    ['Passkeys in Python', '<code>pip install webauthn</code> (the py_webauthn library) for registration and verification'],
    ['Passkeys in Node.js', '<code>npm install @simplewebauthn/server @simplewebauthn/browser</code>'],
    ['Breach check', 'Have I Been Pwned Pwned Passwords range API: send the first 5 hex characters of the SHA-1 hash to <code>https://api.pwnedpasswords.com/range/ABCDE</code>'],
    ['Rate limiting', 'Django: django-axes. Express: express-rate-limit. Nginx: <code>limit_req_zone</code> on the sign in path'],
    ['Check it', 'Sign in, then look at the cookie flags in browser developer tools. Try a wrong password six times and confirm the delay and the alert']])}
<h3>In which order</h3>
<p>If you have an app with your own table of passwords, then go in small steps. First the check against known passwords, since it can be built in within one afternoon and helps immediately with every new password. Then the throttling. Then the second factor for everybody who is an administrator. Then the passkeys as an offer for all. &ldquo;Log in without a password from now on, with your fingerprint.&rdquo; Many people switch voluntarily because it is easier. This is a rare case in which the safer way is also the more comfortable one.</p>
''', kw=['setup', 'Keycloak', 'Entra ID', 'Okta', 'py_webauthn', 'SimpleWebAuthn', 'Pwned Passwords API', 'django-axes', 'express-rate-limit', 'limit_req_zone'])

K.lesson('detect', 'Detecting account attacks', f'''
<h3>Two countries in ten minutes</h3>
<p>At 9:02 Asha logs in from Pune. At 9:12 from Lisbon. No aeroplane is that fast. Either it is a tunnel that her company uses, or it is not Asha.</p>
{detect('Signals of account attacks', [
    ['One address, many accounts, mostly failures', 'Sign in logs, WAF, SIEM', 'Block or challenge the address, alert'],
    ['Many failures then a success for one account', 'Sign in logs', 'Treat as possible takeover, step up verification'],
    ['Impossible travel or new country and device', 'Identity provider risk reports', 'Require MFA again, notify the user'],
    ['Repeated MFA push denials', 'Identity provider logs', 'Contact the user, suspect password theft'],
    ['MFA method or recovery email changed', 'Account audit log', 'Notify on old channels, hold for review'],
    ['Many password resets from one address', 'Application logs', 'Rate limit and investigate']])}
<p>This signal has a poor reputation in some teams, since it often strikes falsely. The telephone goes through a different network from the computer, and suddenly one person is in two countries. So do not use it on its own. A new country, and a new device, and in addition the second factor was changed: these are three quiet signs that together are one loud one.</p>
<h3>The telephone that will not stop</h3>
<p>&ldquo;Would you like to log in?&rdquo; No. &ldquo;Would you like to log in?&rdquo; No. At three in the morning for the twentieth time. In the end some people press Yes so that they can sleep. This has really worked, in companies with very good technology.</p>
<p>Two remedies. With number matching there is a two-digit number on the screen that one has to type in. Whoever is lying in bed does not see it and so cannot confirm by mistake. And each &ldquo;No&rdquo; is a message to security. It means that somebody has the right password and is not the owner.</p>
{attck([
    ['Credential Access: brute force, credential stuffing (T1110.004)', 'Prevent: MFA, breach checks, throttling. Detect: failure patterns per address.'],
    ['Initial Access: valid accounts (T1078)', 'Prevent: passkeys. Detect: new device, impossible travel.'],
    ['Credential Access: MFA request generation (T1621)', 'Prevent: number matching, passkeys. Detect: repeated denials.'],
    ['Credential Access: steal web session cookie (T1539)', 'Prevent: HttpOnly, short sessions, device bound sessions where available.']])}
''', kw=['detection', 'impossible travel', 'new device', 'MFA fatigue', 'T1110.004', 'T1078', 'T1621', 'T1539', 'identity provider', 'SIEM'])

K.lesson('teams', 'Red, Blue and Purple on authentication', f'''
<h3>Ten wrong attempts</h3>
{teams('With written permission, reviews password rules, throttling, MFA coverage, session handling and recovery flows, and reports gaps such as accounts without MFA or reset tokens that never expire.',
       'Rolls out MFA and passkeys, breach checks and throttling, watches sign in signals in the SIEM, and runs a clear takeover response.',
       'Agrees a test, such as ten failed sign ins for a test account from a lab address, and checks the delay, the alert, the user notification and the SOC ticket all happen.')}
<p>An honest inspection. A test account, an address in the laboratory, ten wrong passwords at ten o&rsquo;clock. Then one goes through five questions with a stopwatch. After which attempt did it become slower? When did the alert come? Did the owner of the account get a message? Is there a ticket? And does it say in it what is to be done?</p>
<p>In one team the result was: slower after the fifth, alert after 40 seconds, ticket created. The message to the user had not come. It had been sent to an address that somebody had entered five years ago as a placeholder. This is what one does such tests for. Each part had worked on its own.</p>
{lab('In Juice Shop, look at its sign in and forgot password pages with the developer tools open, and list which controls from this chapter you can see, such as cookie flags and error messages. Then run Keycloak in Docker in your lab, turn on OTP and WebAuthn in a test realm, and sign in with an authenticator app.')}
''', kw=['red team', 'blue team', 'purple team', 'Juice Shop', 'Keycloak'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Long unique passwords in a password manager. MFA on, passkeys where offered.</p>',
    '<p>NIST style rules, breach checks, throttling with delays, session rotation and timeouts, safe resets.</p>',
    '<p>Passkey rollout, identity provider risk signals, SIEM rules for stuffing and MFA fatigue, help desk verification.</p>',
    '<p>Passwordless, phishing resistant identity for every user and admin, device bound sessions, continuous risk based access.</p>')}
{grow('Turn on MFA everywhere you can.', 'Build safe sign in, sessions and recovery.', 'Lead a passkey rollout and identity monitoring.')}
<h3>What a second factor brings</h3>
<p>A shop has 100,000 customers. From some robbery there is a list with a billion pairs. Suppose that 10 percent of our customers are in it with an email address, and that a quarter of these use the same password with us. This is 2,500 open accounts. Today. Without a mistake in our program.</p>
<p>Now the check against known passwords. Whoever logs in with one of these is asked for a new one. After three months 60 percent of them have been here, and 1,000 remain. Then the second factor, optional. Perhaps 30 percent use it, that leaves 700. If we require it for everything that costs money, and ask for confirmation by email with a new device, then of the 700 perhaps 20 remain with whom somebody has the mailbox as well.</p>
<p>From 2,500 to 20. None of the steps is an invention. All of them are in this chapter, and all of them together are perhaps three weeks of work.</p>
<h3>A second example: the cheese cellar in the Jura</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a village in the Jura there is a cellar belonging to a cooperative, in which 34 families let their cheese ripen. Each has its shelves. Whoever comes in says who they are and signs out what they take with them. For a long time there was a password at the door, a word. &ldquo;Marguerite.&rdquo; This was the name of a cow.</p>
<p>After eleven years everybody in three villages knew it. One autumn 19 wheels were missing. &ldquo;Somebody knew the word,&rdquo; said the cellar master, Odile Perrin. &ldquo;But which of 400 people, that I could not say. The word did not say it.&rdquo;</p>
<p>First they changed it. Every month a new word. After half a year it was hanging on a slip of paper beside the door, since nobody could remember it. Odile took the slip down and thought about it.</p>
<p>Now it goes like this. Each family has a brass token with a notch, and on the board inside hangs the counterpart. The two are held together, and they only fit in one single way. A number of people have asked whether one could not have a photo of the token on the telephone. No. &ldquo;Then I would have a word again,&rdquo; says Odile. &ldquo;Only a prettier one.&rdquo;</p>
<p>Whoever is in the cellar wears a coloured apron. When they go, they give it back, and it is hung up. In the evening the aprons are counted. In the past somebody would take theirs home. For weeks one could walk in with it, since everybody saw the apron and thought, &ldquo;Ah, one of us.&rdquo;</p>
<p>If somebody loses their token, then it gets difficult, and it is meant to be. Someone from another family has to come along who says, &ldquo;Yes, this is Baptiste.&rdquo; Last winter a young man stood there, soaking wet, in a hurry, very charming. His uncle had sent him, the token was at home, and the restaurant in Besançon was waiting for the cheese. Odile gave him a cup of coffee. &ldquo;While I call your uncle,&rdquo; she said. The uncle was at home. He did not have a nephew.</p>
<p>On the board it is also noted who tried their token on the wrong shelf. Once, that is the light. In one week in March there was the same notch on nine different shelves. It was a child who had found the token at the bus stop and thought it was a game. The token was cancelled that same evening. The child got a piece of cheese.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Our users are too lazy for a second factor.&rdquo; Asked in this way everybody says no. But the same people unlock their telephone with a finger eighty times a day and find this pleasant. They have nothing against proving who they are. They have something against typing. Offer them the finger instead of the password and not in addition to it, and the conversation runs differently.</p>
''', kw=['beginner', 'expert', 'passwordless'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down on a piece of paper, without looking anything up, your five most important accounts. For each of them note three things. Does this password exist somewhere else too? Is there a second factor? And what happens if you press &ldquo;Forgot password&rdquo;, where does the link go?</p>
<p>With almost everybody four out of five arrows lead to the same mailbox. So this is the real front door, and all the others are rooms behind it. If you want to do something for yourself today, then begin with the mailbox. Take a long password of its own, and a passkey if there is one.</p>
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
