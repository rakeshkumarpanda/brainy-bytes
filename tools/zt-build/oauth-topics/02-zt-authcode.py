# OAuth 1.2: authorization code flow with PKCE. Checked against RFC 6749 sec. 4.1, RFC 7636 (PKCE, Sep 2015, appendix B
# test vector), RFC 9700 (Security BCP, Jan 2025: no implicit grant, no password grant, PKCE for public clients and
# recommended for all, exact redirect URI matching, state or PKCE against CSRF), RFC 8252 (native apps), RFC 9126
# (pushed authorization requests), RFC 10017 (browser-based apps BCP, Aug 2026, backend for frontend pattern) and
# RFC 9207 (iss parameter against mix up). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-authcode')
K = Kit()

K.code('redirect', r'''
# Exact redirect URI matching: the authorization server only sends codes to addresses it already knows
REGISTERED = {"https://print.example/callback"}

def ok_redirect(uri):
    return uri in REGISTERED        # exact string match, no prefixes, no wildcards

tries = [
    "https://print.example/callback",
    "https://print.example/callback/../evil",
    "https://print.example.evil.test/callback",
    "https://print.example/callback?next=https://evil.test",
]
for uri in tries:
    print("accept" if ok_redirect(uri) else "reject", uri)
''')

K.lesson('flow', 'The authorization code flow, step by step', f'''
{talk('This is the main OAuth flow, and the one you should use almost always. The app sends your browser to the authorization server with a request. You sign in there, on the real site, and approve. The authorization server sends your browser back to the app with a short, one time code in the address. The app then swaps that code for tokens in a direct, back channel call to the token endpoint. The tokens never travel through the browser address bar, where they could leak through history, logs or the Referer header.')}
{flow('Authorization code flow with PKCE', [
    ('App', 'App', 'Make a random code_verifier and its SHA-256 code_challenge'),
    ('App', 'Browser', 'Go to /authorize with client_id, redirect_uri, scope, state and code_challenge'),
    ('Person', 'Authorization server', 'Sign in on the real site and approve the scopes'),
    ('Authorization server', 'Browser', 'Redirect to redirect_uri with a one time code and state'),
    ('App', 'Authorization server', 'POST /token with the code and the code_verifier'),
    ('Authorization server', 'App', 'Checks SHA-256(verifier) equals the challenge, then returns tokens')])}
{scene('the coat check ticket', '<p>At a theatre you hand in your coat and get a numbered ticket. Later you swap the ticket for the coat. The code is that ticket. PKCE adds a secret you whisper to the attendant at the start, so a ticket picked up from the floor is useless to anyone else.</p>')}
''', kw=['authorization code flow', 'authorization endpoint', 'token endpoint', 'redirect_uri', 'state', 'front channel', 'back channel'])

K.lesson('pkce', 'PKCE: proof that the code is yours', f'''
{talk('PKCE, pronounced pixie, stands for Proof Key for Code Exchange and is RFC 7636. Before starting, the app makes a long random secret called the code_verifier and sends only its SHA-256 hash, the code_challenge, in the first request. When it swaps the code for tokens, it must show the original verifier. If a malicious app or a leaky log grabs the code on the way back, it does not have the verifier, so the code is worthless. RFC 9700 says public clients such as mobile and browser apps must use PKCE, and recommends it for every client. The program checks the official RFC 7636 test value in three languages.')}
{viz('ztpkce')}
{poly('pkce', 'Make a PKCE code_challenge with S256', py=r"""
import hashlib, base64

def challenge(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"      # test value from RFC 7636 appendix B
c = challenge(verifier)
print("code_challenge:", c)
print("matches RFC 7636:", c == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")
print("stolen code with a guessed verifier:", challenge("guess") == c)
""", js=r"""
async function challenge(verifier) {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return btoa(String.fromCharCode(...d)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function main() {
  const verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"; // test value from RFC 7636 appendix B
  const c = await challenge(verifier);
  console.log("code_challenge:", c);
  console.log("matches RFC 7636:", c === "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM" ? "True" : "False");
  console.log("stolen code with a guessed verifier:", (await challenge("guess")) === c ? "True" : "False");
}
main();
""", ts=r"""
async function challenge(verifier: string): Promise<string> {
  const d = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)));
  return btoa(String.fromCharCode(...d)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function main(): Promise<void> {
  const verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"; // test value from RFC 7636 appendix B
  const c = await challenge(verifier);
  console.log("code_challenge:", c);
  console.log("matches RFC 7636:", c === "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM" ? "True" : "False");
  console.log("stolen code with a guessed verifier:", (await challenge("guess")) === c ? "True" : "False");
}
main();
""")}
{note('Always use the S256 method. The plain method sends the verifier itself and only exists for very old devices.', 'warn')}
''', kw=['PKCE', 'RFC 7636', 'code_verifier', 'code_challenge', 'S256', 'authorization code interception', 'public client'])

