# Testing, operations and careers 2.3: careers and revision. Checked against the IAPP's AI Governance Professional
# (AIGP) certification (launched 2024), ISACA's Advanced in AI Audit (AAIA, launched May 2025) and Advanced in AI Security
# Management (AAISM, 2025) credentials, ISO/IEC 42001 lead implementer and lead auditor courses offered by accredited
# training bodies, the EU AI Act Article 4 AI literacy measures, and the frameworks and laws covered across this subject.
# Defence only: portfolio ideas use your own systems, sandboxes and public data.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-careers')
K = Kit()

K.code('match', r'''
# Which role fits you best? Compare your skills with each role's needs (scores 0 to 5)
roles = {
    "AI security engineer": {"security": 5, "ml": 4, "governance": 2, "communication": 3},
    "AI red teamer": {"security": 5, "ml": 3, "governance": 1, "communication": 4},
    "AI governance and risk analyst": {"security": 2, "ml": 2, "governance": 5, "communication": 5},
    "Responsible AI scientist": {"security": 1, "ml": 5, "governance": 3, "communication": 4},
}
me = {"security": 4, "ml": 2, "governance": 4, "communication": 4}

for role, need in roles.items():
    gap = sum(max(0, need[s] - me[s]) for s in need)
    print(role.ljust(32), "gap", gap)
''')

K.code('plan', r'''
# A 12 week study plan that cycles through the six parts of this subject with a project at the end
parts = ["Foundations", "LLM and agent security", "Securing ML models",
         "Responsible AI in practice", "Governance, risk and law", "Testing, operations and careers"]
for week in range(1, 13):
    if week <= 10:
        print("week", week, "->", parts[(week - 1) * len(parts) // 10])
    else:
        print("week", week, "-> portfolio project and mock interviews")
''')

K.code('portfolio', r'''
# Portfolio ideas that show defensive skill, each with the evidence a hiring manager can check
projects = [
    ("Guarded RAG demo", "threat model, injection tests, logs", "sandbox with public documents"),
    ("Fairness audit notebook", "impact ratios, TPR gaps, mitigation", "public dataset"),
    ("Model card and AI BOM generator", "CI check that blocks missing sections", "own model"),
    ("EU AI Act triage tool", "tier logic with sources", "made up use cases"),
]
for name, evidence, data in projects:
    print(f"{name}: shows {evidence} (uses {data})")
''')

K.lesson('what', 'Careers in AI security and responsible AI', f'''
<h3>A new profession is being made</h3>
<p>A hundred and forty years ago there were no electricians. There was electricity, there were fires, and there were people who began to understand how to lay cables so that nobody died. They came from everywhere: locksmiths, mechanics, physicists. Out of this a profession came into being, with training and rules.</p>
<p>With the safety of AI we are at about this point. The technology is there, the first fires have occurred, and companies are looking for people. Most of these jobs did not exist five years ago. This means that hardly anybody has twenty years of experience with it. Nor will you be asked for them.</p>
{wwh('Careers here include building secure AI systems, testing them, governing them, auditing them and shaping policy for them.',
     'Demand is growing because AI is in more products and new laws require risk management, testing, documentation and oversight.',
     'Pick a starting role that uses your strengths, fill gaps with focused study and projects, earn a recognised credential if it helps, and show your work.')}
<h3>Where people come from</h3>
<p>The work lies where four fields meet: security, machine learning, law, and dealing with people. Nobody can do all four at the beginning. Whoever comes from one of them already has a quarter of it.</p>
<p>A network administrator knows how attackers think. A data analyst knows what a biased sample is. An auditor can ask questions until the truth comes out. A nurse or a teacher knows what happens to people if a system is wrong about them. All of these are good beginnings. So do not ask, &ldquo;Am I far enough?&rdquo; Ask, &ldquo;What do I bring with me, and which piece is missing?&rdquo;</p>
{note('Every project in your portfolio should be defensive and use your own systems, a sandbox or public data. Never test other people’s AI services without written permission.', 'warn')}
''', kw=['careers', 'AI security jobs', 'responsible AI jobs', 'AI governance jobs', 'career paths'])

