# OAuth 4.1: securing OAuth deployments. Checked against RFC 9700 (Security BCP, Jan 2025), Microsoft Security Response
# Center on Midnight Blizzard (25 Jan 2024: password spray on a legacy non-production test tenant account without MFA,
# a legacy test OAuth app with elevated access, new OAuth apps granted the full_access_as_app role in Exchange Online),
# Microsoft Learn guidance on consent phishing, admin consent workflow and publisher verification, RFC 9728 (OAuth
# protected resource metadata, Apr 2025) and the Model Context Protocol authorization spec (2025-11-25). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, detect, controls

chapter('zt-oauthsec')
K = Kit()

K.code('inventory', r'''
# Review connected OAuth apps: flag the ones that deserve a closer look
apps = [
    {"name": "Calendar Sync", "verified": True, "scopes": ["Calendars.Read"], "users": 340, "last_used_days": 2},
    {"name": "PDF Helper Pro", "verified": False, "scopes": ["Mail.ReadWrite", "Files.ReadWrite.All"], "users": 3, "last_used_days": 1},
    {"name": "Old Survey Tool", "verified": True, "scopes": ["User.Read"], "users": 12, "last_used_days": 400},
]
HIGH = {"Mail.ReadWrite", "Files.ReadWrite.All", "Directory.ReadWrite.All", "full_access_as_app"}

for a in apps:
    flags = []
    if not a["verified"]:
        flags.append("unverified publisher")
    if HIGH & set(a["scopes"]):
        flags.append("high risk scopes")
    if a["last_used_days"] > 90:
        flags.append("unused, remove")
    print(f"{a['name']:15}", "OK" if not flags else "REVIEW: " + ", ".join(flags))
''')

K.lesson('consent', 'Consent phishing: the app that asks politely', f'''
{talk('Not every attack steals a password. In consent phishing, criminals register a real OAuth app with a friendly name such as PDF Helper, then send a link. The victim signs in on the genuine Microsoft or Google page, sees a consent screen asking to read and write mail, and clicks Accept. The criminal’s app now has a token for the mailbox, and MFA or a passkey did not stop it, because the victim truly approved. The animation shows a consent screen and what an admin policy can do.')}
{viz('ztconsent')}
{controls([
    ['Admin consent workflow', 'Users cannot grant high risk scopes themselves. They request, an admin reviews', 'Identity provider consent settings'],
    ['Only verified publishers', 'Allow user consent only for apps from verified publishers and low risk scopes', 'Consent policy'],
    ['App governance', 'Alert on new apps with mail or file write scopes, or sudden data access', 'Cloud app security tools'],
    ['Regular review', 'Remove unused apps, owners must re confirm each year', 'Access review process']])}
{run('inventory')}
''', kw=['consent phishing', 'illicit consent grant', 'OAuth app', 'admin consent workflow', 'publisher verification', 'app governance'])

K.lesson('midnight', 'Midnight Blizzard and the forgotten test app', f'''
{talk('In January 2024, Microsoft said a Russian state group it calls Midnight Blizzard got into some of its corporate email. The group guessed the password of an old test account in a non production tenant that had no MFA. That tenant held a legacy test OAuth app with high access to Microsoft’s corporate environment. The group used it to create new OAuth apps and gave one of them the full_access_as_app role for Exchange Online, which let it read mailboxes, including those of senior leaders. Every step used normal OAuth features. The lesson is that apps and test tenants are identities too.')}
{case('Midnight Blizzard at Microsoft', 'Disclosed 25 January 2024', 'Password spray on a test account without MFA, then a legacy OAuth app with high privileges, then new apps with full mailbox access.', 'MFA on every account including test ones, an inventory of all OAuth apps and their permissions, alerts on new app role grants, and removing unused apps.')}
{detect([
    ['New OAuth app with application permissions to mail or files', 'Directory audit logs', 'Confirm the owner, remove if unknown'],
    ['Role grant such as full_access_as_app', 'Exchange and Entra audit logs', 'Treat as a high severity alert'],
    ['Credentials added to a service principal', 'Entra audit logs', 'Check who added them and why'],
    ['App reading many mailboxes', 'Mail access logs, app governance', 'Revoke tokens, disable the app, investigate']])}
''', kw=['Midnight Blizzard', 'APT29', 'full_access_as_app', 'test tenant', 'service principal', 'application permissions', 'password spray'])

