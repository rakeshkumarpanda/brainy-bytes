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
<h3>Driving on the left</h3>
<p>You are driving from France to England. On the ship everything is still normal. Behind the harbour everybody is suddenly driving on the left. The car is the same, you are the same, and what was right an hour ago is now dangerous.</p>
<p>With AI it is even more complicated, because your product is in all the countries at the same time. An app that makes pictures is online, and on the same evening somebody in Delhi, in Shanghai, in Texas and in Rome is using it. In each of these places something different applies.</p>
{wwh('AI law today is a patchwork: broad laws, sector rules, content rules and voluntary guidance that differ by country.',
     'Products cross borders instantly, so one tool can fall under many laws at once, and the rules change fast.',
     'Track the main jurisdictions, map their duties to shared controls such as risk assessment, transparency and oversight, and keep a dated list of deadlines.')}
<h3>Four ways of making rules</h3>
<p>At first the many laws look like a jumble. But there are only a few basic ideas behind them.</p>
<p>The first is one large law for everything. Europe did it that way, and South Korea in a smaller form. The advantage: you know where to look. The disadvantage: it is slow, and the technology is quicker.</p>
<p>The second is a separate small law for each technology. China works like that: one for recommendations, one for deepfakes, one for chatbots, one for labels. This is quick, and one has to follow many of them.</p>
<p>The third is: we already have laws. Whoever cheats is punished for cheating, no matter whether with a pen or with AI. The United Kingdom relies on this, and in a large part so does the United States. The authorities that already look after banks or medicines are to look after AI there as well.</p>
<p>The fourth is voluntary: principles, guidelines, recommendations. Japan does a lot of this, and so does India with its guidelines of November 2025. This does not mean &ldquo;without any effect&rdquo;. Voluntary rules often become the yardstick in contracts and before the courts.</p>
<p>Most countries mix them. If you hear of a new country, just ask which of the four it is. Then you already know half.</p>
{risk('Teams that only look at one country get surprised: a feature that is fine at home can be banned in the EU, need a label in India and China, or need an audit in New York.')}
''', kw=['global AI regulation', 'patchwork', 'comprehensive law', 'sector approach', 'compliance mapping'])

K.lesson('us', 'United States', f'''
<h3>One country, fifty kitchens</h3>
<p>In the United States there is no general AI law for the entire country. Imagine a large house with fifty kitchens. The landlord says, &ldquo;Please do not make too many rules, we want to cook quickly.&rdquo; And in some of the kitchens they make some all the same.</p>
<p>In January 2025 the new government cancelled the order of its predecessor on the safety of AI. In July 2025 it published a plan that relies on speed and on building data centres. In December 2025 an order followed that was directed against state laws which the government considers to be obstacles. The Department of Justice was to take action against them in court.</p>
<p>An order by the president cannot simply abolish a law of a state, though. Only Congress can do that, with a law of its own, or a court. There were several drafts for this in 2025 and 2026. According to the overviews that we were able to check at the end of December 2026, none of them had become law. So the state laws apply.</p>
<h3>What the states demand</h3>
<p>California concentrates on the very largest models. Whoever trains with more than 10²⁶ operations, ten times the European line, has to publish how they handle severe dangers, and has to report critical incidents. This law, SB 53, has applied since January 2026. New York has passed a similar one, the RAISE Act, whose duties begin on 1 January 2027.</p>
<p>Colorado takes the other path and looks at decisions about people: work, housing, loans. Its first law of 2024 was replaced before it had ever applied, and the new, narrower one is called SB 26-189, with duties from 1 January 2027. Texas has a law that above all forbids intentional harm. And in New York City a tool for selecting applicants has to undergo a bias audit every year.</p>
{law([
    ['20 January 2025', 'Executive Order 14110 on AI revoked'],
    ['May 2025', 'TAKE IT DOWN Act signed'],
    ['July 2025', 'America’s AI Action Plan'],
    ['11 December 2025', 'Executive order on challenging state AI laws'],
    ['1 January 2026', 'California SB 53 and Texas TRAIGA take effect'],
    ['23 December 2026', 'Reported end of the court cases against the Colorado law, without a ruling'],
    ['1 January 2027', 'Colorado SB 26-189 and New York RAISE Act duties apply']])}
