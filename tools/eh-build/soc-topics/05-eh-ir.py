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
{talk('Sooner or later every organisation has a security incident: a lost laptop, a stolen password, malware, a data leak or ransomware. Incident response is the planned way of handling it: find out what happened, stop it spreading, remove it, recover, and learn. The plan matters most before the incident, because in a crisis people do what they have practised. Norsk Hydro, a large aluminium company, was hit by the LockerGoga ransomware in March 2019. It switched many plants to manual operation, refused to pay, restored from backups, and gave open updates to the public and its staff throughout. It is still cited as an example of calm, transparent response. NIST updated its incident response guide in April 2025 as SP 800-61 Revision 3, which links response to the whole Cybersecurity Framework 2.0, because good response depends on governance, preparation and recovery as much as on the response team itself.')}
{risk('Without a plan, incidents last longer, evidence is lost, the wrong systems are switched off, legal deadlines are missed, and the same weakness is used again later.')}
{wwh('Incident response is the prepared process for detecting, containing, eradicating and recovering from security incidents, and learning from them.',
     'Speed and calm decisions limit damage, protect evidence and meet legal deadlines, and they only come from preparation.',
     'Write playbooks, keep contact lists offline, practise with tabletop exercises, collect evidence in the right order, communicate clearly, and review every incident without blame.')}
{viz('ehir')}
''', kw=['incident response', 'IR', 'NIST SP 800-61 Rev 3', 'CSF 2.0', 'Norsk Hydro', 'LockerGoga', 'transparency', 'preparation'])

K.lesson('lifecycle', 'The lifecycle: from preparation to lessons learned', f'''
{talk('Most guides describe the same cycle. NIST’s earlier Revision 2 named four phases: preparation, detection and analysis, containment eradication and recovery, and post incident activity. SANS teaches six steps, often remembered as PICERL: preparation, identification, containment, eradication, recovery and lessons learned. Revision 3 keeps these activities but places them inside the CSF 2.0 functions, so preparation lives in Govern, Identify and Protect, and recovery in Recover. Whatever names you use, the phases overlap in real incidents, and you may loop back to analysis many times as you learn more.')}
{table(['Phase', 'Key questions', 'Typical actions'], [
    ['Preparation', 'Who decides? Who do we call? What tools and backups do we have?', 'Playbooks, contact lists, logging, tested backups, exercises'],
    ['Detection and analysis', 'Is this real? How bad? What is affected?', 'Triage alerts, assign severity, start a timeline'],
    ['Containment', 'How do we stop it spreading without destroying evidence?', 'Isolate devices, disable accounts, block addresses'],
    ['Eradication', 'How did they get in, and is every foothold gone?', 'Remove malware and persistence, fix the entry point, reset credentials'],
    ['Recovery', 'How do we return to normal safely?', 'Restore from clean backups, rebuild, monitor closely'],
    ['Lessons learned', 'What should change so it does not happen again?', 'Blameless review, tracked fixes, updated playbooks']])}
{run('severity')}
''', kw=['incident lifecycle', 'preparation', 'detection and analysis', 'containment', 'eradication', 'recovery', 'lessons learned', 'PICERL', 'SANS', 'severity', 'priority', 'triage'])

K.lesson('roles', 'Roles, communication and playbooks', f'''
{talk('Clear roles stop confusion. An incident commander makes decisions and keeps everyone on track. Technical leads investigate and act. A scribe records every decision and action with the time. A communications lead handles staff, customers and the press, and legal and privacy advisers handle regulators and contracts. Communicate out of band when systems may be compromised: use phones or a separate chat, not the company email the intruder might read. A playbook is a short, practical checklist for one kind of incident, and a runbook gives the detailed technical steps for one task, such as isolating a device. Keep printed copies, because during a big incident the wiki may be down too.')}
{show('A short ransomware playbook', PLAYBOOK, {4: 'Isolate, do not switch off. Memory may hold keys and evidence.', 6: 'A backup channel in case email or chat is compromised.', 9: 'Legal deadlines can start within hours.', 13: 'Blameless means the review looks for causes, not people to punish.'}, 'text')}
''', kw=['incident commander', 'scribe', 'communications lead', 'legal', 'out of band communication', 'playbook', 'runbook', 'printed binder', 'blameless review'])

K.lesson('evidence', 'Evidence and timelines', f'''
{talk('Evidence answers what happened, and it may be needed later by insurers, regulators or courts. Collect the most volatile evidence first, because it disappears soonest: memory and running processes before files on disk, and files on disk before old archives. This is called the order of volatility, described in RFC 3227. Isolate a device rather than switching it off, so memory survives. Record every item you collect, who collected it, when, how and where it is stored: that record is the chain of custody. Build one timeline in UTC from every source, because logs from different systems often use different time zones.')}
{run('volatility')}
{run('timeline')}
''', kw=['evidence', 'order of volatility', 'RFC 3227', 'memory capture', 'chain of custody', 'timeline', 'UTC', 'time zones', 'forensics'])

K.lesson('legal', 'Legal clocks and who to tell', f'''
{talk('Many laws require organisations to report certain incidents quickly. Under the EU GDPR, a personal data breach must normally be reported to the supervisory authority within 72 hours of becoming aware of it. In India, CERT-In’s 2022 directions require many kinds of cyber incidents to be reported within 6 hours of noticing them. The EU NIS2 Directive asks covered organisations for an early warning within 24 hours, a notification within 72 hours and a final report within a month. In the United States, listed companies must disclose material incidents within four business days of deciding they are material. These rules change and depend on your sector and country, so the legal team owns this list, but the incident team must start the clock and give them facts quickly.')}
{run('deadlines')}
{note('This chapter is not legal advice. Keep an up to date list of the reporting rules that apply to your organisation in the playbook, agreed with your legal team.', 'warn')}
''', kw=['breach notification', 'GDPR 72 hours', 'CERT-In 6 hours', 'NIS2', '24 hours', 'SEC four business days', 'Form 8-K', 'regulators', 'legal team'])

K.lesson('improve', 'Lessons learned and measuring response', f'''
{talk('The lessons learned meeting is where incidents turn into improvements. Hold it within a couple of weeks, invite everyone involved, and keep it blameless, which means asking what made the mistake easy rather than who made it. Write down what went well, what did not, and concrete actions with owners and dates. Track metrics over time, such as mean time to detect, contain and recover, and the number of actions still open. Practise between incidents with tabletop exercises, where the team talks through a realistic scenario around a table, and with technical drills such as restoring a server from backup.')}
{run('metrics')}
{steps('Running a tabletop exercise', ['Pick a realistic scenario, such as ransomware on a Friday evening.',
       'Invite decision makers, technical leads, legal and communications.',
       'Reveal the scenario in stages, with new facts every 15 minutes.',
       'Ask at each stage: who decides, what do we do, who do we tell.',
       'Record gaps, and turn each one into an action with an owner.'])}
