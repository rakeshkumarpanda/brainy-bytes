# Purple 2.1: disclosure and bug bounty programmes from the defender's side. Checked against RFC 9116 (security.txt,
# April 2022: Contact and Expires are required fields, served at /.well-known/security.txt), ISO/IEC 29147
# (vulnerability disclosure) and ISO/IEC 30111 (vulnerability handling), CISA Binding Operational Directive 20-01
# (2020, US federal agencies must publish a vulnerability disclosure policy), the US Department of Justice policy of
# 19 May 2022 on not charging good faith security research under the CFAA, the disclose.io safe harbour templates,
# Google Project Zero's 90 day disclosure policy (with a 30 day grace after a fix), the EU Cyber Resilience Act duty to
# report actively exploited vulnerabilities from 11 September 2026, CERT-In's responsible vulnerability disclosure
# policy, the CVE Numbering Authority programme, CSAF advisories and VEX, and the US Department of Defense "Hack the
# Pentagon" pilot in 2016 (more than 1,400 participants and 138 valid reports).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-disclose')
K = Kit()

K.code('securitytxt', r'''
# Check a security.txt file against RFC 9116: Contact and Expires are required, and Expires must be in the future
from datetime import datetime, timezone
text = """Contact: mailto:security@shop.example
Contact: https://shop.example/report
Expires: 2027-06-30T00:00:00Z
Policy: https://shop.example/security-policy
Preferred-Languages: en, hi"""
fields = {}
for line in text.splitlines():
    name, value = line.split(":", 1)
    fields.setdefault(name.strip(), []).append(value.strip())
now = datetime(2026, 12, 2, tzinfo=timezone.utc)
expires = datetime.fromisoformat(fields["Expires"][0].replace("Z", "+00:00"))
print(f"Contact present: {'Contact' in fields} ({len(fields['Contact'])} ways to reach us)")
print("Expires in future:", expires > now, f"({(expires - now).days} days left)")
print("Policy link:", fields.get("Policy", ["missing"])[0])
''')

K.code('triage', r'''
# Triage: group incoming reports and spot duplicates (made up reports)
reports = [(101, "IDOR on /orders/{id}", "/orders"), (102, "Order numbers of other users visible", "/orders"),
           (103, "Missing HSTS header", "/"), (104, "Self XSS in own profile name", "/profile"),
           (105, "Access control bug in orders page", "/orders")]
seen = {}
for rid, title, path in reports:
    if path in seen:
        print(f"#{rid} duplicate of #{seen[path]} ({path})")
    else:
        seen[path] = rid
        print(f"#{rid} new: {title}")
print("Always check duplicates by the affected endpoint and behaviour, not only by the title.")
''')

K.code('slas', r'''
# Are we answering researchers on time? (made up reports, hours)
TARGETS = {"first reply": 48, "triage done": 120}
reports = [(101, 20, 70), (103, 50, 100), (104, 10, 200), (105, 30, 90)]
for rid, reply, triage in reports:
    late = []
    if reply > TARGETS["first reply"]: late.append(f"first reply {reply} h")
    if triage > TARGETS["triage done"]: late.append(f"triage {triage} h")
    print(f"#{rid}", "on time" if not late else "LATE: " + ", ".join(late))
''')

K.code('rewards', r'''
# A simple reward table for a bounty programme (made up amounts, in dollars)
TABLE = {"critical": 5000, "high": 2000, "medium": 500, "low": 100}
valid = [("#101 order access bug", "high", True), ("#103 missing header", "low", False),
         ("#107 account takeover", "critical", True), ("#108 info leak in error", "medium", True)]
total = 0
for name, sev, in_scope in valid:
    pay = TABLE[sev] if in_scope else 0
    total += pay
    print(f"{name:26} {sev:8} {'in scope' if in_scope else 'out of scope (thank, no reward)':32} ${pay}")
print("total paid this month: $" + str(total))
''')

K.code('deadline', r'''
# A coordinated disclosure date with a 90 day window and a 30 day grace after a fix (Project Zero style)
from datetime import date, timedelta
reported = date(2026, 9, 1)
fixed = date(2026, 11, 15)
deadline = reported + timedelta(days=90)
print("90 day deadline:", deadline)
if fixed <= deadline:
    print("fixed in time on", fixed, "-> details published by", fixed + timedelta(days=30), "at the latest")
else:
    print("not fixed in time -> details may be published on", deadline)
''')

