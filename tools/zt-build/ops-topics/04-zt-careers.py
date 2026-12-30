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
<h3>The locksmith in the growing town</h3>
<p>A town is growing. Every new house needs doors, and every door needs a lock. People move in and out, keys are lost, offices are divided up. The locksmith never has nothing to do. And the best locksmith in town does not only know locks. They understand how people live in a house: that the delivery person must get in and the cellar must stay shut.</p>
{scene('the locksmith', '<p>Every building needs locks and keys, and every new building needs more. A good locksmith never runs out of work, and the best ones understand the whole building, not just one door. Identity engineers are the locksmiths of the digital world.</p>')}
<p>You have now worked through 34 chapters, and in each of them it was about people, programs and doors. There are more and more of all three. Each new application needs a login. Each cloud account needs roles. Each AI agent needs an identity. And in the chapter on break-ins you saw that it is here that most attacks begin.</p>
<p>Even so, there are fewer people who understand this than are needed. The organisation ISC2 estimated in 2024 that around 4.8 million skilled workers are missing worldwide in the field of security. Read such figures with care. They say how many people companies would like to have and not how many positions are advertised at the moment. For the first job you will still have to make an effort. But the direction is clear.</p>
<h3>Your starting point is good</h3>
<p>You do not have to begin at zero. Do you work at a help desk? Then you have reset hundreds of passwords and know better than any architect where people get stuck. Do you write websites? Then you have already built a login, and only the depth is missing. Do you look after networks? Then you know what a VPN is, and also why people are cross about it. Do you come from a quite different field, such as administration or teaching? Identity consists to a large extent of explaining, of processes and of patience.</p>
<h3>A plan for twelve weeks</h3>
{run('plan')}
<p>The program divides 72 hours over twelve weeks, six hours per week. That is one evening and a Saturday morning. Look at the order: first directories and groups, then login across several applications, then OAuth, then rules and devices, then the clouds. At the end there is a week for a project of your own, and it is the most important one.</p>
<p>Do not plan ten hours if you have six. A plan that breaks down in the second week helps nobody. And begin the project in week three and not in week twelve. You learn something properly only when it does not work.</p>
''', kw=['identity careers', 'IAM jobs', 'zero trust jobs', 'workforce gap', 'ISC2 2024'])

K.lesson('roles', 'The main roles', f'''
<h3>Six jobs and how a day feels</h3>
<p>Job titles are confusing, because every company calls it something different. Behind them there are six kinds of work.</p>
{table(['Role', 'Day to day', 'Chapters to revisit'], [
    ['IAM engineer', 'SSO, MFA, SCIM, conditional access, access reviews', 'OIDC, SAML, Cloud IAM, Lifecycle'],
    ['PAM engineer', 'Admin accounts, vaults, just in time access', 'Access control, Lifecycle'],
    ['Zero trust architect', 'Policy engine, ZTNA, device trust, roadmap', 'Principles, Policy engine, Roadmap'],
    ['Identity threat analyst', 'Detections, hunting, incident response', 'ITDR, Breach lessons'],
    ['CIAM developer', 'Customer login, passkeys, tokens, consent', 'Passkeys, Authorization code, JWT'],
    ['Workload identity engineer', 'Federation for CI/CD, SPIFFE, agent identity', 'Workload identity, AI agent identity']])}
