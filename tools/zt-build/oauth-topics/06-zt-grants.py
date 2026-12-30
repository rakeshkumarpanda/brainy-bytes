# OAuth 3.2: choosing a grant. Checked against RFC 6749 (client credentials, refresh), RFC 8628 (device authorization
# grant, Aug 2019), OpenID Connect CIBA Core 1.0, RFC 8693 (token exchange), RFC 7523 (JWT bearer and private_key_jwt
# client authentication), RFC 10070 (Nov 2026 updates to JWT client authentication), RFC 9700 (no implicit, no password
# grant), Microsoft Threat Intelligence on Storm-2372 device code phishing (13 Feb 2025) and the AI enabled device code
# phishing campaign (6 Apr 2026). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case

chapter('zt-grants')
K = Kit()

K.code('device', r'''
# A device grant, simulated: the TV polls while the person approves on their phone
import itertools

user_code = "WDJB-MJHT"
approved_at_poll = 3
interval = 5                      # seconds the server asked the TV to wait between polls

for poll in itertools.count(1):
    if poll < approved_at_poll:
        print(f"poll {poll} after {poll * interval:>2}s: authorization_pending")
        continue
    print(f"poll {poll} after {poll * interval:>2}s: access token issued")
    break
print("the person typed", user_code, "at the verification page on their own phone")
''')

K.lesson('pick', 'One flow does not fit every client', f'''
<h3>Not everybody comes through the main entrance</h3>
<p>A hospital has several entrances. Visitors come through the hall, and somebody asks for their name. The ambulance has a ramp of its own. The lorry with the laundry goes to the yard at the back, and there is no visitor in it who could answer a question. Each entrance has different rules, because different people and things arrive there. What would be wrong is a side door that is always open because the lorry driver has no time.</p>
<p>OAuth has several entrances too. Each is called a grant, a way of getting a token. The one that you know, the code with PKCE, is the hall for visitors. It needs a person and a browser. But what about a program that sends out invoices at three in the morning? There is no person there. What about a television? There is a person, but no keyboard.</p>
{viz('ztgrant')}
<p>The animation asks three questions. Is a person present? Is there a browser on this device? Is another party involved, for example a second device or a further service? With the web shop the answers lead to the code with PKCE. Choose the television, and then the order service, and follow how a different answer leads to a different entrance.</p>
{table(['Situation', 'Grant', 'Standard'], [
    ['Person with a browser (web, mobile, desktop)', 'Authorization code with PKCE', 'RFC 6749, RFC 7636'],
    ['Service with no person', 'Client credentials', 'RFC 6749 sec. 4.4'],
    ['TV, console or command line tool', 'Device authorization grant', 'RFC 8628'],
    ['Approve on your phone, started elsewhere', 'CIBA', 'OpenID CIBA Core 1.0'],
    ['Service calling another for a user', 'Token exchange', 'RFC 8693'],
    ['Keep a session going', 'Refresh token', 'RFC 6749 sec. 6']])}
<p>Learn the first two lines by heart. They cover nine out of ten cases. The rest are for special situations, and you can look them up when you need them.</p>
<p>You will not find two names in the table, implicit and password. They were in the original document from 2012 and are no longer used today. If somebody suggests the password grant to you because it is &ldquo;simple for our mobile app&rdquo;, then remember the printing shop that wanted the key to the house.</p>
<h3>Three questions for an unknown program</h3>
<p>Somebody comes to you and says: &ldquo;We need a token.&rdquo; Do not ask which grant they would like. Most people do not know, and those who do name the one from the last tutorial. Ask three questions.</p>
<p>Who is sitting in front of it at the moment when the token is needed? If the answer is &ldquo;a person&rdquo;, then the person must agree, and you are with the code flow. If it is &ldquo;nobody&rdquo;, then you are with client credentials.</p>
<p>Where is the program running? On a server that belongs to you it can keep a key. In a browser or on a phone it cannot, so it must not have a secret, and PKCE is all the more important.</p>
<p>And on whose behalf does it act? If a service has received a request from Ana and wants to call another one for her, then it is the exchange.</p>
<p>With these three answers you can reconstruct the table from this lesson by yourself, and you do not have to learn it by heart.</p>
''', kw=['grant types', 'choose a grant', 'authorization code', 'client credentials', 'device grant', 'CIBA', 'token exchange', 'implicit removed'])