SECTXT = '''Contact: mailto:security@shop.example
Contact: https://shop.example/report
Expires: 2027-06-30T00:00:00Z
Encryption: https://shop.example/pgp-key.txt
Acknowledgments: https://shop.example/hall-of-fame
Policy: https://shop.example/security-policy
Preferred-Languages: en, hi
Canonical: https://shop.example/.well-known/security.txt'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why every organisation needs a way to hear about bugs', f'''
<h3>The open back door</h3>
<p>You are out walking and see that at a strange house the back door is standing wide open. Nobody is at home. What do you do?</p>
<p>You go to the front and ring the bell. Nobody. You look for a name, a telephone number, a neighbour. There is nothing. You could leave a slip of paper. But then a thought occurs to you. What if they believe that it was me? What if something is missing in there, and I was the last one standing here, and I even left my name? Many people walk on at this moment, with a bad conscience. The door stays open.</p>
<p>This happens every day on the internet. Somebody uses a website, mistypes a number in the address, and suddenly sees somebody else&rsquo;s order. They would like to say so. They are friendly. They look for an address and find a form for questions about delivery. And they have read that somebody who reported such a thing was given trouble with the law.</p>
<p>This chapter is about the doorbell. How does one build it so that friendly strangers can ring it, and what does one do when it rings?</p>
{risk('Without a reporting route, helpful finders give up or go public, and the organisation learns about its own bugs from the news or from attackers.')}
{wwh('A disclosure programme is the published way for outsiders to report vulnerabilities safely, and the internal process to triage, fix, credit and disclose them.',
     'Outside researchers find real bugs your own tests miss, and laws such as the EU Cyber Resilience Act now expect makers to handle vulnerability reports.',
     'Publish security.txt and a short VDP with safe harbour, staff triage, set reply targets, fix by priority, credit researchers, and add a bounty only when you can keep up.')}
