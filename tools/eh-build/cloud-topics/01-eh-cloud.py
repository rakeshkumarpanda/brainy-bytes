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
{talk('The big cloud providers spend enormous sums securing their buildings, hardware and core services, and breaches of that layer are rare. Most cloud incidents happen one layer up, in settings the customer controls: a storage bucket left public, a password without MFA, a permission much wider than needed. In 2019, Capital One lost data about roughly 100 million people in the US and 6 million in Canada after a misconfigured web application firewall let an outsider ask the cloud metadata service for credentials. A US regulator fined the bank 80 million dollars. In 2023, Toyota said a cloud setting had exposed vehicle data of about 2.15 million customers for around ten years. In 2024, attackers used passwords stolen by malware to sign in to Snowflake customer accounts that had no MFA, and around 165 organisations were told they might be affected. None of these needed a flaw in the cloud itself.')}
{risk('In the cloud, one wrong setting can expose data to the whole internet in seconds, and stolen keys work from anywhere in the world.')}
{wwh('Cloud defence is securing what you build and configure in a public cloud: identities, permissions, storage, networks, logs and workloads.',
     'The customer side of shared responsibility is where nearly all cloud breaches happen, and it is fully in your hands.',
     'Know who owns each layer, use SSO and MFA, grant least privilege, block public storage by default, turn on audit logs and threat detection, and scan posture continuously.')}
{viz('ehcloud')}
''', kw=['cloud security', 'shared responsibility', 'misconfiguration', 'Capital One', 'Toyota', 'Snowflake', 'MFA', 'IaaS', 'PaaS', 'SaaS'])

K.lesson('identity', 'Identity is the new perimeter: IAM and least privilege', f'''
{talk('In the cloud, anyone with the right credentials can reach your resources from anywhere, so identity matters more than network location. Good practice is the same across AWS, Azure and Google Cloud. People sign in through single sign on with MFA and take on roles, rather than having separate users with passwords and keys. Programs and pipelines use roles and short lived credentials, for example through OIDC federation from GitHub Actions, instead of long lived access keys stored in files. Each role gets only the permissions it needs, and tools such as IAM Access Analyzer or Azure’s permissions reports show unused rights you can remove. The root or global admin account is locked away with a security key and used only in emergencies.')}
{run('iam')}
{run('keys')}
{table(['Idea', 'AWS', 'Azure', 'Google Cloud'], [
    ['Single sign on', 'IAM Identity Center', 'Entra ID', 'Cloud Identity or Workspace'],
    ['Roles for workloads', 'IAM roles', 'Managed identities', 'Service accounts with workload identity'],
    ['Find unused access', 'IAM Access Analyzer', 'Entra permissions reports', 'IAM Recommender'],
    ['Guard rails for all accounts', 'Service control policies', 'Azure Policy', 'Organization policies']])}
''', kw=['IAM', 'least privilege', 'SSO', 'roles', 'OIDC federation', 'access keys', 'root account', 'IAM Access Analyzer', 'managed identities', 'service accounts', 'SCP', 'Azure Policy'])

K.lesson('data', 'Storage, encryption and the metadata service', f'''
{talk('Storage buckets are the classic cloud leak. Since April 2023, AWS turns on Block Public Access for new S3 buckets by default, and Azure and Google offer similar settings, so the safe step is to keep that on at account level and allow public access only for buckets that are meant to be public, such as a website. Encrypt data at rest with keys you control where needed, turn on versioning so deleted or overwritten files can be recovered, and keep access logs. Virtual machines can ask a special address, the instance metadata service, for their own temporary credentials. Version 2 of AWS’s service, IMDSv2, requires a session token first, which blocks the simple tricks used in the Capital One breach. Require it on every machine.')}
{run('buckets')}
{note('A public bucket can be found by automated scanners within hours. Treat any unexpected public storage as an incident, not a to do item.', 'warn')}
''', kw=['S3', 'Block Public Access', 'bucket policy', 'encryption at rest', 'KMS', 'versioning', 'access logs', 'instance metadata service', 'IMDSv2', 'SSRF defence'])

K.lesson('logs', 'Logging and threat detection in the cloud', f'''
{talk('Every cloud records who did what through its management interface: AWS CloudTrail, Azure Activity Log and Entra sign in logs, and Google Cloud Audit Logs. Turn them on everywhere and send them to a separate, locked account, so an intruder with admin rights cannot delete their tracks. Add the provider’s threat detection service, which watches these logs and network flow data for known bad patterns, such as access from anonymising networks or sudden crypto mining. The events that deserve alerts are small in number and high in value: root use, sign in without MFA, logging turned off, new keys for other users, and storage made public.')}
{run('trail')}
{attck([['T1078.004', 'Valid accounts: cloud accounts', 'MFA, sign in alerts, unused account removal'],
        ['T1562.008', 'Disable or modify cloud logs', 'Alert on StopLogging and similar, separate log account'],
        ['T1530', 'Data from cloud storage', 'Block public access, access logs, data access alerts']])}
