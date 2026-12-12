# Cloud IAM 3.1: workload identity. Checked against the SPIFFE specification and SPIRE (CNCF graduated projects, SPIFFE
# ID spiffe://trust-domain/path, X.509 and JWT SVIDs), GitHub Docs on OpenID Connect in GitHub Actions (token issuer
# https://token.actions.githubusercontent.com, sub claim such as repo:OWNER/REPO:ref:refs/heads/main), AWS
# AssumeRoleWithWebIdentity and IAM Roles Anywhere, Google Cloud Workload Identity Federation, Microsoft Entra workload
# identity federation (federated identity credentials), the IETF transaction tokens draft, and reports on the
# tj-actions/changed-files compromise (March 2025, CVE-2025-30066, used by over 23,000 repositories, CI secrets printed
# into workflow logs). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, setup

chapter('zt-workload')
K = Kit()

K.code('spiffe', r'''
# A SPIFFE ID names a workload. A service only talks to callers whose ID it expects
from urllib.parse import urlparse

ALLOWED_CALLERS = {"spiffe://school.example/ns/prod/sa/grades-api"}

def check(spiffe_id):
    u = urlparse(spiffe_id)
    if u.scheme != "spiffe":
        return "reject: not a SPIFFE ID"
    if u.netloc != "school.example":
        return "reject: other trust domain " + u.netloc
    return "accept" if spiffe_id in ALLOWED_CALLERS else "reject: not on the allow list"

for caller in ["spiffe://school.example/ns/prod/sa/grades-api",
               "spiffe://school.example/ns/dev/sa/grades-api",
               "spiffe://other.example/ns/prod/sa/grades-api"]:
    print(caller.split("//")[1], "->", check(caller))
''')

K.lesson('why', 'Machines need identities too', f'''
{talk('Programs talk to programs all day: a web app reads a database, a build pipeline deploys to the cloud, a nightly job sends invoices. Each of them needs to prove who it is. The old way was a secret, such as an API key or a password, pasted into a config file or a CI variable. Secrets leak through logs, repositories, laptops and backups, and they rarely expire. In March 2025, the popular GitHub Action tj-actions/changed-files, used by over 23,000 repositories, was tampered with so that it printed CI secrets into workflow logs. Every stored secret in those pipelines became a risk. Workload identity replaces stored secrets with short lived credentials that the platform proves on the workload’s behalf.')}
{case('tj-actions/changed-files', 'March 2025 (CVE-2025-30066)', 'A compromised GitHub Action printed CI secrets into build logs, which are public for public repositories.', 'Pin actions to a full commit SHA, use OIDC federation instead of stored cloud keys, and rotate any secret that might have been printed.')}
{scene('the school bus pass', '<p>A pupil does not carry a key to the bus depot. The school vouches for them each morning with a pass that only works that day, on that route. Workload identity is the school vouching: the platform says this is the grades service, and the cloud hands out a pass that expires in an hour.</p>')}
''', kw=['workload identity', 'non human identity', 'machine identity', 'secrets sprawl', 'API key', 'tj-actions', 'CVE-2025-30066', 'CI secrets'])

