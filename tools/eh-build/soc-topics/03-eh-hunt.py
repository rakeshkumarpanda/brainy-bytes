# SOC 1.3: threat hunting. Checked against the PEAK threat hunting framework from Splunk's SURGe team (2023:
# hypothesis driven, baseline and model assisted hunts, each in Prepare, Execute and Act phases), the Sqrrl hunting
# loop and Hunting Maturity Model (HMM0 to HMM4), Mandiant M-Trends 2024 (global median dwell time of 10 days in
# 2023), Microsoft's May 2023 report on Volt Typhoon and the joint CISA advisory AA24-038A (February 2024) on living
# off the land in critical infrastructure, the osquery and Velociraptor documentation, and ATT&CK entries T1059,
# T1071, T1547 and T1078.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-hunt')
K = Kit()

K.code('regular', r'''
# Hunting for regular check ins: very even gaps between connections look automated (made up proxy times, seconds)
import statistics

flows = {("LAPTOP-22", "updates.vendor.example"): [0, 3600, 7300, 10800, 14500],
         ("LAPTOP-31", "cdn.newsite.example"): [0, 300, 601, 899, 1200, 1501, 1800, 2099],
         ("LAPTOP-40", "mail.company.example"): [0, 40, 400, 410, 2000, 2600]}
for (host, dest), times in flows.items():
    gaps = [b - a for a, b in zip(times, times[1:])]
    mean, sd = statistics.mean(gaps), statistics.pstdev(gaps)
    cv = sd / mean                                   # coefficient of variation: small means very regular
    flag = "LOOK CLOSER" if cv < 0.1 and len(gaps) >= 5 else ""
    print(f"{host} -> {dest:24} gaps ~{mean:5.0f}s  cv {cv:.2f}  {flag}")
print("Updaters are regular too, so a low cv is a lead to check, not proof. LAPTOP-22 has too few gaps to judge.")
''')

K.code('first_seen', r'''
# Domains seen today that no computer in the company ever contacted before (made up DNS data)
history = {"office.example", "updates.vendor.example", "mail.company.example", "news.example"}
today = [("PC-1", "office.example"), ("PC-2", "news.example"), ("PC-3", "q7x-cdn.example"),
         ("PC-3", "q7x-cdn.example"), ("PC-9", "newpartner.example"), ("PC-4", "office.example")]
new = {}
for host, dom in today:
    if dom not in history:
        new.setdefault(dom, set()).add(host)
for dom, hosts in sorted(new.items()):
    print(f"first seen: {dom:20} from {sorted(hosts)} -> check who owns it and when it was registered")
''')

K.code('odd_hours', r'''
# Built in admin tools run outside working hours or by unusual accounts (made up process events)
ADMIN_TOOLS = {"wmic.exe", "ntdsutil.exe", "netsh.exe", "psexec.exe"}
events = [("09:15", "it_ravi", "DC01", "netsh.exe"), ("03:02", "svc_backup", "DC01", "ntdsutil.exe"),
          ("14:40", "it_meena", "SRV07", "wmic.exe"), ("03:05", "svc_backup", "DC01", "netsh.exe"),
          ("11:00", "asha", "PC-12", "chrome.exe")]
for t, user, host, image in events:
    if image in ADMIN_TOOLS:
        hour = int(t[:2])
        odd = hour < 7 or hour >= 20
        svc = user.startswith("svc_")
        why = ", ".join(w for w, on in (("outside hours", odd), ("service account", svc)) if on)
        print(f"{t} {user:10} {host:6} {image:13} {'REVIEW: ' + why if why else 'normal'}")
''')

K.code('pairs', r'''
# Long tail of parent and child process pairs across the fleet: the rarest pairs are where hunts start (made up counts)
from collections import Counter

pairs = Counter({("explorer.exe", "chrome.exe"): 41200, ("explorer.exe", "outlook.exe"): 9800,
                 ("services.exe", "svchost.exe"): 88000, ("winword.exe", "splwow64.exe"): 310,
                 ("excel.exe", "cmd.exe"): 2, ("w3wp.exe", "cmd.exe"): 1, ("svchost.exe", "taskhostw.exe"): 5200})
total = sum(pairs.values())
for (parent, child), n in sorted(pairs.items(), key=lambda kv: kv[1])[:2]:
    print(f"{parent:13} -> {child:13} {n:6} times ({n / total:.5%})  <- rare, investigate")
print("A web server process (w3wp.exe) starting cmd.exe is a well known warning sign.")
''')

