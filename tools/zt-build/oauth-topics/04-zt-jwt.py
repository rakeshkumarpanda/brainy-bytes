# OAuth 2.2: JSON Web Tokens. Checked against RFC 7519 (JWT), RFC 7515 (JWS), RFC 7516 (JWE), RFC 7517 (JWK), RFC 7518
# (JWA), RFC 8725 (JWT BCP, Feb 2020, with rfc8725bis in the RFC Editor queue in Dec 2026), RFC 9068, RFC 9901 (SD-JWT,
# Nov 2025), and the Microsoft and CSRB reports on Storm-0558 (forged tokens with a 2016 consumer signing key, found
# June 2023, CSRB report April 2024). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-jwt')
K = Kit()

K.code('decode', r'''
# Anyone can read a JWT: the payload is only base64url, not encrypted
import base64, json

token = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
         ".eyJzdWIiOiJhbmEiLCJyb2xlIjoic3R1ZGVudCIsImV4cCI6MTgwMDAwMDAwMH0"
         ".signature-goes-here")

def part(p):
    p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))

header, payload, sig = token.split(".")
print("header :", part(header))
print("payload:", part(payload))
print("reading it proves nothing. Only checking the signature does.")
''')

K.lesson('what', 'What a JWT is', f'''
{talk('A JSON Web Token, or JWT, pronounced jot, is a compact way to send signed facts. It has three parts joined by dots. The header says which algorithm signed it. The payload holds claims, such as who the user is and when the token expires. The signature proves the first two parts were made by the holder of a key and were not changed. JWT is RFC 7519 from 2015, built on JWS for signatures and JWE for encryption. The payload is only encoded, not hidden, so anyone who sees a JWT can read it. The program decodes one.')}
{run('decode')}
{scene('the sealed envelope with a window', '<p>Picture an envelope with a clear window and a wax seal. Anyone can read the address through the window. Only the seal tells you nobody changed it. A JWT is that envelope. Never put secrets in the window.</p>')}
{table(['Claim', 'Meaning'], [
    ['iss', 'Issuer: who made the token'],
    ['sub', 'Subject: who the token is about'],
    ['aud', 'Audience: who should accept it'],
    ['exp', 'Expiry time'],
    ['nbf', 'Not before'],
    ['iat', 'Issued at'],
    ['jti', 'Unique id, useful to stop replay']])}
''', kw=['JWT', 'JSON Web Token', 'RFC 7519', 'JWS', 'JWE', 'header', 'payload', 'signature', 'claims', 'iss', 'sub', 'aud', 'exp'])