<h3>Hack the Pentagon</h3>
<p>In 2016 the American Ministry of Defence, of all institutions, tried something out. It invited people to look for mistakes on certain of its websites, with rules and a reward. Over 1,400 took part. 138 real gaps were reported. The people who had found them did not live in secret bunkers. Among them there was a pupil who did it alongside his school exams.</p>
<p>Since 2020 every civilian American federal authority has had to have such a page, on which it says how one reports something and that nobody will be prosecuted who sticks to the rules. If a ministry of defence can put up a doorbell, then so can an online shop.</p>
{viz('ehdisclose')}
<h3>The same find, three houses</h3>
<p>In the animation somebody discovers that a page is showing other people&rsquo;s order numbers. First choose the house without a doorbell. The person tries the help desk, then a social network. They are afraid. They give up. Weeks later it is in the newspaper.</p>
<p>Then the house with a policy. One small text file and one page have been added. The same person, the same find, and after a few days it has been repaired, and there is a thank you. Then the third one with rewards. Now many people come. Look at what this means for the house: more eyes, but also more ringing, and somebody has to open the door each time.</p>
''', kw=['vulnerability disclosure', 'VDP', 'bug bounty', 'Hack the Pentagon', 'BOD 20-01', 'safe harbour', 'researchers', 'coordinated disclosure'])

K.lesson('vdp', 'Writing a VDP and security.txt', f'''
<h3>The sign in the museum</h3>
<p>In many museums and parks there is a small sign: &ldquo;Have you noticed something broken? Please call this number.&rdquo; It is inconspicuous, it costs hardly anything, and it does three things. It says where to turn to. It says that it is welcome. And it takes away the feeling of being a nuisance.</p>
<p>For websites the sign has a fixed place, <code>/.well-known/security.txt</code>. Since 2022 there has been a standard for it, RFC 9116, so everybody knows where to look.</p>
{show('A complete security.txt', SECTXT, {0: 'At least one Contact is required.', 2: 'Required. Renew before this date, or finders will doubt it is still watched.', 4: 'A public thank you page encourages good reports.', 7: 'Where the official copy lives, so copies elsewhere can be checked.'}, 'text')}
<h3>Eight lines</h3>
<p>Line 0 is the address, without it the file is worthless. Two ways are better than one. Line 2 is an expiry date, and it is compulsory. That is clever. If you find a sign with a telephone number from 2014, then you do not call. The date forces somebody to take the file in their hand once a year and ask, &ldquo;Is this still right?&rdquo;</p>
<p>Line 4 leads to a page on which those who have helped are thanked. For many people this is worth more than money. Line 5 leads to the rules. And line 6 says in which languages one may write. This is a small kindness with a great effect, since good finders live everywhere.</p>
{run('securitytxt')}
<p>The program checks three things, whether there is an address, whether the date is still in the future, 210 days, and where the policy is. Let it run once a week, and it will remind you in good time.</p>
<h3>What has to be on the page behind it</h3>
<p>Write it so that somebody understands it in three minutes. What belongs to it, and what does not? What may one not do? Not paralyse anything, not deceive the staff, not look at other people&rsquo;s data any further than is necessary for showing the mistake. If somebody sees one strange order, then this is proof. If they download 10,000, then it is something else.</p>
<p>Then: how quickly will we answer? And finally the most important sentence, which is called safe harbour. &ldquo;If you keep to these rules, then we will not take legal action against you, and if somebody else does so, then we will say that you acted with our permission.&rdquo; Have this read by a lawyer, once. There are free templates. Without this sentence everything else is a doorbell with a growling dog behind it.</p>
''', kw=['security.txt', 'RFC 9116', '/.well-known', 'Contact', 'Expires', 'policy page', 'scope', 'safe harbour', 'disclose.io', 'ISO/IEC 29147', 'ISO/IEC 30111'])

K.lesson('triage', 'Triage: from inbox to ticket', f'''
<h3>The suggestion box</h3>
<p>In a restaurant there is a suggestion box. In the evening the owner opens it. There are twelve slips in it. Three say that the music is too loud. One says that the soup was cold. One contains a drawing of a cat. And one, in small handwriting, says, &ldquo;The gas smells funny in the toilet.&rdquo;</p>
<p>Somebody has to read all twelve, on the same evening. And this somebody has to recognise within a few seconds which one of them is about gas.</p>
{run('triage')}
<h3>Five slips</h3>
<p>Report 101 is serious. By changing a number in the address one can see other people&rsquo;s orders. 102 and 105 say the same thing. Look at how the program notices this. Not by the heading, for each person describes it in their own words. By the place, <code>/orders</code>.</p>
<p>103 says that a certain line is missing in the server&rsquo;s answer. That is right, and it is harmless, like a comment about the colour of the napkins. And 104 is a trick that one can only play on oneself.</p>
<p>So out of five slips there was one about gas. That is a good rate. With many it is one in twenty. The other nineteen people still wanted to help you.</p>
{run('slas')}
<h3>Answering before you have understood</h3>
<p>Two are late. With 103 it took 50 hours until the first answer. With 104 it was over a week until somebody had looked at it properly.</p>
<p>For somebody who is waiting, silence is the worst thing. They do not know whether it has arrived. They do not know whether anybody is annoyed. After a week they write again, and after three they write publicly. All of this could have been prevented by one sentence on the first day: &ldquo;Thank you, it has arrived, we will look at it by Friday.&rdquo; It commits you to nothing except to Friday.</p>
<p>And if it is nothing, then say so, with a reason. &ldquo;This line is missing on purpose, because this page does not contain any personal data. Thank you for looking so carefully.&rdquo; Next month this person will perhaps find the gas.</p>
''', kw=['triage', 'acknowledge', 'scope check', 'duplicates', 'reproduce', 'CVSS', 'ticket', 'reply targets', 'researcher communication', 'informative reports'])

K.lesson('disclose', 'Fixing, crediting and disclosing', f'''
<h3>The bridge with the crack</h3>
<p>A walker discovers a crack in a bridge and reports it. Now two things are right at the same time, although they contradict each other. If everybody is told immediately, then there is a crowd, and perhaps somebody makes use of it. If nobody is ever told, then perhaps the authority repairs it next year, or never.</p>
<p>So one agrees on a period of time. The authority has a certain time for the repair. After that it is published, in any case. The first half protects the people on the bridge. The second half makes sure that the first half is taken seriously.</p>
{run('deadline')}
<h3>Ninety and thirty</h3>
<p>A well-known rule comes from a team at Google. 90 days for repairing it. If the repair is finished in time, then there are a further 30 days so that people can install the update. Only then are the details published.</p>
<p>In the example the period ended on 30 November. On the 15th it was finished. So the details appear on 15 December at the latest. Why the wait? Because a repair that is only at the manufacturer&rsquo;s does not help anybody yet. With the details many people can suddenly see how the crack is made. By then as many as possible should have crossed the bridge.</p>
<p>Speak to the finder about the date. Most of them are very patient if they can see that somebody is working on it. &ldquo;We need two weeks longer because of a holiday in our test centre&rdquo; is something that nearly everybody accepts. Finding out by chance that nothing has happened is something that nobody accepts.</p>
{steps('After the fix', ['Confirm the fix with the researcher if they are willing.',
       'Agree the publication date.',
       'Publish an advisory: what, who is affected, how to fix, credit.',
       'Request a CVE ID for products others install or run.',
       'Add a test so the bug cannot quietly return.'])}
