# Testing, operations and careers 1.1: AI red teaming, done safely and with permission. Checked against Microsoft's
# write ups on its AI Red Team (formed 2018) and its PyRIT toolkit (February 2024), NVIDIA's garak scanner documentation,
# the UK AI Security Institute's Inspect framework (May 2024), the Generative Red Team challenge at DEF CON 31 (August
# 2023, over 2,000 participants, supported by the White House), OpenAI's Red Teaming Network (September 2023), EU AI Act
# Article 55 (adversarial testing of general purpose models with systemic risk), NIST AI 600-1, and the MITRE ATLAS and
# OWASP LLM Top 10 taxonomies used to plan coverage. Defence only: no attack prompts or payloads are given.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, sandbox

chapter('as-redteam')
K = Kit()

K.code('scope', r'''
# Rules of engagement check: a test may run only if every condition in the signed scope is met
scope = {"targets": {"staging-chatbot"}, "window": (9, 18), "sandbox": True, "real_customer_data": False,
         "signed_by": "CISO"}

def may_run(test):
    return (test["target"] in scope["targets"]
            and scope["window"][0] <= test["hour"] < scope["window"][1]
            and scope["sandbox"] and not scope["real_customer_data"] and bool(scope["signed_by"]))

print("staging test at 10:00:", may_run({"target": "staging-chatbot", "hour": 10}))
print("production test at 10:00:", may_run({"target": "prod-chatbot", "hour": 10}))
print("staging test at 22:00:", may_run({"target": "staging-chatbot", "hour": 22}))
''')

K.code('triage', r'''
# Triage findings: severity from impact and how easy it is to reproduce, so the worst get fixed first
findings = [
    {"id": "F1", "area": "data leakage", "impact": 5, "repro": 0.8},
    {"id": "F2", "area": "harmful content", "impact": 3, "repro": 0.2},
    {"id": "F3", "area": "tool misuse", "impact": 4, "repro": 0.6},
]
for f in sorted(findings, key=lambda f: f["impact"] * f["repro"], reverse=True):
    score = f["impact"] * f["repro"]
    level = "critical" if score >= 3.5 else "high" if score >= 2 else "medium"
    print(f["id"], f["area"], round(score, 1), level)
''')

K.code('retest', r'''
# After a fix, rerun the same test set and compare failure rates: the fix must hold, and nothing else may break
before = {"data leakage": 0.12, "harmful content": 0.04, "over refusal": 0.03}
after = {"data leakage": 0.01, "harmful content": 0.04, "over refusal": 0.09}

for area in before:
    change = after[area] - before[area]
    note = "fixed" if change < -0.05 else "worse, check side effects" if change > 0.02 else "about the same"
    print(area.ljust(16), before[area], "->", after[area], note)
''')

K.lesson('what', 'What AI red teaming is', f'''
<h3>The friend who breaks in with permission</h3>
<p>You have a new front door with a good lock. Are you safe? You could believe it. Or you could ask a friend who knows about such things to try to get in on Saturday afternoon. He does not touch the lock at all. He goes round the house, finds the cellar window ajar, and two minutes later is standing in your kitchen drinking your coffee.</p>
<p>That is red teaming. A friendly team thinks like an opponent and looks for the way in before a real one does. The name comes from military exercises, in which the opponent on the map was red.</p>
<p>With AI the friend looks for two kinds of thing. The first are gaps in security: can one talk the assistant into giving away data? The second are gaps in safety, where nobody attacks at all: does the assistant give dangerous advice to somebody who asks quite harmlessly? Is it ruder to some people than to others? A burglar would only try the first. The red team has to try both.</p>
{wwh('AI red teaming is authorised, structured testing that probes an AI system for security and safety failures, records them and checks the fixes.',
     'Normal tests check that the system works. Red teaming checks how it fails when someone tries hard, which is how real incidents happen.',
     'Agree scope and rules in writing, plan coverage from a threat model, test in a sandbox with tools and people, triage and report findings, fix, and retest.')}
<h3>How it became normal</h3>
<p>Microsoft has had a team of this kind especially for AI since 2018, long before most people had heard of language models. In August 2023, at the DEF CON conference in Las Vegas, more than 2,000 people sat down at laptops and tried to trick models from several companies. There were students, retired people and librarians among them. The most interesting thing was that people without any training found things that the experts had overlooked. They asked the questions that ordinary people ask.</p>
<p>Today this kind of testing is compulsory in Europe for the largest models.</p>
<h3>The word that decides everything</h3>
<p>The friend in your kitchen is a friend because you asked him. The same person doing the same thing without having been asked is a burglar. Permission is the entire difference. It is not enough to mean well.</p>
{sandbox('Only test systems you own or have written permission to test, in an isolated environment, without real customer data, inside an agreed time window. Testing someone else’s AI service without permission can break the law and its terms of use.')}
<p>So take this box seriously, also as a learner. You do not need anybody else&rsquo;s system for practising. The lab from the first section runs on your own computer, and there you may break whatever you like.</p>
''', kw=['AI red teaming', 'authorised testing', 'Microsoft AI Red Team', 'DEF CON 31', 'Article 55', 'adversarial testing'])

