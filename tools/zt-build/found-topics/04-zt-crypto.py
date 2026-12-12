# Foundations 2.2: the cryptography identity needs. Checked against FIPS 180-4 (SHA-256), RFC 2104 (HMAC), RFC 4648
# section 5 (base64url), RFC 7518 (JWA: HS256, RS256, ES256, EdDSA through RFC 8037), FIPS 186-5 (Feb 2023, adds
# EdDSA), NIST SP 800-63B-4 (password hashing with a salt and a slow function), and the Python and Web Crypto API
# documentation. Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly

chapter('zt-crypto')
K = Kit()

K.code('avalanche', r'''
# A hash is a fingerprint of data: same input, same output. One letter changes everything
import hashlib

for text in ["pay ana 10", "pay ana 90", "pay ana 10"]:
    h = hashlib.sha256(text.encode()).hexdigest()
    print(f"{text:11} {h[:24]}...")
a = hashlib.sha256(b"pay ana 10").digest()
b = hashlib.sha256(b"pay ana 90").digest()
diff = sum(bin(x ^ y).count("1") for x, y in zip(a, b))
print("bits that changed:", diff, "of", len(a) * 8)
''')

K.code('b64', r'''
# base64url turns bytes into safe text for URLs and tokens, without + / or = padding
import base64, json

header = {"alg": "HS256", "typ": "JWT"}
raw = json.dumps(header, separators=(",", ":")).encode()
std = base64.b64encode(raw).decode()
url = base64.urlsafe_b64encode(raw).decode().rstrip("=")
print("bytes:  ", len(raw))
print("base64: ", std)
print("b64url: ", url)
back = base64.urlsafe_b64decode(url + "=" * (-len(url) % 4))
print("decoded:", back.decode())
''')

K.lesson('why', 'Why identity needs a little cryptography', f'''
{talk('Every login, token and passkey depends on a few tools from cryptography, the science of secret and trusted messages. You do not need the maths. You need to know what each tool promises. A hash makes a short fingerprint of any data. A message authentication code, or MAC, proves a message came from someone who knows a shared secret and was not changed. A digital signature proves a message came from the holder of a private key, and anyone with the public key can check it. Encryption keeps a message secret. Random numbers make secrets nobody can guess. Mixing these up causes real breaches, so this chapter keeps them apart.')}
{table(['Tool', 'Promise', 'Identity example'], [
    ['Hash (SHA-256)', 'Same input, same fingerprint. Cannot go backwards', 'The S256 code challenge in PKCE'],
    ['Slow salted hash (Argon2id, bcrypt)', 'Stored passwords are very slow to guess', 'The password table of a login server'],
    ['MAC (HMAC-SHA256)', 'Not changed, and made by someone with the shared key', 'HS256 signed tokens, TOTP codes'],
    ['Digital signature (ES256, RS256, EdDSA)', 'Made by the private key holder. Anyone can verify', 'ID tokens, passkeys, SAML assertions'],
    ['Encryption (AES-GCM, TLS)', 'Only the key holder can read it', 'HTTPS for every login page'],
    ['Secure random', 'Impossible to guess', 'Session IDs, state, nonce, PKCE verifier']])}
{note('Encoding is not encryption. base64 and base64url change the shape of data so it fits in text, but anyone can turn it back. A JWT payload is readable by anyone.', 'warn')}
''', kw=['cryptography', 'hash', 'MAC', 'HMAC', 'digital signature', 'encryption', 'secure random', 'encoding is not encryption'])

