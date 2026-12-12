# Foundations 3.1: your identity lab. Checked against the Keycloak getting started guide for Docker (Keycloak 26.8.2,
# December 2026: quay.io/keycloak/keycloak, KC_BOOTSTRAP_ADMIN_USERNAME and KC_BOOTSTRAP_ADMIN_PASSWORD, start-dev,
# realm myrealm, user myuser, client myclient, test app https://www.keycloak.org/app/), the Keycloak server guide
# (OpenJDK 21 for the zip download), OpenID Connect Discovery 1.0 (/.well-known/openid-configuration) and the Docker
# install pages for Docker Desktop and Docker Engine. Defence only: every exercise runs on your own computer.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow, term
from mlkit import ossteps
from cykit import talk
from ztkit import see, poly, setup, lab, stack

chapter('zt-lab')
K = Kit()

K.code('discovery', r'''
# Read a discovery document: the IdP tells apps where everything is
import json

doc = json.loads("""{
  "issuer": "http://localhost:8080/realms/myrealm",
  "authorization_endpoint": "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth",
  "token_endpoint": "http://localhost:8080/realms/myrealm/protocol/openid-connect/token",
  "jwks_uri": "http://localhost:8080/realms/myrealm/protocol/openid-connect/certs",
  "userinfo_endpoint": "http://localhost:8080/realms/myrealm/protocol/openid-connect/userinfo",
  "code_challenge_methods_supported": ["plain", "S256"],
  "id_token_signing_alg_values_supported": ["RS256", "ES256", "PS256", "EdDSA"]
}""")
for key in ["issuer", "authorization_endpoint", "token_endpoint", "jwks_uri"]:
    print(f"{key:23} {doc[key].replace('http://localhost:8080', '')}")
print("PKCE S256 supported:", "S256" in doc["code_challenge_methods_supported"])
''')

K.lesson('why', 'Why build your own identity lab', f'''
{talk('Reading about logins is useful, but nothing beats watching a real one happen. In this chapter you set up a small identity lab on your own computer. The main piece is Keycloak, a free, open source identity provider that big companies and governments use. It speaks OpenID Connect, OAuth 2.0 and SAML, so every later chapter can be tried on it. Everything runs on your own machine and talks only to itself, so you can break things and learn safely. You will also use your browser’s developer tools to watch the messages, and small Python and JavaScript programs from the lessons.')}
{wwh('A lab is a small, private copy of a real identity system that you fully control.',
     'You learn faster by doing, and you can safely try mistakes that you must never try on real systems.',
     'Install Docker, start Keycloak, create a realm, a user and a client, sign in to a test app, then watch the tokens.')}
{note('Only test systems you own. Your lab is yours, so everything in it is fair to try. A company’s real login page is not, even if you work there, unless you have written permission.', 'warn')}
''', kw=['identity lab', 'Keycloak', 'open source IdP', 'safe practice', 'own systems only'])

K.lesson('install', 'Install Docker', f'''
{talk('Docker runs small packaged programs called containers. Keycloak ships as a container image, so with Docker you can start it with one command and delete it just as easily. On macOS and Windows, install Docker Desktop. On Linux, install Docker Engine from your distribution or from Docker’s own packages. On a Chromebook, turn on the Linux development environment first, then install Docker Engine inside it. If you cannot use Docker, Keycloak also comes as a zip file that runs with Java 21.')}
{ossteps('Install Docker on your computer',
    '<ol><li>Download Docker Desktop for Mac from docker.com (pick Apple silicon or Intel).</li><li>Open the .dmg file and drag Docker to Applications.</li><li>Start Docker and wait until the whale icon says it is running.</li></ol>' + term(['docker --version', 'docker run hello-world']),
    '<ol><li>Download Docker Desktop for Windows from docker.com.</li><li>Run the installer and keep the WSL 2 option ticked.</li><li>Restart if asked, then start Docker Desktop.</li></ol>' + term(['docker --version', 'docker run hello-world'], 'PowerShell'),
    '<ol><li>Install Docker Engine with your package manager, for example on Ubuntu or Debian follow Docker’s apt repository steps.</li><li>Add yourself to the docker group so you do not need sudo for every command, then log out and in.</li></ol>' + term(['sudo apt install docker.io', 'sudo usermod -aG docker $USER', 'docker run hello-world']),
    '<ol><li>Open Settings, Advanced, Developers, and turn on the Linux development environment.</li><li>Open the Terminal app and install Docker Engine inside Linux as on Debian.</li></ol>' + term(['sudo apt install docker.io', 'sudo usermod -aG docker $USER', 'docker run hello-world']))}
''', kw=['Docker', 'Docker Desktop', 'Docker Engine', 'install', 'WSL 2', 'container'])