K.lesson('server', 'Hardening the authorization server and APIs', f'''
{talk('Most OAuth problems come from a few settings. Register exact redirect URIs. Require PKCE for every client. Turn off the implicit and password grants. Keep access tokens short and bind them with DPoP or mTLS for sensitive APIs. Rotate refresh tokens. Make every API check issuer, audience, expiry and scope. Publish metadata so clients do not guess endpoints, using RFC 8414 for the authorization server and RFC 9728 for protected resources. The program scores a configuration against these rules.')}
{poly('audit', 'Score an OAuth configuration', py=r"""
RULES = [
    ("pkce_required", True, "PKCE required for all clients"),
    ("implicit_enabled", False, "Implicit grant disabled"),
    ("password_grant_enabled", False, "Password grant disabled"),
    ("exact_redirects", True, "Exact redirect URI matching"),
    ("refresh_rotation", True, "Refresh token rotation"),
]

def audit(cfg):
    passed = 0
    for key, want, text in RULES:
        ok = cfg.get(key) == want
        passed += ok
        print(("PASS " if ok else "FAIL ") + text)
    return passed

cfg = {"pkce_required": True, "implicit_enabled": True, "password_grant_enabled": False, "exact_redirects": False, "refresh_rotation": True}
print("score:", audit(cfg), "of", len(RULES))
""", js=r"""
const RULES = [
  ["pkce_required", true, "PKCE required for all clients"],
  ["implicit_enabled", false, "Implicit grant disabled"],
  ["password_grant_enabled", false, "Password grant disabled"],
  ["exact_redirects", true, "Exact redirect URI matching"],
  ["refresh_rotation", true, "Refresh token rotation"],
];

function audit(cfg) {
  let passed = 0;
  for (const [key, want, text] of RULES) {
    const ok = cfg[key] === want;
    if (ok) passed += 1;
    console.log((ok ? "PASS " : "FAIL ") + text);
  }
  return passed;
}

const cfg = { pkce_required: true, implicit_enabled: true, password_grant_enabled: false, exact_redirects: false, refresh_rotation: true };
console.log("score:", audit(cfg), "of", RULES.length);
""", ts=r"""
type Rule = [string, boolean, string];
const RULES: Rule[] = [
  ["pkce_required", true, "PKCE required for all clients"],
  ["implicit_enabled", false, "Implicit grant disabled"],
  ["password_grant_enabled", false, "Password grant disabled"],
  ["exact_redirects", true, "Exact redirect URI matching"],
  ["refresh_rotation", true, "Refresh token rotation"],
];

function audit(cfg: Record<string, boolean>): number {
  let passed = 0;
  for (const [key, want, text] of RULES) {
    const ok = cfg[key] === want;
    if (ok) passed += 1;
    console.log((ok ? "PASS " : "FAIL ") + text);
  }
  return passed;
}

const cfg: Record<string, boolean> = { pkce_required: true, implicit_enabled: true, password_grant_enabled: false, exact_redirects: false, refresh_rotation: true };
console.log("score:", audit(cfg), "of", RULES.length);
""")}
''', kw=['authorization server hardening', 'RFC 8414', 'RFC 9728', 'metadata', 'configuration audit', 'PKCE required', 'disable implicit'])

