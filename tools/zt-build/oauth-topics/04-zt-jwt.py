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
<h3>An envelope with a window</h3>
<p>You know letters in which the address can be seen through a small window. The postman can read it without opening anything. On the back there is a seal. If it is unbroken, you know that nobody has changed the contents.</p>
{scene('the sealed envelope with a window', '<p>Picture an envelope with a clear window and a wax seal. Anyone can read the address through the window. Only the seal tells you nobody changed it. A JWT is that envelope. Never put secrets in the window.</p>')}
<p>A JSON Web Token, JWT for short and spoken &ldquo;jot&rdquo;, is such an envelope. Everybody can read what is in it. But nobody can change it without it being noticed.</p>
<p>It has three parts, separated by dots. The first is the header. It says how it was sealed. The second is the payload, the actual contents: who, for whom, until when. The third is the signature, the seal, calculated from the first two.</p>
{run('decode')}
<p>The program takes a token apart. It needs no password for this and no key, only base64url. You see that the token is about ana, that her role is student, and that it is valid until 1800000000. This is a time in seconds since 1970, a day in January 2027. The third part in this example is not even a real signature, and still everything can be read.</p>
<p>Hence the last line: reading proves nothing. Anybody can write a token in which it says &ldquo;role: director&rdquo;. Only checking the signature separates the genuine from the invented.</p>
<h3>Short names for frequent questions</h3>
{table(['Claim', 'Meaning'], [
    ['iss', 'Issuer: who made the token'],
    ['sub', 'Subject: who the token is about'],
    ['aud', 'Audience: who should accept it'],
    ['exp', 'Expiry time'],
    ['nbf', 'Not before'],
    ['iat', 'Issued at'],
    ['jti', 'Unique id, useful to stop replay']])}
