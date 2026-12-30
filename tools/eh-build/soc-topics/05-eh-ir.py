# SOC 2.1: incident response. Checked against NIST SP 800-61 Revision 3 (April 2025, incident response recommendations
# organised around the NIST Cybersecurity Framework 2.0 functions Govern, Identify, Protect, Detect, Respond and
# Recover) and the earlier Revision 2 lifecycle (preparation, detection and analysis, containment, eradication and
# recovery, post incident activity), the SANS PICERL steps, RFC 3227 on evidence collection and the order of
# volatility, the CISA federal incident response playbooks (2021), GDPR Article 33 (72 hours), the CERT-In directions
# of April 2022 (6 hours), the EU NIS2 Directive (24 hour early warning, 72 hour notification, one month final report),
# the US SEC rule requiring disclosure of material incidents within four business days (Form 8-K Item 1.05, from
# December 2023), and reporting on Norsk Hydro's response to the LockerGoga ransomware in March 2019.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-ir')
K = Kit()

K.code('severity', r'''
# Give each incident a priority from impact and urgency, so the right people are woken up (made up incidents)
IMPACT = {"one user": 1, "one team": 2, "whole company": 3}
URGENCY = {"contained": 1, "spreading slowly": 2, "spreading fast": 3}
incidents = [("lost laptop, encrypted", "one user", "contained"), ("phishing, 12 users", "one team", "spreading slowly"),
             ("ransomware on file server", "whole company", "spreading fast")]
for name, imp, urg in incidents:
    score = IMPACT[imp] * URGENCY[urg]
    level = "P1 call everyone now" if score >= 6 else "P2 respond within the hour" if score >= 3 else "P3 next working day"
    print(f"{name:28} impact {IMPACT[imp]} x urgency {URGENCY[urg]} = {score} -> {level}")
''')

K.code('timeline', r'''
# Build one timeline from logs written in different time zones, by converting everything to UTC (made up events)
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
raw = [("EDR", "2026-12-02 14:41:10", IST, "mass file renames on FS01"),
       ("VPN", "2026-12-02 08:55:02", timezone.utc, "sign in svc_backup from 203.0.113.7"),
       ("AD", "2026-12-02 14:32:40", IST, "svc_backup added to Domain Admins"),
       ("Email", "2026-12-01 21:03:00", timezone(timedelta(hours=-5)), "invoice email delivered to asha")]
events = []
for src, text, tz, what in raw:
    t = datetime.strptime(text, "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz).astimezone(timezone.utc)
    events.append((t, src, what))
for t, src, what in sorted(events):
    print(t.strftime("%Y-%m-%d %H:%M:%S UTC"), f"{src:5}", what)
''')

K.code('volatility', r'''
# Collect evidence in order of volatility (RFC 3227): the things that vanish first are collected first
evidence = [("disk image", 5), ("running processes and network connections", 2), ("memory (RAM)", 1),
            ("temporary files", 3), ("logs already sent to the SIEM", 6), ("cloud audit logs", 6), ("ARP and routing tables", 2)]
for i, (item, order) in enumerate(sorted(evidence, key=lambda e: e[1]), 1):
    print(f"{i}. {item}")
print("Write down who collected what, when, and where it is stored: that record is the chain of custody.")
''')

K.code('deadlines', r'''
# Legal reporting clocks start when you become aware. Work out each deadline (check the exact rules that apply to you)
from datetime import datetime, timedelta

aware = datetime(2026, 12, 2, 9, 30)          # when the organisation became aware, local time
clocks = [("CERT-In (India)", timedelta(hours=6)), ("NIS2 early warning (EU)", timedelta(hours=24)),
          ("GDPR supervisory authority (EU)", timedelta(hours=72)), ("NIS2 incident notification (EU)", timedelta(hours=72))]
for name, d in clocks:
    print(f"{name:34} by {(aware + d).strftime('%a %d %b %H:%M')}")
print("US SEC: 4 business days after deciding the incident is material, not after becoming aware.")
''')

K.code('metrics', r'''
# Incident metrics for a quarter: how fast did we detect, contain and recover? (made up incidents, hours)
incidents = [("phish-114", 0.5, 1.0, 8), ("laptop-77", 0.2, 0.5, 4), ("malware-12", 6.0, 9.0, 30), ("phish-119", 0.3, 0.8, 6)]
n = len(incidents)
print(f"mean time to detect:  {sum(i[1] for i in incidents) / n:.1f} h")
print(f"mean time to contain: {sum(i[2] for i in incidents) / n:.1f} h")
print(f"mean time to recover: {sum(i[3] for i in incidents) / n:.1f} h")
worst = max(incidents, key=lambda i: i[2])
print(f"slowest containment: {worst[0]} ({worst[2]} h) -> review that playbook first")
''')

