# Detection 1.2: lessons from real identity breaches. Checked against: Colonial Pipeline (May 2021, legacy VPN account
# without MFA, password found in a leak, CEO testimony June 2021), Uber (September 2022, contractor credentials, MFA push
# fatigue, admin credentials in a PowerShell script), MGM Resorts (September 2023, help desk social engineering, about
# 100 million dollars impact in its October 2023 filing), Storm-0558 (2023, forged tokens with a stolen Microsoft
# consumer signing key, about 25 organisations, found by the US State Department through mail access logs, US Cyber
# Safety Review Board report 2 April 2024), Change Healthcare (entry 12 February 2024, ransomware 21 February 2024,
# Citrix portal without MFA, Senate testimony 1 May 2024, HHS figure of about 190 million people), and Snowflake
# customer accounts (Mandiant, 10 June 2024, about 165 organisations). Defence only: what went wrong and what stops it.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-breaches')
K = Kit()

K.code('pattern', r'''
# Six breaches, the way in, and the control that would have stopped it
breaches = {
    "Colonial Pipeline 2021": ("old VPN account, no MFA", "MFA on all remote access"),
    "Uber 2022": ("MFA push fatigue", "number matching or passkeys"),
    "MGM Resorts 2023": ("help desk reset by phone", "strong caller checks"),
    "Storm-0558 2023": ("forged tokens from a stolen key", "keys in HSMs, strict token checks"),
    "Change Healthcare 2024": ("portal with no MFA", "MFA on all remote access"),
    "Snowflake customers 2024": ("infostealer passwords, no MFA", "MFA and network policy"),
}
fixes = {}
for name, (way_in, fix) in breaches.items():
    print(f"{name:26} in by: {way_in}")
    fixes[fix] = fixes.get(fix, 0) + 1
print("most common fix:", max(fixes, key=fixes.get))
''')

K.lesson('why', 'Why study other people’s breaches', f'''
<h3>The report after the crash</h3>
<p>When an aeroplane crashes, investigators search for the black box. Months later a report appears with every detail, second by second. It is public. Pilots all over the world read it. It is not about who is guilty. It is about the next crew not making the same mistake. This is one of the reasons why flying is so safe today.</p>
{scene('the crash report', '<p>When a plane has a problem, investigators write a report that every airline reads. The goal is not blame. The goal is that every pilot learns from one pilot’s bad day. Breach reports are crash reports for security teams.</p>')}
<p>In information security there are such reports too, only fewer people read them. Yet they are the best textbook that there is. Every rule in this course has a story behind it in which somebody paid for the rule.</p>
<p>This chapter puts six of them side by side. You have already met some in earlier chapters. What is new is the comparison. If you look at one case, you see bad luck. If you look at six, you see a pattern.</p>
{run('pattern')}
<p>The program lists the six and counts which remedy occurs most often. Read the column with the way in. There is not a single line with &ldquo;clever program&rdquo; or &ldquo;unknown gap&rdquo;. It says: old account. Tired person. Friendly voice on the telephone. Stolen key. Page without a second factor. Old password.</p>
<p>The most frequent remedy in the output is a second factor on every remote access. It is a measure that has existed for more than twenty years. All of these companies knew it, and nearly everywhere they had it as well. Only not there.</p>
<h3>How to read a report</h3>
<p>You will read many such reports in your career. Four questions help. How did they get in? What did they do then? When was it noticed, and by what? And which single step, if it had been different, would have ended the story?</p>
<p>Then ask the fifth question, the uncomfortable one: what would this look like with us? Do not answer it from memory. Look it up.</p>
<h3>Filling in the four questions once</h3>
<p>Let us practise with a case that is not among the six, and an invented one at that. A small travel agency reports: &ldquo;On 4 March customer data were stolen by way of the account of a former intern.&rdquo;</p>
<p>How did they get in? With the account of the intern, who had left in September. The password was also used at a game forum that had been broken into. What did they do then? They opened the customer list and exported it, 12,000 rows. When was it noticed, and by what? On 19 March, because a customer received a strange e-mail. So 15 days, and not by the company itself. Which single step would have ended the story? Removing the account in September. A second factor would also have been enough. And so would a message for the export of 12,000 rows.</p>
<p>You see that three different steps would have helped, and they belong to three different chapters. This is why the question &ldquo;Whose fault was it?&rdquo; does not lead anywhere, while &ldquo;At which places could it have ended?&rdquo; leads to a list that one can work through.</p>
''', kw=['breach lessons', 'post incident review', 'identity breaches', 'pattern', 'lessons learned'])

