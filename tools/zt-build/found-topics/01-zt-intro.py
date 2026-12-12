# Foundations 1.1: what identity and access management is. Checked against NIST SP 800-63-4 (July 2025, terms
# subject, subscriber, claimant, verifier, relying party), NIST SP 800-207 (Aug 2020, subject and resource), the
# Verizon 2026 Data Breach Investigations Report (May 2026: exploitation 31 percent, credential abuse 13 percent,
# social engineering 16 percent, human element 62 percent, third party involvement 48 percent) and the 2025 report
# (credential abuse 22 percent). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk

chapter('zt-intro')
K = Kit()

K.code('aaa', r'''
# The four A's in a tiny office: identify, authenticate, authorise, account (log)
users = {"ana": "sunflower-42", "ben": "blue-river-7"}
rooms = {"ana": {"lobby", "lab"}, "ben": {"lobby"}}
log = []

def enter(name, password, room):
    if name not in users:                       # identification: who do you say you are?
        result = "unknown person"
    elif users[name] != password:               # authentication: prove it
        result = "wrong password"
    elif room not in rooms[name]:               # authorisation: are you allowed in here?
        result = "not allowed"
    else:
        result = "welcome"
    log.append((name, room, result))            # accounting: write down what happened
    return result

print(enter("ana", "sunflower-42", "lab"))
print(enter("ben", "blue-river-7", "lab"))
print(enter("ben", "oops", "lobby"))
print(enter("eve", "guess", "lobby"))
print(len(log), "log lines")
''')

K.lesson('what', 'What identity means for a computer', f'''
{talk('When you walk into school, the guard knows your face. A computer cannot see your face, so it needs other ways to know who you are. An identity is the set of facts that says who someone or something is, such as a name, an email address or an employee number. An account is that identity written into one system. A credential is the thing you use to prove the identity is yours, such as a password, a phone that gets a code, or a passkey. Identity and access management, called IAM, is the work of creating these identities, proving them every time, deciding what each one may do, and removing them when they are no longer needed.')}
{wwh('Identity is who someone or something is. Access management decides what that identity may do.',
     'Almost every attack needs a working identity at some point. Stealing or misusing one login is often easier than breaking any code.',
     'Give every person and machine an identity, prove it with strong credentials, give the least access needed, check again often, and remove access quickly.')}
{scene('a school library card', '<p>Your library card has your name and photo (the identity). The librarian looks at the card and at you (proving it). The card lets you borrow books but not enter the staff room (what you may do). The library keeps a record of every book you borrow (the log). When you leave the school, the card is cancelled. A company login works the same way.</p>')}
{note('Machines have identities too. A web server, a phone app, a backup script and an AI agent all log in to other systems. In big companies, machine identities far outnumber people.', 'tip')}
''', kw=['identity', 'account', 'credential', 'IAM', 'identity and access management', 'machine identity'])

K.lesson('aaa', 'The four steps: identify, authenticate, authorise, account', f'''
{talk('Every time you reach something protected, four steps happen, often in less than a second. Identification is saying who you are, like typing your username. Authentication is proving it, like typing your password or touching your fingerprint. Authorisation is the system deciding what you may do now, like opening your own files but not your manager’s. Accounting, also called auditing, is writing down what happened so that someone can check later. Many people mix up authentication and authorisation. Remember it this way: authentication answers who are you, authorisation answers what may you do.')}
{viz('ztaaa')}
{table(['Step', 'The question', 'Everyday example', 'Computer example'], [
    ['Identification', 'Who do you say you are?', 'You say your name at reception', 'You type ana@school.example'],
    ['Authentication', 'Can you prove it?', 'You show your ID card', 'Password plus a passkey on your phone'],
    ['Authorisation', 'What may you do?', 'Your badge opens floor 2 only', 'You may read the report but not delete it'],
    ['Accounting', 'What did you do?', 'The visitor book', 'A log line with time, user, action and result']])}
{run('aaa')}
{note('Authentication is often shortened to AuthN and authorisation to AuthZ. Writing them this way keeps them apart in your head.', 'exam')}
''', kw=['identification', 'authentication', 'authorisation', 'authorization', 'accounting', 'AAA', 'AuthN', 'AuthZ', 'audit log'])

