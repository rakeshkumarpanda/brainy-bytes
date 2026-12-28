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
<h3>The key says nothing about the driver</h3>
<p>A car stops in front of the hotel. Somebody gets out and hands the porter a key. What does the porter know now? That this person can drive this car. They do not know what the person is called. Perhaps it is the owner, perhaps the owner&rsquo;s daughter, perhaps an employee of a rental company.</p>
<p>An access token from the previous chapters is such a key. It opens an interface. Even so, for years developers have drawn the conclusion: &ldquo;Whoever brings me a token for Ana&rsquo;s calendar is Ana.&rdquo; That is as wrong as with the car. Many apps have a token for Ana&rsquo;s calendar.</p>
<p>What was missing was a second document that says clearly: &ldquo;The person who has just logged in with me is number 1842. She did it at 9:03, with a passkey, and I am writing this for you, the printing shop.&rdquo; This document is the ID token, and the standard for it is called OpenID Connect, OIDC for short.</p>
{wwh('A thin identity layer on top of OAuth 2.0 that tells an app who signed in.',
     'One trusted identity provider for many apps, so people sign in once, strongly, and apps never handle passwords.',
     'Ask for scope openid in the code flow. Get an ID token, check it, then create the app session.')}
<h3>Two cards for two people</h3>
{scene('the school gate and the canteen', '<p>The school office checks you once and gives you two cards. One says who you are, for the class teacher to see. The other says you may buy lunch, for the canteen. Showing the canteen card to the teacher, or the reverse, is a mistake. ID tokens are for the app, access tokens are for APIs.</p>')}
<p>The example with the school contains the most important rule of this chapter. Both cards come from the same office, on the same morning, for the same child. But they are meant for different readers. The ID token is for the app. The app reads it once, right after the login, and then it is no longer needed. The access token is for the interface. The app does not read it at all but passes it on.</p>
{versus('Access token', 'ID token', [
    ['Made for', 'The API (resource server)', 'The app (client)'],
    ['Says', 'What the app may do', 'Who signed in, when and how'],
    ['Send it to APIs', 'Yes', 'Never'],
    ['Format', 'Opaque or JWT', 'Always a signed JWT']])}
<p>Two mix-ups happen again and again. In the first an app sends the ID token to an interface. It works, since the interface can check the signature. But the ID token does not say what is allowed, and its <code>aud</code> contains the name of the app and not of the interface. In the second an app takes an access token as proof that somebody is logged in. If you remember which card is for the teacher and which is for the canteen, neither will happen to you.</p>
<h3>Where you have already used it</h3>
<p>&ldquo;Sign in with Google&rdquo;, &ldquo;Sign in with Microsoft&rdquo;, the login page of your company that opens twenty programs: behind almost all of them there is OIDC. The app has no list of passwords, no page for forgotten passwords and no second factor of its own. All of that is taken care of by one single place that does nothing else.</p>
<p>OIDC is only a thin layer on top of OAuth. The process is the one from the chapter before last, with the code and PKCE. What is new is one word in the request, <code>openid</code>, and one additional token in the answer.</p>
''', kw=['OpenID Connect', 'OIDC', 'ID token', 'single sign on', 'SSO', 'scope openid', 'ISO/IEC 26131', 'identity layer'])

K.lesson('flow', 'An OIDC sign in, step by step', f'''
<h3>The same way with one more document</h3>
<p>You press &ldquo;Sign in with the school&rdquo;. The app sends your browser to the identity provider. In the address there is what you already know, and in addition <code>scope=openid</code> and a random number called <code>nonce</code>. You log in. The browser comes back with a code. The app exchanges it and receives two tokens, the one for the interfaces and the ID token.</p>
<p>And now comes the part where many programs are careless. The app has to check the ID token before it believes it.</p>
{viz('ztoidc')}
<p>The animation shows the five checks in their order. First comes the signature: was this really written by our provider? Then the issuer: is its name in it? Then the audience: was it written for me, the printing app? Then the expiry. And finally the nonce. Only when all five are right does the app create its session.</p>
<p>Try out the two suggestions for wrong tokens. The one for another app is particularly instructive. The signature is genuine, the issuer is right, it has not expired. It is a flawless document, only for somebody else. Imagine that a dubious game also uses &ldquo;Sign in with Google&rdquo;. You log in there once, and the operator now has a genuine ID token about you. If the printing app did not check the audience, the operator could show it there and would be you.</p>
{run('idtoken')}
<p>The program is the same thing in code. The first token gets through, and at the end there is the key by which the user is recognised. The second was intended for <code>other-app</code>. The third has an old nonce.</p>
<h3>What the nonce is good for</h3>
<p>The nonce is a number that is used once. The app rolls the dice before the login, remembers the number in your browser, and sends it along. The provider writes it into the ID token. If the token comes back, the app compares.</p>
<p>Suppose that somebody has got hold of an old ID token of yours, from a log for example. It has not yet expired. They try to slip it to the app. But the app is waiting for the number that it has just thought up, and in the old token there is a different one. It is the same idea as with the challenge in WebAuthn: an answer is only valid for the question that has just been asked.</p>
{table(['ID token claim', 'Why the app cares'], [
    ['iss and sub', 'Together they are the stable user key'],
    ['aud', 'Must contain this app’s client_id'],
    ['exp and iat', 'Fresh and not expired'],
    ['nonce', 'Matches the one this app sent, stops replay'],
    ['auth_time', 'When the person really signed in'],
    ['acr and amr', 'How strong the sign in was, for example a passkey']])}
