# Governance, risk and law 1.2: the NIST AI Risk Management Framework. Checked against NIST AI 100-1 "Artificial
# Intelligence Risk Management Framework (AI RMF 1.0)" (26 January 2023), the NIST AI RMF Playbook, NIST AI 600-1
# "Generative Artificial Intelligence Profile" (26 July 2024, 12 risks), NIST AI 100-2 E2025 on adversarial machine
# learning (March 2025), and NIST's announcement renaming the US AI Safety Institute as the Center for AI Standards and
# Innovation (June 2025).
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-nist')
K = Kit()

K.code('register', r'''
# A small AI risk register for the Map function: score likelihood and impact from 1 to 5, then sort
risks = [
    ("Chatbot gives wrong refund policy", 4, 3),
    ("Prompt injection through uploaded files", 3, 4),
    ("Training data includes personal data without a lawful basis", 2, 5),
    ("Model is slow at peak times", 3, 1),
]
for name, likely, impact in sorted(risks, key=lambda r: r[1] * r[2], reverse=True):
    print(likely * impact, name)
''')

K.code('measure', r'''
# The Measure function: compare test results with the thresholds the team agreed in Govern
results = {"groundedness": 0.93, "harmful_output_rate": 0.004, "injection_success_rate": 0.03}
limits = {"groundedness": (">=", 0.95), "harmful_output_rate": ("<=", 0.01), "injection_success_rate": ("<=", 0.02)}

for metric, value in results.items():
    op, limit = limits[metric]
    ok = value >= limit if op == ">=" else value <= limit
    print(metric, value, op, limit, "PASS" if ok else "FAIL")
''')

K.code('gapcheck', r'''
# A profile compares where you are now with where you want to be, outcome by outcome
current = {"GOVERN 1.1": 2, "MAP 1.1": 3, "MEASURE 2.11": 1, "MANAGE 4.1": 1}
target = {"GOVERN 1.1": 3, "MAP 1.1": 3, "MEASURE 2.11": 3, "MANAGE 4.1": 2}

for key in target:
    gap = target[key] - current[key]
    print(key, "now", current[key], "target", target[key], "gap", gap)
''')

K.lesson('what', 'What the NIST AI RMF is', f'''
<h3>Everyone means something different by &ldquo;safe&rdquo;</h3>
<p>Five friends are planning a mountain tour. &ldquo;It is safe,&rdquo; says the first, and means that the path is marked. The second means that the weather is good. The third means that they have a telephone with them. They all nod, and each thinks of something different. At the top it turns out that nobody has thought of water.</p>
<p>In a company it is the same with AI. The developer says &ldquo;safe&rdquo; and means that the accuracy is high. The lawyer means the law. The head of security means attackers. All of them are right, and there are gaps between them that nobody feels responsible for.</p>
<p>What they need is a common checklist and a common language. NIST has written one. This is the American institute for standards and technology, which also looks after such things as the exact length of a metre. Its AI Risk Management Framework, version 1.0, appeared on 26 January 2023. It is free, and it is voluntary. In the summer of 2025 the American government asked for it to be revised, and in autumn 2026 NIST wrote that this was still under way. Until something new appears, 1.0 applies.</p>
{wwh('The NIST AI RMF is a voluntary framework that helps organisations find, measure and manage the risks of AI systems through four functions.',
     'It gives teams, lawyers, auditors and leaders one shared language, and it lines up well with laws and standards such as the EU AI Act and ISO/IEC 42001.',
     'Set up governance first, then for each system map its context and risks, measure them with tests, and manage them with controls, repeating as things change.')}
<h3>What it is and what it is not</h3>
<p>It is not a law. Nobody will punish you if you ignore it. It is no recipe either: it does not say &ldquo;your accuracy has to be 95 per cent&rdquo;. It says: &ldquo;Decide which accuracy you need, write down why, and measure it.&rdquo;</p>
<p>This is annoying at first, because one would like to have a number. But a number that is right for a film recommendation would be reckless for a heart patient. The framework gives you the questions, in a sensible order. The answers have to come from you.</p>
{risk('Without a shared framework, each team invents its own idea of “safe enough”, risks fall between teams, and leaders cannot compare one AI system with another.')}
''', kw=['NIST AI RMF', 'AI 100-1', 'voluntary framework', 'January 2023', 'Playbook', 'risk management'])

