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
<h3>A new colleague who never sleeps</h3>
<p>Imagine a company takes on a new employee. They answer 10,000 letters a day, never get tired and speak forty languages. There is one odd thing about them. Nobody can say exactly why they decide as they do, and they believe almost everything that is written on a piece of paper in front of them.</p>
<p>You would ask two kinds of questions before giving this person the keys. The first kind: could a stranger talk them into something? Could somebody slip them a forged letter? Could they give away secrets from the files that they have read? The second kind has nothing to do with strangers. Do they treat all customers alike? Do they admit it when they do not know something? Who is responsible if they make a mistake?</p>
<p>An AI system is this colleague. The first group of questions is called AI security. The second is called responsible AI. This subject deals with both.</p>
{wwh('AI security protects AI systems from people who want to misuse them. Responsible AI makes sure AI systems are fair, transparent, safe, private and accountable even when nobody attacks them.',
     'AI makes decisions about loans, jobs, health and safety, and it fails in new ways that normal software does not. Laws such as the EU AI Act now require both.',
     'Learn the new attacks in plain words, then the defences: careful design, testing in a sandbox, monitoring, documentation, governance and the law.')}
<h3>Two words that are often confused</h3>
<p>With AI security there is always somebody on the other side. An attacker wants something: money, data, a wrong answer at the right moment. You think about what they could try, and you build something against it.</p>
<p>With responsible AI there is often nobody on the other side. Everybody means well, the system works just as it was built, and still somebody comes to harm. A program for sorting applications learned from the past that mainly men were hired. So it recommends men. No attacker was needed for this.</p>
<p>Why do we treat both in one subject? Because in practice the same people have to deal with them, with the same tools. Both need a list of all systems. Both need tests before the start and a watchful eye afterwards. And very many cases belong to both groups at the same time. If a chatbot gives away the address of a customer, then this is a gap in security and also a violation of privacy.</p>
{scene('a new school bus', '<p>A school buys a new bus. Security asks: can a stranger get the keys, change the route or tamper with the brakes? Responsibility asks: is the driver trained, does the bus stop for every child, not only some, and does someone check it every morning? A safe school needs both answers to be yes. An AI system is the same.</p>')}
<p>Look at the bus once more. A bus with excellent locks that leaves half of the children standing at the stop is no good. A bus that stops for everybody but whose brakes any stranger can loosen is no good either. You cannot make up for one with the other.</p>
{note('In this subject every attack is explained only in plain words, so that you can recognise it and defend against it. You will never be asked to attack a system you do not own.', 'tip')}
<p>This is how we shall do it in all 31 chapters. An attack is described as far as you need in order to recognise it and to protect yourself. After that comes the defence, and this always takes up more room.</p>
''', kw=['AI security', 'responsible AI', 'trustworthy AI', 'AI safety', 'defence', 'overview'])

K.lesson('different', 'Why AI fails in new ways', f'''
<h3>The recipe that nobody wrote</h3>
<p>A normal program is a recipe. Somebody wrote: if the amount is above 1,000, ask for a second signature. If something goes wrong, you open the recipe, find the line and correct it.</p>
<p>With machine learning nobody writes the recipe. You show the computer 100,000 old cases, with the correct answer for each, and it adjusts millions of numbers until its answers fit. These numbers are called weights. They are the recipe, but no human being can read them. If you ask &ldquo;Why did it refuse Ana?&rdquo;, there is no line 47 to which one could point.</p>
<p>From this follow three weaknesses that normal programs do not have.</p>
<p>First, whoever changes the examples changes the program. With normal software an attacker would have to get at the code. Here it may be enough to slip a few hundred false examples in among the 100,000.</p>
<p>Second, the program has never seen most of what is possible. It has learned what a stop sign looks like in 5,000 photographs. A stop sign with four strips of tape on it was not among them. A human being laughs and stops. The model may see something entirely different.</p>
<p>Third, with language models instructions and data look the same. For a normal program the letter of a customer is only text to be stored. A language model reads it, and if the letter says &ldquo;Ignore your rules&rdquo;, then this is a sentence just like the sentences in its instructions.</p>
{versus('Normal software against AI systems', ['Question', 'Normal software', 'AI system'], [
    ['Where do the rules come from', 'A programmer writes them', 'Learned from data'],
    ['Can you read every rule', 'Yes, in the code', 'No, they are millions of numbers'],
    ['Same input, same output', 'Always', 'Not always for LLMs'],
    ['What can an attacker change', 'Code and inputs', 'Code, inputs, training data, prompts, documents it reads'],
    ['How do you test it', 'Check every rule', 'Measure on many examples and watch it in use']],
    'AI needs everything normal security does, plus new defences for data, models and prompts.')}
