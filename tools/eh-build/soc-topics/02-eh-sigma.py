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
<h3>The wanted poster</h3>
<p>In a shop somebody has been stealing. The detective writes a slip for his colleagues, &ldquo;Red cap, blue jacket, white trainers.&rdquo; The next day the man comes back without the cap. The slip is worthless.</p>
<p>So he writes a new one. &ldquo;Comes shortly before closing time. Goes straight to the shelf with the razor blades. Puts his bag on the floor and looks up at the camera.&rdquo; The man could dye his hair, it would not help him. In order to get around this slip he would have to steal differently.</p>
<p>Rules for a SIEM are such slips. The first kind can be written in one minute and lasts one day. The second takes an afternoon and lasts for years. The profession of thinking about this is called detection engineering.</p>
{risk('Without good rules, a SIEM collects data but finds nothing. Rules that match only hashes or addresses stop working as soon as an attacker changes them, and untested rules may never fire at all.')}
{wwh('Detection engineering is writing, testing and maintaining detection rules as carefully as code.',
     'Attackers change cheap indicators quickly, so lasting detection needs behaviour rules that are tested and tuned.',
     'Write rules in Sigma, aim high on the Pyramid of Pain, keep rules in version control with test events, map them to ATT&CK, test them in a lab, and review them on a schedule.')}
<h3>The pyramid that hurts</h3>
<p>In 2013 David Bianco drew a pyramid for this. At the bottom there are fingerprints of files. If one blocks them, it costs the other side one second to make a new one. Above them addresses, then names, then traces, then the tools. At the very top there is how somebody works. He called it the Pyramid of Pain, and what is meant is the pain of the other side.</p>
{viz('ehpyr')}
<p>In the animation there are five changes in a row. A rule on fingerprints does not survive the first one. Choose domain names, it survives two. Then choose behaviour. &ldquo;Word starts a command line.&rdquo; The other side changes the file, the address, the name, even the tool. It does not help them, since Word would still have to start something.</p>
<h3>300 gifts</h3>
<p>In December 2020 the company FireEye had its own collection of attack tools stolen. They had used them to test their customers. They could have kept quiet. Instead on the same day they put several hundred rules on the internet with which everybody could recognise these tools. This is the other half of this chapter. One writes a rule only once, and then it can help everybody, provided that everybody can read it.</p>
''', kw=['detection engineering', 'detection rules', 'Pyramid of Pain', 'David Bianco', 'indicators of compromise', 'IOC', 'TTP', 'behaviour detection', 'FireEye 2020', 'countermeasures', 'sharing'])

K.lesson('sigma', 'Sigma: one rule format for every SIEM', f'''
<h3>Sheet music for detectives</h3>
<p>A piano, a violin and a trumpet are played quite differently. And yet all three can play from the same sheet of music. Somebody wrote down the melody in a notation that does not belong to any instrument.</p>
<p>Sigma is this notation for rules. There is no &ldquo;Sigma instrument&rdquo; that would play it. It is always translated for the SIEM that one has.</p>
{show('A Sigma rule', SIGMA, {5: 'Links help the next analyst understand why the rule exists.', 9: 'ATT&CK tags let you measure coverage.', 14: 'Which logs the rule needs: process creation events on Windows, such as Sysmon event 1.', 18: 'Different fields in one block must all match (AND). Values in a list are alternatives (OR).', 25: 'A known, reviewed exception.', 27: 'The logic: the selection, except the approved add in.', 28: 'Honest notes on what may cause false alarms.'}, 'yaml')}
<h3>Reading the sheet</h3>
<p>At the top a name and a number, then links. Line 5 is a favour to the person who will look at this rule at three in the morning in two years&rsquo; time. Why does it exist?</p>
<p>In line 14 it says what kind of diary is needed, &ldquo;programs started on Windows&rdquo;. From line 18 the melody begins. Two fields stand there, the parent program and the child program. Both have to match. With each there is a list, and from it one is enough. So it says, &ldquo;Word or Excel has started PowerShell or the command line.&rdquo;</p>
<p>Then the exception from line 25, a known add-in. And line 27 is the sentence that holds everything together, <code>selection and not filter</code>. The last one contains honest notes about when this rule could be wrong. Whoever leaves them out has not thought about it.</p>
{run('sigma_match')}
<h3>Three events</h3>
<p>Word starts PowerShell, ALERT. Excel starts the command line, no alert. Why not? Look at the exception, this was the approved add-in. And the third, the desktop starts PowerShell, no alert. A person clicked on it.</p>
{table(['Part', 'What it holds'], [
    ['title, id, status', 'A clear name, a unique ID, and how mature the rule is (experimental, test, stable)'],
    ['logsource', 'The kind of log: category, product and service'],
    ['detection', 'Named blocks of field and value matches, plus a condition'],
    ['Modifiers', 'contains, startswith, endswith, all, re and more, after a vertical bar'],
    ['falsepositives', 'Known harmless causes'],
    ['level', 'informational, low, medium, high or critical'],
    ['tags', 'ATT&CK tactics and techniques']])}
