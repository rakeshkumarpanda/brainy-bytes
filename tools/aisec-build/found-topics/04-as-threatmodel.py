# Foundations 2.2: threat modelling AI systems. Checked against Adam Shostack's four question frame ("What are we
# working on? What can go wrong? What are we going to do about it? Did we do a good job?"), Microsoft's STRIDE model,
# Microsoft's "Threat Modeling AI/ML Systems and Dependencies" guidance, OWASP Threat Dragon and the Microsoft Threat
# Modeling Tool, Google's Secure AI Framework (SAIF, June 2023), MITRE ATLAS v5.1.0 and the OWASP Top 10 for LLM
# Applications 2025. This chapter is about defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, setup

chapter('as-threatmodel')
K = Kit()

K.code('stride', r'''
# STRIDE for each part of a small RAG chatbot: which threats apply, and one defence for each
STRIDE = {
    "S": ("Spoofing", "strong login for users and services"),
    "T": ("Tampering", "sign documents and model files, check hashes"),
    "R": ("Repudiation", "keep tamper evident logs of prompts and tool calls"),
    "I": ("Information disclosure", "access control on documents, output filters"),
    "D": ("Denial of service", "rate limits and token caps"),
    "E": ("Elevation of privilege", "least privilege tools, human approval"),
}
parts = {
    "user": "S R",
    "document store": "T I",
    "LLM": "T I D",
    "tool: send email": "E R",
}
for part, letters in parts.items():
    print(part)
    for L in letters.split():
        name, fix = STRIDE[L]
        print(f"   {name:24s} -> {fix}")
''')

K.code('boundary', r'''
# Find every data flow that crosses a trust boundary: those are where checks must go
zone = {"user": "internet", "web page": "internet", "app": "company", "LLM API": "vendor", "vector DB": "company"}
flows = [("user", "app"), ("app", "LLM API"), ("web page", "app"), ("app", "vector DB"), ("LLM API", "app")]
for a, b in flows:
    cross = zone[a] != zone[b]
    print(f"{a:9s} -> {b:9s} {'CROSSES ' + zone[a] + ' to ' + zone[b] if cross else 'same zone'}")
print("checks needed:", sum(zone[a] != zone[b] for a, b in flows))
''')

K.code('rank', r'''
# Rank threats with likelihood x impact and say who owns each fix
threats = [
    ("indirect prompt injection from web pages", 4, 4, "app team"),
    ("vector DB returns another tenant's files", 2, 5, "platform team"),
    ("model API key leaked in logs", 2, 4, "security team"),
    ("token flood runs up cost", 3, 3, "platform team"),
]
for name, l, i, owner in sorted(threats, key=lambda t: -t[1] * t[2]):
    print(f"{l * i:3d}  {name:42s} owner: {owner}")
''')

K.lesson('what', 'What a threat model is', f'''
{talk('A threat model is a simple, written answer to four questions, popularised by the security author Adam Shostack. What are we working on? What can go wrong? What are we going to do about it? Did we do a good job? You answer them with a drawing of the system, a list of threats, the defences you chose, and a check afterwards. It is done at the design stage, when changes are cheap, and repeated when the system changes. For AI, the drawing must include data sources, the model, prompts, documents the model reads, and any tools it can use.')}
{wwh('A threat model is a drawing of a system plus a list of what could go wrong at each part, with the chosen defences.',
     'It finds problems while they are still cheap to fix, and it shows auditors and laws that risks were considered.',
     'Draw the data flows, mark trust boundaries, apply STRIDE and AI specific lists to each part, rank the threats, assign owners, and review after changes.')}
{scene('planning a school trip', '<p>Before a school trip, teachers ask: where are we going, what could go wrong (a child gets lost, rain, a food allergy), what will we do (buddy pairs, raincoats, a list of allergies), and afterwards, did it work? That is a threat model.</p>')}
''', kw=['threat model', 'four questions', 'Adam Shostack', 'design review', 'secure by design'])

K.lesson('draw', 'Draw the system: data flows and trust boundaries', f'''
{talk('Start with a data flow diagram. Draw boxes for each part, such as the user, the app, the language model, the vector database and any tools. Draw arrows for data moving between them. Then draw trust boundaries, which are lines between zones you trust differently, such as the internet, your company network and an outside model vendor. Every arrow that crosses a trust boundary is a place where checks are needed. For AI, remember a sneaky arrow: content the model reads, such as a web page or an email, comes from outside even if it arrives through your own app.')}
{viz('asstride')}
{run('boundary')}
{note('Any text a language model reads is an input. Draw an arrow for every document, web page, email and tool result, not only for what the user types.', 'warn')}
''', kw=['data flow diagram', 'trust boundary', 'DFD', 'zones', 'external content', 'indirect input'])

