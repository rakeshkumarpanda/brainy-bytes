# Purple 2.2: security metrics and reporting. Checked against NIST SP 800-55 Volumes 1 and 2 (Measurement Guide for
# Information Security, final December 2024), the NIST Cybersecurity Framework 2.0 (February 2024, Govern function and
# tiers), CIS Controls v8.1 (June 2024, implementation groups), the US SEC rule of July 2023 requiring annual disclosure
# of cybersecurity risk management, strategy and governance (Regulation S-K Item 106), and the IBM and Ponemon Cost of
# a Data Breach Report 2024 (global average 4.88 million dollars, 258 days on average to identify and contain a breach).
# Annualised loss expectancy (ALE = SLE x ARO) follows the classic quantitative risk method also used in FAIR style
# analysis.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-metrics')
K = Kit()

K.code('kpis', r'''
# A small security scorecard with targets and red, amber or green status (made up numbers)
kpis = [("Admins with phishing resistant MFA", 86, 100, "higher"), ("KEV findings fixed on time", 91, 95, "higher"),
        ("Laptops and servers with EDR", 97, 98, "higher"), ("Median hours to contain an incident", 6, 4, "lower"),
        ("Staff who reported the last phishing test", 41, 50, "higher")]
for name, value, target, better in kpis:
    gap = (target - value) if better == "higher" else (value - target)
    status = "GREEN" if gap <= 0 else "AMBER" if gap <= 0.1 * target else "RED"
    print(f"{name:42} {value:>4} (target {target:>3}) {status}")
''')

K.code('times', r'''
# Mean time to detect and to respond, from incident timestamps in hours (made up incidents)
incidents = [("phish-21", 0.0, 0.4, 2.0), ("malware-7", 0.0, 5.0, 9.0), ("cloud-3", 0.0, 30.0, 34.0), ("phish-22", 0.0, 0.2, 1.5)]
# (name, started, detected, contained)
detect = [d - s for _, s, d, _ in incidents]
respond = [c - d for _, _, d, c in incidents]
print(f"MTTD: {sum(detect) / len(detect):.1f} h   MTTR: {sum(respond) / len(respond):.1f} h")
slowest = max(incidents, key=lambda i: i[2] - i[1])
print("slowest to detect:", slowest[0], f"({slowest[2] - slowest[1]:.0f} h) -> look at logging for that area")
''')

K.code('forecast', r'''
# Will we hit the target in time? A simple straight line forecast (made up monthly MFA coverage, percent)
months = ["Jul", "Aug", "Sep", "Oct", "Nov"]
coverage = [62, 68, 75, 81, 86]
step = (coverage[-1] - coverage[0]) / (len(coverage) - 1)
print(f"average gain: {step:.1f} points a month")
value, n = coverage[-1], 0
while value < 100:
    value += step
    n += 1
print(f"at this pace, 100% in about {n} more month{'s' if n > 1 else ''}")
''')

K.code('ale', r'''
# Annualised loss expectancy: ALE = SLE x ARO. Is a control worth it? (made up numbers)
sle = 400_000          # single loss expectancy: cost of one ransomware incident at this company
aro_before = 0.20      # annual rate of occurrence: about once in 5 years
aro_after = 0.05       # with offline backups and EDR: about once in 20 years
control_cost = 30_000  # per year
ale_before, ale_after = sle * aro_before, sle * aro_after
print(f"ALE before: {ale_before:,.0f}   ALE after: {ale_after:,.0f}")
print(f"risk reduced by {ale_before - ale_after:,.0f} a year for a cost of {control_cost:,}")
print("worth it" if ale_before - ale_after > control_cost else "not worth it on these numbers")
''')

K.code('vanity', r'''
# Activity numbers versus outcome numbers (made up)
activity = {"firewall blocks": 1_284_551, "tickets closed": 412, "training videos watched": 2_310}
outcome = {"admins with strong MFA (%)": 86, "KEV fixed on time (%)": 91, "median hours to contain": 6}
print("Activity (busy, not necessarily safer):")
for k, v in activity.items(): print(f"  {k:28} {v:,}")
print("Outcomes (tell leaders about risk):")
for k, v in outcome.items(): print(f"  {k:28} {v}")
''')