<p>The last two lines of the table are worth a second look. <code>auth_time</code> says when the person really proved who they are. This may have been this morning, for a provider remembers you, and the second app of the day gets a token without your having to do anything. If the app is about to transfer money, it may want something fresher. It can say in its request: &ldquo;Please check again if it was more than five minutes ago.&rdquo; And <code>amr</code> says how the check was done, for instance with a password or with a key. An app for administrators can demand from this that it was a strong method.</p>
''', kw=['nonce', 'auth_time', 'acr', 'amr', 'ID token validation', 'openid-configuration', 'discovery', 'JWKS', 'UserInfo'])

K.lesson('key', 'Use iss plus sub, never email, as the user key', f'''
<h3>The postman and the change of name</h3>
<p>In a village a new teacher keeps a list of the children by their first names. This goes well until a second Ana comes. So they write down the address as well. Then a family moves house, and another family moves into the old house with a daughter called Ana. At last the teacher gives each child a number that never changes and is never given to anybody else.</p>
<p>An app faces the same question. An ID token comes in. Which account does it belong to? In it there are a name, an e-mail address and <code>sub</code>, a long ugly number. The temptation is great to take the e-mail address. It is readable, and everyone has one.</p>
<p>But e-mail addresses change, on marriage, with a new company name, with a new provider. They are also given to others: Ana leaves, her address is deleted, and a year later a new Ana gets the same one. And, worst of all, with some providers the owner of an account can enter whatever they like as the address.</p>
{case('nOAuth', 'June 2023', 'Apps that trusted the mutable email claim from Entra ID could be tricked into signing in the wrong person.', 'Store iss plus sub (or Microsoft oid plus tid) as the account key. Treat email as a label, not an identity.')}
<p>Nobody broke in here. An attacker created an account of their own in an environment of their own, wrote the victim&rsquo;s address in the field for the e-mail, and pressed &ldquo;Sign in with Microsoft&rdquo;. The token was genuine, the signature was right. The app read the e-mail and opened the victim&rsquo;s account.</p>
<h3>The right key</h3>
<p>The correct key consists of two parts: <code>iss</code>, the issuer, and <code>sub</code>, the number that the issuer has assigned. The issuer promises never to change this number and never to give it to anyone else. Why both parts? Because every issuer counts for itself. Number 77 at one is a different person from number 77 at another.</p>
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
<p>Look at the three logins in the program. The first creates a new account. In the second the same person comes with a changed address. The key is the same, so it is the same account. In the third somebody comes from a different provider with exactly the address that Ana had at first. The program does not fall for it: new account. At the end there are two accounts and not one.</p>
<p>But what if it really is Ana, who now wants to log in with a different provider? Then she has to prove it. She logs in in the old way first, and then presses &ldquo;Connect another login&rdquo; in her settings. Two proofs, one after the other, in the same session. Never connect accounts automatically just because the addresses are the same.</p>
<p>You may of course keep the e-mail address in order to write to Ana. It is a label on the folder and not the number of the folder.</p>
''', kw=['sub claim', 'iss', 'stable identifier', 'email claim', 'email_verified', 'nOAuth', 'account linking', 'oid', 'tid'])

K.lesson('more', 'Discovery, logout and the wider OIDC family', f'''
<h3>A visiting card at a fixed place</h3>
<p>You already know the discovery document from your lab. Each OIDC provider puts a page at <code>/.well-known/openid-configuration</code> with all the addresses that an app needs. Because of this you only have to enter one address in an app. A good library does the rest: it fetches the document, then the keys, and keeps both for a few hours.</p>
<p>If you connect two systems and it does not work, compare the <code>issuer</code> in this document with what you have entered, character by character. A slash at the end that is there in one and missing in the other is the most frequent reason for &ldquo;issuer mismatch&rdquo;.</p>
<h3>Logging out is harder than logging in</h3>
<p>In the morning you logged in once and opened six programs. In the evening you press &ldquo;Log out&rdquo; in one of them. What should happen?</p>
<p>Three things could be meant. Only this program ends. Or this program and the session at the provider end. Or everything ends everywhere. For the people at the computer in the library only the third is acceptable. For somebody at their desk the first would be enough.</p>
<p>OIDC has tools for this. With the first one the app sends your browser to the provider with the wish to end the session there too. With the second the provider informs the other programs, either by way of your browser or directly from server to server. The direct way is more reliable, because it does not depend on your browser still being open. Try it out in your project: log in to two apps, log out in one, and look at what the other does. Most teams have never tried this.</p>
<h3>When something becomes uncertain in between</h3>
<p>In the past a login was a moment. After it nobody asked any more until the evening. With Shared Signals this becomes a conversation. If the provider learns at 11:20 that Ana&rsquo;s laptop has been stolen, it tells all the apps immediately: &ldquo;Ana&rsquo;s sessions are no longer trustworthy.&rdquo; The apps end them within seconds. CAEP is the vocabulary for sessions, and RISC the one for entire accounts.</p>
<p>You recognise the first idea of zero trust in this: do not check once at the entrance, but continuously.</p>
{std([
    ['OpenID Connect Core 1.0', '2014, ISO/IEC 26131:2024', 'ID token, flows, claims'],
    ['OIDC Discovery', 'ISO/IEC 26132:2024', 'openid-configuration metadata'],
    ['FAPI 2.0 Security Profile', 'Final Feb 2025', 'High security OAuth and OIDC'],
    ['Shared Signals, CAEP, RISC', 'Final Sep 2025', 'Session and account risk events between parties']])}
