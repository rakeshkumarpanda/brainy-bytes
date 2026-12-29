# Purple 2.3: careers, certifications and revision. Checked against the NICE Workforce Framework for Cybersecurity
# (NIST SP 800-181 Revision 1 and its work roles), the ISC2 2024 Cybersecurity Workforce Study (an estimated global gap
# of about 4.8 million people), CompTIA Security+ (exam SY0-701 from November 2023) and CySA+ (CS0-003), ISC2 Certified
# in Cybersecurity (CC, entry level) and CISSP (five years of paid experience in two or more domains, or Associate of
# ISC2 until then), GIAC GCIH, Security Blue Team's BTL1 practical exam, and Microsoft SC-200 (Security Operations
# Analyst). Practice platforms named are legal, defence focused labs: TryHackMe SOC paths, LetsDefend, Blue Team Labs
# Online, CyberDefenders and Splunk's Boss of the SOC datasets. Spaced repetition intervals follow common practice.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-careers')
K = Kit()

K.code('subject', r'''
# The whole Ethical Hacking (Defence) subject at a glance: chapters per section
sections = [("1 Foundations", 4), ("2 Web defence", 10), ("3 Network defence", 4), ("4 Identity and endpoint", 6),
            ("5 Security operations", 7), ("6 Cloud, devices and crypto", 5), ("7 Purple teaming and programmes", 5)]
total = 0
for name, n in sections:
    total += n
    print(f"{name:34} {'#' * n} {n}")
print("total chapters:", total)
''')

K.code('roles', r'''
# Match your strongest skills to defensive roles (made up skill scores from 0 to 5)
me = {"networking": 4, "logs": 3, "coding": 2, "cloud": 1, "writing": 4, "forensics": 1}
ROLES = {"SOC analyst": ["logs", "networking", "writing"], "Cloud security engineer": ["cloud", "coding", "networking"],
         "Application security": ["coding", "writing"], "Incident responder": ["forensics", "logs", "writing"]}
for role, needs in ROLES.items():
    score = sum(me[s] for s in needs) / len(needs)
    weakest = min(needs, key=lambda s: me[s])
    print(f"{role:24} fit {score:.1f}/5   grow next: {weakest}")
''')

K.code('plan', r'''
# Split study hours across a 12 week plan (made up weights)
HOURS_PER_WEEK = 8
topics = [("networking and Linux", 3), ("Windows and Active Directory", 2), ("logs, SIEM and detection", 3),
          ("incident response", 2), ("cloud basics", 1), ("certificate practice exams", 1)]
total_weight = sum(w for _, w in topics)
weeks = 12
for name, w in topics:
    hours = HOURS_PER_WEEK * weeks * w / total_weight
    print(f"{name:32} {hours:5.1f} hours")
print("total:", HOURS_PER_WEEK * weeks, "hours")
''')

K.code('spaced', r'''
# Spaced repetition: review each chapter after 1, 3, 7, 14 and 30 days (dates from a start day)
from datetime import date, timedelta
start = date(2026, 12, 2)
for gap in [1, 3, 7, 14, 30]:
    print(f"review after {gap:2} day{'s' if gap > 1 else ' '} -> {start + timedelta(days=gap)}")
print("Short, spaced reviews beat one long cram before an exam.")
''')