PLAYBOOK = '''Playbook: suspected ransomware (short version)
Trigger:    EDR mass rename alert, decoy file touched, or a ransom note reported
Owner:      Incident commander on call (phone list in the printed IR binder)
First 15 minutes:
  1. Isolate affected devices from the EDR console. Do NOT power them off (memory is evidence).
  2. Disable accounts seen in the alert. Block any listed addresses at the firewall.
  3. Open a case, start the timeline, move the team to the backup chat channel.
First 4 hours:
  4. Find the first infected device and how it was reached. Check backups are untouched.
  5. Call legal, insurer and leadership. Start the regulator deadline clock.
Recovery:
  6. Rebuild from clean images, restore from offline backups, reset privileged passwords.
After:
  7. Blameless review within 2 weeks. Track every fix to closure.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why incident response is planned before it is needed', f'''
<h3>A child is lost at the funfair</h3>
<p>It is Saturday afternoon and the funfair is full. A father turns round, and his daughter is no longer there. He runs to the left. Then to the right. He calls out. He asks a stranger. He runs back to where he started, in case she has returned. After five minutes he has been everywhere and nowhere, and nobody else knows that he is looking.</p>
<p>At the same funfair there is a woman in a yellow vest who has worked there for years. When the father reaches her, she does not run at all. She asks three questions. What is she wearing, how old is she, where did you last see her. She speaks into her radio. At each of the four exits somebody now stands and looks out for a girl in a red jacket. Somebody else walks to the merry-go-round, because children nearly always go back to what they liked best. The father is told to stay at one spot, so that at least one of the two can be found.</p>
<p>The difference between the two is not that the woman cares more. It is that she thought about this afternoon in the spring, when no child was missing.</p>
<p>This is incident response. It is a plan for a bad day, written on a good one. An incident is anything that harms the information of a company or threatens to: a lost laptop, a stolen password, a program that locks files, a list of customers that has turned up somewhere it should not be.</p>
{risk('Without a plan, incidents last longer, evidence is lost, the wrong systems are switched off, legal deadlines are missed, and the same weakness is used again later.')}
{wwh('Incident response is the prepared process for detecting, containing, eradicating and recovering from security incidents, and learning from them.',
     'Speed and calm decisions limit damage, protect evidence and meet legal deadlines, and they only come from preparation.',
     'Write playbooks, keep contact lists offline, practise with tabletop exercises, collect evidence in the right order, communicate clearly, and review every incident without blame.')}
<h3>A factory that kept talking</h3>
<p>In March 2019 the aluminium company Norsk Hydro was hit by a program that locked its computers, on many sites in many countries. The company did three things that are still taught today. It went over to working by hand, with paper lists and people who still knew how. It did not pay, and restored its systems from backups. And it told everybody, its staff, its customers and the press, what was going on, day after day, including the things it did not know yet.</p>
<p>It was an expensive year for them. But nobody had to guess, and nobody had to invent the plan while the machines were standing still.</p>
{viz('ehir')}
<h3>The same accident twice</h3>
<p>In the animation you choose an incident and whether the team was prepared. Begin with the stolen password and a prepared team. Half an hour for finding out, half an hour for stopping it, two hours of cleaning up, four hours of watching carefully, one hour of talking about it. About eight hours altogether, and the next day is an ordinary one.</p>
<p>Now switch to &ldquo;Nothing prepared&rdquo;. It is the same email and the same password. But now somebody has to look for the telephone number of the person who can reset it. Nobody knows who may decide. The bars become long, and the last one, learning from it, disappears completely, because by then everybody is exhausted. That missing bar is the reason why the same thing will happen again in the autumn.</p>
''', kw=['incident response', 'IR', 'NIST SP 800-61 Rev 3', 'CSF 2.0', 'Norsk Hydro', 'LockerGoga', 'transparency', 'preparation'])

K.lesson('lifecycle', 'The lifecycle: from preparation to lessons learned', f'''
<h3>Water under the washing machine</h3>
<p>You come into the kitchen and there is water on the floor. What happens now is something you have probably done yourself, and it has six parts.</p>
<p>Before it ever happened, you knew where the tap for the water is. That was preparation. You look: is it the washing machine, or did somebody spill a glass? That is analysis. You turn off the tap, before you have understood everything. That is containment. Then you find the hose with the crack and change it. That is eradication. You mop up, dry the cupboard, and run the machine once while standing beside it. That is recovery. And in the evening you say, &ldquo;These hoses are nine years old, let us look at the one in the bathroom as well.&rdquo; That is learning from it.</p>
{table(['Phase', 'Key questions', 'Typical actions'], [
    ['Preparation', 'Who decides? Who do we call? What tools and backups do we have?', 'Playbooks, contact lists, logging, tested backups, exercises'],
    ['Detection and analysis', 'Is this real? How bad? What is affected?', 'Triage alerts, assign severity, start a timeline'],
    ['Containment', 'How do we stop it spreading without destroying evidence?', 'Isolate devices, disable accounts, block addresses'],
    ['Eradication', 'How did they get in, and is every foothold gone?', 'Remove malware and persistence, fix the entry point, reset credentials'],
    ['Recovery', 'How do we return to normal safely?', 'Restore from clean backups, rebuild, monitor closely'],
    ['Lessons learned', 'What should change so it does not happen again?', 'Blameless review, tracked fixes, updated playbooks']])}
