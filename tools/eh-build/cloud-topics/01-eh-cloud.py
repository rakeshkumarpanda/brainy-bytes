# Cloud 1.1: cloud defence. Checked against the Microsoft, AWS and Google shared responsibility models, the CIS
# Foundations Benchmarks for AWS, Azure and Google Cloud, the AWS Well-Architected security pillar, AWS documentation on
# IMDSv2 (session tokens with a lifetime of up to 21,600 seconds) and on S3 Block Public Access being on by default for
# new buckets since April 2023, the US OCC penalty of 80 million dollars against Capital One (August 2020) after its
# 2019 breach (about 100 million people in the US and 6 million in Canada, through a misconfigured web application
# firewall and the instance metadata service), Mandiant's June 2024 report on Snowflake customer accounts accessed with
# stolen credentials where MFA was not enabled (about 165 organisations notified), Toyota's May 2023 notice that a
# cloud misconfiguration had exposed vehicle data of about 2.15 million customers for about ten years, the open source
# tools Prowler and ScoutSuite, and the CSA Cloud Controls Matrix.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from ehkit import risk, teams, setup, detect, lab, attck

chapter('eh-cloud')
K = Kit()

K.code('iam', r'''
# Find over broad permissions in IAM policies (made up policies)
policies = {"ci-deploy":   [("s3:PutObject", "arn:aws:s3:::web-site/*")],
            "old-admin":   [("*", "*")],
            "reporting":   [("s3:GetObject", "*"), ("athena:StartQueryExecution", "arn:aws:athena:eu-west-1:111122223333:workgroup/reports")],
            "lambda-tool": [("iam:*", "*")]}
for name, statements in policies.items():
    issues = []
    for action, resource in statements:
        if action == "*" or action.endswith(":*"):
            issues.append(f"wildcard action {action}")
        if resource == "*":
            issues.append(f"any resource for {action}")
    print(f"{name:12}", "least privilege" if not issues else "REVIEW: " + ", ".join(issues))
''')

K.code('buckets', r'''
# Audit storage buckets against a few CIS style checks (made up buckets)
buckets = [{"name": "web-site",       "public": True,  "encrypted": True,  "versioning": True,  "logging": True,  "meant_public": True},
           {"name": "hr-exports",     "public": True,  "encrypted": True,  "versioning": False, "logging": False, "meant_public": False},
           {"name": "backups-2026",   "public": False, "encrypted": True,  "versioning": True,  "logging": True,  "meant_public": False},
           {"name": "test-data-old",  "public": False, "encrypted": False, "versioning": False, "logging": False, "meant_public": False}]
for b in buckets:
    problems = []
    if b["public"] and not b["meant_public"]: problems.append("PUBLIC by mistake")
    if not b["encrypted"]: problems.append("not encrypted")
    if not b["versioning"]: problems.append("no versioning")
    if not b["logging"]: problems.append("no access logs")
    print(f"{b['name']:14}", ", ".join(problems) if problems else "ok")
''')

K.code('keys', r'''
# Long lived access keys are a favourite target. Flag old and unused ones (made up keys, ages in days)
keys = [("ci-bot", 400, 1), ("asha", 35, 2), ("old-report", 210, 160), ("ben", 95, 0)]
for user, age, unused in keys:
    if unused > 45:
        action = "DISABLE: unused for " + str(unused) + " days"
    elif age > 90:
        action = "ROTATE: " + str(age) + " days old"
    else:
        action = "ok"
    print(f"{user:11} {action}")
print("Better still: replace keys with roles and short lived credentials, for example OIDC from your CI system.")
''')

K.code('trail', r'''
# Read cloud audit events and raise the ones a SOC must look at (made up events, CloudTrail style)
events = [("asha", "ConsoleLogin", {"mfa": True}), ("root", "ConsoleLogin", {"mfa": False}),
          ("ci-bot", "PutObject", {}), ("old-admin", "StopLogging", {}),
          ("old-admin", "CreateAccessKey", {"for": "ben"}), ("ben", "PutBucketPolicy", {"public": True})]
for who, what, extra in events:
    alert = ""
    if who == "root": alert = "root account used"
    if what == "ConsoleLogin" and not extra.get("mfa"): alert += " without MFA"
    if what == "StopLogging": alert = "audit logging turned off"
    if what == "CreateAccessKey" and extra.get("for") != who: alert = "key created for another user"
    if what == "PutBucketPolicy" and extra.get("public"): alert = "bucket made public"
    print(f"{who:9} {what:16}", "ALERT: " + alert.strip() if alert else "")
''')

