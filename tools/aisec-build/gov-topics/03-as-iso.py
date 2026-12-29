# Governance, risk and law 1.3: ISO/IEC 42001 and the AI standards family. Checked against ISO/IEC 42001:2023
# (published December 2023, AI management systems, clauses 4 to 10 and Annex A controls), ISO/IEC 23894:2023 (AI risk
# management guidance, based on ISO 31000), ISO/IEC 22989:2022 (AI concepts and terms), ISO/IEC 23053:2022 (framework
# for ML based AI systems), ISO/IEC 42005:2025 (AI system impact assessment, May 2025), ISO/IEC 42006:2025 (requirements
# for bodies that audit and certify AI management systems, July 2025), ISO/IEC 27001:2022, and CEN-CENELEC JTC 21's
# work on harmonised standards for the EU AI Act.
from cvkit import Kit, fx, frac, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from askit import see, risk, controls, detect, setup, law

chapter('as-iso')
K = Kit()

K.code('soa', r'''
# A Statement of Applicability: for each Annex A style control, is it applied, and if not, why not?
soa = [
    ("AI policy", True, ""),
    ("Roles and responsibilities", True, ""),
    ("Impact assessment of AI systems", True, ""),
    ("Data quality and provenance", True, ""),
    ("Third party and customer relationships", False, "We build no AI for customers"),
    ("Responsible use guidance for users", False, ""),
]
for control, applied, reason in soa:
    if applied:
        print("APPLIED  ", control)
    elif reason:
        print("EXCLUDED ", control, "-", reason)
    else:
        print("PROBLEM  ", control, "- excluded with no reason")
''')

K.code('pdca', r'''
# Plan, Do, Check, Act: the loop that every ISO management system follows
loop = {
    "Plan": "Set AI policy, objectives, risks and controls",
    "Do": "Run the controls: impact assessments, data checks, monitoring",
    "Check": "Internal audit, metrics, management review",
    "Act": "Fix nonconformities and improve",
}
for step, what in loop.items():
    print(step.ljust(6), what)
''')

K.code('findings', r'''
# Audit findings: majors block certification until fixed, minors need a plan
findings = [("No internal audit of the AI management system", "major"),
            ("Two impact assessments missing sign off", "minor"),
            ("Training records incomplete for 3 staff", "minor")]
majors = [f for f, level in findings if level == "major"]
print("major findings:", len(majors))
print("certificate can be issued:", not majors)
''')

K.lesson('what', 'What ISO/IEC 42001 is', f'''
<h3>Grandmother&rsquo;s cake and the bakery</h3>
<p>Your grandmother bakes the best apple cake in the village. She has no recipe. &ldquo;You can feel it.&rdquo; The cake is wonderful as long as she bakes it. If she is ill, there is no cake.</p>
<p>A bakery with twenty branches cannot work like that. It needs recipes, it needs somebody who checks the ovens, it writes down when something went wrong, and does it better the next time. The cake is perhaps not quite as good as your grandmother&rsquo;s. But it is good every day and in every branch, even when somebody is on holiday.</p>
<p>With AI most companies are still at the stage of the grandmother. There is one careful colleague who looks at everything. ISO/IEC 42001 is the way to the bakery. It was published in December 2023 and is the first international standard for how an organisation deals with AI in an orderly manner.</p>
{wwh('ISO/IEC 42001 is a certifiable standard that sets requirements for an organisation’s AI management system: policy, risks, controls, monitoring and improvement.',
     'It shows customers and regulators that AI is governed in a repeatable way, and it fits with ISO 27001 so organisations can combine them.',
     'Define scope and policy, assess AI risks and impacts, choose controls and record them in a Statement of Applicability, run them, audit internally, review as management, improve, then get certified.')}
<h3>It does not certify the model</h3>
<p>This is misunderstood so often that it stands here at the beginning. The certificate does not say: &ldquo;This model is good.&rdquo; It says: &ldquo;This organisation has rules for its AI, it keeps to them, it checks them and improves them.&rdquo;</p>
<p>With the bakery it would be: &ldquo;They have recipes and check their ovens.&rdquo; Whether you like the taste of the cake is another matter. Nevertheless the certificate is valuable. For a customer who cannot look into the bakery it is a good sign.</p>
{risk('Without a management system, good AI practice depends on a few people. When they leave or get busy, checks stop, and nobody notices until something fails.')}
<h3>Do you need it</h3>
<p>A certificate costs money, for a small company tens of thousands, and above all it costs time. It is worth it if your customers ask for it, if you sell to large companies or authorities, or if you want to create order anyway and need a date for it. If nobody asks, you can use the standard as a guide without having yourself certified. The order inside is the same.</p>
''', kw=['ISO/IEC 42001', 'AI management system', 'AIMS', 'certification', 'December 2023', 'ISO 27001'])

