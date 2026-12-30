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
<h3>The secret in the lift</h3>
<p>Two employees are riding in the lift and talking about a salary. In the corner stands a visitor who is looking at their phone. Nobody has broken in, nobody has cracked a password. The secret has simply been spoken aloud in the wrong place.</p>
<p>Most leaks with AI are of this kind. Let us go through the four most important ways, each with a real case.</p>
<p>People paste it in themselves. In spring 2023 employees of Samsung gave a public chatbot source code from the company so that it would find a mistake. It was meant well and it was practical. The text was now lying on the computers of another company.</p>
<p>The application mixes people up. On 20 March 2023 some users of ChatGPT saw the titles of other people&rsquo;s conversations, and for a small number payment details were visible as well. The cause was a mistake in an auxiliary library. The model itself had nothing to do with it.</p>
<p>The model remembers. In 2021 researchers showed that GPT-2 could recite pieces from its training data word for word, among them names and telephone numbers. It had not been asked to learn them by heart. It happens by itself, above all with things that appeared many times.</p>
<p>The instructions become known. In February 2023 a student brought Bing Chat to give away its hidden instructions, including its internal name.</p>
{table(['Leak path', 'Real example', 'Main defence'], [
    ['User pastes secrets', 'Samsung source code, 2023', 'Policy, approved tools, input redaction'],
    ['App mixes up users', 'ChatGPT bug, 20 March 2023', 'Tenant isolation, testing, careful caching'],
    ['Model repeats training data', 'GPT-2 extraction research, 2021', 'Clean training data, deduplicate, differential privacy'],
    ['System prompt revealed', 'Bing Chat, 2023', 'No secrets in prompts, canary detection']])}
<p>Four ways, four different protections. If somebody says &ldquo;We have encryption&rdquo;, then this helps against none of the four. In each of these cases the data went to where it went by way of the permitted path.</p>
{wwh('Data leakage is when private, personal or secret information reaches someone who should not see it, through prompts, answers, logs, training data or system prompts.',
     'Leaks break privacy laws such as India’s DPDP Act and Europe’s GDPR, harm customers and reveal business secrets.',
     'Send less data, redact what you must send, control who can retrieve what, keep secrets out of prompts, filter outputs, and set retention limits with vendors.')}
{risk('A leak can expose customers’ phone numbers, card numbers and ID numbers, other users’ conversations, internal source code, or the hidden instructions and business rules in a system prompt.')}
<h3>Think of the log as well</h3>
<p>There is a fifth place that hardly anybody thinks of. Nearly every application writes down what was asked and answered, so that one can look for mistakes later. This log often lies there for years, and many people may read it. A customer who types in their card number today has it lying in there until 2029, although the model has long forgotten it. When you look for leaks, look there first.</p>
''', kw=['data leakage', 'LLM02', 'LLM07', 'sensitive information disclosure', 'Samsung', 'ChatGPT March 2023 bug', 'training data extraction', 'system prompt leakage'])

K.lesson('minimise', 'Send less, redact the rest', f'''
<h3>What you do not have, nobody can steal</h3>
<p>If you lend somebody your car, you take the letters from the glove compartment beforehand. You do not trust them less. They simply do not need the letters.</p>
<p>Ask this question of every piece of data that goes to a model: does it need this in order to answer? A customer writes, &ldquo;Where is my refund?&rdquo; and with it their card number, their date of birth and their address. For the answer the model needs the order number and nothing else.</p>
<p>What is left over is blacked out. In the text there is then &ldquo;[CARD]&rdquo; instead of the number. The model still understands the sentence perfectly: &ldquo;Refund to card [CARD].&rdquo; It does not need to know which card.</p>
{viz('asdlp')}
<p>In the animation you can watch a message being cleaned rule by rule. Five rules, each looks for a pattern: an e-mail address has an at sign in the middle, a card number has 16 digits, a PAN has five letters, four digits and one letter. In the end 5 things have been replaced. Now remove the tick at the telephone rule and play it again. The number remains, and nothing gives a warning. This is the nature of such rules: they only find what somebody thought of. A gap is silent.</p>
<p>After that type in a sentence of your own. Try writing a telephone number in words, &ldquo;nine eight seven six&rdquo;. The rules do not see it.</p>
{run('redact')}
<p>The program does the same and counts at the end: one of each kind. This count is useful in operation. If suddenly 300 cards a day are being blacked out where before there were 10, then something has changed in your form, and people are typing in something that you do not want to have at all.</p>
<h3>Order matters</h3>
<p>There is a small trap. An Aadhaar number has 12 digits, a card 16. If the rule for 12 digits comes first, it can take the first twelve digits of a card number and leave four over. So the longer pattern comes first. Such things can only be found by testing with examples, and this is why you should keep a collection of messages for which you know what has to come out.</p>
{setup('Microsoft Presidio', [
    ('Install', '<code>pip install presidio-analyzer presidio-anonymizer</code> and a spaCy language model such as <code>python -m spacy download en_core_web_lg</code>. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'),
    ('Analyse', 'create an <code>AnalyzerEngine</code> and call <code>analyze(text=..., language="en")</code> to get the spans of personal data.'),
    ('Anonymise', 'pass the results to <code>AnonymizerEngine().anonymize(...)</code> to replace them with labels.'),
    ('Add your own', 'write a pattern recognizer for local formats such as PAN or Aadhaar numbers.'),
    ('Test', 'keep a set of sample messages with known personal data and check every rule change against it.')])}