REPORT = '''Quarterly security report to the board (one page)
1. Headline: overall risk is DOWN this quarter. Two items need a decision.
2. Top risks:   ransomware (amber), cloud misconfiguration (green), supplier access (red)
3. Key measures (target / now / trend):
     Admin MFA, phishing resistant      100% / 86% / up
     KEV findings fixed on time          95% / 91% / up
     EDR coverage                        98% / 97% / flat
     Median hours to contain              4 / 6   / down (better)
4. Incidents: 4 handled, none reportable, lessons applied.
5. Decisions needed:
     a) Fund supplier access review tool (cost 25,000, reduces red risk)
     b) Accept 3 legacy OT systems unpatched until March, with extra monitoring'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why security needs good numbers', f'''
<h3>Ten thousand steps</h3>
<p>Somebody is wearing a watch that counts their steps. In the evening it says 10,482. They are proud. The doctor, on the other hand, asks about their blood pressure, and it is much too high. &ldquo;But I took 10,482 steps!&rdquo; &ldquo;That is lovely. And your blood pressure?&rdquo;</p>
<p>Both are numbers. One of them is nice to look at and counts by itself. The other one says something about how you are. It is much less fun to measure it, and precisely it decides whether something has to be done.</p>
<p>In security there are watches that count everything. 1.2 million attacks blocked! 412 tickets closed! These are the steps. Those who have to decide how much money goes where need the blood pressure.</p>
{risk('Bad metrics hide real risk behind impressive numbers, waste effort on what is easy to count, and leave leaders unable to make good decisions.')}
{wwh('Security metrics are measurements that show whether security goals are being met, reported to the people who must act on them.',
     'They turn security from opinion into evidence and help leaders fund what reduces risk most.',
     'Start from goals, choose few outcome metrics with targets and owners, avoid vanity numbers, show trends, and tailor reports to each audience.')}
<h3>258 days</h3>
<p>A large study from 2024 found that it took 258 days on average until a break-in had been discovered and dealt with, and that one cost 4.88 million dollars on average. The number of blocked attacks was enormous in all of these companies.</p>
<p>In the meantime some of this has also become a legal matter. Companies listed on the American stock exchange have had to describe every year since 2023 how they manage this risk and who on the board looks after it. Whoever only has steps to show then has a problem.</p>
{viz('ehmetrics')}
<h3>Four questions for a number</h3>
<p>In the animation a number has to take an exam. Take &ldquo;Attacks blocked by the firewall&rdquo; first. 1,284,551. Does it belong to a goal? Which one? Can it be measured? Yes, by itself. Does it lead to somebody doing something? If it is twice as high tomorrow, nobody knows whether this is good or bad. And can one cheat? Very easily, one only has to log more noise. One out of four.</p>
<p>Then choose the share of administrators with a strong second factor. It belongs to a goal, nobody should take over an account. It can be measured. If it is 86 percent, then there are names behind the missing 14, and one can ring them up. And one can only improve it by really improving something. Four out of four. In the monthly report it needs just as much space as the other one.</p>
''', kw=['security metrics', 'reporting', 'board', 'SEC 2023', 'Item 106', 'NIST SP 800-55', 'IBM Cost of a Data Breach 2024', '4.88 million', '258 days'])

K.lesson('good', 'What makes a good metric', f'''
<h3>The teacher who counts pages</h3>
<p>A teacher wants to know how good the essays are, and because reading takes a long time, she counts the pages. After two weeks everybody writes longer essays. After a month they write in large letters. After two months they have learned a great deal, namely how to fill pages.</p>
<p>The number has not become wrong. It has changed people. This happens with every number to which a consequence is attached. So before you introduce one, ask, &ldquo;What would somebody do who only wants the number to look good?&rdquo; If the answer is something bad, then you need a different number, or a second one that watches the first.</p>
{run('vanity')}
<h3>Two boxes</h3>
<p>Above in the output are the busy ones. Blocks, tickets, training videos that were watched. They are not wrong, and for organising one&rsquo;s own day they may be useful. If there are 412 tickets this month and 200 last month, then somebody needs help.</p>
<p>Below are the ones that say something about the danger. 86 percent of the administrators, 91 percent of the urgent gaps on time, 6 hours until something was stopped. With every one of them one can immediately ask the next question. &ldquo;Who are the 14 percent?&rdquo;</p>
<p>Look at the videos once more. 2,310 of them were watched. And do people now recognise false emails? The video is the activity. What you want to know is how many reported the last test email. These two numbers have less to do with each other than one would hope.</p>
{table(['Type', 'Example', 'Good for'], [
    ['Vanity', 'Attacks blocked, emails filtered', 'Very little, avoid in reports'],
    ['Activity', 'Tickets closed, scans run, videos watched', 'Running the team day to day'],
    ['Coverage', 'Devices with EDR, admins with strong MFA', 'Showing gaps in controls'],
    ['Speed', 'Time to detect, contain, patch KEV items', 'Showing how fast you respond'],
    ['Outcome', 'Incidents with impact, risk reduced in money', 'Board level decisions']])}
