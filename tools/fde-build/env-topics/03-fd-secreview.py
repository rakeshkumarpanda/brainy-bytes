# The customer's environment 4.3: passing the customer's security review. The field part only. Threat modelling,
# prompt injection, API security and governance are taught in full in the AI Security, Cyber Security and Ethical
# Hacking subjects. Checked against the OWASP Top 10 for LLM Applications 2025, the Shared Assessments SIG and Cloud
# Security Alliance CAIQ pages, Microsoft's STRIDE categories, the AWS KMS guide to envelope encryption, the gitleaks
# action README and Bloomberg on Samsung's generative AI ban (2 May 2023). December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, tmpl, script

chapter('fd-secreview')
K = Kit()

K.code('qmatch', r'''
# Match incoming questionnaire questions to a reusable answer library with TF-IDF and cosine similarity.
# Anything below the threshold goes to an engineer instead of getting a guessed answer.
import math, re

LIBRARY = {
    "ENC-01": "Is customer data encrypted at rest and in transit",
    "AI-01": "Do you train or fine tune models on customer data",
    "AI-02": "How long are prompts and model outputs retained",
    "IR-01": "Describe your incident response and breach notification process",
}

STOP = set("a an the and or of in on at to for do you your our is are be will can how what by with".split())

def words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

DOCS = {k: words(v) for k, v in LIBRARY.items()}
VOCAB = {w for ws in DOCS.values() for w in ws}
IDF = {w: math.log((1 + len(DOCS)) / (1 + sum(w in ws for ws in DOCS.values()))) + 1 for w in VOCAB}

def vector(ws):
    return {w: ws.count(w) * IDF.get(w, 0) for w in set(ws)}

VECS = {k: vector(ws) for k, ws in DOCS.items()}

def cosine(a, b):
    dot = sum(a[w] * b.get(w, 0) for w in a)
    norm = math.sqrt(sum(x * x for x in a.values())) * math.sqrt(sum(x * x for x in b.values()))
    return dot / norm if norm else 0.0

def best(question, threshold=0.3):
    q = vector(words(question))
    score, key = max((cosine(q, v), k) for k, v in VECS.items())
    return (key if score >= threshold else "ENGINEER"), round(score, 2)

for q in ["Will our prompts be used to train your models?",
          "What is your retention period for prompts and outputs?",
          "Can the agent delete records in our CRM without approval?"]:
    key, score = best(q)
    print(f"{key:9s} {score:4.2f}  {q}")
''', long=True)

K.code('stride', r'''
# A data flow model and a STRIDE table generator. Only flows that cross a trust boundary get threats.
NODES = {
    "Browser": "internet",
    "Claims app": "customer",
    "Vector index": "customer",
    "Model API": "vendor",
}
FLOWS = [("Browser", "Claims app", "claim question"), ("Claims app", "Vector index", "search"),
         ("Claims app", "Model API", "redacted prompt"), ("Model API", "Claims app", "answer")]

RULES = {
    ("internet", "customer"): [("S", "Someone pretends to be a staff member", "SSO with MFA"),
                               ("D", "A flood of requests", "Rate limits per user")],
    ("customer", "vendor"): [("I", "Personal data leaves the bank", "Redact before the call, zero retention terms"),
                             ("T", "The prompt is changed in transit", "TLS, PrivateLink where offered")],
    ("vendor", "customer"): [("T", "The answer carries injected instructions", "Treat output as data, validate it"),
                             ("E", "The answer triggers a tool the user may not use", "Tools run with the user\u2019s rights")],
}

rows = []
for src, dst, what in FLOWS:
    zones = (NODES[src], NODES[dst])
    if zones[0] == zones[1]:
        continue
    for letter, threat, fix in RULES.get(zones, []):
        rows.append((f"{src} to {dst} ({what})", letter, threat, fix))
for flow, letter, threat, fix in rows:
    print(f"{flow:40s} {letter}  {threat:45s} {fix}")
print(len(rows), "threats on", len({r[0] for r in rows}), "boundary crossings. Same zone flows skipped: 1")
''')