K.lesson('sign', 'Signing and checking a JWT', f'''
{talk('With HS256, the token is sealed with HMAC SHA-256 and one shared secret, so the issuer and the checker both hold the same secret. With RS256, ES256 or EdDSA, the issuer signs with a private key and anyone can check with the public key, which suits identity providers with many APIs. Public keys are published as a JSON Web Key Set, a JWKS, and the kid header says which key was used. Try changing the role in the animation and see the signature check fail. The program signs and checks a token in three languages.')}
{viz('ztjwt')}
{poly('hs256', 'Sign and verify an HS256 JWT', py=r"""
import base64, hashlib, hmac, json

def b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

SECRET = b"demo-secret-use-32-random-bytes!"

def sign(payload):
    head = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = b64u(json.dumps(payload, separators=(",", ":")).encode())
    sig = b64u(hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{sig}"

def verify(token):
    head, body, sig = token.split(".")
    good = b64u(hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return hmac.compare_digest(sig, good)

t = sign({"sub": "ana", "role": "student"})
print("token  :", t[:40] + "...")
print("valid  :", verify(t))
head, body, sig = t.split(".")
fake_body = b64u(json.dumps({"sub": "ana", "role": "teacher"}, separators=(",", ":")).encode())
print("changed:", verify(f"{head}.{fake_body}.{sig}"))
""", js=r"""
const enc = new TextEncoder();
const b64u = (bytes) => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const SECRET = enc.encode("demo-secret-use-32-random-bytes!");

async function mac(text) {
  const key = await crypto.subtle.importKey("raw", SECRET, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(text))));
}

async function sign(payload) {
  const head = b64u(enc.encode(JSON.stringify({ alg: "HS256", typ: "JWT" })));
  const body = b64u(enc.encode(JSON.stringify(payload)));
  return `${head}.${body}.${await mac(`${head}.${body}`)}`;
}

async function verify(token) {
  const [head, body, sig] = token.split(".");
  return sig === (await mac(`${head}.${body}`));
}

async function main() {
  const t = await sign({ sub: "ana", role: "student" });
  console.log("token  :", t.slice(0, 40) + "...");
  console.log("valid  :", (await verify(t)) ? "True" : "False");
  const [head, , sig] = t.split(".");
  const fakeBody = b64u(enc.encode(JSON.stringify({ sub: "ana", role: "teacher" })));
  console.log("changed:", (await verify(`${head}.${fakeBody}.${sig}`)) ? "True" : "False");
}
main();
""", ts=r"""
const enc = new TextEncoder();
const b64u = (bytes: Uint8Array): string => btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const SECRET: Uint8Array<ArrayBuffer> = enc.encode("demo-secret-use-32-random-bytes!");

async function mac(text: string): Promise<string> {
  const key = await crypto.subtle.importKey("raw", SECRET, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return b64u(new Uint8Array(await crypto.subtle.sign("HMAC", key, enc.encode(text))));
}

async function sign(payload: Record<string, string>): Promise<string> {
  const head = b64u(enc.encode(JSON.stringify({ alg: "HS256", typ: "JWT" })));
  const body = b64u(enc.encode(JSON.stringify(payload)));
  return `${head}.${body}.${await mac(`${head}.${body}`)}`;
}

async function verify(token: string): Promise<boolean> {
  const [head, body, sig] = token.split(".");
  return sig === (await mac(`${head}.${body}`));
}

async function main(): Promise<void> {
  const t = await sign({ sub: "ana", role: "student" });
  console.log("token  :", t.slice(0, 40) + "...");
  console.log("valid  :", (await verify(t)) ? "True" : "False");
  const [head, , sig] = t.split(".");
  const fakeBody = b64u(enc.encode(JSON.stringify({ sub: "ana", role: "teacher" })));
  console.log("changed:", (await verify(`${head}.${fakeBody}.${sig}`)) ? "True" : "False");
}
main();
""")}
''', kw=['HS256', 'RS256', 'ES256', 'EdDSA', 'JWKS', 'kid', 'public key', 'HMAC', 'verify signature'])

K.lesson('pitfalls', 'The classic JWT mistakes', f'''
{talk('JWT libraries have had famous bugs, and most come from trusting the token to describe how it should be checked. The alg none mistake: a token says it has no signature, and a careless library accepts it. The algorithm confusion mistake: a server expects RS256, but a token says HS256, and the library uses the public key as an HMAC secret, which anyone can know. The fix for both is the same. The server decides the allowed algorithms and keys in advance, and ignores anything else. RFC 8725, the JWT best current practice, lists these rules, and an update is in the RFC Editor queue.')}
{table(['Mistake', 'Safe rule'], [
    ['Accepting alg none', 'Allow only a fixed list of algorithms'],
    ['Algorithm confusion RS256 to HS256', 'Tie each key to one algorithm'],
    ['Trusting a kid or jku URL from the token', 'Only use keys from your own configured JWKS'],
    ['Skipping iss, aud or exp', 'Always check issuer, audience and expiry'],
    ['Weak HS256 secret', 'At least 256 random bits, or use asymmetric keys'],
    ['Secrets in the payload', 'Payload is readable, use JWE or keep it out'],
    ['Mixing token types', 'Check typ, for example at+jwt for access tokens (RFC 9068)']])}
{note('Use a maintained library and pass it the expected algorithms, issuer and audience explicitly.', 'tip')}
''', kw=['alg none', 'algorithm confusion', 'RFC 8725', 'JWT best practice', 'kid injection', 'jku', 'typ', 'at+jwt'])