K.lesson('structure', 'How the standard is built', f'''
<h3>Four steps in a circle</h3>
<p>Behind the standard, as behind most of its relatives, is a simple circle: plan, do, check, improve. In English, plan, do, check, act.</p>
{run('pdca')}
<p>You know this from everyday life. You want to sleep better. Plan: no telephone after ten o&rsquo;clock. Do: you try it for two weeks. Check: did you really sleep better, and how often did you keep to it? Act: the telephone now lies in the kitchen, because it did not work beside the bed. Then the circle begins again, a little further up.</p>
<p>Most people do the first two and leave out the last two. Then you have rules on paper and no idea whether they work. The strength of the standard is that it insists on the second half.</p>
<h3>Seven chapters</h3>
<p>The requirements are in the clauses 4 to 10. The first three only explain words, so do not be surprised that it begins with 4.</p>
{table(['Clause', 'Name', 'Plain meaning'], [
    ['4', 'Context', 'Who you are, your AI role, who cares, what is in scope'],
    ['5', 'Leadership', 'Top management commits and sets an AI policy'],
    ['6', 'Planning', 'AI risk assessment, risk treatment, impact assessment, objectives'],
    ['7', 'Support', 'People, skills, awareness, documents'],
    ['8', 'Operation', 'Run the plans and controls for real'],
    ['9', 'Performance evaluation', 'Monitor, internal audit, management review'],
    ['10', 'Improvement', 'Fix problems and keep getting better']])}
<p>Whoever knows ISO 27001 for information security will recognise the numbers at once. That is intentional. All of these standards have the same framework. If your company already has one, then a large part is finished: the internal audits, the management review, the way of handling documents. You add the AI instead of building a second house beside it.</p>
<p>One thing is really new compared with the relatives: the impact assessment. Usually a standard asks: what can happen to us? Here one also has to ask: what can happen to others, to the people about whom our AI decides?</p>
<h3>The list of the measures</h3>
<p>At the end of the standard there is an annex with measures, Annex A. A list of what one could do: an AI policy, clear roles, checks on data, information for users, rules for suppliers. You need not take all of them. But for every one that you leave out you have to say why.</p>
<p>This list has a complicated name, Statement of Applicability, or SoA.</p>
{run('soa')}
<p>The program shows one. Four measures are applied. One has been left out, with a reason: &ldquo;We build no AI for customers.&rdquo; That is fine. The last one has been left out without a reason, and the program reports a PROBLEM. An auditor does not find it bad if you leave something out. They find it bad if you did not think about it.</p>
<h3>The internal audit without fear</h3>
<p>The word audit makes most people think of an examination with a red pencil. In fact the internal one is a conversation between colleagues, and with practice you can do it in an afternoon.</p>
<p>You choose one topic, for example &ldquo;Do we check data before we train with them?&rdquo; Then you go to the person who does it and say, &ldquo;Show me the last one.&rdquo; Not &ldquo;Do you do that?&rdquo;, since everybody says yes to this. They show it: a data set from May, the test protocol, the signature. Good. Then you say, &ldquo;And the one before that.&rdquo; There the protocol is missing. &ldquo;We were in a hurry.&rdquo;</p>
<p>Now you write down three sentences. What does the rule say? Every data set is checked. What did I see? One of two had no protocol. What follows? Find out how often this happens and why. You do not write &ldquo;Ravi was careless&rdquo;. Perhaps the form is so long that anybody would leave it out when in a hurry. Then the form is the fault and not Ravi.</p>
<p>A person may not audit their own work, that is the only strict rule. In a small company two departments simply audit each other. And if you find nothing three times in a row, do not be pleased too soon. Ask for older cases, or for those from the week in which half the team was ill.</p>
''', kw=['clauses 4 to 10', 'Annex A controls', 'Statement of Applicability', 'PDCA', 'management review', 'internal audit'])

