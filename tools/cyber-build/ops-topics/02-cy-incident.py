# Security Operations 1.2: incident response. Checked against NIST SP 800-61 Rev. 2 (2012) and Rev. 3 (2025), the
# NIST Cybersecurity Framework 2.0 (2024), the SANS incident handler's handbook (PICERL), GDPR article 33, the EU NIS2
# directive article 23, the US SEC rule on cybersecurity disclosure (Form 8-K item 1.05, 2023), the CERT-In Directions of
# 28 April 2022, the US CISA StopRansomware guide, and public reports on WannaCry (2017), NotPetya and Maersk (2017),
# Colonial Pipeline (2021) and the AIIMS Delhi ransomware attack (2022).
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, safe, attack

chapter('cy-incident')
K = Kit()

K.code('ir_triage', r'''
# Triage: give every incident a priority from its impact and its urgency (each 1 low, 2 medium, 3 high)
def priority(impact, urgency):
    score = impact * urgency
    if score >= 9:
        return "P1 critical: call the response team now, day or night"
    if score >= 6:
        return "P2 high: start within 1 hour"
    if score >= 3:
        return "P3 medium: start today"
    return "P4 low: handle in normal work"

incidents = [
    ("Ransomware renaming files on the main file server", 3, 3),
    ("One laptop with adware pop ups", 1, 2),
    ("Admin account logged in from an unknown country", 3, 2),
    ("Phishing email reported, nobody clicked", 1, 3),
    ("Public website defaced", 2, 3),
]
for name, impact, urgency in sorted(incidents, key=lambda x: -x[1] * x[2]):
    print(f"impact {impact} x urgency {urgency} = {impact * urgency}  {priority(impact, urgency)}")
    print("        " + name)
''')

K.code('contain_spread', r'''
# Ransomware on a grid of 4 x 6 machines. Each minute it reaches the machines next to an infected one.
# How many machines are hit if the SOC isolates them at minute m, with and without a firewall between the halves?
from collections import deque

ROWS, COLS = 4, 6

def minutes_to_reach(firewall):
    """Breadth first search from the first laptop at row 0, column 0."""
    dist = {(0, 0): 0}
    queue = deque([(0, 0)])
    while queue:
        r, c = queue.popleft()
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            r2, c2 = r + dr, c + dc
            if not (0 <= r2 < ROWS and 0 <= c2 < COLS):
                continue
            if firewall and {c, c2} == {2, 3}:        # the firewall sits between column 2 and column 3
                continue
            if (r2, c2) not in dist:
                dist[(r2, c2)] = dist[(r, c)] + 1
                queue.append((r2, c2))
    return dist

flat = minutes_to_reach(False)
split = minutes_to_reach(True)
print("isolate at minute   flat network   with firewall")
for m in range(1, 10):
    hit_flat = sum(1 for d in flat.values() if d <= m)
    hit_split = sum(1 for d in split.values() if d <= m)
    print(f"{m:17}   {hit_flat:12}   {hit_split:13}")
print("\nFast isolation limits the damage. Segments put a ceiling on it even when the team is slow.")
''', long=True)

K.code('backup_rpo', r'''
# Backups against ransomware: data lost (recovery point) and time to restore (recovery time)
INCIDENT_HOUR = 15.5        # 15:30
DATA_TB = 4                 # size of the file server
RESTORE_MB_PER_S = 400      # restore speed

def last_backup(every):
    """Backups run at 0, every, 2 * every, ... Return the last one before the incident."""
    t = 0
    while t + every <= INCIDENT_HOUR:
        t += every
    return t

restore_hours = DATA_TB * 1_000_000 / RESTORE_MB_PER_S / 3600
print(f"Restoring {DATA_TB} TB at {RESTORE_MB_PER_S} MB/s takes {restore_hours:.2f} hours (the recovery time)\n")
for every in [24, 12, 4, 1]:
    t = last_backup(every)
    print(f"backup every {every:2} h: last good copy at {t:5.1f} h, work lost = {INCIDENT_HOUR - t:4.1f} h")

def check_32110(copies):
    """copies: list of (kind of storage, off site?, offline or immutable?, last restore test passed?)"""
    kinds = {c[0] for c in copies}
    rules = {
        "3 copies": len(copies) >= 3,
        "2 kinds of storage": len(kinds) >= 2,
        "1 off site": any(c[1] for c in copies),
        "1 offline or immutable": any(c[2] for c in copies),
        "0 restore errors": all(c[3] for c in copies),
    }
    return rules

plan = [("disk", False, False, True), ("disk", False, False, True), ("cloud", True, False, True)]
print()
for rule, ok in check_32110(plan).items():
    print(f"{rule:24} {'yes' if ok else 'NO, fix this'}")
''')

K.code('ir_metrics', r'''
# Incident metrics from timelines: time to detect, time to contain, time to recover (in hours)
from datetime import datetime

def hours(a, b):
    fmt = "%Y-%m-%d %H:%M"
    return (datetime.strptime(b, fmt) - datetime.strptime(a, fmt)).total_seconds() / 3600

# start of attack, detected, contained, recovered
incidents = {
    "phishing account": ("2026-03-02 08:10", "2026-03-02 09:40", "2026-03-02 10:05", "2026-03-02 13:00"),
    "ransomware FS-02": ("2026-05-18 01:00", "2026-05-18 03:30", "2026-05-18 04:15", "2026-05-19 18:00"),
    "web shell": ("2026-07-01 12:00", "2026-07-09 12:00", "2026-07-09 15:00", "2026-07-10 09:00"),
}
detect, contain, recover = [], [], []
for name, (start, found, held, back) in incidents.items():
    d, c, r = hours(start, found), hours(found, held), hours(held, back)
    detect.append(d); contain.append(c); recover.append(r)
    print(f"{name:17} detect {d:6.1f} h   contain {c:4.2f} h   recover {r:5.1f} h")

n = len(incidents)
print(f"\nMTTD {sum(detect) / n:.1f} h, mean time to contain {sum(contain) / n:.2f} h, mean time to recover {sum(recover) / n:.1f} h")
print("The web shell went unseen for 8 days. That number, not the others, is where to invest first.")
''')

K.code('notify_deadlines', r'''
# Who must be told, and by when? Deadlines counted from when the team became aware of the incident.
from datetime import datetime, timedelta

aware = datetime(2026, 11, 12, 22, 30)      # a Thursday, 22:30

def add_business_days(start, days):
    day = start
    while days > 0:
        day += timedelta(days=1)
        if day.weekday() < 5:                 # Monday is 0, Friday is 4
            days -= 1
    return day

deadlines = [
    ("CERT-In, India (report within 6 hours)", aware + timedelta(hours=6)),
    ("EU NIS2 early warning (24 hours)", aware + timedelta(hours=24)),
    ("GDPR supervisory authority (72 hours)", aware + timedelta(hours=72)),
    ("US SEC Form 8-K (4 business days after deciding it is material)", add_business_days(aware, 4)),
]
print("aware:", aware.strftime("%a %d %b %H:%M"))
for who, when in deadlines:
    print(f"{when.strftime('%a %d %b %H:%M')}  {who}")
print("\nKeep a lawyer and the data protection officer in the loop. Rules depend on the country and the sector.")
''')

