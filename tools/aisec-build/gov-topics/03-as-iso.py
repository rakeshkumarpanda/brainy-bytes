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
{talk('ISO/IEC 42001, published in December 2023, is the first international standard for an AI management system. A management system is the set of policies, roles, processes and records an organisation uses to run something well and keep improving it. You may know ISO/IEC 27001 for information security or ISO 9001 for quality. ISO/IEC 42001 does the same for AI, and like them it can be certified by an independent auditor. It covers organisations that build AI, use AI or both. Several large technology companies announced 42001 certification from 2024, and many customers now ask suppliers for it.')}
{wwh('ISO/IEC 42001 is a certifiable standard that sets requirements for an organisation’s AI management system: policy, risks, controls, monitoring and improvement.',
     'It shows customers and regulators that AI is governed in a repeatable way, and it fits with ISO 27001 so organisations can combine them.',
     'Define scope and policy, assess AI risks and impacts, choose controls and record them in a Statement of Applicability, run them, audit internally, review as management, improve, then get certified.')}
{risk('Without a management system, good AI practice depends on a few people. When they leave or get busy, checks stop, and nobody notices until something fails.')}
''', kw=['ISO/IEC 42001', 'AI management system', 'AIMS', 'certification', 'December 2023', 'ISO 27001'])

K.lesson('structure', 'How the standard is built', f'''
{talk('ISO/IEC 42001 uses the same high level structure as other ISO management standards. Clauses 4 to 10 set the requirements: understand the context and scope (4), leadership commitment and an AI policy (5), planning with AI risk assessment, risk treatment and AI system impact assessment (6), support such as resources, skills and documents (7), operation, meaning actually doing the planned work (8), performance evaluation through monitoring, internal audit and management review (9), and improvement by fixing nonconformities (10). Annex A lists reference controls, from AI policy and roles to data, impact assessment, the AI system life cycle, information for interested parties, responsible use and third party relationships. Annex B gives guidance on each control.')}
{table(['Clause', 'Name', 'Plain meaning'], [
    ['4', 'Context', 'Who you are, your AI role, who cares, what is in scope'],
    ['5', 'Leadership', 'Top management commits and sets an AI policy'],
    ['6', 'Planning', 'AI risk assessment, risk treatment, impact assessment, objectives'],
    ['7', 'Support', 'People, skills, awareness, documents'],
    ['8', 'Operation', 'Run the plans and controls for real'],
    ['9', 'Performance evaluation', 'Monitor, internal audit, management review'],
    ['10', 'Improvement', 'Fix problems and keep getting better']])}
{run('pdca')}
{run('soa')}
''', kw=['clauses 4 to 10', 'Annex A controls', 'Statement of Applicability', 'PDCA', 'management review', 'internal audit'])

K.lesson('family', 'The rest of the family', f'''
{talk('42001 sits in a family of AI standards from the joint ISO and IEC committee SC 42. ISO/IEC 22989 (2022) defines common terms, and ISO/IEC 23053 (2022) describes how machine learning systems are built. ISO/IEC 23894 (2023) gives guidance on AI risk management, built on the general risk standard ISO 31000. ISO/IEC 42005, published in May 2025, gives guidance on AI system impact assessment, meaning how a system could affect people and society. ISO/IEC 42006, published in July 2025, sets rules for the bodies that audit and certify against 42001, so certificates mean the same thing everywhere. In Europe, CEN and CENELEC committee JTC 21 is writing harmonised standards for the EU AI Act. Following those will give a presumption of conformity with the law.')}
{table(['Standard', 'Year', 'What it covers'], [
    ['ISO/IEC 22989', '2022', 'AI concepts and terms'],
    ['ISO/IEC 23053', '2022', 'Framework for machine learning systems'],
    ['ISO/IEC 23894', '2023', 'AI risk management guidance'],
    ['ISO/IEC 42001', '2023', 'AI management system requirements, certifiable'],
    ['ISO/IEC 42005', '2025', 'AI system impact assessment guidance'],
    ['ISO/IEC 42006', '2025', 'Requirements for 42001 audit and certification bodies']])}
{see('ai-security', 'as-impact', 'Impact assessments and the AI risk register', 'How to run an AI impact assessment in practice.')}
''', kw=['ISO/IEC 22989', 'ISO/IEC 23053', 'ISO/IEC 23894', 'ISO 31000', 'ISO/IEC 42005', 'ISO/IEC 42006', 'SC 42', 'JTC 21', 'harmonised standards'])

K.lesson('cert', 'Getting certified', f'''
{talk('Certification usually starts with a gap analysis against the standard. The organisation then sets its scope and policy, assesses risks and impacts, chooses controls and writes the Statement of Applicability, and runs the system for some months to build records. Before the external audit it must complete at least one internal audit and one management review. The certification body then runs a Stage 1 audit, which checks documents and readiness, and a Stage 2 audit, which checks that the system really works. Major findings must be fixed before a certificate is issued. A certificate normally lasts three years, with surveillance audits in between.')}
{viz('asiso')}
{run('findings')}
{controls([
    ['AI policy', 'Commits leadership and sets direction', 'Clause 5'],
    ['Risk and impact assessments', 'Find and rate AI risks and effects on people', 'Clause 6, Annex A'],
    ['Statement of Applicability', 'Shows which controls apply and why', 'Clause 6'],
    ['Internal audit', 'Checks the system works before outsiders do', 'Clause 9'],
    ['Management review', 'Leaders review results and decide changes', 'Clause 9'],
    ['Corrective action', 'Fixes nonconformities at the root', 'Clause 10']])}
''', kw=['gap analysis', 'Stage 1 audit', 'Stage 2 audit', 'surveillance audit', 'major finding', 'minor finding', 'corrective action'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows ISO/IEC 42001 is a certifiable standard for running AI well. A student knows the clauses and the main controls. A professional implements the system and passes audits. An expert audits others, often holding a lead auditor qualification, and helps write standards.')}
{ladder(
    '<p>A rulebook for running AI responsibly that outsiders can certify.</p>',
    '<p>Clauses 4 to 10, Annex A, Statement of Applicability, PDCA.</p>',
    '<p>Implementing an AIMS alongside ISO 27001, internal audits, Stage 1 and 2.</p>',
    '<p>Lead auditing, 42005 and 42006, harmonised standards for the EU AI Act.</p>')}
{grow('Know the standard.', 'Implement it.', 'Audit and shape it.')}
{deep('42001 and the EU AI Act', '<p>ISO/IEC 42001 is not the same as AI Act compliance. The Act sets product rules for specific AI systems, while 42001 is about the organisation’s management system. They overlap a lot, for example on risk management, documentation and monitoring, so a working 42001 system is a strong base for meeting the Act, but harmonised standards will define the exact technical expectations.</p>')}
''', kw=['beginner', 'expert', 'lead auditor', 'AI Act relationship'])

K.lesson('recap', 'Chapter summary', f'''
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