K.code('posture', r'''
# A simple cloud posture score: failed checks weighted by severity (made up scan results)
WEIGHT = {"critical": 10, "high": 5, "medium": 2, "low": 1}
failed = {"critical": 2, "high": 3, "medium": 4, "low": 5}
passed = 46
total_failed = sum(failed.values())
points = sum(WEIGHT[s] * n for s, n in failed.items())
print(f"checks passed: {passed} of {passed + total_failed} ({passed / (passed + total_failed):.0%})")
print(f"risk points still open: {points}")
print("Fix order: critical first, because 2 critical findings outweigh 5 low ones by", 2 * 10 - 5 * 1, "points")
''')

LANDING = '''Secure cloud account baseline (first day)
1. Root or global admin: MFA with a security key, no access keys, used only for break glass
2. People sign in through single sign on (SSO), with MFA, into roles, never shared users
3. Audit logs on in every region and sent to a separate log account that admins cannot change
4. Threat detection on (for example GuardDuty, Defender for Cloud, Security Command Center)
5. Block public access to storage at account level, allow it only for named public buckets
6. Instance metadata v2 required on every virtual machine
7. Budget alerts, so an unexpected bill (often crypto mining) is noticed in hours
8. Weekly posture scan (Prowler, ScoutSuite or the provider's own tool), findings tracked'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why cloud defence is mostly about configuration', f'''
<h3>A room that you rent</h3>
<p>At the edge of many towns there are large halls in which one can rent a small room, for furniture, winter tyres, grandfather&rsquo;s books. The company that owns the hall takes good care of it. There is a fence, there are cameras, there is a night watchman and a sprinkler. Almost nobody breaks into such a hall.</p>
<p>And nevertheless things are stolen from there again and again. Somebody rented a room and hung a padlock on it for 2 dollars. Somebody left the door open because they wanted to come back in a minute. Somebody told their number code to a removal man three years ago. The hall was in order in each of these cases. What was wrong was in the room, and the room belongs to the tenant.</p>
<p>This is the cloud. You rent computers, storage and programs that are standing in somebody else&rsquo;s building. The building is better guarded than you could ever do it yourself. The door to your room is yours.</p>
{risk('In the cloud, one wrong setting can expose data to the whole internet in seconds, and stolen keys work from anywhere in the world.')}
{wwh('Cloud defence is securing what you build and configure in a public cloud: identities, permissions, storage, networks, logs and workloads.',
     'The customer side of shared responsibility is where nearly all cloud breaches happen, and it is fully in your hands.',
     'Know who owns each layer, use SSO and MFA, grant least privilege, block public storage by default, turn on audit logs and threat detection, and scan posture continuously.')}
