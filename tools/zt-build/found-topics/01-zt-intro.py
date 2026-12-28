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
<h3>The guard who knows your face</h3>
<p>Every morning the guard at the school gate looks up, sees you and nods. The guard has known you for years. Nobody asks for your name, nobody asks for a card, and still something important has happened. The guard recognised you, decided that you belong here, and let you in. A stranger with a big bag would have been stopped.</p>
<p>Now imagine that the guard sits behind a thick wall with only a small slot in it. The guard sees nobody and hears nobody. Every person pushes a slip of paper with a name on it through the slot. How does the guard know whether the slip tells the truth? Anyone can write &ldquo;Ana&rdquo; on a piece of paper.</p>
<p>A computer is this guard. It does not see you. It receives letters and numbers over a wire, and it has to decide from them alone who is sitting at the other end. All the inventions in this subject, from the password to the passkey, are answers to this one difficulty.</p>
<h3>An identity, an account and a credential</h3>
<p>Three words are often mixed up, and it pays to separate them right at the beginning.</p>
<p>An identity is the set of facts that says who somebody is: the name, the e-mail address, the employee number, the department. It exists even if all computers are switched off. You are Ana from class 8B, whether or not anybody has written it down.</p>
<p>An account is this identity entered into one particular system. One person has one identity and perhaps fifty accounts: one in the library, one in the mail program, one in the shop. If Ana leaves the school, her identity does not disappear. But her accounts at the school have to be closed, all of them, and that is harder than it sounds.</p>
<p>A credential is what you use to prove that an account belongs to you. This can be a password in your head, a code from your phone, or a key that is stored in your phone and that you unlock with your finger.</p>
<p>The work of creating identities, proving them, deciding what each may do and removing them again is called identity and access management, or IAM for short. In a small company one person does it on the side. In a large bank several hundred people do nothing else.</p>
{wwh('Identity is who someone or something is. Access management decides what that identity may do.',
     'Almost every attack needs a working identity at some point. Stealing or misusing one login is often easier than breaking any code.',
     'Give every person and machine an identity, prove it with strong credentials, give the least access needed, check again often, and remove access quickly.')}
{scene('a school library card', '<p>Your library card has your name and photo (the identity). The librarian looks at the card and at you (proving it). The card lets you borrow books but not enter the staff room (what you may do). The library keeps a record of every book you borrow (the log). When you leave the school, the card is cancelled. A company login works the same way.</p>')}
<h3>Machines have a name too</h3>
<p>When you hear identity, you think of people. But look behind the scenes of an ordinary online shop. The website fetches the prices from a database. For this it has to log in there. At night a program copies all the data to another place, and for this it has to log in as well. The payment service sends a message, &ldquo;the invoice has been paid&rdquo;, and the shop must be able to check whether this message really comes from the payment service. A program that answers customers by means of artificial intelligence looks into orders, and it needs permission for that too.</p>
{note('Machines have identities too. A web server, a phone app, a backup script and an AI agent all log in to other systems. In big companies, machine identities far outnumber people.', 'tip')}
<p>These machine identities are especially delicate. A person notices when something strange happens to their account. A backup program does not notice anything. A person leaves the company one day, and somebody remembers to close the account. A forgotten program leaves nobody behind who would think of it. In many companies there are therefore passwords of programs that nobody has changed for ten years. You will meet this subject again in the part on cloud identity.</p>
''', kw=['identity', 'account', 'credential', 'IAM', 'identity and access management', 'machine identity'])

K.lesson('aaa', 'The four steps: identify, authenticate, authorise, account', f'''
<h3>At the hotel reception</h3>
<p>You arrive at a hotel in the evening. At reception you say: &ldquo;Good evening, my name is Ana Sharma, I have a reservation.&rdquo; With that you have made a claim. Nothing has been proved yet.</p>
<p>The receptionist asks for your identity card and compares the photograph with your face. Now you have proved the claim.</p>
<p>Then the receptionist looks up what you have booked, and gives you a card. It opens room 214 and the breakfast room. It does not open room 215, and it does not open the office of the manager. Nobody doubts that you are Ana. You are simply not allowed in there.</p>
<p>And the lock on the door notes every time: 21:14, card 214, door opened. If something is missing the next day, somebody can look it up.</p>
<p>These are the four steps that take place with every login in the world. First identification: you say who you are. Then authentication: you prove it. Then authorisation: the system decides what you may do. And finally accounting: it is written down.</p>
<h3>See the four checks one after another</h3>
{viz('ztaaa')}
<p>In the animation Ana types in her name and wants to enter the lab. In step 2 the system only checks whether there is an account called ana. The text says clearly that a name is not a proof. In step 3 the password is compared, and only now does the system believe her. In step 4 it looks at her rights, and the lab is among them. In step 5 a line is written into the log.</p>
<p>Now try the second suggestion. Ben types his correct password and asks for the lab. The system is completely sure that it is Ben. And still the door stays shut, since he may only enter the lobby. This is the most important picture of this chapter. Proving who you are and being allowed to do something are two different things.</p>
<p>With the third suggestion the password has one wrong digit. The process stops at the proof, and the rights are not even looked at. Look at what happens after that: a line is still written into the log. A single failed attempt means nothing, everybody mistypes sometimes. But a hundred failed attempts for a hundred different names within one minute is an attack, and you can only recognise it if the failures were written down too.</p>
{table(['Step', 'The question', 'Everyday example', 'Computer example'], [
    ['Identification', 'Who do you say you are?', 'You say your name at reception', 'You type ana@school.example'],
    ['Authentication', 'Can you prove it?', 'You show your ID card', 'Password plus a passkey on your phone'],
    ['Authorisation', 'What may you do?', 'Your badge opens floor 2 only', 'You may read the report but not delete it'],
    ['Accounting', 'What did you do?', 'The visitor book', 'A log line with time, user, action and result']])}
