# Governance, risk and law 1.1: model risk management. Checked against the US Federal Reserve and OCC "Supervisory
# Guidance on Model Risk Management" (SR 11-7 and OCC Bulletin 2011-12, April 2011), the UK PRA supervisory statement
# SS1/23 "Model risk management principles for banks" (published May 2023, effective 17 May 2024), the US Senate report
# on the JPMorgan "London Whale" losses (2013, about 6.2 billion dollars, spreadsheet errors in a risk model), Zillow's
# shareholder letters on winding down Zillow Offers (November 2021), the Institute of Internal Auditors' Three Lines
# Model (2020), and the NIST AI RMF. Defence and governance only.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-mrm')
K = Kit()

K.code('tier', r'''
# Tier a model by how much harm a wrong answer could do. Higher tiers get deeper, more frequent validation.
def tier(impact, autonomy, opacity):
    score = {"low": 1, "medium": 2, "high": 3}[impact] * 2 + autonomy + opacity   # impact counts double
    return 1 if score >= 9 else 2 if score >= 6 else 3

print("credit decision model:", "tier", tier("high", 2, 2))
print("chat helper for staff:", "tier", tier("medium", 1, 3))
print("spam filter:", "tier", tier("low", 2, 1))
''')

K.code('inventory', r'''
# A model inventory check: every model has an owner, a tier and a validation that is not overdue
from datetime import date

TODAY = date(2026, 12, 3)
DUE_MONTHS = {1: 12, 2: 24, 3: 36}
models = [
    {"name": "credit-score", "owner": "risk", "tier": 1, "validated": date(2025, 10, 1)},
    {"name": "churn", "owner": "", "tier": 2, "validated": date(2025, 1, 15)},
    {"name": "support-bot", "owner": "cx", "tier": 1, "validated": None},
]
for m in models:
    issues = []
    if not m["owner"]:
        issues.append("no owner")
    if m["validated"] is None:
        issues.append("never validated")
    elif (TODAY - m["validated"]).days > DUE_MONTHS[m["tier"]] * 30:
        issues.append("validation overdue")
    print(m["name"], "OK" if not issues else issues)
''')

K.code('backtest', r'''
# Outcomes analysis: does the model's predicted default rate match what really happened in each score band?
bands = [("A", 0.02, 0.021), ("B", 0.05, 0.048), ("C", 0.10, 0.17)]   # band, predicted, actual

for band, pred, actual in bands:
    ratio = actual / pred
    flag = "OK" if 0.8 <= ratio <= 1.25 else "INVESTIGATE"
    print(band, "predicted", pred, "actual", actual, "ratio", round(ratio, 2), flag)
''')

K.lesson('what', 'What model risk is', f'''
{talk('A model is any method that turns data into an estimate or decision, from a spreadsheet formula to a large language model. Model risk is the chance of harm when a model is wrong, or when a right model is used the wrong way. Banks learned this the hard way. In 2012 JPMorgan’s “London Whale” trades lost about 6.2 billion dollars, and a US Senate report found the risk model behind them had been changed with spreadsheet errors that understated risk. In 2021 Zillow shut down its home buying business after its price model bought homes for more than it could sell them for, writing down hundreds of millions of dollars. AI raises the stakes because models are more complex, change faster and are used in more places.')}
{wwh('Model risk management (MRM) is the discipline of knowing every model you use, testing it independently, using it only as intended, and watching it over time.',
     'Wrong or misused models cause money losses, unfair decisions, safety problems and legal trouble, and they often fail quietly.',
     'Keep an inventory, tier models by impact, validate them independently, monitor outcomes, and give a senior group the power to say no.')}
{risk('Without MRM, nobody knows how many models the organisation runs, who owns them, or whether they still work. A model built for one market or one year keeps running long after the world it learned from has changed.')}
''', kw=['model risk', 'model risk management', 'London Whale', 'Zillow Offers', 'model definition', 'MRM'])