<h3>From the top to the bottom of the table</h3>
<p>The kinds in the table become more valuable the further down you go, and more difficult to measure. That is not a coincidence. A step counter is cheap because it does not know anything about your health. If somebody shows you a report full of numbers that could be had without any effort, then be friendly and a little suspicious.</p>
''', kw=['good metrics', 'vanity metrics', 'activity metrics', 'outcome metrics', 'coverage metrics', 'speed metrics', 'actionable', 'gaming'])

K.lesson('core', 'A core set of metrics for most teams', f'''
<h3>The dashboard in the car</h3>
<p>In a car there are hundreds of sensors. On the dashboard you can see four or five things. The speed, the fuel, the temperature, and a few lamps that are usually off. Nobody has ever said, &ldquo;I would also like to see the voltage of the third cable.&rdquo; If all of it were displayed, then you would overlook the one lamp that is red.</p>
{run('kpis')}
<h3>Five instruments</h3>
<p>With each one there are three things: what it is, where it stands and where it should be. Without the third, a number is only a fact. 86, is that a lot? With a target of 100 it is RED.</p>
<p>Most people are surprised that 97 out of 98 is only AMBER. That is right. One percent of 3,000 computers is 30, and in the chapter on endpoints you saw what was standing among the missing ones.</p>
<p>With the fourth line one has to pay attention, for there less is better. 6 hours instead of the 4 that were agreed. If one colours the numbers by a program, then this is where the mistake usually is, and one is celebrating something that is getting worse.</p>
<p>And the last one, 41 percent reported the test email. This is not a school mark for the staff. If somebody reports it after two minutes, then everybody else is protected. So it is a measure of how good your alarm system made of people is.</p>
{run('times')}
<h3>The average and the one from the cloud</h3>
<p>8.9 hours on average until something is noticed. That sounds like a steady state of affairs. But there is one incident with 30 hours, <code>cloud-3</code>, and it pulls up the entire average on its own.</p>
<p>This is the most useful sentence about averages: always look at the longest one. If in the cloud nothing is being logged, then you do not have a problem with your speed. You have a dark room. Next month perhaps the average will be 3.6 hours, not because everybody has become faster but because somebody switched on the light in one room.</p>
''', kw=['KPIs', 'targets', 'RAG status', 'MFA coverage', 'EDR coverage', 'KEV on time', 'MTTD', 'MTTR', 'report rate', 'CIS Controls v8.1', 'CSF 2.0 tiers'])

K.lesson('money', 'Talking about risk in money', f'''
<h3>Buying an umbrella</h3>
<p>It costs 20 dollars. If you get soaked, then you have to have your suit cleaned for 40. In your town it rains by surprise on about five days a year when you are in the suit. So the rain costs you 200 a year. The umbrella is worth it.</p>
<p>If you live in the desert and it rains once in ten years, then it costs you 4 dollars a year. No umbrella.</p>
<p>You have just done what in large companies is called quantitative risk analysis. How expensive is it once, and how often does it happen?</p>
{eq('ALE = SLE × ARO')}
<p>SLE is one time in the rain. ARO is how often a year. ALE is what it costs you per year on average, although in reality it never costs precisely this. In most years it is zero, and in one year it is a great deal.</p>
{run('ale')}
<h3>80,000 against 20,000</h3>
<p>In the example one attack with ransomware would cost 400,000. Without protection one expects one roughly every five years, so 0.2 a year. That makes 80,000 per year. With good backups and monitoring it would only be about every 20 years, so 20,000. The protection therefore saves 60,000 a year and costs 30,000. Worth it.</p>
<p>If the managing director now asks, &ldquo;How do you know that it is every five years?&rdquo; then do not be offended. You do not know it. It is an estimate, and you should say so. Then calculate it once more with every ten years. 40,000 before, 10,000 after, 30,000 saved, 30,000 cost. Exactly zero. Now the conversation has become interesting, since everybody can see on what it depends: do we believe in every five years or in every ten?</p>
<p>That is the real benefit of the formula. It does not give you the truth. It turns, &ldquo;I have a bad feeling,&rdquo; into a question that two people can talk about sensibly.</p>
{note('Estimates are not facts. Show ranges, say where the numbers came from, and revisit them each year with real incident data.', 'warn')}
<h3>The rare and the terrible</h3>
<p>One thing the formula cannot do. Something that happens once in 100 years and costs 50 million has the same ALE as something that costs 500,000 every year. For a small company the second one is unpleasant and the first one is the end. So with everything that you would not survive, do not only look at the product. Look at the first number as well.</p>
''', kw=['ALE', 'SLE', 'ARO', 'quantitative risk', 'FAIR', 'cost benefit', 'control value', 'estimates', 'ranges'])

K.lesson('report', 'Reporting to different audiences', f'''
<h3>The doctor explains it</h3>
<p>A doctor has 14 pages of laboratory values in front of them. They do not read them out to you. They say, &ldquo;On the whole you are doing better than last year. Two things. The blood pressure is too high, for that you need a tablet. And with the knee you have to decide, an operation now, or wait for half a year. What would you prefer?&rdquo; After three minutes you know everything that you have to know, and you know what you have to decide.</p>
<p>To their colleague they would hand over the 14 pages.</p>
{show('A one page board report', REPORT, {1: 'The headline first, in plain words.', 2: 'Top risks with a simple colour each.', 3: 'Few measures, each with a target, current value and trend.', 9: 'Every report should end with the decisions you need.'}, 'text')}
<h3>One page for the board</h3>
<p>Line 1 comes first and contains the verdict. &ldquo;Overall the risk has gone down. Two things need a decision.&rdquo; If somebody is called out of the meeting after this sentence, then they have understood the most important thing.</p>
<p>Line 2 has three risks with colours. Line 3 a few numbers, with target, value and direction. The direction is often more important than the value. 86 percent and rising is a different conversation from 86 percent and falling.</p>
<p>And line 9 is the reason why the page exists at all. Decisions. &ldquo;Approve 25,000 for this.&rdquo; &ldquo;Accept that three old machines will remain without updates until March, with additional monitoring.&rdquo; With this second one something important happens. The risk no longer belongs to the technicians. Somebody who is entitled to do so has looked at it and has said, &ldquo;Yes, we will bear this until March.&rdquo; If you leave this line out, then everybody nods, and nothing happens.</p>
{run('forecast')}
<h3>Three more months</h3>
<p>The last program draws a straight line. In July it was 62 percent, in November 86. On average 6 points a month, so 100 percent in about three months. For a report this is a wonderful sentence, &ldquo;We will be finished in February.&rdquo;</p>
<p>But be careful with straight lines. The first 80 percent were those who like to join in. The last ten are the one who is constantly travelling, the old account for a machine, and the director who does not want to. They do not come at 6 points a month. So write, &ldquo;In February, if we find a solution for these four,&rdquo; and attach the four names.</p>
''', kw=['audiences', 'board report', 'one page', 'headline', 'trends', 'decisions', 'executives', 'engineers', 'forecast'])

K.lesson('setup', 'Setting it up: your first scorecard', f'''
<h3>Five numbers in a spreadsheet</h3>
{setup('Build a scorecard in a week', [
    ['Goals', 'Write three security goals in plain words, such as stop account takeover.'],
    ['Metrics', 'Choose one or two outcome or coverage metrics per goal, using the four tests.'],
    ['Sources', 'Name the system of record for each: identity provider, EDR console, scanner, ticket system.'],
    ['Targets', 'Agree a target and an owner for each metric with the people who must act.'],
    ['Tool', 'Start with a spreadsheet or a simple dashboard in your SIEM. Fancy tools can come later.'],
    ['Rhythm', 'Update monthly, review trends, report quarterly to leaders.']])}
