# Authentication 2.1: WebAuthn. Checked against W3C Web Authentication Level 3 (W3C Recommendation, 25 August 2026),
# FIDO2 CTAP 2.2, the WebAuthn data structures (clientDataJSON with type, challenge and origin, authenticatorData with
# a 32 byte rpIdHash, a flags byte UP 0x01, UV 0x04, BE 0x08, BS 0x10, AT 0x40, ED 0x80, and a 4 byte signature
# counter), and the MDN Web Authentication API pages for navigator.credentials.create() and get(). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std

chapter('zt-webauthn')
K = Kit()

K.code('verify', r'''
# What a server checks in clientDataJSON before it even looks at the signature
import json, base64

def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

challenge = b64url(b"server-made-random-challenge-0042")   # the server made this and remembers it
EXPECTED_ORIGIN = "https://login.example"

def check(client_data_json):
    c = json.loads(client_data_json)
    if c["type"] != "webauthn.get":
        return "wrong ceremony type"
    if c["challenge"] != challenge:
        return "challenge does not match (replay or mix up)"
    if c["origin"] != EXPECTED_ORIGIN:
        return "wrong origin: " + c["origin"]
    return "ok, now verify the signature"

real = json.dumps({"type": "webauthn.get", "challenge": challenge, "origin": "https://login.example"})
fake = json.dumps({"type": "webauthn.get", "challenge": challenge, "origin": "https://login-example.test"})
old = json.dumps({"type": "webauthn.get", "challenge": b64url(b"yesterday"), "origin": "https://login.example"})
for name, cd in [("real site", real), ("look alike site", fake), ("replayed", old)]:
    print(f"{name:16} {check(cd)}")
''')

K.lesson('what', 'What WebAuthn is', f'''
{talk('WebAuthn, short for Web Authentication, is a web standard from the W3C that lets websites sign you in with public key cryptography instead of a shared secret. It is the browser half of FIDO2. The other half, CTAP, lets the browser talk to an authenticator, which can be your phone, your laptop’s fingerprint reader or a small USB or NFC security key. When you register, the authenticator makes a new key pair just for that website. The private key stays inside the authenticator. The website only keeps the public key. When you sign in, the website sends a random challenge, the authenticator signs it after you touch it or show your face, and the website checks the signature with the public key. Level 3 of the standard became a W3C Recommendation on 25 August 2026.')}
{wwh('A web standard for signing in with a key pair made for each website. The private key never leaves your device.',
     'Passwords can be guessed, reused and phished. A WebAuthn key is unique per site, cannot be reused, and only works on the real website.',
     'Register: the device makes a key pair and sends the public key. Sign in: the site sends a challenge, the device signs it, the site verifies.')}
{scene('a wax seal ring', '<p>In old times, a king sealed letters with a ring. Everyone knew the shape of the seal, so they could check it, but only the king had the ring. WebAuthn gives you a different ring for every website, kept safe in your phone, and the website only knows the shape of your seal.</p>')}
{std([
    ['W3C WebAuthn Level 2', 'Apr 2021', 'Widely supported browser API'],
    ['W3C WebAuthn Level 3', 'Recommendation 25 Aug 2026', 'Hybrid transports, related origins, conditional create, PRF and more'],
    ['FIDO2 CTAP 2.2', 'FIDO Alliance', 'How browsers and operating systems talk to authenticators'],
    ['NIST SP 800-63B-4', 'Jul 2025', 'Counts WebAuthn as phishing resistant']])}
''', kw=['WebAuthn', 'FIDO2', 'CTAP', 'W3C', 'Level 3', 'public key credential', 'authenticator', 'security key'])