K.lesson('sr117', 'SR 11-7 and the core ideas', f'''
{talk('The best known guidance is SR 11-7, issued by the US Federal Reserve together with the OCC in April 2011. Although written for banks, it is now used for AI models in many industries. It defines a model broadly, says model risk comes from fundamental errors and from incorrect or inappropriate use, and sets out three parts: sound development, implementation and use, then independent validation, and finally strong governance with policies, roles and an inventory. Its central idea is “effective challenge”: critical review by people who are objective, skilled and have enough influence that their concerns lead to change. The UK PRA’s SS1/23, effective from 17 May 2024, sets five principles for banks, including identifying and tiering models, governance, independent validation and risk mitigants, and it explicitly covers AI and machine learning models.')}
{table(['Part', 'What it means', 'For an AI model'], [
    ['Development and use', 'Clear purpose, sound method, good data, documented limits', 'Model card, data checks, intended use'],
    ['Validation', 'Independent review of design, data, code and results', 'Separate team tests accuracy, fairness, robustness'],
    ['Ongoing monitoring', 'Checks that it still works', 'Drift, outcome and override tracking'],
    ['Outcomes analysis', 'Compare predictions with what happened', 'Backtesting by score band'],
    ['Governance', 'Policy, inventory, roles, board reporting', 'AI inventory, tiering, risk committee']])}
{run('backtest')}
''', kw=['SR 11-7', 'OCC 2011-12', 'effective challenge', 'validation', 'outcomes analysis', 'backtesting', 'PRA SS1/23'])

K.lesson('tier', 'Inventory and tiering', f'''
{talk('You cannot manage models you do not know about. The first step is an inventory: every model with its owner, purpose, data, version, tier and last validation date. AI makes this harder because staff can build or buy models quickly, and features in bought software may hide models too. Tiering decides how much attention each model gets. A model that approves loans or reads medical scans needs deep validation before launch and frequent reviews. A model that sorts internal emails needs much less. Typical factors are the impact of a wrong answer, how automatic the decision is, how hard the model is to understand, and how many people it touches.')}
{viz('asmrm')}
{run('tier')}
{run('inventory')}
''', kw=['model inventory', 'tiering', 'materiality', 'shadow AI', 'validation frequency', 'model owner'])

