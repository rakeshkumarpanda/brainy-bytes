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
<h3>A ring for every shop</h3>
<p>In the chapter on cryptography there was a king with a ring. Everyone knew the imprint, and only he had the ring. Now imagine that you are such a king, and that you have a different ring for every shop in town. The baker knows the imprint of the baker&rsquo;s ring, the bank knows the imprint of the bank&rsquo;s ring. All the rings are in a small box in your pocket, and it only opens with your finger.</p>
<p>If the baker is robbed, the thief finds the picture of an imprint. They cannot do anything with it, not even at the baker&rsquo;s, and certainly not at the bank. If somebody builds a false bakery at the end of the street, your box looks for a ring for this bakery and finds none.</p>
<p>This is WebAuthn. It is a standard of the W3C, the organisation that also takes care of HTML. It allows websites to log people in with such pairs of keys and not with a shared secret.</p>
{wwh('A web standard for signing in with a key pair made for each website. The private key never leaves your device.',
     'Passwords can be guessed, reused and phished. A WebAuthn key is unique per site, cannot be reused, and only works on the real website.',
     'Register: the device makes a key pair and sends the public key. Sign in: the site sends a challenge, the device signs it, the site verifies.')}
{scene('a wax seal ring', '<p>In old times, a king sealed letters with a ring. Everyone knew the shape of the seal, so they could check it, but only the king had the ring. WebAuthn gives you a different ring for every website, kept safe in your phone, and the website only knows the shape of your seal.</p>')}
<h3>Three participants and two languages</h3>
<p>Three are involved. The website, called the relying party here, wants to know who you are. The authenticator is the small box with the rings: your phone, the fingerprint sensor of your laptop, or a security key for the USB port. And between them stands the browser as a mediator.</p>
<p>Between website and browser WebAuthn is spoken. Between browser and authenticator another language is spoken, CTAP. Both together are called FIDO2. You only have to know these names in order to recognise them. When you build something, you will only deal with WebAuthn.</p>
{std([
    ['W3C WebAuthn Level 2', 'Apr 2021', 'Widely supported browser API'],
    ['W3C WebAuthn Level 3', 'Recommendation 25 Aug 2026', 'Hybrid transports, related origins, conditional create, PRF and more'],
    ['FIDO2 CTAP 2.2', 'FIDO Alliance', 'How browsers and operating systems talk to authenticators'],
    ['NIST SP 800-63B-4', 'Jul 2025', 'Counts WebAuthn as phishing resistant']])}
<h3>What is different from everything before</h3>
<p>Compare it with the password and with the six digit code. With both there is a secret that both sides know. You tell it to the website, and the website compares. So it can be stolen in three places: from you, on the way and from the website.</p>
<p>With WebAuthn there is no shared secret. The website knows only the public key. The private one never leaves the authenticator, not even at the moment of the login. What travels over the line is a signature under a task that is different every time. Whoever listens in hears an answer that will never be valid again.</p>
''', kw=['WebAuthn', 'FIDO2', 'CTAP', 'W3C', 'Level 3', 'public key credential', 'authenticator', 'security key'])

K.lesson('ceremony', 'The two ceremonies: registration and authentication', f'''
<h3>Two occasions</h3>
<p>The standard speaks of ceremonies. This sounds solemn and simply means a sequence in which people and machines both take part. There are two.</p>
<p>The first is registration. It takes place once. The website says: &ldquo;I am login.example, this is user 1842, please make a new pair of keys for me.&rdquo; The authenticator asks for your finger, makes the pair, keeps the private key and returns the public one together with a number for this key, the credential ID. The website stores both with your account.</p>
<p>The second is authentication, the login. It takes place every time. The website sends a task, the challenge, a random sequence that it has just rolled with the dice. The authenticator signs it. The website checks the signature with the stored public key.</p>
{flow('Authentication ceremony, step by step', [
    ('Browser', 'Server', 'I want to sign in as ana'),
    ('Server', 'Browser', 'A fresh random challenge, the relying party ID login.example, allowed credential IDs'),
    ('Browser', 'Authenticator', 'Please sign for login.example. The browser adds the real origin it is showing'),
    ('Authenticator', 'User', 'Touch the key or show your face or fingerprint (user presence and verification)'),
    ('Authenticator', 'Browser', 'authenticatorData, signature, credential ID'),
    ('Browser', 'Server', 'clientDataJSON, authenticatorData, signature'),
    ('Server', 'Server', 'Check type, challenge, origin, rpIdHash, flags, counter, then the signature with the stored public key')])}