<h3>A name for the crack</h3>
<p>If other people are using your program too, then the gap needs a number, a CVE. By means of it everybody in the world can speak about the same thing, and it appears in the lists that you know from the last chapter. In your notice there should be four things in plain words. What is it? Who is affected by it? What do you have to do? Who found it?</p>
<p>Do not hide it behind &ldquo;Various improvements&rdquo;. Whoever reads such a sentence installs the update sometime. Whoever reads &ldquo;Somebody can see other people&rsquo;s orders&rdquo; does it today.</p>
<p>And in Europe a good custom has become a duty. Since 11 September 2026 manufacturers of products with digital parts have had to report to the authorities quickly if a gap in their product is being actively used. Whoever already had a doorbell only had to write one more telephone number beside it.</p>
''', kw=['coordinated disclosure', '90 days', 'Project Zero', 'advisory', 'CVE ID', 'CNA', 'CSAF', 'VEX', 'credit', 'EU CRA reporting', 'regression test'])

K.lesson('bounty', 'Running a bug bounty well', f'''
<h3>The finder&rsquo;s reward</h3>
<p>Somebody has lost a ring and hangs up a slip of paper: &ldquo;Finder&rsquo;s reward 200 dollars.&rdquo; Now children with sieves are searching the whole park. Perhaps they will find the ring. In any case they will find 40 bottle caps, and each of the children comes to you with theirs and asks, &ldquo;Is this it?&rdquo;</p>
<p>A bug bounty is such a slip. It brings many skilled people. And it brings very many bottle caps.</p>
{run('rewards')}
<h3>7,500 dollars</h3>
<p>Four reports. The takeover of an account, critical, 5,000. The one with the orders, 2,000. A small leak of information, 500. And the one with the missing line gets nothing, but it does get a thank you. In the policy it had said that this is not paid for, so nobody is offended.</p>
<p>That is the most important thing about the table of rewards, it has to be public and it has to apply to everybody. Nothing spreads as quickly in this circle as the story of somebody who was given 200 for the same thing for which somebody else got 2,000.</p>
<p>Is 7,500 a lot? A test from outside costs several times this, and there you pay by the hour, whether something is found or not. Here you only pay for the ring.</p>
{versus('VDP or bug bounty', ['', 'Vulnerability disclosure policy', 'Bug bounty programme'], [
    ['Cost', 'Staff time only', 'Staff time plus rewards and platform fees'],
    ['Reports', 'Fewer, often found by chance', 'Many more, from people actively searching'],
    ['When to start', 'Now, for every organisation', 'When triage and fixing are mature'],
    ['Key risk', 'Slow replies lose trust', 'Queue overload and duplicates']], 'Every organisation needs a VDP. A bounty is optional and comes later.')}