K.lesson('roles', 'The main roles', f'''
<h3>Six people in one building</h3>
<p>Let us walk through a company and look at who is doing what.</p>
<p>On the first floor sits the AI security engineer. She builds. Today she is reducing the rights of an agent so that it can read but no longer delete. Yesterday she built in a limit for costs.</p>
<p>Next door is the red teamer. He is trying to trick the agent, with permission, in the test environment. This afternoon he will write down what he found, and that is a larger part of his work than people think.</p>
<p>On the second floor an engineer looks after the models themselves: where are the files from, are they signed, does the training run in a protected environment?</p>
<p>The analyst for governance has a table on her screen with 60 AI systems. For one of them she is preparing the impact assessment. Before lunch she explained to a head of department what &ldquo;high risk&rdquo; means, without using a single article number.</p>
<p>The scientist for responsible AI is calculating why a model understands older voices less well. And once a quarter an auditor comes who does not belong to any of these teams and asks everybody, &ldquo;Show me.&rdquo;</p>
{viz('ascareers')}
<p>Select a role in the animation. Four bars show how much of each field it needs. The security engineer: security 5, machine learning 4, law 2, communication 3. Then change to the analyst and watch how the bars turn round. Look also at the last bar, communication. It is not at zero in any of the roles. The best finding is useless if nobody understands it.</p>
{run('match')}
<p>The program compares what somebody can already do with what each role needs, and adds up only what is missing. In this example the red teamer and the analyst are closest, with a gap of 2 each. Put in your own numbers. Be honest, and do not make yourself smaller than you are. A gap of 3 is not a no. It is a plan for about half a year.</p>
{table(['Role', 'Main chapters in this subject', 'Typical background'], [
    ['AI security engineer', 'LLM and agent security, Securing ML models, Secure lifecycle', 'Security engineering, backend'],
    ['AI red teamer', 'Red teaming, Prompt level threats, Evaluation', 'Penetration testing, ML research'],
    ['AI governance and risk analyst', 'Governance section, Impact assessments', 'Risk, compliance, law, audit'],
    ['Responsible AI scientist', 'Fairness, Explainability, Evaluation', 'Data science, statistics'],
    ['AI auditor', 'ISO 42001, Model risk management, EU AI Act', 'IT audit, quality']])}
<h3>In a small company</h3>
<p>There one person is all six. That sounds like too much, and it is an excellent school. You make the list on Monday, build a filter on Tuesday and explain it to the boss on Wednesday. After two years you know which part you enjoy most.</p>
<h3>A plan for somebody with a gap</h3>
<p>Let us take Anita. She has been testing software for six years and would like to become an AI red teamer. She fills in the four bars honestly. Security 3, since she has tested logins and permissions. Machine learning 1. Law 1. Communication 4, because she writes findings every day.</p>
<p>The role needs perhaps security 5, machine learning 3, law 2, communication 4. So 2, 2, 1 and 0 are missing, together 5. That sounds like a lot. But look at what she already has: she can think up what might go wrong, she can describe a fault so that somebody else can repeat it, and she is used to nobody being pleased to see her. This is the part that is hard to learn.</p>
<p>Her plan for six months: in the first two she learns how a language model works and builds a small assistant herself. In months three and four she attacks it, every weekend a different chapter of this subject, and writes down her findings in the same form as at work. In the fifth she repairs it and measures the difference. In the sixth she offers to test the new chatbot in her own company, with permission. After that she no longer has to say, &ldquo;I would like to become a red teamer.&rdquo; She can say, &ldquo;I have done it.&rdquo;</p>
''', kw=['AI security engineer', 'AI red teamer', 'ML security engineer', 'AI governance analyst', 'responsible AI scientist', 'AI auditor'])

