# Security Operations 2.2: cloud security. Checked against the AWS, Microsoft Azure and Google Cloud shared responsibility
# pages, the AWS IAM policy evaluation logic documentation, AWS documentation on IMDSv2, AWS KMS envelope encryption,
# NIST SP 800-145 (definition of cloud computing), NIST SP 800-38D (GCM nonce limits), the CIS Benchmarks for cloud
# providers, the CSA Cloud Controls Matrix, the US Senate and court records on the Capital One breach (2019), the US Cyber
# Safety Review Board report on the Microsoft Storm-0558 intrusion (2024), Mandiant's report on the Snowflake customer
# account campaign UNC5537 (2024), and Gartner's 2019 statement on customer caused cloud failures.
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, safe, attack

chapter('cy-cloud')
K = Kit()

K.code('iam_eval', r'''
# How a cloud IAM policy decides, in the AWS order: an explicit Deny wins, then any Allow, otherwise Deny.
from fnmatch import fnmatch          # lets "*" match anything, like policy wildcards

policy = [
    {"effect": "Allow", "action": "s3:GetObject", "resource": "reports-bucket/*"},
    {"effect": "Allow", "action": "s3:PutObject", "resource": "reports-bucket/uploads/*"},
    {"effect": "Deny", "action": "s3:*", "resource": "reports-bucket/payroll/*"},
]

def decide(action, resource):
    matching = [s for s in policy if fnmatch(action, s["action"]) and fnmatch(resource, s["resource"])]
    if any(s["effect"] == "Deny" for s in matching):
        return "DENY (explicit)"
    if any(s["effect"] == "Allow" for s in matching):
        return "ALLOW"
    return "DENY (default, nothing allows it)"

requests = [
    ("s3:GetObject", "reports-bucket/q3.pdf"),
    ("s3:PutObject", "reports-bucket/uploads/a.csv"),
    ("s3:GetObject", "reports-bucket/payroll/nov.xlsx"),
    ("s3:DeleteObject", "reports-bucket/q3.pdf"),
]
for action, resource in requests:
    print(f"{action:16} {resource:34} {decide(action, resource)}")
''')

K.code('cspm_audit', r'''
# A tiny cloud security posture check (CSPM): read the settings and flag the classic mistakes
config = {
    "buckets": [
        {"name": "web-assets", "public_read": True, "encrypted": True, "purpose": "public website images"},
        {"name": "customer-exports", "public_read": True, "encrypted": False, "purpose": "CSV exports"},
        {"name": "backups", "public_read": False, "encrypted": True, "purpose": "nightly backups"},
    ],
    "firewall_rules": [
        {"name": "web", "port": 443, "source": "0.0.0.0/0"},
        {"name": "ssh-anywhere", "port": 22, "source": "0.0.0.0/0"},
        {"name": "db", "port": 5432, "source": "10.0.0.0/16"},
    ],
    "root_account_mfa": False,
    "audit_logging": True,
}

findings = []
for b in config["buckets"]:
    if b["public_read"] and "public" not in b["purpose"]:
        findings.append(("HIGH", f"bucket {b['name']} is public but holds {b['purpose']}"))
    if not b["encrypted"]:
        findings.append(("MEDIUM", f"bucket {b['name']} is not encrypted at rest"))
for r in config["firewall_rules"]:
    if r["source"] == "0.0.0.0/0" and r["port"] in (22, 3389, 5432, 3306):
        findings.append(("HIGH", f"rule {r['name']} opens admin or database port {r['port']} to the whole internet"))
if not config["root_account_mfa"]:
    findings.append(("CRITICAL", "root account has no MFA"))
if not config["audit_logging"]:
    findings.append(("HIGH", "audit logging is off"))

order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2}
for level, text in sorted(findings, key=lambda f: order[f[0]]):
    print(f"{level:8} {text}")
checks = len(config["buckets"]) * 2 + len(config["firewall_rules"]) + 2
print(f"\n{checks - len(findings)} of {checks} checks pass")
''')

K.code('envelope', r'''
# Envelope encryption, the way a cloud KMS does it. A toy cipher built from SHA-256 keeps it to the
# standard library. Real systems use AES-256-GCM. Never use this toy for real data.
import hashlib
import os

def keystream_xor(key, data):
    out = bytearray()
    counter = 0
    while len(out) < len(data):
        out += hashlib.sha256(key + counter.to_bytes(8, "big")).digest()
        counter += 1
    return bytes(a ^ b for a, b in zip(data, out))

MASTER_V1 = os.urandom(32)               # lives only inside the KMS hardware
file_data = b"Payroll November: 214 staff, total 1,93,40,000 rupees"

data_key = os.urandom(32)                         # 1. KMS makes a fresh data key
locked_key = keystream_xor(MASTER_V1, data_key)   #    and also returns it locked with the master key
cipher = keystream_xor(data_key, file_data)       # 2. encrypt the file with the plain data key
del data_key                                      # 3. forget the plain key, store cipher + locked_key
print("stored file  :", cipher[:24].hex(), "...")
print("stored key   :", locked_key[:12].hex(), "... (locked)")

# reading: ask KMS (which checks permission and logs the call) to unlock the data key
plain_key = keystream_xor(MASTER_V1, locked_key)
print("decrypted    :", keystream_xor(plain_key, cipher).decode())

# rotating the master key: only the 32 byte data key is re-locked, not the file
MASTER_V2 = os.urandom(32)
locked_key = keystream_xor(MASTER_V2, keystream_xor(MASTER_V1, locked_key))
print("after rotation the file bytes are unchanged, and it still opens:",
      keystream_xor(keystream_xor(MASTER_V2, locked_key), cipher) == file_data)
''', long=True)

K.code('least_privilege', r'''
# Least privilege from evidence: compare what a role is granted with what the audit log shows it used
granted = {"s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListAllMyBuckets", "ec2:RunInstances",
           "ec2:TerminateInstances", "iam:CreateUser", "iam:AttachUserPolicy", "kms:Decrypt", "sqs:SendMessage"}

# 90 days of audit log events for this role (action names only)
used_log = ["s3:GetObject"] * 4200 + ["s3:PutObject"] * 830 + ["kms:Decrypt"] * 4200 + ["sqs:SendMessage"] * 90

used = set(used_log)
unused = sorted(granted - used)
print(f"granted {len(granted)} actions, used {len(used)} in 90 days")
print("never used:", ", ".join(unused))
print(f"{len(unused) / len(granted) * 100:.0f}% of the permissions could be removed")

risky = [a for a in unused if a.startswith("iam:") or a.endswith("Terminate" + "Instances")]
print("most dangerous unused ones:", ", ".join(risky))
print("\nSuggested policy actions:", sorted(used))
''')