K.code('selfcheck', r'''
# Rate yourself 1 to 5 per section and find where to revise first (made up ratings)
ratings = {"Foundations": 4, "Web defence": 3, "Network defence": 4, "Identity and endpoint": 2,
           "Security operations": 3, "Cloud, devices and crypto": 2, "Purple and programmes": 4}
order = sorted(ratings.items(), key=lambda kv: kv[1])
print("revise first:", ", ".join(k for k, v in order if v <= 2))
print(f"average confidence: {sum(ratings.values()) / len(ratings):.1f} / 5")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why defence is a great career to start in', f'''
<h3>A town at three in the morning</h3>
<p>At three in the morning almost everybody in the town is asleep. But not everybody. In the hospital a nurse is walking along the corridor. In the water works somebody is looking at a screen. On the main road a man is checking the rails of the tram. At the bakery the first light goes on. None of these people will be in the newspaper tomorrow. If they all stayed at home for one night, then they would be.</p>
<p>Defending computers is work of this kind. In films it is a genius in a hooded jacket. In reality it is a great many normal people with different talents who make sure that in the morning the salaries are paid, the operating theatre has electricity, and nobody notices anything.</p>
<p>And there are too few of them. A large study from 2024 put the number that is missing worldwide at about 4.8 million. That does not mean that somebody will give you a job tomorrow. For beginners it can be hard, many advertisements ask for experience for a first job. But it means that there is room for you, if you can show what you are able to do. This is what the last chapter is about.</p>
{risk('Collecting certificates without hands on practice, or practising on systems you do not own, can stall a career or end it before it starts. Always practise legally.')}
{wwh('A defensive security career means protecting organisations as an analyst, engineer, responder or leader, using skills you build step by step.',
     'There is strong demand, many ways in, and steady growth from analyst to expert roles.',
     'Learn the foundations, practise in legal labs, take a first certificate, keep public notes of your work, and grow towards the role that fits your strengths.')}
{viz('ehcareer')}
<h3>No single way</h3>
<p>In the animation you choose where you are starting from. As a student you begin with networks and operating systems, then a first certificate, then practice, then the first job in a SOC. Now switch to IT support. The way is shorter, since you already know what a normal computer looks like, and that is half of the job. And as a developer you come in through a completely different door.</p>
<p>People come from the police, from schools, from accounting, from shift work. A former waiter is very good at keeping an eye on twelve tables at the same time and noticing which one is about to become unpleasant. In a SOC that is a talent.</p>
''', kw=['careers', 'workforce gap', 'ISC2 2024', '4.8 million', 'entry points', 'defensive security jobs'])

K.lesson('roles', 'The main defensive roles', f'''
<h3>Who works in a hospital</h3>
<p>Children say, &ldquo;I want to be a doctor.&rdquo; In a hospital, however, there are also those who analyse blood, those who drive the ambulance, those who look after the devices, those who plan the shifts, and those who make sure that the hygiene rules are kept. All of them are necessary, and they need very different people.</p>
<p>In security everybody says &ldquo;hacker&rdquo;. But there is an entire house here too.</p>
{table(['Role', 'Typical day', 'Chapters in this subject that help most'], [
    ['SOC analyst', 'Triage alerts, investigate, escalate, write tickets', 'Section 5: SIEM, Sigma, hunting, IR, phishing'],
    ['Detection engineer', 'Write and test rules, map ATT&CK coverage', 'Sigma, hunting, purple exercises'],
    ['Incident responder', 'Lead incidents, collect evidence, coordinate', 'Incident response, ransomware readiness'],
    ['Security engineer', 'Run EDR, identity, network and email controls', 'Sections 3 and 4'],
    ['Cloud security engineer', 'IAM, posture, Kubernetes, cloud logging', 'Section 6: cloud and containers'],
    ['Application security', 'Threat models, code review, CI scanning', 'Section 2: web defence'],
    ['GRC analyst', 'Policies, risk registers, audits, metrics', 'Foundations, metrics, vulnerability management']])}
<h3>What a day feels like</h3>
<p>A SOC analyst is in the emergency room. Something new comes in every quarter of an hour, one has to decide quickly and stay friendly. Whoever likes finished cases and hates open ones will be happy there.</p>
<p>A detection engineer is the person in the laboratory. They can spend a whole day on one rule until it is right. An incident responder is on the ambulance. For days nothing, and then everything at once.</p>
<p>Whoever works in application security spends a large part of the day in conversation, for developers have to be convinced and not beaten. And GRC, the one with the policies and audits, is underestimated by nearly everybody. It is where it is decided what money is spent on. Somebody who can write clearly, listen and explain is more valuable there than somebody who knows every command.</p>
{run('roles')}
<h3>What fits you</h3>
<p>The program compares six abilities with four jobs. For the example person the SOC analyst comes out at 3.7 of 5. They are good at networks and at writing. <code>grow next: logs</code>. For the cloud it is 2.3, because so far they hardly know anything about it.</p>
<p>Fill in your own numbers. The lower value is not a verdict, it is a suggestion for the next three months. And notice that writing appears in three of the four jobs. This surprises almost everybody. An alert that you understand and cannot explain is only worth half as much.</p>
''', kw=['NICE Framework', 'NIST SP 800-181', 'work roles', 'SOC analyst', 'detection engineer', 'incident responder', 'security engineer', 'cloud security engineer', 'application security', 'GRC', 'CISO'])

K.lesson('certs', 'Certificates: which ones and when', f'''
<h3>The driving licence</h3>
<p>A driving licence proves that you know the rules and that you once drove round the block with an examiner without hitting anybody. It does not prove that you can drive. Everybody knows this. All the same nobody lets you drive the delivery van without one.</p>
<p>Certificates are the same. They open a door that would otherwise stay closed, for in large companies a program often sorts the applications before a human being sees them. And they give you a list of what you should learn, which is worth a great deal at the beginning. What they do not do is learn for you to look at a strange line in a log and feel that something is not right.</p>
{table(['Stage', 'Examples', 'What it shows'], [
    ['Starting out', 'ISC2 CC, CompTIA Security+', 'You know the core ideas and words'],
    ['SOC and detection', 'CompTIA CySA+, Microsoft SC-200, BTL1', 'You can analyse alerts and logs'],
    ['Incident handling', 'GIAC GCIH', 'You can handle incidents end to end'],
    ['Cloud', 'Provider security certificates such as AWS Security Specialty or Azure AZ-500', 'You can secure one cloud well'],
    ['Senior', 'CISSP, CISM', 'You can run security programmes']])}
<h3>One, not five</h3>
<p>For the beginning you need precisely one from the first line. Then practice. Then perhaps one from the second line, if you want to go into a SOC. Somebody with five certificates and no project gives the impression of somebody who has five driving licences and has never been anywhere.</p>
<p>The one in the last line, CISSP, requires five years of paid work. You will read it in advertisements for beginners all the same. Then usually somebody has written the advertisement who does not know this themselves. Apply anyway, if the rest fits.</p>
{note('Order matters less than practice. One certificate plus a home lab and clear write ups usually beats three certificates with no hands on work.', 'tip')}
<p>Prices and exams change every year, so look at the official page before you pay anything. Many providers have reduced prices for students, and some exams for beginners are free of charge from time to time.</p>
''', kw=['certifications', 'ISC2 CC', 'Security+', 'SY0-701', 'CySA+', 'SC-200', 'BTL1', 'GCIH', 'CISSP', 'CISM', 'AZ-500', 'AWS Security Specialty'])

K.lesson('practice', 'Practising legally and showing your work', f'''
<h3>Learning to cook</h3>
<p>Nobody learns to cook by reading recipes. One learns it with the first burnt pan. But one does not practise in a restaurant with guests either, and not in a stranger&rsquo;s kitchen while they are on holiday.</p>
<p>For defenders there are practice kitchens. Several platforms give you real-looking alerts and logs, and you have to find out what happened. There are freely available data sets of a whole company in which somebody had broken in. And there is your own laboratory from the first section, in which you may burn whatever you like.</p>
<p>The rule from the very first chapter applies right up to the last. Only what belongs to you, or that for which you have permission in writing. An experiment on somebody else&rsquo;s website, even out of pure curiosity, can end a career before it has started. No employer in this field overlooks it.</p>
{steps('A portfolio in three months', ['Month 1: build the home lab and forward logs to a SIEM.',
       'Month 1: write two Sigma rules and test them with harmless events.',
       'Month 2: complete one blue team lab path and write up three cases.',
       'Month 2: run a small purple exercise in your lab and record the four results.',
       'Month 3: publish a one page incident report and a playbook from your lab.'])}
<h3>Show how you think</h3>
<p>Look at how many of the five points in the list end with writing something down. That is intentional. If 200 people apply who all have the same certificate, then somebody clicks on the link to your page. There they find: &ldquo;I saw an alert that a program had started PowerShell. First I thought it was the update service. Then I looked at the parent process, and it was Word. That is where I noticed that I had been looking in the wrong direction for an hour. Here is the rule that I wrote.&rdquo;</p>
<p>This text is perhaps 200 words long. In it there is more than in any certificate. You can write, you admit mistakes, and you follow something through to the end. Leave out names, passwords and everything that belongs to an employer.</p>
''', kw=['practice', 'home lab', 'TryHackMe', 'LetsDefend', 'Blue Team Labs Online', 'CyberDefenders', 'Boss of the SOC', 'portfolio', 'write ups', 'GitHub', 'legal practice'])

K.lesson('plan', 'A study plan and revision method', f'''
<h3>Watering plants</h3>
<p>If somebody forgets their plants for three months and then pours 20 litres over them on one Sunday, then these are no better off. The same amount in small sips twice a week would have made a jungle.</p>
<p>With learning the head works in the same way. One evening of eight hours is worth less than eight evenings of one hour. In between, while you are asleep, something happens that you cannot replace by willpower.</p>
{run('plan')}
<h3>96 hours</h3>
<p>Eight hours a week, twelve weeks, 96 hours. The program distributes them. A quarter for networks and Linux, a quarter for logs and detection, one sixth each for Windows and for incidents, and the rest for the cloud and practice exams.</p>
<p>If it is only four hours a week for you, then it takes twice as long, that is all. Do not write down any plan that you can only keep in a good week. The plan has to survive a bad week, one with a cold and a visit from your in-laws.</p>
{run('spaced')}
<h3>Repeating at the right moment</h3>
<p>Shortly before one forgets something, it is most worthwhile to fetch it back again. After one day, after three, after a week, after two weeks, after a month. In the output there are the dates for a chapter that was read on 2 December. The five repetitions each take ten minutes. Together they are less than one hour, and without them after a month hardly anything would be left of the evening.</p>
<p>How does one repeat? Not by reading it again. Reading feels like knowing. Close the page and explain it to somebody, or to the kitchen wall. The place at which you begin to stammer is the place that you still have to look at.</p>
{run('selfcheck')}
<h3>The weakest place first</h3>
<p>The last program sorts by how sure you feel. Identities and the cloud come first, and the average is 3.1 out of 5. It is human to repeat what one already knows, since that is pleasant. So let a list decide. Begin with the thing for which you would prefer to tidy up the kitchen instead.</p>
''', kw=['study plan', 'hours', 'spaced repetition', 'revision', 'self assessment', 'explain simply', 'quizzes'])

K.lesson('revise', 'Revision map of the whole subject', f'''
<h3>Packing a suitcase</h3>
<p>Before a journey one lays everything on the bed and goes through it once more. Not to buy anything new, but to see what one has and where it is.</p>
{run('subject')}
<p>41 chapters in seven compartments. The largest one is web applications with ten, then the work in the SOC with seven.</p>
{table(['Section', 'The one idea to remember'], [
    ['1 Foundations', 'Only test with written permission, inside an agreed scope. Red attacks, blue defends, purple joins them.'],
    ['2 Web defence', 'The OWASP Top 10:2025: check access on the server, parameterise queries, encode output, protect sessions.'],
    ['3 Network defence', 'Segment, watch traffic with IDS, use WPA3 and 802.1X, protect DNS and email.'],
    ['4 Identity and endpoint', 'MFA and least privilege everywhere, tiered admin, hardened systems, EDR on every device.'],
    ['5 Security operations', 'Collect the right logs, detect with rules and hunting, respond with practised playbooks.'],
    ['6 Cloud, devices and crypto', 'Shared responsibility, least privilege IAM, restricted pods, no secrets in apps, Argon2id and TLS 1.3.'],
    ['7 Purple and programmes', 'Test detections together, fix what attackers use first, welcome reports, measure outcomes.']])}
<h3>The thread through all of it</h3>
<p>If you read the right-hand column from top to bottom, then you notice that the same few thoughts keep coming back. Only what is permitted. Not more rights than are needed. Do not believe anything that somebody only claims about themselves. Divide things up, so that one mistake stays small. Write down what happens, in a place where nobody can delete it. Have a copy that is asleep. And practise the bad day on a good one.</p>
<p>These are seven sentences. The tools in this course will be called something else in ten years. The sentences will still be right. If you do not know a new thing yet, a new cloud, a new kind of device, then go through them one after the other and ask, &ldquo;How is this done here?&rdquo; After ten minutes you will have better questions than most people who have been working with it for a year.</p>
''', kw=['revision map', 'checklist', 'subject summary', 'interview preparation'])

K.lesson('setup', 'Setting it up: your learning toolkit', f'''
<h3>A desk for the journey</h3>
{setup('Tools for the journey', [
    ['Notes', 'A notes app or Markdown files in a private Git repository, one page per chapter.'],
    ['Lab', 'VirtualBox or Hyper-V with the lab VMs from the Home Lab chapter.'],
    ['Practice', 'An account on one defensive practice platform, used a little every week.'],
    ['Calendar', 'Review reminders at 1, 3, 7, 14 and 30 days after each chapter.'],
    ['Community', 'A local security meetup, BSides event or online forum where you can ask questions.'],
    ['Portfolio', 'A simple public page or GitHub profile with your best safe write ups.']])}
<p>Of all these points the calendar has the greatest effect, and it costs nothing. The second greatest is the one about the community. Learning on your own one can get stuck on a comma for three evenings. In a group somebody says, &ldquo;Oh, I had that too.&rdquo;</p>
{lab('Write your own 12 week plan: target role, hours per week, the chapters you will study each week, one lab per fortnight, one certificate target, and the date of your first public write up.')}
<h3>The first line of the plan</h3>
<p>Write the date on which you want to publish your first text at the very top of the plan, not at the bottom. Take one that is a little uncomfortable, in four weeks, for example. Then the rest sorts itself out by itself. A plan that begins with &ldquo;First I will learn everything&rdquo; has no end.</p>
''', kw=['setup', 'notes', 'Git', 'lab', 'practice platform', 'calendar', 'BSides', 'meetups', 'portfolio', 'lab'])

K.lesson('teams', 'Where you fit in Red, Blue and Purple', f'''
<h3>Three colours, one house</h3>
{teams('Testers who work with written permission, such as penetration testers and red team operators, often start in defence or IT and move across later.',
       'Most security jobs are blue: analysts, engineers, responders, cloud and application security, and GRC.',
       'Purple roles, such as detection engineers and threat emulation leads, need both views and are a natural next step for experienced defenders.')}
<p>Many beginners want to go to red, because it sounds more exciting. That is fine, and there is a good way there. It almost always leads through blue. Whoever has seen from the inside for two years how a company really works, with all of its exceptions, old printers and tired people, will later find things as a tester that nobody finds who only knows laboratories.</p>
<p>And those who stay blue often tell the same story. At first they thought that it was the waiting room. Then came the night on which they noticed something at half past two, rang somebody up, and in the morning 900 people went to work and did not know anything about it. After that they did not want to go anywhere else.</p>
{detect('Signs you are growing well', [
    ['You can explain a topic simply', 'Teaching a friend', 'Move on to the next chapter'],
    ['Your lab produces alerts you understand', 'Your SIEM', 'Write it up'],
    ['You fixed something real at work or in a project', 'Your notes', 'Add it to your portfolio'],
    ['You get stuck on the same idea', 'Quiz results', 'Revise and ask in a community'],
    ['You feel overwhelmed', 'Your plan', 'Cut the plan to one topic a week and keep going']])}
''', kw=['red team', 'blue team', 'purple team', 'career growth'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Finish the subject, explain each section, build the home lab.</p>',
    '<p>First certificate, defensive practice platforms, public write ups.</p>',
    '<p>A defensive role, specialist certificates, real incidents and exercises.</p>',
    '<p>Leading teams and programmes, mentoring, speaking and writing for the community.</p>')}
{grow('Explain every section simply.', 'Get a first defensive role.', 'Lead and mentor.')}
<h3>What does an hour a day do</h3>
<p>One hour each evening, five days a week.</p>
{f"After half a year: {26*5} hours. After a year: {52*5} hours. That is as much as {52*5/40:.1f} full working weeks"}
<p>Six and a half weeks of full time work in a year, in addition to everything else, without a course that costs 9,000 dollars. In these 260 hours there is room for this entire subject with all the exercises, one certificate and eight texts on your own page.</p>
<p>The difficult part is not the number of hours. It is evening number 40, when it is raining and nothing works. For this evening there is only one trick: open the notebook and write one sentence. &ldquo;Today I did not understand why the rule does not ring.&rdquo; That counts as an evening. And the next day your head has often carried on working on it by itself.</p>
<h3>A second example: the tram driver from Łódź</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Marek Wiśniewski drove a tram through Łódź for 14 years, line 11, one of the long ones. At the age of 41 his back told him that it was enough now. At the job centre they showed him a list. Between &ldquo;warehouse logistics&rdquo; and &ldquo;office assistant&rdquo; there stood &ldquo;IT security, retraining&rdquo;. He laughed. He had a computer at home on which he watched football.</p>
<p>What he did not know was that he had been practising for 14 years.</p>
<p>A tram driver looks at the same route eleven times a day. After a year they no longer see the houses. They see what is different from yesterday. A car that is standing 20 centimetres too far to the left. A child whose ball is rolling. &ldquo;I do not look for danger,&rdquo; he says. &ldquo;I know what the street looks like when it is boring.&rdquo;</p>
<p>In the first weeks of the course he understood hardly anything. Everybody else was younger and typed faster. He bought a squared exercise book, as he had done as a driver for the faults of his vehicles, and wrote one page every evening. What was supposed to happen, what did happen, what I do not understand. On some days there was only one line in it.</p>
<p>In the third month they were given a practice log with 6,000 lines. The others wrote search queries. Marek scrolled through it. Slowly, for half an hour, like through a street. Then he said, &ldquo;Here somebody is driving who does not know the timetable.&rdquo; In the middle of the night, every seven minutes, very politely, one single connection. He could not yet have said what it was called. It was the right one.</p>
<p>After that he learned the search queries as well. &ldquo;With my eyes I can do 6,000 lines, not six million.&rdquo;</p>
<p>When applying, he had one certificate, the smallest one, and 90 pages of squared paper. He had typed out twelve of them neatly and put them on the internet. The head of the SOC where he works today had read number 7. In it he describes how he had been looking in the wrong server for an entire evening because he had confused two clocks. &ldquo;Eleven others had written that they are very careful,&rdquo; she says. &ldquo;He showed me how he had not been, and what he did afterwards.&rdquo;</p>
<p>He likes the night shift best. At three o&rsquo;clock he makes himself a tea and looks at the lines passing by. Sometimes a young colleague asks him what he is looking for there. &ldquo;Nothing,&rdquo; says Marek. &ldquo;I am looking at what it is like when it is boring.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;I would first have to be able to do everything before I can apply.&rdquo; Nobody in this field can do everything, not even those who look like it at conferences. New things are added faster than a human being can read. What is being looked for are people who can say, &ldquo;I do not know that, but I will know it by tomorrow evening,&rdquo; and who have shown at least once that this is true.</p>
''', kw=['beginner', 'expert', 'mentoring'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a sheet of paper and write down three things that you do well already, from any part of your life. Football referee, sewing, sorting out quarrels between siblings. Next to each write which of the jobs from the table could use it. You will find something for each one.</p>
<p>Then write below it a single line with a date. &ldquo;On this day I will publish my first text, and it will be about...&rdquo; It does not have to be good. It has to exist.</p>
<p>With this the subject comes to an end. You began with a slip of paper on which somebody gives you permission, and you have got as far as a whole town at three in the morning in which people are looking after things so that others can sleep. Perhaps tonight one of the lights is yours.</p>
{recap([
    '<b>Why</b>: big demand (ISC2 2024: about 4.8 million gap) and many ways in.',
    '<b>Roles</b>: SOC analyst, detection engineer, incident responder, security and cloud engineers, AppSec, GRC, leaders. NICE Framework.',
    '<b>Certificates</b>: CC or Security+ to start, CySA+, SC-200 or BTL1 for SOC, GCIH for IR, CISSP later. Practice matters more.',
    '<b>Practice</b>: home lab, legal defensive platforms, public write ups, never test without permission.',
    '<b>Plan</b>: steady hours, spaced repetition at 1, 3, 7, 14 and 30 days, explain ideas simply.'],
    'You have finished the Ethical Hacking (Defence) subject. Well done.')}
{files('Two tasks: a role fit scorer and a review date planner.')}
''', kw=['summary', 'recap', 'finish'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Which role watches alerts and investigates them?', ['GRC analyst', 'SOC analyst', 'Developer', 'Sales'], 1, 'SOC.', 'A common first security job.')
K.quiz('e', 'Where is it legal to practise defensive skills?', ['Any website', 'Your own lab and platforms made for practice', 'Your school’s network without asking', 'A neighbour’s WiFi'], 1, 'Own or permitted.', 'Never without written permission.')
K.quiz('e', 'Which is an entry level certificate?', ['CISSP', 'ISC2 CC or CompTIA Security+', 'GCIH', 'CISM'], 1, 'Start here.', 'Then specialise.')
K.quiz('e', 'What counts as much as certificates?', ['Social media followers', 'Hands on practice and clear write ups', 'A fancy laptop', 'Nothing'], 1, 'Practice.', 'Show how you think.')
K.quiz('m', 'What is the NICE Framework?', ['A game', 'A NIST list of cybersecurity work roles and skills', 'A firewall', 'An exam'], 1, 'NIST SP 800-181.', 'Helps map careers.')
K.quiz('m', 'Which certificate is known for a practical blue team exam?', ['BTL1', 'CISSP', 'CISM', 'PMP'], 0, 'BTL1.', 'From Security Blue Team.')
K.quiz('m', 'What does a detection engineer do?', ['Sells products', 'Writes, tests and tunes detection rules', 'Fixes printers', 'Writes contracts'], 1, 'Rules.', 'Often uses Sigma and ATT&CK.')
K.quiz('m', 'What is spaced repetition?', ['Reading once', 'Reviewing after growing gaps, such as 1, 3, 7, 14 and 30 days', 'Studying all night', 'Skipping quizzes'], 1, 'Growing gaps.', 'Short reviews work best.')
K.quiz('m', 'How much study is 8 hours a week for 12 weeks?', ['24 hours', '96 hours', '120 hours', '12 hours'], 1, '8 &times; 12.', 'Enough for this subject with labs.')
K.quiz('h', 'What experience does full CISSP need?', ['None', 'Five years of paid work in two or more domains', 'One month', 'A degree only'], 1, 'Five years.', 'Associate of ISC2 until then.')
K.quiz('h', 'Which certificate focuses on incident handling?', ['GIAC GCIH', 'CompTIA A+', 'ITIL', 'PMP'], 0, 'GCIH.', 'Widely respected for IR.')
K.quiz('h', 'What did the ISC2 2024 study estimate as the global workforce gap?', ['48,000', 'About 4.8 million', '480 million', 'No gap'], 1, '4.8 million.', 'Demand is strong.')
K.quiz('x', 'Which practice dataset from Splunk is used for blue team hunting?', ['Boss of the SOC', 'ImageNet', 'MNIST', 'Titanic'], 0, 'BOTS.', 'Realistic logs to hunt in.')
K.quiz('x', 'What is the best sign you understand a topic?', ['You read it once', 'You can explain it simply to someone else', 'You copied the notes', 'You bought a book'], 1, 'Teach it.', 'If not, revisit the lesson.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', '8 hours a week for 12 weeks. How many hours in total?', '96', '8 &times; 12.', ['Multiply.', '= 96.', eq('96 hours')], check=96)
K.calc('e', 'This subject has sections of 4, 10, 4, 6, 7, 5 and 5 chapters. How many chapters in total?', '41', 'Add them.', ['4 + 10 + 4 + 6 = 24.', '24 + 7 + 5 + 5 = 41.', eq('41 chapters')], check=41)
K.calc('e', 'Review gaps of 1, 3, 7, 14 and 30 days. How many reviews per chapter?', '5', 'Count them.', ['1, 3, 7, 14, 30.', 'Five gaps.', eq('5 reviews')], check=5)
K.calc('m', 'Skill scores 4, 3 and 4 for a role. What is the average fit, to one decimal?', '3.7', '11 / 3.', ['Sum 11.', '/ 3 &asymp; 3.67.', eq('3.7')], check=3.7)
K.calc('m', 'A topic has weight 3 out of a total of 12. With 96 hours, how many hours does it get?', '24', '96 &times; 3 / 12.', ['Share 3 / 12 = 0.25.', '&times; 96.', eq('24 hours')], check=24)
K.calc('m', '41 chapters, each reviewed 5 times for 15 minutes. How many hours of review in total, to two decimals?', '51.25', '41 &times; 5 &times; 0.25.', ['205 reviews.', '&times; 0.25 h.', eq('51.25 hours')], check=51.25)
K.calc('h', 'Review dates start on 2 December. What day of December is the 14 day review?', '16', '2 + 14.', ['Start 2 Dec.', '+ 14.', eq('16 December')], check=16)
K.calc('h', 'CISSP needs 5 years. You have 2 years and 6 months. How many months more?', '30', '60 &minus; 30.', ['5 years = 60 months.', 'You have 30.', eq('30 months more')], check=30)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rolefit', 'e', 'A role fit scorer',
         '<p>Write <code>fit(skills, needs)</code>. skills maps skill names to scores from 0 to 5, and needs is a list of skill names. Return the average score of the needed skills, rounded to one decimal place. A missing skill counts as 0.</p>',
         '''
def fit(skills, needs):
    # your code here
    pass
''', [('fit({"logs": 3, "networking": 4, "writing": 4}, ["logs", "networking", "writing"])', 3.7), ('fit({"coding": 2}, ["coding", "cloud"])', 1.0), ('fit({}, ["x"])', 0.0)],
         '''
def fit(skills, needs):
    return round(sum(skills.get(s, 0) for s in needs) / len(needs), 1)
''', 'Use dict.get with a default of 0, then average and round.', '<p>Knowing your fit helps you choose what to learn next.</p>')
K.assign('reviews', 'm', 'A review date planner',
         '<p>Write <code>review_dates(start)</code> where start is a <code>datetime.date</code>. Return a list of the five review dates as ISO strings, at 1, 3, 7, 14 and 30 days after start.</p>',
         '''
from datetime import date, timedelta

def review_dates(start):
    # your code here
    pass
''', [('review_dates(date(2026, 12, 2))', ['2026-12-03', '2026-12-05', '2026-12-09', '2026-12-16', '2027-01-01']), ('review_dates(date(2027, 2, 27))', ['2027-02-28', '2027-03-02', '2027-03-06', '2027-03-13', '2027-03-29'])],
         '''
from datetime import date, timedelta

def review_dates(start):
    return [(start + timedelta(days=g)).isoformat() for g in [1, 3, 7, 14, 30]]
''', 'Add each gap with timedelta and format with isoformat.', '<p>Put these dates in your calendar and the revision takes care of itself.</p>')

K.must('Why', 'Big demand (ISC2 2024: about 4.8 million gap), many entry points, varied work.')
K.must('Roles', 'SOC analyst, detection engineer, incident responder, security and cloud engineers, AppSec, GRC, leaders. NICE Framework.')
K.must('Certificates', 'CC or Security+ first, CySA+, SC-200 or BTL1 for SOC, GCIH for IR, CISSP after five years. Practice matters more.')
K.must('Practice', 'Home lab, legal defensive platforms, public write ups, never test without written permission.')
K.must('Revision', 'Steady weekly hours, spaced reviews at 1, 3, 7, 14 and 30 days, explain each idea simply.')

T = K.topic(
    slug='eh-careers', topic='eh-careers', step=(2, 'Programmes and people', 'eh-p2', 'Running disclosure and bug bounty programmes, measuring security, and building a career in defence.', 'Purple teaming and programmes'),
    title='Careers, certifications and revision: your path in defensive security', short='Careers and revision', badge='2.3', minutes=60,
    lead='How to build a career in defence: the main roles, certificates and when they help, practising legally and showing your work, a study plan with spaced repetition, and a revision map of the whole subject.',
    desc='cybersecurity careers, SOC analyst, detection engineer, incident responder, cloud security, application security, GRC, NICE Framework, Security+, ISC2 CC, CySA+, SC-200, BTL1, GCIH, CISSP, home lab, TryHackMe, LetsDefend, CyberDefenders, spaced repetition, revision',
    summary='Why defence is a good career, the main roles, certificates, legal practice and portfolios, a study plan, a revision map, a toolkit and team roles.',
    keywords=['careers', 'certifications', 'SOC analyst', 'study plan', 'revision', 'portfolio'],
    recap='<p>Pick a target role, learn the foundations, practise in legal labs, take one certificate, publish safe write ups, and revise with spaced reviews.</p>',
    added='2026-12-02')