<h3>The order that people get wrong</h3>
<p>Two mistakes are made again and again, and both of them can be seen in the kitchen.</p>
<p>The first is mopping before turning off the tap. In a company it looks like this: a server is infected, somebody restores it from last night&rsquo;s copy, and an hour later it is infected again, because the stolen password still works. Recovery came before eradication.</p>
<p>The second is changing the hose before turning off the tap. Somebody spends an hour finding out exactly how the intruder got in, and in this hour the intruder reaches six more computers. Understanding came before stopping.</p>
<p>In practice you will go round several times. You stop something, look more closely, discover a second computer, and stop that as well. The six words are not stairs that you climb once. They are more like a checklist that you keep in your hand.</p>
<p>There are two well known versions of this list. One comes from the American standards institute NIST, whose guide was renewed in April 2025. The other comes from the training organisation SANS and is remembered by its first letters, PICERL. The words differ slightly and the kitchen is the same.</p>
{run('severity')}
<h3>How loudly to shout</h3>
<p>Not every puddle is a flood. The program multiplies two numbers from 1 to 3. How bad would it be, and how fast does it have to be dealt with?</p>
<p>A lost laptop whose disk is encrypted gets 1 times 1. That is annoying, somebody has to order a new one, and it can wait until the next working day. An email with a false link that reached twelve people gets 2 times 2, so 4. Somebody deals with it within the hour. A locked file server gets 3 times 3, so 9. Now people are woken up.</p>
<p>The multiplication itself is simple. What makes it valuable is that it was agreed beforehand. At two in the morning nobody wants to think about whether they are allowed to call the managing director. The number says so, and nobody has to be brave.</p>
''', kw=['incident lifecycle', 'preparation', 'detection and analysis', 'containment', 'eradication', 'recovery', 'lessons learned', 'PICERL', 'SANS', 'severity', 'priority', 'triage'])

K.lesson('roles', 'Roles, communication and playbooks', f'''
<h3>The wedding cake falls down</h3>
<p>At a wedding the cake falls off the table, an hour before it is to be cut. In the kitchen there are nine people. If all nine of them shout ideas, then after half an hour there are nine ideas and no cake.</p>
<p>At a well-run party something else happens. One person says, &ldquo;I will take this.&rdquo; She does not bake. She stands in the middle and shares out the work. You two save what can be saved. You drive to the bakery in the next village. You go to the bride&rsquo;s mother and tell her, calmly, and nobody else says anything to the guests. And you write down what we have promised to whom.</p>
<p>These are precisely the roles in an incident. The one in the middle is the incident commander. She decides, and she does not touch a keyboard, because somebody who is deep in a log file no longer sees the whole room. The ones who save the cake are the technical leads. The one with the notepad is the scribe. The one who goes to the bride&rsquo;s mother is responsible for communication.</p>
<h3>The person with the notepad</h3>
<p>The scribe seems to be the least important, and people like to do without them. Then after three days nobody can remember whether the server was switched off before or after the password was changed. Every line needs a time, a name and a sentence. &ldquo;14:20, Ravi, disabled the account svc_backup.&rdquo; With this list you can write the report, answer the insurance company, and find out what took so long.</p>
{show('A short ransomware playbook', PLAYBOOK, {4: 'Isolate, do not switch off. Memory may hold keys and evidence.', 6: 'A backup channel in case email or chat is compromised.', 9: 'Legal deadlines can start within hours.', 13: 'Blameless means the review looks for causes, not people to punish.'}, 'text')}
<h3>A page that one can use at night</h3>
<p>Read the example through once as if it were ten past three and you had just been woken up. Line 4 says to isolate and not to switch off. A computer that is switched off forgets what was in its memory, and sometimes the very key that you need was there. Line 6 names a second way of talking to each other. If somebody is sitting in your mail system, then an email about how you intend to catch them is a gift. Line 9 reminds you that the lawyers have to be called within hours and not when everything is over. And line 13 has the word &ldquo;blameless&rdquo; in it, which comes up again later.</p>
<p>It is one page long. A plan of 80 pages is written in order to be shown to an auditor. A plan of one page is written in order to be used. Print it out and put it in a drawer, because on the day on which you need it, the place where it is stored may be exactly what has broken.</p>
''', kw=['incident commander', 'scribe', 'communications lead', 'legal', 'out of band communication', 'playbook', 'runbook', 'printed binder', 'blameless review'])

K.lesson('evidence', 'Evidence and timelines', f'''
<h3>Footprints in melting snow</h3>
<p>In the morning there are footprints in the garden. The sun is coming out. The broken window will still be broken this evening, and the witness next door will still live there tomorrow. The prints will be gone at eleven. So you photograph them first.</p>
<p>On a computer some traces melt faster than others. What is in the memory is gone the moment somebody pulls the plug. What is on the disk stays for days. What has already been sent to the central log collection stays for a year.</p>
{run('volatility')}
<h3>Seven traces, from fast to slow</h3>
<p>The list in the output has an order, and the order is the message. Memory at the top, then the running programs and open connections, down to the disk, and at the very bottom the things that are already lying somewhere safe. If you have only ten minutes, then you begin at the top.</p>
<p>This is why &ldquo;Have you tried switching it off and on again?&rdquo; is the worst possible advice on such a day. It is well meant and it is the sun on the snow.</p>
<h3>Who has had it in their hands</h3>
<p>The last line of the output speaks of the chain of custody. The term comes from the police. If a knife is to be shown in court, then it must be possible to say for every hour where it was and who had it. If there is a gap, then somebody can claim that it was exchanged.</p>
<p>For a copy of a disk it is the same. You write down when it was made, by whom, and where it lies. In addition you calculate its fingerprint, a hash, straight away. If somebody calculates it again two years later and gets the same value, then not a single character has changed. Most incidents never come before a court. But on the first day you do not know that yet.</p>
{run('timeline')}
<h3>Four lines that tell a story</h3>
<p>Look at the output. Four different systems have contributed, mail, VPN, the company directory and the monitoring of the computers. Each of them on its own is a small thing. One below the other they are a story.</p>
<p>At 02:03 Asha received an email with an invoice. At 08:55 the account for the backups logged in from outside. Seven and a half minutes later it was made an administrator of everything. And not quite nine minutes after that, files began to be renamed.</p>
<p>From the login to the damage it took 16 minutes. This is worth writing on the wall of any company that says, &ldquo;We look at the alerts once a day.&rdquo; And look at the gap between 02:03 and 08:55. Almost seven hours, about which you know nothing. How did somebody get from Asha&rsquo;s email to the password for the backup? The timeline does not only show you what you know. It shows you exactly where you have to go on looking.</p>
<p>All four times are in UTC. If one of the systems had written local time, then the administrator would have been appointed before the login, and you would have been searching in the wrong direction for a day.</p>
''', kw=['evidence', 'order of volatility', 'RFC 3227', 'memory capture', 'chain of custody', 'timeline', 'UTC', 'time zones', 'forensics'])

K.lesson('legal', 'Legal clocks and who to tell', f'''
<h3>The neighbours below</h3>
<p>Back to the water on the floor. While you are mopping, it is dripping through the ceiling at the neighbours&rsquo; below. Of course you can ring their bell when everything is dry and you know precisely what it was. But they would like to have known an hour ago, so that they could have carried their piano to one side.</p>
<p>This is what the laws on reporting are about. If data about people has been lost, then these people and the authorities should learn about it soon enough to be able to do something.</p>
{run('deadlines')}
<h3>Four clocks that run at the same time</h3>
<p>In the example somebody noticed the incident on Wednesday, 2 December, at 09:30. The first clock belongs to India. There many kinds of incidents have to be reported to CERT-In within six hours, so by 15:30 on the same day. The next one belongs to the European directive NIS2, an early warning within 24 hours. Then the data protection authority, 72 hours, so by Saturday. And in the last line there is a trap. In the case of the American stock exchange authority it is four working days, but they do not count from noticing. They count from the day on which the company decided that the matter is important for its shareholders.</p>
<p>Saturday is a day like any other for the 72 hours. The weekend does not stop this clock.</p>
<p>Two things follow from this. Firstly, write down the minute at which somebody first said, &ldquo;This is real.&rdquo; All the clocks depend on this minute. Secondly, the first report does not have to be complete. &ldquo;We noticed something, we are investigating, here is what we know&rdquo; is allowed and expected. People miss the deadline because they want to deliver a perfect report.</p>
{note('This chapter is not legal advice. Keep an up to date list of the reporting rules that apply to your organisation in the playbook, agreed with your legal team.', 'warn')}
<p>These rules are different in every country and for every branch, and they change. Which of them apply to you is decided by a lawyer and not by a course. Your task is to make sure that the lawyer finds out in the first hour.</p>
''', kw=['breach notification', 'GDPR 72 hours', 'CERT-In 6 hours', 'NIS2', '24 hours', 'SEC four business days', 'Form 8-K', 'regulators', 'legal team'])

K.lesson('improve', 'Lessons learned and measuring response', f'''
<h3>Monday, in front of the video</h3>
<p>A football team that has lost sits down in front of the video on Monday. The good trainer does not ask, &ldquo;Who let the goal in?&rdquo; Everybody saw that. The trainer stops the picture ten seconds earlier and asks, &ldquo;Why was there nobody standing here?&rdquo; Then it turns out that two players each believed that it was the other one&rsquo;s job.</p>
<p>This is meant by a blameless review. It is not politeness. If somebody has to be afraid of being the guilty one, then they will tell you a nice story, and you will repair something that was not broken. A person clicked on a link. All right. Why was one click enough to get as far as the backups? This question leads somewhere.</p>
{run('metrics')}
<h3>Three averages and one exception</h3>
<p>1.8 hours until it was noticed, 2.8 until it was stopped, 12 until everything was running again. These are averages, and with averages you should always look at the longest single value. The program does it for you. The case <code>malware-12</code> took nine hours to be stopped. If you take this one case out, then the picture looks quite different.</p>
<p>So you do not have a general problem with speed. You have one case in which something was stuck. Perhaps nobody was allowed to isolate the computer of a director. Find out this one thing, and you have done more than with ten resolutions to be faster.</p>
{steps('Running a tabletop exercise', ['Pick a realistic scenario, such as ransomware on a Friday evening.',
       'Invite decision makers, technical leads, legal and communications.',
       'Reveal the scenario in stages, with new facts every 15 minutes.',
       'Ask at each stage: who decides, what do we do, who do we tell.',
       'Record gaps, and turn each one into an action with an owner.'])}
