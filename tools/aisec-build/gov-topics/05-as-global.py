# Governance, risk and law 2.2: AI laws around the world. Checked against the US executive order of 11 December 2025 on
# state AI laws, America's AI Action Plan (July 2025), the revocation of Executive Order 14110 (20 January 2025),
# California SB 53 (Transparency in Frontier Artificial Intelligence Act, from 1 January 2026), Colorado SB 26-189
# (duties from 1 January 2027), the Texas Responsible AI Governance Act (1 January 2026), New York City Local Law 144,
# the US TAKE IT DOWN Act (May 2025); India's IT Amendment Rules 2026, the Digital Personal Data Protection Act 2023 and
# MeitY's India AI Governance Guidelines (November 2025); China's Interim Measures for Generative AI Services (15 August
# 2023), deep synthesis provisions (January 2023), labelling measures (1 September 2025) and PIPL Article 24; the UK AI
# regulation white paper (March 2023), AI Opportunities Action Plan (13 January 2025) and the renaming of the AI Security
# Institute (February 2025); Korea's AI Basic Act (in force 22 January 2026); Japan's AI Promotion Act (2025); the end of
# Canada's AIDA bill (January 2025); the Council of Europe Framework Convention on AI (opened for signature 5 September
# 2024); the OECD AI Principles (2019, updated 2024); and the UNESCO Recommendation on the Ethics of AI (2021).
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-global')
K = Kit()

K.code('matrix', r'''
# A launch check: which rules does a generative image tool meet in each market?
rules = {
    "EU":    ["machine readable marking", "deepfake disclosure"],
    "India": ["visible label", "metadata identifier", "3 hour takedown"],
    "China": ["visible label", "hidden metadata label"],
    "US":    ["48 hour intimate image removal"],
}
built = {"visible label", "machine readable marking", "metadata identifier", "hidden metadata label"}

for market, needs in rules.items():
    missing = [n for n in needs if n not in built]
    print(market.ljust(6), "ready" if not missing else "missing: " + ", ".join(missing))
''')

K.code('days', r'''
# How many days until each deadline? Plan compliance work backwards from these.
from datetime import date

today = date(2026, 12, 3)
deadlines = {
    "EU ban on nudifier apps": date(2026, 12, 2),
    "Colorado AI duties": date(2027, 1, 1),
    "EU Annex III high risk": date(2027, 12, 2),
    "EU Annex I products": date(2028, 8, 2),
}
for name, d in sorted(deadlines.items(), key=lambda kv: kv[1]):
    left = (d - today).days
    print(name.ljust(26), d, "already applies" if left < 0 else f"{left} days left")
''')

K.code('common', r'''
# Find the duties that most markets share, so one control can serve many laws
duties = {
    "EU": {"risk assessment", "transparency", "human oversight", "incident reporting", "documentation"},
    "Korea": {"risk assessment", "transparency", "human oversight", "documentation"},
    "Colorado": {"risk assessment", "transparency", "impact assessment"},
    "China": {"transparency", "security assessment", "registration"},
}
count = {}
for d in duties.values():
    for item in d:
        count[item] = count.get(item, 0) + 1
for item, n in sorted(count.items(), key=lambda kv: -kv[1]):
    print(n, item)
''')

K.lesson('what', 'Why AI law differs around the world', f'''
{talk('There is no single world AI law. Countries choose different styles. The EU wrote one broad law. The United States has no general federal AI law and relies on existing laws, executive actions and a growing number of state laws. China regulates specific technologies, such as recommendation algorithms, deepfakes and generative AI, with registration and security checks. The UK and Japan prefer guidance and existing regulators. India relies on its IT Rules and data protection law, with new rules for synthetic content in 2026. A company that offers AI in many countries must meet all of them, so it helps to know the main ones and find what they share.')}
{wwh('AI law today is a patchwork: broad laws, sector rules, content rules and voluntary guidance that differ by country.',
     'Products cross borders instantly, so one tool can fall under many laws at once, and the rules change fast.',
     'Track the main jurisdictions, map their duties to shared controls such as risk assessment, transparency and oversight, and keep a dated list of deadlines.')}
{risk('Teams that only look at one country get surprised: a feature that is fine at home can be banned in the EU, need a label in India and China, or need an audit in New York.')}
''', kw=['global AI regulation', 'patchwork', 'comprehensive law', 'sector approach', 'compliance mapping'])