K.code('envelope', r'''
# Envelope encryption with a customer managed key, as a toy. The cipher is a SHA-256 keystream, for learning only.
# Real systems use AES-GCM and a cloud KMS or HSM. The pattern is what matters: data key, wrapped data key, revoke.
import hashlib

def keystream(key, n):
    out, i = b"", 0
    while len(out) < n:
        out += hashlib.sha256(key + i.to_bytes(4, "big")).digest()
        i += 1
    return out[:n]

def xor(key, data):
    return bytes(a ^ b for a, b in zip(data, keystream(key, len(data))))

KMS = {"cmk-bank-01": b"master key that never leaves the bank KMS"}

def kms_wrap(key_id, data_key):
    if key_id not in KMS:
        raise PermissionError(f"{key_id} is disabled by the customer")
    return xor(KMS[key_id], data_key)

kms_unwrap = kms_wrap

record = b"Claim 1001: water damage, policy H-22, payout 4,000"
data_key = b"data-key-0001-for-claim-store"
stored = {"cipher": xor(data_key, record), "wrapped_key": kms_wrap("cmk-bank-01", data_key)}
del data_key
print("Stored cipher text:", stored["cipher"].hex()[:32], "...")
key = kms_unwrap("cmk-bank-01", stored["wrapped_key"])
print("Read back:", xor(key, stored["cipher"]).decode())

del KMS["cmk-bank-01"]
try:
    kms_unwrap("cmk-bank-01", stored["wrapped_key"])
except PermissionError as err:
    print("After the bank disables its key:", err, "so the data can no longer be read")
''')

K.code('logscrub', r'''
# Scrub secrets and personal data before a line reaches a log, a trace or a prompt.
import re

PATTERNS = [
    ("aws_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("bearer", re.compile(r"(?i)bearer\s+[a-z0-9._~+/=-]{12,}")),
    ("password", re.compile(r"(?i)(password|passwd|pwd)=\S+")),
    ("email", re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")),
]

def scrub(line):
    found = []
    for name, rx in PATTERNS:
        if rx.search(line):
            found.append(name)
            line = rx.sub(f"[{name.upper()} REMOVED]", line)
    return line, found

lines = [
    "calling claims API with Authorization: Bearer eyJhbGciOiJSUzI1NiJ9.example",
    "boto3 client created with key AKIAIOSFODNN7EXAMPLE",
    "retry for priya@bank.example after timeout",
    "db connect host=10.20.4.15 user=svc_claims password=Example123",
]
for raw in lines:
    clean, found = scrub(raw)
    print(clean, "   removed:", ", ".join(found) or "nothing")
''')

QMATCH_TS = '''// Match a questionnaire question to the answer library by shared words, or send it to an engineer
const LIBRARY: Record<string, string> = {
  "ENC-01": "Is customer data encrypted at rest and in transit",
  "AI-01": "Do you train or fine tune models on customer data",
  "AI-02": "How long are prompts and model outputs retained",
  "IR-01": "Describe your incident response and breach notification process",
};

function words(text: string): Set<string> {
  return new Set(text.toLowerCase().match(/[a-z0-9]+/g) ?? []);
}

function jaccard(a: Set<string>, b: Set<string>): number {
  const shared = [...a].filter((w) => b.has(w)).length;
  return shared / (a.size + b.size - shared);
}

function best(question: string, threshold = 0.25): string {
  const q = words(question);
  let key = "ENGINEER";
  let top = threshold;
  for (const [k, text] of Object.entries(LIBRARY)) {
    const s = jaccard(q, words(text));
    if (s >= top) { key = k; top = s; }
  }
  return key;
}

for (const q of ["Do you train models on our data?", "Is data encrypted at rest?", "Can agents email our customers?"]) {
  console.log(best(q).padEnd(9), q);
}'''

DFD_YAML = '''# data-flow.yaml: the diagram the security team reviews, kept next to the code
system: claims assistant
zones:
  internet: staff browsers on the bank network and VPN
  customer: the bank's Azure subscription
  vendor: the model provider, under the DPA
nodes:
  - {name: Browser, zone: internet}
  - {name: Claims app, zone: customer}
  - {name: Vector index, zone: customer, data: [claim text, policy numbers]}
  - {name: Model API, zone: vendor, retention: zero data retention}
flows:
  - {from: Browser, to: Claims app, data: question, auth: SSO session}
  - {from: Claims app, to: Model API, data: redacted prompt, transport: TLS 1.2+}
  - {from: Model API, to: Claims app, data: answer, checks: [schema, citations]}'''

SCAN_YAML = '''# .github/workflows/secret-scan.yml: fail the build when a secret is committed
name: secret-scan
on: [push, pull_request]
jobs:
  gitleaks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}'''

ANSWER_TMPL = '''Answer library entry
ID:          AI-02
Question:    How long are prompts and model outputs retained?
Answer:      Prompts and outputs are kept for 30 days in the customer's own log store for support,
             then deleted. The model provider keeps none under zero data retention terms.
Evidence:    DPA schedule 2, provider ZDR confirmation (link), log retention policy v3, deletion job runbook
Owner:       Head of security engineering
Reviewed:    2026-11-01, next review 2027-05-01
Scope:       Applies to the hosted product. On-prem installs: retention is set by the customer.
Not yet:     Per user deletion inside the 30 days is planned for Q2 2027 (roadmap item SEC-88).'''