K.lesson('cases', 'Six cases, step by step', f'''
<h3>One picture, six times</h3>
{viz('ztbreach')}
<p>The animation has the same four boxes for each case: got in, moved inside, damage, and what would have stopped the first step. Go through all six. After the third you will begin to guess what is in the first box before you press Step.</p>
<p>Here they are again in short form, with date and remedy.</p>
{case('Colonial Pipeline', 'May 2021', 'An old VPN account with no MFA. Its password had appeared in a leak. Ransomware followed and the pipeline was shut for several days.', 'Remove unused accounts and require MFA on every remote access path.')}
<p>The pipeline is the case of the forgotten account. Nobody had made an active mistake. Somebody had failed to do something: remove an access that nobody used. Failing to do something is invisible until something happens.</p>
{case('Uber', 'September 2022', 'A contractor’s password was bought, then MFA pushes were sent again and again until one was approved. Admin secrets were found in a script on a file share.', 'Number matching or passkeys, and secrets kept in a vault, never in scripts.')}
<p>Uber is the case of the tired person. The technology did what it should. But the design demanded of a person that they stay alert for the fiftieth time in the middle of the night. And inside lay the second mistake: a script with a powerful password in it, on a shared drive that every employee could read. It was as if behind the front door there were a note with the combination of the safe.</p>
{case('MGM Resorts', 'September 2023', 'Attackers phoned the help desk pretending to be an employee and got a login reset. They reached identity provider admin rights and launched ransomware. MGM estimated about 100 million dollars of impact.', 'Strong identity checks for every help desk reset, especially for admins.')}
<p>MGM is the case of the friendly voice. The attackers needed only a name and a few facts from a professional network. The person at the help desk was helpful, which is their job. Nobody had given them a procedure with which they could have been helpful and safe at the same time.</p>
{case('Storm-0558', '2023, US Cyber Safety Review Board report 2 April 2024', 'A stolen Microsoft consumer signing key was used to forge tokens that Exchange Online accepted. Mail at about 25 organisations was read. The US State Department spotted it through mail access logs.', 'Signing keys in hardware, strict token validation by key and audience, and rich audit logs for every customer.')}
<p>Storm-0558 is the odd one out. Here no person and no password was involved. A key for signing had been stolen, and a check was missing. The affected organisations could not have prevented it. But one of them noticed it, because it had looked in its logs. So this case teaches something that the others do not: even if you do everything right, you still need the second guard.</p>
{case('Change Healthcare', 'Entry 12 February 2024, ransomware 21 February 2024', 'Stolen credentials on a Citrix remote access portal without MFA. Nine days inside, then ransomware. About 190 million people affected.', 'Phishing resistant MFA on every remote access path, with an inventory to find them all.')}
<p>Change Healthcare is the case of the page that somebody overlooked. Because so many others were connected to this company, pharmacies that had never heard its name were suddenly unable to settle prescriptions. Your own weak point can be somebody else&rsquo;s emergency.</p>
{case('Snowflake customer accounts', 'Mandiant report 10 June 2024', 'Passwords stolen by infostealer malware, some years old, on accounts without MFA or network allow lists. Data was stolen at about 165 organisations.', 'MFA and network policy on data platforms, and rotation of credentials seen in infostealer logs.')}
<p>And with Snowflake it was the old password. Some had been stolen years before. Nobody had told the companies, and nobody had asked. A stolen password does not become harmless with time. It waits.</p>
<h3>What the six have in common after the first step</h3>
<p>People often talk only about the way in. But look at the second box in the animation as well. In nearly all the cases the attackers were able to do much more once inside than the account should have been able to do. The intern sees everything. The script contains the master password. The network has no doors. The help desk can reset administrators.</p>
<p>So each of these cases has two causes: a door that was open, and a house without inner doors. The first one is in every newspaper article. The second one decides whether it becomes a small message or a front page.</p>
<p>Imagine Uber without the script. Somebody would have got into the account of an external employee, would have been able to read a few chat messages, and would have been thrown out the next morning. It would not have been in this chapter. You will never be able to prevent every first step. How far somebody can go after it is in your hands.</p>
''', kw=['Colonial Pipeline', 'Uber 2022', 'MGM Resorts', 'Scattered Spider', 'Storm-0558', 'CSRB', 'Change Healthcare', 'Snowflake', 'UNC5537', 'MFA fatigue', 'help desk social engineering'])