K.lesson('keycloak', 'Start Keycloak and make a realm, a user and a client', f'''
{talk('With Docker running, one command starts Keycloak in development mode, listening only on your own computer at port 8080. The two environment variables create the first admin account. Development mode is for learning only, because it turns off some protections that production needs. Then you open the admin console in your browser and make three things. A realm is a separate world of users and apps, like one school inside a big town. A user is a person who can sign in. A client is an app that asks Keycloak to sign people in.')}
{term(['docker run -p 127.0.0.1:8080:8080 \\', '  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \\', '  -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin \\', '  quay.io/keycloak/keycloak:26.8.2 start-dev'], 'Start Keycloak 26.8.2 (macOS, Linux or WSL)')}
{viz('ztlab')}
{setup('your first realm, user and client', [
    ('Admin console', 'open http://localhost:8080/admin and sign in as admin with password admin.'),
    ('Realm', 'open Manage realms, choose Create realm, and name it myrealm.'),
    ('User', 'in myrealm, open Users, add myuser with a first and last name. On the Credentials tab set a password and switch Temporary off.'),
    ('Client', 'open Clients, create an OpenID Connect client with Client ID myclient, keep Standard flow on, set Valid redirect URIs to https://www.keycloak.org/app/* and Web origins to https://www.keycloak.org.'),
    ('Test', 'open https://www.keycloak.org/app/, keep the default settings (URL http://localhost:8080, realm myrealm, client myclient), save, and sign in as myuser.'),
    ('Account', 'visit http://localhost:8080/realms/myrealm/account to see the page where a user manages their own sign in methods.')])}
{note('The test app page runs in your browser and talks to the Keycloak on your own computer. Your lab user and password never leave your machine.', 'tip')}
''', kw=['Keycloak 26.8.2', 'start-dev', 'admin console', 'realm', 'user', 'client', 'redirect URI', 'bootstrap admin'])

K.lesson('watch', 'Watch a login with developer tools', f'''
{talk('Now watch the login. Open the developer tools in your browser, usually with F12, and pick the Network tab. Tick Preserve log so pages that redirect do not wipe the list. Sign out and sign in again on the test app. You will see a request to the authorization endpoint, a redirect back with a code in the address, and a request to the token endpoint that returns the tokens. Every identity provider also publishes a discovery document that lists its addresses and features, at a fixed path ending in .well-known/openid-configuration. Open http://localhost:8080/realms/myrealm/.well-known/openid-configuration to read yours.')}
{run('discovery')}
{lab('watch the code flow', '<ol><li>In the Network tab, find the request to <code>/protocol/openid-connect/auth</code>. Look for <code>response_type=code</code>, <code>code_challenge</code> and <code>code_challenge_method=S256</code>.</li><li>Find the redirect back to the app with <code>?code=</code> and <code>state=</code> in the address.</li><li>Find the POST to <code>/protocol/openid-connect/token</code> and open its response: <code>access_token</code>, <code>id_token</code>, <code>refresh_token</code> and <code>expires_in</code>.</li><li>Do not paste real tokens from work into websites that decode tokens. Decode lab tokens with the code in the JWT chapter instead.</li></ol>')}
''', kw=['developer tools', 'Network tab', 'preserve log', 'discovery document', 'well-known openid-configuration', 'authorization endpoint', 'token endpoint'])