<p>Tables do not say how something feels. So here is a day from some of them.</p>
<p>The IAM engineer begins the morning with an e-mail: the new program for travel expenses should be connected to the common login. They talk to the manufacturer, exchange two web addresses and a certificate, test, and find that the name of a field is wrong. In the afternoon they find out why 14 people who left last month still have an account somewhere. It is a job for people who like it when things fit together.</p>
<p>The analyst looks at a screen with alarms. Most of them are harmless. At 11:20 one of them is not. For two hours they follow the trail of a session through four systems, then everything is clear, and they write down what happened. This is a job for people who like crime novels and can stay calm.</p>
<p>The architect hardly configures anything. They sit in meetings, draw, write, and explain to a head of department why the payroll needs a different rule from the canteen. A job for people who can explain the same thing to an engineer and to a director. Hardly anyone begins with this. It comes after years in which one has set up and repaired things oneself.</p>
<p>The CIAM developer builds the login page for millions of customers. If it takes half a second longer, people leave. They argue about the text on a button and about the lifetime of a token. A job for developers who like people.</p>
{viz('ztcareer')}
<p>The animation shows a ladder with four rungs for each role, and each rung takes about one to three years. Click through them. The first rung is the most interesting. It is rarely called &ldquo;identity&rdquo;. It is called help desk, junior administrator or web developer. Look for these words when you search for positions, and ask in the interview who looks after the accounts there.</p>
<h3>Moving sideways is allowed</h3>
<p>Nobody has to climb one ladder all their life. Many of the best people have changed: from the help desk to the engineer, from there to the analyst, and from there to the architect. Each change makes you better, because you know how the other side thinks. If you do not know yet what suits you, take the position in which you will see the most different things.</p>
<h3>How a job interview goes</h3>
<p>You will be asked questions of three kinds. Here is one of each, with what the other side wants to hear.</p>
<p>&ldquo;What happens when you click on Sign in with Google?&rdquo; They want to see whether you know the order and can explain it calmly. Begin with one sentence for a layperson, then go through the steps. If you mention the code, PKCE and the checking of the ID token, you are well on your way.</p>
<p>&ldquo;A user says that they cannot log in. What do you do?&rdquo; Here nobody wants a list of solutions. They want to see how you search. Since when? Only this person? Which message? What does the log say? Whoever asks questions first wins.</p>
<p>&ldquo;Tell me about a mistake that you made.&rdquo; This is about whether you take responsibility. The answer has three parts: what happened, how I noticed, what I have done differently since.</p>
<p>And have a question of your own ready. A good one is: &ldquo;What happens here on the last day of an employee?&rdquo; From the face of the person opposite you will learn more about the company than from its website.</p>
''', kw=['IAM engineer', 'PAM engineer', 'zero trust architect', 'identity threat analyst', 'CIAM developer', 'workload identity engineer'])

K.lesson('certs', 'Certifications worth knowing', f'''
<h3>What a certificate can do and what it cannot</h3>
<p>A certificate is like a driving licence. It proves that on one particular day somebody knew the rules. It does not say whether they drive well. But without it nobody lets you try in the first place.</p>
<p>With applications it is like this. In large companies a person or a program first sorts the applications, and there a well-known name on the list helps. After that, in the interview, nobody asks about it any more. Then what counts is whether you can explain how a token is checked.</p>
{table(['Certificate', 'Issuer', 'Good for'], [
    ['CIDPRO', 'IDPro', 'Vendor neutral identity foundations, about 150 questions'],
    ['SC-300 Identity and Access Administrator', 'Microsoft', 'Entra ID admins, renews free each year'],
    ['Okta Certified Professional and higher', 'Okta', 'Okta admins and developers, renew every 24 months'],
    ['CCZT', 'Cloud Security Alliance', 'Zero trust concepts and planning'],
    ['CyberArk Defender, Sentry', 'CyberArk', 'Privileged access management'],
    ['SailPoint professional certifications', 'SailPoint', 'Identity governance'],
    ['CISSP, CCSP', 'ISC2', 'Senior and architect roles, broad security']])}
