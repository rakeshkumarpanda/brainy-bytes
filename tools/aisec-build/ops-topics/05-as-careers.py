# Testing, operations and careers 2.3: careers and revision. Checked against the IAPP's AI Governance Professional
# (AIGP) certification (launched 2024), ISACA's Advanced in AI Audit (AAIA, launched May 2025) and Advanced in AI Security
# Management (AAISM, 2025) credentials, ISO/IEC 42001 lead implementer and lead auditor courses offered by accredited
# training bodies, the EU AI Act Article 4 AI literacy measures, and the frameworks and laws covered across this subject.
# Defence only: portfolio ideas use your own systems, sandboxes and public data.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-careers')
K = Kit()

K.code('match', r'''
# Which role fits you best? Compare your skills with each role's needs (scores 0 to 5)
roles = {
    "AI security engineer": {"security": 5, "ml": 4, "governance": 2, "communication": 3},
    "AI red teamer": {"security": 5, "ml": 3, "governance": 1, "communication": 4},
    "AI governance and risk analyst": {"security": 2, "ml": 2, "governance": 5, "communication": 5},
    "Responsible AI scientist": {"security": 1, "ml": 5, "governance": 3, "communication": 4},
}
me = {"security": 4, "ml": 2, "governance": 4, "communication": 4}

for role, need in roles.items():
    gap = sum(max(0, need[s] - me[s]) for s in need)
    print(role.ljust(32), "gap", gap)
''')

K.code('plan', r'''
# A 12 week study plan that cycles through the six parts of this subject with a project at the end
parts = ["Foundations", "LLM and agent security", "Securing ML models",
         "Responsible AI in practice", "Governance, risk and law", "Testing, operations and careers"]
for week in range(1, 13):
    if week <= 10:
        print("week", week, "->", parts[(week - 1) * len(parts) // 10])
    else:
        print("week", week, "-> portfolio project and mock interviews")
''')

K.code('portfolio', r'''
# Portfolio ideas that show defensive skill, each with the evidence a hiring manager can check
projects = [
    ("Guarded RAG demo", "threat model, injection tests, logs", "sandbox with public documents"),
    ("Fairness audit notebook", "impact ratios, TPR gaps, mitigation", "public dataset"),
    ("Model card and AI BOM generator", "CI check that blocks missing sections", "own model"),
    ("EU AI Act triage tool", "tier logic with sources", "made up use cases"),
]
for name, evidence, data in projects:
    print(f"{name}: shows {evidence} (uses {data})")
''')

K.lesson('what', 'Careers in AI security and responsible AI', f'''
{talk('As AI spreads, organisations need people who can make it safe, secure, fair and lawful. The work sits where several fields meet: cybersecurity, machine learning, law and policy, and ethics. Nobody starts knowing all of them. Most people come from one side, such as security, data science, audit, law or product, and learn the others. That means there are many ways in, and your past experience counts. Laws such as the EU AI Act, standards such as ISO/IEC 42001 and frameworks such as the NIST AI RMF have created roles that did not exist a few years ago.')}
{wwh('Careers here include building secure AI systems, testing them, governing them, auditing them and shaping policy for them.',
     'Demand is growing because AI is in more products and new laws require risk management, testing, documentation and oversight.',
     'Pick a starting role that uses your strengths, fill gaps with focused study and projects, earn a recognised credential if it helps, and show your work.')}
{note('Every project in your portfolio should be defensive and use your own systems, a sandbox or public data. Never test other people’s AI services without written permission.', 'warn')}
''', kw=['careers', 'AI security jobs', 'responsible AI jobs', 'AI governance jobs', 'career paths'])

K.lesson('roles', 'The main roles', f'''
{talk('An AI security engineer designs and builds defences: guardrails, least privilege for agents, secure pipelines and monitoring. An AI red teamer runs authorised tests to find failures, then helps fix them. An ML engineer with a security focus hardens training and serving, the supply chain and model files. An AI governance and risk analyst runs the inventory, impact assessments, risk registers and law mapping. A responsible AI scientist measures and reduces bias and works on explainability and evaluation. An AI auditor checks that all of this really works. Leaders, such as a head of AI governance, set policy and report to the board.')}
{viz('ascareers')}
{run('match')}
{table(['Role', 'Main chapters in this subject', 'Typical background'], [
    ['AI security engineer', 'LLM and agent security, Securing ML models, Secure lifecycle', 'Security engineering, backend'],
    ['AI red teamer', 'Red teaming, Prompt level threats, Evaluation', 'Penetration testing, ML research'],
    ['AI governance and risk analyst', 'Governance section, Impact assessments', 'Risk, compliance, law, audit'],
    ['Responsible AI scientist', 'Fairness, Explainability, Evaluation', 'Data science, statistics'],
    ['AI auditor', 'ISO 42001, Model risk management, EU AI Act', 'IT audit, quality']])}
''', kw=['AI security engineer', 'AI red teamer', 'ML security engineer', 'AI governance analyst', 'responsible AI scientist', 'AI auditor'])

