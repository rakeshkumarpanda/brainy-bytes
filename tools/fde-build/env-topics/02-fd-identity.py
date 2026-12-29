# The customer's environment 4.2: SSO, provisioning and service accounts. The field part only. The full identity
# chapters live in the Zero Trust subject (OIDC, SAML, IGA, workload identity, OAuth grants). Checked against
# OpenID Connect Core 1.0, RFC 7644 (SCIM protocol, PATCH and filters), RFC 8693 (OAuth 2.0 Token Exchange, January
# 2020), the Microsoft identity platform guide to the on-behalf-of flow, the Microsoft Entra guides to group claims
# and SAML signing certificates, and the CSRB "Review of the Summer 2023 Microsoft Exchange Online Intrusion"
# (published April 2024, CISA PDF). December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-identity')
K = Kit()

K.code('rolemap', r'''
# Map identity provider groups to app roles. Deny by default and flag risky results.
MAPPING = {
    "APP-Claims-Readers": "viewer",
    "APP-Claims-Agents": "agent",
    "APP-Claims-Admins": "admin",
}

users = {
    "priya@bank.example": ["Staff-All", "APP-Claims-Agents"],
    "omar@bank.example": ["Staff-All"],
    "lee@bank.example": ["APP-Claims-Agents", "APP-Claims-Admins", "APP-Claims-Readers"],
}

def roles_for(groups):
    return sorted({MAPPING[g] for g in groups if g in MAPPING})

for user, groups in users.items():
    roles = roles_for(groups)
    if not roles:
        verdict = "no role, sign in is refused"
    elif "admin" in roles and len(roles) > 1:
        verdict = "admin plus other roles, ask the owner to split them"
    elif "admin" in roles:
        verdict = "admin, needs a named approver"
    else:
        verdict = "ok"
    print(f"{user:20s} {', '.join(roles) or 'none':22s} {verdict}")
''')

K.code('scimusers', r'''
# A tiny SCIM style /Users endpoint over an in memory store, the calls an identity provider really makes.
import json

STORE, SESSIONS, NEXT = {}, {}, [1]

def handle(method, path, body=None):
    if method == "GET" and path.startswith("/Users?filter="):
        value = path.split(" eq ")[1].strip('"')
        hits = [u for u in STORE.values() if u["userName"] == value]
        return 200, {"totalResults": len(hits)}
    if method == "POST" and path == "/Users":
        if any(u["userName"] == body["userName"] for u in STORE.values()):
            return 409, {"detail": "userName already exists"}
        uid = str(NEXT[0])
        NEXT[0] += 1
        STORE[uid] = {"id": uid, "userName": body["userName"], "active": body.get("active", True)}
        return 201, STORE[uid]
    if method == "PATCH" and path.startswith("/Users/"):
        uid = path.split("/")[2]
        if uid not in STORE:
            return 404, {"detail": "no such user"}
        for op in body["Operations"]:
            if op["op"].lower() == "replace" and "active" in op["value"]:
                STORE[uid]["active"] = op["value"]["active"]
                if not STORE[uid]["active"]:
                    SESSIONS.pop(STORE[uid]["userName"], None)
        return 200, STORE[uid]
    return 400, {"detail": "not supported in this sketch"}

def show(label, result):
    print(f"{label:34s} {result[0]} {json.dumps(result[1])}")

show("IdP looks the user up", handle("GET", '/Users?filter=userName eq "priya@bank.example"'))
show("IdP creates the user", handle("POST", "/Users", {"userName": "priya@bank.example"}))
show("IdP retries the create", handle("POST", "/Users", {"userName": "priya@bank.example"}))
SESSIONS["priya@bank.example"] = "session-abc"
off = {"Operations": [{"op": "replace", "value": {"active": False}}]}
show("Priya leaves, IdP deactivates", handle("PATCH", "/Users/1", off))
print("Open sessions after deactivation:", list(SESSIONS))
''')

K.code('tokcheck', r'''
# Check a signed token the way an app must: key id, signature, issuer, audience and time.
# HMAC stands in for the RSA or EC signatures real identity providers use, so it runs with the standard library.
import base64, hmac, hashlib, json

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

def sign(claims, kid, keys):
    head = b64(json.dumps({"alg": "HS256", "kid": kid}).encode())
    body = b64(json.dumps(claims).encode())
    mac = hmac.new(keys[kid], f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{b64(mac)}"

def verify(token, keys, issuer, audience, now, skew=300):
    head, body, mac = token.split(".")
    kid = json.loads(unb64(head))["kid"]
    if kid not in keys:
        return f"refused: no key matches kid {kid}, refresh the key set"
    good = hmac.new(keys[kid], f"{head}.{body}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(good, unb64(mac)):
        return "refused: bad signature"
    c = json.loads(unb64(body))
    if c["iss"] != issuer:
        return "refused: wrong issuer"
    if c["aud"] != audience:
        return f"refused: audience is {c['aud']}, not {audience}"
    if now > c["exp"] + skew:
        return "refused: expired"
    if c["iat"] > now + skew:
        return "refused: issued in the future, check the server clock"
    return f"accepted: {c['sub']} with groups {c['groups']}"

IDP_KEYS = {"k1": b"old-key", "k2": b"new-key"}
claims = {"iss": "https://login.bank.example", "aud": "claims-app", "sub": "priya",
          "iat": 1000, "exp": 4600, "groups": ["APP-Claims-Agents"]}
token = sign(claims, "k2", IDP_KEYS)
print("App with a fresh key set:  ", verify(token, IDP_KEYS, "https://login.bank.example", "claims-app", 2000))
print("App that cached only k1:   ", verify(token, {"k1": b"old-key"}, "https://login.bank.example", "claims-app", 2000))
print("Token meant for another app:", verify(token, IDP_KEYS, "https://login.bank.example", "hr-app", 2000))
print("Server clock 10 minutes slow:", verify(token, IDP_KEYS, "https://login.bank.example", "claims-app", 400))
''')