<h3>Practising at a table</h3>
<p>Nobody has to break anything in order to practise. Six people sit round a table with coffee. One of them reads aloud: &ldquo;It is Friday, 17:40. A colleague calls and says that all of her files have strange names.&rdquo; Then everybody says what they would do now. After fifteen minutes the next sheet: &ldquo;A journalist is on the telephone.&rdquo;</p>
<p>It sounds like a game and it works uncannily well. After a quarter of an hour somebody says, &ldquo;We would call our service provider.&rdquo; &ldquo;What is the number?&rdquo; &ldquo;It is in the system.&rdquo; &ldquo;The system is locked.&rdquo; And everybody is quiet. This silence is the most valuable moment of the year. It cost you a pot of coffee.</p>
''', kw=['lessons learned', 'post incident review', 'blameless', 'actions', 'MTTD', 'MTTC', 'MTTR', 'tabletop exercise', 'drills', 'continuous improvement'])

K.lesson('setup', 'Setting it up: an IR kit for a small team', f'''
<h3>A drawer for the bad day</h3>
{setup('A starter incident response kit', [
    ['Contact list', 'Names, roles and phone numbers for IT, security, leadership, legal, insurer and key suppliers. Keep a printed copy.'],
    ['Playbooks', 'Start with four: lost device, phishing, account takeover and ransomware. One page each.'],
    ['Case tracking', 'A ticket queue, or an open source case tool such as TheHive in your lab, with a timeline field.'],
    ['Collection tools', 'Velociraptor or your EDR for remote collection, a memory capture tool approved by your team, and storage for evidence with access control.'],
    ['Backup channel', 'A chat workspace or phone bridge that does not depend on company sign in.'],
    ['Practice', 'One tabletop every quarter, and one backup restore test every quarter.']])}