FINDING_TMPL = '''Security review finding and remediation plan
Finding:     F-07, medium. Model prompts are written to application logs in full.
Risk:        Claim text and names could be read by anyone with log access.
Fix:         Scrub prompts before logging, keep full prompts only in an access controlled trace store
             with 30 day retention. Add a test that fails if a log line contains an email address.
Owner:       Jane Smith (vendor FDE), reviewer Priya Rao (bank security)
Due:         2027-01-15, inside the 30 day window for medium findings
Evidence:    Pull request link, test run, screenshot of the log after the change
Status:      In progress, next update at the Friday review call'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('gate', 'What a security review is and how it runs', f'''
{talk('Before a bank lets your software near its data, its security team checks you, the way a parent checks a new babysitter. They send a long list of questions, ask for proof, look at a drawing of where the data goes, and list anything that worries them. You fix those worries or agree a date to fix them, and then they sign. This can take weeks, and an FDE who knows the steps, prepares the proof early and answers honestly can cut it to days.')}
{see('ai-security', 'as-threatmodel', 'Threat modelling AI systems', 'The full method for AI threat models, with worked examples.')}
{see('cyber-security', 'cy-grc', 'Governance, risk and compliance', 'Frameworks, controls and audits, the world the security reviewer lives in.')}
{wwh('A security review is the customer\u2019s check that your product and your deployment meet their security rules before it touches their data.',
     'No signature, no production. Reviews are the longest gate in many enterprise deals, and one improvised answer can fail you later in an audit.',
     'Send the evidence pack early, answer the questionnaire from a reviewed library, draw the data flow with trust boundaries, threat model each crossing, and close findings with owners and dates.')}
{steps('How a typical review runs', [
    '<b>Intake</b>: the customer classifies your product by the data it touches and picks a review depth.',
    '<b>Questionnaire</b>: a SIG, CAIQ or their own list, often with a new block of AI questions.',
    '<b>Evidence</b>: SOC 2 Type II report and pen test summary under NDA, policies, the data flow diagram.',
    '<b>Architecture review</b>: a call with their security architect on the diagram and threat model.',
    '<b>Findings</b>: a list of issues, each with a severity, an owner and a due date.',
    '<b>Sign off</b>: approval, sometimes with conditions such as fixing high findings before go live.'])}
{table(['Evidence', 'What it proves', 'How it is shared'], [
    ['SOC 2 Type II report', 'An auditor tested your controls over a period of months', 'Under NDA, through a trust portal or by email'],
    ['Pen test summary', 'An outside team tested the product and you fixed what they found', 'Summary letter under NDA, rarely the full report'],
    ['Policies', 'Access, encryption, incident response, secure development', 'PDFs or a trust portal'],
    ['Data flow diagram', 'Where customer data goes and which boundaries it crosses', 'In the architecture review'],
    ['SBOM and dependency scan', 'What third party code ships and its known issues', 'On request, often for on-prem installs']])}
{table(['Severity', 'Example remediation target', 'Example'], [
    ['Critical', '7 days, or before go live', 'A way to read another tenant\u2019s data'],
    ['High', '30 days', 'Admin endpoint without MFA'],
    ['Medium', '90 days', 'Prompts written to logs in full'],
    ['Low', '180 days', 'A missing security header']])}
{note('The targets above are an example policy. Every company sets its own, and the customer may set theirs in the contract. Write the agreed numbers into the plan and never promise a date your team has not agreed.', 'tip')}
{tmpl('finding and remediation plan', FINDING_TMPL)}
''', kw=['security review', 'evidence pack', 'SOC 2 Type II', 'pen test summary', 'findings', 'remediation SLA', 'NDA'])

K.lesson('questions', 'Questionnaires and the answer library', f'''
{talk('Security questionnaires are long. Some have hundreds of questions, and every company writes its own version. Answering each one from scratch is slow and risky, because two engineers will give two different answers. Good vendor teams keep an answer library: each common question with one approved answer, the proof that backs it, an owner and a review date. The FDE\u2019s job is to match new questions to the library, send the strange ones to the right engineer, and never invent a control that does not exist.')}
{table(['Questionnaire', 'Who publishes it', 'Where you meet it'], [
    ['SIG (Standardized Information Gathering)', 'Shared Assessments', 'Banks, insurers and large enterprises'],
    ['CAIQ (Consensus Assessments Initiative Questionnaire)', 'Cloud Security Alliance', 'Cloud and SaaS vendors'],
    ['The customer\u2019s own list', 'Their security or procurement team', 'Almost everywhere, often with an AI section added'],
    ['A trust portal request', 'You, as the vendor', 'Lets reviewers download evidence after signing an NDA']])}
{viz('fdsrq')}
{run('qmatch')}
{ts('match_question.ts', QMATCH_TS, {9: 'Split into lower case words and keep each word once.', 13: 'Jaccard similarity: shared words over all distinct words.', 21: 'Start at the threshold, so a weak match never wins.', 24: 'The best scoring library entry wins if it beats the threshold.'})}
{tmpl('answer library entry', ANSWER_TMPL)}
{field('the questionnaire', [
    ['A question asks for a control you do not have', 'Answer no, say what you do instead and give a dated plan. A false yes is a contract breach waiting to happen'],
    ['The answer differs for the hosted product and an on-prem install', 'Answer per deployment type and say which one this customer gets'],
    ['300 questions arrive with a two day deadline', 'Match the library first, then send only the unmatched ones to engineers with a clear owner each'],
    ['A reviewer asks the same question a third time', 'Book a 30 minute call. A conversation closes what emails cannot']])}
