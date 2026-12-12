# OAuth 2.1: tokens in depth. Checked against RFC 9068 (JWT profile for access tokens, Oct 2021), RFC 7662 (token
# introspection), RFC 7009 (token revocation), RFC 8707 (resource indicators), RFC 9449 (DPoP, Sep 2023), RFC 8705
# (mutual TLS client auth and certificate bound tokens), RFC 8693 (token exchange), RFC 9700 (refresh token rotation or
# sender constraint for public clients), and GitHub's security notice of 15 Apr 2022 on OAuth tokens issued to Heroku
# and Travis CI being stolen and used to download private repositories. Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-tokens')
K = Kit()

K.code('aud', r'''
# An API must check the audience: a token made for one API must not work on another
def accept(token, me, now):
    if token["aud"] != me:
        return "reject: token is for " + token["aud"]
    if now >= token["exp"]:
        return "reject: expired"
    return "accept"

t = {"iss": "https://id.example", "aud": "https://photos.example", "exp": 900, "scope": "photos.read"}
print("photos API :", accept(t, "https://photos.example", 100))
print("payroll API:", accept(t, "https://payroll.example", 100))
print("photos later:", accept(t, "https://photos.example", 1000))
''')

K.lesson('kinds', 'Two kinds of access token: opaque and JWT', f'''
{talk('An access token can be an opaque random string, like a cloakroom number, or a self contained JSON Web Token that carries its own claims and signature. With an opaque token, the API asks the authorization server what it means, using token introspection from RFC 7662. With a JWT access token, described in RFC 9068, the API checks the signature itself and reads the claims, which is faster, but the token keeps working until it expires even if you revoke it. Many systems use short lived JWTs for APIs and opaque refresh tokens.')}
{versus('Opaque token', 'JWT access token (RFC 9068)', [
    ['Looks like', 'Random string', 'Three base64url parts with dots'],
    ['API learns meaning by', 'Introspection call (RFC 7662)', 'Checking the signature and reading claims'],
    ['Revocation', 'Takes effect at once', 'Only when it expires, unless the API checks a list'],
    ['Leaks data if read', 'No', 'Claims are readable by anyone, so keep them minimal']])}
{scene('the cloakroom number and the passport', '<p>A cloakroom number means nothing until the attendant looks it up. A passport carries your details and a stamp anyone can check. Opaque tokens are cloakroom numbers. JWTs are passports.</p>')}
''', kw=['opaque token', 'JWT access token', 'RFC 9068', 'token introspection', 'RFC 7662', 'self contained token'])

K.lesson('aud', 'Audience and resource indicators', f'''
{talk('A token should say which API it is for, in the aud, or audience, claim. Every API must reject tokens meant for someone else, otherwise a token for a harmless photo API could be replayed against the payroll API. When a client needs tokens for several APIs, RFC 8707 resource indicators let it ask for one token per API, each with its own audience. The program shows an API checking audience and expiry.')}
{run('aud')}
{note('Missing audience checks are one of the most common token bugs in API reviews.', 'warn')}
''', kw=['audience', 'aud claim', 'resource indicators', 'RFC 8707', 'token replay', 'confused deputy'])

K.lesson('bind', 'Sender constrained tokens: DPoP and mutual TLS', f'''
{talk('A bearer token works for anyone who holds it. A sender constrained token only works for the client that holds a private key. With DPoP, from RFC 9449, the client makes a key pair, and with every request it sends a small signed proof that names the HTTP method, the URL, the time and a hash of the access token. The token itself is bound to the public key. A thief who copies the token cannot make new proofs. Mutual TLS, from RFC 8705, does the same with a client certificate. The animation compares a stolen bearer token with a stolen DPoP token.')}
{viz('ztdpop')}
{flow('One DPoP protected API call', [
    ('Client', 'Client', 'Sign a DPoP proof: method GET, URL, time, random id, hash of the access token'),
    ('Client', 'API', 'Authorization: DPoP <token> and the DPoP proof header'),
    ('API', 'API', 'Check the proof signature, method, URL, time, unused id, and that the key matches the token cnf claim'),
    ('API', 'Client', '200 OK. A copied token without the private key fails')])}
''', kw=['sender constrained token', 'proof of possession', 'DPoP', 'RFC 9449', 'mutual TLS', 'RFC 8705', 'cnf claim', 'jkt'])

