# SOC 1.2: detection engineering with Sigma. Checked against the Sigma specification and the SigmaHQ rule repository
# (YAML rules with title, id, status, logsource, detection, condition, falsepositives and level, value modifiers such
# as contains, startswith, endswith, all and re, created by Florian Roth and Thomas Patzke), pySigma and sigma-cli
# (sigma convert with a target and a processing pipeline, backends installed as plugins), David Bianco's Pyramid of
# Pain (2013), MITRE ATT&CK Navigator, the ATT&CK v18 move to detection strategies, Atomic Red Team for lab testing,
# the elastic/detection-rules project as an example of detection as code, and FireEye's December 2020 publication of
# countermeasure rules on GitHub after the theft of its red team tools.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-sigma')
K = Kit()

K.code('sigma_match', r'''
# A tiny Sigma style matcher: selection and not filter, with endswith and contains modifiers (made up events)
rule = {
    "selection": {"ParentImage|endswith": ["\\WINWORD.EXE", "\\EXCEL.EXE"],
                  "Image|endswith": ["\\powershell.exe", "\\cmd.exe"]},
    "filter": {"CommandLine|contains": ["\\ApprovedAddin\\"]},
}

def field_ok(event, key, values):
    field, _, mod = key.partition("|")
    v = event.get(field, "").lower()
    tests = {"endswith": v.endswith, "contains": lambda s: s in v, "": lambda s: v == s}
    return any(tests[mod](x.lower()) for x in values)        # a list means OR

def block_ok(event, block):
    return all(field_ok(event, k, vals) for k, vals in block.items())   # keys mean AND

events = [
    {"ParentImage": "C:\\Program Files\\Office\\WINWORD.EXE", "Image": "C:\\Windows\\powershell.exe", "CommandLine": "powershell -w hidden"},
    {"ParentImage": "C:\\Program Files\\Office\\EXCEL.EXE", "Image": "C:\\Windows\\cmd.exe", "CommandLine": "cmd /c C:\\ApprovedAddin\\sync.bat"},
    {"ParentImage": "C:\\Windows\\explorer.exe", "Image": "C:\\Windows\\powershell.exe", "CommandLine": "powershell"},
]
for e in events:
    hit = block_ok(e, rule["selection"]) and not block_ok(e, rule["filter"])
    print(f"{e['ParentImage'].split(chr(92))[-1]:12} -> {e['Image'].split(chr(92))[-1]:15} {'ALERT' if hit else 'no alert'}")
''')

K.code('convert', r'''
# What a Sigma converter does: turn one rule into each SIEM's own query language (simplified)
selection = {"ParentImage|endswith": ["\\WINWORD.EXE", "\\EXCEL.EXE"], "Image|endswith": ["\\powershell.exe", "\\cmd.exe"]}

def splunk(sel):
    parts = []
    for key, vals in sel.items():
        field = key.split("|")[0]
        parts.append("(" + " OR ".join(f'{field}="*{v}"' for v in vals) + ")")
    return " ".join(parts)

def kql(sel):
    parts = []
    for key, vals in sel.items():
        field = key.split("|")[0]
        parts.append("(" + " or ".join(f'{field} endswith @"{v}"' for v in vals) + ")")
    return "DeviceProcessEvents | where " + " and ".join(parts)

print("Splunk:", splunk(selection))
print("KQL:   ", kql(selection))
print("Real tools: sigma convert -t splunk -p sysmon rule.yml (pySigma does the field mapping for you)")
''')

K.code('rule_tests', r'''
# Detection as code: every rule ships with test events that must and must not alert (made up tests)
def rule(e):
    return e["parent"].lower().endswith(("winword.exe", "excel.exe")) and e["child"].lower().endswith(("powershell.exe", "cmd.exe"))

must_alert = [{"parent": "WINWORD.EXE", "child": "powershell.exe"}, {"parent": "excel.exe", "child": "CMD.EXE"}]
must_not = [{"parent": "explorer.exe", "child": "powershell.exe"}, {"parent": "WINWORD.EXE", "child": "splwow64.exe"}]
fails = 0
for e in must_alert:
    if not rule(e):
        fails += 1
        print("FAIL should alert:", e)
for e in must_not:
    if rule(e):
        fails += 1
        print("FAIL should not alert:", e)
print(f"{len(must_alert) + len(must_not)} tests, {fails} failures -> {'ready to deploy' if fails == 0 else 'fix before deploying'}")
''')