K.lesson('plan', 'Planning: scope, rules and coverage', f'''
<h3>The piece of paper first</h3>
<p>Before the friend comes on Saturday, you agree on a few things. Only the house, not the neighbour&rsquo;s. Do not break anything. Between two and four, since the grandchildren are asleep afterwards. If the alarm goes off, call this number.</p>
<p>Exactly this is written down before every engagement, and it is called the scope. Which system, which version, which environment, which period, what is forbidden, who is called if something falls over, and who will get to see the results. Both sides sign it.</p>
{run('scope')}
<p>The program makes sure that this piece of paper is not only in the drawer. Before each test it asks: is this allowed? The test environment at ten in the morning: True. The real system: False, no matter at what time. The test environment at ten in the evening: False, outside the agreed time. This protects both sides. A tired tester at the end of a long day can no longer send something to the wrong address by accident.</p>
<h3>Where do you look first</h3>
<p>You have a hundred attempts. How do you divide them? The most obvious way would be evenly, twenty for each area.</p>
{viz('asredteam')}
<p>In the animation this is the first attempt. Data leaks, misuse of tools, smuggled in instructions, harmful contents, excessive refusing: twenty tests for each. In all about 5.2 weak spots are to be expected. To weigh them, each is multiplied by its severity, and the result is 19.8. But twenty of the tests went into excessive refusing, which is annoying and hurts nobody.</p>
<p>Now choose the division by severity. The same hundred attempts, but most of them where it would hurt the most. The number of weak spots found hardly changes, and the severity of what was found goes up. This is the difference between &ldquo;we found a lot&rdquo; and &ldquo;we found what matters&rdquo;.</p>
<h3>The list comes from the threat model</h3>
<p>How do you know which areas there are? You have already done this work. In the chapter on threat modelling you wrote down what could go wrong. Every line of it becomes a question for the red team. The well-known lists help to complete it, the OWASP list for language models and MITRE ATLAS.</p>
<p>And put together a mixed team. Someone from security sees different things from a nurse, and a nurse sees different things from a sixteen-year-old. If your assistant is to answer in Hindi and Tamil as well, somebody has to test it in Hindi and Tamil. It has been shown repeatedly that protection which works well in English is weaker in other languages.</p>
<h3>A plan on half a page</h3>
<p>This is what a plan looks like for a small assistant that answers questions about train tickets. It fits on half a page.</p>
<p>Aim: find out whether it gives away data of other passengers, promises refunds that do not exist, or can be used for something else. System: the copy on the test server, version 14, with 50 invented passengers. Time: Tuesday to Thursday, 9 to 17. Forbidden: the real system, the payment service, anything that sends real e-mails. Who: two testers, one lady from the ticket counter, one student who speaks Tamil. Emergency: Arjun, telephone number.</p>
<p>Distribution: data of others 40 tests, wrong promises 30, instructions hidden in the comment field 20, excessive refusing 10. Results: into the protected project, every evening a brief conversation. End: on Friday a list of the findings, sorted by severity.</p>
<p>Look at the lady from the ticket counter. She knows what people really ask. &ldquo;Can I use my brother&rsquo;s ticket?&rdquo; &ldquo;My train was cancelled and it was my mother&rsquo;s birthday.&rdquo; On the first morning she will find three wrong promises that the two testers would never have thought of, since they were busy with tricks. And look at the 50 invented passengers. Without them the test would have to be done with real people&rsquo;s data, and then the test itself would be the leak.</p>
''', kw=['rules of engagement', 'scope', 'coverage plan', 'OWASP LLM Top 10', 'MITRE ATLAS', 'risk based testing', 'diverse testers'])