K.code('hunt_metrics', r'''
# Measure the hunting programme by what it improves, not by how many intruders it finds (made up quarter)
hunts = [("lotl admin tools", "incident", 1), ("regular check ins", "hygiene", 1), ("autostart entries", "hygiene", 1),
         ("rare parent child", "none", 0), ("new domains", "detection", 2), ("odd sign in times", "detection", 1)]
new_rules = sum(r for _, outcome, r in hunts if outcome in ("detection", "incident"))
improved = sum(1 for _, outcome, _ in hunts if outcome != "none")
print(f"hunts: {len(hunts)}, hunts that improved something: {improved}, new detection rules: {new_rules}")
print(f"incidents found: {sum(1 for _, o, _ in hunts if o == 'incident')}")
''')

KQL = '''// Microsoft Defender XDR advanced hunting (KQL): rare parent and child pairs in the last 7 days
DeviceProcessEvents
| where Timestamp > ago(7d)
| summarize Count = count(), Devices = dcount(DeviceName) by InitiatingProcessFileName, FileName
| where Count < 5
| order by Count asc'''

OSQ = '''-- osquery: autostart entries on this machine, then stack the results from all machines in Fleet or the SIEM
SELECT name, path, source, status FROM startup_items;
-- Linux: services enabled at boot
SELECT id, description, unit_file_state FROM systemd_units WHERE unit_file_state = 'enabled';'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why hunt when you already have alerts', f'''
{talk('Alerts only catch what someone already wrote a rule for. Threat hunting is the proactive search for intruders that slipped past every rule. A hunter starts with an idea, called a hypothesis, about what an intruder might be doing, then searches the data to prove or disprove it. Time matters: Mandiant’s M-Trends 2024 report put the global median dwell time, the time from break in to discovery, at 10 days in 2023, and some intruders stay for years. The Volt Typhoon case shows why hunting matters most when attackers avoid malware. In May 2023 Microsoft reported, and in February 2024 US agencies warned in advisory AA24-038A, that this group had hidden inside critical infrastructure networks for a long time using mostly tools already present on Windows systems. Rules looking for malware saw little. Hunters looking at how normal tools were being used, by whom and when, could find it.')}
{risk('Intruders who avoid known malware and use normal tools can stay hidden for weeks or years, quietly collecting credentials and data, unless someone actively looks for them.')}
{wwh('Threat hunting is a planned, hypothesis led search for signs of intrusion that existing alerts missed.',
     'Rules only find known patterns, and careful intruders use normal tools that rarely trigger alerts.',
     'Pick hypotheses from threat intelligence and ATT&CK, search with SIEM queries, osquery and stacking, and turn every hunt into new rules, hygiene fixes or incidents.')}
{viz('ehhunt')}
''', kw=['threat hunting', 'proactive', 'hypothesis', 'dwell time', 'M-Trends 2024', 'Volt Typhoon', 'AA24-038A', 'living off the land', 'critical infrastructure'])

K.lesson('frameworks', 'How hunts are organised: PEAK and the hunting loop', f'''
{talk('Good hunts follow a plan. The classic hunting loop has four stages: form a hypothesis, investigate with tools, find patterns, and inform and improve your defences. The PEAK framework from Splunk’s SURGe team, published in 2023, splits every hunt into Prepare, Execute and Act with Knowledge, and names three kinds of hunt. Hypothesis driven hunts test a specific idea. Baseline hunts, also called exploratory hunts, learn what normal looks like and search for what does not fit. Model assisted hunts use statistics or machine learning to point at unusual activity. Whatever framework you use, write down the hypothesis, data, queries, findings and outcome, so the next person can repeat or improve the hunt.')}
{table(['Kind of hunt', 'Starts from', 'Example'], [
    ['Hypothesis driven', 'A specific idea from threat intelligence or ATT&CK', 'Is anyone using admin tools from service accounts at night'],
    ['Baseline (exploratory)', 'Learning normal and looking for outliers', 'Which autostart entries exist on only one or two computers'],
    ['Model assisted', 'Statistics or machine learning', 'Which connections are far more regular than human browsing']])}
{steps('A hunt, step by step', ['Prepare: choose the hypothesis, the ATT&CK techniques, the data you need and how long to spend.',
       'Check the data exists and is complete for the time range.',
       'Execute: run queries, stack and compare, follow leads, and keep notes.',
       'Act: open an incident for anything harmful, fix hygiene issues, and write new detection rules.',
       'Record the hunt: hypothesis, queries, results and lessons, so it can be repeated or automated.'])}
