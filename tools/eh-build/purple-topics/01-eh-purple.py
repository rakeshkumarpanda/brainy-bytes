# Purple 1.1: purple team exercises. Checked against MITRE ATT&CK (techniques T1136.001, T1053.005, T1486 and others),
# the MITRE Center for Threat-Informed Defense adversary emulation library and its emulation plan format, MITRE
# Caldera, the open source VECTR tool for tracking purple team results, DeTT&CT for mapping data sources and
# detection coverage, the SCYTHE purple team exercise framework (PTEF), the ECB TIBER-EU framework (2018, updated
# 2025), the Bank of England CBEST scheme (since 2014), and the EU Digital Operational Resilience Act (DORA, applied
# from 17 January 2025), which requires threat-led penetration testing for significant financial entities at least
# every three years. Windows event IDs: 4720 (user account created) and 4698 (scheduled task created).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-purple')
K = Kit()

K.code('coverage', r'''
# Results of one purple exercise: what did each harmless test reach? (made up results)
results = [("T1136.001 new local admin", True, True, False), ("T1053.005 scheduled task", False, False, False),
           ("T1059.001 PowerShell test string", True, True, True), ("T1486 mass rename of test files", True, True, True),
           ("T1021.001 remote desktop to server", True, False, False), ("T1567 upload to new cloud site", True, True, False)]
logged = sum(r[1] for r in results)
alerted = sum(r[2] for r in results)
handled = sum(r[3] for r in results)
n = len(results)
print(f"logged {logged}/{n}   alerted {alerted}/{n}   handled {handled}/{n}")
for name, lg, al, hd in results:
    if not al:
        print("gap:", name, "-> fix logging first" if not lg else "-> write or tune a rule")
''')

K.code('timing', r'''
# Time from each test to alert and to a person acting (made up, minutes, None = never)
tests = [("new local admin", None, None), ("PowerShell test", 1, 6), ("mass rename", 1, 40), ("cloud upload", 3, None)]
import statistics
alerts = [a for _, a, _ in tests if a is not None]
acts = [h for _, _, h in tests if h is not None]
print("median minutes to alert:", statistics.median(alerts))
print("median minutes to act:  ", statistics.median(acts))
for name, a, h in tests:
    if a is None: print(f"{name}: no alert")
    elif h is None: print(f"{name}: alerted in {a} min but nobody acted")
''')

K.code('priority', r'''
# Logging gaps first (no rule can fire without data), then by value per effort (made up weights, 1 to 5)
gaps = [("T1053.005 scheduled task", 5, "logging"), ("T1136.001 new local admin", 3, "rule"),
        ("T1021.001 remote desktop", 4, "rule"), ("T1567 cloud upload", 4, "response")]
EFFORT = {"logging": 3, "rule": 1, "response": 2}
for name, weight, kind in sorted(gaps, key=lambda g: (g[2] != "logging", -g[1] / EFFORT[g[2]])):
    print(f"{name:28} weight {weight}  fix: {kind:8} effort {EFFORT[kind]}  value per effort {weight / EFFORT[kind]:.1f}")
''')

K.code('rounds', r'''
# Compare two rounds of the same exercise (made up results: tests alerted out of 6)
round1 = {"logged": 5, "alerted": 4, "handled": 2}
round2 = {"logged": 6, "alerted": 6, "handled": 5}
for k in round1:
    print(f"{k:8} {round1[k]}/6 -> {round2[k]}/6   (+{round2[k] - round1[k]})")
print("Keep every passing test in a regression set and rerun it monthly, so fixes do not quietly break.")
''')

K.code('heat', r'''
# A tiny text heat map of detection by ATT&CK tactic (made up counts: detected / tested)
tactics = [("Initial Access", 2, 4), ("Execution", 5, 6), ("Persistence", 1, 5), ("Privilege Escalation", 2, 4),
           ("Credential Access", 3, 5), ("Lateral Movement", 1, 3), ("Exfiltration", 1, 2), ("Impact", 2, 2)]
for name, found, tested in tactics:
    share = found / tested
    bar = "#" * round(share * 10) + "." * (10 - round(share * 10))
    print(f"{name:21} {bar} {found}/{tested}")
''')