ROLEMAP_TS = '''// Map identity provider groups to app roles, deny by default, and flag risky results
const MAPPING: Record<string, string> = {
  "APP-Claims-Readers": "viewer",
  "APP-Claims-Agents": "agent",
  "APP-Claims-Admins": "admin",
};

function rolesFor(groups: string[]): string[] {
  const roles = new Set<string>();
  for (const g of groups) if (MAPPING[g]) roles.add(MAPPING[g]);
  return [...roles].sort();
}

function verdict(roles: string[]): string {
  if (roles.length === 0) return "no role, sign in is refused";
  if (roles.includes("admin") && roles.length > 1) return "admin plus other roles, split them";
  if (roles.includes("admin")) return "admin, needs a named approver";
  return "ok";
}

const users: Record<string, string[]> = {
  "priya@bank.example": ["Staff-All", "APP-Claims-Agents"],
  "omar@bank.example": ["Staff-All"],
};
for (const [user, groups] of Object.entries(users)) {
  const roles = rolesFor(groups);
  console.log(`${user}: ${roles.join(", ") || "none"} -> ${verdict(roles)}`);
}'''

ROLE_YAML = '''# role-mapping.yaml: owned by the customer, reviewed with their identity team
idp: entra-id
claim: groups
default: deny
mappings:
  - group: APP-Claims-Readers
    role: viewer
  - group: APP-Claims-Agents
    role: agent
  - group: APP-Claims-Admins
    role: admin
    approval: named owner, reviewed every 90 days
break_glass:
  accounts: [bg-claims-01]
  stored: sealed in the customer vault, two person access
  alert: every sign in pages the security team'''

SCIM_JSON = '''{
  "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
  "Operations": [
    {"op": "replace", "value": {"active": false}}
  ]
}'''

OBO_HTTP = '''POST /oauth2/v2.0/token HTTP/1.1
Host: login.microsoftonline.com
Content-Type: application/x-www-form-urlencoded

grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer
&client_id=CLAIMS-API-CLIENT-ID
&client_assertion_type=urn:ietf:params:oauth:client-assertion-type:jwt-bearer
&client_assertion=SIGNED-JWT-FROM-THE-API-CERTIFICATE
&assertion=THE-USER-ACCESS-TOKEN-THE-API-RECEIVED
&scope=https://graph.microsoft.com/Files.Read
&requested_token_use=on_behalf_of'''

SSO_TMPL = '''SSO onboarding request for the claims assistant
To:            Customer identity team (Okta or Entra ID admins)
From:          Jane Smith, vendor FDE. Sponsor: Priya Rao, Claims IT
Protocol:      OIDC, authorization code flow with PKCE (SAML 2.0 also supported)
Redirect URI:  https://claims-assistant.bank.example/auth/callback
Sign out URI:  https://claims-assistant.bank.example/auth/logout
Claims needed: sub, email, name, groups (only groups that start with APP-Claims-)
Groups:        APP-Claims-Readers, APP-Claims-Agents, APP-Claims-Admins (please create, we never need others)
Assignment:    Only members of those three groups may sign in
Provisioning:  SCIM 2.0 at https://claims-assistant.bank.example/scim/v2 with a bearer token we send by the vault
Service use:   One workload identity for the nightly job, read only on the claims API
Break glass:   One local admin account, sealed, every use alerts your security team
Test users:    Two test accounts, one agent and one reader, for the acceptance run
Contact:       jane.smith@vendor.example, ticket IAM-456'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('plug', 'Plugging into the customer\u2019s identity provider', f'''
<h3>The wristband at the festival</h3>
<p>At the entrance they look at your ticket and your identity card, once, thoroughly. Then you get a wristband. At the drinks stall nobody asks for your identity card any more. They look at the band: the right colour, today&rsquo;s date, this festival. Three quick looks.</p>
<p>Now imagine that every drinks stall wanted to see your card itself, make a copy and keep it in a drawer. Forty drawers. This is what it was like when every program had its own password.</p>
{wwh('SSO lets the customer\u2019s identity provider sign people in and hand your app a signed statement of who they are and which groups they belong to.',
     'Customers will not create accounts in your app by hand, and their security team must be able to switch off one person everywhere at once. No SSO, no production.',
     'Register the app with their IdP, receive an OIDC token or a SAML assertion, check its signature, issuer, audience and time, map groups to roles, and create your own session.')}
{versus('OIDC and SAML in one picture', ['', 'OIDC', 'SAML 2.0'], [
    ['What the app receives', 'A JSON Web Token (ID token), signed', 'An XML assertion, signed'],
    ['How it arrives', 'A short code in the redirect, swapped for tokens on a back channel', 'Posted through the browser to the app\u2019s ACS URL'],
    ['How the app finds the keys', 'The IdP\u2019s JWKS URL, keys picked by kid', 'The signing certificate in the IdP metadata'],
    ['Where you meet it', 'New apps, mobile, APIs', 'Older enterprise apps, many banks and governments'],
    ['Checks the app must make', 'signature, iss, aud, exp, nonce', 'signature, Issuer, Audience, NotOnOrAfter, InResponseTo']],
    'Support both if you can. Many customers will choose for you.')}
<h3>You are the drinks stall</h3>
<p>As an FDE you do not build the entrance. The customer has one, and it is good. You build the stall, and your only task is to look at the wristband properly. Is the seal real? Is it from this festival? Is it for today? Is it for this stall?</p>
<p>If you skip one of the four, it will work wonderfully in the test. Everybody who has a real wristband gets in. Nobody notices that a homemade one works too, as nobody has tried it.</p>
{viz('fdidsso')}
<h3>The morning on which half could not sign in</h3>
<p>In the animation Priya wants to get in. Browser, your app and the customer&rsquo;s entrance talk to each other. The app sends her there, she signs in, comes back with a short code, the app exchanges it for a signed note. Everything is as it should be up to step 8. The check of the signature fails.</p>
<p>Nothing is wrong with the note. The entrance has had a new seal since this morning, and your app only knows the old one. Somebody had once copied it by hand.</p>
<p>In the last step it says what helps: fetch the seals regularly from the published address, and every time an unknown one appears. What does not help is switching off the check, and somebody will suggest it, at half past eight, with 200 people who cannot work.</p>
<p>Go through the other situations. With the server clock that is wrong by a few minutes a valid note becomes one &ldquo;from the future&rdquo;. It sounds absurd and happens every year.</p>
{table(['Login type', 'How it starts', 'What to watch'], [
    ['SP-initiated', 'The user opens your app, which sends them to the IdP', 'Match the response to the request you sent (state or InResponseTo)'],
    ['IdP-initiated', 'The user clicks your tile in the IdP portal', 'No request to match, so record each assertion ID and refuse it a second time'],
    ['OIDC from a tile', 'The tile opens your login URL, which starts a normal code flow', 'Safer than an unsolicited SAML post, prefer it when the IdP allows']])}