K.lesson('machine', 'Client credentials for machines', f'''
<h3>The invoice at three in the morning</h3>
<p>At night a program goes through all the orders of the day and creates invoices. For this it has to call the interface for customers. There is no Ana to ask. The program works on its own account.</p>
<p>For this there are the client credentials. The program goes to the issuer and says: &ldquo;I am the billing job, and here is my proof.&rdquo; It receives a token on which there is not a person but the program itself. With this it works, and after an hour it fetches a new one.</p>
<p>One thing is different from before: nobody has agreed, because there is nobody to agree. What this program may do is decided by an administrator beforehand. So here the principle of least privilege is especially important. The billing job may read orders and write invoices. It may not delete customers, even if that would be simpler to set up.</p>
<h3>How does a program prove who it is</h3>
<p>The simplest answer is a client secret, a long random text that both sides know. This is a password for programs, and it has all the weaknesses of a password and one more: it has to be written down somewhere, because a program cannot remember it. So it is in a configuration file. The file gets into the version control. A copy is in the backup. A colleague sends it to another in the chat. Two years later eleven people know it, three of whom have left the company, and nobody dares to change it because nobody knows where it is used everywhere.</p>
{versus('Client secret', 'private_key_jwt or mTLS', [
    ['What is stored', 'A shared password', 'A private key, possibly in an HSM'],
    ['If the config leaks', 'Anyone can act as the service', 'The private key may stay safe in hardware'],
    ['Rotation', 'Manual, often forgotten', 'Publish a new public key, keep the old one briefly'],
    ['Zero trust fit', 'Weak', 'Strong']])}
<p>The better answer is a pair of keys. The program keeps the private one and shows the issuer only the public one. For each request it writes itself a small letter: &ldquo;I am the billing job, this is for you, it is 3:00 and valid for one minute&rdquo;, and signs it. This is called <code>private_key_jwt</code>.</p>
{poly('assert', 'Build the claims of a private_key_jwt client assertion', py=r"""
import json

def client_assertion_claims(client_id, token_endpoint, now, jti):
    return {
        "iss": client_id,          # the client itself
        "sub": client_id,
        "aud": token_endpoint,     # the authorization server's token endpoint
        "iat": now,
        "exp": now + 60,           # one minute is plenty
        "jti": jti,                # unique, so it cannot be replayed
    }

c = client_assertion_claims("billing-job", "https://id.example/token", 1700000000, "a1b2c3")
print(json.dumps(c, indent=None))
print("lifetime seconds:", c["exp"] - c["iat"])
""", js=r"""
function clientAssertionClaims(clientId, tokenEndpoint, now, jti) {
  return {
    iss: clientId, // the client itself
    sub: clientId,
    aud: tokenEndpoint, // the authorization server's token endpoint
    iat: now,
    exp: now + 60, // one minute is plenty
    jti: jti, // unique, so it cannot be replayed
  };
}

const c = clientAssertionClaims("billing-job", "https://id.example/token", 1700000000, "a1b2c3");
console.log(JSON.stringify(c).replace(/":/g, '": ').replace(/,"/g, ', "'));
console.log("lifetime seconds:", c.exp - c.iat);
""", ts=r"""
interface Assertion { iss: string; sub: string; aud: string; iat: number; exp: number; jti: string }

function clientAssertionClaims(clientId: string, tokenEndpoint: string, now: number, jti: string): Assertion {
  return {
    iss: clientId, // the client itself
    sub: clientId,
    aud: tokenEndpoint, // the authorization server's token endpoint
    iat: now,
    exp: now + 60, // one minute is plenty
    jti: jti, // unique, so it cannot be replayed
  };
}

const c = clientAssertionClaims("billing-job", "https://id.example/token", 1700000000, "a1b2c3");
console.log(JSON.stringify(c).replace(/":/g, '": ').replace(/,"/g, ', "'));
console.log("lifetime seconds:", c.exp - c.iat);
""")}
<p>The program shows the contents of such a letter. <code>iss</code> and <code>sub</code> are both the program itself, since it is vouching for itself. <code>aud</code> is the issuer, so that the letter cannot be used elsewhere. <code>exp</code> lies only 60 seconds after <code>iat</code>. And <code>jti</code> is a serial number so that the same letter is not accepted twice. If somebody reads along, they have a letter that is worthless after a minute.</p>
<p>What is stolen in the end is always the thing that is lying around. With the secret that is the secret itself. With the pair of keys only the public part is lying around at the issuer.</p>
<h3>Better still: nothing at all</h3>
<p>In the cloud there is a third possibility. The environment in which the program runs already knows who it is, since it started it. It can issue the program a short-lived certificate, and the program shows this. Then there is no secret any more that somebody could write down, steal or forget to change. This is called workload identity, and there is a chapter of its own about it in the next part. If you are building something new, begin there.</p>
<h3>What happens in the course of a night</h3>
<p>Let us follow the billing job. At 2:59 it starts. In its memory it has a private key that it received from the vault. At 3:00:00 it writes its small letter, signs it and sends it to the issuer. The issuer looks up which public key belongs to <code>billing-job</code>, checks the signature, looks at the time, and notes the number <code>jti</code> so that this letter is not accepted a second time.</p>
<p>At 3:00:01 the job has a token for an hour, with <code>orders.read</code> and <code>invoices.write</code>. It works through 80,000 orders. At 3:58 it notices that the token will expire soon, and it writes a new letter. There is no refresh token here, and none is needed, because the job can prove itself again at any time.</p>
<p>At 4:20 it is finished. The token expires at 4:58 by itself. In the log of the interface there are 80,000 lines with &ldquo;billing-job&rdquo; and not with the name of a person who happened to be on duty when the thing was set up. In three months somebody will be glad about that.</p>
''', kw=['client credentials', 'machine to machine', 'client secret', 'private_key_jwt', 'RFC 7523', 'RFC 10070', 'mutual TLS', 'client authentication'])

