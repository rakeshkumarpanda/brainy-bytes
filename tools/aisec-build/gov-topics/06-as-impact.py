# Governance, risk and law 2.3: impact assessments and the AI risk register. Checked against EU AI Act Article 27
# (fundamental rights impact assessment) and the 2026 Digital Omnibus note on reusing a DPIA, GDPR Article 35 (data
# protection impact assessment), ISO/IEC 42005:2025 (AI system impact assessment) and ISO/IEC 23894:2023, the Government
# of Canada's Directive on Automated Decision-Making (2019) and its Algorithmic Impact Assessment tool (four impact
# levels), the UK ICO guidance on AI and data protection, Colorado's impact assessment duties, ISO 31000 (likelihood and
# consequence, inherent and residual risk), and the NIST AI RMF Map and Manage functions.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-impact')
K = Kit()

K.code('register', r'''
# An AI risk register row: inherent risk before controls, residual risk after, compared with the risk appetite
APPETITE = 6          # scores above this need more treatment or a senior sign off

risks = [
    ("Hiring model rejects a group unfairly", 4, 5, 2, 4),   # name, inherent L, I, residual L, I
    ("Chatbot invents a refund rule", 4, 3, 2, 2),
    ("Prompt injection leaks customer data", 3, 5, 2, 4),
]
for name, l, i, rl, ri in risks:
    inherent, residual = l * i, rl * ri
    status = "accept" if residual <= APPETITE else "treat more or escalate"
    print(f"{name}: {inherent} -> {residual} ({status})")
''')

K.code('aia', r'''
# An algorithmic impact score in the style of Canada's AIA tool: answers add points, points set an impact level
answers = {"decision affects legal rights": 3, "fully automated": 2, "vulnerable people affected": 3,
           "decision hard to reverse": 2, "uses personal data": 1}
score = sum(answers.values())
max_score = 15
share = score / max_score
level = "IV" if share > 0.75 else "III" if share > 0.5 else "II" if share > 0.25 else "I"
print("score", score, "of", max_score, "-> impact level", level)
''')

K.code('triggers', r'''
# Which assessments does a system need? A first screen before talking to legal and privacy teams.
def needed(system):
    out = []
    if system["personal_data"] and system["high_risk_processing"]:
        out.append("DPIA (GDPR Article 35)")
    if system["eu_high_risk"] and system["deployer_type"] in {"public body", "credit", "insurance"}:
        out.append("FRIA (AI Act Article 27)")
    if system["affects_people"]:
        out.append("AI impact assessment (ISO/IEC 42005 style)")
    return out

loan_bot = {"personal_data": True, "high_risk_processing": True, "eu_high_risk": True,
            "deployer_type": "credit", "affects_people": True}
print(needed(loan_bot))
''')

K.lesson('what', 'What an impact assessment is', f'''
{talk('Before a new bridge opens, engineers check what loads it must carry and what happens if it fails. An AI impact assessment does the same for an AI system. It asks who the system affects, how it could help or harm them, what could go wrong, how likely and how serious that is, and what will be done about it. It is written before launch and updated when the system changes. Several laws now require one. The GDPR requires a data protection impact assessment (DPIA) for high risk processing of personal data (Article 35). The EU AI Act requires a fundamental rights impact assessment (FRIA) from certain deployers of high risk systems (Article 27). ISO/IEC 42005, published in May 2025, gives guidance on AI system impact assessments in general.')}
{wwh('An impact assessment is a structured, written review of how an AI system could affect people, groups and society, and what is done to reduce harm.',
     'It finds problems while they are cheap to fix, it gives affected people a voice, and laws such as the GDPR and the EU AI Act require it.',
     'Describe the system and its context, identify affected people and possible harms, rate them, plan controls, record residual risk and sign off, then revisit.')}
{risk('Skipping the assessment means harms are discovered by the people affected, often after many decisions. The Dutch benefits scandal and Robodebt both involved systems launched without a proper look at who could be hurt.')}
''', kw=['impact assessment', 'DPIA', 'FRIA', 'ISO/IEC 42005', 'GDPR Article 35', 'EU AI Act Article 27', 'algorithmic impact assessment'])