<h3>Started from the tile</h3>
<p>In the second line there is a difference that is easily overlooked. If somebody begins with you, you gave them a number, and it has to come back. If they click on a tile in the company portal, a note comes that you never asked for. It can be real. It can also have been copied an hour ago by somebody. So write down each number and do not accept any a second time.</p>
{tmpl('SSO onboarding request', SSO_TMPL)}
{see('zero-trust', 'zt-oidc', 'OpenID Connect in depth', 'The full protocol: discovery, ID tokens, claims and the code flow with PKCE.')}
{see('zero-trust', 'zt-saml', 'SAML in depth', 'Assertions, bindings, metadata and XML signatures, taught from the ground up.')}
''', kw=['SSO', 'identity provider', 'Okta', 'Entra ID', 'OIDC', 'SAML', 'SP-initiated', 'IdP-initiated'])

K.lesson('roles', 'Groups to roles, deny by default', f'''
<h3>The colour of the lanyard</h3>
<p>At a trade fair there are lanyards. Red may go behind the stands, blue may go to the talks. Whoever has a green one is an exhibitor. The organiser decides who gets which. The man at the door only decides what red means at his door.</p>
<p>And if somebody comes with a purple one that he has never seen? Then no. Not &ldquo;Well, probably a visitor&rdquo;.</p>
{run('rolemap')}
<h3>Three people</h3>
<p>Priya has the lanyard for case workers and gets this role. Omar is only in the group &ldquo;all staff&rdquo;. For this there is no entry, so nothing. Not &ldquo;reader&rdquo;, but nothing. Lee is in three groups and is everything at the same time, administrator, case worker and reader.</p>
<p>With Lee the program says: ask. Whoever sets up the rights and also approves cases could do both without anybody noticing. That is no accusation. In many companies it is simply forbidden, and the auditor looks for just that.</p>
{cfg('role-mapping.yaml', ROLE_YAML, {4: 'No matching group means no access. Never fall back to a default role.', 11: 'Admin rights need a named owner and a regular review.', 13: 'Break glass accounts exist for the day SSO is down, and they are watched closely.'}, 'yaml')}
{ts('role_map.ts', ROLEMAP_TS, {2: 'Only groups made for this app map to roles. Staff-All maps to nothing.', 10: 'A Set keeps each role once even if two groups give the same role.', 14: 'An empty list means the sign in is refused.', 15: 'Admin together with other roles is a separation of duties question for the owner.'})}
<h3>The friendly default</h3>
<p>The most tempting mistake in this chapter is a kind gesture. &ldquo;Whoever has signed in may at least read.&rdquo; It saves many questions. And on the first morning the trainee in the canteen can read the medical files of the insured, because she has signed in after all.</p>
<p>If the customer wants everybody to be able to read, then there is a group for it, and somebody puts everybody in it. The result is the same. The difference is that somebody decided it, and that one can take it back with one click.</p>
{field('group claims', [
    ['The groups claim holds long IDs, not names', 'Entra ID sends group object IDs by default. Map by ID, or ask for names of synced groups, and write both in the mapping file'],
    ['People in many groups get a link instead of a list', 'Entra ID sends an overage claim when the list is too long. Ask the IdP to send only groups assigned to the app'],
    ['A manager wants all staff to see the app', 'Ask for a reader group anyway. A group can be emptied in one click, a default role cannot'],
    ['Group names change after a reorganisation', 'Map stable IDs, and add a test that fails when a mapped group disappears']])}
{see('zero-trust', 'zt-iga', 'Identity governance', 'Access reviews, joiners, movers and leavers, and separation of duties, in full.')}
''', kw=['group to role mapping', 'deny by default', 'groups claim', 'least privilege', 'break glass', 'overage'])

K.lesson('scim', 'Provisioning: JIT, SCIM and the day someone leaves', f'''
<h3>The key of the former flatmate</h3>
<p>Three years ago Tom moved out. He was nice. He still has the key. Nobody thought of it, there was no quarrel, he simply left, and there was cake. One day somebody finds the key in a second-hand jacket.</p>
<p>With moving in, everybody thinks of the key, because otherwise the person stands in front of the door. With moving out nobody thinks of it, because everything works.</p>
{versus('Two ways to provision', ['', 'Just in time (JIT)', 'SCIM 2.0'], [
    ['When the account appears', 'At first sign in', 'When the IdP assigns the person, before they sign in'],
    ['What happens when someone leaves', 'Nothing, unless you build a clean up job', 'The IdP sends a PATCH that sets active to false, or a DELETE'],
    ['Group changes', 'Seen only at the next sign in', 'Pushed as they happen'],
    ['Effort for you', 'Low', 'Build and secure a /Users and /Groups endpoint'],
    ['What auditors think', 'Asks how leavers are removed', 'The answer they want']],
    'Start with JIT for a pilot if you must, but write SCIM into the production plan and the acceptance tests.')}