<h3>The same thing in twenty lines of Python</h3>
{run('aaa')}
<p>Follow the four calls. Ana has the right password and may enter the lab: welcome. Ben has the right password, but the lab is not in his list: not allowed. Ben with the password &ldquo;oops&rdquo; does not get beyond the proof. And Eve has no account at all.</p>
<p>In the last line it says 4 log lines, so every attempt was recorded, whether it succeeded or not.</p>
<p>There is a detail in this program that you should not copy into a real one. It answers &ldquo;unknown person&rdquo; to Eve and &ldquo;wrong password&rdquo; to Ben. This is practical while learning. For an attacker it is a gift, because they can find out which names exist by simply trying them. A real login page therefore says the same in both cases, such as &ldquo;The name or the password is wrong&rdquo;. And the passwords stand readable in the program. How to store them properly is the subject of the chapter on passwords.</p>
<h3>Two words that look alike</h3>
<p>Authentication and authorisation begin with the same letters, and even experienced people mix them up when they are in a hurry. Remember the two questions. Authentication asks: who are you? Authorisation asks: what may you do?</p>
{note('Authentication is often shortened to AuthN and authorisation to AuthZ. Writing them this way keeps them apart in your head.', 'exam')}
<p>Why is the difference so important in practice? Because the two mistakes have different consequences and are repaired in different places. If somebody can log in as Ana although they are not Ana, then the proof is broken, and you need better credentials. If Ana can read the salaries of her colleagues although this is none of her business, the proof worked perfectly. The rights are wrong. A more secure password would not have helped at all.</p>
<p>You will often see this in reports about data leaks: the attacker used a perfectly normal account with far too many rights.</p>
''', kw=['identification', 'authentication', 'authorisation', 'authorization', 'accounting', 'AAA', 'AuthN', 'AuthZ', 'audit log'])

K.lesson('words', 'The words identity teams use', f'''
<h3>A passport and the country that issued it</h3>
<p>You are travelling to another country. At the border the officer does not know you. They do not know your parents and have never seen your birth certificate. They look at your passport and believe what is in it, because they trust the country that issued it.</p>
<p>This is exactly how modern login works, and once you have understood this picture, all the technical terms fall into place.</p>
<p>The country that issues passports is the identity provider, IdP for short. It knows you, checks you once thoroughly and gives you a document. Well-known ones are Microsoft Entra ID, Okta, Google and the free Keycloak, which you will install yourself in the last chapter of this part.</p>
<p>The country that you want to enter is the relying party, also called the service provider. This is any app that says &ldquo;Sign in with Google&rdquo;. It has never seen your password. It relies on what the identity provider says.</p>
<p>The passport is the token: a small message, signed so that nobody can forge it. In the passport there are individual statements: name, date of birth, nationality. In a token such a statement is called a claim. The word is well chosen. It is a claim made by somebody, and you believe it only as far as you trust the one who made it.</p>
<p>And you yourself, the traveller, are the subject. In some systems it says principal. What you want to get to, such as a file or a program, is called the resource.</p>
{table(['Word', 'Plain meaning', 'Example'], [
    ['Subject or principal', 'Who is asking', 'Ana, or the backup script'],
    ['Resource', 'What is protected', 'The payroll API'],
    ['Credential', 'The proof', 'Password, passkey, client certificate'],
    ['Identity provider (IdP)', 'Checks who you are and tells others', 'Entra ID, Okta, Google, Keycloak'],
    ['Relying party (RP)', 'The app that trusts the IdP', 'The school portal that says Sign in with Google'],
    ['Claim', 'One fact about the subject', '"email": "ana@school.example"'],
    ['Token', 'A signed note carrying claims', 'An ID token or an access token'],
    ['Session', 'Remembering you after login', 'A cookie in your browser']])}
