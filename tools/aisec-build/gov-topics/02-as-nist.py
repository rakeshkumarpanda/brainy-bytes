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
{talk('The US National Institute of Standards and Technology (NIST) released the AI Risk Management Framework, version 1.0, on 26 January 2023. It is voluntary, free and not tied to any one country or industry, and it has become one of the most used guides for organising AI risk work around the world. It does not tell you which model to build. It gives a shared way to think about risk and a set of outcomes to aim for, grouped into four functions: Govern, Map, Measure and Manage. NIST also publishes a Playbook with suggested actions for each outcome.')}
{wwh('The NIST AI RMF is a voluntary framework that helps organisations find, measure and manage the risks of AI systems through four functions.',
     'It gives teams, lawyers, auditors and leaders one shared language, and it lines up well with laws and standards such as the EU AI Act and ISO/IEC 42001.',
     'Set up governance first, then for each system map its context and risks, measure them with tests, and manage them with controls, repeating as things change.')}
{risk('Without a shared framework, each team invents its own idea of “safe enough”, risks fall between teams, and leaders cannot compare one AI system with another.')}
''', kw=['NIST AI RMF', 'AI 100-1', 'voluntary framework', 'January 2023', 'Playbook', 'risk management'])

K.lesson('trust', 'Seven traits of trustworthy AI', f'''
{talk('The framework lists seven characteristics of trustworthy AI. Valid and reliable is the base: the system does what it should, consistently. On top of that it should be safe, secure and resilient, accountable and transparent, explainable and interpretable, privacy enhanced, and fair with harmful bias managed. These pull against each other at times. More privacy can mean less accuracy, and more explanation can help attackers. The framework asks you to make these trade offs on purpose and write down why.')}
{table(['Characteristic', 'Plain meaning', 'Chapter in this subject'], [
    ['Valid and reliable', 'Works correctly, every time it should', 'Evaluating AI systems'],
    ['Safe', 'Does not endanger people or property', 'Human oversight'],
    ['Secure and resilient', 'Resists attacks and recovers', 'LLM and ML security sections'],
    ['Accountable and transparent', 'Clear owners, clear information', 'Transparency and documentation'],
    ['Explainable and interpretable', 'Reasons people can follow', 'Explainability'],
    ['Privacy enhanced', 'Protects personal data', 'Privacy attacks and differential privacy'],
    ['Fair, harmful bias managed', 'Does not treat groups unjustly', 'Fairness and bias']])}
''', kw=['trustworthy AI', 'valid and reliable', 'safe', 'secure and resilient', 'accountable', 'explainable', 'privacy enhanced', 'fair'])

K.lesson('functions', 'Govern, Map, Measure, Manage', f'''
{talk('Govern is the foundation and runs through everything: policies, roles, risk tolerance, training, and a culture where people can raise concerns. Map sets the context for one system: its purpose, users, people affected, laws, and the risks that could arise. Measure uses tests and metrics to assess those risks, such as accuracy by group, robustness, privacy leaks and red team results. Manage decides what to do about each risk: reduce it with controls, transfer it, accept it with sign off, or stop the system, and then monitor and respond to incidents. The functions repeat over the system’s life.')}
{viz('asnist')}
{run('register')}
{run('measure')}
''', kw=['Govern', 'Map', 'Measure', 'Manage', 'risk tolerance', 'risk register', 'metrics', 'treatment'])

K.lesson('genai', 'The Generative AI Profile and other profiles', f'''
{talk('A profile tailors the framework to a use or a sector. On 26 July 2024 NIST published AI 600-1, the Generative AI Profile. It names 12 risks that are new or worse with generative AI: chemical, biological, radiological or nuclear information, confabulation (making things up), dangerous or violent content, data privacy, environmental impacts, harmful bias and homogenisation, human and AI configuration problems such as over reliance, information integrity, information security, intellectual property, obscene or degrading content, and value chain and component integration. For each it suggests actions mapped to the four functions. Organisations also write their own current and target profiles to find gaps. NIST AI 100-2 adds a shared vocabulary for attacks on AI, and in June 2025 the US AI Safety Institute at NIST was renamed the Center for AI Standards and Innovation.')}
{run('gapcheck')}
{see('ai-security', 'as-threats', 'The AI threat landscape: attacks across the life of a model', 'NIST AI 100-2 and MITRE ATLAS are introduced in Foundations.')}
''', kw=['NIST AI 600-1', 'Generative AI Profile', 'confabulation', '12 risks', 'profiles', 'CAISI', 'NIST AI 100-2'])

K.lesson('use', 'Putting it to work', f'''
{talk('Start small. Write an AI policy and name owners (Govern). Pick your highest impact system and fill in a context sheet and risk register (Map). Agree metrics and thresholds and test against them before launch (Measure). Record a decision for every high risk: the control, the owner and the date, or a signed acceptance (Manage). Then repeat for the next system. Many organisations map the NIST outcomes to ISO/IEC 42001 controls and EU AI Act duties, so one piece of evidence serves all three.')}
{controls([
    ['AI policy and roles', 'Sets rules and owners', 'Govern'],
    ['Context sheet and risk register', 'Lists purpose, people affected, risks', 'Map'],
    ['Test plan with thresholds', 'Turns risks into pass or fail checks', 'Measure'],
    ['Risk decisions with owners', 'Controls, acceptances, stop decisions', 'Manage'],
    ['Incident response', 'Handles failures after launch', 'Manage']])}
{note('The AI RMF is voluntary in the US, but contracts, sector regulators and some state laws refer to it, so following it can be how you show reasonable care.', 'tip')}
''', kw=['implementation', 'AI policy', 'context sheet', 'thresholds', 'crosswalk', 'ISO 42001 mapping'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the four functions. A student fills in a risk register and a test plan. A professional runs the framework across many systems and maps it to other standards. An expert writes profiles for sectors and shapes guidance.')}
{ladder(
    '<p>Govern, Map, Measure, Manage: rules, risks, tests, actions.</p>',
    '<p>Seven trustworthy traits, risk registers, thresholds.</p>',
    '<p>Generative AI Profile, current and target profiles, crosswalks to ISO 42001 and the AI Act.</p>',
    '<p>Sector profiles, measurement science, standards bodies.</p>')}
{grow('Learn the four functions.', 'Run them for one system.', 'Run them for a whole organisation.')}
{deep('why Govern sits in the middle', '<p>In NIST’s picture, Govern surrounds the other three. Without leadership support, clear risk tolerance and people allowed to raise concerns, mapping, measuring and managing become paperwork. Many failed AI programs had good tests but nobody with the authority to act on bad results.</p>')}
''', kw=['beginner', 'expert', 'Govern culture'])

K.lesson('recap', 'Chapter summary', f'''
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
