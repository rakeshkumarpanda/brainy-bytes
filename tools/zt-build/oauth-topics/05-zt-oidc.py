# OAuth 3.1: OpenID Connect. Checked against OpenID Connect Core 1.0 incorporating errata set 2 (published as ISO/IEC
# 26131:2024 in Oct 2024, with Discovery and the other core specs as ISO/IEC 26132 to 26139), OpenID Connect Discovery
# (.well-known/openid-configuration), the ID token validation rules in Core section 3.1.3.7, and Descope's "nOAuth"
# research (June 2023) on apps that used the mutable email claim from Microsoft Entra ID as the user key. Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-oidc')
K = Kit()

K.code('idtoken', r'''
# The checks an app runs on an ID token before it signs the person in (signature checked first, not shown)
def check_id_token(claims, expect):
    if claims["iss"] != expect["iss"]:
        return "wrong issuer"
    if expect["client_id"] not in (claims["aud"] if isinstance(claims["aud"], list) else [claims["aud"]]):
        return "not for this app"
    if expect["now"] >= claims["exp"]:
        return "expired"
    if claims.get("nonce") != expect["nonce"]:
        return "nonce mismatch: possible replay"
    return "sign in user " + claims["iss"] + " | " + claims["sub"]

expect = {"iss": "https://id.example", "client_id": "print-app", "now": 100, "nonce": "n-8f2a"}
good = {"iss": "https://id.example", "aud": "print-app", "exp": 400, "nonce": "n-8f2a", "sub": "248289761001"}
print(check_id_token(good, expect))
print(check_id_token({**good, "aud": "other-app"}, expect))
print(check_id_token({**good, "nonce": "old"}, expect))
''')

K.lesson('what', 'What OpenID Connect adds to OAuth', f'''
{talk('OAuth tells an app what it may do. It does not say who the person is. OpenID Connect, often called OIDC, adds exactly that. When the app asks for the scope openid, the identity provider returns an ID token next to the access token. The ID token is a signed JWT made for the app itself, saying who signed in, when, how, and at which provider. Sign in with Google, Sign in with Microsoft and most company single sign on today run on OIDC. OpenID Connect Core 1.0 came out in 2014 and in October 2024 was published as the international standard ISO/IEC 26131.')}
{wwh('A thin identity layer on top of OAuth 2.0 that tells an app who signed in.',
     'One trusted identity provider for many apps, so people sign in once, strongly, and apps never handle passwords.',
     'Ask for scope openid in the code flow. Get an ID token, check it, then create the app session.')}
{versus('Access token', 'ID token', [
    ['Made for', 'The API (resource server)', 'The app (client)'],
    ['Says', 'What the app may do', 'Who signed in, when and how'],
    ['Send it to APIs', 'Yes', 'Never'],
    ['Format', 'Opaque or JWT', 'Always a signed JWT']])}
{scene('the school gate and the canteen', '<p>The school office checks you once and gives you two cards. One says who you are, for the class teacher to see. The other says you may buy lunch, for the canteen. Showing the canteen card to the teacher, or the reverse, is a mistake. ID tokens are for the app, access tokens are for APIs.</p>')}
''', kw=['OpenID Connect', 'OIDC', 'ID token', 'single sign on', 'SSO', 'scope openid', 'ISO/IEC 26131', 'identity layer'])

K.lesson('flow', 'An OIDC sign in, step by step', f'''
{talk('OIDC uses the same authorization code flow with PKCE you already know, plus a few extras. The app adds scope openid and a random nonce. After you sign in, the token endpoint returns an ID token. The app checks its signature with the provider’s published keys, then checks the issuer, the audience, the expiry and that the nonce is the same one it sent, which stops an old ID token being replayed. Only then does the app create its own session. The animation lets you break each check.')}
{viz('ztoidc')}
{run('idtoken')}
{table(['ID token claim', 'Why the app cares'], [
    ['iss and sub', 'Together they are the stable user key'],
    ['aud', 'Must contain this app’s client_id'],
    ['exp and iat', 'Fresh and not expired'],
    ['nonce', 'Matches the one this app sent, stops replay'],
    ['auth_time', 'When the person really signed in'],
    ['acr and amr', 'How strong the sign in was, for example a passkey']])}
''', kw=['nonce', 'auth_time', 'acr', 'amr', 'ID token validation', 'openid-configuration', 'discovery', 'JWKS', 'UserInfo'])

