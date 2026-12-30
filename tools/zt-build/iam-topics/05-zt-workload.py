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
<h3>The employees nobody has ever seen</h3>
<p>If you go through a company with a hundred employees, you meet a hundred people. If you look into its systems, you find several thousand accounts. Most of them do not belong to any person. They belong to programs: one fetches the exchange rates every hour, one makes the backup, one publishes the website. For every person there are often dozens of them.</p>
<p>Each of these programs has to prove who it is, and for a long time there was only one means for this: a secret. A key, a long text, copied into a file. You know what is wrong with it. It does not expire. It is copied. Nobody knows how many copies exist. And a program does not notice when somebody else is using its key.</p>
{scene('the school bus pass', '<p>A pupil does not carry a key to the bus depot. The school vouches for them each morning with a pass that only works that day, on that route. Workload identity is the school vouching: the platform says this is the grades service, and the cloud hands out a pass that expires in an hour.</p>')}
<h3>A tool with 23,000 users</h3>
<p>In March 2025 something happened that shows the danger well. Many projects on GitHub have a so called workflow: whenever somebody changes something in the code, a computer starts, builds the program and publishes it. For the individual steps one uses ready made building blocks from others. One of them was tj-actions/changed-files, used in more than 23,000 projects.</p>
{case('tj-actions/changed-files', 'March 2025 (CVE-2025-30066)', 'A compromised GitHub Action printed CI secrets into build logs, which are public for public repositories.', 'Pin actions to a full commit SHA, use OIDC federation instead of stored cloud keys, and rotate any secret that might have been printed.')}
<p>Somebody had got access to this building block and changed it. From then on it read the memory of the computer and wrote all the secrets that it found into the log. In public projects anyone can read this log.</p>
<p>Look at the chain. None of the 23,000 projects had made a mistake in its own code. They had trusted a building block. And because their keys to the cloud were lying ready on the computer, they were lost.</p>
<p>There are two answers to this. The first: pin down building blocks to an exact version, with the long checksum and not with a name such as &ldquo;v4&rdquo;, because a name can be redirected to something else later. The second is the subject of this chapter: have no key there at all. What is not there cannot be printed out by anybody.</p>
<h3>Counting what nobody counts</h3>
<p>Take a small web shop with five employees and count. The website speaks to the database: one identity. To the payment provider: one more. The nightly backup: one. The build system that publishes: one, with access to everything. The monitoring: one. The program for the newsletter, connected to the customer data: one. The chat robot that reports orders: one. The accounting program that fetches invoices: one. The old import script that nobody uses any more: one.</p>
<p>That is nine for five people, and the count is still small. In large companies there are often more than fifty for each person.</p>
<p>Now ask three questions about each one. Who would notice if it were used by somebody else? When was its key last changed? What would happen if we switched it off tonight? In the web shop the answers for the old import script are: nobody, never, and nothing. That one you can remove today.</p>
''', kw=['workload identity', 'non human identity', 'machine identity', 'secrets sprawl', 'API key', 'tj-actions', 'CVE-2025-30066', 'CI secrets'])

K.lesson('fed', 'Federation: trading a platform token for cloud credentials', f'''
<h3>Who vouches for whom</h3>
<p>How can a program prove who it is without having a secret? The same way as a pupil on a school trip. The pupil at the ticket office of the museum has no identity card. But the teacher has given them a slip of paper: &ldquo;This is Ana from Class 9b, school trip, today.&rdquo; The museum knows the school and trusts its stamp.</p>
<p>With GitHub it goes like this. When a workflow starts, GitHub knows precisely what it is: which project, which branch, triggered by whom. GitHub writes this into a token, signs it, and gives it to the job. This is a JWT, as you know it. It lives for a few minutes.</p>
<p>The job shows this token to the cloud. The cloud has a rule: "I trust GitHub. If a token comes from there with <code>repo:school/grades</code> and the branch <code>main</code>, then you may have the role &rsquo;publish&rsquo; for one hour." The cloud checks the signature, the issuer, the audience and the subject. Then it issues temporary credentials.</p>
{viz('ztwif')}
<p>In the animation the main branch runs with an exact rule. After the fifth step the job has credentials for an hour. When it is finished, they expire. No key was stored in GitHub, and none in the cloud.</p>
<p>This is called federation. The three large providers have different names for it, and the principle is the same everywhere.</p>
<h3>The one line on which everything depends</h3>
<p>Now play the second suggestion. A completely different project, belonging to a stranger, runs a workflow of its own. GitHub gives it a token too, a genuine one, with a valid signature. In it is truthfully the name of the stranger&rsquo;s project. The cloud compares with the rule, and it does not fit. Refused.</p>
<p>In the third suggestion the rule reads <code>repo:*</code>. The asterisk means &ldquo;any&rdquo;. And suddenly the stranger gets the role in your cloud.</p>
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
<p>The program checks four tokens. Main branch of the right project: credentials. A different branch: refused. A project with the same name but of a different owner: refused. And in the last line the asterisk lets the stranger in.</p>
{risk('A trust policy that matches repo:* or omits the subject lets any GitHub repository in the world, including an attacker’s, assume your cloud role. Always pin the organisation, repository and branch or environment.')}
<p>Why does this mistake happen so often? Because everything works with the asterisk. Somebody sets up the connection, it does not run, they try this and that, and with the asterisk it runs at last. They mean to make it stricter later. A test that only checks that your own project gets in does not find the mistake. You need the second one: a token from a stranger&rsquo;s project must be refused.</p>
<p>Go one step further and take an environment in place of the branch, such as <code>environment:prod</code>. In GitHub you can lay down that somebody has to agree before a workflow may use this environment. Then a person stands between a change in the code and the credentials for production.</p>
<h3>Setting up the condition without an asterisk</h3>
<p>It often fails because one does not know exactly what is in the token. So look. Let the workflow run once and print the <code>sub</code> field, only this field and never the entire token. You will see something like <code>repo:school/grades:ref:refs/heads/main</code>. Copy precisely this into the condition.</p>
<p>Then something surprising happens. For a change that somebody suggests, a pull request, the field looks different: <code>repo:school/grades:pull_request</code>. For an environment it looks different again: <code>repo:school/grades:environment:prod</code>. For each situation decide whether it needs access. A pull request can come from a stranger, so it should at most be allowed to read, and with a role of its own.</p>
<p>Give each workflow its own role. The one that publishes the website does not need any access to the database. If you have a single role for all of them, then you have built the ring with forty keys again, only without a key.</p>
''', kw=['workload identity federation', 'GitHub Actions OIDC', 'token.actions.githubusercontent.com', 'sub claim', 'AssumeRoleWithWebIdentity', 'federated identity credential', 'trust policy', 'STS'])

K.lesson('spiffe', 'SPIFFE and SPIRE: identity for services everywhere', f'''
<h3>Names for services</h3>
<p>Within a company the question arises anew. The grades service calls the pupil service. How does the pupil service know who is calling? In the past the answer was: &ldquo;The request comes from the address 10.0.3.17, that is the grades service.&rdquo; In a world in which programs are started and stopped every few minutes on different computers, an address says nothing any more. And on zero trust the network proves nothing anyway.</p>
<p>SPIFFE gives every service a name that looks like a web address: <code>spiffe://school.example/ns/prod/sa/grades-api</code>. At the front is the trust domain, so to speak the family name. Behind it is the place in your system. And with it there is a document that proves the name. It is called an SVID and is usually a certificate, valid for about an hour.</p>
{run('spiffe')}
<p>The program checks three callers. The first is on the list. The second has the same name at the end but comes from the test environment. The third comes from a foreign trust domain. All three names look similar, and only one gets in. Compare the complete name always and not only the end.</p>
<h3>How a program gets its first name</h3>
<p>There is a riddle in this. In order to get a document a program has to prove who it is. But for that it would already need a document. This is called the problem of the first secret, and all systems with passwords fail at this point: somebody has to hand over the first password.</p>
{flow('How SPIRE gives a workload its identity', [
    ('SPIRE agent', 'SPIRE server', 'Prove this node is a real cluster node (node attestation)'),
    ('Workload', 'SPIRE agent', 'Who am I? (over a local socket, no secret needed)'),
    ('SPIRE agent', 'SPIRE agent', 'Check the process: namespace, service account, image (workload attestation)'),
    ('SPIRE agent', 'Workload', 'X.509 SVID for spiffe://school.example/ns/prod/sa/grades-api, valid for about an hour'),
    ('Workload', 'Other service', 'Mutual TLS with the SVID. The other side checks the SPIFFE ID')])}
