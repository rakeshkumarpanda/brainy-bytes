# Testing, operations and careers 2.2: the secure AI lifecycle. Checked against Google's Secure AI Framework (SAIF, June
# 2023, six core elements), the UK NCSC and US CISA "Guidelines for secure AI system development" (27 November 2023, four
# areas, co-sealed by agencies from 18 countries), the UK AI Cyber Security Code of Practice (31 January 2025, 13
# principles), the joint CISA and partners guidance "AI Data Security" (May 2025), the OWASP AI Exchange, NIST SSDF (SP
# 800-218) and its AI profile work, and common MLSecOps practice. Defence only.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-sdlc')
K = Kit()

K.code('gates', r'''
# Security gates in an AI pipeline: each stage lists the checks that must pass before the next stage
pipeline = [
    ("design", {"threat model": True, "abuse cases": True}),
    ("data", {"source verified": True, "personal data scan": False}),
    ("build", {"pinned dependencies": True, "safe model format": True}),
    ("test", {"security test suite": True, "evaluation gate": True}),
    ("deploy", {"auth on endpoint": True, "rate limits": True, "logging": True}),
]
for stage, checks in pipeline:
    failed = [c for c, ok in checks.items() if not ok]
    print(stage.ljust(7), "PASS" if not failed else "BLOCKED by " + ", ".join(failed))
    if failed:
        break
''')

K.code('cost', r'''
# Why shift left: the later a problem is found, the more it costs to fix (relative units, a common rule of thumb)
COST = {"design": 1, "data": 2, "build": 5, "test": 10, "deploy": 20, "operate": 100}
found_at = ["design", "test", "operate", "data"]
print("cost of these four fixes:", sum(COST[s] for s in found_at))
print("if all were found at design:", 4 * COST["design"])
''')

K.code('mapping', r'''
# Map one team's practices to the four areas of the NCSC and CISA guidelines to spot gaps
areas = {"secure design": ["threat model", "abuse cases"],
         "secure development": ["supply chain checks", "documented data sources"],
         "secure deployment": ["endpoint auth", "incident plan"],
         "secure operation and maintenance": ["monitoring", "update process"]}
team_does = {"threat model", "supply chain checks", "endpoint auth", "monitoring", "documented data sources"}

for area, practices in areas.items():
    missing = [p for p in practices if p not in team_does]
    print(area.ljust(34), "complete" if not missing else "missing: " + ", ".join(missing))
''')

K.lesson('what', 'What a secure AI lifecycle is', f'''
<h3>The socket behind the cupboard</h3>
<p>A house is being built. Before the walls are closed, the electrician asks, &ldquo;Where do you need sockets?&rdquo; Now one costs ten minutes. If you notice after moving in that there is none beside the bed, the wall has to be opened, plastered and painted. The same socket, a hundred times the work.</p>
<p>With security it is like the socket. If you think of it while drawing, it costs a conversation. If you think of it just before the start, it costs weeks. If you think of it after the attack, it costs the good name.</p>
{wwh('A secure AI lifecycle puts security and safety checks into every stage of building and running an AI system, from design to retirement.',
     'Problems found early are far cheaper to fix, and many AI problems, such as poisoned data or an over powered agent design, cannot be patched easily later.',
     'Use a recognised framework, add gates at each stage, automate checks in the pipeline (MLSecOps), and keep feeding lessons from operation back into design.')}
<h3>Why it is worse with AI</h3>
<p>With an ordinary program you can repair a lot afterwards. You find the faulty line and change it. With a trained model there is no line. If you find out after the training that the data contained private letters, you cannot simply take them out. They have been stirred in, like salt in soup. Often the only thing left is to begin again.</p>
<p>And an assistant that has been allowed to do everything from the beginning is difficult to restrict later. The departments have got used to it, and their work depends on it. Taking something away is always harder than not giving it.</p>
{risk('If security only appears at launch, the threat model is missing, data sources are unknown, the agent already has too many permissions, and the fix means retraining or redesign under deadline pressure.')}
<h3>Six stations</h3>
<p>The way of an AI can be divided into six stations. Think it up (design). Collect the data. Build and train. Test. Bring it out. Run it. A secure lifecycle means that at each of these stations somebody asks a question, and the train goes on only when there is an answer.</p>
''', kw=['secure AI lifecycle', 'shift left', 'SAIF', 'NCSC CISA guidelines', 'AI Cyber Security Code of Practice', 'secure by design'])

