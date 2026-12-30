# Governance, risk and law 2.1: the EU AI Act. Checked against Regulation (EU) 2024/1689 (published 12 July 2024, in force
# 1 August 2024): Article 3 definitions, Article 4, Article 5 prohibited practices, Article 6 with Annexes I and III
# (high risk), Articles 9 to 15 and 17 (provider requirements), Articles 26 and 27 (deployers and fundamental rights
# impact assessment), Article 50 (transparency), Articles 51 to 55 (general purpose AI, 10^25 FLOP presumption of
# systemic risk), Articles 72 and 73 (post market monitoring and serious incidents), Article 99 (penalties) and Article
# 113 (dates); the General Purpose AI Code of Practice (10 July 2025); and Regulation (EU) 2026/1744, the Digital
# Omnibus on AI (in force 27 July 2026), as summarised by White and Case and DLA Piper.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-euact')
K = Kit()

K.code('classify', r'''
# A first pass triage of AI use cases into EU AI Act risk tiers (a learning aid, not legal advice)
BANNED = {"social scoring by public bodies", "emotion recognition at work", "nudifier app"}
ANNEX_III = {"cv screening", "credit scoring", "exam proctoring", "border control"}
TRANSPARENCY = {"customer chatbot", "image generator", "voice clone tool"}

def tier(use):
    if use in BANNED:
        return "prohibited"
    if use in ANNEX_III:
        return "high risk"
    if use in TRANSPARENCY:
        return "transparency duties"
    return "minimal risk"

for use in ["cv screening", "customer chatbot", "spam filter", "emotion recognition at work"]:
    print(use, "->", tier(use))
''')

K.code('fine', r'''
# Article 99 penalties: the higher of a fixed amount or a share of worldwide yearly turnover (lower of the two for SMEs)
LEVELS = {"prohibited practice": (35_000_000, 0.07), "other obligations": (15_000_000, 0.03), "wrong information": (7_500_000, 0.01)}

def max_fine(kind, turnover, sme=False):
    fixed, share = LEVELS[kind]
    pick = min if sme else max
    return pick(fixed, share * turnover)

print("big firm, prohibited:", max_fine("prohibited practice", 2_000_000_000))
print("small firm, other:   ", max_fine("other obligations", 20_000_000, sme=True))
''')

K.code('gpai', r'''
# General purpose AI: models trained with more than 10^25 floating point operations are presumed to have systemic risk
def training_flops(params, tokens):
    return 6 * params * tokens          # a common rule of thumb for transformer training compute

for name, params, tokens in [("small", 7e9, 2e12), ("large", 4e11, 1.5e13)]:
    flops = training_flops(params, tokens)
    print(name, f"{flops:.1e}", "systemic risk presumed" if flops > 1e25 else "standard GPAI duties")
''')