<h3>Four open doors</h3>
<p>In 2019 the bank Capital One lost data about some 106 million people in the USA and Canada. A protective device in front of its web application had been set up wrongly, and by way of it somebody got the machine to give out its own keys. The bank had to pay a fine of 80 million dollars.</p>
<p>In 2023 Toyota announced that the data of about 2.15 million customers had been open to the internet through one wrong setting. For around ten years. Nobody had broken anything open. Nobody had looked, either.</p>
<p>In 2024 it hit customers of Snowflake. The passwords had been stolen from other computers a long time before. There was no second factor, so the password was enough. About 165 companies were warned.</p>
<p>In all of these cases the provider had made no mistake. This is an uncomfortable and at the same time a hopeful thought. The largest part of the danger is in settings, and settings can be looked at and changed, today, without buying anything.</p>
{viz('ehcloud')}
<h3>Who is responsible for what</h3>
<p>In the animation there are eight layers, one above the other, and you choose what you are renting. With virtual machines, IaaS, you rent an empty room. The provider looks after the building and the hardware. The operating system, its updates, the network rules, the program and the data, all of this is yours, six layers out of eight.</p>
<p>Then choose SaaS, a finished program such as a mail service in the browser. Now the provider does almost everything. But look at the top three lines. They do not change, whichever you choose. Your data, your devices, your accounts. No provider in the world can prevent you from giving your password to somebody or from sharing a folder with the whole world.</p>
<p>If you remember one picture from this chapter, then take these three lines.</p>
''', kw=['cloud security', 'shared responsibility', 'misconfiguration', 'Capital One', 'Toyota', 'Snowflake', 'MFA', 'IaaS', 'PaaS', 'SaaS'])

K.lesson('identity', 'Identity is the new perimeter: IAM and least privilege', f'''
<h3>The door is wherever you are</h3>
<p>A shop has a door in a wall. Somebody who wants to get in has to go there. In the cloud there is no wall. The address where one logs in is the same for you and for somebody on the other side of the earth. The only thing that makes a difference between the two of you is who you are able to prove that you are.</p>
<p>This is why people say that identity is the new boundary. In earlier times one asked, &ldquo;Are you inside the building?&rdquo; Now one asks, &ldquo;Who are you, and what may you do?&rdquo; This is set down in rules, and these rules are called IAM, identity and access management.</p>
{run('iam')}
<h3>The little star</h3>
<p>Look at the four roles. <code>ci-deploy</code> may do precisely what it needs for bringing out a new version. Good. <code>old-admin</code> has a star at the action and a star at the object. A star means everything. All actions on all things. It is like a slip of paper on which there stands, &ldquo;The bearer of this may.&rdquo;</p>
<p><code>reporting</code> is more interesting. It may only read, so what could go wrong? But it may read everything, also the folder with the salaries and the one with the customers&rsquo; passports. For an evaluation of the sales figures it needs one single folder. And <code>lambda-tool</code> has a star with <code>iam</code>. That means it may hand out rights. Whoever may hand out rights can give themselves any other one, so this small helper is secretly the most powerful of all.</p>
<p>Stars come about in a hurry. Something did not work, somebody typed in a star, it worked, everybody went home. Look for them. The providers have tools that show you which rights were not used even once in the last 90 days. That is the most pleasant kind of tidying up, since nobody can miss them.</p>
{run('keys')}
<h3>Keys that grow old</h3>
<p>The second list shows keys for programs. One is 400 days old, one has not been used for 160 days. In those 400 days it has been on how many laptops? In how many chat messages, in which old backup? Nobody knows, and this is why one exchanges it.</p>
<p>The last line names the better way. A program that runs in the cloud does not need a key at all that lies around in a file. It is given a role, and the cloud hands it a pass which is valid for one hour. If somebody copies this pass, then it is worthless by the time they have found a buyer. For the service that builds your software this works too, over a procedure called OIDC. &ldquo;I am the build job of this repository&rdquo; is confirmed by the other side, and nobody has to store a password anywhere.</p>
{table(['Idea', 'AWS', 'Azure', 'Google Cloud'], [
    ['Single sign on', 'IAM Identity Center', 'Entra ID', 'Cloud Identity or Workspace'],
    ['Roles for workloads', 'IAM roles', 'Managed identities', 'Service accounts with workload identity'],
    ['Find unused access', 'IAM Access Analyzer', 'Entra permissions reports', 'IAM Recommender'],
    ['Guard rails for all accounts', 'Service control policies', 'Azure Policy', 'Organization policies']])}