K.lesson('hash', 'Hashes: fingerprints of data', f'''
{talk('A hash function such as SHA-256 takes any data and gives a fixed size fingerprint, 32 bytes for SHA-256. The same input always gives the same fingerprint. A tiny change gives a completely different one, which is called the avalanche effect. And you cannot work backwards from the fingerprint to the data. Identity systems use hashes inside signatures, inside PKCE, and to compare things without storing them. But a plain fast hash is not enough to store passwords, because attackers can try billions of guesses a second. Passwords need a slow hash with a salt, which the passwords chapter covers.')}
{fx('SHA-256', 'H(message) = 256 bit fingerprint', 'Same input gives the same output. Changing one bit changes about half of the 256 output bits.')}
{run('avalanche')}
{see('cyber-security', 'cy-hashing', 'Hash functions, MACs and password storage', 'The Cybersecurity chapter shows how hashes work inside, with more practice.')}
''', kw=['SHA-256', 'hash function', 'fingerprint', 'avalanche effect', 'one way', 'digest'])

K.lesson('mac', 'HMAC: a seal made with a shared secret', f'''
{talk('Imagine you and a friend share a secret word. You write a note, then mix the note with the secret word through a hash. The result is a seal. Your friend does the same mix and compares seals. If they match, the note was not changed and it came from someone who knows the word. That is an HMAC, a hash based message authentication code. It is fast and simple, and it powers HS256 tokens and the six digit codes in authenticator apps. Its weakness is that everyone who can check the seal can also make one, because they all hold the same secret.')}
{viz('ztseal')}
{poly('hmac', 'Make and check an HMAC-SHA256 seal', py=r"""
import hmac, hashlib, base64

def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

key = b"school-shared-secret-2026"
msg = b"user=ana&role=student"
tag = b64url(hmac.new(key, msg, hashlib.sha256).digest())
print("seal:", tag)
for m in [b"user=ana&role=student", b"user=ana&role=teacher"]:
    ok = hmac.compare_digest(tag, b64url(hmac.new(key, m, hashlib.sha256).digest()))
    print(m.decode(), "->", "valid" if ok else "CHANGED")
""", js=r"""
const enc = new TextEncoder();
const b64url = bytes => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function seal(key, msg) {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg))));
}

async function main() {
  const key = "school-shared-secret-2026";
  const tag = await seal(key, "user=ana&role=student");
  console.log("seal:", tag);
  for (const m of ["user=ana&role=student", "user=ana&role=teacher"]) {
    const ok = (await seal(key, m)) === tag;
    console.log(m, "->", ok ? "valid" : "CHANGED");
  }
}
main();
""", ts=r"""
const enc = new TextEncoder();
const b64url = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

async function seal(key: string, msg: string): Promise<string> {
  const k = await crypto.subtle.importKey("raw", enc.encode(key), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64url(new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg))));
}

async function main(): Promise<void> {
  const key = "school-shared-secret-2026";
  const tag = await seal(key, "user=ana&role=student");
  console.log("seal:", tag);
  for (const m of ["user=ana&role=student", "user=ana&role=teacher"]) {
    const ok = (await seal(key, m)) === tag;
    console.log(m, "->", ok ? "valid" : "CHANGED");
  }
}
main();
""", notes={9: 'In the Python tab, hmac.compare_digest compares in constant time, so the time taken does not leak how many characters matched. Use it whenever you compare secrets.'})}
''', kw=['HMAC', 'message authentication code', 'shared secret', 'HS256', 'tamper', 'compare_digest', 'constant time'])