K.lesson('stride', 'STRIDE for AI systems', f'''
{talk('STRIDE is a checklist from Microsoft. Each letter is a kind of threat. Spoofing is pretending to be someone else. Tampering is changing data or code. Repudiation is doing something and denying it later because there is no record. Information disclosure is leaking data. Denial of service is making the system unavailable. Elevation of privilege is getting more power than you should. For AI each letter has a new form. Tampering includes poisoned data and prompt injection. Information disclosure includes a model repeating private training data. Elevation of privilege includes an agent using a powerful tool because injected text told it to.')}
{table(['Letter', 'Threat', 'AI form', 'Defence'], [
    ['S', 'Spoofing', 'Fake user, fake service, deepfake voice', 'Strong authentication, verify by second channel'],
    ['T', 'Tampering', 'Poisoned data, swapped model file, prompt injection', 'Signatures, hashes, input isolation'],
    ['R', 'Repudiation', 'No record of what the agent did', 'Tamper evident logs of prompts and tool calls'],
    ['I', 'Information disclosure', 'Model leaks training data or other users’ documents', 'Access control, data minimisation, output filters'],
    ['D', 'Denial of service', 'Huge prompts, endless agent loops', 'Rate limits, token caps, step limits'],
    ['E', 'Elevation of privilege', 'Agent misuses a tool after injection', 'Least privilege, allow lists, human approval']])}
{run('stride')}
''', kw=['STRIDE', 'spoofing', 'tampering', 'repudiation', 'information disclosure', 'denial of service', 'elevation of privilege'])

K.lesson('ai', 'Add AI specific checklists', f'''
{talk('STRIDE is a good start but it does not name every AI problem. So defenders add the AI lists. For each part of the drawing, ask which MITRE ATLAS techniques and which OWASP LLM or Agentic risks apply. Google’s Secure AI Framework, called SAIF, published in June 2023, is another useful map of risks and controls across the AI lifecycle. Also add responsible AI questions that are not about attackers at all: could this part treat a group unfairly, could it invent facts, and who can a user appeal to?')}
{table(['Part of the drawing', 'Extra AI questions'], [
    ['Training data', 'Where did it come from? Could it be poisoned? Does it contain personal data? Is it balanced?'],
    ['Model file', 'Is it from a trusted source? Is it in a safe format? Is it signed?'],
    ['Prompt and system prompt', 'Could text change the instructions? Are there secrets in it?'],
    ['Retrieved documents', 'Can a user see only what they are allowed to? Could a document carry instructions?'],
    ['Tools', 'What is the worst action? Is there an allow list and approval?'],
    ['Output', 'Is it escaped before use in web pages, SQL or shell? Could it be wrong or unfair?']])}
{see('ai-security', 'as-inject', 'Prompt injection defence', 'The next section takes the prompt and document questions much deeper.')}
''', kw=['MITRE ATLAS mapping', 'OWASP LLM', 'SAIF', 'Secure AI Framework', 'responsible AI questions'])