<p>Patterns alone do not recognise names. &ldquo;Meera called yesterday&rdquo; contains no digits. Presidio therefore uses a language model of its own in addition, which recognises names and places from the context. It makes mistakes in both directions: &ldquo;Rose&rdquo; can be a person or a flower. For most purposes this is good enough. For patient files, somebody should check samples as well.</p>
''', kw=['data minimisation', 'redaction', 'PII', 'Presidio', 'masking', 'PAN', 'Aadhaar', 'card numbers'])

K.lesson('secrets', 'Keep secrets out of prompts', f'''
<h3>The note under the doormat</h3>
<p>Many people hide a spare key under the doormat. It is a secret, but a secret that every burglar knows. The system prompt is this doormat. This is the hidden instruction that your program puts before every conversation. People write into it: &ldquo;You are a friendly helper. The discount code is SAVE30. The password for the database is...&rdquo;</p>
<p>Assume that every user can read it. Sooner or later somebody will bring the bot to recite it. So everything in it must be such that it would not matter if it were in the newspaper.</p>
<p>Where do the real secrets go? Keys belong in a vault for secrets, and only your program fetches them. The model says &ldquo;Look up order 4711&rdquo;, your program looks it up with the key, and gives the result back. The model never sees the key. It cannot give away what it does not know.</p>
<p>And rules belong in the code. &ldquo;Refunds only up to 2,000 rupees&rdquo; in the instruction is a request. In the program it is one line, <code>if amount &gt; 2000: refuse</code>, and nobody can talk it out of that.</p>
{note('A rule written only in the system prompt is a request, not a control. Enforce limits in code.', 'warn')}
{run('canary')}
<p>Here is a canary again, as in the chapter on prompt injection, this time for a different purpose. In the instructions there is a meaningless word that occurs nowhere else in the world. Before each answer goes out, a program looks for this word. In the output the first answer is fine. The second begins with &ldquo;My instructions say&rdquo;, and there is the word in it: LEAK. You do not know from this how it happened. But you know that it happened, when, and in which conversation.</p>
{run('secret')}
<h3>How does one recognise a key</h3>
<p>A key looks different from a word. &ldquo;refrigerator&rdquo; is long, but certain letters come up several times. A real key is thrown together at random. This disorder can be measured, and the measure is called entropy. Its formula, in words: for each character you look at how often it occurs, and the more evenly everything is distributed, the higher the number.</p>
<p>In the example the text has 27 characters, all different. Then the entropy is log<sub>2</sub> 27 = 4.75 bits per character, and this is just what the program prints. An English word is mostly between 2 and 3.5. From 3.5 upwards and with at least 20 characters, with both digits and letters, the program sounds the alarm. It shows only the first four characters. That is no accident. A detector that writes the whole key into the log would itself be a leak.</p>
''', kw=['system prompt', 'secrets', 'API keys', 'secret manager', 'canary', 'entropy', 'enforce in code'])

K.lesson('access', 'Access control, isolation and retention', f'''
<h3>The helpful archivist</h3>
<p>A company has an archivist who knows every folder. If somebody asks, they fetch it. They are friendly and quick, and they ask nobody whether they are allowed to see it. On his third day the intern asks, &ldquo;What do the managers earn?&rdquo; and receives the list.</p>
<p>Many chatbots for company documents are this archivist. For convenience they were given access to everything. The model does not know what is confidential. It sees text and sums it up.</p>
<p>You cannot repair this in the instructions. &ldquo;Do not give away any salaries&rdquo; is once more a request. You repair it one step earlier: the search looks only in those documents that the person asking may open themselves. What the model never sees, it cannot give away.</p>
{controls([
    ['Permission aware retrieval', 'Only documents the user may see are searched', 'RAG pipeline'],
    ['Tenant isolation', 'Separate namespaces or databases per customer', 'Data layer'],
    ['Per user caches', 'Cache keys include the user or tenant', 'App layer'],
    ['Vendor terms', 'No training on your data, short retention', 'Contracts'],
    ['Log masking', 'Personal data removed before logging', 'Logging pipeline'],
    ['Retention limits', 'Delete chats after a set time', 'Data governance']])}
