# Purple 1.2: vulnerability management. Checked against FIRST's CVSS v4.0 specification (released 1 November 2023,
# Base, Threat, Environmental and Supplemental metric groups, the CVSS-B, CVSS-BT, CVSS-BE and CVSS-BTE names, and the
# qualitative ratings low 0.1 to 3.9, medium 4.0 to 6.9, high 7.0 to 8.9 and critical 9.0 to 10.0), FIRST's EPSS
# (probability of exploitation activity in the next 30 days, version 4 from March 2025), CISA Binding Operational
# Directive 22-01 and the Known Exploited Vulnerabilities catalogue (November 2021), CISA's Stakeholder-Specific
# Vulnerability Categorization (SSVC: Track, Track*, Attend, Act), NIST's 2024 slowdown in NVD enrichment, the April 2025
# near lapse and extension of the CVE programme contract, the US GAO and FTC findings on Equifax (Apache Struts
# CVE-2017-5638 left unpatched for months in 2017, about 147 million people affected), and the 2023 MOVEit Transfer
# mass exploitation (CVE-2023-34362).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-vuln')
K = Kit()

K.code('rating', r'''
# Turn a CVSS score into its qualitative rating (CVSS v3.1 and v4.0 use the same bands)
def rating(score):
    if score == 0: return "none"
    if score < 4.0: return "low"
    if score < 7.0: return "medium"
    if score < 9.0: return "high"
    return "critical"
for s in [0.0, 3.1, 4.0, 6.5, 7.5, 8.8, 9.8]:
    print(f"{s:4}  {rating(s)}")
''')

K.code('prioritise', r'''
# Risk based priority: known exploited first, then likely to be exploited, weighted by exposure (made up findings)
findings = [("CVE-A", 9.8, 0.02, False, False), ("CVE-B", 9.1, 0.004, False, True), ("CVE-C", 8.8, 0.94, True, True),
            ("CVE-D", 7.5, 0.001, False, False), ("CVE-F", 6.5, 0.71, True, True), ("CVE-H", 4.3, 0.15, False, True)]
for cve, cvss, epss, kev, exposed in findings:
    if kev and exposed:            p = "P1 fix within days"
    elif kev or (epss >= 0.1 and exposed): p = "P2 fix within 2 weeks"
    elif cvss >= 7.0:              p = "P3 fix within 30 days"
    else:                          p = "P4 next normal cycle"
    print(f"{cve}  CVSS {cvss:4}  EPSS {epss:5.1%}  KEV {'yes' if kev else 'no ':3}  exposed {'yes' if exposed else 'no ':3} -> {p}")
''')

K.code('ssvc', r'''
# A simplified SSVC style decision (CISA uses a fuller tree with Track, Track*, Attend and Act)
def decide(exploitation, automatable, impact):
    if exploitation == "active":
        return "Act" if impact == "high" or automatable else "Attend"
    if exploitation == "poc":
        return "Attend" if automatable and impact == "high" else "Track*"
    return "Track"
cases = [("active", True, "high"), ("active", False, "low"), ("poc", True, "high"), ("poc", False, "high"), ("none", True, "high")]
for e, a, i in cases:
    print(f"exploitation={e:6} automatable={str(a):5} impact={i:4} -> {decide(e, a, i)}")
''')

K.code('sla', r'''
# Remediation deadlines and what is overdue (made up open findings, days since found)
SLA = {"P1": 7, "P2": 14, "P3": 30, "P4": 90}
open_items = [("CVE-C web server", "P1", 3), ("CVE-F file transfer", "P1", 9), ("CVE-H wiki", "P2", 10),
              ("CVE-A internal app", "P3", 45), ("CVE-G printer", "P4", 20)]
for name, p, age in open_items:
    left = SLA[p] - age
    print(f"{name:20} {p}  age {age:2} d  ", f"OVERDUE by {-left} d" if left < 0 else f"{left} d left")
''')

