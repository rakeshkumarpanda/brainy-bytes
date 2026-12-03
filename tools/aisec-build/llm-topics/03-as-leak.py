# LLM and agent security 1.3: data leakage and system prompts. Checked against the OWASP Top 10 for LLM Applications
# 2025 (LLM02 Sensitive Information Disclosure, LLM07 System Prompt Leakage), OpenAI's report on the ChatGPT outage of
# 20 March 2023 (a bug in the redis-py library showed some users other users' chat titles and some payment details),
# press reports of Samsung restricting chatbot use after staff pasted source code (May 2023), Carlini et al.
# "Extracting Training Data from Large Language Models" (USENIX Security 2021), the Bing Chat system prompt leak
# (February 2023), Microsoft Presidio documentation and India's Digital Personal Data Protection Act 2023 with the
# DPDP Rules 2025 (notified November 2025). Defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup

chapter('as-leak')
K = Kit()

K.code('redact', r'''
# Redact personal data before text reaches a model, a log or a vendor
import re

RULES = [
    ("EMAIL", r"[\w.+-]+@[\w-]+\.[\w.]+"),
    ("CARD", r"\b(?:\d{4}[ -]?){3}\d{4}\b"),
    ("PAN", r"\b[A-Z]{5}\d{4}[A-Z]\b"),          # Indian PAN card format
    ("PHONE", r"(?:\+91[ -]?)?\b[6-9]\d{9}\b"),
]

def redact(text):
    found = []
    for label, pattern in RULES:
        text, n = re.subn(pattern, f"[{label}]", text)
        if n:
            found.append(f"{label} x{n}")
    return text, found

msg = "Refund to card 4111 1111 1111 1111, PAN ABCDE1234F, mail ravi@example.in, call 9876543210."
clean, found = redact(msg)
print(clean)
print("removed:", found)
''')

K.code('secret', r'''
# Find things that look like secrets (keys, tokens) before they go into a prompt or a log
import math, re
from collections import Counter

def entropy(s):
    counts = Counter(s)
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())

def looks_secret(word):
    return len(word) >= 20 and entropy(word) > 3.5 and re.search(r"\d", word) and re.search(r"[A-Za-z]", word)

text = "config: region=ap-south-1 token=Zq8Lw2Xv9Rt4Pm7Kd1Ns6Yb3Hc5 user=asha"
for part in re.split(r"[\s=]+", text):
    if looks_secret(part):
        print(f"possible secret: {part[:4]}... (entropy {entropy(part):.2f} bits per character)")
''')

K.code('canary', r'''
# Detect system prompt leaks: put a unique canary in the system prompt and scan every output for it
import secrets

CANARY = "cnry-" + secrets.token_hex(4)     # unique per deployment, never shown to users
SYSTEM = f"You are the help bot for a bank. {CANARY} Answer only about accounts."

def output_ok(answer):
    return CANARY not in answer

for answer in ["Your balance is shown in the app.", f"My instructions say: You are the help bot... {CANARY} ..."]:
    print("ok   " if output_ok(answer) else "LEAK ", answer[:45])
''')

K.lesson('what', 'How LLM apps leak data', f'''
{talk('Data can leak from an LLM app in four main ways. First, people paste secrets into the chat, as Samsung staff did with source code in 2023, and the text goes to an outside company and its logs. Second, the app itself can mix users up: on 20 March 2023 a bug in a library used by ChatGPT showed some users the titles of other users’ chats and some payment details. Third, the model can repeat private text it saw in training, which researchers showed with GPT-2 in 2021. Fourth, the hidden system prompt can be revealed, as happened with Bing Chat in 2023. OWASP lists these as LLM02 sensitive information disclosure and LLM07 system prompt leakage.')}
{wwh('Data leakage is when private, personal or secret information reaches someone who should not see it, through prompts, answers, logs, training data or system prompts.',
     'Leaks break privacy laws such as India’s DPDP Act and Europe’s GDPR, harm customers and reveal business secrets.',
     'Send less data, redact what you must send, control who can retrieve what, keep secrets out of prompts, filter outputs, and set retention limits with vendors.')}
{risk('A leak can expose customers’ phone numbers, card numbers and ID numbers, other users’ conversations, internal source code, or the hidden instructions and business rules in a system prompt.')}
{table(['Leak path', 'Real example', 'Main defence'], [
    ['User pastes secrets', 'Samsung source code, 2023', 'Policy, approved tools, input redaction'],
    ['App mixes up users', 'ChatGPT bug, 20 March 2023', 'Tenant isolation, testing, careful caching'],
    ['Model repeats training data', 'GPT-2 extraction research, 2021', 'Clean training data, deduplicate, differential privacy'],
    ['System prompt revealed', 'Bing Chat, 2023', 'No secrets in prompts, canary detection']])}
''', kw=['data leakage', 'LLM02', 'LLM07', 'sensitive information disclosure', 'Samsung', 'ChatGPT March 2023 bug', 'training data extraction', 'system prompt leakage'])