<h3>The trap with the memory</h3>
<p>There is a mistake that even experienced people make. Answers cost money, so you store them. If somebody asks the same thing again, the stored one comes. In English this is called a cache. Ana asks, &ldquo;How many days of holiday do I have left?&rdquo; The answer is 12. A minute later Ben asks exactly the same question, word for word, and receives: 12.</p>
<p>Nobody attacked anything. The key under which the answer was stored was the question and not the question together with the person. The remedy is a single line, and you have to think of it: the name of the user belongs in the key. For anything personal it is better not to store at all.</p>
<p>This also is a good test to write down: two test users ask the same questions one after the other, and the program checks that nothing of the one turns up with the other. Let it run every night.</p>
<h3>What does the provider do with it</h3>
<p>When your texts go to a provider, three questions belong in the contract. How long do you keep them? Do you use them for training? In which country are they? With many providers the answers for business customers are different from those for the free version. So do not go by the general reputation but by the sentence in your own contract.</p>
{see('ai-security', 'as-output', 'Output handling and RAG security', 'The next step covers permission aware retrieval and vector database risks in depth.')}
''', kw=['access control', 'tenant isolation', 'permission aware retrieval', 'cache', 'retention', 'zero data retention', 'vendor terms'])

K.lesson('law', 'The law on personal data in AI', f'''
<h3>The letter from the authority</h3>
<p>Suppose a customer writes: &ldquo;Please delete everything that you have about me.&rdquo; In an ordinary database this is one command. With AI you have to look in five places: the database, the log of the conversations, the stored answers, the search index, and perhaps a collection of examples with which somebody wanted to improve the model.</p>
<p>If you do not know where personal data lie, you cannot keep any law on data protection, no matter which one. So the drawing with the arrows from the chapter on threat models is worth its weight in gold here as well.</p>
<p>In India the Digital Personal Data Protection Act of 2023 applies, and its rules were published in November 2025, with transitional periods. Its core: you need a clear purpose and as a rule consent, you have to protect the data in a reasonable way, and you have to report it if something gets out. In Europe the GDPR applies, with rights to information and deletion, and with the rule that important decisions must not simply be made by a machine alone. Many other countries have something similar. This chapter is no legal advice. In a serious case ask somebody who does this for a living.</p>
{detect([
    ['Card or ID number in a prompt log', 'Log scanner', 'Purge the log line, fix the redaction rule'],
    ['Canary string in an answer', 'Output filter', 'Block the answer, review the conversation'],
    ['One user sees another’s document', 'Access tests and user reports', 'Treat as a breach, follow the incident plan'],
    ['Staff pasting code into public chatbots', 'Network and data loss prevention tools', 'Offer an approved tool, train staff']])}
<p>For the first three rows there is something in common: whoever sees the sign must know what they do in the next hour. Whom do I call? What do I switch off? By when does it have to be reported? Write this down on a quiet day. With some laws the clock starts to run from the moment at which you notice it.</p>
<p>And the last row reminds us of Samsung. A ban alone does not help. People use such tools because they are really helpful. If you give them an approved one that is just as good, then they will stop using the other one by themselves.</p>
''', kw=['DPDP Act', 'DPDP Rules 2025', 'GDPR', 'consent', 'purpose limitation', 'breach reporting', 'right to erasure'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Do not paste private data into AI tools you do not control.</p>',
    '<p>Redaction, canaries, no secrets in prompts, output filters.</p>',
    '<p>Access controlled retrieval, isolation, retention, vendor terms, DPDP and GDPR duties.</p>',
    '<p>Memorisation research, differential privacy for training, privacy programs.</p>')}
{grow('Protect your own data.', 'Build leak defences.', 'Lead privacy engineering for AI.')}
{deep('why models memorise', '<p>Large models can store rare strings that appear in training data, such as a phone number on one web page. Carlini and colleagues showed in 2021 that GPT-2 could be prompted to repeat such strings. Removing duplicates, filtering personal data before training and differential privacy reduce this. The Securing ML models section covers it in depth.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We use a large, well-known provider, so our data are safe.&rdquo; The provider looks after its own house. Whether your bot shows Ben what belongs to Ana is decided by your own code. Whether a password is in the instructions is decided by you. Of the four ways at the beginning of this chapter three lie wholly or partly on your side of the fence.</p>
''', kw=['beginner', 'expert', 'memorisation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through the four ways once more and say for each where it could happen in your own project. Do not forget the log. If you find a place, then black out the first field today. It is the quickest improvement in this entire subject.</p>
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
