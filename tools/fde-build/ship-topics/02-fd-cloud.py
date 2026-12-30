# Ship and operate 5.2: AWS, Azure and GCP for FDEs. Checked against the AWS S3 event summary for 28 February 2017
# (aws.amazon.com/message/41926: a command input entered incorrectly at 9:37 a.m. PST removed more servers than
# intended, the index subsystem was fully back at 1:18 p.m. and the placement subsystem at 1:54 p.m.), the AWS IAM docs
# (policy evaluation: an explicit deny wins, then an allow, otherwise an implicit deny, and the external ID for third
# party access), the install pages of the AWS CLI v2, the Azure CLI and the Google Cloud CLI, Microsoft Learn on the
# Azure consumption commitment benefit and private offers, Microsoft's rename of Azure AI Foundry to Microsoft Foundry
# (Ignite, November 2025), and Google's rename of Vertex AI to Gemini Enterprise Agent Platform (Cloud Next, April
# 2026, reported by Campus Technology, 4 May 2026). Job post counts come from the course's market study.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, setup, tmpl, stack

chapter('fd-cloud')
K = Kit()

K.code('cloudports', r'''
# One small interface, three stub adapters. The app calls the interface, the adapter knows the provider.
# No SDK is imported here: each adapter prints the call it would make, so you can read the differences.
class ObjectStore:
    def put(self, key, data):
        raise NotImplementedError

class S3Store(ObjectStore):
    def __init__(self, bucket, region):
        self.bucket, self.region = bucket, region
    def put(self, key, data):
        return f"s3.put_object(Bucket='{self.bucket}', Key='{key}', Body=<{len(data)} bytes>)  region {self.region}"

class BlobStore(ObjectStore):
    def __init__(self, account, container):
        self.account, self.container = account, container
    def put(self, key, data):
        return f"BlobClient('https://{self.account}.blob.core.windows.net', '{self.container}', '{key}').upload_blob(<{len(data)} bytes>)"

class GcsStore(ObjectStore):
    def __init__(self, bucket):
        self.bucket = bucket
    def put(self, key, data):
        return f"storage.Client().bucket('{self.bucket}').blob('{key}').upload_from_string(<{len(data)} bytes>)"

def make_store(settings):
    kind = settings["provider"]
    if kind == "aws":
        return S3Store(settings["bucket"], settings["region"])
    if kind == "azure":
        return BlobStore(settings["account"], settings["container"])
    if kind == "gcp":
        return GcsStore(settings["bucket"])
    raise ValueError(f"unknown provider {kind}")

CUSTOMERS = {
    "a made up bank": {"provider": "aws", "bucket": "acme-fde-data", "region": "eu-central-1"},
    "a made up insurer": {"provider": "azure", "account": "contosofde", "container": "reports"},
    "a made up retailer": {"provider": "gcp", "bucket": "shopco-fde-data"},
}
report = b"weekly summary, 100 rows"
for name, settings in CUSTOMERS.items():
    store = make_store(settings)
    print(f"{name:20s} {type(store).__name__:9s} {store.put('reports/week-01.csv', report)}")
''')

K.code('iameval', r'''
# A tiny IAM style policy evaluator. Rule order as in AWS: an explicit Deny wins, then any Allow, else implicit deny.
import json
from fnmatch import fnmatchcase

POLICY = json.loads("""
{
  "Version": "2012-10-17",
  "Statement": [
    {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": "arn:aws:s3:::acme-fde-data/*"},
    {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::acme-fde-data"},
    {"Effect": "Allow", "Action": "bedrock:InvokeModel", "Resource": "arn:aws:bedrock:eu-central-1::foundation-model/*"},
    {"Effect": "Deny", "Action": "s3:*", "Resource": "arn:aws:s3:::acme-fde-data/hr/*"}
  ]
}
""")

def as_list(value):
    return value if isinstance(value, list) else [value]

def decide(policy, action, resource):
    allowed = False
    for st in policy["Statement"]:
        hit = any(fnmatchcase(action, a) for a in as_list(st["Action"])) and \
              any(fnmatchcase(resource, r) for r in as_list(st["Resource"]))
        if hit and st["Effect"] == "Deny":
            return "explicit deny"
        if hit:
            allowed = True
    return "allow" if allowed else "implicit deny"

REQUESTS = [
    ("s3:GetObject", "arn:aws:s3:::acme-fde-data/reports/week-01.csv"),
    ("s3:GetObject", "arn:aws:s3:::acme-fde-data/hr/salaries.csv"),
    ("s3:DeleteObject", "arn:aws:s3:::acme-fde-data/reports/week-01.csv"),
    ("bedrock:InvokeModel", "arn:aws:bedrock:eu-central-1::foundation-model/model-m"),
    ("bedrock:InvokeModel", "arn:aws:bedrock:us-east-1::foundation-model/model-m"),
]
for action, resource in REQUESTS:
    print(f"{decide(POLICY, action, resource):14s} {action:20s} {resource.replace('arn:aws:', '')}")
''')

K.code('ptbreakeven', r'''
# On demand tokens or provisioned throughput? Made up prices, the shape of the sum is what matters.
ON_DEMAND_PER_M = 4.00        # dollars per million tokens, input and output blended (made up)
UNIT_PER_HOUR = 20.00         # dollars per hour for one provisioned unit (made up)
UNIT_TOKENS_PER_MIN = 200_000 # what one unit can serve (made up)
PEAK = 1.2                    # the busy minute is 20 percent above the average minute (made up)
HOURS = 730                   # hours in an average month

def monthly(tokens_per_month):
    busy_tokens_per_min = tokens_per_month / (HOURS * 60) * PEAK
    on_demand = tokens_per_month / 1_000_000 * ON_DEMAND_PER_M
    units = int(-(-busy_tokens_per_min // UNIT_TOKENS_PER_MIN))   # round up: size for the busy minute
    provisioned = units * UNIT_PER_HOUR * HOURS
    return on_demand, units, provisioned

print(f"{'tokens a month':>16s} {'on demand':>11s} {'units':>6s} {'provisioned':>12s}  cheaper")
for millions in (500, 2_000, 4_000, 7_000):
    tokens = millions * 1_000_000
    od, units, pv = monthly(tokens)
    print(f"{millions:>14,d} M {od:>11,.0f} {units:>6d} {pv:>12,.0f}  {'on demand' if od < pv else 'provisioned'}")
print("Provisioned buys steady capacity and latency. On demand only pays for what is used, within a shared quota.")
''')

K.code('budgetwatch', r'''
# A budget alert does not stop spending. This shows when each alert fires as made up daily costs add up.
BUDGET = 5_000
THRESHOLDS = [50, 80, 100]          # percent of the monthly budget
daily = [120] * 10 + [300] * 10 + [150] * 10   # a load test in the middle of the month

spent, fired = 0, set()
for day, cost in enumerate(daily, start=1):
    spent += cost
    for pct in THRESHOLDS:
        if pct not in fired and spent >= BUDGET * pct / 100:
            fired.add(pct)
            print(f"day {day:2d}: spent {spent:5,d} dollars, alert at {pct} percent sent to the owner and the customer")
print(f"month end: {spent:,d} dollars, {spent - BUDGET:+,d} against the budget")
print("Nothing was switched off. Only an action you wire to the alert, or a hard quota, stops the spend.")
''')

