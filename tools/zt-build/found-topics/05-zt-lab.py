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
<h3>Learning to swim on dry land</h3>
<p>You can read a book about swimming. You will know how to move your arms and when to breathe. And still, on the first day in the water, you will swallow water. Some things are only understood by the body when it does them.</p>
<p>Logins are like this too. You can hear ten times that a browser is sent to another page, that a code comes back and is exchanged for a token. It remains a fog of words. Then you open the developer tools once, log in, and see it before you: here is the redirect, here is the code, here is the token. From that moment on it is no longer a theory.</p>
<p>For this you need a place where you may look at everything and break everything. This is your lab. It runs on your own computer, it belongs to you, and it speaks only to itself.</p>
{wwh('A lab is a small, private copy of a real identity system that you fully control.',
     'You learn faster by doing, and you can safely try mistakes that you must never try on real systems.',
     'Install Docker, start Keycloak, create a realm, a user and a client, sign in to a test app, then watch the tokens.')}
<h3>Keycloak, the identity provider for the kitchen table</h3>
<p>The centre of the lab is Keycloak. This is a complete identity provider, free of charge and with open source code. It was begun at Red Hat and today belongs to the Cloud Native Computing Foundation, the home of many well-known projects. Authorities, universities and banks run it for millions of users. So you are not practising with a toy. You are practising with the real thing.</p>
<p>Keycloak speaks the same languages as the large paid services: OpenID Connect, OAuth 2.0 and SAML. What you learn here can be used with Entra ID or Okta tomorrow. The buttons are in different places, and the terms are the same.</p>
{note('Only test systems you own. Your lab is yours, so everything in it is fair to try. A company’s real login page is not, even if you work there, unless you have written permission.', 'warn')}
<p>This warning is meant seriously. In your lab you may try a wrong password a thousand times. If you do the same at a page that is not yours, this can be a crime, even if you only wanted to learn something. The boundary is not whether you mean well. The boundary is whether it belongs to you or whether you have permission in writing.</p>
''', kw=['identity lab', 'Keycloak', 'open source IdP', 'safe practice', 'own systems only'])

K.lesson('install', 'Install Docker', f'''
<h3>A ship that carries everything with it</h3>
<p>In the past, when a program was to be installed, a list came with it: you need this version of Java, that database, these settings. If your computer had something different, it did not work. &ldquo;It runs on my machine&rdquo; was the most frequent sentence in the profession.</p>
<p>Then somebody had the idea of doing it as in a harbour. In the past sacks, barrels and boxes were loaded one by one. Today there are containers. What is inside does not matter to the crane, for they all have the same shape. With Docker a program is packed into such a container together with everything that it needs. It then runs the same way on every computer. If you do not like it any more, you throw the container away, and nothing is left behind.</p>
<p>There are two words that you have to know. An image is the finished packed template. A container is a running copy of it. You can start ten containers from one image, just as you can bake ten cakes from one recipe.</p>
{ossteps('Install Docker on your computer',
    '<ol><li>Download Docker Desktop for Mac from docker.com (pick Apple silicon or Intel).</li><li>Open the .dmg file and drag Docker to Applications.</li><li>Start Docker and wait until the whale icon says it is running.</li></ol>' + term(['docker --version', 'docker run hello-world']),
    '<ol><li>Download Docker Desktop for Windows from docker.com.</li><li>Run the installer and keep the WSL 2 option ticked.</li><li>Restart if asked, then start Docker Desktop.</li></ol>' + term(['docker --version', 'docker run hello-world'], 'PowerShell'),
    '<ol><li>Install Docker Engine with your package manager, for example on Ubuntu or Debian follow Docker’s apt repository steps.</li><li>Add yourself to the docker group so you do not need sudo for every command, then log out and in.</li></ol>' + term(['sudo apt install docker.io', 'sudo usermod -aG docker $USER', 'docker run hello-world']),
    '<ol><li>Open Settings, Advanced, Developers, and turn on the Linux development environment.</li><li>Open the Terminal app and install Docker Engine inside Linux as on Debian.</li></ol>' + term(['sudo apt install docker.io', 'sudo usermod -aG docker $USER', 'docker run hello-world']))}