K.lesson('agents', 'OAuth for AI tools and agents', f'''
{talk('AI assistants now call tools and data on people’s behalf, and they need the same care. The Model Context Protocol, which many AI apps use to reach tools, has an authorization spec, version 2025-11-25, built on OAuth 2.1. It asks MCP servers to publish protected resource metadata under RFC 9728, asks clients to use PKCE with S256 and the resource parameter from RFC 8707, so each token is for one server, and forbids passing a user’s token straight through to other services. You will meet agents again in the architecture section.')}
{table(['MCP authorization rule', 'Why'], [
    ['OAuth 2.1 with PKCE S256', 'Safe code flow for every client'],
    ['RFC 9728 protected resource metadata', 'Clients find the right authorization server'],
    ['resource parameter (RFC 8707)', 'Each token is bound to one MCP server'],
    ['No token passthrough', 'A server must not forward the user’s token to other APIs'],
    ['Client ID Metadata Documents', 'Clients describe themselves at an https URL instead of pre registering']])}
{ladder(
    '<p>A real app can still ask for too much. Read the consent screen.</p>',
    '<p>Consent policies, verified publishers, app reviews.</p>',
    '<p>Server hardening rules, detections for app abuse.</p>',
    '<p>Protected resource metadata, OAuth for AI agents, app governance at scale.</p>')}
{grow('Explain consent phishing.', 'Audit an OAuth configuration.', 'Run OAuth app governance for a company.')}
''', kw=['MCP', 'Model Context Protocol', 'AI agents', 'OAuth 2.1', 'RFC 9728', 'RFC 8707', 'token passthrough', 'Client ID Metadata Documents'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Consent phishing</b>: a real app, a real sign in, a bad approval. Use admin consent and verified publishers.',
    '<b>Midnight Blizzard</b> (Jan 2024): test account without MFA, legacy OAuth app, full_access_as_app.',
    '<b>Server rules</b>: PKCE, no implicit or password grant, exact redirects, rotation, metadata (RFC 8414, RFC 9728).',
    '<b>AI agents</b>: MCP authorization 2025-11-25 uses OAuth 2.1, RFC 9728, RFC 8707, no token passthrough.'],
    'OAuth 4.2: SAML, the older single sign on standard.')}
{files('Two tasks: flag risky apps and audit a configuration.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In consent phishing, the victim', ['Types a password on a fake page', 'Approves a real but malicious app on the real sign in page', 'Loses their phone', 'Clicks an ad'], 1, 'Consent.', 'MFA does not stop a real approval.')
K.quiz('e', 'Which scope is most worrying on a consent screen?', ['User.Read', 'Mail.ReadWrite', 'openid', 'profile'], 1, 'Write access to mail.', 'High risk scopes need admin review.')
K.quiz('e', 'Why remove unused OAuth apps?', ['Save disk', 'Each one is a door that can be abused', 'They are slow', 'Licensing'], 1, 'Attack surface.', 'Midnight Blizzard used a legacy app.')
K.quiz('m', 'The admin consent workflow', ['Lets anyone approve anything', 'Sends high risk app requests to an admin to review', 'Blocks all apps', 'Deletes apps'], 1, 'Review.', 'Users request, admins decide.')
K.quiz('m', 'Midnight Blizzard first got in through', ['A zero day', 'A password spray on a test account without MFA', 'A USB stick', 'A phone call'], 1, 'Weak test account.', 'Then OAuth apps did the rest.')
K.quiz('m', 'full_access_as_app in Exchange Online lets an app', ['Read one mailbox', 'Access mailboxes across the organisation', 'Send SMS', 'Nothing'], 1, 'Application permission.', 'Watch for this grant.')
K.quiz('m', 'RFC 9728 is', ['JWT', 'OAuth protected resource metadata', 'PKCE', 'SAML'], 1, 'Resource metadata.', 'Published April 2025.')
K.quiz('h', 'The MCP authorization spec forbids', ['PKCE', 'Token passthrough to other services', 'Metadata', 'HTTPS'], 1, 'No forwarding.', 'Each hop gets its own token.')
K.quiz('h', 'Which detection fits app abuse best?', ['CPU alerts', 'New application permission grants to mail or files', 'Disk space', 'Printer logs'], 1, 'Audit logs.', 'Directory audit logs record grants.')
K.quiz('h', 'Publisher verification tells users', ['The app is safe', 'The app’s publisher is a verified organisation', 'The app is free', 'Nothing'], 1, 'Who made it.', 'Verified does not mean harmless, so scopes still matter.')
K.quiz('x', 'Interview: design OAuth app governance for 10000 staff.', ['Block every app', 'User consent only for verified publishers and low risk scopes, admin workflow for the rest, an owner per app, yearly reviews, alerts on risky grants, quick revoke runbook', 'Allow all', 'Ask staff to be careful'], 1, 'Policy plus monitoring.', 'Apps are identities too.')

K.calc('e', 'An audit passes 3 of 5 rules. What percent?', '60', 'Divide.', ['3 / 5 = 0.6.', '&times; 100.', eq('60 percent')], check=60)
K.calc('e', 'A company has 180 OAuth apps. 45 are unused. How many remain after removal?', '135', 'Subtract.', ['180 - 45.', 'Apps.', eq('135')], check=135)
K.calc('m', '12 percent of 250 apps have high risk scopes. How many apps?', '30', 'Percent.', ['250 &times; 0.12.', 'Apps.', eq('30 apps')], check=30)
K.calc('m', 'Reviews happen every 6 months for 40 apps per review. How many app reviews in 3 years?', '240', 'Count reviews.', ['3 years = 6 reviews.', '6 &times; 40.', eq('240')], check=240)
K.calc('h', 'An app requests 5 scopes, 2 of them high risk. The policy needs admin consent if any is high risk. 1 for needs admin, 0 otherwise.', '1', 'Any high risk.', ['2 high risk scopes.', 'Any means admin.', eq('1')], check=1)
K.calc('h', 'Removing unused apps cut the 220 app grants by 30 percent and high risk grants from 40 to 22. By what percent did high risk grants fall?', '45', '18 / 40.', ['40 - 22 = 18.', '18 / 40 = 0.45.', eq('45 percent')], check=45)

K.assign('flag', 'e', 'Flag a risky app',
         '<p>Write <code>flag(app, high)</code>. app has "verified" (bool), "scopes" (list) and "days" (since last use). Return a list in this order of the reasons that apply: "unverified", "high_scope" (any scope in the set high), "unused" (days over 90).</p>',
         '''
def flag(app, high):
    # your code here
    pass
''', [('flag({"verified": True, "scopes": ["User.Read"], "days": 3}, {"Mail.ReadWrite"})', []), ('flag({"verified": False, "scopes": ["Mail.ReadWrite"], "days": 120}, {"Mail.ReadWrite"})', ['unverified', 'high_scope', 'unused']), ('flag({"verified": True, "scopes": [], "days": 91}, set())', ['unused'])],
         '''
def flag(app, high):
    out = []
    if not app["verified"]:
        out.append("unverified")
    if high & set(app["scopes"]):
        out.append("high_scope")
    if app["days"] > 90:
        out.append("unused")
    return out
''', 'Three if statements.', '<p>This is the core of an OAuth app review.</p>')
K.assign('consent', 'm', 'Who may consent?',
         '<p>Write <code>who(verified, scopes, low)</code>. Return "user" if the publisher is verified and every scope is in the set low. Otherwise return "admin".</p>',
         '''
def who(verified, scopes, low):
    # your code here
    pass
''', [('who(True, ["User.Read"], {"User.Read", "openid"})', 'user'), ('who(False, ["User.Read"], {"User.Read"})', 'admin'), ('who(True, ["User.Read", "Mail.Read"], {"User.Read"})', 'admin'), ('who(True, [], {"User.Read"})', 'user')],
         '''
def who(verified, scopes, low):
    if verified and all(s in low for s in scopes):
        return "user"
    return "admin"
''', 'all() helps.', '<p>Entra ID offers a built in setting much like this rule.</p>')

K.must('Consent phishing', 'A real app on the real sign in page asks for too much. MFA and passkeys do not stop a genuine approval. Use admin consent workflow and verified publishers.')
K.must('Midnight Blizzard', 'Microsoft, disclosed 25 Jan 2024: password spray on a test account without MFA, legacy OAuth app, new apps with full_access_as_app.')
K.must('Server hardening', 'PKCE for all, no implicit or password grant, exact redirects, refresh rotation, short and bound tokens, metadata RFC 8414 and RFC 9728.')
K.must('Detection', 'Alert on new application permissions, service principal credentials, apps reading many mailboxes.')
K.must('AI agents', 'MCP authorization (2025-11-25): OAuth 2.1, PKCE S256, RFC 9728 metadata, RFC 8707 resource parameter, no token passthrough.')

T = K.topic(
    slug='zt-oauthsec', topic='zt-oauthsec', step=(4, 'Securing federation', 'zt-o4', 'Keeping OAuth deployments safe, and the older SAML standard.', 'OAuth 2.0 and OpenID Connect'),
    title='Securing OAuth: consent phishing, app governance and server hardening', short='Securing OAuth', badge='4.1', minutes=45,
    lead='How consent phishing and abused OAuth apps get around MFA (Midnight Blizzard, 2024), the controls and detections that stop them, the settings every authorization server needs, and OAuth for AI agents.',
    desc='consent phishing, illicit consent grant, admin consent workflow, publisher verification, app governance, Midnight Blizzard, full_access_as_app, service principal, RFC 9700, RFC 8414, RFC 9728, MCP authorization',
    summary='Consent phishing, app governance, OAuth hardening and agents.',
    keywords=['consent phishing', 'app governance', 'Midnight Blizzard', 'hardening', 'MCP'],
    recap='<p>Apps are identities too. Review what they ask for, watch what they do, and remove what nobody uses.</p>',
    added='2026-12-07')