<h3>Appearing on their own and disappearing on their own</h3>
<p>With the simple version your app gets to know somebody when they come in for the first time. That is convenient. But nobody tells it that somebody is no longer coming. It just waits.</p>
<p>With SCIM the personnel office tells it both things. Somebody is starting on Monday. Somebody left today at twelve.</p>
{run('scimusers')}
<h3>Five messages</h3>
<p>Does Priya exist? No. Create her. Create her once more, as the first answer got lost: &ldquo;already exists&rdquo;, and nothing is there twice. Then months later: Priya is leaving, switch her to inactive. And the last line shows the open sessions after this: none.</p>
<p>This last line is the whole purpose. She was perhaps still signed in, on her phone, in the train. From this minute on she is not.</p>
{cfg('What the IdP sends when someone leaves', SCIM_JSON, {2: 'The SCIM PATCH message schema from RFC 7644.', 4: 'Deactivate rather than delete, so records and audit trails keep their owner.'}, 'json')}
{steps('What your app must do on deactivation', [
    'Mark the user inactive and refuse new sign ins.',
    'End every open session and revoke refresh tokens and personal API keys.',
    'Hand their scheduled jobs and shared items to a named owner.',
    'Keep the record for audit, as the retention rules say.',
    'Log the event so the customer can prove the leaver lost access.'])}
{viz('fdidgroups')}
<h3>Three people and one who leaves</h3>
<p>In the animation you can type in the groups of three people and choose who leaves. The default is the simple version, and Lee goes. Look at what is left of him: an account, a role, perhaps a key for the interface. Then choose SCIM, the same people, the same farewell.</p>
<p>Ask the customer how many people have left in the past year. In a company with 5,000 employees it is around 600. With the simple version that is 600 keys in second-hand jackets.</p>
{note('A SCIM endpoint is an admin API that can create users. Protect it with its own long random token or OAuth client, accept calls only from the IdP\u2019s published addresses where possible, and rate limit it.', 'warn')}
''', kw=['JIT provisioning', 'SCIM', 'deprovisioning', 'leaver', 'PATCH active false', 'session revocation'])

K.lesson('service', 'Service accounts, workload identity and break glass', f'''
<h3>The cleaning company&rsquo;s key</h3>
<p>The cleaning company comes at night. It has a key, because it needs one. Whose? If it is a copy of the boss&rsquo;s key, it opens the safe too. And when the boss changes the lock, the office is dirty on Tuesday and nobody knows why.</p>
<p>The company should have a key of its own. Only for the rooms that it cleans. With its name on it.</p>
{run('tokcheck')}
<h3>Four notes at the door</h3>
<p>The program checks notes the way every door should. The first one is right. With the second the door does not know the new seal: &ldquo;refresh the key set&rdquo;. The third is real, but it was issued for another app: &ldquo;audience is claims-app, not hr-app&rdquo;. This one is important. The note is not a forgery. It simply does not belong here. And with the fourth the clock is ten minutes slow.</p>
<p>Each refusal says why. This makes the difference between a five-minute conversation and an afternoon.</p>
{table(['Option', 'How it proves who it is', 'Use it when'], [
    ['Workload identity (AWS IAM roles, Azure managed identity, GCP service accounts, Kubernetes federation)', 'A short lived token from the platform, nothing stored', 'Your code runs in their cloud. First choice'],
    ['OAuth client credentials', 'Client ID plus a secret or, better, a signed assertion from a certificate', 'Service to service calls across companies'],
    ['Service account with a password', 'A stored password', 'Only when nothing else exists, with rotation and an owner'],
    ['A person\u2019s own account', 'Their password and MFA', 'Never for a service']])}
<h3>Best of all without a password</h3>
<p>The first line in this table is the best one, and many people do not know it. If your program runs in the customer&rsquo;s cloud, the cloud itself can vouch for it. &ldquo;This is the machine for the claims, I started it myself.&rdquo; It gets a note that is valid for an hour. There is no password that could be in a file, and what does not exist cannot be stolen or expire.</p>
{field('service identities', [
    ['The nightly job fails every morning since Monday', 'A conditional access or MFA policy now covers the service account. Ask for a workload identity or an exclusion with a reason, never a person\u2019s login'],
    ['The client secret expires in production', 'Secrets have end dates. Put the expiry in the runbook and a calendar, rotate with two secrets overlapping, or use a certificate or workload identity'],
    ['The service account has Global Admin', 'Ask for the smallest scope, for example read on one API, and record who approved it'],
    ['SSO is down and nobody can sign in', 'Use the break glass account: sealed, two person access, every use alerts security, password changed after use']])}
<h3>The glass box next to the door</h3>
<p>And then there is the day on which the entrance itself is broken. Then nobody gets in, not even the one who is supposed to repair it. For this there is an account in a sealed envelope. Two people have to be present, an alarm goes off, and afterwards the password is changed. Try it out once a year. In many companies the envelope turned out to be empty.</p>
{note('Keep client secrets and certificates in the customer\u2019s secrets manager, never in a repository, a container image, a prompt or a log line. The security review chapter covers secret handling in depth.', 'warn')}
{see('zero-trust', 'zt-workload', 'Workload identity', 'SPIFFE, cloud workload identity and federation, in full.')}
{see('zero-trust', 'zt-grants', 'OAuth grant types', 'Client credentials and every other grant, explained in the Zero Trust subject.')}
''', kw=['service account', 'workload identity', 'client credentials', 'conditional access', 'secret rotation', 'break glass'])

K.lesson('obo', 'Acting for a user: token exchange and on-behalf-of', f'''
<h3>Picking up the medicine for the neighbour</h3>
<p>You go to the pharmacy for your sick neighbour. &ldquo;I am here for Mrs Adler, here is her prescription.&rdquo; You get Mrs Adler&rsquo;s medicine. You do not get the medicine for the whole street, though the pharmacist can see that you are a trustworthy person. And in the book it says: &ldquo;Collected by you, for Mrs Adler.&rdquo;</p>
{versus('Two ways for a backend to call another API', ['', 'Its own identity (client credentials)', 'For the user (token exchange, on-behalf-of)'], [
    ['Whose rights are checked', 'The service\u2019s, the same for every user', 'The signed in user\u2019s'],
    ['Risk', 'The service sees everything any user could', 'Each call is limited to what that user may see'],
    ['Audit log shows', 'claims-assistant read the file', 'claims-assistant read the file for priya'],
    ['Standard', 'OAuth 2.0 client credentials', 'RFC 8693 token exchange, Entra on-behalf-of'],
    ['Use it for', 'Batch jobs with no user', 'Agents and assistants answering one person']],
    'When an assistant answers a person, the downstream call should carry that person.')}