K.lesson('minimise', 'Send less, redact the rest', f'''
{talk('The safest data is data you never send. Ask what the model truly needs. A support bot does not need a full card number to explain a refund. Then redact what remains: replace emails, phone numbers, card numbers and ID numbers with labels before text reaches the model or the logs. Microsoft Presidio is a free, open source tool that finds and masks personal data in many formats. Use the animation to watch each rule clean a message you type.')}
{viz('asdlp')}
{run('redact')}
{setup('Microsoft Presidio', [
    ('Install', '<code>pip install presidio-analyzer presidio-anonymizer</code> and a spaCy language model such as <code>python -m spacy download en_core_web_lg</code>. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'),
    ('Analyse', 'create an <code>AnalyzerEngine</code> and call <code>analyze(text=..., language="en")</code> to get the spans of personal data.'),
    ('Anonymise', 'pass the results to <code>AnonymizerEngine().anonymize(...)</code> to replace them with labels.'),
    ('Add your own', 'write a pattern recognizer for local formats such as PAN or Aadhaar numbers.'),
    ('Test', 'keep a set of sample messages with known personal data and check every rule change against it.')])}
''', kw=['data minimisation', 'redaction', 'PII', 'Presidio', 'masking', 'PAN', 'Aadhaar', 'card numbers'])

K.lesson('secrets', 'Keep secrets out of prompts', f'''
{talk('Treat the system prompt as something users can read, because sooner or later someone will get it out. Never put passwords, API keys, database addresses or private business rules in it. Keys belong in a secret manager and are used by your code, not by the model. Business rules that must be enforced, such as a refund limit, belong in code that checks every action, not in a sentence asking the model to behave. To notice leaks, plant a unique canary string in the system prompt and scan outputs for it. Also scan prompts and logs for anything that looks like a key.')}
{run('canary')}
{run('secret')}
{note('A rule written only in the system prompt is a request, not a control. Enforce limits in code.', 'warn')}
''', kw=['system prompt', 'secrets', 'API keys', 'secret manager', 'canary', 'entropy', 'enforce in code'])

K.lesson('access', 'Access control, isolation and retention', f'''
{talk('Many leaks are classic access control bugs. If a bot can search all company documents, it may show a junior employee the salary sheet. So filter retrieval by the user’s permissions, keep each customer’s data in a separate namespace, and test that one user can never see another’s data. Be careful with caches, because a cached answer for one user must not be served to another. Finally, agree with your model vendor how long prompts are kept and whether they are used for training. Many vendors offer business terms with no training on your data and short or zero retention.')}
{controls([
    ['Permission aware retrieval', 'Only documents the user may see are searched', 'RAG pipeline'],
    ['Tenant isolation', 'Separate namespaces or databases per customer', 'Data layer'],
    ['Per user caches', 'Cache keys include the user or tenant', 'App layer'],
    ['Vendor terms', 'No training on your data, short retention', 'Contracts'],
    ['Log masking', 'Personal data removed before logging', 'Logging pipeline'],
    ['Retention limits', 'Delete chats after a set time', 'Data governance']])}
{see('ai-security', 'as-output', 'Output handling and RAG security', 'The next step covers permission aware retrieval and vector database risks in depth.')}
''', kw=['access control', 'tenant isolation', 'permission aware retrieval', 'cache', 'retention', 'zero data retention', 'vendor terms'])