PORTS_TS = '''// The same idea in TypeScript: one interface, three adapters that only describe the call they would make
interface ModelApi {
  invoke(prompt: string): string;
}

class BedrockApi implements ModelApi {
  region = "eu-central-1";
  modelId = "model-m";
  invoke(prompt: string): string {
    return `bedrock-runtime.converse(modelId=${this.modelId}) in ${this.region}, ${prompt.length} chars`;
  }
}

class FoundryApi implements ModelApi {
  endpoint = "https://contoso-fde.example";
  deployment = "model-m-prod";
  invoke(prompt: string): string {
    return `POST ${this.endpoint}/deployments/${this.deployment}/chat, ${prompt.length} chars`;
  }
}

class GoogleApi implements ModelApi {
  project = "shopco-fde";
  location = "europe-west4";
  invoke(prompt: string): string {
    return `generateContent(model-m) in projects/${this.project}/locations/${this.location}, ${prompt.length} chars`;
  }
}

function pick(provider: string): ModelApi {
  if (provider === "aws") return new BedrockApi();
  if (provider === "azure") return new FoundryApi();
  if (provider === "gcp") return new GoogleApi();
  throw new Error("unknown provider " + provider);
}

for (const p of ["aws", "azure", "gcp"]) {
  console.log(p.padEnd(6), pick(p).invoke("Summarise this claim in three lines"));
}'''

TRUST = '''{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "VendorInstallerMayAssumeThisRole",
      "Effect": "Allow",
      "Principal": {"AWS": "arn:aws:iam::111111111111:role/vendor-installer"},
      "Action": "sts:AssumeRole",
      "Condition": {
        "StringEquals": {"sts:ExternalId": "acme-7f3a"}
      }
    }
  ]
}'''

PERMS = '''{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "OnlyOurBucket",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
      "Resource": ["arn:aws:s3:::acme-fde-data", "arn:aws:s3:::acme-fde-data/*"]
    },
    {
      "Sid": "OnlyOneModelRegion",
      "Effect": "Allow",
      "Action": "bedrock:InvokeModel",
      "Resource": "arn:aws:bedrock:eu-central-1::foundation-model/*"
    },
    {
      "Sid": "NeverTouchHrData",
      "Effect": "Deny",
      "Action": "s3:*",
      "Resource": "arn:aws:s3:::acme-fde-data/hr/*"
    }
  ]
}'''

CLI_SH = '''# Who am I, and in which account? Run this before every other command
aws sts get-caller-identity
az account show --query "{name:name, id:id}"
gcloud config list --format="value(core.account,core.project)"

# Step into the customer's role. The external ID is the one their admin gave you
aws sts assume-role --role-arn arn:aws:iam::222222222222:role/fde-installer \\
  --role-session-name fde-install --external-id acme-7f3a

# Ask "would this work?" without creating anything
aws ec2 run-instances --dry-run --image-id ami-0123456789abcdef0 --instance-type t3.small
#  -> An error occurred (DryRunOperation): Request would have succeeded, but DryRun flag is set.
az deployment group what-if --resource-group rg-fde --template-file main.bicep

# Which models can this account call in this region?
aws bedrock list-foundation-models --region eu-central-1 --query "modelSummaries[].modelId"'''

BUDGET_JSON = '''{
  "BudgetName": "fde-assistant-monthly",
  "BudgetType": "COST",
  "TimeUnit": "MONTHLY",
  "BudgetLimit": {"Amount": "5000", "Unit": "USD"}
}'''

NOTIFY_JSON = '''[
  {
    "Notification": {
      "NotificationType": "ACTUAL",
      "ComparisonOperator": "GREATER_THAN",
      "Threshold": 80,
      "ThresholdType": "PERCENTAGE"
    },
    "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "fde-alerts@acme.example"}]
  },
  {
    "Notification": {
      "NotificationType": "FORECASTED",
      "ComparisonOperator": "GREATER_THAN",
      "Threshold": 100,
      "ThresholdType": "PERCENTAGE"
    },
    "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "fde-alerts@acme.example"}]
  }
]'''

BUDGET_SH = '''aws budgets create-budget --account-id 222222222222 \\
  --budget file://budget.json \\
  --notifications-with-subscribers file://notify.json
# Azure: az consumption budget create, or Cost Management in the portal
# Google Cloud: gcloud billing budgets create --billing-account=ID --display-name=fde-assistant --budget-amount=5000USD'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'The customer\u2019s cloud, not yours', f'''
<h3>The hire car</h3>
<p>You land in another country and pick up a hire car. You can drive. And yet you are sitting there for the first five minutes looking for the light. The wipers are where the indicator should be. You fill up with petrol, and the flap is on the other side. And there are rules: not on gravel roads, not across the border, back by six with a full tank.</p>
<p>You have not forgotten how to drive. You just need five minutes to look, before you turn out onto the main road.</p>
{wwh('AWS, Microsoft Azure and Google Cloud rent out computers, storage, databases, networks and AI models by the hour. Each groups resources into containers for billing and permissions: AWS accounts, Azure subscriptions and resource groups, Google Cloud projects.',
     'Most enterprise customers already run on one or more of these clouds and will not move for you. Your app must fit their account structure, their private network, their keys and their budget.',
     'Learn one name per need on each cloud, install with a role the customer gives you, keep data and models in the region they require, and estimate cost before anything runs.')}
{note('Honest weighting: in the twelve FDE job posts studied for this course, cloud appears in two. Databricks lists it as required and Scale AI as preferred. You will meet a customer cloud at most enterprise accounts, but nobody hires an FDE for cloud certificates. This chapter teaches what you need to install and run there.', 'tip')}
{table(['Level', 'AWS', 'Azure', 'Google Cloud'], [
    ['The whole company', 'Organization', 'Tenant (Microsoft Entra ID) and management groups', 'Organization'],
    ['Groups of teams', 'Organizational units', 'Management groups', 'Folders'],
    ['Billing and permission boundary', 'Account', 'Subscription', 'Project'],
    ['A bundle of related resources', 'Tags, or a CloudFormation stack', 'Resource group', 'Labels'],
    ['Guard rails set by the central team', 'Service control policies', 'Azure Policy', 'Organization policies']])}
<h3>The five storeys</h3>
<p>Every cloud is built like an office building. The whole company, the departments, the individual offices, the desk. In each building the storeys are called something different, but they are there. The most important line is the third one: account, subscription, project. That is the wall. What happens behind it stays behind it, the bill as well as the damage.</p>
<p>So the first request is always the same: a room of our own. Not a corner in the office of the accounts department.</p>
{field('day one in a customer cloud', [
    ['They give you a login to the production account', 'Ask for a separate account, subscription or project for your install, so cost and blast radius stay apart'],
    ['A guard rail blocks your region or service', 'It is a central policy, not a bug. Ask the cloud platform team which regions and services are allowed before you design'],
    ['Nobody can tell you who pays for the GPUs', 'Agree the cost owner and a budget in writing before the first deploy'],
    ['They run two clouds', 'Ask which one holds the data. Install next to the data, not next to the people who asked']])}