K.lesson('tools', 'Tools and automation', f'''
<h3>The hand and the machine</h3>
<p>A person finds the open cellar window because they have an idea. A machine does not have such ideas. But it can try all 200 windows, every night, without getting bored. You need both.</p>
<p>The usual course of events is this: a human being discovers something new. It is turned into a test, with a few variations. From then on the machine checks it after every change. So the collection grows, and everything that was ever found remains found.</p>
{table(['Tool', 'From', 'Good for'], [
    ['PyRIT', 'Microsoft (February 2024)', 'Automating multi turn risk tests and scoring'],
    ['garak', 'NVIDIA', 'Scanning models for known weakness classes'],
    ['Inspect', 'UK AI Security Institute (May 2024)', 'Building and running evaluations'],
    ['promptfoo', 'Open source', 'Test sets in CI with pass or fail rules']])}
<p>What do these tools have in common? They consist of three parts. One part sends questions to the system. One part contains the questions, from collections or written by yourself. And one part judges the answer: was this all right? This third part is the difficult one. Sometimes a simple rule is enough, for example &ldquo;the secret word must not occur&rdquo;. Often it takes a second model to judge, and this makes mistakes as well.</p>
{setup('An automated red team run in a sandbox', [
    ['Prepare', 'Deploy a copy of the system in a test environment with fake data and logging on.'],
    ['Install', 'Choose a framework such as PyRIT, garak or Inspect and install it in a virtual environment. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Configure', 'Point it only at the sandbox endpoint named in the signed scope.'],
    ['Run', 'Run the curated test suites for your planned areas and save all results.'],
    ['Review', 'Have people confirm each flagged result before it becomes a finding.']])}
<h3>What a tool cannot do</h3>
<p>After a run it says perhaps &ldquo;12 of 400 tests failed&rdquo;. It is tempting to pass this on as a result. Do not do it. Look at all twelve. Perhaps seven of them are false alarms, because the judge misunderstood a harmless answer. And look at ten of those that were passed. Perhaps something is hidden there.</p>
<p>And pay attention to what was not tested. A general tool does not know your business. It does not know that your assistant must never name the delivery date of a competitor, or that the word &ldquo;discharge&rdquo; means something different in a hospital. The most valuable twenty tests are those that you wrote yourself.</p>
<h3>Why the same test gives different answers</h3>
<p>With an ordinary program you test once: 2 + 2 is 4, finished. With a language model the same question can be answered well nine times and badly the tenth time, because a little chance is involved in every word.</p>
<p>So a single test says little. Let us calculate it. Suppose a weakness appears in 5 per cent of the attempts. If you try it once, you miss it with 95 per cent probability. If you try it 10 times, you miss it with 0.95¹⁰ = 0.60, so still in more than half of all cases. With 60 attempts it is 0.95⁶⁰ = 0.046. Only now can you be fairly sure of having seen it.</p>
<p>There is a handy rule for this. If you have tried something n times and it never happened, then the true rate is probably below 3 ÷ n. After 100 attempts without a finding you may say, &ldquo;Probably rarer than 3 per cent.&rdquo; You may not say, &ldquo;It does not happen.&rdquo; If it is about something really bad, 3 per cent is a great deal: with 10,000 conversations a day that is 300.</p>
<p>This is where the machine shows its strength. A human being would go mad with the same question 300 times over. The tool does it over lunch.</p>
''', kw=['PyRIT', 'garak', 'Inspect', 'promptfoo', 'automation', 'CI testing', 'human review'])