K.lesson('what', 'What the EU AI Act is', f'''
<h3>The rules for the lift</h3>
<p>You step into a lift and press 7. You do not think about the cable. Somebody has thought about it for you: there is a law, there is a test, and there is a little sign with a date. For a paper aeroplane there is no such test. That would be ridiculous, since nobody can come to harm.</p>
<p>This is exactly how the AI Act of the European Union thinks. The more harm something can do, the stricter the rules. For the paper aeroplane there are none.</p>
<p>It was published on 12 July 2024, has the number 2024/1689, and has been in force since 1 August 2024. It is the first law in the world that regulates AI broadly. &ldquo;In force&rdquo; does not mean that everything applied at once. The duties begin step by step, and in 2026 some of the dates were moved.</p>
{wwh('The EU AI Act is an EU regulation that sorts AI uses by risk, bans a few, sets strict duties for high risk systems, adds transparency rules, and regulates general purpose AI models.',
     'Fines reach 35 million euros or 7 percent of worldwide turnover, and many global companies apply it everywhere because the EU is a large market.',
     'Find your role (provider, deployer, importer, distributor), sort each system into a tier, then meet that tier’s duties by its date.')}
<h3>It can concern you in Mumbai too</h3>
<p>The law asks where the effect is and not where the company is. If you sell an AI in Europe, it applies to you. If your system is in Bangalore and its result is used in Berlin, it can apply to you as well. A small company in India that ranks applicants for a German customer is in the middle of it. You know this principle from the GDPR.</p>
<h3>Which part are you playing</h3>
<p>Before you look for duties, find out who you are. The one who builds the system and brings it to market is the provider. The one who uses it at work is the deployer. There are also importers and distributors.</p>
<p>An example. A company in Paris builds software for selecting applicants: provider. A hospital in Vienna uses it: deployer. The provider has to do about ten times as much. But be careful, the parts can change. If the hospital rebuilds the software considerably or sells it under its own name, it becomes a provider itself, with all the duties. Quite a few people become providers without noticing it.</p>
{risk('A company that does not know which of its systems are high risk, or which role it plays, can miss duties that carry large fines, or be forced to pull a product from the EU market.')}
''', kw=['EU AI Act', 'Regulation 2024/1689', 'risk based approach', 'extraterritorial', 'provider', 'deployer'])

K.lesson('tiers', 'The four risk tiers', f'''
<h3>Four shelves</h3>
<p>Imagine a shop for tools with four shelves. On the first there is a sign, &ldquo;not for sale&rdquo;. On the second are chainsaws: you get them only with instructions, protective equipment and a test certificate. On the third are things with a label. On the fourth are screwdrivers, simply take one.</p>
<p>The first shelf is Article 5, the prohibitions. Since February 2025 certain things may not be done with AI in Europe. For example giving citizens points for their behaviour and treating them worse because of it. Tricking people with hidden manipulation so that they harm themselves. Reading the feelings of employees or pupils from their faces, apart from medical and safety reasons. Collecting faces from the internet without a target in order to build a database for recognising people. Since 2 December 2026 there has been one more: AI that makes intimate pictures of real people without their consent, or depictions of child abuse.</p>
<p>The second shelf is called high risk. This is where most of the work is. There are two ways to get there. Either the AI is part of a product that already needs a test, a medical device or a lift. Or it is used in one of the areas on a list, Annex III: applications for jobs, school marks, loans, social benefits, police, migration, courts.</p>
<p>The third shelf has a duty to be open. If somebody is talking to a machine, they have to know it. If a picture was made by a machine, it has to be marked.</p>
<p>The fourth is everything else: the spam filter, the enemy in a computer game, the recommendation for a song. No new duties. According to the estimate of the European Commission the great majority of systems are here. This surprises many people who have only heard of the strict part.</p>
{viz('aseuact')}
<p>The animation asks the questions in the right order, the strictest first, and stops at the first yes. With a tool that ranks applications: banned? No. High risk? Yes, since work is on the list. So the whole package applies, from December 2027. Try the chatbot, which goes one step further and ends up with the duty to be open. And the app for fake intimate pictures, which is stopped at the very first question.</p>
{run('classify')}
<p>The program does the same thing with four examples. Look at the last one: recognising feelings at work is forbidden. The same technology that checks whether a lorry driver is falling asleep can be allowed, because it serves safety. The same camera, the same computing, a different purpose. The law asks what for.</p>
<h3>The exception that you should not count on</h3>
<p>There is a small door: even if something is on the list, it is not high risk if it only does a narrow, preparatory task, for example sorting files by date. But as soon as it assesses people by building a profile of them, the door is closed. Whoever wants to use it has to write down the reasons and register the system. So &ldquo;we just call it a preparatory task&rdquo; is not a plan.</p>
<h3>Three cases that are not so easy</h3>
<p>The clear cases are quickly sorted. In practice people argue about the others. Here are three of them.</p>
<p>A school uses a program that suggests exercises to pupils. Is this high risk because education is on the list? If it merely suggests the next exercise, probably not. If its result decides who gets into the advanced course, then yes. The same software, and the difference is what the school does with it.</p>
<p>A bank uses AI to discover forged cards. Loans are on the list, but the law expressly makes an exception for detecting financial fraud. So it does not belong to the second shelf for this reason. Other laws still apply.</p>
<p>A company writes job advertisements with a language model. Applications are on the list. But the model does not select anybody, it only writes. As long as this is so, it is hardly high risk. If the same tool decides to whom the advertisement is shown, for example only to men under 40, then this is expressly named in the law.</p>
<p>What do the three have in common? You cannot decide by the name of the product. You need one sentence that says what comes out and what somebody does with it. Write this sentence down for each of your systems, with your reasons. If you are unsure, note that down too and ask somebody who does this for a living.</p>
''', kw=['prohibited practices', 'Article 5', 'high risk', 'Annex I', 'Annex III', 'Article 50', 'limited risk', 'minimal risk', 'social scoring'])