<h3>A locked door is not a fault</h3>
<p>You want to start something in a certain region, and an error comes. You try it another way. Again. You search for two hours and suspect a bug.</p>
<p>There is a central department that has decided: nothing outside of Europe. It is a wall that somebody built on purpose. One line to them, &ldquo;Which regions and services are open for us?&rdquo;, and you have the answer in the morning and the two hours for something else.</p>
{see('zero-trust', 'zt-aws', 'Zero trust on AWS', 'IAM, roles, SCPs and private access on AWS in full, from the defender\u2019s side.')}
{see('zero-trust', 'zt-azure', 'Zero trust on Azure', 'Entra ID, managed identities, Conditional Access and private endpoints.')}
{see('zero-trust', 'zt-gcp', 'Zero trust on Google Cloud', 'Service accounts, workload identity, VPC Service Controls and organization policies.')}
''', kw=['AWS', 'Azure', 'Google Cloud', 'account', 'subscription', 'project', 'resource group', 'organization', 'SCP', 'Azure Policy', 'organization policy'])

K.lesson('setup', 'Set up the three cloud command lines', f'''
<h3>Three remote controls</h3>
<p>On the living room table there are three remote controls. One for the television, one for the box, one for the music. All three have a button for louder. It is in a different place on each. Whoever is visiting for the first time presses the wrong one, and the picture is gone.</p>
{setup('AWS CLI version 2', [
    ['Linux', '<code>curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip</code>, then <code>unzip awscliv2.zip</code> and <code>sudo ./aws/install</code>.'],
    ['macOS', 'Download and open <code>https://awscli.amazonaws.com/AWSCLIV2.pkg</code>.'],
    ['Windows', '<code>msiexec.exe /i https://awscli.amazonaws.com/AWSCLIV2.msi</code>'],
    ['Sign in', 'With single sign on: <code>aws configure sso</code>, then <code>aws sso login --profile NAME</code>. Avoid long lived access keys on your laptop.'],
    ['Check it', '<code>aws --version</code> and <code>aws sts get-caller-identity</code> shows your account and role.']])}
{setup('Azure CLI', [
    ['Ubuntu or Debian', '<code>curl -sL https://aka.ms/InstallAzureCLIDeb | sudo bash</code>'],
    ['macOS', '<code>brew update && brew install azure-cli</code>'],
    ['Windows', '<code>winget install -e --id Microsoft.AzureCLI</code>'],
    ['Sign in', '<code>az login</code> opens a browser. Pick the tenant and subscription with <code>az account set --subscription NAME</code>.'],
    ['Check it', '<code>az version</code> and <code>az account show</code>.']])}
{setup('Google Cloud CLI', [
    ['Any system', 'Follow <code>cloud.google.com/sdk/docs/install</code> for your system. On Debian and Ubuntu it adds Google\u2019s apt repository and installs <code>google-cloud-cli</code>.'],
    ['Windows', 'Run the Google Cloud CLI installer from the same page, or <code>winget install -e --id Google.CloudSDK</code>.'],
    ['Sign in', '<code>gcloud init</code> signs you in and picks a project. Code on your laptop that uses client libraries needs <code>gcloud auth application-default login</code> too.'],
    ['Check it', '<code>gcloud version</code> and <code>gcloud config list</code>.']])}
<h3>The most important command of all</h3>
<p>Notice the last line in each box. Each has a command that means &ldquo;Who am I, and where?&rdquo; Get into the habit of typing it before each change. It takes two seconds.</p>
<p>The story behind it is always the same. Somebody has four customers and four windows open. In the third one they delete the old test data. It was not the third window.</p>
{ladder(
    '<p>Each cloud rents computers and storage. A command line tool talks to it.</p>',
    '<p>Map one need to the right service on each cloud and read an IAM policy.</p>',
    '<p>Install into a customer account through a scoped role, with private endpoints, keys they own and a budget.</p>',
    '<p>Design one product that installs the same way on three clouds, with region and model choices, provisioned capacity and a cost model the customer signs.</p>')}
{grow('Install the three CLIs and run the identity check on each.', 'Create a budget alert and a scoped role in your own practice account.', 'Write the cloud install guide a customer\u2019s platform team can follow without you.')}
{lab('A safe practice account', 'In your own AWS account (or an Azure subscription or Google Cloud project), first create a monthly budget of 10 dollars with an alert at 50 percent. Then create a role that may only read one bucket, assume it from the CLI, and prove with <code>aws s3 ls</code> that it can list that bucket and nothing else. Finally delete the role and the bucket, and check the next day that the bill shows almost nothing.')}
<h3>Your own play money</h3>
<p>Do the exercise in an account of your own, and first set the alarm for the bill. It is a good habit that you will need at customers too. And there is something else that you can only learn in your own account: how it feels if you forget something for three weeks and it carries on costing money.</p>
{stack([
    ['AWS CLI', 'Every AWS API from the shell', 'Customers on AWS, and reading what an install really did'],
    ['Azure CLI', 'Every Azure Resource Manager API from the shell', 'Customers on Azure, and what-if checks before a deploy'],
    ['Google Cloud CLI (gcloud)', 'Google Cloud APIs from the shell', 'Customers on Google Cloud'],
    ['Each cloud\u2019s web shell (CloudShell, Azure Cloud Shell, Cloud Shell)', 'A browser terminal already signed in', 'A locked down laptop where you cannot install anything'],
    ['Terraform or OpenTofu', 'Describe resources as code for any cloud', 'Repeatable installs, taught in the chapter on infrastructure as code']])}
''', kw=['AWS CLI', 'Azure CLI', 'gcloud', 'install', 'aws configure sso', 'az login', 'gcloud init', 'budget alert', 'practice account', 'beginner', 'expert'])

K.lesson('rosetta', 'One need, three names', f'''
<h3>The bread roll</h3>
<p>In Hamburg it is a Rundstück, in Berlin a Schrippe, in Munich a Semmel, in Stuttgart a Weckle. If you ask for a Schrippe in Munich, the woman behind the counter looks at you. She has 40 of them lying in front of her.</p>
{viz('fdcloudrosetta')}
<h3>The small difference</h3>
<p>In the animation somebody wants to store files, and the customer uses Azure. Three names appear, and then comes the step that matters: &ldquo;the difference that bites&rdquo;. In Azure there is an extra storey above the container, and the rules for the network are attached to this one. If you do not know this, you look for the setting in the wrong place and tell the customer it does not exist.</p>
<p>And the last step is a question, not a command. &ldquo;Which storage account, and is access from outside switched off?&rdquo; With this one question the cloud team knows that you have done this before.</p>
<p>Type in a need of your own, for example something with a queue.</p>
{table(['Need', 'AWS', 'Azure', 'Google Cloud'], [
    ['Virtual machine', 'EC2', 'Virtual Machines', 'Compute Engine'],
    ['Managed Kubernetes', 'EKS', 'AKS', 'GKE'],
    ['Containers without a cluster', 'ECS with Fargate, App Runner', 'Container Apps', 'Cloud Run'],
    ['Functions', 'Lambda', 'Functions', 'Cloud Run functions'],
    ['Object storage', 'S3', 'Blob Storage', 'Cloud Storage'],
    ['Managed Postgres', 'RDS or Aurora', 'Database for PostgreSQL', 'Cloud SQL or AlloyDB'],
    ['Queue', 'SQS', 'Service Bus or Queue Storage', 'Pub/Sub'],
    ['Secrets', 'Secrets Manager', 'Key Vault', 'Secret Manager'],
    ['Encryption keys', 'KMS', 'Key Vault keys or Managed HSM', 'Cloud KMS'],
    ['Private access to a service', 'PrivateLink (interface endpoints)', 'Private Endpoint (Private Link)', 'Private Service Connect'],
    ['Managed AI models', 'Amazon Bedrock', 'Microsoft Foundry', 'Gemini Enterprise Agent Platform']])}