K.lesson('dwell', 'Time inside: why detection speed matters', f'''
<h3>Nine days</h3>
<p>A burglar breaks in on Monday. The alarm goes off only the next week on Wednesday, when they are already carrying out the piano. In between they slept in the guest room.</p>
<p>The time between the break-in and the discovery has a name in the profession: dwell time. In films an attack takes three minutes. In reality an attacker needs days. They have to find out where they are at all, which computers there are, where the valuable things lie and how they can get rights. In doing so they make a noise: strange logins, searches, new accounts, large copies at night.</p>
{poly('dwell', 'Days from the first login to the damage', py=r"""
from datetime import date

entry = date(2024, 2, 12)
ransomware = date(2024, 2, 21)
days = (ransomware - entry).days
print("Change Healthcare: entry", entry.isoformat(), "ransomware", ransomware.isoformat())
print("days inside before damage:", days)
for caught_on in (1, 3, 9):
    print(f"caught on day {caught_on}: {days - caught_on} days of warning left")
""", js=r"""
const entry = Date.UTC(2024, 1, 12);
const ransomware = Date.UTC(2024, 1, 21);
const days = Math.round((ransomware - entry) / 86400000);
const iso = (t) => new Date(t).toISOString().slice(0, 10);
console.log("Change Healthcare: entry", iso(entry), "ransomware", iso(ransomware));
console.log("days inside before damage:", days);
for (const caughtOn of [1, 3, 9]) {
  console.log(`caught on day ${caughtOn}: ${days - caughtOn} days of warning left`);
}
""", ts=r"""
const entry: number = Date.UTC(2024, 1, 12);
const ransomware: number = Date.UTC(2024, 1, 21);
const days: number = Math.round((ransomware - entry) / 86400000);
const iso = (t: number): string => new Date(t).toISOString().slice(0, 10);
console.log("Change Healthcare: entry", iso(entry), "ransomware", iso(ransomware));
console.log("days inside before damage:", days);
for (const caughtOn of [1, 3, 9]) {
  console.log(`caught on day ${caughtOn}: ${days - caughtOn} days of warning left`);
}
""")}
<p>The program calculates it for Change Healthcare. The first login on 12 February, the encryption on 21 February: nine days. Then it asks what would have been left if somebody had noticed. On the first day: eight days&rsquo; head start. On the third: six. On the ninth: none.</p>
{note('JavaScript months start at 0, so February is 1. Python’s date uses 2 for February. Small details like this cause real bugs.', 'tip')}
<h3>What one could have seen in nine days</h3>
<p>Let us go through such a period, as it typically goes. On day 1 there is a login from a place from which this account has never logged in before. On day 2 this account asks the directory for a list of all administrators, something that a normal employee never does. On day 4 a new account appears. On day 6 a tool for remote control runs on a server on which there was none before. On days 7 and 8 huge amounts flow out at night. On day 9 the screens go dark.</p>
<p>There are five opportunities. It is enough to use one of them. This is good news. The attacker has to do everything right for nine days, and you need to pay attention once.</p>
<p>That turns the usual saying round. One often hears that the attacker has to be successful only once and the defender always. That is true at the front door. As soon as they are inside, it is the other way round.</p>
<p>So measure two times: how long does it take until we notice something, and how long from then until it is over? You do not need a real attack for this. The exercise with the test account from the previous chapter gives you both numbers.</p>
<h3>How one shortens the time</h3>
<p>There are three levers. The first: have something to look at. Without logs from the directory, the servers and the network one is blind, and in many reports there is the sentence &ldquo;The logs for this period no longer existed.&rdquo;</p>
<p>The second: lay out things that nobody should ever touch. An account called &ldquo;backup-admin&rdquo; with a tempting name, a file &ldquo;passwords-2026.xlsx&rdquo; in a shared folder. Nobody has any business there. If somebody opens the file or tries the account, it is either a very curious colleague or an intruder. This is called a honeytoken. It costs nothing, and there are practically no false alarms.</p>
<p>The third: somebody has to react at night and at weekends. Attackers know the calendar. A great many encryptions begin on a Friday evening or before a public holiday. If nobody in your company can do this, buy it as a service. An alarm that is read on Monday is a diary and not an alarm.</p>
''', kw=['dwell time', 'time to detect', 'days inside', 'Change Healthcare timeline'])