K.code('cidr_exposure', r'''
# How many addresses can reach our admin ports? Overlapping rules must not be counted twice.
import ipaddress

rules = [
    ("10.0.0.0/24", 22),          # office network may use SSH
    ("10.0.0.128/25", 22),        # a second rule that overlaps the first
    ("203.0.113.0/28", 3389),     # a partner may use Remote Desktop
    ("0.0.0.0/0", 443),           # the website is public, which is fine
]
ADMIN_PORTS = {22, 3389}

admin_nets = [ipaddress.ip_network(cidr) for cidr, port in rules if port in ADMIN_PORTS]
for net in admin_nets:
    print(f"{str(net):16} {net.num_addresses:6} addresses")
merged = list(ipaddress.collapse_addresses(admin_nets))
total = sum(n.num_addresses for n in merged)
print(f"\nafter merging overlaps: {[str(n) for n in merged]} = {total} addresses can reach admin ports")
print(f"if someone writes 0.0.0.0/0 for SSH: {ipaddress.ip_network('0.0.0.0/0').num_addresses} addresses")
''')

K.code('iac_scan', r'''
# Scanning infrastructure as code before it is deployed (the idea behind Checkov, tfsec and KICS)
TERRAFORM = """
resource "aws_s3_bucket_public_access_block" "exports" {
  block_public_acls   = false
  block_public_policy = false
}
resource "aws_security_group_rule" "ssh" {
  type        = "ingress"
  from_port   = 22
  cidr_blocks = ["0.0.0.0/0"]
}
resource "aws_db_instance" "main" {
  storage_encrypted = false
  publicly_accessible = true
}
resource "aws_instance" "web" {
  metadata_options { http_tokens = "optional" }
}
"""

RULES = [
    ("block_public_acls   = false", "S3 public access block is off"),
    ('cidr_blocks = ["0.0.0.0/0"]', "a rule allows the whole internet"),
    ("storage_encrypted = false", "database storage not encrypted"),
    ("publicly_accessible = true", "database reachable from the internet"),
    ('http_tokens = "optional"', "IMDSv2 not required on the instance"),
]

for number, line in enumerate(TERRAFORM.strip().splitlines(), start=1):
    for pattern, message in RULES:
        if pattern in line:
            print(f"line {number:2}: {message}")
print("\nFix these in the pull request, before anything reaches the cloud. That is shifting cloud security left.")
''')

K.lesson('idea', 'What cloud security is, and the shared responsibility model', f'''
<h3>A stall in the market hall</h3>
<p>You can sell cheese in two ways. You build a shop: walls, roof, electricity, a lock, a man who shovels snow. Or you rent a stall in the market hall. Then all of that is there. There is a guard at the gate, the roof is tight, the cold room is running. You come in the morning with your cheese.</p>
<p>One day the cash box of a stall is missing. The owner goes to the guard and shouts. The guard says: &ldquo;I was at the gate all night. The hall was locked. Your cash box was on the counter, and it was open.&rdquo;</p>
<p>Renting computers from Amazon, Microsoft or Google instead of buying them is called cloud computing. The market hall is very well guarded, better than any shop you could build. But the cash box is yours.</p>
{wwh('<b>Cloud security</b> is protecting the data, accounts and services you run on a provider’s platform, under a shared responsibility model.',
     'The cloud is easy to set up and easy to set up wrong. One public storage bucket or one account without MFA can expose millions of records in minutes.',
     'Know your side of the shared model, lock down identities with least privilege and MFA, encrypt with managed keys, scan settings and code continuously, and log every action.')}
<h3>Where exactly does the line run?</h3>
<p>It depends on what you rent. If you rent only the empty stall, you bring the counter, the scales and the fridge yourself. If you rent a stall that is fully set up, you bring only the cheese. And you can also simply have a cheese platter delivered.</p>
<p>In the cloud that is called IaaS, PaaS and SaaS: rented machines, a rented platform, finished software.</p>
{table(['Model', 'You manage', 'Provider manages', 'Example'], [
    ['IaaS', 'Data, accounts, apps, OS, network settings', 'Hypervisor, hardware, buildings', 'AWS EC2, Azure Virtual Machines'],
    ['PaaS', 'Data, accounts, apps, some network settings', 'OS, runtime, hardware', 'AWS RDS, Azure App Service, Google App Engine'],
    ['SaaS', 'Data, accounts, sharing settings', 'Almost everything else', 'Microsoft 365, Google Workspace, Salesforce']])}
{viz('cyshared')}
<p>Leave the animation at IaaS and go through the eight layers from bottom to top. Buildings, hardware, the layer that divides the machines: that is what the provider does. From the operating system upwards it is you: updates, firewall settings, your program, your user accounts, your data. Five of eight.</p>
<p>Then switch to SaaS. Now the provider does almost everything. But look at which two are still with you: the accounts and the data. These two never move, no matter what you rent. No provider in the world can decide for you who in your company is allowed to see the wages. And nobody but you can notice that Paul left in March and his account still works.</p>
<p>This division is called the shared responsibility model. It is in every contract, and in most cases it is read after the cash box is gone.</p>
<h3>Three times the open cash box</h3>
<p>At the American bank Capital One in 2019, somebody got the data of about 100 million people. The market hall was fine. A program of the bank had a mistake, and the role under which it ran was allowed to read too much. In 2024 a group got into the accounts of many customers of the data platform Snowflake. The platform had not been broken into. The passwords had been stolen from employees&rsquo; computers, some of them years before, and the accounts had no second factor.</p>
<p>And once it really was the hall. In 2023 a group got hold of a signing key of Microsoft and read the mail of several authorities with it. An American board of inquiry wrote in 2024 that this could have been prevented. It does happen, then. But it is the rare case, and the other two are what you can do something about tomorrow morning.</p>
{safe('The programs check made up settings and policies. To practise on a real cloud, use a free tier account of your own, turn on billing alerts, and never test against accounts you do not own.')}
{src('NIST SP 800-145 (2011), AWS, Azure and Google Cloud shared responsibility pages, AWS IAM policy evaluation logic, AWS IMDSv2 and KMS documentation, NIST SP 800-38D, CIS cloud benchmarks, CSA Cloud Controls Matrix, US court and Senate records on Capital One (2019), US Cyber Safety Review Board report on Storm-0558 (April 2024), Mandiant report on UNC5537 and Snowflake customers (June 2024), Gartner (2019).')}
''', kw=['cloud security', 'shared responsibility', 'IaaS', 'PaaS', 'SaaS', 'NIST SP 800-145', 'security of the cloud', 'security in the cloud', 'Capital One', 'Snowflake', 'Storm-0558', 'Gartner'])