K.lesson('frameworks', 'The main frameworks', f'''
<h3>Several cookbooks, the same dishes</h3>
<p>Several authorities and companies have written guidelines. If you put them side by side, you notice that they largely want the same thing.</p>
<p>The best place to begin is the guideline of the British and American security authorities of November 2023. Agencies from 18 countries stand behind it. It is short, free and clearly written. It has four parts: secure design, secure development, secure deployment, secure operation.</p>
<p>Google&rsquo;s SAIF comes from a company that runs very much AI itself. It says above all: do not build a second security department for AI. Extend the one that you already have. This is good advice. Most attacks on AI systems still come through quite ordinary gaps, a stolen password or an open storage.</p>
<p>The British code of practice of January 2025 has thirteen principles and is written like a checklist. And from May 2025 there is guidance that is about data only.</p>
{table(['Framework', 'From', 'Shape'], [
    ['Guidelines for secure AI system development', 'NCSC and CISA, 27 November 2023', 'Four areas: design, development, deployment, operation'],
    ['Secure AI Framework (SAIF)', 'Google, June 2023', 'Six core elements'],
    ['AI Cyber Security Code of Practice', 'UK government, 31 January 2025', '13 principles across the lifecycle'],
    ['AI Data Security guidance', 'CISA and partners, May 2025', 'Protecting training and operating data'],
    ['OWASP AI Exchange', 'OWASP community', 'Open threats and controls, mapped to standards']])}
{run('mapping')}
<p>The program compares what a team is doing with the four parts of the guideline. Secure design: threat model there, the abuse cases are missing. Development: complete. Deployment: there is no plan for incidents. Operation: nobody has thought about how updates are done. Three gaps, found in one second. For this you do not need any software from a consultant. A table with four rows would do.</p>
<h3>Which one should you take</h3>
<p>Take one, and not all five. Choose the one that the people around you know already, and begin. The time that some teams spend comparing guidelines would have been enough to close two gaps. If an auditor asks about another one later, you will find out that you have already fulfilled three quarters of it.</p>
<h3>Reading a guideline without falling asleep</h3>
<p>Such documents are written for everybody and therefore sound as if they were written for nobody. &ldquo;Organisations should consider the security of their supply chain.&rdquo; Everyone nods, and nobody does anything. There is a trick for translating them.</p>
<p>Turn every sentence into a question that can be answered with yes or no, about your own system. &ldquo;Consider the security of the supply chain&rdquo; becomes: &ldquo;Do we know from which page our model was downloaded, and have we written down its fingerprint?&rdquo; No. Good, now you have a task.</p>
<p>&ldquo;Plan for incidents&rdquo; becomes: &ldquo;Could Priya switch it off at three in the morning without calling anybody?&rdquo; &ldquo;Document your data&rdquo; becomes: &ldquo;If somebody asks where line 5,000 comes from, can we say it within an hour?&rdquo; Take an afternoon with three colleagues and one of these documents. In the end you have about twenty questions, and perhaps eleven of them have the answer no. Sort them by how bad it would be, and begin with the first one. That is worth more than the entire framework, neatly filed.</p>
''', kw=['NCSC CISA four areas', 'SAIF six elements', 'UK Code of Practice 13 principles', 'AI data security', 'OWASP AI Exchange'])