<p>None of these things is expensive. The contact list takes an hour. It is worth putting private telephone numbers on it, because on such a day the company&rsquo;s telephone system may be down as well. Ask whether people agree to this, and update the list every quarter, since it becomes out of date faster than anything else in the drawer.</p>
{lab('Run a 45 minute tabletop with friends or classmates using the phishing scenario in this chapter’s animation. Use a timer, reveal one new fact every 10 minutes, and write a one page lessons learned report.')}
<h3>What to look out for in the lab</h3>
<p>When you play through it with friends, do not appoint anybody as the leader. Simply watch what happens. In most groups two people begin to decide different things after a few minutes. Then stop, choose one, and go on. After this experience nobody has to be convinced any more that there has to be one person in the middle.</p>
''', kw=['setup', 'IR kit', 'contact list', 'TheHive', 'case management', 'Velociraptor', 'memory capture', 'backup channel', 'tabletop'])

K.lesson('teams', 'Red, Blue and Purple in incident response', f'''
<h3>A test alarm that nobody announced</h3>
{teams('With written permission, provides realistic scenarios and agreed technical simulations for exercises, so the response team can practise against something close to the real thing.',
       'Owns the playbooks, runs the response, collects evidence, contains and recovers, and leads the lessons learned.',
       'Runs combined exercises where a simulated attack leads into a real response drill, and measures each phase against targets.')}
<p>The best exercise joins the two halves together. On a Tuesday morning, with written permission and with three people in the know, a harmless test file is placed on a computer in the test network which sets off an alert. Then everybody looks at the clock.</p>
<p>After four minutes the alert appears. After 31 minutes somebody opens it. After 38 they have understood that it is serious. Then it takes until 11:15 until the computer has been isolated, because the person who has the right to do this is in a meeting. The technology needed four minutes and the people two hours. Before the exercise the company had been planning to buy faster technology.</p>
<p>The result was a sheet of paper saying that the person on duty may isolate any computer except for eleven named ones, without asking. The next time it took nine minutes.</p>
{detect('Signs your IR process needs work', [
    ['People ask who is in charge during an incident', 'Exercise notes, incident chat', 'Name an incident commander rota'],
    ['Evidence lost because devices were switched off', 'Case notes', 'Update the playbook: isolate, do not power off'],
    ['Deadlines nearly missed', 'Case timeline', 'Start the legal clock in the first hour'],
    ['Same root cause appears twice', 'Incident history', 'Track lessons learned actions to closure'],
    ['Backups failed to restore', 'Restore tests', 'Test quarterly and fix before you need them']])}