K.code('coverage', r'''
# Which ATT&CK techniques have at least one tested rule? (made up rule list)
priority = {"T1566.001": "Phishing attachment", "T1059.001": "PowerShell", "T1003.001": "LSASS memory",
            "T1021.001": "Remote desktop", "T1486": "Data encrypted for impact", "T1078": "Valid accounts",
            "T1053.005": "Scheduled task", "T1070.001": "Clear event logs"}
rules = [("office_child_script", "T1566.001", True), ("ps_encoded", "T1059.001", True), ("lsass_access", "T1003.001", False),
         ("log_cleared", "T1070.001", True), ("mass_rename", "T1486", True)]
tested = {tech for _, tech, ok in rules if ok}
for tech, name in priority.items():
    mark = "covered" if tech in tested else "untested rule" if any(t == tech for _, t, _ in rules) else "GAP"
    print(f"{tech:10} {name:26} {mark}")
print(f"tested coverage: {len(tested)}/{len(priority)} = {len(tested) / len(priority):.0%}")
''')

K.code('lifecycle', r'''
# Rules age. Decide what to do with each one from its numbers (made up statistics for the last 90 days)
rules = [("office_child_script", 12, 11, 20), ("ps_encoded", 640, 6, 45), ("old_vpn_rule", 0, 0, 400),
         ("log_cleared", 3, 3, 30)]   # name, alerts, true alerts, days since last test
for name, alerts, true, last_test in rules:
    precision = true / alerts if alerts else 0
    if last_test > 180:
        plan = "re-test in the lab or retire"
    elif alerts > 100 and precision < 0.05:
        plan = f"tune: only {precision:.0%} of alerts were real"
    else:
        plan = "keep"
    print(f"{name:20} alerts {alerts:4}, real {true:3} -> {plan}")
''')