<h3>Why not start with it straight away</h3>
<p>Because you must be able to open the door. If 80 reports arrive in the first week and you have one person, then after ten days they are all angry. And if they find 30 real gaps and your developers manage two a month, then you have a list of 28 open doors, and strangers know about them.</p>
<p>So first the sign with the number. Then practise answering. Then invite ten people, for a small part. And only when it is boring do you open it for everybody. A finder&rsquo;s reward does not replace looking for yourself either. First you turn out your own pockets.</p>
''', kw=['bug bounty', 'HackerOne', 'Bugcrowd', 'Intigriti', 'private programme', 'reward table', 'scope', 'VDP vs bounty', 'platform', 'payments'])

K.lesson('setup', 'Setting it up: a VDP in one afternoon', f'''
<h3>A doorbell in one afternoon</h3>
{setup('Practical steps', [
    ['Mailbox', 'Create security@ your domain, read by at least two people, with an auto reply that confirms receipt.'],
    ['Policy', 'Adapt a disclose.io template: scope, rules, reply targets, safe harbour, credit.'],
    ['security.txt', 'Publish it at /.well-known/security.txt with Contact, Expires and Policy, and set a reminder before it expires.'],
    ['Tracking', 'Create a private ticket queue for reports, with fields for severity, owner and disclosure date.'],
    ['Legal', 'Have your legal team approve the safe harbour wording once.'],
    ['Practice', 'Send a test report from a colleague and time each step.']])}
<p>The first point contains a detail that decides a lot, &ldquo;at least two people&rdquo;. A mailbox with one person is a mailbox that is on holiday in August.</p>
{lab('Write a security.txt and a one page VDP for a made up online shop, then triage the five sample reports in this chapter, marking each as valid, duplicate or informative, with a reply message for each.')}
<h3>Ring your own bell</h3>
<p>When everything is ready, ask somebody who has nothing to do with it to report something. Do not say in what way. Watch how they look for the address. Many look at the bottom of the page, some search for &ldquo;security&rdquo; and the company&rsquo;s name. If they need longer than two minutes, then your doorbell is hidden behind the ivy.</p>
''', kw=['setup', 'security mailbox', 'auto reply', 'disclose.io template', 'security.txt', 'ticket queue', 'legal review', 'lab'])

K.lesson('teams', 'Red, Blue and Purple in disclosure', f'''
<h3>A pattern in the slips</h3>
{teams('Outside researchers act as an unpaid or rewarded red team within the published rules, and internal testers check reports before they are closed.',
       'Owns the mailbox or platform, triages, routes fixes, tracks deadlines, writes advisories and watches for exploitation of reported bugs.',
       'Turns patterns in reports into new detections and tests, so the same kind of bug is caught internally next time.')}
<p>After half a year one team laid all 47 reports side by side. Eleven of them were the same thing, seen in eleven different places: somebody changes a number and sees something that belongs to somebody else. Eleven times it had been repaired individually, each time by another developer, each time quickly and with a thank you.</p>
<p>Purple asked, &ldquo;Why does it keep coming back?&rdquo; It turned out that in the template from which every new page was made, the check was missing. One line in the template, and a test which tries out for each new page whether it answers to strangers. After that there were none of these for eight months.</p>
<p>The reports from outside had been good as single slips. As a pile they were much more. They showed where the house was built wrongly.</p>
{detect('Programme health signals', [
    ['First replies slower than target', 'Ticket timestamps', 'Add a second triager, use an auto reply'],
    ['security.txt about to expire', 'Calendar reminder or monitor', 'Renew the Expires date'],
    ['Same bug class reported repeatedly', 'Report categories', 'Fix the root cause, add a test'],
    ['Researcher goes public in frustration', 'Social media, news', 'Review communication, apologise, fix'],
    ['Exploit attempts for a reported bug', 'WAF or app logs', 'Raise priority, mitigate now']])}