''', kw=['red team', 'blue team', 'purple team', 'exercises', 'process gaps'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Report fast, isolate rather than power off, follow the playbook.</p>',
    '<p>The lifecycle, severity, timelines in UTC, order of volatility, a one page playbook.</p>',
    '<p>Incident commander role, evidence handling, legal clocks, lessons learned with tracked actions.</p>',
    '<p>Large incident leadership, crisis communications, regulator and law enforcement liaison, IR programme metrics.</p>')}
{grow('Explain the incident response lifecycle.', 'Write a playbook and run a tabletop.', 'Lead real incident response.')}
<h3>What does an hour cost</h3>
<p>A company with 200 employees cannot work for a while because its systems are down. An hour of work costs roughly 40 dollars per person. So one hour of standstill costs 8,000 dollars, only in wages, without the orders that go elsewhere.</p>
<p>Without preparation, let us say, it takes three days until everybody can work again, so 24 working hours. With a plan, a contact list and tested backups it takes one.</p>
{f"Without a plan: {200*40*24:,} dollars. With a plan: {200*40*8:,} dollars. Difference: {200*40*16:,} dollars"}
<p>Now put against it what the plan cost. Four exercises at a table a year with eight people for one hour, that is 32 hours, so 1,280 dollars. Two days for writing it, 640. Even if such a thing only happens every ten years, this is the best paid coffee round that the company has.</p>
<h3>A second example: the campsite on Lake Ohrid</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Lake Ohrid lies between mountains, and on summer evenings it is as smooth as a plate. Once or twice a year, though, a storm comes over the ridge within twenty minutes. The campsite of Biljana Stojanoska has 90 places, right by the water.</p>
<p>In her second summer such a storm came at night. &ldquo;I ran,&rdquo; says Biljana. She ran from tent to tent, shook them and shouted. After forty minutes she had been at about half of them. Somebody had started to carry children into the washhouse, somebody else had sent people to their cars, and the cars were standing under the poplars. A branch came down on an empty car. For two hours a family from Utrecht was missing, because they had driven to a hotel and had told nobody.</p>
<p>In October, when the place was empty, she sat down with her brother and the two helpers. She had made a list of the times, as far as anybody could remember them. &ldquo;We did not talk about who had done something stupid,&rdquo; she says. &ldquo;We would have been there until Christmas.&rdquo; They asked for each point why it had taken so long.</p>
<p>Now a sheet of paper hangs in the reception, laminated, with six lines on it. The first line says who decides, and it is whoever is on duty, even if it is a student in her first week. The second line says what the student has to look at: when the flag on the pier stands straight out, she sounds the horn. Not when she is sure. The third says where people go, to the stone barn, never to the cars. The helpers go along the rows with a list and tick people off. One of them only does that and does not carry a single bag, even if somebody asks. The fifth line contains three telephone numbers. And the last line says that the next morning at ten everybody drinks coffee together, with the list.</p>
<p>In the summer after that the horn sounded three times. Two of the storms went past. &ldquo;The guests grumbled a bit and got a schnapps,&rdquo; says Biljana. With the third one all of them were in the barn after eleven minutes, 212 people, and the list was complete after nineteen. In the morning there were seven crushed tents and a discussion about whether the barn needs a second lamp. It got one.</p>
<p>She hangs up the times of all the storms beside the sheet. 40 minutes and incomplete. 14. 12. 11. The student who had blown the horn for the first false alarm asked whether she should have waited. &ldquo;No,&rdquo; said Biljana. &ldquo;Taking it down again costs me a schnapps.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;In an emergency we will see what is to be done, we have good people.&rdquo; The father at the funfair was not a bad father. Under stress people do not think up anything new. They do what they have done before. If they have never done it before, then they run back and forth. Good people deserve to have practised it once on a quiet day.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of one bad day that could really happen to you. Your telephone is gone, for example, together with everything that is on it. Take a sheet of paper and write six lines. What do you do in the first ten minutes? Whom do you call, and where is the number if the telephone is gone? What do you lock first? How do you get back what was on it?</p>
<p>Then try out one single line of it. Log in from somebody else&rsquo;s computer and look for the place where you can lock your telephone from a distance. If it takes you longer than five minutes, then you have found out something today that would otherwise have cost you an afternoon full of fear.</p>
{recap([
    '<b>Why</b>: incidents are certain, preparation decides the outcome. Norsk Hydro 2019. NIST SP 800-61 Rev 3 (April 2025) ties IR to CSF 2.0.',
    '<b>Lifecycle</b>: prepare, detect and analyse, contain, eradicate, recover, learn. PICERL.',
    '<b>People</b>: incident commander, technical leads, scribe, communications, legal. Out of band communication. Printed playbooks.',
    '<b>Evidence</b>: order of volatility (RFC 3227), isolate do not power off, chain of custody, one UTC timeline.',
    '<b>Legal</b>: GDPR 72 h, CERT-In 6 h, NIS2 24 h and 72 h, SEC four business days after materiality. Legal team owns the list.',
    '<b>Improve</b>: blameless reviews, tracked actions, MTTD, MTTC, MTTR, tabletops and restore drills.'],
    'SOC 2.2: phishing response.')}
{files('Two tasks: a UTC timeline builder and a severity scorer.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What should you do with an infected laptop first?', ['Switch it off', 'Isolate it from the network, leaving it on', 'Throw it away', 'Reinstall Windows at once'], 1, 'Isolate.', 'Memory may hold evidence.')
K.quiz('e', 'What is a playbook?', ['A game', 'A short checklist for handling one kind of incident', 'A firewall rule', 'A log file'], 1, 'Checklist.', 'Keep a printed copy.')
K.quiz('e', 'What is the last phase of the incident lifecycle?', ['Detection', 'Lessons learned', 'Containment', 'Eradication'], 1, 'Learn.', 'It stops the same incident happening again.')
K.quiz('e', 'Why use phones or a separate chat during a big incident?', ['They are cheaper', 'The intruder may be reading company email', 'It is faster', 'Law requires it'], 1, 'Out of band.', 'Plan the backup channel in advance.')
K.quiz('m', 'What does the order of volatility tell you?', ['Which logs are loudest', 'To collect evidence that disappears fastest first, such as memory', 'Which team to call', 'Which backups to delete'], 1, 'RFC 3227.', 'Memory before disk.')
K.quiz('m', 'What is the chain of custody?', ['A firewall', 'A record of who collected, handled and stored each piece of evidence, and when', 'A backup', 'A password'], 1, 'Record.', 'Needed if evidence goes to court.')
K.quiz('m', 'Within how many hours does GDPR normally require reporting a personal data breach to the authority?', ['6', '24', '72', '168'], 2, 'Three days.', 'From becoming aware.')
K.quiz('m', 'Within how many hours do CERT-In’s 2022 directions require reporting?', ['6', '24', '48', '72'], 0, 'Very short.', 'One of the shortest deadlines in the world.')
K.quiz('m', 'What does blameless mean in a lessons learned review?', ['Nobody attends', 'Look for what made mistakes easy, not for people to punish', 'No notes are taken', 'Only managers speak'], 1, 'Causes, not culprits.', 'People share more when they feel safe.')
K.quiz('h', 'What changed in NIST SP 800-61 Revision 3?', ['It was withdrawn', 'Incident response is organised around the CSF 2.0 functions', 'It only covers ransomware', 'It removed recovery'], 1, 'April 2025.', 'Preparation and recovery link to Govern, Identify, Protect and Recover.')
K.quiz('h', 'Why build timelines in UTC?', ['It is shorter', 'Logs from different systems use different time zones', 'UTC is more secure', 'Only UTC is legal'], 1, 'One clock.', 'Convert everything before sorting.')
K.quiz('h', 'What does an incident commander do?', ['Writes code', 'Makes decisions and coordinates everyone during the incident', 'Talks to the press only', 'Restores backups only'], 1, 'Leads.', 'Technical leads do the hands on work.')
K.quiz('x', 'When does the US SEC four business day clock start?', ['When the attack begins', 'When the company determines the incident is material', 'When the press reports it', 'After recovery'], 1, 'Materiality.', 'Form 8-K Item 1.05.')
K.quiz('x', 'What made Norsk Hydro’s 2019 response a widely praised example?', ['Paying quickly', 'Manual operations, no ransom, restore from backups and open communication', 'Hiding the attack', 'Turning off the internet for a year'], 1, 'Transparency.', 'Daily public updates built trust.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An incident was noticed at 09:30. CERT-In allows 6 hours. By what hour must it be reported (24 hour clock, whole hours and minutes as hhmm)?', '1530', '09:30 + 6 h.', ['Start: 09:30.', 'Add 6 hours.', eq('15:30')], check=1530)
K.calc('e', 'Impact 3 times urgency 2 gives what score?', '6', '3 &times; 2.', ['Impact: 3.', 'Urgency: 2.', eq('6, a P1')], check=6)
K.calc('e', 'A phishing incident took 0.5 + 0.5 + 2 + 4 + 1 hours across phases. Total?', '8', 'Add them.', ['0.5 + 0.5 = 1.', '1 + 2 + 4 + 1 = 8.', eq('8 hours')], check=8)
K.calc('m', '14:41 IST is what time in UTC? IST is UTC + 5:30. Give hhmm.', '911', '14:41 &minus; 5:30.', ['14:41 &minus; 5 h = 09:41.', '09:41 &minus; 30 min = 09:11.', eq('09:11 UTC')], check=911)
K.calc('m', 'Mean time to contain for incidents taking 1.0, 0.5, 9.0 and 0.8 hours?', '2.825', 'Sum / 4.', ['Sum: 11.3.', '/ 4.', eq('2.825 hours')], check=2.825)
K.calc('m', 'Awareness on Wednesday 09:30. GDPR allows 72 hours. On which day must the report be made? Answer the number of days after Wednesday.', '3', '72 / 24.', ['72 hours = 3 days.', 'Wednesday plus 3 days is Saturday.', eq('3 days later, Saturday 09:30')], check=3)
K.calc('h', 'Ransomware recovery without preparation took 240 hours, with preparation 48. How many days were saved?', '8', '(240 &minus; 48) / 24.', ['Saved hours: 192.', '/ 24.', eq('8 days')], check=8)
K.calc('h', 'Downtime costs 50,000 per hour. Preparation cut an incident from 396 hours to 79 hours. How much was saved?', '15850000', '(396 &minus; 79) &times; 50,000.', ['Hours saved: 317.', '&times; 50,000.', eq('15,850,000')], check=(396 - 79) * 50000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('utctimeline', 'e', 'A UTC timeline builder',
         '<p>Write <code>timeline(events)</code>. Each event is (text_time, offset_minutes, what), where text_time looks like <code>"2026-12-02 14:41"</code> and offset_minutes is the source’s offset from UTC (330 for IST, &minus;300 for US Eastern). Return a list of (utc_text, what) sorted by time, with utc_text in the same format.</p>',
         '''