K.lesson('keys', 'Signing keys: rotation and the Storm-0558 lesson', f'''
{talk('Whoever holds the signing key can mint any token. In 2023, a China based group Microsoft calls Storm-0558 got hold of a Microsoft consumer account signing key from 2016, and because of a validation flaw, Outlook on the web accepted tokens signed with it for enterprise mailboxes. The group read email at about 25 organisations, including US government agencies, before a US State Department analyst noticed unusual mail access in June 2023. The Cyber Safety Review Board report in April 2024 called it a cascade of avoidable errors. Keys must live in hardware, rotate on a schedule, and every checker must accept only the right key for the right issuer.')}
{case('Storm-0558', 'May to June 2023, report April 2024', 'A stolen old signing key plus a validation gap let attackers forge tokens for enterprise email.', 'Keep signing keys in HSMs, rotate them, check issuer and key per tenant, and log enough to spot forged tokens.')}
{deep('Selective disclosure JWT', '<p>RFC 9901, published in November 2025, defines SD-JWT, where the holder can reveal only some claims, such as being over 18 without showing a birth date. It is used by the EU digital identity wallets you meet in the last section.</p>')}
{ladder(
    '<p>A JWT is a sealed envelope with a window.</p>',
    '<p>Claims, signing with HS256 or RS256, JWKS and kid.</p>',
    '<p>Fixed algorithms, issuer and audience checks, key rotation.</p>',
    '<p>HSM keys, multi tenant validation, SD-JWT, forged token detection.</p>')}
{grow('Read a JWT and explain the window.', 'Sign and verify a token.', 'Run a signing key programme.')}
''', kw=['signing key', 'key rotation', 'HSM', 'Storm-0558', 'CSRB', 'forged tokens', 'SD-JWT', 'RFC 9901'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>JWT</b> (RFC 7519): header.payload.signature. Readable by anyone, trusted only after checking the signature.',
    '<b>Algorithms</b>: HS256 shared secret, RS256, ES256, EdDSA public keys in a JWKS with kid.',
    '<b>Mistakes</b>: alg none, algorithm confusion, trusted jku or kid, missing iss, aud, exp checks (RFC 8725).',
    '<b>Keys</b>: Storm-0558 (2023) forged tokens with a stolen 2016 key. Keep keys in HSMs, rotate, scope per issuer.',
    '<b>SD-JWT</b> (RFC 9901, Nov 2025) reveals only chosen claims.'],
    'OAuth 3.1: OpenID Connect for sign in.')}
{files('Two tasks: decode the payload and run a safe verify.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How many parts does a signed JWT have?', ['One', 'Two', 'Three', 'Four'], 2, 'Dots.', 'Header, payload, signature.')
K.quiz('e', 'Can anyone read a JWT payload?', ['No, it is encrypted', 'Yes, it is only base64url encoded', 'Only admins', 'Only browsers'], 1, 'Window envelope.', 'Use JWE for secrets.')
K.quiz('e', 'The exp claim is', ['The issuer', 'The expiry time', 'The user', 'The scope'], 1, 'Expiry.', 'Always check it.')
K.quiz('m', 'HS256 uses', ['A public key', 'One shared secret with HMAC SHA-256', 'No key', 'A password'], 1, 'Symmetric.', 'Both sides hold the secret.')
K.quiz('m', 'A JWKS is', ['A database', 'A published set of public keys', 'A password list', 'A cookie'], 1, 'Key set.', 'kid picks the key.')
K.quiz('m', 'A token arrives with alg none. The safe server', ['Accepts it', 'Rejects it because none is not in its allowed list', 'Asks the user', 'Logs only'], 1, 'Fixed list.', 'The server decides algorithms.')
K.quiz('m', 'RFC 8725 is', ['The JWT format', 'JWT best current practices', 'OAuth core', 'SAML'], 1, 'BCP.', 'An update is in the RFC Editor queue.')
K.quiz('h', 'Algorithm confusion happens when', ['Keys are long', 'A server expecting RS256 lets a token choose HS256 and uses the public key as the HMAC secret', 'Clocks drift', 'Tokens expire'], 1, 'Token chooses.', 'Tie each key to one algorithm.')
K.quiz('h', 'Storm-0558 forged tokens using', ['A phished password', 'A stolen 2016 consumer signing key and a validation flaw', 'SIM swap', 'A zero day in Chrome'], 1, 'Signing key.', 'CSRB report April 2024.')
K.quiz('h', 'SD-JWT (RFC 9901) lets a holder', ['Sign tokens', 'Reveal only chosen claims', 'Skip signatures', 'Encrypt everything'], 1, 'Selective disclosure.', 'Used by digital identity wallets.')
K.quiz('x', 'Interview: list what a resource server must check on a JWT access token.', ['Only the signature', 'Allowed algorithm, signature with a key from its own JWKS for that issuer, typ at+jwt, iss, aud, exp and nbf, scope, and binding if DPoP is used', 'Only exp', 'Nothing'], 1, 'Full list.', 'Each missing check has caused real breaches.')

K.calc('e', 'HMAC SHA-256 gives how many bytes?', '32', '256 bits.', ['256 / 8.', 'Bytes.', eq('32 bytes')], check=32)
K.calc('e', 'A token was issued at iat 1000 and expires at 1900. How many seconds does it live?', '900', 'Subtract.', ['1900 - 1000.', 'Seconds.', eq('900 seconds, 15 minutes')], check=900)
K.calc('m', 'A JWT signature of 32 bytes in base64url without padding is how many characters?', '43', '30 bytes give 40 characters, 2 give 3.', ['40 + 3.', 'Characters.', eq('43')], check=43)
K.calc('m', 'Keys rotate every 90 days. How many keys are used in a year, rounded up?', '5', '365 / 90.', ['365 / 90 = 4.06.', 'Round up.', eq('5 keys')], check=5)
K.calc('h', 'The Storm-0558 key was created in 2016 and misused in 2023. How many years old was it?', '7', 'Subtract.', ['2023 - 2016.', 'Years.', eq('7 years')], check=7)
K.calc('h', 'A checker allows 60 seconds of clock skew. A token with exp 1000 arrives at 1045. Accepted? 1 yes, 0 no.', '1', '1045 vs 1060.', ['1000 + 60 = 1060.', '1045 is before 1060.', eq('1, accepted')], check=1)

K.assign('payload', 'e', 'Decode the payload',
         '<p>Write <code>payload(token)</code> that returns the decoded JSON payload (the middle part) as a dict. Add = padding before decoding.</p>',
         '''
import base64, json

def payload(token):
    # your code here
    pass
''', [('payload("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ.x")', {'sub': 'ana'}), ('payload("a.eyJleHAiOjF9.b")["exp"]', 1)],
         '''
import base64, json

def payload(token):
    p = token.split(".")[1]
    p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))
''', 'Split, pad, decode.', '<p>Decoding is not verifying. Never trust a payload before the signature check.</p>')
K.assign('safe', 'm', 'A safe verify',
         '<p>Write <code>verify(token, secret)</code> for HS256. Read the header. If its alg is not exactly "HS256", return False. Otherwise compute the HMAC over head.body with secret (bytes) and compare it with the signature using hmac.compare_digest.</p>',
         '''
import base64, hashlib, hmac, json

def b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def verify(token, secret):
    # your code here
    pass
''', [('verify("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ." + b64u(hmac.new(b"k", b"eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ", hashlib.sha256).digest()), b"k")', True), ('verify("eyJhbGciOiJub25lIn0.eyJzdWIiOiJhbmEifQ.", b"k")', False), ('verify("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJib2IifQ." + b64u(hmac.new(b"k", b"eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ", hashlib.sha256).digest()), b"k")', False)],
         '''
import base64, hashlib, hmac, json

def b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def verify(token, secret):
    head, body, sig = token.split(".")
    h = head + "=" * (-len(head) % 4)
    if json.loads(base64.urlsafe_b64decode(h)).get("alg") != "HS256":
        return False
    good = b64u(hmac.new(secret, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return hmac.compare_digest(sig, good)
''', 'Check alg first, then the HMAC.', '<p>Refusing alg none and anything else unexpected is the first rule of RFC 8725.</p>')

K.must('JWT', 'RFC 7519. header.payload.signature in base64url. Payload is readable. Claims iss, sub, aud, exp, nbf, iat, jti.')
K.must('Algorithms and keys', 'HS256 shared secret. RS256, ES256, EdDSA with public keys from a JWKS chosen by kid.')
K.must('Pitfalls', 'alg none, algorithm confusion, trusted jku or kid, missing iss, aud, exp, weak secrets, secrets in payload. RFC 8725 BCP.')
K.must('Storm-0558', '2023: stolen 2016 consumer signing key plus validation flaw gave forged tokens for enterprise mail. CSRB report April 2024.')
K.must('SD-JWT', 'RFC 9901 (Nov 2025): selective disclosure of claims, used by digital identity wallets.')

T = K.topic(
    slug='zt-jwt', topic='zt-jwt', step=(2, 'Tokens', 'zt-o2', 'What is inside a token, how APIs check it, and how to stop stolen tokens working.', 'OAuth 2.0 and OpenID Connect'),
    title='JSON Web Tokens: claims, signatures, classic mistakes and signing keys', short='JWT', badge='2.2', minutes=50,
    lead='What is inside a JWT, how HS256 and public key signatures work, the alg none and algorithm confusion mistakes, signing key rotation and the Storm-0558 forged token incident.',
    desc='JWT, JSON Web Token, RFC 7519, JWS, JWE, JWK, JWKS, kid, HS256, RS256, ES256, EdDSA, claims, alg none, algorithm confusion, RFC 8725, key rotation, Storm-0558, SD-JWT, RFC 9901',
    summary='JWT structure, signatures, pitfalls and key safety.',
    keywords=['JWT', 'signature', 'alg none', 'JWKS', 'Storm-0558'],
    recap='<p>Read freely, trust only after checking the signature with a key you chose yourself.</p>',
    added='2026-12-07')