<h3>What is in such a passport</h3>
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
<p>In the program there are four claims. <code>sub</code> is the subject, a number that never changes, even if Ana marries and has a different name and a different e-mail address. That is why programs should always recognise people by <code>sub</code> and not by the e-mail address. In companies e-mail addresses are given to somebody new after a while. If you used the address as the key, the new Ana Sharma would find the old one&rsquo;s letters in her mailbox.</p>
<p><code>roles</code> lists what Ana is: a student. The question whether she is a teacher is therefore answered with False. And <code>exp</code> is a moment in time, written as the number of seconds since the beginning of 1970. After this moment the token is no longer valid. 1767225600 is midnight on the first of January 2026. A passport has an expiry date too, and for the same reason: if it is stolen, the damage should end at some point.</p>
<p>You can choose between Python, JavaScript and TypeScript with the tabs. All three print the same.</p>
<h3>Remembering you</h3>
<p>One more word is missing from the story. If you had to show your passport again at every door in the country, that would be unbearable. So at the border you get a stamp or a visitor&rsquo;s badge, and from then on this is enough. For websites it is called a session. After the login your browser receives a small secret text, a cookie, and sends it along with every further click. The website sees the cookie and remembers: this is Ana, she proved herself ten minutes ago.</p>
<p>Keep in mind what follows from this. Whoever steals the cookie does not need a password any more. They have the badge. That is why the chapter on sessions is just as important as the one on passwords.</p>
''', kw=['subject', 'principal', 'resource', 'identity provider', 'IdP', 'relying party', 'service provider', 'claim', 'token', 'session'])

K.lesson('why', 'Why identity is the new front door', f'''
<h3>When there was still a wall</h3>
<p>Thirty years ago a company worked like a castle. All the computers stood in one building, connected by cables that ended at the walls. If you wanted to use the accounting program, you had to sit in the building. A device called a firewall stood at the only exit to the internet and watched who came in. Once you were inside, you were trusted.</p>
<p>Now count how a normal employee works today. The mail is with Microsoft or Google. The customer data are with another provider. The employee is sitting in a train, on a laptop that they also use to watch films. A supplier has access to the ordering system. Where exactly is the wall now? What belongs inside and what outside?</p>
<p>There is no wall any more that would stand between all of this and the rest of the world. What all these accesses still have in common is a single thing: somebody logs in. So the login has become the front door. This is the reason why this subject exists.</p>
<h3>Burglars take the door</h3>
<p>A burglar would rather use a key than break a window. It makes no noise, and the neighbours see a person who unlocks the door and goes in. An attacker with a stolen login is in the same position. No alarm is raised because nothing has been broken. The logs show that Ana from accounting logged in at 9:12. Only it was not Ana.</p>
{risk('A stolen identity lets someone act as a trusted person. They can read mail, move money, copy customer data or switch off defences, and the logs show a normal user doing it. That is why stolen logins are so hard to spot and so valuable.')}
<p>How often does this happen? The company Verizon has collected thousands of real cases every year since 2008 and publishes a report on them. In the edition of 2025 it was the most common beginning of all: in 22 percent of the breaches somebody had logged in with stolen or guessed credentials. In the edition of 2026, with more than 22,000 confirmed cases, something changed. Exploiting software that had not been updated moved to the top with 31 percent. Stolen credentials accounted for 13 percent, and deceiving people for 16.</p>
{table(['Report', 'Top first steps into a breach', 'What it means for identity'], [
    ['Verizon DBIR 2025', 'Credential abuse 22 percent, exploited flaws 20 percent', 'Stolen logins were the most common way in'],
    ['Verizon DBIR 2026', 'Exploited flaws 31 percent, social engineering 16 percent, credential abuse 13 percent', 'Patching gaps grew, but people and logins stay in most stories'],
    ['DBIR 2026 third parties', '48 percent of breaches involved a third party', 'Supplier and app logins need the same care as your own']])}