K.lesson('certs', 'Credentials and learning', f'''
<h3>The paper and the ability</h3>
<p>A driving licence proves that you know the rules. Whether you drive well can only be seen on the road. With certificates it is the same. They open doors, above all in large companies and with jobs that have to do with law and auditing. In technical jobs people will ask, &ldquo;What have you built?&rdquo;</p>
{table(['Credential', 'From', 'Best for'], [
    ['AIGP', 'IAPP (2024)', 'AI governance, policy and compliance roles'],
    ['AAIA', 'ISACA (May 2025)', 'Experienced IT auditors moving into AI audit'],
    ['AAISM', 'ISACA (2025)', 'Security managers leading AI security programs'],
    ['ISO/IEC 42001 Lead Implementer or Lead Auditor', 'Accredited training bodies', 'Building or auditing AI management systems']])}
<p>How do you decide? Read ten job advertisements that you would like to have, in your city. Make a tally of which certificate is named. If one appears in six of ten, it is worth it. If it appears in one, put the money into a course or spend the time on a project. This costs an evening and saves you from doing something just because an advertisement recommended it.</p>
<p>Requirements and prices change. Always look at the official page of the organisation before you book.</p>
<h3>Twelve weeks</h3>
{run('plan')}
<p>The program divides the subject into twelve weeks. Two for the foundations, two for language models and agents, one for the models themselves, two for responsible AI, two for law and governance, one for testing and operation, and the last two for a project and practice interviews. With seven or eight hours a week this is realistic beside a job.</p>
<p>Two pieces of advice about it. Build something every week, however small it may be. And do not wait with the project until week 11. Begin in week 3 with a tiny assistant, and add something to it from every chapter. In the end you have a finished piece of work and not a pile of notes.</p>
''', kw=['AIGP', 'IAPP', 'AAIA', 'AAISM', 'ISACA', 'ISO 42001 lead auditor', 'study plan'])

K.lesson('portfolio', 'Building a portfolio', f'''
<h3>Show me</h3>
<p>A carpenter who applies for a job brings a chair along. One can sit on it, turn it round, look at the joints. This says more than any letter.</p>
<p>Your chair is a small project that somebody can look at. It need not be large. It must be finished, and it must show how you think.</p>
{run('portfolio')}
<p>The program shows four ideas. An assistant with its own protection: it shows that you can do threat models, tests and records. A fairness check with public data: it shows that you can calculate and explain. A tool that checks model cards: it shows that you think of processes. And a helper that sorts AI uses according to the European law: it shows that you can read a law and turn it into steps.</p>
<p>Choose the one that fits the role you want. One good one is better than four half finished ones.</p>
{steps('Turning a project into evidence', [
    'State the problem and the risk you address.',
    'Show the threat model or assessment that guided you.',
    'Show the controls you built and the tests that prove they work.',
    'Report results with numbers and their uncertainty.',
    'List limits and what you would do next.',
    'Keep everything defensive, legal and reproducible.'])}
<h3>What makes the difference</h3>
<p>Many people show what works. Show also what did not work. &ldquo;I tried a filter with keywords first. It let 30 per cent of my own test cases through. This is why I limited the rights of the agent. This is what is still open.&rdquo; Whoever reads this knows: this person measures, thinks and is honest. These are exactly the three qualities that people look for in this profession.</p>
<p>Put a page at the beginning that a head of department understands: what problem, what did you do, what came out of it. The code comes afterwards. And use only your own systems, public data and invented names. A portfolio with a gap that you found in someone else&rsquo;s system without permission does not end in a job. It can end in court.</p>
<h3>The interview</h3>
<p>You will probably get a question of this kind: &ldquo;We want to introduce an assistant that reads our contracts. What do you think of?&rdquo; They do not want to hear a tool. They want to see how you proceed. What is it allowed to do? Which data does it see? Who could smuggle something in? What happens if it is wrong, and who is affected? How do we test it, who watches, how do we switch it off?</p>
<p>You will recognise that these are the sections of this subject, in this order. If you do not know something, say, &ldquo;I don&rsquo;t know that. I would find it out like this.&rdquo; In a field that changes every month this is a strong answer.</p>
''', kw=['portfolio', 'projects', 'write ups', 'evidence', 'GitHub'])