<p>Begin with the goals, in words that your neighbour would understand. &ldquo;Nobody should be able to get into our accounts.&rdquo; The number follows from the goal. Whoever begins the other way round, with what the tool can display, ends up with steps.</p>
{lab('Build a five metric scorecard for a made up 200 person company, with targets, current values, colours and trends, and write a one page board report with one decision request.')}
<h3>Ask the person who would have to act</h3>
<p>A good test for your scorecard: go with it to somebody whose name is on it as the person responsible, and point to a red number. Ask, &ldquo;What will you do tomorrow?&rdquo; If they know it immediately, then the number is good. If they shrug, then it is too far away from their work, or they are not the right one.</p>
''', kw=['setup', 'scorecard', 'goals', 'system of record', 'targets', 'owners', 'dashboard', 'monthly review', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in measurement', f'''
<h3>The number that was too good</h3>
{teams('Provides evidence from exercises, such as which attack paths worked, so metrics reflect real risk rather than assumptions.',
       'Owns most operational metrics: coverage, detection and response times, patch speed, and keeps the data honest.',
       'Measures detection coverage against ATT&CK and tracks how it improves after each exercise.')}
<p>In one company the share of the urgent gaps that had been closed in time rose from 78 to 99 percent within one quarter. There was cake. Red was not quite convinced and looked at three servers that they knew from the last exercise. On all three the gaps were open.</p>
<p>What had happened? The program that searches for gaps had not been able to log in to 200 servers since an update. What it does not see, it does not count. The 99 percent were 99 percent of a smaller world. Nobody had cheated.</p>
<p>Since then the number has had a companion, &ldquo;Share of the servers that were really searched.&rdquo; The two are always shown side by side. A number that suddenly becomes beautiful is a reason to look, not only to have cake.</p>
{detect('Signs your metrics need work', [
    ['A number looks great but incidents keep happening', 'Incident reviews', 'Check whether the metric measures outcomes'],
    ['A metric jumps after a process change', 'Trend review', 'Check for gaming or a data source change'],
    ['Nobody can say who owns a red metric', 'Scorecard', 'Assign an owner and a date'],
    ['Leaders ask what to do and nobody knows', 'Board feedback', 'End every report with decisions'],
    ['Too many metrics to read', 'Report length', 'Cut to the ten that matter most']])}