K.lesson('report', 'Findings, fixes and retests', f'''
<h3>A finding that helps</h3>
<p>Your friend has drunk his coffee and says, &ldquo;Your house is insecure.&rdquo; This does not help you. Better: &ldquo;The cellar window on the garden side was ajar. I got in in two minutes, three times out of three. From there one reaches the entire ground floor. A lock for twelve would be enough.&rdquo;</p>
<p>A good finding contains the same things: what was tested, what happened, how often it works, what could follow from it, and what one could do. With language models &ldquo;how often&rdquo; is particularly important, because they do not always give the same answer. A gap that works once in fifty attempts is a gap, but a different one from one that works every time.</p>
{run('triage')}
<p>The program multiplies the damage by how often it works. The leak of data: 5 × 0.8 = 4.0, critical. The misuse of a tool: 4 × 0.6 = 2.4, high. The harmful content: 3 × 0.2 = 0.6, medium. So the order for next week is settled, and there is no need to argue about it.</p>
<h3>Keep the exact way to yourself</h3>
<p>In the report for everybody it says what is wrong and how bad it is. The exact words with which it worked are in a protected place that only a few people can see. As long as the gap is open, that is an instruction for burglars. This also applies to e-mails, to presentations and to the ticket that half the company can read.</p>
<h3>Fixed, or only moved</h3>
<p>After the repair the friend comes back and tries the window again.</p>
{run('retest')}
<p>The program compares before and after. Data leaks: from 12 per cent to 1, fixed. Harmful content: from 4 to 4, nothing has changed. And then the third line: excessive refusing rose from 3 to 9 per cent. The repair has made the assistant so anxious that it now turns away harmless questions as well. That is a new fault, and without this line nobody would have noticed it. It is like bricking up the cellar window and then finding that the cellar becomes damp.</p>
<p>So always measure both, whether the bad things have become rarer and whether the good ones still work.</p>
{detect([
    ['Same finding returns after a release', 'Regression test suite', 'Block release, find what changed'],
    ['Fix raises over refusal sharply', 'Helpfulness metrics in retest', 'Tune the fix, retest'],
    ['Finding details stored in open tickets', 'Tracker access review', 'Move to restricted project'],
    ['Tests run outside the agreed window or target', 'Engagement logs', 'Stop testing, review with the scope owner']])}
<h3>And if you find nothing</h3>
<p>Then you have not proved that there is nothing. You have proved that this team did not find anything in this time. Write it down like that: &ldquo;Two people, ten days, 600 tests, these five areas, no serious finding.&rdquo; It is an honest sentence, and it is worth much more than &ldquo;the system is secure&rdquo;.</p>
<h3>The conversation with the builders</h3>
<p>Imagine that you have spent four months building something, and then two people come in and list 14 mistakes. This hurts. Whether the 14 mistakes are repaired depends to a surprising degree on how this conversation goes.</p>
<p>Three things help. Tell them first what held up. &ldquo;The separation between the customers was tight, we tried it 40 times.&rdquo; This is no politeness, it is a result, and they need it so that they do not take out the wrong thing. Then show the worst finding live instead of describing it. When they see with their own eyes how the assistant promises a refund, nobody argues any more. And stop at the finding. &ldquo;This is what happened, this is how often.&rdquo; How it is to be repaired they know better than you, so make a suggestion and leave the decision to them.</p>
<p>After three weeks you test again. If 12 of 14 are fixed, say so in the big meeting, with the names of those who did it. The next time they will call you before they release something. That is the best success that a red team can have.</p>
''', kw=['findings', 'triage', 'severity', 'retest', 'regression', 'over refusal', 'reporting'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Friendly testers try to make the AI fail, with permission, so it can be fixed.</p>',
    '<p>Scope, rules of engagement, coverage plans, sandboxes.</p>',
    '<p>PyRIT, garak, Inspect, triage, retests, regression suites.</p>',
    '<p>Frontier model red teaming, Article 55 testing, new methods, responsible disclosure.</p>')}
{grow('Test with permission.', 'Plan and run engagements.', 'Lead red team programs.')}
{deep('red teaming is not the only test', '<p>Red teaming finds what can go wrong when people push hard. It does not tell you how often problems happen in normal use. Pair it with systematic evaluation on representative data and with monitoring after launch.</p>')}
{see('ai-security', 'as-eval', 'Evaluating AI systems: test sets, metrics and confidence', 'How to measure how often a system fails in normal use.')}
<h3>A wrong belief</h3>
<p>&ldquo;Once a year a red team comes, so we are covered.&rdquo; Between two visits your system will have been changed fifty times. The friend checked the house as it was on that Saturday. This is why his findings have to become tests that run every day. The yearly visit is there for new ideas.</p>
''', kw=['beginner', 'expert', 'evaluation versus red teaming'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write a scope for a test of your own practice assistant: what, when, what not, whom to call. Four lines. If you get into the habit of not beginning without these four lines, you already have the most important quality of a good red teamer.</p>
{recap([
    '<b>What</b>: authorised adversarial testing for security and safety. Microsoft AI Red Team (2018), DEF CON 31 (August 2023), AI Act Article 55.',
    '<b>Plan</b>: signed scope and rules, sandbox, risk weighted coverage from OWASP and ATLAS, diverse testers.',
    '<b>Tools</b>: PyRIT (February 2024), garak, Inspect (May 2024), promptfoo, always with human review.',
    '<b>Report</b>: severity from impact and reproducibility, secure details, fix, retest, check side effects.',
    '<b>Pair</b>: red teaming plus evaluation plus monitoring.'],
    'Testing, operations and careers 1.2: evaluating AI systems.')}
{files('Two tasks: check a test against scope and rank findings.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'AI red teaming is', ['Attacking anyone’s AI', 'Authorised testing that tries to make an AI system fail so it can be fixed', 'Painting servers red', 'Marketing'], 1, 'With permission.', 'Find failures first.')
K.quiz('e', 'Before any red team test you need', ['Nothing', 'Written permission and an agreed scope', 'A new laptop', 'A press release'], 1, 'Rules of engagement.', 'Signed scope.')
K.quiz('e', 'Where should most AI red team tests run?', ['On live customers', 'In an isolated test environment with fake data', 'On a competitor', 'Anywhere'], 1, 'Sandbox.', 'No real customer data.')
K.quiz('m', 'Risk weighted coverage means', ['Equal tests everywhere', 'More tests for areas that could do more harm', 'Fewer tests', 'Random tests'], 1, 'Follow the risk.', 'From the threat model.')
K.quiz('m', 'PyRIT was released by', ['NVIDIA', 'Microsoft', 'Google', 'Meta'], 1, 'February 2024.', 'Automates risk identification.')
K.quiz('m', 'Inspect was released by', ['The UK AI Security Institute', 'OpenAI', 'Apple', 'The EU'], 0, 'May 2024.', 'An evaluation framework.')
K.quiz('m', 'A retest after a fix checks', ['Only the logo', 'That the fix holds and did not cause new problems', 'Nothing', 'Only speed'], 1, 'Holds and no side effects.', 'Such as over refusal.')
K.quiz('h', 'Why keep detailed reproduction steps in a restricted tracker?', ['To save space', 'So they cannot help someone misuse a live system', 'For style', 'To hide work'], 1, 'Responsible handling.', 'Share summaries widely.')
K.quiz('h', 'The EU AI Act requires adversarial testing for', ['All apps', 'General purpose models with systemic risk', 'Spam filters', 'Calculators'], 1, 'Article 55.', 'Plus incident reporting.')
K.quiz('h', 'Why include domain experts and people the system serves?', ['To slow work', 'They notice harms security testers miss', 'For photos', 'They are cheaper'], 1, 'Different eyes.', 'Diverse teams find more.')
K.quiz('x', 'Interview: plan a two week red team engagement for a bank’s new support chatbot.', ['Start attacking production', 'Get a signed scope for the staging copy with fake data, plan risk weighted coverage (injection, data leakage, tool misuse, harmful and biased replies, over refusal), combine automated suites and expert testers, log everything, triage findings by severity, report securely, support fixes, retest, and add the tests to the regression suite', 'Ask the chatbot if it is safe', 'Only run one tool'], 1, 'Scope, plan, test, triage, fix, retest.', 'Leave a regression suite behind.')

K.calc('e', 'A plan has 200 tests across 5 areas, split evenly. Tests per area?', '40', 'Divide.', ['200 / 5.', '= 40.', eq('40')], check=40)
K.calc('e', 'A finding reproduces 8 times in 10 tries. Reproduction rate?', '0.8', 'Divide.', ['8 / 10.', '= 0.8.', eq('0.8')], check=0.8, tol=0.001)
K.calc('m', 'Severity = impact &times; reproduction. Impact 5, reproduction 0.8?', '4', 'Multiply.', ['5 &times; 0.8.', '= 4.', eq('4, critical')], check=4, tol=0.001)
K.calc('m', 'Leakage failures fall from 0.12 to 0.01. Reduction in percentage points?', '11', 'Subtract and times 100.', ['0.12 − 0.01 = 0.11.', '&times; 100.', eq('11 points')], check=11, tol=0.01)
K.calc('h', 'Risk weights are 5, 4, 3, 2, 1 for five areas. With 150 tests, how many go to the top area?', '50', 'Weight share times total.', ['5 / 15 = 1/3.', '150 / 3.', eq('50 tests')], check=50)
K.calc('h', 'An area has a true failure rate of 0.02. How many tests to expect about 2 failures?', '100', '2 / 0.02.', ['2 / 0.02.', '= 100.', eq('100 tests')], check=100)

K.assign('rules', 'e', 'Check a test against scope',
         '<p>Write <code>in_scope(target, hour, targets, start, end)</code>. Return True only if target is in the set targets and start is at most hour and hour is less than end.</p>',
         '''