<h3>You do not have to learn this table by heart</h3>
<p>Learn the left-hand column. If you know that you need a queue, a store for files, a place for secrets and a database, you can find the name on the customer&rsquo;s building in five minutes. If you only know &ldquo;I need S3&rdquo;, you are the one with the Schrippe.</p>
{note('Names change. Microsoft renamed Azure AI Foundry to Microsoft Foundry in November 2025, and in April 2026 Google renamed Vertex AI to Gemini Enterprise Agent Platform. The customer may still use the old names in documents and policies, so learn both.', 'warn')}
{run('cloudports')}
<h3>The same file, three counters</h3>
<p>In the output of the program the same small file goes to three customers. The app says each time only: &ldquo;Put this away.&rdquo; What happens underneath looks completely different: other names, other addresses, other words. The app does not see any of it.</p>
{ts('model_ports.ts', PORTS_TS, {2: 'The app depends on this small interface, never on a provider SDK directly.', 6: 'Each adapter keeps the provider\u2019s names and settings inside it.', 30: 'One switch, read from the customer\u2019s settings, picks the adapter.', 37: 'The same app code runs against all three.'})}
{versus('How far to abstract the cloud', ['Choice', 'Gain', 'Cost'], [
    ['Call each provider SDK all over the code', 'Fastest first week', 'A second cloud means a rewrite'],
    ['A thin interface per need (storage, queue, model)', 'New cloud means one adapter, tests stay the same', 'You may hide a useful provider feature'],
    ['A heavy multi-cloud framework', 'Looks portable on a slide', 'Lowest common features, and a new tool for the customer to run']],
    'Write thin adapters for the few needs your app really has, and let each one use its provider fully.')}
<h3>Not too much either</h3>
<p>It is tempting to build something that can handle all clouds and everything they offer. This is like a remote control with 90 buttons for all devices. Nobody finds louder any more. Take the three or four things that your app really needs and write a small translation for each. Leave the rest alone until a customer needs it.</p>
''', kw=['EC2', 'EKS', 'AKS', 'GKE', 'S3', 'Blob Storage', 'Cloud Storage', 'SQS', 'Pub/Sub', 'Key Vault', 'KMS', 'Secrets Manager', 'Bedrock', 'Microsoft Foundry', 'Gemini Enterprise Agent Platform', 'adapter'])

K.lesson('network', 'Private networks, private endpoints and keys', f'''
<h3>The courtyard gate</h3>
<p>In an old apartment block the flats are around a courtyard. The children run across to each other, nobody locks anything. Towards the street there is a gate. What comes in and what goes out goes through there, and the caretaker sees it.</p>
<p>Now there is a bakery in the building next door. One could go out through the gate, along the street and in at the front. Or somebody makes a small door in the wall between the courtyard and the bakery. The way is shorter, and nobody on the street sees what you have bought.</p>
<p>This small door is the private endpoint.</p>
{table(['Concept', 'AWS', 'Azure', 'Google Cloud', 'Why the customer cares'], [
    ['Private network', 'VPC', 'Virtual network (VNet)', 'VPC network', 'Your app runs inside their address range and firewall rules'],
    ['Reach a cloud service privately', 'Interface VPC endpoint (PrivateLink)', 'Private Endpoint', 'Private Service Connect', 'Data to storage and models never crosses the internet'],
    ['Leave the network on purpose', 'NAT gateway, egress firewall', 'NAT gateway, Azure Firewall', 'Cloud NAT, firewall policies', 'Every outbound address must be on an allow list'],
    ['Connect to the office', 'Site-to-Site VPN, Direct Connect', 'VPN Gateway, ExpressRoute', 'Cloud VPN, Cloud Interconnect', 'Your service may need data that still lives in their data centre'],
    ['Keys the customer controls', 'KMS customer managed key', 'Key Vault customer managed key', 'Cloud KMS CMEK', 'They can revoke the key and lock the data, which is what auditors ask for']])}
{steps('Questions to send before you design', [
    '<b>Region</b>: which regions may hold the data and run the model.',
    '<b>Network</b>: do we deploy into an existing VPC or VNet, and which subnets and address ranges are ours.',
    '<b>Egress</b>: is there any outbound internet, and if so through which proxy or firewall, with what approval time for a new address.',
    '<b>Private endpoints</b>: which cloud services must be reached privately, and who creates the endpoints and their DNS records.',
    '<b>Keys</b>: provider managed keys, or a customer managed key in their key service, and who may use it.',
    '<b>Identity</b>: how our workload gets its credentials. Managed identities or workload identity beat stored keys.'])}
<h3>Send the questions before you draw</h3>
<p>These six questions belong in an email, a week before the first meeting. Each of them can overturn your whole plan. If you are only told in the meeting that nothing is allowed out at all, your beautiful drawing is waste paper, and eight people are watching while you notice.</p>
<p>The question about how long a new address takes is the one that most people forget. If the answer is &ldquo;ten working days&rdquo;, then you had better know on the first day which five addresses you need.</p>
{deep('Private endpoints need DNS too', '<p>A private endpoint gives the service a private IP address inside the customer\u2019s network. The service still has its public name, so the customer\u2019s DNS must answer that name with the private address, usually through a private DNS zone linked to the network. When this step is missed, the app resolves the public address, the firewall drops the traffic, and the error looks like a timeout. When a call to storage or a model hangs only inside the customer network, check DNS first with <code>nslookup</code> from a pod or VM in that network.</p>')}
<h3>The door is there, but the sign is wrong</h3>
<p>This is the classic mistake with the small door. It has been built, everything is right, and still nothing gets through. Because on the noticeboard it still says: &ldquo;Bakery: out of the gate, turn left.&rdquo; People go to the gate, and there the caretaker says no.</p>
<p>The noticeboard is the phone book of the network. It has to know that from now on the bakery is in the courtyard. If something only hangs inside the customer&rsquo;s network and works everywhere else, look at the board first.</p>
{see('cyber-security', 'cy-cloud', 'Cloud security', 'The shared responsibility model, identity, network controls and logging in the cloud.')}
''', kw=['VPC', 'VNet', 'private endpoint', 'PrivateLink', 'Private Service Connect', 'egress', 'NAT gateway', 'ExpressRoute', 'Direct Connect', 'customer managed key', 'CMEK', 'private DNS zone'])

K.lesson('byoc', 'Installing into the customer\u2019s account', f'''
<h3>The chimney sweep</h3>
<p>Once a year the chimney sweep comes. They have to get up onto the roof and to the stove. You open the door for them, they do their work, you sign, they leave. You do not give them a key, and they do not ask for one. If they said &ldquo;It would be easier if I could have one for all the rooms&rdquo;, you would look for another one.</p>
{steps('How a BYOC install is approved', [
    '<b>You send</b> the exact permissions the installer needs, as a policy file, with one line explaining each permission.',
    '<b>Their security team reviews</b> it. Expect questions on every wildcard. This often takes the longest.',
    '<b>Their cloud team creates</b> the role in their account, with a trust policy that names your account and an external ID.',
    '<b>You assume the role</b> for the install, and every call is logged in their audit trail (CloudTrail, Azure Activity Log, Cloud Audit Logs).',
    '<b>After go live</b> they cut the role down to what day to day running needs, or remove it and run upgrades themselves.'])}