K.lesson('certs', 'Credentials and learning', f'''
{talk('Credentials are not required, but they help show focused knowledge, especially for governance and audit roles. The IAPP launched the AI Governance Professional (AIGP) certification in 2024, covering AI governance, laws and risk management. ISACA launched Advanced in AI Audit (AAIA) in May 2025 for experienced auditors, and Advanced in AI Security Management (AAISM) in 2025 for security managers. Accredited training bodies offer ISO/IEC 42001 lead implementer and lead auditor courses. For engineering roles, a strong portfolio and solid security and ML basics usually count for more than a certificate. Check each credential’s current requirements on its official site, as they change.')}
{table(['Credential', 'From', 'Best for'], [
    ['AIGP', 'IAPP (2024)', 'AI governance, policy and compliance roles'],
    ['AAIA', 'ISACA (May 2025)', 'Experienced IT auditors moving into AI audit'],
    ['AAISM', 'ISACA (2025)', 'Security managers leading AI security programs'],
    ['ISO/IEC 42001 Lead Implementer or Lead Auditor', 'Accredited training bodies', 'Building or auditing AI management systems']])}
{run('plan')}
''', kw=['AIGP', 'IAPP', 'AAIA', 'AAISM', 'ISACA', 'ISO 42001 lead auditor', 'study plan'])

K.lesson('portfolio', 'Building a portfolio', f'''
{talk('Show, do not just tell. Build small, defensive projects and publish them with clear write ups. A guarded retrieval demo with a threat model, an injection test suite and logs shows engineering skill. A fairness audit notebook on a public dataset shows measurement and judgement. A model card and AI BOM generator that blocks releases with missing sections shows you understand governance as code. An EU AI Act triage tool with sources shows legal reasoning. Explain your choices and limits honestly, because that is exactly what employers look for in this field.')}
{run('portfolio')}
{steps('Turning a project into evidence', [
    'State the problem and the risk you address.',
    'Show the threat model or assessment that guided you.',
    'Show the controls you built and the tests that prove they work.',
    'Report results with numbers and their uncertainty.',
    'List limits and what you would do next.',
    'Keep everything defensive, legal and reproducible.'])}
''', kw=['portfolio', 'projects', 'write ups', 'evidence', 'GitHub'])