<h3>Why a new task every time</h3>
<p>Why does it not simply sign &ldquo;I am Ana&rdquo;? Because then the signature would be the same every time. Anyone who recorded it once could play it back tomorrow, like a voice on a tape. With a new random task the old answer does not fit any more. It is as if a guard asked you to write the sentence that they have just thought up, in your handwriting. A photograph of an earlier sentence is no use to a forger.</p>
{viz('ztwebauthn')}
<p>Follow the eight steps in the animation. In step 3 something important happens, which one easily reads past. The browser writes down the address that it really sees, <code>https://login.example</code>. The website cannot influence this. In step 5 the authenticator asks for the fingerprint and sets a mark for it. In step 7 the server checks four things, and only when all four are right are you logged in.</p>
<p>Then choose the similar page login-example.test. The process breaks off early, because the authenticator has no key for this name. And with the third suggestion the fingerprint is not asked for. The signature is right, but the server sees that the mark is missing, and can decide that this is not enough for it.</p>
<h3>A small calculation about the challenge</h3>
<p>How long does the task have to be so that it never comes twice? The standard demands at least 16 random bytes. That is 128 bits, or about 3.4 × 10<sup>38</sup> possibilities. If a website with a billion logins a day ran for a thousand years, it would have used about 3.7 × 10<sup>14</sup> of them. The chance that an attacker holds in their hand exactly the answer to the next task is so small that nobody has to think about it.</p>
<p>This only applies if the numbers really are random. A developer once used the current time in seconds as the task. It was new with every login, and still it was no good, because an attacker can predict it. They get somebody to sign for a time next week and use the answer then. &ldquo;New every time&rdquo; and &ldquo;unpredictable&rdquo; are two different qualities, and you need both.</p>
''', kw=['registration ceremony', 'authentication ceremony', 'navigator.credentials.create', 'navigator.credentials.get', 'challenge', 'relying party ID', 'rpId', 'credential ID'])

K.lesson('phish', 'Why phishing fails against WebAuthn', f'''
<h3>The dog is not fooled by a uniform</h3>
<p>A fraudster puts on the uniform of the postman and rings your bell. You see a uniform and open the door. Your dog barks, for it does not look at the uniform. It smells the person.</p>
<p>With all the methods up to now you were the one who had to recognise the fake page. You looked at the logo, the colours and perhaps the address. The browser is the dog. It does not see any logo. It only knows the exact name of the page to which it is connected, and it cannot be impressed.</p>
<p>This works in two ways, and each would be enough on its own.</p>
<p>First, every key belongs to a name, the relying party ID. When the page login-example.test asks for a signature, the browser only looks for keys of login-example.test. There are none. So you cannot even give the wrong answer by mistake. There is nothing to choose from.</p>
<p>Second, the browser writes the real name into the data that are signed. Even if an attacker managed to pass on the whole request somehow, the signature would contain the words &ldquo;origin: https://login-example.test&rdquo;. The real server reads this and refuses. The attacker cannot change it, because then the signature would no longer be right.</p>
{run('verify')}
<p>The program plays through three cases. The real page gets through. With the similar page the server reports the wrong origin and even prints it. With the third, an old answer was played back, and the task does not match. Note that the signature has not been examined up to this point at all. These simple comparisons come first.</p>
{risk('With passwords and one time codes, a fake page can collect what you type and pass it on in real time. Ready made phishing kits do exactly this, which is why NIST treats only origin bound methods such as WebAuthn as phishing resistant.')}
{note('The server must compare origin and rpIdHash exactly. Skipping these checks throws away the phishing resistance.', 'warn')}
<h3>What the attacker can still do</h3>
<p>You should not believe that there are no ways left. If the attacker has a program on your computer, they can wait until you have logged in and then take over the session. If they get your help desk to register a new key for them, they have a genuine key. And if your page still offers the password as an alternative, the fake page says: &ldquo;Passkeys are not available at the moment, please use your password.&rdquo;</p>
<p>This last point is worth thinking about. A door is only as strong as the weakest one next to it. The whole protection takes effect only when the password has disappeared for this account or is at least no longer sufficient on its own.</p>
''', kw=['phishing resistance', 'origin binding', 'clientDataJSON', 'look alike domain', 'relay attack', 'adversary in the middle'])

K.lesson('data', 'Inside authenticatorData', f'''
<h3>Thirty-seven bytes that tell a story</h3>
<p>When you log in, the authenticator returns a small package. It is called authenticatorData, and it is only 37 bytes long at a login. It is worth taking it apart once, since after that a lot of what you read in error messages will make sense.</p>
<p>The first 32 bytes are the SHA-256 fingerprint of the name of the website. The server calculates the fingerprint of its own name and compares. If they do not match, the key was made for somebody else.</p>
<p>Then follows a single byte with marks. A byte has eight bits, and each bit is a small switch: yes or no.</p>
{table(['Flag', 'Bit value', 'Meaning'], [
    ['UP', '0x01', 'User present: someone touched or tapped'],
    ['UV', '0x04', 'User verified: PIN, fingerprint or face'],
    ['BE', '0x08', 'Backup eligible: the key may sync (a synced passkey)'],
    ['BS', '0x10', 'Backup state: the key is backed up now'],
    ['AT', '0x40', 'Attested credential data follows (at registration)'],
    ['ED', '0x80', 'Extension data follows']])}
