# Governance, risk and law 1.1: model risk management. Checked against the US Federal Reserve and OCC "Supervisory
# Guidance on Model Risk Management" (SR 11-7 and OCC Bulletin 2011-12, April 2011), its replacement of 17 April 2026
# (SR 26-2 and OCC Bulletin 2026-13, checked 2026-12-28), the UK PRA supervisory statement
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
<h3>The bathroom scales</h3>
<p>You have old bathroom scales. They show three kilos too little. For ten years you have been happy about it. One day a doctor calculates the dose of a medicine from this number. Nothing has changed about the scales. What has changed is what hangs on the number.</p>
<p>A model is something like these scales. It takes in information and gives out an estimate: this customer will pay, this house is worth so much, this mail is spam. And there are exactly two ways in which it can cause harm. The first: the number is wrong. The second: the number is right, but somebody uses it for something for which it was never intended. The scales would have been good enough for a suitcase.</p>
<p>The risk that comes from both is called model risk. And the discipline of keeping it under control is called model risk management, or MRM for short.</p>
{wwh('Model risk management (MRM) is the discipline of knowing every model you use, testing it independently, using it only as intended, and watching it over time.',
     'Wrong or misused models cause money losses, unfair decisions, safety problems and legal trouble, and they often fail quietly.',
     'Keep an inventory, tier models by impact, validate them independently, monitor outcomes, and give a senior group the power to say no.')}
<h3>Two expensive lessons</h3>
<p>In 2012 the bank JPMorgan lost about 6.2 billion dollars with a series of bets. The trader was called the London Whale by the newspapers, because he moved such large sums. The bank had a model that was to say how dangerous the bets were. A new version of it showed only about half of the danger. The investigation found out later that numbers had been copied by hand from one table into another, and that in one place a sum had been used for the division where an average belonged. That had made the risk appear smaller. The alarm did not go off because the smoke detector had been set wrongly.</p>
<p>In 2021 the company Zillow gave up its business of buying houses. A program estimated what a house would be worth in a few months, and on this basis the company bought thousands. The prices developed differently from what the program had expected. It had paid too much for many houses, and a quarter of the staff lost their jobs. The estimates had been all right for showing visitors to a website a rough value. As a basis for buying with real money they were not good enough. Those are the scales once more.</p>
{risk('Without MRM, nobody knows how many models the organisation runs, who owns them, or whether they still work. A model built for one market or one year keeps running long after the world it learned from has changed.')}
<h3>Why AI makes it more urgent</h3>
<p>With an old model you could write the formula on a sheet of paper and check it. With a neural network you cannot. In addition everyone can make one today: an intern with a free tool needs an afternoon. In a large company there are quickly hundreds of them, and no list. The first question of every audit, &ldquo;Which models are you using?&rdquo;, is therefore often the most embarrassing.</p>
''', kw=['model risk', 'model risk management', 'London Whale', 'Zillow Offers', 'model definition', 'MRM'])

K.lesson('sr117', 'From SR 11-7 to SR 26-2: the core ideas', f'''
<h3>A rule that became famous</h3>
<p>After the financial crisis the American banking authorities asked themselves how it had been possible that so many clever people had trusted wrong numbers. In April 2011 the Federal Reserve and the OCC published guidance on it, 21 pages long. It bears the dry name SR 11-7. It has been read far beyond the banks, because it says things that apply to every model.</p>
<p>Its core idea is called effective challenge. Somebody has to examine the model and be able to say no to it. For this they need three things. They have to be independent, so they may not have built it themselves. They have to know enough about it. And they need enough weight in the company for something to happen when they object. If one of the three is missing, the examination is theatre. An expert whom nobody listens to is of no use, and neither is a boss who understands nothing about it.</p>
<h3>What changed in April 2026</h3>
<p>On 17 April 2026 the authorities replaced SR 11-7 with a new version, SR 26-2, at the OCC Bulletin 2026-13. If you read older articles or older job advertisements, you will find the old name there, and you should know both.</p>
<p>The core has remained: develop and use properly, validate and monitor, govern with clear roles. Three things are different. First, everything is adapted more to the size of the risk, and the paper is aimed above all at banks with more than 30 billion dollars in total assets. Secondly it says expressly that it does not contain any enforceable standards. A bank is not punished because it deviates from the paper. It can still be criticised if its handling of risks is unsafe. Thirdly, simple arithmetic and fixed rules no longer count as a model.</p>
<p>And there is a fourth point that is important for this subject. Generative AI and agents are not covered. The authorities write that these are novel and are developing quickly, and they plan to ask for information about them first. This does not mean that a bank may do as it likes with them. It means that it has to transfer the same ideas to them itself.</p>
<p>In the United Kingdom it is different. There SS1/23 has applied since May 2024, with five principles, and it names AI and machine learning expressly.</p>
{table(['Part', 'What it means', 'For an AI model'], [
    ['Development and use', 'Clear purpose, sound method, good data, documented limits', 'Model card, data checks, intended use'],
    ['Validation', 'Independent review of design, data, code and results', 'Separate team tests accuracy, fairness, robustness'],
    ['Ongoing monitoring', 'Checks that it still works', 'Drift, outcome and override tracking'],
    ['Outcomes analysis', 'Compare predictions with what happened', 'Backtesting by score band'],
    ['Governance', 'Policy, inventory, roles, board reporting', 'AI inventory, tiering, risk committee']])}