''', kw=['PEAK framework', 'SURGe', 'hypothesis driven', 'baseline hunt', 'model assisted hunt', 'hunting loop', 'Sqrrl', 'documentation', 'hunt plan'])

K.lesson('techniques', 'Core hunting techniques', f'''
{talk('A handful of simple techniques find most of what hunters find. Stacking counts how often each value appears and looks at the rare ones. First seen looks for things that appear for the very first time, such as a new domain or a new service. Time of day analysis looks for activity at hours when people are not working. Regularity analysis looks for connections that happen on a precise timer, because people are irregular and software is not. And relationship analysis follows parents, children, accounts and hosts to see how events connect.')}
{run('pairs')}
{run('first_seen')}
{run('regular')}
{run('odd_hours')}
{eq('coefficient of variation = standard deviation / mean')}
''', kw=['stacking', 'long tail', 'first seen', 'time of day', 'beaconing', 'regularity', 'coefficient of variation', 'parent child', 'relationship analysis', 'outliers'])

K.lesson('tools', 'Hunting tools and queries', f'''
{talk('Hunters use whatever tool can search the data quickly. In a SIEM that means KQL, SPL or Elastic queries. In an EDR it usually means an advanced hunting console. osquery and Velociraptor ask questions of live computers, which helps when the SIEM does not hold the data you need. Notebooks, such as Jupyter with Python and pandas, are useful for model assisted hunts and for keeping a record of your steps.')}
{show('Rare parent and child pairs in Microsoft Defender XDR', KQL, {2: 'Process creation events from every onboarded device.', 3: 'Only the last 7 days.', 4: 'Count each parent and child pair, and on how many devices.', 5: 'Keep only the rare ones.'}, 'text')}
{show('Autostart entries with osquery', OSQ, {2: 'Everything set to start automatically on this machine.', 4: 'Enabled systemd services on Linux.'}, 'sql')}
''', kw=['KQL', 'advanced hunting', 'Defender XDR', 'SPL', 'osquery', 'Velociraptor', 'Jupyter', 'pandas', 'notebooks', 'DeviceProcessEvents'])

K.lesson('outcomes', 'Turning hunts into lasting improvements', f'''
{talk('A hunt that finds no intruder is not wasted. It may reveal missing logs, old software, risky settings or a normal baseline worth recording. The most valuable outcome is often a new detection rule, so the same search runs automatically from now on and the hunter can move on to the next idea. Measure a hunting programme by what it improves, not only by intruders found, because a well defended network should not have many intruders to find.')}
{run('hunt_metrics')}
{table(['Outcome', 'Example', 'Value'], [
    ['Incident', 'Admin tool run at 03:00 from a service account', 'Stops a real intrusion'],
    ['New detection rule', 'Rare parent and child pair saved as a Sigma rule', 'Automatic from now on'],
    ['Hygiene fix', 'Old remote support tool removed', 'Smaller attack surface'],
    ['Visibility gap', 'No DNS logs from one office', 'Better data for every future hunt'],
    ['Baseline', 'Known good autostart list', 'Makes future anomalies obvious']])}
{table(['Hunting Maturity Model level', 'What it looks like'], [
    ['HMM0 Initial', 'Relies on automated alerts only'],
    ['HMM1 Minimal', 'Searches for indicators from threat intelligence'],
    ['HMM2 Procedural', 'Follows hunting procedures written by others'],
    ['HMM3 Innovative', 'Creates new hunting procedures'],
    ['HMM4 Leading', 'Automates successful hunts into detections']])}