<p>The names have only three letters because every token is sent along with every request and each letter costs something. Learn four of them: <code>iss</code> says who made it, <code>sub</code> says whom it is about, <code>aud</code> says for whom it is intended, and <code>exp</code> says when it ends. These four must be checked every time.</p>
<p>You can add fields of your own, such as the role or the department. Do this sparingly. First, everybody who sees the token can read it. A salary group or an illness has no business there. Second, it is out of date as soon as it has been issued. If Ana becomes a teacher at 10:00, then &ldquo;student&rdquo; is still written in her token until it expires. Third, it grows. If you write 200 group memberships into it, it becomes larger than what many servers accept in a header, and suddenly the login fails for precisely those people who have been in the company longest.</p>
''', kw=['JWT', 'JSON Web Token', 'RFC 7519', 'JWS', 'JWE', 'header', 'payload', 'signature', 'claims', 'iss', 'sub', 'aud', 'exp'])

K.lesson('sign', 'Signing and checking a JWT', f'''
<h3>Two ways of sealing</h3>
<p>In the chapter on cryptography you got to know both. Here they meet you again under short names.</p>
<p>HS256 is the seal with the shared secret. Whoever can check can also make. It is suitable when the same program issues and checks.</p>
<p>RS256, ES256 and EdDSA are signatures with a pair of keys. The issuer keeps the private one, and everyone may have the public one. It is suitable as soon as a second party has to check, so nearly always.</p>
{viz('ztjwt')}
<p>In the animation the server has issued a token for Ana as a student. Play it unchanged first. The server looks at the method in the header, compares it with its list, then calculates the seal itself and compares. Accepted.</p>
<p>Now write &ldquo;teacher&rdquo; in the field for the role. The second part of the token changes. The third part stays as it was, because you do not have the secret. When the server calculates, something else comes out, and the token is rejected.</p>
<p>With the third suggestion you also change the header to <code>none</code>, &ldquo;no signature&rdquo;. A good server does not even begin to calculate. <code>none</code> is not on its list, and so that is the end.</p>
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
<p>The program does both by hand: signing and checking. It is worth reading once, since after it a JWT has no more secrets. Text to bytes, bytes to base64url, two parts joined with a dot, a seal calculated over that, and attached with another dot. That is all.</p>
<p>In a real project you do not write this yourself, though. You take a library. Not because the calculation is difficult, but because of everything around it, which the next lesson is about.</p>
<h3>How the door gets the key</h3>
<p>If an issuer signs with a private key, where do two hundred interfaces get the public one from? It is at a fixed address as a small JSON document, the JWKS, a set of keys. Each key in it has a name, the <code>kid</code>. In the header of each token there is the name of the key with which it was signed. The interface looks it up in the set.</p>
<p>Why a set and not a single key? Because keys are changed. When a new one comes, both are in the set for a while, the old and the new. Tokens that were signed yesterday with the old one can still be checked. After a day the old one is taken out.</p>
<p>Keep the set for a while and do not fetch it for every request. If an unknown name comes, fetch it once anew, but not more often than about once a minute. Otherwise somebody could bring you to a standstill by sending tokens with invented names.</p>
<h3>A login by hand, number by number</h3>
<p>Let us go through what an interface does when a token arrives, in the order in which a good library does it.</p>
<p>It counts the dots. There have to be two. It decodes the header and reads the method. If this is not on its list, that is the end. It reads the <code>kid</code>, looks in its stored key set and takes the matching key. It calculates the signature over the first two parts, exactly as they arrived, without rearranging them. If it does not match, that is the end. Only now does it open the payload.</p>
<p>Then it compares the values. Is <code>iss</code> character by character the expected issuer? Does <code>aud</code> contain my name? Is <code>exp</code> later than now? If there is an <code>nbf</code>, is it earlier than now? For the last two one allows for a small difference between the clocks, usually up to a minute.</p>
<p>And only at the very end does the program look at what the token is about: who it is, and which scopes they have. The order has a reason. Everything in the payload is, until the signature has been checked, only something that somebody claims. A program that reads the role first and checks the signature afterwards may already have done something that it should not have done.</p>
''', kw=['HS256', 'RS256', 'ES256', 'EdDSA', 'JWKS', 'kid', 'public key', 'HMAC', 'verify signature'])

K.lesson('pitfalls', 'The classic JWT mistakes', f'''
<h3>The thief who brings their own rules</h3>
<p>At the entrance to a club stands a guard. Somebody comes and says: &ldquo;Good evening. With me you do not have to check anything. It says so here on my ticket.&rdquo; And the guard reads the ticket, nods, and lets them in.</p>
<p>This sounds absurd, and precisely this was in several well-known libraries. The trap lies in the design. The header of a token says how it is to be checked. But the header comes from the person who is presenting the token. Whoever believes it lets the visitor write the rules.</p>
<p>The first version of this mistake is <code>none</code>. According to the standard there is a method &ldquo;no signature&rdquo;, intended for special cases. Some libraries read <code>none</code>, checked nothing, and reported &ldquo;valid&rdquo;.</p>
<p>The second is trickier. A server expects RS256, so it has a public key ready. The attacker writes HS256 in the header. The library now thinks: &ldquo;Ah, a shared secret&rdquo;, and takes as the secret what it has been given as the key, namely the public key. But everyone knows this. So the attacker can calculate a matching seal themselves.</p>
<p>Both have the same cure: your program says beforehand which method it expects. What the token says about it is only compared and never obeyed.</p>
{table(['Mistake', 'Safe rule'], [
    ['Accepting alg none', 'Allow only a fixed list of algorithms'],
    ['Algorithm confusion RS256 to HS256', 'Tie each key to one algorithm'],
    ['Trusting a kid or jku URL from the token', 'Only use keys from your own configured JWKS'],
    ['Skipping iss, aud or exp', 'Always check issuer, audience and expiry'],
    ['Weak HS256 secret', 'At least 256 random bits, or use asymmetric keys'],
    ['Secrets in the payload', 'Payload is readable, use JWE or keep it out'],
    ['Mixing token types', 'Check typ, for example at+jwt for access tokens (RFC 9068)']])}
