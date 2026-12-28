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
<h3>A family without rules</h3>
<p>Imagine a large family on holiday together. Nobody has talked about anything. On the first evening one person wants to have quiet at nine, and the other turns up the music. Nobody is wicked. They simply never agreed on what &ldquo;a nice evening&rdquo; means.</p>
<p>It is the same with a team that builds AI. One person thinks a model is good if it is right in 95 per cent of the cases. Another asks who the other 5 per cent are. A third wants it finished by Friday. If they never talk about what matters to them, then the one who shouts loudest decides, or the calendar does.</p>
<p>Principles are this conversation, held in advance and written down. They are short sentences about what the system must respect: treat people fairly, say openly that a machine is answering, protect what is private, let a human being decide where it matters.</p>
{wwh('Responsible AI principles are agreed values that AI systems must respect, such as fairness, transparency, privacy, safety and accountability.',
     'Without shared values, each team decides alone what is acceptable, and harms slip through. Laws now expect organisations to show how they apply these values.',
     'Pick a framework, turn each principle into measurable checks, give each check an owner, and keep evidence.')}
<h3>A sentence on the wall does nothing</h3>
<p>Many companies have beautiful principles on their website. &ldquo;We are committed to fairness.&rdquo; This costs nothing and helps nobody. Between the sentence and an effect there are four steps.</p>
<p>The sentence: we treat applicants fairly. The question: how would we notice that we do not? The measurement: the share of approvals must not differ by more than 5 percentage points between two groups. The person: Meera checks this every month and is allowed to stop the system.</p>
<p>Only with the fourth step has the principle become something real. If one of the four is missing, the entire thing hangs in the air. Remember this chain. You will find it again in the program at the end of this chapter, in which such rules are turned into code.</p>
{scene('school rules', '<p>A school may say “be kind and be fair”. That only works when it becomes real rules: everyone gets a turn on the swings, and a teacher listens when a child complains. AI principles need the same step from values to checkable rules.</p>')}
<p>In a school it works in the same way. &ldquo;Be kind&rdquo; is a wish. &ldquo;Everybody gets a turn on the swing, five minutes each, and Mrs Silva looks at the clock&rdquo; is a rule that a child can understand and rely on.</p>
''', kw=['responsible AI principles', 'values', 'ethics', 'governance', 'trustworthy AI'])

K.lesson('frameworks', 'The main principle sets', f'''
<h3>Many cooks, nearly the same soup</h3>
<p>Between 2016 and today governments, companies and churches have written more than a hundred such lists. If you put them next to one another, you notice something reassuring: they say nearly the same thing. People from very different countries came to similar answers.</p>
<p>Let us look at the most important ones, and at what is special about each.</p>
<p>The OECD, an organisation of mostly wealthy countries, was early, in May 2019. Its principles were updated in May 2024, because by then there were language models. They are important because governments signed them and because its description of what an AI system is was taken over into laws.</p>
<p>UNESCO, the United Nations organisation for education and culture, followed in November 2021. Its recommendation was adopted by all 193 member states at that time. It puts human dignity at the beginning and also asks about the environment and about poorer countries.</p>
<p>The European Union asked a group of experts, who in April 2019 named seven requirements. A few years later much of it became law. If you know the seven points, you will find your way around in the EU AI Act more quickly.</p>
<p>NIST in the United States published its AI Risk Management Framework in January 2023. It is written for people who have to work with it on a Monday morning, and is therefore our favourite for practising.</p>
<p>India wrote Responsible AI for All in 2021. In November 2025 the ministry MeitY presented guidelines with seven sutras. The word means a thread or a short guiding sentence. They rely on existing laws and on voluntary measures rather than on a large new law.</p>
{table(['Framework', 'From', 'Year', 'Key idea'], [
    ['OECD AI Principles', 'OECD members and partners', '2019, updated 2024', 'Five values based principles'],
    ['UNESCO Recommendation', '193 member states', '2021', 'Human rights and dignity first'],
    ['Ethics Guidelines for Trustworthy AI', 'EU expert group', '2019', 'Seven requirements'],
    ['NIST AI RMF', 'US standards body', '2023', 'Seven trustworthy characteristics'],
    ['Responsible AI for All', 'NITI Aayog, India', '2021', 'Seven principles'],
    ['India AI Governance Guidelines', 'MeitY, India', '2025', 'Seven sutras, light touch rules']])}
{run('compare')}
<p>The program compares three of the lists as sets. In all three there are accountability, fairness, robustness and transparency. This is the common core. After that it shows what appears only in one of them or is not common to all: human rights with the OECD, human oversight and wellbeing with the EU group, reliability and safety with NIST.</p>
<p>Look closely at one detail. Privacy appears both with the EU and with NIST, although the heading says &ldquo;only here&rdquo;. The program subtracts only what all three have in common, and in the short list for the OECD privacy was not entered as a separate word. In the original text it is mentioned, only elsewhere. This is a good lesson: if you compare frameworks by keywords, you compare how somebody made the list. Before you say &ldquo;they forgot privacy&rdquo;, read the text.</p>
<h3>Which one should you take</h3>
<p>For learning, take NIST. If you sell in Europe, you need the law, and the seven requirements are a good entrance. If you work in India, read the guidelines from MeitY. What matters less is which one you choose. What matters is that everybody in the house uses the same one, so that people do not argue about words.</p>
''', kw=['OECD AI Principles', 'UNESCO Recommendation', 'EU HLEG', 'NIST AI RMF', 'NITI Aayog', 'India AI Governance Guidelines', 'seven sutras'])

K.lesson('seven', 'The seven NIST characteristics in plain words', f'''
<h3>Seven questions to a stranger&rsquo;s machine</h3>
<p>Suppose that somebody wants to sell your hospital a program that decides which patient is treated first. You have half an hour with the salesperson. The seven characteristics from NIST are seven good questions.</p>
<p>Does it work, and does it work again tomorrow? This is valid and reliable. &ldquo;Valid&rdquo; means that it measures the right thing. A thermometer that always shows 37 degrees is reliable, but not valid.</p>
<p>What happens if it is wrong? This is safe. A film recommendation that is wrong costs you an evening. Here somebody may die.</p>
<p>What happens if somebody attacks it or the power fails? This is secure and resilient. Resilient means that it gets back on its feet.</p>
<p>Who is responsible, and can one find out how it is used? This is accountable and transparent. If the answer is &ldquo;the algorithm&rdquo;, then the conversation is over.</p>
<p>Can a doctor understand why it put this patient in third place? This is explainable and interpretable.</p>
<p>What does it do with the patient files? This is privacy enhanced.</p>
<p>Is it equally good for old and young, for women and men, for dark and light skin? This is fair with harmful bias managed. Notice the careful wording. It does not say &ldquo;free of bias&rdquo;, since nobody can promise that. It says that somebody knows about it and does something.</p>
{table(['Characteristic', 'In plain words', 'One piece of evidence'], [
    ['Valid and reliable', 'It works, again and again', 'Accuracy on fresh test data'],
    ['Safe', 'It does not endanger people', 'Hazard analysis, safe fallbacks'],
    ['Secure and resilient', 'It resists attacks and recovers', 'Threat model, red team report'],
    ['Accountable and transparent', 'Someone owns it, people can see how it is used', 'Owner in the inventory, user notice'],
    ['Explainable and interpretable', 'People understand its answers', 'Reasons shown with each decision'],
    ['Privacy enhanced', 'Personal data is protected', 'Data minimisation, retention limits'],
    ['Fair with harmful bias managed', 'No unfair treatment of groups', 'Error rates compared across groups']])}
