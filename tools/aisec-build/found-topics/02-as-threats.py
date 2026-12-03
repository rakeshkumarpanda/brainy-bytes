# Foundations 1.2: the AI threat landscape. Checked against NIST AI 100-2 E2025 "Adversarial Machine Learning: A
# Taxonomy and Terminology of Attacks and Mitigations" (March 2025: evasion, poisoning, privacy, misuse), MITRE ATLAS
# (v5.1.0, November 2025: 16 tactics, 84 techniques, 32 mitigations, 42 case studies, with the AI only tactics ML Model
# Access and ML Attack Staging), the OWASP Machine Learning Security Top 10 (2023), the OWASP Top 10 for LLM
# Applications 2025, the OWASP Top 10 for Agentic Applications 2026 (released 9 December 2025), the PyTorch advisory on
# the compromised torchtriton nightly dependency (December 2022) and Oligo's ShadowRay report (March 2024).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls

chapter('as-threats')
K = Kit()

K.code('lifecycle', r'''
# Where can each kind of attack happen in the life of a model?
stages = ["collect data", "train", "package and share", "deploy", "answer users"]
families = {
    "poisoning": ["collect data", "train"],
    "supply chain": ["package and share", "deploy"],
    "evasion": ["answer users"],
    "privacy": ["answer users"],
    "misuse of generative AI": ["answer users"],
}
for st in stages:
    hits = [f for f, where in families.items() if st in where]
    print(f"{st:18s} -> {', '.join(hits) if hits else 'normal IT security'}")
''')

K.code('knowledge', r'''
# What an attacker knows changes what they can try, and what you must protect
levels = {
    "white box": {"weights": True, "training data": True, "can query": True},
    "gray box": {"weights": False, "training data": True, "can query": True},
    "black box": {"weights": False, "training data": False, "can query": True},
}
for name, k in levels.items():
    known = [x for x, v in k.items() if v]
    print(f"{name:9s} knows: {', '.join(known)}")
print("Defence idea: keep weights and data private, and limit and watch queries.")
''')

K.code('surface', r'''
# Count the attack surface of a small AI app: every input path is a door to guard
paths = {
    "user chat box": "prompt",
    "uploaded PDF": "document",
    "web search results": "document",
    "nightly training data": "data",
    "model downloaded from a hub": "artifact",
    "Python packages": "artifact",
}
by_kind = {}
for path, kind in paths.items():
    by_kind.setdefault(kind, []).append(path)
for kind, items in by_kind.items():
    print(f"{kind:9s} {len(items)}: {items}")
print("total doors to guard:", len(paths))
''')

K.lesson('map', 'The life of a model and where it can be attacked', f'''
{talk('Every AI system goes through the same life. People collect data, train a model on it, package the model and share it, deploy it inside an app, and then the app answers real users. An attacker can step in at each stage. Bad data can be slipped in during collection. Training code or packages can be tampered with. A shared model file can carry hidden code. And when the model answers users, carefully crafted inputs can fool it, pull secrets out of it, or turn it to harmful uses. Defenders guard every stage, not just the last one.')}
{viz('asfamily')}
{run('lifecycle')}
{scene('a food factory', '<p>Food can be spoiled at the farm, in the factory, in the truck or on the shop shelf. A safe food company checks every stage, not only the shop. AI is the same: data, training, packaging, deployment and use.</p>')}
''', kw=['AI lifecycle', 'attack surface', 'data collection', 'training', 'deployment', 'inference'])

K.lesson('families', 'The four attack families', f'''
{talk('NIST, the American standards body, published a report called AI 100-2 in March 2025 that sorts attacks on AI into four families. Evasion means inputs that fool a model that is already trained, such as stickers on a road sign. Poisoning means planting bad data or code during training, so the model learns a wrong or hidden rule. Privacy attacks try to learn secrets, such as whether a person’s record was in the training data, or to copy the model. Misuse means turning a generative model to harmful purposes, which includes prompt injection. Each family has its own chapter in this subject with the defences.')}
{table(['Family', 'When', 'In plain words', 'Main defences'], [
    ['Evasion', 'After training, at use', 'Inputs crafted to fool the model', 'Robust training, input checks, second opinions'],
    ['Poisoning', 'During data collection and training', 'Bad data or code teaches a wrong or hidden rule', 'Data provenance, cleaning, signed pipelines'],
    ['Privacy', 'At use', 'Learning secrets about data or the model', 'Differential privacy, query limits, output filters'],
    ['Misuse', 'At use, for generative AI', 'Steering the model to harmful output or actions', 'Guardrails, least privilege, monitoring']])}
{risk('An undefended model can be fooled into wrong decisions, taught hidden rules, made to reveal private training data, copied by a competitor, or steered to produce harmful content and actions.')}
''', kw=['NIST AI 100-2', 'evasion', 'poisoning', 'privacy attack', 'misuse', 'taxonomy'])