K.code('trend', r'''
# A weekly trend: new findings in, fixed findings out (made up numbers)
weeks = [(40, 25), (35, 38), (30, 41), (28, 36), (33, 30)]
open_count = 120
for i, (new, fixed) in enumerate(weeks, 1):
    open_count += new - fixed
    print(f"week {i}: +{new:2} new  -{fixed:2} fixed  open {open_count}")
print("Falling open counts are good, but check the oldest P1 and P2 items every week too.")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why vulnerability management is about priority, not volume', f'''
<h3>The list of the old house</h3>
<p>Somebody has bought an old house, and an expert walks through it with them. At the end there is a list with 214 points. A tile is loose. The paint is peeling off the garden door. The cellar window does not close. In the attic there is an old cable that gets warm. The bell sounds funny.</p>
<p>Nobody can do 214 things in one weekend. So what does one do? Some people begin at the top of the list. Some begin with what looks the worst. And some begin with what is easy, since crossing things off is such fun. After four weeks the garden door is painted, the bell sounds wonderful, and one night the cable in the attic catches fire. It had been number 171.</p>
<p>In a company it is the same, only that the list gets longer every day. Every year several tens of thousands of new weaknesses in programs become known. A search program finds thousands of them in one single network. The art is not to do everything. The art is to know which one is the cable.</p>
{risk('Without a clear priority, teams spend effort on high scores that nobody attacks while a medium score that attackers use every day waits in the queue.')}
{wwh('Vulnerability management is the ongoing cycle of finding weaknesses, deciding which matter most, fixing or reducing them, and checking the fix worked.',
     'Unpatched known vulnerabilities are one of the most common ways in, and attackers often move within days of a public fix.',
     'Keep an asset inventory, scan regularly, prioritise with KEV, EPSS, exposure and asset value as well as CVSS, set deadlines, fix, verify and report trends.')}
<h3>A patch that had been lying there since March</h3>
<p>In March 2017 an update was published for Struts, a building block for websites, together with a warning that it was serious. At Equifax the email with the warning was sent round. One system was forgotten. In the summer the data of about 147 million people was carried out through precisely this one gap.</p>
<p>And in 2023 it hit MOVEit, a program for sending files. A gap became known, and within days it was used against thousands of companies, in many of them before anybody had read the message.</p>
<p>These two stories teach two different things. The first: it is not enough to know about a gap, somebody has to look afterwards at whether it is really closed, everywhere. The second: some gaps cannot wait for the monthly date.</p>
{viz('ehvuln')}
<h3>Eight dots</h3>
<p>In the animation there are eight findings. The further to the right, the worse it would be on paper. The further up, the more probable it is that somebody will use it in the next few weeks. Two of them have a red ring, they are already being used right now.</p>
<p>Begin with the rule, &ldquo;Everything from 7.0 upwards first.&rdquo; Five things are fixed, and it feels thorough. But F is not among them, it only has 6.5, and it has a red ring. That was the cable. Now choose the rule that considers the risk. Fewer dots, and both rings are among them. You have done less and are safer. This is the most pleasant sentence in the entire chapter.</p>
''', kw=['vulnerability management', 'CVE', 'patching', 'Equifax', 'Apache Struts', 'MOVEit', 'priority', 'risk based'])

K.lesson('cycle', 'The vulnerability management cycle', f'''
<h3>Weeding</h3>
<p>Nobody has ever finished weeding. If you work hard on one Saturday, then the bed looks beautiful on Sunday, and three weeks later something is growing there again. That does not mean that you did something wrong. It is a garden. So it is not about one great effort but about a rhythm.</p>
{steps('The cycle', ['Inventory: every device, cloud resource, application and library, with an owner.',
       'Discover: authenticated scans, dependency scans, cloud posture scans, vendor advisories.',
       'Prioritise: KEV, EPSS, exposure, asset value and CVSS together.',
       'Remediate: patch, upgrade or reconfigure, or apply a documented workaround with an end date.',
       'Verify and report: rescan, close the ticket, track age and trends.'])}
<h3>You can only weed the bed that you know</h3>
<p>The first step sounds boring, and it is the one at which most companies fail. Which computers do we have at all? In the garden there is a corner behind the shed where nobody ever goes. If you do not know that it is there, then it does not appear on any list, and it is there that the thistles are standing, two metres tall.</p>
<p>At Equifax it was such a corner. So each device needs a line in the list and beside it the name of a human being. Not &ldquo;IT&rdquo;. A name.</p>
<p>And the last step, looking afterwards, is not mistrust. The person who installed the update believes that it is installed. Perhaps the computer was off. Perhaps it has to be restarted for the update to take effect, and nobody has done that. A second search shows it within an hour.</p>
{run('trend')}
<h3>Forty new ones, twenty-five gone</h3>
<p>Five weeks. In the first one 40 come along and 25 are done, so the pile grows to 135. Then they are faster than the weeds, down to 113. In the fifth week there are 33 new ones and only 30 done, and it grows again a little.</p>
<p>Is that a failure? No, somebody was on holiday. What counts is the direction over months. But read the last sentence of the output. It is possible for the pile to shrink because everybody is doing the easy ones, and at the very bottom there is one that has been lying there for eight months. So always look at two numbers. How many are there, and how old is the oldest important one?</p>
''', kw=['asset inventory', 'scanning', 'authenticated scans', 'SCA', 'remediation', 'mitigation', 'workaround', 'verification', 'reporting', 'trends'])

K.lesson('signals', 'CVSS, EPSS, KEV and SSVC', f'''
<h3>The weather forecast</h3>
<p>A forecast tells you two different things. How strong would the storm be? And how probable is it that it will come here? A hurricane in the Pacific is terrible, and you still do not take in your garden chairs. A normal thunderstorm that is expected in an hour with 90 percent probability makes you go outside.</p>
<p>For weaknesses there are both of these as well, and people constantly confuse them.</p>
{table(['Signal', 'Question it answers', 'Who publishes it'], [
    ['CVSS v4.0', 'How bad could this be?', 'FIRST, with scores from vendors and the NVD'],
    ['EPSS', 'How likely is it to be used in the next 30 days?', 'FIRST, updated daily'],
    ['KEV catalogue', 'Is it being used in real attacks now?', 'CISA'],
    ['SSVC', 'What should we do about it?', 'CISA decision tree, adapted by each team'],
    ['Asset value and exposure', 'How much does this system matter, and can attackers reach it?', 'Your own inventory']])}
<h3>Three numbers, three questions</h3>
<p>CVSS says how strong the storm would be, from 0 to 10. EPSS says how probable it is that somebody will use this gap within the next 30 days, and it is calculated anew each day. And the KEV list says, &ldquo;It is already raining.&rdquo; On it there are only gaps for which there is proof that they are being used in real attacks. It has been kept by the American authority CISA since November 2021.</p>
{run('rating')}
<p>This small program only translates the first number into words. 9.8 is critical, 6.5 is medium. Notice how much is hidden in the word &ldquo;medium&rdquo;. In the animation the dot F was &ldquo;medium&rdquo;. The word says nothing about whether somebody is already standing at the door.</p>
<h3>Why the first number is so popular</h3>
<p>It is easy to get, every tool shows it, and it has a decimal point. In addition an auditor can check it easily. &ldquo;All of those above 7 were closed within 30 days.&rdquo; This is why many companies work according to it, and why many burnt cables had a score of 6.5.</p>
<p>Since the end of 2023 there has been a new version, 4.0, which asks more explicitly for the surroundings: is there a finished tool for it, and how important is this system for you? If you find a letter combination such as CVSS-BTE somewhere, then this is what is meant, the number together with its surroundings.</p>
{run('ssvc')}
<h3>From a number to a verb</h3>
<p>A completely different idea is SSVC. In it there is no number at all. One answers a few questions and gets a verb. Being used actively, can be automated, great effect: Act, so now. Being used actively but with little effect: Attend, someone takes care of it soon. Nobody is using it: Track, keep an eye on it.</p>
<p>This is good for meetings. About whether something is an 8.1 or an 8.4 one can argue for an hour. About &ldquo;act&rdquo; nobody argues.</p>
''', kw=['CVSS v4.0', 'CVSS-BTE', 'Base', 'Threat', 'Environmental', 'qualitative rating', 'EPSS', 'KEV', 'BOD 22-01', 'SSVC', 'Track', 'Attend', 'Act', 'FIRST', 'CISA'])

K.lesson('prioritise', 'Putting it together: a priority policy', f'''
<h3>In the emergency room</h3>
<p>In a hospital&rsquo;s emergency room people are not treated in the order in which they came. A nurse looks at everybody for a minute. The one with the broken finger is in pain and has been waiting for two hours. Then somebody comes in who is quite calm and says that their left arm feels strange. This one is taken in first, and nobody complains, because the rule is written on the wall.</p>
{run('prioritise')}
<h3>Six patients</h3>
<p>Take <code>CVE-A</code>. 9.8 out of 10, the highest value of all! And nevertheless P3, 30 days. Hardly anybody is using it, and the system cannot be reached from outside. This is the broken finger. It really is broken, and it will be treated, but not now.</p>
<p><code>CVE-F</code> has only 6.5. But it is on the list of those being used, and the system is on the internet. P1, within days. This is the one with the strange arm.</p>
<p>And <code>CVE-H</code> with 4.3, which nobody would look at twice, comes before the 9.8. It is exposed, and with 15 percent it is not at all improbable that somebody will use it in the next few weeks.</p>
<p>If you show this list to somebody who has only ever worked by the first number, then they will not believe you. Explain it with the emergency room.</p>
{run('sla')}
<h3>Clocks that run</h3>
<p>Each of them now gets a period of time, and the clock starts to run. <code>CVE-C</code>, 3 days old, 4 left. <code>CVE-F</code>, OVERDUE by 2 days. <code>CVE-A</code>, 45 days old, overdue by 15.</p>
<p>Which of the two overdue ones do you talk about first in the meeting? The one with two days. Two days with a P1 are worse than 15 with a P3. Whoever only sorts by the number of days would have got it wrong again.</p>
<p>What happens with an overdue one should be laid down beforehand. The usual rule is that it goes to the manager of the responsible person by itself. Not as a punishment. In most cases the reason is one that this person cannot solve alone. &ldquo;I am not allowed to restart the server, sales is against it.&rdquo; Then two managers have to talk to each other, and not two technicians.</p>
{note('Public data sources can lag. In 2024 NIST slowed its enrichment of new NVD entries, and in April 2025 the CVE programme’s contract nearly lapsed before being extended. Use more than one source, including vendor advisories and the KEV catalogue.', 'warn')}
<h3>The exception with a date</h3>
<p>Sometimes something really cannot be fixed at the moment. That is all right, if three things are written down. Why not. What we are doing instead. And until when. The third one is always forgotten. An exception without a date is not an exception. It is a decision to leave it open for ever that nobody took.</p>
''', kw=['priority policy', 'SLA', 'deadlines', 'overdue', 'exceptions', 'risk acceptance', 'NVD backlog', 'CVE programme', 'vendor advisories'])

K.lesson('patching', 'Patching well: speed with safety', f'''
<h3>Changing tyres</h3>
<p>If you have to change four tyres, then you do not jack up the whole car and take off all four wheels at once. You take one, then the next. If there is something wrong with the new kind, then you notice it with the first.</p>
<p>With updates people do the same thing in rings. First the IT department itself, 20 computers, they can stand it. The next day a mixed group of volunteers from all departments. Then everybody. Most faulty updates are noticed in the second ring, because somebody from accounts uses a printer that nobody in IT knew about.</p>
<p>You know the story from July 2024, when a faulty file by a security company brought millions of computers to a standstill. Speed and caution are not opposites. If you update in rings every week, then you are quick and careful at the same time. Whoever only updates twice a year is neither the one nor the other, for then every time is an adventure.</p>
{versus('Two ways to reduce a vulnerability', ['', 'Remediation', 'Mitigation'], [
    ['What it is', 'Removing the flaw: patch, upgrade, fix the code', 'Lowering the risk while the flaw remains'],
    ['Examples', 'Install the vendor update', 'Block the port, disable the feature, add a WAF rule'],
    ['How long', 'Permanent', 'Temporary, with an end date'],
    ['When', 'Always the goal', 'When a fix is not yet possible']], 'Mitigate today, remediate as soon as you can.')}
<h3>The bucket under the leak</h3>
<p>Mitigation is the bucket. The roof is leaking, the roofer is coming on Thursday, so tonight there is a bucket underneath. That is sensible. Closing a port, switching off a function, putting a rule in front of the web application, these are buckets.</p>
<p>The trouble with buckets is that they work. On Thursday it is not raining, the roofer cancels, and nobody notices. Two years later the bucket is still standing there, somebody trips over it and puts it to one side. So each bucket gets a slip with a date and a name.</p>
<p>And there are roofs that nobody repairs any more, because the manufacturer no longer exists. You know this from the chapter on devices. For these the bucket is a permanent solution, and then it should rather be a good gutter: a network of their own, somebody who is watching, and a plan for when they will be replaced.</p>
''', kw=['patching', 'rings', 'pilot group', 'rollback', 'automation', 'mitigation', 'remediation', 'compensating controls', 'legacy systems'])

K.lesson('setup', 'Setting it up: a small vulnerability programme', f'''
<h3>A small expert for your own house</h3>
{setup('Tools you can try in a lab', [
    ['Inventory', 'Start with a sheet or the free asset view of your scanner, with an owner per system.'],
    ['Network scanning', 'Run Greenbone OpenVAS Community Edition in a lab VM against your own lab machines only.'],
    ['Dependencies', 'Run <code>pip-audit</code>, <code>npm audit</code> or OSV-Scanner on your own projects.'],
    ['Containers', 'Scan your images with Trivy or Grype.'],
    ['Signals', 'Download the KEV catalogue as CSV from CISA and EPSS scores from FIRST, both free.'],
    ['Tracking', 'Put findings in tickets with priority, owner and due date.']])}
<p>Only let search programs loose on your own machines. Even the harmless question, &ldquo;Which doors are open with you?&rdquo; can be forbidden with somebody else, and with old devices it can cause something to stop.</p>
{lab('Scan two of your own lab machines or projects, add EPSS and KEV data to each finding, apply the priority policy from this chapter, and write a one page report with the top five fixes.')}
<h3>The shock and the relief</h3>
<p>With the first search you will find perhaps 180 points in two ordinary computers. Then you add the two free lists, EPSS and KEV. Of the 180, two remain that really are urgent. In this minute one understands the chapter. The list has not become shorter. But you know what you are doing this evening, and that you may go to bed afterwards.</p>
''', kw=['setup', 'OpenVAS', 'Greenbone', 'pip-audit', 'npm audit', 'OSV-Scanner', 'Trivy', 'Grype', 'KEV CSV', 'EPSS data', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in vulnerability management', f'''
<h3>&ldquo;But can one get there at all&rdquo;</h3>
{teams('With permission, confirms whether high priority findings are really reachable in your environment, giving evidence that sharpens priority.',
       'Runs scanning, owns the priority policy, tracks deadlines, verifies fixes and watches for exploitation of open items.',
       'Checks that detection exists for vulnerabilities that cannot be patched yet, so mitigations are backed by alerts.')}
<p>Red can do something here that no search program can. The program says, &ldquo;This gap exists on this server.&rdquo; Red looks at whether one can actually get to it. In one case there were 60 findings on a server that according to the list could be reached from the internet. It turned out that in front of it there was a gateway that only let one address through. The 60 went down to P3.</p>
<p>On the same day they found it the other way round. A small test server with a P4, unimportant, internal. Except that somebody had set up a forwarding to it two years ago for a demonstration. It was P1 within ten minutes. Three hours of looking had turned the order upside down.</p>
<p>And Purple asks about each bucket, &ldquo;If somebody tries it there, will we notice?&rdquo; A gap that one cannot close at the moment should at least have a bell hanging on it.</p>
{detect('Signs the programme needs attention', [
    ['KEV item open past its deadline', 'Ticket ageing report', 'Escalate to the owner’s manager'],
    ['Assets found that are not in inventory', 'Scanner discovery', 'Add owners, include in scans'],
    ['Same CVE reopens after patching', 'Rescans', 'Check image builds and golden images'],
    ['Exploit attempts against an open finding', 'WAF, IDS or EDR alerts', 'Move to P1, mitigate at once'],
    ['Exceptions without end dates', 'Exception register', 'Add dates and review monthly']])}
''', kw=['red team', 'blue team', 'purple team', 'escalation', 'exception register'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Turn on automatic updates, restart when asked, update apps.</p>',
    '<p>The cycle, CVSS ratings, EPSS, KEV, lab scanning, dependency audits.</p>',
    '<p>Priority policy, SLAs, exceptions, patch rings, verification, trend reports.</p>',
    '<p>Risk based programmes at scale, SSVC, asset value models, OT and cloud, board metrics.</p>')}
{grow('Explain why KEV items jump the queue.', 'Run a prioritised scan and fix cycle.', 'Lead a vulnerability programme.')}
<h3>Counting what counts</h3>
<p>A company has 4,000 open findings, and its team manages 100 a week. If they work according to the severity alone, then 1,400 of these are &ldquo;high&rdquo; or &ldquo;critical&rdquo;, that is 14 weeks. If five of those that are really being used are distributed among them by chance, then on average each of them waits for seven weeks.</p>
<p>If they first take those from the KEV list and those with a high EPSS that are exposed, then it is perhaps 60.</p>
{f"By severity: {1400/100:.0f} weeks until all are done, about {1400/100/2:.0f} weeks on average for each dangerous one. By risk: {60/100*5:.0f} working days for all of them"}
<p>The same people, the same hours, the same list. Nobody has worked faster. Only the order was a different one, and the dangerous ones are gone after three days instead of after seven weeks. In hardly any other place in this whole subject can one achieve so much by sorting.</p>
<h3>A second example: the bus workshop in Valparaíso</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Valparaíso in Chile lies on 40 hills, and some of the streets are so steep that new visitors close their eyes in the bus. Ximena Rojas runs the workshop for 38 buses. Every evening the drivers hand in a sheet with what they noticed. On some evenings there are 50 points on them.</p>
<p>When she took over, the sheets were lying in a pile, and the mechanics took them from the top. The bus with the squeaking door had the best door in the city. &ldquo;They were hard-working,&rdquo; says Ximena. &ldquo;They had never had so many crossed-off sheets as in the week in which bus 17 only just managed to stop above the harbour.&rdquo;</p>
<p>The sheet from bus 17 had been in the pile for nine days. On it there stood, &ldquo;Brakes a bit soft.&rdquo; It did not say &ldquo;bad&rdquo;. The driver was a modest man.</p>
<p>Since then there have been three trays instead of one pile. On the red one it says, &ldquo;Does not leave the yard tomorrow.&rdquo; On the yellow one, &ldquo;This week.&rdquo; On the white one, &ldquo;At the next inspection.&rdquo; The strange thing about it is how she sorts. She does not first ask how bad the damage is. She asks, &ldquo;Which line?&rdquo; Soft brakes on the flat line by the sea are yellow. The same brakes on line 612, which goes up to the highest hills, are red. &ldquo;The brake is the same one. The hill is different.&rdquo;</p>
<p>And there is a list that hangs beside the telephone, from the other workshops in the country. If somebody has had real trouble with a part, then they call round. If this part is mentioned on a sheet, then it is red, even if the driver only wrote &ldquo;makes a noise&rdquo;.</p>
<p>When a spare part does not arrive, the bus is given a sticker with a date, and until then it only drives on the flat. In her drawer she still has an old sticker that says, &ldquo;Temporarily&rdquo;, without a date. It was on a bus that had been driving &ldquo;temporarily&rdquo; for four years.</p>
<p>At the end of the month Ximena counts two things. How many sheets are left. And how old the oldest red one is. The first number is 60, sometimes 70, and it does not bother her. &ldquo;It is a workshop, not a museum.&rdquo; The second one is on a blackboard that everybody passes on the way to the coffee machine. It says 1. Once it said 3, and that evening nobody went home before it said 0.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We patch everything that is critical, so we are up to date.&rdquo; Critical by whose measure? By a number that was given to it by somebody who does not know your house. This number does not know which of your servers is on the internet, which one has the salaries on it, and what is being used out there this week. Combine all three, and sometimes a 6.5 becomes the most important thing in the whole company.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Write down everything at home that ought to be repaired. Without thinking, simply all of it, down to the squeaking hinge. Probably there will be 15 to 20 points. Then ask three questions about each one. How bad would it be? How probable is it in the next month? And is it on line 612, so does it matter particularly there?</p>
<p>Sort by it. You will notice that the first point is something quite inconspicuous. A cable, a gas hose, a smoke detector without a battery. Do this one today. The rest may stay on the list. It is a house, not a museum.</p>
{recap([
    '<b>Why</b>: too many findings to fix at once, so priority matters. Equifax 2017, MOVEit 2023.',
    '<b>Cycle</b>: inventory, discover, prioritise, remediate or mitigate, verify and report.',
    '<b>Signals</b>: CVSS v4.0 for severity, EPSS for likelihood, KEV for active use, SSVC for decisions, plus exposure and asset value.',
    '<b>Policy</b>: KEV on exposed systems within days, deadlines per priority, written exceptions with end dates.',
    '<b>Patching</b>: rings, rollback, automation, mitigation when a fix is not yet possible.'],
    'Purple 2.1: disclosure and bug bounty programmes.')}
{files('Two tasks: a CVSS rating function and a priority sorter.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a CVE?', ['A virus', 'A public identifier for a known vulnerability', 'A firewall', 'A password'], 1, 'Identifier.', 'For example CVE-2017-5638.')
K.quiz('e', 'What rating is a CVSS score of 9.8?', ['Low', 'Medium', 'High', 'Critical'], 3, 'Critical.', '9.0 to 10.0.')
K.quiz('e', 'Why keep an asset inventory?', ['For fun', 'You cannot fix what you do not know you have', 'It is required by browsers', 'To save power'], 1, 'Know first.', 'Every system needs an owner.')
K.quiz('e', 'What lesson does Equifax 2017 teach?', ['Never use Java', 'Apply available fixes for serious, exploited flaws quickly', 'Avoid the cloud', 'Use longer passwords'], 1, 'Patch fast.', 'The fix existed for months.')
K.quiz('m', 'What does EPSS estimate?', ['Cost of a fix', 'The chance a vulnerability is exploited in the next 30 days', 'Number of users', 'CVSS score'], 1, 'Likelihood.', 'Published by FIRST.')
K.quiz('m', 'What is the CISA KEV catalogue?', ['A malware list', 'Vulnerabilities with evidence of real exploitation', 'A list of vendors', 'A scanner'], 1, 'Known exploited.', 'Since November 2021.')
K.quiz('m', 'A CVSS 6.5 flaw is on the KEV list and internet facing. A CVSS 9.8 flaw is internal with EPSS 2%. Which first?', ['The 9.8', 'The 6.5 KEV item', 'Neither', 'Both equally'], 1, 'Active use wins.', 'Severity is not likelihood.')
K.quiz('m', 'What is a mitigation?', ['A permanent fix', 'A temporary step that lowers risk while the flaw remains', 'A new CVE', 'A rating'], 1, 'Reduce risk.', 'Give it an end date.')
K.quiz('m', 'What are patch rings?', ['Jewellery', 'Rolling updates out in stages, small groups first', 'Network loops', 'Encryption'], 1, 'Staged rollout.', 'Catches bad updates early.')
K.quiz('h', 'What does CVSS-BTE mean in version 4.0?', ['A vendor name', 'A score using Base, Threat and Environmental metrics', 'A bug type', 'A test'], 1, 'Metric groups.', 'Adds your own context to the base score.')
K.quiz('h', 'What are the four SSVC actions?', ['Low, medium, high, critical', 'Track, Track*, Attend, Act', 'Red, amber, green, blue', 'Scan, fix, test, close'], 1, 'Decisions.', 'From CISA.')
K.quiz('h', 'Why use more than one data source for vulnerabilities?', ['To spend more', 'Sources can lag, as the NVD did in 2024', 'Law requires five', 'For colour'], 1, 'Resilience.', 'Add vendor advisories and KEV.')
K.quiz('x', 'When was CVSS v4.0 released?', ['2015', 'November 2023', 'January 2025', '2010'], 1, 'November 2023.', 'By FIRST.')
K.quiz('x', 'What should every exception to a patch deadline include?', ['Nothing', 'A reason, a mitigation and an end date', 'Only a signature', 'A new CVE number'], 1, 'Documented risk.', 'Reviewed regularly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An open count starts at 120. Next week 40 are found and 25 fixed. What is the new count?', '135', '120 + 40 &minus; 25.', ['Add new.', 'Subtract fixed.', eq('135')], check=135)
K.calc('e', 'Of 8 findings, 2 are on the KEV list. What percent is that?', '25', '2 / 8 &times; 100.', ['2 / 8 = 0.25.', '&times; 100.', eq('25%')], check=25)
K.calc('e', 'A P1 has a 7 day deadline and is 9 days old. How many days overdue?', '2', '9 &minus; 7.', ['Age 9.', 'Deadline 7.', eq('2 days')], check=2)
K.calc('m', 'EPSS 0.71 means what percent chance of exploitation in 30 days?', '71', '0.71 &times; 100.', ['Probability to percent.', 'Multiply.', eq('71%')], check=71)
K.calc('m', 'The CVSS rule picks 5 items and the risk rule picks 3. How many fewer first fixes?', '2', '5 &minus; 3.', ['CVSS rule 5.', 'Risk rule 3.', eq('2 fewer')], check=2)
K.calc('m', 'A fix took 12, 20, 5 and 3 days on four findings. What is the mean time to remediate?', '10', '(12 + 20 + 5 + 3) / 4.', ['Sum 40.', '/ 4.', eq('10 days')], check=10)
K.calc('h', 'Equifax: the fix came out in early March 2017 and the breach started in mid May. About how many weeks is that, rounded?', '10', 'About 70 days / 7.', ['Early March to mid May &asymp; 70 days.', '/ 7.', eq('about 10 weeks')], check=10)
K.calc('h', 'With EPSS, if 1,000 vulnerabilities each have a 2% chance, how many would you expect to be exploited in 30 days?', '20', '1,000 &times; 0.02.', ['Expected value.', 'Multiply.', eq('about 20')], check=20)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('cvssrating', 'e', 'A CVSS rating function',
         '<p>Write <code>rating(score)</code> that returns <code>"none"</code> for 0, <code>"low"</code> below 4.0, <code>"medium"</code> below 7.0, <code>"high"</code> below 9.0, otherwise <code>"critical"</code>.</p>',
         '''
def rating(score):
    # your code here
    pass
''', [('rating(0)', 'none'), ('rating(3.9)', 'low'), ('rating(4.0)', 'medium'), ('rating(8.9)', 'high'), ('rating(9.0)', 'critical')],
         '''
def rating(score):
    if score == 0: return "none"
    if score < 4.0: return "low"
    if score < 7.0: return "medium"
    if score < 9.0: return "high"
    return "critical"
''', 'Check from the lowest band up, returning as soon as one fits.', '<p>The band boundaries are a favourite exam question.</p>')
K.assign('prisort', 'm', 'A priority sorter',
         '<p>Write <code>priority(kev, epss, exposed, cvss)</code> returning <code>"P1"</code> if kev and exposed, <code>"P2"</code> if kev, or epss at least 0.1 and exposed, <code>"P3"</code> if cvss at least 7.0, otherwise <code>"P4"</code>.</p>',
         '''
def priority(kev, epss, exposed, cvss):
    # your code here
    pass
''', [('priority(True, 0.9, True, 8.8)', 'P1'), ('priority(True, 0.9, False, 8.8)', 'P2'), ('priority(False, 0.15, True, 4.3)', 'P2'), ('priority(False, 0.02, False, 9.8)', 'P3'), ('priority(False, 0.002, False, 5.3)', 'P4')],
         '''
def priority(kev, epss, exposed, cvss):
    if kev and exposed: return "P1"
    if kev or (epss >= 0.1 and exposed): return "P2"
    if cvss >= 7.0: return "P3"
    return "P4"
''', 'Order the checks from most urgent to least.', '<p>This small function captures a whole risk based policy.</p>')

K.must('Why', 'Too many findings to fix at once, so priority matters. Equifax 2017 Struts, MOVEit 2023.')
K.must('Cycle', 'Inventory, discover, prioritise, remediate or mitigate, verify and report.')
K.must('Signals', 'CVSS v4.0 bands (low under 4, medium under 7, high under 9, critical), EPSS 30 day likelihood, KEV active use, SSVC actions.')
K.must('Policy', 'KEV and exposed first, deadlines per priority, written exceptions with mitigations and end dates.')
K.must('Patching', 'Rings, rollback, automation, mitigation when no fix yet, rescans to verify, more than one data source.')

T = K.topic(
    slug='eh-vuln', topic='eh-vuln', step=(1, 'Testing and fixing', 'eh-p1', 'Running purple team exercises and managing vulnerabilities from finding to fix.', 'Purple teaming and programmes'),
    title='Vulnerability management: CVSS 4.0, EPSS, KEV and fixing what matters first', short='Vulnerability management', badge='1.2', minutes=80,
    lead='How defenders decide what to fix first: the vulnerability cycle, CVSS v4.0, EPSS, the KEV catalogue and SSVC, a priority policy with deadlines, and safe, fast patching.',
    desc='vulnerability management, CVE, CVSS v4.0, EPSS, KEV, BOD 22-01, SSVC, risk based prioritisation, SLA, patching, patch rings, mitigation, OpenVAS, OSV-Scanner, Equifax, MOVEit, NVD',
    summary='Why priority matters, the cycle, CVSS, EPSS, KEV and SSVC, a priority policy, patching well, a lab programme and team roles.',
    keywords=['vulnerability management', 'CVSS', 'EPSS', 'KEV', 'SSVC', 'patching'],
    recap='<p>Know your assets, scan often, put known exploited and likely bugs on exposed systems first, set deadlines, mitigate when you cannot patch, and verify every fix.</p>',
    added='2026-12-02')
