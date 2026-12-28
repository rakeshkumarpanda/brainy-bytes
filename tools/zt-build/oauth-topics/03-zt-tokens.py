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
<h3>A number or a passport</h3>
<p>You hand in your suitcase at the hotel and receive a tag with the number 47. The number says nothing. Whoever finds it learns nothing about you or the suitcase. If the porter wants to know what is meant by it, they have to look in their book.</p>
<p>At the border you show your passport. Everything is in it: name, date of birth, until when it is valid. The officer does not have to call anybody. They look at the hologram, see that it is genuine, and read.</p>
{scene('the cloakroom number and the passport', '<p>A cloakroom number means nothing until the attendant looks it up. A passport carries your details and a stamp anyone can check. Opaque tokens are cloakroom numbers. JWTs are passports.</p>')}
<p>Access tokens come in these two kinds. The opaque token is the tag with the number, a long random sequence. When an interface receives it, it asks the issuer: &ldquo;What does this mean?&rdquo; The answer contains to whom it belongs, what it may do and until when. This asking is called introspection.</p>
<p>The JWT is the passport. Everything is in the token itself, and it has a signature. The interface has fetched the public key of the issuer once and can from then on check every token by itself.</p>
{versus('Opaque token', 'JWT access token (RFC 9068)', [
    ['Looks like', 'Random string', 'Three base64url parts with dots'],
    ['API learns meaning by', 'Introspection call (RFC 7662)', 'Checking the signature and reading claims'],
    ['Revocation', 'Takes effect at once', 'Only when it expires, unless the API checks a list'],
    ['Leaks data if read', 'No', 'Claims are readable by anyone, so keep them minimal']])}