K.code('playbook', r'''
# A response playbook written as data, run step by step, the way a SOAR tool runs it.
# The case: a user reported a phishing email after typing their password into the fake page.
case = {"user": "meena", "entered_password": True, "mfa_enrolled": False, "forward_rule": True, "others_got_email": 14}

PLAYBOOK = [
    ("Reset password and end all sessions", lambda c: c["entered_password"]),
    ("Enrol user in phishing resistant MFA", lambda c: not c["mfa_enrolled"]),
    ("Delete the mail forwarding rule the attacker made", lambda c: c["forward_rule"]),
    ("Remove the same email from other mailboxes", lambda c: c["others_got_email"] > 0),
    ("Block the phishing domain at the proxy and DNS", lambda c: True),
    ("Ask a human to review sign ins of the last 7 days", lambda c: True),
]

done = 0
for step, (action, needed) in enumerate(PLAYBOOK, start=1):
    if needed(case):
        done += 1
        print(f"step {step}: DO   {action}")
    else:
        print(f"step {step}: skip {action} (not needed for this case)")
print(f"\n{done} actions for {case['user']}. {case['others_got_email']} other people got the email, so check whether any of them clicked too.")
''')

K.lesson('idea', 'What incident response is, and why a plan beats panic', f'''
<h3>The pan on the stove</h3>
<p>Oil is burning in a pan. There are two kinds of kitchen. In the first one somebody screams, somebody else grabs the pan and runs to the sink with it, and water goes into hot oil. In the second one a lid hangs on the wall next to the stove. Somebody turns off the gas, puts the lid on and waits. Afterwards both say: it all went so fast.</p>
<p>It did not go faster in the first kitchen. But nobody there had thought about it on a quiet Sunday.</p>
<p>A company with computers has pans like that as well. A password is stolen. A laptop stays behind in a taxi. A server is encrypted, and on the screen there is a demand for money. The website shows a text that nobody has written. Things like these are called incidents, and the planned way of dealing with them is called incident response.</p>
{wwh('<b>Incident response</b> is the planned, step by step way a team finds, stops, cleans up and learns from a security incident.',
     'Without a plan, people panic: evidence is lost, attackers keep access, the wrong people are told too late, and the same mistake happens again.',
     'Prepare before anything happens, detect and analyse, contain the damage, remove the cause, recover safely, and feed the lessons back into preparation.')}
<h3>Five words that people mix up</h3>
<p>In the first minutes everybody talks at once, and they use the same word for different things. One says &ldquo;we have been hacked&rdquo; and means ten wrong passwords. The other says &ldquo;there was an alert&rdquo; and means that the customer data is gone. It helps to have agreed on the words before.</p>
{table(['Word', 'Plain meaning', 'Example'], [
    ['Event', 'Anything that happens on a system', 'A user logs in'],
    ['Alert', 'An event a tool thinks is suspicious', 'Ten failed logins in a minute'],
    ['Incident', 'An event that really harms, or threatens, security', 'An attacker logged in with a guessed password'],
    ['Breach', 'An incident where data was seen or taken by someone not allowed', 'Customer records copied out'],
    ['Playbook', 'Step by step instructions for one kind of incident', 'What to do for a phishing report']])}
<p>Read the table from top to bottom. Each row is rarer and more serious than the one before. Millions of events a day, a few hundred alerts, a handful of incidents a year, and hopefully never a breach. The step from the third to the fourth row matters most, because from there on the law has its say.</p>
<h3>Two bad weeks in the year 2017</h3>
<p>In May 2017 a program called WannaCry spread across about 150 countries in a few days. It encrypted computers, and in the British health service thousands of appointments had to be cancelled. It was slowed down when a researcher, Marcus Hutchins, registered a web address that he had found in its code. As long as nobody owned the address, the program went on. When somebody owned it, it stopped.</p>
<p>A month later came NotPetya. The shipping company Maersk had to set up thousands of servers and tens of thousands of computers again. For days, staff worked with paper and private phones. They managed it in about ten days, and by their own account it cost them between 200 and 300 million dollars.</p>
<p>In both cases the flaw had long been known and the repair was available. And in both cases the difference between the companies that were hit was not whether they had good people. It was whether they had thought about it on a quiet Sunday.</p>
{safe('The programs here only model incidents on made up data. Practise response with tabletop exercises, where a team talks through a written scenario around a table, and with free ranges such as the CISA tabletop exercise packages.')}
{src('NIST SP 800-61 Rev. 2, Computer Security Incident Handling Guide (2012) and Rev. 3 (2025), NIST Cybersecurity Framework 2.0 (2024), SANS Incident Handler’s Handbook, UK National Audit Office report on WannaCry and the NHS (2017), Maersk public statements (2017 to 2019), US Department of Justice statement on the Colonial Pipeline ransom recovery (June 2021), news reports on the AIIMS Delhi attack (November and December 2022), CISA and FBI StopRansomware guide.')}
''', kw=['incident', 'incident response', 'event', 'alert', 'breach', 'playbook', 'WannaCry', 'NotPetya', 'Maersk', 'Colonial Pipeline', 'AIIMS ransomware', 'kill switch'])

K.lesson('lifecycle', 'The life cycle: NIST SP 800-61 and SANS PICERL', f'''
<h3>A tent in the storm</h3>
<p>A family is camping. At night the wind tears out a peg. What they do now has an order, even if nobody says it aloud. First somebody sits on the loose corner so that the rest does not fly away. Then they look why it tore out: the ground is sand there. Then they take out all the pegs that are standing in sand, not just the one. Then they put the tent up again with longer pegs and look whether it holds. And the next morning they buy long pegs for the rest of the holiday.</p>
<p>Somebody who begins with the last step and drives to the shop in the storm comes back to an empty field.</p>
<h3>The same order, with names</h3>
<p>There are two well known lists of these steps. The American standards body NIST published its in 2004, revised it in 2012, and tied it to its bigger security framework in April 2025. The training organisation SANS uses six words: preparation, identification, containment, eradication, recovery, lessons learned. The first letters make PICERL, and under this name people learn it by heart.</p>
{table(['NIST SP 800-61 Rev. 2', 'SANS PICERL', 'Key questions'], [
    ['Preparation', 'Preparation', 'Do we have a plan, contacts, tools, logs, backups and practice?'],
    ['Detection and analysis', 'Identification', 'Is it real? What is affected? How bad is it?'],
    ['Containment, eradication and recovery', 'Containment', 'How do we stop the spread now, without destroying evidence?'],
    ['', 'Eradication', 'What is the root cause, and have we removed every foothold?'],
    ['', 'Recovery', 'How do we restore safely and know it is clean?'],
    ['Post incident activity', 'Lessons learned', 'What will we change so it does not happen again?']])}
<p>In the table both stand next to each other. NIST puts three steps into one box, SANS separates them. The order is the same. Sitting on the corner is containment. Pulling out all the pegs that are standing in sand is eradication. Putting the tent up again is recovery.</p>
{viz('cyirlife')}
<p>Play the first case, phishing. Meena has typed her password into a false page. In step 2 an alert says that her mailbox was opened from a new country and that a rule was created there which forwards all mail to the outside. In step 3 this is stopped: new password, all sessions ended, the rule deleted, the false page blocked for everyone. Only in step 4 do they look who else got the same mail. In step 5 Meena works again, with a security key. In step 6 somebody asks the awkward question why the second factor did not stop it, and the answer is that her account was forgotten when it was introduced.</p>
<p>And step 7 leads back to step 1. What was learned becomes preparation.</p>
<p>Then choose the other two. With ransomware, look at what happens to the machines during containment: they are cut off from the network, but they stay switched on. With the lost laptop almost everything has been done in step 1 already, because the disk was encrypted. What was an accident would otherwise have been a breach.</p>
<h3>Why the order is so hard to keep</h3>
{note('Containment comes before eradication. First stop the attacker from doing more harm, then take the time to find everything they touched.')}
<p>The temptation is always to repair at once. You see a strange file and delete it. You see a strange account and lock it. The intruder has three others, notices that he has been discovered, and is faster than you. So first the damage is stopped in one go, as completely as possible, and then you take your time and look everywhere.</p>
<p>In reality the steps run into each other. During eradication you find a fourth account and are back at step 2. That is not a mistake in the plan. That is what the plan is for.</p>
''', kw=['NIST SP 800-61', 'Rev. 3', 'SANS', 'PICERL', 'preparation', 'detection and analysis', 'containment', 'eradication', 'recovery', 'lessons learned', 'CSF 2.0'])