K.lesson('kinds', 'DPIA, FRIA and algorithmic impact assessments', f'''
{talk('The assessments overlap but have different focus. A DPIA looks at risks to people from processing their personal data, such as privacy, security and fairness. A FRIA under the AI Act looks wider, at all fundamental rights, such as non discrimination, dignity, freedom of expression and access to services, for the people a high risk system will affect. Public bodies and private bodies providing public services, as well as deployers using AI for credit scoring or life and health insurance pricing, must do one before first use. The 2026 Digital Omnibus lets a FRIA refer to an existing DPIA and asks the AI Office to provide a template. Canada was an early mover: its 2019 Directive on Automated Decision Making makes federal bodies complete an Algorithmic Impact Assessment questionnaire that sets an impact level from I to IV, with stronger safeguards at higher levels.')}
{table(['Assessment', 'Required by', 'Main focus'], [
    ['DPIA', 'GDPR Article 35 (and similar privacy laws)', 'Risks from processing personal data'],
    ['FRIA', 'EU AI Act Article 27', 'Fundamental rights of people affected by high risk AI'],
    ['Algorithmic Impact Assessment', 'Canada Directive on Automated Decision Making (2019)', 'Impact level I to IV for public sector automation'],
    ['AI system impact assessment', 'ISO/IEC 42005 guidance, ISO/IEC 42001 control', 'Effects on individuals, groups and society'],
    ['Bias audit', 'NYC Local Law 144 and others', 'Impact ratios by group for hiring tools']])}
{run('triggers')}
{run('aia')}
''', kw=['DPIA', 'FRIA', 'Canada Directive on Automated Decision-Making', 'AIA tool', 'impact levels', 'bias audit', 'Digital Omnibus FRIA template'])

K.lesson('register', 'The AI risk register', f'''
{talk('A risk register is a living list of risks, each with a description, an owner, a likelihood and an impact score, the controls in place, and a review date. Inherent risk is the score before controls. Residual risk is what remains after them. The organisation sets a risk appetite: the level of residual risk it will accept. Anything above it needs more controls or a senior person who signs to accept it. Some controls make a problem less likely, such as input filters. Others make it less harmful when it happens, such as human review, limits and fast rollback. A heat map shows all risks at once and makes the biggest ones easy to spot.')}
{fx('Risk score', 'risk = likelihood &times; impact', 'Both on a 1 to 5 scale. Inherent risk is before controls, residual risk after them.', key=True)}
{viz('asimpact')}
{run('register')}
''', kw=['risk register', 'likelihood', 'impact', 'inherent risk', 'residual risk', 'risk appetite', 'heat map', 'risk owner'])

