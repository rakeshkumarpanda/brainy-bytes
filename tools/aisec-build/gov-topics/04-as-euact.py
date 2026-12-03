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
{talk('The EU AI Act is the world’s first broad law on artificial intelligence. It was published as Regulation (EU) 2024/1689 on 12 July 2024 and entered into force on 1 August 2024. Its duties switch on in stages. Like the GDPR, it reaches beyond Europe: it applies to anyone who places an AI system on the EU market or whose system’s output is used in the EU, so an Indian or American company selling into Europe must follow it. It takes a risk based approach. The more harm an AI use could do to health, safety or fundamental rights, the stricter the rules.')}
{wwh('The EU AI Act is an EU regulation that sorts AI uses by risk, bans a few, sets strict duties for high risk systems, adds transparency rules, and regulates general purpose AI models.',
     'Fines reach 35 million euros or 7 percent of worldwide turnover, and many global companies apply it everywhere because the EU is a large market.',
     'Find your role (provider, deployer, importer, distributor), sort each system into a tier, then meet that tier’s duties by its date.')}
{risk('A company that does not know which of its systems are high risk, or which role it plays, can miss duties that carry large fines, or be forced to pull a product from the EU market.')}
''', kw=['EU AI Act', 'Regulation 2024/1689', 'risk based approach', 'extraterritorial', 'provider', 'deployer'])

K.lesson('tiers', 'The four risk tiers', f'''
{talk('Prohibited practices (Article 5) are banned outright since 2 February 2025. They include social scoring, manipulation that causes significant harm, exploiting the vulnerabilities of children or other groups, untargeted scraping of faces to build face recognition databases, emotion recognition at work and in schools, biometric categorisation to infer things like religion or sexual orientation, predicting crime from profiling alone, and real time remote face recognition in public by police except in narrow cases. The 2026 Digital Omnibus adds a ban on AI that generates child sexual abuse material or non consensual intimate images of real people, from 2 December 2026. High risk systems are those in regulated products listed in Annex I, such as medical devices, and those used in areas listed in Annex III, such as hiring, education, credit scoring, essential public services, law enforcement, migration and justice. Limited risk systems have transparency duties under Article 50, such as telling people they are talking to a chatbot and marking AI generated content. Everything else is minimal risk with no new duties.')}
{viz('aseuact')}
{run('classify')}
''', kw=['prohibited practices', 'Article 5', 'high risk', 'Annex I', 'Annex III', 'Article 50', 'limited risk', 'minimal risk', 'social scoring'])

K.lesson('high', 'Duties for high risk systems', f'''
{talk('Providers of high risk systems carry the heaviest load. They need a risk management system across the life cycle (Article 9), data governance with checks for bias (Article 10), technical documentation (Article 11 and Annex IV), automatic logs (Article 12), clear instructions for deployers (Article 13), design for human oversight (Article 14), and appropriate accuracy, robustness and cybersecurity (Article 15), including protection against data poisoning, adversarial examples and model flaws. They also need a quality management system (Article 17), a conformity assessment and CE marking, registration in the EU database, post market monitoring (Article 72), and reporting of serious incidents (Article 73). Deployers must use the system as instructed, assign trained human overseers, keep logs, and inform affected workers (Article 26). Public bodies, and private ones providing public services or doing credit scoring or life and health insurance pricing, must carry out a fundamental rights impact assessment first (Article 27).')}
{table(['Article', 'Duty', 'Where this subject covers it'], [
    ['9', 'Risk management system', 'NIST AI RMF, impact assessments'],
    ['10', 'Data governance, bias checks', 'Fairness and bias, data poisoning'],
    ['11 and Annex IV', 'Technical documentation', 'Transparency and documentation'],
    ['12', 'Record keeping and logs', 'Monitoring and incident response'],
    ['13', 'Transparency to deployers', 'Model cards'],
    ['14', 'Human oversight', 'Human oversight'],
    ['15', 'Accuracy, robustness, cybersecurity', 'LLM and ML security sections'],
    ['72 and 73', 'Post market monitoring, serious incidents', 'Monitoring and incident response']])}