K.lesson('family', 'The rest of the family', f'''
<h3>Who is who</h3>
<p>A standard seldom comes alone. The numbers sound like telephone numbers, so here is a picture for each one.</p>
<p>22989 is the dictionary. It says what &ldquo;AI system&rdquo; means, so that two companies mean the same thing. 23053 is the drawing of how a learning system is built. 23894 is the guide for thinking about risks. 42001 is the house rules, and the only one of these according to which an organisation gets itself certified. 42005 is the guide for the question &ldquo;whom could this hurt?&rdquo;. And 42006 is the one for the auditors themselves: who may issue certificates, and what do they have to know?</p>
{table(['Standard', 'Year', 'What it covers'], [
    ['ISO/IEC 22989', '2022', 'AI concepts and terms'],
    ['ISO/IEC 23053', '2022', 'Framework for machine learning systems'],
    ['ISO/IEC 23894', '2023', 'AI risk management guidance'],
    ['ISO/IEC 42001', '2023', 'AI management system requirements, certifiable'],
    ['ISO/IEC 42005', '2025', 'AI system impact assessment guidance'],
    ['ISO/IEC 42006', '2025', 'Requirements for 42001 audit and certification bodies']])}
<p>The last one is more important than it sounds. As long as nobody determined who was allowed to audit, a certificate could be worth much or little. Since July 2025 there are rules for it. So if a supplier shows you a certificate, look at who issued it, and whether this body has itself been recognised by a national accreditation body.</p>
<h3>&ldquo;Shall&rdquo;, &ldquo;should&rdquo; and &ldquo;can&rdquo;</h3>
<p>If you read a standard for the first time, pay attention to three little words. &ldquo;Shall&rdquo; means that you have to. Only those sentences are checked in an audit. &ldquo;Should&rdquo; is a recommendation. &ldquo;Can&rdquo; is a possibility. The main part of 42001 is full of &ldquo;shall&rdquo;. The guides consist almost entirely of &ldquo;should&rdquo;. This is why nobody can be certified according to a guide.</p>
<h3>And the law in Europe</h3>
<p>ISO/IEC 42001 is not proof that you comply with the EU AI Act. That surprises many people. Separate European standards are being written for the law. Whoever follows those will be presumed to comply with the law, and the authority would have to prove the opposite. That is worth a great deal. But 42001 gives you the order that you need for it, and much of the proof can be used twice.</p>
{see('ai-security', 'as-impact', 'Impact assessments and the AI risk register', 'How to run an AI impact assessment in practice.')}
''', kw=['ISO/IEC 22989', 'ISO/IEC 23053', 'ISO/IEC 23894', 'ISO 31000', 'ISO/IEC 42005', 'ISO/IEC 42006', 'SC 42', 'JTC 21', 'harmonised standards'])