<p>SPIRE, the program that puts SPIFFE into practice, solves it in the way that a good caretaker would. The caretaker does not ask: &ldquo;What is your password?&rdquo; They look. On every computer there is an agent. When a program asks &ldquo;Who am I?&rdquo;, the agent looks at it from outside, through the operating system: which process is it, which container does it run in, which image was it started from? A program can claim whatever it likes. It cannot change what the operating system says about it. If the properties match an entry, it receives its certificate.</p>
<p>With this certificate it now speaks to others, and they show each other theirs. This is mutual TLS: on both sides there is a proof, and the line is encrypted as well. After an hour there is a new certificate, without anybody having to do anything.</p>
<p>If you use a service mesh such as Istio, you already have something similar. It does the same behind the scenes, and the names have the same form.</p>
''', kw=['SPIFFE', 'SPIRE', 'SVID', 'X.509 SVID', 'JWT SVID', 'trust domain', 'node attestation', 'workload attestation', 'mutual TLS', 'service mesh'])

K.lesson('practice', 'Making secrets the exception', f'''
<h3>Where do you begin</h3>
<p>In a grown environment there may be 2,000 secrets. Nobody can replace them all at once. Go about it like tidying up a cellar.</p>
<p>First make a list. Every account that does not belong to a person, every key, every token. For each note what it is used for, when it was last used and who is responsible. The last column is the most difficult, and it is the most important. An account without an owner will never be tidied up by anybody.</p>
<p>Then throw away what nobody uses. In most companies that is a third. Switch it off first, wait, then delete it.</p>
<p>Then take the most dangerous ones: keys to the cloud in build systems. They are at a place where a lot of foreign code runs, and they can do a great deal. For these there is federation.</p>
{setup('Federate GitHub Actions to a cloud without stored keys', [
    ('Workflow permission', 'In the workflow, set <code>permissions: id-token: write</code> and <code>contents: read</code>.'),
    ('Pin actions', 'Use full commit SHAs for third party actions, not tags.'),
    ('Cloud trust', 'Create a role or provider that trusts issuer https://token.actions.githubusercontent.com with audience and an exact sub such as repo:org/repo:environment:prod.'),
    ('Use it', 'Call the cloud’s official login action with the role or provider name. No key in secrets.'),
    ('Check', 'Remove the old long lived key from repository secrets and from the cloud.')])}