K.lesson('refresh', 'Refresh token rotation and revocation', f'''
{talk('Refresh tokens live long, so they need extra care. With rotation, every time the client uses a refresh token it gets a new one, and the old one stops working. If an old one is ever used again, the server knows something is wrong, because only a thief would hold an old copy, and it cancels the whole family of tokens. RFC 9700 asks public clients to use either rotation or sender constrained refresh tokens. Revocation, from RFC 7009, lets an app or admin cancel a token at once. The program simulates rotation with reuse detection.')}
{poly('rotate', 'Refresh token rotation with reuse detection', py=r"""
family = {"active": "rt-1", "used": set(), "revoked": False}

def refresh(rt):
    if family["revoked"]:
        return "family revoked: sign in again"
    if rt in family["used"]:
        family["revoked"] = True
        return "REUSE of " + rt + ": revoke everything"
    if rt != family["active"]:
        return "unknown token"
    family["used"].add(rt)
    n = int(rt.split("-")[1]) + 1
    family["active"] = f"rt-{n}"
    return "ok, new refresh token " + family["active"]

print("app  :", refresh("rt-1"))
print("app  :", refresh("rt-2"))
print("thief:", refresh("rt-2"))
print("app  :", refresh("rt-3"))
""", js=r"""
const family = { active: "rt-1", used: new Set(), revoked: false };

function refresh(rt) {
  if (family.revoked) return "family revoked: sign in again";
  if (family.used.has(rt)) {
    family.revoked = true;
    return "REUSE of " + rt + ": revoke everything";
  }
  if (rt !== family.active) return "unknown token";
  family.used.add(rt);
  const n = Number(rt.split("-")[1]) + 1;
  family.active = `rt-${n}`;
  return "ok, new refresh token " + family.active;
}

console.log("app  :", refresh("rt-1"));
console.log("app  :", refresh("rt-2"));
console.log("thief:", refresh("rt-2"));
console.log("app  :", refresh("rt-3"));
""", ts=r"""
interface Family { active: string; used: Set<string>; revoked: boolean }
const family: Family = { active: "rt-1", used: new Set<string>(), revoked: false };

function refresh(rt: string): string {
  if (family.revoked) return "family revoked: sign in again";
  if (family.used.has(rt)) {
    family.revoked = true;
    return "REUSE of " + rt + ": revoke everything";
  }
  if (rt !== family.active) return "unknown token";
  family.used.add(rt);
  const n = Number(rt.split("-")[1]) + 1;
  family.active = `rt-${n}`;
  return "ok, new refresh token " + family.active;
}

console.log("app  :", refresh("rt-1"));
console.log("app  :", refresh("rt-2"));
console.log("thief:", refresh("rt-2"));
console.log("app  :", refresh("rt-3"));
""")}
{case('Heroku and Travis CI tokens on GitHub', 'April 2022', 'OAuth tokens that GitHub had issued to the Heroku and Travis CI integrations were stolen and used to download private repositories of dozens of organisations, including npm.', 'Bind or rotate integration tokens, keep scopes small, watch for unusual repository downloads, and revoke integration tokens quickly.')}
''', kw=['refresh token rotation', 'reuse detection', 'token family', 'revocation', 'RFC 7009', 'Heroku', 'Travis CI', 'GitHub 2022'])