from datetime import datetime, timedelta

def timeline(events):
    # your code here
    pass
''', [('timeline([("2026-12-02 14:41", 330, "b"), ("2026-12-02 08:55", 0, "a")])', [('2026-12-02 08:55', 'a'), ('2026-12-02 09:11', 'b')]),
      ('timeline([("2026-12-01 21:03", -300, "x")])', [('2026-12-02 02:03', 'x')]),
      ('timeline([])', [])],
         '''
from datetime import datetime, timedelta

def timeline(events):
    out = []
    for text, off, what in events:
        t = datetime.strptime(text, "%Y-%m-%d %H:%M") - timedelta(minutes=off)
        out.append((t, what))
    return [(t.strftime("%Y-%m-%d %H:%M"), w) for t, w in sorted(out)]
''', 'Subtract the offset to reach UTC, sort, then format.', '<p>Every investigation starts with a single, correct timeline.</p>')
K.assign('sevscore', 'm', 'A severity scorer',
         '<p>Write <code>priority(impact, urgency)</code> where both are 1, 2 or 3. Multiply them. Return <code>"P1"</code> for 6 or more, <code>"P2"</code> for 3 to 5, otherwise <code>"P3"</code>.</p>',
         '''
def priority(impact, urgency):
    # your code here
    pass