K.lesson('words', 'The words identity teams use', f'''
{talk('Identity has its own words, and the standards use them carefully. A subject is the person or machine asking for something. A resource is the thing being protected, such as a file, an app or an API. An identity provider, called an IdP, is the service that checks who you are and tells other apps, such as Microsoft Entra ID, Okta, Google or Keycloak. A relying party, also called a service provider, is the app that trusts the identity provider’s answer. A claim is one fact about the subject, such as their email or their role, carried inside a token. A token is a small, signed message that carries claims from one place to another.')}
{table(['Word', 'Plain meaning', 'Example'], [
    ['Subject or principal', 'Who is asking', 'Ana, or the backup script'],
    ['Resource', 'What is protected', 'The payroll API'],
    ['Credential', 'The proof', 'Password, passkey, client certificate'],
    ['Identity provider (IdP)', 'Checks who you are and tells others', 'Entra ID, Okta, Google, Keycloak'],
    ['Relying party (RP)', 'The app that trusts the IdP', 'The school portal that says Sign in with Google'],
    ['Claim', 'One fact about the subject', '"email": "ana@school.example"'],
    ['Token', 'A signed note carrying claims', 'An ID token or an access token'],
    ['Session', 'Remembering you after login', 'A cookie in your browser']])}
{poly('words', 'Claims inside a token are just labelled facts', py=r"""
claims = {"sub": "user-1842", "email": "ana@school.example", "roles": ["student"], "exp": 1767225600}
for name, value in claims.items():
    print(f"{name:6} -> {value}")
print("is a teacher?", "teacher" in claims["roles"])
""", js=r"""
const claims = { sub: "user-1842", email: "ana@school.example", roles: ["student"], exp: 1767225600 };
for (const [name, value] of Object.entries(claims)) {
  const shown = Array.isArray(value) ? "['" + value.join("', '") + "']" : String(value);
  console.log(name.padEnd(6) + " -> " + shown);
}
console.log("is a teacher?", claims.roles.includes("teacher") ? "True" : "False");
""", ts=r"""
type Claims = { sub: string; email: string; roles: string[]; exp: number };
const claims: Claims = { sub: "user-1842", email: "ana@school.example", roles: ["student"], exp: 1767225600 };
for (const [name, value] of Object.entries(claims)) {
  const shown = Array.isArray(value) ? "['" + value.join("', '") + "']" : String(value);
  console.log(name.padEnd(6) + " -> " + shown);
}
console.log("is a teacher?", claims.roles.includes("teacher") ? "True" : "False");
""")}
''', kw=['subject', 'principal', 'resource', 'identity provider', 'IdP', 'relying party', 'service provider', 'claim', 'token', 'session'])