K.lesson('rules', 'The rules that keep the flow safe', f'''
{talk('RFC 9700, the OAuth security best practice from January 2025, removed two old shortcuts. The implicit grant, which sent tokens straight in the browser address, must not be used. The resource owner password grant, where the app collects your password, must not be used either. Redirect URIs must match exactly what was registered, because a loose prefix match lets attackers send codes to their own page. The state value, or PKCE, stops cross site request forgery on the callback. The iss parameter from RFC 9207 tells the app which authorization server answered, which stops mix up attacks when an app talks to several.')}
{run('redirect')}
{table(['Rule', 'Stops'], [
    ['Authorization code with PKCE for every client', 'Stolen codes'],
    ['No implicit grant', 'Tokens leaking from the address bar and history'],
    ['No password grant', 'Apps collecting passwords and skipping MFA'],
    ['Exact redirect URI match', 'Codes sent to an attacker page'],
    ['state value or PKCE', 'Login CSRF on the callback'],
    ['iss in the response (RFC 9207)', 'Mix up between authorization servers'],
    ['Pushed authorization requests (RFC 9126)', 'Tampering with request parameters in the browser']])}
''', kw=['RFC 9700', 'implicit grant', 'password grant', 'ROPC', 'exact redirect matching', 'state', 'CSRF', 'mix up attack', 'RFC 9207', 'PAR', 'RFC 9126'])