<h3>AND and OR</h3>
<p>There is one point at which everybody stumbles in the beginning. If two different fields stand below each other, then both have to match. If two values stand below each other in one field, then one of them is enough. It is like a cooking recipe. &ldquo;Flour and butter,&rdquo; these are two fields. &ldquo;Fruit: apple, pear or plum,&rdquo; this is one field with a list.</p>
<h3>One word can change everything</h3>
<p>Look once more at the condition, <code>selection and not filter</code>. Suppose that somebody leaves out the word <code>not</code>. Then the rule only rings if the approved add-in is used, so precisely in the one case in which it should be quiet, and it never rings with a real attack. In the list it is shown as active. It even has hits now and then, so nobody is suspicious.</p>
<p>This is why the next but one lesson is about tests. You cannot see from a rule whether it is right by looking at it for a long time. You have to show it a case and see what it does, just as one does not find out whether a smoke detector works by reading its instructions.</p>
''', kw=['Sigma', 'Sigma rules', 'YAML', 'SigmaHQ', 'Florian Roth', 'Thomas Patzke', 'logsource', 'detection', 'selection', 'filter', 'condition', 'modifiers', 'endswith', 'contains', 'level', 'falsepositives'])

K.lesson('convert', 'Converting Sigma for your SIEM', f'''
<h3>The arranger</h3>
<p>Somebody takes the sheet music and rewrites it for trumpet. It is the same melody, but the trumpet cannot play chords, and it calls the notes something else.</p>
{run('convert')}
<h3>The same rule twice</h3>
<p>The Splunk line and the KQL line look as if they had nothing to do with each other. Look for <code>WINWORD.EXE</code>. It is in both. Look for the word between the two. In the one it is a space, in the other <code>and</code>. The melody is the same.</p>
{setup('Converting rules with sigma-cli', [
    ['Install', '<code>pip install sigma-cli</code>'],
    ['Add a backend', '<code>sigma plugin list</code> to see options, then for example <code>sigma plugin install splunk</code>'],
    ['Convert one rule', '<code>sigma convert -t splunk -p sysmon office_child_script.yml</code>'],
    ['Convert a folder', '<code>sigma convert -t splunk -p sysmon rules/</code>'],
    ['Check a rule', '<code>sigma check office_child_script.yml</code> reports errors and style issues']])}
<h3>Read the translation once</h3>
<p>The converter is good, but it does not know your house. Perhaps with you the field is not called <code>ParentImage</code> but <code>process.parent.executable</code>. Then the translated rule searches for a field that does not exist, finds nothing, and does not complain. In a list it is then shown as &ldquo;active, no hits, everything quiet&rdquo;.</p>
<p>So for each rule carry out one experiment before you trust it. Take an event that has to trigger it, and send it through. If it rings, good. If not, then it is not the event that is wrong.</p>
''', kw=['pySigma', 'sigma-cli', 'sigma convert', 'backend', 'processing pipeline', 'field mapping', 'sigmac', 'Splunk', 'Elasticsearch', 'KQL', 'sigma check'])

K.lesson('code', 'Detection as code: version control, tests and review', f'''
<h3>The recipe book of the canteen</h3>
<p>In a canteen five cooks work. In the past the recipes were on slips of paper on the refrigerator. One of them had written &ldquo;less salt&rdquo; on one and nobody knew who or when. The soup tasted different every day.</p>
<p>Now there is a book. Whoever wants to change something writes a suggestion, a second person tastes it, and only then is it entered. And one can turn back to see what the soup was like in May.</p>
<p>With rules this is called detection as code. They lie in a repository like a program. Nobody changes anything directly in the SIEM.</p>
{run('rule_tests')}
<h3>Four little tests</h3>
<p>&ldquo;4 tests, 0 failures.&rdquo; With each rule there are at least two events. One at which it has to ring, and one that looks similar and at which it must not. The second one is the more important one. Nearly everybody only writes the first.</p>
<p>If in half a year somebody changes the rule because it was too loud, then these tests run again. And if with the change the real case has been lost as well, then one finds out within a few seconds and not after the break-in.</p>
{steps('The life of a detection rule', ['Idea: from threat intelligence, an incident, a purple team gap or an ATT&CK technique.',
       'Research: which logs show it, and what normal activity looks similar.',
       'Write the rule in Sigma, with tags, false positive notes and test events.',
       'Test: true positive in a lab, false positive check against weeks of real logs.',
       'Review and merge, then deploy automatically.',
       'Watch alert numbers and precision, tune, and retire the rule when it no longer helps.'])}