K.lesson('how', 'Running a good assessment', f'''
{talk('Start early, while the design can still change. Bring in more than the builders: legal, privacy, security, domain experts and, where possible, people who will be affected or groups that represent them. Describe the purpose, data, users and decisions clearly. List harms broadly, including to people who never use the system but are affected by it. Rate each harm honestly, decide controls, and write down what risk remains and who accepted it. Publish a summary where you can. Revisit the assessment when the model, the data, the users or the law change, and after any incident.')}
{steps('An assessment in eight steps', [
    'Describe the system: purpose, data, users, decisions, deployment.',
    'Identify everyone affected, including people who never touch it.',
    'List possible harms: rights, safety, money, privacy, fairness, environment.',
    'Rate likelihood and impact for each harm.',
    'Choose controls and owners.',
    'Record residual risk and who accepted it.',
    'Consult affected people or their representatives, and publish a summary where possible.',
    'Set review triggers: new version, new data, new use, incidents, law changes.'])}
{controls([
    ['Early assessment', 'Finds harms while design can change', 'Design phase'],
    ['Diverse reviewers', 'Catches harms builders miss', 'Assessment workshop'],
    ['Risk register with owners', 'Keeps risks visible and assigned', 'GRC tool'],
    ['Sign off above appetite', 'Makes risk acceptance a real decision', 'Risk committee'],
    ['Review triggers', 'Keeps the assessment current', 'Change management']])}
''', kw=['assessment steps', 'stakeholder consultation', 'review triggers', 'sign off', 'GRC'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows to ask who an AI system could hurt before launching it. A student can fill in a risk register and a simple assessment. A professional leads DPIAs and FRIAs and manages the register. An expert designs assessment methods, involves communities and advises regulators.')}
{ladder(
    '<p>Before launch, ask who could be hurt and how.</p>',
    '<p>Likelihood times impact, inherent and residual risk, risk appetite.</p>',
    '<p>DPIA, FRIA, Canada’s AIA, ISO/IEC 42005, registers and sign off.</p>',
    '<p>Participatory assessment, societal and environmental impact, methodology design.</p>')}
{grow('Ask who could be hurt.', 'Run assessments and registers.', 'Design assessment programs.')}
{deep('scores are not the whole story', '<p>Multiplying likelihood by impact treats a rare disaster the same as a frequent nuisance with the same product. Many organisations add a rule that any harm with the highest impact, such as loss of life or serious rights violations, needs senior review no matter how unlikely it seems.</p>')}
''', kw=['beginner', 'expert', 'severity override'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>What</b>: a written review of who an AI system affects, possible harms, controls and remaining risk.',
    '<b>Kinds</b>: DPIA (GDPR Article 35), FRIA (AI Act Article 27), Canada’s AIA (2019, levels I to IV), ISO/IEC 42005 (May 2025), bias audits.',
    '<b>Register</b>: likelihood times impact, inherent and residual risk, appetite, owners, review dates.',
    '<b>Method</b>: start early, diverse reviewers, affected people, honest ratings, sign off, review triggers.',
    '<b>Watch</b>: high impact harms need senior review even when rare.'],
    'Testing, operations and careers 1.1: AI red teaming.')}
{files('Two tasks: compute residual risk status and an impact level.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'An impact assessment asks', ['How fast the model is', 'Who the system affects and how it could harm them', 'How much the GPU costs', 'Who wrote the code'], 1, 'Effects on people.', 'Before launch.')
K.quiz('e', 'Risk score in a register is usually', ['Likelihood plus cost', 'Likelihood times impact', 'Impact only', 'Random'], 1, 'Multiply.', 'Both on 1 to 5.')
K.quiz('e', 'Residual risk is', ['Risk before controls', 'Risk that remains after controls', 'Zero always', 'A legal fine'], 1, 'What is left.', 'Compare with appetite.')
K.quiz('m', 'A DPIA is required by', ['GDPR Article 35', 'AI Act Article 5', 'ISO 9001', 'SR 11-7'], 0, 'Privacy law.', 'High risk processing.')
K.quiz('m', 'A FRIA under the AI Act focuses on', ['Only privacy', 'All fundamental rights of people affected by high risk AI', 'Only cost', 'Only security'], 1, 'Wider than privacy.', 'Article 27.')
K.quiz('m', 'Canada’s Algorithmic Impact Assessment sets', ['A price', 'An impact level from I to IV', 'A model size', 'A password'], 1, 'Four levels.', 'Directive on Automated Decision Making, 2019.')
K.quiz('m', 'Risk appetite is', ['Hunger', 'The level of residual risk the organisation will accept', 'The number of models', 'Training speed'], 1, 'Acceptance line.', 'Above it needs action or sign off.')
K.quiz('h', 'Human review and fast rollback mainly reduce', ['Likelihood', 'Impact when something goes wrong', 'Training cost', 'Model size'], 1, 'Limit harm.', 'Filters reduce likelihood.')
K.quiz('h', 'The 2026 Digital Omnibus lets a FRIA', ['Be skipped', 'Refer to an existing DPIA', 'Replace the GDPR', 'Be written after launch'], 1, 'Reuse.', 'AI Office provides a template.')
K.quiz('h', 'Why add a severity override to scoring?', ['To save time', 'So rare but catastrophic harms still get senior review', 'To lower scores', 'For colours'], 1, 'Rare disasters matter.', 'Products hide severity.')
K.quiz('x', 'Interview: a city plans AI to flag welfare fraud. What assessment do you run?', ['None', 'A FRIA and DPIA early, involving welfare recipients’ groups, mapping harms such as wrongful flags and discrimination, rating them, requiring human review, appeals and bias testing, recording residual risk with senior sign off, publishing a summary, and setting review triggers', 'Only a security scan', 'Ask the vendor'], 1, 'Learn from the Dutch scandal.', 'Rights first.')

K.calc('e', 'Likelihood 4, impact 5. Inherent risk score?', '20', 'Multiply.', ['4 &times; 5.', '= 20.', eq('20')], check=20)
K.calc('e', 'After controls, likelihood 2 and impact 4. Residual score?', '8', 'Multiply.', ['2 &times; 4.', '= 8.', eq('8')], check=8)
K.calc('m', 'Appetite is 6 and the residual is 8. By how much is it over?', '2', 'Subtract.', ['8 − 6.', '= 2.', eq('2, needs more treatment or sign off')], check=2)
K.calc('m', 'Inherent 20, residual 8. Percent reduction?', '60', '(20 − 8) / 20 &times; 100.', ['12 / 20 = 0.6.', '&times; 100.', eq('60 percent')], check=60)
K.calc('h', 'An AIA scores 11 out of 15. As a share, give 2 decimals.', '0.73', 'Divide.', ['11 / 15.', '= 0.733.', eq('0.73, level III by the rule in the program')], check=0.73, tol=0.005)
K.calc('h', 'A heat map is 5 by 5. How many cells have a score above 12?', '6', 'Count pairs with product over 12.', ['(3,5), (5,3), (4,4), (4,5), (5,4), (5,5).', 'Count them.', eq('6 cells')], check=6)

K.assign('res', 'e', 'Residual risk status',
         '<p>Write <code>residual_status(l, i, appetite)</code>. Return "accept" if l times i is at most appetite, "escalate" if it is above appetite and at most twice appetite, otherwise "stop".</p>',
         '''
def residual_status(l, i, appetite):
    # your code here
    pass
''', [('residual_status(2, 3, 6)', 'accept'), ('residual_status(2, 4, 6)', 'escalate'), ('residual_status(4, 5, 6)', 'stop')],
         '''
def residual_status(l, i, appetite):
    s = l * i
    if s <= appetite:
        return "accept"
    return "escalate" if s <= 2 * appetite else "stop"
''', 'Compute the score, then compare twice.', '<p>Escalate means a senior owner must decide.</p>')
K.assign('lvl', 'm', 'Impact level',
         '<p>Write <code>impact_level(score, max_score)</code>. share = score / max_score. Return "IV" if share is above 0.75, "III" if above 0.5, "II" if above 0.25, otherwise "I".</p>',
         '''
def impact_level(score, max_score):
    # your code here
    pass
''', [('impact_level(11, 15)', 'III'), ('impact_level(14, 15)', 'IV'), ('impact_level(2, 15)', 'I'), ('impact_level(5, 15)', 'II')],
         '''
def impact_level(score, max_score):
    s = score / max_score
    return "IV" if s > 0.75 else "III" if s > 0.5 else "II" if s > 0.25 else "I"
''', 'Check the highest band first.', '<p>Higher levels bring stronger safeguards such as human review and peer review.</p>')

K.must('What', 'A written review of who an AI system affects, possible harms, controls and remaining risk, before launch and on change.')
K.must('Kinds', 'DPIA (GDPR Article 35), FRIA (AI Act Article 27, can refer to a DPIA after 2026), Canada AIA (2019, levels I to IV), ISO/IEC 42005 (May 2025), bias audits.')
K.must('Register', 'Likelihood times impact on 1 to 5, inherent versus residual, risk appetite, owners, review dates, heat map.')
K.must('Method', 'Start early, diverse reviewers, consult affected people, honest ratings, sign off above appetite, review triggers.')
K.must('Watch', 'Rare but catastrophic harms need senior review regardless of the product of the scores.')

T = K.topic(
    slug='as-impact', topic='as-impact', step=(2, 'Laws and assessments', 'as-g2', 'The EU AI Act, AI laws around the world, and the impact assessments that tie them together.', 'Governance, risk and law'),
    title='Impact assessments and the AI risk register', short='Impact assessments', badge='2.3', minutes=40,
    lead='How to assess who an AI system could affect before launch, the DPIA, FRIA and algorithmic impact assessments that laws require, and how to keep an AI risk register with inherent and residual risk.',
    desc='AI impact assessment, DPIA, FRIA, GDPR Article 35, EU AI Act Article 27, ISO/IEC 42005, Canada Algorithmic Impact Assessment, risk register, likelihood, impact, inherent risk, residual risk, risk appetite, heat map',
    summary='Assess who an AI system could hurt before launch and keep a living risk register.',
    keywords=['impact assessment', 'FRIA', 'DPIA', 'risk register'],
    recap='<p>Before launch, write down who could be hurt and how badly, what you will do about it, and who accepted what is left. Then keep that list alive.</p>',
    added='2026-12-03')