<h3>The account that is allowed to do everything</h3>
<p>At the very beginning, when you open an account, there is precisely one user, the root user. This one can do everything, even close the account and delete all backups. It gets a physical security key and a long password, both go into the safe, and from the same day on nobody uses it any more. If it logs in all the same one day, then this is a reason to pick up the telephone.</p>
''', kw=['IAM', 'least privilege', 'SSO', 'roles', 'OIDC federation', 'access keys', 'root account', 'IAM Access Analyzer', 'managed identities', 'service accounts', 'SCP', 'Azure Policy'])

K.lesson('data', 'Storage, encryption and the metadata service', f'''
<h3>The shop window</h3>
<p>A shop has a window and a storeroom. In the window lies what everybody should see. In the storeroom lies the rest. The two rooms are built in quite the same way, it only depends on whether the curtain is open.</p>
<p>A storage area in the cloud, often called a bucket, is such a room. For the pictures of your website it should be open. For the export from the staff department it should not. And the switch for it is one single line in the settings.</p>
{run('buckets')}
<h3>Four rooms</h3>
<p><code>web-site</code> is open, and it is meant to be. <code>hr-exports</code> is open too, and here it says, &ldquo;PUBLIC by mistake&rdquo;. Why did nobody notice? Because everything worked. A room that is open by mistake does not give any error message. The person who needs the file gets it. So does everybody else.</p>
<p>It also has no versions and no log. So if somebody were to ask you today, &ldquo;Has anybody fetched it?&rdquo; then you could not even answer. This second gap often hurts more than the first. Without a log you have to assume the worst and write to all of the employees.</p>
<p><code>test-data-old</code> is not encrypted, and the name says everything else. Is it really test data? In most companies somebody once took a copy of the real customers for testing, because that was quicker. Old, forgotten and nobody is responsible: precisely there you should look first.</p>
<h3>The safe side as a habit</h3>
<p>Since April 2023 new storage areas at AWS have been closed as long as nobody opens them on purpose, and the others have similar switches. Switch this lock on for the entire account and not for each room separately. Then somebody who really needs a shop window has to ask, and in this moment a second person looks at it. Old rooms from the time before are not closed by themselves. You have to go and look at those.</p>
<h3>The machine that asks itself who it is</h3>
<p>Each rented computer can ask a certain address, &ldquo;Which keys do I have?&rdquo; and gets an answer. This is practical, since then no key has to be stored in a file. But if somebody from outside gets a program on this computer to ask on their behalf, then they get the answer as well. This is how it was with Capital One.</p>
<p>The new version of this service demands a sort of handshake beforehand, which a program that has been tricked in this way generally cannot perform. At AWS it is called IMDSv2. Demand it for every machine, it is a tick in a box. You already know the trick behind it from the chapter on software design.</p>
{note('A public bucket can be found by automated scanners within hours. Treat any unexpected public storage as an incident, not a to do item.', 'warn')}
''', kw=['S3', 'Block Public Access', 'bucket policy', 'encryption at rest', 'KMS', 'versioning', 'access logs', 'instance metadata service', 'IMDSv2', 'SSRF defence'])

K.lesson('logs', 'Logging and threat detection in the cloud', f'''
<h3>The till roll</h3>
<p>In a small shop everything that is typed into the till is printed on a second roll, inside, behind a flap. The person at the till cannot reach it. In the evening the owner takes it out. It is not that they distrust everybody. But if one evening 200 dollars are missing, then there is something that can be looked at.</p>
<p>In the cloud everything that somebody does goes through one single counter, whether they click on something or a program does it. &ldquo;Create a computer.&rdquo; &ldquo;Delete this storage.&rdquo; This is written down, and every provider has its own name for the roll. The important thing is that it is behind a flap. So the log goes to a separate account, to which not even the administrators of the ordinary one have access. Otherwise the first thing that somebody does is to take out the roll.</p>
{run('trail')}
<h3>Six events, four of them loud</h3>
<p>Asha logs in, normal. The build job stores a file, normal. In between there is the root user, without a second factor. ALERT. This should never happen.</p>
<p>And then <code>old-admin</code>, the role with the two stars from before. It switches off the recording. Immediately after that it creates a key for another user. Read both one after the other. First somebody turns the camera to the wall, and then they have a second key cut for themselves. Even if you throw them out now, they can come back in with this one. So if you find something like this, then always look for the second key.</p>
<p>Finally Ben opens a storage room to the public. Perhaps it is a shop window, perhaps he does not know what he has done. One calls Ben.</p>
<p>Notice how short the list of the loud events is. In an ordinary company a cloud account writes millions of lines a day. Five or six kinds of these are worth getting up for. Begin with these, before you think about anything more clever.</p>
{attck([['T1078.004', 'Valid accounts: cloud accounts', 'MFA, sign in alerts, unused account removal'],
        ['T1562.008', 'Disable or modify cloud logs', 'Alert on StopLogging and similar, separate log account'],
        ['T1530', 'Data from cloud storage', 'Block public access, access logs, data access alerts']])}
