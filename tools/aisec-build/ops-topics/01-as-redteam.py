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
{talk('Red teaming means a friendly team acts like an adversary to find weaknesses before real attackers or real users do. For AI, it covers security problems such as prompt injection and data leaks, and safety problems such as harmful, biased or false output. Microsoft formed its AI Red Team in 2018. In August 2023 more than 2,000 people tested AI models from several companies at the DEF CON hacking conference, supported by the White House, in one of the largest public exercises. The EU AI Act now requires adversarial testing for the most capable general purpose models (Article 55). Red teaming is always done with written permission, on agreed systems, usually in a test environment.')}
{wwh('AI red teaming is authorised, structured testing that probes an AI system for security and safety failures, records them and checks the fixes.',
     'Normal tests check that the system works. Red teaming checks how it fails when someone tries hard, which is how real incidents happen.',
     'Agree scope and rules in writing, plan coverage from a threat model, test in a sandbox with tools and people, triage and report findings, fix, and retest.')}
{sandbox('Only test systems you own or have written permission to test, in an isolated environment, without real customer data, inside an agreed time window. Testing someone else’s AI service without permission can break the law and its terms of use.')}
''', kw=['AI red teaming', 'authorised testing', 'Microsoft AI Red Team', 'DEF CON 31', 'Article 55', 'adversarial testing'])

K.lesson('plan', 'Planning: scope, rules and coverage', f'''
{talk('Every engagement starts with a signed scope: which systems, which versions, which environments, what is off limits, the time window, who to call if something breaks, and how findings are reported. Then plan coverage. Use the threat model and frameworks such as the OWASP Top 10 for LLM applications and MITRE ATLAS to list the areas to test, such as prompt injection, sensitive data leakage, unsafe tool use, harmful content, bias and over refusal. Weight the plan by risk, so the areas that could do the most harm get the most tests. Mix people: security testers, domain experts, and people from groups the system serves, because they notice harms others miss.')}
{run('scope')}
{viz('asredteam')}
''', kw=['rules of engagement', 'scope', 'coverage plan', 'OWASP LLM Top 10', 'MITRE ATLAS', 'risk based testing', 'diverse testers'])

K.lesson('tools', 'Tools and automation', f'''
{talk('Manual testing finds creative problems. Automation runs thousands of checks every time the system changes. Microsoft released PyRIT, an open toolkit for automating risk identification in generative AI, in February 2024. NVIDIA’s garak scans language models for known weakness types. The UK AI Security Institute released Inspect, an open framework for evaluations, in May 2024. Teams also use promptfoo and similar tools to run test sets in CI. Automated tools work best with a curated test set that matches your own system and threat model, and their results still need human review.')}
{setup('An automated red team run in a sandbox', [
    ['Prepare', 'Deploy a copy of the system in a test environment with fake data and logging on.'],
    ['Install', 'Choose a framework such as PyRIT, garak or Inspect and install it in a virtual environment. New to this? <a href="../../subject.html?s=ai-security&amp;t=as-lab" target="_top">Set up your AI security practice lab</a> (Foundations 3.1) walks through every step.'],
    ['Configure', 'Point it only at the sandbox endpoint named in the signed scope.'],
    ['Run', 'Run the curated test suites for your planned areas and save all results.'],
    ['Review', 'Have people confirm each flagged result before it becomes a finding.']])}
{table(['Tool', 'From', 'Good for'], [
    ['PyRIT', 'Microsoft (February 2024)', 'Automating multi turn risk tests and scoring'],
    ['garak', 'NVIDIA', 'Scanning models for known weakness classes'],
    ['Inspect', 'UK AI Security Institute (May 2024)', 'Building and running evaluations'],
    ['promptfoo', 'Open source', 'Test sets in CI with pass or fail rules']])}
''', kw=['PyRIT', 'garak', 'Inspect', 'promptfoo', 'automation', 'CI testing', 'human review'])

K.lesson('report', 'Findings, fixes and retests', f'''
{talk('A finding should say what was tested, what happened, how often it reproduces, the impact, and a suggested fix. It should not include anything that would help someone misuse a live system, so detailed reproduction steps stay in the secure tracker. Triage by severity, which combines impact and how reliably the problem appears. Fixes go back to the builders. Then the red team retests with the same tests to confirm the fix holds, and checks that the fix did not cause new problems, such as the system refusing many harmless requests. Track results over time so leaders can see whether the system is getting safer.')}
{run('triage')}
{run('retest')}
{detect([
    ['Same finding returns after a release', 'Regression test suite', 'Block release, find what changed'],
    ['Fix raises over refusal sharply', 'Helpfulness metrics in retest', 'Tune the fix, retest'],
    ['Finding details stored in open tickets', 'Tracker access review', 'Move to restricted project'],
    ['Tests run outside the agreed window or target', 'Engagement logs', 'Stop testing, review with the scope owner']])}
''', kw=['findings', 'triage', 'severity', 'retest', 'regression', 'over refusal', 'reporting'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows red teaming is permitted testing to find failures first. A student can write a scope and a coverage plan. A professional runs engagements with tools and people, triages findings and confirms fixes. An expert leads programs for frontier models, designs new test methods and shares lessons with the community.')}
{ladder(
    '<p>Friendly testers try to make the AI fail, with permission, so it can be fixed.</p>',
    '<p>Scope, rules of engagement, coverage plans, sandboxes.</p>',
    '<p>PyRIT, garak, Inspect, triage, retests, regression suites.</p>',
    '<p>Frontier model red teaming, Article 55 testing, new methods, responsible disclosure.</p>')}
{grow('Test with permission.', 'Plan and run engagements.', 'Lead red team programs.')}
{deep('red teaming is not the only test', '<p>Red teaming finds what can go wrong when people push hard. It does not tell you how often problems happen in normal use. Pair it with systematic evaluation on representative data and with monitoring after launch.</p>')}
{see('ai-security', 'as-eval', 'Evaluating AI systems: test sets, metrics and confidence', 'How to measure how often a system fails in normal use.')}
''', kw=['beginner', 'expert', 'evaluation versus red teaming'])

K.lesson('recap', 'Chapter summary', f'''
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
