# Detection 2.2: careers in identity and zero trust. Certifications checked in October to December 2026 against issuer
# pages and an identity certification guide (checked 24 Oct 2026): IDPro CIDPRO (vendor neutral, about 150 questions in
# about three hours, US$750), Microsoft SC-300 Identity and Access Administrator (study guide objectives from 28 October
# 2026, passing score 700, free annual renewal), Okta certifications (US$250 per exam, renew every 24 months), CyberArk
# Defender and Sentry, SailPoint professional certifications, and the Cloud Security Alliance Certificate of Competence in
# Zero Trust (CCZT). ISC2 2024 Cybersecurity Workforce Study: global workforce gap of about 4.8 million.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-careers')
K = Kit()

K.code('plan', r'''
# A 12 week study plan for a first identity job, 6 hours a week
topics = [("Directory, groups, MFA basics", 2), ("SSO with SAML and OIDC", 3),
          ("OAuth flows and tokens", 2), ("Conditional access and devices", 2),
          ("Cloud IAM: AWS, Azure, GCP", 2), ("Lab project and write up", 1)]
week = 1
for name, weeks in topics:
    end = week + weeks - 1
    print(f"weeks {week:2}-{end:2}  {weeks * 6:2} h  {name}")
    week = end + 1
print("total hours:", sum(w for _, w in topics) * 6)
''')

K.lesson('why', 'Why identity is a good career', f'''
{talk('Every app, cloud account and AI agent needs identities, and as you saw in the breach chapter, identity is where most attacks start. That makes identity skills valuable and long lasting. The ISC2 2024 Cybersecurity Workforce Study put the global gap at about 4.8 million people. Identity jobs also suit many starting points: help desk staff already reset passwords, web developers already build login pages, and network engineers already run VPNs. Each of those is a first step on an identity ladder.')}
{scene('the locksmith', '<p>Every building needs locks and keys, and every new building needs more. A good locksmith never runs out of work, and the best ones understand the whole building, not just one door. Identity engineers are the locksmiths of the digital world.</p>')}
{run('plan')}
''', kw=['identity careers', 'IAM jobs', 'zero trust jobs', 'workforce gap', 'ISC2 2024'])

K.lesson('roles', 'The main roles', f'''
{talk('Four roles cover most identity and zero trust jobs. An IAM engineer runs the identity provider, single sign on, MFA and joiner mover leaver processes. A zero trust architect designs how identity, devices, networks and data fit together and plans the roadmap. An identity threat analyst works in the security operations centre and hunts in sign in and audit logs. A CIAM developer builds login, passkeys and consent for customers. The animation shows a typical ladder for each.')}
{viz('ztcareer')}
{table(['Role', 'Day to day', 'Chapters to revisit'], [
    ['IAM engineer', 'SSO, MFA, SCIM, conditional access, access reviews', 'OIDC, SAML, Cloud IAM, Lifecycle'],
    ['PAM engineer', 'Admin accounts, vaults, just in time access', 'Access control, Lifecycle'],
    ['Zero trust architect', 'Policy engine, ZTNA, device trust, roadmap', 'Principles, Policy engine, Roadmap'],
    ['Identity threat analyst', 'Detections, hunting, incident response', 'ITDR, Breach lessons'],
    ['CIAM developer', 'Customer login, passkeys, tokens, consent', 'Passkeys, Authorization code, JWT'],
    ['Workload identity engineer', 'Federation for CI/CD, SPIFFE, agent identity', 'Workload identity, AI agent identity']])}
''', kw=['IAM engineer', 'PAM engineer', 'zero trust architect', 'identity threat analyst', 'CIAM developer', 'workload identity engineer'])