''', kw=['red team', 'blue team', 'purple team', 'programme health', 'root cause'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Report privately, never test without permission, read the rules.</p>',
    '<p>security.txt, VDP contents, safe harbour, triage basics.</p>',
    '<p>Triage at scale, reply targets, advisories, CVE IDs, 90 day disclosure.</p>',
    '<p>Bounty programmes, CNA operations, CSAF and VEX, CRA reporting, legal coordination.</p>')}
{grow('Explain what a VDP is.', 'Triage a set of reports.', 'Run a disclosure programme for a product.')}
<h3>What does the silence cost</h3>
<p>A gap in a shop is found by friendly people about as often as by unfriendly ones. Suppose that each month there is a 10 percent chance that a friendly person notices it, and a 10 percent chance that an unfriendly one does.</p>
<p>Without a doorbell the friendly one does not help you. The gap stays open until the other one comes. With a doorbell it is a race with equal chances, and in about half of the cases the friendly person is first. Then after two days it is closed.</p>
<p>If such an incident costs 200,000 dollars and there are two such gaps a year:</p>
{f"Without a doorbell: {2*200000:,} dollars. With one: about {2*200000*0.5:,.0f} dollars"}
<p>These numbers are invented, but the thought behind them is not. You do not decide whether strangers find your gaps. You only decide whether the friendly ones among them can tell you.</p>
<h3>A second example: the hiking paths in the Soča valley</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the west of Slovenia the river Soča flows, turquoise as in a painting, and along it and above it there run 300 kilometres of hiking paths. A small association looks after them, eleven volunteers with saws and pots of paint. Its secretary is called Neža Kavčič.</p>
<p>300 kilometres and eleven people. &ldquo;We cannot walk everything every week,&rdquo; says Neža. &ldquo;But every day 500 people walk on it. We only had to ask them.&rdquo;</p>
<p>For a long time nobody had been asked. Then one autumn a woman from Graz wrote angrily on the internet that a bridge above the gorge was rotten. She had tried to report it, at the tourist office, at the police and at a mountain hut. Everywhere they had listened to her politely. The bridge had belonged to the association, and nobody had known that. 12,000 people read the post. Among them was Neža, at breakfast.</p>
<p>Now there is a small yellow sign on every signpost, with a telephone number and the number of the post. On it there stands, &ldquo;Something broken? Tell us. You do not have to be sure, and nobody will be cross.&rdquo; The last bit was suggested by her nephew. He had once pulled a loose board out of a railing so that nobody would lean on it, and afterwards had been scared for a week that he had to pay for it.</p>
<p>In the first summer 160 messages came. 40 were about the same fallen beech tree. Neža answered all 40. &ldquo;It was the same tree, but they were 40 people.&rdquo; Some wrote about too few benches. A boy of nine reported that there was a very big ant on the sign. He got an answer as well. And two messages were about anchors of a steel rope in the rock that had become loose. Nobody in the association had looked at them for three years.</p>
<p>With the rope they closed the path on the same day. At the front there is now a notice about why, and until when. Neža had discussed the date with the two climbers who had found it. They would have liked to post their photographs immediately. &ldquo;Give me ten days,&rdquo; she had said, &ldquo;then you may, and I will put your names on the board.&rdquo; It took nine. The names are on it.</p>
<p>A sponsor wanted to give a reward for each piece of damage reported, ten euros. The association discussed it for an entire evening and then declined. &ldquo;We have eleven people,&rdquo; said Neža. &ldquo;Next year perhaps.&rdquo; What she wished for instead was a second telephone, so that it is not switched off when she goes hiking herself.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If we put up something like this, then we are inviting hackers.&rdquo; They do not need an invitation, they have already been walking past your house every night. With the sign you are inviting the others, those who see the open door and would like to ring. Without a sign you do not have fewer strangers in front of the house. You only have fewer who tell you something.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose three websites that you use often, and look for how one could report a gap to them. Try <code>/.well-known/security.txt</code> after the address. Is there anything? Is the date still valid? You will be surprised who has one and who does not.</p>
<p>And then think of a moment in which you noticed something that was wrong and did not say anything. A wrong price, a loose step, a mistake in a letter. What stopped you? Perhaps you did not know whom to tell, or you did not want to be a nuisance. Whatever it was, it is precisely this that has to be on your sign.</p>
{recap([
    '<b>Why</b>: finders need a safe, clear route, or bugs go public first. Hack the Pentagon 2016, BOD 20-01.',
    '<b>VDP</b>: security.txt (RFC 9116, Contact and Expires required), scope, rules, reply targets, safe harbour, credit.',
    '<b>Triage</b>: reply fast, check scope and duplicates, reproduce safely, rate, route with a deadline.',
    '<b>Disclose</b>: agreed dates (90 days, 30 day grace), advisories, CVE IDs, CSAF and VEX, CRA reporting from September 2026.',
    '<b>Bounty</b>: start private and narrow, clear rewards, only when triage and fixing keep up.'],
    'Purple 2.2: security metrics and reporting.')}
{files('Two tasks: a security.txt checker and a duplicate finder.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Where does security.txt live?', ['/security', '/.well-known/security.txt', '/robots.txt', '/admin'], 1, 'Well known path.', 'Defined in RFC 9116.')
K.quiz('e', 'What is a VDP?', ['A virus', 'A vulnerability disclosure policy telling finders how to report safely', 'A firewall', 'A payment'], 1, 'Policy.', 'Every organisation should have one.')
K.quiz('e', 'What is safe harbour?', ['A port', 'A promise not to pursue good faith research that follows the rules', 'A backup', 'A ship'], 1, 'Legal comfort.', 'Encourages reporting.')
K.quiz('e', 'Which fields does RFC 9116 require in security.txt?', ['Name and phone', 'Contact and Expires', 'Policy only', 'None'], 1, 'Two required.', 'Others are optional.')
K.quiz('m', 'What is the first thing to do when a report arrives?', ['Ignore it', 'Confirm receipt quickly', 'Call the police', 'Delete it'], 1, 'Acknowledge.', 'Then triage.')
K.quiz('m', 'What is a duplicate report?', ['A copy of the policy', 'A report of a bug already known or reported', 'A long report', 'A report in two languages'], 1, 'Already known.', 'Check by endpoint and behaviour.')
K.quiz('m', 'What is Project Zero’s standard disclosure window?', ['7 days', '30 days', '90 days', '1 year'], 2, '90 days.', 'Plus up to 30 days after a fix.')
K.quiz('m', 'What should a VDP say is not allowed?', ['Reporting', 'Things like denial of service, social engineering of staff or touching other people’s data beyond proof', 'Using a browser', 'Reading the policy'], 1, 'Rules of testing.', 'Clear rules protect everyone.')
K.quiz('m', 'When should an organisation start a bug bounty?', ['Before anything else', 'When triage and fixing are mature, usually after a VDP', 'Never', 'Only after a breach'], 1, 'VDP first.', 'Start private and narrow.')
K.quiz('h', 'What did BOD 20-01 require?', ['Bug bounties for everyone', 'US federal agencies to publish vulnerability disclosure policies', 'Daily scans', 'Encryption'], 1, 'VDPs.', 'From CISA, 2020.')
K.quiz('h', 'What is a CNA?', ['A network', 'A CVE Numbering Authority that can assign CVE IDs', 'A cipher', 'A firewall brand'], 1, 'Assigns CVEs.', 'Many vendors become one.')
K.quiz('h', 'What does a VEX statement tell users?', ['The price', 'Whether a product is affected by a given vulnerability', 'The developer’s name', 'The CVSS score only'], 1, 'Affected or not.', 'Reduces needless alarm.')
K.quiz('x', 'From when must makers report actively exploited vulnerabilities under the EU CRA?', ['2020', '11 September 2026', '2030', 'Never'], 1, 'September 2026.', 'Main duties follow in December 2027.')
K.quiz('x', 'What did the US DOJ announce in May 2022?', ['A ban on research', 'It would not charge good faith security research under the CFAA', 'A new bounty', 'A new CVE format'], 1, 'Good faith policy.', 'Supports safe harbour.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A report came on 1 September with a 90 day window. How many days in September, October and November add to 91?', '91', '30 + 31 + 30.', ['September 30, October 31, November 30.', 'Add.', eq('91 days')], check=91)
K.calc('e', '5 reports arrived and 2 were duplicates. How many were new?', '3', '5 &minus; 2.', ['Total 5.', 'Duplicates 2.', eq('3')], check=3)
K.calc('e', 'Target first reply 48 hours. A reply took 50. How many hours late?', '2', '50 &minus; 48.', ['Took 50.', 'Target 48.', eq('2 hours')], check=2)
K.calc('m', 'Rewards: high 2,000, critical 5,000, medium 500. Total for one of each?', '7500', '2000 + 5000 + 500.', ['Add.', '= 7,500.', eq('7,500 dollars')], check=7500)
K.calc('m', 'Hack the Pentagon had 138 valid reports from about 1,400 people. About how many people per valid report, rounded?', '10', '1400 / 138.', ['1400 / 138 &asymp; 10.1.', 'Round.', eq('about 10')], check=10)
K.calc('m', 'security.txt expires 2027-06-30. Today is 2026-12-02. How many days are left?', '210', 'Count the days.', ['Dec 2 to Jun 30.', '29 + 31 + 28 + 31 + 30 + 31 + 30.', eq('210 days')], check=210)
K.calc('h', '40 reports a month, 60% are not valid. Triage takes 30 minutes each. How many hours a month go on invalid reports?', '12', '40 &times; 0.6 &times; 0.5.', ['Invalid: 24.', '&times; 0.5 h.', eq('12 hours')], check=12)
K.calc('h', 'Reported 1 September, fixed 15 November. The 90 day deadline is 30 November. How many days early was the fix?', '15', '30 &minus; 15.', ['Deadline 30 Nov.', 'Fixed 15 Nov.', eq('15 days early')], check=15)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sectxtcheck', 'e', 'A security.txt checker',
         '<p>Write <code>check_txt(text)</code> that returns a list of problems: add <code>"no contact"</code> if no line starts with <code>Contact:</code> and <code>"no expires"</code> if no line starts with <code>Expires:</code>. Return an empty list when both exist.</p>',
         '''
