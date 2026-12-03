# Testing, operations and careers 2.2: the secure AI lifecycle. Checked against Google's Secure AI Framework (SAIF, June
# 2023, six core elements), the UK NCSC and US CISA "Guidelines for secure AI system development" (27 November 2023, four
# areas, co-sealed by agencies from 18 countries), the UK AI Cyber Security Code of Practice (31 January 2025, 13
# principles), the joint CISA and partners guidance "AI Data Security" (May 2025), the OWASP AI Exchange, NIST SSDF (SP
# 800-218) and its AI profile work, and common MLSecOps practice. Defence only.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-sdlc')
K = Kit()

K.code('gates', r'''
# Security gates in an AI pipeline: each stage lists the checks that must pass before the next stage
pipeline = [
    ("design", {"threat model": True, "abuse cases": True}),
    ("data", {"source verified": True, "personal data scan": False}),
    ("build", {"pinned dependencies": True, "safe model format": True}),
    ("test", {"security test suite": True, "evaluation gate": True}),
    ("deploy", {"auth on endpoint": True, "rate limits": True, "logging": True}),
]
for stage, checks in pipeline:
    failed = [c for c, ok in checks.items() if not ok]
    print(stage.ljust(7), "PASS" if not failed else "BLOCKED by " + ", ".join(failed))
    if failed:
        break
''')

K.code('cost', r'''
# Why shift left: the later a problem is found, the more it costs to fix (relative units, a common rule of thumb)
COST = {"design": 1, "data": 2, "build": 5, "test": 10, "deploy": 20, "operate": 100}
found_at = ["design", "test", "operate", "data"]
print("cost of these four fixes:", sum(COST[s] for s in found_at))
print("if all were found at design:", 4 * COST["design"])
''')

K.code('mapping', r'''
# Map one team's practices to the four areas of the NCSC and CISA guidelines to spot gaps
areas = {"secure design": ["threat model", "abuse cases"],
         "secure development": ["supply chain checks", "documented data sources"],
         "secure deployment": ["endpoint auth", "incident plan"],
         "secure operation and maintenance": ["monitoring", "update process"]}
team_does = {"threat model", "supply chain checks", "endpoint auth", "monitoring", "documented data sources"}

for area, practices in areas.items():
    missing = [p for p in practices if p not in team_does]
    print(area.ljust(34), "complete" if not missing else "missing: " + ", ".join(missing))
''')

K.lesson('what', 'What a secure AI lifecycle is', f'''
{talk('Security that is added at the end is expensive and weak. A secure lifecycle builds it into every stage: design, data, building and training, testing, deployment, and operation. This idea, often called shifting left, is old in software, and it matters even more for AI because problems in data or design get baked into a trained model and can be costly to remove. Several groups have written guidance. Google published its Secure AI Framework (SAIF) in June 2023. On 27 November 2023 the UK NCSC and US CISA published Guidelines for secure AI system development, co-sealed by agencies from 18 countries. The UK published an AI Cyber Security Code of Practice on 31 January 2025.')}
{wwh('A secure AI lifecycle puts security and safety checks into every stage of building and running an AI system, from design to retirement.',
     'Problems found early are far cheaper to fix, and many AI problems, such as poisoned data or an over powered agent design, cannot be patched easily later.',
     'Use a recognised framework, add gates at each stage, automate checks in the pipeline (MLSecOps), and keep feeding lessons from operation back into design.')}
{risk('If security only appears at launch, the threat model is missing, data sources are unknown, the agent already has too many permissions, and the fix means retraining or redesign under deadline pressure.')}
''', kw=['secure AI lifecycle', 'shift left', 'SAIF', 'NCSC CISA guidelines', 'AI Cyber Security Code of Practice', 'secure by design'])