K.lesson('fed', 'Federation: trading a platform token for cloud credentials', f'''
{talk('Workload identity federation lets code that runs somewhere else, such as GitHub Actions, Kubernetes or another cloud, get cloud credentials without any stored key. The platform gives the job a signed OIDC token that says exactly what it is, for example repo school/grades on branch main. The cloud’s security token service checks the token’s issuer, audience and subject against a trust policy, and returns credentials that last minutes. AWS calls this AssumeRoleWithWebIdentity, Google Cloud calls it Workload Identity Federation, and Microsoft Entra uses federated identity credentials. The animation shows why the subject condition must be exact.')}
{viz('ztwif')}
{poly('trust', 'Check a GitHub Actions OIDC token against a trust condition', py=r"""
import re

def to_regex(pattern):
    return "^" + re.escape(pattern).replace(r"\*", ".*") + "$"

def trusted(claims, cond):
    if claims["iss"] != "https://token.actions.githubusercontent.com":
        return "reject: issuer"
    if claims["aud"] != cond["aud"]:
        return "reject: audience"
    if not re.match(to_regex(cond["sub"]), claims["sub"]):
        return "reject: subject " + claims["sub"]
    return "issue 1 hour credentials"

cond = {"aud": "sts.amazonaws.com", "sub": "repo:school/grades:ref:refs/heads/main"}
base = {"iss": "https://token.actions.githubusercontent.com", "aud": "sts.amazonaws.com"}
for sub in ["repo:school/grades:ref:refs/heads/main", "repo:school/grades:ref:refs/heads/test", "repo:evil/grades:ref:refs/heads/main"]:
    print(sub, "->", trusted({**base, "sub": sub}, cond))
print("wildcard repo:*:", trusted({**base, "sub": "repo:evil/x:ref:refs/heads/main"}, {**cond, "sub": "repo:*"}))
""", js=r"""
function toRegex(pattern) {
  return new RegExp("^" + pattern.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$");
}

function trusted(claims, cond) {
  if (claims.iss !== "https://token.actions.githubusercontent.com") return "reject: issuer";
  if (claims.aud !== cond.aud) return "reject: audience";
  if (!toRegex(cond.sub).test(claims.sub)) return "reject: subject " + claims.sub;
  return "issue 1 hour credentials";
}

const cond = { aud: "sts.amazonaws.com", sub: "repo:school/grades:ref:refs/heads/main" };
const base = { iss: "https://token.actions.githubusercontent.com", aud: "sts.amazonaws.com" };
for (const sub of ["repo:school/grades:ref:refs/heads/main", "repo:school/grades:ref:refs/heads/test", "repo:evil/grades:ref:refs/heads/main"]) {
  console.log(sub, "->", trusted({ ...base, sub }, cond));
}
console.log("wildcard repo:*:", trusted({ ...base, sub: "repo:evil/x:ref:refs/heads/main" }, { ...cond, sub: "repo:*" }));
""", ts=r"""
interface Claims { iss: string; aud: string; sub: string }
interface Cond { aud: string; sub: string }

function toRegex(pattern: string): RegExp {
  return new RegExp("^" + pattern.replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$");
}

function trusted(claims: Claims, cond: Cond): string {
  if (claims.iss !== "https://token.actions.githubusercontent.com") return "reject: issuer";
  if (claims.aud !== cond.aud) return "reject: audience";
  if (!toRegex(cond.sub).test(claims.sub)) return "reject: subject " + claims.sub;
  return "issue 1 hour credentials";
}

const cond: Cond = { aud: "sts.amazonaws.com", sub: "repo:school/grades:ref:refs/heads/main" };
const base = { iss: "https://token.actions.githubusercontent.com", aud: "sts.amazonaws.com" };
for (const sub of ["repo:school/grades:ref:refs/heads/main", "repo:school/grades:ref:refs/heads/test", "repo:evil/grades:ref:refs/heads/main"]) {
  console.log(sub, "->", trusted({ ...base, sub }, cond));
}
console.log("wildcard repo:*:", trusted({ ...base, sub: "repo:evil/x:ref:refs/heads/main" }, { ...cond, sub: "repo:*" }));
""")}
{risk('A trust policy that matches repo:* or omits the subject lets any GitHub repository in the world, including an attacker’s, assume your cloud role. Always pin the organisation, repository and branch or environment.')}
''', kw=['workload identity federation', 'GitHub Actions OIDC', 'token.actions.githubusercontent.com', 'sub claim', 'AssumeRoleWithWebIdentity', 'federated identity credential', 'trust policy', 'STS'])

