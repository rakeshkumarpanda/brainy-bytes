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
<h3>The printer who wanted your house key</h3>
<p>You want to have your holiday pictures printed. The pictures are in an online album. The printing shop says: &ldquo;Give us your password for the album, then we will fetch them for you.&rdquo;</p>
<p>Until about 2007 this really was the usual way. Whole companies asked for the passwords of their customers at other companies. Think about what you hand over with it. The printing shop wanted to look at 40 pictures. What it received was the power to delete everything, to read your messages and to change the password. It received this for ever, since you will hardly change your password because of a few prints. And if the printing shop is broken into three years later, your password is in the spoils.</p>
<p>What you really wanted to say was: &ldquo;This shop may look at my pictures. Only look. Only this week. And if I change my mind, it is over.&rdquo;</p>
<p>OAuth is the language in which computers can say exactly this sentence.</p>
{scene('the valet key', '<p>Some cars come with a valet key. It starts the engine and opens the door, but not the boot or the glove box. You hand it to the parking attendant instead of your main key. OAuth tokens are valet keys for your data.</p>')}
<h3>A token in place of a password</h3>
<p>It works like this. You do not give the printing shop anything at all. It sends you to your album. You are now on the real page of the album, you log in there as always, and the album asks: &ldquo;The printing shop would like to see your pictures. Do you agree?&rdquo; You press &ldquo;Yes&rdquo;. The album now makes a special key for the printing shop, called a token. It is not your password, and nobody can work out your password from it. It opens only the pictures, only for reading, and it expires.</p>
{wwh('A standard way for an app to get limited access to your data on another service, without ever seeing your password.',
     'Sharing passwords gives full access forever. OAuth gives a narrow, time limited, cancellable token.',
     'You approve the request on the real service. The service gives the app an access token with only the scopes you approved.')}
<p>Three things have been gained. The shop has never seen your password. What it can do is precisely limited. And in the album there is a page with all the shops to which you have given a token, with a button for each to end it.</p>
<p>OAuth 2.0 was published in October 2012 as RFC 6749. An RFC is a numbered document in which the rules of the internet are written down. Today practically every large service uses it. Whenever a page says &ldquo;This app would like to access your calendar&rdquo;, you are looking at OAuth.</p>
<h3>What OAuth is not</h3>
{note('OAuth is about authorisation, deciding what an app may do. It is not a way to sign people in by itself. OpenID Connect, later in this section, adds sign in on top.', 'tip')}
<p>This distinction is the most frequent stumbling block. OAuth answers the question &ldquo;What may this app do?&rdquo;. It does not answer the question &ldquo;Who is this person?&rdquo;. The key for the pictures does not say to whom the album belongs, just as you cannot tell from a car key what the driver is called.</p>
<p>Even so, people have tried again and again to build a login out of it: &ldquo;Whoever has a token for Ana&rsquo;s album must be Ana.&rdquo; That is wrong. The printing shop also has a token for Ana&rsquo;s album, and it is not Ana. For logging in there is an addition called OpenID Connect, and it has a chapter of its own.</p>
''', kw=['OAuth', 'OAuth 2.0', 'RFC 6749', 'delegated authorization', 'valet key', 'access token', 'password sharing'])

K.lesson('roles', 'The four roles and the scopes', f'''
<h3>Four parts in one play</h3>
<p>In every OAuth process four parties take part. Their names sound stiff, but the matter is simple if you keep the printing shop in mind.</p>
<p>The resource owner is the person to whom the data belong. That is you.</p>
<p>The client is the app that would like to have access. That is the printing shop. The word is misleading, because here the client is not a person but a program.</p>
<p>The authorization server is the office that asks you and issues tokens. In our example this is the login page of the album.</p>
<p>The resource server is the place where the data are, the interface of the album from which the pictures can be fetched. It looks at each token and decides.</p>
{table(['Role', 'Who', 'Example'], [
    ['Resource owner', 'The person who owns the data', 'Ana'],
    ['Client', 'The app asking for access', 'Photo printing site'],
    ['Authorization server', 'Asks for consent, issues tokens', 'accounts.example'],
    ['Resource server', 'The API that checks tokens', 'photos.example API']])}