K.lesson('gates', 'Security gates stage by stage', f'''
<h3>The guards at the stations</h3>
<p>Let us go through the six stations and ask one question at each.</p>
<p>Design: what is the worst thing that somebody could do with it, and what may it never be allowed to do? Data: where do they come from, may we use them, are private things in them? Building: do we know every component, are the model files genuine, are there passwords in the code? Testing: did it withstand the attacks that we know of? Release: does one need to log in, are there limits, are there records, can we go back? Running: is somebody watching?</p>
<p>A question of this kind with a fixed answer is called a gate. If the answer is no, the gate stays shut. The important thing is that it opens and closes by itself, without anybody having to be brave.</p>
{run('gates')}
<p>The program shows it. Design passed. With the data it says: BLOCKED by personal data scan. A search found personal data in the training material. The later stations are not even reached. It is annoying for the team, and it is the cheapest moment for it. In two weeks these data would have been stirred into the model.</p>
<h3>What a delay costs</h3>
{viz('assdlc')}
<p>The animation follows four faults through a project. An assistant that may send e-mails without asking came about while planning. As nobody makes a threat model, it is only discovered while testing: cost 10. The unknown data source is found immediately at the data station: 2. The gap through documents is found while testing: 10. And the interface without a login is not found by any gate, only by somebody outside: 100. Together 122.</p>
<p>Switch on all the gates. The same four faults, and now it is 33. Then switch them all off and look at the number. None of these faults was avoided. They were only found sooner.</p>
{run('cost')}
<p>The second program calculates with the same prices: 1 for design, 2 for data, 10 for testing, 100 for operation, so 113. If all four had been found while designing it would be 4. These numbers are rules of thumb and not measurements. In your company it is perhaps 1 to 20 and not 1 to 100. But the direction has been the same everywhere for fifty years.</p>
<h3>Not so many gates that nobody gets through</h3>
<p>There is an opposite mistake as well. Some companies have so many tests that a small change takes three weeks. What do people do then? They find a way round it. They try something with a private account, and suddenly there is an AI in the company that nobody knows about.</p>
<p>So a gate has to be quick and has to give help. &ldquo;BLOCKED&rdquo; alone is annoying. &ldquo;BLOCKED: line 40 contains a telephone number, remove it with this command&rdquo; is a colleague. And adapt the strictness to the danger. You remember the levels from the chapter on model risk.</p>
<h3>One gate, built from beginning to end</h3>
<p>Let us build a small one. The problem: again and again passwords and telephone numbers end up in the training data.</p>
<p>What does it check? Every new file in the data folder. How? It searches for patterns, for example ten digits in a row, or the word &ldquo;password&rdquo; followed by something. When? Every time before the training begins, by itself. What happens if it finds something? The training does not start, and the message says in which file and in which line. Who may open it all the same? Two people, and they have to write down a reason, since sometimes ten digits are an article number.</p>
<p>In the first week it finds 340 places. 300 of them are article numbers. Now comes the moment at which many gates die. People are annoyed and switch it off. Instead you improve it: numbers that begin with &ldquo;ART&rdquo; are ignored. In the second week it is 12 findings, 9 of them real. Now the people see that it helps them.</p>
<p>After three months somebody asks whether it is worth it. You count: 31 real findings. Each of them would otherwise have ended up in a trained model, and to get it out again would have meant training again, two days each time. Of course some of them would have been noticed together. But even if it had been only five times, it would have been ten days. Building it took one day.</p>
''', kw=['security gates', 'threat model', 'abuse cases', 'data provenance', 'dependency pinning', 'MLSecOps', 'CI CD'])