''', kw=['security questionnaire', 'SIG', 'CAIQ', 'answer library', 'trust portal', 'TF-IDF'])

K.lesson('aiq', 'The AI questions: training, retention and where the model runs', f'''
{talk('Many security reviews now include a block of questions about AI. The customer wants to know whether their data will teach someone else\u2019s model, how long their prompts are kept, where the model runs and who else touches the data on the way. These are fair questions. Some companies learned the hard way what happens when staff paste secrets into a public chatbot.')}
{story('Engineers paste source code into a chatbot', 'May 2023', '<p>Bloomberg reported on 2 May 2023 that Samsung restricted staff use of generative AI tools after engineers uploaded sensitive internal source code to ChatGPT. Many companies wrote AI use policies soon after. For an FDE this is why the customer asks where prompts go and who can keep them, and why your answer must be exact.</p>', 'https://www.bloomberg.com/news/articles/2023-05-02/samsung-bans-chatgpt-and-other-generative-ai-use-by-staff-after-leak')}
{table(['The AI question', 'A good answer contains', 'Evidence'], [
    ['Do you or your model provider train on our data', 'A clear no or yes per party, with the contract clause', 'DPA, the provider\u2019s business terms, link and date'],
    ['How long are prompts and outputs kept', 'Days per store: your logs, traces, the provider, backups', 'Retention policy, deletion job, ZDR confirmation if used'],
    ['Is zero data retention available', 'Whether the provider offers it to this customer and what it excludes', 'Provider confirmation in writing'],
    ['Where is the model hosted', 'Region and cloud, and whether it can move', 'Architecture diagram, provider region list'],
    ['Which subprocessors touch our data', 'Each one with purpose and location', 'Subprocessor list with a change notice process'],
    ['Which model and version', 'Name, version, and how you tell them before a change', 'Model change policy and notice period'],
    ['How do you stop prompt injection and data leaks', 'Layered controls, not a promise that it cannot happen', 'Threat model, eval results, red team summary'],
    ['Is there human review of outputs', 'Where a person checks, and for which decisions', 'Workflow description, acceptance tests']])}
{versus('Two answers to the same question', ['', 'Weak answer', 'Strong answer'], [
    ['Do you train on our data', 'We take privacy seriously', 'No. Prompts and outputs are not used for training by us or our provider, see DPA clause 4 and the provider terms dated 2026-10-01'],
    ['Retention', 'Data is deleted regularly', 'App logs 30 days, traces 14 days, provider 0 days under ZDR, backups 35 days then overwritten'],
    ['Prompt injection', 'Our model is secure', 'Retrieved text is treated as data, tools run with the user\u2019s rights, risky actions need approval, results of 200 injection tests attached']],
    'Numbers, clauses and dates. A reviewer can check each one.')}
{note('Keep an AI use policy for your own team too: which tools engineers may paste customer data into (usually none outside the approved deployment), and how they report a mistake. Customers ask for it.', 'tip')}
''', kw=['AI questionnaire', 'training on customer data', 'retention', 'zero data retention', 'subprocessors', 'hosting region', 'AI use policy', 'Samsung'])

K.lesson('dfd', 'Data flow diagram, trust boundaries and STRIDE', f'''
{talk('A security reviewer thinks in pictures. Draw the boxes your data passes through and the arrows between them. Then draw a dotted line wherever control changes hands, for example from the bank\u2019s network to the model provider. That line is a trust boundary. Attacks and leaks happen where arrows cross those lines, so that is where you look hardest. STRIDE is a checklist of six kinds of trouble to ask about at each crossing.')}
{table(['Letter', 'Threat', 'Question to ask at a crossing', 'Typical control'], [
    ['S', 'Spoofing', 'Can someone pretend to be the user or the service', 'SSO with MFA, mTLS, signed tokens'],
    ['T', 'Tampering', 'Can the data be changed on the way', 'TLS, signatures, input validation'],
    ['R', 'Repudiation', 'Can someone deny they did it', 'Audit logs with user and request IDs'],
    ['I', 'Information disclosure', 'Can data reach someone who should not see it', 'Redaction, encryption, least privilege'],
    ['D', 'Denial of service', 'Can someone exhaust it', 'Rate limits, quotas, token budgets'],
    ['E', 'Elevation of privilege', 'Can someone gain rights they should not have', 'Tools run with the user\u2019s rights, approvals']])}
{viz('fdsrthreat')}
{cfg('data-flow.yaml', DFD_YAML, {3: 'Zones are the trust areas. A flow between two zones crosses a boundary.', 11: 'Write retention on the node, because reviewers always ask.', 14: 'The crossing into the vendor zone carries only redacted text.', 15: 'Model output is checked before anything acts on it.'}, 'yaml')}
{run('stride')}
{note('Keep the diagram and the threat table in the repository and update them with every design change. A diagram from the sales deck that no longer matches the system is worse than none.', 'warn')}
''', kw=['data flow diagram', 'trust boundary', 'STRIDE', 'threat model', 'crossing'])

K.lesson('llmtop', 'The OWASP Top 10 for LLM applications as review answers', f'''
{talk('Reviewers now use a shared list of the ten most common ways LLM apps go wrong, published by OWASP. You do not need to be a security researcher to answer it. For each item you show which control your deployment has, and where the proof is. The full explanations live in the AI Security subject, and this lesson is the field cheat sheet.')}
{table(['OWASP LLM 2025', 'What the reviewer worries about', 'What you show'], [
    ['LLM01 Prompt injection', 'Text in a document or email steers the model', 'Retrieved text marked as data, tool allow lists, injection test results'],
    ['LLM02 Sensitive information disclosure', 'The model reveals data the user may not see', 'Retrieval filtered by the user\u2019s permissions, redaction, output checks'],
    ['LLM03 Supply chain', 'A poisoned model, package or plugin', 'Pinned versions, SBOM, model source and licence'],
    ['LLM04 Data and model poisoning', 'Bad data planted in the index or training set', 'Who may write to the index, document provenance'],
    ['LLM05 Improper output handling', 'Model output run as code, SQL or HTML', 'Validate against a schema, escape, read only database roles'],
    ['LLM06 Excessive agency', 'The agent can do too much on its own', 'Least privilege tools, human approval for risky actions'],
    ['LLM07 System prompt leakage', 'Secrets or rules hidden in the prompt leak', 'No secrets in prompts, controls enforced in code'],
    ['LLM08 Vector and embedding weaknesses', 'One tenant\u2019s vectors reachable by another', 'Per tenant indexes or filters, access checks on retrieval'],
    ['LLM09 Misinformation', 'Confident wrong answers drive decisions', 'Citations, evals, human review for decisions'],
    ['LLM10 Unbounded consumption', 'Runaway cost or denial of service', 'Rate limits, token budgets enforced in code, timeouts']])}
{see('ai-security', 'as-inject', 'Prompt injection', 'How injection works and the full set of defences.')}
{see('cyber-security', 'cy-api', 'API security', 'Authentication, authorisation and input handling for the APIs around the model.')}
{see('ethical-hacking', 'eh-supply', 'Supply chain security', 'Dependencies, build pipelines and signing, from the defender\u2019s side.')}
''', kw=['OWASP Top 10 for LLM', 'prompt injection', 'excessive agency', 'improper output handling', 'unbounded consumption', 'supply chain'])

K.lesson('keys', 'Encryption and customer managed keys', f'''
{talk('Most reviews ask how the data is locked. At rest it is encrypted, but with whose key. Many banks want to hold the master key themselves, so that if they ever stop trusting you, they can switch the key off and every copy of their data turns into noise. This is called a customer managed key, CMK, or bring your own key, BYOK. The trick that makes it work is envelope encryption: each piece of data has its own small key, and only that small key is locked with the customer\u2019s master key.')}
{steps('Envelope encryption', [
    'Make a fresh data key for a record, a file or a table.',
    'Encrypt the data with the data key, locally and fast.',
    'Ask the customer\u2019s KMS to wrap (encrypt) the data key with their master key. The master key never leaves the KMS.',
    'Store the cipher text and the wrapped data key together. Forget the plain data key.',
    'To read, ask the KMS to unwrap the data key. Every unwrap is logged in the customer\u2019s account.',
    'If the customer disables the master key, nothing can be unwrapped, and the data is unreadable everywhere.'])}
{run('envelope')}
{versus('Key options a reviewer may ask about', ['', 'Vendor managed key', 'Customer managed key (CMK or BYOK)', 'Hold your own key (HSM on site)'], [
    ['Who controls the master key', 'You', 'The customer, in their cloud KMS', 'The customer, in their own hardware'],
    ['Can the customer cut you off', 'No', 'Yes, by disabling the key', 'Yes'],
    ['Effort for you', 'Lowest', 'Wire every store to call their KMS', 'Highest, often on-prem only'],
    ['Watch out for', 'Reviewers may ask for more', 'A disabled key breaks the app. Plan the error path and alerts', 'Latency and availability of their HSM']],
    'If the customer asks for CMK, ask which stores it must cover: database, object storage, vector index, logs and backups.')}
{note('The program above uses a toy cipher to show the pattern. Production code uses the cloud KMS and AES-GCM through a maintained library, never a hand made cipher.', 'warn')}
''', kw=['encryption at rest', 'customer managed key', 'CMK', 'BYOK', 'envelope encryption', 'KMS', 'crypto shredding'])

K.lesson('secrets', 'Secrets: managers, scanning, and keeping them out of prompts and logs', f'''
{talk('A secret is anything that lets a program in: an API key, a database password, a signing certificate. Secrets leak in boring ways. Someone commits a config file, a debug log prints a header, a prompt includes a connection string, a trace tool records everything. The rule is simple. Secrets live in a secrets manager, programs fetch them at run time, and every place that writes text out of the program, such as logs, traces and prompts, is scrubbed.')}
{table(['Place', 'Where the secret should live', 'Common leak'], [
    ['Code and repository', 'Nowhere. Scan every push', 'A .env file committed once, still in the history'],
    ['Runtime', 'A secrets manager: HashiCorp Vault, AWS Secrets Manager, Azure Key Vault, GCP Secret Manager', 'Secrets baked into a container image'],
    ['CI pipeline', 'The pipeline\u2019s secret store or short lived cloud credentials', 'Printed in a build log'],
    ['Logs and traces', 'Never. Scrub before writing', 'Authorization headers and connection strings'],
    ['Prompts', 'Never. The model and its logs do not need them', 'A tool result that includes a token'],
    ['Laptops', 'Only short lived credentials', 'A long lived key in a downloads folder']])}
{run('logscrub')}
{cfg('Secret scanning on every push', SCAN_YAML, {10: 'Fetch the full history so old commits are scanned too.', 11: 'gitleaks checks each commit against known secret patterns and fails the build on a hit.', 12: 'Read the action\u2019s README for its licence terms for organisations.'}, 'yaml')}
{field('secrets', [
    ['A key is found in the repository history', 'Rotate it first, then clean the history. Deleting the file does not remove it from old commits'],
    ['The customer forbids any secret on your laptop', 'Work through their bastion or virtual desktop and fetch secrets at run time there'],
    ['A trace tool records full prompts and tool results', 'Scrub before export, or keep traces inside the customer\u2019s tenant with access control'],
    ['The model provider key is shared by five services', 'One key per service, so you can rotate or revoke one without breaking the rest']])}
{ladder(
    '<p>The security team checks your product before it touches their data. Answer honestly and bring proof.</p>',
    '<p>Run a questionnaire from the library, draw the data flow, and fix findings with owners and dates.</p>',
    '<p>Threat model each boundary with STRIDE and the OWASP LLM list, offer CMK, and keep secrets out of code, logs and prompts.</p>',
    '<p>Own the security story for a product line: the library, the trust portal, the evidence and the AI answers every reviewer gets.</p>')}
{grow('Explain trust boundaries with a drawing.', 'Answer a 50 question questionnaire with evidence links.', 'Lead the architecture review with the customer\u2019s security architect.')}
{lab('Threat model your own prototype', 'Take any prototype you built in this course. Write its data-flow.yaml with zones, nodes and flows. Run the STRIDE program on it, add one control per threat, and write two answer library entries for the AI questions it raises. Add the secret scanning workflow to its repository and push a fake key such as AKIAIOSFODNN7EXAMPLE on a branch to see it fail.')}
''', kw=['secrets manager', 'Vault', 'Key Vault', 'Secrets Manager', 'secret scanning', 'gitleaks', 'log scrubbing', 'rotation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The review</b>: questionnaire, evidence under NDA, architecture review, findings with severity, owner and date, then sign off.',
    '<b>Answer library</b>: one approved answer per question with evidence, owner and review date. Say not yet with a plan, never improvise.',
    '<b>AI questions</b>: training, retention per store, ZDR, region, subprocessors, model version and injection controls.',
    '<b>Threat model</b>: zones, flows, trust boundaries, STRIDE at each crossing, the OWASP LLM list as the AI layer.',
    '<b>Keys and secrets</b>: envelope encryption with the customer\u2019s key, secrets in a manager, scrubbed from logs, traces and prompts.'],
    'The customer\u2019s environment 4.4: privacy and compliance for vendor engineers.')}
{files('Two tasks: find which flows cross a trust boundary, and sort findings into a remediation plan by severity.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a trust boundary in a data flow diagram?', ['A box for the database', 'A line where control of the data changes hands', 'A type of firewall', 'The user\u2019s password'], 1, 'Where control changes.', 'Threats concentrate on flows that cross it.')
K.quiz('e', 'Where should an API key for the model provider live at run time?', ['In the repository', 'In a secrets manager, fetched at run time', 'In the prompt', 'In the container image'], 1, 'Never in code.', 'Vault, AWS Secrets Manager, Azure Key Vault or similar.')
K.quiz('e', 'What does the S in STRIDE stand for?', ['Scaling', 'Spoofing', 'Storage', 'Signing'], 1, 'Pretending to be someone.', 'Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege.')
K.quiz('m', 'A questionnaire asks for a control you do not have yet. The best answer is', ['Yes, to keep the deal moving', 'No, what you do instead, and a dated plan', 'Leave it blank', 'Copy a competitor\u2019s answer'], 1, 'Honest with a date.', 'A false yes becomes a contract problem later.')
K.quiz('m', 'How is a SOC 2 Type II report usually shared with a customer?', ['Posted publicly', 'Under NDA, often through a trust portal', 'Never shared', 'Read aloud on a call'], 1, 'It is confidential.', 'It shows controls tested over a period.')
K.quiz('m', 'In envelope encryption, what does the customer\u2019s master key encrypt?', ['Every record directly', 'The data keys', 'The source code', 'The logs only'], 1, 'Keys locking keys.', 'Disabling the master key makes every wrapped data key useless.')
K.quiz('m', 'Which OWASP LLM item covers an agent that can delete records without approval?', ['LLM01 Prompt injection', 'LLM06 Excessive agency', 'LLM09 Misinformation', 'LLM03 Supply chain'], 1, 'Too much power.', 'Least privilege tools and human approval for risky actions.')
K.quiz('h', 'An old commit contains a live database password. What comes first?', ['Rewrite the history', 'Rotate the password', 'Delete the file in a new commit', 'Ignore it, the repo is private'], 1, 'Assume it is already copied.', 'Rotate first, then clean the history.')
K.quiz('h', 'Which answer about retention would a reviewer accept?', ['Data is deleted regularly', 'App logs 30 days, traces 14 days, provider 0 days under ZDR, backups 35 days', 'We follow best practice', 'Retention is handled by the cloud'], 1, 'Numbers per store.', 'Each store gets a number and the evidence behind it.')
K.quiz('h', 'Why did Samsung restrict generative AI use in May 2023?', ['The tools were too slow', 'Engineers had uploaded sensitive internal source code to ChatGPT', 'A lawsuit', 'Cost'], 1, 'Data left the company.', 'Reported by Bloomberg on 2 May 2023.')
K.quiz('h', 'A flow goes from the claims app to the vector index, both in the bank\u2019s subscription. In this chapter\u2019s method it gets', ['Every STRIDE threat', 'No boundary threats, because both nodes are in the same zone', 'Only spoofing', 'A firewall rule'], 1, 'Same zone.', 'Look hardest where arrows cross boundaries, then review inside zones as a second pass.')
K.quiz('x', 'Interview: the bank\u2019s security team sends 280 questions and wants them in five days. How do you run it?', ['Answer all 280 yourself from memory', 'Match the library first, route unmatched questions to named owners, answer honestly with evidence and dated plans, and book a call for the hard ones', 'Ask sales to answer', 'Reply that the product is secure'], 1, 'Library, owners, evidence, call.', 'Speed comes from the library and honesty keeps the deal safe later.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A questionnaire has 280 questions. The library matches 85 percent. How many go to engineers?', '42', 'Find the unmatched share.', ['Unmatched share: 100 &minus; 85 = 15 percent.', '280 &times; 0.15.', eq('42 questions')], check=42)
K.calc('e', 'A data flow has 6 arrows and 4 of them cross a trust boundary. You check 3 STRIDE threats per crossing. How many threats do you write down?', '12', 'Crossings times threats.', ['Only crossing arrows count: 4.', '4 &times; 3.', eq('12 threats')], check=12)
K.calc('m', 'A medium finding was logged on 1 December with a 30 day target. Fixing takes 12 days and review takes 5. What is the latest day of December you can start?', '14', 'Work back from the due date.', ['Due date: 1 + 30 = day 31.', 'Work needed: 12 + 5 = 17 days.', eq('31 &minus; 17 = day 14')], check=14)
K.calc('m', 'Each new data key is wrapped by one KMS call. You write 50,000 records a day with one data key per 100 records. How many KMS calls a day?', '500', 'Keys, not records.', ['Data keys: 50,000 &divide; 100.', 'One wrap per data key.', eq('500 KMS calls a day')], check=500)
K.calc('h', 'Five engineers each answer 20 unmatched questions at 15 minutes each. How many hours of engineer time is that?', '25', 'Total questions times minutes.', ['Questions: 5 &times; 20 = 100.', '100 &times; 15 = 1500 minutes.', eq('1500 &divide; 60 = 25 hours')], check=25)
K.calc('h', 'An app logs 2,000,000 lines a day and 0.1 percent hold an email address. After scrubbing, a test samples 10,000 lines. How many lines with an email would the test expect to find if scrubbing failed?', '10', 'Rate times sample.', ['0.1 percent is 0.001.', '10,000 &times; 0.001.', eq('10 lines, so a sample this size would catch a failure')], check=10)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('crossings', 'e', 'Which flows cross a boundary',
         '<p>Write <code>crossings(nodes, flows)</code>. nodes is a dictionary from node name to zone. flows is a list of (source, destination) pairs. Return the list of flows, in the given order, whose two nodes are in different zones.</p>',
         '''