<p>The command <code>docker run hello-world</code> is the test. Docker fetches a tiny image from the internet, starts it, and it prints a greeting. If you see it, everything works: the program, the connection and the rights.</p>
<p>If it does not work, there are three usual suspects. If it says &ldquo;Cannot connect to the Docker daemon&rdquo;, then Docker has been installed but not started. If it says &ldquo;permission denied&rdquo; on Linux, you have not logged out and in again after being added to the group. And if on Windows there is a message about virtualisation, it has to be switched on in the settings of the computer, which you reach while it is starting up.</p>
<p>You should know one thing about the docker group on Linux: whoever is in it can practically do anything on this computer. On your own laptop this is all right. On a shared server only a few people should be members. This is a first small example of the principle of least privilege from the chapter before last.</p>
''', kw=['Docker', 'Docker Desktop', 'Docker Engine', 'install', 'WSL 2', 'container'])

K.lesson('keycloak', 'Start Keycloak and make a realm, a user and a client', f'''
<h3>One command and what is in it</h3>
{term(['docker run -p 127.0.0.1:8080:8080 \\', '  -e KC_BOOTSTRAP_ADMIN_USERNAME=admin \\', '  -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin \\', '  quay.io/keycloak/keycloak:26.8.2 start-dev'], 'Start Keycloak 26.8.2 (macOS, Linux or WSL)')}
<p>The command looks long. Read it piece by piece.</p>
<p><code>docker run</code> starts a container. <code>-p 127.0.0.1:8080:8080</code> connects door 8080 of your computer to door 8080 of the container. The number 127.0.0.1 is the address by which every computer calls itself. Because it is in front, only your own computer can knock here. If you leave it out, then everyone in the same Wi-Fi could reach your Keycloak, and the password is &ldquo;admin&rdquo;. So do not leave it out.</p>
<p>The two lines with <code>-e</code> hand over the name and the password of the first administrator. <code>quay.io/keycloak/keycloak:26.8.2</code> is the image with its exact version. Always write down a version. If it said &ldquo;latest&rdquo; there, you would get a different one in half a year, and the instructions would no longer fit.</p>
<p><code>start-dev</code> is the mode for learning. It does without encryption and keeps its data in a small file inside the container. For real operation this is forbidden.</p>
<p>After about half a minute you will see a line that says that it is listening on port 8080.</p>
<h3>Realm, user, client</h3>
<p>Now you create three things, and it is worth understanding them before you click.</p>
<p>A realm is a world of its own. In a large town there are several schools. Each has its own pupils, its own timetable and its own rules, and a pupil of one school has nothing to do with the other. Keycloak already contains a realm called master. This is the school board, in which the administrators live. Never create your users there. Make a realm of your own.</p>
<p>A user is a person in this world, with a name and a password.</p>
<p>A client is an app that wants to have people logged in by Keycloak. The word is confusing at first, since one thinks of a customer. But from the point of view of Keycloak the app is the customer: it orders a login.</p>
{viz('ztlab')}
<p>The animation puts the parts together one after another, and at the end the first login succeeds. The two suggestions show the two mistakes that nearly everybody makes the first time.</p>
<p>With the first the address of the client contains a typing error, .com in place of .org. Keycloak refuses to send the user back there. This seems petty and is one of the most important protections of all. With the redirect Keycloak hands over a code that is worth as much as a login. If it would send this code to any address that somebody names, an attacker could name their own. So it only sends it to addresses that you have entered beforehand.</p>
<p>With the second the password is marked as temporary. The login works, but the user has to choose a new password first. This is useful in real life when somebody in the office sets the first password. In the lab it is only annoying.</p>
{setup('your first realm, user and client', [
    ('Admin console', 'open http://localhost:8080/admin and sign in as admin with password admin.'),
    ('Realm', 'open Manage realms, choose Create realm, and name it myrealm.'),
    ('User', 'in myrealm, open Users, add myuser with a first and last name. On the Credentials tab set a password and switch Temporary off.'),
    ('Client', 'open Clients, create an OpenID Connect client with Client ID myclient, keep Standard flow on, set Valid redirect URIs to https://www.keycloak.org/app/* and Web origins to https://www.keycloak.org.'),
    ('Test', 'open https://www.keycloak.org/app/, keep the default settings (URL http://localhost:8080, realm myrealm, client myclient), save, and sign in as myuser.'),
    ('Account', 'visit http://localhost:8080/realms/myrealm/account to see the page where a user manages their own sign in methods.')])}