<p>The third column is the decisive one. For each characteristic it asks for one piece of evidence. &ldquo;We take security very seriously&rdquo; is not evidence. &ldquo;Here is the report of the test from March, and here are the four points that we have repaired&rdquo; is.</p>
{viz('asprinciple')}
<p>The animation goes through the seven with a loan program. At the beginning only the first three boxes are ticked, and this is typical: the technical things have been done, because technicians built it. Then come four gaps in a row: no named owner, no reasons, no deletion of data, no comparison of groups. At the end it says 3 of 7. Tick two further boxes yourself and play it again. You will notice that no single box can make up for another. A very accurate program without an owner is still a program without an owner.</p>
{run('check')}
<p>The program does the same with a different set of evidence and arrives at 4 of 7. For three characteristics it prints GAP: safe, accountable and transparent, privacy enhanced. Note what it does not do. It does not calculate a mark such as &ldquo;57 per cent trustworthy&rdquo;. A bridge of which four out of seven pillars are standing is not 57 per cent safe either. The list of gaps is the result.</p>
''', kw=['valid and reliable', 'safe', 'secure and resilient', 'accountable', 'transparent', 'explainable', 'privacy enhanced', 'fair', 'harmful bias'])

K.lesson('tension', 'When principles pull against each other', f'''
<h3>The tent and the four ropes</h3>
<p>If you have ever put up a tent, you know this: you pull one rope tight, and on the other side the canvas goes slack. A good tent is one in which all the ropes are a little too loose and it stands all the same.</p>
<p>Principles pull against each other in this way. Here are three examples from real life.</p>
<p>You want to check whether your program treats women and men alike. For this you must know who is a woman and who is a man. For reasons of privacy you have never asked. So now you have to collect more personal data in order to be fair.</p>
<p>You have two models. One is right in 88 of 100 cases, and one can explain it in three sentences. The other is right in 92, and nobody understands it. For a film recommendation you take the second. For a prison sentence you would hesitate, and rightly so.</p>
<p>You want to be open and explain how your fraud detection works. On the next day the fraudsters read the explanation as well.</p>
{versus('Common trade offs', ['Pulling one way', 'Pulling the other way', 'A sensible middle'], [
    ['Fairness checks need group data', 'Privacy says collect less', 'Collect only for testing, protect it, delete it after'],
    ['Accuracy from a complex model', 'Explainability from a simple one', 'Use explanation tools, or a simple model where stakes are high'],
    ['Transparency to users', 'Security against gaming', 'Explain the main factors, not the exact thresholds']],
    'Write the trade off down and name who decided.')}