<h3>What it costs</h3>
<p>Let us calculate. An interface receives 2,000 requests per second. With opaque tokens it has to ask the issuer 2,000 times per second. If each question takes 5 milliseconds, every request becomes 5 milliseconds slower, and the issuer has to answer for everybody. If it fails, everything stands still. With JWTs the check takes a fraction of a millisecond, and the issuer notices nothing.</p>
<p>On the other hand: an employee is dismissed at 10:00. With opaque tokens the issuer strikes out the entry in its book, and the next request at 10:00 and one second is refused. With a JWT that is valid until 10:55, all doors keep on saying &ldquo;genuine and valid&rdquo; until 10:55. A passport does not know that it has been withdrawn.</p>
<p>So this is the exchange: speed and independence against immediate control. Most systems choose a middle way. The access token is a JWT but lives for only 5 to 15 minutes. The refresh token is opaque and is looked up in the book each time. So a withdrawal takes effect after 15 minutes at the latest, and the issuer is asked only four times an hour per user and not two thousand times a second.</p>
<p>And if you already know that 15 minutes are too long for certain actions, such as a transfer of money, ask the issuer in addition for just these.</p>
''', kw=['opaque token', 'JWT access token', 'RFC 9068', 'token introspection', 'RFC 7662', 'self contained token'])

K.lesson('aud', 'Audience and resource indicators', f'''
<h3>The right ticket for the wrong train</h3>
<p>A ticket from Pune to Mumbai is genuine. It is valid today. It has been paid for. And still you cannot fly to Delhi with it. It says what it is for.</p>
<p>In every token there should be a field <code>aud</code>, the audience. It says for which interface it was made. And every interface must look at whether its own name is there.</p>
<p>Why is this so important? Imagine that a company has two interfaces. One belongs to a small photo competition for the staff. A trainee built it. The other is the payroll. Both trust the same issuer. You send your token to the photo competition. The trainee has programmed it so that all tokens are written into a log file, for finding errors. Now somebody reads this log file and sends your token to the payroll. If the payroll only checks whether the token is genuine and valid, it opens. The security of the payroll then depends on how careful the trainee was.</p>
{run('aud')}
<p>The program has one token, made for the photos. The photo interface accepts it. The payroll reads <code>aud</code>, sees someone else&rsquo;s name and refuses. In the third line the token is at the right door but too late.</p>
{note('Missing audience checks are one of the most common token bugs in API reviews.', 'warn')}
<p>It is so easily forgotten because everything works without it. No test turns red, no user complains. You only notice that this line is missing when somebody exploits it. So write a test that sends a token meant for somebody else and expects a refusal. This one test is worth more than ten that check that the correct token gets through.</p>
<h3>One token per door</h3>
<p>If an app wants to speak to three interfaces, it should fetch three tokens. For this there is a parameter named <code>resource</code>, defined in RFC 8707. With it the app says at the issuer for which interface it would like the token. It feels cumbersome. But if one of the three interfaces is broken into, the attacker finds only tokens that open precisely this interface, which they already have.</p>
<h3>An example with three interfaces</h3>
<p>Let us follow a morning. Ana opens the school app at 8:00. It needs the timetable, the grades and the canteen, three interfaces. The app fetches three tokens. The first says <code>aud: timetable</code>, the second <code>aud: grades</code>, the third <code>aud: canteen</code>.</p>
<p>At 8:05 somebody finds a gap in the canteen interface and reads along with everything that arrives there. They now have tokens from 400 pupils. They try them out at the grades. The grades interface reads <code>aud: canteen</code> and refuses, 400 times. The damage is limited to the menu.</p>
<p>Now the same morning with a single token for everything, <code>aud: school</code>. It is simpler to program, by perhaps ten lines. At 8:05 the attacker has 400 tokens with which they can read the grades. The weakest of the three interfaces decides about the security of the strongest. Those ten lines are the cheapest protection in the entire system.</p>
''', kw=['audience', 'aud claim', 'resource indicators', 'RFC 8707', 'token replay', 'confused deputy'])

K.lesson('bind', 'Sender constrained tokens: DPoP and mutual TLS', f'''
<h3>A cheque with a name on it</h3>
<p>You can lose a banknote, and the finder is pleased. If you lose a cheque that has to be signed, the finder has a piece of paper. They would have to be able to imitate your signature.</p>
<p>A bearer token is a banknote. The idea now is to turn it into something for which one has to sign with every use. These are called sender constrained tokens.</p>
<p>With DPoP it works like this. The app makes a pair of keys. The private key stays with it. When it fetches a token, it shows the public one, and the issuer writes its fingerprint into the token: &ldquo;This token belongs to whoever has the key with this fingerprint.&rdquo; With each request the app now sends two things: the token, and a small fresh proof that it has just signed. In the proof it says: &ldquo;I want to fetch /photos with GET, it is 10:15 and 3 seconds, this is proof number 8812, and it belongs to this token.&rdquo;</p>
{flow('One DPoP protected API call', [
    ('Client', 'Client', 'Sign a DPoP proof: method GET, URL, time, random id, hash of the access token'),
    ('Client', 'API', 'Authorization: DPoP <token> and the DPoP proof header'),
    ('API', 'API', 'Check the proof signature, method, URL, time, unused id, and that the key matches the token cnf claim'),
    ('API', 'Client', '200 OK. A copied token without the private key fails')])}
{viz('ztdpop')}
<p>First play the bearer token in the animation. It gets into a log file by mistake. The thief sends it from another computer, and the interface answers 200. For the interface there is no difference between the thief and the app.</p>
<p>Then switch to DPoP. The thief has the token again. But for the request they need a proof, and for that they need the private key, which has never been in any log file. If they also copy an old proof, it does not help either: it is for a different second, perhaps for a different address, and its number has already been used.</p>
<p>Also change the place where the copy gets lost. You will see that with DPoP a log and a wrongly configured intermediate server lose their terror.</p>
<h3>The older sister</h3>
<p>There is a second way, mutual TLS. Here the app shows a certificate already when the encrypted connection is being set up, and the token is tied to this certificate. It is very strong and is used by banks above all, between servers. For browsers and phones it is impractical, because everybody would need a certificate and because servers in between often interrupt the encrypted connection. DPoP works one floor higher, in the request itself, and so gets through everywhere.</p>
<p>Do you need this for every application? No. For a page with recipes short-lived bearer tokens are enough. Begin where a stolen token would cost money or publish secrets.</p>
<p>One limit should be mentioned. If the malicious program is on the computer on which the app is running, then it may be able to have proofs signed by the app itself. Binding prevents the token from being carried away. It does not prevent misuse on the spot.</p>
''', kw=['sender constrained token', 'proof of possession', 'DPoP', 'RFC 9449', 'mutual TLS', 'RFC 8705', 'cnf claim', 'jkt'])

K.lesson('refresh', 'Refresh token rotation and revocation', f'''
<h3>The key that changes with every use</h3>
<p>Imagine a house key that turns into a new one each time you use it. You open the door, and in your hand there is a different key. The old one no longer fits.</p>
<p>One day a thief secretly makes a copy. Either you use yours first: then the copy is worthless. Or the thief uses theirs first: then yours no longer fits when you come home. In both cases one of the two sooner or later stands in front of the door with an old key. And the lock notices: &ldquo;This key has already been used. So there are two people with the same key.&rdquo; It does not know which one is the thief. So it locks both out and calls the owner.</p>
<p>This is precisely how rotation of refresh tokens works. Each use gives a new one, and the old one is struck out. If a struck out one turns up, then the entire family of tokens that go back to this login is declared invalid.</p>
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
<p>Follow the four lines. The app uses rt-1 and gets rt-2. It uses rt-2 and gets rt-3. Now the thief comes with a copy of rt-2. The server recognises: it has already been used. It cancels everything. In the last line the app itself comes with rt-3, which would be perfectly valid, and is refused too: sign in again.</p>
<p>This is unpleasant for the honest user, for they have to log in once. It is the price. The alternative would be a thief who can fetch new tokens for months.</p>
<h3>A detail that costs sleep</h3>
<p>In practice there is one difficulty. A phone uses its refresh token in the underground. The server receives the request and sends the new one, but the connection breaks off before the answer arrives. The phone still has the old one and tries again. For the server it looks like a theft.</p>
<p>Many systems therefore allow a short period of grace: for a few seconds the old one may be used a second time. Also make sure that your app does not start two renewals at the same time. If three parts of the app each notice that the token has expired, only one may fetch a new one, and the other two wait. This is the most frequent reason why users say &ldquo;I am logged out all the time&rdquo;.</p>
{case('Heroku and Travis CI tokens on GitHub', 'April 2022', 'OAuth tokens that GitHub had issued to the Heroku and Travis CI integrations were stolen and used to download private repositories of dozens of organisations, including npm.', 'Bind or rotate integration tokens, keep scopes small, watch for unusual repository downloads, and revoke integration tokens quickly.')}
<p>The case shows a second kind of refresh token that is easily forgotten: tokens that services hold for each other. A build service that has access to your code has a key, day and night, and nobody is sitting in front of it. For such tokens the same rules apply, and in addition somebody should look at whether the usage pattern changes. A service that normally fetches three projects and suddenly fetches three hundred deserves a question.</p>
''', kw=['refresh token rotation', 'reuse detection', 'token family', 'revocation', 'RFC 7009', 'Heroku', 'Travis CI', 'GitHub 2022'])

K.lesson('exchange', 'Token exchange between services', f'''
<h3>Do not hand on the master key</h3>
<p>You order something in an online shop. The order service calls the stock service, the stock service calls the delivery service, and the delivery service calls the address service. All of them must know on whose behalf they are working. The easiest way is to pass your token on, from hand to hand.</p>
<p>With this every one of these services has a token that can do everything that you can do. If the delivery service is broken into, the attacker finds the tokens of all customers there, and with them they can also order things and change passwords, although the delivery service never had to do with that.</p>
<p>Token exchange, RFC 8693, is the way out. The order service goes to the issuer: &ldquo;Here is Ana&rsquo;s token. Please give me one for the stock service with which one can only reserve goods.&rdquo; It passes this new one on. The stock service does the same for the next one.</p>
<p>In each token there is still on whose behalf it is: Ana. In addition it can contain who is acting for her: the order service. So one can later read in the log not only &ldquo;Ana reserved an article&rdquo; but &ldquo;the order service did it for Ana&rdquo;.</p>
<p>Of course this costs an additional question to the issuer at each step. You can keep the result for a few minutes. And you do not have to begin everywhere. Begin with the place where a powerful token meets a service that needs only very little of it.</p>
{ladder(
    '<p>Tokens can be numbers to look up or passports to check.</p>',
    '<p>Audience, expiry, introspection and revocation.</p>',
    '<p>DPoP and mTLS binding, refresh rotation with reuse detection.</p>',
    '<p>Token exchange, per hop audiences, transaction tokens across microservices.</p>')}
<p>A wrong belief: &ldquo;Between our own services we do not need to be so strict, they are all ours.&rdquo; This is the thinking of the castle with the moat. The attacker who has taken over one service is then one of yours, too.</p>
{grow('Explain cloakroom numbers and passports.', 'Check audience and rotate refresh tokens.', 'Design token flows across microservices.')}
''', kw=['token exchange', 'RFC 8693', 'on behalf of', 'downscoping', 'microservices', 'transaction tokens'])

K.lesson('recap', 'Chapter summary', f'''
<p>Access tokens are either random numbers that the interface has to look up or JWTs that it can check by itself. The first can be withdrawn at once, the second are fast. Each token names its audience, and each interface refuses those made for others. DPoP and mutual TLS tie a token to a key, so that a copy is worthless. Refresh tokens change with each use, and if an old one turns up, the whole family is cancelled. Between services tokens are exchanged for smaller ones and not passed on.</p>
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