K.lesson('sign', 'Signatures and public keys', f'''
{talk('A digital signature uses a pair of keys. The private key stays secret with one owner and makes signatures. The public key can be given to everyone and only checks signatures. So a bank can sign a token, and a thousand apps can check it without being able to make fake ones. That is why identity providers sign ID tokens with a private key and publish their public keys at a web address called the JWKS endpoint. Passkeys work the same way: your phone keeps the private key and the website only stores your public key, so a stolen website database contains nothing that can log in as you. Common signature algorithms are RS256 (RSA), ES256 (elliptic curve P-256) and EdDSA (Ed25519).')}
{versus('HMAC against signatures', ['Question', 'HMAC (HS256)', 'Signature (ES256, RS256, EdDSA)'], [
    ['Keys', 'One shared secret', 'Private key signs, public key verifies'],
    ['Who can check?', 'Only holders of the secret', 'Anyone with the public key'],
    ['Who can make a valid one?', 'Every holder of the secret', 'Only the private key holder'],
    ['Good for', 'One service talking to itself', 'Many apps trusting one issuer'],
    ['Speed and size', 'Very fast, short', 'Slower, longer (ES256 signatures are 64 bytes)']],
    'Use signatures whenever more than one party must verify. Use HMAC only when the signer and the checker are the same system.')}
{table(['Algorithm name in a JWT', 'What it is', 'Notes'], [
    ['HS256', 'HMAC with SHA-256', 'Shared secret. Keep it long and random'],
    ['RS256', 'RSA signature with SHA-256', 'Very common. Keys of 2048 bits or more'],
    ['PS256', 'RSA-PSS with SHA-256', 'Required by FAPI 2.0 instead of RS256'],
    ['ES256', 'ECDSA on P-256 with SHA-256', 'Small and fast. Used by passkeys and FAPI'],
    ['EdDSA', 'Ed25519', 'Modern, fast, in FIPS 186-5 since Feb 2023']])}
''', kw=['digital signature', 'public key', 'private key', 'JWKS', 'RS256', 'ES256', 'PS256', 'EdDSA', 'Ed25519', 'asymmetric'])