<h3>The last sentence of the list</h3>
<p>&ldquo;Retire the rule when it no longer helps.&rdquo; Nobody likes to do this. A rule that somebody once wrote with a lot of effort feels like protection. But 900 rules, of which 600 have not been touched for four years, are not a wall. They are an attic. An attic in which nobody can find anything burns particularly well.</p>
''', kw=['detection as code', 'Git', 'pull request', 'code review', 'CI', 'unit tests', 'test events', 'deployment', 'detection-rules', 'rule lifecycle'])

K.lesson('coverage', 'Measuring coverage with ATT&CK', f'''
<h3>Which windows are you looking out of</h3>
<p>A house has 20 windows. The caretaker is standing at six of them. That is not bad. What is bad is if he believes that he is looking out of all of them.</p>
{run('coverage')}
<h3>Four of eight</h3>
<p>In the output there are eight techniques, each with its number. Four are covered. Three are a GAP. And one, <code>LSASS memory</code>, says &ldquo;untested rule&rdquo;. There is a rule, but nobody has ever tried out whether it rings. It does not count. This is strict and right.</p>
<p>Look at what is missing. Remote desktop. Valid accounts. Scheduled tasks. These are quiet, everyday things, and it is precisely with these that intruders like to work. The covered ones are the spectacular ones. This is not a coincidence. One writes rules for what is in the newspaper.</p>
{run('lifecycle')}
<h3>Four rules on the scales</h3>
<p><code>office_child_script</code>, twelve alerts, eleven of them real. Keep it, frame it. <code>ps_encoded</code>, 640 alerts, six real. This is the smoke detector above the toaster. <code>old_vpn_rule</code>, zero alerts in a year. Either everything is quiet there, or the VPN was replaced two years ago and the rule is listening to a device that is in the scrap yard. And <code>log_cleared</code>, three out of three.</p>
<p>This small table once a month is worth more than ten new rules.</p>
<h3>Do not paint everything green</h3>
<p>There is a free map on which one can colour in all the known techniques. It is tempting to want to have it entirely green. There are over 600 fields. Rather choose the 20 that are really used against companies such as yours, and make those twenty properly. A map with 20 dark green fields and many white ones is honest, and one can work with it.</p>
''', kw=['ATT&CK coverage', 'ATT&CK Navigator', 'heat map', 'detection strategies', 'ATT&CK v18', 'prioritisation', 'tested coverage', 'rule retirement'])

K.lesson('pyramid', 'Climbing the pyramid: from indicators to behaviour', f'''
<h3>Both, but with different expectations</h3>
<p>If a report comes out today, &ldquo;This group is using these five addresses,&rdquo; then take them. It takes a minute to enter them. In the next few days they may be worth their weight in gold. Only write an expiry date beside them. In three months one of these addresses will belong to a bakery.</p>
{versus('Indicator rules and behaviour rules', ['', 'Indicator rules', 'Behaviour rules'], [
    ['Matches', 'Exact hashes, IPs, domains', 'Patterns of activity'],
    ['Time to write', 'Minutes', 'Hours to days'],
    ['How long they last', 'Days or weeks', 'Months or years'],
    ['False positives', 'Very few', 'Some, needs tuning'],
    ['Pyramid level', 'Bottom', 'Top']],
    'Use indicators for speed and behaviour for lasting protection.')}