''', kw=['lessons learned', 'post incident review', 'blameless', 'actions', 'MTTD', 'MTTC', 'MTTR', 'tabletop exercise', 'drills', 'continuous improvement'])

K.lesson('setup', 'Setting it up: an IR kit for a small team', f'''
{setup('A starter incident response kit', [
    ['Contact list', 'Names, roles and phone numbers for IT, security, leadership, legal, insurer and key suppliers. Keep a printed copy.'],
    ['Playbooks', 'Start with four: lost device, phishing, account takeover and ransomware. One page each.'],
    ['Case tracking', 'A ticket queue, or an open source case tool such as TheHive in your lab, with a timeline field.'],
    ['Collection tools', 'Velociraptor or your EDR for remote collection, a memory capture tool approved by your team, and storage for evidence with access control.'],
    ['Backup channel', 'A chat workspace or phone bridge that does not depend on company sign in.'],
    ['Practice', 'One tabletop every quarter, and one backup restore test every quarter.']])}
{lab('Run a 45 minute tabletop with friends or classmates using the phishing scenario in this chapter’s animation. Use a timer, reveal one new fact every 10 minutes, and write a one page lessons learned report.')}
''', kw=['setup', 'IR kit', 'contact list', 'TheHive', 'case management', 'Velociraptor', 'memory capture', 'backup channel', 'tabletop'])

K.lesson('teams', 'Red, Blue and Purple in incident response', f'''
{teams('With written permission, provides realistic scenarios and agreed technical simulations for exercises, so the response team can practise against something close to the real thing.',
       'Owns the playbooks, runs the response, collects evidence, contains and recovers, and leads the lessons learned.',
       'Runs combined exercises where a simulated attack leads into a real response drill, and measures each phase against targets.')}
{detect('Signs your IR process needs work', [
    ['People ask who is in charge during an incident', 'Exercise notes, incident chat', 'Name an incident commander rota'],
    ['Evidence lost because devices were switched off', 'Case notes', 'Update the playbook: isolate, do not power off'],
    ['Deadlines nearly missed', 'Case timeline', 'Start the legal clock in the first hour'],
    ['Same root cause appears twice', 'Incident history', 'Track lessons learned actions to closure'],
    ['Backups failed to restore', 'Restore tests', 'Test quarterly and fix before you need them']])}
''', kw=['red team', 'blue team', 'purple team', 'exercises', 'process gaps'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows to report incidents quickly and not to switch off an infected device. A student writes a playbook and runs a tabletop. A professional handles real incidents and leads reviews. An expert runs incident response for large, complex organisations and works with regulators, insurers and law enforcement.')}
{ladder(
    '<p>Report fast, isolate rather than power off, follow the playbook.</p>',
    '<p>The lifecycle, severity, timelines in UTC, order of volatility, a one page playbook.</p>',
    '<p>Incident commander role, evidence handling, legal clocks, lessons learned with tracked actions.</p>',
    '<p>Large incident leadership, crisis communications, regulator and law enforcement liaison, IR programme metrics.</p>')}
{grow('Explain the incident response lifecycle.', 'Write a playbook and run a tabletop.', 'Lead real incident response.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