K.lesson('fixes', 'The fixes, ranked', f'''
<h3>The same six sentences</h3>
<p>If you put the remedies side by side, the list is astonishingly short.</p>
{table(['Breach', 'Way in', 'Fix at step 1'], [
    ['Colonial 2021', 'Old VPN account, no MFA', 'MFA on remote access, remove old accounts'],
    ['Uber 2022', 'Push fatigue', 'Number matching or passkeys'],
    ['MGM 2023', 'Help desk call', 'Strong caller checks'],
    ['Storm-0558 2023', 'Forged tokens', 'Key protection, strict validation'],
    ['Change Healthcare 2024', 'Portal without MFA', 'MFA on remote access'],
    ['Snowflake customers 2024', 'Old passwords, no MFA', 'MFA, network policy, rotation']])}
<p>Three times it says a second factor. If you do only one thing after this chapter, then it is this: make a list of all the places at which one can log in from outside, and put a tick beside each one that demands a second factor resistant to phishing. The ones without a tick are your work for the next month.</p>
{controls([
    ['Phishing resistant MFA everywhere', 'Stops stolen passwords and push fatigue at the door', 'IdP, VPN, remote portals, data platforms'],
    ['Help desk verification', 'No reset without strong proof, extra care for admins', 'Service desk process'],
    ['Account hygiene', 'Remove unused and old accounts quickly', 'Identity governance'],
    ['Secrets in a vault', 'No passwords or keys in scripts and shares', 'Secrets manager, code scanning'],
    ['Key protection and token checks', 'Keys in HSMs, validate issuer, key and audience', 'IdP and every API'],
    ['Identity detection', 'Catch the days between entry and damage', 'SIEM, ITDR']])}
<h3>Why simple things are so hard</h3>
<p>If the remedies are so simple and so well known, why do they still fail? Because the difficulty lies in the word &ldquo;everywhere&rdquo;. 98 percent sounds excellent. With 500 entrances it means ten open doors. An attacker does not try the 490 good ones. They look for the ten.</p>
<p>And the ten are not evenly distributed. They are where nobody feels responsible: with the company that was bought, with the old partner, in the test environment, with the account of the service provider. Whoever wants to find them must not look at the plan of the network, because they are not on it. Ask the accounts department for which services you pay. Search from the outside for everything that carries your name. Ask in each department: &ldquo;Is there anything that you log in to that we do not know about?&rdquo;</p>
<p>There is a second reason. Nobody is praised for something that did not happen. If you remove 40 old accounts, then nobody will congratulate you. So make it visible: &ldquo;This month we closed 40 doors, and one of them was like the one at Colonial Pipeline.&rdquo; With the story beside it, everybody understands the number.</p>
{see('zero-trust', 'zt-itdr', 'Identity threat detection', 'How to catch the days in between.')}
<h3>Your own report</h3>
<p>You do not have to wait for a catastrophe. Take the next small incident, such as an employee who fell for a phishing mail, and write a report on one page: what happened, when it was noticed, what helped, what we will change. Leave out the name. If somebody has to be afraid of being named, then next time nobody will report anything, and you will be blind.</p>
''', kw=['phishing resistant MFA', 'help desk verification', 'account hygiene', 'secrets vault', 'key protection', 'token validation'])