K.lesson('revise', 'Revision: the whole subject on one page', f'''
<h3>The whole subject as one story</h3>
<p>A hospital wants an assistant that answers patients&rsquo; questions. Let us walk through everything once more with it.</p>
<p>First you ask what is new about it (foundations). It is not only a computer that can be attacked. It can also be talked round, and it can do harm without anybody attacking it. You draw a picture of the parts and ask at every arrow what could go wrong there.</p>
<p>Then the language model. A letter from a patient could contain hidden instructions, so everything from outside counts as untrusted. No secrets in the instructions. Every answer is supported by the hospital&rsquo;s documents and checked before it goes out. If it is allowed to book appointments, then only that, and a human being confirms the important ones. And there is a limit, so that nobody can run up a bill of thousands overnight.</p>
<p>The model behind it that assesses urgency has other enemies. Somebody could disguise inputs or poison the training data. Somebody could find out who was in the data. The files could have been exchanged on the way. For each of these you know a remedy.</p>
<p>Then come the people. Does it work equally well for all of them? Can one explain to a patient why they were put at the back of the queue? Is it written down what it is not intended for? Do people know that they are talking to a machine? And does the nurse have time and permission to say no?</p>
<p>Then order. It is on the list, with a level and an owner. The risks have been measured and dealt with. You know which law applies from when. An impact assessment has been written, with the patients&rsquo; association at the table.</p>
<p>And in the end the everyday work. A friendly team attacks it. The numbers have ranges and do not only shine. Somebody watches whether something is changing. Everybody knows where the switch is. And every mistake makes the next version better.</p>
{recap([
    '<b>Foundations</b>: AI specific threats, principles, threat modelling with STRIDE and ATLAS.',
    '<b>LLM and agents</b>: injection, jailbreaks, leaks, output handling, agent privilege, cost abuse.',
    '<b>ML models</b>: evasion, poisoning, privacy, extraction, supply chain.',
    '<b>Responsible AI</b>: fairness, explainability, documentation, deepfakes and provenance, human oversight.',
    '<b>Governance</b>: MRM, NIST AI RMF, ISO/IEC 42001, EU AI Act, global laws, impact assessments.',
    '<b>Operations</b>: red teaming, evaluation, monitoring and incidents, secure lifecycle, careers.'],
    'Use the cheatsheet and interview questions pages to revise.')}
<h3>Three sentences to take with you</h3>
<p>If in five years you have forgotten every abbreviation, these three will still carry you. Do not trust anything that comes from outside, not even if it is polite. Give every system only as much power as it really needs. And always ask who will be hurt if it is wrong, and how they can tell you.</p>
{see('ai-security', 'as-intro', 'What AI security and responsible AI are', 'Go back to the start and see how much more you can now explain.')}
''', kw=['revision', 'summary of subject', 'cheatsheet', 'interview preparation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Learn what AI security and responsible AI people do.</p>',
    '<p>Study the core chapters, build one defensive project.</p>',
    '<p>Work in a role, earn a credential, lead projects.</p>',
    '<p>Lead programs, mentor, shape standards and policy.</p>')}
{grow('Explore the field.', 'Build and get hired.', 'Lead and shape it.')}
{deep('keep learning', '<p>This field changes monthly. Follow official sources such as NIST, the EU AI Office, OWASP, MITRE ATLAS and national cyber agencies, read incident databases, and revisit your notes every quarter. Dates in this subject were checked in December 2026.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;I have to be a brilliant mathematician for this.&rdquo; Some of the roles need mathematics. All of them need somebody who asks stubbornly, writes clearly, and does not stop when it becomes uncomfortable. Most of the great failures in this subject would not have been prevented by a better formula. They would have been prevented by one person who had said, &ldquo;Wait. Whom does this concern?&rdquo;</p>
''', kw=['beginner', 'expert', 'continuous learning'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down three things today: which role you like, what you already bring with you for it, and the first small thing that you will build. Put a date beside the third. Then begin.</p>
{recap([
    '<b>Field</b>: security, ML, law and ethics meet. Many ways in.',
    '<b>Roles</b>: AI security engineer, red teamer, ML security, governance and risk analyst, responsible AI scientist, auditor.',
    '<b>Credentials</b>: AIGP (2024), AAIA (May 2025), AAISM (2025), ISO/IEC 42001 lead implementer and auditor.',
    '<b>Portfolio</b>: defensive, reproducible projects with threat models, tests and honest limits.',
    '<b>Revise</b>: six parts, one page, then the cheatsheet and interview questions.'],
    'You have finished the AI Security and Responsible AI subject.')}
{files('Two tasks: find the best fitting role and score a project write up.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which fields meet in AI security and responsible AI?', ['Only cooking', 'Cybersecurity, machine learning, law and ethics', 'Only maths', 'Only design'], 1, 'Many fields.', 'Many ways in.')
K.quiz('e', 'Portfolio projects should be', ['Attacks on real companies', 'Defensive, on your own systems, sandboxes or public data', 'Secret', 'Copied'], 1, 'Defensive and legal.', 'Show your work.')
K.quiz('e', 'An AI governance analyst mainly works on', ['GPU drivers', 'Inventory, impact assessments, risk registers and law mapping', 'Logo design', 'Sales'], 1, 'Governance.', 'Uses the governance section.')
K.quiz('m', 'The AIGP certification is from', ['ISACA', 'IAPP', 'NIST', 'OWASP'], 1, 'Privacy body.', 'Launched 2024.')
K.quiz('m', 'ISACA’s AAIA is aimed at', ['New students', 'Experienced IT auditors moving into AI audit', 'Painters', 'Developers only'], 1, 'Audit.', 'Launched May 2025.')
K.quiz('m', 'An AI red teamer', ['Attacks anything', 'Runs authorised tests to find failures and helps fix them', 'Only writes policy', 'Sells AI'], 1, 'Permitted testing.', 'See the red teaming chapter.')
K.quiz('m', 'For engineering roles, what usually counts most?', ['A certificate alone', 'A strong portfolio plus solid security and ML basics', 'Social media followers', 'Nothing'], 1, 'Show skill.', 'Certificates help in governance roles.')
K.quiz('h', 'A good project write up includes', ['Only the result', 'Problem, threat model, controls, tests, results with uncertainty, and limits', 'Only code', 'Only screenshots'], 1, 'Evidence.', 'Honest limits matter.')
K.quiz('h', 'ISO/IEC 42001 lead auditor courses are offered by', ['Only ISO itself', 'Accredited training bodies', 'Nobody', 'Only universities'], 1, 'Training bodies.', 'Check accreditation.')
K.quiz('h', 'Why revisit notes every quarter?', ['For fun', 'Laws, standards and threats in this field change often', 'Notes expire', 'It is required by law'], 1, 'Fast change.', 'Dates here checked December 2026.')
K.quiz('x', 'Interview: why do you want to work in AI security, and how have you prepared?', ['I like hacking things', 'Explain the impact you want to have, then show defensive projects (for example a guarded RAG demo with a threat model and injection tests, a fairness audit, a model card gate), the frameworks you know (OWASP LLM Top 10, MITRE ATLAS, NIST AI RMF, EU AI Act), and how you keep learning', 'I do not know', 'It pays well'], 1, 'Motivation plus evidence.', 'Concrete and defensive.')

K.calc('e', 'A role needs security 5 and you have 4. What is the gap?', '1', 'Subtract.', ['5 − 4.', '= 1.', eq('1')], check=1)
K.calc('e', 'A 12 week plan has 2 project weeks. How many study weeks?', '10', 'Subtract.', ['12 − 2.', '= 10.', eq('10')], check=10)
K.calc('m', 'The subject has 31 chapters. At 3 chapters a week, how many weeks? Round up.', '11', 'Divide and round up.', ['31 / 3 = 10.33.', 'Round up.', eq('11 weeks')], check=11)
K.calc('m', 'You study 45 minutes per chapter on average. Hours for 31 chapters? Give 2 decimals.', '23.25', '31 &times; 45 / 60.', ['31 &times; 45 = 1,395 minutes.', '/ 60.', eq('23.25 hours')], check=23.25, tol=0.01)
K.calc('h', 'Role needs (5, 4, 2, 3) and you have (4, 2, 4, 4). Total gap counting only shortfalls?', '3', 'Sum positive differences.', ['5 − 4 = 1, 4 − 2 = 2.', 'Others are not short.', eq('3')], check=3)
K.calc('h', 'You score 80 percent on 50 practice questions. Using 1.96 &times; &radic;(p(1 − p)/n), the half width? Give 3 decimals.', '0.111', '&radic;(0.16 / 50).', ['0.16 / 50 = 0.0032.', '&radic; = 0.0566, &times; 1.96.', eq('0.111')], check=0.111, tol=0.001)

K.assign('best', 'e', 'Best fitting role',
         '<p>Write <code>best_role(roles, me)</code>. roles maps a role name to a dict of skill needs, me maps skills to your levels (missing means 0). The gap for a role is the sum of max(0, need minus yours). Return the role with the smallest gap, ties broken by name.</p>',
         '''
def best_role(roles, me):
    # your code here
    pass
''', [('best_role({"a": {"x": 5}, "b": {"x": 2}}, {"x": 3})', 'b'), ('best_role({"z": {"x": 1}, "y": {"x": 1}}, {})', 'y'), ('best_role({"r": {"x": 4, "y": 4}}, {"x": 4})', 'r')],
         '''
def best_role(roles, me):
    def gap(need):
        return sum(max(0, v - me.get(k, 0)) for k, v in need.items())
    return min(sorted(roles), key=lambda r: gap(roles[r]))
''', 'Sort names first so min keeps the first on a tie.', '<p>A small gap is a good place to start.</p>')
K.assign('writeup', 'm', 'Score a project write up',
         '<p>Write <code>writeup_score(sections)</code>. sections is a set of section names. Each of "problem", "threat model", "controls", "tests", "results", "limits" present scores 1. Return the score out of 6 as a whole number.</p>',
         '''
def writeup_score(sections):
    # your code here
    pass
''', [('writeup_score({"problem", "tests", "limits"})', 3), ('writeup_score(set())', 0), ('writeup_score({"problem", "threat model", "controls", "tests", "results", "limits", "extra"})', 6)],
         '''
def writeup_score(sections):
    need = {"problem", "threat model", "controls", "tests", "results", "limits"}
    return len(need & sections)
''', 'Intersect with the required set.', '<p>Aim for all six.</p>')

K.must('Field', 'Cybersecurity, ML, law and ethics meet. Most people start from one side and learn the others.')
K.must('Roles', 'AI security engineer, AI red teamer, ML security engineer, AI governance and risk analyst, responsible AI scientist, AI auditor.')
K.must('Credentials', 'IAPP AIGP (2024), ISACA AAIA (May 2025) and AAISM (2025), ISO/IEC 42001 lead implementer and lead auditor.')
K.must('Portfolio', 'Defensive, legal, reproducible projects: problem, threat model, controls, tests, results with uncertainty, limits.')
K.must('Keep learning', 'Follow NIST, the EU AI Office, OWASP, MITRE ATLAS, national cyber agencies and incident databases. Revisit quarterly.')

T = K.topic(
    slug='as-careers', topic='as-careers', step=(2, 'Running AI safely', 'as-o2', 'Monitoring and incident response, the secure AI lifecycle, and your path into AI security and governance work.', 'Testing, operations and careers'),
    title='Careers in AI security and responsible AI, and revision', short='Careers and revision', badge='2.3', minutes=35,
    lead='The roles in AI security, governance and responsible AI, the credentials that help, how to build a defensive portfolio, and a one page revision of the whole subject.',
    desc='AI security careers, AI red teamer, AI governance analyst, responsible AI scientist, AI auditor, AIGP, IAPP, AAIA, AAISM, ISACA, ISO 42001 lead auditor, portfolio, revision, study plan',
    summary='Choose a role, build a defensive portfolio, pick useful credentials and revise the subject.',
    keywords=['careers', 'AIGP', 'portfolio', 'revision'],
    recap='<p>Start from your strengths, fill the gaps with study and small defensive projects, show your evidence, and keep learning as the field moves.</p>',
    added='2026-12-03')