PLAN = '''Purple exercise plan (one page)
Goal:        Can we detect and handle persistence and data upload on Windows servers?
Scope:       Test servers TS-01 and TS-02 only. No production. No real customer data.
Approval:    Signed by the CISO and the server owner, dated, with emergency contacts.
Threat:      Based on public reports about a group seen in our sector (ATT&CK mapping attached).
Tests:       6 harmless, agreed tests, each mapped to one ATT&CK technique.
For each:    Expected log source, expected rule, expected response, time limit.
Schedule:    Tuesday 10:00 to 15:00, both teams in one room or call.
Record:      VECTR (or a shared sheet): time run, logged, alerted, handled, notes.
Stop rule:   Anyone can stop the exercise at any time if something unexpected happens.
After:       Fix list with owners within one week. Retest within 30 days.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why purple exercises exist', f'''
<h3>Trying out the baby monitor</h3>
<p>New parents have bought a baby monitor. On the box it says that one can hear the slightest sound at 300 metres. In the evening one of them could simply put it in the child&rsquo;s room and trust the box.</p>
<p>Most parents do something else, without anybody having taught them. One of them goes into the child&rsquo;s room, the other stays in the kitchen. &ldquo;Can you hear me?&rdquo; whispers the first. Nothing. &ldquo;And now?&rdquo; Nothing. The one in the kitchen calls back, &ldquo;Nothing at all!&rdquo; It turns out that the volume was set to zero. They turn it up and try it again. After five minutes they know something that is not written on any box: that it works with them, tonight, through these walls.</p>
<p>That is a purple exercise. One person makes a sound, the other listens, and both of them talk to each other the entire time. If the first had only written a letter afterwards, &ldquo;I whispered at 20:14, you did not react,&rdquo; then it would have been a report. It would have arrived three weeks later.</p>
<p>In this subject the one who makes the sound is called red, the one who listens is called blue. If you mix the two colours, then you get purple.</p>
{risk('Without exercises, teams assume their tools detect things they have never been tested against. The first real test then comes from a real attacker.')}
{wwh('A purple exercise is a planned, approved session where attack and defence teams run harmless tests together and measure what was blocked, logged, alerted and handled.',
     'It turns detection from a belief into evidence, and it fixes gaps in hours instead of months.',
     'Pick realistic behaviours from ATT&CK, write a one page plan with approval and a stop rule, run harmless tests together, record results, fix, and retest.')}
<h3>When it is prescribed by law</h3>
<p>What seems obvious to parents had to be written down for banks. The Bank of England has had a programme for this since 2014. In 2018 the European Central Bank followed. And since 17 January 2025 a European regulation, DORA, has obliged important financial companies to have themselves tested in this way at least every three years, and at the end both sides have to sit down together and learn from it.</p>
<p>Why so much effort? Because in the drawers of these banks there were lists: we have this product, and it recognises these attacks. The box says 300 metres. Hardly anybody had whispered.</p>
{viz('ehpurple')}
<h3>One sound, four questions</h3>
<p>In the animation somebody creates a scheduled task on a test computer. It is harmless, it only opens a small program. But real intruders do the same thing in order to come back after a restart.</p>
<p>Now four questions are asked, always in the same order. Was it blocked? Was it written down? Did a bell ring? Did a human being do something? In the first round the second question already gets a no, and with this the third and the fourth are settled as well. Nobody can hear a sound that never went through the wire.</p>
<p>Then switch to round 2. Two small repairs, one wire and one rule, and three of the four are green. The first stays orange, and that is right. Administrators create such tasks every day. If one blocked it, then the company would be standing still.</p>
''', kw=['purple team', 'purple exercise', 'threat led testing', 'CBEST', 'TIBER-EU', 'DORA', 'TLPT', 'evidence', 'collaboration'])

K.lesson('plan', 'Planning an exercise', f'''
<h3>Hiding something for a treasure hunt</h3>
<p>Whoever organises a treasure hunt for a children&rsquo;s birthday party thinks about a few things beforehand. How far may they go? Not across the main road. Who is allowed to know where the treasure is? What does somebody call if a child has fallen over? And what should the children have found by four o&rsquo;clock? If one does not think about this, then at five somebody is looking for a child in the neighbour&rsquo;s shed.</p>
{show('A one page exercise plan', PLAN, {3: 'Written approval from the owners comes before anything else.', 4: 'Real threat intelligence makes the tests worth running.', 6: 'Writing the expected result first makes gaps obvious.', 9: 'Safety first: anyone can stop it.'}, 'text')}
<h3>One page is enough</h3>
<p>Go through the plan line by line. Line 3 is the signature of those to whom the computers belong. It comes before everything else, since without it the same action would be an offence. Line 4 says where the ideas come from. Not from a film, but from public reports about a group that attacks companies like this one.</p>
<p>Line 6 is the one that is most often left out, and the one that makes the biggest difference. Before each test you write down what you expect. Which log, which rule, which person, within how many minutes. Why beforehand? Because afterwards everybody is wise. &ldquo;Yes, well, it was clear that this would not be noticed.&rdquo; If it says on the sheet, &ldquo;We expect an alert within five minutes,&rdquo; and none comes, then there is nothing to discuss.</p>
<p>And line 9: anybody may stop it, at any time, without having to give a reason. The trainee as well. If something real happens during the exercise, then nobody should have to wonder whether it is part of it.</p>
{steps('Choosing tests', ['Start from threat intelligence about groups targeting your sector.',
       'List their ATT&CK techniques, then pick those you have never tested.',
       'For each, find or write a harmless test that creates the same signal.',
       'Write the expected log, rule and response next to each.',
       'Keep the first exercise small: five or six tests are plenty.'])}