K.lesson('trust', 'Seven traits of trustworthy AI', f'''
<h3>What makes a good babysitter</h3>
<p>What do you look for if you want to leave your child with somebody for an evening? They should be reliable. The child should be safe with them. No stranger should be able to talk his way in. They should tell you honestly what happened. You should be able to understand why they did something. They should not chatter about your family. And they should be fair to both children.</p>
<p>If you count, you come to seven. The framework names precisely these seven qualities for AI.</p>
{table(['Characteristic', 'Plain meaning', 'Chapter in this subject'], [
    ['Valid and reliable', 'Works correctly, every time it should', 'Evaluating AI systems'],
    ['Safe', 'Does not endanger people or property', 'Human oversight'],
    ['Secure and resilient', 'Resists attacks and recovers', 'LLM and ML security sections'],
    ['Accountable and transparent', 'Clear owners, clear information', 'Transparency and documentation'],
    ['Explainable and interpretable', 'Reasons people can follow', 'Explainability'],
    ['Privacy enhanced', 'Protects personal data', 'Privacy attacks and differential privacy'],
    ['Fair, harmful bias managed', 'Does not treat groups unjustly', 'Fairness and bias']])}
<p>The first one, valid and reliable, supports all the others. A babysitter who is friendly, discreet and fair and forgets to come is of no use. So first ask whether the thing works at all, on real cases and not only on the sample ones.</p>
<h3>They pull in different directions</h3>
<p>You cannot have everything at a hundred per cent. If you protect the privacy with noise, as in the chapter on it, the answers become a little less exact. If you explain exactly how your fraud detection decides, the fraudsters are glad too. If you choose the simple model that everybody understands, it may make more mistakes.</p>
<p>The framework does not say which one is to win. It says: decide it consciously, and write it down. One sentence is enough: &ldquo;We accept 2 points less accuracy because the patients have a right to know why.&rdquo; In three years somebody will ask about it, and then it is either a decision or an accident.</p>
''', kw=['trustworthy AI', 'valid and reliable', 'safe', 'secure and resilient', 'accountable', 'explainable', 'privacy enhanced', 'fair'])