K.lesson('ceremony', 'The two ceremonies: registration and authentication', f'''
{talk('WebAuthn calls each exchange a ceremony. In registration, the website calls navigator.credentials.create with a challenge, its own name called the relying party ID, and the user’s ID. The authenticator asks the user to confirm, makes a key pair for that relying party ID, and returns the public key with a credential ID. In authentication, the website calls navigator.credentials.get with a new challenge. The authenticator finds the key for this relying party ID, asks the user to confirm, and signs the challenge together with data about the request. The website checks everything and the signature.')}
{flow('Authentication ceremony, step by step', [
    ('Browser', 'Server', 'I want to sign in as ana'),
    ('Server', 'Browser', 'A fresh random challenge, the relying party ID login.example, allowed credential IDs'),
    ('Browser', 'Authenticator', 'Please sign for login.example. The browser adds the real origin it is showing'),
    ('Authenticator', 'User', 'Touch the key or show your face or fingerprint (user presence and verification)'),
    ('Authenticator', 'Browser', 'authenticatorData, signature, credential ID'),
    ('Browser', 'Server', 'clientDataJSON, authenticatorData, signature'),
    ('Server', 'Server', 'Check type, challenge, origin, rpIdHash, flags, counter, then the signature with the stored public key')])}
{viz('ztwebauthn')}
''', kw=['registration ceremony', 'authentication ceremony', 'navigator.credentials.create', 'navigator.credentials.get', 'challenge', 'relying party ID', 'rpId', 'credential ID'])

K.lesson('phish', 'Why phishing fails against WebAuthn', f'''
{talk('Here is the clever part. The browser, not the user, writes the real web address into the signed data, in a field called origin, and it only lets a key be used on its own relying party ID. If you are tricked onto login-example.test, the browser says the origin is login-example.test, and your authenticator has no key for that site at all. Even if a fake site could relay the request, the signature would carry the wrong origin and the real server would reject it. A person can be fooled by a look alike address. The browser cannot. That is what phishing resistant means.')}
{run('verify')}
{risk('With passwords and one time codes, a fake page can collect what you type and pass it on in real time. Ready made phishing kits do exactly this, which is why NIST treats only origin bound methods such as WebAuthn as phishing resistant.')}
{note('The server must compare origin and rpIdHash exactly. Skipping these checks throws away the phishing resistance.', 'warn')}
''', kw=['phishing resistance', 'origin binding', 'clientDataJSON', 'look alike domain', 'relay attack', 'adversary in the middle'])

K.lesson('data', 'Inside authenticatorData', f'''
{talk('The authenticator returns a small binary record called authenticatorData. The first 32 bytes are the SHA-256 hash of the relying party ID, so the server can check the key was used for the right site. Then one byte of flags. Bit UP means a user was present, for example touched the key. Bit UV means the user was verified, with a PIN, fingerprint or face. Bit BE says the credential can be backed up, which is true for synced passkeys, and BS says it is backed up right now. Then four bytes of a signature counter. The program decodes a made up record.')}
{table(['Flag', 'Bit value', 'Meaning'], [
    ['UP', '0x01', 'User present: someone touched or tapped'],
    ['UV', '0x04', 'User verified: PIN, fingerprint or face'],
    ['BE', '0x08', 'Backup eligible: the key may sync (a synced passkey)'],
    ['BS', '0x10', 'Backup state: the key is backed up now'],
    ['AT', '0x40', 'Attested credential data follows (at registration)'],
    ['ED', '0x80', 'Extension data follows']])}
{poly('authdata', 'Decode the flags and counter of authenticatorData', py=r"""
import hashlib

rp_id = "login.example"
auth_data = hashlib.sha256(rp_id.encode()).digest() + bytes([0x1D]) + (7).to_bytes(4, "big")

rp_hash, flags, counter = auth_data[:32], auth_data[32], int.from_bytes(auth_data[33:37], "big")
print("length:", len(auth_data), "bytes")
print("rpIdHash ok:", rp_hash == hashlib.sha256(b"login.example").digest())
print("rpIdHash for a look alike:", rp_hash == hashlib.sha256(b"login-example.test").digest())
for name, bit in [("UP", 0x01), ("UV", 0x04), ("BE", 0x08), ("BS", 0x10), ("AT", 0x40)]:
    print(f"{name}: {'yes' if flags & bit else 'no'}")
print("sign count:", counter)
""", js=r"""
async function sha256(text) {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
}
const same = (a, b) => a.length === b.length && a.every((v, i) => v === b[i]);

async function main() {
  const authData = new Uint8Array(37);
  authData.set(await sha256("login.example"), 0);
  authData[32] = 0x1d;
  new DataView(authData.buffer).setUint32(33, 7);

  const rpHash = authData.slice(0, 32), flags = authData[32];
  const counter = new DataView(authData.buffer).getUint32(33);
  console.log("length:", authData.length, "bytes");
  console.log("rpIdHash ok:", same(rpHash, await sha256("login.example")) ? "True" : "False");
  console.log("rpIdHash for a look alike:", same(rpHash, await sha256("login-example.test")) ? "True" : "False");
  for (const [name, bit] of [["UP", 0x01], ["UV", 0x04], ["BE", 0x08], ["BS", 0x10], ["AT", 0x40]]) {
    console.log(`${name}: ${flags & bit ? "yes" : "no"}`);
  }
  console.log("sign count:", counter);
}
main();
""", ts=r"""
async function sha256(text: string): Promise<Uint8Array> {
  return new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
}
const same = (a: Uint8Array, b: Uint8Array): boolean => a.length === b.length && a.every((v, i) => v === b[i]);

async function main(): Promise<void> {
  const authData = new Uint8Array(37);
  authData.set(await sha256("login.example"), 0);
  authData[32] = 0x1d;
  new DataView(authData.buffer).setUint32(33, 7);

  const rpHash = authData.slice(0, 32), flags = authData[32];
  const counter = new DataView(authData.buffer).getUint32(33);
  console.log("length:", authData.length, "bytes");
  console.log("rpIdHash ok:", same(rpHash, await sha256("login.example")) ? "True" : "False");
  console.log("rpIdHash for a look alike:", same(rpHash, await sha256("login-example.test")) ? "True" : "False");
  const bits: [string, number][] = [["UP", 0x01], ["UV", 0x04], ["BE", 0x08], ["BS", 0x10], ["AT", 0x40]];
  for (const [name, bit] of bits) {
    console.log(`${name}: ${flags & bit ? "yes" : "no"}`);
  }
  console.log("sign count:", counter);
}
main();
""")}
{note('Synced passkeys often report a sign count of 0 every time. Servers should not reject a counter of 0, but if a counter that was growing goes backwards, that can mean a cloned key.', 'tip')}
''', kw=['authenticatorData', 'rpIdHash', 'flags', 'user present', 'user verified', 'backup eligible', 'backup state', 'sign count', 'clone detection'])

