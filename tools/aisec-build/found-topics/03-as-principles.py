# Foundations 2.1: responsible AI principles. Checked against the OECD AI Principles (adopted May 2019, updated May
# 2024), the UNESCO Recommendation on the Ethics of Artificial Intelligence (November 2021, adopted by all 193 member
# states), the EU High Level Expert Group's Ethics Guidelines for Trustworthy AI (April 2019, seven requirements), NIST
# AI RMF 1.0 (January 2023, seven characteristics of trustworthy AI), NITI Aayog's Responsible AI for All (2021) and
# the India AI Governance Guidelines released by MeitY in November 2025 (seven sutras).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls

chapter('as-principles')
K = Kit()

K.code('check', r'''
# A responsible AI checklist for a loan approval model, scored against the seven NIST characteristics
NIST = ["valid and reliable", "safe", "secure and resilient", "accountable and transparent",
        "explainable and interpretable", "privacy enhanced", "fair with harmful bias managed"]

evidence = {
    "valid and reliable": "accuracy measured on new data",
    "secure and resilient": "pen test and rate limits",
    "fair with harmful bias managed": "approval rates compared across groups",
    "explainable and interpretable": "top reasons shown to each applicant",
}
for c in NIST:
    print(("OK  " if c in evidence else "GAP ") + c + (": " + evidence[c] if c in evidence else ""))
print(f"{len(evidence)} of {len(NIST)} characteristics have evidence")
''')

K.code('compare', r'''
# The same ideas appear in every framework, under different names
frameworks = {
    "OECD 2019/2024": {"fairness", "transparency", "robustness", "accountability", "human rights"},
    "EU HLEG 2019": {"human oversight", "robustness", "privacy", "transparency", "fairness", "wellbeing", "accountability"},
    "NIST AI RMF 2023": {"reliability", "safety", "robustness", "accountability", "transparency", "privacy", "fairness"},
}
common = set.intersection(*frameworks.values())
print("in all three:", sorted(common))
for name, ideas in frameworks.items():
    print(f"{name:17s} only here: {sorted(ideas - common)}")
''')

K.code('policy', r'''
# Turn principles into rules a team can check before launch
rules = [
    ("fairness", "approval gap between any two groups is below 5 points", lambda m: m["gap"] < 5),
    ("transparency", "users are told they are talking to AI", lambda m: m["disclosed"]),
    ("human oversight", "a person reviews every rejection on request", lambda m: m["appeal"]),
    ("privacy", "no personal data kept longer than 90 days", lambda m: m["keep_days"] <= 90),
]
model = {"gap": 7.5, "disclosed": True, "appeal": True, "keep_days": 365}
for name, text, test in rules:
    print(("PASS " if test(model) else "FAIL ") + f"{name:15s} {text}")
''')

K.lesson('why', 'Why principles come first', f'''
{talk('Before writing any rule or code, a team has to agree what good looks like. Responsible AI principles are short statements of values, such as fairness, transparency and human oversight, that every AI system in the organisation should meet. They come from governments, standards bodies and companies, and they say much the same thing in different words. On their own they do nothing. They only matter when they are turned into checks, owners and evidence, which is what the rest of this subject does.')}
{wwh('Responsible AI principles are agreed values that AI systems must respect, such as fairness, transparency, privacy, safety and accountability.',
     'Without shared values, each team decides alone what is acceptable, and harms slip through. Laws now expect organisations to show how they apply these values.',
     'Pick a framework, turn each principle into measurable checks, give each check an owner, and keep evidence.')}
{scene('school rules', '<p>A school may say “be kind and be fair”. That only works when it becomes real rules: everyone gets a turn on the swings, and a teacher listens when a child complains. AI principles need the same step from values to checkable rules.</p>')}
''', kw=['responsible AI principles', 'values', 'ethics', 'governance', 'trustworthy AI'])