K.lesson('frameworks', 'The main frameworks', f'''
{talk('The NCSC and CISA guidelines group advice into four areas: secure design (understand risks and threat model, design for security), secure development (supply chain, documentation, managing technical debt), secure deployment (protect infrastructure and models, incident plans, responsible release), and secure operation and maintenance (monitoring, updates, information sharing). Google’s SAIF has six core elements, including extending strong security foundations to AI, extending detection and response, automating defences, harmonising platform controls, adapting controls with faster feedback loops, and putting AI risks in business context. The UK Code of Practice sets 13 principles across the lifecycle for developers and operators. In May 2025 CISA and partner agencies added joint guidance on securing the data used to train and run AI. The OWASP AI Exchange collects open guidance and maps it to standards.')}
{table(['Framework', 'From', 'Shape'], [
    ['Guidelines for secure AI system development', 'NCSC and CISA, 27 November 2023', 'Four areas: design, development, deployment, operation'],
    ['Secure AI Framework (SAIF)', 'Google, June 2023', 'Six core elements'],
    ['AI Cyber Security Code of Practice', 'UK government, 31 January 2025', '13 principles across the lifecycle'],
    ['AI Data Security guidance', 'CISA and partners, May 2025', 'Protecting training and operating data'],
    ['OWASP AI Exchange', 'OWASP community', 'Open threats and controls, mapped to standards']])}
{run('mapping')}
''', kw=['NCSC CISA four areas', 'SAIF six elements', 'UK Code of Practice 13 principles', 'AI data security', 'OWASP AI Exchange'])

K.lesson('gates', 'Security gates stage by stage', f'''
{talk('At design, write a threat model and abuse cases, choose least privilege for any tools, and decide what data the system may touch. At the data stage, verify sources, scan for personal data, and record provenance. At build, pin and verify dependencies and model files, prefer safe formats, and keep secrets out of code and prompts. At test, run security suites, red team findings as regression tests, and the evaluation gate. At deploy, require authentication, rate limits, logging and a rollback plan. In operation, monitor, patch and review. Automating these gates in the pipeline is often called MLSecOps.')}
{viz('assdlc')}
{run('gates')}
{run('cost')}
''', kw=['security gates', 'threat model', 'abuse cases', 'data provenance', 'dependency pinning', 'MLSecOps', 'CI CD'])

