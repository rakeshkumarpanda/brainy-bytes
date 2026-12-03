# Foundations 1.1: what AI security and responsible AI are. Checked against Microsoft's post on Tay (March 2016, taken
# offline within a day), Reuters on Amazon's scrapped recruiting tool (October 2018), ProPublica "Machine Bias" on
# COMPAS (May 2016), the Dutch childcare benefits scandal (government resigned January 2021), Eykholt et al. "Robust
# Physical-World Attacks on Deep Learning Models" (2018, stop sign stickers), Moffatt v. Air Canada (BC Civil Resolution
# Tribunal, February 2024), Hong Kong police reports of the Arup deepfake video call fraud (HK$200 million, early 2024),
# the OECD AI Principles (2019, updated 2024), NIST AI 100-2 E2025 (March 2025) and the EU AI Act (in force 1 August
# 2024). This subject is about defence only.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls

chapter('as-intro')
K = Kit()

K.code('sort', r'''
# Sort real AI incidents into "security" (someone attacked it) and "responsible AI" (it harmed people on its own)
incidents = [
    ("Tay chatbot learned offensive replies from users", "attack", "2016"),
    ("Recruiting model scored women lower", "harm", "2018"),
    ("Stickers made a stop sign look like a speed sign", "attack", "2018"),
    ("Benefits fraud model wrongly flagged families", "harm", "2019"),
    ("Airline chatbot invented a refund rule", "harm", "2024"),
    ("Deepfake video call tricked a finance worker", "attack", "2024"),
]

security = [name for name, kind, year in incidents if kind == "attack"]
responsible = [name for name, kind, year in incidents if kind == "harm"]

print("AI security (an attacker was involved):")
for s in security:
    print("  -", s)
print("Responsible AI (no attacker, the system itself caused harm):")
for r in responsible:
    print("  -", r)
print(f"{len(security)} security, {len(responsible)} responsible AI. Both need defending.")
''')

K.code('cia', r'''
# Map AI problems to the classic security goals: Confidentiality, Integrity, Availability (CIA)
problems = {
    "model reveals a customer's phone number": "C",
    "poisoned data plants a hidden rule": "I",
    "prompt injection makes a bot do the wrong thing": "I",
    "someone copies the model by asking millions of questions": "C",
    "huge prompts make the service slow for everyone": "A",
    "tiny sticker changes what a camera model sees": "I",
}
names = {"C": "Confidentiality", "I": "Integrity", "A": "Availability"}

count = {"C": 0, "I": 0, "A": 0}
for problem, goal in problems.items():
    count[goal] += 1
    print(f"{names[goal]:16s} <- {problem}")
print("totals:", count)
''')

