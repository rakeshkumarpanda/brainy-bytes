# OAuth 1.1: what OAuth is. Checked against RFC 6749 (OAuth 2.0, Oct 2012), RFC 6750 (bearer tokens), the OAuth 2.1
# draft (draft-ietf-oauth-v2-1, still an Internet-Draft in Dec 2026), RFC 9700 (OAuth 2.0 Security BCP, Jan 2025),
# oauth.net, and Google Threat Intelligence and Salesforce notices on the Salesloft Drift token theft (UNC6395,
# 8 to 18 Aug 2025, tokens revoked 20 Aug 2025). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-oauth')
K = Kit()

K.code('scopes', r'''
# A resource server checks the scopes inside a token before doing anything
token = {"sub": "ana", "client_id": "photo-printer", "scope": "photos.read"}

def allowed(token, needed):
    granted = set(token["scope"].split())
    return needed in granted

requests = [("GET /photos", "photos.read"), ("DELETE /photos/7", "photos.write"), ("GET /contacts", "contacts.read")]
for what, needed in requests:
    verdict = "allow" if allowed(token, needed) else "403 insufficient_scope"
    print(f"{what:18} needs {needed:14} -> {verdict}")
''')

K.lesson('what', 'What OAuth is: lending a key without giving your password', f'''
{talk('Imagine a photo printing website wants to print the pictures you keep in your online photo album. In the old days, you would type your album password into the printing site. Now the printing site could read your email, delete your photos and change your password. OAuth fixes this. Instead of your password, the album gives the printing site a token that only allows reading photos, only for a while, and that you can cancel at any time. OAuth 2.0 was published as RFC 6749 in October 2012 and is now used by nearly every big platform, from Google and Microsoft to GitHub and Slack.')}
{wwh('A standard way for an app to get limited access to your data on another service, without ever seeing your password.',
     'Sharing passwords gives full access forever. OAuth gives a narrow, time limited, cancellable token.',
     'You approve the request on the real service. The service gives the app an access token with only the scopes you approved.')}
{scene('the valet key', '<p>Some cars come with a valet key. It starts the engine and opens the door, but not the boot or the glove box. You hand it to the parking attendant instead of your main key. OAuth tokens are valet keys for your data.</p>')}
{note('OAuth is about authorisation, deciding what an app may do. It is not a way to sign people in by itself. OpenID Connect, later in this section, adds sign in on top.', 'tip')}
''', kw=['OAuth', 'OAuth 2.0', 'RFC 6749', 'delegated authorization', 'valet key', 'access token', 'password sharing'])

K.lesson('roles', 'The four roles and the scopes', f'''
{talk('OAuth names four roles. The resource owner is you, the person who owns the data. The client is the app that wants access, such as the printing site. The authorization server is the service that asks for your consent and hands out tokens, such as Google’s sign in page. The resource server is the API that holds the data and checks each token, such as the photo API. Scopes are the labels for what the token allows, like photos.read. The animation lets you pick scopes and watch which requests the API accepts.')}
{viz('ztvalet')}
{table(['Role', 'Who', 'Example'], [
    ['Resource owner', 'The person who owns the data', 'Ana'],
    ['Client', 'The app asking for access', 'Photo printing site'],
    ['Authorization server', 'Asks for consent, issues tokens', 'accounts.example'],
    ['Resource server', 'The API that checks tokens', 'photos.example API']])}
{run('scopes')}
''', kw=['resource owner', 'client', 'authorization server', 'resource server', 'scope', 'consent', 'insufficient_scope'])