K.lesson('high', 'Duties for high risk systems', f'''
<h3>What a chainsaw needs</h3>
<p>If your system is on the second shelf as a provider, a list is waiting for you. At first it looks frightening. Look at it more closely, and you will find that you have learned almost everything on it in this subject.</p>
{table(['Article', 'Duty', 'Where this subject covers it'], [
    ['9', 'Risk management system', 'NIST AI RMF, impact assessments'],
    ['10', 'Data governance, bias checks', 'Fairness and bias, data poisoning'],
    ['11 and Annex IV', 'Technical documentation', 'Transparency and documentation'],
    ['12', 'Record keeping and logs', 'Monitoring and incident response'],
    ['13', 'Transparency to deployers', 'Model cards'],
    ['14', 'Human oversight', 'Human oversight'],
    ['15', 'Accuracy, robustness, cybersecurity', 'LLM and ML security sections'],
    ['72 and 73', 'Post market monitoring, serious incidents', 'Monitoring and incident response']])}
<p>Let us translate it. Article 9 asks: do you know what can happen, and are you doing something about it, over the entire life? Article 10: are your data suitable, and have you checked them for bias? Article 11: have you written it down? Article 12: does the system record what it did? Article 13: does the user get instructions that they can understand? Article 14: can a person watch and stop it? Article 15: is it accurate, does it withstand mistakes and attacks? Here poisoned data and deceptive inputs are named expressly, so the chapters on them have become law.</p>
<p>Then come the things around it. A quality system in the company. A test before the start, the conformity assessment. The CE mark, which you know from toys. An entry in a public database. And after the start you have to go on watching and report serious incidents to the authority.</p>
<h3>The other side has duties too</h3>
<p>Those who only use the system have less to do, but not nothing. They have to use it according to the instructions. They have to appoint people who are trained and are allowed to intervene. They have to keep the records. If it is about employees, these have to be told. And certain users, above all public bodies and those who decide about loans or life and health insurance, first have to examine what the system means for people&rsquo;s basic rights. This has a chapter of its own.</p>
<h3>An example with costs</h3>
<p>A company of 15 people builds a tool that ranks applications. It asks itself: can we do this? It needs somebody for the documentation, perhaps half a year. It needs tests by group, which it should be doing anyway. It needs logs, which are a matter of a few days. For its area it can carry out the assessment itself, without an external test body. In the end this is perhaps a tenth of the development costs. If it begins on the first day. If it begins when everything is finished, it will have to rebuild half of it.</p>
''', kw=['Article 9', 'Article 10', 'Article 15', 'conformity assessment', 'CE marking', 'EU database', 'Article 26', 'Article 27', 'FRIA', 'post market monitoring', 'serious incident'])