<h3>Five or six</h3>
<p>The temptation is to try out everything at once, 40 tests in one day. At the end you have a list of 31 gaps, and nobody knows where to begin. With six tests you have perhaps four gaps. You can close these within two weeks and then say, &ldquo;Done.&rdquo; The second exercise takes place because the first one did somebody good.</p>
''', kw=['exercise plan', 'scope', 'approval', 'stop rule', 'threat intelligence', 'ATT&CK techniques', 'expected results', 'harmless tests', 'emulation plan'])

K.lesson('run', 'Running it and recording results', f'''
<h3>The chain from the smoke to the bucket</h3>
<p>In a house something is smouldering. In order for somebody to put it out, four things have to happen. The smoke has to get to the detector. The detector has to go off. Somebody has to hear it. And that somebody has to get up and fetch water. If one of the four does not happen, then the house burns down, and it does not matter at all how good the other three were.</p>
<p>This is why you should not write down only &ldquo;noticed&rdquo; or &ldquo;not noticed&rdquo;. You note all four.</p>
{run('coverage')}
<h3>Five, four, two</h3>
<p>Six tests. Five of them were in the log. Four of them set off an alert. And only two of them were dealt with by anybody. The numbers become smaller at each stage, and this is what it looks like in nearly every company the first time.</p>
<p>Look at the two gaps in the output. The scheduled task was not in the log. Here a rule would be of no use, no matter how clever it is, so <code>fix logging first</code>. The remote connection to a server was in the log, but no rule had been watching. That is a completely different repair, done by a different person. Whoever only notes &ldquo;2 not detected&rdquo; would throw both in the same pot.</p>
{run('timing')}
<h3>One minute and twenty-three</h3>
<p>The machine needed one minute on average for ringing. The people needed 23 for doing something. This relationship is typical, and it is a quiet warning against spending all one&rsquo;s money on faster machines.</p>
<p>And then the last line. A large upload was noticed after three minutes, and nobody did anything. If you ask about it, then in most cases nobody was lazy. The alert went into a mailbox that is read on Mondays. Or each of three people thought that one of the other two would do it. You do not find out things like that from any product description. You only find them out if somebody whispers.</p>
''', kw=['running an exercise', 'blocked', 'logged', 'alerted', 'handled', 'VECTR', 'DeTT&CT', 'time to detect', 'time to respond', 'median'])

K.lesson('improve', 'Turning gaps into fixes', f'''
<h3>Which screw first</h3>
<p>You have fetched your old bicycle from the cellar. The light flickers, the chain is rusty, the left brake is loose, and the saddle squeaks. You have half an hour. What do you do?</p>
<p>The brake, of course. It is important, and it is one screw. The chain is important too, but takes an hour. The saddle would be quickly done but does not matter. Without thinking about it you have just divided benefit by effort.</p>
{run('priority')}
<h3>Four gaps on the scales</h3>
<p>The program does the same thing. The remote connection has a weight of 4 and an effort of 1, that is 4.0. A new local administrator, 3.0. The upload to which nobody reacted, 2.0. And the scheduled task has the greatest weight, 5, but it needs a new wire, effort 3, so 1.7.</p>
<p>Is it then the last one? By the numbers yes. But remember the chain. As long as the log is missing, you are blind in this place for everything that will come later as well. A sensible team does the two easy ones this week, and at the same time somebody orders the cable. Numbers like these are there to start a conversation. They do not end it.</p>
{run('rounds')}
<h3>The second round is the actual one</h3>
<p>After the repairs the same six tests, in the same order. Logged 6 instead of 5. Alerted 6 instead of 4. Handled 5 instead of 2. This is a small table with a great effect, since anybody can read it, even if they do not know what a SIEM is.</p>
<p>Without the second round you do not have an improvement. You have a hope with a ticket number. It happens surprisingly often that a gap is reported as closed and is still open, because the rule was switched on in the test system.</p>
<p>And the last line of the output says how it stays that way. All the tests that pass are run again every month. In the autumn somebody updates a program, a field is suddenly called something else, and a rule goes blind, quite silently. The test notices it on the first of the month. An intruder would notice it on some other day.</p>
{run('heat')}
<h3>The map with the white patches</h3>
<p>The bars show how much is covered in each phase of an attack. At the end, with the damage, everything is full, 2 out of 2. With the way of settling in, persistence, only 1 out of 5. So this company would notice when everything is burning, but not when somebody is moving in.</p>
<p>Now you know where the next six tests will come from. You do not have to think for long.</p>
''', kw=['fix list', 'owners', 'prioritisation', 'retest', 'regression testing', 'continuous validation', 'heat map', 'ATT&CK coverage'])

K.lesson('tools', 'Frameworks and tools for purple work', f'''
<h3>Sheet music for practising</h3>
<p>A musician does not make up their own exercises. There are books full of them, collected by people who knew what matters. For purple exercises there are such collections too, and nearly all of them are free.</p>
{table(['Resource', 'What it gives you', 'Cost'], [
    ['MITRE ATT&CK', 'Common names for attacker behaviour', 'Free'],
    ['CTID adversary emulation library', 'Realistic, documented plans for known groups', 'Free'],
    ['MITRE Caldera', 'Automation of agreed tests in a lab', 'Free, open source'],
    ['VECTR', 'Tracking results and progress over time', 'Free, open source'],
    ['DeTT&CT', 'Scoring data source and detection coverage', 'Free, open source'],
    ['PTEF (SCYTHE)', 'A written method for running purple exercises', 'Free']])}
