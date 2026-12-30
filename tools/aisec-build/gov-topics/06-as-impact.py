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
<h3>Before the bridge opens</h3>
<p>A new bridge is to be opened next week. Before that an engineer sits down and asks unpleasant questions. What if there is a storm and a traffic jam at the same time? What if a lorry hits the pillar? Who lives below it? The mayor would like to cut the ribbon. The engineer would like to know who will be hurt if it goes wrong, and is right.</p>
<p>An impact assessment is this hour with the engineer, only for an AI. One asks before the start: whom does this concern? How could it harm them? How likely is it, and how bad? What are we doing about it? And what is left over, and who bears the responsibility for it?</p>
{wwh('An impact assessment is a structured, written review of how an AI system could affect people, groups and society, and what is done to reduce harm.',
     'It finds problems while they are cheap to fix, it gives affected people a voice, and laws such as the GDPR and the EU AI Act require it.',
     'Describe the system and its context, identify affected people and possible harms, rate them, plan controls, record residual risk and sign off, then revisit.')}
<h3>The difference from an ordinary risk list</h3>
<p>A company has many lists of risks. In them it usually says: what can happen to us? Loss of money, bad press, a fine. The impact assessment turns the point of view round. What can happen to them? To the mother who does not get her money. To the applicant who never learns why.</p>
<p>This is a small change in the question, and quite different things come out. &ldquo;0.5 per cent wrong decisions&rdquo; is a splendid value from the point of view of the company. From the other side, with 200,000 cases, it is 1,000 families.</p>
{risk('Skipping the assessment means harms are discovered by the people affected, often after many decisions. The Dutch benefits scandal and Robodebt both involved systems launched without a proper look at who could be hurt.')}
<h3>Why before and not afterwards</h3>
<p>A mistake in the drawing costs an eraser. The same mistake in the finished building costs a demolition. If you notice beforehand that a program works poorly with people over 75, you change the data. If you notice it after a year, 10,000 letters have been sent, there are complaints, and somebody has perhaps lost their flat. This cannot be repaired with an update.</p>
''', kw=['impact assessment', 'DPIA', 'FRIA', 'ISO/IEC 42005', 'GDPR Article 35', 'EU AI Act Article 27', 'algorithmic impact assessment'])

K.lesson('kinds', 'DPIA, FRIA and algorithmic impact assessments', f'''
<h3>Several forms, one idea</h3>
<p>In practice you will meet several names, and they are easily confused.</p>
<p>The oldest is the DPIA, from the GDPR. It asks about personal data: what are you collecting, why, is this much necessary, and what can happen to people through it? It is compulsory if the risk is high.</p>
<p>The second is the FRIA, from the European AI Act. It looks wider, at the fundamental rights. Not only privacy but also equal treatment, dignity, freedom of opinion, access to help. It concerns certain users of high risk systems, above all public bodies, and those who decide about loans or life and health insurance.</p>
<p>The third comes from Canada and has existed since 2019. There authorities fill in a questionnaire on the internet, and out comes a level from I to IV. The higher the level, the more protection is compulsory. This is very practical, and the questions are public. You can try it out with your own project.</p>
{table(['Assessment', 'Required by', 'Main focus'], [
    ['DPIA', 'GDPR Article 35 (and similar privacy laws)', 'Risks from processing personal data'],
    ['FRIA', 'EU AI Act Article 27', 'Fundamental rights of people affected by high risk AI'],
    ['Algorithmic Impact Assessment', 'Canada Directive on Automated Decision Making (2019)', 'Impact level I to IV for public sector automation'],
    ['AI system impact assessment', 'ISO/IEC 42005 guidance, ISO/IEC 42001 control', 'Effects on individuals, groups and society'],
    ['Bias audit', 'NYC Local Law 144 and others', 'Impact ratios by group for hiring tools']])}