K.lesson('prepare', 'Preparation and triage: being ready, and sorting what matters', f'''
<h3>The sheet on the fridge</h3>
<p>When the babysitter comes, there is a sheet on the fridge. Doctor, neighbour with the spare key, which child must not have nuts, and where the main tap is. The parents wrote it in five minutes, on an afternoon on which nobody had a fever. The sheet has one special quality: it hangs on the fridge. It is not in the phone that the parents have taken with them.</p>
<p>Preparation for an incident is this sheet, only longer:</p>
<ul><li>A plan that the management has approved.</li><li>Names with their tasks, and a second name behind every first one.</li><li>Phone numbers on paper. If the mail server is encrypted, the list in the mailbox is encrypted too.</li><li>A short guide for every common case: phishing, ransomware, lost device, leaked data.</li><li>Logs that are already being written, and backups that somebody has already restored once as a test.</li><li>The answer to the question of who is allowed to take the shop offline. At three in the morning nobody wants to have to guess that.</li></ul>
<h3>Who comes first</h3>
<p>In a bicycle workshop on a Saturday morning there are five people. One has a flat tyre and is on his way to work. One has brakes that do not grip any more. One would like a different bell. The mechanic does not take them in the order in which they came. He asks himself two things: how bad would it be, and how quickly will it get worse.</p>
<p>These two questions are enough. Each gets a number from 1 to 3, and you multiply them.</p>
{run('ir_triage')}
<p>Ransomware on the file server: impact 3, urgency 3, makes 9. That is priority 1, and somebody is woken up. The administrator who logged in from an unknown country gets 3 × 2 = 6, start within the hour. The defaced website gets 2 × 3 = 6 as well. A phishing mail on which nobody clicked gets 1 × 3 = 3, today. A laptop with advertising windows gets 2, some time this week.</p>
{fxs(fx('Priority score', 'score = impact &times; urgency, each 1 to 3', '9 is P1, 6 is P2, 3 or 4 is P3, 1 or 2 is P4.', key=True),
     fx('Chance that at least one person clicks', 'P = 1 &minus; (1 &minus; p)<sup>n</sup>', 'If each of 200 staff clicks with p = 0.03, P &asymp; 0.998. Plan for the click, do not hope it never comes.', key=True))}
<p>Notice that 5, 7 and 8 never occur. With the numbers 1 to 3 the product can only be 1, 2, 3, 4, 6 or 9. This is meant to be coarse. It is not supposed to measure, it is supposed to end a discussion at three in the morning.</p>
<p>The second card takes away an illusion. If each of 200 people clicks on a well made false mail with a probability of only 3 percent, what is the chance that nobody clicks? 0.97 multiplied by itself 200 times, that is about 0.002. So at least one clicks with 99.8 percent. A plan that begins with &ldquo;if everyone is careful&rdquo; is a plan for two days in a thousand.</p>
<h3>Practising without breaking anything</h3>
<p>You do not need a real fire to notice that the lid does not fit the pan.</p>
{steps('A tabletop exercise in one hour', [
    'Pick a realistic scenario, for example: the finance shared drive is encrypted on a Friday evening.',
    'Gather the people who would really respond: IT, security, a manager, legal, communications.',
    'Read the scenario in parts, adding a new fact every ten minutes.',
    'At each part, ask: who does what now, using which tool, and who must be told?',
    'Write down every gap: a missing phone number, an untested backup, an unclear decision.',
    'Fix the gaps and run a new scenario in a few months.'])}
<p>This is called a tabletop exercise, because it takes place at a table and nothing is switched off. What comes out is almost always small and a bit embarrassing. The number of the provider is that of a man who left two years ago. Nobody knows where the key to the server room is. The backup has never been restored. All three cost ten minutes today.</p>
''', kw=['preparation', 'incident response plan', 'roles', 'contact list', 'triage', 'impact', 'urgency', 'priority', 'functional impact', 'information impact', 'tabletop exercise'])

K.lesson('contain', 'Containment, eradication and recovery', f'''
<h3>The red sock</h3>
<p>White laundry is in the drum, and in it is one red sock. Whoever notices it after a minute takes the sock out and has perhaps one pink handkerchief. Whoever notices it after the wash cycle has a pink wardrobe. The sock was the same. The only difference was the minute.</p>
<p>Ransomware is this sock. It lies on one computer, looks around on the network and reaches the neighbours. They look around as well.</p>
{viz('cycontain')}
<p>You see 24 machines in 4 rows and 6 columns. In minute 0 one is affected. In minute 1 there are 3, in minute 2 already 6, in minute 3 it is 10. At that point the team isolates everything that is affected, and it stops. 10 machines have to be set up again, 14 are fine.</p>
<p>Now push the slider to 9. All 24 are gone. Then leave it at 9 and switch on the firewall in the middle. The slow team has not become any faster, but this time it is 12. The other half never saw the sock.</p>
{run('contain_spread')}
<p>The table shows both columns for every minute. In minute 3 they are almost the same, 10 and 9. The firewall is of hardly any use to a team that is quick. In minute 9 it is 24 and 12. So the wall is the insurance for the night on which nobody is quick. And look at the left column between minute 2 and minute 5: every minute costs four more machines. That is why many plans allow the youngest person on the night shift to cut off a machine without asking anyone. The call to the boss costs three minutes, and three minutes are twelve computers.</p>
{fxs(fx('Unchecked spread', 'I(t) = I<sub>0</sub> &middot; 2<sup>t / T</sup>', 'Doubling every T = 10 minutes from 1 machine gives 64 machines after 60 minutes.', key=True),
     fx('Deadline to stay under a limit', 't = T &middot; log<sub>2</sub>(L / I<sub>0</sub>)', 'To stay under 100 machines with T = 10: t &asymp; 66.4 minutes.'))}
<p>In a big network it often doubles instead. The first card: from one machine, doubling every 10 minutes, after an hour that is 2 to the power of 6, so 64. The second card turns the question round. How long have I got if I want to stay below 100? About 66 minutes. That sounds like a lot. But count what has to fit in there: the alert, somebody reading it, somebody believing it, and somebody doing something.</p>
<h3>Please do not pull the plug</h3>
<p>The hand goes to the power cable by itself. But in the working memory there may be the running program, its connections, and with some luck the key with which it encrypts. With the power all of that goes. Cutting it off from the network is enough. Tools for this do it with one click: the machine stays on, talks only to the investigators and to nobody else.</p>
<p>If there is no such tool, pull the network cable instead of the power cable. And if you can see that it is just now encrypting files and you cannot reach the network, then switching it off is the lesser evil. That is a decision, not a reflex, and it is on the sheet.</p>
{attack([
    ['Ransomware spreads from one laptop to file servers', 'Isolate infected hosts fast with EDR, network segments, block SMB between workstations'],
    ['Attacker keeps a back door account', 'List every account created or changed during the incident, remove the unknown ones, reset admin passwords'],
    ['Attacker returns through the same hole', 'Find the root cause and patch it before recovery, then watch the restored systems closely'],
    ['Attacker deletes logs to hide', 'Logs already shipped to a SIEM, so the copy survives']])}
<h3>Looking everywhere before you open again</h3>
<p>The second row is the one that hurts most often. You have thrown the burglar out and changed the lock. In the meantime he had a second key cut and put it under the flower pot. So you make a list: every account that was created or changed in these days, every program that starts by itself, every rule in the mailboxes. What nobody can explain goes.</p>
<p>Then, and only then, comes the way he got in. Whoever restores a server from the backup and does not close the gap has restored the open door along with it.</p>
''', kw=['containment', 'isolation', 'EDR network containment', 'segmentation', 'eradication', 'root cause', 'recovery', 'rebuild from image', 'volatile evidence', 'exponential spread'])