K.lesson('exchange', 'Token exchange between services', f'''
{talk('Inside a company, one service often calls another on the user’s behalf. Passing the user’s original token along is risky, because every service then holds a token that works everywhere. RFC 8693 token exchange lets a service swap the incoming token for a new one with a smaller scope and the right audience for the next hop. This is the zero trust idea of least privilege applied to every step of a request.')}
{ladder(
    '<p>Tokens can be numbers to look up or passports to check.</p>',
    '<p>Audience, expiry, introspection and revocation.</p>',
    '<p>DPoP and mTLS binding, refresh rotation with reuse detection.</p>',
    '<p>Token exchange, per hop audiences, transaction tokens across microservices.</p>')}
{grow('Explain cloakroom numbers and passports.', 'Check audience and rotate refresh tokens.', 'Design token flows across microservices.')}
''', kw=['token exchange', 'RFC 8693', 'on behalf of', 'downscoping', 'microservices', 'transaction tokens'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Opaque vs JWT</b>: introspection (RFC 7662) or self contained JWT (RFC 9068).',
    '<b>Audience</b>: APIs reject tokens for someone else. RFC 8707 asks for one token per API.',
    '<b>Binding</b>: DPoP (RFC 9449) and mTLS (RFC 8705) make stolen tokens useless.',
    '<b>Refresh</b>: rotate, detect reuse, revoke (RFC 7009). GitHub integration tokens stolen in April 2022.',
    '<b>Token exchange</b> (RFC 8693): smaller tokens for each hop.'],
    'OAuth 2.2: JSON Web Tokens and how to check them.')}
{files('Two tasks: check audience and detect refresh token reuse.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'An opaque token is', ['A token with readable claims', 'A random string the API must look up', 'A password', 'A cookie'], 1, 'Cloakroom number.', 'Introspection tells the API what it means.')
K.quiz('e', 'The aud claim says', ['Who the user is', 'Which API the token is for', 'When it expires', 'The scope'], 1, 'Audience.', 'APIs must check it.')
K.quiz('e', 'Refresh token rotation means', ['Never changing', 'Each use returns a new refresh token and retires the old one', 'Spinning keys', 'Daily passwords'], 1, 'One time use.', 'Reuse then shows theft.')
K.quiz('m', 'A JWT access token is revoked. When does it stop working at an API that only checks signatures?', ['At once', 'When it expires', 'Never', 'After a reboot'], 1, 'Self contained.', 'Keep JWT lifetimes short.')
K.quiz('m', 'DPoP stands for', ['Data Protection over Ports', 'Demonstrating Proof of Possession', 'Digital Proof of Password', 'Direct Path of Packets'], 1, 'Proof of possession.', 'RFC 9449.')
K.quiz('m', 'What does a DPoP proof include?', ['The password', 'HTTP method, URL, time, a random id and the access token hash, signed by the client key', 'Only the token', 'The user name'], 1, 'Signed request facts.', 'It cannot be reused for another call.')
K.quiz('m', 'Token introspection is defined in', ['RFC 7662', 'RFC 6749', 'RFC 9700', 'RFC 7519'], 0, 'Introspection.', 'Revocation is RFC 7009.')
K.quiz('h', 'An old refresh token is used again after rotation. What should the server do?', ['Accept it', 'Treat it as theft and revoke the whole token family', 'Ignore', 'Email the user only'], 1, 'Reuse detection.', 'Only a copy would be old.')
K.quiz('h', 'In April 2022, attackers used stolen OAuth tokens issued to', ['Slack', 'Heroku and Travis CI', 'Zoom', 'Dropbox'], 1, 'Integrations.', 'They downloaded private repositories.')
K.quiz('h', 'Why exchange a token before calling the next service?', ['Speed', 'To get a smaller scope and the correct audience for that hop', 'Fun', 'Logging'], 1, 'Least privilege.', 'RFC 8693.')
K.quiz('x', 'Interview: an API accepts any valid token from your identity provider. What is missing and why does it matter?', ['Nothing', 'The audience check. Without it a token for another API can be replayed here. Also check scope and expiry and prefer sender constrained tokens', 'A longer token', 'A cookie'], 1, 'Audience.', 'Confused deputy risk.')

K.calc('e', 'A JWT access token lives 5 minutes. It was revoked 2 minutes after issue. How many minutes can it still be used at a signature only API?', '3', 'Until expiry.', ['5 - 2.', 'Minutes.', eq('3 minutes')], check=3)
K.calc('e', 'A client rotates its refresh token every hour for 24 hours. How many refresh tokens are issued after the first?', '24', 'One per rotation.', ['24 rotations.', 'One each.', eq('24')], check=24)
K.calc('m', 'Introspection takes 20 ms per call. An API gets 500 calls a second. How many seconds of introspection per second without caching?', '10', 'Multiply.', ['500 &times; 20 ms = 10000 ms.', '/ 1000.', eq('10 seconds, so cache or use JWTs')], check=10)
K.calc('m', 'A DPoP proof is accepted for 60 seconds. Clocks differ by 15 seconds. What is the longest gap in seconds a proof can still be valid?', '75', 'Add skew.', ['60 + 15.', 'Seconds.', eq('75')], check=75)
K.calc('h', 'A token family has 30 rotations. A thief reuses one old token. How many tokens get revoked including the active one?', '31', 'All in the family.', ['30 used + 1 active.', 'All revoked.', eq('31')], check=31)
K.calc('h', 'A stolen bearer token has 50 minutes left. A DPoP bound token is stolen too. How many minutes can the thief use the DPoP token without the key?', '0', 'No proof.', ['Each call needs a new signed proof.', 'No key, no proof.', eq('0')], check=0)

K.assign('aud', 'e', 'Check the audience',
         '<p>Write <code>accept(token, me, now)</code>. Return "aud" if token["aud"] differs from me, "exp" if now is at or after token["exp"], else "ok".</p>',
         '''
def accept(token, me, now):
    # your code here
    pass
''', [('accept({"aud": "a", "exp": 10}, "a", 5)', 'ok'), ('accept({"aud": "b", "exp": 10}, "a", 5)', 'aud'), ('accept({"aud": "a", "exp": 10}, "a", 10)', 'exp')],
         '''
def accept(token, me, now):
    if token["aud"] != me:
        return "aud"
    if now >= token["exp"]:
        return "exp"
    return "ok"
''', 'Two comparisons.', '<p>Audience first, then expiry.</p>')
K.assign('reuse', 'm', 'Spot refresh token reuse',
         '<p>Write <code>first_reuse(events)</code>. events is a list of refresh tokens in the order they were presented. Return the first token that appears a second time, or None.</p>',
         '''
def first_reuse(events):
    # your code here
    pass
''', [('first_reuse(["r1", "r2", "r3"])', None), ('first_reuse(["r1", "r2", "r2", "r3"])', 'r2'), ('first_reuse(["r1", "r2", "r1", "r2"])', 'r1')],
         '''
def first_reuse(events):
    seen = set()
    for t in events:
        if t in seen:
            return t
        seen.add(t)
    return None
''', 'Remember what you have seen.', '<p>This is how reuse detection spots a copied refresh token.</p>')

K.must('Token kinds', 'Opaque tokens use introspection (RFC 7662). JWT access tokens (RFC 9068) are checked locally and live until expiry.')
K.must('Audience', 'Every API checks aud. RFC 8707 resource indicators request one token per API.')
K.must('Sender constraint', 'DPoP (RFC 9449, Sep 2023) and mTLS (RFC 8705) bind tokens to a client key, so stolen copies fail.')
K.must('Refresh', 'Rotate with reuse detection or sender constrain (RFC 9700). Revoke with RFC 7009. Heroku and Travis CI GitHub tokens were stolen in April 2022.')
K.must('Token exchange', 'RFC 8693 swaps a token for a smaller one with the right audience for the next service.')

T = K.topic(
    slug='zt-tokens', topic='zt-tokens', step=(2, 'Tokens', 'zt-o2', 'What is inside a token, how APIs check it, and how to stop stolen tokens working.', 'OAuth 2.0 and OpenID Connect'),
    title='Tokens in depth: audience, introspection, DPoP, rotation and exchange', short='Tokens', badge='2.1', minutes=50,
    lead='Opaque and JWT access tokens, audience checks, introspection and revocation, DPoP and mutual TLS binding, refresh rotation with reuse detection, and token exchange between services.',
    desc='opaque token, JWT access token, RFC 9068, introspection, RFC 7662, revocation, RFC 7009, audience, RFC 8707, DPoP, RFC 9449, mTLS, RFC 8705, refresh token rotation, reuse detection, token exchange, RFC 8693',
    summary='Token types, audience, binding, rotation and exchange.',
    keywords=['access token', 'audience', 'DPoP', 'rotation', 'token exchange'],
    recap='<p>Check who the token is for, keep it short, bind it to a key, and rotate what lives long.</p>',
    added='2026-12-07')