<h3>What you need of it, and when</h3>
<p>At the beginning you need two things from this table. The first line gives you a common language, so that red and blue mean the same thing when they say &ldquo;T1053&rdquo;. And a table for the results. This may be an ordinary spreadsheet with four columns.</p>
<p>The second line becomes interesting as soon as you want to practise not individual sounds but a whole piece. In it there is, step by step, how a certain group really went about it, translated into tests that do no damage. Then the exercise tells a story, from the email to the upload, and the blue side can see how one thing leads to the next.</p>
<p>Automation, Caldera for example, comes last. A machine that carries out 50 tests by itself is wonderful if you know precisely where it is allowed to do so. In the wrong network it is a machine that does 50 strange things by itself. So first by hand, then slowly, and never without somebody sitting next to it.</p>
''', kw=['MITRE ATT&CK', 'CTID', 'adversary emulation', 'Caldera', 'VECTR', 'DeTT&CT', 'PTEF', 'automation', 'tools'])

K.lesson('setup', 'Setting it up: a first purple exercise in your lab', f'''
<h3>Two chairs in your living room</h3>
{setup('A home purple lab', [
    ['Machines', 'One Windows evaluation VM and one Linux VM on a host only network, from the Home Lab chapter.'],
    ['Logging', 'Sysmon on Windows, auditd on Linux, both forwarding to a free Elastic or Wazuh install.'],
    ['Tests', 'Harmless actions you choose: add a local test user, create a scheduled task that opens Notepad, rename 300 test files.'],
    ['Rules', 'One Sigma rule for each test, converted for your SIEM, from the Sigma chapter.'],
    ['Tracking', 'Run VECTR in Docker, or keep a simple sheet with the four columns.'],
    ['Report', 'A one page result: tests, four results each, fixes, retest date.']])}