K.lesson('backups', 'Backups, RPO and RTO: recovering from ransomware', f'''
<h3>The spare key in the same drawer</h3>
<p>A woman is afraid of losing her house key. She has a second one cut and puts it on the same ring. Now she has two keys and has gained nothing. Her sister gives her spare key to the neighbour. She has the same number of keys and can lose her handbag.</p>
<p>With backups it is not the number that counts either. It is what can go wrong with both at the same time.</p>
<h3>Two numbers that you decide on beforehand</h3>
<p>The first question is: how much work are we prepared to lose? This is the recovery point objective, RPO. Whoever makes a backup every four hours can lose up to four hours.</p>
<p>The second question is: how long are we prepared to stand still? This is the recovery time objective, RTO. Copying back takes time, even if everything goes well.</p>
{viz('cyrpo')}
<p>A day on the file server. The backup runs every 4 hours. At 15:30 everything is encrypted. The last good copy is from 12:00, so 3.5 hours of work are lost. Now change the place where the backups live to the share in the same network. The attacker finds it with the same administrator password, and what is left is an old weekly copy. Then try the hourly backup in the safe place: half an hour is lost.</p>
{run('backup_rpo')}
<p>Look at the second and third row of the output. Every 12 hours and every 4 hours both lose exactly 3.5 hours. That is a coincidence of the time of day: at 15:30 the last copy was made at 12:00 in both cases. On another day, at 11:50, it would have been 11.8 hours against 3.8. So you do not judge an interval by one accident. You judge it by the worst one, and the worst one is always the full interval.</p>
<p>Below it is the checklist. Three copies, two kinds of storage, one in another place, one that cannot be changed, zero errors when restoring. One line says <code>NO, fix this</code>: there is no copy that is offline or locked. The old rule was called 3 2 1. Attackers read rules as well, and since they look for the backup first, it is now called 3 2 1 1 0.</p>
{fxs(fx('Data lost', 'loss = incident time &minus; time of last good backup &le; backup interval', 'Backups every 4 hours, incident at 15:30: last good copy at 12:00, so 3.5 hours lost.', key=True),
     fx('Restore time', 'RTO &ge; data size / restore speed', '4 TB / 400 MB per second = 10000 seconds &asymp; 2.78 hours.', key=True),
     fx('Yearly downtime from availability', 'downtime = (1 &minus; A) &times; 8760 hours', 'A = 99.9% allows 8.76 hours a year.'))}
<p>4 terabytes at 400 megabytes per second are 10,000 seconds, about 2.8 hours. That is only the copying. After that come checking, starting in the right order, and the database that wants to be repaired first. A sensible estimate doubles or triples it. And 400 megabytes per second is a fast local connection. From the cloud through an ordinary line with 50 megabytes per second it would be 80,000 seconds, more than 22 hours.</p>
{note('Keep backup systems in their own security zone with separate admin accounts and MFA. If one stolen admin password can delete both the servers and the backups, you have one copy, not three.', 'warn')}
<h3>Do people pay?</h3>
<p>Fewer and fewer do. According to the company Coveware, the share of victims who paid in the second quarter of 2026 was the lowest it had ever measured. The main reason is dull: more companies can restore. A paid key also often works slowly and does not restore everything, and nobody can check whether the stolen data has really been deleted. Authorities advise against paying, and with some groups on sanctions lists it can be an offence.</p>
<p>A backup that has never been restored is a hope. Take one file per month and fetch it back. Once a year take the whole server.</p>
''', kw=['backup', 'RPO', 'RTO', 'recovery point objective', 'recovery time objective', '3-2-1 rule', '3-2-1-1-0', 'immutable backup', 'offline backup', 'restore test', 'ransom payment', 'sanctions'])