K.lesson('tools', 'Other free tools for the lab', f'''
{talk('A few more free tools make the lab complete. Python 3 and Node.js run the examples of every chapter. curl lets you call token endpoints from a terminal. OpenSSL makes keys and certificates. Later chapters add the cloud command line tools for AWS, Azure and Google Cloud, which have free tiers, and a small passkey test page. You can also use the Code Playground next to each lesson to run JavaScript, TypeScript and Python without installing anything.')}
{stack([
    ('Keycloak', 'Open source identity provider with OIDC, OAuth 2.0 and SAML', 'Your main lab IdP'),
    ('Python 3.12 or newer', 'Runs the Python examples', 'Every chapter'),
    ('Node.js 22 or newer', 'Runs the JavaScript and TypeScript examples', 'Every chapter'),
    ('curl', 'Sends HTTP requests from a terminal', 'Token and discovery calls'),
    ('OpenSSL', 'Keys, certificates, hashes', 'Signing and TLS labs'),
    ('Browser developer tools', 'Watch redirects, cookies and tokens', 'Every login lab'),
    ('AWS, Azure and Google Cloud CLIs', 'Manage cloud identity', 'Cloud IAM section')])}
{poly('authurl', 'Build an authorization request address', py=r"""
from urllib.parse import urlencode

base = "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth"
params = {
    "client_id": "myclient",
    "response_type": "code",
    "redirect_uri": "https://www.keycloak.org/app/",
    "scope": "openid email",
    "state": "af0ifjsldkj",
    "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
    "code_challenge_method": "S256",
}
url = base + "?" + urlencode(params)
print(url[:60] + "...")
print("parameters:", len(params))
print("has PKCE:", "code_challenge=" in url)
""", js=r"""
const base = "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth";
const params = new URLSearchParams({
  client_id: "myclient",
  response_type: "code",
  redirect_uri: "https://www.keycloak.org/app/",
  scope: "openid email",
  state: "af0ifjsldkj",
  code_challenge: "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
  code_challenge_method: "S256",
});
const url = base + "?" + params.toString();
console.log(url.slice(0, 60) + "...");
console.log("parameters:", [...params.keys()].length);
console.log("has PKCE:", url.includes("code_challenge=") ? "True" : "False");
""", ts=r"""
const base: string = "http://localhost:8080/realms/myrealm/protocol/openid-connect/auth";
const params = new URLSearchParams({
  client_id: "myclient",
  response_type: "code",
  redirect_uri: "https://www.keycloak.org/app/",
  scope: "openid email",
  state: "af0ifjsldkj",
  code_challenge: "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
  code_challenge_method: "S256",
});
const url: string = base + "?" + params.toString();
console.log(url.slice(0, 60) + "...");
console.log("parameters:", [...params.keys()].length);
console.log("has PKCE:", url.includes("code_challenge=") ? "True" : "False");
""")}
''', kw=['curl', 'OpenSSL', 'Node.js', 'Python', 'cloud CLI', 'authorization request', 'URLSearchParams'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner gets Keycloak running and signs in. A student reads the discovery document and the network messages. A professional sets up realms, clients and policies like a real company, with production mode and TLS. An expert automates the whole lab with configuration as code and tests every login flow in a pipeline.')}
{ladder(
    '<p>Start Keycloak, sign in as a test user.</p>',
    '<p>Realms, users, clients, redirect URIs, the discovery document and developer tools.</p>',
    '<p>Production mode with TLS and a database, MFA and passkey policies, SAML and social sign in.</p>',
    '<p>Configuration as code, automated login tests, high availability and upgrades.</p>')}
{grow('Run Keycloak.', 'Watch a code flow.', 'Run Keycloak like production.')}
{deep('production mode', '<p>start-dev is only for learning. Production uses the start command, a real hostname, TLS certificates, an external database such as PostgreSQL, and secrets that are not admin and admin. The Keycloak server guides walk through each one.</p>')}
''', kw=['beginner', 'expert', 'production mode', 'configuration as code'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Lab</b>: Docker plus Keycloak 26.8.2 in start-dev, only on 127.0.0.1:8080.',
    '<b>Three things</b>: a realm (myrealm), a user (myuser) and a client (myclient) with exact redirect URIs.',
    '<b>Watch</b>: developer tools Network tab with Preserve log: auth request, code redirect, token response.',
    '<b>Discovery</b>: .well-known/openid-configuration lists every endpoint and feature.',
    '<b>Safety</b>: test only systems you own, and never paste work tokens into websites.'],
    'Authentication and passkeys 1.1: passwords done right.')}
{files('Two tasks: read a discovery document and check a redirect URI.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Keycloak is', ['A password manager', 'An open source identity provider', 'A firewall', 'A browser'], 1, 'IdP.', 'It speaks OIDC, OAuth 2.0 and SAML.')
K.quiz('e', 'In Keycloak, a realm is', ['A user', 'A separate world of users and apps', 'A password', 'A server room'], 1, 'One school in a town.', 'Realms keep tenants apart.')
K.quiz('e', 'A client in Keycloak is', ['A customer', 'An app that asks Keycloak to sign people in', 'A token', 'A device'], 1, 'An app.', 'Each client has its own redirect URIs.')
K.quiz('m', 'Why does the docker command use 127.0.0.1:8080?', ['It is faster', 'So only your own computer can reach the lab Keycloak', 'It is required', 'For TLS'], 1, 'Local only.', 'Never expose start-dev to a network.')
K.quiz('m', 'Where does an IdP list its endpoints?', ['In a PDF', 'At /.well-known/openid-configuration', 'In the token', 'In cookies'], 1, 'Discovery.', 'OpenID Connect Discovery 1.0.')
K.quiz('m', 'Why tick Preserve log in the Network tab?', ['To save money', 'So redirects do not clear the list of requests', 'To hide tokens', 'It is faster'], 1, 'Redirects.', 'Logins jump between pages.')
K.quiz('m', 'Should you paste a token from work into a public decoding website?', ['Yes', 'No, a live token can be used by whoever receives it', 'Only on Fridays', 'Only ID tokens'], 1, 'Bearer tokens.', 'Decode lab tokens locally.')
K.quiz('h', 'Why is start-dev not for production?', ['It is slow', 'It relaxes protections such as TLS and uses a built in database', 'It has no admin', 'It needs Windows'], 1, 'Development only.', 'Production uses start with TLS and PostgreSQL.')
K.quiz('h', 'What does code_challenge_method=S256 in the auth request tell you?', ['The app uses PKCE with SHA-256', 'The token is 256 bytes', 'The user has MFA', 'It is SAML'], 0, 'PKCE.', 'The OAuth section explains it fully.')
K.quiz('h', 'Which Java version does the Keycloak 26 zip download need?', ['Java 8', 'OpenJDK 21', 'Java 11', 'No Java'], 1, 'Modern Java.', 'The container already includes it.')
K.quiz('x', 'Interview: a teammate wants to test MFA rules on the company IdP during work hours. What do you suggest?', ['Go ahead', 'Build the same rules in a lab IdP such as Keycloak first, test them, then roll out through change control with the IdP owners and a written plan, because experiments on production can lock people out', 'Disable MFA first', 'Test at night without telling anyone'], 1, 'Lab first.', 'Change control protects everyone.')

K.calc('e', 'A lab has 1 realm, 3 users and 2 clients. How many objects in total?', '6', 'Add.', ['1 + 3 + 2.', 'Count them.', eq('6 objects')], check=6)
K.calc('e', 'Keycloak listens on port 8080 and an app on 3000. What is the difference?', '5080', 'Subtract.', ['8080.', 'Minus 3000.', eq('5080')], check=5080)
K.calc('m', 'The auth request in the lesson has 7 parameters. If you add nonce and prompt, how many?', '9', 'Add 2.', ['7 parameters.', '+ 2.', eq('9 parameters')], check=9)
K.calc('m', 'A PKCE challenge is 43 base64url characters. Each holds 6 bits. How many bits does it carry?', '258', 'Characters times 6.', ['43 &times; 6.', '= 258.', eq('258 bits, which covers the 256 bit SHA-256 hash')], check=258)
K.calc('h', 'An access token lives 300 seconds. How many fresh tokens does an app need in an 8 hour shift?', '96', 'Shift seconds over lifetime.', ['8 hours = 28,800 seconds.', '28,800 / 300.', eq('96 tokens')], check=96)
K.calc('h', 'A lab login makes 5 requests. You test 4 users with 3 clients each. How many requests?', '60', 'Multiply.', ['4 &times; 3 = 12 logins.', '&times; 5 requests.', eq('60 requests')], check=60)

K.assign('ends', 'e', 'Read a discovery document',
         '<p>Write <code>endpoints(doc)</code>. doc is a dict. Return a list of the keys that end with "_endpoint", sorted.</p>',
         '''
def endpoints(doc):
    # your code here
    pass
''', [('endpoints({"issuer": "x", "token_endpoint": "t", "authorization_endpoint": "a"})', ['authorization_endpoint', 'token_endpoint']), ('endpoints({})', [])],
         '''
def endpoints(doc):
    return sorted(k for k in doc if k.endswith("_endpoint"))
''', 'Filter keys with endswith.', '<p>Apps read the discovery document instead of hard coding addresses.</p>')
K.assign('redirect', 'm', 'Exact redirect URI matching',
         '<p>Write <code>allowed(registered, asked)</code>. registered is a list of exact URIs. Return True only if asked is exactly equal to one of them. No prefix or wildcard matching.</p>',
         '''
def allowed(registered, asked):
    # your code here
    pass
''', [('allowed(["https://app.example/cb"], "https://app.example/cb")', True), ('allowed(["https://app.example/cb"], "https://app.example/cb/../evil")', False), ('allowed(["https://app.example/cb"], "https://app.example.evil.test/cb")', False), ('allowed([], "x")', False)],
         '''
def allowed(registered, asked):
    return asked in registered
''', 'Use exact membership in the list.', '<p>OAuth 2.1 and RFC 9700 require exact matching, because loose matching has let codes leak to attackers.</p>')

K.must('Lab', 'Docker plus Keycloak 26.8.2: docker run -p 127.0.0.1:8080:8080 with KC_BOOTSTRAP_ADMIN_USERNAME and KC_BOOTSTRAP_ADMIN_PASSWORD, then start-dev. Local only, learning only.')
K.must('Realm, user, client', 'A realm is a separate world. Users sign in. A client is an app with exact redirect URIs and web origins.')
K.must('Watch it', 'Developer tools, Network tab, Preserve log: authorization request with PKCE, redirect with code and state, token response.')
K.must('Discovery', '/.well-known/openid-configuration lists issuer, authorization, token, userinfo and JWKS endpoints and supported features.')
K.must('Safety', 'Only test systems you own or have written permission for. Never paste real tokens into public websites.')

T = K.topic(
    slug='zt-lab', topic='zt-lab', step=(3, 'Your identity lab', 'zt-f3', 'Run a real identity provider on your own computer.', 'Foundations'),
    title='Your identity lab: Docker, Keycloak and developer tools', short='Identity lab', badge='3.1', minutes=50,
    lead='Install Docker on macOS, Windows, Linux or ChromeOS, start Keycloak 26.8.2, create a realm, a user and a client, sign in to a test app, and watch the login with developer tools and the discovery document.',
    desc='identity lab, Keycloak 26.8.2, Docker, start-dev, realm, user, client, redirect URI, developer tools, Network tab, discovery document, well-known openid-configuration, authorization request',
    summary='Install Docker, run Keycloak, make a realm, user and client, and watch a login.',
    keywords=['Keycloak', 'Docker', 'realm', 'client', 'discovery'],
    recap='<p>Your own Keycloak is the safest place to learn. Make a realm, a user and a client, then watch every login message.</p>',
    added='2026-12-07')
