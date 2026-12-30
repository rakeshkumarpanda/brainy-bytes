# Network and Systems 2.1: authentication. Checked against NIST SP 800-63B-4 (2025), RFC 4226 (HOTP) and RFC 6238
# (TOTP) test vectors, W3C WebAuthn Level 2, FIDO2 CTAP, RFC 4120 (Kerberos 5), RFC 6749 (OAuth 2.0), RFC 7636 (PKCE),
# OpenID Connect Core 1.0, SAML 2.0, RFC 7519 (JWT), RFC 8725 (JWT best practices), Medin (Kerberoasting, 2014).
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-authn')
K = Kit()

K.code('password_policy', r'''
# Modern password rules (NIST SP 800-63B): length, a breached list, and rate limiting
import hashlib
import math

breached = {"password", "123456", "qwerty123", "iloveyou", "Summer2024!", "qwerty123qwerty"}     # tiny stand in for real lists
breached_sha1 = {hashlib.sha1(w.encode()).hexdigest().upper() for w in breached}

def k_anonymity_check(pw):
    # like the Have I Been Pwned range API: send only the first 5 hex chars, compare the rest locally
    h = hashlib.sha1(pw.encode()).hexdigest().upper()
    prefix, suffix = h[:5], h[5:]
    bucket = [x[5:] for x in breached_sha1 if x.startswith(prefix)]          # what the server would return
    return suffix in bucket, prefix

def check(pw, only_factor=True):
    need = 15 if only_factor else 8
    if len(pw) < need:
        return f"too short: {len(pw)} < {need}"
    hit, prefix = k_anonymity_check(pw)
    if hit:
        return f"found in a breach (sent only {prefix} to the checker)"
    return "ok"

for pw in ["Summer2024!", "Tr0ub4dor&3", "correct horse battery staple", "qwerty123qwerty"]:
    print(f"{pw!r:32} -> {check(pw)}")

# Online guessing: rate limits make even short PINs survive
for label, tries in (("10 tries then lock", 10), ("100 tries per day for a year", 36500)):
    print(f"6 digit PIN, {label}: chance of success {tries / 10 ** 6:.4%}")
print("bits in a 4 word passphrase from a 7776 word list:", round(4 * math.log2(7776), 1))
''', long=True)

K.code('totp', r'''
# One time passwords: HOTP (RFC 4226) and TOTP (RFC 6238), checked against the RFC test vectors
import hashlib
import hmac
import struct

def hotp(secret, counter, digits=6, algo=hashlib.sha1):
    mac = hmac.new(secret, struct.pack(">Q", counter), algo).digest()   # HMAC of the 8 byte counter
    offset = mac[-1] & 0x0F                                             # dynamic truncation
    code = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF   # 31 bits
    return str(code % 10 ** digits).zfill(digits)

def totp(secret, unix_time, step=30, digits=6, algo=hashlib.sha1):
    return hotp(secret, unix_time // step, digits, algo)                # the counter is the time slot

key = b"12345678901234567890"
print("RFC 4226 HOTP, counter 0:", hotp(key, 0), "(expected 755224)")
print("RFC 4226 HOTP, counter 1:", hotp(key, 1), "(expected 287082)")
print("RFC 6238 TOTP SHA-1, t = 59:", totp(key, 59, digits=8), "(expected 94287082)")
key256 = b"12345678901234567890123456789012"
print("RFC 6238 TOTP SHA-256, t = 59:", totp(key256, 59, digits=8, algo=hashlib.sha256), "(expected 46119246)")

# The server accepts the current slot and one either side, to allow for clock drift
def verify(secret, code, now, window=1):
    return any(totp(secret, now + d * 30) == code for d in range(-window, window + 1))

now = 1_700_000_000
code = totp(key, now)
print("code", code, "accepted now:", verify(key, code, now), "| 25 s later:", verify(key, code, now + 25), "| 2 min later:", verify(key, code, now + 120))
print("chance a random guess hits one of 3 slots:", 3 / 10 ** 6)
''', long=True)

K.code('passkey', r'''
# Why passkeys stop phishing: the signature covers the website's origin, so a look alike site gets nothing useful
# Toy Schnorr signatures in a small group (from the zero knowledge chapter). Real passkeys use ECDSA P-256 or Ed25519.
import hashlib
import secrets

p = 1099511628443                        # toy safe prime, q = (p - 1) / 2 is prime
q = (p - 1) // 2
g = 4

def H(*parts):
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest(), "big") % q

# Registration: the authenticator makes a new key pair just for this site. The server keeps only the public key.
private = secrets.randbelow(q)
public = pow(g, private, p)
registered_origin = "https://bank.example"

def authenticator_sign(challenge, origin):
    # the browser, not the user, fills in the origin it is really talking to
    r = secrets.randbelow(q)
    t = pow(g, r, p)
    c = H(t, challenge, origin)
    return origin, t, (r + c * private) % q

def server_verify(challenge, response):
    origin, t, s = response
    if origin != registered_origin:
        return "rejected: signed for " + origin
    c = H(t, challenge, origin)
    return "accepted" if pow(g, s, p) == t * pow(public, c, p) % p else "rejected: bad signature"

challenge = secrets.token_hex(16)        # fresh random challenge from the real bank
print("user on the real site:", server_verify(challenge, authenticator_sign(challenge, "https://bank.example")))

# A phishing site relays the bank's challenge, but the browser signs the phishing origin
relayed = authenticator_sign(challenge, "https://bank-example.login.test")
print("phisher relays it:    ", server_verify(challenge, relayed))

# Changing the origin field after signing breaks the signature
origin, t, s = relayed
print("phisher edits origin: ", server_verify(challenge, ("https://bank.example", t, s)))
print("replay of an old login:", server_verify(secrets.token_hex(16), authenticator_sign(challenge, "https://bank.example")))
''', long=True)