K.lesson('culture', 'People and process', f'''
{talk('Tools are not enough. Give data scientists and ML engineers short security training focused on AI risks they will actually meet. Pair every AI project with a security champion. Keep secure templates, such as a starter repository with logging, filters and safe loading already in place, so the easy path is the safe path. Review designs for high risk systems with security and responsible AI experts together, because many problems sit on both sides, such as a data leak that is also a privacy harm. Finally, close the loop: every incident and red team finding should change a template, a test or a gate.')}
{controls([
    ['Threat model at design', 'Finds risks before code exists', 'Design review'],
    ['Data provenance and scanning', 'Stops unknown or personal data entering training', 'Data pipeline'],
    ['Supply chain checks', 'Pins and verifies models and packages', 'Build pipeline'],
    ['Security and evaluation gates', 'Blocks unsafe versions', 'CI before release'],
    ['Secure templates', 'Makes the safe way the easy way', 'Platform team'],
    ['Lessons loop', 'Turns incidents into new tests and gates', 'Post incident review']])}
{see('ai-security', 'as-threatmodel', 'Threat modelling AI systems: STRIDE, trust boundaries and ATLAS', 'How to write the threat model that starts the lifecycle.')}
''', kw=['security champions', 'training', 'secure templates', 'paved road', 'joint review', 'lessons loop'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows security should start at design. A student lists gates for each stage. A professional builds them into pipelines and templates. An expert sets organisation wide AI security standards and contributes to frameworks.')}
{ladder(
    '<p>Think about safety and security from the start, not at the end.</p>',
    '<p>Stage by stage gates, NCSC and CISA four areas, SAIF.</p>',
    '<p>MLSecOps pipelines, secure templates, champions, lessons loops.</p>',
    '<p>Organisation standards, mapping to ISO 42001 and the AI Act, framework work.</p>')}
{grow('Start secure.', 'Gate every stage.', 'Set the standard.')}
{deep('retiring an AI system', '<p>The lifecycle has an end. When a model is retired, remove its endpoints, revoke its keys and tool permissions, archive or delete its data and logs according to policy, update the inventory, and tell users what replaces it. Forgotten old endpoints are a common way in for attackers.</p>')}
''', kw=['beginner', 'expert', 'retirement', 'decommissioning'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>What</b>: security in every stage, shift left. Fixing late costs far more.',
    '<b>Frameworks</b>: NCSC and CISA guidelines (27 November 2023, four areas, 18 countries), SAIF (June 2023), UK Code of Practice (31 January 2025, 13 principles), AI Data Security (May 2025), OWASP AI Exchange.',
    '<b>Gates</b>: design threat model, data provenance, build supply chain, test suites and evals, deploy auth and limits, operate monitoring.',
    '<b>People</b>: training, champions, secure templates, joint reviews, lessons loop.',
    '<b>End</b>: retire systems cleanly.'],
    'Testing, operations and careers 2.3: careers and revision.')}
{files('Two tasks: find the first failing gate and compute fix cost.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Shift left means', ['Move servers', 'Do security checks early in the lifecycle', 'Use the left hand', 'Delay testing'], 1, 'Earlier.', 'Cheaper fixes.')
K.quiz('e', 'Which document starts a secure AI lifecycle?', ['A press release', 'A threat model', 'An invoice', 'A logo'], 1, 'Design stage.', 'With abuse cases.')
K.quiz('e', 'MLSecOps means', ['Manual checks only', 'Automating security checks in ML pipelines', 'A GPU', 'A law'], 1, 'Automation.', 'Gates in CI.')
K.quiz('m', 'The NCSC and CISA guidelines group advice into', ['2 areas', '4 areas: design, development, deployment, operation', '10 areas', 'No areas'], 1, 'Four.', '27 November 2023.')
K.quiz('m', 'Google’s SAIF was published in', ['June 2023', '2010', '2026', '1999'], 0, 'Mid 2023.', 'Six core elements.')
K.quiz('m', 'The UK AI Cyber Security Code of Practice has', ['3 principles', '13 principles', '100 principles', 'None'], 1, 'Thirteen.', '31 January 2025.')
K.quiz('m', 'Why are secure templates useful?', ['They look nice', 'They make the safe way the easy way', 'They are required by law', 'They are faster GPUs'], 1, 'Paved road.', 'Logging and filters built in.')
K.quiz('h', 'Why is fixing AI problems late often costly?', ['It is not', 'Issues in data or design get baked into trained models and need retraining or redesign', 'Laws forbid it', 'Only cost of coffee'], 1, 'Baked in.', 'Shift left.')
K.quiz('h', 'When retiring a model you should', ['Leave endpoints running', 'Remove endpoints, revoke keys and permissions, handle data and update the inventory', 'Delete the inventory', 'Nothing'], 1, 'Clean exit.', 'Old endpoints are a way in.')
K.quiz('h', 'A lessons loop means', ['Repeating mistakes', 'Turning incidents and findings into new tests, templates and gates', 'Looping music', 'A training epoch'], 1, 'Learn and harden.', 'Close the loop.')
K.quiz('x', 'Interview: design security for a new RAG assistant from day one.', ['Add a firewall at launch', 'Threat model with abuse cases, least privilege retrieval and tools, verified document sources with access controls, pinned dependencies and safe formats, security and evaluation gates in CI, authenticated endpoints with rate limits and logging, monitoring and an incident plan, and a lessons loop', 'Only encrypt', 'Let users decide'], 1, 'Every stage.', 'Map to NCSC and CISA areas.')

K.calc('e', 'A fix costs 1 unit at design and 100 in operation. How many times more in operation?', '100', 'Divide.', ['100 / 1.', '= 100.', eq('100 times')], check=100)
K.calc('e', 'The NCSC guidelines have 4 areas. A team covers 3. How many missing?', '1', 'Subtract.', ['4 − 3.', '= 1.', eq('1')], check=1)
K.calc('m', 'Costs: design 1, data 2, build 5, test 10, deploy 20, operate 100. Fixes found at design, test, operate and data cost?', '113', 'Add.', ['1 + 10 + 100 + 2.', '= 113.', eq('113 units')], check=113)
K.calc('m', 'If all four were found at design, what would they cost?', '4', '4 &times; 1.', ['4 &times; 1.', '= 4.', eq('4 units')], check=4)
K.calc('h', 'What percent of the 113 units would shifting all fixes to design save? Give 1 decimal.', '96.5', '(113 − 4) / 113 &times; 100.', ['109 / 113 = 0.9646.', '&times; 100.', eq('96.5 percent')], check=96.5, tol=0.05)
K.calc('h', 'A pipeline has 5 gates, each catching 60 percent of issues that reach it. What share of issues slip past all five? Give 4 decimals.', '0.0102', '0.4 to the power 5.', ['0.4<sup>5</sup>.', '= 0.01024.', eq('0.0102, about 1 percent')], check=0.0102, tol=0.0001)

K.assign('first', 'e', 'First failing gate',
         '<p>Write <code>first_failure(pipeline)</code>. pipeline is a list of (stage, checks) where checks maps check names to True or False. Return the first stage with a failing check, or None if all pass.</p>',
         '''
def first_failure(pipeline):
    # your code here
    pass
''', [('first_failure([("design", {"a": True}), ("data", {"b": False})])', 'data'), ('first_failure([("x", {"a": True})])', None), ('first_failure([("x", {"a": False}), ("y", {"b": False})])', 'x')],
         '''
def first_failure(pipeline):
    for stage, checks in pipeline:
        if not all(checks.values()):
            return stage
    return None
''', 'all(checks.values()) is True when every check passed.', '<p>Stop the pipeline there.</p>')
K.assign('fixcost', 'm', 'Fix cost',
         '<p>Write <code>fix_cost(found_at, cost)</code>. found_at is a list of stage names and cost maps stage names to costs. Return the total cost, counting unknown stages as 100.</p>',
         '''
def fix_cost(found_at, cost):
    # your code here
    pass
''', [('fix_cost(["design", "test"], {"design": 1, "test": 10})', 11), ('fix_cost([], {"design": 1})', 0), ('fix_cost(["mystery"], {})', 100)],
         '''
def fix_cost(found_at, cost):
    return sum(cost.get(s, 100) for s in found_at)
''', 'Use cost.get with a default of 100.', '<p>Track where issues are found to show the value of early gates.</p>')

K.must('What', 'Security in every stage of the AI lifecycle, shift left, because late fixes may need retraining or redesign.')
K.must('Frameworks', 'NCSC and CISA guidelines (27 November 2023, four areas, 18 countries), Google SAIF (June 2023), UK Code of Practice (31 January 2025, 13 principles), AI Data Security (May 2025).')
K.must('Gates', 'Design threat model, data provenance and scanning, supply chain checks, security and evaluation gates, deploy auth and limits, operate monitoring.')
K.must('People', 'AI security training, champions, secure templates, joint security and responsible AI reviews, lessons loop.')
K.must('End', 'Retire cleanly: remove endpoints, revoke keys and tool permissions, handle data, update inventory.')

T = K.topic(
    slug='as-sdlc', topic='as-sdlc', step=(2, 'Running AI safely', 'as-o2', 'Monitoring and incident response, the secure AI lifecycle, and your path into AI security and governance work.', 'Testing, operations and careers'),
    title='The secure AI lifecycle: from design to retirement', short='Secure AI lifecycle', badge='2.2', minutes=40,
    lead='How to build security into every stage of an AI system using the NCSC and CISA guidelines, Google SAIF and the UK Code of Practice, with gates, MLSecOps automation, secure templates and clean retirement.',
    desc='secure AI lifecycle, shift left, secure by design, NCSC CISA guidelines for secure AI system development, Google SAIF, UK AI Cyber Security Code of Practice, AI data security, MLSecOps, security gates, threat model, secure templates, decommissioning',
    summary='Put security gates into every stage of the AI lifecycle using the main frameworks.',
    keywords=['secure AI lifecycle', 'SAIF', 'NCSC', 'MLSecOps'],
    recap='<p>Start with a threat model, check at every stage, automate the checks, learn from every incident, and switch old systems off cleanly.</p>',
    added='2026-12-03')