K.lesson('device', 'The device grant and device code phishing', f'''
<h3>The television without a keyboard</h3>
<p>You buy a new television and want to log in to your film service. With the remote control you would have to type your e-mail address and a password with 20 characters, letter by letter with the arrow keys. Nobody wants to do that, and nobody wants to have somebody sitting beside them on the sofa while they do it.</p>
<p>So the television shows a short code and an address: &ldquo;Go to example.com/tv on your phone and type in WDJB-MJHT.&rdquo; You take the phone, where you are already logged in, type the eight letters and confirm. A few seconds later the television says &ldquo;Welcome&rdquo;.</p>
<p>What has happened? The television asked the issuer for a pair of codes. It shows you the short one. It keeps the long one to itself, and with it it keeps asking: &ldquo;Has somebody confirmed yet?&rdquo; As soon as you have confirmed, it gets the token as the answer.</p>
{run('device')}
<p>In the output you see the asking. After 5 seconds: not yet. After 10 seconds: not yet. After 15 seconds: here is the token. The issuer says how long the pause between two questions has to be, so that a million televisions do not bring it down.</p>
<p>The same way is used by many programs on the command line, on a server without a screen for example.</p>
<h3>How a helpful thing becomes a trap</h3>
<p>Look closely: the person who types the code and the device that receives the token are two different ones. Nobody checks whether they are next to each other. With the television you know that they belong together, because you are looking at the screen.</p>
<p>Now an attacker begins this process on their own computer. They receive a code. They write to you: &ldquo;Hello, here is the link for our meeting at 3 p.m. Please enter this code to join.&rdquo; The link leads to the genuine page of Microsoft. You check the address, it is right. You log in with your passkey, everything is genuine. You type in the code. And the attacker&rsquo;s computer receives the token.</p>
{case('Storm-2372 device code phishing', 'Reported 13 February 2025', 'Fake meeting invites in chat apps carried device codes. Victims approved them on the real Microsoft page and gave away tokens.', 'Block the device code flow with conditional access for everyone who does not need it, teach staff that a sign in code from someone else is a red flag, and watch for device code sign ins.')}
<p>This attack is so instructive because it contradicts everything that one has taught people. The address is right. The page is genuine. The passkey works. The only thing that is wrong is the origin of the code.</p>
{note('Passkeys do not help here, because the victim really signs in on the real site. The fix is to switch the flow off where it is not needed.', 'warn')}
<p>For people there is one simple rule: a code that somebody has sent you is never for you. Only type in a code that you can see on a device in front of you which you have just switched on yourself. For companies the answer is even simpler: switch this way off. Most people in an office never need it. For the few devices in meeting rooms you make an exception, limited to these devices and to the network of the office.</p>
''', kw=['device authorization grant', 'RFC 8628', 'user code', 'device code phishing', 'Storm-2372', 'polling', 'conditional access'])