<h3>Which ones do I need</h3>
{run('triggers')}
<p>The program answers this for an example: a loan assistant that processes personal data, falls into a high risk area and is used by a lender. All three. This sounds like three times the work. In fact the three share perhaps two thirds of their contents: what does the system do, which data, whom does it concern, what can happen? The European change of 2026 expressly allows the FRIA to refer to an existing DPIA. So write one good document and add two short parts to it.</p>
{run('aia')}
<p>The second program imitates the Canadian idea. For every answer there are points, here 11 of 15, and this results in level III. The number itself does not matter much. What matters is that it was determined in advance what level III means, for example that a person must make the final decision and that an outside expert must look at it. Nobody can then say in the discussion, &ldquo;But in our case this is not necessary.&rdquo;</p>
<h3>How deep does it have to go</h3>
<p>Not every project needs forty pages. There is a short preliminary check for this, five questions that you can answer in ten minutes. Does it decide about people or influence such a decision? Does it process personal data? Could somebody lose money, work, a home, health or freedom through it? Does it concern children, ill people or others who can hardly defend themselves? Is it difficult to undo?</p>
<p>Five times no: write down the five answers with a date, and you are done. This is important. The proof that you asked is worth something even if the result is &ldquo;harmless&rdquo;. One or two times yes: a short assessment, two pages, an hour with three people. Three or more: the whole thing, with those affected at the table.</p>
<p>An example for each. A program that suggests songs for the canteen: five times no. A program that sorts applications for a parking space: once yes, somebody could be disadvantaged, so two pages. A program that recommends which children in a school should get extra lessons: four times yes. Extra lessons sound friendly, and this is exactly why nobody would have thought of it without the five questions. A child who is passed over loses something and will never know about it.</p>
''', kw=['DPIA', 'FRIA', 'Canada Directive on Automated Decision-Making', 'AIA tool', 'impact levels', 'bias audit', 'Digital Omnibus FRIA template'])

K.lesson('register', 'The AI risk register', f'''
<h3>The list on the fridge</h3>
<p>Families have a list on the fridge: who fetches whom, who buys milk. It works because everybody sees it and there is a name behind every item. A risk register is this list for things that could go wrong.</p>
<p>For each risk there are: what could happen, who looks after it, how likely, how bad, what we are doing about it, and when we will look at it again. The most important column is the name. &ldquo;The team&rdquo; is not a name.</p>
<h3>Two numbers and a multiplication</h3>
{fx('Risk score', 'risk = likelihood &times; impact', 'Both on a 1 to 5 scale. Inherent risk is before controls, residual risk after them.', key=True)}
<p>You give 1 to 5 points for how likely it is, and 1 to 5 for how bad it would be. Then you multiply. The first value, before you do anything, is called inherent risk. The second, after the measures, is residual risk. And beforehand the management says up to which number it is prepared to live with it. This is the risk appetite.</p>
{viz('asimpact')}
<p>In the animation there is a hiring model that could treat a group unfairly. Likelihood 4, impact 5, that is 20 of a maximum of 25. Dark red. The first measure is a bias test before every version. This makes it less likely: 2 instead of 4, so 2 × 5 = 10. The second is a human being who looks at every refusal. This does not make the mistake rarer, but it hurts less: 4 instead of 5, so 2 × 4 = 8. The limit is 6. It is still not enough.</p>
<p>This is the most honest moment of the animation. One did two sensible things, and the result is: not yet. Now there are three ways. Do more. Do without it. Or somebody with sufficient authority signs that they accept the remaining risk, with their name. It is remarkable how often a further measure is found as soon as somebody has to sign.</p>
<p>Then play the third suggestion, the chatbot that invents refund rules. There the same two measures bring it below the limit.</p>
{run('register')}
<p>The program lists three risks. From 20 to 8, from 12 to 4, from 15 to 8. Only the one in the middle is below 6 and is accepted. The other two go to the management.</p>
<h3>Be careful with the numbers</h3>
<p>A 4 times 5 looks like mathematics and is an estimate. Two people will give different numbers. This is not bad, as long as they talk about it. If one says 2 and the other 5, one of them knows something that the other does not know, and exactly this conversation is the value of the table.</p>
<p>There is also a trap in multiplying. Something that is very unlikely and terrible, 1 × 5 = 5, has almost the same value as something that is frequent and harmless, 4 × 1 = 4. By the number alone both would be accepted. But with the first, people may die. So look at everything with impact 5 separately, no matter what the product says.</p>
<h3>A list that lives</h3>
<p>Most registers die after three months. At the beginning everybody fills them in, then it becomes a file with 87 lines that nobody opens. How do you prevent this?</p>
<p>Keep it short. Ten real risks are better than eighty that somebody copied from a template. &ldquo;Data could be lost&rdquo; is not a risk but a sigh. &ldquo;The assistant could show a patient the findings of another one because both have the same name&rdquo; is one. You see a person in it, and you know at once what you would have to do.</p>
<p>Look at it on a fixed day, for example on the first Monday of the month, for twenty minutes. For each line only three questions: has anything changed, is the measure finished, is it still in the right place? Delete what has been dealt with, or put it in an archive.</p>
<p>And let it have consequences. If the same line has been &ldquo;in progress&rdquo; for the third time in a row, then it goes to the management automatically. After this has happened once, the lines move more quickly.</p>
''', kw=['risk register', 'likelihood', 'impact', 'inherent risk', 'residual risk', 'risk appetite', 'heat map', 'risk owner'])

K.lesson('how', 'Running a good assessment', f'''
<h3>Who should sit at the table</h3>
<p>If only the builders fill in the form, they will find technical risks. They do not know what it is like to live on benefits. So invite others: somebody from the law department, from data protection, from security, somebody who does the work today. And if possible people about whom the system will decide, or an association that speaks for them.</p>
<p>This last one is often left out, because it is laborious. Think of the Dutch families. A single conversation with an advice centre for parents beforehand would probably have been enough: &ldquo;If you demand all of the money back because of one missing signature, people will lose their homes.&rdquo;</p>
{steps('An assessment in eight steps', [
    'Describe the system: purpose, data, users, decisions, deployment.',
    'Identify everyone affected, including people who never touch it.',
    'List possible harms: rights, safety, money, privacy, fairness, environment.',
    'Rate likelihood and impact for each harm.',
    'Choose controls and owners.',
    'Record residual risk and who accepted it.',
    'Consult affected people or their representatives, and publish a summary where possible.',
    'Set review triggers: new version, new data, new use, incidents, law changes.'])}