K.lesson('encode', 'base64url, random numbers and certificates', f'''
{talk('Tokens travel inside web addresses and headers, where some characters break things. So bytes are turned into text with base64url, which uses letters, digits, minus and underscore, and drops the equals sign padding. Remember again: anyone can decode it. Random values are just as important. Session IDs, the state and nonce values in logins, and the PKCE code verifier must come from a secure random source, such as Python’s secrets module or crypto.getRandomValues in a browser, never from a normal random function. Finally, certificates tie a public key to a name, such as a website, and are signed by a certificate authority. TLS uses them to make sure your password goes to the real login page.')}
{run('b64')}
{table(['Need', 'Use this', 'Never this'], [
    ['Random token in Python', 'secrets.token_urlsafe(32)', 'random.random()'],
    ['Random bytes in a browser', 'crypto.getRandomValues(new Uint8Array(32))', 'Math.random()'],
    ['Comparing secrets', 'hmac.compare_digest or a constant time compare', 'a == b on secrets'],
    ['Storing passwords', 'Argon2id, scrypt or bcrypt with a salt', 'SHA-256 alone, or encryption']])}
{see('cyber-security', 'cy-tls', 'Certificates, PKI and TLS 1.3', 'How certificates and TLS protect every login page.')}
''', kw=['base64url', 'RFC 4648', 'padding', 'secure random', 'secrets module', 'getRandomValues', 'certificate', 'PKI', 'TLS'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a hash is a fingerprint and that encoding is not encryption. A student can explain HMAC against signatures and choose a random source. A professional picks algorithms and key sizes, rotates keys and publishes JWKS. An expert plans moves to post quantum signatures and runs key ceremonies.')}
{ladder(
    '<p>Fingerprints, seals and locks. Encoding is not secret.</p>',
    '<p>SHA-256, HMAC, public and private keys, base64url, secure random.</p>',
    '<p>HS256 against RS256 and ES256, JWKS and key rotation, constant time compares, password hashing choices.</p>',
    '<p>Key management, hardware security modules, post quantum signatures such as ML-DSA (FIPS 204, Aug 2024), crypto agility.</p>')}
{grow('Explain hash against encryption.', 'Pick HMAC or a signature for a design.', 'Run key rotation for an identity platform.')}
{deep('post quantum signatures', '<p>Large quantum computers could one day break RSA and elliptic curve signatures. NIST published ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) in August 2024. Identity systems will need crypto agility, which means being able to swap algorithms without rebuilding everything. The JWT header already names the algorithm, which helps.</p>')}
''', kw=['beginner', 'expert', 'post quantum', 'ML-DSA', 'crypto agility', 'key rotation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Hash</b>: same input, same fingerprint, one way. Not enough alone for passwords.',
    '<b>HMAC</b>: a seal from a shared secret. Every checker can also make seals.',
    '<b>Signatures</b>: private key signs, public key verifies. Used by ID tokens, SAML and passkeys.',
    '<b>Encoding is not encryption</b>: base64url is readable by anyone.',
    '<b>Secure random</b>: secrets and getRandomValues, never Math.random for secrets.'],
    'Foundations 3.1: build your identity lab.')}
{files('Two tasks: base64url and a constant time style compare.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A hash is like', ['A lock', 'A fingerprint of data', 'A password', 'A network'], 1, 'Same data, same print.', 'It cannot be turned back into the data.')
K.quiz('e', 'Is base64url encryption?', ['Yes', 'No, anyone can decode it', 'Only with a key', 'Only in JWTs'], 1, 'Encoding.', 'It only changes the shape of the bytes.')
K.quiz('e', 'Which should make a session ID?', ['Math.random()', 'A secure random source such as secrets or getRandomValues', 'The user name', 'The time'], 1, 'Unguessable.', 'Normal random functions can be predicted.')
K.quiz('m', 'With HMAC, who can make a valid seal?', ['Only one person', 'Anyone who holds the shared secret', 'Anyone at all', 'Only the browser'], 1, 'Shared key.', 'That is why HS256 is poor when many apps must verify.')
K.quiz('m', 'An identity provider signs ID tokens with', ['Its public key', 'Its private key', 'The user password', 'base64'], 1, 'Private signs.', 'Apps verify with the public key from JWKS.')
K.quiz('m', 'Why does a passkey breach of a website database not leak logins?', ['It is encrypted twice', 'The site stores only public keys, which cannot sign', 'There is no database', 'Passkeys are passwords'], 1, 'Public keys only verify.', 'The private key stays on the user device.')
K.quiz('m', 'The avalanche effect means', ['Hashes are slow', 'A tiny input change changes about half the output bits', 'Hashes repeat', 'Keys get bigger'], 1, 'Big change.', 'The program shows about 128 of 256 bits.')
K.quiz('h', 'Why use hmac.compare_digest instead of ==?', ['It is shorter', 'It takes the same time whatever matches, so timing does not leak the secret', 'It hashes twice', 'It is required by HTTP'], 1, 'Timing.', 'A normal compare may stop at the first difference.')
K.quiz('h', 'FAPI 2.0 asks for which RSA signature scheme instead of RS256?', ['RS1', 'PS256 (RSA-PSS)', 'HS512', 'MD5'], 1, 'PSS.', 'ES256 and EdDSA are also allowed.')
K.quiz('h', 'Which is right for storing passwords?', ['SHA-256 alone', 'Argon2id with a salt', 'AES encryption', 'base64'], 1, 'Slow and salted.', 'Encryption can be reversed by anyone with the key.')
K.quiz('x', 'Interview: one API team signs internal tokens with HS256 and ten other teams verify them. What is the risk and the fix?', ['No risk', 'All ten teams hold the secret, so any of them, or anyone who steals it from them, can mint tokens. Move to an asymmetric algorithm such as ES256 with the private key in one place and public keys published in a JWKS, and rotate keys', 'Use base64', 'Make tokens longer'], 1, 'Shared secret spread.', 'Signatures separate making from checking.')

K.calc('e', 'SHA-256 gives 32 bytes. How many bits is that?', '256', 'Bytes times 8.', ['32 bytes.', '&times; 8.', eq('256 bits')], check=256)
K.calc('e', 'base64 turns every 3 bytes into 4 characters. How many characters for 30 bytes?', '40', 'Groups of 3.', ['30 / 3 = 10 groups.', '&times; 4 characters.', eq('40 characters')], check=40)
K.calc('m', 'About half of 256 bits change after one letter changes. About how many bits?', '128', 'Half.', ['256 bits.', '&divide; 2.', eq('128 bits')], check=128)
K.calc('m', 'A 32 byte random token. How many bits of randomness?', '256', 'Bytes times 8.', ['32.', '&times; 8.', eq('256 bits')], check=256)
K.calc('h', 'An attacker can guess 10 billion fast SHA-256 hashes a second. How many seconds to try every 8 digit PIN (100,000,000)?', '0.01', 'Guesses over speed.', ['100,000,000 guesses.', '&divide; 10,000,000,000 per second.', eq('0.01 seconds')], check=0.01)
K.calc('h', 'A 16 byte value is base64url encoded without padding. How many characters? (Every 3 bytes give 4, and a last group of 1 byte gives 2.)', '22', 'Groups of 3 and a remainder.', ['16 = 5 &times; 3 + 1.', '5 &times; 4 = 20, plus 2 for the last byte.', eq('22 characters')], check=22)

K.assign('b64u', 'e', 'Encode with base64url',
         '<p>Write <code>b64url(text)</code> that encodes the UTF-8 bytes of text with URL safe base64 and removes any = padding at the end.</p>',
         '''
import base64

def b64url(text):
    # your code here
    pass
''', [('b64url("hi")', 'aGk'), ('b64url("??>")', 'Pz8-'), ('b64url("")', '')],
         '''
import base64

def b64url(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")
''', 'urlsafe_b64encode then rstrip.', '<p>JWT headers, payloads and signatures are all base64url without padding.</p>')
K.assign('same', 'm', 'Compare without an early exit',
         '<p>Write <code>same(a, b)</code> for two strings. Return False at once if the lengths differ. Otherwise look at every position and build a number with <code>diff |= ord(x) ^ ord(y)</code>, then return whether diff is 0. Do not stop early at the first difference.</p>',
         '''
def same(a, b):
    # your code here
    pass
''', [('same("abc", "abc")', True), ('same("abc", "abd")', False), ('same("ab", "abc")', False), ('same("", "")', True)],
         '''
def same(a, b):
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a, b):
        diff |= ord(x) ^ ord(y)
    return diff == 0
''', 'Use OR to collect differences.', '<p>This is the idea behind constant time comparison. In real code use hmac.compare_digest.</p>')

K.must('Six tools', 'Hash (fingerprint), slow salted hash (passwords), HMAC (shared secret seal), signature (private signs, public verifies), encryption (secret), secure random (unguessable).')
K.must('HMAC against signatures', 'HMAC: every checker can also make seals. Signatures: only the private key holder signs, anyone verifies. Use signatures when many parties verify.')
K.must('JWT algorithms', 'HS256 (HMAC), RS256 and PS256 (RSA), ES256 (P-256, passkeys and FAPI), EdDSA (Ed25519, FIPS 186-5 Feb 2023).')
K.must('Encoding is not encryption', 'base64url (RFC 4648 section 5) uses minus and underscore and drops padding. Anyone can decode a JWT payload.')
K.must('Secure random and compares', 'secrets.token_urlsafe and crypto.getRandomValues, never Math.random. Compare secrets with hmac.compare_digest or a constant time compare.')

T = K.topic(
    slug='zt-crypto', topic='zt-crypto', step=(2, 'Maps and building blocks', 'zt-f2', 'The zero trust maps teams use, and the cryptography that makes identity safe.', 'Foundations'),
    title='The cryptography identity needs: hashes, HMAC, signatures and base64url', short='Crypto for identity', badge='2.2', minutes=50,
    lead='Hashes, HMAC seals, digital signatures with public and private keys, the JWT algorithm names, base64url, secure random numbers and certificates, with real code in Python, JavaScript and TypeScript.',
    desc='SHA-256, hash, HMAC, HS256, RS256, PS256, ES256, EdDSA, digital signature, public key, private key, JWKS, base64url, secure random, constant time compare, encoding is not encryption, certificates',
    summary='Hashes, HMAC, signatures, base64url and secure random, the crypto behind every token.',
    keywords=['HMAC', 'signature', 'base64url', 'SHA-256', 'JWKS'],
    recap='<p>Fingerprints, seals and signatures. Encoding hides nothing, and every secret needs a secure random source.</p>',
    added='2026-12-07')