<h3>Climbing up one step</h3>
<p>A good exercise. Take a rule from the bottom, &ldquo;This file has this fingerprint,&rdquo; and ask, &ldquo;What does this file do?&rdquo; It copies the memory of the process with the passwords. So write a rule about that. Now you have caught not only this file but every one which does it, including those that have not been written yet.</p>
<p>Then ask again, &ldquo;Why would anybody do that at all?&rdquo; In order to get to a different computer with the password of an administrator. So a rule about administrators who turn up where they have never been. From one fingerprint three rules have come, each of them lasting longer than the one before.</p>
<p>The price is that the higher ones ring more often by mistake. There are honest programs that do odd things. This is why the last chapter came first.</p>
<h3>How many steps up is worth it</h3>
<p>One should not climb blindly. At the very top there are rules such as, &ldquo;Somebody is behaving strangely.&rdquo; This applies to everybody on a Monday. The higher you go, the longer a rule lasts, and the more often a harmless person gets caught in it. The best place is usually the last step but one: a movement that an intruder can hardly do without, and that an honest employee hardly ever makes. Reading the memory of the process with the passwords is of this kind. So is deleting the log. So is a printer that suddenly wants to talk to a server at night.</p>
<p>If you look for this one step for each technique, then you will need fewer rules in the end than somebody who collects addresses.</p>
''', kw=['indicators', 'behaviour rules', 'TTP based detection', 'threat intelligence feeds', 'expiry', 'tuning'])

K.lesson('setup', 'Setting it up: a Sigma workflow in your lab', f'''
<h3>A small workshop</h3>
{setup('A small detection as code lab', [
    ['Get community rules', '<code>git clone https://github.com/SigmaHQ/sigma.git</code> and look in <code>rules/windows/process_creation</code>'],
    ['Make your repository', 'Create a folder called detections with <code>git init</code>, and save the rule from this chapter as <code>office_child_script.yml</code>'],
    ['Check and convert', '<code>pip install sigma-cli</code>, then <code>sigma check</code> and <code>sigma convert</code> as shown earlier, for the SIEM you used in chapter 1.1'],
    ['Add test events', 'Save one JSON event that must alert and one that must not, next to the rule'],
    ['Automate', 'Add a CI job, for example GitHub Actions, that runs sigma check and your tests on every pull request'],
    ['Test in the lab', 'Send your must alert test event into the lab SIEM from chapter 1.1, or agree a simulation with a purple team colleague in an isolated lab, and confirm the converted rule raises an alert']])}
{lab('Pick three Sigma rules from SigmaHQ for techniques in chapter 2.2, convert them for your lab SIEM, and trigger each with a harmless lab action. Record which fired, which did not, and why.')}
<h3>Somebody else has already written it</h3>
<p>Before you write a rule, look in the SigmaHQ collection. There are thousands there. It would be a pity to think up something that a hundred people have already improved. But do not import all of them in one go. On the next morning you would have 40,000 alerts and no more friends.</p>
<p>Take three. Understand them. Test them. Then the next three. After a year these are perhaps 100, and with each you know why it is there.</p>
''', kw=['setup', 'SigmaHQ repository', 'git clone', 'detections repository', 'GitHub Actions', 'Atomic Red Team', 'lab testing'])

K.lesson('teams', 'Red, Blue and Purple in detection engineering', f'''
<h3>From a gap to a rule in one afternoon</h3>
{teams('With written permission, runs agreed techniques in a lab or test environment and shares exact timings and commands with the detection engineers.',
       'Owns the rule repository: writes Sigma rules, reviews pull requests, tests, deploys and tunes, and retires rules that no longer help.',
       'Plans exercises around ATT&CK techniques that matter most, records which rules fired, and turns each gap into a new rule with test events.')}
<p>At one o&rsquo;clock Red creates a scheduled task on a test computer, harmless, it opens the calculator. The bell does not ring, as expected, it was one of the three gaps. At half past one they look together at what is in the diary. There is an event with a number. At two there is a first version of the rule. It rings on 340 computers. Oh dear, all the update programs do this too. At three there is an exception for signed programs from two folders. At half past three it rings once, on the right computer. At four there are two tests beside it, somebody else has read it, and it is in.</p>
<p>A gap has become a green field, and four people know why the exception is there. This is what a good purple afternoon looks like. One field. Not twenty.</p>
{detect('Signs your detection programme needs attention', [
    ['Many rules have never fired', 'Rule statistics', 'Test them, fix or retire'],
    ['A few rules produce most alerts', 'Alert counts per rule', 'Tune or split them'],
    ['Rules edited by hand in the console', 'Version differences', 'Move everything into the repository'],
    ['Coverage counted from untested rules', 'Coverage reports', 'Only count rules with passing tests'],
    ['Indicator rules never expire', 'Rule ages', 'Add expiry dates to indicator rules']])}