<p>The third column shows that there is usually a middle. But the middle has to be chosen by somebody, and it always costs something on both sides.</p>
<h3>Writing it down so that it holds</h3>
<p>There is no formula. There is a good habit. Write four lines for every such decision: what pulled in which direction, what we chose, who decided, and when we shall look at it again.</p>
<p>An example. &ldquo;To check fairness we ask for the gender voluntarily. The data are kept separately, only two people can see them, and they are deleted after 90 days. Decided by Meera Rao on 4 March. We look at it again in September.&rdquo; This takes five minutes. A year later, when somebody asks why this field exists, this little note is worth more than any long policy.</p>
{note('A principle with no owner and no evidence is only a poster on the wall.', 'warn')}
''', kw=['trade off', 'fairness versus privacy', 'accuracy versus explainability', 'transparency versus security'])

K.lesson('practice', 'From principles to practice', f'''
<h3>The first hundred days</h3>
<p>Suppose you have been asked to introduce this in a company with 200 employees. Where do you begin?</p>
<p>First the list. You write to all departments and ask which programs with AI they use, including those that are built into something purchased. You expect five. You receive nineteen. For each one you write down who is responsible. For some there is nobody, and these are the most interesting ones.</p>
<p>Then you sort. What happens if the thing is wrong? A program that suggests meeting rooms goes to the bottom. A program that sorts applications goes to the top. You work only on the top three.</p>
<p>For these three you write rules that can be measured. Then you look at whether they are kept. Then you give the people affected a way to complain, with a name and a telephone number, and you try it out yourself. Only at the end do you write the beautiful policy, because now you know what must be in it.</p>
{run('policy')}
<p>The program shows how a principle becomes a line of code. Four rules, one model, and two of them fail. Calculate them yourself. The difference in approvals is 7.5 percentage points, and fewer than 5 are permitted: FAIL. Data are kept for 365 days, and at most 90 are permitted: FAIL. The users are told that they are talking to an AI, and a person looks at a rejection on request: twice PASS.</p>
<p>What happens now is more important than the program. If the model goes live all the same because the date has already been announced, then the rules were decoration. If somebody says &ldquo;not like this&rdquo; and is listened to, then your company has principles.</p>
<p>Where does the 5 come from? There is no law of nature behind it. People sat down together, thought about what would be defensible, and wrote it down. A different number may be right for a different application. It is only important that it is fixed before the measurement. Whoever chooses the limit after seeing the result always passes.</p>
{controls([
    ['AI policy', 'States the principles and who must follow them', 'Leadership and governance'],
    ['Inventory', 'Every AI system with owner and risk level', 'Governance team'],
    ['Launch checklist', 'Measurable rules each system must pass', 'Release process'],
    ['Appeal route', 'A person can review a decision', 'Customer service'],
    ['AI literacy training', 'Staff understand what AI can and cannot do', 'HR and team leads']])}
<p>The last row, training, is not only a good idea. In the European Union it has been a duty since 2 February 2025: whoever uses AI must see to it that the people who work with it know enough about it. This does not have to be a course with a certificate. An hour with real examples from one&rsquo;s own department is often better.</p>
''', kw=['AI policy', 'inventory', 'launch checklist', 'appeal', 'AI literacy', 'evidence'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>AI should be fair, safe, private, understandable, and someone should be in charge of it.</p>',
    '<p>OECD, UNESCO, EU HLEG, NIST and India’s guidelines say similar things in different words.</p>',
    '<p>Measurable checks, owners, evidence, appeal routes and AI literacy training.</p>',
    '<p>Trade off decisions, participation of affected groups, and policy work across countries.</p>')}
{grow('Know the values.', 'Turn them into checks.', 'Lead responsible AI programs.')}
{deep('principles versus law', '<p>Principles are voluntary. Laws such as the EU AI Act turn some of them into duties with fines. A good program uses principles for everything and law as the minimum.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Principles slow us down.&rdquo; In the first week this is true. But think of the Amazon program that was developed for years and then thrown away. Or of the airline that ended up before a tribunal. Whoever asks in week one &ldquo;How would we notice that it is unfair?&rdquo; may need three days more. Whoever asks after two years begins again from the start.</p>
''', kw=['beginner', 'expert', 'principles versus law'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose one principle that is important to you and walk it through the four steps: sentence, question, measurement, person. If you can do that for one, you can do it for all the others.</p>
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