K.lesson('tokens', 'Access tokens and refresh tokens', f'''
{talk('An access token is what the client shows to the API. Most are bearer tokens, defined in RFC 6750, which means whoever holds the token can use it, like cash. So access tokens should be short lived, often minutes to an hour. A refresh token lets the client get a new access token without asking you again. It lives longer, so it must be stored carefully, sent only to the authorization server, and rotated or bound to the client. The program shows how an API decides whether a token allows a request.')}
{poly('expiry', 'Is this access token still good for this request?', py=r"""
def check(token, now, needed):
    if now >= token["exp"]:
        return "401 expired: use the refresh token"
    if needed not in token["scope"].split():
        return "403 insufficient_scope"
    return "200 ok"

token = {"scope": "photos.read profile", "exp": 1000}
for now, needed in [(400, "photos.read"), (400, "photos.write"), (1200, "photos.read")]:
    print(f"t={now:<5} {needed:13} -> {check(token, now, needed)}")
""", js=r"""
function check(token, now, needed) {
  if (now >= token.exp) return "401 expired: use the refresh token";
  if (!token.scope.split(" ").includes(needed)) return "403 insufficient_scope";
  return "200 ok";
}

const token = { scope: "photos.read profile", exp: 1000 };
for (const [now, needed] of [[400, "photos.read"], [400, "photos.write"], [1200, "photos.read"]]) {
  console.log(`t=${String(now).padEnd(5)} ${needed.padEnd(13)} -> ${check(token, now, needed)}`);
}
""", ts=r"""
interface Token { scope: string; exp: number }

function check(token: Token, now: number, needed: string): string {
  if (now >= token.exp) return "401 expired: use the refresh token";
  if (!token.scope.split(" ").includes(needed)) return "403 insufficient_scope";
  return "200 ok";
}

const token: Token = { scope: "photos.read profile", exp: 1000 };
const cases: [number, string][] = [[400, "photos.read"], [400, "photos.write"], [1200, "photos.read"]];
for (const [now, needed] of cases) {
  console.log(`t=${String(now).padEnd(5)} ${needed.padEnd(13)} -> ${check(token, now, needed)}`);
}
""")}
{versus('Access token', 'Refresh token', [
    ['Sent to', 'The API (resource server)', 'Only the authorization server'],
    ['Lifetime', 'Short: minutes to an hour', 'Longer: hours to months'],
    ['If stolen', 'Works until it expires', 'Can mint new access tokens, so rotate and bind it'],
    ['Format', 'Often a JWT, sometimes an opaque string', 'Usually opaque']])}
''', kw=['access token', 'refresh token', 'bearer token', 'RFC 6750', 'token lifetime', 'expiry', 'rotation'])

K.lesson('incident', 'When OAuth tokens leak: Salesloft Drift, 2025', f'''
{talk('OAuth tokens are powerful, so criminals steal them. Between 8 and 18 August 2025, a group that Google tracks as UNC6395 used OAuth tokens stolen from the Salesloft Drift chat app, which many companies had connected to their Salesforce. With those tokens they exported large amounts of customer data from hundreds of organisations, then searched it for secrets such as cloud keys. Nobody’s password or MFA was involved, because the tokens had been granted to the trusted app. On 20 August 2025, Salesloft and Salesforce revoked all Drift tokens.')}
{case('Salesloft Drift', 'August 2025', 'Stolen OAuth tokens of a connected app were used to pull Salesforce data from many companies.', 'Keep a list of connected apps and their scopes, give each the least access, watch for large exports, and be ready to revoke tokens fast.')}
{risk('A connected app is a new door into your data. Every OAuth grant your organisation approves needs an owner, a scope review and monitoring, just like a staff account.')}
{std([
    ['RFC 6749 OAuth 2.0', 'Oct 2012', 'The framework'],
    ['RFC 6750 Bearer tokens', 'Oct 2012', 'How to send access tokens'],
    ['RFC 9700 Security BCP', 'Jan 2025', 'Current security rules for OAuth 2.0'],
    ['OAuth 2.1', 'Internet-Draft (Dec 2026)', 'Folds the best practices into one document']])}
''', kw=['Salesloft Drift', 'UNC6395', 'token theft', 'connected apps', 'third party risk', 'OAuth 2.1', 'RFC 9700'])