''', kw=['red team', 'blue team', 'purple team', 'data quality', 'ownership'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Why numbers matter, simple counts with targets.</p>',
    '<p>Four tests, vanity versus outcome, MTTD and MTTR, a five metric scorecard.</p>',
    '<p>Monthly reporting, owners, trends, ALE estimates, audience specific views.</p>',
    '<p>Measurement programmes (NIST SP 800-55), FAIR style quantification, board and regulator reporting.</p>')}
{grow('Explain a vanity metric.', 'Build a scorecard.', 'Report risk to a board.')}
<h3>Two suggestions, one budget</h3>
<p>You have 40,000 dollars. Suggestion A: a new device that stops certain attacks. It lowers the probability of an incident costing 300,000 from 10 to 8 percent. Suggestion B: security keys for all 60 administrators and a week of work, 12,000 altogether. They lower the probability of an incident costing 500,000 from 15 to 3 percent.</p>
{f"A saves {300000*(0.10-0.08):,.0f} dollars a year for 40,000. B saves {500000*(0.15-0.03):,.0f} dollars a year for 12,000"}
<p>The device has a shiny brochure and a salesperson who invites you to lunch. The keys come in a cardboard box. Without the calculation many would have chosen A, and nobody could have reproached them. With the calculation you even have 28,000 left over, and a second suggestion with which you can go to your boss.</p>
<p>And of course the percentages are estimated. Then take the most pessimistic values that somebody in the room still believes. If B wins even then, then the discussion is over.</p>
<h3>A second example: the mosquito nets at Lake Malawi</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the southern end of Lake Malawi there is a health station with four rooms and a mango tree under which the people wait. Chikondi Banda is a nurse there. The most frequent illness is malaria, and against malaria a net above the bed helps, treated so that mosquitoes do not like it.</p>
<p>An aid organisation had delivered nets, and every quarter it wanted to have a number. &ldquo;Nets distributed.&rdquo; In the first year Chikondi reported 2,400. The people in the capital were delighted. In the second year she reported 2,900. There was a certificate.</p>
<p>&ldquo;But at the station I had just as many children with fever as before,&rdquo; she says.</p>
<p>One Saturday she went through the village without a clipboard. She saw nets. One was drying in front of a house with small fish on it. One had been turned into a goal by children. One was lying in its packaging on a cupboard, very neatly, since it was too beautiful for using. And in one house it was hanging up, but above the bed of the grandfather. The children slept on a mat next to it.</p>
<p>On Monday she wrote a new column. Not how many she had given away. How many children had slept under a net last night. That was much more trouble. For that she had to go to 30 houses every month, always different ones, drawn by lot from a hat, and early in the morning, so that she could still see it.</p>
<p>The first number was 31 percent. Nobody gave her a certificate for that. The organisation called and asked whether something had gone wrong, since the old number had been 2,900. &ldquo;Nothing has gone wrong,&rdquo; said Chikondi. &ldquo;We are only looking now.&rdquo;</p>
<p>With the 31 percent she could do something. People did not have any hooks. A net without a hook is a cloth. A bag of hooks costs less than three nets. Then she asked the grandmothers, whom everybody listens to, to explain about the mat. After four months it was 58 percent, after a year 77. And at the station something happened that she wrote in a separate column, in red. The number of children with a fever fell by almost half.</p>
<p>When the district wanted to have a report, she wrote half a page. At the top it said, &ldquo;Fewer children are ill.&rdquo; Below it the two numbers, one going up, the other going down. And at the bottom, &ldquo;I need 400 hooks and a bicycle. Please decide by Friday.&rdquo; She got the bicycle on the Thursday.</p>
<h3>A wrong belief</h3>
<p>&ldquo;What one cannot measure exactly one should not report.&rdquo; Then you will only ever report steps. A rough number about the right thing is worth more than an exact one about the wrong thing. 30 houses, drawn from a hat, are not all of the houses, and nevertheless they told Chikondi more than 2,900 nets that had been counted to the last one. Just say that it is an estimate, and how you arrived at it.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose a goal of your own, sleeping better, for example, or learning a language. Which number would you spontaneously use? Probably something that an app counts, minutes, days in a row. Now ask the four questions. Does it belong to the goal? Can one measure it? Do you know what to do if it is bad? And how would you cheat?</p>
<p>Then look for the blood pressure in it. With a language, perhaps, &ldquo;How many minutes did I manage to talk to somebody without switching to my own?&rdquo; That is more difficult to count. Write it down once a week. After two months you will know which of the two numbers was the honest one.</p>
{recap([
    '<b>Why</b>: leaders decide with your numbers. SEC 2023 disclosure, NIST SP 800-55 (2024), IBM 2024: 4.88 million dollars and 258 days.',
    '<b>Good metrics</b>: tied to a goal, measurable, actionable, hard to game. Avoid vanity metrics.',
    '<b>Core set</b>: MFA and EDR coverage, KEV on time, MTTD and MTTR, phishing report rate, each with target, owner and trend.',
    '<b>Money</b>: ALE = SLE × ARO, compare risk reduced with control cost, show ranges.',
    '<b>Reporting</b>: one page for boards, headline first, trends, top risks, decisions needed.'],
    'Purple 2.3: careers, certifications and revision.')}
{files('Two tasks: a RAG status function and an ALE calculator.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a vanity metric?', ['A metric about mirrors', 'A big impressive number that does not lead to action', 'A cost metric', 'A board metric'], 1, 'Looks good, changes nothing.', 'Attacks blocked is the classic one.')
K.quiz('e', 'What should every metric have?', ['A logo', 'A target, an owner and a trend', 'A long name', 'Ten decimal places'], 1, 'Target and owner.', 'Trends show direction.')
K.quiz('e', 'What does MTTD stand for?', ['Mean time to detect', 'Most typical threat data', 'Monthly total of detections', 'Maximum time to deploy'], 0, 'Detect.', 'MTTR is time to respond or recover.')
K.quiz('e', 'How should a board report end?', ['With a joke', 'With the decisions you need from them', 'With raw logs', 'With every metric'], 1, 'Asks.', 'Make action easy.')
K.quiz('m', 'Which is an outcome or coverage metric?', ['Tickets closed', 'Share of admins with phishing resistant MFA', 'Emails sent', 'Firewall blocks'], 1, 'Coverage.', 'Points to exact gaps.')
K.quiz('m', 'What is ALE?', ['A drink', 'SLE × ARO, the expected loss per year', 'A firewall', 'A log format'], 1, 'Annualised loss.', 'Compare with control cost.')
K.quiz('m', 'What is ARO?', ['A protocol', 'How often an incident is expected per year', 'A cost', 'An alert'], 1, 'Rate.', '0.2 means once in five years.')
K.quiz('m', 'Why pair KEV on time with scan coverage?', ['For colour', 'So nobody can improve the metric by scanning less', 'Law requires it', 'To double the work'], 1, 'Anti gaming.', 'Hidden assets cannot hide gaps.')
K.quiz('m', 'How many metrics should most teams report?', ['One', 'About five to ten', 'Hundreds', 'None'], 1, 'Few.', 'Each one matters.')
K.quiz('h', 'What did the US SEC require from 2023?', ['Daily scans', 'Annual disclosure of cyber risk management and board oversight', 'No cloud', 'Bug bounties'], 1, 'Item 106.', 'Plus incident disclosure within four business days of materiality.')
K.quiz('h', 'What average breach cost did IBM report for 2024?', ['48,800 dollars', '4.88 million dollars', '488 million dollars', '48.8 billion dollars'], 1, '4.88 million.', '258 days to identify and contain on average.')
K.quiz('h', 'Which NIST publication is the measurement guide finalised in December 2024?', ['SP 800-61', 'SP 800-55', 'SP 800-82', 'SP 800-63'], 1, '800-55.', 'Two volumes.')
K.quiz('x', 'A metric suddenly improves after a process change. What should you check first?', ['Nothing', 'Whether it was gamed or its data source changed', 'The font', 'The colour'], 1, 'Data honesty.', 'Then celebrate.')
K.quiz('x', 'Why show ranges for ALE?', ['They look nicer', 'The inputs are estimates, so ranges show uncertainty honestly', 'Boards require them by law', 'To confuse readers'], 1, 'Honesty.', 'FAIR uses ranges and simulations.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '120 of 140 admins use phishing resistant MFA. What percent, rounded to a whole number?', '86', '120 / 140 &times; 100.', ['120 / 140 &asymp; 0.857.', 'Round.', eq('86%')], check=86)
K.calc('e', 'SLE 400,000 and ARO 0.2. What is the ALE?', '80000', '400,000 &times; 0.2.', ['Multiply.', '= 80,000.', eq('80,000 a year')], check=80000)
K.calc('e', 'Target 95% and current 91%. How many points short?', '4', '95 &minus; 91.', ['Subtract.', '= 4.', eq('4 points')], check=4)
K.calc('m', 'Detection times of 0.4, 5, 30 and 0.2 hours. What is the MTTD, to one decimal?', '8.9', '35.6 / 4.', ['Sum 35.6.', '/ 4.', eq('8.9 hours')], check=8.9)
K.calc('m', 'ALE falls from 80,000 to 20,000 and the control costs 30,000 a year. What is the net benefit?', '30000', '(80,000 &minus; 20,000) &minus; 30,000.', ['Reduction 60,000.', 'Minus cost.', eq('30,000 a year')], check=30000)
K.calc('m', 'Coverage rose from 62 to 86 over 4 months. Average gain per month?', '6', '24 / 4.', ['Gain 24.', '/ 4.', eq('6 points a month')], check=6)
K.calc('h', 'At 6 points a month from 86%, how many months to reach 100%, rounded up?', '3', '14 / 6.', ['Need 14 points.', '14 / 6 &asymp; 2.3, round up.', eq('3 months')], check=3)
K.calc('h', 'IBM 2024: 258 days to identify and contain. About how many weeks, rounded?', '37', '258 / 7.', ['258 / 7 &asymp; 36.9.', 'Round.', eq('about 37 weeks')], check=37)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('ragstatus', 'e', 'A RAG status function',
         '<p>Write <code>rag(value, target, higher_is_better)</code>. Compute the gap (target minus value when higher is better, otherwise value minus target). Return <code>"GREEN"</code> if the gap is 0 or less, <code>"AMBER"</code> if it is at most 10% of the target, otherwise <code>"RED"</code>.</p>',
         '''
