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
{talk('Big companies do not want a new password for every app. They keep one front desk for identity, called the identity provider or IdP, such as Okta or Microsoft Entra ID. Staff sign in there once, and every app trusts the front desk\u2019s signed note that says who the person is. This is single sign on, SSO. Your job as an FDE is not to build a front desk. It is to plug your app into theirs, read the note correctly, and check it carefully, because a forged or misread note lets the wrong person in.')}
{see('zero-trust', 'zt-oidc', 'OpenID Connect in depth', 'The full protocol: discovery, ID tokens, claims and the code flow with PKCE.')}
{see('zero-trust', 'zt-saml', 'SAML in depth', 'Assertions, bindings, metadata and XML signatures, taught from the ground up.')}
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
{viz('fdidsso')}
{table(['Login type', 'How it starts', 'What to watch'], [
    ['SP-initiated', 'The user opens your app, which sends them to the IdP', 'Match the response to the request you sent (state or InResponseTo)'],
    ['IdP-initiated', 'The user clicks your tile in the IdP portal', 'No request to match, so record each assertion ID and refuse it a second time'],
    ['OIDC from a tile', 'The tile opens your login URL, which starts a normal code flow', 'Safer than an unsolicited SAML post, prefer it when the IdP allows']])}
{tmpl('SSO onboarding request', SSO_TMPL)}
''', kw=['SSO', 'identity provider', 'Okta', 'Entra ID', 'OIDC', 'SAML', 'SP-initiated', 'IdP-initiated'])

K.lesson('roles', 'Groups to roles, deny by default', f'''
{talk('The IdP tells you which groups a person is in, like the coloured badges on a lanyard. Your app turns badges into rights: a blue badge may read claims, a green badge may approve them. The customer owns who wears which badge. You own the rule that turns badges into rights, and that rule must say no to anyone without a matching badge. If you give everyone a basic role just because they signed in, the whole bank can see claims data the first morning.')}
{run('rolemap')}
{cfg('role-mapping.yaml', ROLE_YAML, {4: 'No matching group means no access. Never fall back to a default role.', 11: 'Admin rights need a named owner and a regular review.', 13: 'Break glass accounts exist for the day SSO is down, and they are watched closely.'}, 'yaml')}
{ts('role_map.ts', ROLEMAP_TS, {2: 'Only groups made for this app map to roles. Staff-All maps to nothing.', 10: 'A Set keeps each role once even if two groups give the same role.', 14: 'An empty list means the sign in is refused.', 15: 'Admin together with other roles is a separation of duties question for the owner.'})}
{field('group claims', [
    ['The groups claim holds long IDs, not names', 'Entra ID sends group object IDs by default. Map by ID, or ask for names of synced groups, and write both in the mapping file'],
    ['People in many groups get a link instead of a list', 'Entra ID sends an overage claim when the list is too long. Ask the IdP to send only groups assigned to the app'],
    ['A manager wants all staff to see the app', 'Ask for a reader group anyway. A group can be emptied in one click, a default role cannot'],
    ['Group names change after a reorganisation', 'Map stable IDs, and add a test that fails when a mapped group disappears']])}
{see('zero-trust', 'zt-iga', 'Identity governance', 'Access reviews, joiners, movers and leavers, and separation of duties, in full.')}
''', kw=['group to role mapping', 'deny by default', 'groups claim', 'least privilege', 'break glass', 'overage'])

K.lesson('scim', 'Provisioning: JIT, SCIM and the day someone leaves', f'''
{talk('An app needs to know its users before they do anything, so it can show their name and keep their settings. There are two ways to learn about them. Just in time, JIT, creates the account the first time a person signs in. SCIM lets the IdP tell your app about people in advance, and, much more important, tells it the moment someone leaves. With JIT alone, nobody tells your app that a person left the bank. Their account stays, their API tokens keep working, and the customer\u2019s auditor finds it a year later.')}
{versus('Two ways to provision', ['', 'Just in time (JIT)', 'SCIM 2.0'], [
    ['When the account appears', 'At first sign in', 'When the IdP assigns the person, before they sign in'],
    ['What happens when someone leaves', 'Nothing, unless you build a clean up job', 'The IdP sends a PATCH that sets active to false, or a DELETE'],
    ['Group changes', 'Seen only at the next sign in', 'Pushed as they happen'],
    ['Effort for you', 'Low', 'Build and secure a /Users and /Groups endpoint'],
    ['What auditors think', 'Asks how leavers are removed', 'The answer they want']],
    'Start with JIT for a pilot if you must, but write SCIM into the production plan and the acceptance tests.')}
{run('scimusers')}
{cfg('What the IdP sends when someone leaves', SCIM_JSON, {2: 'The SCIM PATCH message schema from RFC 7644.', 4: 'Deactivate rather than delete, so records and audit trails keep their owner.'}, 'json')}
{steps('What your app must do on deactivation', [
    'Mark the user inactive and refuse new sign ins.',
    'End every open session and revoke refresh tokens and personal API keys.',
    'Hand their scheduled jobs and shared items to a named owner.',
    'Keep the record for audit, as the retention rules say.',
    'Log the event so the customer can prove the leaver lost access.'])}
{viz('fdidgroups')}
{note('A SCIM endpoint is an admin API that can create users. Protect it with its own long random token or OAuth client, accept calls only from the IdP\u2019s published addresses where possible, and rate limit it.', 'warn')}
''', kw=['JIT provisioning', 'SCIM', 'deprovisioning', 'leaver', 'PATCH active false', 'session revocation'])

K.lesson('service', 'Service accounts, workload identity and break glass', f'''
{talk('Not every caller is a person. A nightly job that reads claims, or your service calling the customer\u2019s API, also needs an identity. The old way was a shared user account with a password in a config file, which nobody owns and nobody rotates. The better way is a service identity made for one job, with only the rights it needs, and where the cloud allows it, a workload identity that proves itself with a short lived token instead of a stored secret.')}
{see('zero-trust', 'zt-workload', 'Workload identity', 'SPIFFE, cloud workload identity and federation, in full.')}
{see('zero-trust', 'zt-grants', 'OAuth grant types', 'Client credentials and every other grant, explained in the Zero Trust subject.')}
{table(['Option', 'How it proves who it is', 'Use it when'], [
    ['Workload identity (AWS IAM roles, Azure managed identity, GCP service accounts, Kubernetes federation)', 'A short lived token from the platform, nothing stored', 'Your code runs in their cloud. First choice'],
    ['OAuth client credentials', 'Client ID plus a secret or, better, a signed assertion from a certificate', 'Service to service calls across companies'],
    ['Service account with a password', 'A stored password', 'Only when nothing else exists, with rotation and an owner'],
    ['A person\u2019s own account', 'Their password and MFA', 'Never for a service']])}
{field('service identities', [
    ['The nightly job fails every morning since Monday', 'A conditional access or MFA policy now covers the service account. Ask for a workload identity or an exclusion with a reason, never a person\u2019s login'],
    ['The client secret expires in production', 'Secrets have end dates. Put the expiry in the runbook and a calendar, rotate with two secrets overlapping, or use a certificate or workload identity'],
    ['The service account has Global Admin', 'Ask for the smallest scope, for example read on one API, and record who approved it'],
    ['SSO is down and nobody can sign in', 'Use the break glass account: sealed, two person access, every use alerts security, password changed after use']])}
{run('tokcheck')}
{note('Keep client secrets and certificates in the customer\u2019s secrets manager, never in a repository, a container image, a prompt or a log line. The security review chapter covers secret handling in depth.', 'warn')}
''', kw=['service account', 'workload identity', 'client credentials', 'conditional access', 'secret rotation', 'break glass'])

K.lesson('obo', 'Acting for a user: token exchange and on-behalf-of', f'''
{talk('Picture an assistant that fetches a document from the customer\u2019s file store for Priya. If the assistant uses its own master key, it can read every file, including ones Priya may not see. The safer way is for the assistant to carry a note that says: I am the claims assistant, acting for Priya. The file store then checks Priya\u2019s own rights. That note is made by a token exchange, and Microsoft calls its version the on-behalf-of flow. For AI agents that call tools for a user, this is how you keep each answer inside that user\u2019s permissions.')}
{versus('Two ways for a backend to call another API', ['', 'Its own identity (client credentials)', 'For the user (token exchange, on-behalf-of)'], [
    ['Whose rights are checked', 'The service\u2019s, the same for every user', 'The signed in user\u2019s'],
    ['Risk', 'The service sees everything any user could', 'Each call is limited to what that user may see'],
    ['Audit log shows', 'claims-assistant read the file', 'claims-assistant read the file for priya'],
    ['Standard', 'OAuth 2.0 client credentials', 'RFC 8693 token exchange, Entra on-behalf-of'],
    ['Use it for', 'Batch jobs with no user', 'Agents and assistants answering one person']],
    'When an assistant answers a person, the downstream call should carry that person.')}
{cfg('The on-behalf-of request in Microsoft Entra ID', OBO_HTTP, {5: 'The grant type Entra uses for on-behalf-of.', 8: 'The API proves its own identity with a signed assertion from its certificate, not a shared secret.', 9: 'The user\u2019s access token that the API received. It must have been issued for this API.', 11: 'This marks the request as on-behalf-of.'}, 'http')}
{deep('RFC 8693 in one paragraph', '<p>OAuth 2.0 Token Exchange, published as RFC 8693 in January 2020, defines a request with the grant type <code>urn:ietf:params:oauth:grant-type:token-exchange</code>. The caller sends a <code>subject_token</code> (the user\u2019s token) and can send an <code>actor_token</code> (its own). The new token may carry an <code>act</code> claim that names the actor, so the receiving API and the audit log can tell the user and the agent apart. Okta, Keycloak and others support it. Microsoft\u2019s on-behalf-of flow is an older, similar design.</p>')}
{see('zero-trust', 'zt-agents', 'Identity for AI agents', 'Delegation, scopes and consent for agents, from the Zero Trust subject.')}
''', kw=['on-behalf-of', 'token exchange', 'RFC 8693', 'delegation', 'act claim', 'agents'])

K.lesson('keys', 'Signing keys, certificate rollover and the checks you must make', f'''
{talk('Every SSO note is trusted because of a signature, made with a secret key that only the IdP holds. Two things go wrong in the field. First, keys change. The IdP rolls to a new key or a new SAML certificate, and an app that saved the old one by hand stops letting anyone in. Second, apps check too little. If an app accepts any well formed note without checking who signed it and who it was for, a forged or misdirected note gets in. In 2023 a stolen Microsoft signing key let attackers forge tokens for government mailboxes.')}
{story('A stolen signing key and forged tokens', 'summer 2023, report April 2024', '<p>A China based group Microsoft calls Storm-0558 obtained a Microsoft consumer account signing key and used it to forge tokens that Exchange Online accepted for enterprise mailboxes, including US government accounts. The Cyber Safety Review Board found the intrusion preventable and described a cascade of security failures. For an FDE the lessons are about custody and checks: keep signing keys in protected hardware, rotate them, and make every token validator check the issuer and which keys may sign for it.</p>', 'https://www.cisa.gov/sites/default/files/2024-04/CSRB_Review_of_the_Summer_2023_MEO_Intrusion_Final_508c.pdf')}
{table(['Check', 'OIDC claim', 'SAML element', 'What a miss allows'], [
    ['Signature with a key the IdP published', 'header kid, keys from JWKS', 'Signature, cert from metadata', 'Anyone can write a token'],
    ['Issuer is the customer\u2019s IdP', 'iss', 'Issuer', 'Another tenant\u2019s tokens get in'],
    ['Audience is your app', 'aud', 'Audience', 'A token for another app works in yours'],
    ['Time window, small clock skew', 'exp, iat, nbf', 'NotBefore, NotOnOrAfter', 'Old stolen tokens work forever'],
    ['Matches the request you sent', 'nonce, state', 'InResponseTo', 'A replayed response signs someone in']])}
{steps('Surviving a signing certificate rollover', [
    'Load keys from the IdP\u2019s metadata or JWKS URL on a schedule, instead of pasting a certificate by hand.',
    'When the IdP offers it, add the new SAML certificate while the old one is still active, so both are trusted for a while.',
    'Put the certificate expiry date in the runbook and in a shared calendar with a reminder weeks ahead.',
    'Test sign in with the new certificate in staging before the switch date.',
    'Keep the break glass account ready in case the switch locks everyone out.'])}
{note('Use a maintained library for token and SAML validation. Do not parse XML signatures or JWTs by hand in production. The token program in this chapter is for learning the checks, not for production use.', 'warn')}
''', kw=['signing key', 'JWKS', 'kid', 'certificate rollover', 'token validation', 'Storm-0558', 'clock skew'])

K.lesson('realm', 'Many tenants and many IdPs', f'''
{talk('A platform sold to many companies meets many front desks. One customer uses Okta, another Entra ID, and a third has both because it bought another company. When a person types their email on your sign in page, the app must send them to the right front desk. That step is called home realm discovery. Usually the domain after the @ sign decides it. Get it wrong and people from one company see another company\u2019s sign in page, or worse, land in the wrong tenant.')}
{table(['Situation', 'What to build'], [
    ['One customer, one IdP', 'A single SSO connection, no discovery needed'],
    ['Many customers, one IdP each', 'Map each verified email domain to its tenant and IdP connection'],
    ['One customer with two IdPs after a merger', 'Map each domain to its own connection inside the same tenant'],
    ['Contractors with outside emails', 'Ask the customer to invite them as guests in their own IdP, so leavers are handled there'],
    ['An email domain claimed by two tenants', 'Refuse it. Domains are verified once, by DNS record, before they route sign ins']])}
{field('identity in a multi tenant deployment', [
    ['A user signs in through tenant A\u2019s IdP and the token says tenant B', 'Bind each IdP connection to one tenant and refuse tokens whose issuer belongs to another'],
    ['Conditional access blocks the app on unmanaged laptops', 'That is the customer\u2019s policy working. Tell users to use a managed device'],
    ['MFA prompts every hour annoy users', 'Session length is the customer\u2019s choice in their IdP. Show them the setting, do not work around it'],
    ['A merger brings a second directory', 'Add a second connection and map both to the same roles file']])}
{ladder(
    '<p>The IdP signs people in, and your app trusts its signed note after checking it.</p>',
    '<p>Configure OIDC or SAML with the customer, map groups to roles, deny by default, and add SCIM for leavers.</p>',
    '<p>Use workload identities, token exchange for agents, automatic key rollover and strict token checks.</p>',
    '<p>Run identity for many tenants: verified domains, home realm discovery, per tenant issuers and audit evidence for every reviewer.</p>')}
{grow('Explain SSO with the front desk story.', 'Onboard one customer IdP with SCIM and a role mapping file.', 'Design identity for a multi tenant agent platform that acts for users.')}
{lab('Connect a real IdP locally', 'Follow the Keycloak lab in the Zero Trust subject. Create a realm, two groups and a user, connect a small app with OIDC, then print the ID token claims and run the token checks from this chapter on them. Remove the user from the group and sign in again to see the role disappear.')}
{see('zero-trust', 'zt-lab', 'Zero Trust lab setup', 'Run Keycloak and a sample app on your own machine.')}
''', kw=['home realm discovery', 'multi tenant', 'multiple IdPs', 'verified domain', 'conditional access', 'guest users'])

K.lesson('recap', 'Chapter summary', f'''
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