K.lesson('revise', 'Revision: the whole subject on one page', f'''
{talk('Here is the subject in one breath. AI adds new attack surfaces and new kinds of harm, so you threat model it end to end. For LLM apps and agents, treat all outside text as untrusted, keep secrets out of prompts, filter and ground outputs, give agents least privilege and approvals, and cap usage. For ML models, test robustness, guard data against poisoning, protect privacy, stop extraction and verify the supply chain. For responsible AI, measure fairness, explain decisions, document honestly, mark synthetic content and keep humans really in charge. For governance, keep an inventory, tier and validate, use the NIST AI RMF and ISO/IEC 42001, meet the EU AI Act and local laws, and assess impacts. For operations, red team with permission, evaluate with confidence, monitor, respond to incidents and build security into the whole lifecycle.')}
{recap([
    '<b>Foundations</b>: AI specific threats, principles, threat modelling with STRIDE and ATLAS.',
    '<b>LLM and agents</b>: injection, jailbreaks, leaks, output handling, agent privilege, cost abuse.',
    '<b>ML models</b>: evasion, poisoning, privacy, extraction, supply chain.',
    '<b>Responsible AI</b>: fairness, explainability, documentation, deepfakes and provenance, human oversight.',
    '<b>Governance</b>: MRM, NIST AI RMF, ISO/IEC 42001, EU AI Act, global laws, impact assessments.',
    '<b>Operations</b>: red teaming, evaluation, monitoring and incidents, secure lifecycle, careers.'],
    'Use the cheatsheet and interview questions pages to revise.')}
{see('ai-security', 'as-intro', 'What AI security and responsible AI are', 'Go back to the start and see how much more you can now explain.')}
''', kw=['revision', 'summary of subject', 'cheatsheet', 'interview preparation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner explores the field and picks a starting role. A student studies the core chapters and builds a first project. A professional works in a role, earns credentials if useful and leads projects. An expert leads programs, mentors others, and shapes standards and policy.')}
{ladder(
    '<p>Learn what AI security and responsible AI people do.</p>',
    '<p>Study the core chapters, build one defensive project.</p>',
    '<p>Work in a role, earn a credential, lead projects.</p>',
    '<p>Lead programs, mentor, shape standards and policy.</p>')}
{grow('Explore the field.', 'Build and get hired.', 'Lead and shape it.')}
{deep('keep learning', '<p>This field changes monthly. Follow official sources such as NIST, the EU AI Office, OWASP, MITRE ATLAS and national cyber agencies, read incident databases, and revisit your notes every quarter. Dates in this subject were checked in December 2026.</p>')}
''', kw=['beginner', 'expert', 'continuous learning'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Field</b>: security, ML, law and ethics meet. Many ways in.',
    '<b>Roles</b>: AI security engineer, red teamer, ML security, governance and risk analyst, responsible AI scientist, auditor.',
    '<b>Credentials</b>: AIGP (2024), AAIA (May 2025), AAISM (2025), ISO/IEC 42001 lead implementer and auditor.',
    '<b>Portfolio</b>: defensive, reproducible projects with threat models, tests and honest limits.',
    '<b>Revise</b>: six parts, one page, then the cheatsheet and interview questions.'],
    'You have finished the AI Security and Responsible AI subject.')}
{files('Two tasks: find the best fitting role and score a project write up.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which fields meet in AI security and responsible AI?', ['Only cooking', 'Cybersecurity, machine learning, law and ethics', 'Only maths', 'Only design'], 1, 'Many fields.', 'Many ways in.')
K.quiz('e', 'Portfolio projects should be', ['Attacks on real companies', 'Defensive, on your own systems, sandboxes or public data', 'Secret', 'Copied'], 1, 'Defensive and legal.', 'Show your work.')
K.quiz('e', 'An AI governance analyst mainly works on', ['GPU drivers', 'Inventory, impact assessments, risk registers and law mapping', 'Logo design', 'Sales'], 1, 'Governance.', 'Uses the governance section.')
K.quiz('m', 'The AIGP certification is from', ['ISACA', 'IAPP', 'NIST', 'OWASP'], 1, 'Privacy body.', 'Launched 2024.')
K.quiz('m', 'ISACA’s AAIA is aimed at', ['New students', 'Experienced IT auditors moving into AI audit', 'Painters', 'Developers only'], 1, 'Audit.', 'Launched May 2025.')
K.quiz('m', 'An AI red teamer', ['Attacks anything', 'Runs authorised tests to find failures and helps fix them', 'Only writes policy', 'Sells AI'], 1, 'Permitted testing.', 'See the red teaming chapter.')
K.quiz('m', 'For engineering roles, what usually counts most?', ['A certificate alone', 'A strong portfolio plus solid security and ML basics', 'Social media followers', 'Nothing'], 1, 'Show skill.', 'Certificates help in governance roles.')
K.quiz('h', 'A good project write up includes', ['Only the result', 'Problem, threat model, controls, tests, results with uncertainty, and limits', 'Only code', 'Only screenshots'], 1, 'Evidence.', 'Honest limits matter.')
K.quiz('h', 'ISO/IEC 42001 lead auditor courses are offered by', ['Only ISO itself', 'Accredited training bodies', 'Nobody', 'Only universities'], 1, 'Training bodies.', 'Check accreditation.')
K.quiz('h', 'Why revisit notes every quarter?', ['For fun', 'Laws, standards and threats in this field change often', 'Notes expire', 'It is required by law'], 1, 'Fast change.', 'Dates here checked December 2026.')
K.quiz('x', 'Interview: why do you want to work in AI security, and how have you prepared?', ['I like hacking things', 'Explain the impact you want to have, then show defensive projects (for example a guarded RAG demo with a threat model and injection tests, a fairness audit, a model card gate), the frameworks you know (OWASP LLM Top 10, MITRE ATLAS, NIST AI RMF, EU AI Act), and how you keep learning', 'I do not know', 'It pays well'], 1, 'Motivation plus evidence.', 'Concrete and defensive.')

K.calc('e', 'A role needs security 5 and you have 4. What is the gap?', '1', 'Subtract.', ['5 − 4.', '= 1.', eq('1')], check=1)
K.calc('e', 'A 12 week plan has 2 project weeks. How many study weeks?', '10', 'Subtract.', ['12 − 2.', '= 10.', eq('10')], check=10)
K.calc('m', 'The subject has 31 chapters. At 3 chapters a week, how many weeks? Round up.', '11', 'Divide and round up.', ['31 / 3 = 10.33.', 'Round up.', eq('11 weeks')], check=11)
K.calc('m', 'You study 45 minutes per chapter on average. Hours for 31 chapters? Give 2 decimals.', '23.25', '31 &times; 45 / 60.', ['31 &times; 45 = 1,395 minutes.', '/ 60.', eq('23.25 hours')], check=23.25, tol=0.01)
K.calc('h', 'Role needs (5, 4, 2, 3) and you have (4, 2, 4, 4). Total gap counting only shortfalls?', '3', 'Sum positive differences.', ['5 − 4 = 1, 4 − 2 = 2.', 'Others are not short.', eq('3')], check=3)
K.calc('h', 'You score 80 percent on 50 practice questions. Using 1.96 &times; &radic;(p(1 − p)/n), the half width? Give 3 decimals.', '0.111', '&radic;(0.16 / 50).', ['0.16 / 50 = 0.0032.', '&radic; = 0.0566, &times; 1.96.', eq('0.111')], check=0.111, tol=0.001)

K.assign('best', 'e', 'Best fitting role',
         '<p>Write <code>best_role(roles, me)</code>. roles maps a role name to a dict of skill needs, me maps skills to your levels (missing means 0). The gap for a role is the sum of max(0, need minus yours). Return the role with the smallest gap, ties broken by name.</p>',
         '''