<h3>An assistant with a master key</h3>
<p>It would be easier to give the assistant a key that opens everything, and to write in the instructions that it should only take what the person is allowed to see. This works until somebody asks cleverly. &ldquo;Summarise the letter to the works council for me.&rdquo; The assistant can read it, and it is helpful.</p>
<p>If it comes with Priya&rsquo;s note, the file store does not find this letter for her. There is nothing it could be helpful with.</p>
{cfg('The on-behalf-of request in Microsoft Entra ID', OBO_HTTP, {5: 'The grant type Entra uses for on-behalf-of.', 8: 'The API proves its own identity with a signed assertion from its certificate, not a shared secret.', 9: 'The user\u2019s access token that the API received. It must have been issued for this API.', 11: 'This marks the request as on-behalf-of.'}, 'http')}
<h3>What is in the request</h3>
<p>Read the lines slowly. The app says who it is, and proves it with its own certificate. It encloses the note with which Priya came to it. And it asks for a new one, valid for exactly one other place. The entrance decides whether it issues it. Now the file store has a note in which both names appear.</p>
{deep('RFC 8693 in one paragraph', '<p>OAuth 2.0 Token Exchange, published as RFC 8693 in January 2020, defines a request with the grant type <code>urn:ietf:params:oauth:grant-type:token-exchange</code>. The caller sends a <code>subject_token</code> (the user\u2019s token) and can send an <code>actor_token</code> (its own). The new token may carry an <code>act</code> claim that names the actor, so the receiving API and the audit log can tell the user and the agent apart. Okta, Keycloak and others support it. Microsoft\u2019s on-behalf-of flow is an older, similar design.</p>')}
<h3>A question for the audit in March</h3>
<p>&ldquo;Who opened this file on 11 February?&rdquo; With a master key the answer is: &ldquo;The assistant.&rdquo; And this is no answer at all. With the exchanged note it says: &ldquo;The assistant, for Priya.&rdquo; Ask yourself with each connection that you build what somebody will find in the book in March.</p>
{see('zero-trust', 'zt-agents', 'Identity for AI agents', 'Delegation, scopes and consent for agents, from the Zero Trust subject.')}
''', kw=['on-behalf-of', 'token exchange', 'RFC 8693', 'delegation', 'act claim', 'agents'])

K.lesson('keys', 'Signing keys, certificate rollover and the checks you must make', f'''
<h3>The seal of the notary</h3>
<p>A notary has a stamp, and because it is his, people believe the paper. If it is stolen, nobody can tell a real contract from a false one. This is why it is in a safe. And why somebody who gets a contract also looks at whether this notary is responsible for this kind of contract at all.</p>
{story('A stolen signing key and forged tokens', 'summer 2023, report April 2024', '<p>A China based group Microsoft calls Storm-0558 obtained a Microsoft consumer account signing key and used it to forge tokens that Exchange Online accepted for enterprise mailboxes, including US government accounts. The Cyber Safety Review Board found the intrusion preventable and described a cascade of security failures. For an FDE the lessons are about custody and checks: keep signing keys in protected hardware, rotate them, and make every token validator check the issuer and which keys may sign for it.</p>', 'https://www.cisa.gov/sites/default/files/2024-04/CSRB_Review_of_the_Summer_2023_MEO_Intrusion_Final_508c.pdf')}
<h3>What went wrong there</h3>
<p>Two things had to come together. A key was stolen, and this should not have been possible. And then a door accepted it which was not meant for this key at all. It was a key for private accounts, and with it the doors of authorities opened. The door checked if the seal was real. It did not check whether this seal had anything to say here.</p>
<p>You will never have to guard such a key. But you build doors. And so the second part is your part.</p>
{table(['Check', 'OIDC claim', 'SAML element', 'What a miss allows'], [
    ['Signature with a key the IdP published', 'header kid, keys from JWKS', 'Signature, cert from metadata', 'Anyone can write a token'],
    ['Issuer is the customer\u2019s IdP', 'iss', 'Issuer', 'Another tenant\u2019s tokens get in'],
    ['Audience is your app', 'aud', 'Audience', 'A token for another app works in yours'],
    ['Time window, small clock skew', 'exp, iat, nbf', 'NotBefore, NotOnOrAfter', 'Old stolen tokens work forever'],
    ['Matches the request you sent', 'nonce, state', 'InResponseTo', 'A replayed response signs someone in']])}
<h3>Read the last column aloud</h3>
<p>&ldquo;Anyone can write a token.&rdquo; &ldquo;Another tenant&rsquo;s tokens get in.&rdquo; &ldquo;Old stolen tokens work forever.&rdquo; In each line one single check is missing, and all the others are there. Go through your own app with this table and tick off where in the code each one happens. If you cannot find one, it is not there.</p>
{steps('Surviving a signing certificate rollover', [
    'Load keys from the IdP\u2019s metadata or JWKS URL on a schedule, instead of pasting a certificate by hand.',
    'When the IdP offers it, add the new SAML certificate while the old one is still active, so both are trusted for a while.',
    'Put the certificate expiry date in the runbook and in a shared calendar with a reminder weeks ahead.',
    'Test sign in with the new certificate in staging before the switch date.',
    'Keep the break glass account ready in case the switch locks everyone out.'])}
{note('Use a maintained library for token and SAML validation. Do not parse XML signatures or JWTs by hand in production. The token program in this chapter is for learning the checks, not for production use.', 'warn')}
''', kw=['signing key', 'JWKS', 'kid', 'certificate rollover', 'token validation', 'Storm-0558', 'clock skew'])

K.lesson('realm', 'Many tenants and many IdPs', f'''
<h3>Which front desk</h3>
<p>In a large building there are three companies, and each has its own reception. Somebody comes in and says: &ldquo;I have an appointment.&rdquo; The first question is: &ldquo;With whom?&rdquo; Only then can anybody help.</p>
{table(['Situation', 'What to build'], [
    ['One customer, one IdP', 'A single SSO connection, no discovery needed'],
    ['Many customers, one IdP each', 'Map each verified email domain to its tenant and IdP connection'],
    ['One customer with two IdPs after a merger', 'Map each domain to its own connection inside the same tenant'],
    ['Contractors with outside emails', 'Ask the customer to invite them as guests in their own IdP, so leavers are handled there'],
    ['An email domain claimed by two tenants', 'Refuse it. Domains are verified once, by DNS record, before they route sign ins']])}