K.lesson('why', 'Why identity is the new front door', f'''
{talk('Years ago, a company kept everything inside one office network, and a firewall at the edge was the main defence. Today people work from home, apps live in the cloud, and partners connect from everywhere. The network edge has almost disappeared, so the login has become the front door. Attackers know this. The Verizon Data Breach Investigations Report studies thousands of real breaches every year. In its 2025 edition, credential abuse, which means logging in with stolen or guessed passwords, was the most common first step, in 22 percent of breaches. In the 2026 edition, published in May 2026 from more than 22,000 confirmed breaches, exploiting unpatched software rose to the top at 31 percent, credential abuse was 13 percent and social engineering 16 percent. A human was involved in 62 percent of breaches, and a third party, such as a supplier, in 48 percent.')}
{risk('A stolen identity lets someone act as a trusted person. They can read mail, move money, copy customer data or switch off defences, and the logs show a normal user doing it. That is why stolen logins are so hard to spot and so valuable.')}
{table(['Report', 'Top first steps into a breach', 'What it means for identity'], [
    ['Verizon DBIR 2025', 'Credential abuse 22 percent, exploited flaws 20 percent', 'Stolen logins were the most common way in'],
    ['Verizon DBIR 2026', 'Exploited flaws 31 percent, social engineering 16 percent, credential abuse 13 percent', 'Patching gaps grew, but people and logins stay in most stories'],
    ['DBIR 2026 third parties', '48 percent of breaches involved a third party', 'Supplier and app logins need the same care as your own']])}
{see('cyber-security', 'cy-authn', 'Authentication basics in the Cybersecurity subject', 'A shorter tour of passwords, MFA and single sign on that this subject builds on.')}
''', kw=['perimeter', 'identity is the new perimeter', 'DBIR', 'credential abuse', 'stolen credentials', 'third party', 'social engineering'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the four steps and keeps their own accounts safe. A student can explain identity providers, tokens and claims. A professional designs login, single sign on and access rules for a company. An expert designs zero trust programmes where every request is checked with identity, device and risk signals, and leads the response when an identity is stolen.')}
{ladder(
    '<p>Identify, authenticate, authorise, account. Strong passwords and a passkey on your own accounts.</p>',
    '<p>IdP, relying party, claims, tokens, sessions, and how single sign on works.</p>',
    '<p>OAuth 2.0 and OpenID Connect, cloud IAM policies, MFA rollout, joiner, mover and leaver processes.</p>',
    '<p>Zero trust architecture, continuous evaluation, workload identity, identity threat detection, standards work.</p>')}
{grow('Explain AuthN against AuthZ.', 'Map the identities of one app.', 'Design identity for a whole company.')}
{deep('the identity lifecycle', '<p>Every identity has a life: it is created (joiner), its access changes when the person changes job (mover), and it is removed when they leave (leaver). Most identity breaches come from a step in this life that was skipped, such as a leaver whose account still works. The Cloud IAM section has a full chapter on identity governance.</p>')}
''', kw=['beginner', 'expert', 'identity lifecycle', 'joiner mover leaver'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Identity</b>: facts that say who someone or something is. Machines have identities too.',
    '<b>Four steps</b>: identify, authenticate (AuthN, who are you), authorise (AuthZ, what may you do), account (log it).',
    '<b>Words</b>: subject, resource, credential, identity provider, relying party, claim, token, session.',
    '<b>Why it matters</b>: the login is the new front door. DBIR 2026: exploitation 31 percent, social engineering 16 percent, credential abuse 13 percent.'],
    'Foundations 1.2: zero trust principles.')}
{files('Two tasks: run the four steps and read claims.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Authentication answers which question?', ['What may you do', 'Who are you, and can you prove it', 'What did you do', 'Where are you'], 1, 'AuthN.', 'Authorisation answers what you may do.')
K.quiz('e', 'Which is a credential?', ['A username', 'A passkey', 'A file name', 'A room number'], 1, 'Proof.', 'A username only identifies, a credential proves.')
K.quiz('e', 'Accounting in IAM means', ['Paying bills', 'Recording what happened so it can be checked', 'Counting users', 'Buying licences'], 1, 'The visitor book.', 'Logs make actions traceable.')
K.quiz('e', 'An identity provider is', ['A web browser', 'A service that checks who you are and tells other apps', 'A firewall', 'A password'], 1, 'Sign in with...', 'Examples: Entra ID, Okta, Google, Keycloak.')
K.quiz('m', 'Your badge opens floor 2 but not floor 5. This is', ['Identification', 'Authentication', 'Authorisation', 'Accounting'], 2, 'What may you do.', 'The badge was already checked, now access is decided.')
K.quiz('m', 'A claim in a token is', ['A complaint', 'One fact about the subject, such as email or role', 'A password', 'An error'], 1, 'Labelled fact.', 'Tokens carry claims from the IdP to apps.')
K.quiz('m', 'Why is identity called the new perimeter?', ['Firewalls are banned', 'People and apps are everywhere, so the login is the main door', 'Passwords are longer', 'Networks are faster'], 1, 'No single office network.', 'Cloud and remote work dissolved the old edge.')
K.quiz('m', 'In the 2026 DBIR, what was the most common first step into a breach?', ['Credential abuse', 'Exploiting unpatched flaws', 'Lost laptops', 'Insider error'], 1, 'It overtook credentials.', 'Exploitation was 31 percent and credential abuse 13 percent.')
K.quiz('h', 'A backup script logs in to a database. It is', ['Not an identity', 'A machine or workload identity that needs its own credential and least access', 'A user', 'A token'], 1, 'Machines log in too.', 'Workload identity gets a full chapter later.')
K.quiz('h', 'Why are stolen logins hard to detect?', ['They are encrypted', 'The attacker looks like a normal trusted user in the logs', 'They are rare', 'Logs are deleted'], 1, 'Normal looking activity.', 'Detection needs behaviour and context signals.')
K.quiz('x', 'Interview: explain the difference between AuthN and AuthZ with an example, and where each is enforced.', ['They are the same', 'AuthN proves who you are, for example a passkey sign in at the IdP. AuthZ decides what you may do, for example the API checks your role or scope on every request. AuthN usually happens once per session at the IdP, AuthZ happens at every resource, ideally on every request', 'AuthZ comes first', 'Only the firewall does AuthZ'], 1, 'Two questions, two places.', 'A clear answer names both and where they live.')

K.calc('e', 'A login goes through identify, authenticate, authorise and account. How many steps is that?', '4', 'Count them.', ['Identify, authenticate.', 'Authorise, account.', eq('4 steps')], check=4)
K.calc('e', 'In the 2026 DBIR, exploitation was 31 percent and credential abuse 13 percent. What is the gap in percentage points?', '18', 'Subtract.', ['31.', 'Minus 13.', eq('18 points')], check=18)
K.calc('m', 'A report studies 22,000 breaches and 13 percent began with credential abuse. About how many is that?', '2860', '13 percent of 22,000.', ['0.13 &times; 22,000.', '= 2,860.', eq('2,860 breaches')], check=2860)
K.calc('m', 'A company has 400 staff and 7 machine identities per person. How many machine identities?', '2800', 'Multiply.', ['400 people.', '&times; 7.', eq('2,800 machine identities')], check=2800)
K.calc('h', 'Credential abuse fell from 22 percent (2025) to 13 percent (2026). By what percent of its old value did the share fall? Give 1 decimal.', '40.9', 'Change over old.', ['Change: 22 - 13 = 9.', '9 / 22 = 0.409.', eq('40.9 percent')], check=round(9 / 22 * 100, 1), tol=0.05)
K.calc('h', 'A log keeps 4 lines per sign in and there are 1,500 sign ins a day. How many lines in 30 days?', '180000', 'Lines per day times days.', ['4 &times; 1,500 = 6,000 a day.', '&times; 30 days.', eq('180,000 lines')], check=180000)

K.assign('decide', 'e', 'Name the step',
         '<p>Write <code>step(question)</code>. Return "identify" if the text contains "who do you say", "authenticate" if it contains "prove", "authorise" if it contains "allowed", "account" if it contains "log". Check in that order on lower case text. Otherwise return "?".</p>',
         '''
def step(question):
    # your code here
    pass
''', [('step("Who do you say you are?")', 'identify'), ('step("Can you PROVE it")', 'authenticate'), ('step("are you allowed in")', 'authorise'), ('step("write it to the log")', 'account'), ('step("hello")', '?')],
         '''
def step(question):
    q = question.lower()
    for word, name in [("who do you say", "identify"), ("prove", "authenticate"), ("allowed", "authorise"), ("log", "account")]:
        if word in q:
            return name
    return "?"
''', 'Lower case first, then check each word in order.', '<p>Naming the step is the first move in any access design review.</p>')
K.assign('gate', 'm', 'Build the four step check',
         '<p>Write <code>enter(users, rooms, name, password, room)</code>. users maps names to passwords and rooms maps names to a set of rooms. Return "unknown person", "wrong password", "not allowed" or "welcome", in the same order as the lesson.</p>',
         '''
def enter(users, rooms, name, password, room):
    # your code here
    pass
''', [('enter({"a": "x"}, {"a": {"lab"}}, "a", "x", "lab")', 'welcome'), ('enter({"a": "x"}, {"a": {"lab"}}, "b", "x", "lab")', 'unknown person'), ('enter({"a": "x"}, {"a": {"lab"}}, "a", "y", "lab")', 'wrong password'), ('enter({"a": "x"}, {"a": {"lab"}}, "a", "x", "hall")', 'not allowed')],
         '''
def enter(users, rooms, name, password, room):
    if name not in users:
        return "unknown person"
    if users[name] != password:
        return "wrong password"
    if room not in rooms.get(name, set()):
        return "not allowed"
    return "welcome"
''', 'Check the name, then the password, then the room.', '<p>Real systems never store plain passwords. The next section shows how they store them safely.</p>')

K.must('Identity', 'Facts that say who someone or something is. An account is that identity in one system. A credential proves it. Machines have identities too.')
K.must('Four steps', 'Identify (who you say you are), authenticate or AuthN (prove it), authorise or AuthZ (what you may do), account (log it).')
K.must('Words', 'Subject, resource, credential, identity provider (IdP), relying party (RP), claim, token, session.')
K.must('Why it matters', 'Cloud and remote work made the login the front door. DBIR 2026 (May 2026): exploitation 31, social engineering 16, credential abuse 13 percent, third party 48 percent. DBIR 2025: credential abuse 22 percent.')
K.must('Lifecycle', 'Joiner, mover, leaver. Skipped lifecycle steps, such as an account left active after someone leaves, cause many breaches.')

T = K.topic(
    slug='zt-intro', topic='zt-intro', step=(1, 'Identity and zero trust', 'zt-f1', 'What identity is, and why zero trust checks every request.', 'Foundations'),
    title='What identity and access management is', short='Identity basics', badge='1.1', minutes=40,
    lead='Identity, accounts and credentials, the four steps of identify, authenticate, authorise and account, the words identity teams use, and why the login became the front door of every company.',
    desc='identity and access management, IAM, identity, credential, authentication, authorisation, AuthN, AuthZ, accounting, identity provider, relying party, claims, tokens, DBIR 2026',
    summary='Identity, credentials, AuthN and AuthZ, and why the login is the new front door.',
    keywords=['IAM', 'authentication', 'authorisation', 'identity provider', 'claims'],
    recap='<p>Identify, authenticate, authorise and account. Remember: AuthN asks who you are, AuthZ asks what you may do.</p>',
    added='2026-12-07')