SIGMA = '''title: Office Application Starting a Script Engine
id: 7f3b6c2e-1a4d-4e8a-9b21-5c6d7e8f9a01
status: test
description: Detects Word or Excel starting PowerShell or cmd, common after a harmful document is opened.
references:
    - https://attack.mitre.org/techniques/T1566/001/
author: Brainy Bytes (teaching example)
date: 2026-12-02
tags:
    - attack.initial-access
    - attack.t1566.001
    - attack.execution
    - attack.t1059.001
logsource:
    category: process_creation
    product: windows
detection:
    selection:
        ParentImage|endswith:
            - '\\WINWORD.EXE'
            - '\\EXCEL.EXE'
        Image|endswith:
            - '\\powershell.exe'
            - '\\cmd.exe'
    filter_approved:
        CommandLine|contains: '\\ApprovedAddin\\'
    condition: selection and not filter_approved
falsepositives:
    - Old business add ins that start scripts. Add them to the filter after review.
level: high'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why detection engineering matters', f'''
{talk('A SIEM is only as good as its rules. Detection engineering is the craft of writing, testing, deploying and improving those rules, much like software engineering. Two ideas guide it. The first is the Pyramid of Pain, published by David Bianco in 2013. It ranks what a rule can match, from file hashes at the bottom, which an attacker can change in seconds, up to behaviour at the top, which forces the attacker to change how they work. The second is sharing. In December 2020, after attackers stole FireEye’s internal red team tools, FireEye published hundreds of detection rules on GitHub so that every defender could spot those tools if they were misused. Sigma, the subject of this chapter, makes that kind of sharing easy, because one rule can be converted for almost any SIEM.')}
{risk('Without good rules, a SIEM collects data but finds nothing. Rules that match only hashes or addresses stop working as soon as an attacker changes them, and untested rules may never fire at all.')}
{wwh('Detection engineering is writing, testing and maintaining detection rules as carefully as code.',
     'Attackers change cheap indicators quickly, so lasting detection needs behaviour rules that are tested and tuned.',
     'Write rules in Sigma, aim high on the Pyramid of Pain, keep rules in version control with test events, map them to ATT&CK, test them in a lab, and review them on a schedule.')}
{viz('ehpyr')}
''', kw=['detection engineering', 'detection rules', 'Pyramid of Pain', 'David Bianco', 'indicators of compromise', 'IOC', 'TTP', 'behaviour detection', 'FireEye 2020', 'countermeasures', 'sharing'])

K.lesson('sigma', 'Sigma: one rule format for every SIEM', f'''
{talk('Sigma is an open, plain text format for detection rules, written in YAML, started by Florian Roth and Thomas Patzke. A rule says which logs it needs, under logsource, and what to look for, under detection. The detection part has named blocks, such as a selection and a filter, and a condition that combines them. Inside a block, different field names must all match, which means AND, while a list of values for one field means any of them, which means OR. Modifiers such as endswith, contains and startswith change how values match. The SigmaHQ project shares thousands of community rules, each tagged with ATT&CK techniques and a level from informational to critical.')}
{show('A Sigma rule', SIGMA, {5: 'Links help the next analyst understand why the rule exists.', 9: 'ATT&CK tags let you measure coverage.', 14: 'Which logs the rule needs: process creation events on Windows, such as Sysmon event 1.', 18: 'Different fields in one block must all match (AND). Values in a list are alternatives (OR).', 25: 'A known, reviewed exception.', 27: 'The logic: the selection, except the approved add in.', 28: 'Honest notes on what may cause false alarms.'}, 'yaml')}
{run('sigma_match')}
{table(['Part', 'What it holds'], [
    ['title, id, status', 'A clear name, a unique ID, and how mature the rule is (experimental, test, stable)'],
    ['logsource', 'The kind of log: category, product and service'],
    ['detection', 'Named blocks of field and value matches, plus a condition'],
    ['Modifiers', 'contains, startswith, endswith, all, re and more, after a vertical bar'],
    ['falsepositives', 'Known harmless causes'],
    ['level', 'informational, low, medium, high or critical'],
    ['tags', 'ATT&CK tactics and techniques']])}
''', kw=['Sigma', 'Sigma rules', 'YAML', 'SigmaHQ', 'Florian Roth', 'Thomas Patzke', 'logsource', 'detection', 'selection', 'filter', 'condition', 'modifiers', 'endswith', 'contains', 'level', 'falsepositives'])

K.lesson('convert', 'Converting Sigma for your SIEM', f'''
{talk('A Sigma rule is not run directly. A converter turns it into the query language of your SIEM. Today that is pySigma with its command line tool sigma-cli. You install a backend for your target, such as Splunk, Elasticsearch or Microsoft’s KQL, and choose a processing pipeline that maps Sigma’s generic field names to the names your logs really use, such as Sysmon or Windows event fields. The older tool, sigmac, is retired. Always read the converted query once, because field names and log sources differ from company to company.')}
{run('convert')}
{setup('Converting rules with sigma-cli', [
    ['Install', '<code>pip install sigma-cli</code>'],
    ['Add a backend', '<code>sigma plugin list</code> to see options, then for example <code>sigma plugin install splunk</code>'],
    ['Convert one rule', '<code>sigma convert -t splunk -p sysmon office_child_script.yml</code>'],
    ['Convert a folder', '<code>sigma convert -t splunk -p sysmon rules/</code>'],
    ['Check a rule', '<code>sigma check office_child_script.yml</code> reports errors and style issues']])}
''', kw=['pySigma', 'sigma-cli', 'sigma convert', 'backend', 'processing pipeline', 'field mapping', 'sigmac', 'Splunk', 'Elasticsearch', 'KQL', 'sigma check'])

K.lesson('code', 'Detection as code: version control, tests and review', f'''
{talk('Treat rules like software. Keep them in a Git repository, change them through pull requests that a colleague reviews, and run automatic checks on every change: is the rule valid, does it convert, and do its test events behave as expected. Each rule should come with at least one event that must raise an alert and one similar event that must not. Deploy rules to the SIEM from the repository, never by editing them by hand in the console, so you always know which version is running. Elastic’s public detection-rules repository is a good example of this way of working.')}
{run('rule_tests')}
{steps('The life of a detection rule', ['Idea: from threat intelligence, an incident, a purple team gap or an ATT&CK technique.',
       'Research: which logs show it, and what normal activity looks similar.',
       'Write the rule in Sigma, with tags, false positive notes and test events.',
       'Test: true positive in a lab, false positive check against weeks of real logs.',
       'Review and merge, then deploy automatically.',
       'Watch alert numbers and precision, tune, and retire the rule when it no longer helps.'])}