K.code('kerberos', r'''
# Kerberos in miniature: a trusted KDC hands out tickets so passwords never cross the network
# Toy authenticated encryption from SHA-256 and HMAC. Real Kerberos uses AES (RFC 3962, RFC 8009).
import hashlib
import hmac
import json
import secrets

def stream(key, nonce, n):               # keystream: SHA-256 of key, nonce and a counter
    return b"".join(hashlib.sha256(key + nonce + i.to_bytes(4, "big")).digest() for i in range(n // 32 + 1))

def seal(key, obj):
    data = json.dumps(obj).encode()
    nonce = secrets.token_bytes(12)
    body = bytes(a ^ b for a, b in zip(data, stream(key, nonce, len(data))))
    return nonce + body + hmac.new(key, nonce + body, hashlib.sha256).digest()

def unseal(key, blob):
    nonce, body, tag = blob[:12], blob[12:-32], blob[-32:]
    if not hmac.compare_digest(tag, hmac.new(key, nonce + body, hashlib.sha256).digest()):
        raise ValueError("wrong key or tampered ticket")
    return json.loads(bytes(a ^ b for a, b in zip(body, stream(key, nonce, len(body)))))

def key_from_password(pw, salt):         # real Kerberos: PBKDF2 string to key
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 10000)

# Long term keys, known to the KDC only
asha_key = key_from_password("Correct-Horse-41", "EXAMPLE.ORGasha")
krbtgt_key = secrets.token_bytes(32)     # the KDC's own key. Stealing it allows "golden tickets".
files_key = secrets.token_bytes(32)      # the file server's key

# 1. AS exchange: Asha asks for a ticket granting ticket (TGT). No password is sent.
s1 = secrets.token_bytes(16).hex()
tgt = seal(krbtgt_key, {"user": "asha", "session": s1, "expires": 36000})
as_reply = seal(asha_key, {"session": s1})           # only someone with Asha's password can open this
s1_client = unseal(key_from_password("Correct-Horse-41", "EXAMPLE.ORGasha"), as_reply)["session"]
print("1. Asha opened the AS reply with her password: session key", s1_client[:8], "...")

# 2. TGS exchange: show the TGT and ask for a ticket to the file server
inside = unseal(krbtgt_key, tgt)                    # the KDC reads its own TGT
s2 = secrets.token_bytes(16).hex()
service_ticket = seal(files_key, {"user": inside["user"], "session": s2})
tgs_reply = seal(bytes.fromhex(inside["session"]), {"session": s2})
s2_client = unseal(bytes.fromhex(s1_client), tgs_reply)["session"]
print("2. Got a service ticket for the file server")

# 3. AP exchange: the file server opens the ticket with its own key, no call to the KDC needed
print("3. File server sees user:", unseal(files_key, service_ticket)["user"], "| shared session key matches:", unseal(files_key, service_ticket)["session"] == s2_client)

# A wrong password cannot open the AS reply
try:
    unseal(key_from_password("guess123", "EXAMPLE.ORGasha"), as_reply)
except ValueError as e:
    print("wrong password:", e)
''', long=True)

K.code('jwt_check', r'''
# JSON Web Tokens (RFC 7519): how they are signed and the checks a server must never skip
import base64
import hashlib
import hmac
import json

SECRET = b"server-side secret, 32+ random bytes in real life"

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

def make(claims):
    header = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    body = b64(json.dumps(claims).encode())
    sig = b64(hmac.new(SECRET, f"{header}.{body}".encode(), hashlib.sha256).digest())
    return f"{header}.{body}.{sig}"

def verify(token, now):
    try:
        header, body, sig = token.split(".")
    except ValueError:
        return "rejected: not three parts"
    if json.loads(unb64(header)).get("alg") != "HS256":
        return "rejected: unexpected algorithm"         # never let the token choose, e.g. "none"
    good = b64(hmac.new(SECRET, f"{header}.{body}".encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, good):
        return "rejected: bad signature"
    claims = json.loads(unb64(body))
    if claims["exp"] < now:
        return "rejected: expired"
    return f"accepted: user {claims['sub']}, role {claims['role']}"

now = 1_700_000_000
token = make({"sub": "asha", "role": "user", "exp": now + 900})
print("token:", token[:40], "...")
print("payload is only encoded, anyone can read it:", unb64(token.split(".")[1]).decode())
print("valid token:   ", verify(token, now))
h, b, s = token.split(".")
admin = b64(json.dumps({"sub": "asha", "role": "admin", "exp": now + 900}).encode())
print("role changed:  ", verify(f"{h}.{admin}.{s}", now))
none_header = b64(json.dumps({"alg": "none", "typ": "JWT"}).encode())
print("alg none trick:", verify(f"{none_header}.{admin}.", now))
print("after 15 min:  ", verify(token, now + 901))
''', long=True)

K.lesson('idea', 'Identification, authentication and authorisation', f'''
<h3>&ldquo;I am the new goalkeeper&rdquo;</h3>
<p>A young man comes to the sports ground in the evening and says to the caretaker: &ldquo;Good evening, I am Jonas, the new goalkeeper. Could you open the changing room for me?&rdquo; Three different things happen in the next minute, and usually nobody keeps them apart.</p>
<p>First he says who he is. That is a claim. It costs nothing, and anybody can make it. Then the caretaker wants a proof: &ldquo;Do you have your membership card?&rdquo; And when he has seen it, he thinks about what a goalkeeper is allowed to do. The changing room, yes. The cash box in the office, no.</p>
<p>Claim, proof, permission. In the language of computers these are called identification, authentication and authorisation. This chapter is about the middle one. The next chapter is about the last.</p>
{wwh('<b>Authentication</b> verifies a claimed identity using one or more factors: knowledge, possession or inherence. It is different from identification (the claim) and authorisation (the permissions).',
     'Every other control assumes the system knows who is asking. Weak authentication lets an attacker become a real user, and most monitoring then sees normal activity.',
     'Check a secret against a stored verifier (a slow salted hash), a code from a shared key (TOTP), a signature from a private key (passkeys), or a trusted third party’s statement (Kerberos tickets, OpenID Connect tokens, SAML assertions).')}
<h3>Three kinds of proof</h3>
<p>How can Jonas prove that he is Jonas? He can know something: the password that was agreed in the group on Tuesday. He can have something: the card or the key. He can be something: the caretaker recognises his face.</p>
<p>There are not many more ways. And each kind fails in its own way. What you know can be overheard. What you have can be stolen. What you are you cannot change if somebody has copied it. If you take two of the same kind, for example a password and the name of your first pet, somebody who listens well gets both. If you take two of different kinds, he has to listen and steal.</p>
{table(['Factor', 'Examples', 'Main risks'], [
    ['Something you know', 'Password, PIN, pass phrase', 'Guessing, reuse, phishing, breaches'],
    ['Something you have', 'Phone app, security key, smart card, SMS', 'Theft, SIM swap, relay through phishing'],
    ['Something you are', 'Fingerprint, face, iris, voice', 'Cannot be changed if leaked, false accepts, spoofing'],
    ['Context signals', 'Location, device, time, behaviour', 'Used to adjust risk, not as a factor on its own']])}
{src('NIST SP 800-63B-4, Digital Identity Guidelines: Authentication (2025), RFC 4226 (HOTP, 2005), RFC 6238 (TOTP, 2011), W3C Web Authentication Level 2 (2021), FIDO Alliance CTAP 2.1, RFC 4120 (Kerberos V5), RFC 6749 (OAuth 2.0), RFC 7636 (PKCE), OpenID Connect Core 1.0 (2014), OASIS SAML 2.0 (2005), RFC 7519 (JWT), RFC 8725 (JWT best current practices).')}
<h3>The oldest theft</h3>
<p>Passwords for computers have existed since 1961. A year later somebody printed out the list with all of them, because he wanted more time on the machine. This is not a joke, it is one of the first known cases. The problem is therefore almost exactly as old as the solution.</p>
''', kw=['authentication', 'identification', 'authorisation', 'factors', 'something you know', 'something you have', 'something you are', 'multi factor authentication', 'MFA', 'CTSS'])