''', [('priority(3, 3)', 'P1'), ('priority(2, 3)', 'P1'), ('priority(1, 3)', 'P2'), ('priority(1, 2)', 'P3')],
         '''
def priority(impact, urgency):
    s = impact * urgency
    return "P1" if s >= 6 else "P2" if s >= 3 else "P3"
''', 'Compute the product, then compare with the thresholds from largest to smallest.', '<p>Clear priorities decide who is woken up at night.</p>')

K.must('Why', 'Incidents are certain, preparation decides outcomes. Norsk Hydro 2019. NIST SP 800-61 Rev 3 (April 2025) built on CSF 2.0.')
K.must('Lifecycle', 'Prepare, detect and analyse, contain, eradicate, recover, lessons learned (PICERL). Severity from impact and urgency.')
K.must('People and playbooks', 'Incident commander, leads, scribe, communications, legal. Out of band channel. One page playbooks, printed.')
K.must('Evidence', 'Order of volatility (RFC 3227), isolate not power off, chain of custody, UTC timeline.')
K.must('Legal and learning', 'GDPR 72 h, CERT-In 6 h, NIS2 24 h and 72 h, SEC 4 business days after materiality. Blameless reviews, tracked actions, tabletops, restore drills.')

T = K.topic(
    slug='eh-ir', topic='eh-ir', step=(2, 'Responding', 'eh-s2', 'Handling incidents from first alert to lessons learned: response playbooks, phishing and ransomware.', 'Security operations'),
    title='Incident response: the lifecycle, playbooks, evidence, legal clocks and lessons learned', short='Incident response', badge='2.1', minutes=85,
    lead='How defenders handle an incident calmly: NIST SP 800-61 Rev 3 and the lifecycle, severity, roles and out of band communication, playbooks, evidence and timelines, legal reporting clocks, and blameless lessons learned.',
    desc='incident response, NIST SP 800-61 Rev 3, CSF 2.0, PICERL, playbook, runbook, incident commander, severity, order of volatility, RFC 3227, chain of custody, timeline, GDPR 72 hours, CERT-In 6 hours, NIS2, SEC 8-K, Norsk Hydro, tabletop exercise, blameless review',
    summary='Why IR is planned, the lifecycle, roles and playbooks, evidence and timelines, legal clocks, lessons learned, an IR kit and team roles.',
    keywords=['incident response', 'playbook', 'NIST SP 800-61', 'order of volatility', 'breach notification', 'tabletop exercise'],
    recap='<p>Prepare playbooks and contacts, triage by impact and urgency, isolate rather than power off, collect evidence in order, start legal clocks early, and learn without blame.</p>',
    added='2026-12-02')