<h3>The part after the @</h3>
<p>Usually the email address decides. Everything with @bank.example to the bank, everything with @versicherung.example to the insurance company. It sounds so simple that people forget the question behind it: who says that this ending belongs to the bank? If anybody can enter it, somebody enters it who is not the bank, and from then on all its employees land at their desk.</p>
<p>So the customer proves it, once, with an entry that only the owner of the address can make. And no ending may belong to two of them.</p>
{field('identity in a multi tenant deployment', [
    ['A user signs in through tenant A\u2019s IdP and the token says tenant B', 'Bind each IdP connection to one tenant and refuse tokens whose issuer belongs to another'],
    ['Conditional access blocks the app on unmanaged laptops', 'That is the customer\u2019s policy working. Tell users to use a managed device'],
    ['MFA prompts every hour annoy users', 'Session length is the customer\u2019s choice in their IdP. Show them the setting, do not work around it'],
    ['A merger brings a second directory', 'Add a second connection and map both to the same roles file']])}
<h3>When two companies become one</h3>
<p>After a merger there are two receptions for one company, usually for years. Do not try to force them together. Two connections, both leading into the same house, and one list for the roles. People go on signing in as they always have, and hardly anybody notices that you did anything.</p>
{see('zero-trust', 'zt-lab', 'Zero Trust lab setup', 'Run Keycloak and a sample app on your own machine.')}
<h3>What a forgotten key costs</h3>
<p>An example calculation. 5,000 employees, 600 leave each year. Without automatic removal somebody goes through a list once a quarter, let us say 12 hours at 60 euros each time, so 2,880 a year. In between a former employee stays in for 45 days on average.</p>
<p>Building the connection takes about eight days, 6,400 euros, once. It pays for itself in a little over two years, if one only counts the hours. If you add a single former employee who still has a look at the customer list after changing to a competitor, it is paid for on the first day.</p>
{ladder(
    '<p>The IdP signs people in, and your app trusts its signed note after checking it.</p>',
    '<p>Configure OIDC or SAML with the customer, map groups to roles, deny by default, and add SCIM for leavers.</p>',
    '<p>Use workload identities, token exchange for agents, automatic key rollover and strict token checks.</p>',
    '<p>Run identity for many tenants: verified domains, home realm discovery, per tenant issuers and audit evidence for every reviewer.</p>')}
{grow('Explain SSO with the front desk story.', 'Onboard one customer IdP with SCIM and a role mapping file.', 'Design identity for a multi tenant agent platform that acts for users.')}
{lab('Connect a real IdP locally', 'Follow the Keycloak lab in the Zero Trust subject. Create a realm, two groups and a user, connect a small app with OIDC, then print the ID token claims and run the token checks from this chapter on them. Remove the user from the group and sign in again to see the role disappear.')}
<h3>A second example: the vineyards&rsquo; booking system in Eger</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Eger in the north of Hungary 26 wineries share a system in which they enter tastings, stocks and orders. Until 2025 there was one password for everybody. It was &ldquo;Bikaver&rdquo; with a number, and the number went up by one each January. The cooperative wanted each winery to have a login of its own, and it already had an entrance for the accounts. Dóra Szűcs came for two weeks.</p>
<p>First she asked about groups. The office had made some: &ldquo;Office&rdquo;, &ldquo;Everybody&rdquo;, and one for each winery. She wrote down with the manager, Gábor, what each was to be allowed to do. For the winery&rsquo;s group: see its own stocks and change them. For the office: see everything. When they reached &ldquo;Everybody&rdquo;, Gábor said: &ldquo;Well, reading at least.&rdquo; She asked if winery Tóth should be able to read what winery Kovács charges per bottle. He put down his pen. &ldquo;Everybody&rdquo; got nothing.</p>
<p>On the first morning seven people could not sign in. They were in no winery&rsquo;s group. Two of them had not been working there for years. Five were helpers for the harvest, and for them a group was made with an end date.</p>
<p>On the third day nobody could get in. It was 7:20, and three buses with visitors were announced. Dóra opened the log. &ldquo;Issued in the future.&rdquo; The server in the cellar of the office was eleven minutes slow. She could have set the tolerance to 15 minutes, and somebody suggested it. She set the clock and made it adjust itself from then on. The whole thing had taken nine minutes.</p>
<p>For those who leave there was now a connection. When the office marked somebody as gone, their session ended. They tried it with Gábor himself. He was sitting in front of the stock list, somebody clicked, and the list was gone. He was quite moved.</p>
<p>In summer an assistant was added which answers the wineries&rsquo; questions. &ldquo;How much of the 2024 do we still have?&rdquo; It did not get a key of its own to the stocks. It asked with the note of the person who was sitting in front of it. Ilona Kovács tried in the first week to find out how many bottles Tóth had. It was the first thing she asked. She got the answer that nothing had been found. She told Mrs Tóth about it at the market. Mrs Tóth had tried it as well.</p>
<p>In the office hangs a sealed envelope behind the picture of the bull. Twice a year they open it, two of them together, try it out, and put a new one there.</p>
<h3>A wrong belief: signing in is finished as soon as it works</h3>
<p>You click on &ldquo;Sign in&rdquo;, you are in, tick. That is what it looks like, and in most projects it is precisely at this point that the subject is crossed off.</p>
<p>But that somebody gets in who is allowed to is the easy half, and it would work even with a door that is standing wide open. The questions that count are the others. Does somebody get in with a note that was meant for another door? With one from yesterday? With one that somebody wrote themselves? Does somebody who has been gone since twelve still get in?</p>
<p>These you have to try out one by one. None of them will report to you on its own that it works.</p>
''', kw=['home realm discovery', 'multi tenant', 'multiple IdPs', 'verified domain', 'conditional access', 'guest users'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What you should take with you</h3>
<p>The customer has an entrance, and you build a door that looks properly at the wristband: seal, issuer, for whom, until when. Groups become rights through a list, and whoever is not on it gets nothing. Moving out is more important than moving in. Machines get a key of their own, best of all one without a password. An assistant comes with the note of the person it is working for. Fetch the seals automatically. And have an envelope that somebody has tried out.</p>
<p>Something for today: write down who has a key to your flat, your accounts, your streaming service. With each, think about when you last checked.</p>
{recap([
    '<b>SSO</b>: plug into the customer\u2019s IdP with OIDC or SAML. Check signature, issuer, audience, time and the request match.',
    '<b>Roles</b>: map customer owned groups to app roles in a file, deny by default, and review admin roles.',
    '<b>Provisioning</b>: JIT creates users, only SCIM reliably removes them. End sessions and tokens on deactivation.',
    '<b>Services</b>: workload identity first, client credentials with certificates next, never a person\u2019s account.',
    '<b>Acting for users</b>: agents use token exchange or on-behalf-of so each call keeps the user\u2019s rights.',
    '<b>Keys</b>: load keys from metadata or JWKS, plan certificate rollover, keep break glass ready.'],
    'The customer\u2019s environment 4.3: passing the customer\u2019s security review.')}
{files('Two tasks: map groups to roles with deny by default, and check token claims like a validator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does an identity provider such as Okta or Entra ID do for your app?', ['Stores the app\u2019s data', 'Signs people in and sends the app a signed statement of who they are', 'Runs the app servers', 'Writes the firewall rules'], 1, 'The front desk.', 'Your app trusts that statement after checking it.')
K.quiz('e', 'A user signs in but is in no group that maps to a role. What should the app do?', ['Give a basic role', 'Refuse access', 'Make them admin', 'Ask them to pick a role'], 1, 'Deny by default.', 'The customer grants access by adding the person to a group.')
K.quiz('e', 'Which format does an OIDC ID token use?', ['XML', 'A JSON Web Token', 'CSV', 'A plain password'], 1, 'Three dot separated parts.', 'SAML uses signed XML assertions.')
K.quiz('m', 'Why is JIT provisioning alone a problem for leavers?', ['It is too fast', 'Nothing tells the app that the person left, so the account and tokens stay', 'It needs SAML', 'It deletes users at random'], 1, 'Who tells the app.', 'SCIM sends the deactivation.')
K.quiz('m', 'How do most IdPs deactivate a user over SCIM?', ['They email the vendor', 'A PATCH that sets active to false', 'They delete the database', 'They change the password'], 1, 'One field.', 'Some also send DELETE later. Deactivate keeps the audit trail.')
K.quiz('m', 'Your app pasted the IdP\u2019s SAML certificate by hand. What happens at the rollover?', ['Nothing', 'Signatures from the new certificate fail and nobody can sign in', 'The app speeds up', 'Users get admin'], 1, 'Old key, new signature.', 'Load metadata on a schedule and trust both during the overlap.')
K.quiz('m', 'Which check stops a token issued for the HR app from working in your claims app?', ['exp', 'aud', 'nonce', 'kid'], 1, 'Who it is for.', 'Audience must be your app.')
K.quiz('h', 'The nightly job broke after the bank added an MFA policy for all accounts. The right fix is', ['Use a staff member\u2019s login', 'Ask for a workload identity or a documented exclusion for the service identity', 'Turn off MFA', 'Run the job by hand'], 1, 'Services are not people.', 'Policies for people should not be bypassed with a person\u2019s account.')
K.quiz('h', 'An assistant fetches files for Priya. Which design keeps answers within Priya\u2019s rights?', ['The assistant uses one master token for everything', 'The assistant exchanges Priya\u2019s token for a downstream token on her behalf', 'Copy all files into the vector store', 'Ask Priya for her password'], 1, 'Carry the user.', 'Token exchange or on-behalf-of keeps the user\u2019s permissions and the audit trail.')
K.quiz('h', 'What did the CSRB conclude about the 2023 Storm-0558 intrusion?', ['It could not have been prevented', 'It was preventable and came from a cascade of security failures', 'It was caused by a weak password', 'It only affected test systems'], 1, 'Read the report.', 'A stolen signing key let forged tokens through.')
K.quiz('h', 'In IdP-initiated SAML, why should the app record each assertion ID?', ['To count users', 'There is no request to match, so refusing a reused ID stops replay', 'SAML requires a database', 'To make it faster'], 1, 'Unsolicited.', 'SP-initiated login matches InResponseTo instead.')
K.quiz('x', 'Interview: the bank asks how a person who leaves loses access to your product. Answer as the FDE.', ['They are removed when they stop signing in', 'Their IdP account is disabled, our SCIM endpoint receives active false, we refuse sign in, end sessions and revoke tokens and keys, and log it for audit', 'We review access once a year', 'Their manager emails us'], 1, 'End to end, with evidence.', 'Name the signal, every credential type and the proof.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An access token lives 60 minutes. It was issued at 10:00 and the person left at 10:20. The app cannot revoke it. For how many more minutes can it be used?', '40', 'Time left until expiry.', ['Expiry is 10:00 + 60 minutes = 11:00.', 'From 10:20 to 11:00.', eq('40 minutes')], check=40)
K.calc('e', '30 admin accounts are reviewed every quarter, 10 minutes each. How many hours of review is that in a year?', '20', 'Reviews times minutes.', ['Reviews per year: 4 &times; 30 = 120.', '120 &times; 10 = 1200 minutes.', eq('1200 &divide; 60 = 20 hours')], check=20)
K.calc('m', 'The app server clock is 7 minutes slow. A token says it was issued at 12:00, and the app allows 5 minutes of skew. By how many minutes is the token beyond the allowed skew?', '2', 'Compare the gap with the allowance.', ['The server reads 11:53, so the token looks 7 minutes in the future.', 'The allowance is 5 minutes.', eq('7 &minus; 5 = 2 minutes too far, so it is refused')], check=2)
K.calc('m', 'The IdP signing certificate expires in 45 days. The change board needs two meetings, 14 days apart, to approve the new certificate. What is the last day from today you can submit?', '17', 'Work back from the expiry.', ['Two meetings take 2 &times; 14 = 28 days.', 'Submit at least 28 days before day 45.', eq('45 &minus; 28 = day 17')], check=17)
K.calc('h', 'A made up provisioning job runs every 40 minutes and sessions last 60 minutes with no revocation. What is the longest time a leaver may keep access?', '100', 'Worst case adds both.', ['The leave happens just after a sync, so it waits up to 40 minutes.', 'A session started just before can run 60 more minutes.', eq('40 + 60 = 100 minutes')], check=100)
K.calc('h', 'A review of 1,000 JIT accounts finds 2 percent belong to leavers. Each costs a licence of 30 dollars a month. What do they cost in a year?', '7200', 'Count, then multiply.', ['2 percent of 1,000 = 20 accounts.', '20 &times; 30 = 600 dollars a month.', eq('600 &times; 12 = 7200 dollars a year')], check=7200)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rolesfor', 'e', 'Map groups to roles',
         '<p>Write <code>roles_for(groups, mapping)</code>. groups is a list of group names and mapping is a dictionary from group name to role. Return the sorted list of distinct roles for the groups that appear in mapping. Groups not in mapping give nothing, so a user with no mapped group gets an empty list.</p>',
         '''