''', kw=['CloudTrail', 'Azure Activity Log', 'Cloud Audit Logs', 'GuardDuty', 'Defender for Cloud', 'Security Command Center', 'log account', 'T1078.004', 'T1562.008', 'T1530'])

K.lesson('posture', 'Posture management: scanning for mistakes every day', f'''
<h3>Brushing teeth</h3>
<p>One can go to the dentist once a year, and they find everything that has gone wrong in twelve months. Or one brushes one&rsquo;s teeth every day for two minutes. The two do not replace each other, but whoever only does the first will have expensive appointments.</p>
<p>In the cloud something changes every day. Somebody creates a computer, tries something out, opens a gate for a moment. A check once a year finds what has been open for eleven months. So one lets a program go through all the settings every night and compare them with a list. This is called posture management. The lists have been put together by experts, the best known ones come from the CIS, and there are free tools, Prowler for example.</p>
{run('posture')}
<h3>77 percent of what</h3>
<p>46 out of 60 checks passed, 77 percent. That sounds like a satisfactory mark at school. But a percentage treats all of the checks alike, and they are not alike. An open storeroom with passports and a missing label on a test computer both count as one.</p>
<p>This is why the program calculates points as well. The two critical findings weigh more than five minor ones together. So the order of work does not come from the list but from the weight. In the first week it is better to close two critical ones and remain at 80 percent than to stick on ten labels and shine with 93.</p>
{show('A first day baseline for a new cloud account', LANDING, {1: 'The most powerful account. A security key, and locked away.', 3: 'A separate log account means an intruder cannot erase their tracks.', 6: 'Blocks credential theft through the metadata service.', 7: 'Surprise bills are often the first sign of stolen keys.'}, 'text')}
<h3>The first day</h3>
<p>The show box is a list for a new account, and it is short enough for one morning. Line 1 locks away the root user. Line 3 creates the separate account for the logs, that is the flap on the till. Line 6 demands the handshake for the keys. And line 7 seems not to belong here: an alert for the bill.</p>
<p>It is one of the best alarm systems there is. If somebody has stolen your key, then very often they rent the most expensive computers for calculating cryptocurrency, on your account. On Friday evening the bill is at 12 dollars. On Saturday morning it is at 900. No other bell rings so reliably.</p>
<h3>Before it is built</h3>
<p>It is even better if the mistake never comes into being. Many teams no longer click their cloud together but write it down in files, with Terraform for example. Then one can check these files like a program, before anything has been built. &ldquo;This storage is going to be public. Are you sure?&rdquo; That is like the architect noticing on the plan that the bathroom has no door, and not the bricklayer.</p>
''', kw=['CSPM', 'CIS Benchmarks', 'Prowler', 'ScoutSuite', 'posture score', 'infrastructure as code', 'Terraform', 'Checkov', 'baseline', 'landing zone'])

K.lesson('setup', 'Setting it up: a safe personal cloud lab', f'''
<h3>A small room of your own</h3>
{setup('Practise cloud defence without big bills', [
    ['Account', 'Create a free tier account on one provider. Turn on MFA with an app or key for the root user straight away.'],
    ['Budget', 'Set a budget alert of a small amount (for example 5 dollars) before anything else.'],
    ['Users', 'Set up single sign on or one admin role for daily use. Never use root day to day.'],
    ['Logs', 'Turn on the audit log trail and the threat detection free trial.'],
    ['Scan', 'Install Prowler with <code>pip install prowler</code> and run <code>prowler aws</code> (or azure or gcp) against your own account only.'],
    ['Clean up', 'Delete every resource after each session, and check the bill the next day.']])}
<p>Do the first two points before you try out anything else, and really in this order. Almost everybody who has had a nasty surprise with the bill had wanted to set up the budget alert &ldquo;later&rdquo;. And do not store the keys of your account in a program that you then put online. There are people who do nothing all day but search public code for them, and it takes them minutes.</p>
{lab('In your own free account, create a private bucket, run Prowler, and fix every critical and high finding it reports for that account. Write down each finding, the fix, and the CIS control it maps to.')}
<h3>What one learns by it</h3>
<p>When you let the scanner run over your nearly empty account for the first time, you will find 30 to 60 findings. In an account in which there is nothing! That is a useful shock. The default settings are made so that everything works at once, and not so that everything is closed. Whoever has gone through this once in a small account knows what is waiting for them in a large one.</p>
''', kw=['setup', 'free tier', 'budget alert', 'MFA', 'Prowler', 'pip install prowler', 'lab', 'clean up'])

K.lesson('teams', 'Red, Blue and Purple in the cloud', f'''
<h3>A bucket that is opened on purpose</h3>
{teams('With written permission from the account owner and within the provider’s published testing rules, reviews cloud configuration and permissions for paths to sensitive data.',
       'Owns the baseline, IAM, logging, threat detection and posture scans, and responds to cloud alerts.',
       'Runs agreed, harmless actions such as creating a test key or making a test bucket public in a sandbox account, and checks each alert fires.')}
<p>A good exercise in a separate test account. At ten o&rsquo;clock Purple creates a storage area with one file in it, &ldquo;hello.txt&rdquo;, and makes it public. Then everybody waits.</p>
<p>After six minutes it is in the log. After 40 minutes nothing has rung. The nightly scan would have found it, but it does not run until two. So a rule is written that reacts to this one event and closes the storage again by itself. On the second attempt it was open for 50 seconds. Then somebody says, &ldquo;And what about the website?&rdquo; and the rule gets a list of exceptions with precisely two names on it.</p>
<p>Fourteen hours have become 50 seconds. Nobody had to be an expert for it, only somebody who opened the curtain on purpose and looked at the clock.</p>
{detect('Cloud warning signs', [
    ['Root or global admin sign in', 'Audit log', 'Confirm with the owner, review what was done'],
    ['Logging stopped or changed', 'Audit log', 'Re-enable, treat as an incident'],
    ['Storage made public', 'Audit log, posture scan', 'Revert, check access logs for downloads'],
    ['Sudden spike in compute spend', 'Billing alerts', 'Look for crypto mining, rotate keys'],
    ['Sign in from a new country without MFA', 'Identity logs', 'Block, reset, enforce MFA']])}