''', kw=['hunt outcomes', 'detection rules', 'hygiene', 'visibility gaps', 'baseline', 'Hunting Maturity Model', 'HMM', 'metrics'])

K.lesson('detect', 'Hunting ideas mapped to ATT&CK', f'''
{detect('Starter hypotheses', [
    ['Built in admin tools run by service accounts or at night', 'Process events, EDR', 'Confirm with the account owner, open an incident if unexplained'],
    ['Connections on a precise timer to a new domain', 'Proxy and DNS logs', 'Identify the program, remove if unapproved'],
    ['Autostart entries on only one or two computers', 'osquery, Sysmon 12 and 13', 'Check each, record a baseline'],
    ['Accounts signing in at unusual times or from new places', 'Identity logs', 'Confirm with the user and their manager'],
    ['Web server processes starting shells', 'Process events on servers', 'Treat as urgent']])}
{attck([
    ['Command and scripting interpreter (T1059)', 'Hunt: rare parent and child pairs, odd command lines.'],
    ['Application layer protocol (T1071)', 'Hunt: regular check ins, first seen domains.'],
    ['Boot or logon autostart execution (T1547)', 'Hunt: stacked autostart entries.'],
    ['Valid accounts (T1078)', 'Hunt: unusual times, places and hosts for each account.']])}
''', kw=['hunting hypotheses', 'T1059', 'T1071', 'T1547', 'T1078', 'service accounts', 'web shells'])

K.lesson('setup', 'Setting it up: a first hunt in your lab', f'''
{setup('Your first documented hunt', [
    ['Data', 'Use the Wazuh or Elastic lab from chapter 1.1 with Sysmon from Identity 2.2, collecting for at least a few days of normal use.'],
    ['Write the plan', 'In a notebook or a text file: hypothesis, ATT&CK technique, data sources, time range and a time limit of two hours.'],
    ['Stack', 'Query process creation events and count each parent and child pair. Note the ten rarest.'],
    ['Check each one', 'Is it a known program? Who ran it? Does its timing make sense?'],
    ['Live questions', 'Use osqueryi on a lab machine to check startup items and listening ports.'],
    ['Act', 'Write one Sigma rule from what you learned, using chapter 1.2.'],
    ['Record', 'Save the plan, queries, results and the new rule together.']])}
{lab('In your lab, add a harmless scheduled task that runs notepad.exe every five minutes. Then hunt for it without looking at the task list: find it through regular timing in process events, and through stacking of autostart and scheduled task entries. Remove it afterwards.')}
''', kw=['setup', 'first hunt', 'hunt plan', 'stacking', 'osqueryi', 'scheduled task', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in hunting', f'''
{teams('With written permission, leaves agreed, harmless traces in a test environment, such as a scheduled task or an unusual login time, without telling hunters where.',
       'Hunters plan and run hunts, record everything, and hand findings to incident response, detection engineering and IT.',
       'Uses red team exercises and threat reports as a source of hypotheses, checks whether hunters found the planted traces, and improves data sources where they could not.')}