K.lesson('iam', 'Identity is the new perimeter: IAM and least privilege', f'''
<h3>No walls, only passes</h3>
<p>In an old office building you had to get past the porter, up the stairs and through a door. In the cloud there is no staircase. Everything is done with commands over the internet: start a machine, open a store, create a user. Whoever has the right pass does it from the beach. Whoever has a stolen pass does so too. That is why people say that identity is the new perimeter. The wall is the pass.</p>
<p>What a pass is good for is written in policies. The whole thing is called IAM, identity and access management.</p>
<h3>The grandmother&rsquo;s rules</h3>
<p>A grandmother looks after five children, and there are three rules. &ldquo;You may take anything from the fridge.&rdquo; &ldquo;You may use the garden.&rdquo; And: &ldquo;Nobody touches the birthday cake.&rdquo;</p>
<p>A child comes with a spoon. Is the cake in the fridge? Yes. May the children take anything from the fridge? Yes. May he have the cake? No, of course not. The forbidding rule beats the allowing one, always, and no child would seriously argue about it.</p>
<p>Another child asks whether it may take the car. There is no rule about that. That means no as well.</p>
<p>These two principles are the whole machine:</p>
{viz('cyiam')}
<p>Play the normal read. One rule fits, it allows, nothing forbids. Allowed. Then the wages in <code>payroll/</code>. The same rule fits again and would allow it. But there is a second one that forbids it, and it wins. Then the delete. Nothing mentions it. Refused, without anybody ever having thought of deleting.</p>
{run('iam_eval')}
<p>The four rows of the output have three different endings: <code>ALLOW</code>, <code>DENY (explicit)</code> and <code>DENY (default, nothing allows it)</code>. The difference between the two noes is important when you are looking for a fault. With the second one you have forgotten a permission. With the first one somebody meant it.</p>
<h3>The key ring that only ever gets heavier</h3>
<p>A caretaker gets a key on his first day. For the renovation he gets three more, for a colleague on holiday another five. Nobody ever takes one away from him. After ten years he can get into rooms that he does not know himself.</p>
<p>It is the same with programs. In the hurry they are given <code>s3:*</code>, everything with storage, &ldquo;we will tidy it up later&rdquo;.</p>
{run('least_privilege')}
<p>This role had 10 permissions and used 4 in 90 days. 60 percent can go. And among the six unused ones are three that make you break out in a sweat: end machines, create new users, give users rights. A small program that only sorts files could have taken over the whole company with them. It never did. But whoever steals its pass can.</p>
{fxs(fx('Policy decision', 'decision = Deny if any Deny matches, else Allow if any Allow matches, else Deny', 'An explicit Deny cannot be overridden by any Allow.', key=True),
     fx('Unused permission share', 'unused = (granted &minus; used) / granted', '10 granted, 4 used: 6 / 10 = 60% can be removed.', key=True))}
<p>The program also suggests what should be left: exactly the four that were used. It is a good suggestion, with one catch. Something that only runs once a year, for the annual accounts, does not appear in 90 days. So before taking away, ask, and take away in such a way that you can give it back quickly.</p>
<p>This is called least privilege, as few rights as possible. The second habit is that passes run out. A pass that is valid for one hour is worth almost nothing to a thief on the next day. A fixed key that was written into a program three years ago is worth everything to him.</p>
{note('Protect the root or global admin account with a hardware security key, use it only for the few tasks that need it, and alert on every root login.', 'warn')}
''', kw=['IAM', 'identity and access management', 'policy', 'explicit deny', 'default deny', 'wildcard', 'least privilege', 'IAM Access Analyzer', 'roles', 'short lived credentials', 'access keys', 'root account', 'MFA', 'identity perimeter'])

K.lesson('config', 'Misconfiguration: buckets, firewall rules and the metadata service', f'''
<h3>The window in the bathroom</h3>
<p>Before the holiday a family checks everything. Front door locked, back door locked, gas off. Two weeks later they come back, and the bathroom window was open the whole time. Nobody opened it on purpose. Somebody had taken a shower.</p>
<p>Most of the open windows in the cloud come about like that. One tick, and a store is public. Somebody wanted to show a customer a file quickly. One line in the firewall, <code>0.0.0.0/0</code>, which means the whole world, because it did not work otherwise and it was Friday.</p>
<p>And unlike the bathroom window, here somebody comes past every few minutes. Programs go through the whole internet day and night and rattle at every address.</p>
<h3>Somebody who goes round the house every evening</h3>
{run('cspm_audit')}
<p>The program reads the settings and compares them with a list. 11 points, 7 are in order. The most serious one is at the top: the main account has no second factor. Then the store <code>customer-exports</code>, which is public and full of customer lists. The third is the rule with the lovely name <code>ssh-anywhere</code>, which opens the way in for administrators to the whole world. The fourth is missing encryption.</p>
<p>Such programs are called CSPM, cloud security posture management. They do nothing that a human could not do. But they do it again every evening, for four thousand settings, and never say &ldquo;it was all right yesterday&rdquo;.</p>
{fxs(fx('Addresses in a CIDR block', 'count = 2<sup>32 &minus; prefix</sup>', '/24 is 256 addresses, /20 is 4096, /0 is 4294967296, the whole IPv4 internet.', key=True),
     fx('Chance at least one setting is wrong', 'P = 1 &minus; (1 &minus; p)<sup>n</sup>', '50 buckets each wrong with p = 0.02: P &asymp; 0.636. Automated checks beat hoping.'))}
<p>The second card shows why that is needed. 50 stores, and each is set wrongly with only 2 percent. That at least one is wrong has a probability of 64 percent. So it is not carelessness. It is multiplication.</p>
<h3>How many people can knock on the door?</h3>
{run('cidr_exposure')}
<p>The number behind the slash says how much of an address is fixed. <code>/24</code> leaves 256 addresses open, <code>/28</code> only 16. Here the office is allowed in, and a partner. The second rule lies inside the first, so it must not be counted twice: 256 + 16 = 272 addresses. And underneath it is what happens if somebody types <code>/0</code>: 4,294,967,296. From 272 to four billion, and the line in the settings has even become shorter.</p>
<h3>The servant who fetches anything</h3>
<p>A gentleman has a very obliging servant. If you call &ldquo;bring me the newspaper&rdquo; to him through the window, he brings you the newspaper. If you call &ldquo;bring me the key from the master&rsquo;s bedside table&rdquo;, he brings that too. You could never have got into the bedroom yourself. The servant can.</p>
<p>Many websites fetch something on behalf of their visitors, for example a preview of a link. If nobody checks what they are fetching, it is this servant. The mistake is called SSRF. And in the cloud there is a bedside table: an address that can only be reached from the inside and that gives a machine the keys of its role. It is called the metadata service.</p>
{viz('cyimds')}
<p>Leave it without a defence and play. The visitor sends the inner address, the program fetches it, the answer contains the keys, and the role was allowed to read every store. That was Capital One. Then choose IMDSv2. Now you have to get a slip of paper first and show it, and an obliging servant who only fetches does not get as far as that. Then choose the third way. The keys leak, but they fit only one small cupboard.</p>
<p>Three walls, and each would have been enough on its own. In 2019 all three were missing in the same place.</p>
{attack([
    ['Scans the internet for open SSH, RDP and databases', 'No admin ports open to 0.0.0.0/0, use a bastion or session manager, private subnets'],
    ['Guesses names of public storage buckets', 'Block public access at the account level, CSPM alerts'],
    ['Uses an SSRF bug to read the metadata service', 'Fix SSRF, require IMDSv2, narrow role permissions'],
    ['Logs in with stolen passwords to a SaaS account', 'MFA for every user, conditional access, alerts on new locations']])}
''', kw=['misconfiguration', 'public bucket', 'security group', 'firewall rule', '0.0.0.0/0', 'CSPM', 'CIS Benchmarks', 'instance metadata service', 'IMDSv2', '169.254.169.254', 'SSRF', 'Capital One', 'CIDR'])