K.lesson('key', 'Use iss plus sub, never email, as the user key', f'''
{talk('An email address can change, and in some identity providers it can be set to anything by the account owner. In June 2023, researchers at Descope showed that some apps using Sign in with Microsoft matched users only by the email claim. An attacker could set the email of their own Microsoft Entra account to a victim’s address and be signed in as the victim. They named it nOAuth. The fix is to key accounts on the issuer plus the sub claim, which never changes, and to use email only as a contact detail after checking email_verified.')}
{case('nOAuth', 'June 2023', 'Apps that trusted the mutable email claim from Entra ID could be tricked into signing in the wrong person.', 'Store iss plus sub (or Microsoft oid plus tid) as the account key. Treat email as a label, not an identity.')}
{poly('userkey', 'Pick a safe account key from ID token claims', py=r"""
accounts = {}

def sign_in(claims):
    key = claims["iss"] + "|" + claims["sub"]          # stable, unique per provider
    if key not in accounts:
        accounts[key] = {"email": claims.get("email")}
        return "new account " + key
    return "existing account " + key

print(sign_in({"iss": "https://id.example", "sub": "1001", "email": "ana@school.example"}))
print(sign_in({"iss": "https://id.example", "sub": "1001", "email": "ana.new@school.example"}))
print(sign_in({"iss": "https://other-idp.example", "sub": "77", "email": "ana@school.example"}))
print("accounts:", len(accounts))
""", js=r"""
const accounts = new Map();

function signIn(claims) {
  const key = claims.iss + "|" + claims.sub; // stable, unique per provider
  if (!accounts.has(key)) {
    accounts.set(key, { email: claims.email });
    return "new account " + key;
  }
  return "existing account " + key;
}

console.log(signIn({ iss: "https://id.example", sub: "1001", email: "ana@school.example" }));
console.log(signIn({ iss: "https://id.example", sub: "1001", email: "ana.new@school.example" }));
console.log(signIn({ iss: "https://other-idp.example", sub: "77", email: "ana@school.example" }));
console.log("accounts:", accounts.size);
""", ts=r"""
interface Claims { iss: string; sub: string; email?: string }
const accounts = new Map<string, { email?: string }>();

function signIn(claims: Claims): string {
  const key = claims.iss + "|" + claims.sub; // stable, unique per provider
  if (!accounts.has(key)) {
    accounts.set(key, { email: claims.email });
    return "new account " + key;
  }
  return "existing account " + key;
}

console.log(signIn({ iss: "https://id.example", sub: "1001", email: "ana@school.example" }));
console.log(signIn({ iss: "https://id.example", sub: "1001", email: "ana.new@school.example" }));
console.log(signIn({ iss: "https://other-idp.example", sub: "77", email: "ana@school.example" }));
console.log("accounts:", accounts.size);
""")}
''', kw=['sub claim', 'iss', 'stable identifier', 'email claim', 'email_verified', 'nOAuth', 'account linking', 'oid', 'tid'])