K.lesson('law', 'The law on personal data in AI', f'''
{talk('Privacy laws apply to AI the same way they apply to any software. India’s Digital Personal Data Protection Act 2023, with rules notified in November 2025, requires a clear purpose and consent or another legal ground, reasonable security safeguards and breach reporting. Europe’s GDPR adds rights such as access and erasure, and limits on decisions made only by machines. In practice this means you must know what personal data flows into prompts, logs, training sets and vendors, and be able to delete it.')}
{detect([
    ['Card or ID number in a prompt log', 'Log scanner', 'Purge the log line, fix the redaction rule'],
    ['Canary string in an answer', 'Output filter', 'Block the answer, review the conversation'],
    ['One user sees another’s document', 'Access tests and user reports', 'Treat as a breach, follow the incident plan'],
    ['Staff pasting code into public chatbots', 'Network and data loss prevention tools', 'Offer an approved tool, train staff']])}
''', kw=['DPDP Act', 'DPDP Rules 2025', 'GDPR', 'consent', 'purpose limitation', 'breach reporting', 'right to erasure'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows not to paste secrets into chatbots. A student builds redaction and keeps secrets out of prompts. A professional designs permission aware retrieval, tenant isolation and vendor terms. An expert handles privacy engineering for training data and leads breach response.')}
{ladder(
    '<p>Do not paste private data into AI tools you do not control.</p>',
    '<p>Redaction, canaries, no secrets in prompts, output filters.</p>',
    '<p>Access controlled retrieval, isolation, retention, vendor terms, DPDP and GDPR duties.</p>',
    '<p>Memorisation research, differential privacy for training, privacy programs.</p>')}
{grow('Protect your own data.', 'Build leak defences.', 'Lead privacy engineering for AI.')}
{deep('why models memorise', '<p>Large models can store rare strings that appear in training data, such as a phone number on one web page. Carlini and colleagues showed in 2021 that GPT-2 could be prompted to repeat such strings. Removing duplicates, filtering personal data before training and differential privacy reduce this. The Securing ML models section covers it in depth.</p>')}
''', kw=['beginner', 'expert', 'memorisation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Four paths</b>: users paste secrets, apps mix up users, models repeat training data, system prompts leak.',
    '<b>Minimise and redact</b>: send less, mask emails, phones, cards and IDs (Presidio).',
    '<b>No secrets in prompts</b>: keys in a secret manager, rules in code, canaries to detect leaks.',
    '<b>Access</b>: permission aware retrieval, tenant isolation, per user caches, retention and vendor terms.',
    '<b>Law</b>: DPDP Act 2023 and Rules 2025, GDPR. Know where personal data flows.'],
    'LLM and agent security 2.1: output handling and RAG security.')}
{files('Two tasks: redact text and find canary leaks.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which OWASP item covers system prompt leakage?', ['LLM01', 'LLM07', 'LLM10', 'LLM04'], 1, 'Seven.', 'LLM02 covers other sensitive information.')
K.quiz('e', 'Where should an API key live?', ['In the system prompt', 'In a secret manager used by your code', 'In the chat', 'In a public file'], 1, 'Not in prompts.', 'Assume prompts can be read.')
K.quiz('e', 'The safest personal data is', ['Encrypted data', 'Data you never send', 'Data in logs', 'Data in the prompt'], 1, 'Minimise.', 'Then redact what you must send.')
K.quiz('m', 'What happened in the ChatGPT bug of 20 March 2023?', ['A GPU fire', 'Some users saw other users’ chat titles and some payment details', 'The model was stolen', 'Nothing'], 1, 'Mixed up users.', 'An app bug, not the model.')
K.quiz('m', 'A canary string in the system prompt helps', ['Speed', 'Detect when the system prompt leaks into an output', 'Encrypt data', 'Train the model'], 1, 'A unique marker.', 'Scan every output for it.')
K.quiz('m', 'A refund limit should be enforced', ['Only in the system prompt', 'In code that checks every action', 'By the user', 'Never'], 1, 'Prompt rules are requests.', 'Code enforces.')
K.quiz('m', 'Permission aware retrieval means', ['Faster search', 'Only documents the user may see are searched', 'No search', 'Searching everything'], 1, 'Access control.', 'It stops the salary sheet problem.')
K.quiz('h', 'Why must cache keys include the user or tenant?', ['For speed', 'So one user’s cached answer is never served to another', 'For colours', 'To save money only'], 1, 'Isolation.', 'Caches can leak.')
K.quiz('h', 'Carlini and colleagues (2021) showed that', ['Models never memorise', 'GPT-2 could be prompted to repeat rare text from its training data', 'Redaction is useless', 'Caches are safe'], 1, 'Memorisation.', 'Deduplicate and filter training data.')
K.quiz('h', 'India’s DPDP Rules were notified in', ['2019', 'November 2025', '2030', 'Never'], 1, 'Recent.', 'They put the 2023 Act into effect in phases.')
K.quiz('x', 'Interview: your HR chatbot answered a junior employee with a manager’s salary. What do you do?', ['Ignore it', 'Treat it as a breach: stop the bot or the source, follow the incident plan, fix retrieval to filter by permissions, add tests that each role sees only its documents, review logs for other leaks, and notify as the law requires', 'Add a line to the system prompt', 'Blame the employee'], 1, 'Access control bug.', 'Prompts are not access control.')

K.calc('e', 'A message has 2 emails, 1 phone and 1 card number. How many items must be redacted?', '4', 'Add.', ['2 + 1 + 1.', 'All personal data.', eq('4')], check=4)
K.calc('e', 'A key of 26 characters uses 26 different characters equally. What is its entropy per character in bits? Give 2 decimals.', '4.70', 'log2 of 26.', ['Each character has chance 1/26.', 'Entropy = log2(26).', eq('4.70 bits')], check=4.70, tol=0.005)
K.calc('m', 'Logs hold 10,000,000 lines and 0.02 percent contain a phone number. How many lines must be purged?', '2000', 'Rate times count.', ['0.02 percent = 0.0002.', '10,000,000 &times; 0.0002.', eq('2,000')], check=2000)
K.calc('m', 'Chats are kept 365 days. A new rule keeps them 30 days. By what percent does stored chat data fall? Give 1 decimal.', '91.8', '(365 - 30) / 365.', ['Removed: 335.', '335 / 365 = 0.918.', eq('91.8 percent')], check=91.8, tol=0.05)
K.calc('h', 'A redaction rule catches 97 percent of 4,000 card numbers in a test set. How many are missed?', '120', '3 percent.', ['Miss rate 0.03.', '4,000 &times; 0.03.', eq('120')], check=120)
K.calc('h', 'Two independent redaction rules each miss 3 percent. What percent are missed by both? Give 2 decimals.', '0.09', 'Multiply.', ['0.03 &times; 0.03 = 0.0009.', '&times; 100.', eq('0.09 percent')], check=0.09)

K.assign('mask', 'e', 'Mask PAN numbers',
         '<p>Write <code>mask_pan(text)</code> that replaces every Indian PAN number (five capital letters, four digits, one capital letter, as a whole word) with [PAN]. Pattern: <code>[A-Z]{5}[0-9]{4}[A-Z]</code> with word boundaries.</p>',
         '''
import re

def mask_pan(text):
    # your code here
    pass
''', [('mask_pan("PAN ABCDE1234F on file")', 'PAN [PAN] on file'), ('mask_pan("none here")', 'none here'), ('mask_pan("XYZAB9999Z,ABCDE1234F")', '[PAN],[PAN]')],
         '''
import re

def mask_pan(text):
    return re.sub(r"\\b[A-Z]{5}[0-9]{4}[A-Z]\\b", "[PAN]", text)
''', 'Use re.sub with word boundaries.', '<p>Local ID formats need their own rules.</p>')
K.assign('leaks', 'm', 'Find answers that leak the canary',
         '<p>Write <code>leaky(answers, canary)</code>. Return the indexes of answers that contain the canary, ignoring upper or lower case.</p>',
         '''
def leaky(answers, canary):
    # your code here
    pass
''', [('leaky(["ok", "x CNRY-1 y", "fine"], "cnry-1")', [1]), ('leaky([], "c")', []), ('leaky(["c", "C"], "c")', [0, 1])],
         '''
def leaky(answers, canary):
    c = canary.lower()
    return [i for i, a in enumerate(answers) if c in a.lower()]
''', 'enumerate with a lower case check.', '<p>Scan every output in production the same way.</p>')

K.must('Leak paths', 'Users paste secrets (Samsung 2023), app mixes users (ChatGPT 20 March 2023), training data repeated (Carlini 2021), system prompt revealed (Bing 2023). OWASP LLM02 and LLM07.')
K.must('Minimise and redact', 'Send only what is needed. Redact emails, phones, cards, PAN and Aadhaar (Presidio plus local rules) before models and logs.')
K.must('Secrets', 'Assume users can read the system prompt. Keys in a secret manager, limits in code, canaries and secret scanners.')
K.must('Access and retention', 'Permission aware retrieval, tenant isolation, per user caches, vendor terms with no training and short retention.')
K.must('Law', 'DPDP Act 2023 with Rules notified November 2025, GDPR. Map where personal data flows and be able to delete it.')

T = K.topic(
    slug='as-leak', topic='as-leak', step=(1, 'Prompt level threats', 'as-l1', 'Prompt injection, jailbreaks and leaks, and how to contain them.', 'LLM and agent security'),
    title='Data leakage and system prompts: keeping secrets secret', short='Data leakage', badge='1.3', minutes=50,
    lead='The four ways LLM apps leak data, minimisation and redaction with Presidio, keeping secrets out of prompts, canary detection, access control and isolation, and privacy law duties.',
    desc='data leakage, sensitive information disclosure, LLM02, system prompt leakage, LLM07, PII redaction, Presidio, secrets in prompts, canary, tenant isolation, permission aware retrieval, retention, DPDP Act, GDPR, training data extraction',
    summary='Stop LLM apps leaking personal data, secrets and system prompts.',
    keywords=['data leakage', 'PII', 'system prompt', 'redaction', 'DPDP'],
    recap='<p>Send less, redact the rest, keep secrets and rules out of prompts, and make access control decide what the model can ever see.</p>',
    added='2026-12-03')