K.lesson('lines', 'Who does what: three lines', f'''
{talk('Most organisations split the work into three lines, a model described by the Institute of Internal Auditors in 2020. The first line builds and uses the model and owns its risk day to day. The second line, often a model risk or AI risk team, sets the rules, validates models independently and challenges the first line. The third line, internal audit, checks that the whole system works. A senior committee approves high tier models and can stop them. For AI, the second line needs new skills, such as testing fairness, robustness and prompt injection, and the inventory must include generative AI tools and vendor models.')}
{controls([
    ['Model policy', 'Defines what counts as a model and the rules', 'Second line, board approved'],
    ['Inventory and tiering', 'Lists every model and its risk level', 'Second line system'],
    ['Independent validation', 'Effective challenge before launch and on schedule', 'Second line validators'],
    ['Ongoing monitoring', 'Drift, outcomes, overrides', 'First line with second line review'],
    ['Model risk committee', 'Approves, restricts or retires models', 'Senior management'],
    ['Internal audit', 'Checks the whole framework works', 'Third line']])}
{detect([
    ['Model used outside its approved purpose', 'Usage reviews, inventory checks', 'Restrict use, revalidate'],
    ['Outcomes drift away from predictions', 'Backtesting reports', 'Investigate, recalibrate or retire'],
    ['Untracked model found in a business process', 'Inventory sweeps, procurement checks', 'Add to inventory, tier, validate'],
    ['Validation findings left open past deadline', 'Findings tracker', 'Escalate to committee']])}
''', kw=['three lines model', 'first line', 'second line', 'internal audit', 'model risk committee', 'findings'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that models can be wrong and need checking. A student understands inventory, tiering and validation. A professional validates models, runs monitoring and reports to committees. An expert designs MRM frameworks that cover AI and generative AI and works with regulators.')}
{ladder(
    '<p>A model is a tool that can be wrong. Someone else should check it.</p>',
    '<p>SR 11-7, inventory, tiers, validation, backtesting.</p>',
    '<p>Effective challenge, three lines, findings tracking, AI specific tests.</p>',
    '<p>MRM frameworks for generative AI, PRA SS1/23, links to the AI Act and ISO 42001.</p>')}
{grow('Check your models.', 'Validate and monitor.', 'Design the framework.')}
{deep('validating a generative AI model', '<p>Classic validation compares predictions with outcomes. For a language model there is often no single right answer. Validators instead test the system on representative tasks with rubrics, measure groundedness, refusals and harmful output rates, check prompt injection resistance, and confirm the vendor’s documentation. They validate the whole system, including prompts and retrieval, not just the model.</p>')}
''', kw=['beginner', 'expert', 'generative AI validation'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Model risk</b>: harm from wrong models or wrong use. London Whale (2012), Zillow Offers (2021).',
    '<b>SR 11-7</b> (April 2011): development and use, independent validation, governance. Effective challenge.',
    '<b>PRA SS1/23</b> (effective 17 May 2024): five principles, covers AI and ML.',
    '<b>Inventory and tiers</b>: every model, owner, tier, validation date. Depth follows impact.',
    '<b>Three lines</b>: builders, independent risk, internal audit, with a committee that can say no.'],
    'Governance, risk and law 1.2: the NIST AI Risk Management Framework.')}
{files('Two tasks: tier a model and find overdue validations.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Model risk comes from', ['Only bad data', 'Wrong models or using a model the wrong way', 'Fast computers', 'Open source'], 1, 'Two sources.', 'SR 11-7.')
K.quiz('e', 'A model inventory lists', ['Office furniture', 'Every model, its owner, purpose, tier and validation date', 'Only AI chatbots', 'Passwords'], 1, 'Know what you run.', 'First step of MRM.')
K.quiz('e', 'Tiering means', ['Ranking models by speed', 'Giving models more review when wrong answers do more harm', 'Deleting models', 'Buying GPUs'], 1, 'Depth follows impact.', 'Tier 1 gets most attention.')
K.quiz('m', 'SR 11-7 was issued in', ['1999', '2011', '2023', '2026'], 1, 'After the financial crisis.', 'Federal Reserve and OCC, April 2011.')
K.quiz('m', 'Effective challenge needs reviewers who are', ['Friends of the builders', 'Objective, skilled and influential enough to force change', 'Junior only', 'External only'], 1, 'Real power.', 'Core SR 11-7 idea.')
K.quiz('m', 'Outcomes analysis compares', ['Code style', 'Predictions with what really happened', 'Salaries', 'Model sizes'], 1, 'Backtesting.', 'By score band.')
K.quiz('m', 'In the three lines model, the second line', ['Builds the model', 'Sets rules, validates and challenges', 'Is the customer', 'Is the regulator'], 1, 'Risk function.', 'Internal audit is third.')
K.quiz('h', 'The UK PRA supervisory statement on model risk is', ['SS1/23', 'GDPR', 'SR 11-7', 'ISO 9001'], 0, 'UK.', 'Effective 17 May 2024.')
K.quiz('h', 'The London Whale case shows', ['Models never fail', 'Changes to a risk model, including spreadsheet errors, can hide real risk', 'AI is always wrong', 'Banks need no models'], 1, 'Model change control.', 'About 6.2 billion dollars lost.')
K.quiz('h', 'Validating a generative AI system focuses on', ['Only accuracy on one number', 'Representative tasks with rubrics, groundedness, harmful output, injection resistance and the whole system', 'Only cost', 'Only speed'], 1, 'Whole system.', 'No single right answer.')
K.quiz('x', 'Interview: your company finds 60 unregistered AI tools in use. What do you do?', ['Ban all', 'Add them to the inventory with owners, tier them by impact, validate the high tier ones first, restrict or retire risky uses, set a policy that new tools must be registered, and report progress to the risk committee', 'Ignore', 'Let each team decide alone'], 1, 'Inventory, tier, validate.', 'Shadow AI is common.')

K.calc('e', 'An inventory has 80 models and 20 are tier 1. What percent are tier 1?', '25', '20 / 80 &times; 100.', ['20 / 80 = 0.25.', '&times; 100.', eq('25 percent')], check=25)
K.calc('e', 'Tier 1 models are validated every 12 months. How many validations a year for 20 tier 1 models?', '20', 'One each.', ['20 &times; 1.', '= 20.', eq('20')], check=20)
K.calc('m', 'Predicted default rate 0.10, actual 0.17. What is actual divided by predicted?', '1.7', 'Divide.', ['0.17 / 0.10.', '= 1.7.', eq('1.7, outside 0.8 to 1.25')], check=1.7, tol=0.001)
K.calc('m', 'Tier score = impact &times; 2 + autonomy + opacity. Impact 3, autonomy 2, opacity 2. Score?', '10', 'Double the impact.', ['3 &times; 2 = 6.', '6 + 2 + 2.', eq('10, tier 1')], check=10)
K.calc('h', 'A validation takes 15 days for tier 1, 6 for tier 2 and 2 for tier 3. There are 20, 30 and 30 models, validated every 1, 2 and 3 years. How many validation days per year?', '410', 'Days times models, divided by years, for each tier.', ['20 &times; 15 / 1 = 300.', '30 &times; 6 / 2 = 90 and 30 &times; 2 / 3 = 20.', eq('300 + 90 + 20 = 410 days')], check=410)
K.calc('h', 'A model loses 0.5 percent on 200 million dollars of decisions. Loss in millions?', '1', 'Multiply.', ['200 &times; 0.005.', '= 1.', eq('1 million dollars')], check=1)

K.assign('t', 'e', 'Tier a model',
         '<p>Write <code>model_tier(impact, autonomy, opacity)</code>. impact is 1 to 3, autonomy and opacity are 0 to 3. Score = impact &times; 2 + autonomy + opacity. Return 1 if score is 9 or more, 2 if 6 or more, otherwise 3.</p>',
         '''
def model_tier(impact, autonomy, opacity):
    # your code here
    pass
''', [('model_tier(3, 2, 2)', 1), ('model_tier(2, 1, 1)', 2), ('model_tier(1, 1, 0)', 3)],
         '''
def model_tier(impact, autonomy, opacity):
    score = impact * 2 + autonomy + opacity
    return 1 if score >= 9 else 2 if score >= 6 else 3
''', 'Compute the score, then compare.', '<p>Real frameworks add more factors, but the idea is the same.</p>')
K.assign('od', 'm', 'Find overdue validations',
         '<p>Write <code>overdue(models, today)</code>. models is a list of dicts with "name", "tier" and "age_days" (days since last validation, or None if never). Limits are 365 days for tier 1, 730 for tier 2, 1095 for tier 3. Return the sorted names that were never validated or are over their limit.</p>',
         '''
def overdue(models, today=None):
    # your code here
    pass
''', [('overdue([{"name": "a", "tier": 1, "age_days": 400}, {"name": "b", "tier": 2, "age_days": 400}])', ['a']), ('overdue([{"name": "z", "tier": 3, "age_days": None}])', ['z']), ('overdue([])', [])],
         '''
def overdue(models, today=None):
    limit = {1: 365, 2: 730, 3: 1095}
    return sorted(m["name"] for m in models if m["age_days"] is None or m["age_days"] > limit[m["tier"]])
''', 'None means never validated.', '<p>Report overdue items to the committee.</p>')

K.must('Model risk', 'Harm from wrong models or wrong use. London Whale (2012, about 6.2 billion dollars), Zillow Offers (2021).')
K.must('SR 11-7', 'Federal Reserve and OCC, April 2011: development and use, independent validation, governance, effective challenge.')
K.must('PRA SS1/23', 'UK, effective 17 May 2024: five principles including tiering, governance, validation and mitigants, covers AI.')
K.must('Inventory and tiers', 'Every model with owner, purpose, tier, validation date. Depth and frequency follow impact.')
K.must('Three lines', 'First line builds and owns, second line validates and challenges, third line audits, committee can say no.')

T = K.topic(
    slug='as-mrm', topic='as-mrm', step=(1, 'Frameworks and standards', 'as-g1', 'Model risk management, the NIST AI RMF and the ISO AI standards that organisations build on.', 'Governance, risk and law'),
    title='Model risk management: inventory, tiers and independent validation', short='Model risk management', badge='1.1', minutes=40,
    lead='What model risk is, the SR 11-7 and PRA SS1/23 approach, keeping an inventory, tiering by impact, independent validation and monitoring, and the three lines that share the work.',
    desc='model risk management, MRM, SR 11-7, OCC 2011-12, PRA SS1/23, effective challenge, model inventory, tiering, validation, backtesting, outcomes analysis, three lines model, London Whale, Zillow Offers, AI governance',
    summary='Know every model, tier it by impact, validate it independently and watch it over time.',
    keywords=['model risk', 'SR 11-7', 'inventory', 'validation'],
    recap='<p>List every model, give the risky ones the deepest checks by someone independent, compare predictions with what really happened, and keep a group with the power to say stop.</p>',
    added='2026-12-03')