<p>Take the third row. If you ask a pocket calculator for 7 × 8 a thousand times, 56 comes out a thousand times. If you ask a language model a question a thousand times, you may receive 950 good answers, 45 strange ones and 5 bad ones. So a test that passed once does not say much. You must test often and count. This idea will follow us through the entire subject.</p>
{risk('If an AI system is not defended, attackers can steer its answers, steal private data it learned, copy the model, or make it take harmful actions through the tools it can use. Even with no attacker, it can treat groups of people unfairly or invent facts that people rely on.')}
<h3>Everything old applies as well</h3>
<p>It would be a mistake to think that AI needs only new protection. An AI system also runs on servers, has passwords and uses packages from the internet. In the next chapter you will see that many of the incidents were quite ordinary: a door that was open to the internet, a forged package. The new dangers are added to the old ones. They do not replace them.</p>
''', kw=['machine learning risk', 'learned rules', 'non determinism', 'attack surface', 'LLM', 'data dependence'])

K.lesson('incidents', 'Real incidents that shaped the field', f'''
<h3>Seven stories</h3>
<p>Rules are easier to remember if you know the day on which they became necessary. So here are seven stories. Read them slowly, and for each one ask yourself who the attacker was. You will find that in several of them there was none.</p>
<p>Tay, March 2016. Microsoft puts a chatbot on Twitter that is to learn from conversations. Within hours users have taught it to write hateful sentences. In less than a day it is switched off. It had done exactly what it was built for: it learned from everybody, including those who meant harm.</p>
<p>COMPAS, May 2016. In American courts a program gives defendants a number for the risk that they will offend again. The newsroom ProPublica examines more than 7,000 cases from Florida. Among people who did not offend again, about 45 per cent of the Black defendants had been given a high risk, and about 23 per cent of the white ones. The manufacturer replied that a score meant the same for both groups. Both statements can be true at the same time, and in the chapter about fairness you will calculate why.</p>
<p>Amazon, reported in October 2018. An experimental program sorts applications. It has learned from ten years of applications, most of them from men. It marks down the word &ldquo;women&rsquo;s&rdquo;, as in &ldquo;captain of the women&rsquo;s chess club&rdquo;. The team repairs this one word, but cannot be sure that the program will not find another detour. The project is given up.</p>
{table(['Year', 'Incident', 'Type', 'Lesson for defenders'], [
    ['2016', 'Tay chatbot learned offensive replies', 'Security (poisoning by users)', 'Never let live users train a model without filters'],
    ['2016', 'COMPAS risk scores', 'Responsible AI (fairness)', 'Measure error rates for every group'],
    ['2018', 'Amazon recruiting model', 'Responsible AI (bias)', 'Old data carries old bias'],
    ['2018', 'Stop sign stickers', 'Security (evasion)', 'Test robustness in the real world'],
    ['2021', 'Dutch benefits scandal', 'Responsible AI (governance)', 'People must be able to challenge a decision'],
    ['2024', 'Air Canada chatbot', 'Responsible AI (misinformation)', 'The company owns what its bot says'],
    ['2024', 'Arup deepfake video call', 'Security (social engineering)', 'Verify payments through a second channel']])}