<p>You can do this on your own as well. You are then simply first the one and afterwards the other. It helps to write down the expected result on a piece of paper before you change chairs, otherwise you will cheat without wanting to.</p>
{lab('Run three harmless tests in your lab, record blocked, logged, alerted and handled for each, fix one gap, and run the test again to show the change.')}
<h3>The first time something is missing</h3>
<p>With the third test, at the latest, something will be missing that you were sure about. Many people get annoyed then and look for the mistake in the test. Be pleased. This very moment is the reason why you built the laboratory. You have just found a gap that costs nothing.</p>
''', kw=['setup', 'lab', 'Sysmon', 'auditd', 'Wazuh', 'Elastic', 'VECTR', 'Docker', 'harmless tests'])

K.lesson('teams', 'How the three colours work together', f'''
<h3>Two groups that do not like each other</h3>
<p>In some companies red and blue do not get on. Red comes, breaks something, and writes a report about how bad blue is. Blue then hides behind excuses. The next year the same game.</p>
{teams('Brings realistic behaviour based on threat intelligence, runs only agreed, harmless tests within scope, and explains what each test copies.',
       'Watches tools live, records the four results, owns the fixes for logging, rules and response, and leads the retest.',
       'Facilitates the day, keeps the plan and the stop rule, records evidence, and makes sure every gap becomes a tracked fix.')}
<p>What helps is surprisingly simple, one room. If somebody from red is sitting next to somebody from blue and sees how they look through 200 alerts, then they no longer say, &ldquo;You overlooked it.&rdquo; And if somebody from blue sees how long red had to try before something worked, then they notice that their work was not in vain at all.</p>
<p>In one team they swap places after lunch. In the afternoon the analyst whispers, and the tester sits in front of the screen. After this no report with the word &ldquo;failed&rdquo; was ever written again. It says &ldquo;not heard yet&rdquo;.</p>
{detect('Signs your purple programme is working', [
    ['Alert coverage rises between rounds', 'VECTR or results sheet', 'Keep the regression set running'],
    ['Time to act falls', 'Exercise timings', 'Celebrate, then raise the bar'],
    ['Logging gaps closed', 'DeTT&CT scores', 'Move on to rule quality'],
    ['Same gap appears twice', 'Fix tracker', 'Escalate the owner, check the root cause'],
    ['Teams ask for the next exercise', 'Feedback', 'Plan a quarterly rhythm']])}