<h3>How to choose</h3>
<p>Choose at most two for the beginning. One that is independent of any manufacturer, so that you understand the ideas. And one for the product that is used where you want to work. You find out which one that is in ten minutes: read twenty job advertisements in your town, and make a tally list. If it says Entra ID fourteen times and Okta twice, then you have your answer.</p>
<p>If you are still studying or have little money, then go for the learning material and not for the examination. The material for SC-300 is free, and what you learn from it is the same. You can take the examination when a position requires it, and sometimes the employer pays.</p>
{note('Prices and exam details change. Check the issuer’s own page before you book.', 'warn')}
<h3>Look at the gap and not at the mountain</h3>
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
<p>A job advertisement often lists fifteen requirements, and most people close the page after the sixth. The program does something better. It compares what is wanted with what is there. Three out of six: 50 percent. And then it says what comes next: saml, scim, conditional access. Three topics, and each of them has a chapter in this course.</p>
<p>Write such a list for a position that you really want. The requirements in an advertisement describe a dream candidate who usually does not apply. If you fulfil 60 or 70 percent and can show that you are learning the rest, then apply. The worst thing that can happen is an e-mail with a friendly no.</p>
<h3>Learning with half an hour a day</h3>
<p>Most people do not fail an examination because of its difficulty. They fail because they never sit down to it. Here is a method that needs half an hour a day.</p>
<p>Ten minutes: repeat. Take five cards with questions from the last weeks and answer them aloud, without looking. What you did not know goes to the front. Fifteen minutes: something new, one single topic, such as &ldquo;What is in a SAML assertion?&rdquo;. Five minutes: write down in your own words what you have understood, as if you had to explain it to your brother.</p>
<p>The last part is the one that people leave out, and it is the most effective. If you cannot write it down in three sentences, then you have not understood it yet, and you know now and not during the examination.</p>
<p>After eight weeks that makes 28 hours. Take a practice test after four weeks and not only at the end. It will turn out badly, and this is its purpose: it shows you where the next four weeks belong.</p>
''', kw=['certifications', 'CIDPRO', 'IDPro', 'SC-300', 'Okta certification', 'CCZT', 'CyberArk', 'SailPoint', 'CISSP', 'CCSP'])

K.lesson('portfolio', 'Building proof: labs and a portfolio', f'''
<h3>Show it</h3>
<p>Two people apply as a cook. One brings a certificate. The other brings a pot of soup. You can guess who is remembered in the evening.</p>
<p>In our field the soup is a small project that one can look at. It does not have to be large or new. It has to be yours, it has to work, and you have to be able to explain why you built it like this.</p>
{controls([
    ['Home lab tenant', 'Free developer tenants for SSO, MFA and policies', 'Your own test accounts only'],
    ['A small login app', 'OIDC with PKCE, passkeys, token checks', 'Your GitHub profile'],
    ['One detection', 'MFA fatigue or impossible travel rule with test data', 'Free SIEM or notebook'],
    ['Write ups', 'What, why, how, what you learned', 'Blog or portfolio page'],
    ['Community', 'IDPro, OpenID Foundation working groups, local meetups', 'Online and in person']])}
<h3>Three small projects</h3>
<p>The first: a login. Write a small web page in the language that you know, and connect it to your Keycloak from the first part. Code with PKCE, check the ID token, create a session with good cookie settings. That is a weekend. Then write down which five checks your program makes, and what would happen if each one were missing.</p>
<p>The second: a break. In your own lab, switch off one of these checks, and show with your own two accounts what goes wrong as a result. Then switch it on again. Hardly any applicant does this, and it shows that you have understood and not only copied. Only in your own lab, of course.</p>
<p>The third: a guard. Write a small program that reads a log with invented logins and finds impossible journeys or refused push messages. You already have the calculation from the chapter on detection. Say honestly how many false alarms it has.</p>
<h3>Writing it down is half of the project</h3>
<p>For each project write one page. What did I want? What did I do? What did not work, and how did I find out why? What would I do differently today? The third question is the most valuable one. In an interview nobody asks: &ldquo;Tell me about something that went smoothly.&rdquo;</p>
<p>A page of your own on the internet is good, and a simple file in a public repository is enough. Do not publish any real secrets, not even from the lab, and no details from your employer. Somebody who wants to work in security and has a key in their public code has already given an answer.</p>
<h3>Do not do it alone</h3>
<p>Look for people who are doing the same. IDPro is an association for precisely this profession, and there are local meetings in many large cities. The working groups that write the standards are partly open, and you can read along. Ask questions there, even simple ones. Many of those whom you admire once asked them too. And when you understand something, explain it to somebody else. There is no better way of noticing what you have not yet understood.</p>
{ladder(
    '<p>The locksmith who knows the whole building.</p>',
    '<p>Roles and first steps.</p>',
    '<p>Certificates matched to a target employer, a lab portfolio.</p>',
    '<p>Architect level: roadmaps, standards work, mentoring.</p>')}
<p>A wrong belief: &ldquo;I have to know everything first, then I will apply.&rdquo; Nobody knows everything. This field changes so quickly that people with twenty years of experience also look things up every week. What they can do is ask good questions, read carefully and stay calm. You have practised all three in this course.</p>
{see('zero-trust', 'zt-lab', 'The practice lab', 'Where to start building your lab.')}
''', kw=['portfolio', 'home lab', 'developer tenant', 'write ups', 'interview preparation', 'community'])

K.lesson('recap', 'Chapter summary', f'''
<p>Every program, every cloud and every agent needs an identity, so people who understand it are in demand. The first rung is usually called help desk, administrator or web developer, and from there several ladders lead upwards. Take one certificate that is independent and one that suits the employers in your area, and compare what is demanded with what you can do. More important than any certificate is something that you have built yourself and can explain: a login, a deliberate mistake in your own lab, a small detection. Write it down, look for others, and apply before you feel ready.</p>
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