<p>The first two are the most important for you. UP, user present, means that somebody touched the device. This excludes a program that secretly signs in the background. UV, user verified, means more: the person was checked, by finger, face or PIN. Somebody who has only stolen the security key can produce UP, by pressing it. They cannot produce UV.</p>
<p>BE and BS say something about the nature of the key. If BE is set, the key may be copied to other devices. If BS is set, this has happened. With these two marks a bank can decide that a copyable key is not enough for its administrators.</p>
<p>At the end there are four bytes with a counter. With some devices it goes up by one with every signature.</p>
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
<p>The program builds such a package itself and reads it again. The byte with the marks is 0x1D. In binary form this is 00011101. From right to left: UP yes, the second bit is unused, UV yes, BE yes, BS yes. AT is no. The counter is at 7. And the fingerprint of the similar name does not match, as it should be.</p>
{note('Synced passkeys often report a sign count of 0 every time. Servers should not reject a counter of 0, but if a counter that was growing goes backwards, that can mean a cloned key.', 'tip')}
<p>What is the counter good for? Suppose that somebody has managed to copy a security key. Both copies count on from 7. You log in and are at 8. The thief logs in and is also at 8. The server has already seen 8, and now it comes a second time. With this it knows that there are two. For synchronised passkeys this does not work, as several devices use the same key quite legitimately. So these simply always report 0.</p>
''', kw=['authenticatorData', 'rpIdHash', 'flags', 'user present', 'user verified', 'backup eligible', 'backup state', 'sign count', 'clone detection'])

K.lesson('build', 'Adding WebAuthn to a website', f'''
<h3>Use a kit and not a saw</h3>
<p>You can read the standard and program everything yourself. It is about as sensible as making your own screws for a bookshelf. There are tried and tested libraries for every language, and for most companies the identity provider already has it built in. Your part is to put the parts together correctly.</p>
<p>In the browser there are two calls. <code>navigator.credentials.create</code> for the registration, <code>navigator.credentials.get</code> for the login. In both cases your server sends a small package of details beforehand and receives an answer afterwards.</p>
<p>On the server the library checks nearly everything. You should still know what it checks, because you have to give it the right expectations.</p>
{table(['Server check', 'Why'], [
    ['Challenge matches and is used once', 'Stops replay of an old response'],
    ['type is webauthn.create or webauthn.get', 'Stops mixing up the two ceremonies'],
    ['origin is exactly your site', 'Phishing resistance'],
    ['rpIdHash is SHA-256 of your rpId', 'The key was made for your site'],
    ['UP set, and UV set if you asked for it', 'Someone was there and verified'],
    ['Signature verifies with the stored public key', 'Proof of the private key'],
    ['Counter did not go backwards (if not 0)', 'Possible cloned authenticator']])}