<p>Read such numbers carefully. One could conclude that identity is becoming less important. But the table only counts the first step. After an attacker has come in through a gap in the software, they want to move on, and for this they nearly always look for logins next. Also look at the last line. In 48 percent of the cases a third party was involved, such as a supplier. You can protect your own door perfectly and still be robbed by means of the key that you gave to the cleaning company.</p>
{see('cyber-security', 'cy-authn', 'Authentication basics in the Cybersecurity subject', 'A shorter tour of passwords, MFA and single sign on that this subject builds on.')}
<h3>The most expensive forgotten account</h3>
<p>Let us imagine a small story, since it shows how everyday such things are. Tom works for a company for two years. During this time he receives eleven accounts: mail, calendar, customer data, the building, the travel booking and so on. Then he moves to a competitor. On his last day he hands in the laptop, and somebody closes his mail account. For nine of the others it is forgotten. The travel booking even has the credit card of the company stored in it.</p>
<p>Tom is an honest person and does nothing. But he used the same password for the travel booking as for a forum about bicycles, and this forum is broken into three months later. Now strangers have his name and his password, and they try both out at a thousand companies automatically. At one of them it works.</p>
<p>Nobody had to be a genius for this. Nobody had to break any encryption. Three small omissions were enough: an account that had not been closed, a password used twice and no second proof. Each of the three gets its own chapter in this subject, and each of them alone would have stopped the story.</p>
''', kw=['perimeter', 'identity is the new perimeter', 'DBIR', 'credential abuse', 'stolen credentials', 'third party', 'social engineering'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>What you will be able to do</h3>
<p>At the moment you know the four steps and the most important words. That is more than it looks like. If you hear about a data leak in the news from now on, ask yourself which of the four steps failed. In most cases you will be able to answer it.</p>
<p>The next goal is to understand how one app can trust another without passing passwords around. That is the part on OAuth and OpenID Connect. After that comes the question of how to manage rights for ten thousand people in a cloud without anybody losing track.</p>
<p>At the end of the path there is a different way of thinking. No longer: &ldquo;Ana logged in this morning, so everything she does today is all right.&rdquo; But: &ldquo;Is this one request, at this moment, from this device, what we would expect of Ana?&rdquo; This is what is called zero trust, and the next chapter begins with it.</p>
{ladder(
    '<p>Identify, authenticate, authorise, account. Strong passwords and a passkey on your own accounts.</p>',
    '<p>IdP, relying party, claims, tokens, sessions, and how single sign on works.</p>',
    '<p>OAuth 2.0 and OpenID Connect, cloud IAM policies, MFA rollout, joiner, mover and leaver processes.</p>',
    '<p>Zero trust architecture, continuous evaluation, workload identity, identity threat detection, standards work.</p>')}
{deep('the identity lifecycle', '<p>Every identity has a life: it is created (joiner), its access changes when the person changes job (mover), and it is removed when they leave (leaver). Most identity breaches come from a step in this life that was skipped, such as a leaver whose account still works. The Cloud IAM section has a full chapter on identity governance.</p>')}
<p>A wrong belief to put aside at the beginning: security with identities is mainly about good passwords. Passwords are only one of many kinds of proof, and one of the weakest. What matters just as much is who gets which rights, how long they last, and whether anybody notices when something is not right.</p>
{grow('Explain AuthN against AuthZ.', 'Map the identities of one app.', 'Design identity for a whole company.')}
''', kw=['beginner', 'expert', 'identity lifecycle', 'joiner mover leaver'])

K.lesson('recap', 'Chapter summary', f'''
<p>An identity consists of facts about a person or a machine, an account is its entry in a system, and a credential is the proof. Every access goes through four steps: say who you are, prove it, find out what you may do, and write it down. An identity provider issues tokens with claims, and apps rely on them like a border officer relies on a passport. Because work no longer happens behind one wall, the login has become the front door, and stolen logins are among the most common beginnings of an attack.</p>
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