def best_role(roles, me):
    # your code here
    pass
''', [('best_role({"a": {"x": 5}, "b": {"x": 2}}, {"x": 3})', 'b'), ('best_role({"z": {"x": 1}, "y": {"x": 1}}, {})', 'y'), ('best_role({"r": {"x": 4, "y": 4}}, {"x": 4})', 'r')],
         '''
def best_role(roles, me):
    def gap(need):
        return sum(max(0, v - me.get(k, 0)) for k, v in need.items())
    return min(sorted(roles), key=lambda r: gap(roles[r]))
''', 'Sort names first so min keeps the first on a tie.', '<p>A small gap is a good place to start.</p>')
K.assign('writeup', 'm', 'Score a project write up',
         '<p>Write <code>writeup_score(sections)</code>. sections is a set of section names. Each of "problem", "threat model", "controls", "tests", "results", "limits" present scores 1. Return the score out of 6 as a whole number.</p>',
         '''
def writeup_score(sections):
    # your code here
    pass
''', [('writeup_score({"problem", "tests", "limits"})', 3), ('writeup_score(set())', 0), ('writeup_score({"problem", "threat model", "controls", "tests", "results", "limits", "extra"})', 6)],
         '''
def writeup_score(sections):
    need = {"problem", "threat model", "controls", "tests", "results", "limits"}
    return len(need & sections)
''', 'Intersect with the required set.', '<p>Aim for all six.</p>')

K.must('Field', 'Cybersecurity, ML, law and ethics meet. Most people start from one side and learn the others.')
K.must('Roles', 'AI security engineer, AI red teamer, ML security engineer, AI governance and risk analyst, responsible AI scientist, AI auditor.')
K.must('Credentials', 'IAPP AIGP (2024), ISACA AAIA (May 2025) and AAISM (2025), ISO/IEC 42001 lead implementer and lead auditor.')
K.must('Portfolio', 'Defensive, legal, reproducible projects: problem, threat model, controls, tests, results with uncertainty, limits.')
K.must('Keep learning', 'Follow NIST, the EU AI Office, OWASP, MITRE ATLAS, national cyber agencies and incident databases. Revisit quarterly.')

T = K.topic(
    slug='as-careers', topic='as-careers', step=(2, 'Running AI safely', 'as-o2', 'Monitoring and incident response, the secure AI lifecycle, and your path into AI security and governance work.', 'Testing, operations and careers'),
    title='Careers in AI security and responsible AI, and revision', short='Careers and revision', badge='2.3', minutes=35,
    lead='The roles in AI security, governance and responsible AI, the credentials that help, how to build a defensive portfolio, and a one page revision of the whole subject.',
    desc='AI security careers, AI red teamer, AI governance analyst, responsible AI scientist, AI auditor, AIGP, IAPP, AAIA, AAISM, ISACA, ISO 42001 lead auditor, portfolio, revision, study plan',
    summary='Choose a role, build a defensive portfolio, pick useful credentials and revise the subject.',
    keywords=['careers', 'AIGP', 'portfolio', 'revision'],
    recap='<p>Start from your strengths, fill the gaps with study and small defensive projects, show your evidence, and keep learning as the field moves.</p>',
    added='2026-12-03')