K.lesson('ciba', 'CIBA and token exchange', f'''
<h3>Somebody else starts, and you decide</h3>
<p>You call your bank. The person on the other end wants to see your account and says: &ldquo;To be sure that it is you, please tell me your date of birth and the last three transactions.&rdquo; You know by now that this is a weak check. And the reverse question is just as open: how do you know that you are talking to your bank?</p>
<p>With CIBA it goes differently. The person at the bank types in your customer number and presses a button. A request appears in the banking app on your phone: &ldquo;A member of staff would like to open your account. Reference: CALL-4471.&rdquo; On the telephone the person says: &ldquo;You should now see the number 4471.&rdquo; You compare, lay your finger on the sensor, and their screen opens.</p>
{flow('CIBA in a bank call centre', [
    ('Agent app', 'Authorization server', 'Start authentication for customer ana, with a short binding message'),
    ('Authorization server', 'Ana’s phone', 'Push: approve agent access? Message: CALL-4471'),
    ('Ana', 'Ana’s phone', 'Checks the message matches what the agent says, approves with a passkey'),
    ('Agent app', 'Authorization server', 'Polls or receives a ping, then gets tokens for this session')])}
<p>Compare this with the television. There you typed a code from one device into another. Here you do not have to type anything. The request comes to you, to an app that you have known for a long time, and it contains a number that connects the two sides. This number is the important part. Without it an attacker could start a request at the very moment when you are expecting one.</p>
<p>CIBA is used by banks, by insurance companies and at the tills of shops. For your own project you will probably not need it. But if you ever build something where an employee acts on behalf of a customer, then remember that there is something better than questions about the date of birth.</p>
<h3>From service to service</h3>
<p>The last entrance is the exchange of a token. You know it from the chapter on tokens: a service that has received a token from you swaps it for a smaller one before calling the next. In the animation this is the case &ldquo;order service calling payments&rdquo;. A person is involved, since it happens on their behalf, but they are not sitting in front of it at this moment.</p>
<p>So you see how the entrances can be combined. In the morning Ana logs in with the code and PKCE. The shop exchanges her token for the payment service. At night a job with client credentials creates the invoice. In the evening Ana watches a film, and the television came in through the device entrance. One issuer, four ways in, and each with precisely the rights that are needed.</p>
{ladder(
    '<p>Different clients need different ways to get a token.</p>',
    '<p>Code with PKCE, client credentials, device grant.</p>',
    '<p>private_key_jwt and mTLS, device code phishing defence, CIBA.</p>',
    '<p>Token exchange chains, workload identity, choosing grants per risk.</p>')}
<p>A wrong belief: &ldquo;We allow all grants, then every team can choose what suits it.&rdquo; Each open entrance is one that somebody has to guard. An attacker does not look for the one that you use most but for the one that you have forgotten. Switch off everything that nobody needs, for each app separately. An app for the browser needs the code and the refresh token, and nothing else.</p>
{grow('Match a grant to a client.', 'Set up client credentials safely.', 'Design an organisation wide grant policy.')}
''', kw=['CIBA', 'backchannel authentication', 'binding message', 'token exchange', 'RFC 8693', 'delegation chain'])