K.lesson('zt', 'OAuth in a zero trust plan', f'''
{talk('Zero trust says every request must prove it is allowed. OAuth is how that proof travels between apps and APIs. Each API checks the token on every call: is it signed by our authorization server, is it for this API, has it expired, does it have the right scope? Keep scopes narrow, lifetimes short, and treat refresh tokens like passwords. Review connected apps regularly and remove the ones nobody uses.')}
{ladder(
    '<p>OAuth gives an app a valet key instead of your password.</p>',
    '<p>The four roles, scopes, access and refresh tokens.</p>',
    '<p>Token checks on every API call, lifetimes, connected app reviews.</p>',
    '<p>Sender constrained tokens, token exchange, governance of third party OAuth grants.</p>')}
{grow('Explain the valet key.', 'Check scope and expiry in code.', 'Run an OAuth app review programme.')}
{see('zero-trust', 'zt-principles', 'Zero trust principles', 'Check every request, least privilege, assume breach.')}
''', kw=['zero trust', 'token validation', 'audience', 'least privilege', 'connected app review'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>OAuth 2.0</b> (RFC 6749, 2012): limited, cancellable access for an app, no password shared.',
    '<b>Roles</b>: resource owner, client, authorization server, resource server. <b>Scopes</b> limit what a token allows.',
    '<b>Tokens</b>: short lived bearer access tokens, longer refresh tokens kept safe and rotated.',
    '<b>Salesloft Drift</b> (Aug 2025): stolen OAuth tokens pulled Salesforce data from many companies.',
    '<b>OAuth is not sign in</b>. OpenID Connect adds that.'],
    'OAuth 1.2: the authorization code flow and PKCE.')}
{files('Two tasks: check scopes and choose the right token response.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'OAuth lets an app', ['Learn your password', 'Get limited access to your data without your password', 'Delete your account', 'Read your mind'], 1, 'Valet key.', 'The app gets a token with scopes.')
K.quiz('e', 'Who approves the access?', ['The app', 'You, the resource owner, on the real service', 'The attacker', 'Nobody'], 1, 'Consent.', 'The authorization server asks you.')
K.quiz('e', 'A scope is', ['A telescope', 'A label for what a token allows, such as photos.read', 'A password', 'A server'], 1, 'Permission label.', 'Ask only for what you need.')
K.quiz('m', 'Which role checks tokens on each API call?', ['Resource owner', 'Client', 'Resource server', 'Browser'], 2, 'The API.', 'It holds the data.')
K.quiz('m', 'A bearer token means', ['It is encrypted', 'Whoever holds it can use it', 'It is a bear', 'It never expires'], 1, 'Like cash.', 'Keep them short lived.')
K.quiz('m', 'Where is a refresh token sent?', ['To every API', 'Only to the authorization server', 'In the URL', 'To the browser history'], 1, 'Token endpoint.', 'Never to resource servers.')
K.quiz('m', 'The API answers 403 insufficient_scope. Why?', ['The token expired', 'The token lacks the needed scope', 'Server down', 'Wrong password'], 1, 'Scope.', 'Expired tokens give 401.')
K.quiz('h', 'In the Salesloft Drift incident, attackers used', ['Phished passwords', 'Stolen OAuth tokens of a connected app', 'A zero day', 'SIM swap'], 1, 'Tokens.', 'MFA did not matter.')
K.quiz('h', 'Is OAuth 2.1 a published RFC in December 2026?', ['Yes', 'No, it is still an Internet-Draft', 'It was cancelled', 'It is ISO'], 1, 'Draft.', 'RFC 9700 holds the current best practice.')
K.quiz('h', 'Why is OAuth alone not a sign in protocol?', ['It is too slow', 'An access token says what an app may do, not who the user is or that they just signed in', 'It has no tokens', 'It needs SAML'], 1, 'Authorisation.', 'OpenID Connect adds the ID token.')
K.quiz('x', 'Interview: how would you reduce risk from third party OAuth apps in a company?', ['Ban all apps', 'Admin consent for risky scopes, an inventory with owners, least scopes, short token life, monitor exports, revoke unused grants and have a fast revoke plan', 'Allow everything', 'Use one shared token'], 1, 'Governance.', 'Treat apps like staff accounts.')

K.calc('e', 'A token lives 3600 seconds. How many minutes?', '60', 'Divide by 60.', ['3600 / 60.', 'Minutes.', eq('60 minutes')], check=60)
K.calc('e', 'A token has scopes "photos.read profile email". How many scopes?', '3', 'Count words.', ['Split on spaces.', 'Count.', eq('3')], check=3)
K.calc('m', 'An app refreshes its 15 minute access token all day for 8 hours. How many access tokens?', '32', '480 / 15.', ['8 &times; 60 = 480.', '480 / 15.', eq('32 tokens')], check=32)
K.calc('m', 'A stolen access token has 40 minutes of its 60 minute life left. What fraction of its life remains, in percent, rounded?', '67', '40 / 60.', ['40 / 60 = 0.667.', '&times; 100.', eq('67 percent')], check=67)
K.calc('h', 'The Drift tokens were abused from 8 to 18 August, revoked on 20 August. How many days from the first abuse to revocation?', '12', 'Subtract.', ['20 - 8.', 'Days.', eq('12 days')], check=12)
K.calc('h', 'A company has 240 connected apps. A review removes 35 percent. How many remain?', '156', '65 percent remain.', ['240 &times; 0.65.', 'Multiply.', eq('156 apps')], check=156)

K.assign('scope', 'e', 'Check a scope',
         '<p>Write <code>has_scope(scope, needed)</code>. scope is a space separated string. Return True if needed is one of the words exactly.</p>',
         '''
def has_scope(scope, needed):
    # your code here
    pass
''', [('has_scope("photos.read profile", "photos.read")', True), ('has_scope("photos.read", "photos")', False), ('has_scope("", "profile")', False)],
         '''
def has_scope(scope, needed):
    return needed in scope.split()
''', 'Split into words.', '<p>A substring check would wrongly accept photos for photos.read.</p>')
K.assign('answer', 'm', 'Pick the HTTP answer',
         '<p>Write <code>answer(token, now, needed)</code>. token is None or a dict with "exp" and "scope". Return 401 if token is None or expired (now at or after exp), 403 if the scope is missing, else 200.</p>',
         '''
def answer(token, now, needed):
    # your code here
    pass
''', [('answer(None, 5, "a")', 401), ('answer({"exp": 10, "scope": "a b"}, 10, "a")', 401), ('answer({"exp": 10, "scope": "a b"}, 5, "c")', 403), ('answer({"exp": 10, "scope": "a b"}, 5, "b")', 200)],
         '''
def answer(token, now, needed):
    if token is None or now >= token["exp"]:
        return 401
    if needed not in token["scope"].split():
        return 403
    return 200
''', 'Expired before scope.', '<p>RFC 6750 uses 401 for invalid tokens and 403 for insufficient scope.</p>')

K.must('OAuth 2.0', 'RFC 6749 (Oct 2012). Delegated, limited, cancellable access for apps without sharing passwords. OAuth 2.1 is still a draft, RFC 9700 (Jan 2025) is the security BCP.')
K.must('Roles', 'Resource owner, client, authorization server, resource server. Scopes such as photos.read limit tokens.')
K.must('Tokens', 'Bearer access tokens (RFC 6750) are short lived. Refresh tokens go only to the authorization server and must be rotated or bound.')
K.must('Answers', '401 for a missing, invalid or expired token. 403 insufficient_scope for a valid token without the needed scope.')
K.must('Incident', 'Salesloft Drift (UNC6395, 8 to 18 Aug 2025): stolen connected app tokens used to export Salesforce data. Tokens revoked 20 Aug 2025.')

T = K.topic(
    slug='zt-oauth', topic='zt-oauth', step=(1, 'OAuth basics', 'zt-o1', 'Lending an app a key without your password, and the safe way to get it.', 'OAuth 2.0 and OpenID Connect'),
    title='What OAuth is: roles, scopes, access tokens and refresh tokens', short='OAuth basics', badge='1.1', minutes=45,
    lead='Why OAuth replaced password sharing, the four roles, scopes, access and refresh tokens, what a stolen token can do (Salesloft Drift, 2025), and how APIs check every token.',
    desc='OAuth 2.0, RFC 6749, delegated authorization, resource owner, client, authorization server, resource server, scope, consent, access token, refresh token, bearer token, RFC 6750, Salesloft Drift, OAuth 2.1, RFC 9700',
    summary='OAuth roles, scopes, access and refresh tokens, and token theft.',
    keywords=['OAuth', 'scope', 'access token', 'refresh token', 'delegation'],
    recap='<p>A narrow, short lived, cancellable key for an app, instead of your password.</p>',
    added='2026-12-07')