<h3>A line for each permission</h3>
<p>In the first step there is something that makes the difference between three weeks and three days. Send not only the list of permissions but behind each one a sentence on why. &ldquo;Read objects from this bucket: this is where the claims are.&rdquo; &ldquo;Create a database: once, on the first day, after that no longer.&rdquo;</p>
<p>The reviewer reads this and does not have to ask. Every question they do not have to ask is worth two days.</p>
{cfg('trust-policy.json', TRUST, {7: 'Only this role in the vendor account (a made up account number) may step in.', 8: 'Step in means AssumeRole, which returns short lived credentials.', 10: 'The external ID protects against the confused deputy problem: another customer of the vendor cannot trick it into using this role.'}, 'json')}
<h3>The password for collecting the child</h3>
<p>In the kindergarten somebody new is coming to collect the child. The teacher knows the company that sends them, &ldquo;the people from the taxi service&rdquo;. But the taxi service collects for twenty families. So the parents agreed on a word that only applies to this child.</p>
<p>This is the external ID. Without it somebody else, who is also a customer of the same service, could give the wrong address, and the taxi would drive there in good faith.</p>
{cfg('installer-permissions.json', PERMS, {7: 'Name the action and the resource. No s3:* on *.', 14: 'Models only in the region the data may live in.', 18: 'An explicit Deny beats every Allow, so HR data stays out of reach even if someone widens an Allow later.'}, 'json')}
{run('iameval')}
<h3>Four answers, two kinds of no</h3>
<p>The report from the first week may be read: yes. The list of salaries: no, and it says &ldquo;explicit&rdquo;. Deleting: no, and it says &ldquo;implicit&rdquo;. What is the difference? With the salaries somebody has written: never. With deleting nobody has written anything, and what is not allowed is forbidden.</p>
<p>The first kind is stronger. If somebody is generous in half a year and permits everything, the salaries still stay closed. It is worth writing a &ldquo;never&rdquo; in front of the things that really must not happen.</p>
<p>And the last two lines: the same model, permitted in Frankfurt, not in America. One rule and the whole question of residency is answered.</p>
{table(['Need', 'AWS', 'Azure', 'Google Cloud'], [
    ['Let an outside party act in your account', 'IAM role with a trust policy and external ID', 'Azure Lighthouse, or a service principal or managed application', 'Grant a role to the vendor\u2019s service account, or let it impersonate one of yours'],
    ['Credentials for a workload in the cloud', 'IAM role for the instance or pod (IRSA, EKS Pod Identity)', 'Managed identity, workload identity federation', 'Attached service account, Workload Identity Federation'],
    ['See every call made', 'CloudTrail', 'Activity Log', 'Cloud Audit Logs']])}
{cfg('cli-checks.sh', CLI_SH, {2: 'Prove which account and role you are using before you change anything.', 7: 'Short lived credentials for the customer\u2019s role. They expire on their own.', 11: 'EC2 can check permissions and parameters without creating anything.', 13: 'Azure shows what a template would create, change or delete.', 16: 'Which models this account may call in the region the data lives in.'}, 'bash')}
{see('ethical-hacking', 'eh-cloud', 'Cloud security testing', 'How over broad roles and public buckets are found, so you never hand a customer one.')}
''', kw=['BYOC', 'cross-account role', 'AssumeRole', 'trust policy', 'external ID', 'confused deputy', 'least privilege', 'explicit deny', 'implicit deny', 'CloudTrail', 'Azure Lighthouse', 'service account impersonation', 'managed identity'])

K.lesson('models', 'Managed models, regions and quotas', f'''
<h3>The ice cream van in the village</h3>
<p>In the city the ice cream parlour has 40 kinds. The van that comes to the village on Wednesdays has six. Pistachio is not among them. You can stand there and explain that you had pistachio in the city last week and it was very good. The man believes you.</p>
{viz('fdcloudregion')}
<h3>Six regions and no answer</h3>
<p>In the animation somebody demonstrated the large model, in America, and everybody was delighted. Then a lawyer says: the data stays in the United Kingdom. Of six regions one is left. And there the large model is not available. Result: none.</p>
<p>This is not a mistake in the animation. It is something that happens to people in week nine, after a contract has been signed. Choose the middle model and the European rule, and two are left.</p>
<p>Do this filtering before the first demonstration. Then you show the customer from the beginning what they can really get. Nobody misses pistachio if they did not know that it exists.</p>
{table(['Question', 'Where to check', 'What it changes'], [
    ['Is the model offered in the region the data must stay in', 'The provider\u2019s model availability page, and a list call from the customer\u2019s own account', 'Model choice, or the region'],
    ['Does the call stay in that region', 'The docs on cross-region and global inference for that platform', 'Data residency promises in the contract'],
    ['How many tokens or requests per minute may this account use', 'The quota page of the account or subscription', 'Peak load, and whether to ask for an increase weeks early'],
    ['On demand or provisioned capacity', 'Pricing pages: Bedrock Provisioned Throughput, provisioned throughput units in Foundry, Provisioned Throughput on Google Cloud', 'Cost shape and latency at peak'],
    ['Is the private endpoint supported for this service', 'The service\u2019s networking docs', 'Whether the customer\u2019s no internet rule can be met']])}
{run('ptbreakeven')}
<h3>Taxi or monthly ticket</h3>
<p>Two prices: per journey, or a flat rate per month. In the output you can see where it turns. At 500 million a month the journeys cost 2,000 and the flat rate 14,600. At 2,000 million still the journeys. At 4,000 it tips: 16,000 against 14,600.</p>
<p>The prices in this example are invented. The shape is always the same. Almost all projects begin at the top of this table and stay there for longer than people think. Whoever buys the monthly ticket on the first day because they are planning for success pays for months for empty seats.</p>
{deep('On demand or provisioned', '<p>On demand means you pay per token and share capacity with other customers in that region, within your account\u2019s quota. When the region is busy, calls may be throttled. Provisioned capacity means you reserve throughput for a term and pay per hour whether you use it or not. It suits steady high volume and strict latency targets. Size it for the busy minute, not the average, and check the minimum term on the provider\u2019s page before you promise it to a customer.</p>')}
{story('One mistyped input takes S3 down in us-east-1', '28 February 2017', '<p>At 9:37 a.m. Pacific time an AWS engineer, following an established playbook, ran a command to remove a few servers from an S3 billing subsystem. One input was entered incorrectly, and a much larger set of servers was removed, including ones the S3 index and placement subsystems needed. S3 in the Northern Virginia region was not fully back until 1:54 p.m., and many services that depended on it failed too. Even the AWS status page could not be updated for a while, because it depended on S3. AWS changed the tool so it removes capacity slowly and refuses to go below a safe minimum. For an FDE the lesson is to know which region your customer runs in, what depends on it, and what the plan is when it is down.</p>', 'https://aws.amazon.com/message/41926/')}
<h3>Even the noticeboard was in the building</h3>
<p>In this story there is a detail that one should remember. The page on which it says whether everything is running was itself dependent on what had failed. So it said that everything was fine.</p>
<p>Ask yourself this about your own project. If the customer&rsquo;s cloud is down, where do you write that it is down? If the answer is &ldquo;in the tool that runs there&rdquo;, you need a second one, even if it is a list with telephone numbers on paper.</p>
{field('the model is not in their region', [
    ['The customer\u2019s data must stay in one country and the model is not offered there', 'Offer the best model that is in region, with eval results, and let the customer choose. Never route around the rule'],
    ['A quota of tokens per minute is too low for the launch', 'Ask for an increase weeks before go live, with your peak estimate and the business reason'],
    ['Throttling at the busy hour', 'Retry with backoff, queue requests, and consider provisioned capacity for the steady part of the load'],
    ['The whole region is down', 'Agree in advance whether a second region is allowed, and test the switch before you need it']])}