''', kw=['red team', 'blue team', 'purple team', 'hunt exercises'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the difference between waiting for alerts and hunting. A student stacks data and writes a hunt plan. A professional runs regular hunts and turns them into rules. An expert builds a hunting programme with models, notebooks and automation, and teaches others.')}
{ladder(
    '<p>What hunting is, dwell time, why hypotheses matter.</p>',
    '<p>Stacking, first seen, time of day, regularity, a documented hunt.</p>',
    '<p>PEAK hunts every week, KQL or SPL fluency, osquery and Velociraptor, rules from every hunt.</p>',
    '<p>Model assisted hunting, hunting programme metrics, HMM4 automation, sharing hunts with the community.</p>')}
{grow('Explain why hunting finds what alerts miss.', 'Plan and run a hunt.', 'Lead a hunting programme.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: rules catch only known patterns. Median dwell time 10 days in 2023 (M-Trends 2024). Volt Typhoon used built in tools.',
    '<b>Organise</b>: the hunting loop and PEAK: hypothesis driven, baseline and model assisted hunts, Prepare, Execute, Act.',
    '<b>Techniques</b>: stacking, first seen, time of day, regularity (coefficient of variation), relationships.',
    '<b>Tools</b>: SIEM queries, EDR advanced hunting, osquery, Velociraptor, notebooks.',
    '<b>Outcomes</b>: incidents, new rules, hygiene fixes, visibility gaps, baselines. Measure improvements, not only intruders found.'],
    'SOC 1.4: deception and honeypots.')}
{files('Two tasks: a regularity scorer and a first seen finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is threat hunting?', ['Waiting for alerts', 'A proactive search for intruders that existing alerts missed', 'Buying tools', 'Deleting logs'], 1, 'Proactive.', 'It starts from a hypothesis.')
K.quiz('e', 'What is dwell time?', ['Office hours', 'Time from break in to discovery', 'Download speed', 'Lunch break'], 1, 'Hidden time.', 'Hunting tries to shorten it.')
K.quiz('e', 'What does a hunt start with?', ['A hypothesis about what an intruder might be doing', 'A reboot', 'A new laptop', 'A password reset'], 0, 'An idea.', 'Then the data proves or disproves it.')
K.quiz('e', 'Is a hunt that finds no intruder wasted?', ['Yes', 'No, it can find gaps, old software and baselines', 'Only on Mondays', 'Always'], 1, 'Still useful.', 'And may become a rule.')
K.quiz('m', 'What does stacking look for?', ['The most common values', 'Rare values that appear on few machines', 'Bigger files', 'New users'], 1, 'Long tail.', 'Rare is not always bad, but worth a look.')
K.quiz('m', 'Why look for very regular connection times?', ['People are very regular', 'Software on a timer is regular, people are not', 'It is faster', 'Firewalls need it'], 1, 'Automation.', 'Measured with the coefficient of variation.')
K.quiz('m', 'What are the three kinds of hunt in PEAK?', ['Red, blue, purple', 'Hypothesis driven, baseline and model assisted', 'Small, medium, large', 'Daily, weekly, monthly'], 1, 'PEAK.', 'From Splunk SURGe, 2023.')
K.quiz('m', 'What did Volt Typhoon mostly rely on?', ['Custom malware only', 'Tools already present on systems, living off the land', 'USB sticks', 'Phone calls'], 1, 'Built in tools.', 'Hunting how tools are used helps here.')
K.quiz('m', 'What is the best outcome of a successful hunt?', ['A report nobody reads', 'A new detection rule so it runs automatically', 'Deleting logs', 'A new laptop'], 1, 'Automate.', 'The hunter can move on.')
K.quiz('h', 'What does a web server process starting cmd.exe suggest?', ['Normal browsing', 'A possible web shell, treat as urgent', 'A printer', 'An update'], 1, 'Server spawning a shell.', 'A classic rare pair.')
K.quiz('h', 'At HMM4 in the Hunting Maturity Model, what happens?', ['No hunting', 'Successful hunts are automated into detections', 'Only indicators are searched', 'Hunts are outsourced'], 1, 'Leading.', 'HMM0 relies only on alerts.')
K.quiz('h', 'What should every hunt record?', ['Only the result', 'Hypothesis, data, queries, findings and outcome', 'Nothing', 'Only the hunter’s name'], 1, 'Repeatable.', 'Others can repeat or improve it.')
K.quiz('x', 'What median dwell time did M-Trends 2024 report for 2023?', ['1 day', '10 days', '100 days', '1 year'], 1, 'Days.', 'It has fallen a lot over the past decade.')
K.quiz('x', 'Which joint US advisory described Volt Typhoon in February 2024?', ['AA24-038A', 'MS17-010', 'CVE-2024-3094', 'RFC 6238'], 0, 'AA prefix.', 'It included hunting guidance.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A hunt plan allows 2 hours. The hunter spent 95 minutes. How many minutes are left?', '25', '120 &minus; 95.', ['2 hours = 120 minutes.', 'Minus 95.', eq('25 minutes')], check=25)
K.calc('e', 'Of 6 hunts, 5 improved something. What percent?', '83', '5 / 6.', ['5 / 6 = 0.833.', 'As a percent.', eq('&asymp; 83%')], check=round(5 / 6 * 100))
K.calc('e', 'A pair appears 2 times in 144,513 process starts. About how many per 100,000?', '1.38', '2 / 144,513 &times; 100,000.', ['2 / 144,513 = 0.0000138.', '&times; 100,000.', eq('&asymp; 1.38')], check=round(2 / 144513 * 100000, 2))
K.calc('m', 'Gaps of 300, 301, 298, 301, 300 seconds. What is the mean?', '300', 'Sum / 5.', ['Sum: 1,500.', 'Count: 5.', eq('300 seconds')], check=300)
K.calc('m', 'If the standard deviation is 1.1 seconds and the mean is 300, what is the coefficient of variation, to 4 decimals?', '0.0037', '1.1 / 300.', ['Divide.', '1.1 / 300 = 0.003667.', eq('&asymp; 0.0037')], check=round(1.1 / 300, 4))
K.calc('m', 'Dwell time drops from 10 days to 4 days. By what percent?', '60', '(10 &minus; 4) / 10.', ['Drop: 6 days.', '6 / 10.', eq('60%')], check=60)
K.calc('h', 'A team runs 2 hunts a week, and 1 in 4 hunts produces a new rule. How many new rules in a 52 week year?', '26', '2 &times; 52 / 4.', ['Hunts: 104.', 'A quarter of them.', eq('26 rules')], check=26)
K.calc('h', 'A hunter reviews the 5 rarest parent and child pairs every working day. How many reviews in a month of 20 working days?', '100', '5 &times; 20.', ['Per day: 5.', 'Days: 20.', eq('100 checks')], check=100)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cvscore', 'e', 'A regularity scorer',
         '<p>Write <code>cv(times)</code>. times is a sorted list of connection times in seconds with at least 3 entries. Compute the gaps between neighbours and return their population standard deviation divided by their mean, rounded to 3 decimals.</p>',
         '''