def crossings(nodes, flows):
    # your code here
    return flows
''', [('crossings({"A": "internet", "B": "customer", "C": "customer"}, [("A", "B"), ("B", "C")])', [('A', 'B')]),
      ('crossings({"A": "customer", "B": "customer"}, [("A", "B")])', []),
      ('crossings({"App": "customer", "Model": "vendor", "Log": "vendor"}, [("App", "Model"), ("Model", "Log"), ("Model", "App")])', [('App', 'Model'), ('Model', 'App')])],
         '''
def crossings(nodes, flows):
    return [(a, b) for a, b in flows if nodes[a] != nodes[b]]
''', 'Compare the zone of each end.', '<p>This is the first filter of every threat model: look hardest where control changes hands.</p>')
K.assign('plan', 'm', 'Build a remediation plan',
         '<p>Write <code>plan(findings, start_day)</code>. findings is a list of (id, severity) pairs, severity one of <code>"critical"</code>, <code>"high"</code>, <code>"medium"</code>, <code>"low"</code> with targets of 7, 30, 90 and 180 days. Return a list of (id, due_day) pairs where due_day = start_day + target, sorted by due_day and then by id.</p>',
         '''
def plan(findings, start_day):
    # your code here
    return []
''', [('plan([("F-2", "low"), ("F-1", "critical")], 0)', [('F-1', 7), ('F-2', 180)]),
      ('plan([("F-9", "high"), ("F-3", "high"), ("F-4", "medium")], 10)', [('F-3', 40), ('F-9', 40), ('F-4', 100)]),
      ('plan([], 5)', [])],
         '''