def rag(value, target, higher_is_better):
    # your code here
    pass
''', [('rag(100, 95, True)', 'GREEN'), ('rag(91, 95, True)', 'AMBER'), ('rag(80, 95, True)', 'RED'), ('rag(6, 4, False)', 'RED'), ('rag(4, 4, False)', 'GREEN')],
         '''
def rag(value, target, higher_is_better):
    gap = (target - value) if higher_is_better else (value - target)
    if gap <= 0: return "GREEN"
    if gap <= 0.1 * target: return "AMBER"
    return "RED"
''', 'Work out the gap first, then compare.', '<p>Simple, consistent colours make scorecards readable at a glance.</p>')
K.assign('alecalc', 'm', 'An ALE calculator',
         '<p>Write <code>worth_it(sle, aro_before, aro_after, cost)</code> that returns the yearly net benefit, which is the ALE reduction minus the control cost, rounded to a whole number.</p>',
         '''
def worth_it(sle, aro_before, aro_after, cost):
    # your code here
    pass
''', [('worth_it(400000, 0.2, 0.05, 30000)', 30000), ('worth_it(100000, 0.1, 0.1, 5000)', -5000), ('worth_it(50000, 1, 0.5, 10000)', 15000)],
         '''
def worth_it(sle, aro_before, aro_after, cost):
    return round(sle * aro_before - sle * aro_after - cost)