K.lesson('data', 'Protecting data: encryption, keys and secrets', f'''
<h3>The locksmith with the one big key</h3>
<p>A town archive has 100,000 boxes, and every one has its own little lock. The 100,000 little keys are hanging on a wall? Then you would only need to steal the wall. Instead every little key is in a small locked capsule that is stuck to its own box. All the capsules can be opened with one big key, and that one never leaves the locksmith&rsquo;s workshop. If you want to open a box, you take the capsule to him. He looks at your pass, writes your name in his book, opens the capsule and gives you the little key.</p>
<p>This is called envelope encryption. The little key is the data key, the big one is the master key, and the workshop is the KMS, the key management service.</p>
{viz('cyenvelope')}
<p>Play the allowed read. In step 1 a new little key comes twice, once open and once in the capsule. In step 2 the file is locked with the open one, and then the open one is thrown away. In step 3 the file and the capsule are lying side by side in the store. In step 4 the program takes the capsule to the workshop, and there is a line in the book.</p>
<p>Then choose the thief. He has copied the whole store, all the boxes with all the capsules. He can open nothing. Then the change of the master key.</p>
{run('envelope')}
<p>The last line says something surprising: after the change of the master key the bytes of the file are unchanged, and it still opens. Only the capsule was packed again.</p>
{fxs(fx('Envelope encryption', 'C = E<sub>DK</sub>(file), stored with W = E<sub>KEK</sub>(DK)', 'Rotation re wraps W only. 10 TB of data with 1000000 data keys of 32 bytes: re wrapping touches 32 MB, 312500 times less.', key=True),
     fx('Random nonce collisions in GCM', 'P &asymp; n<sup>2</sup> / 2<sup>97</sup> for n messages with 96 bit nonces', 'n = 2<sup>32</sup> gives P &asymp; 2<sup>&minus;33</sup>, the limit NIST SP 800-38D sets. A key per file stays far below it.', key=True))}
<p>The first card counts it out. A million files with 10 terabytes altogether. Encrypting everything afresh would mean moving 10 terabytes. Packing the capsules again: a million times 32 bytes, 32 megabytes. That is 312,500 times less. The one takes days, the other is done before the coffee.</p>
<p>The second card says why every file gets its own key instead of all of them sharing one. With the usual method a random number is used for every message, and with the same key it must never occur twice. For this reason NIST has set a limit of about four billion messages per key. If every file has its own key, you never get anywhere near it.</p>
<h3>Who has the big key?</h3>
{table(['Key option', 'Who holds the master key', 'Control', 'Effort'], [
    ['Provider managed', 'Provider, fully automatic', 'Low', 'None'],
    ['Customer managed in KMS', 'Provider hardware, your policies and rotation', 'Medium to high', 'Some'],
    ['Bring or hold your own key', 'Your own hardware security module', 'Highest', 'High, and losing the key loses the data']])}
<p>The table is a pair of scales. The more control, the more work, and in the last row there is a sentence that you should read twice: if you lose the key, the data is gone. No hotline can help. For most companies the middle row is the right one. The provider&rsquo;s hardware, your rules, your book.</p>
<p>And here is the point at which many go wrong. Encryption protects against somebody who carries off the store. It does not protect against somebody with a valid pass. The locksmith opens for him, politely. At Capital One the data was encrypted.</p>
<h3>Passwords do not belong in the recipe</h3>
<p>One more thing. The password for the database must not be in the program code. Code is copied, sent round, put on laptops, and its history forgets nothing. There are safes for this, secret managers. The program fetches the password at the moment when it needs it, with its pass, and there is a line in the book.</p>
''', kw=['encryption at rest', 'envelope encryption', 'data key', 'key encryption key', 'KMS', 'HSM', 'key rotation', 'customer managed keys', 'BYOK', 'secrets manager', 'Key Vault', 'Vault', 'GCM nonce limit'])