<p>The last two often belong to the same company, and yet it is useful to keep them apart. One issues tickets, the other checks them. At a cinema the box office and the person at the door are employed by the same cinema, and still they do two different things. In a large company there is one box office and perhaps two hundred doors.</p>
<h3>The small labels on the key</h3>
<p>How does the album know what the token is good for? The token has labels, called scopes. A scope is a short word, such as <code>photos.read</code>. What words there are is decided by the album. The printing shop asks for those that it needs, and you see them on the page on which you are asked.</p>
{viz('ztvalet')}
<p>In the animation Ana has given only <code>photos.read</code>. The app tries four things. Reading a picture works. Deleting one needs <code>photos.write</code>, which is not on the token, so the answer is 403, &ldquo;insufficient scope&rdquo;. The e-mails and the password remain closed too.</p>
<p>Now choose the second suggestion and give the app the password. All four things work. This is the entire difference between the world before and after OAuth, in one picture.</p>
{run('scopes')}
<p>The program does the same in a few lines. The heart of it is one question: is the needed word in the list? This check has to be done by the interface with every single request. It is not enough that the app promises to do only allowed things. The app is the very party that you do not want to have to trust.</p>
<h3>Good and bad labels</h3>
<p>If you design scopes yourself, imagine the person who will read them. &ldquo;full_access&rdquo; is a bad scope, because nobody can say yes to it with a clear conscience, and nobody can say only half a yes. &ldquo;photos.read&rdquo; and &ldquo;photos.write&rdquo; separate looking from changing, and this is the most important line of all. A hundred tiny scopes are no good either, because then people no longer read what they agree to.</p>
<p>And as the developer of an app you should ask only for what you need today. If you need the calendar only for one function that few people use, ask for it at the moment when somebody opens this function. People understand a question whose reason they can see.</p>
''', kw=['resource owner', 'client', 'authorization server', 'resource server', 'scope', 'consent', 'insufficient_scope'])

K.lesson('tokens', 'Access tokens and refresh tokens', f'''
<h3>The ticket and the season ticket</h3>
<p>You go to the swimming pool. At the box office you show your season ticket and receive a ticket for today. With it you go through the turnstile. The turnstile does not know your season ticket at all. If you lose the day ticket, somebody can swim for a day. If you lose the season ticket, somebody can swim for the whole year.</p>
<p>OAuth has these two kinds of tickets. The access token is the day ticket. The app shows it to the interface with every request, and it is valid for a short time, often between five minutes and an hour. The refresh token is the season ticket. It lives for weeks or months, and it is shown only at the box office, the authorization server. For it the app receives a new day ticket when the old one has expired.</p>
{versus('Access token', 'Refresh token', [
    ['Sent to', 'The API (resource server)', 'Only the authorization server'],
    ['Lifetime', 'Short: minutes to an hour', 'Longer: hours to months'],
    ['If stolen', 'Works until it expires', 'Can mint new access tokens, so rotate and bind it'],
    ['Format', 'Often a JWT, sometimes an opaque string', 'Usually opaque']])}
<h3>Why two and not one</h3>
<p>You could make a single token that is valid for three months. It would be simpler. But consider how often it is on the move. With every request it goes over the line, through intermediate servers, perhaps into a log. Every one of these places is an opportunity to lose it. So the ticket that travels a lot should be worth little. The valuable one stays at home and is only used once an hour, always to the same place.</p>
<p>There is a second advantage. If you withdraw your permission, the box office gives out no new day tickets. After at most one hour it is over, even if none of the two hundred doors has heard about it.</p>
<h3>Like cash</h3>
<p>Most access tokens are bearer tokens. Whoever bears it may use it. No name is asked for. It is like a banknote: if you lose it on the street, the finder can buy something with it. So the same rules apply as for cash. Do not leave it lying around, do not write it into log files, do not put it into web addresses, and do not carry more of it than you need. A later chapter shows how a token can be tied to its owner.</p>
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
<p>The program shows the three answers that an interface can give. At time 400 with <code>photos.read</code> everything is all right: 200. At time 400 with <code>photos.write</code> the token is genuine and still valid, but it does not have the right label: 403. At time 1200 it has expired: 401.</p>
<p>You should be able to keep these two numbers apart, since they demand different reactions. 401 means &ldquo;I do not know who you are, or your ticket is no longer valid&rdquo;. The app fetches a new one with its refresh token and tries again. 403 means &ldquo;I know who you are, and you are not allowed to&rdquo;. Here a new token does not help, and an app that keeps trying makes the same mistake a thousand times.</p>
''', kw=['access token', 'refresh token', 'bearer token', 'RFC 6750', 'token lifetime', 'expiry', 'rotation'])

K.lesson('incident', 'When OAuth tokens leak: Salesloft Drift, 2025', f'''
<h3>A chat window and hundreds of companies</h3>
<p>Let us now look at what happens when tokens are stolen, using a case from the summer of 2025.</p>
<p>Many companies use Salesforce to store data about their customers. And many of them had connected a small helper to it, Drift, a chat window for the website from the company Salesloft. For Drift to be able to enter new contacts, each company had pressed &ldquo;Yes&rdquo; once. Since then Drift had held a token for each of them. That was all perfectly correct.</p>
<p>Then attackers got at the tokens stored at Drift. Between 8 and 18 August they used them to fetch large amounts of data from hundreds of companies.</p>
{case('Salesloft Drift', 'August 2025', 'Stolen OAuth tokens of a connected app were used to pull Salesforce data from many companies.', 'Keep a list of connected apps and their scopes, give each the least access, watch for large exports, and be ready to revoke tokens fast.')}
<p>Look at what did not happen. No password was stolen. No second factor was bypassed, since tokens do not need one. No employee of the affected companies made a mistake that week. The requests came with a genuine token, from an app that was allowed to do this.</p>
<p>And then the attackers searched the data that they had fetched for further secrets. In support messages people often write things such as &ldquo;here is the access key, please have a look&rdquo;. Such keys open the next door. This is why you should never write a secret into a ticket or a chat, not even if the other person is trustworthy.</p>
{risk('A connected app is a new door into your data. Every OAuth grant your organisation approves needs an owner, a scope review and monitoring, just like a staff account.')}
<h3>What would have helped</h3>
<p>Three measures would have made the damage much smaller. First, a list: which apps are connected with our Salesforce, who wanted this, and what may they do? In many companies nobody could answer this question on that day. Second, narrow scopes: does a chat window have to be able to read all customer data, or is it enough to create new contacts? Third, an alarm when an app that normally fetches ten records per hour suddenly fetches ten million.</p>
<p>And a fourth thing that did work in this case: with one move all the tokens could be declared invalid. On 20 August this was done. With stolen passwords it would have taken weeks.</p>
{std([
    ['RFC 6749 OAuth 2.0', 'Oct 2012', 'The framework'],
    ['RFC 6750 Bearer tokens', 'Oct 2012', 'How to send access tokens'],
    ['RFC 9700 Security BCP', 'Jan 2025', 'Current security rules for OAuth 2.0'],
    ['OAuth 2.1', 'Internet-Draft (Dec 2026)', 'Folds the best practices into one document']])}