<h3>Comparing the weather forecast with the weather</h3>
<p>The most honest test for a model is this: you wait and see what really happened. A weather forecaster who says &ldquo;70 per cent chance of rain&rdquo; on ten days is good if it rained on about seven of them.</p>
{run('backtest')}
<p>The program does this for loans, divided into three groups. In group A the model predicted that 2 per cent would not pay, and it was 2.1. In B it was 5 predicted and 4.8 actual. Both fit. In group C it had predicted 10 per cent, and 17 came. Divide: 0.17 ÷ 0.10 = 1.7. Almost twice as many people failed to pay as expected. &ldquo;INVESTIGATE&rdquo;, says the program.</p>
<p>Look at what an average would have made of it. Two groups are right, one is wrong, &ldquo;on the whole quite good&rdquo;. Precisely the riskiest customers are in C, so the most money is lost there. This is why one always tests by group.</p>
''', kw=['SR 11-7', 'SR 26-2', 'OCC 2011-12', 'OCC 2026-13', 'effective challenge', 'validation', 'outcomes analysis', 'backtesting', 'PRA SS1/23'])

K.lesson('tier', 'Inventory and tiering', f'''
<h3>First the list</h3>
<p>You cannot insure a house if you do not know what is in it. So the first step is the most boring and the most important: a list of all the models. For each of them it says who is responsible, what it is for, which data it uses, how important it is, and when it was last checked.</p>
<p>This is harder than it sounds. Some models are hidden in tables that someone in accounting built eight years ago. Some are hidden in bought software. &ldquo;Our new telephone system recognises angry customers&rdquo; is a model as well, and nobody has thought of it as one.</p>
{run('inventory')}
<p>The program goes through a small list and finds three problems. With the first, the check is overdue. The second has no owner, so nobody feels responsible if it goes wrong. The third was never checked at all. Three sentences, and in many companies this would be the most useful report of the year.</p>
<h3>Not everything needs a doctor</h3>
<p>With a scratch on the knee you do not go to hospital. With chest pains you do. If a company wanted to examine every model as thoroughly as the most dangerous one, it would never be finished, and in the end it would do everything half-heartedly. So the models are divided into levels, called tiers.</p>
{viz('asmrm')}
<p>In the animation you see how the points come together. The damage from a wrong answer counts double: 3 × 2 = 6. How much the model decides on its own: 2. How hard it is to understand: 2. Together 10 of 12, so tier 1, the strictest level. For this you need an independent check before the start, a new one every year, a look at it every month, and the approval of a committee.</p>
<p>Now choose the second suggestion, a program that sorts internal e-mails with simple rules. It works completely on its own, and yet it ends up at the bottom, because hardly anything can happen. This is intended. What counts most is not how clever something is but what it can do to somebody.</p>
{run('tier')}
<p>The program works according to the same idea. The loan model lands in tier 1, the assistant for employees in tier 2, the spam filter in tier 3.</p>
<h3>The trap when dividing up</h3>
<p>Everyone who has built a model would like it to be in the lowest level, since that means less work. &ldquo;It only makes a suggestion, a person decides.&rdquo; You know from the chapter on human supervision what this is sometimes worth. This is why the builder should not decide on the level alone. And one should look at it again if something changes: the program that sorted e-mails yesterday may be answering customers today.</p>
''', kw=['model inventory', 'tiering', 'materiality', 'shadow AI', 'validation frequency', 'model owner'])

K.lesson('lines', 'Who does what: three lines', f'''
<h3>Cook, head chef, inspector</h3>
<p>In a good restaurant the cook tastes the soup. That is the first line: whoever does the work looks after its quality. The head chef sets the rules for the kitchen, tastes as well and sends something back if necessary. That is the second line. And sometimes an inspector comes who does not taste the soup but looks at whether the whole kitchen works: are the fridges being checked, and is anybody writing it down? That is the third.</p>
<p>In a company the first line consists of the people who build and use the model. The second is a separate team for model risk, which writes the rules and checks independently. The third is internal audit. Above them is a committee that can approve or stop.</p>
{controls([
    ['Model policy', 'Defines what counts as a model and the rules', 'Second line, board approved'],
    ['Inventory and tiering', 'Lists every model and its risk level', 'Second line system'],
    ['Independent validation', 'Effective challenge before launch and on schedule', 'Second line validators'],
    ['Ongoing monitoring', 'Drift, outcomes, overrides', 'First line with second line review'],
    ['Model risk committee', 'Approves, restricts or retires models', 'Senior management'],
    ['Internal audit', 'Checks the whole framework works', 'Third line']])}