<p>Take your time for the step with the redirect address. <code>https://www.keycloak.org/app/*</code> with an asterisk at the end means &ldquo;anything below this address&rdquo;. For the lab this is convenient. In a real application you write down the complete address without an asterisk. Every additional freedom there is a possible gap.</p>
{note('The test app page runs in your browser and talks to the Keycloak on your own computer. Your lab user and password never leave your machine.', 'tip')}
''', kw=['Keycloak 26.8.2', 'start-dev', 'admin console', 'realm', 'user', 'client', 'redirect URI', 'bootstrap admin'])

K.lesson('watch', 'Watch a login with developer tools', f'''
<h3>A look behind the curtain</h3>
<p>In the theatre you see the king enter, and suddenly he is in a different place. If you are allowed to stand behind the stage, you see people pushing the scenery and pulling ropes. The developer tools of your browser are this place behind the stage.</p>
<p>Press F12 and choose the tab Network. Every line there is a conversation between your browser and a server. Now tick the box Preserve log. Without it the list is emptied with every change of page, and a login consists almost entirely of changes of page. You would see nothing but the end.</p>
<p>Now log out and in again, and look for three conversations.</p>
<p>The first goes to an address ending in <code>/auth</code>. This is the beginning: the app sends you to Keycloak. In the address there is a row of details, such as who is asking and where you should be sent back to.</p>
<p>The second is a redirect with <code>?code=</code> in the address. Keycloak is satisfied and sends you back. In the address there is a code. It is valid only for a short time, about one minute, and only once.</p>
<p>The third goes to <code>/token</code>. The app hands in the code and gets the tokens for it. This conversation does not pass through the address bar, and that is why the tokens are never seen there.</p>
<p>These three are the entire secret of &ldquo;Sign in with&rdquo;. In the part on OAuth you will learn why it takes precisely these three and not one. For now it is enough if you have seen them.</p>
<h3>The visiting card of the identity provider</h3>
<p>How does an app know at which address it finds all this? It could have it entered by hand. But there is a better way. Every identity provider that speaks OpenID Connect places a visiting card at a fixed place. The address always ends in <code>.well-known/openid-configuration</code>.</p>
{run('discovery')}
<p>The program reads such a card. <code>issuer</code> is the official name of the provider. Exactly this name is later in every token, and the app has to compare it. <code>authorization_endpoint</code> is the place to which people are sent. <code>token_endpoint</code> is where the code is exchanged. <code>jwks_uri</code> is where the public keys are, the drawings of the ring from the previous chapter. And the last line says that PKCE is supported with S256.</p>
<p>Because of this card a new app can often be connected with a single line: you enter the name of the issuer, and it finds everything else by itself. If something does not work when connecting two systems, this page is the first thing to look at. If it does not open in your browser, then the address is wrong or the provider cannot be reached, and you do not need to look any further.</p>
{lab('watch the code flow', '<ol><li>In the Network tab, find the request to <code>/protocol/openid-connect/auth</code>. Look for <code>response_type=code</code>, <code>code_challenge</code> and <code>code_challenge_method=S256</code>.</li><li>Find the redirect back to the app with <code>?code=</code> and <code>state=</code> in the address.</li><li>Find the POST to <code>/protocol/openid-connect/token</code> and open its response: <code>access_token</code>, <code>id_token</code>, <code>refresh_token</code> and <code>expires_in</code>.</li><li>Do not paste real tokens from work into websites that decode tokens. Decode lab tokens with the code in the JWT chapter instead.</li></ol>')}
<p>The last point in the box applies to your entire professional life. There are websites on which you can paste a token in order to read it. They are practical, and most of them are honest. But a valid token is a key. If you paste a genuine token from your company into somebody else&rsquo;s website, you have handed over the key, no matter what the page promises. You can decode a token yourself with three lines of Python, as you have seen in the previous chapter.</p>
''', kw=['developer tools', 'Network tab', 'preserve log', 'discovery document', 'well-known openid-configuration', 'authorization endpoint', 'token endpoint'])

K.lesson('tools', 'Other free tools for the lab', f'''
<h3>The rest of the workbench</h3>
{stack([
    ('Keycloak', 'Open source identity provider with OIDC, OAuth 2.0 and SAML', 'Your main lab IdP'),
    ('Python 3.12 or newer', 'Runs the Python examples', 'Every chapter'),
    ('Node.js 22 or newer', 'Runs the JavaScript and TypeScript examples', 'Every chapter'),
    ('curl', 'Sends HTTP requests from a terminal', 'Token and discovery calls'),
    ('OpenSSL', 'Keys, certificates, hashes', 'Signing and TLS labs'),
    ('Browser developer tools', 'Watch redirects, cookies and tokens', 'Every login lab'),
    ('AWS, Azure and Google Cloud CLIs', 'Manage cloud identity', 'Cloud IAM section')])}