K.lesson('spiffe', 'SPIFFE and SPIRE: identity for services everywhere', f'''
{talk('Inside a company, hundreds of services call each other. SPIFFE, the Secure Production Identity Framework For Everyone, gives each workload a name such as spiffe://school.example/ns/prod/sa/grades-api, and a short lived document proving it, called an SVID, either an X.509 certificate for mutual TLS or a JWT. SPIRE is the reference software that checks what a workload really is, using facts from the node and the container, before issuing its SVID, and it rotates them automatically. Both are graduated CNCF projects, and service meshes such as Istio use the same ID format. The program checks callers against an allow list.')}
{run('spiffe')}
{flow('How SPIRE gives a workload its identity', [
    ('SPIRE agent', 'SPIRE server', 'Prove this node is a real cluster node (node attestation)'),
    ('Workload', 'SPIRE agent', 'Who am I? (over a local socket, no secret needed)'),
    ('SPIRE agent', 'SPIRE agent', 'Check the process: namespace, service account, image (workload attestation)'),
    ('SPIRE agent', 'Workload', 'X.509 SVID for spiffe://school.example/ns/prod/sa/grades-api, valid for about an hour'),
    ('Workload', 'Other service', 'Mutual TLS with the SVID. The other side checks the SPIFFE ID')])}
''', kw=['SPIFFE', 'SPIRE', 'SVID', 'X.509 SVID', 'JWT SVID', 'trust domain', 'node attestation', 'workload attestation', 'mutual TLS', 'service mesh'])