<h3>Five decisions that you have to make</h3>
<p>The first is the name. The relying party ID is the name of your website, and it can never be changed later without all keys becoming invalid. If you choose <code>login.example.com</code>, the keys only work there. If you choose <code>example.com</code>, they also work at <code>shop.example.com</code>. Think about this before the first user registers.</p>
<p>The second is where the task is stored. The server has to remember it until the answer comes, for a few minutes at most, and delete it after the first use. If you forget the deleting, an answer can be used twice.</p>
<p>The third is the number of keys. Allow several for each account from the beginning. Somebody who has only one and loses it will call you.</p>
<p>The fourth is whether you demand the fingerprint. For the login the answer is almost always yes. Then the key is &ldquo;have&rdquo; and the finger &ldquo;are&rdquo; at the same time, and you have two factors in a single movement.</p>
<p>The fifth is called attestation. The device can prove by which manufacturer it was made. This is only necessary if you allow nothing but certain models, as in a ministry. For a shop it does harm, because it shuts people out for no reason and gives away more about them than you need to know.</p>
<h3>Look at what people see</h3>
<p>The technology is the easier part. What do people see when something does not work? The browser only reports a very general error, on purpose, so that a page cannot find out which keys somebody has. &ldquo;NotAllowedError&rdquo; may mean that the person pressed Cancel, that time ran out or that there is no matching key. So write a message that helps in all three cases: &ldquo;The login was not completed. Try again, or choose another way.&rdquo; And always show another way.</p>
{ladder(
    '<p>A key pair per website. The private key stays on your device.</p>',
    '<p>The two ceremonies, challenge, origin and rpId, why phishing fails.</p>',
    '<p>Server checks, libraries, flags, counters, several authenticators per user.</p>',
    '<p>Attestation and allow lists, enterprise security keys, Level 3 features, AAL3 designs.</p>')}
<p>A wrong belief that you will meet often: &ldquo;My fingerprint is sent to the website.&rdquo; It is not. The finger only opens the box in your own device. The website learns that somebody was checked. It does not learn how, and it never receives a picture. If you build this into your page, say so in one sentence next to the button. It takes away the most frequent fear.</p>
{grow('Explain the ring and seal.', 'List the server checks.', 'Deploy WebAuthn at scale.')}
{see('ethical-hacking', 'eh-auth', 'Authentication and session defence', 'How passkeys fit with session defence on web apps.')}
''', kw=['SimpleWebAuthn', 'py_webauthn', 'server checks', 'attestation', 'user verification required', 'multiple authenticators'])

K.lesson('recap', 'Chapter summary', f'''
<p>WebAuthn logs people in with a separate pair of keys for each website. When registering, the public key goes to the website, and the private one stays in the device. When logging in, the device signs a new random task. The browser writes the real name of the page into it and only offers keys for this name, and therefore phishing fails. The answer contains the fingerprint of the name, marks for touched and checked, and a counter. Take a finished library, allow several keys per person, choose the name with care, and do not leave a weak door open next to it.</p>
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