''', kw=['detection as code', 'Git', 'pull request', 'code review', 'CI', 'unit tests', 'test events', 'deployment', 'detection-rules', 'rule lifecycle'])

K.lesson('coverage', 'Measuring coverage with ATT&CK', f'''
{talk('Tag every rule with the ATT&CK techniques it detects, then you can see where you are strong and where you are blind. The ATT&CK Navigator, a free web tool from MITRE, colours a matrix of techniques by any score you give it, such as the number of tested rules. Since version 18, ATT&CK also describes detection strategies for each technique, which give good starting points. Do not chase a fully coloured matrix. Start with the techniques most used against organisations like yours, and count only rules that have been tested.')}
{run('coverage')}
{run('lifecycle')}
''', kw=['ATT&CK coverage', 'ATT&CK Navigator', 'heat map', 'detection strategies', 'ATT&CK v18', 'prioritisation', 'tested coverage', 'rule retirement'])

K.lesson('pyramid', 'Climbing the pyramid: from indicators to behaviour', f'''
{talk('Indicator rules, matching exact hashes, addresses or domains, are quick to write and useful for a few days after a report comes out. Feed them from threat intelligence and let them expire. Behaviour rules describe what an attacker must do, whatever tool they use: an Office program starting a script engine, a process reading LSASS memory, many files renamed per minute, a new service installed and then the event log cleared. They take longer to write and tune, but they keep working when indicators change. A healthy rule set has both, with most of the effort going into behaviour.')}
{versus('Indicator rules and behaviour rules', ['', 'Indicator rules', 'Behaviour rules'], [
    ['Matches', 'Exact hashes, IPs, domains', 'Patterns of activity'],
    ['Time to write', 'Minutes', 'Hours to days'],
    ['How long they last', 'Days or weeks', 'Months or years'],
    ['False positives', 'Very few', 'Some, needs tuning'],
    ['Pyramid level', 'Bottom', 'Top']],
    'Use indicators for speed and behaviour for lasting protection.')}
''', kw=['indicators', 'behaviour rules', 'TTP based detection', 'threat intelligence feeds', 'expiry', 'tuning'])

K.lesson('setup', 'Setting it up: a Sigma workflow in your lab', f'''
{setup('A small detection as code lab', [
    ['Get community rules', '<code>git clone https://github.com/SigmaHQ/sigma.git</code> and look in <code>rules/windows/process_creation</code>'],
    ['Make your repository', 'Create a folder called detections with <code>git init</code>, and save the rule from this chapter as <code>office_child_script.yml</code>'],
    ['Check and convert', '<code>pip install sigma-cli</code>, then <code>sigma check</code> and <code>sigma convert</code> as shown earlier, for the SIEM you used in chapter 1.1'],
    ['Add test events', 'Save one JSON event that must alert and one that must not, next to the rule'],
    ['Automate', 'Add a CI job, for example GitHub Actions, that runs sigma check and your tests on every pull request'],
    ['Test in the lab', 'Send your must alert test event into the lab SIEM from chapter 1.1, or agree a simulation with a purple team colleague in an isolated lab, and confirm the converted rule raises an alert']])}
{lab('Pick three Sigma rules from SigmaHQ for techniques in chapter 2.2, convert them for your lab SIEM, and trigger each with a harmless lab action. Record which fired, which did not, and why.')}
''', kw=['setup', 'SigmaHQ repository', 'git clone', 'detections repository', 'GitHub Actions', 'Atomic Red Team', 'lab testing'])

K.lesson('teams', 'Red, Blue and Purple in detection engineering', f'''
{teams('With written permission, runs agreed techniques in a lab or test environment and shares exact timings and commands with the detection engineers.',
       'Owns the rule repository: writes Sigma rules, reviews pull requests, tests, deploys and tunes, and retires rules that no longer help.',
       'Plans exercises around ATT&CK techniques that matter most, records which rules fired, and turns each gap into a new rule with test events.')}
{detect('Signs your detection programme needs attention', [
    ['Many rules have never fired', 'Rule statistics', 'Test them, fix or retire'],
    ['A few rules produce most alerts', 'Alert counts per rule', 'Tune or split them'],
    ['Rules edited by hand in the console', 'Version differences', 'Move everything into the repository'],
    ['Coverage counted from untested rules', 'Coverage reports', 'Only count rules with passing tests'],
    ['Indicator rules never expire', 'Rule ages', 'Add expiry dates to indicator rules']])}