K.lesson('more', 'Discovery, logout and the wider OIDC family', f'''
{talk('Every OIDC provider publishes a discovery document at /.well-known/openid-configuration, listing its endpoints, its JWKS address and what it supports, so apps do not hard code anything. Logging out across apps uses RP initiated logout, front channel or back channel logout. For high value APIs such as open banking, the FAPI 2.0 security profile, final since February 2025, requires sender constrained tokens and pushed authorization requests. Shared Signals, with CAEP and RISC, finalised in September 2025, lets providers and apps tell each other when a session or account becomes risky.')}
{std([
    ['OpenID Connect Core 1.0', '2014, ISO/IEC 26131:2024', 'ID token, flows, claims'],
    ['OIDC Discovery', 'ISO/IEC 26132:2024', 'openid-configuration metadata'],
    ['FAPI 2.0 Security Profile', 'Final Feb 2025', 'High security OAuth and OIDC'],
    ['Shared Signals, CAEP, RISC', 'Final Sep 2025', 'Session and account risk events between parties']])}
{ladder(
    '<p>OIDC tells an app who signed in.</p>',
    '<p>ID token, nonce, the checks, iss plus sub.</p>',
    '<p>Discovery, JWKS, logout, acr and amr for step up.</p>',
    '<p>FAPI 2.0, shared signals, federation across many providers.</p>')}
{grow('Explain the two school cards.', 'Validate an ID token.', 'Design SSO with step up and shared signals.')}
''', kw=['discovery', 'openid-configuration', 'RP initiated logout', 'back channel logout', 'FAPI 2.0', 'Shared Signals', 'CAEP', 'RISC'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>OIDC</b>: identity layer on OAuth 2.0. Core 1.0 (2014), ISO/IEC 26131 since Oct 2024.',
    '<b>ID token</b>: signed JWT for the app. Check signature, iss, aud, exp, nonce.',
    '<b>User key</b>: iss plus sub. Email is a label, nOAuth (2023) shows why.',
    '<b>Family</b>: Discovery, logout, FAPI 2.0 (Feb 2025), Shared Signals with CAEP and RISC (Sep 2025).'],
    'OAuth 3.2: other grants for machines, TVs and back channels.')}
{files('Two tasks: validate an ID token and build a stable account key.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does OIDC add to OAuth?', ['Encryption', 'Who signed in, through an ID token', 'Faster APIs', 'Passwords'], 1, 'Identity layer.', 'OAuth alone only gives access.')
K.quiz('e', 'Which scope turns an OAuth request into OIDC?', ['email', 'openid', 'admin', 'profile.write'], 1, 'The magic word.', 'Then an ID token comes back.')
K.quiz('e', 'Who is the ID token made for?', ['The API', 'The app (client)', 'The browser', 'The attacker'], 1, 'Audience is the app.', 'Never send it to APIs.')
K.quiz('m', 'The nonce protects against', ['Weak passwords', 'Replay of an old ID token', 'XSS', 'Expiry'], 1, 'Number used once.', 'The app checks it matches.')
K.quiz('m', 'The safest stable user key is', ['Email', 'Display name', 'iss plus sub', 'Phone number'], 2, 'Never changes.', 'Email can change or be spoofed.')
K.quiz('m', 'Where does an app find a provider’s endpoints and keys?', ['In an email', '/.well-known/openid-configuration', 'In the ID token only', 'Hard coded'], 1, 'Discovery.', 'It lists the JWKS address.')
K.quiz('m', 'The amr claim tells you', ['The scope', 'How the person authenticated, for example with a passkey', 'The audience', 'Expiry'], 1, 'Methods.', 'Useful for step up.')
K.quiz('h', 'nOAuth (2023) was possible because apps', ['Used PKCE', 'Matched users by a mutable email claim', 'Used SAML', 'Checked nonce'], 1, 'Email as key.', 'Use iss plus sub.')
K.quiz('h', 'FAPI 2.0 requires', ['Implicit flow', 'Sender constrained tokens and pushed authorization requests', 'Passwords', 'SMS'], 1, 'High security.', 'Final since Feb 2025.')
K.quiz('h', 'CAEP is used to', ['Sign tokens', 'Send session and risk events between providers and apps', 'Encrypt email', 'Store passwords'], 1, 'Shared signals.', 'Final Sep 2025.')
K.quiz('x', 'Interview: an app signs users in by reading the access token from Google. What is wrong?', ['Nothing', 'Access tokens are for APIs and may not be for this app. Use the ID token, validate signature, iss, aud equals your client_id, exp and nonce, then key on iss plus sub', 'Use SAML', 'Use the email'], 1, 'Right token.', 'Classic confused deputy mistake.')

K.calc('e', 'An ID token lives 3600 seconds. How many hours?', '1', 'Divide.', ['3600 / 3600.', 'Hours.', eq('1 hour')], check=1)
K.calc('e', 'An app checks 5 claims (iss, aud, exp, nonce, sub) plus the signature. How many checks?', '6', 'Add.', ['5 claims.', '+ 1 signature.', eq('6 checks')], check=6)
K.calc('m', 'A nonce has 16 random bytes. How many bits?', '128', 'Times 8.', ['16 &times; 8.', 'Bits.', eq('128 bits')], check=128)
K.calc('m', 'A company has 120 apps. 90 use OIDC SSO. What percent?', '75', 'Divide.', ['90 / 120 = 0.75.', '&times; 100.', eq('75 percent')], check=75)
K.calc('h', 'An ID token: iat 1000, exp 1300, now 1250, skew allowed 60. Seconds of life left including skew?', '110', 'exp plus skew minus now.', ['1300 + 60 = 1360.', '1360 - 1250.', eq('110 seconds')], check=110)
K.calc('h', 'OIDC Core came out in 2014 and became ISO/IEC 26131 in 2024. How many years later?', '10', 'Subtract.', ['2024 - 2014.', 'Years.', eq('10 years')], check=10)

K.assign('validate', 'e', 'Validate ID token claims',
         '<p>Write <code>validate(c, iss, client_id, now, nonce)</code>. Return the first failing name among "iss", "aud", "exp", "nonce", else "ok". aud may be a string or a list.</p>',
         '''
def validate(c, iss, client_id, now, nonce):
    # your code here
    pass
''', [('validate({"iss": "i", "aud": "a", "exp": 9, "nonce": "n"}, "i", "a", 5, "n")', 'ok'), ('validate({"iss": "x", "aud": "a", "exp": 9, "nonce": "n"}, "i", "a", 5, "n")', 'iss'), ('validate({"iss": "i", "aud": ["b", "a"], "exp": 9, "nonce": "n"}, "i", "a", 5, "n")', 'ok'), ('validate({"iss": "i", "aud": "a", "exp": 9, "nonce": "m"}, "i", "a", 5, "n")', 'nonce'), ('validate({"iss": "i", "aud": "a", "exp": 5, "nonce": "n"}, "i", "a", 5, "n")', 'exp')],
         '''
def validate(c, iss, client_id, now, nonce):
    if c["iss"] != iss:
        return "iss"
    aud = c["aud"] if isinstance(c["aud"], list) else [c["aud"]]
    if client_id not in aud:
        return "aud"
    if now >= c["exp"]:
        return "exp"
    if c.get("nonce") != nonce:
        return "nonce"
    return "ok"
''', 'Check in order.', '<p>These are the core checks from OpenID Connect Core section 3.1.3.7.</p>')
K.assign('ukey', 'm', 'A stable account key',
         '<p>Write <code>user_key(c)</code> that returns iss + "|" + sub from the claims dict, ignoring email.</p>',
         '''
def user_key(c):
    # your code here
    pass
''', [('user_key({"iss": "https://id.example", "sub": "7", "email": "a@b.example"})', 'https://id.example|7'), ('user_key({"iss": "x", "sub": "1"})', 'x|1')],
         '''
def user_key(c):
    return c["iss"] + "|" + c["sub"]
''', 'Join two claims.', '<p>Email changes. iss plus sub does not.</p>')

K.must('OIDC', 'Identity layer on OAuth 2.0. Scope openid returns an ID token. Core 1.0 (2014), ISO/IEC 26131:2024.')
K.must('ID token checks', 'Signature with JWKS from discovery, iss, aud contains client_id, exp, nonce. Then create the app session.')
K.must('Tokens for whom', 'ID token for the app, access token for APIs. Never swap them.')
K.must('User key', 'iss plus sub, not email. nOAuth (Descope, June 2023) showed the email risk.')
K.must('Family', 'Discovery, logout, acr and amr, FAPI 2.0 (final Feb 2025), Shared Signals CAEP and RISC (final Sep 2025).')

T = K.topic(
    slug='zt-oidc', topic='zt-oidc', step=(3, 'Sign in and other grants', 'zt-o3', 'OpenID Connect for sign in, and the right grant for every kind of client.', 'OAuth 2.0 and OpenID Connect'),
    title='OpenID Connect: ID tokens, the checks and safe user keys', short='OpenID Connect', badge='3.1', minutes=45,
    lead='How OpenID Connect adds sign in to OAuth, every claim and check on an ID token, why iss plus sub is the only safe user key (nOAuth, 2023), and the wider family from discovery to FAPI 2.0 and shared signals.',
    desc='OpenID Connect, OIDC, ID token, scope openid, nonce, iss, sub, aud, auth_time, acr, amr, discovery, openid-configuration, JWKS, nOAuth, email claim, FAPI 2.0, CAEP, RISC, ISO/IEC 26131',
    summary='OIDC ID tokens, validation, stable user keys and the OIDC family.',
    keywords=['OpenID Connect', 'ID token', 'nonce', 'sub', 'SSO'],
    recap='<p>The ID token says who signed in. Check it fully and key the account on iss plus sub.</p>',
    added='2026-12-07')