def plan(findings, start_day):
    target = {"critical": 7, "high": 30, "medium": 90, "low": 180}
    rows = [(fid, start_day + target[sev]) for fid, sev in findings]
    return sorted(rows, key=lambda r: (r[1], r[0]))
''', 'A dictionary of targets, then sort by a tuple key.', '<p>A plan sorted by due date is what the security reviewer wants to see on the weekly call.</p>')

K.must('Review flow', 'Questionnaire, evidence under NDA, architecture review, findings with severity, owner and date, sign off.')
K.must('Answer library', 'Approved answers with evidence, owner and review date. Say not yet with a dated plan, never invent a control.')
K.must('AI answers', 'Training, retention per store, ZDR, region, subprocessors, model version and injection controls, with clauses and numbers.')
K.must('Boundaries', 'Draw zones and flows, apply STRIDE where flows cross, and use the OWASP LLM list for the AI layer.')
K.must('Keys and secrets', 'Envelope encryption with a customer managed key. Secrets in a manager, scanned in CI, scrubbed from logs, traces and prompts.')

T = K.topic(
    slug='fd-secreview', topic='fd-secreview', step=(1, 'Networks, identity and reviews', 'fd-e1', 'Get through the network, the identity provider, the security review and the privacy rules.', 'Intermediate'),
    title='Passing the customer\u2019s security review', short='Security review', badge='4.3', minutes=55,
    lead='The field part of security reviews: run the questionnaire from an answer library, answer the new AI questions with numbers, draw the data flow and threat model it with STRIDE and the OWASP LLM list, offer customer managed keys and keep secrets out of code, logs and prompts.',
    desc='security review, security questionnaire, SIG, CAIQ, answer library, SOC 2, pen test, data flow diagram, trust boundary, STRIDE, OWASP Top 10 for LLM, CMK, BYOK, envelope encryption, secrets manager, secret scanning',
    summary='Pass the customer\u2019s security review: questionnaires, AI questions, threat models, customer keys and secrets handling.',
    keywords=['security review', 'questionnaire', 'STRIDE', 'CMK', 'secrets'],
    recap='<p>Answer honestly from a library with evidence, threat model every boundary crossing, and keep the customer in control of keys and secrets.</p>',
    added='2026-12-19')