K.lesson('certs', 'Certifications worth knowing', f'''
{talk('Certifications help you get past the first filter and give your study a shape. Pick one vendor neutral and one tied to the platform your target employer uses. IDPro’s CIDPRO is vendor neutral and covers the whole identity field. Microsoft’s SC-300, Identity and Access Administrator, suits Entra ID shops, renews free every year, and its objectives were updated from 28 October 2026. Okta has a ladder from Professional to Technical Architect. The Cloud Security Alliance offers the CCZT for zero trust. CyberArk and SailPoint certify privileged access and governance skills. Broad security certificates such as CISSP and CCSP help later for senior and architect roles.')}
{table(['Certificate', 'Issuer', 'Good for'], [
    ['CIDPRO', 'IDPro', 'Vendor neutral identity foundations, about 150 questions'],
    ['SC-300 Identity and Access Administrator', 'Microsoft', 'Entra ID admins, renews free each year'],
    ['Okta Certified Professional and higher', 'Okta', 'Okta admins and developers, renew every 24 months'],
    ['CCZT', 'Cloud Security Alliance', 'Zero trust concepts and planning'],
    ['CyberArk Defender, Sentry', 'CyberArk', 'Privileged access management'],
    ['SailPoint professional certifications', 'SailPoint', 'Identity governance'],
    ['CISSP, CCSP', 'ISC2', 'Senior and architect roles, broad security']])}
{poly('gap', 'Which skills are still missing for a role?', py=r"""
role = {"IAM engineer": ["sso", "mfa", "oidc", "saml", "scim", "conditional access"]}
have = {"mfa", "sso", "oidc"}

need = role["IAM engineer"]
missing = [s for s in need if s not in have]
print("ready:", round(100 * (len(need) - len(missing)) / len(need)), "percent")
print("learn next:", ", ".join(missing))
""", js=r"""
const role = { "IAM engineer": ["sso", "mfa", "oidc", "saml", "scim", "conditional access"] };
const have = new Set(["mfa", "sso", "oidc"]);

const need = role["IAM engineer"];
const missing = need.filter(s => !have.has(s));
console.log("ready:", Math.round(100 * (need.length - missing.length) / need.length), "percent");
console.log("learn next:", missing.join(", "));
""", ts=r"""
const role: Record<string, string[]> = { "IAM engineer": ["sso", "mfa", "oidc", "saml", "scim", "conditional access"] };
const have = new Set<string>(["mfa", "sso", "oidc"]);

const need: string[] = role["IAM engineer"];
const missing: string[] = need.filter(s => !have.has(s));
console.log("ready:", Math.round(100 * (need.length - missing.length) / need.length), "percent");
console.log("learn next:", missing.join(", "));
""")}
{note('Prices and exam details change. Check the issuer’s own page before you book.', 'warn')}
''', kw=['certifications', 'CIDPRO', 'IDPro', 'SC-300', 'Okta certification', 'CCZT', 'CyberArk', 'SailPoint', 'CISSP', 'CCSP'])