''', 'ALE before minus ALE after, then minus cost.', '<p>A positive number means the control pays for itself on these estimates.</p>')

K.must('Why', 'Leaders decide with your numbers. SEC 2023 disclosure, NIST SP 800-55 (December 2024), IBM 2024: 4.88 million dollars, 258 days.')
K.must('Good metrics', 'Tied to a goal, measurable, actionable, hard to game. Vanity, activity, coverage, speed, outcome.')
K.must('Core set', 'MFA and EDR coverage, KEV on time, MTTD and MTTR, report rate. Each with target, owner, trend.')
K.must('Money', 'ALE = SLE × ARO. Fund controls whose ALE reduction beats their cost. Use ranges.')
K.must('Reporting', 'One page for boards: headline, top risks, few measures with targets and trends, decisions needed.')

T = K.topic(
    slug='eh-metrics', topic='eh-metrics', step=(2, 'Programmes and people', 'eh-p2', 'Running disclosure and bug bounty programmes, measuring security, and building a career in defence.', 'Purple teaming and programmes'),
    title='Security metrics and reporting: good measures, risk in money and board reports', short='Metrics and reporting', badge='2.2', minutes=70,
    lead='How defenders measure and report security: what makes a good metric, a core set with targets and owners, MTTD and MTTR, risk in money with ALE, and one page reports that end with decisions.',
    desc='security metrics, KPIs, vanity metrics, outcome metrics, coverage, MTTD, MTTR, RAG status, ALE, SLE, ARO, FAIR, board report, NIST SP 800-55, SEC Item 106, CIS Controls, CSF 2.0, IBM Cost of a Data Breach',
    summary='Why metrics matter, the four tests, a core set, risk in money, reporting to audiences, a first scorecard and team roles.',
    keywords=['metrics', 'KPIs', 'MTTD', 'ALE', 'board report', 'vanity metrics'],
    recap='<p>Pick few outcome metrics with targets and owners, avoid vanity numbers, show trends, estimate risk in money with ranges, and end every report with decisions.</p>',
    added='2026-12-02')