K.lesson('us', 'United States', f'''
{talk('On 20 January 2025 the new US administration revoked the 2023 executive order on AI safety, and in July 2025 it published America’s AI Action Plan, which focuses on innovation, infrastructure and international leadership. On 11 December 2025 an executive order set out to challenge state AI laws seen as burdensome, including through a Justice Department task force. States keep passing laws. California’s SB 53, from 1 January 2026, requires large developers of frontier models trained above 10 to the power 26 operations to publish safety frameworks and report critical safety incidents, with penalties up to 1 million dollars per violation. Colorado replaced its 2024 AI Act with SB 26-189, with duties from 1 January 2027. Texas’s Responsible AI Governance Act took effect on 1 January 2026. New York City requires bias audits of hiring tools, and the federal TAKE IT DOWN Act (May 2025) targets intimate deepfakes. Existing laws on discrimination, consumer protection and credit still apply to AI.')}
{law([
    ['20 January 2025', 'Executive Order 14110 on AI revoked'],
    ['May 2025', 'TAKE IT DOWN Act signed'],
    ['July 2025', 'America’s AI Action Plan'],
    ['11 December 2025', 'Executive order on challenging state AI laws'],
    ['1 January 2026', 'California SB 53 and Texas TRAIGA take effect'],
    ['1 January 2027', 'Colorado SB 26-189 duties apply']])}
''', kw=['United States', 'AI Action Plan', 'California SB 53', 'Colorado SB 26-189', 'TRAIGA', 'state AI laws', 'executive order'])

K.lesson('asia', 'India, China, Korea and Japan', f'''
{talk('India has no single AI law. Its IT Rules were amended in February 2026, in force from 20 February, to require labels and metadata identifiers on synthetically generated content and fast takedowns. The Digital Personal Data Protection Act 2023 governs personal data used by AI. In November 2025 the Ministry of Electronics and IT released the India AI Governance Guidelines, a principles based, mostly voluntary framework. China was early with binding rules: provisions on deep synthesis from January 2023, interim measures for generative AI services from 15 August 2023 that require security assessments and registration for public services, and labelling measures from 1 September 2025. Its personal information law (PIPL, 2021) lets people refuse decisions made only by automated means in some cases. South Korea’s AI Basic Act took effect on 22 January 2026, with duties for high impact AI and labelling of generative AI output. Japan passed an AI Promotion Act in 2025 that relies on cooperation and guidance rather than penalties.')}
{viz('asglobal')}
{run('matrix')}
''', kw=['India AI governance guidelines', 'IT Rules 2026', 'DPDP Act', 'China generative AI measures', 'deep synthesis', 'PIPL', 'Korea AI Basic Act', 'Japan AI Promotion Act'])

K.lesson('others', 'UK, Canada and international agreements', f'''
{talk('The UK chose a sector based approach in its March 2023 white paper: existing regulators apply five principles in their own areas. In January 2025 it published the AI Opportunities Action Plan, and in February 2025 its AI Safety Institute was renamed the AI Security Institute, which tests advanced models. Canada’s proposed Artificial Intelligence and Data Act died when Parliament was prorogued in January 2025. Internationally, the OECD AI Principles (2019, updated 2024) and the UNESCO Recommendation on the Ethics of AI (2021) set shared values. The Council of Europe’s Framework Convention on AI, opened for signature on 5 September 2024, is the first binding international treaty on AI and human rights. The G7 Hiroshima Process produced a code of conduct for advanced AI developers in 2023.')}
{run('common')}
{run('days')}
''', kw=['UK sector approach', 'AI Security Institute', 'Canada AIDA', 'OECD AI Principles', 'UNESCO', 'Council of Europe convention', 'G7 Hiroshima'])