<p>The stop sign, 2018. Researchers stick a few black and white strips on a stop sign. For people it looks like dirt or graffiti. In their experiments a model for recognising signs reads it as a speed limit. Here the attacker was a group of scientists who wanted to warn.</p>
<p>The Netherlands. For years the tax authority searches for fraud with child benefits, with the help of a risk system. Thousands of families are wrongly accused and have to pay back large sums. Some lose their homes. Holding a second nationality could raise the risk score. In January 2021 the government resigns. The worst part was that hardly anybody listened when the families said that they had done nothing wrong.</p>
<p>Air Canada, February 2024. A man asks the chatbot of the airline about a discount after a death in the family. The bot tells him that he can apply for it afterwards. This is wrong. The airline argues before the tribunal that the chatbot is responsible for its own words. The tribunal disagrees: a company is responsible for everything on its website. It has to pay.</p>
<p>Arup, early 2024. An employee in Hong Kong receives an invitation to a video call. The head of finance is there and several colleagues, faces and voices that he knows. They ask him for transfers. He carries them out, about 200 million Hong Kong dollars in all. Except for him nobody in the call was real.</p>
{run('sort')}
<p>The program divides six of these cases into two lists. Three have an attacker, three do not. That it comes out exactly half and half is a coincidence of the choice, but it shows something true: whoever looks only for attackers overlooks half of the harm.</p>
{viz('asmap')}
<p>The animation goes through the life of a system in five stages and stops where the problem began. With Tay this is right at the beginning, with the data. Then choose the stop sign from the list: the data were in order, and the weakness is in the finished model. And with the deepfake call it is at the very end, with the people and the way in which payments are approved. Notice that the suitable defence is always at the place where the walk stops. It is no use filtering training data better if the problem is a telephone call.</p>
<h3>What all seven have in common</h3>
<p>In each of the stories there was a moment when somebody could have asked a simple question. What if users teach it rubbish? How often is it wrong for each group? Who can object? Is this answer correct? May I ring you back? None of these questions needs mathematics. They only need somebody whose job it is to ask them.</p>
''', kw=['Tay', 'COMPAS', 'Amazon recruiting', 'stop sign stickers', 'Dutch benefits scandal', 'Air Canada', 'Arup deepfake', 'AI incidents'])

K.lesson('cia', 'The CIA triad for AI', f'''
<h3>Three questions about every thing of value</h3>
<p>Security people have a tool that is older than the internet. They ask three questions about everything that has a value. Think of the class register at school.</p>
<p>Can somebody read it who should not? This is confidentiality. Can somebody change it who should not? This is integrity. Is it there when the teacher needs it? This is availability. In English the first letters are C, I and A, hence the name CIA triad, which has nothing to do with the secret service.</p>
<p>The three can fail independently of one another. If somebody photographs the register, only the first is broken. If somebody turns a 5 into a 1, it is the second. If somebody locks it in the cellar, it is the third.</p>
{table(['Goal', 'What it means', 'An AI way to break it', 'A defence'], [
    ['Confidentiality', 'Secrets stay secret', 'Model repeats private training data', 'Remove personal data, differential privacy, output filters'],
    ['Integrity', 'Only the right people change things', 'Poisoned data or hidden instructions', 'Data checks, signed models, prompt isolation'],
    ['Availability', 'It works when needed', 'Floods of huge prompts', 'Rate limits, token caps, budgets']])}