''', kw=['region', 'data residency', 'model availability', 'quota', 'tokens per minute', 'throttling', 'provisioned throughput', 'on demand', 'PTU', 'cross-region inference', 'S3 outage 2017', 'us-east-1'])

K.lesson('cost', 'Cost before you deploy, budgets and buying', f'''
<h3>The phone bill after the holiday</h3>
<p>In former times one came back from a holiday and three weeks later there was a phone bill for 340 euros. Nobody had done anything stupid. The phone had been downloading something in the background, every night, politely and quietly. The cloud works like this too. It never asks &ldquo;Are you sure?&rdquo;</p>
{steps('Cost before the first deploy', [
    '<b>List</b> every resource the install creates: compute, GPUs, storage, databases, network transfer, model tokens.',
    '<b>Price it</b> with the AWS Pricing Calculator, the Azure pricing calculator or the Google Cloud Pricing Calculator, for the region you will use.',
    '<b>Add the model</b>: tokens per task times tasks per month, at the provider\u2019s price for that model and region.',
    '<b>Write it down</b> as low, expected and high, and get the cost owner to agree in writing.',
    '<b>Tag</b> every resource with the same keys, such as project, owner and environment, so the bill can be filtered.',
    '<b>Budget</b> with alerts at 50, 80 and 100 percent, and a forecast alert, sent to you and to the customer\u2019s owner.'])}
{cfg('budget.json', BUDGET_JSON, {2: 'A clear name the customer\u2019s finance team will recognise.', 5: 'The monthly limit agreed with the cost owner.'}, 'json')}
{cfg('notify.json', NOTIFY_JSON, {4: 'ACTUAL fires on money already spent.', 6: 'Percent of the budget.', 13: 'FORECASTED fires early, when the month is on track to pass the limit.'}, 'json')}
{cfg('create-budget.sh', BUDGET_SH, {1: 'One command creates the budget and its alerts from the two files.', 4: 'The same idea on the other two clouds.'}, 'bash')}
{run('budgetwatch')}
<h3>The alarm rang and nobody came</h3>
<p>In the output 5,000 have been agreed. In the middle of the month somebody carries out a load test, and for ten days it costs 300 instead of 120. On day 15 the first message comes, on the 20th the second, on the 26th the third. At the end of the month it says 5,700.</p>
<p>Three alarms, all correct, all on time. And the last line: &ldquo;Nothing was switched off.&rdquo; A smoke detector does not put out a fire. So next to every alarm there must be a name, and this person must be allowed to switch something off without asking three others first.</p>
{deep('Marketplace private offers', '<p>Many enterprises prefer to buy software through their cloud\u2019s marketplace (AWS Marketplace, the Microsoft commercial marketplace, Google Cloud Marketplace). A private offer is a custom price and terms made for one customer and accepted inside their cloud account, so the charge arrives on the cloud bill they already pay. It can skip a new vendor setup in procurement, and on Azure eligible purchases can count toward the customer\u2019s Azure consumption commitment. Your sales and finance teams own the offer. The FDE needs to know it exists, because it decides which account the product is installed and billed in.</p>')}
{field('cost surprises', [
    ['A load test runs all weekend on GPUs', 'Shut down test resources with a schedule, and tag them so they are easy to find'],
    ['Data transfer between regions or out to the internet', 'Keep the app, data and model in one region, and price the transfer that remains'],
    ['Logs grow without limit', 'Set retention on every log group and bucket the day you create it'],
    ['The customer asks why the bill doubled', 'Filter the bill by your tags and explain it line by line. Untagged resources make this impossible']])}
{tmpl('cost estimate to the customer', """Subject: fde-assistant, monthly cloud cost estimate (eu-central-1)

Basis: 400 users, 20 tasks each per working day, about 3,000 tokens per task.
Low / expected / high: 2,500 / 3,800 / 5,500 dollars a month.
Biggest lines: model tokens (55 percent), GPU node for the reranker (25 percent), storage and logs.
Budget: 5,000 dollars a month, alerts at 50, 80 and 100 percent and on forecast, sent to you and to me.
Tags on every resource: project=fde-assistant, owner=claims-it, env=prod.
Decision needed from you: approve the budget, and name who acts on an alert.""")}
<h3>Three numbers instead of one</h3>
<p>&ldquo;It will cost 3,800 a month.&rdquo; If it is 4,300 in the end, you were wrong. &ldquo;Probably 3,800, if things go quietly 2,500, if everybody loves it 5,500.&rdquo; If it is 4,300, you were right. This is not a trick. It is honest, because you really do not know, and the person who has to approve it needs to know how bad it can get.</p>
''', kw=['pricing calculator', 'cost estimate', 'tags', 'labels', 'budget', 'budget alert', 'forecast', 'marketplace', 'private offer', 'committed spend', 'data transfer'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a forgotten machine costs</h3>
<p>An example calculation. For a test somebody starts two machines with graphics cards, at 4 euros an hour each. On Friday at five they go home. On Monday at nine they notice: 64 hours times 8, so 512 euros. That is annoying.</p>
<p>And now the version without a label. Nobody notices it on Monday, since it is not clear who it belongs to. Three months at 730 hours: 17,520 euros. Then somebody asks around. The person who started it has forgotten long ago. Writing a label on it takes ten seconds.</p>
<h3>A second example: the weather forecasts of Punta Arenas</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Punta Arenas in the south of Chile a company advises ships that sail through the Strait of Magellan. Camila Rojas was to install an assistant for it that reads radio messages and harbour reports and puts together a summary every morning. In the office in Santiago everything ran on AWS.</p>
<p>The first email she wrote had six questions. The answer to the second was: &ldquo;We have Google, since 2019, because of the maps.&rdquo; She had not expected this. She had 40 places in the code where files were stored in S3. In the evening she counted what the app actually needed. Put a file away, fetch a file, ask the model, read a secret. Four things. She wrote a small translation for each, and it took her two days. The 40 places became one line each.</p>
<p>The company&rsquo;s administrator, Esteban, had a wall. Nothing was allowed to go out onto the internet, for a competitor had once read along. She asked for a small door to the storage and one to the model. He built them on Tuesday. On Wednesday nothing worked. Time-out. Esteban suspected her app, she suspected his door. They entered the name on a machine in his network, and out came an address on the internet. The noticeboard. One entry, and it worked. They had been polite to one another for four hours, and it had not been easy.</p>
<p>For the installation she had asked for eleven permissions and written a sentence next to each. Esteban crossed out two. &ldquo;You do not need this one if I create the bucket myself.&rdquo; He was right. After the last day he took away seven more, and she had asked him to.</p>
<p>And then the question of the model. She had shown the large one in Santiago. In the region that Esteban was allowed to use it was not available. She did not say anything about it at first but had 60 old radio messages summarised by both. The captain who judged them, Don Aurelio, found the smaller one better with 9 of them, and with 48 he saw no difference. With three he preferred the large one. &ldquo;Take the one that is there,&rdquo; he said.</p>
<p>She had calculated 180 dollars a month, at most 300. In the third month it was 296. Esteban got the message at 80 percent, looked at the labels, and found it: a ship was sending its position every ten seconds instead of every ten minutes. He called the captain. It was Don Aurelio&rsquo;s nephew.</p>
<h3>A wrong belief: in the cloud all of this is taken care of</h3>
<p>&ldquo;We are in the cloud, so it is secure and it is backed up.&rdquo; You will hear this from people who are very good at their job, which is something different.</p>
<p>The provider looks after the building. The electricity, the doors to the hall, the hard disks. What you do in your room is up to you. If you leave the window open, they will not close it. If you delete your own files, then they have reliably deleted them. If you leave the light on, they will reliably send you the bill.</p>
<p>Ask with each thing: who does this, they or we? If nobody in the room can answer, you have found something.</p>
<h3>What you should take with you</h3>
<p>It is a hire car: you can drive, but look first where the light is. Ask for a room of your own. Before each change ask who you are and where. Learn the need and not the name. Small translations instead of a giant one. A small door needs an entry on the noticeboard. Permissions with a reason, and a &ldquo;never&rdquo; for what must never happen. Look at what is on the van before you rave about pistachio. And next to each alarm there is a name.</p>
<p>Something for today: look through your bank statement for something that is debited each month. Find one that you no longer use. Almost everybody finds one.</p>
{recap([
    '<b>Their cloud</b>: accounts, subscriptions and projects are the billing and permission boundary. Ask for your own, and read the central guard rails first.',
    '<b>One need, three names</b>: keep the translation table, and write thin adapters for the few needs your app has.',
    '<b>Network and keys</b>: private endpoints need DNS, egress needs an allow list, and customer managed keys let them lock their data.',
    '<b>BYOC</b>: a role with a trust policy and external ID, least privilege with an explicit deny, every call in their audit log, cut back after go live.',
    '<b>Models and cost</b>: check model availability and quota in the required region, pick on demand or provisioned on the numbers, price it before deploy, tag everything and set budget alerts someone acts on.'],
    'Ship and operate 5.3: on-prem, private cloud and air-gapped deployments.')}
{files('Two tasks: find resources that miss required tags, and decide an IAM request the way AWS does.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is the billing and permission boundary called on Azure?', ['A project', 'A subscription', 'A bucket', 'A region'], 1, 'Azure\u2019s word.', 'AWS has accounts, Azure has subscriptions, Google Cloud has projects.')
K.quiz('e', 'Which service stores files as objects on Google Cloud?', ['Cloud Storage', 'Blob Storage', 'S3', 'Pub/Sub'], 0, 'One need, three names.', 'S3 on AWS, Blob Storage on Azure, Cloud Storage on Google Cloud.')
K.quiz('e', 'What does a budget alert do when spending passes its threshold?', ['Stops every resource', 'Sends a notification, and nothing stops unless you wire an action to it', 'Deletes the account', 'Lowers prices'], 1, 'It only rings.', 'Alerts tell people. Only an action you add, or a hard quota, stops spend.')
K.quiz('m', 'Why add an external ID condition to a role that a vendor may assume?', ['It makes the role faster', 'It stops another customer of the vendor from tricking the vendor into using your role', 'It encrypts the data', 'It is required for every role'], 1, 'Confused deputy.', 'The vendor must present the ID that only this customer gave it.')
K.quiz('m', 'In AWS policy evaluation, a request matches one Allow and one Deny. What happens?', ['Allowed', 'Denied, an explicit deny always wins', 'The first statement wins', 'It depends on the region'], 1, 'Deny first.', 'Explicit deny, then allow, otherwise implicit deny.')
K.quiz('m', 'Calls to a storage service hang only from inside the customer network, which uses a private endpoint. What do you check first?', ['The bucket size', 'That DNS returns the private address of the endpoint', 'The model version', 'The budget'], 1, 'Name to address.', 'Without the private DNS zone the app resolves the public address, which the firewall drops.')
K.quiz('m', 'The data must stay in one country and the model you planned is not offered there. What does a strong FDE do?', ['Call the model in another country quietly', 'Offer the best in region model with eval results and let the customer decide', 'Cancel the project', 'Copy the data to a laptop'], 1, 'Never route around the rule.', 'Show the trade with numbers and let the owner choose.')
K.quiz('h', 'When does provisioned throughput usually beat on demand?', ['Low and spiky traffic', 'Steady high volume or strict latency at peak', 'Never', 'Only for tests'], 1, 'You pay for it all the time.', 'Reserved capacity pays off when it is busy most hours.')
K.quiz('h', 'A customer wants to buy your product through their cloud marketplace with a private offer. Why does that matter to the FDE?', ['It changes the programming language', 'It decides which account the product is billed and often installed in, and can count toward their cloud commitment', 'It removes the security review', 'It makes the product free'], 1, 'Follow the bill.', 'Procurement path and install target are linked.')
K.quiz('h', 'Which is the least privilege installer policy?', ['s3:* on *', 'Named S3 actions on one bucket, model calls in one region, and an explicit deny on the HR prefix', 'AdministratorAccess for a week', 'No policy, use the root user'], 1, 'Name action and resource.', 'Every wildcard will be questioned by the customer\u2019s reviewer.')
K.quiz('x', 'Interview: a bank asks you to install your AI service in their AWS account. Walk us through the first two weeks.', ['Ask for admin and start building', 'Agree region, network, egress, keys and cost owner, send a least privilege role with a trust policy and external ID for review, check model availability and quota in region, set tags and budgets, then install with dry runs and their audit log on', 'Install in our account and send them a link', 'Wait for them to write the plan'], 1, 'Rules, role, region, cost.', 'A strong answer names the approvals, the scoped role, residency, quota and cost before any resource is created.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'The S3 command ran at 9:37 a.m. and S3 was fully back at 1:54 p.m. How many minutes was that?', '257', 'Count hours and minutes.', ['9:37 to 1:37 p.m. is 4 hours, 240 minutes.', '1:37 to 1:54 is 17 minutes.', eq('240 + 17 = 257 minutes')], check=257)
K.calc('e', 'A made up budget is 5,000 dollars with alerts at 50, 80 and 100 percent. At what spend does the 80 percent alert fire?', '4000', 'Percent of the budget.', ['80 percent is 0.8.', '0.8 &times; 5,000.', eq('4,000 dollars')], check=4000)
K.calc('m', '400 users each run 20 tasks a day for 22 working days, at 3,000 tokens per task. How many million tokens a month?', '528', 'Multiply it out.', ['400 &times; 20 &times; 22 = 176,000 tasks.', '176,000 &times; 3,000 = 528,000,000 tokens.', eq('528 million tokens')], check=528)
K.calc('m', 'At a made up 4 dollars per million tokens, what do 528 million tokens cost a month?', '2112', 'Millions times price.', ['528 million tokens.', '528 &times; 4.', eq('2,112 dollars a month')], check=2112)
K.calc('h', 'One made up provisioned unit costs 20 dollars an hour, and a month has 730 hours. On demand costs 4 dollars per million tokens. Above how many million tokens a month is one unit cheaper?', '3650', 'Set the two costs equal.', ['One unit: 20 &times; 730 = 14,600 dollars a month.', '14,600 / 4 = 3,650.', eq('above 3,650 million tokens a month, if one unit can serve the load')], check=3650)
K.calc('h', 'A quota allows 200,000 tokens per minute. Each task uses 3,000 tokens and the busy hour has 3,000 tasks spread evenly. What share of the quota is used?', '25', 'Tokens per minute over the quota.', ['3,000 tasks per hour is 50 tasks per minute.', '50 &times; 3,000 = 150,000 tokens per minute.', eq('150,000 / 200,000 = 0.75, so 75 percent used and 25 percent left')], check=25)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('tagaudit', 'e', 'Find untagged resources',
         '<p>Write <code>missing_tags(resources, required)</code>. resources is a list of dicts with <code>name</code> (a string) and <code>tags</code> (a dict). required is a list of tag keys. Return the names of the resources that lack at least one required key or have an empty value for it, in the order given.</p>',
         '''