K.lesson('passwords', 'Passwords done right', f'''
<h3>The lock on the school locker</h3>
<p>A school has lockers with number locks. The head teacher wants to make them safer and orders: everyone has to change their number on the first of every month. What happens? In September the number is 4711. In October it is 4712. In November 4713. In December half of the pupils have written it on the inside of their pencil case.</p>
<p>The rule was well meant and has made the lockers less safe. For twenty years companies did exactly the same with passwords. At least one capital letter, one number, one special character, and a new one every 90 days. The result was <code>Summer2024!</code>, and after that <code>Autumn2024!</code>. People do what they are ordered to do, and they do it as cheaply as possible.</p>
{wwh('<b>Password policy</b>: rules for choosing, checking, storing and limiting attempts on passwords.',
     'Passwords remain the most common first factor, and reuse plus phishing make them the most common way in.',
     'Require length (15 or more alone, 8 or more with MFA), block breached and common passwords, never force pointless changes, hash with Argon2id or bcrypt, rate limit and lock out gradually, and encourage password managers.')}
{table(['Old rule', 'Modern guidance (NIST SP 800-63B)', 'Why'], [
    ['Must contain upper, lower, digit, symbol', 'No composition rules, allow all characters', 'Rules create predictable patterns'],
    ['Change every 90 days', 'Change only on evidence of compromise', 'Forced changes lead to small, guessable edits'],
    ['Password hints and security questions', 'Not allowed', 'Answers are often public or guessable'],
    ['8 characters is enough', '15 or more alone, 8 or more with MFA', 'Length grows the space fastest'],
    ['Nothing about breaches', 'Block passwords found in breach lists', 'Attackers try those first']])}
<h3>What the new rules say</h3>
<p>They are shorter than the old ones. Long is better than complicated. Do not force anybody to change unless something has happened. And look whether the password is already on a list that every attacker has. That is it.</p>
{run('password_policy')}
<h3>Four candidates</h3>
<p><code>Summer2024!</code> obeys all the old rules and is still rejected, it has only 11 characters. The second one looks properly wild and is rejected for the same reason. The third consists of four ordinary words with spaces and is accepted. The fourth is long enough, but it is on the list of stolen ones.</p>
<p>How long is long enough? Four words, diced from a list of 7776, give 51.7 bits. That is about as many possibilities as if you tossed a coin 52 times in a row and somebody had to guess the whole sequence. And you can remember four words, if you make up a silly picture with them.</p>
<h3>Asking without giving anything away</h3>
<p>In the fourth line there is something strange: &ldquo;sent only A0DA5 to the checker&rdquo;. The program asks a service on the internet whether the password has been stolen. But if it sent the password there, it would have given it away in the very moment it asked.</p>
<p>Think of the lost property office. You have lost something valuable and do not want to say exactly what. So you ask: &ldquo;Could you show me everything that was found on line 5?&rdquo; You get a tray with several hundred things, look through it yourself, and go home. The man at the counter knows the line, nothing else.</p>
<p>The program sends five characters of a fingerprint. It gets back all the stolen ones that begin like this, several hundred, and compares them itself.</p>
{fxs(fx('Online guessing', 'P(success) = guesses allowed / size of the space', '6 digit PIN with 10 tries: 10 / 10<sup>6</sup> = 0.001%. 100 tries a day for a year: 3.65%.', key=True),
     fx('Pass phrase strength', 'bits = words &times; log<sub>2</sub>(list size)', '4 words from the 7776 word Diceware list: 4 &times; 12.92 = 51.7 bits. 6 words: 77.5 bits.', key=True),
     fx('k anonymity check', 'send SHA-1(password)[0:5], compare the other 35 hex characters locally', 'The server sees one of 16<sup>5</sup> = 1048576 buckets, each holding hundreds of real breached hashes.'))}
<h3>Why four digits are enough at the cash machine</h3>
<p>If length is so important, why does a bank card only have four digits? Because the machine counts. After three attempts the card is gone. The program shows it with six digits: with 10 attempts the chance of success is 0.001 percent. If somebody were allowed to try a hundred times a day, it would be 3.65 percent after a year, and with a thousand customers that is 36 open accounts.</p>
<p>So a short secret is fine as long as somebody is standing next to it and counting. If the thief can carry it home, as in the last chapter with the puzzle magazine, only the length helps.</p>
''', kw=['password policy', 'NIST SP 800-63B', 'length over complexity', 'breached passwords', 'k anonymity', 'Have I Been Pwned', 'credential stuffing', 'password manager', 'rate limiting', 'Diceware', 'pass phrase'])

K.lesson('mfa', 'One time codes and multi factor authentication', f'''
<h3>Two tear-off calendars</h3>
<p>Two sisters live in different cities and have bought the same tear-off calendar. For every day there is an odd word on the sheet. If one of them rings and asks for money, the other one says: &ldquo;Then tell me the word for today.&rdquo; Whoever does not have the calendar cannot know it. And yesterday&rsquo;s word is of no use today.</p>
<p>The code in your authenticator app works like this. When you set it up, you photographed a square pattern. That was the calendar. Since then your phone and the server have both had the same secret, and they no longer need to talk to each other. Both look at the clock and turn over to the same page. A new page every 30 seconds.</p>
{viz('cytotp')}
<h3>From the time to the code</h3>
<p>The animation takes the number of seconds since 1970, here 59. Divided by 30 this is page 1. Now the secret and the page number are mixed. Out come 32 bytes that nobody can predict who does not have the secret. Four of them are picked out, and which ones is decided by the last byte. That gives a big number, 746119246. Of this the last eight digits are used: 46119246.</p>
<p>Switch to 6 digits, and you see that nothing else happens than that fewer digits are read. Choose another time, and everything is different. That is also the reason why the code does not work if the clock in your phone is wrong.</p>
{wwh('<b>TOTP</b>: code = Truncate(HMAC(K, floor(t / 30))) mod 10<sup>digits</sup>. <b>HOTP</b> uses a counter instead of time.',
     'It blocks attacks that use only a stolen or guessed password, works offline on the phone, and needs no extra hardware.',
     'HMAC the 8 byte counter, take offset = last byte &amp; 0x0F, read 4 bytes there, clear the top bit, take the remainder mod 10<sup>6</sup>. Servers accept one slot either side for clock drift and block reuse of a code.')}
{run('totp')}
<h3>The last two lines</h3>
<p>The program compares its results with the numbers from the official rule book, and all four are right. Then it shows how generous the server is: the code is still valid 25 seconds later, two minutes later no longer. It accepts the page before and the page after, because clocks are never quite the same and people type slowly.</p>
<p>The chance of guessing it is three in a million. With five attempts it is fifteen in a million, and then the account is locked.</p>
{fxs(fx('HOTP', 'HOTP(K, C) = (DT(HMAC-SHA-1(K, C)) &amp; 0x7FFFFFFF) mod 10<sup>d</sup>', 'RFC 4226 key "12345678901234567890": C = 0 gives 755224, C = 1 gives 287082.', key=True),
     fx('TOTP', 'T = floor((t &minus; T<sub>0</sub>) / X), X = 30 s, then HOTP(K, T)', 'RFC 6238 SHA-256 at t = 59: T = 1, code 46119246 (8 digits).', key=True),
     fx('Guessing a code', 'P = window slots &times; tries / 10<sup>d</sup>', '3 slots, 1 try, 6 digits: 3 in a million. With 5 tries before lockout: 15 in a million.'))}
<h3>The friendly voice on the telephone</h3>
<p>Now the weak spot, and it is not in the mathematics. Somebody rings the sister: &ldquo;Hello, this is the bank for your sister, for the check we need today&rsquo;s word from the calendar.&rdquo; She reads it out. The caller puts down the phone, dials the other number and says the word.</p>
<p>A code that a person can read can also be passed on by this person. A copied login page asks for the password, asks for the code, and passes both on within the 30 seconds. The code was right and fresh. It just came from the wrong mouth.</p>
{table(['Second factor', 'Stops password reuse', 'Stops real time phishing', 'Main weakness'], [
    ['SMS code', 'Yes', 'No', 'SIM swap, interception'],
    ['Authenticator app (TOTP)', 'Yes', 'No', 'Relay through a fake page'],
    ['Push approval', 'Yes', 'No', 'Fatigue attacks'],
    ['Push with number matching', 'Yes', 'No (a fake page can show the number)', 'Relay still possible'],
    ['Passkey or security key (FIDO2)', 'Yes', 'Yes', 'Account recovery paths, lost devices']])}
<p>Read the third column. Four times &ldquo;no&rdquo;. For almost everything we have used so far as a second step. Only the last row has a &ldquo;yes&rdquo;, and it is the next lesson.</p>
<p>All the same: a code from an app stops everybody who has simply bought your password on a list. That is by far the larger group. Whoever has to choose between a code and nothing should take the code tonight.</p>
''', kw=['MFA', 'one time password', 'HOTP', 'TOTP', 'RFC 4226', 'RFC 6238', 'dynamic truncation', 'authenticator app', 'SMS', 'SIM swap', 'push notification', 'MFA fatigue', 'number matching', 'Uber 2022'])