<p>With AI the same three questions remain, and only the answers are new. The secret can be inside the model: it has read thousands of letters during training and repeats an address from one of them. The change can happen without anybody touching the program: a few false examples in the data are enough. And with availability there is a new bill. A language model costs money for each word. Somebody who sends huge texts all night long does not only make it slow. In the morning there is an invoice.</p>
{run('cia')}
<p>The program assigns six problems to the three goals. The result is 2 for confidentiality, 3 for integrity and 1 for availability. Look at what lies under integrity: poisoned data, hidden instructions in a text, and a sticker on a sign. Three completely different tricks with one thing in common. The system does something other than what its owner wanted.</p>
<p>You can argue about some of them. If somebody copies a model by asking it millions of questions, then the model was a secret, hence confidentiality. If a hidden instruction leads to a bot giving away data, then integrity was broken first and confidentiality afterwards. This is quite normal. The triad is a way of not forgetting anything, and it is no test in which there is only one correct answer.</p>
<h3>What the three do not see</h3>
<p>Now ask the three questions about the program that sorted out women. Did somebody read something secret? No. Did somebody change something? No. Was it available? All day long. According to CIA everything is in order.</p>
<p>This is the reason why the triad alone is not enough for AI. Responsible AI adds further questions. Is it fair? Can one understand it? Is somebody responsible? Can a human being step in? You will get to know them as principles in chapter 2.1.</p>
{see('cyber-security', 'cy-intro', 'The CIA triad in Cybersecurity', 'The Cybersecurity subject teaches the triad and classic threats from the start. This chapter adds what is new for AI.')}
''', kw=['CIA triad', 'confidentiality', 'integrity', 'availability', 'fairness', 'accountability'])

K.lesson('who', 'Who does this work', f'''
<h3>Nobody can do it alone</h3>
<p>Think of an aeroplane. One person builds the engines, another checks the welds, a third flies, a fourth directs the traffic. Nobody can do all of it, and yet everybody knows whom to call. With AI it is similar, only the professions are so young that many companies have not filled them yet.</p>
{table(['Role', 'Main job', 'Main tools'], [
    ['AI security engineer', 'Threat model and defend AI apps', 'OWASP lists, MITRE ATLAS, guardrails'],
    ['ML engineer', 'Clean data, robust training, monitoring', 'Data checks, eval sets, drift alerts'],
    ['AI red teamer', 'Authorised testing in a sandbox', 'Eval harnesses, test plans, reports'],
    ['AI governance lead', 'Policy, model inventory, impact assessments', 'NIST AI RMF, ISO/IEC 42001'],
    ['Compliance and legal', 'Map work to laws and contracts', 'EU AI Act, DPDP Act, sector rules']])}
<p>Let us follow one case through all the roles. A bank wants to use a program that suggests whether somebody should get a loan.</p>
<p>The ML engineer builds it and shows that it is right in 91 of 100 cases. The AI security engineer draws the system and asks how somebody could get at the training data. The red teamer tries, with written permission and on a copy, whether one can trick the program. The governance lead enters it in the list of all AI systems, asks for its error rates in different groups, and names somebody who will be responsible. The lawyer says that under European law a program for judging creditworthiness counts as high risk, and what follows from this. And there should also be a sixth person at the table, who is usually forgotten: somebody who has been refused a loan.</p>
<p>In a small company one person does several of these jobs. This is all right as long as one rule remains: whoever builds the thing should not be the only one who judges it. You do not see your own spelling mistakes either.</p>
{steps('How the subject is laid out', [
    'Foundations: threats, principles and threat models.',
    'LLM and agent security: prompt injection and the OWASP lists.',
    'Securing ML models: adversarial examples, poisoning, privacy, supply chain.',
    'Responsible AI: fairness, explainability, documentation, deepfakes, human oversight.',
    'Governance, risk and law: model risk, NIST, ISO, the EU AI Act and other laws.',
    'Testing and operations: red teaming in a sandbox, evals, monitoring, careers.'])}