K.lesson('cert', 'Getting certified', f'''
<h3>The road to it</h3>
<p>How does it take place in practice? You begin with an honest comparison: what does the standard demand, and what do we have? This is called a gap analysis. Then you determine what it is to apply to. This is allowed to be small: &ldquo;our chatbot for customers&rdquo; and not the whole company.</p>
<p>Then you write the policy, assess the risks, choose the measures and fill in the SoA. And now comes the part that people underestimate: you have to live by it for a few months. An auditor wants to see traces. If the policy is dated the 1st of March and the audit is on the 15th, then there is nothing to be seen.</p>
<p>Before the audit you check yourself, that is the internal audit, and the management looks at the results. Only then do the outsiders come, twice. The first time, stage 1, they read the documents: are you ready? The second time, stage 2, they look at reality: are you really doing it? They talk to the employees, and they ask for examples.</p>
{viz('asiso')}
<p>In the animation a company has left out the internal audit. &ldquo;We are so well prepared, we can save ourselves that.&rdquo; Everything runs smoothly up to stage 2. Then the auditor asks for the report, and there is none. Major finding, no certificate, and they come back in a few weeks. Tick the internal audit and play it once more: now it goes through. Then try the third suggestion, no risk assessment and no records. There the attempt fails in several places at once.</p>
{run('findings')}
<p>The program counts the findings according to severity. There are small ones, for instance a missing signature, and large ones, if a whole part is missing. One single large one is enough: &ldquo;certificate can be issued: False&rdquo;. Small ones are normal. An auditor who finds nothing at all makes people suspicious.</p>
<h3>Three years, with visits</h3>
<p>The certificate usually applies for three years. In between the auditors come every year for a shorter visit. This is why there is no &ldquo;finished&rdquo;. If you have only tidied up for the exam, you will notice it at the first visit.</p>
{controls([
    ['AI policy', 'Commits leadership and sets direction', 'Clause 5'],
    ['Risk and impact assessments', 'Find and rate AI risks and effects on people', 'Clause 6, Annex A'],
    ['Statement of Applicability', 'Shows which controls apply and why', 'Clause 6'],
    ['Internal audit', 'Checks the system works before outsiders do', 'Clause 9'],
    ['Management review', 'Leaders review results and decide changes', 'Clause 9'],
    ['Corrective action', 'Fixes nonconformities at the root', 'Clause 10']])}
<h3>The danger of paper</h3>
<p>One can also pass with a mountain of documents that nobody reads. Then the company has a certificate and the same problems as before. You recognise the difference by a simple question to someone in the third row: &ldquo;What would you do if our chatbot told a customer something dangerous?&rdquo; In a good company they know whom to call. In the other one they look for the folder.</p>
<p>So write as little as possible, and write it in such a way that people use it. One page that everybody knows beats fifty that are in order.</p>
<h3>What it costs in time</h3>
<p>Let us calculate it for a company with 40 employees and three AI systems. The comparison with the standard takes a week. Writing the policy and distributing the roles, one week. Assessing risks and effects for three systems, three weeks. Choosing the measures and filling in the SoA, one week. Then four months in which it is lived, with perhaps half a day a week for looking after it. The internal audit three days, the management review one afternoon. Then the two visits from outside, together four or five days. Afterwards repairing small findings, a week.</p>
<p>So it is about half a year from the first day to the certificate, and about ten weeks of real work for one person. Whoever promises you a certificate in three weeks is selling you a folder. And whoever already has ISO 27001 can count on around half.</p>
<p>These are rough numbers for a made up example, and they vary with every company. But they show where the time goes. It is not the writing. It is the living by it.</p>
''', kw=['gap analysis', 'Stage 1 audit', 'Stage 2 audit', 'surveillance audit', 'major finding', 'minor finding', 'corrective action'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A rulebook for running AI responsibly that outsiders can certify.</p>',
    '<p>Clauses 4 to 10, Annex A, Statement of Applicability, PDCA.</p>',
    '<p>Implementing an AIMS alongside ISO 27001, internal audits, Stage 1 and 2.</p>',
    '<p>Lead auditing, 42005 and 42006, harmonised standards for the EU AI Act.</p>')}
{grow('Know the standard.', 'Implement it.', 'Audit and shape it.')}
{deep('42001 and the EU AI Act', '<p>ISO/IEC 42001 is not the same as AI Act compliance. The Act sets product rules for specific AI systems, while 42001 is about the organisation’s management system. They overlap a lot, for example on risk management, documentation and monitoring, so a working 42001 system is a strong base for meeting the Act, but harmonised standards will define the exact technical expectations.</p>')}
<h3>A wrong belief</h3>
<p>&ldquo;First we get the certificate, then we are done with the subject of AI risks.&rdquo; The certificate is a photograph of an orderly kitchen. It says that on this day things were in order and that there are people who look after it. If they stop, the photograph stays on the wall and the kitchen changes.</p>
''', kw=['beginner', 'expert', 'lead auditor', 'AI Act relationship'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose something that you do every week, for example cooking or cleaning the bicycle. Write down one line for each of plan, do, check and act. If the third and the fourth line are difficult for you, you have found the reason why there are standards like this one.</p>
{recap([
    '<b>42001</b> (December 2023): certifiable AI management system for builders and users of AI.',
    '<b>Structure</b>: clauses 4 to 10, PDCA, Annex A controls, Statement of Applicability.',
    '<b>Family</b>: 22989 terms, 23053 ML framework, 23894 risk, 42005 impact (May 2025), 42006 certification bodies (July 2025).',
    '<b>Certify</b>: gap analysis, run the system, internal audit, management review, Stage 1 and 2, three year cycle.',
    '<b>Link</b>: fits ISO 27001, and supports but does not replace EU AI Act compliance.'],
    'Governance, risk and law 2.1: the EU AI Act.')}
{files('Two tasks: check a Statement of Applicability and decide if a certificate can be issued.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'ISO/IEC 42001 is', ['A programming language', 'A certifiable standard for an AI management system', 'An EU law', 'A chip'], 1, 'Management system.', 'Published December 2023.')
K.quiz('e', 'A management system is', ['A computer', 'Policies, roles, processes and records to run something and improve it', 'One person', 'A database'], 1, 'How work is run.', 'Like ISO 27001 for security.')
K.quiz('e', 'PDCA stands for', ['Plan, Do, Check, Act', 'Print, Delete, Copy, Archive', 'Policy, Data, Code, Audit', 'None'], 0, 'The ISO loop.', 'Keep improving.')
K.quiz('m', 'The Statement of Applicability lists', ['Staff salaries', 'Which controls apply, and reasons for exclusions', 'Model weights', 'Prices'], 1, 'Controls and reasons.', 'Exclusions need a reason.')
K.quiz('m', 'Which standard gives AI risk management guidance based on ISO 31000?', ['ISO/IEC 23894', 'ISO 9001', 'ISO/IEC 42006', 'ISO 14001'], 0, 'Risk guidance.', 'Published 2023.')
K.quiz('m', 'ISO/IEC 42005 covers', ['Certification bodies', 'AI system impact assessment', 'Terms', 'Encryption'], 1, 'Impact on people and society.', 'May 2025.')
K.quiz('m', 'Before the certification audit you must complete', ['Nothing', 'At least one internal audit and one management review', 'A product launch', 'A press release'], 1, 'Clause 9 evidence.', 'Auditors check this first.')
K.quiz('h', 'A Stage 2 audit checks', ['Only documents', 'That the management system really works in practice', 'Only finances', 'Only code'], 1, 'Effectiveness.', 'Stage 1 checks readiness.')
K.quiz('h', 'ISO/IEC 42006 sets requirements for', ['AI developers', 'Bodies that audit and certify AI management systems', 'Users', 'Data centres'], 1, 'Auditors of auditors.', 'July 2025.')
K.quiz('h', 'Is a 42001 certificate the same as EU AI Act compliance?', ['Yes, fully', 'No, it is a strong base, but the Act has product specific duties', 'It replaces the Act', 'The Act forbids it'], 1, 'Overlap, not equal.', 'Harmonised standards come from JTC 21.')
K.quiz('x', 'Interview: your company already has ISO 27001. How do you add ISO 42001?', ['Start from zero', 'Extend the existing management system: add AI scope and policy, AI risk and impact assessments, Annex A controls in the Statement of Applicability, AI skills and records, then audit and review together, and certify with an accredited body', 'Buy a certificate', 'Rename 27001'], 1, 'Same structure, so reuse.', 'Integrated management systems save effort.')

K.calc('e', 'The requirement clauses run from 4 to 10. How many clauses is that?', '7', 'Count inclusive.', ['10 − 4 + 1.', '= 7.', eq('7')], check=7)
K.calc('e', 'A certificate lasts 3 years with a surveillance audit in each year after the first. How many surveillance audits?', '2', 'Years 2 and 3.', ['3 − 1.', '= 2.', eq('2')], check=2)
K.calc('m', 'A Statement of Applicability lists 38 controls and 33 are applied. What percent?', '86.8', '33 / 38 &times; 100. Give 1 decimal.', ['33 / 38 = 0.868.', '&times; 100.', eq('86.8 percent')], check=86.8, tol=0.05)
K.calc('m', 'A gap analysis finds 24 gaps. A team closes 4 a month. How many months?', '6', 'Divide.', ['24 / 4.', '= 6.', eq('6 months')], check=6)
K.calc('h', 'Stage 2 finds 1 major and 5 minors. Majors must close within 90 days. If the fix takes 45 days, how many days of margin?', '45', 'Subtract.', ['90 − 45.', '= 45.', eq('45 days')], check=45)
K.calc('h', 'Audit days: 6 for Stage 1 and 2 together, 2 per surveillance audit, 4 to recertify. Total over the first cycle plus recertification?', '14', 'Add.', ['6 + 2 + 2 = 10.', '10 + 4.', eq('14 days')], check=14)

K.assign('soa', 'e', 'Check a Statement of Applicability',
         '<p>Write <code>soa_problems(rows)</code>. rows is a list of (control, applied, reason). Return the list of controls that are not applied and have an empty reason, in the original order.</p>',
         '''