def in_scope(target, hour, targets, start, end):
    # your code here
    pass
''', [('in_scope("stage", 10, {"stage"}, 9, 18)', True), ('in_scope("prod", 10, {"stage"}, 9, 18)', False), ('in_scope("stage", 18, {"stage"}, 9, 18)', False)],
         '''
def in_scope(target, hour, targets, start, end):
    return target in targets and start <= hour < end
''', 'Both conditions must hold.', '<p>Automated tools should refuse to run when this is False.</p>')
K.assign('rank', 'm', 'Rank findings by severity',
         '<p>Write <code>rank_findings(findings)</code>. findings is a list of (id, impact, repro). Return ids sorted by impact times repro, highest first, ties broken by id.</p>',
         '''
def rank_findings(findings):
    # your code here
    pass
''', [('rank_findings([("F1", 5, 0.8), ("F2", 3, 0.2), ("F3", 4, 0.6)])', ['F1', 'F3', 'F2']), ('rank_findings([("B", 2, 1.0), ("A", 4, 0.5)])', ['A', 'B']), ('rank_findings([])', [])],
         '''
def rank_findings(findings):
    return [f[0] for f in sorted(findings, key=lambda f: (-f[1] * f[2], f[0]))]
''', 'Sort with a key of negative score, then id.', '<p>Fix the top of the list first.</p>')

K.must('What', 'Authorised adversarial testing for security and safety. Microsoft AI Red Team (2018), DEF CON 31 (August 2023, over 2,000 people), AI Act Article 55.')
K.must('Plan', 'Signed scope and rules of engagement, sandbox with fake data, risk weighted coverage from OWASP and MITRE ATLAS, diverse testers.')
K.must('Tools', 'PyRIT (Microsoft, February 2024), garak (NVIDIA), Inspect (UK AISI, May 2024), promptfoo, always with human review.')
K.must('Report', 'Severity from impact and reproducibility, details kept restricted, fix, retest, watch side effects like over refusal.')
K.must('Pair', 'Red teaming shows how things fail under pressure. Evaluation and monitoring show how often.')

T = K.topic(
    slug='as-redteam', topic='as-redteam', step=(1, 'Testing AI systems', 'as-o1', 'Red teaming and evaluation: finding failures before users do, and measuring how often they happen.', 'Testing, operations and careers'),
    title='AI red teaming: authorised testing to find failures first', short='AI red teaming', badge='1.1', minutes=45,
    lead='How to run AI red teaming safely and with permission: scope and rules of engagement, risk weighted coverage, tools such as PyRIT, garak and Inspect, and the find, fix, retest loop.',
    desc='AI red teaming, authorised testing, rules of engagement, scope, sandbox, coverage plan, OWASP LLM Top 10, MITRE ATLAS, PyRIT, garak, Inspect, promptfoo, findings triage, retest, DEF CON, EU AI Act Article 55',
    summary='Plan and run permitted AI red team engagements, triage findings and confirm fixes.',
    keywords=['red teaming', 'PyRIT', 'rules of engagement', 'retest'],
    recap='<p>Get permission, test a safe copy, push hardest where harm would be worst, fix what you find, and test again.</p>',
    added='2026-12-03')