K.lesson('devsecops', 'Infrastructure as code, containers and monitoring', f'''
<h3>The kitchen plan</h3>
<p>You can furnish a kitchen by pushing things around until it fits. Or you draw a plan first. The plan has three advantages. Your sister in law can look at it beforehand and say: &ldquo;The door of the fridge will hit the oven.&rdquo; You can build the same kitchen a second time. And if somebody moves something later, you can see that it is no longer as in the plan.</p>
<p>In the cloud this plan is called infrastructure as code. You do not click a store together, you write it down, in Terraform for example, and a program builds it.</p>
{run('iac_scan')}
<p>The sister in law is a program. It reads the plan and finds five things before a single one of them exists: line 2, the block against public stores is off. Line 8, open to the whole world. Line 11, not encrypted. Line 12, the database can be reached from the internet. Line 15, the old metadata service is still allowed. Changing the plan takes a minute. Moving the oven when it is connected takes a Saturday.</p>
<p>But the plan also has a weak point: somebody who quickly moves something by hand. That is why you need both, the look at the plan beforehand and the evening round afterwards.</p>
<h3>Containers</h3>
<p>Programs today often come packed as containers, in boxes in which everything they need is already inside. For the box a few simple things apply. Look inside before you put it up, because there may be old parts with known flaws in it. Do not let it work as administrator. Do not let it write where it does not need to. And only let it talk to those it has something to do with.</p>
<h3>A house in which mistakes stay small</h3>
{steps('A secure cloud landing zone, step by step', [
    'Separate accounts or subscriptions for production, development, security tooling and logging.',
    'Single sign on with MFA for all people, no long lived access keys, and a locked root account.',
    'Guard rails at the top level: block public storage, deny turning off logging, allow only approved regions.',
    'Audit logs from every account sent to the logging account that nobody else can change.',
    'Infrastructure as code with scanning in every pull request, and CSPM checks on what is running.',
    'Alerts on root logins, new admin users, public resources and keys used from unusual places.'])}
<p>Such a well prepared environment is called a landing zone. The first step is the one with the greatest effect and the one that is hardest to add later. If the experiments of the trainees and the real customer data are in the same account, then every mistake is a mistake next to the customer data. If they are separate, a trainee can delete his whole account, and the only one who notices is the trainee.</p>
<p>The third step, the guard rails, is something different from a check. A check says &ldquo;that was wrong&rdquo;. A guard rail does not let you get that far in the first place. If public stores are forbidden for the whole organisation, then the tick on Friday evening does nothing.</p>
<p>And in the fourth step the logs go into an account in which nobody else can delete. You remember the night porter&rsquo;s book from the chapter on SIEM. In the cloud it is called CloudTrail with AWS, Activity Log with Azure, and Audit Logs with Google. Check whether it is switched on in all regions. Somebody who is not supposed to be there starts his machines in the region that you never look at.</p>
''', kw=['infrastructure as code', 'Terraform', 'CloudFormation', 'Checkov', 'tfsec', 'KICS', 'containers', 'Kubernetes', 'RBAC', 'network policy', 'CloudTrail', 'landing zone', 'CSPM', 'CWPP', 'CIEM', 'CNAPP'])

K.lesson('versus', 'Cloud security tools compared', f'''
<h3>Five people looking at a house</h3>
<p>A buyer goes through a house with five people. The first looks at whether windows and doors are closed. The second knocks on the walls. The third asks who has a key. The fourth looks at the building plan. The fifth has been sitting in the café across the street since this morning, watching who goes in and out. If you ask each of them whether the house is all right, you get five answers that do not contradict each other.</p>
{versus('Which cloud tool answers which question', ['', 'CSPM', 'CWPP', 'CIEM', 'IaC scanning', 'Cloud audit logs plus SIEM'], [
    ['Question', 'Are my settings right?', 'Are my servers and containers safe?', 'Are identities too powerful?', 'Is the code safe before deploy?', 'What is happening now?'],
    ['Looks at', 'Provider APIs', 'Agents and images', 'Policies and usage logs', 'Terraform, templates', 'Every API call'],
    ['Finds', 'Public buckets, open ports, no MFA', 'Vulnerable packages, malware, runtime attacks', 'Unused and risky permissions', 'Mistakes before they exist', 'Attacks in progress, insider misuse'],
    ['Limit', 'After the fact', 'Needs coverage of every workload', 'Needs good usage data', 'Misses changes made by hand', 'Only as good as the rules']],
    'Scan code before deploy, check settings continuously, trim identities with usage data, protect workloads, and watch the audit logs. A CNAPP can bundle these, but the habits matter more than the brand.')}
<p>Just remember the first row, the question. Then the abbreviations are no longer frightening. CSPM are the windows. CWPP are the walls. CIEM are the keys. The plan is IaC scanning. And the man in the café is the audit log with a SIEM behind it.</p>
<p>If you may only begin with two things, take the windows and the keys, because that is where most cases begin. The man in the café comes third. Without him you would never find out that somebody was there although everything was closed.</p>
<p>Many providers now sell all five in one package, called CNAPP. That can be convenient. But a package that reports 3,000 findings, and nobody who works through them, is a very detailed list of open windows.</p>
''', kw=['comparison', 'CSPM', 'CWPP', 'CIEM', 'CNAPP', 'IaC scanning', 'cloud SIEM'])