K.lesson('frameworks', 'The main principle sets', f'''
{talk('The OECD AI Principles were adopted in May 2019 and updated in May 2024, and many countries, including India, have signed up to them. UNESCO’s Recommendation on the Ethics of Artificial Intelligence, from November 2021, was adopted by all 193 member states. In Europe, a High Level Expert Group published Ethics Guidelines for Trustworthy AI in April 2019 with seven requirements, which shaped the EU AI Act. In the US, the NIST AI Risk Management Framework from January 2023 lists seven characteristics of trustworthy AI. In India, NITI Aayog published Responsible AI for All in 2021, and in November 2025 MeitY released the India AI Governance Guidelines built on seven sutras, which are short guiding principles.')}
{table(['Framework', 'From', 'Year', 'Key idea'], [
    ['OECD AI Principles', 'OECD members and partners', '2019, updated 2024', 'Five values based principles'],
    ['UNESCO Recommendation', '193 member states', '2021', 'Human rights and dignity first'],
    ['Ethics Guidelines for Trustworthy AI', 'EU expert group', '2019', 'Seven requirements'],
    ['NIST AI RMF', 'US standards body', '2023', 'Seven trustworthy characteristics'],
    ['Responsible AI for All', 'NITI Aayog, India', '2021', 'Seven principles'],
    ['India AI Governance Guidelines', 'MeitY, India', '2025', 'Seven sutras, light touch rules']])}
{run('compare')}
''', kw=['OECD AI Principles', 'UNESCO Recommendation', 'EU HLEG', 'NIST AI RMF', 'NITI Aayog', 'India AI Governance Guidelines', 'seven sutras'])

K.lesson('seven', 'The seven NIST characteristics in plain words', f'''
{talk('The NIST list is a good one to learn by heart because it is short and practical. Valid and reliable means the system does what it should, again and again. Safe means it does not put people in danger. Secure and resilient means it resists attacks and recovers from problems. Accountable and transparent means someone owns it and people can find out how it is used. Explainable and interpretable means people can understand why it gave an answer. Privacy enhanced means personal data is protected. Fair with harmful bias managed means it does not treat groups of people unfairly.')}
{table(['Characteristic', 'In plain words', 'One piece of evidence'], [
    ['Valid and reliable', 'It works, again and again', 'Accuracy on fresh test data'],
    ['Safe', 'It does not endanger people', 'Hazard analysis, safe fallbacks'],
    ['Secure and resilient', 'It resists attacks and recovers', 'Threat model, red team report'],
    ['Accountable and transparent', 'Someone owns it, people can see how it is used', 'Owner in the inventory, user notice'],
    ['Explainable and interpretable', 'People understand its answers', 'Reasons shown with each decision'],
    ['Privacy enhanced', 'Personal data is protected', 'Data minimisation, retention limits'],
    ['Fair with harmful bias managed', 'No unfair treatment of groups', 'Error rates compared across groups']])}
{viz('asprinciple')}
{run('check')}
''', kw=['valid and reliable', 'safe', 'secure and resilient', 'accountable', 'transparent', 'explainable', 'privacy enhanced', 'fair', 'harmful bias'])

K.lesson('tension', 'When principles pull against each other', f'''
{talk('Principles sometimes conflict. Collecting more data about age or gender can help you check fairness, but it reduces privacy. A simpler model is easier to explain but may be less accurate. Showing users exactly how a fraud model works helps transparency but also helps fraudsters. There is no formula that solves this. Good teams write down the trade off, who decided, and why, so it can be reviewed later. The EU’s 2026 Digital Omnibus even added a legal basis for using sensitive data carefully for bias detection, which shows how real this tension is.')}
{versus('Common trade offs', ['Pulling one way', 'Pulling the other way', 'A sensible middle'], [
    ['Fairness checks need group data', 'Privacy says collect less', 'Collect only for testing, protect it, delete it after'],
    ['Accuracy from a complex model', 'Explainability from a simple one', 'Use explanation tools, or a simple model where stakes are high'],
    ['Transparency to users', 'Security against gaming', 'Explain the main factors, not the exact thresholds']],
    'Write the trade off down and name who decided.')}
{note('A principle with no owner and no evidence is only a poster on the wall.', 'warn')}
''', kw=['trade off', 'fairness versus privacy', 'accuracy versus explainability', 'transparency versus security'])