''', kw=['CloudTrail', 'Azure Activity Log', 'Cloud Audit Logs', 'GuardDuty', 'Defender for Cloud', 'Security Command Center', 'log account', 'T1078.004', 'T1562.008', 'T1530'])

K.lesson('posture', 'Posture management: scanning for mistakes every day', f'''
{talk('Cloud settings change constantly, so a check once a year is not enough. Cloud security posture management, CSPM, means scanning every account regularly against a standard such as the CIS Foundations Benchmarks and fixing what fails, most severe first. Open source tools such as Prowler and ScoutSuite do this for free, and each provider has its own service. The best teams also check infrastructure as code, such as Terraform files, before it is deployed, so mistakes never reach the cloud at all.')}
{run('posture')}
{show('A first day baseline for a new cloud account', LANDING, {1: 'The most powerful account. A security key, and locked away.', 3: 'A separate log account means an intruder cannot erase their tracks.', 6: 'Blocks credential theft through the metadata service.', 7: 'Surprise bills are often the first sign of stolen keys.'}, 'text')}
''', kw=['CSPM', 'CIS Benchmarks', 'Prowler', 'ScoutSuite', 'posture score', 'infrastructure as code', 'Terraform', 'Checkov', 'baseline', 'landing zone'])

K.lesson('setup', 'Setting it up: a safe personal cloud lab', f'''
{setup('Practise cloud defence without big bills', [
    ['Account', 'Create a free tier account on one provider. Turn on MFA with an app or key for the root user straight away.'],
    ['Budget', 'Set a budget alert of a small amount (for example 5 dollars) before anything else.'],
    ['Users', 'Set up single sign on or one admin role for daily use. Never use root day to day.'],
    ['Logs', 'Turn on the audit log trail and the threat detection free trial.'],
    ['Scan', 'Install Prowler with <code>pip install prowler</code> and run <code>prowler aws</code> (or azure or gcp) against your own account only.'],
    ['Clean up', 'Delete every resource after each session, and check the bill the next day.']])}
{lab('In your own free account, create a private bucket, run Prowler, and fix every critical and high finding it reports for that account. Write down each finding, the fix, and the CIS control it maps to.')}
''', kw=['setup', 'free tier', 'budget alert', 'MFA', 'Prowler', 'pip install prowler', 'lab', 'clean up'])

K.lesson('teams', 'Red, Blue and Purple in the cloud', f'''
{teams('With written permission from the account owner and within the provider’s published testing rules, reviews cloud configuration and permissions for paths to sensitive data.',
       'Owns the baseline, IAM, logging, threat detection and posture scans, and responds to cloud alerts.',
       'Runs agreed, harmless actions such as creating a test key or making a test bucket public in a sandbox account, and checks each alert fires.')}
{detect('Cloud warning signs', [
    ['Root or global admin sign in', 'Audit log', 'Confirm with the owner, review what was done'],
    ['Logging stopped or changed', 'Audit log', 'Re-enable, treat as an incident'],
    ['Storage made public', 'Audit log, posture scan', 'Revert, check access logs for downloads'],
    ['Sudden spike in compute spend', 'Billing alerts', 'Look for crypto mining, rotate keys'],
    ['Sign in from a new country without MFA', 'Identity logs', 'Block, reset, enforce MFA']])}
''', kw=['red team', 'blue team', 'purple team', 'cloud testing rules', 'alerts'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner turns on MFA and never shares cloud passwords. A student explains shared responsibility and audits a lab account with Prowler. A professional builds secure baselines, IAM and detection for real accounts. An expert designs organisation wide cloud guard rails across many accounts and providers.')}
{ladder(
    '<p>MFA on cloud accounts, no public buckets, delete what you do not use.</p>',
    '<p>Shared responsibility, IAM roles, least privilege, audit logs, posture scans.</p>',
    '<p>SSO, OIDC for pipelines, IMDSv2, separate log accounts, threat detection tuning, IaC scanning.</p>',
    '<p>Multi account guard rails, organisation policies, cloud incident response, multi cloud governance.</p>')}
{grow('Explain shared responsibility.', 'Audit and fix a cloud account.', 'Design guard rails for a whole organisation.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