K.lesson('rank', 'Rank, own and track', f'''
{talk('A threat list is only useful if the most important items get fixed. Score each threat with likelihood times impact, give it an owner and a due date, and track it like any other bug. Write down threats you decide to accept, and who accepted them. Repeat the model when the system changes, for example when an agent gets a new tool or the app starts reading a new kind of document. Free tools such as OWASP Threat Dragon and the Microsoft Threat Modeling Tool help draw and keep the model.')}
{run('rank')}
{setup('OWASP Threat Dragon', [
    ('Download', 'the desktop app for Windows, macOS or Linux from the project’s GitHub releases page, or use the web version.'),
    ('New model', 'choose a STRIDE diagram and add a process box for your app and a store box for the vector database.'),
    ('Boundaries', 'drag a trust boundary between the internet and your app, and another before the model vendor.'),
    ('Threats', 'click each part and add threats with a status, a score and a mitigation.'),
    ('Save', 'the model as JSON in the same repository as the code, so it is reviewed with every change.')])}
''', kw=['risk ranking', 'owner', 'accepted risk', 'Threat Dragon', 'Microsoft Threat Modeling Tool', 'living threat model'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can answer the four questions for a small app. A student draws flows and trust boundaries and applies STRIDE. A professional adds ATLAS and OWASP, ranks, assigns owners and keeps the model current. An expert builds threat modelling into the company’s design process and trains others.')}
{ladder(
    '<p>What are we building, what can go wrong, what will we do, did it work.</p>',
    '<p>Data flow diagrams, trust boundaries and STRIDE.</p>',
    '<p>ATLAS, OWASP and SAIF mapping, ranking, owners, accepted risks, living models.</p>',
    '<p>Threat modelling programs, patterns for agent platforms, and training other teams.</p>')}
{grow('Ask the four questions.', 'Model one AI app.', 'Run threat modelling at scale.')}
{deep('attack trees', '<p>An attack tree puts the attacker’s goal at the top and the ways to reach it as branches. Defenders use it to find the cheapest branch for an attacker and put a control there. The Cybersecurity subject has a full chapter on risk with attack trees.</p>')}
''', kw=['beginner', 'expert', 'attack tree'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Four questions</b>: what are we working on, what can go wrong, what will we do, did we do a good job.',
    '<b>Draw</b>: data flows and trust boundaries. Any text the model reads is an input.',
    '<b>STRIDE</b>: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege, each with an AI form.',
    '<b>AI lists</b>: ATLAS, OWASP LLM and Agentic, SAIF, plus fairness and misinformation questions.',
    '<b>Rank and own</b>: likelihood times impact, owners, accepted risks, update on change.'],
    'LLM and agent security 1.1: prompt injection defence.')}
{files('Two tasks: find boundary crossings and map STRIDE.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The first threat modelling question is', ['How much does it cost', 'What are we working on', 'Who is to blame', 'Which cloud'], 1, 'Shostack.', 'Then what can go wrong.')
K.quiz('e', 'The T in STRIDE stands for', ['Testing', 'Tampering', 'Tokens', 'Training'], 1, 'Changing things.', 'Poisoned data is an AI form of tampering.')
K.quiz('e', 'A trust boundary is', ['A firewall brand', 'A line between zones you trust differently', 'A model layer', 'A password'], 1, 'Zones.', 'Checks go where flows cross it.')
K.quiz('m', 'Why draw an arrow for a web page the model reads?', ['It looks nice', 'It is outside input that could carry instructions', 'Web pages are always safe', 'For speed'], 1, 'Indirect input.', 'This is how indirect prompt injection gets in.')
K.quiz('m', 'An agent using a powerful tool after injected text is which STRIDE threat?', ['Spoofing', 'Elevation of privilege', 'Repudiation', 'Denial of service'], 1, 'More power than intended.', 'Least privilege and approval defend it.')
K.quiz('m', 'Repudiation is defended by', ['Faster GPUs', 'Tamper evident logs of prompts and tool calls', 'Bigger prompts', 'Removing logs'], 1, 'Proof of who did what.', 'Logs must hide personal data.')
K.quiz('m', 'Google’s Secure AI Framework is called', ['SAFE', 'SAIF', 'STRIDE', 'SOC'], 1, 'June 2023.', 'It maps risks and controls across the AI lifecycle.')
K.quiz('h', 'When should a threat model be updated?', ['Never', 'When the system changes, such as a new tool or data source', 'Only yearly', 'Only after an attack'], 1, 'Living document.', 'Keep it with the code.')
K.quiz('h', 'An accepted risk should be', ['Ignored', 'Written down with who accepted it and why', 'Hidden', 'Deleted'], 1, 'Accountability.', 'Auditors look for this.')
K.quiz('h', 'Which question is a responsible AI addition to a threat model?', ['Which port is open', 'Could this part treat a group unfairly', 'Is TLS on', 'Is the disk full'], 1, 'Not about attackers.', 'Harms without attackers belong too.')
K.quiz('x', 'Interview: threat model an email assistant that reads the inbox and can send mail.', ['Just add a filter', 'Draw user, app, model, inbox and send tool with trust boundaries, apply STRIDE plus OWASP LLM01 and LLM06, find the injection to send path, require approval before sending, limit recipients, log tool calls, rate limit, and rank and own each threat', 'Only test the login', 'Trust the vendor'], 1, 'Emails are outside input.', 'Breaking the path from inbox text to send is the key control.')

K.calc('e', 'A diagram has 5 flows and 3 cross a trust boundary. How many stay in one zone?', '2', 'Subtract.', ['5 flows.', 'Minus 3.', eq('2')], check=2)
K.calc('e', 'STRIDE has how many letters, and so how many threat kinds?', '6', 'Count S T R I D E.', ['S, T, R.', 'I, D, E.', eq('6')], check=6)
K.calc('m', '4 parts each get every STRIDE threat checked. How many checks?', '24', 'Parts times letters.', ['4 parts.', '&times; 6 letters.', eq('24 checks')], check=24)
K.calc('m', 'Threats score 16, 10, 8 and 9. What is the highest minus the lowest?', '8', 'Max minus min.', ['Highest 16.', 'Lowest 8.', eq('8')], check=8)
K.calc('h', 'Fixing a design flaw costs 1 unit at design time but 30 times more after launch. A team finds 7 flaws at design. How many units are saved?', '203', 'Each saves 29.', ['After launch: 7 &times; 30 = 210.', 'At design: 7.', eq('210 - 7 = 203 units')], check=203)
K.calc('h', 'Of 24 STRIDE checks, 18 have a defence. What percent are open? Give 1 decimal.', '25.0', 'Open over total.', ['Open: 6.', '6 / 24 = 0.25.', eq('25.0 percent')], check=25.0)

K.assign('cross', 'e', 'Count trust boundary crossings',
         '<p>Write <code>crossings(zone, flows)</code>. zone maps each part to a zone name and flows is a list of (from, to) pairs. Return how many flows go between different zones.</p>',
         '''
def crossings(zone, flows):
    # your code here
    pass
''', [('crossings({"u": "net", "a": "co"}, [("u", "a"), ("a", "a")])', 1), ('crossings({"x": "z"}, [])', 0), ('crossings({"a": "1", "b": "2", "c": "3"}, [("a", "b"), ("b", "c"), ("c", "a")])', 3)],
         '''
def crossings(zone, flows):
    return sum(1 for a, b in flows if zone[a] != zone[b])
''', 'Compare the zones of both ends.', '<p>Each crossing is a place to put a check.</p>')
K.assign('stridemap', 'm', 'Map words to STRIDE',
         '<p>Write <code>letter(threat)</code>. Return "S" if the text contains "pretend", "T" if "change", "R" if "deny", "I" if "leak", "D" if "flood", "E" if "power". Check in that order on lower case text. Return "?" if none match.</p>',
         '''
def letter(threat):
    # your code here
    pass
''', [('letter("Attacker may LEAK files")', 'I'), ('letter("flood of prompts")', 'D'), ('letter("agent gains power")', 'E'), ('letter("nothing")', '?'), ('letter("pretend to be admin and change data")', 'S')],
         '''
def letter(threat):
    t = threat.lower()
    for word, L in [("pretend", "S"), ("change", "T"), ("deny", "R"), ("leak", "I"), ("flood", "D"), ("power", "E")]:
        if word in t:
            return L
    return "?"
''', 'Loop over pairs in order.', '<p>Tagging threats helps check that every letter was considered.</p>')

K.must('Four questions', 'What are we working on, what can go wrong, what are we going to do about it, did we do a good job (Shostack).')
K.must('Draw', 'Data flow diagram with trust boundaries. Every crossing needs a check. Documents, emails and web pages the model reads are inputs.')
K.must('STRIDE', 'Spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege. Prompt injection is tampering, agent tool misuse is elevation.')
K.must('AI lists', 'Add MITRE ATLAS, OWASP LLM and Agentic, Google SAIF (June 2023), plus fairness and misinformation questions.')
K.must('Rank and own', 'Likelihood times impact, owner and date, accepted risks written down, update on every change. Tools: Threat Dragon, Microsoft Threat Modeling Tool.')

T = K.topic(
    slug='as-threatmodel', topic='as-threatmodel', step=(2, 'Principles and threat models', 'as-f2', 'The values responsible AI rests on, and how to draw what could go wrong.', 'Foundations'),
    title='Threat modelling AI systems: STRIDE, trust boundaries and ATLAS', short='Threat modelling', badge='2.2', minutes=50,
    lead='The four threat modelling questions, data flow diagrams and trust boundaries for AI apps, STRIDE with its AI forms, AI specific lists such as ATLAS, OWASP and SAIF, and how to rank and own threats.',
    desc='threat modelling, AI threat model, STRIDE, data flow diagram, trust boundary, Shostack four questions, MITRE ATLAS, OWASP LLM, SAIF, Threat Dragon, Microsoft Threat Modeling Tool, risk ranking, accepted risk',
    summary='Draw an AI system, mark trust boundaries, apply STRIDE and AI lists, then rank and own threats.',
    keywords=['threat modelling', 'STRIDE', 'trust boundary', 'ATLAS', 'SAIF'],
    recap='<p>Draw the system, remember that anything the model reads is an input, apply STRIDE and the AI lists, and give every important threat an owner.</p>',
    added='2026-12-03')