<h3>The laws that everybody forgets</h3>
<p>The most important thing is often not in the lists. The ban on discrimination at work dates from 1964 and applies to a program just as to a head of personnel. The law against deceptive advertising applies if you promise &ldquo;100 per cent accurate AI&rdquo;. A bank has to give reasons for a refusal, with or without AI. Whoever only looks for laws that have &ldquo;AI&rdquo; in the title overlooks the ones that are really applied every day.</p>
''', kw=['United States', 'AI Action Plan', 'California SB 53', 'Colorado SB 26-189', 'TRAIGA', 'state AI laws', 'executive order'])

K.lesson('asia', 'India, China, Korea and Japan', f'''
<h3>Four neighbours, four styles</h3>
<p>India relies on what it has. There is the law on the protection of personal data from 2023, whose duties are coming into force step by step, and there are the IT Rules. These were extended in February 2026: artificial content needs a label, and platforms have to react quickly, within three hours after an order. In addition there are guidelines that are voluntary for the most part. The idea is: do not slow things down, but intervene quickly if somebody is harmed.</p>
<p>China was among the first with binding rules. Before you offer a chatbot to the public there, you have to have it examined and register it. Labels have been compulsory since September 2025, visible and hidden. The rules concern not only safety but also which contents are allowed at all. Whoever wants to offer something there usually needs a version of its own.</p>
<p>South Korea has had a broad law since 22 January 2026. It looks somewhat like the European one, with special duties for high impact systems and labels for generated content. For fines there is a period of grace of at least one year.</p>
<p>Japan passed a law in 2025 that has hardly any penalties. The state promotes, advises and can publicly name somebody who causes harm. In a country where a good reputation counts for a great deal, that has more effect than it would seem from outside.</p>
{viz('asglobal')}
<p>The animation sends an image generator on a journey through six countries. In Europe it needs a mark that machines can read. In the United States platforms have to remove intimate forgeries within 48 hours. In India there are labels, and three hours. In China two kinds of label. In the United Kingdom passing on intimate forgeries is a crime. In South Korea there is a label again. Six stops, and one word keeps coming back: label. Then choose the hiring tool, and at every stop you will hear a different word, fairness.</p>
{run('matrix')}
<p>The program does what a compliance team does all day. On one side is what each place demands, on the other what your product can do. The difference is what is still missing. China: ready. India: the quick removal is missing. The United States: the 48 hours. Europe: the notice on deepfakes. From a pile of laws has come a list with three tasks.</p>
''', kw=['India AI governance guidelines', 'IT Rules 2026', 'DPDP Act', 'China generative AI measures', 'deep synthesis', 'PIPL', 'Korea AI Basic Act', 'Japan AI Promotion Act'])

K.lesson('others', 'UK, Canada and international agreements', f'''
<h3>The British way</h3>
<p>The United Kingdom published a plan in March 2023: no new law, no new authority. Five principles, such as safety, fairness and openness, and every existing authority applies them in its field. A large law has been announced several times and postponed several times. It did, however, set up an institute that tests the most powerful models before they appear. It has been called the AI Security Institute since February 2025.</p>
<p>In Canada a comprehensive law failed in January 2025 because parliament was dissolved before the vote. This too belongs to the picture: a draft is not a law. If someone tells you about a new AI law, ask first whether it has been passed, and then from when it applies.</p>
<h3>Promises between countries</h3>
<p>Countries also make agreements with one another. The principles of the OECD date from 2019, and many later laws use their words. Even the definition of &ldquo;AI system&rdquo; in the European law resembles them closely.</p>
<p>And there is one treaty with real binding force: the framework convention of the Council of Europe. It could be signed from September 2024. But signing is only the first step. So that it applies, at least five states have to confirm it at home, and at the end of 2026 this number had not been reached according to the sources we checked. You see how slowly treaties work compared with technology.</p>
<h3>Looking for what they have in common</h3>
{run('common')}
<p>This program is perhaps the most useful in the chapter. It counts how often a duty occurs in the laws. Openness: 4 times. Assessing risks: 3. Human supervision: 2. Documentation: 2. Then come single ones, such as registration. So if you build the first four properly, you have covered most of it for most countries, including probably those that have not even written their law yet.</p>
{run('days')}
<p>And this one counts the days until a deadline. It was run on 3 December 2026, so its numbers belong to that day. If you start it with today&rsquo;s date, others come out. It is a five-line program, and it would have saved some companies a great deal of trouble.</p>
''', kw=['UK sector approach', 'AI Security Institute', 'Canada AIDA', 'OECD AI Principles', 'UNESCO', 'Council of Europe convention', 'G7 Hiroshima'])

K.lesson('work', 'Working across many laws', f'''
<h3>One suitcase for all countries</h3>
<p>Somebody who travels a lot does not pack a different suitcase for each country. They have one with everything that is always needed, and a small bag with adapters for the sockets.</p>
<p>Do it in the same way. The suitcase: a list of all your AI systems, a risk assessment for the important ones, openness towards users, a person who can intervene, security, records, and a way of reporting incidents. You build this once, according to the strictest rule that concerns you. The adapters: registration in China, three hours in India, the yearly bias audit in New York.</p>
{controls([
    ['Law register', 'Lists laws, dates and owners by country', 'Legal and compliance'],
    ['Common control set', 'One control meets many laws', 'AI governance team'],
    ['Local add ons', 'Labels, registrations, takedown timings', 'Product and trust teams'],
    ['Quarterly horizon scan', 'Catches new laws and changed dates', 'Legal'],
    ['Market launch checklist', 'Blocks launch until local duties are met', 'Release process']])}