K.lesson('passkeys', 'Passkeys: phishing resistant login', f'''
<h3>The signature on headed paper</h3>
<p>A lawyer signs a hundred letters a day. She has a rule: she only signs on paper that has the name of the recipient printed at the top. Somebody puts a sheet in front of her that looks like one from the bank, same colour, same logo. But at the top there is &ldquo;Bamk&rdquo;. She signs without looking closely, she is tired. The swindler takes the sheet to the real bank. The clerk looks at the top: &ldquo;This was signed for the Bamk. That is not us.&rdquo;</p>
<p>The lawyer did not notice the mistake. She did not need to. The name was on the sheet, and the signature covers the whole sheet.</p>
<p>This is a passkey. Your device has a secret number of its own for each website. When you log in, the website sends a random number, and the device signs it together with the address that is really at the top in the browser. You do not type in this address, and you cannot be talked into another one. The browser fills it in.</p>
{viz('cyphish')}
<h3>Go through all five options</h3>
<p>Start with &ldquo;Password only&rdquo;, and then go through the others in order. With the first four it ends badly each time. A tired person taps on &ldquo;yes&rdquo; when the phone rings for the tenth time at night. A number is typed over from the false page.</p>
<p>Then choose the passkey. The false page looks just as real, and the person is just as tired. It does not help. The sheet says the wrong name at the top.</p>
{wwh('<b>A passkey</b> is a FIDO2 / WebAuthn credential: a per site key pair, with the private key held by the user’s device and the public key stored by the site.',
     'It removes shared secrets from servers, stops credential stuffing, and is phishing resistant because signatures are bound to the real origin.',
     'Registration: the authenticator makes (sk, pk) for this relying party and returns pk. Login: the site sends a challenge, the browser builds client data with the challenge and origin, and the authenticator signs it after user verification.')}
{run('passkey')}
<h3>Four attempts at the counter</h3>
<p>On the real page: accepted. Passed on by the false page: rejected, &ldquo;signed for https://bank-example.login.test&rdquo;. Then the swindler crosses out the name and writes the right one over it. Rejected, because now the signature no longer fits the sheet. Then he takes a sheet from last week. Rejected as well, because each time there is a new random number on it.</p>
<p>There are three different reasons why it fails, and none of them depends on a person paying attention.</p>
{steps('A WebAuthn login', [
    'The site sends a fresh random challenge and its relying party ID (bank.example).',
    'The browser checks the page’s real origin matches that ID and builds client data: challenge, origin, type.',
    'The authenticator asks for a fingerprint, face or PIN, then signs the authenticator data and a hash of the client data.',
    'The site checks the signature with the stored public key, the challenge, the origin and a counter or flags.',
    'A phishing domain fails at step 2 or the site rejects the origin at step 4.'])}
<h3>And if they break into the bank</h3>
<p>With passwords there is a list at the bank, and if it is stolen, everybody has to do something. With passkeys the bank only has the public half. It can check signatures with it and make none. Whoever steals this list has stolen a pile of sample signatures that no pen in the world can copy.</p>
{note('Passkeys move the weak point to account recovery. If a lost passkey can be reset by email or SMS alone, attackers will target that path. Offer several passkeys or a recovery key, and protect recovery as strongly as login.', 'warn')}
<h3>The back door</h3>
<p>The note is about the point that most people forget. You can have the best lock in the world, and next to it there is a door labelled &ldquo;Lost your key?&rdquo; If a text message is enough there, then all that counts is the text message. So create a second passkey, on a second device, and put a recovery code in the drawer with the insurance papers.</p>
''', kw=['passkey', 'FIDO2', 'WebAuthn', 'CTAP', 'security key', 'public key authentication', 'challenge response', 'origin binding', 'phishing resistant', 'relying party', 'account recovery'])