K.lesson('comms', 'Telling the right people: roles, evidence and legal deadlines', f'''
<h3>Who gets a phone call</h3>
<p>A pipe has burst in a block of flats. There is the plumber, who works. There is somebody who tells him which tap belongs to which flat. There is somebody who writes down when what was turned off. And there is somebody on the stairs who tells the neighbours that there will be no water until six. If the plumber has to do that as well, there will be no water until midnight.</p>
<p>An incident has the same four roles. One person leads and decides, and does not type. Several people work on the machines. One person writes down everything with the time. One person talks to everybody else. In a small company two people may have to do all of it, but then they should know which hat they have on at the moment.</p>
<p>And please talk on a channel that the intruder does not read along with. If the mail is affected, mail is not the place to discuss how you will throw him out.</p>
<h3>The clock that the law starts</h3>
{run('notify_deadlines')}
<p>The team notices the incident on Thursday, 12 November at 22:30. From then on several clocks run at the same time. The Indian CERT-In wants to hear within 6 hours: Friday, 04:30, in the middle of the night. The European NIS2 rules want an early warning within 24 hours: Friday evening. The GDPR gives 72 hours: Sunday, 22:30. The law knows no weekend there. The American stock exchange authority counts four business days, so Saturday and Sunday do not count and it is Wednesday. And that clock starts only when the company has decided that the incident is important for investors. The program assumes for simplicity that this happened at once.</p>
{table(['Rule', 'Who to tell', 'Deadline'], [
    ['CERT-In Directions (India, 2022)', 'CERT-In', '6 hours from noticing'],
    ['GDPR article 33 (EU)', 'Data protection authority', '72 hours from awareness'],
    ['NIS2 article 23 (EU)', 'National CSIRT or authority', 'Early warning 24 hours, notification 72 hours, final report 1 month'],
    ['SEC Form 8-K item 1.05 (US)', 'Investors, through the SEC', '4 business days after deciding it is material'],
    ['DPDP Act 2023 (India)', 'Data Protection Board and affected people', 'Without delay, with details to the Board within 72 hours (duty applies from May 2027)']])}
<p>Six hours are not enough to know what happened. That is not expected either. A first report says: we have noticed something, this is what we know, this is what we do not know, more to follow. Whoever waits until everything is clear will be too late, and whoever writes &ldquo;no data is affected&rdquo; before anybody has looked may have to take it back in public.</p>
<p>Two things are moving at the moment. India&rsquo;s rules on the data protection act of 2023 were published in November 2025. Affected people and the Board have to be told without delay, with details to the Board within 72 hours, and this duty begins in May 2027. In the European Union there is a proposal to extend the 72 hours of the GDPR to 96 and to have one single place for all reports. At the end of 2026 that was still being negotiated. So 72 hours still apply. Look it up when you need it, and better still, have the lawyer&rsquo;s number on the sheet.</p>
<h3>Three numbers for afterwards</h3>
{run('ir_metrics')}
<p>Three incidents. The stolen account was discovered after 1.5 hours, the ransomware after 2.5, the hidden back door on a web server after 192. On average that makes 65.3 hours, and this average describes none of the three. Two were found in an afternoon and one took 8 days.</p>
{fxs(fx('Mean time to detect, contain and recover', 'mean = &Sigma; durations / number of incidents', 'Detection times of 1.5, 2.5 and 192 hours give an MTTD of 65.3 hours. One slow case dominates the mean, so also look at the median.', key=True),
     fx('Little’s law for the team’s queue', 'L = &lambda; W', '6 new incidents a day, each open 2.5 days on average, means about 15 open at any time.'))}
<p>So always look at the middle one of the sorted values, the median, as well. Here it is 2.5 hours. If mean and median are far apart, there is one case that wants to tell you something. Here it says: we are good with laptops and mail and blind on our web servers.</p>
<p>The second card is Little&rsquo;s law. 6 new cases a day, each open for 2.5 days, makes 15 open cases at any time. If there are 40 on the board, then either more are coming in than you think, or they stay open for longer than you think.</p>
''', kw=['incident commander', 'scribe', 'communication', 'CERT-In 6 hours', 'GDPR article 33', '72 hours', 'NIS2', 'SEC 8-K', 'DPDP Act', 'chain of custody', 'timeline', 'Little law'])

K.lesson('lessons', 'Lessons learned and automation', f'''
<h3>Why the plate broke</h3>
<p>A plate falls down in the kitchen of a canteen. The cook shouts at the kitchen boy. The next day another plate falls down, but this time the kitchen boy quietly puts the pieces in the bin. The cook now believes that there is no problem any more.</p>
<p>In the canteen next door the cook asks why. Because the floor was wet. Why was it wet? Because the dishwasher is dripping. Since when? For three weeks, everybody knew. The dishwasher is repaired for 20 euros, and no more plates fall down.</p>
<p>This is what is meant by a blameless review. It is not politeness. It is the only way to get to hear about the dishwasher.</p>
{steps('The five whys for one incident', [
    'Ransomware encrypted the file server. Why did it get in? Through the company VPN.',
    'Why could it use the VPN? The VPN had a known flaw with a patch available for three weeks.',
    'Why was it not patched? The patch needed a reboot and nobody owned the device.',
    'Why did nobody own it? It was missing from the asset list.',
    'Fix: every device must have an owner in the asset list, and critical patches have a deadline that is tracked.'])}
<p>Read the steps as a chain. The first answer, &ldquo;through the VPN&rdquo;, would have led to a new VPN. The second, &ldquo;it was not patched&rdquo;, to an angry mail. Only the fourth, &ldquo;the device was not on any list&rdquo;, leads to something that prevents the next ten incidents as well, ones that have nothing to do with the VPN.</p>
<p>Stop when you have reached something that you can change. &ldquo;Because people make mistakes&rdquo; is always true and never helps.</p>
<h3>Lessons with a name and a date</h3>
<p>&ldquo;We should look at the backups some time&rdquo; is not a lesson. &ldquo;Farah restores a file from the backup every first Monday, starting on the 6th&rdquo; is one. At the next meeting you ask Farah. If a list of lessons has no names on it, the meeting was a nice conversation.</p>
<h3>What you do three times, a program does</h3>
{run('playbook')}
<p>Here the guide for a stolen password has been written down as data. Six steps, and the program goes through them: new password and all sessions ended, second factor set up, the forwarding rule deleted, the same mail fetched out of the other mailboxes, the false address blocked. The sixth step is a different one. There it says that a person should look through the logins of the last seven days.</p>
<p>At the end stands the most important line: 14 other people received the mail. A tired human would have been glad at this point that Meena is taken care of. The program has no tiredness and asks about the 14.</p>
<p>What do you give to the program and what not? Give it what can be undone and what has to be quick. Ending a session: if it was a mistake, Meena logs in again. Deleting a server: please ask first.</p>
''', kw=['lessons learned', 'blameless postmortem', 'five whys', 'root cause analysis', 'action items', 'SOAR', 'automation', 'playbook'])

K.lesson('versus', 'Response approaches compared', f'''
<h3>Your own ladder or the fire brigade</h3>
<p>A village can keep its own fire engine. Then there is somebody who knows every barn, and the engine stands around for 360 days. It can join up with the neighbouring villages. Then somebody is always on duty, but he does not know which gate jams. It can do nothing. That is the cheapest way until it burns.</p>
{versus('Who handles incidents', ['', 'In house team', 'Managed detection and response', 'Retainer with a specialist firm', 'Ad hoc, no plan'], [
    ['Knows your systems', 'Best', 'Medium', 'Low at first', 'Varies'],
    ['Available 24 hours', 'Costly to staff', 'Yes', 'Within agreed hours', 'No'],
    ['Deep forensic skill', 'Depends on hiring', 'Medium', 'High', 'Low'],
    ['Cost', 'High and fixed', 'Monthly fee', 'Yearly fee plus hours', 'Cheapest until the incident, then the most expensive']],
    'A common mix is a small in house team that owns the plan and the playbooks, managed detection for round the clock watching, and a retainer for the rare big incident.')}
<p>Go through the table by column. Your own people know the systems best, and round the clock they are expensive, because one post for 24 hours a day, seven days a week, needs at least five people. A service that watches is always awake and sees many customers, but asks at night &ldquo;is this server important?&rdquo;. A retainer with specialists is like the helicopter: rarely needed, and when it is, nothing else will do.</p>
<p>Read the bottom row of the last column too. No plan is the cheapest thing there is, until the day on which it becomes the most expensive.</p>
<p>Many companies mix. Two people inside who own the plan, a service for the nights, a contract for the big case. What nobody can buy is the sheet on the fridge. A stranger does not know which child must not have nuts.</p>
''', kw=['comparison', 'MDR', 'managed detection and response', 'retainer', 'cyber insurance', 'in house SOC'])