<p>The most frequent mistake is that the first line relies on the second. &ldquo;They will find it if something is wrong.&rdquo; Then the validators receive half-finished work, are overloaded, and become a bottleneck. The person who builds is responsible for quality. The check is there to find what even careful people overlook.</p>
<h3>What a check really looks like</h3>
<p>Suppose you are to check a model that decides about loans. You have three weeks. What do you do?</p>
<p>You first read what it is for, and ask whether a model is even the right thing for it. You look at the data: where are they from, how old are they, who is missing? You build a very simple model yourself, with three columns. If the complicated one is hardly better than your simple one, that is a finding. You test it by group, and with strange inputs: income zero, age 105, empty fields. You compare it with what really happened last year. And you ask those who use it every day what annoys them. They often know more than all the tables.</p>
<p>In the end there is a list of findings, each with a degree of severity, a person responsible and a date. A finding without a date is a wish.</p>
{detect([
    ['Model used outside its approved purpose', 'Usage reviews, inventory checks', 'Restrict use, revalidate'],
    ['Outcomes drift away from predictions', 'Backtesting reports', 'Investigate, recalibrate or retire'],
    ['Untracked model found in a business process', 'Inventory sweeps, procurement checks', 'Add to inventory, tier, validate'],
    ['Validation findings left open past deadline', 'Findings tracker', 'Escalate to committee']])}