K.lesson('sso', 'Single sign on: Kerberos, SAML, OAuth and OpenID Connect', f'''
<h3>The wristband at the fairground</h3>
<p>At the entrance of a big fairground there is a cash desk. You pay, show your student card, and get a wristband. For the rest of the day you never show your student card again. If you want to go on the big wheel, you go to a small booth, hold out the wristband and get a token for the big wheel. For the ghost train you get a different token.</p>
<p>The man at the big wheel has never seen your student card. He does not know your name either. He looks at whether the token is genuine and is for his ride. He does not have to ring the cash desk.</p>
<p>This is the idea behind single sign on, one login for everything. In many companies it is a system with the name Kerberos.</p>
{viz('cykerberos')}
<h3>Six steps, one password</h3>
<p>In the first two steps Asha goes to the cash desk. She proves that she knows her password without sending it. She gets the wristband, called TGT. In steps 3 and 4 she fetches a token for the file server with the wristband. In step 5 she gives it to the file server. It opens the token with its own key and knows who is standing there.</p>
<p>Switch to &ldquo;Kerberoasting attack&rdquo;. Anybody with a wristband is allowed to fetch tokens. And each token is locked with the password of the ride. If this one is <code>ferriswheel1</code>, you can try it out at home in peace. You know this from the last chapter: the puzzle with the solution at the back. What helps is long random passwords for services, which no human ever has to type.</p>
{run('kerberos')}
<h3>What went across the network</h3>
<p>Three lines with who gets what, and nowhere in them does the password appear. In the last line somebody tries it with a wrong password. He gets the answer from the cash desk like everybody else, but he cannot open it.</p>
<h3>The same thing on the web</h3>
<p>On websites it is called &ldquo;Log in with …&rdquo;. There is a cash desk that you trust, and many rides. There is a difference that costs many people a lot of time: OAuth and OpenID Connect sound alike. OAuth is a permission: &ldquo;This app may look into my calendar.&rdquo; OpenID Connect is an identity card: &ldquo;This is Asha.&rdquo; Whoever uses the first as if it were the second has built a gap.</p>
{table(['Protocol', 'Year', 'Main use', 'Token', 'Classic pitfall'], [
    ['Kerberos 5', '1993, RFC 4120 in 2005', 'Company networks, Active Directory', 'Tickets encrypted with service keys', 'Kerberoasting, golden tickets, clock skew'],
    ['SAML 2.0', '2005', 'Enterprise web SSO', 'Signed XML assertion', 'XML signature wrapping, golden SAML (used in the SolarWinds intrusion)'],
    ['OAuth 2.0', '2012', 'Delegated API access', 'Access token (often opaque or JWT)', 'Using it as login, open redirects, missing PKCE'],
    ['OpenID Connect', '2014', 'Login with an identity provider', 'ID token (signed JWT)', 'Not checking audience, issuer, nonce or expiry'],
    ['JWT', 'RFC 7519, 2015', 'Signed claims', 'header.payload.signature', 'alg none, key confusion, secrets in the payload']])}
<h3>The glass box with a seal</h3>
<p>The token on the web often is a so called JWT. Think of a small glass box with a seal. Everybody can look in and read: user asha, role user, valid until quarter past. Nobody can change anything without the seal breaking.</p>
{run('jwt_check')}
<p>The second line of the output shows the contents, without any key. So never put anything secret into it. The third is right. Then somebody changes the role: the seal is broken. Then somebody writes on the box &ldquo;This one does not need a seal&rdquo;. The program does not listen, because it has decided itself what it expects. Years ago several libraries did listen. At the end the box is too old.</p>
{fxs(fx('JWT', 'token = base64url(header) . base64url(payload) . base64url(Sign(key, header.payload))', 'The payload is only encoded, so anyone can read it. The signature stops changes, as the program shows.', key=True),
     fx('PKCE', 'code_challenge = base64url(SHA-256(code_verifier))', 'The app keeps the random verifier, so a stolen authorisation code cannot be exchanged without it.'))}
''', kw=['single sign on', 'SSO', 'Kerberos', 'KDC', 'TGT', 'service ticket', 'Active Directory', 'Kerberoasting', 'golden ticket', 'SAML', 'golden SAML', 'OAuth 2.0', 'access token', 'OpenID Connect', 'ID token', 'JWT', 'alg none', 'PKCE'])

K.lesson('biometrics', 'Biometrics and their error rates', f'''
<h3>The dog that knows the family</h3>
<p>A dog barks at strangers and lets the family through. One evening the uncle comes with a new hat and a beard. The dog barks. A week later a stranger comes who is wearing the uncle&rsquo;s old coat. The dog wags its tail.</p>
<p>Every recognition by the body has these two mistakes. It rejects the right one, or it accepts the wrong one. And you cannot get rid of both. If you train the dog to be stricter, the uncle has to wait outside more often. If you train it to be more friendly, more coats get in.</p>
{fxs(fx('False accept rate', 'FAR = impostor attempts accepted / impostor attempts', '3 accepts in 10000 impostor tries: FAR = 0.03%.', key=True),
     fx('False reject rate', 'FRR = genuine attempts rejected / genuine attempts', '50 rejects in 2000 genuine tries: FRR = 2.5%.', key=True),
     fx('Equal error rate', 'EER = the rate at the threshold where FAR = FRR', 'Lower is better. Raising the threshold lowers FAR and raises FRR.'),
     fx('Expected false accepts', 'E = attempts &times; FAR', 'A thief trying 5 random fingers against FAR 1/50000: 5/50000 = 0.01%.'))}
<h3>Do the sum with the numbers</h3>
<p>Out of 10,000 strangers 3 were let in, that is 0.03 percent. Out of 2000 genuine attempts 50 were turned away, that is 2.5 percent. This is how it is almost always set: better to bark once too often. Where the two curves cross there is a third number with which you can compare two systems.</p>
<h3>A face is not a secret</h3>
<p>You leave your fingerprint on every glass. Your face is on a hundred photos. If somebody has your password, you change it. If somebody has your fingerprint, you have nine more, and then it is over.</p>
<p>That is why your phone does it cleverly. The picture of your finger never leaves the device. It only opens a small safe inside the device, and in the safe there is the real key. So the finger does not replace the key. It replaces the tiresome typing.</p>
{note('A biometric is an identifier, not a secret: your face is in photos and your fingerprints are on every glass. Treat it as a convenient way to unlock a key held on the device, combined with a PIN fallback and attempt limits.', 'tip')}
''', kw=['biometrics', 'FAR', 'FRR', 'false accept rate', 'false reject rate', 'equal error rate', 'EER', 'liveness detection', 'Touch ID', 'Face ID', 'template', 'DPDP Act', 'BIPA'])

