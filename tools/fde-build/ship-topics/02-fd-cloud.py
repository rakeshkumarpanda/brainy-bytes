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
{talk('Imagine you are asked to cook dinner, but in a friend\u2019s kitchen. The oven is a different brand, the knives are in a drawer you have never opened, and the owner decides which cupboards you may use. You still know how to cook. You just have to find each tool and ask before you open the fridge. Cloud work as an FDE is like that. Your product may run on one cloud, but the customer has picked AWS, Azure or Google Cloud years ago, with their own accounts, networks and rules. You install into their kitchen.')}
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
{field('day one in a customer cloud', [
    ['They give you a login to the production account', 'Ask for a separate account, subscription or project for your install, so cost and blast radius stay apart'],
    ['A guard rail blocks your region or service', 'It is a central policy, not a bug. Ask the cloud platform team which regions and services are allowed before you design'],
    ['Nobody can tell you who pays for the GPUs', 'Agree the cost owner and a budget in writing before the first deploy'],
    ['They run two clouds', 'Ask which one holds the data. Install next to the data, not next to the people who asked']])}
{see('zero-trust', 'zt-aws', 'Zero trust on AWS', 'IAM, roles, SCPs and private access on AWS in full, from the defender\u2019s side.')}
{see('zero-trust', 'zt-azure', 'Zero trust on Azure', 'Entra ID, managed identities, Conditional Access and private endpoints.')}
{see('zero-trust', 'zt-gcp', 'Zero trust on Google Cloud', 'Service accounts, workload identity, VPC Service Controls and organization policies.')}
''', kw=['AWS', 'Azure', 'Google Cloud', 'account', 'subscription', 'project', 'resource group', 'organization', 'SCP', 'Azure Policy', 'organization policy'])

K.lesson('setup', 'Set up the three cloud command lines', f'''
{talk('Each cloud has a command line tool. It is like a remote control for that cloud: you type a short command and it creates, lists or deletes things for you. You will need all three, because you never know which cloud the next customer uses. Install them now, sign in to a practice account of your own, and set a small budget alarm first, so a mistake costs you a few dollars and not a few thousand.')}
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
{ladder(
    '<p>Each cloud rents computers and storage. A command line tool talks to it.</p>',
    '<p>Map one need to the right service on each cloud and read an IAM policy.</p>',
    '<p>Install into a customer account through a scoped role, with private endpoints, keys they own and a budget.</p>',
    '<p>Design one product that installs the same way on three clouds, with region and model choices, provisioned capacity and a cost model the customer signs.</p>')}
{grow('Install the three CLIs and run the identity check on each.', 'Create a budget alert and a scoped role in your own practice account.', 'Write the cloud install guide a customer\u2019s platform team can follow without you.')}
{lab('A safe practice account', 'In your own AWS account (or an Azure subscription or Google Cloud project), first create a monthly budget of 10 dollars with an alert at 50 percent. Then create a role that may only read one bucket, assume it from the CLI, and prove with <code>aws s3 ls</code> that it can list that bucket and nothing else. Finally delete the role and the bucket, and check the next day that the bill shows almost nothing.')}
{stack([
    ['AWS CLI', 'Every AWS API from the shell', 'Customers on AWS, and reading what an install really did'],
    ['Azure CLI', 'Every Azure Resource Manager API from the shell', 'Customers on Azure, and what-if checks before a deploy'],
    ['Google Cloud CLI (gcloud)', 'Google Cloud APIs from the shell', 'Customers on Google Cloud'],
    ['Each cloud\u2019s web shell (CloudShell, Azure Cloud Shell, Cloud Shell)', 'A browser terminal already signed in', 'A locked down laptop where you cannot install anything'],
    ['Terraform or OpenTofu', 'Describe resources as code for any cloud', 'Repeatable installs, taught in the chapter on infrastructure as code']])}
''', kw=['AWS CLI', 'Azure CLI', 'gcloud', 'install', 'aws configure sso', 'az login', 'gcloud init', 'budget alert', 'practice account', 'beginner', 'expert'])

K.lesson('rosetta', 'One need, three names', f'''
{talk('People in different countries call the same food by different names. A courgette in London is a zucchini in New York. The clouds are the same. A place to store files is S3 on AWS, Blob Storage on Azure and Cloud Storage on Google Cloud. The idea is the same, the name and a few details differ. Learn the idea once, keep a small translation table, and you can walk into any customer\u2019s cloud and know what to ask for.')}
{viz('fdcloudrosetta')}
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
{note('Names change. Microsoft renamed Azure AI Foundry to Microsoft Foundry in November 2025, and in April 2026 Google renamed Vertex AI to Gemini Enterprise Agent Platform. The customer may still use the old names in documents and policies, so learn both.', 'warn')}
{run('cloudports')}
{ts('model_ports.ts', PORTS_TS, {2: 'The app depends on this small interface, never on a provider SDK directly.', 6: 'Each adapter keeps the provider\u2019s names and settings inside it.', 30: 'One switch, read from the customer\u2019s settings, picks the adapter.', 37: 'The same app code runs against all three.'})}
{versus('How far to abstract the cloud', ['Choice', 'Gain', 'Cost'], [
    ['Call each provider SDK all over the code', 'Fastest first week', 'A second cloud means a rewrite'],
    ['A thin interface per need (storage, queue, model)', 'New cloud means one adapter, tests stay the same', 'You may hide a useful provider feature'],
    ['A heavy multi-cloud framework', 'Looks portable on a slide', 'Lowest common features, and a new tool for the customer to run']],
    'Write thin adapters for the few needs your app really has, and let each one use its provider fully.')}