<p>You do not have to install all of this today. Keycloak and a browser are enough for the first two parts. Python or Node.js come in when you want to run and change the programs of the lessons on your own computer. In the Code Playground beside each lesson they also run without installation. The three command line tools for the clouds are only needed in the part on cloud identity.</p>
<p>curl deserves a sentence of its own. It is a browser without a picture: you name an address, and it prints what comes back. This makes it perfect for looking closely. Try <code>curl http://localhost:8080/realms/myrealm</code> in your terminal. You will receive a small JSON text with the public key of your realm.</p>
<h3>Building the first address by hand</h3>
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
<p>The program puts together the address with which every login begins, from its seven parts. It is worth going through them once, for you will see them hundreds of times.</p>
<p><code>client_id</code> says which app is asking. <code>response_type=code</code> says that it wants a code. <code>redirect_uri</code> says where the user should be sent back to. This is the address that must be entered with the client. <code>scope</code> says what the app wants to know: <code>openid</code> for &ldquo;who is it&rdquo; and <code>email</code> for the e-mail address.</p>
<p><code>state</code> is a random text that the app remembers. When the user comes back, the same text must come with them. Otherwise somebody has smuggled in an answer that the app never asked for. <code>code_challenge</code> is the fingerprint of a secret that only the app knows, and <code>code_challenge_method</code> says that this was calculated with SHA-256.</p>
<p>Each of the last three was added because somebody had found an attack. A login address is like the rules in a swimming pool: behind every sentence there is an accident.</p>
<p>Now change something. Copy the complete address from your own login into a text editor, replace <code>myclient</code> by <code>myclient2</code>, and open it. Keycloak shows an error page and does not send you anywhere. Then change one letter in the redirect address. Again an error page. By breaking things on purpose you learn what each part is good for, faster than from any explanation.</p>
''', kw=['curl', 'OpenSSL', 'Node.js', 'Python', 'cloud CLI', 'authorization request', 'URLSearchParams'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>If something does not work</h3>
<p>In your lab something will not work, and this is the most valuable part of it. There are four questions which almost always lead to the solution.</p>
<p>Is Keycloak running? Open http://localhost:8080. If nothing comes, look in the terminal. Am I in the right realm? A user in master cannot log in to myrealm. The name of the realm is at the top left. Is the redirect address exactly the same? &ldquo;http&rdquo; and &ldquo;https&rdquo;, with or without a slash at the end, &ldquo;localhost&rdquo; or &ldquo;127.0.0.1&rdquo;: for a computer all of these are different. And what is in the log? Keycloak writes a line with a reason for every failed login, for example &ldquo;invalid_redirect_uri&rdquo; or &ldquo;user_not_found&rdquo;.</p>
<p>Notice that this information is in the log and not on the page that the user sees. The user is only told that something is wrong. You already know the reason: an attacker is not supposed to learn why it failed.</p>
<h3>Starting again</h3>
<p>If everything is in a muddle, stop the container with Ctrl and C and start it anew. If you started it with the command from this chapter without a name, you get a completely fresh Keycloak. Your realm is gone as well. This is annoying after an hour of work. So export your realm in the administration console as a file when it is the way you want it. Then it can be read in again in a minute.</p>
{ladder(
    '<p>Start Keycloak, sign in as a test user.</p>',
    '<p>Realms, users, clients, redirect URIs, the discovery document and developer tools.</p>',
    '<p>Production mode with TLS and a database, MFA and passkey policies, SAML and social sign in.</p>',
    '<p>Configuration as code, automated login tests, high availability and upgrades.</p>')}
{deep('production mode', '<p>start-dev is only for learning. Production uses the start command, a real hostname, TLS certificates, an external database such as PostgreSQL, and secrets that are not admin and admin. The Keycloak server guides walk through each one.</p>')}
<p>A wrong belief: a lab is only for beginners. The most experienced people have the best labs. Before they change a rule in a company with 20,000 people, they try it out where it does not hurt anybody.</p>
{grow('Run Keycloak.', 'Watch a code flow.', 'Run Keycloak like production.')}
''', kw=['beginner', 'expert', 'production mode', 'configuration as code'])

K.lesson('recap', 'Chapter summary', f'''
<p>You learn logins best by watching a real one in a lab of your own. Docker starts Keycloak with one command, and it can only be reached from your own computer. In it you create a realm as a world of its own, a user and a client with an exact redirect address. In the developer tools you see three conversations: the way to the login, the way back with a code, and the exchange for tokens. The discovery document lists all addresses. Only test what belongs to you, and never paste real tokens into other people&rsquo;s websites.</p>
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