K.lesson('apps', 'Browser apps, mobile apps and the BFF pattern', f'''
{talk('Where should tokens live? For a single page app in the browser, RFC 10017, the browser based apps best practice published in August 2026, prefers a backend for frontend, or BFF. A small server does the OAuth flow, keeps the tokens, and gives the browser only a normal HttpOnly session cookie. Then a script injected into the page cannot steal tokens. Mobile apps follow RFC 8252: open the sign in page in the system browser, never in an embedded web view, so the app cannot see the password, and use PKCE with a claimed https link or a private URI scheme.')}
{versus('Tokens in the browser', 'Backend for frontend (BFF)', [
    ['Where tokens live', 'JavaScript memory or storage', 'On the BFF server only'],
    ['If XSS happens', 'Script can read or use tokens', 'Script cannot read tokens, session cookie is HttpOnly'],
    ['Client type', 'Public client', 'Confidential client with its own secret or key'],
    ['RFC 10017 view', 'Allowed with care', 'Preferred for high value apps']])}
{ladder(
    '<p>The app gets a one time code, then swaps it for tokens.</p>',
    '<p>PKCE, state, exact redirect URIs.</p>',
    '<p>RFC 9700 rules, BFF for browser apps, system browser for mobile.</p>',
    '<p>PAR, iss checks, mix up defence, sender constrained tokens.</p>')}
{grow('Explain the coat check ticket.', 'Compute and check a PKCE challenge.', 'Design OAuth for web and mobile.')}
''', kw=['backend for frontend', 'BFF', 'RFC 10017', 'single page app', 'RFC 8252', 'native apps', 'system browser', 'embedded web view'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Code flow</b>: browser carries a one time code, the app swaps it for tokens on the back channel.',
    '<b>PKCE</b> (RFC 7636): verifier and S256 challenge make a stolen code useless.',
    '<b>RFC 9700</b>: no implicit, no password grant, exact redirect URIs, state or PKCE, iss checks.',
    '<b>Browser apps</b>: BFF keeps tokens off the page (RFC 10017). <b>Mobile</b>: system browser (RFC 8252).'],
    'OAuth 2.1: token types and sender constrained tokens.')}
{files('Two tasks: build a PKCE challenge and check redirect URIs.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In the code flow, what comes back in the browser address?', ['The password', 'A short one time code', 'The refresh token', 'Nothing'], 1, 'Coat ticket.', 'Tokens come on the back channel.')
K.quiz('e', 'PKCE stands for', ['Public Key Crypto Engine', 'Proof Key for Code Exchange', 'Private Key Code Entry', 'Password Key Check'], 1, 'Pixie.', 'RFC 7636.')
K.quiz('e', 'Which grant should a new app use?', ['Implicit', 'Password', 'Authorization code with PKCE', 'None'], 2, 'RFC 9700.', 'The others are not allowed.')
K.quiz('m', 'What does the app send first: the verifier or the challenge?', ['Verifier', 'Challenge (its SHA-256 hash)', 'Both', 'Neither'], 1, 'Hash first.', 'The verifier comes at the token step.')
K.quiz('m', 'Why must redirect URIs match exactly?', ['Speed', 'So codes cannot be sent to an attacker controlled page', 'For SEO', 'Browsers require it'], 1, 'Where codes go.', 'Prefix matching has been abused.')
K.quiz('m', 'The state parameter protects against', ['SQL injection', 'Cross site request forgery on the callback', 'Weak passwords', 'Expiry'], 1, 'CSRF.', 'PKCE also gives this protection.')
K.quiz('m', 'Mobile apps should show sign in in', ['An embedded web view', 'The system browser', 'A text box', 'An email'], 1, 'RFC 8252.', 'The app cannot see the password.')
K.quiz('h', 'Why was the implicit grant dropped?', ['Too slow', 'Tokens in the address bar leak through history, logs and Referer, and cannot be sender constrained', 'It needed PKCE', 'Licensing'], 1, 'Front channel tokens.', 'RFC 9700 says must not use.')
K.quiz('h', 'A BFF keeps tokens', ['In localStorage', 'On its own server, giving the browser only an HttpOnly cookie', 'In the URL', 'In a QR code'], 1, 'Server side.', 'RFC 10017 prefers it.')
K.quiz('h', 'The iss response parameter (RFC 9207) stops', ['Phishing', 'Mix up attacks between authorization servers', 'Expiry', 'XSS'], 1, 'Which server answered.', 'Matters when an app uses several.')
K.quiz('x', 'Interview: a team wants the password grant for their own mobile app. Your answer?', ['Fine', 'No. RFC 9700 says must not use. It teaches users to type passwords into apps and blocks MFA and passkeys. Use the code flow with PKCE in the system browser', 'Use implicit', 'Use API keys'], 1, 'Best practice.', 'First party apps too.')

K.calc('e', 'A code_verifier must be 43 to 128 characters. How many lengths are allowed?', '86', 'Inclusive.', ['128 - 43 = 85.', 'Plus 1 for inclusive.', eq('86')], check=86)
K.calc('e', 'SHA-256 gives 32 bytes. In base64url without padding, how many characters? (30 bytes make 40 characters, 2 bytes make 3.)', '43', 'Add.', ['40 + 3.', 'Characters.', eq('43')], check=43)
K.calc('m', 'A verifier of 32 random bytes gives how many bits of secret?', '256', 'Bytes times 8.', ['32 &times; 8.', 'Bits.', eq('256 bits')], check=256)
K.calc('m', 'Codes live 60 seconds. An attacker needs 75 seconds to use a stolen code. How many seconds too late?', '15', 'Subtract.', ['75 - 60.', 'Seconds.', eq('15')], check=15)
K.calc('h', 'An app registered 3 redirect URIs. An attacker tries 200 variations. With exact match, how many can succeed if none is registered?', '0', 'Exact match.', ['Only registered strings pass.', 'None of the 200 are.', eq('0')], check=0)
K.calc('h', 'A flow has 6 messages. Only 2 go through the browser as redirects. What percent are front channel, rounded?', '33', '2 / 6.', ['2 / 6 = 0.333.', '&times; 100.', eq('33 percent')], check=33)

K.assign('pkce', 'e', 'Make a PKCE challenge',
         '<p>Write <code>challenge(verifier)</code> returning base64url(SHA-256(verifier)) with no = padding.</p>',
         '''
import hashlib, base64

def challenge(verifier):
    # your code here
    pass
''', [('challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")', 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM'), ('len(challenge("x" * 43))', 43)],
         '''
import hashlib, base64

def challenge(verifier):
    d = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(d).decode().rstrip("=")
''', 'Hash, encode, strip.', '<p>The first test is the RFC 7636 appendix B value.</p>')
K.assign('redir', 'm', 'Check a redirect URI',
         '<p>Write <code>redirect_ok(registered, uri)</code>. registered is a list. Return "ok" only on an exact match. Otherwise return "reject".</p>',
         '''
def redirect_ok(registered, uri):
    # your code here
    pass
''', [('redirect_ok(["https://a.example/cb"], "https://a.example/cb")', 'ok'), ('redirect_ok(["https://a.example/cb"], "https://a.example/cb/x")', 'reject'), ('redirect_ok(["https://a.example/cb"], "https://a.example.evil.test/cb")', 'reject')],
         '''
def redirect_ok(registered, uri):
    return "ok" if uri in registered else "reject"
''', 'Exact match only.', '<p>Exact matching is required by RFC 9700.</p>')

K.must('Code flow', 'Browser carries a one time code. The app swaps it for tokens at the token endpoint on the back channel.')
K.must('PKCE', 'RFC 7636. Random code_verifier, S256 code_challenge = base64url(SHA-256(verifier)). Required for public clients, recommended for all (RFC 9700).')
K.must('RFC 9700 rules', 'No implicit grant, no password grant, exact redirect URI matching, state or PKCE against CSRF, iss (RFC 9207) against mix up, PAR (RFC 9126).')
K.must('Browser apps', 'RFC 10017 (Aug 2026) prefers a backend for frontend that keeps tokens server side and gives the browser an HttpOnly cookie.')
K.must('Mobile apps', 'RFC 8252: system browser, not embedded web views, plus PKCE.')

T = K.topic(
    slug='zt-authcode', topic='zt-authcode', step=(1, 'OAuth basics', 'zt-o1', 'Lending an app a key without your password, and the safe way to get it.', 'OAuth 2.0 and OpenID Connect'),
    title='The authorization code flow and PKCE: the safe way to get tokens', short='Code flow and PKCE', badge='1.2', minutes=50,
    lead='Every step of the authorization code flow, how PKCE makes a stolen code worthless (with the RFC 7636 test value), the RFC 9700 rules, and where tokens should live in browser and mobile apps.',
    desc='authorization code flow, PKCE, RFC 7636, code_verifier, code_challenge, S256, state, redirect URI, RFC 9700, implicit grant, password grant, iss parameter, RFC 9207, PAR, BFF, RFC 10017, RFC 8252',
    summary='Authorization code flow, PKCE, RFC 9700 rules and BFF.',
    keywords=['authorization code', 'PKCE', 'redirect URI', 'RFC 9700', 'BFF'],
    recap='<p>A one time code in the browser, a secret verifier at the token step, and exact redirect addresses.</p>',
    added='2026-12-07')