K.lesson('gpai', 'General purpose AI models', f'''
<h3>The motor that fits everywhere</h3>
<p>The four shelves sort by purpose. But what is the purpose of a large language model? It writes poems, checks contracts and does homework. It is a motor that somebody will build into something, and nobody knows into what. This is why there is a chapter of its own for them. They are called general purpose AI models.</p>
<p>Since 2 August 2025 their providers have had to do four things. Keep technical documentation. Give those who build something with it the information they need. Have a policy on copyright. And publish a summary of what they trained with.</p>
<p>For the very largest there is more. They have to look for dangers, have the model attacked by testers, report serious incidents and protect it well against theft.</p>
<h3>How large is &ldquo;very large&rdquo;</h3>
{fx('Training compute rule of thumb', 'FLOPs &asymp; 6 &times; parameters &times; training tokens', 'Above 10<sup>25</sup> FLOPs, a general purpose model is presumed to have systemic risk under Article 51.')}
<p>The law needed a line and chose the amount of computing during training: more than 10²⁵ operations. This is a 1 with 25 zeros. The formula estimates it, and we can calculate it.</p>
{run('gpai')}
<p>The small model has 7 billion parameters, meaning adjustable numbers, and learned from 2 trillion pieces of text. 6 × 7,000,000,000 × 2,000,000,000,000 = 8.4 × 10²². This is less than a hundredth of the limit. The large one comes to 3.6 × 10²⁵, that is more than three times the limit. So it is presumed to have systemic risk.</p>
<p>&ldquo;Presumed&rdquo; means that the provider can object and give reasons. And amount of computing is not the same as danger. It is a measure that is easy to check, like the weight of a lorry. A heavy lorry is not automatically dangerous, but on a bridge one would like to know about it.</p>
<h3>What it means if you only use such a model</h3>
<p>If you ask a large model via an interface and build a chatbot with it, you are not the provider of the model. You are the provider of your chatbot. Then the four shelves apply to you, so usually the duty to say that a machine is talking. If you train the model further yourself, you can become responsible for a part of it. The European Commission has given guidelines for this: only a really large change counts, as a rough guide more than a third of the original computing.</p>
''', kw=['general purpose AI', 'GPAI', 'Article 53', 'Article 55', 'systemic risk', '10^25 FLOPs', 'Code of Practice', 'AI Office'])

