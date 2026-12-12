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
{talk('OAuth calls each way of getting a token a grant. The authorization code grant with PKCE is right whenever a person is present and has a browser. But some clients have no person, such as a nightly billing job. Some have a person but no keyboard, such as a smart TV. Some need the person to approve on a different device, such as a bank call centre. OAuth has a grant for each, and the old implicit and password grants are no longer allowed by RFC 9700. The animation picks the grant for each situation.')}
{viz('ztgrant')}
{table(['Situation', 'Grant', 'Standard'], [
    ['Person with a browser (web, mobile, desktop)', 'Authorization code with PKCE', 'RFC 6749, RFC 7636'],
    ['Service with no person', 'Client credentials', 'RFC 6749 sec. 4.4'],
    ['TV, console or command line tool', 'Device authorization grant', 'RFC 8628'],
    ['Approve on your phone, started elsewhere', 'CIBA', 'OpenID CIBA Core 1.0'],
    ['Service calling another for a user', 'Token exchange', 'RFC 8693'],
    ['Keep a session going', 'Refresh token', 'RFC 6749 sec. 6']])}
''', kw=['grant types', 'choose a grant', 'authorization code', 'client credentials', 'device grant', 'CIBA', 'token exchange', 'implicit removed'])

K.lesson('machine', 'Client credentials for machines', f'''
{talk('When a backend job calls an API with nobody involved, it uses the client credentials grant. The service proves who it is and gets a token for itself. The weak spot is how it proves who it is. A shared client secret is a password that can leak into code or logs. Better options are private_key_jwt, where the service signs a short JWT with its own private key (RFC 7523, updated by RFC 10070 in November 2026), or mutual TLS with a client certificate. Best of all, in the cloud, is to have no stored secret at all, using workload identity, covered in the Cloud IAM section.')}
{versus('Client secret', 'private_key_jwt or mTLS', [
    ['What is stored', 'A shared password', 'A private key, possibly in an HSM'],
    ['If the config leaks', 'Anyone can act as the service', 'The private key may stay safe in hardware'],
    ['Rotation', 'Manual, often forgotten', 'Publish a new public key, keep the old one briefly'],
    ['Zero trust fit', 'Weak', 'Strong']])}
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
''', kw=['client credentials', 'machine to machine', 'client secret', 'private_key_jwt', 'RFC 7523', 'RFC 10070', 'mutual TLS', 'client authentication'])

K.lesson('device', 'The device grant and device code phishing', f'''
{talk('A smart TV cannot show a full sign in page. With the device authorization grant, RFC 8628, the TV shows a short code and a web address. You open the address on your phone, sign in there and type the code, while the TV politely polls until you approve. It is handy, and that is also the risk. Criminals start a device flow themselves and send the code to a victim in a chat message pretending to be a meeting invite. The victim signs in on the real site, types the code, and the criminal’s session receives the tokens. Microsoft reported a group it calls Storm-2372 doing this from August 2024 (blog of 13 February 2025), and in April 2026 described an AI assisted device code phishing campaign.')}
{run('device')}
{case('Storm-2372 device code phishing', 'Reported 13 February 2025', 'Fake meeting invites in chat apps carried device codes. Victims approved them on the real Microsoft page and gave away tokens.', 'Block the device code flow with conditional access for everyone who does not need it, teach staff that a sign in code from someone else is a red flag, and watch for device code sign ins.')}
{note('Passkeys do not help here, because the victim really signs in on the real site. The fix is to switch the flow off where it is not needed.', 'warn')}
''', kw=['device authorization grant', 'RFC 8628', 'user code', 'device code phishing', 'Storm-2372', 'polling', 'conditional access'])

K.lesson('ciba', 'CIBA and token exchange', f'''
{talk('CIBA, Client Initiated Backchannel Authentication from the OpenID Foundation, lets a bank agent or a shop till start a sign in, while you approve on your own banking app. Nothing is typed into the agent’s screen. Token exchange, RFC 8693, is for services. When the order service calls the payment service for you, it swaps your token for a new one with only the payment scope and the payment service as audience. Each hop gets just enough.')}
{flow('CIBA in a bank call centre', [
    ('Agent app', 'Authorization server', 'Start authentication for customer ana, with a short binding message'),
    ('Authorization server', 'Ana’s phone', 'Push: approve agent access? Message: CALL-4471'),
    ('Ana', 'Ana’s phone', 'Checks the message matches what the agent says, approves with a passkey'),
    ('Agent app', 'Authorization server', 'Polls or receives a ping, then gets tokens for this session')])}
{ladder(
    '<p>Different clients need different ways to get a token.</p>',
    '<p>Code with PKCE, client credentials, device grant.</p>',
    '<p>private_key_jwt and mTLS, device code phishing defence, CIBA.</p>',
    '<p>Token exchange chains, workload identity, choosing grants per risk.</p>')}
{grow('Match a grant to a client.', 'Set up client credentials safely.', 'Design an organisation wide grant policy.')}
''', kw=['CIBA', 'backchannel authentication', 'binding message', 'token exchange', 'RFC 8693', 'delegation chain'])

K.lesson('recap', 'Chapter summary', f'''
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