K.lesson('knowledge', 'What the attacker knows: white, gray and black box', f'''
{talk('Security people describe an attacker by what they know. A white box attacker knows everything, including the model’s weights. A black box attacker can only send inputs and read outputs, like any normal user. A gray box attacker is in between, for example knowing the training data but not the weights. Black box attacks are the most common in real life, because public AI services can be queried by anyone. That is why rate limits and monitoring of queries matter so much.')}
{run('knowledge')}
{note('Keeping weights secret helps, but it is not enough. Many attacks only need the ability to ask lots of questions.', 'warn')}
''', kw=['white box', 'black box', 'gray box', 'threat actor', 'attacker knowledge', 'query access'])

K.lesson('atlas', 'MITRE ATLAS: a map of real attacks on AI', f'''
{talk('MITRE ATT&CK is the famous map of how real attackers behave against normal IT. MITRE ATLAS is its sister for AI. It lists tactics, which are the attacker’s goals at each stage, and techniques, which are the ways they reach them, each linked to real case studies and mitigations. Version 5.1.0 from November 2025 has 16 tactics, 84 techniques, 32 mitigations and 42 case studies. Two tactics exist only for AI: ML Model Access, which is about getting to the model, and ML Attack Staging, which is about preparing an attack on it. Defenders use ATLAS to check that each likely technique has a mitigation and a detection.')}
{table(['ATLAS idea', 'What it means', 'How defenders use it'], [
    ['Tactic', 'The attacker’s goal at a stage', 'Group your defences by goal'],
    ['Technique', 'A way to reach that goal', 'Check you have a detection for each likely one'],
    ['Mitigation', 'A defence linked to techniques', 'Pick controls that cover many techniques'],
    ['Case study', 'A real or researched incident', 'Learn from what happened to others']])}
{see('ethical-hacking', 'eh-frameworks', 'ATT&amp;CK and defensive frameworks', 'The Ethical Hacking (Defence) subject explains ATT&amp;CK, D3FEND and the kill chain. ATLAS uses the same layout for AI.')}
''', kw=['MITRE ATLAS', 'tactics', 'techniques', 'mitigations', 'case studies', 'ML Model Access', 'ML Attack Staging', 'ATT&CK'])

K.lesson('owasp', 'The OWASP lists for AI', f'''
{talk('OWASP is a non profit that publishes famous checklists. It now has three for AI. The Machine Learning Security Top 10 from 2023 covers attacks on classic models. The Top 10 for LLM Applications 2025 covers apps built on large language models, with prompt injection at number one. The Top 10 for Agentic Applications, released in December 2025, covers AI agents that plan and use tools, with agent goal hijack at number one. You will use these lists as checklists in security reviews throughout this subject.')}
{table(['List', 'Year', 'Number one risk', 'Covered in'], [
    ['OWASP ML Security Top 10', '2023', 'Input manipulation', 'Securing ML models'],
    ['OWASP Top 10 for LLM Applications', '2025', 'Prompt injection', 'LLM and agent security'],
    ['OWASP Top 10 for Agentic Applications', '2026', 'Agent goal hijack', 'LLM and agent security']])}
{see('genai', 'ga-guard', 'Guardrails and the OWASP LLM Top 10', 'The Generative AI subject lists all ten LLM risks with a first look at guardrails. This subject goes deeper on each.')}
''', kw=['OWASP ML Top 10', 'OWASP LLM Top 10', 'OWASP Agentic Top 10', 'checklist', 'security review'])