''', kw=['red team', 'blue team', 'purple team', 'cloud testing rules', 'alerts'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>MFA on cloud accounts, no public buckets, delete what you do not use.</p>',
    '<p>Shared responsibility, IAM roles, least privilege, audit logs, posture scans.</p>',
    '<p>SSO, OIDC for pipelines, IMDSv2, separate log accounts, threat detection tuning, IaC scanning.</p>',
    '<p>Multi account guard rails, organisation policies, cloud incident response, multi cloud governance.</p>')}
{grow('Explain shared responsibility.', 'Audit and fix a cloud account.', 'Design guard rails for a whole organisation.')}
<h3>What does an open key cost</h3>
<p>Somebody finds a key with a star. They start 50 large computers with graphics cards, each costs 4 dollars an hour.</p>
{f"Overnight, 10 hours: {50*4*10:,} dollars. Over a long weekend, 72 hours: {50*4*72:,} dollars"}
<p>Now calculate the same with a role that is only valid for an hour and may not start any computers. Zero dollars, because the attempt already fails. And with a budget alert at 50 dollars, in the worst case the thing is noticed after a quarter of an hour.</p>
<p>All three protections together, short passes, no stars and a bell on the bill, cost nothing except for one afternoon. In hardly any other area is the relationship between the work and the damage that has been avoided so clear.</p>
<h3>A second example: the shared workshop in Medellín</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a former textile factory in Medellín there is a workshop that belongs to nobody and to everybody. 60 people pay a monthly fee and get a key card, a cupboard, and may use the machines. Valentina Restrepo runs it.</p>
<p>The building is well looked after. The owner of the factory has cameras and a porter. &ldquo;In four years nobody has broken in,&rdquo; says Valentina. &ldquo;And in the first year eleven things disappeared all the same.&rdquo;</p>
<p>She sat down and went through the eleven. A drill was gone because its owner&rsquo;s cupboard had no lock at all. She had thought that the building was guarded. Three things disappeared with a card that still worked and belonged to somebody who had moved to Bogotá in the spring. A set of chisels had simply been lying in the shop window, where the members show finished pieces. Somebody had needed space.</p>
<p>So the porter was not the problem. On a wooden board at the entrance there now stand two lists. On the left, &ldquo;The house looks after&rdquo;: roof, electricity, front door, fire. On the right, &ldquo;You look after&rdquo;: your cupboard, your card, what you put in the window, whom you bring along. Every new member reads both aloud. Some of them laugh. &ldquo;They all remember it,&rdquo; says Valentina.</p>
<p>The cards used to open everything, that was simpler. Now somebody who has booked the sewing machines gets a card that opens the sewing room, for one day. At midnight it is a piece of plastic. Whoever wants to have the big saw has to have done the course, and that is noted on the card. Valentina has her own card that opens everything. It lies in the porter&rsquo;s safe in an envelope, and she herself uses an ordinary one like everybody else.</p>
<p>Every evening before she goes home, she walks round once with a slip of paper with twelve points on it. Is anything in the window that does not belong there? Is a cupboard open? Is the compressor off? It takes six minutes. On most evenings there is nothing.</p>
<p>One evening the electricity meter caught her eye. It was turning faster than usual, although nobody was there. In the back room, behind a curtain, somebody had plugged in eleven small computers that were calculating something for him. He was a member, a friendly one, and he had thought that it would not bother anybody. &ldquo;I found him by the bill,&rdquo; says Valentina. Since then the electricity meter has been point number one on the slip.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The large providers are safe, so we are safe as well.&rdquo; They are safer than almost any cellar. But they do what you tell them to do. If you say, &ldquo;Show this to everybody,&rdquo; then they will show it to everybody, quickly, reliably and all over the world. In the hall with the rented rooms the night watchman does not come past your padlock and shake it. That is your walk, every evening, with a slip of paper.</p>
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>You are already a tenant in the cloud, probably in several places. Take the one where your photographs are, or your documents. Look for the list of what you have shared. Almost every service has one, under &ldquo;Shared&rdquo; or &ldquo;Links&rdquo;. Go through it. You will probably find something that you showed to somebody for a holiday or a party four years ago and that is still open.</p>
<p>Then go to the list of devices that are logged in. Is there a telephone that you sold long ago? Log it out. With this you have checked a public storage area and an old key, the two most important things in this chapter, and it took ten minutes.</p>
{recap([
    '<b>Why</b>: most cloud breaches are customer misconfigurations. Capital One 2019, Toyota 2023, Snowflake 2024.',
    '<b>Shared responsibility</b>: data, devices and accounts are always yours, the rest depends on IaaS, PaaS or SaaS.',
    '<b>Identity</b>: SSO with MFA, roles, short lived credentials, least privilege, locked root.',
    '<b>Data</b>: block public access, encryption, versioning, access logs, IMDSv2.',
    '<b>Detect</b>: audit logs to a separate account, threat detection, alerts on root, logging changes and public storage.',
    '<b>Posture</b>: CIS Benchmarks, Prowler or ScoutSuite, IaC checks, critical first.'],
    'Cloud 1.2: container and Kubernetes defence.')}
{files('Two tasks: a wildcard permission finder and an access key reviewer.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In the cloud, who is always responsible for your data?', ['The provider', 'You, the customer', 'Nobody', 'The government'], 1, 'Always yours.', 'In IaaS, PaaS and SaaS.')
K.quiz('e', 'What should protect the root or global admin account?', ['A shared password', 'MFA with a security key, used only in emergencies', 'Nothing', 'An access key in a file'], 1, 'Locked away.', 'Daily work uses roles.')
K.quiz('e', 'What is a common cause of cloud data leaks?', ['Broken hardware', 'Storage buckets left public by mistake', 'Slow internet', 'Old laptops'], 1, 'Misconfiguration.', 'Block public access by default.')
K.quiz('e', 'Why set a budget alert in a cloud lab?', ['For fun', 'To notice unexpected costs, such as stolen keys used for mining', 'To speed it up', 'It is required'], 1, 'Surprise bills.', 'Often the first warning sign.')
K.quiz('m', 'What is least privilege?', ['Giving everyone admin', 'Giving each identity only the permissions it needs', 'Removing all logs', 'Using one shared account'], 1, 'Only what is needed.', 'Remove unused rights regularly.')
K.quiz('m', 'Why prefer roles and OIDC over long lived access keys for pipelines?', ['Keys are faster', 'Short lived credentials expire, so a leak is far less useful', 'Roles cost more', 'Keys are not allowed'], 1, 'Short lived.', 'Nothing to leak in a file.')
K.quiz('m', 'What does IMDSv2 add?', ['Faster disks', 'A session token before metadata can be read', 'Free storage', 'A firewall'], 1, 'Token first.', 'Blocks simple credential theft tricks.')
K.quiz('m', 'Why send audit logs to a separate account?', ['It is cheaper', 'So an intruder with admin rights cannot delete them', 'For speed', 'To share with the public'], 1, 'Tamper resistance.', 'Alert on logging changes too.')
K.quiz('m', 'What does CSPM mean?', ['Cloud security posture management', 'Central server patch manager', 'Customer support portal', 'Cloud storage price model'], 0, 'Posture.', 'Continuous scans against a benchmark.')
K.quiz('h', 'In SaaS, which layers stay fully with the customer?', ['None', 'Data, devices and accounts', 'Only the operating system', 'Physical hosts'], 1, 'Top three.', 'Identity setup is shared.')
K.quiz('h', 'What made the 2024 Snowflake customer incidents possible?', ['A flaw in Snowflake’s datacenter', 'Stolen passwords used on accounts without MFA', 'A broken disk', 'An expired certificate'], 1, 'No MFA.', 'Credentials came from info stealing malware.')
K.quiz('h', 'Which ATT&CK technique covers turning off cloud logs?', ['T1530', 'T1562.008', 'T1078.004', 'T1110'], 1, 'Impair defences.', 'Always alert on it.')
K.quiz('x', 'What changed for new S3 buckets in April 2023?', ['They became public', 'Block Public Access is on by default', 'Encryption was removed', 'They became free'], 1, 'Safe default.', 'Keep it on at account level.')
K.quiz('x', 'Why check Terraform files before deployment?', ['To save money only', 'So misconfigurations are caught before they reach the cloud', 'Terraform requires it', 'For speed'], 1, 'Shift left.', 'Tools like Checkov scan IaC.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'In IaaS, the customer fully owns 6 of 8 layers. How many are not fully the customer’s?', '2', '8 &minus; 6.', ['Total layers: 8.', 'Fully customer: 6.', eq('2 (one shared, one provider)')], check=2)
K.calc('e', 'An access key is 120 days old and the policy says rotate at 90. How many days overdue?', '30', '120 &minus; 90.', ['Age 120.', 'Limit 90.', eq('30 days')], check=30)
K.calc('e', '3 of 20 buckets are public by mistake. What percent is that?', '15', '3 / 20 &times; 100.', ['3 / 20 = 0.15.', '&times; 100.', eq('15%')], check=15)
K.calc('m', 'Capital One: about 100 million people in the US and 6 million in Canada. Total in millions?', '106', '100 + 6.', ['US: 100.', 'Canada: 6.', eq('106 million')], check=106)
K.calc('m', 'A scan passes 45 of 60 checks. What percent passed?', '75', '45 / 60 &times; 100.', ['45 / 60 = 0.75.', '&times; 100.', eq('75%')], check=75)
K.calc('m', 'Weights: critical 10, high 5, low 1. Failed: 2 critical, 3 high, 5 low. Total risk points?', '40', '2&times;10 + 3&times;5 + 5&times;1.', ['20 + 15 + 5.', 'Add.', eq('40 points')], check=40)
K.calc('h', 'An IMDSv2 token can live at most 21,600 seconds. How many hours is that?', '6', '21,600 / 3,600.', ['One hour = 3,600 s.', 'Divide.', eq('6 hours')], check=6)
K.calc('h', '40 access keys are each rotated 4 times a year. How many rotations per year, and why are roles better?', '160', '40 &times; 4.', ['40 keys.', '&times; 4.', eq('160 rotations, all avoided by short lived role credentials')], check=160)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('wildcards', 'e', 'A wildcard permission finder',
         '<p>Write <code>risky(statements)</code>. Each statement is (action, resource). Return the list of actions where the action is <code>"*"</code>, ends with <code>":*"</code>, or the resource is <code>"*"</code>, in the same order, without repeats.</p>',
         '''