K.lesson('recap', 'Chapter summary', f'''
<p>Six large break-ins, and in every case it began with an identity: a forgotten account, a tired person, a call to the help desk, a stolen key, a page without a second factor, an old password. A second factor resistant to phishing on every entrance would have stopped several of them at the first step. At Change Healthcare nine days passed until the damage, and every day was a chance to notice it. The remedies are well known. What is difficult is to have them everywhere, including in the corners for which nobody feels responsible. Read reports like a pilot, and write your own without blaming anybody.</p>
{recap([
    '<b>Why</b>: breach reports are crash reports. Almost every big breach started with an identity.',
    '<b>Cases</b>: Colonial, Uber, MGM, Storm-0558, Change Healthcare, Snowflake customers.',
    '<b>Time inside</b>: nine days at Change Healthcare. Detection speed shrinks damage.',
    '<b>Fixes</b>: phishing resistant MFA everywhere, help desk checks, account hygiene, vaults, key protection.'],
    'Detection 2.1: digital identity wallets.')}
{ladder(
    '<p>Learn from someone else’s bad day.</p>',
    '<p>Six cases and their ways in.</p>',
    '<p>Mapping each case to controls and detections.</p>',
    '<p>Running blameless reviews and sharing lessons across teams.</p>')}
<p>A wrong belief: &ldquo;That happened to them because they were careless.&rdquo; These were companies with large security departments and good people. If you believe that it only happens to the careless, you will not look for your own ten doors.</p>
{grow('Explain the crash report.', 'Match a breach to its fix.', 'Lead a post incident review.')}
{files('Two tasks: map a breach to its fix and count days inside.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Most of the big breaches here started with', ['A broken firewall', 'An identity: a password, a push, a reset or a token', 'A flood', 'A power cut'], 1, 'Identity.', 'Attackers log in.')
K.quiz('e', 'Colonial Pipeline (2021) was entered through', ['Wi-Fi', 'An old VPN account with no MFA', 'A USB', 'A phone app'], 1, 'Old account.', 'Password from a leak.')
K.quiz('e', 'MGM (2023) attackers got in by', ['A zero day', 'Calling the help desk to reset a login', 'Breaking a window', 'Email only'], 1, 'Help desk.', 'Social engineering.')
K.quiz('m', 'Uber (2022) attackers got past MFA by', ['Breaking crypto', 'Sending push prompts again and again until one was approved', 'Stealing a key', 'Guessing'], 1, 'Fatigue.', 'Number matching or passkeys stop it.')
K.quiz('m', 'Storm-0558 (2023) used', ['Passwords', 'Forged tokens signed with a stolen Microsoft key', 'A help desk call', 'SIM swap'], 1, 'Forged tokens.', 'CSRB report, 2 April 2024.')
K.quiz('m', 'How was Storm-0558 first spotted?', ['By luck', 'The US State Department noticed odd mail access in its audit logs', 'A news story', 'A ransom note'], 1, 'Logs.', 'Rich logging matters.')
K.quiz('m', 'Days between entry and ransomware at Change Healthcare?', ['1', '9', '30', '365'], 1, '12 to 21 February 2024.', 'Nine days to detect.')
K.quiz('h', 'Which single fix appears most often across the six cases?', ['Bigger firewalls', 'Phishing resistant MFA on every remote path', 'More antivirus', 'Longer passwords'], 1, 'MFA everywhere.', 'Three of six at the door.')
K.quiz('h', 'At Uber, what helped the attacker move inside?', ['A bug', 'Admin credentials stored in a script on a share', 'A new laptop', 'Nothing'], 1, 'Secrets in scripts.', 'Use a vault.')
K.quiz('h', 'The goal of a post incident review is', ['Blame a person', 'Learn and fix so it cannot happen again', 'Hide it', 'Buy tools'], 1, 'Blameless.', 'Crash report style.')
K.quiz('x', 'Interview: what three controls would you push first after reading these six breaches?', ['Firewall, antivirus, VPN', 'Phishing resistant MFA on every remote and admin path, strong help desk verification, and identity detection with session revocation', 'Longer passwords only', 'Nothing'], 1, 'Identity controls.', 'Plus account hygiene.')

K.calc('e', 'Of 6 breaches, 3 would be stopped by MFA on remote access. What fraction?', '0.5', 'Divide.', ['3 / 6.', 'Fraction.', eq('0.5')], check=0.5)
K.calc('e', 'Change Healthcare: entry 12 Feb, ransomware 21 Feb. Days?', '9', 'Subtract.', ['21 - 12.', 'Days.', eq('9')], check=9)
K.calc('m', 'Storm-0558 reached about 25 organisations. The CSRB report came 2 April 2024. Organisations per year if it ran one year?', '25', 'Divide by 1.', ['25 / 1.', 'Per year.', eq('25')], check=25)
K.calc('m', 'MGM estimated about 100 million dollars. If MFA reset checks cost 200000 dollars, how many times bigger was the loss?', '500', 'Divide.', ['100000000 / 200000.', 'Times.', eq('500')], check=500)
K.calc('h', 'Detection on day 2 of 9 leaves how many days of warning?', '7', 'Subtract.', ['9 - 2.', 'Days.', eq('7')], check=7)
K.calc('h', 'About 165 Snowflake customer organisations were notified. If each had 3 service accounts without MFA, how many accounts?', '495', 'Multiply.', ['165 &times; 3.', 'Accounts.', eq('495')], check=495)

K.assign('fix', 'e', 'Map a way in to a fix',
         '<p>Write <code>fix(way_in)</code>. Return "MFA" if way_in contains "no MFA", "passkeys" if it contains "push", "caller checks" if it contains "help desk", else "review".</p>',
         '''
def fix(way_in):
    # your code here
    pass
''', [('fix("portal with no MFA")', 'MFA'), ('fix("MFA push fatigue")', 'passkeys'), ('fix("help desk reset")', 'caller checks'), ('fix("forged token")', 'review')],
         '''
def fix(way_in):
    if "no MFA" in way_in:
        return "MFA"
    if "push" in way_in:
        return "passkeys"
    if "help desk" in way_in:
        return "caller checks"
    return "review"
''', 'Check in order.', '<p>Order matters: "MFA push" contains MFA but not "no MFA".</p>')
K.assign('days', 'm', 'Days inside',
         '<p>Write <code>days_inside(entry, damage)</code>. Both are strings like "2024-02-12". Return the number of days between them.</p>',
         '''
from datetime import date

def days_inside(entry, damage):
    # your code here
    pass
''', [('days_inside("2024-02-12", "2024-02-21")', 9), ('days_inside("2024-01-01", "2024-01-01")', 0), ('days_inside("2024-02-28", "2024-03-01")', 2)],
         '''
from datetime import date

def days_inside(entry, damage):
    return (date.fromisoformat(damage) - date.fromisoformat(entry)).days
''', 'date.fromisoformat.', '<p>2024 is a leap year, so 28 February to 1 March is 2 days.</p>')

K.must('Pattern', 'Almost every big breach started with an identity: old account, push fatigue, help desk reset, forged token, stolen password.')
K.must('Cases', 'Colonial 2021, Uber 2022, MGM 2023, Storm-0558 2023 (CSRB 2 Apr 2024), Change Healthcare 2024, Snowflake customers 2024.')
K.must('Time inside', 'Change Healthcare: 12 to 21 Feb 2024, nine days. Every day is a chance to detect.')
K.must('Top fix', 'Phishing resistant MFA on every remote and admin path. Then help desk checks, account hygiene, vaults, key protection.')
K.must('Reviews', 'Blameless post incident reviews, like air crash reports, shared widely.')

T = K.topic(
    slug='zt-breaches', topic='zt-breaches', step=(1, 'Detect and learn', 'zt-d1', 'Catching identity attacks and learning from real breaches.', 'Detection and careers'),
    title='Lessons from real identity breaches: six cases and the fixes that repeat', short='Breach lessons', badge='1.2', minutes=40,
    lead='Colonial Pipeline, Uber, MGM, Storm-0558, Change Healthcare and Snowflake customers, step by step: how each got in, the days inside, and the small set of fixes that would have stopped them.',
    desc='identity breaches, Colonial Pipeline, Uber 2022, MGM Resorts, Scattered Spider, Storm-0558, CSRB, Change Healthcare, Snowflake, UNC5537, MFA fatigue, help desk, forged tokens, dwell time, post incident review',
    summary='Six identity breaches and the fixes that repeat.',
    keywords=['breaches', 'case studies', 'MFA', 'help desk', 'lessons'],
    recap='<p>Read the crash reports, close the same doors, and watch the days in between.</p>',
    added='2026-12-08')