K.lesson('real', 'Classic IT attacks still hit AI', f'''
{talk('Many real AI incidents were plain old IT attacks. In December 2022 a fake package called torchtriton was uploaded to the public Python package index, and people who installed the PyTorch nightly build between 25 and 30 December got it, because the package manager preferred the public copy over PyTorch’s own. In March 2024 security firm Oligo reported a campaign it called ShadowRay, in which attackers used AI computing clusters running the Ray framework that had been left open on the internet. So an AI defender also needs the basics: patching, access control, network rules and checking every package.')}
{run('surface')}
{controls([
    ['Pin and verify packages', 'Install only known versions from known sources', 'Build pipeline'],
    ['Private package index', 'Stop public look alike packages winning', 'Developer machines and CI'],
    ['Do not expose AI clusters', 'Keep training and serving dashboards off the open internet', 'Network rules'],
    ['Least privilege', 'Each service gets only the access it needs', 'Cloud accounts']])}
''', kw=['supply chain', 'torchtriton', 'dependency confusion', 'ShadowRay', 'Ray', 'patching', 'exposed clusters'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows AI can be attacked at many stages. A student names the four families and the OWASP lists. A professional maps a real system against ATLAS and checks that each technique has a defence and a detection. An expert follows new research and helps write these frameworks.')}
{ladder(
    '<p>Data, training, packaging, deployment and use can each be attacked.</p>',
    '<p>Evasion, poisoning, privacy and misuse. White, gray and black box attackers.</p>',
    '<p>ATLAS mapping, OWASP reviews and classic IT hygiene for AI platforms.</p>',
    '<p>Threat intelligence for AI, new attack research and framework design.</p>')}
{grow('Know the families.', 'Map a system to ATLAS.', 'Lead AI threat intelligence.')}
{deep('why black box attacks are enough', '<p>Research since 2016 has shown that many attacks can be done with queries alone, for example training a copy of a model from its answers. So the public API is the main door. Limit how fast and how much anyone can ask, and watch for unusual query patterns.</p>')}
''', kw=['beginner', 'expert', 'threat intelligence'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Lifecycle</b>: collect data, train, package, deploy, answer users. Each stage can be attacked.',
    '<b>Four families</b> (NIST AI 100-2, March 2025): evasion, poisoning, privacy, misuse.',
    '<b>Attacker knowledge</b>: white, gray and black box. Black box is the most common.',
    '<b>MITRE ATLAS</b> v5.1.0: 16 tactics, 84 techniques, 32 mitigations, 42 case studies.',
    '<b>OWASP</b>: ML Top 10 (2023), LLM Top 10 (2025), Agentic Top 10 (2026). Plus classic IT hygiene.'],
    'Foundations 2.1: the principles of responsible AI.')}
{files('Two tasks: map stages to families and count an attack surface.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which attack happens during training?', ['Evasion', 'Poisoning', 'Black box query', 'Rate limiting'], 1, 'Bad data in.', 'Poisoning plants a wrong or hidden rule.')
K.quiz('e', 'A black box attacker can', ['Read the weights', 'Only send inputs and read outputs', 'Change the code', 'See the data'], 1, 'Like any user.', 'This is the most common case.')
K.quiz('e', 'Stickers on a road sign that fool a model are', ['Poisoning', 'Evasion', 'Privacy', 'Supply chain'], 1, 'Fooling a trained model.', 'Evasion happens at use time.')
K.quiz('m', 'MITRE ATLAS is', ['A map of countries', 'A knowledge base of real attacks on AI, with tactics, techniques and mitigations', 'A model', 'A law'], 1, 'Sister of ATT&CK.', 'Defenders map their systems to it.')
K.quiz('m', 'Which tactic exists only in ATLAS, not ATT&CK?', ['Initial Access', 'ML Model Access', 'Persistence', 'Exfiltration'], 1, 'About reaching the model.', 'ML Attack Staging is the other one.')
K.quiz('m', 'What is number one in the OWASP Top 10 for Agentic Applications 2026?', ['Slow tools', 'Agent goal hijack', 'Missing logs', 'Big prompts'], 1, 'ASI01.', 'Text that changes what the agent is trying to do.')
K.quiz('m', 'The torchtriton incident (December 2022) was a', ['Deepfake', 'Supply chain attack through a look alike package', 'Fairness bug', 'Rate limit'], 1, 'Package manager.', 'Use a private index and pin versions.')
K.quiz('h', 'Why do query limits defend against many privacy attacks?', ['They make the model smarter', 'Many such attacks need huge numbers of queries', 'They encrypt weights', 'They remove bias'], 1, 'Black box needs questions.', 'Also watch for odd query patterns.')
K.quiz('h', 'NIST AI 100-2 E2025 was published in', ['2019', 'March 2025', '2030', '2010'], 1, 'Recent.', 'It replaced the 2024 edition.')
K.quiz('h', 'ShadowRay (2024) teaches defenders to', ['Use bigger GPUs', 'Keep AI cluster dashboards off the open internet and patched', 'Delete models', 'Avoid Python'], 1, 'Exposed clusters.', 'Classic hygiene applies to AI.')
K.quiz('x', 'Interview: how would you start a threat review of a new AI feature?', ['Run a scanner and stop', 'Draw the lifecycle and data flows, list every input path, map likely techniques with ATLAS and OWASP, check each has a defence and a detection, then rank by risk', 'Ask the model if it is safe', 'Only check the UI'], 1, 'Map, then rank.', 'The next chapters teach each piece.')

K.calc('e', 'An app has 3 prompt inputs, 2 document inputs and 2 artifact sources. How many input paths?', '7', 'Add them.', ['3 + 2 + 2.', 'All are doors.', eq('7')], check=7)
K.calc('e', 'ATLAS v5.1.0 has 84 techniques and 16 tactics. Average techniques per tactic? Give 2 decimals.', '5.25', 'Divide.', ['84 / 16.', '= 5.25.', eq('5.25')], check=5.25)
K.calc('m', 'The torchtriton window was 25 to 30 December inclusive. How many days?', '6', 'Count both ends.', ['30 - 25 = 5.', 'Add 1 for inclusive.', eq('6 days')], check=6)
K.calc('m', 'A copy attack needs 50,000 queries. A rate limit allows 1,000 per day. How many days would it take?', '50', 'Divide.', ['50,000 / 1,000.', '= 50.', eq('50 days, long enough to notice')], check=50)
K.calc('h', 'Your defences cover 60 of 84 ATLAS techniques. What percent are covered? Give 1 decimal.', '71.4', 'Covered over total.', ['60 / 84 = 0.714.', '&times; 100.', eq('71.4 percent')], check=71.4, tol=0.05)
K.calc('h', 'The rate limit falls to 200 a day. How many days for the 50,000 queries now?', '250', 'Divide again.', ['50,000 / 200.', '= 250.', eq('250 days')], check=250)

K.assign('stage', 'e', 'Which family fits?',
         '<p>Write <code>family(stage, goal)</code>. If stage is "train" return "poisoning". If stage is "use" and goal is "secrets" return "privacy". If stage is "use" and goal is "wrong answer" return "evasion". Otherwise return "misuse".</p>',
         '''
def family(stage, goal):
    # your code here
    pass
''', [('family("train", "wrong answer")', 'poisoning'), ('family("use", "secrets")', 'privacy'), ('family("use", "wrong answer")', 'evasion'), ('family("use", "harmful text")', 'misuse')],
         '''
def family(stage, goal):
    if stage == "train":
        return "poisoning"
    if goal == "secrets":
        return "privacy"
    if goal == "wrong answer":
        return "evasion"
    return "misuse"
''', 'Check stage first, then goal.', '<p>This is the NIST AI 100-2 sorting in code.</p>')
K.assign('cover', 'm', 'Find uncovered techniques',
         '<p>Write <code>uncovered(likely, defended)</code>. Both are lists of technique names. Return the likely ones that are not in defended, in the order of likely, without repeats.</p>',
         '''
def uncovered(likely, defended):
    # your code here
    pass
''', [('uncovered(["a", "b", "c"], ["b"])', ['a', 'c']), ('uncovered(["a", "a", "b"], [])', ['a', 'b']), ('uncovered([], ["x"])', [])],
         '''
def uncovered(likely, defended):
    out = []
    for t in likely:
        if t not in defended and t not in out:
            out.append(t)
    return out
''', 'A loop with two checks.', '<p>Gap lists like this drive the security roadmap.</p>')

K.must('Lifecycle', 'Data, training, packaging, deployment and use can each be attacked. Defend every stage.')
K.must('Four families', 'NIST AI 100-2 E2025: evasion, poisoning, privacy and misuse.')
K.must('Attacker knowledge', 'White, gray and black box. Black box needs only queries, so limit and watch queries.')
K.must('ATLAS', 'v5.1.0 (Nov 2025): 16 tactics, 84 techniques, 32 mitigations, 42 case studies. ML Model Access and ML Attack Staging are AI only.')
K.must('OWASP and hygiene', 'ML Top 10 2023, LLM Top 10 2025, Agentic Top 10 2026. torchtriton and ShadowRay show classic IT attacks still hit AI.')

T = K.topic(
    slug='as-threats', topic='as-threats', step=(1, 'Why AI needs its own security', 'as-f1', 'What AI security and responsible AI are, and the threats across the life of a model.', 'Foundations'),
    title='The AI threat landscape: attacks across the life of a model', short='Threat landscape', badge='1.2', minutes=50,
    lead='Where AI systems can be attacked from data to deployment, the four attack families of NIST AI 100-2, attacker knowledge, MITRE ATLAS, the OWASP lists for AI, and why classic IT attacks still matter.',
    desc='AI threat landscape, AI lifecycle, NIST AI 100-2, evasion, poisoning, privacy attacks, misuse, white box, black box, MITRE ATLAS, OWASP ML Top 10, OWASP LLM Top 10, OWASP Agentic Top 10, torchtriton, ShadowRay, attack surface',
    summary='The four attack families, MITRE ATLAS and the OWASP lists, across the life of a model.',
    keywords=['threat landscape', 'MITRE ATLAS', 'evasion', 'poisoning', 'OWASP'],
    recap='<p>Every stage of a model’s life is a door. Know the four families, map them with ATLAS and OWASP, and keep the classic IT basics strong.</p>',
    added='2026-12-03')