def risky(statements):
    # your code here
    pass
''', [('risky([("s3:GetObject", "arn:x"), ("*", "*")])', ['*']), ('risky([("iam:*", "arn:y"), ("s3:GetObject", "*")])', ['iam:*', 's3:GetObject']), ('risky([])', [])],
         '''
def risky(statements):
    out = []
    for action, resource in statements:
        if (action == "*" or action.endswith(":*") or resource == "*") and action not in out:
            out.append(action)
    return out
''', 'Check the three conditions with or, and skip actions already in the list.', '<p>Wildcards are the first thing every cloud review looks for.</p>')
K.assign('keyreview', 'm', 'An access key reviewer',
         '<p>Write <code>review(age, unused)</code> for one key, both in days. Return <code>"disable"</code> if unused for more than 45 days, else <code>"rotate"</code> if older than 90 days, else <code>"ok"</code>.</p>',
         '''
def review(age, unused):
    # your code here
    pass
''', [('review(400, 1)', 'rotate'), ('review(210, 160)', 'disable'), ('review(35, 2)', 'ok'), ('review(90, 45)', 'ok')],
         '''
def review(age, unused):
    if unused > 45:
        return "disable"
    if age > 90:
        return "rotate"
    return "ok"
''', 'Check unused first, because a key nobody uses should be switched off, not rotated.', '<p>Unused keys are pure risk with no benefit.</p>')

K.must('Why', 'Most cloud breaches are customer misconfigurations. Capital One 2019, Toyota 2023, Snowflake 2024.')
K.must('Shared responsibility', 'Data, devices and accounts are always the customer’s. The rest depends on IaaS, PaaS or SaaS.')
K.must('Identity', 'SSO with MFA, roles, OIDC and short lived credentials, least privilege, locked root with a security key.')
K.must('Data and logs', 'Block public access, encryption, versioning, IMDSv2. Audit logs to a separate account, threat detection, key alerts.')
K.must('Posture', 'CIS Benchmarks, Prowler or ScoutSuite, IaC scanning, fix critical first, budget alerts.')

T = K.topic(
    slug='eh-cloud', topic='eh-cloud', step=(1, 'Cloud and containers', 'eh-c1', 'Defending cloud accounts, containers and Kubernetes clusters.', 'Cloud, devices and crypto'),
    title='Cloud defence: shared responsibility, IAM, storage, logging and posture', short='Cloud defence', badge='1.1', minutes=80,
    lead='How defenders secure public cloud accounts: who owns which layer, identity and least privilege, safe storage and the metadata service, audit logs and threat detection, and continuous posture scanning.',
    desc='cloud security, shared responsibility, IaaS, PaaS, SaaS, IAM, least privilege, SSO, OIDC, access keys, S3 Block Public Access, IMDSv2, CloudTrail, GuardDuty, Defender for Cloud, CSPM, CIS Benchmarks, Prowler, ScoutSuite, Capital One, Snowflake, Toyota',
    summary='Why cloud defence is about configuration, shared responsibility, IAM, storage and metadata, logging, posture, a lab and team roles.',
    keywords=['cloud security', 'shared responsibility', 'IAM', 'CSPM', 'Prowler', 'IMDSv2'],
    recap='<p>Know who owns each layer, sign in with SSO and MFA, grant least privilege, block public storage, log to a separate account, and scan posture every week.</p>',
    added='2026-12-02')