K.lesson('levels', 'From beginner to expert', f'''
<p>A child who has broken something learns first of all that it is all right to say so. That is the most important sentence of this whole chapter, and many grown up companies have not learnt it.</p>
{ladder(
    '<p>When something goes wrong with computers at school or work, tell an adult or the IT team quickly, and do not try to hide it. Fast reporting keeps the problem small.</p>',
    '<p>The NIST and SANS phases, triage by impact and urgency, containment versus eradication, exponential spread, RPO and RTO, 3 2 1 1 0 backups, legal deadlines, MTTD and Little’s law.</p>',
    '<p>Write and test playbooks, lead an incident call as commander, keep a defensible timeline, work with lawyers and insurers, and automate response steps with SOAR.</p>',
    '<p>Crisis management across countries and sectors, response to state sponsored intrusions, recovery engineering for very large estates, and research on automated containment that stays safe.</p>')}
{grow('Explain the phases of incident response and why reporting fast matters.',
      'Triage incidents, plan containment and work out recovery numbers.',
      'Lead a real incident from first alert to lessons learned.')}
<p>If you want to move from the second rung to the third, ask to be the one who writes things down at the next real incident. You sit in the middle of it, you hear every decision, and nobody expects you to touch anything.</p>
''', kw=['beginner', 'expert', 'incident commander', 'crisis management'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the bakery in Kutná Hora</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kutná Hora in Bohemia, Radka runs a bakery with four shops. One server in the back room holds the recipes, the orders of the hotels and the wages. In spring her daughter Ilona made her sit down for an hour with the shop managers. &ldquo;Imagine,&rdquo; Ilona had said, &ldquo;it is Friday, five in the evening, and the orders for Saturday are gone. Who does what?&rdquo; They laughed a lot. Then it turned out that nobody knew the telephone number of the man who had set up the server. Radka wrote a sheet and taped it to the inside of the flour cupboard.</p>
<p>In October, on a Friday, at a quarter to five, the woman from the shop at the market calls. The till is showing strange characters. Radka goes to the back room. The names of the files on the server are changing while she watches.</p>
<p>Her hand is already on the power cable. Then she sees the sheet. Line one: network cable, not power cable. She pulls the grey one. Then the grey ones of all four shops, by telephone, in the order on the sheet. That takes six minutes. Three of the seven tills are still clean.</p>
<p>Line two: call Matěj. He is the one from the exercise, the number is right. Line three: Zdeněk from the front writes down everything, with the time, on the back of an order pad. 16:47, till reports strange characters. 16:49, grey cable out.</p>
<p>Matěj arrives and Radka wants him to put everything back at once. The hotels need their rolls. He asks how it got in. Nobody knows. &ldquo;Then we will have it again on Monday,&rdquo; he says. They find it after an hour and a half: the remote access that the old supplier of the tills had never switched off, with the password that was on the sticker. Matěj closes it, looks for other accounts and finds one named <code>service2</code> that nobody has created.</p>
<p>In the meantime Ilona has gone to the savings bank. In the safe there, next to the deeds of the house, is a disk that she has exchanged every Sunday since spring. The last one is five days old. The second copy, the one that was always connected to the server, is encrypted as well.</p>
<p>Five days of orders are missing. Zdeněk rings up eleven hotels and asks. Nine have kept their own mail. At half past ten the first oven list is printed. On Saturday the rolls are forty minutes late.</p>
<p>On Sunday they sit together. Radka begins with the sentence that the woman from the market did everything right by calling at once. Then they write three lines, each with a name and a date. Ilona exchanges the disk every evening from now on. Matěj makes a list of every device and who looks after it. Radka writes to the tills supplier. And because wages were on the server, Radka calls the data protection office on Sunday afternoon, before the 72 hours are up.</p>
<p>The sheet in the flour cupboard has a second page now.</p>
<h3>A wrong belief: &ldquo;We are too small for that&rdquo;</h3>
<p>The program that found the bakery was not looking for a bakery. It was going through addresses, one after another, and trying the password from the sticker. It does not know who is behind it. It only finds out when it has encrypted the wages.</p>
<p>Small companies are often hit harder. They have no second server room and nobody on night duty. But they have one advantage: the whole company fits around one table. An exercise for four shops takes an hour and costs a tray of cake.</p>
<h3>What you should take with you</h3>
<ul><li>First stop it, then search, then repair, then learn. In this order.</li><li>Network cable, not power cable.</li><li>The minute counts more than the tool. Whoever sees it must be allowed to act.</li><li>A wall in the network helps on the night on which nobody is quick.</li><li>One backup where the same password does not reach it. And restore it once.</li><li>The report to the authority may be incomplete, but not late.</li><li>Ask why until you get to the dishwasher.</li></ul>
<p>Something for today: write a sheet for yourself. If your phone were gone in the next hour, whose number would you need, from which device would you lock it, and where are the backup codes? Write it by hand and put it where the phone is not.</p>
{recap([
    '<b>Incident response</b>: the planned way to find, stop, clean and learn. Event, alert, incident, breach. WannaCry and NotPetya 2017, Colonial 2021, AIIMS 2022.',
    '<b>Life cycle</b>: NIST SP 800-61 (prepare, detect and analyse, contain eradicate recover, post incident), Rev. 3 in 2025 maps to CSF 2.0. SANS PICERL.',
    '<b>Preparation and triage</b>: plan, roles, contacts, playbooks, tested backups. Priority = impact &times; urgency. Tabletop exercises.',
    '<b>Containment</b>: speed limits spread, segments cap it. Isolate, do not switch off, to keep memory evidence. Eradicate the root cause, rebuild, watch.',
    '<b>Backups</b>: RPO is data lost, RTO is time down. 3 2 1 1 0 with an offline or immutable copy. Test restores. Agencies advise against paying.',
    '<b>Communication</b>: commander, scribe, timeline, chain of custody. CERT-In 6 hours, GDPR 72 hours, NIS2 24 and 72 hours, SEC 4 business days, DPDP Act.',
    '<b>Lessons</b>: blameless review, five whys, owners and dates, SOAR playbooks.'],
    'Security Operations 1.3: digital forensics, collecting and reading evidence so it holds up.')}
{files('Three tasks: priority from impact and urgency, data lost for a backup schedule, and machines hit by a spreading infection.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which phase comes first in NIST SP 800-61?', ['Containment', 'Preparation', 'Recovery', 'Lessons learned'], 1, 'Before anything happens.', 'Plans, contacts, tools and tested backups are made ready first.')
K.quiz('e', 'What does RPO measure?', ['How long we are down', 'How much data, in time, we can afford to lose', 'The ransom amount', 'Number of servers'], 1, 'Recovery point.', 'Backups every 4 hours mean an RPO of up to 4 hours.')
K.quiz('e', 'Ransomware is found on a server. Why isolate it instead of pulling the power?', ['Pulling power is illegal', 'Memory holds evidence such as running malware and keys, which is lost when power goes', 'Isolation is slower', 'It saves electricity'], 1, 'Volatile evidence.', 'EDR isolation cuts the network but keeps the machine running.')
K.quiz('e', 'What does the 1 offline or immutable copy in 3 2 1 1 0 protect against?', ['Disk failure only', 'Attackers who delete or encrypt every backup they can reach', 'Slow networks', 'Bad passwords'], 1, 'Attackers hunt backups.', 'An offline or locked copy cannot be changed by the attacker.')
K.quiz('m', 'Why does containment come before eradication?', ['It is cheaper', 'First stop further harm, then take time to find every foothold', 'Eradication is optional', 'Regulators require it'], 1, 'Stop the bleeding.', 'Searching while the attacker still acts lets damage grow.')
K.quiz('m', 'Under the CERT-In directions of 2022, how soon must many incidents be reported?', ['72 hours', '6 hours', '30 days', '1 week'], 1, 'Six.', 'GDPR is 72 hours, CERT-In is 6 hours from noticing.')
K.quiz('m', 'What is a blameless review for?', ['Finding someone to fire', 'Fixing the system that allowed the incident, so people report mistakes openly', 'Avoiding meetings', 'Writing press releases'], 1, 'System, not person.', 'Fear of blame hides mistakes, and hidden mistakes return.')
K.quiz('m', 'A ransomware gang offers the key for payment. What do CISA, the FBI and CERT-In advise?', ['Always pay quickly', 'Do not pay: it funds crime, may not work and can break sanctions laws', 'Pay half', 'Pay only in cash'], 1, 'Do not pay.', 'Restore from clean backups wherever possible.')
K.quiz('m', 'What made Maersk’s recovery from NotPetya possible?', ['A new firewall', 'One domain controller in Ghana that was offline during the attack because of a power cut', 'Paying the ransom', 'Cloud backups only'], 1, 'Luck.', 'It held a clean copy of the account directory. Plan for offline copies on purpose.')
K.quiz('h', 'Detection times of 1.5, 2.5 and 192 hours. Why report the median as well as the mean?', ['The mean is always wrong', 'One very slow case pulls the mean far up, the median shows the typical case', 'Medians are required by law', 'They are the same'], 1, 'Outliers.', 'Mean 65.3 hours, median 2.5 hours. Both tell part of the story.')
K.quiz('h', 'Ransomware doubles the number of infected machines every 10 minutes. How long until 1 becomes 64?', ['64 minutes', '60 minutes', '6 minutes', '640 minutes'], 1, 'Six doublings.', '2<sup>6</sup> = 64, so 6 &times; 10 minutes.')
K.quiz('h', 'A US listed company decides on a Thursday that an incident is material. When is the Form 8-K due at the latest?', ['Friday', 'The next Wednesday', 'Thursday the week after', 'Monday'], 1, 'Four business days.', 'Friday, Monday, Tuesday, Wednesday.')
K.quiz('h', 'Why rebuild servers from known good images instead of only deleting the malware?', ['It is faster', 'A hidden foothold may remain, and a clean image removes everything the attacker changed', 'Images are free', 'Malware cannot be deleted'], 1, 'Trust.', 'Attackers often leave several back doors.')
K.quiz('x', 'In the style of a Stanford security exam: 6 new incidents arrive per day and each stays open 2.5 days on average. How many are open at a typical time?', ['2.4', '15', '8.5', '3.5'], 1, 'Little’s law.', 'L = &lambda; W = 6 &times; 2.5 = 15.')
K.quiz('x', 'In the style of an IIT Bombay question: with doubling time T, the latest containment time to stay under L infected machines from I<sub>0</sub> is', ['T &middot; L / I<sub>0</sub>', 'T &middot; log<sub>2</sub>(L / I<sub>0</sub>)', 'T<sup>2</sup>', 'L &minus; I<sub>0</sub>'], 1, 'Solve 2<sup>t/T</sup> = L / I<sub>0</sub>.', 'Take log base 2 of both sides and multiply by T.')

K.calc('e', 'Backups every 4 hours starting at 00:00. Ransomware hits at 15:30. Hours of work lost?', '3.5', 'Last backup before 15:30.', ['Backups at 00, 04, 08, 12, 16.', 'The last one before 15:30 is 12:00.', eq('15.5 &minus; 12 = 3.5 hours')], check=3.5)
K.calc('e', 'Impact 3 and urgency 2. What is the priority score?', '6', 'Multiply.', ['score = impact &times; urgency.', '3 &times; 2.', eq('6, which is P2')], check=6)
K.calc('e', 'Three incidents were contained in 2, 4 and 6 hours. Mean time to contain?', '4', 'Average.', ['Sum = 12 hours.', 'Three incidents.', eq('12 / 3 = 4 hours')], check=4)
K.calc('m', 'Infected machines double every 10 minutes from 1. How many after 60 minutes?', '64', 'Count the doublings.', ['60 / 10 = 6 doublings.', '2<sup>6</sup>.', eq('64 machines')], check=64)
K.calc('m', 'On the 4 by 6 grid, spreading one step a minute from a corner, how many machines are hit by minute 3?', '10', 'Count r + c &le; 3.', ['Row 0: 4 machines, row 1: 3.', 'Row 2: 2, row 3: 1.', eq('4 + 3 + 2 + 1 = 10')], check=10)
K.calc('m', 'Restore 4 TB at 400 MB per second. How many hours? Round to 2 decimals.', '2.78', 'Size over speed.', ['4 TB = 4000000 MB.', '4000000 / 400 = 10000 seconds.', eq('10000 / 3600 &asymp; 2.78 hours')], check=round(4e6 / 400 / 3600, 2))
K.calc('m', 'Availability target 99.9%. Allowed downtime per year in hours?', '8.76', '(1 &minus; A) &times; 8760.', ['1 &minus; 0.999 = 0.001.', 'A year has 8760 hours.', eq('0.001 &times; 8760 = 8.76 hours')], check=8.76)
K.calc('m', 'Downtime of 18 hours costs 500000 rupees an hour. Total cost in rupees?', '9000000', 'Multiply.', ['18 &times; 500000.', 'That is 90 lakh rupees.', eq('9000000')], check=9000000)
K.calc('m', 'An incident is noticed at 23:30. CERT-In needs a report within 6 hours. By what time (hours after midnight, as a decimal)?', '5.5', 'Add 6 hours.', ['23:30 plus 6 hours.', 'That passes midnight.', eq('05:30, that is 5.5')], check=5.5)
K.calc('h', 'Each of 200 staff clicks a phishing email with probability 0.03. Chance at least one clicks? Round to 4 decimals.', '0.9977', '1 &minus; (1 &minus; p)<sup>n</sup>.', ['Nobody clicks: 0.97<sup>200</sup>.', '0.97<sup>200</sup> &asymp; 0.002261.', eq('1 &minus; 0.002261 &asymp; 0.9977')], check=round(1 - 0.97 ** 200, 4))
K.calc('h', 'Ransomware ARO 0.5 a year. SLE falls from 20000000 to 4000000 rupees with immutable backups costing 3000000 a year. Net yearly benefit in rupees?', '5000000', 'ALE saved minus cost.', ['ALE before = 0.5 &times; 20000000 = 10000000.', 'ALE after = 0.5 &times; 4000000 = 2000000, saving 8000000.', eq('8000000 &minus; 3000000 = 5000000')], check=5000000)
K.calc('h', 'Decided material on a Thursday. Form 8-K due within 4 business days. Which day?', 'Wednesday', 'Skip the weekend.', ['Day 1 Friday.', 'Days 2, 3 and 4 are Monday, Tuesday and Wednesday.', eq('Wednesday')], check='Wednesday')
K.calc('x', 'Spread doubles every 10 minutes from 1 machine. Latest containment time, in minutes, to stay under 100 machines? Round to 2 decimals.', '66.44', 'T log<sub>2</sub>(L / I<sub>0</sub>).', ['Solve 2<sup>t/10</sup> = 100.', 't = 10 &times; log<sub>2</sub> 100.', eq('10 &times; 6.6439 &asymp; 66.44 minutes')], check=round(10 * math.log2(100), 2))
K.calc('x', '6 incidents arrive per day and each is open 2.5 days. Average number open (Little’s law)?', '15', 'L = &lambda; W.', ['&lambda; = 6 per day.', 'W = 2.5 days.', eq('L = 6 &times; 2.5 = 15')], check=15)

K.assign('priority_level', 'e', 'Priority from impact and urgency',
         '<p>Write <code>priority_level(impact, urgency)</code> where each is 1, 2 or 3. Multiply them. Return "P1" for 9, "P2" for 6, "P3" for 3 or 4, and "P4" for 1 or 2.</p>',
         '''
def priority_level(impact, urgency):
    # your code here
    pass
''', [('priority_level(3, 3)', 'P1'), ('priority_level(3, 2)', 'P2'), ('priority_level(2, 2)', 'P3'), ('priority_level(1, 3)', 'P3'), ('priority_level(1, 2)', 'P4')],
         '''
def priority_level(impact, urgency):
    score = impact * urgency
    if score >= 9:
        return "P1"
    if score >= 6:
        return "P2"
    if score >= 3:
        return "P3"
    return "P4"
''', 'Compute the score, then check from the highest level down.', '<p>Real teams add more inputs, such as whether personal data is involved, but the idea of a small fixed table stays the same, so everyone sorts alerts the same way.</p>')
K.assign('work_lost', 'm', 'Data lost for a backup schedule',
         '<p>Backups run at hour 0, every, 2 &times; every and so on. Write <code>work_lost(every, incident)</code> that returns the hours between the last backup at or before the incident hour and the incident, rounded to 2 decimals.</p>',
         '''
def work_lost(every, incident):
    # your code here
    pass
''', [('work_lost(4, 15.5)', 3.5), ('work_lost(24, 15.5)', 15.5), ('work_lost(1, 15.5)', 0.5), ('work_lost(12, 12)', 0.0), ('work_lost(5, 23)', 3.0)],
         '''
def work_lost(every, incident):
    last = 0
    while last + every <= incident:
        last += every
    return round(float(incident - last), 2)
''', 'Step forward through backup times while the next one is still at or before the incident.', '<p>The same answer comes from <code>incident % every</code>, the remainder after dividing. The loop shows the idea more plainly.</p>')
K.assign('machines_hit', 'h', 'Machines hit before containment',
         '<p>A grid has <code>rows</code> by <code>cols</code> machines. Infection starts at row 0, column 0 and each minute reaches the 4 neighbours of infected machines. If <code>wall</code> is a number w, machines in columns w and w + 1 cannot infect each other. Write <code>machines_hit(rows, cols, minutes, wall=None)</code> that returns how many machines are infected after the given minutes.</p>',
         '''
from collections import deque

def machines_hit(rows, cols, minutes, wall=None):
    # your code here
    pass
''', [('machines_hit(4, 6, 3)', 10), ('machines_hit(4, 6, 9)', 24), ('machines_hit(4, 6, 9, wall=2)', 12), ('machines_hit(1, 1, 5)', 1), ('machines_hit(3, 3, 0)', 1)],
         '''
from collections import deque

def machines_hit(rows, cols, minutes, wall=None):
    dist = {(0, 0): 0}
    queue = deque([(0, 0)])
    while queue:
        r, c = queue.popleft()
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            r2, c2 = r + dr, c + dc
            if not (0 <= r2 < rows and 0 <= c2 < cols):
                continue
            if wall is not None and {c, c2} == {wall, wall + 1}:
                continue
            if (r2, c2) not in dist:
                dist[(r2, c2)] = dist[(r, c)] + 1
                queue.append((r2, c2))
    count = 0
    for d in dist.values():
        if d <= minutes:
            count += 1
    return count
''', 'Breadth first search gives each machine the minute it is reached. Count those reached by the given minute.', '<p>Real networks are graphs, not grids, but the same search shows which machines an attacker can reach and how a segment wall changes that.</p>')

K.must('Incident response', 'Planned way to find, stop, clean and learn. Event, alert, incident, breach. WannaCry and NotPetya 2017 (Maersk about 45000 PCs), Colonial 2021, AIIMS Delhi 2022.')
K.must('Life cycle', 'NIST SP 800-61 Rev. 2: prepare, detect and analyse, contain eradicate recover, post incident. Rev. 3 (2025) maps to CSF 2.0. SANS PICERL. Contain before eradicate.')
K.must('Triage', 'Priority = impact &times; urgency (9 P1, 6 P2, 3 to 4 P3, 1 to 2 P4). Functional and information impact. P(at least one click) = 1 &minus; (1 &minus; p)<sup>n</sup>. Tabletop exercises.')
K.must('Containment', 'Speed and segments. I(t) = I<sub>0</sub> 2<sup>t/T</sup>, deadline t = T log<sub>2</sub>(L/I<sub>0</sub>). Isolate, keep power for memory evidence. Rebuild from clean images.')
K.must('Backups', 'RPO = data lost in time, RTO = time down &ge; size / speed. 3 2 1 1 0: offline or immutable copy, zero restore errors. Separate backup admin. Do not pay ransoms.')
K.must('Deadlines', 'CERT-In 6 hours. GDPR art. 33 72 hours. NIS2 24 h warning, 72 h notice, 1 month report. SEC 8-K 4 business days. DPDP Act: Board and people. Scribe timeline, chain of custody.')
K.must('Lessons', 'Blameless review within about 2 weeks, five whys, owners and dates. MTTD, MTTC, MTTR, look at median too. Little’s law L = &lambda;W. SOAR automates playbook steps.')

T = K.topic(
    slug='cy-incident', topic='cy-incident', step=(1, 'Detect, respond and investigate', 'cy-o1', 'How defenders watch logs and raise alerts, handle an incident step by step, and collect digital evidence that holds up.', 'Intermediate'),
    title='Incident response: from the first alert to lessons learned', short='Incident response', badge='1.2', minutes=75,
    lead='What a calm team does when something goes wrong: the NIST and SANS life cycles, triage by impact and urgency, why fast containment and network segments limit damage, backups against ransomware with RPO and RTO, the legal deadlines for reporting in India, the EU and the US, and blameless lessons learned with automated playbooks.',
    desc='incident response, NIST SP 800-61, SANS PICERL, preparation, triage, priority, impact, urgency, tabletop exercise, containment, isolation, EDR, segmentation, eradication, recovery, ransomware, WannaCry, NotPetya, Maersk, Colonial Pipeline, AIIMS, backups, RPO, RTO, 3-2-1-1-0, immutable backup, CERT-In 6 hours, GDPR 72 hours, NIS2, SEC 8-K, DPDP Act, chain of custody, MTTD, MTTR, Little law, blameless postmortem, five whys, SOAR playbook',
    summary='Response life cycle, triage, containment speed, backups with RPO and RTO, reporting deadlines and lessons learned.',
    keywords=['incident response', 'NIST 800-61', 'PICERL', 'triage', 'containment', 'ransomware', 'backups', 'RPO', 'RTO', 'CERT-In', 'GDPR'],
    recap='<p>Prepare before you need it, sort alerts by real harm, contain fast without losing evidence, restore from copies the attacker cannot touch, tell the right people on time, and learn without blame.</p>',
    added='2026-11-15')