''', kw=['red team', 'blue team', 'purple team', 'detection programme', 'rule hygiene'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands what a detection rule is. A student writes and converts a Sigma rule. A professional runs detection as code with tests and coverage tracking. An expert designs detection strategies that stay effective as attackers change, and shares rules with the community.')}
{ladder(
    '<p>What rules are, the Pyramid of Pain, why behaviour beats hashes.</p>',
    '<p>Sigma syntax, modifiers, conditions, sigma-cli conversion.</p>',
    '<p>Detection as code with Git, tests and CI, ATT&CK coverage, rule statistics and tuning.</p>',
    '<p>Detection strategy, research into new techniques, contributing rules to SigmaHQ.</p>')}
{grow('Explain the Pyramid of Pain.', 'Write, test and convert Sigma rules.', 'Run a detection engineering programme.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: rules make a SIEM useful. Pyramid of Pain (Bianco, 2013): behaviour lasts, hashes do not. FireEye shared rules in 2020.',
    '<b>Sigma</b>: YAML rules with logsource, detection blocks, condition, modifiers, tags, false positives and level.',
    '<b>Convert</b>: pySigma and sigma-cli with a backend and a processing pipeline. sigmac is retired.',
    '<b>As code</b>: Git, review, CI checks, test events that must and must not alert, automatic deployment.',
    '<b>Coverage</b>: ATT&CK tags, Navigator, detection strategies, count only tested rules.',
    '<b>Balance</b>: short lived indicator rules for speed, behaviour rules for lasting protection.'],
    'SOC 1.3: threat hunting.')}
{files('Two tasks: a Sigma style block matcher and a rule test runner.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is Sigma?', ['A SIEM product', 'An open, generic format for writing detection rules', 'A virus', 'A firewall'], 1, 'Rule format.', 'Converted for many SIEMs.')
K.quiz('e', 'Which file format do Sigma rules use?', ['XML', 'YAML', 'Binary', 'PDF'], 1, 'Indented text.', 'Easy to read and review.')
K.quiz('e', 'Which indicator is easiest for an attacker to change?', ['Behaviour', 'Tools', 'Hash values', 'Domain names'], 2, 'Bottom of the pyramid.', 'Rebuilding a file changes its hash.')
K.quiz('e', 'What does the logsource part of a Sigma rule say?', ['Who wrote it', 'Which kind of logs the rule needs', 'The alert colour', 'The date'], 1, 'Where to look.', 'For example process creation on Windows.')
K.quiz('m', 'In one Sigma selection block, how do different field names combine?', ['OR', 'AND', 'NOT', 'XOR'], 1, 'All must match.', 'A list of values for one field means OR.')
K.quiz('m', 'What does the endswith modifier do?', ['Ends the rule', 'Matches values that end with the given text', 'Deletes fields', 'Sorts results'], 1, 'Suffix.', 'Useful for file paths.')
K.quiz('m', 'Which tool converts Sigma rules today?', ['sigmac', 'pySigma with sigma-cli', 'Notepad', 'YARA'], 1, 'Python library.', 'sigmac is retired.')
K.quiz('m', 'Why include test events with each rule?', ['For decoration', 'To prove it alerts when it should and stays quiet when it should not', 'To slow the SIEM', 'They are required by law'], 1, 'Detection as code.', 'CI runs them on every change.')
K.quiz('m', 'What does a processing pipeline do in pySigma?', ['Draws charts', 'Maps generic Sigma field names to the field names your logs use', 'Deletes rules', 'Sends email'], 1, 'Field mapping.', 'For example a Sysmon pipeline.')
K.quiz('h', 'Why are behaviour rules worth the extra effort?', ['They are shorter', 'They keep working when attackers change hashes, addresses and domains', 'They never need tuning', 'They need no logs'], 1, 'Top of the pyramid.', 'They do need tuning.')
K.quiz('h', 'What should coverage reports count?', ['Every rule ever written', 'Only rules that have passed tests', 'Only critical rules', 'Alerts per day'], 1, 'Tested.', 'Untested rules may never fire.')
K.quiz('h', 'What did ATT&CK version 18 add for defenders?', ['Nothing', 'Detection strategies for techniques', 'A new SIEM', 'A programming language'], 1, 'Detection.', 'Good starting points for rules.')
K.quiz('x', 'Who published the Pyramid of Pain?', ['Florian Roth', 'David Bianco', 'Linus Torvalds', 'Tim Berners-Lee'], 1, '2013 blog post.', 'Florian Roth co-created Sigma.')
K.quiz('x', 'Why did FireEye publish detection rules on GitHub in December 2020?', ['For marketing only', 'Its red team tools had been stolen, so it helped every defender detect them', 'To sell them', 'By accident'], 1, 'Stolen tools.', 'Sharing detections protects everyone.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The Pyramid of Pain has how many levels?', '6', 'Count them.', ['Hashes, IPs, domains.', 'Artefacts, tools, TTPs.', eq('6 levels')], check=6)
K.calc('e', 'A rule has 2 must alert and 2 must not alert tests. All pass. How many tests in total?', '4', '2 + 2.', ['Must alert: 2.', 'Must not: 2.', eq('4 tests')], check=4)
K.calc('e', '4 of 8 priority techniques have tested rules. What percent?', '50', '4 / 8.', ['Covered: 4.', '/ 8 = 0.5.', eq('50%')], check=50)
K.calc('m', 'A rule fired 640 times in 90 days and 6 were real. Precision to 2 decimal places, as a percent?', '0.94', '6 / 640.', ['6 / 640 = 0.009375.', '&times; 100.', eq('&asymp; 0.94%')], check=round(6 / 640 * 100, 2))
K.calc('m', 'Same rule: about how many alerts per day? Round to the nearest whole number.', '7', '640 / 90.', ['640 / 90 = 7.11.', 'Round.', eq('&asymp; 7 per day')], check=round(640 / 90))
K.calc('m', 'A selection has 2 fields, each with 2 possible values. How many value combinations match?', '4', '2 &times; 2.', ['First field: 2 options.', 'Second field: 2 options.', eq('4 combinations')], check=4)
K.calc('h', 'Indicator rules expire after 30 days. A team adds 12 a week. How many are live at any time, roughly?', '51', '12 per week &times; 30/7 weeks.', ['30 days = 30/7 &asymp; 4.29 weeks.', '12 &times; 4.29 &asymp; 51.4.', eq('&asymp; 51 rules')], check=round(12 * 30 / 7 - 0.5))
K.calc('h', 'After tuning, the 640 alert rule drops to 40 alerts with the same 6 real. New precision as a percent?', '15', '6 / 40.', ['Real: 6.', 'Total: 40.', eq('15%')], check=15)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('blockmatch', 'e', 'A Sigma style block matcher',
         '<p>Write <code>matches(event, block)</code>. block maps keys like <code>"Image|endswith"</code> or <code>"User"</code> (no modifier means equals) to a list of values. Every key must match (AND), and for each key any value may match (OR). Compare in lower case. Support the modifiers endswith, startswith and contains. A missing field never matches.</p>',
         '''