K.lesson('build', 'Adding WebAuthn to a website', f'''
{talk('Do not write the cryptography yourself. Use a well tested library on the server, such as SimpleWebAuthn for Node.js, py_webauthn for Python, or the support built into your identity provider. The browser side is two calls, navigator.credentials.create and navigator.credentials.get. Ask for user verification, store each public key and credential ID with the account, let users register more than one authenticator, and keep the challenge on the server for a single use with a short expiry. Attestation, which proves the make and model of an authenticator, is usually only needed by high security organisations that allow only certain security keys.')}
{table(['Server check', 'Why'], [
    ['Challenge matches and is used once', 'Stops replay of an old response'],
    ['type is webauthn.create or webauthn.get', 'Stops mixing up the two ceremonies'],
    ['origin is exactly your site', 'Phishing resistance'],
    ['rpIdHash is SHA-256 of your rpId', 'The key was made for your site'],
    ['UP set, and UV set if you asked for it', 'Someone was there and verified'],
    ['Signature verifies with the stored public key', 'Proof of the private key'],
    ['Counter did not go backwards (if not 0)', 'Possible cloned authenticator']])}
{ladder(
    '<p>A key pair per website. The private key stays on your device.</p>',
    '<p>The two ceremonies, challenge, origin and rpId, why phishing fails.</p>',
    '<p>Server checks, libraries, flags, counters, several authenticators per user.</p>',
    '<p>Attestation and allow lists, enterprise security keys, Level 3 features, AAL3 designs.</p>')}
{grow('Explain the ring and seal.', 'List the server checks.', 'Deploy WebAuthn at scale.')}
{see('ethical-hacking', 'eh-auth', 'Authentication and session defence', 'How passkeys fit with session defence on web apps.')}
''', kw=['SimpleWebAuthn', 'py_webauthn', 'server checks', 'attestation', 'user verification required', 'multiple authenticators'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>WebAuthn</b>: W3C standard, browser half of FIDO2. Level 3 became a Recommendation on 25 Aug 2026.',
    '<b>Ceremonies</b>: create (register a key pair per site) and get (sign a fresh challenge).',
    '<b>Phishing resistance</b>: the browser writes the real origin, keys only work for their rpId.',
    '<b>authenticatorData</b>: rpIdHash (32 bytes), flags UP, UV, BE, BS, AT, ED, sign counter (4 bytes).',
    '<b>Server</b>: check challenge, type, origin, rpIdHash, flags, signature and counter. Use a library.'],
    'Authentication 2.2: passkeys in real life.')}
{files('Two tasks: read the flags byte and check an origin.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Where does the private key of a WebAuthn credential live?', ['On the website', 'Inside the authenticator', 'In an email', 'In the browser history'], 1, 'Never shared.', 'The website stores only the public key.')
K.quiz('e', 'WebAuthn is a standard from', ['ISO', 'The W3C, with FIDO2 from the FIDO Alliance', 'Microsoft only', 'The IETF only'], 1, 'Web standard.', 'CTAP is the FIDO part.')
K.quiz('e', 'What does the server send at sign in?', ['A password', 'A fresh random challenge', 'The private key', 'A cookie only'], 1, 'Something to sign.', 'A new challenge stops replay.')
K.quiz('m', 'Who writes the origin into clientDataJSON?', ['The user', 'The browser', 'The fake site', 'The server'], 1, 'Not the person.', 'That is why look alike domains fail.')
K.quiz('m', 'The UV flag means', ['User present', 'User verified with PIN or biometrics', 'Backed up', 'Value'], 1, 'Verified.', 'UP is only presence.')
K.quiz('m', 'BE set in the flags tells you', ['The key is broken', 'The credential can sync, as with a synced passkey', 'The user is an admin', 'The counter is zero'], 1, 'Backup eligible.', 'BS says it is backed up now.')
K.quiz('m', 'The first 32 bytes of authenticatorData are', ['The signature', 'The SHA-256 hash of the relying party ID', 'The user name', 'The counter'], 1, 'rpIdHash.', 'The server compares it with its own rpId hash.')
K.quiz('h', 'A signature counter that was 41 is now 12. What might it mean?', ['Normal', 'A cloned authenticator, investigate', 'A new year', 'A synced passkey'], 1, 'Going backwards.', 'Synced passkeys usually send 0, which is fine.')
K.quiz('h', 'Why must each challenge be used only once?', ['To save memory', 'So an old signed response cannot be replayed', 'Browsers require it', 'For speed'], 1, 'Replay.', 'Store it server side with a short expiry.')
K.quiz('h', 'Attestation is mainly needed when', ['Every consumer site', 'An organisation must allow only certain approved authenticator models', 'Never', 'For SMS'], 1, 'Model proof.', 'Consumer sites usually ask for none.')
K.quiz('x', 'Interview: a developer skips the origin check because the signature already verifies. Explain the risk.', ['No risk', 'Without the origin check, a signature made through a relay or a look alike page could be accepted, so phishing resistance is lost. The origin and rpIdHash checks tie the response to your site, and the signature only proves the key holder signed that data', 'Only slower', 'Only on mobile'], 1, 'Binding.', 'Every listed check matters.')

K.calc('e', 'authenticatorData has a 32 byte rpIdHash, 1 flag byte and a 4 byte counter. How long is it without extras?', '37', 'Add.', ['32 + 1.', '+ 4.', eq('37 bytes')], check=37)
K.calc('e', 'The flags byte is 0x1D. What is that in decimal?', '29', '1 times 16 plus 13.', ['0x1D = 1 &times; 16 + 13.', '= 29.', eq('29')], check=0x1D)
K.calc('m', 'Flags 0x1D. Add the bit values UP 1, UV 4, BE 8, BS 16. What is the sum?', '29', 'Add.', ['1 + 4 = 5.', '+ 8 + 16 = 29.', eq('29, the same as 0x1D')], check=1 + 4 + 8 + 16)
K.calc('m', 'A user has 3 authenticators on 4 websites. How many key pairs exist?', '12', 'One per site per authenticator.', ['3 authenticators.', '&times; 4 sites.', eq('12 key pairs')], check=12)
K.calc('h', 'A challenge is 32 random bytes. How many base64url characters without padding? (32 = 10 groups of 3 plus 2 bytes, and 2 bytes give 3 characters.)', '43', 'Groups of 3.', ['10 &times; 4 = 40.', '2 leftover bytes give 3 characters.', eq('43 characters')], check=43)
K.calc('h', 'Flags are 0x45. Is UV set? Give 1 for yes, 0 for no. (0x45 = 64 + 4 + 1.)', '1', 'Check the 4 bit.', ['0x45 = 69 = 64 + 4 + 1.', 'The 4 bit is UV.', eq('1, UV is set')], check=1 if 0x45 & 4 else 0)

K.assign('flags', 'e', 'Read the flags byte',
         '<p>Write <code>flags(b)</code> for a number from 0 to 255. Return a list of the names that are set, in this order: "UP" (1), "UV" (4), "BE" (8), "BS" (16), "AT" (64), "ED" (128).</p>',
         '''
def flags(b):
    # your code here
    pass
''', [('flags(0x1D)', ['UP', 'UV', 'BE', 'BS']), ('flags(0x45)', ['UP', 'UV', 'AT']), ('flags(0)', [])],
         '''
def flags(b):
    names = [("UP", 1), ("UV", 4), ("BE", 8), ("BS", 16), ("AT", 64), ("ED", 128)]
    return [n for n, bit in names if b & bit]
''', 'Use bitwise and with each value.', '<p>Servers read these bits on every sign in.</p>')
K.assign('origin', 'm', 'Check clientDataJSON',
         '<p>Write <code>verify_client(cd, challenge, origin)</code>. cd is a JSON string. Return "ok" if type is "webauthn.get", challenge matches and origin matches exactly. Otherwise return the first failing field name: "type", "challenge" or "origin".</p>',
         '''
import json

def verify_client(cd, challenge, origin):
    # your code here
    pass
''', [('verify_client(\'{"type": "webauthn.get", "challenge": "c1", "origin": "https://a.example"}\', "c1", "https://a.example")', 'ok'), ('verify_client(\'{"type": "webauthn.create", "challenge": "c1", "origin": "https://a.example"}\', "c1", "https://a.example")', 'type'), ('verify_client(\'{"type": "webauthn.get", "challenge": "c1", "origin": "https://a.example.evil.test"}\', "c1", "https://a.example")', 'origin'), ('verify_client(\'{"type": "webauthn.get", "challenge": "c0", "origin": "https://a.example"}\', "c1", "https://a.example")', 'challenge')],
         '''
import json

def verify_client(cd, challenge, origin):
    c = json.loads(cd)
    if c.get("type") != "webauthn.get":
        return "type"
    if c.get("challenge") != challenge:
        return "challenge"
    if c.get("origin") != origin:
        return "origin"
    return "ok"
''', 'json.loads, then compare three fields in order.', '<p>Exact comparison matters. A prefix match would accept a.example.evil.test.</p>')

K.must('WebAuthn', 'W3C standard (Level 3 Recommendation 25 Aug 2026), browser half of FIDO2. CTAP 2.2 connects browsers to authenticators. A key pair per site, private key stays on the device.')
K.must('Ceremonies', 'Registration: navigator.credentials.create returns a public key and credential ID. Authentication: navigator.credentials.get signs a fresh challenge.')
K.must('Phishing resistance', 'The browser writes the real origin into clientDataJSON and only uses keys for their rpId. Look alike domains get nothing.')
K.must('authenticatorData', '32 byte rpIdHash, flags (UP 0x01, UV 0x04, BE 0x08, BS 0x10, AT 0x40, ED 0x80), 4 byte sign counter.')
K.must('Server checks', 'Single use challenge, type, exact origin, rpIdHash, UP and UV, signature, counter not going backwards. Use a tested library.')

T = K.topic(
    slug='zt-webauthn', topic='zt-webauthn', step=(2, 'Phishing resistant sign in', 'zt-a2', 'WebAuthn and passkeys: sign in that fake sites cannot steal.', 'Authentication and passkeys'),
    title='WebAuthn: the standard behind passkeys and security keys', short='WebAuthn', badge='2.1', minutes=50,
    lead='What WebAuthn and FIDO2 are, the registration and authentication ceremonies, why origin binding defeats phishing, what is inside authenticatorData, and every check a server must make.',
    desc='WebAuthn, FIDO2, CTAP, W3C Level 3, navigator.credentials, registration ceremony, authentication ceremony, challenge, relying party ID, origin binding, clientDataJSON, authenticatorData, UP UV BE BS flags, sign counter, attestation',
    summary='WebAuthn ceremonies, origin binding, authenticatorData and server checks.',
    keywords=['WebAuthn', 'FIDO2', 'origin binding', 'authenticatorData', 'challenge'],
    recap='<p>A new key pair for every site, a fresh challenge every time, and a browser that writes the real address. That is why fake sites fail.</p>',
    added='2026-12-07')