''', kw=['EC2', 'EKS', 'AKS', 'GKE', 'S3', 'Blob Storage', 'Cloud Storage', 'SQS', 'Pub/Sub', 'Key Vault', 'KMS', 'Secrets Manager', 'Bedrock', 'Microsoft Foundry', 'Gemini Enterprise Agent Platform', 'adapter'])

K.lesson('network', 'Private networks, private endpoints and keys', f'''
{talk('A company\u2019s cloud network is like a gated housing estate. Houses inside talk to each other on private roads, and the gate decides what leaves and what enters. Many customers forbid traffic from their estate to the public internet, even to a cloud service such as storage or an AI model. A private endpoint is a private road built from inside the estate straight to that one service, so the data never crosses the public internet. Encryption keys are the house keys. Banks often want to hold those themselves.')}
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
{deep('Private endpoints need DNS too', '<p>A private endpoint gives the service a private IP address inside the customer\u2019s network. The service still has its public name, so the customer\u2019s DNS must answer that name with the private address, usually through a private DNS zone linked to the network. When this step is missed, the app resolves the public address, the firewall drops the traffic, and the error looks like a timeout. When a call to storage or a model hangs only inside the customer network, check DNS first with <code>nslookup</code> from a pod or VM in that network.</p>')}
{see('cyber-security', 'cy-cloud', 'Cloud security', 'The shared responsibility model, identity, network controls and logging in the cloud.')}
''', kw=['VPC', 'VNet', 'private endpoint', 'PrivateLink', 'Private Service Connect', 'egress', 'NAT gateway', 'ExpressRoute', 'Direct Connect', 'customer managed key', 'CMEK', 'private DNS zone'])

K.lesson('byoc', 'Installing into the customer\u2019s account', f'''
{talk('When a friend lends you their car, they give you the key for the drive and they can take it back. They do not give you the key to their house. Installing into a customer\u2019s cloud account works the same way. The customer creates a role that your installer may step into for a while. The role can do only the few things the install needs, in only the resources it needs. When the job is done, the customer can remove it in one click. This is often called bring your own cloud, or BYOC.')}
{steps('How a BYOC install is approved', [
    '<b>You send</b> the exact permissions the installer needs, as a policy file, with one line explaining each permission.',
    '<b>Their security team reviews</b> it. Expect questions on every wildcard. This often takes the longest.',
    '<b>Their cloud team creates</b> the role in their account, with a trust policy that names your account and an external ID.',
    '<b>You assume the role</b> for the install, and every call is logged in their audit trail (CloudTrail, Azure Activity Log, Cloud Audit Logs).',
    '<b>After go live</b> they cut the role down to what day to day running needs, or remove it and run upgrades themselves.'])}
{cfg('trust-policy.json', TRUST, {7: 'Only this role in the vendor account (a made up account number) may step in.', 8: 'Step in means AssumeRole, which returns short lived credentials.', 10: 'The external ID protects against the confused deputy problem: another customer of the vendor cannot trick it into using this role.'}, 'json')}
{cfg('installer-permissions.json', PERMS, {7: 'Name the action and the resource. No s3:* on *.', 14: 'Models only in the region the data may live in.', 18: 'An explicit Deny beats every Allow, so HR data stays out of reach even if someone widens an Allow later.'}, 'json')}
{run('iameval')}
{table(['Need', 'AWS', 'Azure', 'Google Cloud'], [
    ['Let an outside party act in your account', 'IAM role with a trust policy and external ID', 'Azure Lighthouse, or a service principal or managed application', 'Grant a role to the vendor\u2019s service account, or let it impersonate one of yours'],
    ['Credentials for a workload in the cloud', 'IAM role for the instance or pod (IRSA, EKS Pod Identity)', 'Managed identity, workload identity federation', 'Attached service account, Workload Identity Federation'],
    ['See every call made', 'CloudTrail', 'Activity Log', 'Cloud Audit Logs']])}
{cfg('cli-checks.sh', CLI_SH, {2: 'Prove which account and role you are using before you change anything.', 7: 'Short lived credentials for the customer\u2019s role. They expire on their own.', 11: 'EC2 can check permissions and parameters without creating anything.', 13: 'Azure shows what a template would create, change or delete.', 16: 'Which models this account may call in the region the data lives in.'}, 'bash')}
{see('ethical-hacking', 'eh-cloud', 'Cloud security testing', 'How over broad roles and public buckets are found, so you never hand a customer one.')}
''', kw=['BYOC', 'cross-account role', 'AssumeRole', 'trust policy', 'external ID', 'confused deputy', 'least privilege', 'explicit deny', 'implicit deny', 'CloudTrail', 'Azure Lighthouse', 'service account impersonation', 'managed identity'])

K.lesson('models', 'Managed models, regions and quotas', f'''
{talk('A shop chain does not stock every product in every town. The big store in the city has everything, the small one in a village has the basics. Cloud regions are like that for AI models. The newest models arrive in a few regions first, some never reach a smaller region, and each account may only buy a limited amount per minute. If the customer says the data must stay in Germany, the model you planned may simply not be on the shelf there.')}
{viz('fdcloudregion')}
{table(['Question', 'Where to check', 'What it changes'], [
    ['Is the model offered in the region the data must stay in', 'The provider\u2019s model availability page, and a list call from the customer\u2019s own account', 'Model choice, or the region'],
    ['Does the call stay in that region', 'The docs on cross-region and global inference for that platform', 'Data residency promises in the contract'],
    ['How many tokens or requests per minute may this account use', 'The quota page of the account or subscription', 'Peak load, and whether to ask for an increase weeks early'],
    ['On demand or provisioned capacity', 'Pricing pages: Bedrock Provisioned Throughput, provisioned throughput units in Foundry, Provisioned Throughput on Google Cloud', 'Cost shape and latency at peak'],
    ['Is the private endpoint supported for this service', 'The service\u2019s networking docs', 'Whether the customer\u2019s no internet rule can be met']])}
{run('ptbreakeven')}
{deep('On demand or provisioned', '<p>On demand means you pay per token and share capacity with other customers in that region, within your account\u2019s quota. When the region is busy, calls may be throttled. Provisioned capacity means you reserve throughput for a term and pay per hour whether you use it or not. It suits steady high volume and strict latency targets. Size it for the busy minute, not the average, and check the minimum term on the provider\u2019s page before you promise it to a customer.</p>')}
{story('One mistyped input takes S3 down in us-east-1', '28 February 2017', '<p>At 9:37 a.m. Pacific time an AWS engineer, following an established playbook, ran a command to remove a few servers from an S3 billing subsystem. One input was entered incorrectly, and a much larger set of servers was removed, including ones the S3 index and placement subsystems needed. S3 in the Northern Virginia region was not fully back until 1:54 p.m., and many services that depended on it failed too. Even the AWS status page could not be updated for a while, because it depended on S3. AWS changed the tool so it removes capacity slowly and refuses to go below a safe minimum. For an FDE the lesson is to know which region your customer runs in, what depends on it, and what the plan is when it is down.</p>', 'https://aws.amazon.com/message/41926/')}
{field('the model is not in their region', [
    ['The customer\u2019s data must stay in one country and the model is not offered there', 'Offer the best model that is in region, with eval results, and let the customer choose. Never route around the rule'],
    ['A quota of tokens per minute is too low for the launch', 'Ask for an increase weeks before go live, with your peak estimate and the business reason'],
    ['Throttling at the busy hour', 'Retry with backoff, queue requests, and consider provisioned capacity for the steady part of the load'],
    ['The whole region is down', 'Agree in advance whether a second region is allowed, and test the switch before you need it']])}
''', kw=['region', 'data residency', 'model availability', 'quota', 'tokens per minute', 'throttling', 'provisioned throughput', 'on demand', 'PTU', 'cross-region inference', 'S3 outage 2017', 'us-east-1'])

K.lesson('cost', 'Cost before you deploy, budgets and buying', f'''
{talk('Before you fill a shopping trolley, you look at the prices and decide how much you will spend. In the cloud there is no checkout: the bill arrives at the end of the month. So an FDE does the sum first, with the provider\u2019s pricing calculator, writes it down for the customer, tags every resource so the bill can be split, and sets an alarm that rings when spending runs ahead. The alarm only rings. It does not stop anything, so someone must be ready to act on it.')}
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
''', kw=['pricing calculator', 'cost estimate', 'tags', 'labels', 'budget', 'budget alert', 'forecast', 'marketplace', 'private offer', 'committed spend', 'data transfer'])

K.lesson('recap', 'Chapter summary', f'''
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