K.lesson('levels', 'From beginner to expert', f'''
<p>A child understands that you may lend your scooter, but that you then have to look after who has it. A beginner in the cloud needs exactly this.</p>
{ladder(
    '<p>The cloud is someone else’s computer. They lock the building, but you still choose who gets your password and which files are shared.</p>',
    '<p>IaaS, PaaS and SaaS responsibility, IAM evaluation order and least privilege, CIDR counting, public bucket and open port checks, IMDSv2, envelope encryption with KMS, IaC scanning.</p>',
    '<p>Landing zones with guard rails, single sign on and roles everywhere, CSPM and CIEM programmes, cloud incident response with audit logs, Kubernetes hardening, and certifications such as CCSP or AWS Security Specialty.</p>',
    '<p>Formal reasoning about IAM policies (AWS Zelkova uses SMT solvers), confidential computing with hardware enclaves, side channels between tenants, and multi cloud identity federation at scale.</p>')}
{grow('Explain what the provider protects and what you protect.',
      'Evaluate policies, find misconfigurations and explain key management.',
      'Design and run security for a whole cloud estate.')}
<p>For a start, set up a free account with one of the providers. Before you do anything else, do three things: second factor on the main account, an alarm if the bill goes above five euros, and an ordinary user for yourself, so that you do not need the main account any more. After that you are already better off than one in eleven points of the check above.</p>
''', kw=['beginner', 'expert', 'CCSP', 'AWS Security Specialty', 'Zelkova', 'confidential computing'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the surf school in Lüderitz</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Lüderitz in Namibia, Tuli and her brother Penda run a kite and surf school. Registrations, health questionnaires, pictures of the courses, everything is in the cloud. Penda set it up four years ago on two evenings. Everybody uses the same login, because that is easier. The password is on the board in the equipment shed.</p>
<p>In August comes a mail from a stranger in Norway. She is friendly. She says she was looking for a picture of her son and has found a page on which all the files of the school are listed, including the health questionnaires. She has not opened any. But she thought they would want to know.</p>
<p>Tuli calls Penda in from the water. He does not believe it. Then he opens the address on his phone without logging in, and there they are. Asthma, epilepsy, telephone numbers of parents, 640 files. He turns the switch in the settings. It takes eight seconds. Then he sits there for a while, dripping.</p>
<p>&ldquo;When was it opened?&rdquo; asks Tuli. Penda looks for the log. It is switched on, that is the good news. In May a photographer had needed the pictures of a competition. Penda had made the store public &ldquo;for an hour&rdquo;. It was the store with everything in it.</p>
<p>Who has been there? The access log for the store had never been switched on. So he can say when it was opened and not who came. They have to assume the worst. Tuli writes to all the parents that evening. It is the hardest letter she has ever written, and she does not write that there is no indication of misuse. She writes that they do not know.</p>
<p>In the week after that they rebuild. The pictures get a store of their own, the questionnaires another one, in another account. For the whole account the public switch is blocked. Penda tries it out: he sets the tick, and the cloud says no. Everybody gets their own login with a second factor. The instructors can see their course for today and nothing more. The program that sends the reminders could do everything until now, including deleting users. It gets two permissions.</p>
<p>And Tuli asks a question that Penda had never asked himself: &ldquo;Why do we still have questionnaires from three years ago?&rdquo; 480 of the 640 are deleted. What is not there cannot be open.</p>
<p>The photographer comes again in the following May. He gets a link to one folder that stops working after an hour. Penda looks after two hours anyway.</p>
<h3>A wrong belief: &ldquo;It is with a big provider, so it is secure&rdquo;</h3>
<p>The market hall is secure. That is true, and it is worth a lot. Nobody has to think about the guard, the roof and the power any more.</p>
<p>But almost everything that is in the newspaper about &ldquo;cloud leaks&rdquo; is about the cash box on the counter. A tick, a password without a second factor, a program with too many keys. The provider gives you the tools for all of this, and most of them are free. It cannot use them for you, because it does not know which of your files are pictures of kites and which are questionnaires.</p>
<h3>What you should take with you</h3>
<ul><li>Accounts and data are always yours, whatever you rent.</li><li>A no beats every yes, and where nothing is written it is no.</li><li>Look at what a role really used, and take away the rest.</li><li>Windows are opened by accident. Somebody has to go round every evening.</li><li>The master key stays in the workshop. The book there is worth as much as the lock.</li><li>A guard rail is better than a reminder.</li><li>Separate what must never meet in different accounts.</li></ul>
<p>Something for today: open the online store that you use privately, for photos or documents, and look for the list of shared links. Almost everybody finds one from years ago there that they no longer know anything about. Close it.</p>
{recap([
    '<b>Shared responsibility</b>: provider secures the cloud, you secure what is in it. IaaS, PaaS, SaaS move the line, data and accounts stay yours. Capital One 2019, Snowflake 2024, Storm-0558 2023.',
    '<b>IAM</b>: explicit Deny, then Allow, else Deny. Least privilege from usage logs, roles with short lived keys, SSO with MFA, locked root account.',
    '<b>Misconfiguration</b>: public buckets, open admin ports, logging off. CSPM and CIS Benchmarks. CIDR count = 2<sup>32 &minus; prefix</sup>. IMDSv2 plus narrow roles against SSRF.',
    '<b>Data</b>: envelope encryption, data key locked by a KMS master key, logged unlocks, cheap rotation. Secrets in a manager, never in code.',
    '<b>Build and watch</b>: IaC scanning in pull requests, container and Kubernetes hardening, audit logs to a separate account, alerts on risky changes. CSPM, CWPP, CIEM, CNAPP.'],
    'Security Operations 2.3: governance, risk and law, the rules and frameworks that shape security work.')}
{files('Three tasks: CIDR block size, an IAM policy decision, and counting addresses that can reach admin ports.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In SaaS, which of these is always the customer’s job?', ['Patching the servers', 'Data and user accounts', 'Guarding the data centre', 'Replacing hard disks'], 1, 'Always yours.', 'Even in SaaS, who can log in and what is shared is up to you.')
K.quiz('e', 'How many addresses are in a /24 block?', ['24', '256', '1024', '65536'], 1, '2<sup>8</sup>.', '32 &minus; 24 = 8 bits for hosts.')
K.quiz('e', 'Where should an API key for a database live?', ['In the source code', 'In a secrets manager', 'In a public README', 'In an email'], 1, 'Secrets manager.', 'Keys in code leak through repositories and logs.')
K.quiz('e', 'A firewall rule allows port 22 from 0.0.0.0/0. What does that mean?', ['Only the office can use SSH', 'Anyone on the internet can try to log in by SSH', 'SSH is blocked', 'Only cloud staff can connect'], 1, 'Whole internet.', '0.0.0.0/0 covers every IPv4 address.')
K.quiz('m', 'A policy allows s3:GetObject on bucket/* and denies s3:* on bucket/payroll/*. A request reads bucket/payroll/nov.xlsx. Result?', ['Allowed, Allow comes first', 'Denied, an explicit Deny always wins', 'Allowed, wildcards are ignored', 'Error'], 1, 'Deny wins.', 'Order of statements does not matter.')
K.quiz('m', 'What does IMDSv2 add that blocks simple SSRF theft of role keys?', ['A password', 'A session token that must first be fetched with a PUT request and a special header', 'Encryption of the disk', 'A firewall'], 1, 'Token first.', 'A forged simple GET cannot get the token.')
K.quiz('m', 'Why do cloud providers use envelope encryption?', ['It is required by law', 'Per file data keys, logged unlocks through KMS, and cheap master key rotation', 'It makes files smaller', 'It avoids keys'], 1, 'Key locks a key.', 'Rotation re locks only small data keys.')
K.quiz('m', 'What did the 2024 Snowflake customer breaches have in common?', ['A Snowflake software bug', 'Customer accounts with stolen passwords and no MFA', 'Quantum computers', 'Open SSH ports'], 1, 'Identity.', 'Passwords were stolen by infostealer malware on other machines.')
K.quiz('m', 'What does a CSPM tool do?', ['Writes code', 'Reads cloud settings through APIs and flags misconfigurations', 'Encrypts files', 'Replaces the firewall'], 1, 'Posture.', 'It checks against rules such as the CIS Benchmarks.')
K.quiz('h', 'A role is granted 120 actions and used 9 in 90 days. Roughly what share could be removed?', ['7.5%', '92.5%', '50%', '0%'], 1, 'Unused share.', '(120 &minus; 9) / 120 = 0.925.')
K.quiz('h', 'Two SSH rules allow 10.0.0.0/24 and 10.0.0.128/25. How many distinct addresses can reach SSH?', ['384', '256', '128', '512'], 1, 'The /25 is inside the /24.', 'Merging overlaps leaves just the /24.')
K.quiz('h', 'Why should cloud audit logs go to a separate logging account?', ['It is cheaper', 'An attacker with admin in the main account cannot then delete or change them', 'Logs are faster there', 'Providers require it'], 1, 'Out of reach.', 'Turning off logging is a common attacker step.')
K.quiz('h', 'Which cause does Gartner’s 2019 prediction name for almost all cloud security failures through 2025?', ['Provider hardware faults', 'The customer, mostly settings and identities', 'Natural disasters', 'Quantum attacks'], 1, '99%.', 'Shared responsibility in numbers.')
K.quiz('x', 'In the style of a Stanford CS 155 question: with random 96 bit nonces, about what collision chance does GCM reach after 2<sup>32</sup> messages under one key?', ['2<sup>&minus;96</sup>', '2<sup>&minus;33</sup>', '2<sup>&minus;64</sup>', '1/2'], 1, 'Birthday bound.', 'n<sup>2</sup> / 2<sup>97</sup> = 2<sup>64</sup> / 2<sup>97</sup>.')
K.quiz('x', 'In the style of a research question on IAM: how does AWS Zelkova check whether a policy can ever allow public access?', ['By testing random requests', 'By turning policies into logic formulas and asking an SMT solver', 'By asking an engineer', 'By reading CloudTrail'], 1, 'Automated reasoning.', 'It proves properties for every possible request, not just samples.')

K.calc('e', 'How many addresses in a /24 block?', '256', '2<sup>32 &minus; 24</sup>.', ['32 &minus; 24 = 8.', '2<sup>8</sup>.', eq('256')], check=256)
K.calc('e', 'How many addresses does 0.0.0.0/0 cover?', '4294967296', '2<sup>32</sup>.', ['Prefix 0 leaves all 32 bits free.', '2<sup>32</sup>.', eq('4294967296')], check=2 ** 32)
K.calc('e', 'In the IaaS model of the animation, how many of the 8 layers are fully yours?', '5', 'Count the top layers.', ['Data, accounts, application code.', 'Network settings and operating system.', eq('5 layers')], check=5)
K.calc('m', 'How many addresses in a /20 block?', '4096', '2<sup>12</sup>.', ['32 &minus; 20 = 12.', '2<sup>12</sup>.', eq('4096')], check=4096)
K.calc('m', 'A role is granted 120 actions and used 9. What percent is unused?', '92.5', '(granted &minus; used) / granted.', ['120 &minus; 9 = 111.', '111 / 120 = 0.925.', eq('92.5%')], check=92.5)
K.calc('m', '50 buckets, each wrongly set with probability 0.02. Chance at least one is wrong? Round to 4 decimals.', '0.6358', '1 &minus; 0.98<sup>50</sup>.', ['All right: 0.98<sup>50</sup> &asymp; 0.3642.', 'Complement.', eq('&asymp; 0.6358')], check=round(1 - 0.98 ** 50, 4))
K.calc('m', 'Keys must be at most 90 days old. How many rotations in 730 days?', '8', 'Whole 90 day periods.', ['730 / 90 = 8.1.', 'Rotate at days 90, 180, ... 720.', eq('8 rotations')], check=8)
K.calc('m', 'A CSPM runs 40 checks and 31 pass. Pass rate in percent?', '77.5', 'Pass over total.', ['31 / 40.', '= 0.775.', eq('77.5%')], check=77.5)
K.calc('h', '10 TB of data with 1000000 data keys of 32 bytes. How many times fewer bytes does master key rotation touch than re encrypting all data?', '312500', 'Data size over key bytes.', ['Key bytes = 1000000 &times; 32 = 32000000.', '10<sup>13</sup> / 3.2 &times; 10<sup>7</sup>.', eq('312500')], check=312500)
K.calc('h', 'SSH from 10.0.0.0/24 and 10.0.0.128/25, RDP from 203.0.113.0/28. Distinct addresses that reach admin ports?', '272', 'Merge overlaps.', ['The /25 sits inside the /24: 256.', 'The /28 adds 16.', eq('256 + 16 = 272')], check=272)
K.calc('h', 'A request matches one Allow and one Deny statement. What is the decision?', 'Denied', 'Order of checks.', ['Check explicit Deny first.', 'One matches.', eq('Denied')], check='Denied')
K.calc('x', 'GCM with random 96 bit nonces after n = 2<sup>32</sup> messages: P &asymp; n<sup>2</sup> / 2<sup>97</sup>. What is log<sub>2</sub> P?', '-33', 'Exponents.', ['n<sup>2</sup> = 2<sup>64</sup>.', '2<sup>64 &minus; 97</sup>.', eq('&minus;33')], check=-33)
K.calc('x', 'What is the last address of 10.0.16.0/20? Give the third number (octet).', '31', '4096 addresses = 16 blocks of 256.', ['A /20 spans 2<sup>12</sup> = 4096 addresses.', 'That is 16 values of the third octet: 16 to 31.', eq('10.0.31.255, so 31')], check=31)
K.calc('x', 'Each of 3 independent controls (IMDSv2, narrow role, SSRF fix) stops a key theft with probability 0.9. Chance all fail? Round to 4 decimals.', '0.001', '0.1<sup>3</sup>.', ['Each fails with 0.1.', 'All three: 0.1 &times; 0.1 &times; 0.1.', eq('0.001')], check=0.001)

K.assign('cidr_size', 'e', 'Addresses in a CIDR block',
         '<p>Write <code>cidr_size(prefix)</code> that returns how many IPv4 addresses a block with that prefix length has (0 to 32).</p>',
         '''
def cidr_size(prefix):
    # your code here
    pass
''', [('cidr_size(24)', 256), ('cidr_size(32)', 1), ('cidr_size(20)', 4096), ('cidr_size(0)', 4294967296)],
         '''
def cidr_size(prefix):
    return 2 ** (32 - prefix)
''', 'The host part has 32 &minus; prefix bits, and each bit doubles the count.', '<p>Real clouds reserve a few addresses in every subnet (AWS keeps 5), so usable addresses are slightly fewer.</p>')
K.assign('iam_decide', 'm', 'An IAM policy decision',
         '<p>policy is a list of <code>(effect, action, resource)</code> where effect is "Allow" or "Deny" and patterns may use *. Write <code>iam_decide(policy, action, resource)</code> that returns "Deny" if any matching statement is a Deny, "Allow" if any matching statement is an Allow, and "Deny" otherwise. Use <code>fnmatch</code> for the patterns.</p>',
         '''
from fnmatch import fnmatch

def iam_decide(policy, action, resource):
    # your code here
    pass
''', [('iam_decide([("Allow", "s3:GetObject", "b/*")], "s3:GetObject", "b/x")', 'Allow'),
      ('iam_decide([("Allow", "s3:GetObject", "b/*"), ("Deny", "s3:*", "b/pay/*")], "s3:GetObject", "b/pay/n")', 'Deny'),
      ('iam_decide([("Allow", "s3:GetObject", "b/*")], "s3:DeleteObject", "b/x")', 'Deny'),
      ('iam_decide([], "s3:GetObject", "b/x")', 'Deny')],
         '''
from fnmatch import fnmatch

def iam_decide(policy, action, resource):
    allowed = False
    for effect, act, res in policy:
        if fnmatch(action, act) and fnmatch(resource, res):
            if effect == "Deny":
                return "Deny"
            allowed = True
    if allowed:
        return "Allow"
    return "Deny"
''', 'Return Deny as soon as a matching Deny appears. Remember whether any Allow matched.', '<p>Real AWS evaluation also joins service control policies, permission boundaries and resource policies, but each still follows the explicit deny first rule.</p>')
K.assign('admin_exposure', 'h', 'Addresses that can reach admin ports',
         '<p>rules is a list of <code>(cidr, port)</code>. Write <code>admin_exposure(rules)</code> that returns how many distinct IPv4 addresses can reach port 22 or 3389. Overlapping blocks must be counted once (hint: <code>ipaddress.collapse_addresses</code>).</p>',
         '''
import ipaddress

def admin_exposure(rules):
    # your code here
    pass
''', [('admin_exposure([("10.0.0.0/24", 22), ("10.0.0.128/25", 22), ("203.0.113.0/28", 3389), ("0.0.0.0/0", 443)])', 272),
      ('admin_exposure([("0.0.0.0/0", 443)])', 0),
      ('admin_exposure([("10.0.0.0/25", 22), ("10.0.0.128/25", 3389)])', 256),
      ('admin_exposure([("0.0.0.0/0", 22)])', 4294967296)],
         '''
import ipaddress

def admin_exposure(rules):
    nets = []
    for cidr, port in rules:
        if port in (22, 3389):
            nets.append(ipaddress.ip_network(cidr))
    total = 0
    for net in ipaddress.collapse_addresses(nets):
        total += net.num_addresses
    return total
''', 'Keep only admin port rules, merge the networks, then add up their sizes.', '<p>CSPM tools do this across thousands of rules and also follow routes and peering, because a rule is only open if traffic can actually get there.</p>')

K.must('Shared responsibility', 'Provider: buildings, hardware, hypervisor. You: data, accounts, settings, and the OS in IaaS. IaaS, PaaS, SaaS (NIST SP 800-145). Gartner: 99% customer caused. Capital One 2019, Snowflake 2024, Storm-0558 2023.')
K.must('IAM', 'Explicit Deny, then Allow, else Deny. Least privilege from usage (Access Analyzer). Roles with short lived keys, SSO with MFA, no keys in code, hardware key on root.')
K.must('Misconfiguration', 'Public buckets, admin ports to 0.0.0.0/0, logging off. CSPM with CIS Benchmarks. CIDR size 2<sup>32 &minus; prefix</sup>. SSRF to 169.254.169.254: IMDSv2 plus narrow roles.')
K.must('Data and keys', 'Envelope: DK encrypts data, KEK in KMS locks DK. Logged unlocks, cheap rotation. GCM random nonces: about 2<sup>32</sup> messages per key. Provider, customer managed, BYOK. Secrets manager.')
K.must('Build and watch', 'IaC scanning (Checkov, tfsec, KICS). Containers non root, no privileged, network policies, RBAC. Audit logs to a separate account. CSPM, CWPP, CIEM, CNAPP. Landing zones with guard rails.')

T = K.topic(
    slug='cy-cloud', topic='cy-cloud', step=(2, 'Intelligence, cloud and governance', 'cy-o2', 'Learning about attackers before they arrive, securing the cloud, and the rules, risk methods and laws that guide security work.', 'Advanced'),
    title='Cloud security: shared responsibility, identity, settings and keys', short='Cloud security', badge='2.2', minutes=75,
    lead='How to stay safe on AWS, Azure and Google Cloud: the shared responsibility model for IaaS, PaaS and SaaS, IAM policy evaluation and least privilege, the misconfigurations behind most breaches with the Capital One metadata case, envelope encryption with KMS, infrastructure as code scanning, containers and cloud monitoring.',
    desc='cloud security, shared responsibility, IaaS, PaaS, SaaS, IAM, policy evaluation, explicit deny, least privilege, roles, MFA, access keys, misconfiguration, public bucket, security group, CIDR, CSPM, CIS Benchmarks, instance metadata service, IMDSv2, SSRF, Capital One, Snowflake, Storm-0558, encryption at rest, envelope encryption, KMS, key rotation, secrets manager, infrastructure as code, Terraform, Checkov, Kubernetes, CloudTrail, CWPP, CIEM, CNAPP, landing zone',
    summary='Shared responsibility, IAM and least privilege, misconfigurations and IMDSv2, envelope encryption with KMS, IaC scanning and cloud monitoring.',
    keywords=['cloud', 'shared responsibility', 'IAM', 'least privilege', 'CSPM', 'IMDSv2', 'KMS', 'envelope encryption', 'Terraform', 'CloudTrail'],
    recap='<p>Know your side of the line, treat identity as the perimeter, let tools check every setting, lock data with keys you control, and log every call to the cloud.</p>',
    added='2026-11-15')