<p>The table shows how the rules have developed. The framework from 2012 left many things open, and in the following years people learned from attacks. RFC 9700 collects these lessons. OAuth 2.1 is to put everything together in one document. In December 2026 it was still a draft. When you read a tutorial from 2014, many things in it are outdated. Look at the year first.</p>
''', kw=['Salesloft Drift', 'UNC6395', 'token theft', 'connected apps', 'third party risk', 'OAuth 2.1', 'RFC 9700'])

K.lesson('zt', 'OAuth in a zero trust plan', f'''
<h3>The proof that travels along</h3>
<p>You remember the first rule of zero trust: every request must prove that it is allowed. In a company with two hundred interfaces this means two hundred doors, and each one has to be able to check. OAuth is how the proof gets there. The token travels along with each request, and each door looks at it for itself.</p>
<p>A careful door asks four questions. Was it issued by our box office? Is it meant for me and not for the neighbouring door? Is it still valid? Does it have the right label? If a single answer is no, the door stays closed. It does not matter whether the request comes from the internet or from the computer next to it.</p>
<h3>House rules for tokens</h3>
<p>Give each app its own identity, so that you can switch off one without affecting the others. Choose the shortest lifetime that people do not notice. Treat refresh tokens like passwords: stored in encrypted form, never in a log. Once every quarter go through the list of connected apps, and remove what nobody has used for three months.</p>
<p>You can do the last point for yourself today. In your Google, Microsoft or GitHub account there is a page with the connected apps. Most people find something there that they had completely forgotten, such as a quiz from 2019 that can still read their contacts.</p>
{ladder(
    '<p>OAuth gives an app a valet key instead of your password.</p>',
    '<p>The four roles, scopes, access and refresh tokens.</p>',
    '<p>Token checks on every API call, lifetimes, connected app reviews.</p>',
    '<p>Sender constrained tokens, token exchange, governance of third party OAuth grants.</p>')}
<p>A wrong belief: &ldquo;I have changed my password, so now the app cannot do anything any more.&rdquo; That is not certain. The token does not depend on the password. With some services the tokens are deleted when the password is changed, with others not. If you want to lock out an app, withdraw its permission.</p>
{grow('Explain the valet key.', 'Check scope and expiry in code.', 'Run an OAuth app review programme.')}
{see('zero-trust', 'zt-principles', 'Zero trust principles', 'Check every request, least privilege, assume breach.')}
''', kw=['zero trust', 'token validation', 'audience', 'least privilege', 'connected app review'])

K.lesson('recap', 'Chapter summary', f'''
<p>OAuth gives an app limited access to your data without it ever seeing your password. The four roles are the owner, the app, the issuer of the tokens and the interface with the data. Scopes are labels that say what a token is allowed to do. Access tokens live for a short time and travel a lot, refresh tokens live for a long time and are shown only to the issuer. Whoever holds a bearer token can use it, as the Salesloft Drift case shows. OAuth says what an app may do and not who a person is.</p>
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