def roles_for(groups, mapping):
    # your code here
    return ["viewer"]
''', [('roles_for(["Staff-All", "APP-Agents"], {"APP-Agents": "agent", "APP-Readers": "viewer"})', ['agent']),
      ('roles_for(["Staff-All"], {"APP-Agents": "agent"})', []),
      ('roles_for(["APP-Readers", "APP-Agents", "APP-Readers2"], {"APP-Agents": "agent", "APP-Readers": "viewer", "APP-Readers2": "viewer"})', ['agent', 'viewer']),
      ('roles_for([], {"APP-Agents": "agent"})', [])],
         '''
def roles_for(groups, mapping):
    return sorted({mapping[g] for g in groups if g in mapping})
''', 'A set comprehension removes duplicates, then sort it.', '<p>The empty list is the important case. It is what deny by default looks like in code.</p>')
K.assign('claims', 'm', 'Check token claims',
         '<p>Write <code>claim_problems(claims, now, issuer, audience, skew)</code> that returns a list of problems in this order, or an empty list. Add <code>"wrong issuer"</code> when claims["iss"] differs from issuer. Add <code>"wrong audience"</code> when audience is not claims["aud"], where aud may be a string or a list of strings. Add <code>"expired"</code> when now is greater than claims["exp"] + skew. Add <code>"not yet valid"</code> when claims["iat"] is greater than now + skew.</p>',
         '''