K.lesson('practice', 'From principles to practice', f'''
{talk('Turning principles into practice follows the same steps everywhere. Write a short AI policy. Keep an inventory of every AI system with an owner. For each system, set measurable rules, such as a maximum fairness gap, and test against them before launch and on a schedule after. Give people affected by the system a way to complain and to reach a human. Train staff, which the EU AI Act has required since 2 February 2025 under its AI literacy duty. And report regularly to leaders.')}
{run('policy')}
{controls([
    ['AI policy', 'States the principles and who must follow them', 'Leadership and governance'],
    ['Inventory', 'Every AI system with owner and risk level', 'Governance team'],
    ['Launch checklist', 'Measurable rules each system must pass', 'Release process'],
    ['Appeal route', 'A person can review a decision', 'Customer service'],
    ['AI literacy training', 'Staff understand what AI can and cannot do', 'HR and team leads']])}
''', kw=['AI policy', 'inventory', 'launch checklist', 'appeal', 'AI literacy', 'evidence'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can name the values: fair, safe, private, transparent, accountable. A student maps them across frameworks. A professional turns them into measurable launch checks with owners. An expert designs governance programs and handles hard trade offs with lawyers and affected communities.')}
{ladder(
    '<p>AI should be fair, safe, private, understandable, and someone should be in charge of it.</p>',
    '<p>OECD, UNESCO, EU HLEG, NIST and India’s guidelines say similar things in different words.</p>',
    '<p>Measurable checks, owners, evidence, appeal routes and AI literacy training.</p>',
    '<p>Trade off decisions, participation of affected groups, and policy work across countries.</p>')}
{grow('Know the values.', 'Turn them into checks.', 'Lead responsible AI programs.')}
{deep('principles versus law', '<p>Principles are voluntary. Laws such as the EU AI Act turn some of them into duties with fines. A good program uses principles for everything and law as the minimum.</p>')}
''', kw=['beginner', 'expert', 'principles versus law'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Principles</b>: agreed values like fairness, transparency, privacy, safety and accountability.',
    '<b>Sources</b>: OECD 2019 and 2024, UNESCO 2021, EU HLEG 2019, NIST AI RMF 2023, NITI Aayog 2021, India guidelines 2025.',
    '<b>NIST seven</b>: valid and reliable, safe, secure and resilient, accountable and transparent, explainable, privacy enhanced, fair.',
    '<b>Trade offs</b>: write them down with who decided.',
    '<b>Practice</b>: policy, inventory, measurable checks, appeal routes, AI literacy.'],
    'Foundations 2.2: threat modelling an AI system.')}
{files('Two tasks: find gaps and check rules.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Responsible AI principles are', ['Laws with fines', 'Agreed values that AI systems should respect', 'Programming languages', 'Model sizes'], 1, 'Values.', 'They become useful when turned into checks.')
K.quiz('e', 'Which is a NIST trustworthy characteristic?', ['Cheap', 'Privacy enhanced', 'Fast', 'Colourful'], 1, 'Seven of them.', 'Privacy enhanced is one.')
K.quiz('e', 'How many member states adopted the UNESCO Recommendation?', ['10', '193', '27', '50'], 1, 'All of them.', 'November 2021.')
K.quiz('m', 'Why can fairness and privacy conflict?', ['They never do', 'Checking fairness needs group data that privacy says to minimise', 'Fairness is illegal', 'Privacy needs more data'], 1, 'Group data.', 'Collect for testing only, protect and delete.')
K.quiz('m', 'Since 2 February 2025 the EU AI Act requires', ['Bigger models', 'AI literacy for staff of providers and deployers', 'Open source only', 'No AI'], 1, 'Article 4.', 'Staff must understand AI well enough.')
K.quiz('m', 'A principle with no owner and no evidence is', ['Strong', 'Only a poster on the wall', 'A law', 'A model'], 1, 'Practice matters.', 'Give every check an owner.')
K.quiz('m', 'The OECD AI Principles were updated in', ['2010', 'May 2024', '2030', 'Never'], 1, 'Recent.', 'First adopted May 2019.')
K.quiz('h', 'Which pair shows accuracy versus explainability?', ['Big font against small font', 'A complex model against a simple one', 'Cloud against laptop', 'Python against Java'], 1, 'Complexity.', 'Explanation tools can help.')
K.quiz('h', 'India’s AI Governance Guidelines (November 2025) are built on', ['Seven sutras', 'One law with fines', 'Ten commandments', 'No principles'], 0, 'Short guiding principles.', 'They favour light touch rules.')
K.quiz('h', 'The EU HLEG guidelines (2019) list how many requirements?', ['3', '7', '12', '20'], 1, 'Same as NIST’s count.', 'Human oversight is the first.')
K.quiz('x', 'Interview: how would you put responsible AI principles into practice at a company?', ['Print a poster', 'Adopt one framework, write a policy, keep an inventory with owners, set measurable launch checks, test before and after launch, give users appeal routes, train staff, and report to leadership', 'Hire one ethicist and stop', 'Ban AI'], 1, 'Values to checks.', 'Evidence is what auditors ask for.')

K.calc('e', 'A system has evidence for 4 of 7 NIST characteristics. How many gaps?', '3', 'Subtract.', ['7 total.', 'Minus 4.', eq('3 gaps')], check=3)
K.calc('e', 'What percent of the 7 is covered with 4? Give 1 decimal.', '57.1', 'Covered over total.', ['4 / 7 = 0.5714.', '&times; 100.', eq('57.1 percent')], check=57.1, tol=0.05)
K.calc('m', 'Approval rates are 68 percent for one group and 60.5 percent for another. What is the gap in points?', '7.5', 'Subtract.', ['68 - 60.5.', '= 7.5.', eq('7.5 points')], check=7.5)
K.calc('m', 'A rule allows a gap below 5 points. By how many points does 7.5 miss it?', '2.5', 'Subtract.', ['7.5 - 5.', '= 2.5.', eq('2.5 points over')], check=2.5)
K.calc('h', 'Data is kept 365 days but the rule says 90. How many days too long?', '275', 'Subtract.', ['365 - 90.', '= 275.', eq('275 days')], check=275)
K.calc('h', 'A company has 40 AI systems. 70 percent have an owner. How many have none?', '12', '30 percent have none.', ['100 - 70 = 30 percent.', '40 &times; 0.3.', eq('12 systems')], check=12)

K.assign('gaps', 'e', 'List the gaps',
         '<p>Write <code>gaps(required, evidence)</code>. required is a list of names and evidence is a dict from name to text. Return the required names with no evidence, in order.</p>',
         '''
def gaps(required, evidence):
    # your code here
    pass
''', [('gaps(["a", "b", "c"], {"b": "x"})', ['a', 'c']), ('gaps(["a"], {"a": "y"})', []), ('gaps([], {})', [])],
         '''
def gaps(required, evidence):
    return [r for r in required if r not in evidence]
''', 'One list comprehension.', '<p>Gap lists are the start of every audit.</p>')
K.assign('passfail', 'm', 'Check a fairness and retention policy',
         '<p>Write <code>policy_fails(gap, keep_days, max_gap, max_days)</code>. Return a list of the failed rule names in this order: "fairness" if gap is not below max_gap, "retention" if keep_days is above max_days.</p>',
         '''
def policy_fails(gap, keep_days, max_gap, max_days):
    # your code here
    pass
''', [('policy_fails(7.5, 365, 5, 90)', ['fairness', 'retention']), ('policy_fails(2, 30, 5, 90)', []), ('policy_fails(5, 90, 5, 90)', ['fairness'])],
         '''
def policy_fails(gap, keep_days, max_gap, max_days):
    out = []
    if not gap < max_gap:
        out.append("fairness")
    if keep_days > max_days:
        out.append("retention")
    return out
''', 'Note "below" means strictly less than.', '<p>Measurable rules make principles testable.</p>')

K.must('What principles are', 'Agreed values: fairness, transparency, privacy, safety, accountability, human oversight. Useful only as checks with owners.')
K.must('Sources', 'OECD (2019, 2024), UNESCO (2021, 193 states), EU HLEG (2019, 7 requirements), NIST AI RMF (2023, 7 characteristics), NITI Aayog (2021), India AI Governance Guidelines (Nov 2025, seven sutras).')
K.must('NIST seven', 'Valid and reliable, safe, secure and resilient, accountable and transparent, explainable and interpretable, privacy enhanced, fair with harmful bias managed.')
K.must('Trade offs', 'Fairness against privacy, accuracy against explainability, transparency against gaming. Record who decided and why.')
K.must('Practice', 'Policy, inventory with owners, measurable launch checks, appeals, AI literacy (EU AI Act Article 4 since 2 Feb 2025).')

T = K.topic(
    slug='as-principles', topic='as-principles', step=(2, 'Principles and threat models', 'as-f2', 'The values responsible AI rests on, and how to draw what could go wrong.', 'Foundations'),
    title='Responsible AI principles: from values to checks', short='Principles', badge='2.1', minutes=45,
    lead='The OECD, UNESCO, EU, NIST and Indian principle sets, the seven NIST characteristics of trustworthy AI, trade offs between principles, and how to turn values into measurable checks.',
    desc='responsible AI principles, OECD AI Principles, UNESCO Recommendation on the Ethics of AI, EU HLEG Trustworthy AI, NIST AI RMF trustworthy characteristics, NITI Aayog Responsible AI, India AI Governance Guidelines, seven sutras, AI literacy, trade offs',
    summary='Responsible AI principles and the seven NIST characteristics, turned into checks.',
    keywords=['responsible AI', 'OECD', 'UNESCO', 'NIST characteristics', 'AI policy'],
    recap='<p>Principles say what good looks like. They only protect people when each one becomes a measurable check with an owner and evidence.</p>',
    added='2026-12-03')