K.lesson('practice', 'Making secrets the exception', f'''
{talk('Start with an inventory of every non human identity: service accounts, API keys, CI variables, bots and AI agents. Give each an owner. Replace cloud keys in CI with OIDC federation, keys on servers with attached roles or managed identities, and service to service passwords with mutual TLS from SPIFFE or a mesh. Where a secret must remain, keep it in a vault, rotate it automatically and alert on its use from unexpected places. For calls that pass through many services, the IETF is working on transaction tokens, short lived tokens that carry the original user and request context safely from hop to hop.')}
{setup('Federate GitHub Actions to a cloud without stored keys', [
    ('Workflow permission', 'In the workflow, set <code>permissions: id-token: write</code> and <code>contents: read</code>.'),
    ('Pin actions', 'Use full commit SHAs for third party actions, not tags.'),
    ('Cloud trust', 'Create a role or provider that trusts issuer https://token.actions.githubusercontent.com with audience and an exact sub such as repo:org/repo:environment:prod.'),
    ('Use it', 'Call the cloud’s official login action with the role or provider name. No key in secrets.'),
    ('Check', 'Remove the old long lived key from repository secrets and from the cloud.')])}
{ladder(
    '<p>Machines need identities, not shared passwords.</p>',
    '<p>OIDC tokens traded for short lived cloud credentials.</p>',
    '<p>Exact trust conditions, SPIFFE IDs, mutual TLS, inventories with owners.</p>',
    '<p>SPIRE at scale, transaction tokens, identities for AI agents.</p>')}
{grow('Explain the bus pass.', 'Write an exact trust condition.', 'Remove stored secrets from an estate.')}
''', kw=['non human identity inventory', 'secret rotation', 'vault', 'id-token: write', 'pin actions to SHA', 'transaction tokens', 'AI agent identity'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Problem</b>: stored secrets leak (tj-actions/changed-files, March 2025, over 23,000 repositories).',
    '<b>Federation</b>: platform OIDC token, cloud STS checks iss, aud and an exact sub, returns short lived credentials.',
    '<b>SPIFFE and SPIRE</b>: named workloads with short lived X.509 or JWT SVIDs, attested and rotated.',
    '<b>Practice</b>: inventory with owners, federation in CI, roles and managed identities, vault for leftovers.'],
    'Cloud IAM 3.2: identity governance and the joiner, mover, leaver process.')}
{files('Two tasks: match a subject condition and validate a SPIFFE ID.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why are stored secrets risky for workloads?', ['They are slow', 'They leak through logs, repos and laptops and rarely expire', 'They are free', 'They need MFA'], 1, 'Leaks.', 'Short lived credentials expire by themselves.')
K.quiz('e', 'Workload identity federation gives', ['A permanent key', 'Short lived cloud credentials in exchange for a platform token', 'A password', 'A cookie'], 1, 'Trade.', 'No key is stored.')
K.quiz('e', 'GitHub Actions OIDC tokens are issued by', ['Your cloud', 'https://token.actions.githubusercontent.com', 'Google', 'The user'], 1, 'Issuer.', 'The cloud trusts this issuer.')
K.quiz('m', 'Which claim names the repository and branch?', ['aud', 'sub', 'exp', 'iat'], 1, 'Subject.', 'Such as repo:org/repo:ref:refs/heads/main.')
K.quiz('m', 'A trust condition of repo:* means', ['Only your repos', 'Any GitHub repository can assume the role', 'No repos', 'Only main'], 1, 'Too wide.', 'Pin org, repo and branch.')
K.quiz('m', 'A SPIFFE ID looks like', ['https://a.example', 'spiffe://trust-domain/path', 'user@domain', 'arn:aws:iam'], 1, 'Scheme spiffe.', 'Names a workload.')
K.quiz('m', 'An SVID is', ['A password', 'A short lived X.509 certificate or JWT proving a SPIFFE ID', 'A VPN', 'A role'], 1, 'Identity document.', 'Rotated automatically.')
K.quiz('h', 'The tj-actions/changed-files compromise exposed secrets by', ['Emailing them', 'Printing them into workflow logs', 'Changing DNS', 'SIM swap'], 1, 'Logs.', 'Public repos have public logs.')
K.quiz('h', 'SPIRE checks a workload before issuing an SVID by', ['Asking a password', 'Node and workload attestation using platform facts', 'Guessing', 'Email'], 1, 'Attestation.', 'No bootstrap secret needed.')
K.quiz('h', 'Transaction tokens are meant to', ['Replace passwords', 'Carry user and request context safely across service hops', 'Encrypt disks', 'Sign SAML'], 1, 'Context across hops.', 'An IETF draft.')
K.quiz('x', 'Interview: your CI deploys to AWS with an access key in repository secrets. Improve it.', ['Rotate yearly', 'Use GitHub OIDC with an IAM role whose trust policy pins issuer, audience and an exact sub for the repo and environment, pin actions to SHAs, delete the key', 'Make the repo private', 'Base64 the key'], 1, 'Federation.', 'No stored key left to leak.')

K.calc('e', 'A federated credential lasts 1 hour. A pipeline runs 30 minutes. Is it long enough? 1 yes, 0 no.', '1', 'Compare.', ['60 minutes.', 'More than 30.', eq('1')], check=1)
K.calc('e', 'A leaked key works until rotated. It is rotated every 90 days. Worst case days of exposure?', '90', 'Full period.', ['Leak right after rotation.', 'Lasts until next.', eq('90 days')], check=90)
K.calc('m', 'A company has 40 pipelines with 3 stored keys each. How many keys does federation remove?', '120', 'Multiply.', ['40 &times; 3.', 'Keys.', eq('120')], check=120)
K.calc('m', 'SVIDs last 1 hour and renew at half life. How many renewals a day per workload?', '48', '24 hours, every 30 minutes.', ['Renew every 30 minutes.', '24 &times; 2.', eq('48')], check=48)
K.calc('h', '23000 repositories used the action. If 2 percent had cloud keys in secrets, how many repos?', '460', 'Percent.', ['23000 &times; 0.02.', 'Repos.', eq('460')], check=460)
K.calc('h', 'Non human identities outnumber people 45 to 1 in this made up company of 800 staff. How many machine identities?', '36000', 'Multiply.', ['800 &times; 45.', 'Identities.', eq('36000')], check=36000)

K.assign('sub', 'e', 'Exact subject match',
         '<p>Write <code>ok_sub(sub, allowed)</code> where allowed is a list of exact subject strings. Return True only for an exact match.</p>',
         '''
def ok_sub(sub, allowed):
    # your code here
    pass
''', [('ok_sub("repo:a/b:ref:refs/heads/main", ["repo:a/b:ref:refs/heads/main"])', True), ('ok_sub("repo:a/b:ref:refs/heads/dev", ["repo:a/b:ref:refs/heads/main"])', False), ('ok_sub("repo:a/bc:ref:refs/heads/main", ["repo:a/b:ref:refs/heads/main"])', False)],
         '''
def ok_sub(sub, allowed):
    return sub in allowed
''', 'Exact membership.', '<p>Exact matches are the safest trust condition.</p>')
K.assign('spid', 'm', 'Validate a SPIFFE ID',
         '<p>Write <code>parse(spiffe_id, domain)</code>. If it does not start with "spiffe://" return None. Split the rest at the first "/" into trust domain and path. If the trust domain is not domain, return None. Otherwise return the path starting with "/".</p>',
         '''
def parse(spiffe_id, domain):
    # your code here
    pass
''', [('parse("spiffe://a.example/ns/p/sa/x", "a.example")', '/ns/p/sa/x'), ('parse("https://a.example/x", "a.example")', None), ('parse("spiffe://b.example/x", "a.example")', None)],
         '''
def parse(spiffe_id, domain):
    if not spiffe_id.startswith("spiffe://"):
        return None
    rest = spiffe_id[len("spiffe://"):]
    td, _, path = rest.partition("/")
    if td != domain:
        return None
    return "/" + path
''', 'partition splits once.', '<p>Real SPIFFE libraries also check allowed characters.</p>')

K.must('Why', 'Stored secrets leak and rarely expire. tj-actions/changed-files (Mar 2025, CVE-2025-30066, over 23,000 repos) printed CI secrets into logs.')
K.must('Federation', 'Platform OIDC token (GitHub issuer token.actions.githubusercontent.com) traded at the cloud STS for short lived credentials. Check iss, aud and an exact sub.')
K.must('Cloud names', 'AWS AssumeRoleWithWebIdentity and IAM Roles Anywhere, Google Cloud Workload Identity Federation, Entra federated identity credentials.')
K.must('SPIFFE and SPIRE', 'spiffe://trust-domain/path IDs, X.509 or JWT SVIDs, node and workload attestation, automatic rotation. CNCF graduated.')
K.must('Practice', 'Inventory every non human identity with an owner, federate CI, pin actions to SHAs, vault and rotate leftovers, transaction tokens for multi hop context.')

T = K.topic(
    slug='zt-workload', topic='zt-workload', step=(3, 'Machines and lifecycle', 'zt-i3', 'Identities for code, and keeping access right as people join, move and leave.', 'Cloud IAM'),
    title='Workload identity: federation, SPIFFE and life without stored secrets', short='Workload identity', badge='3.1', minutes=45,
    lead='Why stored secrets keep leaking (tj-actions, 2025), how OIDC federation trades a platform token for short lived cloud credentials, exact trust conditions, SPIFFE and SPIRE for services, and a plan to make secrets the exception.',
    desc='workload identity, non human identity, workload identity federation, GitHub Actions OIDC, sub claim, AssumeRoleWithWebIdentity, federated identity credential, SPIFFE, SPIRE, SVID, mutual TLS, tj-actions, CVE-2025-30066, transaction tokens',
    summary='Workload federation, SPIFFE and removing stored secrets.',
    keywords=['workload identity', 'federation', 'SPIFFE', 'OIDC', 'secrets'],
    recap='<p>Let the platform vouch for the code, trade that proof for an hour of access, and store no keys.</p>',
    added='2026-12-07')