def missing_tags(resources, required):
    # your code here
    pass
''', [('missing_tags([{"name": "db", "tags": {"project": "fde", "owner": "it"}}, {"name": "gpu", "tags": {"project": "fde"}}], ["project", "owner"])', ['gpu']),
      ('missing_tags([], ["project"])', []),
      ('missing_tags([{"name": "a", "tags": {"project": ""}}, {"name": "b", "tags": {"project": "x"}}], ["project"])', ['a']),
      ('missing_tags([{"name": "a", "tags": {}}, {"name": "b", "tags": {}}], [])', [])],
         '''
def missing_tags(resources, required):
    out = []
    for r in resources:
        if any(not r["tags"].get(key) for key in required):
            out.append(r["name"])
    return out
''', 'Use dict.get so a missing key and an empty value are both treated as missing.', '<p>Untagged resources are the ones nobody can explain on the bill, so this check belongs in every install pipeline.</p>')
K.assign('decide', 'm', 'Decide an IAM request',
         '<p>Write <code>decide(statements, action, resource)</code>. statements is a list of dicts with <code>effect</code> (<code>"Allow"</code> or <code>"Deny"</code>), <code>action</code> and <code>resource</code>, each a pattern where <code>*</code> matches any text. Return <code>"explicit deny"</code> if any Deny matches both, else <code>"allow"</code> if any Allow matches both, else <code>"implicit deny"</code>. Use <code>fnmatch.fnmatchcase</code> for the patterns.</p>',
         '''