K.lesson('work', 'Working across many laws', f'''
{talk('Most AI laws ask for a similar core: know your systems, assess risks and impacts, be transparent, keep humans in control of important decisions, secure the system, and report serious incidents. Build those controls once, to the strictest common level, and then add local extras such as China’s registration or India’s takedown timings. Keep a register of laws by country with dates and owners, and review it every quarter, because this area changes fast. Standards such as ISO/IEC 42001 and the NIST AI RMF give a neutral backbone that maps to many laws.')}
{controls([
    ['Law register', 'Lists laws, dates and owners by country', 'Legal and compliance'],
    ['Common control set', 'One control meets many laws', 'AI governance team'],
    ['Local add ons', 'Labels, registrations, takedown timings', 'Product and trust teams'],
    ['Quarterly horizon scan', 'Catches new laws and changed dates', 'Legal'],
    ['Market launch checklist', 'Blocks launch until local duties are met', 'Release process']])}
{note('Laws and dates change often, and some, like the US state laws, face legal challenges. Treat this chapter as a map, and check the official sources before acting.', 'warn')}
''', kw=['common controls', 'law register', 'horizon scanning', 'launch checklist'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that different countries regulate AI differently. A student can name the main laws in the EU, US, India and China. A professional maps duties to controls and runs launch checks across markets. An expert advises governments and companies and tracks fast moving changes.')}
{ladder(
    '<p>Each country has its own AI rules.</p>',
    '<p>EU AI Act, US states, India IT Rules, China measures, Korea Basic Act.</p>',
    '<p>Mapping duties to common controls, deadline planning, launch checks.</p>',
    '<p>Treaties, regulatory strategy, cross border enforcement, policy advice.</p>')}
{grow('Know the main laws.', 'Map them to controls.', 'Advise on strategy.')}
{deep('the Brussels effect', '<p>When the EU sets strict rules, global companies often apply them everywhere because running different versions is costly. This happened with the GDPR. Many expect the AI Act to have a similar effect, though the US and China follow their own paths.</p>')}
''', kw=['beginner', 'expert', 'Brussels effect'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Styles</b>: EU broad law, US federal actions plus state laws, China technology specific rules, UK and Japan guidance, India IT Rules and data law.',
    '<b>US</b>: AI Action Plan (July 2025), December 2025 order on state laws, California SB 53 and Texas TRAIGA (January 2026), Colorado (January 2027).',
    '<b>Asia</b>: India IT Rules (February 2026) and AI Governance Guidelines (November 2025), China labels (September 2025), Korea AI Basic Act (22 January 2026).',
    '<b>International</b>: OECD, UNESCO, Council of Europe convention (2024), G7 code (2023).',
    '<b>Practice</b>: common controls to the strictest level, local add ons, a dated law register.'],
    'Governance, risk and law 2.3: impact assessments and the AI risk register.')}
{files('Two tasks: find missing local duties and sort deadlines.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Is there one world AI law?', ['Yes', 'No, each country has its own approach'], 1, 'Patchwork.', 'Map them.')
K.quiz('e', 'Which jurisdiction wrote one broad AI law?', ['The EU', 'Japan', 'Canada', 'None'], 0, 'AI Act.', 'Risk based.')
K.quiz('e', 'India’s 2026 IT rule amendments focus on', ['Chip exports', 'Labelling synthetic content and fast takedowns', 'Taxes', 'Robots'], 1, 'Synthetic content.', 'In force 20 February 2026.')
K.quiz('m', 'California SB 53 applies to', ['All apps', 'Large developers of frontier models', 'Only schools', 'Only banks'], 1, 'Frontier models.', 'From 1 January 2026.')
K.quiz('m', 'China’s generative AI interim measures began on', ['15 August 2023', '1 January 2030', '1 August 2024', '2 February 2025'], 0, 'Mid 2023.', 'Security assessments and registration.')
K.quiz('m', 'South Korea’s AI Basic Act took effect on', ['22 January 2026', '1 January 2020', '1 August 2024', 'Not yet'], 0, 'Early 2026.', 'Duties for high impact AI.')
K.quiz('m', 'The UK approach relies mainly on', ['One new AI law', 'Existing sector regulators applying shared principles', 'No rules', 'A ban on AI'], 1, 'Sector based.', 'White paper, March 2023.')
K.quiz('h', 'The first binding international treaty on AI and human rights is', ['The OECD Principles', 'The Council of Europe Framework Convention', 'The G7 code', 'UNESCO'], 1, 'Council of Europe.', 'Opened for signature 5 September 2024.')
K.quiz('h', 'What happened to Canada’s AIDA?', ['It passed in 2023', 'It died when Parliament was prorogued in January 2025', 'It became the EU AI Act', 'It is in force'], 1, 'Prorogation.', 'No federal AI law yet.')
K.quiz('h', 'The December 2025 US executive order aims to', ['Ban AI', 'Challenge state AI laws seen as burdensome', 'Create an EU style law', 'Tax GPUs'], 1, 'Federal versus state.', 'Justice Department task force.')
K.quiz('x', 'Interview: you launch an AI image tool in the EU, India, China and the US. How do you plan compliance?', ['Follow home rules only', 'Build a common control set to the strictest level (labels, machine readable marks and metadata, abuse blocking, fast takedown, logging), add local extras (China registration and security assessment, India 3 and 2 hour takedowns, EU marking dates, US intimate image removal within 48 hours), keep a dated law register, and gate each market launch on a checklist', 'Launch and wait for fines', 'Only the US'], 1, 'Common core, local add ons.', 'Review quarterly.')

K.calc('e', 'Your tool must meet 3 duties in the EU, 3 in India, 2 in China and 1 in the US. Total duties?', '9', 'Add.', ['3 + 3 + 2 + 1.', '= 9.', eq('9')], check=9)
K.calc('e', 'Of those 9, 6 are met by shared controls. How many need local work?', '3', 'Subtract.', ['9 − 6.', '= 3.', eq('3')], check=3)
K.calc('m', 'Days from 3 December 2026 to 1 January 2027?', '29', 'Count.', ['28 days left in December.', '+ 1.', eq('29 days')], check=29)
K.calc('m', 'California SB 53 penalties are up to 1 million dollars per violation. For 3 violations, the maximum in millions?', '3', 'Multiply.', ['3 &times; 1.', '= 3.', eq('3 million dollars')], check=3)
K.calc('h', 'SB 53 targets training above 10<sup>26</sup> operations. The EU systemic risk line is 10<sup>25</sup>. How many times larger is the California line?', '10', 'Divide powers.', ['10<sup>26</sup> / 10<sup>25</sup>.', '= 10<sup>1</sup>.', eq('10 times')], check=10)
K.calc('h', 'A team reviews a law register of 40 entries every quarter. How many entry reviews per year?', '160', 'Multiply.', ['40 &times; 4.', '= 160.', eq('160')], check=160)

K.assign('miss', 'e', 'Missing local duties',
         '<p>Write <code>missing_duties(rules, built)</code>. rules maps a market to a list of duties, built is a set. Return a dict of market to the list of duties not in built, keeping only markets with something missing.</p>',
         '''
def missing_duties(rules, built):
    # your code here
    pass
''', [('missing_duties({"EU": ["a", "b"], "IN": ["a"]}, {"a"})', {'EU': ['b']}), ('missing_duties({}, set())', {}), ('missing_duties({"CN": ["x"]}, set())', {'CN': ['x']})],
         '''
def missing_duties(rules, built):
    out = {}
    for market, needs in rules.items():
        miss = [n for n in needs if n not in built]
        if miss:
            out[market] = miss
    return out
''', 'Loop over markets and keep the gaps.', '<p>Use it as a launch gate.</p>')
K.assign('next', 'm', 'Next deadlines',
         '<p>Write <code>upcoming(deadlines, today, n)</code>. deadlines maps names to ISO date strings like "2027-12-02", today is an ISO string. Return the names of the next n deadlines on or after today, earliest first.</p>',
         '''
def upcoming(deadlines, today, n):
    # your code here
    pass
''', [('upcoming({"a": "2027-01-01", "b": "2026-01-01", "c": "2028-08-02"}, "2026-12-03", 1)', ['a']), ('upcoming({"a": "2027-01-01", "c": "2028-08-02"}, "2026-12-03", 5)', ['a', 'c']), ('upcoming({}, "2026-12-03", 2)', [])],
         '''
def upcoming(deadlines, today, n):
    future = sorted((d, name) for name, d in deadlines.items() if d >= today)
    return [name for d, name in future[:n]]
''', 'ISO date strings sort correctly as text.', '<p>Plan work backwards from each date.</p>')

K.must('Styles', 'EU broad law, US federal actions plus state laws, China technology specific rules, UK and Japan guidance led, India IT Rules plus DPDP Act.')
K.must('US', 'EO 14110 revoked (20 January 2025), AI Action Plan (July 2025), state law order (11 December 2025), California SB 53 and Texas TRAIGA (1 January 2026), Colorado SB 26-189 (1 January 2027).')
K.must('Asia', 'India IT Rules (20 February 2026) and AI Governance Guidelines (November 2025), China GenAI measures (15 August 2023) and labels (1 September 2025), Korea AI Basic Act (22 January 2026), Japan AI Promotion Act (2025).')
K.must('International', 'OECD Principles (2019, 2024), UNESCO (2021), Council of Europe convention (5 September 2024), G7 Hiroshima code (2023). Canada AIDA died January 2025.')
K.must('Practice', 'Common controls at the strictest level, local add ons, dated law register, quarterly reviews, market launch gates.')

T = K.topic(
    slug='as-global', topic='as-global', step=(2, 'Laws and assessments', 'as-g2', 'The EU AI Act, AI laws around the world, and the impact assessments that tie them together.', 'Governance, risk and law'),
    title='AI laws around the world: US, India, China, UK, Korea and more', short='Global AI laws', badge='2.2', minutes=45,
    lead='How the US, India, China, the UK, Korea, Japan and international bodies regulate AI, how their approaches differ, and how to meet many laws with one common set of controls.',
    desc='global AI regulation, US AI Action Plan, California SB 53, Colorado AI Act, Texas TRAIGA, India IT Rules 2026, India AI Governance Guidelines, DPDP Act, China generative AI measures, labelling, Korea AI Basic Act, Japan AI Promotion Act, UK AI approach, Council of Europe AI convention, OECD AI Principles',
    summary='Map AI laws across the US, India, China, the UK and Korea to one common control set.',
    keywords=['AI laws', 'India', 'China', 'US states'],
    recap='<p>Every country writes its own AI rules. Build the shared core once, add what each market needs, and keep a dated list of what changes next.</p>',
    added='2026-12-03')