K.lesson('culture', 'People and process', f'''
<h3>The path across the grass</h3>
<p>In every park there is a paved path, and beside it a trodden one straight across the grass. People take the shorter one. You can put up a sign. Or you can put the paving where people walk.</p>
<p>It is like this with secure working too. If the safe way is laborious, people will take the other one, no matter how often you train them. So build a template: a finished starter project in which logging, filters, secret storage and safe loading of models are already included. Whoever begins with it is already doing most of it right without having thought about it, and is quicker as well. That is the paved path on the short route.</p>
{controls([
    ['Threat model at design', 'Finds risks before code exists', 'Design review'],
    ['Data provenance and scanning', 'Stops unknown or personal data entering training', 'Data pipeline'],
    ['Supply chain checks', 'Pins and verifies models and packages', 'Build pipeline'],
    ['Security and evaluation gates', 'Blocks unsafe versions', 'CI before release'],
    ['Secure templates', 'Makes the safe way the easy way', 'Platform team'],
    ['Lessons loop', 'Turns incidents into new tests and gates', 'Post incident review']])}
<h3>Someone who is asked</h3>
<p>In many teams there is a person whom the others ask about computers. Make something like this for security. One developer in each team gets a few hours a week for it and a direct line to the security people. This is called a security champion. It works because people prefer asking a colleague at the next desk to filling in a form.</p>
<p>And bring two groups together that often do not know each other: those who take care of security and those who take care of fairness and rights. Many problems belong to both. A leak of patient data is an attack and a violation of dignity. If each believes that the other is looking after it, nobody does.</p>
<h3>The circle closes</h3>
<p>The most valuable habit comes last. After every incident and every finding of the red team, do not only ask, &ldquo;Is it repaired?&rdquo; Ask, &ldquo;What do we change so that this kind of thing cannot happen again?&rdquo; A new test, a change in the template, a new question at a gate. In a year you will have a system that has learned from forty mistakes. A company that only repairs has made the same mistake forty times.</p>
{see('ai-security', 'as-threatmodel', 'Threat modelling AI systems: STRIDE, trust boundaries and ATLAS', 'How to write the threat model that starts the lifecycle.')}
<h3>The first four weeks</h3>
<p>If you have nothing at all today, do not begin with everything. In week 1 make a list of your AI systems. In week 2 choose the most dangerous one and do a threat model with four people and a whiteboard, in two hours. In week 3 build one single gate, for example the search for passwords and private data. In week 4 practise switching it off. After a month you are further than most.</p>
<h3>What the management has to do</h3>
<p>A lot can be done from below. Three things only the management can do.</p>
<p>It can give time. If security is important but there is no hour for it in the plan, then it is not important, and everybody notices this. A tenth of the working time is a fair beginning.</p>
<p>It can bear a delay. One day a gate will be shut although the customer is waiting. If the boss then says, &ldquo;Just this once,&rdquo; the gate is worthless from that day on, since everybody has seen that it opens if one pushes hard enough. If they say, &ldquo;Then the customer will get it on Thursday, I will ring them,&rdquo; this has more effect than ten training courses.</p>
<p>And it can praise the right people. In many companies the one who puts out the fire becomes a hero. The one who saw to it that there was no fire is not noticed by anybody. So ask in the monthly meeting, &ldquo;What did we find early this time?&rdquo; and say thank you for it.</p>
''', kw=['security champions', 'training', 'secure templates', 'paved road', 'joint review', 'lessons loop'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Think about safety and security from the start, not at the end.</p>',
    '<p>Stage by stage gates, NCSC and CISA four areas, SAIF.</p>',
    '<p>MLSecOps pipelines, secure templates, champions, lessons loops.</p>',
    '<p>Organisation standards, mapping to ISO 42001 and the AI Act, framework work.</p>')}
{grow('Start secure.', 'Gate every stage.', 'Set the standard.')}
{deep('retiring an AI system', '<p>The lifecycle has an end. When a model is retired, remove its endpoints, revoke its keys and tool permissions, archive or delete its data and logs according to policy, update the inventory, and tell users what replaces it. Forgotten old endpoints are a common way in for attackers.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Security slows us down.&rdquo; On the first day it does. But compare the whole journey. The team without gates is faster until the first incident, and then stands still for six weeks.</p>
''', kw=['beginner', 'expert', 'retirement', 'decommissioning'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a project that you are planning right now, even a small one. Write the six stations below one another and put one question beside each. Stick the sheet beside your screen. This is your secure lifecycle, version 1.</p>
{recap([
    '<b>What</b>: security in every stage, shift left. Fixing late costs far more.',
    '<b>Frameworks</b>: NCSC and CISA guidelines (27 November 2023, four areas, 18 countries), SAIF (June 2023), UK Code of Practice (31 January 2025, 13 principles), AI Data Security (May 2025), OWASP AI Exchange.',
    '<b>Gates</b>: design threat model, data provenance, build supply chain, test suites and evals, deploy auth and limits, operate monitoring.',
    '<b>People</b>: training, champions, secure templates, joint reviews, lessons loop.',
    '<b>End</b>: retire systems cleanly.'],
    'Testing, operations and careers 2.3: careers and revision.')}
{files('Two tasks: find the first failing gate and compute fix cost.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Shift left means', ['Move servers', 'Do security checks early in the lifecycle', 'Use the left hand', 'Delay testing'], 1, 'Earlier.', 'Cheaper fixes.')
K.quiz('e', 'Which document starts a secure AI lifecycle?', ['A press release', 'A threat model', 'An invoice', 'A logo'], 1, 'Design stage.', 'With abuse cases.')
K.quiz('e', 'MLSecOps means', ['Manual checks only', 'Automating security checks in ML pipelines', 'A GPU', 'A law'], 1, 'Automation.', 'Gates in CI.')
K.quiz('m', 'The NCSC and CISA guidelines group advice into', ['2 areas', '4 areas: design, development, deployment, operation', '10 areas', 'No areas'], 1, 'Four.', '27 November 2023.')
K.quiz('m', 'Google’s SAIF was published in', ['June 2023', '2010', '2026', '1999'], 0, 'Mid 2023.', 'Six core elements.')
K.quiz('m', 'The UK AI Cyber Security Code of Practice has', ['3 principles', '13 principles', '100 principles', 'None'], 1, 'Thirteen.', '31 January 2025.')
K.quiz('m', 'Why are secure templates useful?', ['They look nice', 'They make the safe way the easy way', 'They are required by law', 'They are faster GPUs'], 1, 'Paved road.', 'Logging and filters built in.')
K.quiz('h', 'Why is fixing AI problems late often costly?', ['It is not', 'Issues in data or design get baked into trained models and need retraining or redesign', 'Laws forbid it', 'Only cost of coffee'], 1, 'Baked in.', 'Shift left.')
K.quiz('h', 'When retiring a model you should', ['Leave endpoints running', 'Remove endpoints, revoke keys and permissions, handle data and update the inventory', 'Delete the inventory', 'Nothing'], 1, 'Clean exit.', 'Old endpoints are a way in.')
K.quiz('h', 'A lessons loop means', ['Repeating mistakes', 'Turning incidents and findings into new tests, templates and gates', 'Looping music', 'A training epoch'], 1, 'Learn and harden.', 'Close the loop.')
K.quiz('x', 'Interview: design security for a new RAG assistant from day one.', ['Add a firewall at launch', 'Threat model with abuse cases, least privilege retrieval and tools, verified document sources with access controls, pinned dependencies and safe formats, security and evaluation gates in CI, authenticated endpoints with rate limits and logging, monitoring and an incident plan, and a lessons loop', 'Only encrypt', 'Let users decide'], 1, 'Every stage.', 'Map to NCSC and CISA areas.')

K.calc('e', 'A fix costs 1 unit at design and 100 in operation. How many times more in operation?', '100', 'Divide.', ['100 / 1.', '= 100.', eq('100 times')], check=100)
K.calc('e', 'The NCSC guidelines have 4 areas. A team covers 3. How many missing?', '1', 'Subtract.', ['4 − 3.', '= 1.', eq('1')], check=1)
K.calc('m', 'Costs: design 1, data 2, build 5, test 10, deploy 20, operate 100. Fixes found at design, test, operate and data cost?', '113', 'Add.', ['1 + 10 + 100 + 2.', '= 113.', eq('113 units')], check=113)
K.calc('m', 'If all four were found at design, what would they cost?', '4', '4 &times; 1.', ['4 &times; 1.', '= 4.', eq('4 units')], check=4)
K.calc('h', 'What percent of the 113 units would shifting all fixes to design save? Give 1 decimal.', '96.5', '(113 − 4) / 113 &times; 100.', ['109 / 113 = 0.9646.', '&times; 100.', eq('96.5 percent')], check=96.5, tol=0.05)
K.calc('h', 'A pipeline has 5 gates, each catching 60 percent of issues that reach it. What share of issues slip past all five? Give 4 decimals.', '0.0102', '0.4 to the power 5.', ['0.4<sup>5</sup>.', '= 0.01024.', eq('0.0102, about 1 percent')], check=0.0102, tol=0.0001)

K.assign('first', 'e', 'First failing gate',
         '<p>Write <code>first_failure(pipeline)</code>. pipeline is a list of (stage, checks) where checks maps check names to True or False. Return the first stage with a failing check, or None if all pass.</p>',
         '''
def first_failure(pipeline):
    # your code here
    pass
''', [('first_failure([("design", {"a": True}), ("data", {"b": False})])', 'data'), ('first_failure([("x", {"a": True})])', None), ('first_failure([("x", {"a": False}), ("y", {"b": False})])', 'x')],
         '''
def first_failure(pipeline):
    for stage, checks in pipeline:
        if not all(checks.values()):
            return stage
    return None
''', 'all(checks.values()) is True when every check passed.', '<p>Stop the pipeline there.</p>')
K.assign('fixcost', 'm', 'Fix cost',
         '<p>Write <code>fix_cost(found_at, cost)</code>. found_at is a list of stage names and cost maps stage names to costs. Return the total cost, counting unknown stages as 100.</p>',
         '''
def fix_cost(found_at, cost):
    # your code here
    pass
''', [('fix_cost(["design", "test"], {"design": 1, "test": 10})', 11), ('fix_cost([], {"design": 1})', 0), ('fix_cost(["mystery"], {})', 100)],
         '''
def fix_cost(found_at, cost):
    return sum(cost.get(s, 100) for s in found_at)
''', 'Use cost.get with a default of 100.', '<p>Track where issues are found to show the value of early gates.</p>')

K.must('What', 'Security in every stage of the AI lifecycle, shift left, because late fixes may need retraining or redesign.')
K.must('Frameworks', 'NCSC and CISA guidelines (27 November 2023, four areas, 18 countries), Google SAIF (June 2023), UK Code of Practice (31 January 2025, 13 principles), AI Data Security (May 2025).')
K.must('Gates', 'Design threat model, data provenance and scanning, supply chain checks, security and evaluation gates, deploy auth and limits, operate monitoring.')
K.must('People', 'AI security training, champions, secure templates, joint security and responsible AI reviews, lessons loop.')
K.must('End', 'Retire cleanly: remove endpoints, revoke keys and tool permissions, handle data, update inventory.')

T = K.topic(
    slug='as-sdlc', topic='as-sdlc', step=(2, 'Running AI safely', 'as-o2', 'Monitoring and incident response, the secure AI lifecycle, and your path into AI security and governance work.', 'Testing, operations and careers'),
    title='The secure AI lifecycle: from design to retirement', short='Secure AI lifecycle', badge='2.2', minutes=40,
    lead='How to build security into every stage of an AI system using the NCSC and CISA guidelines, Google SAIF and the UK Code of Practice, with gates, MLSecOps automation, secure templates and clean retirement.',
    desc='secure AI lifecycle, shift left, secure by design, NCSC CISA guidelines for secure AI system development, Google SAIF, UK AI Cyber Security Code of Practice, AI data security, MLSecOps, security gates, threat model, secure templates, decommissioning',
    summary='Put security gates into every stage of the AI lifecycle using the main frameworks.',
    keywords=['secure AI lifecycle', 'SAIF', 'NCSC', 'MLSecOps'],
    recap='<p>Start with a threat model, check at every stage, automate the checks, learn from every incident, and switch old systems off cleanly.</p>',
    added='2026-12-03')