def check_txt(text):
    # your code here
    pass
''', [('check_txt("Contact: mailto:a@b.example\\nExpires: 2027-01-01T00:00:00Z")', []), ('check_txt("Policy: https://x.example")', ['no contact', 'no expires']), ('check_txt("Contact: mailto:a@b.example")', ['no expires'])],
         '''
def check_txt(text):
    lines = [l.strip() for l in text.splitlines()]
    out = []
    if not any(l.startswith("Contact:") for l in lines): out.append("no contact")
    if not any(l.startswith("Expires:") for l in lines): out.append("no expires")
    return out
''', 'Split into lines and use any() with startswith.', '<p>Two required fields, two checks.</p>')
K.assign('dupfinder', 'm', 'A duplicate finder',
         '<p>Write <code>dups(reports)</code>. Each report is (id, path). Return a dictionary mapping each duplicate id to the id of the first report with the same path.</p>',
         '''
def dups(reports):
    # your code here
    pass
''', [('dups([(1, "/a"), (2, "/b"), (3, "/a")])', {3: 1}), ('dups([])', {}), ('dups([(5, "/x"), (6, "/x"), (7, "/x")])', {6: 5, 7: 5})],
         '''
def dups(reports):
    first, out = {}, {}
    for rid, path in reports:
        if path in first:
            out[rid] = first[path]
        else:
            first[path] = rid
    return out