from fnmatch import fnmatchcase

def decide(statements, action, resource):
    # your code here
    pass
''', [('decide([{"effect": "Allow", "action": "s3:Get*", "resource": "bkt/*"}], "s3:GetObject", "bkt/a.csv")', 'allow'),
      ('decide([{"effect": "Allow", "action": "s3:*", "resource": "bkt/*"}, {"effect": "Deny", "action": "s3:*", "resource": "bkt/hr/*"}], "s3:GetObject", "bkt/hr/pay.csv")', 'explicit deny'),
      ('decide([{"effect": "Deny", "action": "s3:*", "resource": "bkt/hr/*"}, {"effect": "Allow", "action": "s3:*", "resource": "bkt/*"}], "s3:GetObject", "bkt/hr/pay.csv")', 'explicit deny'),
      ('decide([{"effect": "Allow", "action": "s3:GetObject", "resource": "bkt/*"}], "s3:DeleteObject", "bkt/a.csv")', 'implicit deny'),
      ('decide([], "s3:GetObject", "bkt/a.csv")', 'implicit deny')],
         '''
from fnmatch import fnmatchcase

def decide(statements, action, resource):
    allowed = False
    for st in statements:
        if fnmatchcase(action, st["action"]) and fnmatchcase(resource, st["resource"]):
            if st["effect"] == "Deny":
                return "explicit deny"
            allowed = True
    return "allow" if allowed else "implicit deny"
''', 'Look at every statement. A matching Deny returns at once, a matching Allow only sets a flag.', '<p>The order of statements never matters in AWS evaluation, which is why the third test puts the Deny first and the result is the same.</p>')

K.must('Their cloud', 'Accounts, subscriptions and projects are the boundary. Ask for your own and read the central guard rails before you design.')
K.must('Translate', 'One need, three names. Keep the table and write thin adapters for the few needs your app has.')
K.must('BYOC', 'A role with a trust policy and external ID, named actions on named resources, an explicit deny for what must never be touched, and every call in their audit log.')
K.must('Region and models', 'Check model availability, residency and quota in the required region, and choose on demand or provisioned on the numbers.')
K.must('Cost', 'Price it with the calculator before deploy, tag every resource, and set budget alerts that a named person acts on.')

T = K.topic(
    slug='fd-cloud', topic='fd-cloud', step=(1, 'Package and place', 'fd-s1', 'Containers, Kubernetes, the big clouds and disconnected sites.', 'Intermediate'),
    title='AWS, Azure and GCP for FDEs', short='AWS, Azure and GCP', badge='5.2', minutes=55,
    lead='Install into the customer\u2019s cloud: the account structure, one need mapped across three providers, private endpoints and keys, a least privilege role for bring your own cloud installs, managed models by region and quota, and cost before you deploy.',
    desc='AWS Azure Google Cloud for forward deployed engineers, cloud service mapping, private endpoint, BYOC cross-account role, external ID, IAM policy evaluation, Bedrock, Microsoft Foundry, model region availability, provisioned throughput, budgets, marketplace private offers',
    summary='Fit your install into the customer\u2019s cloud with a scoped role, private networking, the right region and model, and a cost estimate and budget agreed before anything runs.',
    keywords=['AWS', 'Azure', 'Google Cloud', 'BYOC', 'IAM', 'Bedrock', 'budget'],
    recap='<p>Read their guard rails, translate the need, install through a scoped role, keep models and data in region, and price it before you deploy.</p>',
    added='2026-12-19')