''', kw=['Article 9', 'Article 10', 'Article 15', 'conformity assessment', 'CE marking', 'EU database', 'Article 26', 'Article 27', 'FRIA', 'post market monitoring', 'serious incident'])

K.lesson('gpai', 'General purpose AI models', f'''
{talk('Large models that can do many tasks, such as the models behind chat assistants, are “general purpose AI models”. Since 2 August 2025 their providers must keep technical documentation, give information to companies that build on them, have a copyright policy, and publish a summary of training content (Article 53). Models trained with more than 10 to the power 25 floating point operations are presumed to carry systemic risk (Article 51). Their providers must also evaluate the model including adversarial testing, assess and reduce systemic risks, report serious incidents, and ensure strong cybersecurity (Article 55). The General Purpose AI Code of Practice, published on 10 July 2025 with chapters on transparency, copyright, and safety and security, is a voluntary way to show compliance. The EU AI Office in the European Commission supervises these models.')}
{run('gpai')}
{fx('Training compute rule of thumb', 'FLOPs &asymp; 6 &times; parameters &times; training tokens', 'Above 10<sup>25</sup> FLOPs, a general purpose model is presumed to have systemic risk under Article 51.')}
''', kw=['general purpose AI', 'GPAI', 'Article 53', 'Article 55', 'systemic risk', '10^25 FLOPs', 'Code of Practice', 'AI Office'])

K.lesson('dates', 'Dates, fines and the 2026 changes', f'''
{talk('The Act applies in stages. In 2026 the EU passed the Digital Omnibus on AI, Regulation (EU) 2026/1744, in force from 27 July 2026, which moved some dates and eased some duties. Annex III high risk duties now apply from 2 December 2027 and Annex I product duties from 2 August 2028. The AI literacy duty in Article 4 was softened to taking measures to support literacy. Small and mid sized companies get simpler documentation. A new Article 4a lets providers process sensitive personal data when strictly needed to detect and fix bias. Fines under Article 99 go up to 35 million euros or 7 percent of worldwide turnover for prohibited practices, 15 million or 3 percent for most other breaches, and 7.5 million or 1 percent for giving wrong information to authorities, whichever is higher, or lower for small firms.')}
{law([
    ['1 August 2024', 'Act enters into force'],
    ['2 February 2025', 'Prohibitions and AI literacy apply'],
    ['2 August 2025', 'General purpose AI model duties, governance and penalties apply'],
    ['2 August 2026', 'Article 50 transparency duties apply (2 December 2026 for generative systems already on the market)'],
    ['2 December 2026', 'New ban on AI generating child abuse material or non consensual intimate images'],
    ['2 December 2027', 'Annex III high risk duties apply (moved by the 2026 Omnibus)'],
    ['2 August 2028', 'Annex I product high risk duties apply (moved by the 2026 Omnibus)']])}
{run('fine')}
{note('This chapter is a learning summary, not legal advice. Always check the current official text and guidance from the AI Office before making compliance decisions.', 'warn')}
''', kw=['timeline', 'Digital Omnibus', 'Regulation 2026/1744', 'Article 99 fines', 'SME relief', 'Article 4a', 'application dates'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the Act sorts AI by risk and bans some uses. A student can place a use case in a tier and list high risk duties. A professional runs an AI Act program: inventory, roles, gap analysis, documentation and conformity assessment. An expert advises on borderline cases, general purpose AI duties and the interplay with the GDPR and product laws.')}
{ladder(
    '<p>The EU sorts AI by how risky it is. Some uses are banned.</p>',
    '<p>Four tiers, Annex III areas, Articles 9 to 15, key dates.</p>',
    '<p>Roles, FRIA, conformity assessment, GPAI duties, the 2026 Omnibus changes.</p>',
    '<p>Borderline classification, harmonised standards, AI Office guidance and enforcement.</p>')}
{grow('Know the tiers.', 'Classify and comply.', 'Advise on hard cases.')}
{deep('provider or deployer', '<p>Your duties depend on your role. A bank that buys a credit scoring model is a deployer. If it changes the model substantially, or puts its own name on it, it can become a provider with the full provider duties. Mapping roles for every system is one of the first steps of any AI Act program.</p>')}
''', kw=['beginner', 'expert', 'roles', 'substantial modification'])

K.lesson('recap', 'Chapter summary', f'''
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