<p>FAPI 2.0 in the table is a stricter version for banks. It takes the many options that OAuth and OIDC offer and crosses out all but the safest ones. Even if you do not build a bank, it is a good place to look something up: what is demanded there is considered the best state of the art today.</p>
{ladder(
    '<p>OIDC tells an app who signed in.</p>',
    '<p>ID token, nonce, the checks, iss plus sub.</p>',
    '<p>Discovery, JWKS, logout, acr and amr for step up.</p>',
    '<p>FAPI 2.0, shared signals, federation across many providers.</p>')}
<p>A wrong belief: &ldquo;If somebody logs in with Google, then Google sees everything that they do in my app.&rdquo; The provider sees that somebody logged in to your app and when. What happens afterwards in your app it does not see. The reverse is also worth knowing: you do not see the password and not the mailbox. If a user asks you about this, you can answer them in two sentences.</p>
{grow('Explain the two school cards.', 'Validate an ID token.', 'Design SSO with step up and shared signals.')}
''', kw=['discovery', 'openid-configuration', 'RP initiated logout', 'back channel logout', 'FAPI 2.0', 'Shared Signals', 'CAEP', 'RISC'])

K.lesson('recap', 'Chapter summary', f'''
<p>OpenID Connect adds to OAuth the information about who has logged in. The ID token is a signed letter from the provider to the app, and the access token is for interfaces. Before the app believes it, it checks the signature, the issuer, the audience, the expiry and the nonce. The key for an account is <code>iss</code> together with <code>sub</code> and never the e-mail address, as nOAuth has shown. All addresses are in the discovery document. Logging out should be tried out, and with Shared Signals providers and apps tell each other when something has become uncertain.</p>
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