<h3>An hour with a real case</h3>
<p>A town wants to use a program to decide which flats are inspected first for mould. You work through the steps.</p>
<p>Describe: it uses the age of the house, complaints and the district. It decides on the order, and not whether somebody comes at all. Affected: tenants, landlords, inspectors. And those who live in a flat but do not have a contract, who are never in any list.</p>
<p>Harm: tenants who do not speak the language complain less often. So the program sees fewer complaints in their district and sends the inspectors later. Those with the worst flats would wait the longest. Rate: likely 4, bad 4, that is 16.</p>
<p>Measures: do not use complaints alone, but the age of the building and measured dampness as well. Every month 10 per cent of the inspections are chosen by lot, so that one sees what the program overlooks. Afterwards perhaps 2 × 3 = 6. Who signs? The head of the housing department. When do we look again? After three months, and if the number of complaints from a district falls to zero, at once.</p>
<p>This took an hour, and it has changed the program. This is how you recognise a good assessment: something is different afterwards. If it is filled in and the plan remains exactly as it was, it was probably only paper.</p>
{controls([
    ['Early assessment', 'Finds harms while design can change', 'Design phase'],
    ['Diverse reviewers', 'Catches harms builders miss', 'Assessment workshop'],
    ['Risk register with owners', 'Keeps risks visible and assigned', 'GRC tool'],
    ['Sign off above appetite', 'Makes risk acceptance a real decision', 'Risk committee'],
    ['Review triggers', 'Keeps the assessment current', 'Change management']])}
<h3>When it has to be done again</h3>
<p>An assessment is about the system as it was. If there is a new version, other data, a new group of users or a new law, then look at it again. The same applies after every incident. Most of the time ten minutes are enough: &ldquo;Has anything changed about this?&rdquo; But somebody has to ask the question, so write the next date on the first page.</p>
''', kw=['assessment steps', 'stakeholder consultation', 'review triggers', 'sign off', 'GRC'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Before launch, ask who could be hurt and how.</p>',
    '<p>Likelihood times impact, inherent and residual risk, risk appetite.</p>',
    '<p>DPIA, FRIA, Canada’s AIA, ISO/IEC 42005, registers and sign off.</p>',
    '<p>Participatory assessment, societal and environmental impact, methodology design.</p>')}
{grow('Ask who could be hurt.', 'Run assessments and registers.', 'Design assessment programs.')}
{deep('scores are not the whole story', '<p>Multiplying likelihood by impact treats a rare disaster the same as a frequent nuisance with the same product. Many organisations add a rule that any harm with the highest impact, such as loss of life or serious rights violations, needs senior review no matter how unlikely it seems.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;An impact assessment is there to get the project approved.&rdquo; If you go into it with this aim, you will find what you are looking for. It is there to find out whether you should do it, and how. Sometimes the best result is a sentence such as: &ldquo;We will not build this.&rdquo; Nobody writes about those cases in the newspaper, and precisely that is their success.</p>
''', kw=['beginner', 'expert', 'severity override'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take something from your surroundings, a camera at the entrance of the school for example. Write down who is affected, and add at least two people who would not have occurred to you at first. Then one harm, two numbers from 1 to 5, and one measure. You have just done an impact assessment.</p>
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