''', kw=['red team', 'blue team', 'purple team', 'facilitator', 'programme health'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Why purple, the four questions: blocked, logged, alerted, handled.</p>',
    '<p>One page plans, ATT&CK mapping, harmless lab tests, simple tracking.</p>',
    '<p>Leading exercises, VECTR and DeTT&CT, prioritised fixes, regression sets.</p>',
    '<p>Threat led programmes, emulation plans, TIBER-EU, CBEST and DORA TLPT, board reporting.</p>')}
{grow('Explain the four questions.', 'Run a lab exercise.', 'Lead a threat led testing programme.')}
<h3>What does one exercise cost</h3>
<p>Six people, one day, that is 48 hours. Two days of preparation for two people, 32. Repairs, let us say, 60 hours. Then the second round, half a day with four people, 16. Altogether 156 hours, at 60 dollars about 9,400.</p>
<p>In return three things have been closed that were open before. If a big test from outside costs 40,000 dollars and finds 20 gaps, of which 8 are closed in the following year, then one closed gap costs 5,000 dollars there.</p>
{f"Purple: {156*60/3:,.0f} dollars per closed gap, with proof from the second round. Outside test: {40000/8:,.0f} dollars"}
<p>The two do not replace each other. The large test finds things that nobody thought of. But the calculation shows where the value comes into being. It is not in finding something. It is on the day on which somebody closes it and somebody else looks to see whether it is really closed.</p>
<h3>A second example: the siren in a fishing village on the Sanriku coast</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the north-east coast of Japan there is a village with a small harbour, a school and a road that leads up to a temple. After a big earthquake the sea can come. This is why there are loudspeakers on tall masts. Haruko Sasaki worked at the town hall and was responsible for them.</p>
<p>Every month on the first Monday a melody was played, and then somebody noted, &ldquo;Loudspeaker test carried out, all in order.&rdquo; In fact this only meant that the machine in the town hall had said that it had sent something.</p>
<p>Haruko had a niece who was hard of hearing, and one evening she asked, &ldquo;Auntie, how do I actually know?&rdquo; After that Haruko could not sleep any more.</p>
<p>On the next first Monday she did not sit in the town hall. She had asked 30 people to help, and each had a slip of paper with four questions. Did the loudspeaker near you say anything? Could you understand it? Did you know what to do? Did you walk to the temple, and how many minutes did it take you? Her colleague pressed the button. Then they met in the school gymnasium, and there was tea.</p>
<p>All of the loudspeakers had made a noise except for one. That was at the fish market, where most people are in the mornings. At four others one had heard something but had only understood, &ldquo;wa wa wa&rdquo;, since the echo came back from the mountain. Of those who had understood it, a third did not know the way that begins behind the school. And one old man had understood everything, had set off at once, and had needed 34 minutes, because of the steps.</p>
<p>&ldquo;In the book it said &rsquo;all in order&rsquo; eleven times in succession,&rdquo; says Haruko.</p>
<p>Every one of the four questions needed a different craftsman. An electrician for the fish market. For the echo somebody from the radio station, who had the announcement spoken more slowly and with pauses. For the way the schoolchildren painted blue footprints on the road. And for the old man the baker&rsquo;s son now comes with the delivery van, that is written down, with a telephone number and a second name in case he is not there.</p>
<p>In the following month the same 30 people, the same four questions. 30 heard it, 28 understood it, 27 walked, the longest took 16 minutes. For the niece there is a lamp that flashes. She had tested it herself eleven times, on ordinary evenings, just to be sure.</p>
<p>They still practise on the first Monday. Nobody writes &ldquo;all in order&rdquo; any more. In the book there are now four numbers.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We bought the best product, it scored 99 percent in the test.&rdquo; That was at the manufacturer&rsquo;s, on a fresh computer, with all the settings switched on, and with somebody sitting in front of it. Your house has different walls. It may be that the volume is set to zero. There is precisely one way of finding out. Go into the child&rsquo;s room and whisper.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose something at home that is meant to warn you. The smoke detector, the reminder in your calendar, the tone for messages from a certain person. Try it out with somebody else, and ask all four questions. Did it trigger? Did you hear it, in the room in which you usually are? Did you know what it meant? What did you do?</p>
<p>With most people the smoke detector rings loudly, and then they are standing in the hall and do not know where the fire extinguisher is. Look for it now. After that repeat it once. This was a purple exercise with two rounds.</p>
{recap([
    '<b>Why</b>: turn detection from belief into evidence, and fix gaps fast. CBEST 2014, TIBER-EU 2018, DORA 2025.',
    '<b>Plan</b>: one page, written approval, threat based ATT&CK tests, expected results, stop rule, harmless tests only.',
    '<b>Run</b>: blocked, logged, alerted, handled, with timings. Record in VECTR or a sheet.',
    '<b>Improve</b>: logging first, prioritise by value and effort, retest, keep a regression set.',
    '<b>Tools</b>: ATT&CK, CTID emulation plans, Caldera, VECTR, DeTT&CT, PTEF.'],
    'Purple 1.2: vulnerability management.')}
{files('Two tasks: a coverage scorer and a gap prioritiser.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a purple exercise?', ['A paint test', 'Attack and defence teams running harmless tests together and fixing gaps', 'A phishing email', 'A firewall rule'], 1, 'Together.', 'Learning happens the same day.')
K.quiz('e', 'What must exist before any test runs?', ['A party', 'Written approval and an agreed scope', 'A new laptop', 'A press release'], 1, 'Approval.', 'Plus a stop rule.')
K.quiz('e', 'What are the four questions for each test?', ['Who, what, when, why', 'Blocked, logged, alerted, handled', 'Fast, slow, red, blue', 'Cost, time, risk, fun'], 1, 'Four stages.', 'Each gap needs a different fix.')
K.quiz('e', 'Why should tests be harmless?', ['They are cheaper', 'They create the same signals without causing damage', 'Harmful tests are faster', 'It does not matter'], 1, 'Safety.', 'For example a test user, not real malware.')
K.quiz('m', 'If a test was not logged, what should be fixed first?', ['The alert rule', 'Log collection', 'The report font', 'Nothing'], 1, 'Data first.', 'No rule can fire without the log.')
K.quiz('m', 'What is VECTR used for?', ['Email', 'Tracking purple team results over time', 'Encrypting disks', 'Building apps'], 1, 'Tracking.', 'Free and open source.')
K.quiz('m', 'What is a regression set?', ['Old laptops', 'Passing tests rerun regularly so fixes do not quietly break', 'A statistics method only', 'A backup'], 1, 'Keep testing.', 'Run monthly or after big changes.')
K.quiz('m', 'Why base tests on threat intelligence?', ['It looks good', 'So tests copy behaviour of groups that really target you', 'It is required for every test', 'To save time only'], 1, 'Realism.', 'Use ATT&CK group profiles.')
K.quiz('m', 'What is a stop rule?', ['A rule to block IPs', 'Anyone may halt the exercise if something unexpected happens', 'A SIEM rule', 'A lunch break'], 1, 'Safety.', 'Written in the plan.')
K.quiz('h', 'What does DORA require of significant EU financial entities?', ['Nothing', 'Threat led penetration testing at least every three years', 'Daily phishing tests', 'No cloud use'], 1, 'TLPT.', 'Applied from 17 January 2025.')
K.quiz('h', 'An alert fired in 1 minute, but a person acted after 40. What kind of fix is needed?', ['A new log source', 'A process or staffing change, such as paging for high severity', 'A new firewall', 'Nothing'], 1, 'People and process.', 'Purple fixes process too.')
K.quiz('h', 'What does the CTID adversary emulation library provide?', ['Malware', 'Documented plans describing how known groups behave', 'Free laptops', 'Passwords'], 1, 'Emulation plans.', 'Makes tests realistic.')
K.quiz('x', 'Which scheme did the Bank of England start in 2014?', ['TIBER-EU', 'CBEST', 'DORA', 'PCI DSS'], 1, 'CBEST.', 'Threat intelligence led testing for UK finance.')
K.quiz('x', 'How should gaps be prioritised?', ['Alphabetically', 'By how often attackers use the technique compared with the effort to fix', 'Randomly', 'Newest first'], 1, 'Value per effort.', 'Logging gaps usually come first.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '6 tests ran and 4 were alerted on. How many were missed?', '2', '6 &minus; 4.', ['Ran 6.', 'Alerted 4.', eq('2 missed')], check=2)
K.calc('e', '3 of 6 tests alerted. What percent is that?', '50', '3 / 6 &times; 100.', ['3 / 6 = 0.5.', '&times; 100.', eq('50%')], check=50)
K.calc('e', 'DORA testing at least every 3 years. How many tests in 12 years at minimum?', '4', '12 / 3.', ['Divide.', '= 4.', eq('4')], check=4)
K.calc('m', 'Alert times were 1, 1 and 3 minutes. What is the median?', '1', 'Middle value.', ['Sorted: 1, 1, 3.', 'Middle is 1.', eq('1 minute')], check=1)
K.calc('m', 'Weight 5, effort 3. Value per effort, to one decimal?', '1.7', '5 / 3.', ['5 / 3 &asymp; 1.67.', 'Round.', eq('1.7')], check=1.7)
K.calc('m', 'Alerted went from 4 of 6 to 6 of 6. By how many percentage points did coverage rise, to one decimal?', '33.3', '100 &minus; 66.7.', ['Before 4 / 6 &asymp; 66.7%.', 'After 100%.', eq('33.3 points')], check=33.3)
K.calc('h', 'Persistence: 1 of 5 detected. Execution: 5 of 6. What is the difference in percentage points, to one decimal?', '63.3', '83.3 &minus; 20.', ['5 / 6 &asymp; 83.3%.', '1 / 5 = 20%.', eq('63.3 points')], check=63.3)
K.calc('h', 'Response time fell from 40 minutes to 0.5 minutes. How many times faster is that?', '80', '40 / 0.5.', ['Divide.', '= 80.', eq('80 times faster')], check=80)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('coverscore', 'e', 'A coverage scorer',
         '<p>Write <code>score(results)</code>. Each result is (name, logged, alerted, handled) with booleans. Return a dictionary with the counts of logged, alerted and handled, using the keys <code>"logged"</code>, <code>"alerted"</code> and <code>"handled"</code>.</p>',
         '''