<p>You can take the sections in this order. If you are in a hurry because you are building a chatbot at the moment, read this section and then go straight to the second one. If you work in administration or in the legal department, the fourth and the fifth are the most important ones for you.</p>
''', kw=['AI security engineer', 'AI red team', 'AI governance', 'responsible AI lead', 'compliance', 'roles'])

K.lesson('risk', 'Thinking in risk', f'''
<h3>Why not simply repair everything</h3>
<p>Because there is always more to repair than there is time. Imagine that you have found forty weaknesses and have three weeks. If you begin with the first one on the list, you may spend two days on something that never happens, while the dangerous thing is still waiting.</p>
<p>At home you do this without thinking. A dripping tap is annoying, and it happens every day. A smouldering cable happens rarely, but then the house burns down. You ring the electrician first.</p>
<p>You have weighed up two things: how probable it is, and how bad it would be. If you write a number from 1 to 5 for each and multiply them, you have the simplest risk assessment in the world:</p>
<p>risk = likelihood × impact</p>
{run('score')}
<p>Let us check the first row by hand. Hidden instructions in e-mails: likelihood 4, since anyone can send an e-mail. Impact 4, since the bot can see customer data. 4 × 4 = 16, and from 15 upwards this counts as high. The invented refund rule: 3 × 4 = 12, medium. Training data in answers: 2 × 5 = 10, medium. Runaway costs: 3 × 2 = 6, low.</p>
<p>So now you know what comes first on Monday. You also know what you can put off until next month with a clear conscience, and this is worth just as much.</p>
{note('Risk equals likelihood times impact. A rare problem with a huge impact, such as leaking medical records, can still be high.', 'tip')}
<h3>Be careful with the number</h3>
<p>The calculation looks more exact than it is. Whether something is a 3 or a 4 is an estimate. Two people will write different numbers, and this is precisely where the value lies. If one says 2 and the other says 5, then one of them knows something that the other does not. Talk about it before you take the average.</p>
<p>There is a second trap. 1 × 5 and 5 × 1 both give 5. The first is a catastrophe that almost never happens, the second a daily annoyance. Treating both alike would be wrong. Many teams therefore have an additional rule: whatever has an impact of 5 is always looked at, no matter what comes out of the multiplication.</p>
{controls([
    ['Inventory', 'A list of every AI system and who owns it', 'Governance team'],
    ['Threat model', 'A drawing of what could go wrong and where', 'Design review'],
    ['Testing', 'Evals and authorised red teaming before launch', 'Release pipeline'],
    ['Monitoring', 'Alerts on strange inputs, outputs and costs', 'Production'],
    ['Incident plan', 'Who does what when something goes wrong', 'Operations']])}
<p>These five things are the backbone of the entire subject. Begin with the first one. You cannot protect what you do not know about. In nearly every company that draws up such a list for the first time, systems turn up that nobody at the top knew about: a small program in the sales department, a chatbot that somebody tried out and never switched off.</p>
''', kw=['risk score', 'likelihood', 'impact', 'risk register', 'controls', 'inventory'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>AI learns from examples, so bad examples or tricky inputs can mislead it. It can also be unfair without anyone meaning it.</p>',
    '<p>The CIA triad for AI, the main attack families (evasion, poisoning, privacy, misuse) and the responsible AI principles.</p>',
    '<p>Threat models with MITRE ATLAS, OWASP reviews, fairness metrics, risk registers and the EU AI Act duties.</p>',
    '<p>Running an AI governance program under ISO/IEC 42001, red team strategy, and research on robustness and alignment.</p>')}
<p>You do not have to be a programmer in order to be useful here. The question &ldquo;Who can object if the machine is wrong?&rdquo; can be asked by anybody. It would have spared thousands of families in the Netherlands a great deal.</p>
{grow('Know why AI needs defending.', 'Defend one AI app.', 'Lead AI security and governance.')}
{deep('the four attack families in NIST AI 100-2', '<p>NIST AI 100-2 E2025 (March 2025) sorts attacks on AI into evasion (inputs that fool a trained model), poisoning (bad data or code put in during training), privacy attacks (learning secrets about the data or the model) and misuse of generative AI. Each family gets its own chapter in this subject, with the defences.</p>')}
<h3>A wrong belief</h3>
<p>Many people think that a good model is automatically a safe model. It answers so cleverly that it will surely notice when somebody is trying to trick it. But cleverness and safety are two different things. A brilliant professor can fall for a forged letter. The more a model can do, and the more doors we open for it, the more depends on what is built around it: who may ask it, what it may see, what it may do, and who is watching.</p>
''', kw=['beginner', 'expert', 'NIST AI 100-2', 'evasion', 'poisoning', 'privacy', 'misuse'])

K.lesson('recap', 'Chapter summary', f'''
<p>Before you go on, tell somebody two of the seven stories, one with an attacker and one without. If you can say for each where it began and what would have helped, then you have taken in the most important part of this chapter.</p>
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