<h3>Go through the list with your own code</h3>
<p>Look at the third line. In the header there can also be an address at which the key is supposed to be. If your program fetches the key from there, the attacker simply signs with a key of their own and gives their own address. Keys come only from the place that you have entered in your settings.</p>
<p>The fifth line concerns HS256. A secret such as &ldquo;secret123&rdquo; can be tried out by a computer in seconds, on its own, without asking your server a single time, since the attacker has a token and can compare. Take 32 random bytes.</p>
<p>And the last line prevents a confusion that you will understand better in the next chapter: a token that is intended for logging in must not be accepted at an interface, and the other way round.</p>
{note('Use a maintained library and pass it the expected algorithms, issuer and audience explicitly.', 'tip')}
<p>In practice this means that the call of your library contains at least four things: the token, the key set, the expected method and the expected values for issuer and audience. If there are only two things in the call, token and key, then something is missing. Look into old projects for this. It is a five-minute check that has uncovered many gaps.</p>
''', kw=['alg none', 'algorithm confusion', 'RFC 8725', 'JWT best practice', 'kid injection', 'jku', 'typ', 'at+jwt'])

K.lesson('keys', 'Signing keys: rotation and the Storm-0558 lesson', f'''
<h3>Whoever has the stamp makes the passports</h3>
<p>All interfaces trust the signature. So the whole system hangs on one single thing: that nobody except the issuer has the private key. Whoever has it does not need to break in anywhere. They write themselves a token: &ldquo;I am the director&rdquo;, and all doors open. No failed attempts, no password, no second factor.</p>
<p>In 2023 it happened.</p>
{case('Storm-0558', 'May to June 2023, report April 2024', 'A stolen old signing key plus a validation gap let attackers forge tokens for enterprise email.', 'Keep signing keys in HSMs, rotate them, check issuer and key per tenant, and log enough to spot forged tokens.')}
<p>Two mistakes had to come together. The first: an old key from 2016 fell into the wrong hands. It was intended only for private customers and should have been taken out of use long before. The second: the check for company mailboxes did not look at whether this key was allowed to sign for companies at all. It only saw &ldquo;this is a key from Microsoft&rdquo;. Each of these mistakes on its own would have been bad but not a catastrophe.</p>
<p>It was discovered by an analyst in the US State Department who noticed that mailboxes were being accessed in an unusual way. This was possible because the department had paid for more detailed logs. After the incident Microsoft made more of these logs available to all customers.</p>
<h3>What follows from this for you</h3>
<p>The private key belongs in hardware that never gives it out. This is called an HSM, and with cloud providers you can rent it as a service. Your program sends the data there and gets a signature back.</p>
<p>Change the keys regularly, for example every three months, and practise it. A company that has never changed its key does not know whether it can. On the day on which it has to happen quickly it will be the wrong moment to learn.</p>
<p>And connect every key with what it is allowed to do: this one signs for this issuer, for these customers, with this method. If it turns up elsewhere, it is refused, even if the signature is right.</p>
{deep('Selective disclosure JWT', '<p>RFC 9901, published in November 2025, defines SD-JWT, where the holder can reveal only some claims, such as being over 18 without showing a birth date. It is used by the EU digital identity wallets you meet in the last section.</p>')}
<p>This idea is worth a moment. At the cinema you want to prove that you are 18. Today you show your identity card, and the person at the box office also sees your address and your exact date of birth. With selective disclosure you would show only &ldquo;over 18: yes&rdquo;, signed by the state, and everything else remains covered. We will come back to this in the last part, with the digital wallets.</p>
<h3>Changing a key without anybody noticing</h3>
<p>Suppose that your tokens live for one hour, and the interfaces keep the key set for up to a day. How do you change the key so that nobody is locked out?</p>
<p>Day 1: you make a new pair of keys and put the public part in the set beside the old one. You still sign with the old one. Day 3: by now every interface has fetched the set again at least once and knows both. Now you begin to sign with the new one. Day 3 plus one hour: the last token signed with the old one has expired. Day 4: you take the old one out of the set.</p>
<p>The mistake that happens most often is to do steps one and two at the same time. Then for up to a day tokens arrive with a <code>kid</code> that some interfaces do not know, and part of the users cannot get in. It is hard to find, because it affects only some, and because the next day everything works again by itself.</p>
<p>In an emergency, when the key has been stolen, this calm order does not apply. Then the old one goes out at once, everybody has to log in again, and that is all right.</p>
{ladder(
    '<p>A JWT is a sealed envelope with a window.</p>',
    '<p>Claims, signing with HS256 or RS256, JWKS and kid.</p>',
    '<p>Fixed algorithms, issuer and audience checks, key rotation.</p>',
    '<p>HSM keys, multi tenant validation, SD-JWT, forged token detection.</p>')}
<p>A wrong belief: &ldquo;A JWT is encrypted, after all it looks like it.&rdquo; You have taken one apart yourself in the first lesson of this chapter. There is an encrypted variant, JWE, but what you meet every day is only signed. Treat everything in it as if it were written on a postcard.</p>
{grow('Read a JWT and explain the window.', 'Sign and verify a token.', 'Run a signing key programme.')}
''', kw=['signing key', 'key rotation', 'HSM', 'Storm-0558', 'CSRB', 'forged tokens', 'SD-JWT', 'RFC 9901'])

K.lesson('recap', 'Chapter summary', f'''
<p>A JWT consists of a header, contents and a signature. Everybody can read it, and only checking the signature proves that it is genuine. HS256 uses a shared secret, RS256, ES256 and EdDSA use a pair of keys whose public part is in the JWKS. The program itself decides which methods and keys are allowed and does not believe what the token says about it. Issuer, audience and expiry are always checked. The private key belongs in hardware and is changed regularly, as the case of Storm-0558 shows.</p>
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