K.lesson('versus', 'Authentication methods compared', f'''
<h3>Three questions for every login</h3>
<p>You can sort everything in this chapter with three questions. Can somebody guess it? Can he steal it from the other side, if he breaks in there? Can he talk me into giving it to him?</p>
{versus('Login methods side by side', ['', 'Password', 'SMS code', 'TOTP app', 'Push', 'Passkey'], [
    ['Resists guessing', 'Only if long and rate limited', 'Yes', 'Yes', 'Yes', 'Yes'],
    ['Server breach leaks it', 'Hashes, crackable if weak', 'No long term secret', 'Shared secret on server', 'No', 'Only public keys'],
    ['Resists phishing relay', 'No', 'No', 'No', 'No', 'Yes, origin bound'],
    ['Other risks', 'Reuse, stuffing', 'SIM swap', 'Seed theft', 'Fatigue', 'Recovery paths'],
    ['NIST 800-63B view', 'Allowed with rules', 'Restricted', 'Allowed', 'Allowed', 'Phishing resistant']],
    'Move users to passkeys, keep TOTP as a fallback rather than SMS, and protect account recovery as strongly as login.')}
<p>Cover the last column and go through the rest. The first two questions have good answers almost everywhere by now. At the third question it says &ldquo;No&rdquo; four times. That is why the attackers have moved there. Today hardly anybody breaks a door open any more. They ring the bell and ask for the key.</p>
''', kw=['comparison', 'password', 'SMS', 'TOTP', 'push', 'passkey', 'phishing resistant MFA'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>How a shop assistant learns to look</h3>
<p>In the first week a shop assistant looks at whether the customer has money. In the second month she recognises a forged note by the paper. After five years she notices from the way somebody asks that something is wrong, although the note is genuine. All three look at the same thing.</p>
{ladder(
    '<p>Use long unique passwords in a manager, turn on MFA, prefer passkeys, and never type a code into a page you reached from an email link.</p>',
    '<p>NIST password rules and k anonymity checks, HOTP and TOTP maths, why codes can be relayed, WebAuthn origin binding, Kerberos tickets, OAuth versus OpenID Connect, JWT checks, FAR and FRR.</p>',
    '<p>OAuth mix up and redirect attacks, PKCE, SAML wrapping, Kerberos delegation and golden tickets, JWT key confusion, attestation, risk based authentication and recovery design.</p>',
    '<p>Formal proofs of OAuth and FIDO2, usable security research, password hardening (PHE), threshold and post quantum authenticators, and continuous behavioural authentication.</p>')}
{grow('Set up strong logins for yourself and explain each factor.',
      'Implement TOTP and JWT checks and trace Kerberos and OAuth flows.',
      'Find and fix subtle protocol and recovery flaws.')}
<p>If you want to take one step today, take the first one: a password manager, and passkeys wherever they are offered. It protects you more than knowing all the terms on the third rung.</p>
''', kw=['beginner', 'expert', 'OAuth mix up', 'SAML wrapping', 'Kerberos delegation', 'attestation', 'formal verification'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the rowing club in Piran</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the Slovenian coast there is a rowing club with 85 members. The boats are booked on a small website. There is one account for all of them, and the password is on the noticeboard next to the changing rooms: <code>rowing1957</code>.</p>
<p>One Sunday all the boats are booked for the whole summer, under the name &ldquo;Titanic&rdquo;. Probably a joke. Maja, who looks after the website, deletes 900 entries and thinks it over. The first idea of the board is to change the password every month. Maja asks where it would be written. &ldquo;On the noticeboard,&rdquo; says somebody, and they laugh.</p>
<p>So everyone gets their own account. Luka, the treasurer, wants to have a code sent by text message for his. Maja tells him about a neighbour whose number somebody had transferred to a different card, with a friendly call to the phone company. For three hours the neighbour wondered why he had no reception. In these three hours all his text messages went to somebody else.</p>
<p>They decide on passkeys. The older members are sceptical at first. Then the oldest of them, 78, holds his thumb on his phone, and he is in. &ldquo;And what is my password?&rdquo; he asks. &ldquo;You haven&rsquo;t got one,&rdquo; says Maja. He thinks that this is the first good thing he has heard about computers in a long time.</p>
<p>There is still the question of what happens if somebody loses their phone. The first draft says: a link by email. Maja crosses it out. That would be the noticeboard again, only somewhere else. Now it is like this: whoever has lost everything comes to the boathouse on Saturday, and two members who know them confirm it. In the first year this happened four times. It took ten minutes each time, and there was coffee.</p>
<h3>A wrong belief: &ldquo;I have the code on my phone, so nobody can trick me&rdquo;</h3>
<p>The code is a good second step. But look at what it proves: that somebody knows the word of the day. Not that he is on the right website, and not that you wanted this. If you type it into a copied page, you have opened the door yourself, within the 30 seconds, with the genuine word.</p>
<p>So the rule is not &ldquo;Never lose your phone&rdquo;. The rule is: never type a code into a page to which a message has brought you. Go there yourself, by typing in the address or with a bookmark. Or use a passkey. It checks the address for you, even when you are tired.</p>
<h3>What you should take with you</h3>
<ul><li>Claim, proof, permission are three things. This chapter was about the proof.</li><li>Two proofs of different kinds are worth more than two of the same kind.</li><li>Long instead of complicated, change it only when something has happened, and compare it with the list of stolen ones.</li><li>The code from the app comes from a shared secret and the clock. It can be read out, and so it can be passed on.</li><li>With a passkey the address is on the sheet that is signed. A false page gets a signature that is worth nothing.</li><li>Every door for &ldquo;I have lost my key&rdquo; has to be as good as the main door.</li></ul>
<p>Something for today: open the settings of your most important email account, because it is the one with which all the others can be reset. Look at what is written under &ldquo;Recovery&rdquo;. Is there an old phone number that you no longer have? A forgotten address from your school days? Clear up there first, and then create a passkey.</p>
{recap([
    '<b>Three steps</b>: identify, authenticate, authorise. Factors: know, have, are. MFA uses two kinds.',
    '<b>Passwords</b>: length over complexity (15 or more alone), block breached ones (k anonymity), no forced changes, Argon2id or bcrypt, rate limits.',
    '<b>TOTP</b>: HMAC(K, floor(t/30)), dynamic truncation, mod 10<sup>6</sup>. RFC vectors 755224 and 46119246. SMS, codes and push can be relayed.',
    '<b>Passkeys</b>: per site key pairs, challenge signed with the origin. Phishing resistant, breaches leak only public keys. Protect recovery.',
    '<b>Kerberos</b>: KDC, TGT, service tickets, no password on the wire. Kerberoasting and golden tickets.',
    '<b>Web SSO</b>: SAML assertions, OAuth for API access, OpenID Connect ID tokens for login, PKCE for apps. Pin JWT algorithms, check every claim.',
    '<b>Biometrics</b>: FAR, FRR, EER trade off by threshold. Keep templates on the device, use them to unlock a key.'],
    'Next, Network and Systems 2.2: access control models, from Bell-LaPadula to RBAC and ABAC.')}
{files('Three tasks: online guessing odds with lockout, HOTP from RFC 4226, and a JWT verifier that pins the algorithm and checks expiry.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which pair is two factor authentication?', ['Password and PIN', 'Password and a code from an authenticator app', 'Two passwords', 'User name and password'], 1, 'Different kinds.', 'Know plus have. A password and a PIN are both things you know.')
K.quiz('e', 'What does modern NIST guidance say about forced password changes every 90 days?', ['Required', 'Do not force them unless there is evidence of compromise', 'Change daily', 'Change yearly'], 1, 'Evidence based.', 'Forced changes produce small predictable edits.')
K.quiz('e', 'Why do passkeys stop phishing?', ['They are long', 'The browser signs the challenge together with the real site origin, so a fake site gets no valid signature', 'They expire quickly', 'They use SMS'], 1, 'Origin.', 'The user cannot be tricked into signing for the wrong site.')
K.quiz('e', 'Authentication answers', ['What may this user do?', 'Is this really the claimed user?', 'Where is the user?', 'Which server is busy?'], 1, 'Proof.', 'Authorisation comes after and decides permissions.')
K.quiz('m', 'Why is SMS a weak second factor?', ['Codes are short', 'Phone numbers can be moved to an attacker’s SIM, and codes can be phished', 'SMS is slow', 'It needs internet'], 1, 'SIM swap.', 'NIST lists SMS as a restricted authenticator.')
K.quiz('m', 'TOTP codes change every 30 seconds because', ['The phone battery', 'The counter is floor(Unix time / 30)', 'Servers reboot', 'HMAC is slow'], 1, 'Time slots.', 'Both sides compute the same slot number from their clocks.')
K.quiz('m', 'Credential stuffing works because', ['Passwords are short', 'People reuse the same password on many sites', 'MFA is broken', 'Hashes are fast'], 1, 'Reuse.', 'Passwords leaked from one site are tried on others. Unique passwords and MFA stop it.')
K.quiz('m', 'OAuth 2.0 on its own is designed for', ['Logging users in', 'Letting an app access an API on a user’s behalf', 'Encrypting disks', 'Firewall rules'], 1, 'Delegation.', 'OpenID Connect adds the ID token that says who the user is.')
K.quiz('m', 'What can anyone do with a JWT they intercept?', ['Nothing', 'Read its payload, because it is only base64url encoded', 'Change it freely', 'Decrypt the signature key'], 1, 'Encoded, not encrypted.', 'Never put secrets in a JWT payload. The signature prevents changes, not reading.')
K.quiz('h', 'What is Kerberoasting?', ['Overheating a KDC', 'Requesting service tickets and guessing the service account password offline from them', 'Replaying TGTs', 'Stealing smart cards'], 1, 'Offline.', 'Long random service passwords or managed service accounts stop it.')
K.quiz('h', 'Why must a JWT verifier pin the expected algorithm?', ['For speed', 'Otherwise an attacker can set alg to none or switch to a key confusion attack', 'Algorithms expire', 'To compress tokens'], 1, 'RFC 8725.', 'The token must not choose how it is checked.')
K.quiz('h', 'Raising a biometric threshold usually', ['Raises FAR and FRR', 'Lowers FAR and raises FRR', 'Lowers both', 'Changes nothing'], 1, 'Trade off.', 'Stricter matching rejects more impostors and more real users.')
K.quiz('h', 'What does PKCE protect in OAuth?', ['The password', 'The authorisation code, which is useless without the secret code verifier', 'The refresh token', 'TLS'], 1, 'RFC 7636.', 'An app that intercepts the code cannot redeem it.')
K.quiz('x', 'In the style of an MIT 6.858 question: number matching stops push fatigue but not a real time phishing proxy. Why?', ['It does', 'The proxy page shows the real number from the bank’s login page, and the user types it into the app as asked', 'Numbers are short', 'Apps are offline'], 1, 'Relay.', 'Only origin bound methods (FIDO2) break the relay, because the browser, not the user, reports the origin.')
K.quiz('x', 'In the style of an IIT Bombay security exam: in Kerberos, why does the AS reply encrypt the session key with the user’s long term key, and the TGT with krbtgt?', ['For speed', 'Only the real user can open the session key, and only the KDC can read or change the TGT', 'To save bandwidth', 'Because of TLS'], 1, 'Two audiences.', 'Each part is readable only by the party that needs it, which is the whole design of tickets.')

K.calc('e', 'A 6 digit PIN allows 10 tries before lockout. What is the chance of guessing it, in millionths?', '10', '10 / 10<sup>6</sup>.', ['10<sup>6</sup> possible PINs.', '10 tries.', eq('10 in a million')], check=10)
K.calc('e', 'How many different 6 digit codes are there?', '1000000', '10<sup>6</sup>.', ['Each digit 0 to 9.', '10<sup>6</sup>.', eq('1000000')], check=10 ** 6)
K.calc('e', 'Unix time t = 59 with 30 second slots. What is the TOTP counter T?', '1', 'floor(59 / 30).', ['59 / 30 = 1.97.', 'Round down.', eq('T = 1')], check=59 // 30)
K.calc('m', 'Unix time 1234567890. What is the TOTP counter T?', '41152263', 'floor(t / 30).', ['1234567890 / 30 = 41152263.0.', 'Round down.', eq('T = 41152263')], check=1234567890 // 30)
K.calc('m', 'Dynamic truncation: the last HMAC byte is 0x5A. What is the offset?', '10', '0x5A &amp; 0x0F.', ['0x5A = 0101 1010.', 'Low 4 bits 1010 = 10.', eq('offset 10')], check=0x5A & 0x0F)
K.calc('m', 'A Diceware pass phrase of 6 words from 7776 words has how many bits? Round to a whole number.', '78', '6 &times; log<sub>2</sub> 7776.', ['log<sub>2</sub> 7776 = 12.925.', '&times; 6 = 77.5.', eq('about 78 bits')], check=round(6 * __import__('math').log2(7776)))
K.calc('m', 'How many k anonymity buckets do 5 hex characters give?', '1048576', '16<sup>5</sup>.', ['Each hex character has 16 values.', '16<sup>5</sup> = 2<sup>20</sup>.', eq('1048576')], check=16 ** 5)
K.calc('m', 'A server accepts the TOTP slot before, now and after, and allows 5 tries. Chance a random guesser wins, in millionths, with 6 digits?', '15', '3 &times; 5 / 10<sup>6</sup>.', ['3 valid codes at any time.', '5 tries.', eq('15 in a million')], check=3 * 5)
K.calc('h', 'An impostor test: 3 accepts out of 10000 tries. What is the FAR in hundredths of a percent?', '3', '3 / 10000 = 0.03%.', ['3 / 10000 = 0.0003.', '= 0.03% = 3 hundredths of a percent.', eq('0.03%')], check=3)
K.calc('h', 'A genuine user test: 50 rejects out of 2000 tries. What is the FRR in percent?', '2.5', '50 / 2000.', ['50 / 2000 = 0.025.', '= 2.5%.', eq('FRR = 2.5%')], check=round(50 / 2000 * 100, 1))
K.calc('h', '100 online guesses a day for a year against a 6 digit PIN. Chance of success in percent?', '3.65', '36500 / 10<sup>6</sup>.', ['365 &times; 100 = 36500.', '36500 / 10<sup>6</sup> = 0.0365.', eq('3.65%')], check=round(36500 / 10 ** 6 * 100, 2))
K.calc('h', 'Kerberos allows 5 minutes of clock skew. How many seconds is that?', '300', '5 &times; 60.', ['Authenticators older than this are rejected.', '5 &times; 60.', eq('300 s')], check=5 * 60)
K.calc('x', 'A thief tries 5 fingers against a sensor with FAR 1 in 50000. What is the chance of a false accept, in millionths? Round to a whole number.', '100', '5 / 50000.', ['5 / 50000 = 0.0001.', '= 100 in a million.', eq('100')], check=round(5 / 50000 * 10 ** 6))
K.calc('x', 'An 8 digit TOTP truncates a 31 bit number. How many bits of that number can a code hold at most? Round down to a whole number.', '26', 'log<sub>2</sub>(10<sup>8</sup>).', ['10<sup>8</sup> codes.', 'log<sub>2</sub> 10<sup>8</sup> = 26.6.', eq('26 bits')], check=int(__import__('math').log2(10 ** 8)))

K.assign('guess_odds', 'e', 'Online guessing odds',
         '<p>Write <code>guess_odds(tries, digits)</code> that returns the chance of guessing a random numeric code of the given length within the number of tries: tries / 10<sup>digits</sup>, but never more than 1.</p>',
         '''
def guess_odds(tries, digits):
    # your code here
    pass
''', [('guess_odds(10, 6)', 1e-05), ('guess_odds(3, 4)', 0.0003), ('guess_odds(2000, 3)', 1)],
         '''
def guess_odds(tries, digits):
    return min(1, tries / 10 ** digits)
''', 'Divide, then cap with min(1, ...).', '<p>Lockouts turn a tiny 4 digit space into a strong control. Offline, the same space falls in microseconds.</p>')
K.assign('hotp', 'm', 'HOTP from RFC 4226',
         '<p>Write <code>hotp(secret, counter, digits)</code>. <code>secret</code> is a text string. Compute HMAC-SHA-1 of the counter as 8 big endian bytes, take offset = last byte &amp; 0x0F, read 4 bytes from there as a big endian number, clear the top bit (&amp; 0x7FFFFFFF), take the remainder mod 10<sup>digits</sup>, and return it as a string padded with zeros.</p>',
         '''
import hashlib
import hmac
import struct

def hotp(secret, counter, digits):
    # your code here
    pass
''', [('hotp("12345678901234567890", 0, 6)', '755224'), ('hotp("12345678901234567890", 1, 6)', '287082'), ('hotp("12345678901234567890", 9, 6)', '520489')],
         '''
import hashlib
import hmac
import struct

def hotp(secret, counter, digits):
    mac = hmac.new(secret.encode(), struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    code = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF
    return str(code % 10 ** digits).zfill(digits)
''', 'struct.pack(">Q", counter) gives 8 big endian bytes. int.from_bytes(..., "big") reads the 4 bytes.', '<p>These are the RFC 4226 test values. TOTP is the same function with counter = Unix time // 30.</p>')
K.assign('jwt_verify', 'h', 'A safe JWT verifier',
         '<p>Write <code>jwt_verify(token, secret, now)</code> for HS256 tokens. Split into header, payload and signature. Return None if the header’s alg is not "HS256", if the base64url HMAC-SHA-256 of "header.payload" with <code>secret</code> (text) does not equal the signature (use <code>hmac.compare_digest</code>), or if the payload’s exp is less than now. Otherwise return the payload’s sub.</p>',
         '''
import base64
import hashlib
import hmac
import json

def jwt_verify(token, secret, now):
    # your code here
    pass
''', [('jwt_verify("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhc2hhIiwiZXhwIjoyMDAwfQ.5bD7oiqVcBUVub0e5wzgVySQX-Ssuo2FG6iyXMKsOg4", "k3y", 1500)', 'asha'),
      ('jwt_verify("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJyYXZpIiwiZXhwIjoxMDAwfQ.DdSAkRRs5h6rdcwu7AG77uA5vM-L9RkEeQHE9hPtb1Y", "k3y", 1500)', None),
      ('jwt_verify("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhc2hhIiwiZXhwIjoyMDAwfQ.sYpIBzuiHElL370LtCS2tMuKywvLyzYL6XCeLC4h2R4", "k3y", 1500)', None),
      ('jwt_verify("eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0.eyJzdWIiOiJldmUiLCJleHAiOjIwMDB9.", "k3y", 1500)', None)],
         '''
import base64
import hashlib
import hmac
import json

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

def jwt_verify(token, secret, now):
    header, payload, sig = token.split(".")
    if json.loads(unb64(header)).get("alg") != "HS256":
        return None
    good = b64(hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, good):
        return None
    claims = json.loads(unb64(payload))
    if claims["exp"] < now:
        return None
    return claims["sub"]
''', 'Add back the "=" padding before base64url decoding. Check alg first, then the signature, then exp.', '<p>The four tests are a valid token, an expired one, one signed with a different key, and an alg none forgery. Real verifiers also check iss, aud and nbf.</p>')

K.must('Basics', 'Identify, authenticate, authorise. Factors: know, have, are. MFA = two kinds. Passwords since CTSS 1961.')
K.must('Passwords', 'NIST 800-63B: length (15 alone, 8 with MFA), no composition rules, no forced changes, block breached (k anonymity, 16<sup>5</sup> buckets), rate limit.')
K.must('OTP', 'HOTP = DT(HMAC-SHA1(K, C)) &amp; 0x7FFFFFFF mod 10<sup>6</sup> (RFC 4226). TOTP C = floor(t/30) (RFC 6238). SMS restricted, push fatigue.')
K.must('Passkeys', 'FIDO2 / WebAuthn. Per site key pair, sign challenge + origin. Phishing resistant, breach leaks only public keys. Guard recovery.')
K.must('SSO', 'Kerberos: KDC, TGT, tickets, 5 min skew, Kerberoasting, golden ticket. SAML 2.0. OAuth 2.0 (access), OIDC (ID token), PKCE.')
K.must('JWT and biometrics', 'header.payload.sig, payload readable. Pin alg, check exp, iss, aud. FAR, FRR, EER, keep templates on device.')

T = K.topic(
    slug='cy-authn', topic='cy-authn', step=(2, 'Identity and access', 'cy-s2', 'How systems prove who you are, from passwords and MFA to passkeys and Kerberos, and how they decide what you may do.', 'Intermediate'),
    title='Authentication: passwords, MFA, passkeys and single sign on', short='Authentication', badge='2.1', minutes=85,
    lead='How systems prove who you are: factors, NIST password rules with breach checks by k anonymity, HOTP and TOTP built from the RFCs, why SMS, codes and push can be phished, passkeys and origin binding, Kerberos tickets and Kerberoasting, SAML, OAuth, OpenID Connect and JWT pitfalls, and biometric error rates.',
    desc='authentication, identification, authorisation, factors, MFA, two factor, password policy, NIST SP 800-63B, breached passwords, k anonymity, credential stuffing, password manager, HOTP, TOTP, RFC 4226, RFC 6238, authenticator app, SMS, SIM swap, push fatigue, number matching, passkey, FIDO2, WebAuthn, phishing resistant, Kerberos, KDC, TGT, Kerberoasting, golden ticket, Active Directory, SAML, OAuth 2.0, OpenID Connect, ID token, PKCE, JWT, alg none, biometrics, FAR, FRR, equal error rate',
    summary='factors, password rules, TOTP, phishing and passkeys, Kerberos, SAML, OAuth and OpenID Connect, JWT, biometrics.',
    keywords=['authentication', 'MFA', 'TOTP', 'passkey', 'WebAuthn', 'Kerberos', 'OAuth', 'OpenID Connect', 'JWT', 'biometrics'],
    recap='<p>Strong authentication means proofs that cannot be guessed, reused after a breach or phished. Passkeys meet all three, and single sign on carries one strong login to many services.</p>',
    added='2026-11-15')