<p>Let us calculate why this is worth it. Suppose a duty costs 20 days of work if you build it separately, and you are in six countries. That would be 120 days. If you build it once according to the strictest standard, perhaps 30 days, and add 3 for each country, it is 30 + 18 = 48. And if a seventh country comes along, it costs 3 days and not 20.</p>
<h3>A calendar and a name</h3>
<p>Laws on AI change more quickly than any other laws at the moment. While this chapter was being written, dates were moved in Europe, a law in Colorado was replaced, and American banks received new guidance. So you need a small table: country, law, what it demands, from when, who looks after it, when last checked. Once a quarter somebody goes through it. The last column is the most important. A list of laws without a date is dangerous, because it looks as if it were right.</p>
{note('Laws and dates change often, and some, like the US state laws, face legal challenges. Treat this chapter as a map, and check the official sources before acting.', 'warn')}
<h3>If two laws contradict one another</h3>
<p>This does happen. One law demands that you keep records for a long time, another that you delete data soon. Usually there is a way: keep what is needed for the proof, and remove the names from it. If there really is no way, you have to decide, for example by offering a different version in one country or by not offering it there. This decision does not belong to the developers. Write it down, present it to the management, and get advice from someone who knows the law of that country.</p>
<h3>The first hour with a new country</h3>
<p>The boss comes in: &ldquo;We want to go to South Korea in spring.&rdquo; You do not know anything about it. This is what you can do in the first hour.</p>
<p>Ten minutes: look for the official page of the authority there, and not for blogs. Is there a law of its own on AI, and since when? Ten minutes: search for three words, label, register, representative. Do contents have to be marked, does one have to register, do you need a person in the country? Ten minutes: what about personal data, and may they leave the country? Ten minutes: compare with your suitcase. What do we already have, and what is missing? Ten minutes: write down five questions for a lawyer from there. Ten minutes: a short message to the boss with &ldquo;this we have, this is missing, this I do not know yet&rdquo;.</p>
<p>You will not be an expert after this. But the five questions for the lawyer are now the right ones, and an hour with them will cost you a tenth of what it costs if you begin with &ldquo;How does it work in your country?&rdquo;</p>
''', kw=['common controls', 'law register', 'horizon scanning', 'launch checklist'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Each country has its own AI rules.</p>',
    '<p>EU AI Act, US states, India IT Rules, China measures, Korea Basic Act.</p>',
    '<p>Mapping duties to common controls, deadline planning, launch checks.</p>',
    '<p>Treaties, regulatory strategy, cross border enforcement, policy advice.</p>')}
{grow('Know the main laws.', 'Map them to controls.', 'Advise on strategy.')}
{deep('the Brussels effect', '<p>When the EU sets strict rules, global companies often apply them everywhere because running different versions is costly. This happened with the GDPR. Many expect the AI Act to have a similar effect, though the US and China follow their own paths.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;We are a small company in Hyderabad, foreign laws do not concern us.&rdquo; If your app can be used there, they can concern you. Not every authority will knock at your door. But your first large customer from abroad will send a questionnaire, and in it are precisely these laws.</p>
''', kw=['beginner', 'expert', 'Brussels effect'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose an app on your phone and imagine that you had to answer for it. In which three countries is it used most? For each of them, look for one rule that applies to it. After three countries you will notice that you keep writing the same words. These words are your suitcase.</p>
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