def matches(event, block):
    # your code here
    pass
''', [('matches({"Image": "C:/x/powershell.exe"}, {"Image|endswith": ["powershell.exe", "cmd.exe"]})', True),
      ('matches({"Image": "C:/x/notepad.exe"}, {"Image|endswith": ["powershell.exe"]})', False),
      ('matches({"Image": "C:/x/cmd.exe", "User": "ASHA"}, {"Image|endswith": ["cmd.exe"], "User": ["asha"]})', True),
      ('matches({"User": "asha"}, {"Image|contains": ["cmd"]})', False)],
         '''
def matches(event, block):
    for key, values in block.items():
        field, _, mod = key.partition("|")
        if field not in event:
            return False
        v = str(event[field]).lower()
        ok = False
        for x in values:
            x = x.lower()
            if (mod == "endswith" and v.endswith(x)) or (mod == "startswith" and v.startswith(x)) \\
               or (mod == "contains" and x in v) or (mod == "" and v == x):
                ok = True
        if not ok:
            return False
    return True
''', 'Split each key on the vertical bar, then test each value with the right string method.', '<p>This is the core of every Sigma backend, before translation.</p>')
K.assign('runtests', 'm', 'A rule test runner',
         '<p>Write <code>run_tests(rule, must, must_not)</code>. rule is a function that takes an event and returns True or False. Return a dict <code>{"passed": p, "failed": f}</code> where a must event passes if rule returns True and a must_not event passes if rule returns False.</p>',
         '''