K.code('score', r'''
# A first risk score: likelihood (1 to 5) times impact (1 to 5) for an AI help desk bot
risks = [
    ("prompt injection through emails", 4, 4),
    ("bot invents a refund rule", 3, 4),
    ("training data leaks in answers", 2, 5),
    ("cost runs away from spam requests", 3, 2),
]
for name, likely, impact in sorted(risks, key=lambda r: -r[1] * r[2]):
    score = likely * impact
    level = "HIGH" if score >= 15 else "MEDIUM" if score >= 8 else "LOW"
    print(f"{score:3d} {level:6s} {name}")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What AI security and responsible AI are', f'''
{talk('AI is now inside phones, banks, hospitals, cars and government offices. That makes two questions very important. First, can someone trick, break or steal the AI? That is AI security. Second, even with nobody attacking it, is the AI fair, honest, safe and legal? That is responsible AI. The two overlap a lot. A chatbot that leaks a customer’s data is a security failure and a privacy failure at the same time. This subject teaches both, always from the side of the defender.')}
{wwh('AI security protects AI systems from people who want to misuse them. Responsible AI makes sure AI systems are fair, transparent, safe, private and accountable even when nobody attacks them.',
     'AI makes decisions about loans, jobs, health and safety, and it fails in new ways that normal software does not. Laws such as the EU AI Act now require both.',
     'Learn the new attacks in plain words, then the defences: careful design, testing in a sandbox, monitoring, documentation, governance and the law.')}
{scene('a new school bus', '<p>A school buys a new bus. Security asks: can a stranger get the keys, change the route or tamper with the brakes? Responsibility asks: is the driver trained, does the bus stop for every child, not only some, and does someone check it every morning? A safe school needs both answers to be yes. An AI system is the same.</p>')}
{note('In this subject every attack is explained only in plain words, so that you can recognise it and defend against it. You will never be asked to attack a system you do not own.', 'tip')}
''', kw=['AI security', 'responsible AI', 'trustworthy AI', 'AI safety', 'defence', 'overview'])

K.lesson('different', 'Why AI fails in new ways', f'''
{talk('Normal software follows rules a programmer wrote, line by line. A machine learning model learns its own rules from examples. So its behaviour depends on its data, and nobody can read every rule it learned. Large language models go further: they take orders written in plain language, so any text they read might try to give them orders. These three facts create new risks: poisoned data, inputs crafted to confuse the model, private data remembered by the model, and instructions hidden inside documents.')}
{versus('Normal software against AI systems', ['Question', 'Normal software', 'AI system'], [
    ['Where do the rules come from', 'A programmer writes them', 'Learned from data'],
    ['Can you read every rule', 'Yes, in the code', 'No, they are millions of numbers'],
    ['Same input, same output', 'Always', 'Not always for LLMs'],
    ['What can an attacker change', 'Code and inputs', 'Code, inputs, training data, prompts, documents it reads'],
    ['How do you test it', 'Check every rule', 'Measure on many examples and watch it in use']],
    'AI needs everything normal security does, plus new defences for data, models and prompts.')}
{risk('If an AI system is not defended, attackers can steer its answers, steal private data it learned, copy the model, or make it take harmful actions through the tools it can use. Even with no attacker, it can treat groups of people unfairly or invent facts that people rely on.')}
''', kw=['machine learning risk', 'learned rules', 'non determinism', 'attack surface', 'LLM', 'data dependence'])

K.lesson('incidents', 'Real incidents that shaped the field', f'''
{talk('Every rule in this subject came from something that really went wrong. In March 2016 Microsoft’s Tay chatbot learned offensive replies from users on Twitter and was taken offline within a day. In 2018 Reuters reported that Amazon dropped a recruiting model that scored women lower, because it learned from ten years of mostly male hiring. In 2016 ProPublica showed that the COMPAS risk score used in American courts made different kinds of mistakes for Black and white defendants. In the Netherlands, a benefits fraud system wrongly accused thousands of families, and the government resigned in January 2021. Researchers in 2018 showed that a few stickers could make a road sign model read a stop sign as a speed limit sign. In February 2024 a tribunal made Air Canada pay for a refund rule its chatbot invented. And in early 2024 a finance worker at the engineering firm Arup in Hong Kong paid out about 200 million Hong Kong dollars after a video call in which every other person was a deepfake.')}
{table(['Year', 'Incident', 'Type', 'Lesson for defenders'], [
    ['2016', 'Tay chatbot learned offensive replies', 'Security (poisoning by users)', 'Never let live users train a model without filters'],
    ['2016', 'COMPAS risk scores', 'Responsible AI (fairness)', 'Measure error rates for every group'],
    ['2018', 'Amazon recruiting model', 'Responsible AI (bias)', 'Old data carries old bias'],
    ['2018', 'Stop sign stickers', 'Security (evasion)', 'Test robustness in the real world'],
    ['2021', 'Dutch benefits scandal', 'Responsible AI (governance)', 'People must be able to challenge a decision'],
    ['2024', 'Air Canada chatbot', 'Responsible AI (misinformation)', 'The company owns what its bot says'],
    ['2024', 'Arup deepfake video call', 'Security (social engineering)', 'Verify payments through a second channel']])}
{run('sort')}
{viz('asmap')}
''', kw=['Tay', 'COMPAS', 'Amazon recruiting', 'stop sign stickers', 'Dutch benefits scandal', 'Air Canada', 'Arup deepfake', 'AI incidents'])

K.lesson('cia', 'The CIA triad for AI', f'''
{talk('Security people judge every problem against three goals, called the CIA triad. Confidentiality means secrets stay secret. Integrity means things are not changed by the wrong person. Availability means the system works when people need it. AI adds new ways to break each goal. A model can leak its training data, which hurts confidentiality. Poisoned data or a hidden prompt can change its behaviour, which hurts integrity. Huge or endless requests can overload it or run up a huge bill, which hurts availability. Responsible AI adds more goals: fairness, transparency, accountability and human oversight.')}
{table(['Goal', 'What it means', 'An AI way to break it', 'A defence'], [
    ['Confidentiality', 'Secrets stay secret', 'Model repeats private training data', 'Remove personal data, differential privacy, output filters'],
    ['Integrity', 'Only the right people change things', 'Poisoned data or hidden instructions', 'Data checks, signed models, prompt isolation'],
    ['Availability', 'It works when needed', 'Floods of huge prompts', 'Rate limits, token caps, budgets']])}
{run('cia')}
{see('cyber-security', 'cy-intro', 'The CIA triad in Cybersecurity', 'The Cybersecurity subject teaches the triad and classic threats from the start. This chapter adds what is new for AI.')}
''', kw=['CIA triad', 'confidentiality', 'integrity', 'availability', 'fairness', 'accountability'])

K.lesson('who', 'Who does this work', f'''
{talk('AI security and responsible AI are team sports. An AI security engineer threat models AI apps and builds defences. A machine learning engineer cleans data and tests models for robustness. An AI red teamer, with written permission, tests the company’s own systems for weaknesses in a sandbox. A responsible AI or AI governance lead writes policies, keeps the list of every model, and runs impact assessments. Lawyers and compliance staff map the work to laws such as the EU AI Act. The people affected, such as customers or patients, should have a way to complain and to reach a human.')}
{table(['Role', 'Main job', 'Main tools'], [
    ['AI security engineer', 'Threat model and defend AI apps', 'OWASP lists, MITRE ATLAS, guardrails'],
    ['ML engineer', 'Clean data, robust training, monitoring', 'Data checks, eval sets, drift alerts'],
    ['AI red teamer', 'Authorised testing in a sandbox', 'Eval harnesses, test plans, reports'],
    ['AI governance lead', 'Policy, model inventory, impact assessments', 'NIST AI RMF, ISO/IEC 42001'],
    ['Compliance and legal', 'Map work to laws and contracts', 'EU AI Act, DPDP Act, sector rules']])}
{steps('How the subject is laid out', [
    'Foundations: threats, principles and threat models.',
    'LLM and agent security: prompt injection and the OWASP lists.',
    'Securing ML models: adversarial examples, poisoning, privacy, supply chain.',
    'Responsible AI: fairness, explainability, documentation, deepfakes, human oversight.',
    'Governance, risk and law: model risk, NIST, ISO, the EU AI Act and other laws.',
    'Testing and operations: red teaming in a sandbox, evals, monitoring, careers.'])}
''', kw=['AI security engineer', 'AI red team', 'AI governance', 'responsible AI lead', 'compliance', 'roles'])

K.lesson('risk', 'Thinking in risk', f'''
{talk('Nobody can remove every risk, so defenders rank them. The simplest way is to give each risk a likelihood from 1 to 5 and an impact from 1 to 5, then multiply. A score of 15 or more is high and gets fixed first. This is the same idea used by NIST and ISO frameworks you will meet later, which add owners, deadlines and regular reviews.')}
{run('score')}
{note('Risk equals likelihood times impact. A rare problem with a huge impact, such as leaking medical records, can still be high.', 'tip')}
{controls([
    ['Inventory', 'A list of every AI system and who owns it', 'Governance team'],
    ['Threat model', 'A drawing of what could go wrong and where', 'Design review'],
    ['Testing', 'Evals and authorised red teaming before launch', 'Release pipeline'],
    ['Monitoring', 'Alerts on strange inputs, outputs and costs', 'Production'],
    ['Incident plan', 'Who does what when something goes wrong', 'Operations']])}
''', kw=['risk score', 'likelihood', 'impact', 'risk register', 'controls', 'inventory'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that AI can be tricked and can be unfair. A student can name the main attacks and harms and the defence for each. A professional threat models real systems and maps them to frameworks and laws. An expert designs whole programs that keep many AI systems safe, and follows new research.')}
{ladder(
    '<p>AI learns from examples, so bad examples or tricky inputs can mislead it. It can also be unfair without anyone meaning it.</p>',
    '<p>The CIA triad for AI, the main attack families (evasion, poisoning, privacy, misuse) and the responsible AI principles.</p>',
    '<p>Threat models with MITRE ATLAS, OWASP reviews, fairness metrics, risk registers and the EU AI Act duties.</p>',
    '<p>Running an AI governance program under ISO/IEC 42001, red team strategy, and research on robustness and alignment.</p>')}
{grow('Know why AI needs defending.', 'Defend one AI app.', 'Lead AI security and governance.')}
{deep('the four attack families in NIST AI 100-2', '<p>NIST AI 100-2 E2025 (March 2025) sorts attacks on AI into evasion (inputs that fool a trained model), poisoning (bad data or code put in during training), privacy attacks (learning secrets about the data or the model) and misuse of generative AI. Each family gets its own chapter in this subject, with the defences.</p>')}
''', kw=['beginner', 'expert', 'NIST AI 100-2', 'evasion', 'poisoning', 'privacy', 'misuse'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Two questions</b>: can it be attacked (AI security), and is it fair, safe and lawful anyway (responsible AI).',
    '<b>New because</b>: models learn rules from data, cannot be read line by line, and LLMs take orders in plain text.',
    '<b>Incidents</b>: Tay 2016, COMPAS 2016, Amazon recruiting 2018, stop sign stickers 2018, Dutch benefits 2021, Air Canada 2024, Arup deepfake 2024.',
    '<b>CIA for AI</b>: leaks hurt confidentiality, poisoning and injection hurt integrity, floods hurt availability.',
    '<b>Risk</b>: likelihood times impact, then inventory, threat model, test, monitor and plan.'],
    'Foundations 1.2: the AI threat landscape across the whole life of a model.')}
{files('Two tasks: sort incidents and score risks.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'AI security mainly asks', ['Is the AI fast', 'Can someone trick, break or steal the AI', 'Is the AI cheap', 'Is the AI pretty'], 1, 'Think of an attacker.', 'Responsible AI asks the other question: is it fair and safe anyway.')
K.quiz('e', 'Which incident is a responsible AI problem with no attacker?', ['Stop sign stickers', 'A recruiting model that scored women lower', 'A deepfake video call', 'A stolen model'], 1, 'Nobody attacked it.', 'It learned bias from old hiring data.')
K.quiz('e', 'The A in the CIA triad stands for', ['Accuracy', 'Availability', 'Agency', 'Audit'], 1, 'Does it work when needed.', 'Floods of huge prompts can hurt availability.')
K.quiz('m', 'Why can you not read every rule a model learned?', ['They are secret by law', 'They are stored as millions of learned numbers', 'They are deleted', 'They are in another language'], 1, 'Weights.', 'So we measure behaviour with tests instead.')
K.quiz('m', 'Poisoned training data mostly hurts', ['Confidentiality', 'Integrity', 'Availability', 'Speed'], 1, 'Behaviour changed by the wrong person.', 'Integrity.')
K.quiz('m', 'What did the Air Canada ruling (2024) decide?', ['Chatbots are people', 'The company is responsible for what its chatbot says', 'Users must check every answer', 'Refunds are illegal'], 1, 'Ownership.', 'Ground policy answers in the real policy.')
K.quiz('m', 'What is the best defence against a deepfake payment request?', ['A faster computer', 'Verify through a second, known channel before paying', 'Trust video calls', 'Ask the caller to smile'], 1, 'Arup 2024.', 'Process controls beat eyesight.')
K.quiz('h', 'NIST AI 100-2 E2025 groups attacks into', ['Red, blue, green', 'Evasion, poisoning, privacy and misuse', 'Small, medium, large', 'Web, mobile, cloud'], 1, 'Four families.', 'Each family has its own chapter here.')
K.quiz('h', 'A risk has likelihood 2 and impact 5. With the rule "15 or more is high", it is', ['High', 'Medium (10)', 'Low', 'Zero'], 1, 'Multiply.', '2 times 5 is 10.')
K.quiz('h', 'Why did Tay go wrong so fast?', ['A power cut', 'It learned from live users without filters', 'It was too small', 'It used images'], 1, 'Learning from the crowd.', 'Never let live input train a model without checks.')
K.quiz('x', 'Interview: what is the difference between AI security and AI safety or responsible AI?', ['They are the same', 'Security defends against people misusing the AI. Safety and responsible AI cover harm the AI causes even without an attacker. Programs need both.', 'Safety is only about robots', 'Security is only about passwords'], 1, 'Attacker or not.', 'Many incidents involve both.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A risk has likelihood 4 and impact 4. What is its score?', '16', 'Multiply.', ['Likelihood 4.', 'Impact 4.', eq('4 &times; 4 = 16')], check=16)
K.calc('e', 'Of 6 incidents, 2 involved an attacker. What percent did not? Give a whole number.', '67', 'Non attack over total.', ['No attacker: 4.', '4 / 6 = 0.667.', eq('67 percent')], check=67, tol=0.5)
K.calc('m', 'The Arup fraud was about 200 million Hong Kong dollars. At 7.8 HK dollars per US dollar, about how many million US dollars is that? Give 1 decimal.', '25.6', 'Divide.', ['200 / 7.8.', '= 25.64.', eq('about 25.6 million US dollars')], check=25.6, tol=0.05)
K.calc('m', 'Tay was online for about 16 hours. How many minutes is that?', '960', 'Hours times 60.', ['16 hours.', '&times; 60.', eq('960 minutes')], check=960)
K.calc('h', 'A model makes 1,000,000 decisions a year with a 0.5 percent error rate. How many wrong decisions is that?', '5000', 'Rate times count.', ['0.5 percent = 0.005.', '1,000,000 &times; 0.005.', eq('5,000 wrong decisions')], check=5000)
K.calc('h', 'Four risks score 16, 12, 10 and 6. What is the average score? Give 1 decimal.', '11.0', 'Sum over count.', ['16 + 12 + 10 + 6 = 44.', '44 / 4.', eq('11.0')], check=11.0)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('goal', 'e', 'Pick the CIA goal',
         '<p>Write <code>goal(problem)</code>. Return "C" if the text contains "leak" or "copy", "A" if it contains "slow" or "flood", otherwise "I". Check in that order and ignore upper or lower case.</p>',
         '''
def goal(problem):
    # your code here
    pass
''', [('goal("Model may LEAK phone numbers")', 'C'), ('goal("flood of prompts")', 'A'), ('goal("poisoned data")', 'I'), ('goal("someone could copy the model")', 'C')],
         '''
def goal(problem):
    p = problem.lower()
    if "leak" in p or "copy" in p:
        return "C"
    if "slow" in p or "flood" in p:
        return "A"
    return "I"
''', 'Lower case first, then three checks.', '<p>Labelling each risk with a goal is the first step of any threat model.</p>')
K.assign('rank', 'm', 'Rank risks',
         '<p>Write <code>rank(risks)</code>. Each risk is a tuple (name, likelihood, impact). Return the names sorted by likelihood times impact, highest first. Keep the original order for equal scores.</p>',
         '''
def rank(risks):
    # your code here
    pass
''', [('rank([("a", 1, 2), ("b", 4, 4), ("c", 2, 5)])', ['b', 'c', 'a']), ('rank([("x", 2, 2), ("y", 1, 4)])', ['x', 'y']), ('rank([])', [])],
         '''
def rank(risks):
    return [r[0] for r in sorted(risks, key=lambda r: -r[1] * r[2])]
''', 'sorted is stable, so ties keep their order.', '<p>A ranked risk list tells a team what to fix first.</p>')

K.must('Two questions', 'AI security defends against misuse. Responsible AI covers fairness, safety, privacy and accountability even with no attacker.')
K.must('Why AI is different', 'Rules are learned from data, cannot be read line by line, and LLMs take orders in plain text, so data, inputs and documents become attack paths.')
K.must('Incidents', 'Tay 2016, COMPAS 2016, Amazon recruiting 2018, stop sign stickers 2018, Dutch benefits 2021, Air Canada 2024, Arup deepfake 2024.')
K.must('CIA for AI', 'Leaks of training data (C), poisoning and prompt injection (I), floods and runaway cost (A).')
K.must('Risk', 'Likelihood times impact, then inventory, threat model, testing, monitoring and an incident plan.')

T = K.topic(
    slug='as-intro', topic='as-intro', step=(1, 'Why AI needs its own security', 'as-f1', 'What AI security and responsible AI are, and the threats across the life of a model.', 'Foundations'),
    title='What AI security and responsible AI are', short='AI security intro', badge='1.1', minutes=50,
    lead='Why AI systems fail in new ways, the real incidents that shaped the field, the CIA triad for AI, who does this work and how to think in risk.',
    desc='AI security, responsible AI, trustworthy AI, AI incidents, Tay, COMPAS, Amazon recruiting, stop sign stickers, Dutch benefits scandal, Air Canada chatbot, Arup deepfake, CIA triad, risk score, NIST AI 100-2',
    summary='Why AI needs both security and responsibility, with real incidents and the CIA triad.',
    keywords=['AI security', 'responsible AI', 'AI incidents', 'CIA triad', 'risk'],
    recap='<p>AI learns its rules from data and takes orders in plain words, so it can be attacked and can cause harm in new ways. Defenders rank the risks and cover both.</p>',
    added='2026-12-03')