K.lesson('recap', 'Chapter summary', f'''
<p>For each situation there is a suitable grant. A person with a browser uses the code with PKCE. A program without a person uses client credentials and proves itself with a pair of keys and not with a shared secret. Devices without a keyboard use the device grant, which should be switched off everywhere else, because attackers send codes to their victims. With CIBA a person confirms on their own phone what somebody else has started. Services exchange tokens for smaller ones. What nobody needs is switched off.</p>
{recap([
    '<b>Person with browser</b>: authorization code with PKCE. Implicit and password grants are gone (RFC 9700).',
    '<b>Machines</b>: client credentials with private_key_jwt (RFC 7523, RFC 10070) or mTLS, not shared secrets.',
    '<b>TVs and CLIs</b>: device grant (RFC 8628). Block it where not needed, Storm-2372 (Feb 2025).',
    '<b>CIBA</b>: approve on your phone. <b>Token exchange</b> (RFC 8693): smaller tokens per hop.'],
    'OAuth 4.1: securing OAuth deployments.')}
{files('Two tasks: pick a grant and check a client assertion.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A nightly job with no person should use', ['Authorization code', 'Client credentials', 'Device grant', 'Implicit'], 1, 'No person.', 'The service gets a token for itself.')
K.quiz('e', 'A smart TV sign in usually uses', ['Password grant', 'Device authorization grant', 'SAML', 'Client credentials'], 1, 'Code on screen.', 'RFC 8628.')
K.quiz('e', 'Which grants does RFC 9700 forbid?', ['Code and refresh', 'Implicit and password', 'Device and CIBA', 'None'], 1, 'The old shortcuts.', 'Use code with PKCE.')
K.quiz('m', 'private_key_jwt means the client', ['Sends a password', 'Signs a short JWT with its own private key', 'Uses no auth', 'Uses SMS'], 1, 'Assertion.', 'RFC 7523.')
K.quiz('m', 'In device code phishing, the victim', ['Types a password on a fake site', 'Approves a code on the real site that the attacker started', 'Installs malware', 'Loses a phone'], 1, 'Real site, wrong code.', 'The attacker’s session gets tokens.')
K.quiz('m', 'Best defence against device code phishing', ['Longer passwords', 'Block the device code flow where it is not needed', 'Turn off MFA', 'Use SMS'], 1, 'Switch it off.', 'Conditional access can do this.')
K.quiz('m', 'CIBA lets', ['A TV sign in', 'A person approve on their own phone for a sign in started elsewhere', 'Services skip auth', 'Passwords be shared'], 1, 'Back channel.', 'Used by bank call centres.')
K.quiz('h', 'Why add a jti to a client assertion?', ['Speed', 'So the server can reject a replayed assertion', 'Style', 'Required by DNS'], 1, 'Unique id.', 'Keep a short replay cache.')
K.quiz('h', 'Token exchange (RFC 8693) helps by', ['Making tokens last longer', 'Swapping a token for a smaller one aimed at the next service', 'Removing audience', 'Sharing passwords'], 1, 'Down scoping.', 'Least privilege per hop.')
K.quiz('h', 'Microsoft first reported Storm-2372 device code phishing on', ['13 Feb 2025', '1 Jan 2023', '20 Aug 2025', '25 Aug 2026'], 0, 'Early 2025.', 'Activity since August 2024.')
K.quiz('x', 'Interview: a team stores a client secret in a config file for a cloud job. Improve it.', ['Base64 it', 'Move to workload identity with no stored secret, or private_key_jwt or mTLS with keys in a vault or HSM, rotate keys and restrict token scope and audience', 'Email it', 'Make it longer'], 1, 'No shared secrets.', 'Zero trust for machines.')

K.calc('e', 'A device code is valid 900 seconds. How many minutes?', '15', 'Divide by 60.', ['900 / 60.', 'Minutes.', eq('15 minutes')], check=15)
K.calc('e', 'The TV polls every 5 seconds and the person approves after 40 seconds. How many polls including the successful one?', '8', '40 / 5.', ['40 / 5 = 8.', 'The 8th poll succeeds.', eq('8 polls')], check=8)
K.calc('m', 'A client assertion lives 60 seconds and the server keeps jti values that long. At 500 assertions a minute, how many jti values are stored at most?', '500', 'One minute of them.', ['Each lives 60 seconds.', '500 per minute.', eq('500')], check=500)
K.calc('m', 'A user code has 8 letters from 20 letters. How many codes? Give the power of 20, the exponent only.', '8', '20 to the 8.', ['8 positions.', '20 choices each.', eq('20 to the 8, about 25.6 billion')], check=8)
K.calc('h', 'A server answers slow_down and adds 5 seconds to a 5 second interval. How many polls fit in 60 seconds now?', '6', '60 / 10.', ['5 + 5 = 10 seconds.', '60 / 10.', eq('6 polls')], check=6)
K.calc('h', '400 staff, only 12 need the device code flow. What percent can have it blocked, rounded?', '97', '388 / 400.', ['400 - 12 = 388.', '388 / 400 = 0.97.', eq('97 percent')], check=97)

K.assign('pick', 'e', 'Pick a grant',
         '<p>Write <code>pick(person, browser, keyboard)</code> with three booleans. No person: "client_credentials". Person with browser: "authorization_code". Person without browser or keyboard: "device_code". Person without browser but with keyboard: "device_code" too.</p>',
         '''
def pick(person, browser, keyboard):
    # your code here
    pass
''', [('pick(False, False, False)', 'client_credentials'), ('pick(True, True, True)', 'authorization_code'), ('pick(True, False, False)', 'device_code'), ('pick(True, False, True)', 'device_code')],
         '''
def pick(person, browser, keyboard):
    if not person:
        return "client_credentials"
    if browser:
        return "authorization_code"
    return "device_code"
''', 'Person first, then browser.', '<p>The keyboard does not change the answer: without a browser, use the device grant.</p>')
K.assign('assertion', 'm', 'Check a client assertion',
         '<p>Write <code>ok_assertion(c, client_id, token_url, now, seen)</code>. Return True only if iss and sub equal client_id, aud equals token_url, now is before exp, exp - iat is at most 300, and jti is not in the set seen. Add jti to seen when accepting.</p>',
         '''
def ok_assertion(c, client_id, token_url, now, seen):
    # your code here
    pass
''', [('ok_assertion({"iss": "a", "sub": "a", "aud": "t", "iat": 0, "exp": 60, "jti": "j"}, "a", "t", 10, set())', True), ('ok_assertion({"iss": "a", "sub": "a", "aud": "t", "iat": 0, "exp": 60, "jti": "j"}, "a", "t", 10, {"j"})', False), ('ok_assertion({"iss": "a", "sub": "a", "aud": "x", "iat": 0, "exp": 60, "jti": "j"}, "a", "t", 10, set())', False), ('ok_assertion({"iss": "a", "sub": "a", "aud": "t", "iat": 0, "exp": 3600, "jti": "j"}, "a", "t", 10, set())', False)],
         '''
def ok_assertion(c, client_id, token_url, now, seen):
    if c["iss"] != client_id or c["sub"] != client_id:
        return False
    if c["aud"] != token_url or now >= c["exp"]:
        return False
    if c["exp"] - c["iat"] > 300 or c["jti"] in seen:
        return False
    seen.add(c["jti"])
    return True
''', 'Check every claim, then remember jti.', '<p>The signature check with the client public key comes first in a real server.</p>')

K.must('Grant choice', 'Person with browser: code with PKCE. Machine: client credentials. TV or CLI: device grant (RFC 8628). Phone approval: CIBA. Service to service: token exchange (RFC 8693).')
K.must('Forbidden', 'Implicit and resource owner password grants must not be used (RFC 9700).')
K.must('Client auth', 'Prefer private_key_jwt (RFC 7523, updated by RFC 10070 Nov 2026) or mTLS over shared secrets. Best: workload identity with no secret.')
K.must('Device code phishing', 'Attacker starts the flow and sends the code. Storm-2372 (Microsoft, 13 Feb 2025). Block the flow where not needed.')
K.must('CIBA', 'Approve on your own device for a sign in started elsewhere, with a binding message to compare.')

T = K.topic(
    slug='zt-grants', topic='zt-grants', step=(3, 'Sign in and other grants', 'zt-o3', 'OpenID Connect for sign in, and the right grant for every kind of client.', 'OAuth 2.0 and OpenID Connect'),
    title='Choosing a grant: machines, TVs, phone approvals and service chains', short='Grants', badge='3.2', minutes=45,
    lead='Which OAuth grant fits each kind of client, client credentials with keys instead of secrets, the device grant and device code phishing (Storm-2372), CIBA approvals and token exchange.',
    desc='grant types, client credentials, private_key_jwt, RFC 7523, RFC 10070, mutual TLS, device authorization grant, RFC 8628, device code phishing, Storm-2372, CIBA, token exchange, RFC 8693, implicit grant, password grant',
    summary='Grant choice, machine credentials, device grant risks, CIBA and token exchange.',
    keywords=['client credentials', 'device grant', 'CIBA', 'token exchange', 'private_key_jwt'],
    recap='<p>The right grant for the right client, no shared secrets for machines, and device codes only where needed.</p>',
    added='2026-12-07')