def run_tests(rule, must, must_not):
    # your code here
    pass
''', [('run_tests(lambda e: e > 5, [6, 7], [1, 2])', {'passed': 4, 'failed': 0}),
      ('run_tests(lambda e: e > 5, [3], [9])', {'passed': 0, 'failed': 2}),
      ('run_tests(lambda e: True, [], [1])', {'passed': 0, 'failed': 1})],
         '''
def run_tests(rule, must, must_not):
    passed = sum(1 for e in must if rule(e)) + sum(1 for e in must_not if not rule(e))
    total = len(must) + len(must_not)
    return {"passed": passed, "failed": total - passed}
''', 'Count passes for both lists, then failed is the rest.', '<p>CI pipelines run exactly this kind of check for every rule change.</p>')

K.must('Why', 'Detection engineering treats rules like code. Pyramid of Pain (David Bianco, 2013): hashes, IPs, domains, artefacts, tools, TTPs. FireEye shared rules in 2020.')
K.must('Sigma', 'YAML: title, id, status, logsource, detection blocks with condition, modifiers (contains, startswith, endswith, all, re), falsepositives, level, ATT&CK tags. Fields AND, list values OR.')
K.must('Convert', 'pySigma and sigma-cli: sigma convert -t backend -p pipeline. sigmac retired. Read converted queries once.')
K.must('As code', 'Git, pull request review, CI with sigma check and test events, automatic deploys, rule statistics and retirement.')
K.must('Coverage', 'ATT&CK tags, Navigator, v18 detection strategies, count only tested rules. Indicator rules expire, behaviour rules last.')

T = K.topic(
    slug='eh-sigma', topic='eh-sigma', step=(1, 'Seeing and detecting', 'eh-s1', 'Collecting logs in a SIEM, writing detection rules with Sigma, hunting for threats and setting traps with deception.', 'Security operations'),
    title='Detection engineering with Sigma: rules as code, testing, ATT&CK coverage and the Pyramid of Pain', short='Detection engineering', badge='1.2', minutes=85,
    lead='How defenders write detection rules that last: the Pyramid of Pain, Sigma rule structure and modifiers, converting with pySigma, detection as code with tests and review, ATT&CK coverage and the life of a rule.',
    desc='detection engineering, Sigma, SigmaHQ, pySigma, sigma-cli, YAML, detection as code, Pyramid of Pain, David Bianco, ATT&CK Navigator, detection strategies, coverage, rule testing, false positives, behaviour detection, indicators',
    summary='Why detection engineering, Sigma rules, conversion, detection as code, coverage, climbing the pyramid, a lab workflow and team roles.',
    keywords=['Sigma', 'detection engineering', 'Pyramid of Pain', 'detection as code', 'ATT&CK coverage', 'pySigma'],
    recap='<p>Write behaviour focused Sigma rules, convert them with pySigma, keep them in Git with tests, measure tested ATT&CK coverage, and tune or retire rules on a schedule.</p>',
    added='2026-12-02')