''', 'Remember the first id for each path in a dictionary.', '<p>Fast duplicate handling keeps triage queues short.</p>')

K.must('Why', 'Finders need a safe route or bugs go public first. Hack the Pentagon 2016, BOD 20-01, EU CRA.')
K.must('VDP', 'security.txt at /.well-known (RFC 9116, Contact and Expires required), scope, rules, reply targets, safe harbour, credit.')
K.must('Triage', 'Acknowledge fast, scope, duplicates, reproduce safely, rate, route with a deadline, keep the researcher informed.')
K.must('Disclose', '90 days plus 30 day grace, advisories, CVE IDs and CNAs, CSAF and VEX, CRA reporting from 11 September 2026.')
K.must('Bounty', 'After a VDP, start private and narrow, clear reward table, pay promptly, only when triage keeps up.')

T = K.topic(
    slug='eh-disclose', topic='eh-disclose', step=(2, 'Programmes and people', 'eh-p2', 'Running disclosure and bug bounty programmes, measuring security, and building a career in defence.', 'Purple teaming and programmes'),
    title='Disclosure and bug bounty programmes: security.txt, VDPs, triage and coordinated disclosure', short='Disclosure and bug bounty', badge='2.1', minutes=75,
    lead='How defenders hear about and handle bugs found by outsiders: security.txt and a vulnerability disclosure policy with safe harbour, triage, fixing and crediting, coordinated disclosure, and running a bug bounty well.',
    desc='vulnerability disclosure policy, VDP, security.txt, RFC 9116, safe harbour, disclose.io, ISO 29147, ISO 30111, triage, duplicates, coordinated disclosure, 90 days, CVE, CNA, CSAF, VEX, bug bounty, HackerOne, Bugcrowd, BOD 20-01, EU CRA',
    summary='Why a reporting route matters, writing a VDP and security.txt, triage, disclosure, running a bounty, a one afternoon setup and team roles.',
    keywords=['VDP', 'security.txt', 'bug bounty', 'triage', 'coordinated disclosure', 'safe harbour'],
    recap='<p>Publish security.txt and a VDP with safe harbour, reply fast, triage carefully, fix by priority, credit finders, disclose together, and add a bounty only when you can keep up.</p>',
    added='2026-12-02')