<p>The last line is worth a second look. Findings that stay open for months are the best early sign of trouble. They show that the examination takes place and nobody listens. This was precisely what the word &ldquo;effective&rdquo; was about.</p>
''', kw=['three lines model', 'first line', 'second line', 'internal audit', 'model risk committee', 'findings'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A model is a tool that can be wrong. Someone else should check it.</p>',
    '<p>SR 11-7 and SR 26-2, inventory, tiers, validation, backtesting.</p>',
    '<p>Effective challenge, three lines, findings tracking, AI specific tests.</p>',
    '<p>MRM frameworks for generative AI, PRA SS1/23, links to the AI Act and ISO 42001.</p>')}
{grow('Check your models.', 'Validate and monitor.', 'Design the framework.')}
{deep('validating a generative AI model', '<p>Classic validation compares predictions with outcomes. For a language model there is often no single right answer. Validators instead test the system on representative tasks with rubrics, measure groundedness, refusals and harmful output rates, check prompt injection resistance, and confirm the vendor’s documentation. They validate the whole system, including prompts and retrieval, not just the model.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;The model was approved, so it is good.&rdquo; It was good on that day, for that purpose, with those customers. The house prices of 2021 were not those of 2019. An approval is like the test certificate for a car: it has a date, and it says nothing about what you have been doing with the car since.</p>
''', kw=['beginner', 'expert', 'generative AI validation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look for three &ldquo;models&rdquo; in your household or at work: the scales, a rule of thumb for the shopping, a table for the holiday fund. For each write down who looks after it, when it was last checked, and what would happen if it were wrong. That is an inventory with tiers.</p>
{recap([
    '<b>Model risk</b>: harm from wrong models or wrong use. London Whale (2012), Zillow Offers (2021).',
    '<b>SR 11-7</b> (April 2011): development and use, independent validation, governance. Effective challenge. Replaced on 17 April 2026 by <b>SR 26-2</b>, which keeps these ideas, is not enforceable by itself and leaves generative and agentic AI out of its scope for now.',
    '<b>PRA SS1/23</b> (effective 17 May 2024): five principles, covers AI and ML.',
    '<b>Inventory and tiers</b>: every model, owner, tier, validation date. Depth follows impact.',
    '<b>Three lines</b>: builders, independent risk, internal audit, with a committee that can say no.'],
    'Governance, risk and law 1.2: the NIST AI Risk Management Framework.')}
{files('Two tasks: tier a model and find overdue validations.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Model risk comes from', ['Only bad data', 'Wrong models or using a model the wrong way', 'Fast computers', 'Open source'], 1, 'Two sources.', 'SR 11-7.')
K.quiz('e', 'A model inventory lists', ['Office furniture', 'Every model, its owner, purpose, tier and validation date', 'Only AI chatbots', 'Passwords'], 1, 'Know what you run.', 'First step of MRM.')
K.quiz('e', 'Tiering means', ['Ranking models by speed', 'Giving models more review when wrong answers do more harm', 'Deleting models', 'Buying GPUs'], 1, 'Depth follows impact.', 'Tier 1 gets most attention.')
K.quiz('m', 'SR 11-7 was issued in', ['1999', '2011', '2023', '2026'], 1, 'After the financial crisis.', 'Federal Reserve and OCC, April 2011. Its successor SR 26-2 came in April 2026.')
K.quiz('m', 'Effective challenge needs reviewers who are', ['Friends of the builders', 'Objective, skilled and influential enough to force change', 'Junior only', 'External only'], 1, 'Real power.', 'Core SR 11-7 idea.')
K.quiz('m', 'Outcomes analysis compares', ['Code style', 'Predictions with what really happened', 'Salaries', 'Model sizes'], 1, 'Backtesting.', 'By score band.')
K.quiz('m', 'In the three lines model, the second line', ['Builds the model', 'Sets rules, validates and challenges', 'Is the customer', 'Is the regulator'], 1, 'Risk function.', 'Internal audit is third.')
K.quiz('h', 'SR 26-2 of April 2026 treats generative AI', ['As banned', 'As outside its scope for now, so the bank’s general risk management must cover it', 'As tier 3', 'As a spreadsheet'], 1, 'New and changing fast.', 'The agencies plan to ask for information on it.')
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
K.must('SR 11-7 and SR 26-2', 'Federal Reserve and OCC, April 2011: development and use, independent validation, governance, effective challenge. Replaced on 17 April 2026 by SR 26-2 with the same core, scaled to risk. Generative and agentic AI are outside its scope for now.')
K.must('PRA SS1/23', 'UK, effective 17 May 2024: five principles including tiering, governance, validation and mitigants, covers AI.')
K.must('Inventory and tiers', 'Every model with owner, purpose, tier, validation date. Depth and frequency follow impact.')
K.must('Three lines', 'First line builds and owns, second line validates and challenges, third line audits, committee can say no.')

T = K.topic(
    slug='as-mrm', topic='as-mrm', step=(1, 'Frameworks and standards', 'as-g1', 'Model risk management, the NIST AI RMF and the ISO AI standards that organisations build on.', 'Governance, risk and law'),
    title='Model risk management: inventory, tiers and independent validation', short='Model risk management', badge='1.1', minutes=40,
    lead='What model risk is, the ideas of SR 11-7, its 2026 successor SR 26-2 and PRA SS1/23, keeping an inventory, tiering by impact, independent validation and monitoring, and the three lines that share the work.',
    desc='model risk management, MRM, SR 11-7, SR 26-2, OCC 2011-12, PRA SS1/23, effective challenge, model inventory, tiering, validation, backtesting, outcomes analysis, three lines model, London Whale, Zillow Offers, AI governance',
    summary='Know every model, tier it by impact, validate it independently and watch it over time.',
    keywords=['model risk', 'SR 11-7', 'SR 26-2', 'inventory', 'validation'],
    recap='<p>List every model, give the risky ones the deepest checks by someone independent, compare predictions with what really happened, and keep a group with the power to say stop.</p>',
    added='2026-12-03')