K.lesson('dates', 'Dates, fines and the 2026 changes', f'''
<h3>Why the calendar is so complicated</h3>
<p>A law that turned everything upside down overnight would be impossible to follow. So the dates were spread out. First the prohibitions, since they needed no preparation. Then the large models. Then openness. And last the high risk systems, since these need technical standards that first have to be written.</p>
<p>These standards took longer than planned. So in 2026 the Union passed a change, the Digital Omnibus on AI, number 2026/1744, in force since 27 July 2026. It moved the high risk duties: to December 2027 for the list in Annex III and to August 2028 for products. In addition some things became easier for smaller companies.</p>
{law([
    ['1 August 2024', 'Act enters into force'],
    ['2 February 2025', 'Prohibitions and AI literacy apply'],
    ['2 August 2025', 'General purpose AI model duties, governance and penalties apply'],
    ['2 August 2026', 'Article 50 transparency duties apply (2 December 2026 for generative systems already on the market)'],
    ['2 December 2026', 'New ban on AI generating child abuse material or non consensual intimate images'],
    ['2 December 2027', 'Annex III high risk duties apply (moved by the 2026 Omnibus)'],
    ['2 August 2028', 'Annex I product high risk duties apply (moved by the 2026 Omnibus)']])}
<p>Read the table from today&rsquo;s point of view. The first five lines are behind us. If you publish something with AI in Europe today, the marking applies to you now. If you are building a high risk system, you still have time, and exactly the right amount if you begin now.</p>
<h3>What it costs</h3>
<p>The fines depend on what you did and on how large you are. For forbidden things up to 35 million euros or 7 per cent of the worldwide turnover, whichever is higher.</p>
{run('fine')}
<p>Let us calculate. A large company with a turnover of 2 billion does something forbidden. 7 per cent of it is 140 million. This is more than 35, so 140 applies. A small company with 20 million turnover violates another duty. 3 per cent is 600,000, and the fixed amount would be 15 million. For small companies the lower of the two applies, so at most 600,000. That is a kindness by the legislator, since 15 million would be the end of it.</p>
<p>These are maximum amounts. The authority looks at how bad it was, whether it was intentional, and whether you helped to clear it up. For most companies something else is worse than the fine anyway: having to take the product off the market.</p>
{note('This chapter is a learning summary, not legal advice. Always check the current official text and guidance from the AI Office before making compliance decisions.', 'warn')}
''', kw=['timeline', 'Digital Omnibus', 'Regulation 2026/1744', 'Article 99 fines', 'SME relief', 'Article 4a', 'application dates'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The EU sorts AI by how risky it is. Some uses are banned.</p>',
    '<p>Four tiers, Annex III areas, Articles 9 to 15, key dates.</p>',
    '<p>Roles, FRIA, conformity assessment, GPAI duties, the 2026 Omnibus changes.</p>',
    '<p>Borderline classification, harmonised standards, AI Office guidance and enforcement.</p>')}
{grow('Know the tiers.', 'Classify and comply.', 'Advise on hard cases.')}
{deep('provider or deployer', '<p>Your duties depend on your role. A bank that buys a credit scoring model is a deployer. If it changes the model substantially, or puts its own name on it, it can become a provider with the full provider duties. Mapping roles for every system is one of the first steps of any AI Act program.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;Europe has banned AI.&rdquo; It has banned a handful of practices, regulated some areas strictly and left most of it alone. Take ten AI programs that you used this week and put them on the four shelves. Probably eight or nine of them will be on the last one.</p>
''', kw=['beginner', 'expert', 'roles', 'substantial modification'])

K.lesson('recap', 'Chapter summary', f'''
<p>Do just this: ten programs, four shelves. For each one say aloud why. Whoever can do that has understood the structure of the law, and everything else can be looked up.</p>
{recap([
    '<b>What</b>: Regulation (EU) 2024/1689, in force 1 August 2024, reaches anyone serving the EU market.',
    '<b>Tiers</b>: prohibited (Article 5), high risk (Annexes I and III), transparency (Article 50), minimal.',
    '<b>High risk</b>: Articles 9 to 15 and 17, conformity, registration, monitoring, incidents. Deployers: Articles 26 and 27.',
    '<b>GPAI</b>: Article 53 duties from 2 August 2025, systemic risk above 10<sup>25</sup> FLOPs, Code of Practice (July 2025).',
    '<b>Dates and fines</b>: Omnibus 2026 moves high risk to December 2027 and August 2028. Fines up to 35 million euros or 7 percent.'],
    'Governance, risk and law 2.2: AI laws around the world.')}
{files('Two tasks: sort use cases into tiers and compute a maximum fine.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'The EU AI Act sorts AI by', ['Price', 'Risk of harm', 'Model size only', 'Country'], 1, 'Risk based.', 'Four tiers.')
K.quiz('e', 'Social scoring by public bodies is', ['Minimal risk', 'Prohibited', 'High risk', 'Encouraged'], 1, 'Banned.', 'Article 5.')
K.quiz('e', 'A customer chatbot must', ['Be banned', 'Tell people they are talking to an AI', 'Get CE marking', 'Nothing'], 1, 'Transparency.', 'Article 50.')
K.quiz('m', 'AI that screens job applicants is', ['Minimal risk', 'High risk under Annex III', 'Prohibited', 'Not AI'], 1, 'Employment area.', 'Strict duties.')
K.quiz('m', 'Prohibitions have applied since', ['1 August 2024', '2 February 2025', '2 August 2026', '2028'], 1, 'Early 2025.', 'Six months after entry into force.')
K.quiz('m', 'Article 15 requires high risk systems to have', ['Low prices', 'Appropriate accuracy, robustness and cybersecurity', 'Open source code', 'A chatbot'], 1, 'Security article.', 'Including defences against poisoning and adversarial examples.')
K.quiz('m', 'Who must do a fundamental rights impact assessment?', ['Everyone', 'Public bodies and some private deployers such as credit scorers', 'Only providers', 'Nobody'], 1, 'Article 27.', 'Before first use.')
K.quiz('h', 'A general purpose model is presumed to have systemic risk above', ['10^15 FLOPs', '10^25 FLOPs', '10^35 FLOPs', '1 million parameters'], 1, 'Article 51.', 'Extra duties under Article 55.')
K.quiz('h', 'After the 2026 Digital Omnibus, Annex III high risk duties apply from', ['2 August 2026', '2 December 2027', '2 August 2030', 'Never'], 1, 'Moved later.', 'Annex I products from 2 August 2028.')
K.quiz('h', 'The maximum fine for a prohibited practice is', ['1 million euros', '35 million euros or 7 percent of worldwide turnover', '10 euros', '1 percent only'], 1, 'Highest tier.', 'Article 99.')
K.quiz('x', 'Interview: an Indian HR tech startup sells a CV ranking tool to European employers. What does the AI Act mean for it?', ['Nothing, it is in India', 'It is a provider of a high risk Annex III system serving the EU, so it needs risk management, data and bias checks, documentation, logs, instructions, oversight design, robustness and security, a quality system, conformity assessment, CE marking, registration and monitoring by 2 December 2027, and it should help customers with their deployer duties', 'Only a privacy policy', 'Ban the product'], 1, 'Extraterritorial, high risk.', 'Plan early.')

K.calc('e', 'A firm has worldwide turnover of 2 billion euros. What is 7 percent of that, in millions?', '140', 'Multiply.', ['2,000 &times; 0.07.', '= 140.', eq('140 million euros')], check=140)
K.calc('e', 'Is 140 million more than the fixed 35 million? Give the higher value in millions.', '140', 'Pick the higher.', ['140 versus 35.', '140 is higher.', eq('140 million')], check=140)
K.calc('m', 'For an SME with turnover 20 million euros, 3 percent is how many millions?', '0.6', 'Multiply.', ['20 &times; 0.03.', '= 0.6.', eq('0.6 million, the lower of 0.6 and 15 for an SME')], check=0.6, tol=0.001)
K.calc('m', 'Months from entry into force (1 August 2024) to prohibitions (2 February 2025), rounded?', '6', 'Count months.', ['August to February.', '6 months.', eq('6')], check=6)
K.calc('h', 'A model has 4 &times; 10<sup>11</sup> parameters and 1.5 &times; 10<sup>13</sup> tokens. Training FLOPs as 6 &times; P &times; T, as a power of ten? Give the coefficient.', '3.6', '6 &times; 4 &times; 1.5 = 36.', ['10<sup>11</sup> &times; 10<sup>13</sup> = 10<sup>24</sup>.', '36 &times; 10<sup>24</sup> = 3.6 &times; 10<sup>25</sup>.', eq('3.6, so above 10<sup>25</sup>')], check=3.6, tol=0.01)
K.calc('h', 'A 7 &times; 10<sup>9</sup> parameter model trained on 2 &times; 10<sup>12</sup> tokens uses 6 &times; P &times; T FLOPs. Give the coefficient of 10<sup>22</sup>.', '8.4', '6 &times; 7 &times; 2 = 84.', ['10<sup>9</sup> &times; 10<sup>12</sup> = 10<sup>21</sup>.', '84 &times; 10<sup>21</sup> = 8.4 &times; 10<sup>22</sup>.', eq('8.4, far below 10<sup>25</sup>')], check=8.4, tol=0.01)

K.assign('tier', 'e', 'Sort use cases into tiers',
         '<p>Write <code>ai_act_tier(use, banned, high, transparent)</code>. The last three are sets. Return "prohibited", "high risk", "transparency" or "minimal", checking in that order.</p>',
         '''
def ai_act_tier(use, banned, high, transparent):
    # your code here
    pass
''', [('ai_act_tier("x", {"x"}, {"x"}, set())', 'prohibited'), ('ai_act_tier("cv", set(), {"cv"}, set())', 'high risk'), ('ai_act_tier("bot", set(), set(), {"bot"})', 'transparency'), ('ai_act_tier("spam", set(), set(), set())', 'minimal')],
         '''
def ai_act_tier(use, banned, high, transparent):
    if use in banned:
        return "prohibited"
    if use in high:
        return "high risk"
    if use in transparent:
        return "transparency"
    return "minimal"
''', 'Check the strictest tier first.', '<p>Real classification needs the legal text, but the order of checks is the same.</p>')
K.assign('fine', 'm', 'Maximum fine',
         '<p>Write <code>max_fine(fixed, share, turnover, sme)</code>. Return the higher of fixed and share times turnover, or the lower if sme is True. Round to the nearest whole number.</p>',
         '''
def max_fine(fixed, share, turnover, sme):
    # your code here
    pass
''', [('max_fine(35000000, 0.07, 2000000000, False)', 140000000), ('max_fine(15000000, 0.03, 20000000, True)', 600000), ('max_fine(7500000, 0.01, 100000000, False)', 7500000)],
         '''
def max_fine(fixed, share, turnover, sme):
    v = share * turnover
    return round(min(fixed, v) if sme else max(fixed, v))
''', 'max or min depending on sme.', '<p>These are maximums. Authorities consider the facts of each case.</p>')

K.must('What', 'Regulation (EU) 2024/1689, published 12 July 2024, in force 1 August 2024, applies to anyone serving the EU market.')
K.must('Tiers', 'Prohibited (Article 5, from 2 February 2025), high risk (Annexes I and III), transparency (Article 50, from 2 August 2026), minimal.')
K.must('High risk duties', 'Articles 9 to 15 and 17, conformity assessment, CE marking, EU database, Articles 72 and 73. Deployers: Article 26, FRIA in Article 27.')
K.must('GPAI', 'Article 53 from 2 August 2025, systemic risk above 10^25 FLOPs (Article 51), Article 55 testing and incidents, Code of Practice (10 July 2025).')
K.must('2026 Omnibus and fines', 'Annex III from 2 December 2027, Annex I from 2 August 2028, new ban from 2 December 2026. Fines up to 35 million euros or 7 percent.')

T = K.topic(
    slug='as-euact', topic='as-euact', step=(2, 'Laws and assessments', 'as-g2', 'The EU AI Act, AI laws around the world, and the impact assessments that tie them together.', 'Governance, risk and law'),
    title='The EU AI Act: risk tiers, duties, dates and fines', short='EU AI Act', badge='2.1', minutes=50,
    lead='The world’s first broad AI law: who it covers, the four risk tiers, the duties for high risk systems and general purpose AI models, the timeline including the 2026 Digital Omnibus changes, and the fines.',
    desc='EU AI Act, Regulation 2024/1689, prohibited practices, Article 5, high risk AI, Annex III, Annex I, Article 15 cybersecurity, Article 50 transparency, general purpose AI, systemic risk, Code of Practice, FRIA, Digital Omnibus 2026, Article 99 fines, AI Office',
    summary='Classify AI systems under the EU AI Act and meet each tier’s duties by its date.',
    keywords=['EU AI Act', 'high risk', 'GPAI', 'Digital Omnibus'],
    recap='<p>Find your role, sort each system by risk, and meet that tier’s duties by its date. Banned uses are off the table everywhere in the EU.</p>',
    added='2026-12-03')