import statistics

def cv(times):
    # your code here
    pass
''', [('cv([0, 300, 600, 900])', 0.0), ('cv([0, 100, 300])', 0.333), ('cv([0, 10, 20, 40])', 0.354)],
         '''
import statistics

def cv(times):
    gaps = [b - a for a, b in zip(times, times[1:])]
    return round(statistics.pstdev(gaps) / statistics.mean(gaps), 3)
''', 'zip(times, times[1:]) gives neighbour pairs.', '<p>Low values mean very regular timing, a classic hunting lead.</p>')
K.assign('firstseen', 'm', 'A first seen finder',
         '<p>Write <code>first_seen(history, today)</code>. history is a set of domains. today is a list of (host, domain). Return a dict mapping each domain not in history to a sorted list of the distinct hosts that contacted it.</p>',
         '''
def first_seen(history, today):
    # your code here
    pass
''', [('first_seen({"a.example"}, [("h1", "a.example"), ("h2", "b.example"), ("h1", "b.example")])', {'b.example': ['h1', 'h2']}),
      ('first_seen({"a.example"}, [("h1", "a.example")])', {}),
      ('first_seen(set(), [("h2", "x.example"), ("h2", "x.example")])', {'x.example': ['h2']})],
         '''
def first_seen(history, today):
    out = {}
    for host, dom in today:
        if dom not in history:
            out.setdefault(dom, set()).add(host)
    return {d: sorted(h) for d, h in out.items()}
''', 'Collect hosts in sets first, then sort them at the end.', '<p>First seen domains are one of the most productive daily hunts.</p>')

K.must('Why', 'Alerts catch only known patterns. Median dwell 10 days in 2023 (M-Trends 2024). Volt Typhoon used built in tools, AA24-038A.')
K.must('Organise', 'Hunting loop and PEAK: hypothesis driven, baseline, model assisted. Prepare, Execute, Act. Record everything.')
K.must('Techniques', 'Stacking, first seen, time of day, regularity with coefficient of variation, relationships between processes, accounts and hosts.')
K.must('Tools', 'SIEM queries, EDR advanced hunting KQL, osquery, Velociraptor, notebooks.')
K.must('Outcomes', 'Incidents, new rules, hygiene fixes, visibility gaps, baselines. Hunting Maturity Model HMM0 to HMM4.')

T = K.topic(
    slug='eh-hunt', topic='eh-hunt', step=(1, 'Seeing and detecting', 'eh-s1', 'Collecting logs in a SIEM, writing detection rules with Sigma, hunting for threats and setting traps with deception.', 'Security operations'),
    title='Threat hunting: hypotheses, PEAK, stacking, regular check ins and turning hunts into detections', short='Threat hunting', badge='1.3', minutes=80,
    lead='How defenders search for intruders that alerts missed: dwell time and living off the land, the hunting loop and PEAK, stacking, first seen, time of day and regularity, hunting queries, and turning every hunt into an improvement.',
    desc='threat hunting, hypothesis, PEAK, hunting loop, Hunting Maturity Model, dwell time, M-Trends, Volt Typhoon, living off the land, stacking, first seen, beaconing, coefficient of variation, KQL advanced hunting, osquery, Velociraptor',
    summary='Why hunt, frameworks, core techniques, tools and queries, outcomes, starter hypotheses, a first lab hunt and team roles.',
    keywords=['threat hunting', 'PEAK', 'stacking', 'dwell time', 'living off the land', 'hypothesis'],
    recap='<p>Start from a written hypothesis, search with stacking, first seen, timing and relationships, record everything, and turn each hunt into a rule, a fix or an incident.</p>',
    added='2026-12-02')