<p>Do not forget the last line of the box. Many teams set up federation, are pleased, and leave the old key lying around &ldquo;to be on the safe side&rdquo;. Then you have both, and the old gap is still open.</p>
<p>After that come programs that run in the cloud themselves. They get an attached role or a managed identity. And finally the services among each other, with SPIFFE or a mesh.</p>
<h3>What is left over</h3>
<p>Some secrets will remain: the key for the payment provider, the password of an old database. For these there is a vault, a service whose only task is to keep secrets. Programs fetch them from there at the moment when they need them. The vault writes down who fetched what and when. It can change many of them automatically, some even for every request. If something is fetched at an unusual time from an unusual place, it reports this.</p>
<p>There is one more question that will become more important: if the grades service calls the pupil service, then the latter knows who is calling. But on whose behalf? On Ana&rsquo;s, or on that of a nightly job? For this the internet community is working on transaction tokens. They travel along from service to service and carry this information, short-lived and signed. In December 2026 this was still a draft. The question itself you can already ask of your own system today.</p>
{ladder(
    '<p>Machines need identities, not shared passwords.</p>',
    '<p>OIDC tokens traded for short lived cloud credentials.</p>',
    '<p>Exact trust conditions, SPIFFE IDs, mutual TLS, inventories with owners.</p>',
    '<p>SPIRE at scale, transaction tokens, identities for AI agents.</p>')}
<p>A wrong belief: &ldquo;The key is stored encrypted in the build system, so it is safe.&rdquo; It is encrypted while it is lying there. When the workflow runs, it has to be in readable form in the memory, or else it would be of no use. At this moment any code that is running along can read it, and exactly this happened in March 2025.</p>
{grow('Explain the bus pass.', 'Write an exact trust condition.', 'Remove stored secrets from an estate.')}
''', kw=['non human identity inventory', 'secret rotation', 'vault', 'id-token: write', 'pin actions to SHA', 'transaction tokens', 'AI agent identity'])

K.lesson('recap', 'Chapter summary', f'''
<p>Most accounts belong to programs, and stored keys are their weak point, as the tampered GitHub building block showed. With federation the platform vouches for a program with a short-lived token, and the cloud exchanges it for credentials for an hour. Everything depends on the exact condition for the subject. SPIFFE gives services names, and SPIRE issues certificates after looking at a program from outside. Make a list with owners, throw away what is unused, replace keys by roles and federation, and keep the rest in a vault.</p>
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