def soa_problems(rows):
    # your code here
    pass
''', [('soa_problems([("A", True, ""), ("B", False, ""), ("C", False, "n/a")])', ['B']), ('soa_problems([])', []), ('soa_problems([("X", False, " ")])', ['X'])],
         '''
def soa_problems(rows):
    return [c for c, applied, reason in rows if not applied and not reason.strip()]
''', 'Excluded with a blank reason is the problem.', '<p>Auditors ask for every exclusion reason.</p>')
K.assign('cert', 'm', 'Can a certificate be issued?',
         '<p>Write <code>can_certify(findings, internal_audit, management_review)</code>. findings is a list of "major" or "minor". Return True only if there are no majors and both other flags are True.</p>',
         '''
def can_certify(findings, internal_audit, management_review):
    # your code here
    pass
''', [('can_certify(["minor", "minor"], True, True)', True), ('can_certify(["major"], True, True)', False), ('can_certify([], True, False)', False)],
         '''
def can_certify(findings, internal_audit, management_review):
    return "major" not in findings and internal_audit and management_review
''', 'Three conditions joined with and.', '<p>Minors still need a corrective action plan.</p>')

K.must('42001', 'Published December 2023. Certifiable AI management system for organisations that build or use AI.')
K.must('Structure', 'Clauses 4 to 10 (context, leadership, planning, support, operation, evaluation, improvement), PDCA, Annex A controls, Statement of Applicability.')
K.must('Family', '22989 terms (2022), 23053 ML framework (2022), 23894 risk (2023), 42005 impact (May 2025), 42006 certification bodies (July 2025).')
K.must('Certify', 'Gap analysis, run the system, internal audit and management review, Stage 1 and Stage 2, three year cycle with surveillance.')
K.must('Links', 'Integrates with ISO 27001. Supports EU AI Act work, while CEN-CENELEC JTC 21 writes harmonised standards.')

T = K.topic(
    slug='as-iso', topic='as-iso', step=(1, 'Frameworks and standards', 'as-g1', 'Model risk management, the NIST AI RMF and the ISO AI standards that organisations build on.', 'Governance, risk and law'),
    title='ISO/IEC 42001 and the AI standards family', short='ISO/IEC 42001', badge='1.3', minutes=40,
    lead='The first certifiable AI management system standard: its clauses and controls, the wider ISO AI family including 23894, 42005 and 42006, and how certification works.',
    desc='ISO/IEC 42001, AI management system, AIMS, Annex A controls, Statement of Applicability, PDCA, ISO/IEC 23894, ISO/IEC 42005, ISO/IEC 42006, ISO/IEC 22989, certification audit, Stage 1, Stage 2, harmonised standards, JTC 21',
    summary='Run AI through a certifiable management system: policy, risk, controls, audits and improvement.',
    keywords=['ISO 42001', 'AI management system', 'certification', 'ISO 23894'],
    recap='<p>Write down how you run AI, do what you wrote, check it yourself, let leaders review it, fix what is wrong, and let an independent auditor confirm it.</p>',
    added='2026-12-03')