K.lesson('portfolio', 'Building proof: labs and a portfolio', f'''
{talk('Employers trust what they can see. Build a small home lab with a free developer tenant of an identity provider, connect two apps with single sign on, add passkeys and conditional access, and write up what you did with screenshots. Build a tiny OIDC login with PKCE in the language you know. Write one detection for MFA fatigue in a free SIEM. Each write up becomes a story for interviews, which is often worth more than another certificate. The interview questions page for this subject is a good last step before applying.')}
{controls([
    ['Home lab tenant', 'Free developer tenants for SSO, MFA and policies', 'Your own test accounts only'],
    ['A small login app', 'OIDC with PKCE, passkeys, token checks', 'Your GitHub profile'],
    ['One detection', 'MFA fatigue or impossible travel rule with test data', 'Free SIEM or notebook'],
    ['Write ups', 'What, why, how, what you learned', 'Blog or portfolio page'],
    ['Community', 'IDPro, OpenID Foundation working groups, local meetups', 'Online and in person']])}
{ladder(
    '<p>The locksmith who knows the whole building.</p>',
    '<p>Roles and first steps.</p>',
    '<p>Certificates matched to a target employer, a lab portfolio.</p>',
    '<p>Architect level: roadmaps, standards work, mentoring.</p>')}
{see('zero-trust', 'zt-lab', 'The practice lab', 'Where to start building your lab.')}
''', kw=['portfolio', 'home lab', 'developer tenant', 'write ups', 'interview preparation', 'community'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: every app, cloud and agent needs identity. ISC2 2024: workforce gap about 4.8 million.',
    '<b>Roles</b>: IAM, PAM, zero trust architect, identity threat analyst, CIAM developer, workload identity.',
    '<b>Certificates</b>: CIDPRO, SC-300, Okta, CCZT, CyberArk, SailPoint, later CISSP or CCSP.',
    '<b>Proof</b>: a lab, a login app, one detection, clear write ups.'],
    'Next: the cheatsheet and interview questions for this subject.')}
{grow('Explain the locksmith.', 'Pick a role and a certificate.', 'Plan a two year path to architect.')}
{files('Two tasks: a study plan and a skills gap check.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why is identity a lasting career?', ['It is a fad', 'Every app, cloud and agent needs identities, and most attacks start there', 'It is easy', 'Few jobs'], 1, 'Everywhere.', 'Locksmiths of the digital world.')
K.quiz('e', 'Which role runs SSO, MFA and joiner mover leaver?', ['CIAM developer', 'IAM engineer', 'Network admin', 'Designer'], 1, 'IAM engineer.', 'The most common start.')
K.quiz('e', 'A help desk worker who resets passwords is', ['Far from identity', 'Already on the first rung of an IAM ladder', 'Not technical', 'A developer'], 1, 'First rung.', 'Build from there.')
K.quiz('m', 'CIDPRO is', ['Vendor specific', 'A vendor neutral identity certificate from IDPro', 'A Microsoft exam', 'A firewall cert'], 1, 'IDPro.', 'Whole field.')
K.quiz('m', 'SC-300 suits', ['Okta shops', 'Microsoft Entra ID admins', 'Linux kernel work', 'Designers'], 1, 'Entra ID.', 'Free annual renewal.')
K.quiz('m', 'CCZT comes from', ['ISC2', 'Cloud Security Alliance', 'Okta', 'NIST'], 1, 'CSA.', 'Zero trust concepts.')
K.quiz('m', 'An identity threat analyst mainly', ['Designs logos', 'Writes detections and hunts in sign in and audit logs', 'Builds hardware', 'Sells licences'], 1, 'SOC.', 'ITDR chapter.')
K.quiz('h', 'The ISC2 2024 study put the global workforce gap at about', ['48,000', '4.8 million', '480 million', 'zero'], 1, '4.8 million.', 'Demand is high.')
K.quiz('h', 'What often impresses more than another certificate?', ['A long CV', 'A lab write up showing what you built and learned', 'A photo', 'Buzzwords'], 1, 'Proof.', 'Stories for interviews.')
K.quiz('h', 'A good certificate pair is', ['Two of the same', 'One vendor neutral plus one for your target employer’s platform', 'None', 'Only CISSP on day one'], 1, 'Pair.', 'Shape your study.')
K.quiz('x', 'Interview: why do you want to work in identity?', ['Money only', 'Most breaches start with identity, the field touches every system and now AI agents, and I have built a lab with SSO, passkeys and a detection to show it', 'No reason', 'It is easy'], 1, 'Motivation plus proof.', 'Point to your lab.')

K.calc('e', '12 weeks at 6 hours a week. Total hours?', '72', 'Multiply.', ['12 &times; 6.', 'Hours.', eq('72')], check=72)
K.calc('e', 'You have 3 of 6 skills for a role. Percent ready?', '50', 'Divide.', ['3 / 6.', 'Percent.', eq('50')], check=50)
K.calc('m', 'An exam has about 150 questions in 180 minutes. Minutes per question?', '1.2', 'Divide.', ['180 / 150.', 'Minutes.', eq('1.2')], check=1.2)
K.calc('m', 'Two Okta exams at 250 dollars each. Total?', '500', 'Multiply.', ['2 &times; 250.', 'Dollars.', eq('500')], check=500)
K.calc('h', 'A ladder has 4 rungs of about 2 years each. Years from start to senior?', '8', 'Multiply.', ['4 &times; 2.', 'Years.', eq('8')], check=8)
K.calc('h', 'A score of 700 out of 1000 is needed. What percent?', '70', 'Divide.', ['700 / 1000.', 'Percent.', eq('70')], check=70)

K.assign('weeks', 'e', 'A study plan',
         '<p>Write <code>plan(topics, hours_per_week)</code>. topics is a list of (name, weeks). Return the total hours.</p>',
         '''
def plan(topics, hours_per_week):
    # your code here
    pass
''', [('plan([("a", 2), ("b", 3)], 6)', 30), ('plan([], 6)', 0), ('plan([("x", 1)], 10)', 10)],
         '''
def plan(topics, hours_per_week):
    return sum(weeks for _, weeks in topics) * hours_per_week
''', 'Sum, then multiply.', '<p>Steady weekly hours beat cramming.</p>')
K.assign('skillgap', 'm', 'A skills gap',
         '<p>Write <code>gap(need, have)</code>. need is a list, have a list. Return a tuple (percent ready rounded to a whole number, list of missing skills in need order).</p>',
         '''
def gap(need, have):
    # your code here
    pass
''', [('gap(["a", "b", "c", "d"], ["a"])', (25, ['b', 'c', 'd'])), ('gap(["a"], ["a", "z"])', (100, [])), ('gap(["a", "b", "c"], [])', (0, ['a', 'b', 'c']))],
         '''
def gap(need, have):
    missing = [s for s in need if s not in have]
    return round(100 * (len(need) - len(missing)) / len(need)), missing
''', 'Filter, then count.', '<p>Extra skills you have do not count towards this role.</p>')

K.must('Why', 'Identity is in every system and most breaches start there. ISC2 2024: workforce gap about 4.8 million.')
K.must('Roles', 'IAM engineer, PAM engineer, zero trust architect, identity threat analyst, CIAM developer, workload identity engineer.')
K.must('Certificates', 'CIDPRO (IDPro), SC-300 (Microsoft), Okta ladder, CCZT (CSA), CyberArk, SailPoint, later CISSP or CCSP.')
K.must('Proof', 'Home lab tenant, a small OIDC login app, one detection, clear write ups.')
K.must('Path', 'Start from help desk, web dev, network or SOC, climb about four rungs, specialise later.')

T = K.topic(
    slug='zt-careers', topic='zt-careers', step=(2, 'What comes next', 'zt-d2', 'Digital wallets and careers in identity.', 'Detection and careers'),
    title='Careers in identity and zero trust: roles, certificates and proof', short='Careers', badge='2.2', minutes=30,
    lead='Why identity is a lasting career, the main roles and their ladders, certificates worth knowing (CIDPRO, SC-300, Okta, CCZT and more), and building a lab portfolio that shows what you can do.',
    desc='identity careers, IAM engineer, PAM, zero trust architect, identity threat analyst, CIAM developer, CIDPRO, SC-300, Okta certification, CCZT, CyberArk, SailPoint, CISSP, portfolio, home lab',
    summary='Roles, certificates and a lab portfolio.',
    keywords=['careers', 'certifications', 'roles', 'portfolio', 'IAM'],
    recap='<p>Start where you are, pick one ladder, and show what you built.</p>',
    added='2026-12-12')