K.lesson('functions', 'Govern, Map, Measure, Manage', f'''
<h3>Four activities that never end</h3>
<p>The heart of the framework consists of four words: Govern, Map, Measure, Manage. Let us stay with the mountain tour.</p>
<p>Govern is what applies before every tour. Who leads? Who may decide to turn back? What risk are we prepared to take? And, very important: may the youngest say &ldquo;I am scared&rdquo; without being laughed at?</p>
<p>Map means looking at the map for this one tour. Where are we going? Who is coming, and who has a bad knee? What could happen on this route?</p>
<p>Measure means measuring instead of guessing. How many metres of altitude are there? How much water does each of us have? What does the weather report say?</p>
<p>Manage means doing something. Take more water, choose the easier route, or stay at home. And look again on the way, since the weather is changing.</p>
{viz('asnist')}
<p>The animation does this with a chatbot in customer service. Govern: such bots are allowed if they rely on documents and everything is logged, and the head of support is responsible. Map: it answers questions about orders, and it might invent things, be tricked, or give away data. Measure: they test it with 300 real questions, and 0.93 of the answers are supported by the documents. Manage: they had demanded 0.95. So it does not go live. It has to show its sources and say &ldquo;I don&rsquo;t know&rdquo; more often, and is tested again.</p>
<p>Go to the second suggestion, a system for applications. The four words are the same, and yet something completely different is measured, namely whether groups are treated alike. This is the whole trick of the framework: the same questions, different answers.</p>
{run('register')}
<p>The program sorts a list of risks. Each has a number for how likely it is and one for how bad it would be, and they are multiplied. On top with 12 are the wrong information about refunds and the smuggled in commands. At the bottom with 3 is the slow answer at midday. Without the list people would probably have dealt with the slowness first, since they notice it every day.</p>
{run('measure')}
<p>And this program compares measurements with limits. 0.93 instead of at least 0.95: FAIL. Harmful answers 0.004, permitted 0.01: PASS. Successful tricks 0.03 instead of at most 0.02: FAIL. The important thing is when the limits were set, namely before measuring. If you first see 0.93 and then think about which limit would be sensible, you will be surprised how sensible 0.92 suddenly seems.</p>
<h3>One risk, all the way round</h3>
<p>Let us accompany a single risk through the four words. The bot of a travel agency could tell people the wrong visa rules.</p>
<p>Govern has settled long ago that information about law always needs a source, and that Sunita from customer service may switch the bot off. Map writes it down: whom does it concern? People who are turned back at the airport. How often do they ask about it? In 6 per cent of the conversations. How bad is it? A ruined journey, several thousand in costs. Likelihood 3, impact 4, so 12.</p>
<p>Measure takes 150 real visa questions from last year, and somebody who knows about it checks the answers. 11 are wrong, that is 7.3 per cent. The limit had been set at 1 beforehand. Manage has four possibilities: make it better, pass it on, accept it, or leave it alone. They choose the last one for the moment. For visa questions the bot gives the link to the official page and nothing else. New measurement: 0 wrong answers of 150, and 3 where it had not recognised the question as a visa question. New likelihood 1, so 4.</p>
<p>It was a week of work, and nobody had to improve the model for it. Then the circle begins again, since in spring there will be a new country in the programme. This is what is meant by the word cycle. It is no diagram on a wall. It is a date in Sunita&rsquo;s calendar.</p>
''', kw=['Govern', 'Map', 'Measure', 'Manage', 'risk tolerance', 'risk register', 'metrics', 'treatment'])

K.lesson('genai', 'The Generative AI Profile and other profiles', f'''
<h3>A supplement for machines that write</h3>
<p>When the framework appeared in January 2023, ChatGPT was two months old. A year and a half later, on 26 July 2024, NIST added a supplement for generative AI, with the number AI 600-1. It is called a profile. A profile is the general checklist, adapted to one purpose, as with a checklist for &ldquo;mountain tour&rdquo; that becomes one for &ldquo;mountain tour in winter&rdquo;.</p>
<p>It names twelve risks that are new or have become larger. You need not learn them by heart. But a few are worth understanding.</p>
<p>Confabulation is the technical word for making things up. The machine says something wrong in a tone of complete certainty. NIST avoids the word &ldquo;hallucination&rdquo;, because a machine perceives nothing.</p>
<p>Homogenisation means that everything becomes alike. If a million applications are written with the same model, they all sound the same. And if a hundred companies use the same model for selecting, then a person who does not suit it is refused a hundred times.</p>
<p>Human and AI configuration means that people deal with the machine in the wrong way: they trust it too much, or they treat it as a friend.</p>
<p>And the value chain means that you no longer know what is inside. Your supplier uses a model from another one, who uses data from a third.</p>
{run('gapcheck')}
<p>A profile can also be used as a mirror. You write down where you stand today and where you want to be, each from 0 to 3. The program calculates the gap. In this example the greatest one is in MEASURE 2.11, the measurement of fairness: today 1, target 3, gap 2. So you begin there, and not with what is the most fun.</p>
{see('ai-security', 'as-threats', 'The AI threat landscape: attacks across the life of a model', 'NIST AI 100-2 and MITRE ATLAS are introduced in Foundations.')}
<h3>What comes next</h3>
<p>In April 2026 NIST announced a further profile, for AI in critical infrastructure, meaning electricity, water and similar things. So the family keeps growing. Look at the page of NIST from time to time, at least before you write a larger document. The bare number &ldquo;AI RMF 1.0&rdquo; in a text from you with a date beside it saves every reader the question of how current it is.</p>
''', kw=['NIST AI 600-1', 'Generative AI Profile', 'confabulation', '12 risks', 'profiles', 'CAISI', 'NIST AI 100-2'])