def score(results):
    # your code here
    pass
''', [('score([("a", True, True, False), ("b", False, False, False)])', {'logged': 1, 'alerted': 1, 'handled': 0}), ('score([])', {'logged': 0, 'alerted': 0, 'handled': 0})],
         '''
def score(results):
    return {"logged": sum(r[1] for r in results), "alerted": sum(r[2] for r in results), "handled": sum(r[3] for r in results)}
''', 'True counts as 1 when you add booleans.', '<p>These three numbers are the headline of every exercise report.</p>')
K.assign('gapsort', 'm', 'A gap prioritiser',
         '<p>Write <code>order(gaps)</code>. Each gap is (name, weight, effort). Return the names sorted by weight divided by effort, highest first. When two are equal, keep alphabetical order of names.</p>',
         '''
def order(gaps):
    # your code here
    pass
''', [('order([("a", 3, 1), ("b", 5, 3), ("c", 4, 2)])', ['a', 'c', 'b']), ('order([("y", 2, 1), ("x", 4, 2)])', ['x', 'y']), ('order([])', [])],
         '''
def order(gaps):
    return [g[0] for g in sorted(gaps, key=lambda g: (-g[1] / g[2], g[0]))]
''', 'Sort by a tuple: the negative ratio first, then the name.', '<p>Doing the most valuable fixes first keeps momentum.</p>')

K.must('Why', 'Purple turns detection from belief into evidence and fixes gaps fast. CBEST 2014, TIBER-EU 2018, DORA TLPT from 2025.')
K.must('Plan', 'One page, written approval, scope, threat based ATT&CK tests, expected results, stop rule, harmless tests.')
K.must('Run', 'Blocked, logged, alerted, handled, with timings, recorded in VECTR or a sheet.')
K.must('Improve', 'Logging first, prioritise by value per effort, retest, regression set run monthly.')
K.must('Tools', 'ATT&CK, CTID emulation library, Caldera, VECTR, DeTT&CT, PTEF.')

T = K.topic(
    slug='eh-purple', topic='eh-purple', step=(1, 'Testing and fixing', 'eh-p1', 'Running purple team exercises and managing vulnerabilities from finding to fix.', 'Purple teaming and programmes'),
    title='Purple team exercises: plan, run harmless tests, measure and improve', short='Purple exercises', badge='1.1', minutes=80,
    lead='How attack and defence teams learn together: planning a threat based exercise with approval and a stop rule, running harmless tests, recording blocked, logged, alerted and handled, and turning gaps into tested fixes.',
    desc='purple team, purple exercise, threat led testing, TIBER-EU, CBEST, DORA, TLPT, ATT&CK, adversary emulation, CTID, Caldera, VECTR, DeTT&CT, PTEF, coverage, regression set, time to detect',
    summary='Why purple exercises, planning, running and recording, turning gaps into fixes, frameworks and tools, a lab exercise and team roles.',
    keywords=['purple team', 'exercise', 'ATT&CK', 'VECTR', 'DORA', 'coverage'],
    recap='<p>Plan on one page with approval, run harmless threat based tests together, record blocked, logged, alerted and handled, fix logging first, and retest.</p>',
    added='2026-12-02')