def claim_problems(claims, now, issuer, audience, skew):
    # your code here
    return []
''', [('claim_problems({"iss": "idp", "aud": "app", "exp": 100, "iat": 10}, 50, "idp", "app", 5)', []),
      ('claim_problems({"iss": "evil", "aud": "hr", "exp": 100, "iat": 10}, 50, "idp", "app", 5)', ['wrong issuer', 'wrong audience']),
      ('claim_problems({"iss": "idp", "aud": ["hr", "app"], "exp": 100, "iat": 10}, 104, "idp", "app", 5)', []),
      ('claim_problems({"iss": "idp", "aud": "app", "exp": 100, "iat": 10}, 106, "idp", "app", 5)', ['expired']),
      ('claim_problems({"iss": "idp", "aud": "app", "exp": 900, "iat": 70}, 50, "idp", "app", 5)', ['not yet valid'])],
         '''
def claim_problems(claims, now, issuer, audience, skew):
    problems = []
    if claims["iss"] != issuer:
        problems.append("wrong issuer")
    aud = claims["aud"]
    if audience not in (aud if isinstance(aud, list) else [aud]):
        problems.append("wrong audience")
    if now > claims["exp"] + skew:
        problems.append("expired")
    if claims["iat"] > now + skew:
        problems.append("not yet valid")
    return problems
''', 'Turn a string aud into a one item list, then use in.', '<p>These four checks, plus the signature, are the minimum every token validator must make.</p>')

K.must('SSO checks', 'Check signature, issuer, audience, time and the request match on every OIDC token or SAML assertion.')
K.must('Deny by default', 'Map customer owned groups to roles in a reviewed file. No mapped group means no access.')
K.must('Leavers', 'JIT creates users, SCIM removes them. On deactivation end sessions and revoke tokens and keys.')
K.must('Service identity', 'Workload identity or client credentials with a certificate, least privilege, never a person\u2019s account.')
K.must('Keys and agents', 'Load keys from metadata or JWKS for rollover, and use token exchange so agents act with the user\u2019s rights.')

T = K.topic(
    slug='fd-identity', topic='fd-identity', step=(1, 'Networks, identity and reviews', 'fd-e1', 'Get through the network, the identity provider, the security review and the privacy rules.', 'Intermediate'),
    title='SSO, provisioning and service accounts', short='SSO and identity', badge='4.2', minutes=55,
    lead='The field part of identity: plug into the customer\u2019s Okta or Entra ID with OIDC or SAML, map groups to roles, provision and remove users with SCIM, run services and agents with the right identity, and survive key rollover.',
    desc='SSO, OIDC, SAML, Okta, Entra ID, group to role mapping, SCIM, JIT provisioning, service account, workload identity, client credentials, on-behalf-of, token exchange, RFC 8693, certificate rollover, home realm discovery',
    summary='Plug into the customer\u2019s identity provider, map groups to roles, remove leavers with SCIM and give services and agents the right identity.',
    keywords=['SSO', 'SCIM', 'group mapping', 'workload identity', 'on-behalf-of'],
    recap='<p>Trust the customer\u2019s IdP only after checking every token, deny by default, remove leavers automatically, and never run a service as a person.</p>',
    added='2026-12-19')