K.lesson('use', 'Putting it to work', f'''
<h3>Begin with one system</h3>
<p>Many projects fail because someone tries to introduce the whole framework in the whole company at once. After four months there is a 90-page document, and no system has become safer.</p>
<p>Do it the other way round. Take one single system, the one with the greatest potential for damage. Fill one page for each of the four words.</p>
<p>Govern: who is responsible, and who may switch it off? Map: what is it for, whom does it concern, what are the five worst things that could happen? Measure: how do we measure each of these five, and where is the limit? Manage: what do we do about each one, who, by when? These are four pages. A small team can do this in a week. With the second system you will need three days, because half of the first page remains the same.</p>
{controls([
    ['AI policy and roles', 'Sets rules and owners', 'Govern'],
    ['Context sheet and risk register', 'Lists purpose, people affected, risks', 'Map'],
    ['Test plan with thresholds', 'Turns risks into pass or fail checks', 'Measure'],
    ['Risk decisions with owners', 'Controls, acceptances, stop decisions', 'Manage'],
    ['Incident response', 'Handles failures after launch', 'Manage']])}
<h3>Do the work only once</h3>
<p>The clever part comes afterwards. The European AI Act demands risk management. ISO/IEC 42001 demands it. Large customers send questionnaires. If you keep your proof well, the same test report answers all of them. There are official tables that show which point of the framework corresponds to which point of the standard, and they save weeks.</p>
{note('The AI RMF is voluntary in the US, but contracts, sector regulators and some state laws refer to it, so following it can be how you show reasonable care.', 'tip')}
<p>One more word on &ldquo;voluntary&rdquo;. If something goes wrong and it comes to court, somebody will ask: &ldquo;Did you do what careful people in your field do?&rdquo; A well-known, free checklist that you did not even look at is then a bad answer. Some American state laws even name the framework expressly as a way of showing one&rsquo;s care.</p>
''', kw=['implementation', 'AI policy', 'context sheet', 'thresholds', 'crosswalk', 'ISO 42001 mapping'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Govern, Map, Measure, Manage: rules, risks, tests, actions.</p>',
    '<p>Seven trustworthy traits, risk registers, thresholds.</p>',
    '<p>Generative AI Profile, current and target profiles, crosswalks to ISO 42001 and the AI Act.</p>',
    '<p>Sector profiles, measurement science, standards bodies.</p>')}
{grow('Learn the four functions.', 'Run them for one system.', 'Run them for a whole organisation.')}
{deep('why Govern sits in the middle', '<p>In NIST’s picture, Govern surrounds the other three. Without leadership support, clear risk tolerance and people allowed to raise concerns, mapping, measuring and managing become paperwork. Many failed AI programs had good tests but nobody with the authority to act on bad results.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We have introduced the NIST framework, so our AI is safe.&rdquo; The framework is a list of good questions. You can answer all of them and write in the last field: &ldquo;Risk known, nothing done about it.&rdquo; It does not walk the tour for you. It only makes sure that nobody forgets the water.</p>
''', kw=['beginner', 'expert', 'Govern culture'])

K.lesson('recap', 'Chapter summary', f'''
<p>Plan something small, a children&rsquo;s birthday party for example, with the four words. Who decides? Who is coming and what could go wrong? What do you count or measure? What do you do about it? After ten minutes you will never have to look up the four words again.</p>
{recap([
    '<b>What</b>: NIST AI RMF 1.0 (26 January 2023), voluntary, with a Playbook.',
    '<b>Seven traits</b>: valid and reliable, safe, secure and resilient, accountable and transparent, explainable, privacy enhanced, fair.',
    '<b>Four functions</b>: Govern (culture and rules), Map (context and risks), Measure (tests), Manage (decisions and response).',
    '<b>Generative AI Profile</b>: AI 600-1 (26 July 2024), 12 risks such as confabulation and information integrity.',
    '<b>Practice</b>: start with one system, keep a risk register, set thresholds, record decisions, map to ISO 42001 and the AI Act.'],
    'Governance, risk and law 1.3: ISO/IEC 42001 and the AI standards family.')}
{files('Two tasks: find profile gaps and pick the top risks.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The four functions of the NIST AI RMF are', ['Plan, Do, Check, Act', 'Govern, Map, Measure, Manage', 'Identify, Protect, Detect, Respond', 'Build, Test, Ship, Sell'], 1, 'GMMM.', 'Govern runs through all.')
K.quiz('e', 'The NIST AI RMF is', ['A law with fines', 'A voluntary framework', 'A programming language', 'A chip'], 1, 'Voluntary.', 'Released 26 January 2023.')
K.quiz('e', 'Map is about', ['Drawing maps', 'Understanding a system’s context and risks', 'Buying servers', 'Hiring'], 1, 'Context.', 'Purpose, people, laws, risks.')
K.quiz('m', 'Measure is about', ['Selling', 'Testing and tracking risks with metrics', 'Writing policy', 'Ignoring risks'], 1, 'Tests and metrics.', 'Against agreed thresholds.')
K.quiz('m', 'Which is the base trustworthy characteristic?', ['Valid and reliable', 'Cheap', 'Popular', 'Fast'], 0, 'Must work first.', 'Others build on it.')
K.quiz('m', 'Manage includes', ['Only training models', 'Treating risks, recording decisions and responding to incidents', 'Only marketing', 'Deleting logs'], 1, 'Action.', 'Reduce, transfer, accept or stop.')
K.quiz('m', 'Confabulation in the Generative AI Profile means', ['Fast output', 'Confidently stating false things', 'Encryption', 'Data loss'], 1, 'Making things up.', 'One of 12 risks.')
K.quiz('h', 'NIST AI 600-1 was published on', ['26 January 2023', '26 July 2024', '1 August 2024', '2 February 2025'], 1, 'Mid 2024.', 'The Generative AI Profile.')
K.quiz('h', 'A current and target profile is used to', ['Make logos', 'Find gaps between where you are and where you want to be', 'Train models', 'Set prices'], 1, 'Gap analysis.', 'Plan the work.')
K.quiz('h', 'In June 2025 the US AI Safety Institute was renamed', ['NIST Cyber', 'Center for AI Standards and Innovation', 'AI Office', 'ENISA'], 1, 'CAISI.', 'Still part of NIST.')
K.quiz('x', 'Interview: leadership asks you to adopt the NIST AI RMF in 90 days. What is your plan?', ['Buy a tool', 'Write a short AI policy with owners and risk tolerance, inventory AI systems, pick the highest impact ones, complete context sheets and risk registers, agree test thresholds and run tests, record a risk decision for each high risk, set up incident response, and map evidence to ISO 42001 and EU AI Act duties', 'Print the PDF', 'Wait for a law'], 1, 'Govern first, then one system at a time.', 'Evidence serves many frameworks.')

K.calc('e', 'Likelihood 4 and impact 3 on 1 to 5 scales. Risk score as likelihood times impact?', '12', 'Multiply.', ['4 &times; 3.', '= 12.', eq('12')], check=12)
K.calc('e', 'The Generative AI Profile lists 12 risks. You have controls for 9. How many remain?', '3', 'Subtract.', ['12 − 9.', '= 3.', eq('3')], check=3)
K.calc('m', 'Groundedness is 0.93 and the threshold is 0.95. How many points short, in percent?', '2', 'Subtract and times 100.', ['0.95 − 0.93 = 0.02.', '&times; 100.', eq('2 points')], check=2, tol=0.001)
K.calc('m', 'A profile has 72 outcomes and you meet the target on 54. What percent is met?', '75', '54 / 72 &times; 100.', ['54 / 72 = 0.75.', '&times; 100.', eq('75 percent')], check=75)
K.calc('h', 'Risks scored 12, 12, 10 and 3. With a tolerance of 9, how many need treatment?', '3', 'Count those above 9.', ['12, 12 and 10 exceed 9.', '3 is below.', eq('3 risks')], check=3)
K.calc('h', 'An injection success rate falls from 0.08 to 0.02 after a control. Percent reduction?', '75', '(0.08 − 0.02) / 0.08.', ['0.06 / 0.08 = 0.75.', '&times; 100.', eq('75 percent')], check=75, tol=0.01)

K.assign('gp', 'e', 'Find profile gaps',
         '<p>Write <code>profile_gaps(current, target)</code>. Both map outcome ids to levels. Return the sorted ids where the current level is below the target. Missing current levels count as 0.</p>',
         '''
def profile_gaps(current, target):
    # your code here
    pass
''', [('profile_gaps({"A": 1, "B": 3}, {"A": 2, "B": 3})', ['A']), ('profile_gaps({}, {"Z": 1, "Y": 2})', ['Y', 'Z']), ('profile_gaps({"A": 5}, {"A": 2})', [])],
         '''
def profile_gaps(current, target):
    return sorted(k for k, t in target.items() if current.get(k, 0) < t)
''', 'Use current.get with a default of 0.', '<p>The gaps become the work plan.</p>')
K.assign('tr', 'm', 'Top risks',
         '<p>Write <code>top_risks(register, n)</code>. register is a list of (name, likelihood, impact). Return the names of the n highest scoring risks (likelihood times impact). Break ties by name in alphabetical order.</p>',
         '''
def top_risks(register, n):
    # your code here
    pass
''', [('top_risks([("a", 2, 2), ("b", 5, 5), ("c", 3, 3)], 2)', ['b', 'c']), ('top_risks([("y", 2, 3), ("x", 3, 2)], 1)', ['x']), ('top_risks([], 3)', [])],
         '''
def top_risks(register, n):
    ranked = sorted(register, key=lambda r: (-r[1] * r[2], r[0]))
    return [r[0] for r in ranked[:n]]
''', 'Sort by negative score, then by name.', '<p>Treat the top risks first.</p>')

K.must('What', 'NIST AI RMF 1.0, 26 January 2023, voluntary, with a Playbook of suggested actions.')
K.must('Seven traits', 'Valid and reliable, safe, secure and resilient, accountable and transparent, explainable and interpretable, privacy enhanced, fair with harmful bias managed.')
K.must('Functions', 'Govern (culture, policy, tolerance), Map (context and risks), Measure (tests and metrics), Manage (treat, record, respond).')
K.must('GenAI Profile', 'NIST AI 600-1, 26 July 2024, 12 risks including confabulation, information integrity, information security, value chain.')
K.must('Practice', 'One system at a time, risk register, thresholds, recorded decisions, crosswalks to ISO 42001 and the EU AI Act.')

T = K.topic(
    slug='as-nist', topic='as-nist', step=(1, 'Frameworks and standards', 'as-g1', 'Model risk management, the NIST AI RMF and the ISO AI standards that organisations build on.', 'Governance, risk and law'),
    title='The NIST AI Risk Management Framework: Govern, Map, Measure, Manage', short='NIST AI RMF', badge='1.2', minutes=40,
    lead='The voluntary NIST framework that organisations use to manage AI risk: seven traits of trustworthy AI, the four functions, the Generative AI Profile and how to put it to work.',
    desc='NIST AI RMF, AI 100-1, Govern Map Measure Manage, trustworthy AI characteristics, Generative AI Profile, NIST AI 600-1, confabulation, risk register, profiles, Playbook, CAISI, AI risk management',
    summary='Use NIST’s four functions to govern, map, measure and manage the risks of every AI system.',
    keywords=['NIST AI RMF', 'Govern', 'Generative AI Profile', 'risk register'],
    recap='<p>Set the rules, understand each system, test it against agreed limits, and act on what you find, again and again.</p>',
    added='2026-12-03')