''', kw=['red team', 'blue team', 'purple team', 'detection programme', 'rule hygiene'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>What rules are, the Pyramid of Pain, why behaviour beats hashes.</p>',
    '<p>Sigma syntax, modifiers, conditions, sigma-cli conversion.</p>',
    '<p>Detection as code with Git, tests and CI, ATT&CK coverage, rule statistics and tuning.</p>',
    '<p>Detection strategy, research into new techniques, contributing rules to SigmaHQ.</p>')}
{grow('Explain the Pyramid of Pain.', 'Write, test and convert Sigma rules.', 'Run a detection engineering programme.')}
<h3>What a rule costs in a year</h3>
<p>Writing and testing a good rule takes a day. Then it lives. Suppose it rings twice a day, and each time somebody looks for ten minutes. That is 20 minutes a day, 120 hours a year. The writing was the cheap part!</p>
{f"Writing: 8 hours. Looking at it for a year: {2*10*365/60:.0f} hours"}
<p>If on the second day you invest a further four hours and with this get it down from two alerts a day to two a week, then it costs 17 hours a year. So these four hours have saved about a hundred. Nobody praises you for making something quieter. But it is the best paid work in the entire department.</p>
<p>And if you do this for 50 rules, then you have not saved time. You have given three people their attention back.</p>
<h3>A second example: the old library in Coimbra</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The town of Coimbra in Portugal has one of the most beautiful libraries in the world, with gilded shelves and bats which eat the bookworms at night. Our story plays in a much smaller reading room a few streets away, where people work with old atlases. In one winter six maps disappeared, cut out cleanly with a blade. On the open market such a page is worth as much as a small car.</p>
<p>The head of the reading room is Leonor Teixeira. After the second case she had a slip hung up for the supervisors. &ldquo;Man, about 50, grey beard, brown leather bag.&rdquo; For a week they looked at every beard. In that week the third map disappeared. The person had probably shaved.</p>
<p>Then she wrote down his name from the user card. It was forged. The next one had a different name. &ldquo;I am always hunting the man from last week,&rdquo; she said.</p>
<p>One evening she sat down with a pile of order slips. She was no longer looking for who. She was looking for how. What did the six visits have in common? Each time several large atlases had been ordered at the same time, more than one can read in a day. Each time the seat at the back by the window. Each time in the last hour. And in the case of one, a supervisor remembered, he had laid his coat over the table. Who lays a coat on a table when there is a chair?</p>
<p>The new slip had no beard on it. &ldquo;More than three atlases, last hour, seat at the back, something lying over the book. Two of these: go past and wish them a good evening. Three: sit down beside them.&rdquo; On the first day this applied to a professor from Salamanca who was in a hurry and always feels cold. So a line was added. &ldquo;Not if known in the house for more than a year.&rdquo;</p>
<p>Before it was hung up, Leonor had her deputy try it. She ordered four atlases, sat down at the back and laid her scarf over them. After eleven minutes somebody said good evening. &ldquo;Too long,&rdquo; said Leonor, and they moved the supervisor&rsquo;s desk.</p>
<p>Five weeks later someone was sitting there without a beard, with glasses, a woman this time. Three out of four. The supervisor sat down beside her and asked whether she could help. In the coat there was a blade.</p>
<p>Leonor sent the slip to the libraries in Porto, Salamanca and Évora. She had written it in such a way that nobody has to know Coimbra. No room number, no name of a shelf. In Évora there is no window at the back, so they wrote down &ldquo;the seat that one cannot see from the desk&rdquo;. Two months later Évora wrote back. &ldquo;Thank you. It was a man again.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;The more rules, the safer.&rdquo; A supervisor with 300 slips of paper on the wall reads none of them. With four she knows them by heart. The question is not how many rules you have, but for how many you could say without looking, what they find, when they were last tested, and what somebody does when they ring.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Think of a person whom you would recognise in a crowd from behind, even in somebody else&rsquo;s clothes. By what? The walk, the way they hold their head. This is a rule from the top of the pyramid. Then think of one whom you would no longer recognise after a visit to the hairdresser. That is one from the bottom.</p>
<p>Then write a slip for something at home that annoys you. Somebody always leaves the milk outside. &ldquo;Whoever comes after ten in the evening and does not switch the light on.&rdquo; Test it for one week. How often did it ring, and how often was it right? If it was the cat, add an exception.</p>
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
