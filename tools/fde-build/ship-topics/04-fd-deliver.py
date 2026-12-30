# Ship and operate 5.4: infrastructure as code, pipelines and safe releases. Checked against the SEC press release
# 2013-222 on Knight Capital (loss of more than 460 million dollars in the first 45 minutes of trading on 1 August
# 2012, 12 million dollar penalty) and the SEC order as quoted by J R Varma (new code not copied to one of eight
# servers, no second technician review, no written procedure), Microsoft's blog of 20 July 2024 (about 8.5 million
# Windows devices, under one percent) and CrowdStrike's preliminary post incident review (Channel File 291 released
# 04:09 UTC and reverted 05:27 UTC on 19 July 2024, staged canary rollout and customer control promised afterwards),
# the Linux Foundation's OpenTofu announcement (September 2023), the Terraform CLI docs (plan -out, -detailed-exitcode,
# -refresh-only, import blocks, prevent_destroy, terraform_data), GitHub Actions environments with required reviewers
# and self-hosted runners, GitLab CI manual jobs and resource_group, and Argo CD Application specs.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl, setup, stack

chapter('fd-deliver')
K = Kit()

# ------------------------------------------------------------------------------------------------ programs
K.code('driftcheck', r'''
# Compare three views of one customer install: the code (desired), the state file (last applied) and the real cloud.
# Desired differs from state: a change you are about to make. Real differs from state: drift someone made by hand.
desired = {
    "bucket.docs": {"versioning": True, "owner": "it-platform", "region": "eu-west-1"},
    "queue.jobs": {"retention_days": 7},
    "topic.alerts": {"protocol": "email"},
}
state = {
    "bucket.docs": {"versioning": True, "owner": "it-platform", "region": "eu-west-1"},
    "queue.jobs": {"retention_days": 7},
    "bucket.logs": {"versioning": False},
}
real = {  # what the cloud API returns today: someone turned versioning off in the web console
    "bucket.docs": {"versioning": False, "owner": "it-platform", "region": "eu-west-1"},
    "queue.jobs": {"retention_days": 7},
    "bucket.logs": {"versioning": False},
}

print("Drift (real cloud differs from the state file):")
for name in sorted(state):
    for key, was in state[name].items():
        now = real.get(name, {}).get(key)
        if now != was:
            print(f"  {name}.{key}: state says {was}, cloud says {now}")

print("Plan (code differs from the state file):")
adds = changes = destroys = 0
for name in sorted(set(desired) | set(state)):
    if name not in state:
        print(f"  + {name} will be created"); adds += 1
    elif name not in desired:
        print(f"  - {name} will be destroyed"); destroys += 1
    elif desired[name] != state[name]:
        print(f"  ~ {name} will be updated in place"); changes += 1
print(f"Plan: {adds} to add, {changes} to change, {destroys} to destroy.")
''')

K.code('windowfit', r'''
# Does the release, the checks AND a full rollback fit inside the change window the CAB approved?
from datetime import datetime, timedelta

window_start = datetime(2026, 3, 7, 1, 0)     # a made up Saturday window, 01:00 to 04:00
window_end = datetime(2026, 3, 7, 4, 0)
plan = [("Take a database backup", 25), ("Apply the infrastructure plan", 10), ("Deploy version 1.5.0", 15),
        ("Run smoke tests", 10), ("Watch the canary at 5 percent", 30), ("Go to 100 percent and watch", 30)]
rollback_minutes = 40          # measured in the staging rehearsal, not guessed
go_no_go_buffer = 15           # time to decide, with the customer, that it is going wrong

t = window_start
for task, minutes in plan:
    t += timedelta(minutes=minutes)
    print(f"{t:%H:%M}  done: {task}")
latest_safe_finish = window_end - timedelta(minutes=rollback_minutes + go_no_go_buffer)
print(f"Release ends at {t:%H:%M}. Last moment to decide on rollback: {latest_safe_finish:%H:%M}.")
print("Fits the window" if t <= latest_safe_finish else "Does NOT fit: cut scope or ask for a longer window")
''')

K.code('canaryctl', r'''
# A canary controller on made up numbers: raise traffic step by step and roll back above the error line
def canary(steps, error_rate, line, requests_per_step=10_000):
    failed = 0
    for share in steps:
        sent = requests_per_step * share // 100
        bad = round(sent * error_rate / 100)
        failed += bad
        print(f"  {share:3d}% of traffic: {bad:5d} of {sent:6d} failed ({error_rate}% vs line {line}%)")
        if error_rate > line:
            return f"rolled back at {share}%", failed
    return "released to 100%", failed

for name, rate in [("healthy release", 1), ("bad release", 8)]:
    for plan in ([1, 5, 25, 50, 100], [100]):
        print(f"{name}, steps {plan}:")
        result, failed = canary(plan, rate, line=3)
        print(f"  -> {result}, {failed} failed requests in total")
''')

K.code('expandcontract', r'''
# Expand and contract on SQLite: old and new code run against the same table during the release, so either can roll back
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE tickets (id INTEGER PRIMARY KEY, title TEXT, priority TEXT)")
db.executemany("INSERT INTO tickets (title, priority) VALUES (?, ?)",
               [("Printer jam", "low"), ("Payroll export fails", "high"), ("VPN slow", "medium")])

def old_code_reads():
    return db.execute("SELECT title, priority FROM tickets ORDER BY id").fetchall()

# Release 1, expand: add the new column. Old code does not know it exists and keeps working.
db.execute("ALTER TABLE tickets ADD COLUMN priority_level INTEGER")
db.execute("UPDATE tickets SET priority_level = CASE priority WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END")
print("old code after expand:", old_code_reads())

# Release 2: new code writes both columns, and reads the new one. Rolling back to old code is still safe.
def new_code_insert(title, level):
    word = {3: "high", 2: "medium", 1: "low"}[level]
    db.execute("INSERT INTO tickets (title, priority, priority_level) VALUES (?, ?, ?)", (title, word, level))
new_code_insert("Model answers in the wrong language", 3)
print("old code still reads the new row:", old_code_reads()[-1])

# Release 3, contract: only after every server runs new code and a backup exists.
db.execute("ALTER TABLE tickets DROP COLUMN priority")
print("columns now:", [r[1] for r in db.execute("PRAGMA table_info(tickets)")])
''')

K.code('releasegate', r'''
# A release gate for an AI feature: the model id and the prompt are release artefacts, pinned and re-tested together
import hashlib

def fake_model(model_id, prompt, text):
    # a stand in for a real model call: the candidate model replies in a slightly different format
    label = "refund" if "refund" in text.lower() or "money back" in text.lower() else "other"
    if model_id == "made-up-large-2026-06" and "money back" in text.lower():
        label = "Refund."            # same meaning, different format: exactly the kind of silent drift a gate catches
    return label

PROMPT_V7 = "Classify the ticket as refund or other. Reply with one lower case word."
CASES = [("I want a refund for order 12", "refund"), ("Where is my parcel", "other"),
         ("Please give me my money back", "refund"), ("Change my address", "other")]

def run_suite(model_id, prompt):
    passed = sum(fake_model(model_id, prompt, text) == want for text, want in CASES)
    return passed / len(CASES)

release = {"app": "1.5.0", "model": "made-up-large-2026-01", "prompt_sha": hashlib.sha256(PROMPT_V7.encode()).hexdigest()[:12],
           "threshold": 1.0}
print("release manifest:", release)
for candidate in ["made-up-large-2026-01", "made-up-large-2026-06"]:
    score = run_suite(candidate, PROMPT_V7)
    verdict = "roll forward" if score >= release["threshold"] else "hold: fix the prompt or the parser, then re-run"
    print(f"{candidate}: {score:.0%} of acceptance cases pass -> {verdict}")
''')

CANARY_TS = '''// A canary controller: raise traffic step by step, roll back when the error rate passes the line
type Step = { share: number; sent: number; failed: number };

function canary(steps: number[], errorRate: number, line: number, perStep = 10000): string {
  const log: Step[] = [];
  for (const share of steps) {
    const sent = Math.floor((perStep * share) / 100);
    const failed = Math.round((sent * errorRate) / 100);
    log.push({ share, sent, failed });
    if (errorRate > line) {
      const total = log.reduce((sum, s) => sum + s.failed, 0);
      return `rolled back at ${share}% after ${total} failed requests`;
    }
  }
  return "released to 100%";
}

console.log("bad release, careful steps:", canary([1, 5, 25, 50, 100], 8, 3));
console.log("bad release, big bang:     ", canary([100], 8, 3));
console.log("healthy release:           ", canary([1, 5, 25, 50, 100], 1, 3));'''

MAIN_TF = '''terraform {
  required_version = ">= 1.6"
  required_providers {
    local = { source = "hashicorp/local", version = "~> 2.5" }
    null  = { source = "hashicorp/null", version = "~> 3.2" }
  }
}

variable "customer" {
  type        = string
  description = "Short customer name, used in every resource name"
}

variable "app_version" {
  type = string
}

variable "replicas" {
  type    = number
  default = 2
  validation {
    condition     = var.replicas >= 2
    error_message = "Production needs at least 2 replicas."
  }
}

locals {
  tags = { customer = var.customer, app = "fde-assistant", managed_by = "terraform" }
}

resource "local_file" "app_config" {
  filename = "${path.module}/out/${var.customer}/app.json"
  content  = jsonencode({ version = var.app_version, replicas = var.replicas, tags = local.tags })
}

resource "null_resource" "smoke_test" {
  triggers = { config = local_file.app_config.content }
  provisioner "local-exec" {
    command = "echo smoke test for ${var.customer} version ${var.app_version}"
  }
}

output "config_file" {
  value = local_file.app_config.filename
}'''

TFVARS = '''# customers/acme.tfvars: one small file per customer, reviewed like code
customer    = "acme"
app_version = "1.5.0"
replicas    = 3'''

MODULE_TF = '''module "assistant" {
  source      = "git::https://git.vendor.example/fde/modules.git//assistant?ref=v2.3.0"
  customer    = var.customer
  app_version = var.app_version
  replicas    = var.replicas
}

resource "store_bucket" "docs" {      # a made up resource type for the example
  name = "${var.customer}-docs"
  lifecycle {
    prevent_destroy = true            # a plan that would delete this bucket fails instead
  }
}'''

TF_SH = '''terraform init                                   # or: tofu init. Downloads providers, sets up the backend
terraform fmt -check && terraform validate       # style and syntax, in CI on every change
terraform plan -var-file=customers/acme.tfvars -out=acme.plan
terraform show acme.plan                         # the reviewer reads this, or attach: terraform show -json acme.plan
terraform apply acme.plan                        # applies exactly the reviewed plan, nothing newer

terraform plan -detailed-exitcode -var-file=customers/acme.tfvars
echo $?                                          # 0 no changes, 1 error, 2 changes or drift present
terraform plan -refresh-only                     # show drift only, change nothing
terraform state list                             # what this state file manages'''

BACKEND_TF = '''terraform {
  backend "s3" {
    bucket       = "acme-tfstate"                 # in the customer's account, versioned and encrypted
    key          = "fde-assistant/prod.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true                           # one apply at a time. Older setups use a DynamoDB lock table
  }
}

import {
  to = store_bucket.docs
  id = "acme-docs"                                # adopt a bucket the customer made by hand, without recreating it
}'''

GHA_YAML = '''name: deploy-acme
on:
  push:
    tags: ["v*"]
permissions:
  contents: read
  id-token: write
concurrency: deploy-acme
jobs:
  plan:
    runs-on: [self-hosted, acme-internal]
    steps:
      - uses: actions/checkout@v4
      - run: tofu init -input=false
      - run: tofu plan -input=false -var-file=customers/acme.tfvars -out=acme.plan
      - uses: actions/upload-artifact@v4
        with:
          name: acme-plan
          path: acme.plan
  staging:
    needs: plan
    runs-on: [self-hosted, acme-internal]
    environment: acme-staging
    steps:
      - run: ./deploy.sh staging "$GITHUB_REF_NAME"
      - run: ./acceptance.sh staging
  production:
    needs: staging
    runs-on: [self-hosted, acme-internal]
    environment: acme-production
    steps:
      - uses: actions/download-artifact@v4
        with:
          name: acme-plan
      - run: tofu apply -input=false acme.plan
      - run: ./deploy.sh production "$GITHUB_REF_NAME" --canary 5'''

GITLAB_YAML = '''stages: [plan, staging, production]

plan:
  stage: plan
  script:
    - tofu init -input=false
    - tofu plan -input=false -var-file=customers/acme.tfvars -out=acme.plan
  artifacts:
    paths: [acme.plan]

deploy_staging:
  stage: staging
  script: [./deploy.sh staging "$CI_COMMIT_TAG", ./acceptance.sh staging]
  environment: staging

deploy_production:
  stage: production
  script: [tofu apply -input=false acme.plan, ./deploy.sh production "$CI_COMMIT_TAG" --canary 5]
  environment: production
  resource_group: production
  rules:
    - if: $CI_COMMIT_TAG
      when: manual'''

ARGO_YAML = '''apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: fde-assistant
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://git.acme.example/platform/fde-assistant-deploy.git
    targetRevision: release-1.5
    path: charts/fde-assistant
    helm:
      valueFiles: [values-acme.yaml]
  destination:
    server: https://kubernetes.default.svc
    namespace: fde
  syncPolicy:
    automated:
      prune: false
      selfHeal: true'''

FLAGS_JSON = '''{
  "ai_triage": {"type": "release", "default": false, "on_for": ["team:claims-pilot"], "owner": "fde", "remove_by": "2026-06-30"},
  "ai_triage_kill": {"type": "ops", "default": false, "owner": "customer-it", "note": "true turns the AI step off and routes to the manual queue"},
  "new_summary_prompt": {"type": "experiment", "default": false, "percent": 10, "owner": "fde", "remove_by": "2026-05-15"}
}'''

MANIFEST_JSON = '''{
  "release": "1.5.0",
  "image": "registry.acme.example/fde/assistant@sha256:4f1c0de0000000000000000000000000000000000000000000000000000000aa",
  "chart": "fde-assistant-1.5.0.tgz",
  "model": {"id": "made-up-large-2026-01", "fallback": "made-up-small-2025-11", "retires": "2026-09-30"},
  "prompts": {"triage": {"version": 7, "sha256": "9b2e61c0aa31"}, "summary": {"version": 3, "sha256": "71d0e4b2c9f8"}},
  "eval_suite": {"version": "acme-acceptance-v12", "threshold": 0.92, "score": 0.95, "run": "2026-03-04"},
  "flags_default": {"ai_triage": false, "ai_triage_kill": false},
  "rollback_to": "1.4.3",
  "db_migration": "expand only, safe to roll back"
}'''

EXPAND_SQL = '''-- Release 1, expand: add, never remove. Old code keeps working.
ALTER TABLE tickets ADD COLUMN priority_level INTEGER;
UPDATE tickets
SET priority_level = CASE priority WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END
WHERE priority_level IS NULL AND id BETWEEN 1 AND 10000;   -- in small batches on a big table

-- Release 2: new code writes both columns and reads priority_level. Rollback is still safe.

-- Release 3, contract: a later window, after every server runs new code and a backup exists.
ALTER TABLE tickets DROP COLUMN priority;'''

CHANGE_TMPL = '''Change request: FDE assistant 1.5.0 to production (normal change)
Requested by: <FDE name>, vendor. Change owner at the customer: <name, team>
Window asked for: Saturday 7 March, 01:00 to 04:00 local time. Freeze periods checked: none.
What changes: new container image (digest attached), Helm values diff attached, Terraform plan attached
  (Plan: 1 to add, 2 to change, 0 to destroy). Database: expand only, no column removed.
Why: lets the claims team triage refund tickets with AI behind a flag. Business owner: <name>.
Risk and blast radius: claims team of 40 users. The AI step is off by default and turned on per team.
Test evidence: staging deploy on 4 March, acceptance suite acme-acceptance-v12 at 95 percent (threshold 92).
Rollback plan: helm rollback to revision 14 and set flag ai_triage_kill=true. Rehearsed in staging: 40 minutes.
Rollback trigger: error rate above 3 percent for 5 minutes, or any P1 from the claims team.
Who is on the bridge: vendor FDE, customer platform on call, claims team lead. Bridge link: <link>
Communication: notice to claims users on Thursday, all clear or rollback note by 04:30.'''

NOTES_TMPL = '''Release 1.5.0 for Acme claims, Saturday 7 March
What is new for you
- Refund tickets get a suggested category and a draft reply. Your team lead turns it on per team.
What changed under the hood
- Model: made-up-large-2026-01 (unchanged). Prompt for triage: version 7 (was 6, clearer reply format).
- Acceptance suite: 95 percent of 400 agreed cases pass. Your threshold is 92.
What you need to do
- Nothing, unless you want the feature on. Ask <team lead> to switch it on.
Known limits
- Tickets in languages other than English and German are left for a person, as agreed.
If something looks wrong
- Report it in the usual service desk queue, tag FDE-ASSISTANT. The AI step can be turned off in one switch.'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Releasing into someone else\u2019s world', f'''
<h3>Swapping the engine while driving</h3>
<p>A ferry runs every hour, day and night, all year round. Now it is to get a new engine. You cannot simply take it out of the water. There are people standing on the other bank who have to go to work. So everything is prepared on land first. Somebody chooses a night with little traffic. The old engine stays in the hall for three weeks. And the captain knows beforehand at which point he would say: &ldquo;We are putting the old one back in.&rdquo;</p>
<p>You are not changing an engine in a workshop. You are changing it on a ship that is running.</p>
{wwh('Delivery is how your code and infrastructure reach the customer\u2019s production: infrastructure as code, a pipeline the customer trusts, an approved change window, and a release that can be watched and undone.',
     'In your own company a bad deploy is a bad afternoon. At a customer it can stop their business, break a contract and end the account. Their change board also wants proof you can go back before they let you go forward.',
     'Write infrastructure as Terraform or OpenTofu, review every plan, deploy through a pipeline with an approval step, book the change window early, release behind flags in small canary steps, treat model and prompt versions as part of the release, and rehearse the rollback.')}
{story('Knight Capital: one server missed the new code', '1 August 2012', '<p>Knight Capital deployed new trading code by hand. The SEC order says a technician did not copy the new code to one of the eight servers, and that no second technician reviewed the deployment and no written procedure required it. A reused flag woke up old, retired code on that server. In the first 45 minutes after the market opened, the system flooded the market with orders, and Knight lost more than 460 million dollars. The SEC later fined it 12 million dollars. An automated, repeatable deploy and a check that every server runs the same version would have caught it.</p>', 'https://www.sec.gov/news/press-release/2013-222')}
<h3>Seven out of eight</h3>
<p>In this story there is no villain and no clever attack. There were eight computers, and somebody had to copy something onto each. Seven times it worked. With the eighth nobody noticed that it was missing, since nobody was looking and nothing was written down.</p>
<p>Do something eight times by hand and you will know how easily this happens. For this reason this chapter has a simple first rule: whatever has to be done more than once is not done by a person. And whatever a machine has done is counted afterwards by another.</p>
{story('CrowdStrike: one update, everywhere at once', '19 July 2024', '<p>CrowdStrike released a content update for its Windows sensor at 04:09 UTC and reverted it at 05:27 UTC. A bug in its content validator let a faulty file through. Microsoft estimated that about 8.5 million Windows devices were affected, less than one percent of all Windows machines, and many had to be fixed by hand. CrowdStrike\u2019s review promised staged rollouts starting with a canary group, better monitoring during rollouts, and more control for customers over when updates arrive. Those are exactly the tools of this chapter.</p>', 'https://www.crowdstrike.com/blog/falcon-content-update-preliminary-post-incident-report/')}
<h3>All at once</h3>
<p>The second story is the other half. Here everything was automatic, and wonderfully fast. In just over an hour the faulty file was in millions of places. Automatic alone does not help. It only makes a mistake faster too.</p>
<p>The three things that help are on every page of this chapter. Write it down, so that it can be repeated. Go in small steps, so that only a few are affected. And know the way back, and have walked it once.</p>
{field('the first release at a bank', [
    ['Production changes only happen on Saturday nights after the change board meets on Tuesday', 'Book the window in week one, and plan the build backwards from that date'],
    ['Only the customer\u2019s pipeline may deploy to production', 'Ship your release as inputs to their pipeline: image digest, chart, plan file, notes'],
    ['The platform team asks how you would undo it', 'Show the rollback steps, the trigger, and the time measured in a staging rehearsal'],
    ['A manager asks for a quick fix in production on Friday', 'Use the emergency change path if it is real, otherwise wait for the window with the fix behind a flag']])}
{see('git', 'cicd-basics', 'CI/CD basics', 'Builds, tests and deploy stages in a pipeline, if CI/CD is new to you.')}
{see('git', 'workflows', 'Git workflows', 'Branches, tags and release flows that the pipelines in this chapter start from.')}
''', kw=['delivery', 'release', 'Knight Capital', 'CrowdStrike', 'change window', 'rollback', 'infrastructure as code', 'deployment'])

K.lesson('iac', 'Terraform and OpenTofu basics', f'''
<h3>The recipe on the card</h3>
<p>Grandmother cooked without a recipe. &ldquo;You just notice when it is enough.&rdquo; It was the best goulash in the whole valley. And then she was no longer there, and three grandchildren argue to this day about whether there was marjoram in it.</p>
<p>If somebody has clicked a server together in the browser, it is grandmother&rsquo;s goulash. It works. Nobody can make it a second time.</p>
{setup('Terraform or OpenTofu', [
    ['Terraform on macOS', '<code>brew tap hashicorp/tap</code> then <code>brew install hashicorp/tap/terraform</code>'],
    ['Terraform on Linux and Windows', 'Download the binary for your system from <code>developer.hashicorp.com/terraform/install</code>, or use the HashiCorp apt or yum repository it lists.'],
    ['OpenTofu', 'Follow <code>opentofu.org/docs/intro/install</code>. On macOS: <code>brew install opentofu</code>. The command is <code>tofu</code>.'],
    ['Check it', '<code>terraform version</code> or <code>tofu version</code>. Use the same major version the customer\u2019s pipeline uses.'],
    ['At a locked down customer', 'Providers download from a registry. Ask for a provider mirror, or bring them in your offline bundle, and point <code>provider_installation</code> in the CLI config at it.']])}
{cfg('main.tf', MAIN_TF, {3: 'Pin the tool version range, so a newer CLI on the customer\u2019s runner does not surprise you.', 5: 'local and null are tiny providers that work offline after init, good for practice.', 10: 'A variable makes one module work for many customers.', 20: 'A validation rule catches a bad value at plan time, before anything changes.', 28: 'Locals are names for values you use more than once. Here, the tags on every resource.', 31: 'A resource is one real thing to create. This one is a file, so you can try it on a laptop.', 36: 'This runs only when the config content changes. Newer Terraform also has a built in terraform_data resource for this.', 43: 'Outputs are what the next step or the next team needs to know.'}, 'hcl')}
<h3>You write down the dish, not the movements</h3>
<p>Look at the file. It does not say &ldquo;click here, then there&rdquo;. It says: there is to be this, with this name, in this region. The tool looks at what is already there and does only what is missing. If you run it a second time, nothing happens. Everything is already as it is written.</p>
<p>And the rule in the middle, the one that checks the value, is worth its weight in gold. If somebody writes &ldquo;prodution&rdquo; with a missing letter, it says so before anything has been done.</p>
{cfg('customers/acme.tfvars', TFVARS, {1: 'The differences between customers live in small variable files, not in copied code.'}, 'hcl')}
{cfg('Modules and a guard on data', MODULE_TF, {2: 'Pin a module to a tag. A moving branch would change the customer\u2019s install without a review.', 9: 'A made up resource type, so the example stays provider neutral.', 12: 'prevent_destroy makes any plan that would delete this bucket fail.'}, 'hcl')}
{viz('fddelplan')}
<h3>The small word &ldquo;replace&rdquo;</h3>
<p>In the animation somebody only wants to change the name of a bucket. A tidy-up. The plan answers: remove one, create one. Because a name cannot be changed. So the old one is thrown away with everything in it, and an empty one with a nice new name is put there.</p>
<p>All of this is in the plan, in green and red, before anything happens. It is just that somebody has to read it. In most stories of this kind the plan was 200 lines long, it was half past five, and one line said &ldquo;destroy&rdquo;.</p>
<p>Now tick the protection. Then the plan stops with an error, and that is the nicest error message you will see this year. Play through the others too: remove a block, and look at what happens to the thing behind it.</p>
{table(['Plan symbol', 'Meaning', 'Risk'], [
    ['<code>+</code> create', 'A new resource', 'Low. Check cost and names'],
    ['<code>~</code> update in place', 'An attribute changes on the live resource', 'Low to medium. Read which attribute'],
    ['<code>-/+</code> replace', 'Destroy, then create a new one, because an attribute cannot change in place', 'High. Data inside is lost unless moved'],
    ['<code>+/-</code> replace, new first', 'Create the new one first (create_before_destroy), then destroy', 'Medium. Needs unique names'],
    ['<code>-</code> destroy', 'A resource leaves the code or the state', 'High. Deleting a block deletes the thing'],
    ['<code>&lt;=</code> read', 'A data source is read', 'None, it only reads']])}
{cfg('The daily commands', TF_SH, {1: 'tofu takes the same commands, so swap the word if the customer uses OpenTofu.', 3: 'Save the plan to a file. That file is what gets reviewed.', 5: 'Apply the saved plan, so nothing changed between review and apply.', 7: 'Exit code 2 means there are changes. A nightly job can use it to find drift.', 9: 'Shows what changed outside Terraform without proposing to undo it.'}, 'bash')}
<h3>Save it, read it, then do precisely this</h3>
<p>The order in this file is not chance. The plan is saved in a file. Somebody reads this file. And then precisely this file is carried out, and not a new plan that perhaps looks different because somebody clicked on something in the meantime. It is the difference between &ldquo;Do what is on this sheet&rdquo; and &ldquo;Do something like what was on the sheet&rdquo;.</p>
{story('OpenTofu joins the Linux Foundation', 'September 2023', '<p>After HashiCorp moved Terraform to the Business Source License in August 2023, a group of companies forked the last open source version. The Linux Foundation announced the fork as OpenTofu. For an FDE the practical point is simple: ask which one the customer runs and which version, because their pipeline and their policy checks are built around it.</p>', 'https://www.linuxfoundation.org/press/announcing-opentofu')}
{stack([
    ['Terraform', 'The original IaC tool and the largest provider registry', 'The customer already uses it, or an enterprise licence is in place'],
    ['OpenTofu', 'An open source fork with the same language', 'The customer prefers an open licence or already moved'],
    ['Cloud native templates (CloudFormation, Bicep, Deployment Manager)', 'One cloud\u2019s own IaC', 'The customer\u2019s platform team standardised on it'],
    ['Pulumi', 'IaC in TypeScript, Python, Go or C#', 'The customer writes infrastructure in a general language']])}
''', kw=['Terraform', 'OpenTofu', 'HCL', 'provider', 'resource', 'module', 'variable', 'tfvars', 'plan', 'apply', 'prevent_destroy', 'replace'])

K.lesson('state', 'State, drift and the customer\u2019s hands', f'''
<h3>The inventory in the holiday flat</h3>
<p>In a holiday flat there is a list on the inside of the cupboard: six glasses, four pans, one tin opener. When guests leave, somebody checks it. If there are seven glasses there, then perhaps somebody bought one because they were missing one. That is no crime. But whoever simply throws the seventh away because it is not on the list is not doing anybody a favour.</p>
{run('driftcheck')}
<h3>Three views of the same thing</h3>
<p>The program compares three things: what is written in your file, what is in the notebook from last time, and what is really there. The first finding: in the notebook it says that old versions of the documents are kept. In reality it is switched off. Somebody did this by hand.</p>
<p>And below are two changes that you yourself want: a bucket goes, an alarm comes.</p>
<p>What would happen if you now simply carried on? The tool would switch the thing on again. Perhaps this is right. Perhaps somebody switched it off at three in the morning because the disk was full, and tomorrow night it is full again. You cannot tell from the output. You can only call and ask.</p>
{cfg('Remote state and adopting what exists', BACKEND_TF, {2: 'State lives in the customer\u2019s account, never on your laptop and never in git.', 7: 'A lock stops two people applying at the same time and corrupting the state.', 11: 'An import block brings an existing resource under Terraform without recreating it.'}, 'hcl')}
{table(['State rule', 'Why'], [
    ['Store it remotely, in the customer\u2019s account, with versioning and encryption', 'They own the infrastructure, so they own its record. Versions let you recover a broken state'],
    ['Lock it', 'Two applies at once can leave the state half written'],
    ['Treat it as a secret', 'State holds attribute values in plain text, including generated passwords and connection strings'],
    ['One state per customer and per environment', 'A mistake in staging cannot touch production, and one customer never sees another'],
    ['Never edit it by hand', 'Use <code>state mv</code>, <code>state rm</code>, <code>import</code> blocks and <code>moved</code> blocks, after a backup']])}
<h3>The notebook does not belong in your bag</h3>
<p>If the notebook is on your laptop and you are on holiday, nobody can change anything. If two people each have one, there are two truths. It belongs to the customer, locked up, and only one person can write in it at a time. And it contains passwords in plain text, so treat it like a purse.</p>
{field('drift at a customer', [
    ['The nightly plan exits with code 2 and shows versioning was turned off', 'Ask who changed it and why before touching it. Then put the agreed value into the code'],
    ['The customer\u2019s team made a database by hand last year', 'Adopt it with an import block, run plan and expect no changes before you manage it'],
    ['Two vendors manage resources in one account', 'Agree who owns which resources, and keep separate states so one apply never deletes the other\u2019s work'],
    ['The platform team runs policy checks on every plan', 'Run the same checks in your own CI first, so the review is a formality']])}
{note('A plan that wants to undo a hand fix is how a quiet outage starts. If you cannot find out why something drifted, use <code>plan -refresh-only</code> to record the real values first, and decide with the owner.', 'warn')}
{see('ethical-hacking', 'eh-misconfig', 'Security misconfiguration', 'Public buckets, open ports and default settings, the kind of drift a security team hunts for.')}
''', kw=['state file', 'drift', 'remote state', 'state lock', 'import block', 'refresh-only', 'detailed-exitcode', 'secrets in state'])

K.lesson('pipeline', 'CI/CD into the customer\u2019s pipeline', f'''
<h3>The dumb waiter</h3>
<p>In old houses there was a small lift between the kitchen in the cellar and the dining room at the top. The cook does not come up, and nobody goes down. The food goes in at the bottom, somebody rings, and at the top somebody opens the flap.</p>
<p>As a supplier you are the kitchen. Many customers do not want the cook in the dining room.</p>
{versus('Push or pull', ['', 'Push: the pipeline deploys', 'Pull, also called GitOps: an agent in the cluster syncs from git'], [
    ['Network', 'The runner needs a route and credentials into the cluster', 'Only outbound access from the cluster to git and the registry'],
    ['Who holds production credentials', 'The CI system', 'Nothing outside the cluster'],
    ['Drift', 'Found only when you look', 'The agent sees it and can put it back (self heal)'],
    ['Approval', 'Environment approvals in CI', 'A reviewed merge into the release branch is the approval'],
    ['Tools', 'GitHub Actions, GitLab CI, Jenkins, Azure Pipelines', 'Argo CD, Flux']],
    'Behind a strict firewall, pull wins often, because the customer opens nothing inbound.')}
<h3>Who opens the door</h3>
<p>In the first way somebody from outside goes in and does it. For this they need a key, and the door has to be able to be opened from outside. In the second there is somebody inside who looks at the noticeboard every few minutes. If there is something new on it, they do it. From outside nobody needs to go in, and nobody needs a key.</p>
<p>With banks and authorities the second way very often wins, not because it is more modern but because the security department only has to approve one thing: that somebody inside may read a noticeboard.</p>
{cfg('.github/workflows/deploy-acme.yaml', GHA_YAML, {4: 'Releases start from a version tag, never from a random commit.', 7: 'Short lived cloud credentials through OIDC, no stored keys.', 8: 'Only one deploy for this customer runs at a time.', 11: 'A self-hosted runner inside the customer network. It connects out to GitHub, so nothing is opened inbound.', 15: 'The plan is saved and passed on, so production applies exactly what was reviewed.', 23: 'The staging environment, with the acceptance suite after the deploy.', 30: 'Required reviewers on this environment, set in the repository settings, make the job wait for a named person at the customer.', 36: 'Production starts as a canary at 5 percent.'})}
{cfg('.gitlab-ci.yml', GITLAB_YAML, {7: 'The plan file is an artifact, handed to later jobs.', 18: 'Production is a named environment, so GitLab records each deploy.', 19: 'resource_group lets only one production job run at a time.', 22: 'when manual makes a person press play. Protected environments decide who may.'})}
{cfg('argo-application.yaml', ARGO_YAML, {9: 'The customer\u2019s own git server holds the deploy repo.', 10: 'Promotion is a merge into this branch, reviewed like code.', 18: 'prune false: Argo CD will not delete things that leave git until a person agrees.', 19: 'selfHeal puts back hand changes, which turns drift into an event you see.'})}
{steps('Promotion from build to production', [
    '<b>Build once</b>: one image, pinned by digest. The same bytes go to every environment.',
    '<b>Dev and staging</b>: deploy automatically, run the acceptance suite, keep the report.',
    '<b>Approval</b>: a named person at the customer approves, with the plan, the notes and the test report in front of them.',
    '<b>Production</b>: deploy inside the window, canary first, watch the numbers.',
    '<b>Record</b>: tag the release, store the plan, the notes and who approved, for the auditor.'])}
<h3>The same bytes everywhere</h3>
<p>The first step is easily read over: build once. It is tempting to build anew for each environment. But then what ran in the test is not what runs in production. Perhaps in between one of the 200 libraries was updated. It would be as if somebody tastes one soup and serves another one that was cooked according to the same recipe.</p>
{table(['Version part', 'Raise it when', 'Example'], [
    ['Major', 'Something breaks for the customer: an API, a config key or a behaviour they rely on', '1.5.0 to 2.0.0'],
    ['Minor', 'A new feature that is off by default or does not break anything', '1.4.3 to 1.5.0'],
    ['Patch', 'A fix with no new behaviour', '1.5.0 to 1.5.1']])}
<h3>Three numbers that say something</h3>
<p>1.5.1: you can put it in without thinking about it. 1.5.0: there is something new, but it does not bother you. 2.0.0: read before you do anything. If you stick to this, after a year the customer trusts your numbers. If you hide something that breaks in a 1.5.1 a single time, from then on they test everything for two weeks.</p>
{tmpl('Release notes the customer can read', NOTES_TMPL)}
{see('git', 'gha-concepts', 'GitHub Actions concepts', 'Workflows, jobs, runners, environments and secrets in GitHub Actions.')}
{see('git', 'gitlab-concepts', 'GitLab CI concepts', 'Stages, jobs, artifacts, environments and manual jobs in GitLab CI.')}
''', kw=['CI/CD', 'pipeline', 'GitOps', 'Argo CD', 'Flux', 'push deploy', 'pull deploy', 'self-hosted runner', 'environment approval', 'promotion', 'semantic versioning', 'release notes'])

K.lesson('window', 'Change windows, CAB and freezes', f'''
<h3>Moving the piano</h3>
<p>In an apartment block somebody wants to move a grand piano. They can do that. But not on Sunday morning, not during the exam period of the student on the second floor, and the lift has to be reserved. The caretaker has a calendar for this. He is not a bureaucrat. He once spent four hours with a stuck piano between the third and fourth floors.</p>
{table(['Change type', 'What it is', 'How it is approved'], [
    ['Standard', 'A low risk change done often the same way, such as adding a user to a group', 'Pre approved. Follow the recorded steps'],
    ['Normal', 'Most releases', 'A change request reviewed by the CAB before the window'],
    ['Emergency', 'A fix for a live incident that cannot wait', 'A small emergency board approves now, with a full review afterwards']])}
{tmpl('A change request that passes the CAB', CHANGE_TMPL)}
{run('windowfit')}
<h3>The last moment</h3>
<p>The window is from one to four. The program calculates backup, plan, deployment, tests, waiting at 5 percent, then everybody: finished at three. An hour in reserve! That is how most people see it.</p>
<p>But the way back takes 40 minutes and the decision another 15. So the last moment at which one can still say &ldquo;back&rdquo; is 3:05. After that it is no longer possible in this night. The reserve is not an hour. It is five minutes.</p>
<p>Write this time on a piece of paper and stick it to the screen. At three at night nobody calculates well, and everybody says: &ldquo;Just another ten minutes, we have almost got it.&rdquo;</p>
{script('At the Tuesday change board', [
    ['CAB chair', 'Your request says the rollback takes 40 minutes. How do you know?'],
    ['FDE', 'We rehearsed it in staging on Wednesday with your platform engineer. The log is attached. We will decide by 03:05 at the latest so a full rollback still ends inside the window.'],
    ['CAB chair', 'And if the AI feature misbehaves after the window closes?'],
    ['FDE', 'It ships switched off. Your claims lead turns it on per team on Monday. Your on call can turn it off with one flag, no deploy needed, and the runbook says how.'],
    ['CAB chair', 'Approved for Saturday 01:00.']])}
<p>Listen to the first question of the board. Not what is new, and not what it is good for. &ldquo;How do you know that?&rdquo; And the answer that convinces is a rehearsal, with a date and a name.</p>
{field('windows and freezes', [
    ['The next window is in three weeks', 'Bundle changes into one well tested release. Do not ask for an emergency change to save time'],
    ['A freeze starts on 15 December', 'Work backwards: the last window before it is the real deadline, put it in the plan on day one'],
    ['The window is 3 hours but the rollback takes 2', 'Cut the release into smaller parts, or ask for a longer window with the reasons'],
    ['You found a bug after the window closed', 'Turn the feature off with its flag, then fix it in the next window']])}
{note('Many CABs judge you on the rollback section first. A rollback that has never been run is a hope, not a plan.', 'tip')}
''', kw=['change window', 'change advisory board', 'CAB', 'change freeze', 'change request', 'standard change', 'normal change', 'emergency change', 'rollback plan'])

K.lesson('rollout', 'Feature flags, canary, blue green and rollback', f'''
<h3>Tasting before you salt the whole pot</h3>
<p>You have a pot for 40 people and a new spice. You do not tip it into the pot. You take one ladleful out, season it, taste it. If it is terrible, you have lost a ladleful.</p>
{viz('fddelcanary')}
<h3>Eight instead of 800</h3>
<p>In the animation the new version is faulty: 8 out of 100 requests go wrong. First it gets one percent. A hundred requests, eight of them bad. The line is at three. Back. Finished.</p>
<p>If all had got it at once, 800 would have been affected in the same ten minutes. The mistake was the same. Nobody was more careful or more clever. Somebody only started with a ladle.</p>
<p>Then set the error rate to 2 and the line to 3. Now it gets through, all the way to 100. And ask yourself if a line of 3 was a good idea when it had been 1 before.</p>
{run('canaryctl')}
<h3>The price of caution</h3>
<p>There is a line in this output that one should look at honestly. With a good version the careful way has 181 errors, and the bold one 100. So caution costs something! Because it takes longer, and everyday errors happen in this time as well. It is a small insurance premium. And in the other case it says 8 against 800.</p>
{ts('canary.ts', CANARY_TS, {2: 'One record per traffic step, for the release log.', 6: 'The share of the made up 10,000 requests sent to the new version at this step.', 9: 'The decision: above the line means roll back now.', 11: 'Return how many requests failed before the rollback, the number a postmortem asks for.', 18: 'The big bang sends everything at once, so all failures land on users.'})}
{versus('Three ways to release', ['', 'Rolling', 'Canary', 'Blue green'], [
    ['How', 'Replace pods a few at a time', 'Send a small share to the new version, then raise it', 'Run two full copies, switch traffic at once'],
    ['Rollback', 'Roll forward or back pod by pod', 'Send the share back to 0', 'Switch traffic back to blue'],
    ['Cost', 'No extra copies', 'A little extra', 'Double capacity during the release'],
    ['Needs', 'Readiness probes', 'Traffic splitting and good metrics', 'A load balancer switch and shared data that both can use'],
    ['Good for', 'Small changes', 'Risky changes with real user traffic', 'A fast, clean switch in a short window']],
    'Canary plus a flag is the usual choice for an AI feature, because quality problems show up only on real traffic.')}
<h3>Two switches that people confuse</h3>
<p>To bring a new lamp into the house and to switch it on are two things. The electrician comes on Saturday, as that is when it suits everybody. You switch it on on Monday, when you are sitting under it and can see whether it flickers.</p>
<p>This is what the flag is for. On Saturday night the new program is brought in, switched off, and nobody notices anything. On Monday at ten, with everybody awake, it is switched on for one team. If something is wrong, somebody presses the switch, and nobody has to get up at night.</p>
{cfg('flags.json', FLAGS_JSON, {2: 'A release flag: on for the pilot team only, with an owner and a date to remove it.', 3: 'An ops flag, the kill switch. The customer\u2019s own IT owns it.', 4: 'An experiment flag: a new prompt for 10 percent of requests.'}, 'json')}
{table(['Flag type', 'Lives for', 'Example'], [
    ['Release', 'Days to weeks, until the feature is on for all', 'ai_triage on for the pilot team'],
    ['Ops or kill switch', 'As long as the feature exists', 'Turn the AI step off and use the manual queue'],
    ['Permission', 'Long', 'Only licensed teams see the assistant'],
    ['Experiment', 'Until the test ends', 'New summary prompt for 10 percent']])}
{deep('Expand and contract: database changes that can roll back', '<p>Code can roll back in a minute. A dropped column cannot. So database changes go in two or three releases. First expand: add the new column or table, which old code ignores. Then switch: new code writes both and reads the new one, and rolling back is still safe. Only later contract: remove the old column, in a later window, after a backup, once no old code runs. The program below runs all three steps on SQLite.</p>')}
<h3>Building the new bridge next to the old one</h3>
<p>You do not tear down the old bridge on the day on which the new one is supposed to be opened. First you build the new one alongside. Then for a while both are open. Only when nobody has driven over the old one for four weeks is it taken away.</p>
{run('expandcontract')}
<h3>Both see the same thing</h3>
<p>In the output the old program reads the table after the change, and everything works. The new one has written a row, and the old one can read it: &ldquo;high&rdquo;. So at any time you can go back to the old one, with nothing missing. Only right at the end is the old column gone. This is the one step for which there is no way back, and this is why it comes weeks later, on a day of its own, with a backup.</p>
{cfg('expand-contract.sql', EXPAND_SQL, {2: 'Expand. Adding a nullable column is safe for old code.', 5: 'Backfill in batches so a big table is not locked for minutes.', 7: 'During this release either version can run, so rollback is safe.', 10: 'Contract only in a later window. This is the one way door.'}, 'sql')}
{field('rollbacks', [
    ['Errors rise at 5 percent canary', 'Send the canary to 0 first, then investigate. Do not debug on live traffic'],
    ['A rollback needs a database change undone', 'This is why migrations are expand only during a release'],
    ['The old image was cleaned from the registry', 'Keep the last known good images and charts until the next release is stable'],
    ['Old flags pile up for years', 'Every flag has an owner and a remove by date. Delete it when the feature is on for all']])}
''', kw=['feature flag', 'kill switch', 'canary release', 'blue green', 'rolling update', 'rollback', 'expand and contract', 'migration', 'flag debt', 'OpenFeature'])

K.lesson('models', 'Model and prompt versions are release artefacts', f'''
<h3>The new flour</h3>
<p>A baker has been baking the same bread for ten years. One day it no longer rises. Same recipe, same oven, same hands. After three days he looks at the sack: the mill has changed something. It still says &ldquo;Type 550&rdquo; on the front.</p>
{cfg('release-manifest.json', MANIFEST_JSON, {3: 'The image digest, not a tag, so the bytes are fixed.', 5: 'An exact dated model version, a fallback, and the retirement date from the provider.', 6: 'Each prompt has a version and a hash. Change one word and the hash changes.', 7: 'Which eval suite version passed, the agreed threshold and the score.', 9: 'Where to go back to.', 10: 'Says whether the database change is safe to roll back.'}, 'json')}
<h3>Everything on one slip</h3>
<p>In this file it says which program, which model with its exact date, which version of the prompt, which test it passed and with how many points, and where to go back to. If somebody asks in May why the answers were different in March, you put two slips next to each other.</p>
<p>Never write &ldquo;the newest&rdquo; there. This is the sack that only has &ldquo;Type 550&rdquo; on it.</p>
{run('releasegate')}
<h3>It says the same and does not pass</h3>
<p>The program tests two models with the same four tasks. The first: all right. The second: three of four. What did it do wrong? It answered &ldquo;Refund.&rdquo; instead of &ldquo;refund&rdquo;. For a person it is the same. The program behind it is waiting for the exact word and throws the answer away.</p>
<p>No model has got worse here. On paper the new one may even be better. But this customer&rsquo;s system would have stopped without a sound on Monday. &ldquo;Hold&rdquo; is the right decision, and the repair is probably one line.</p>
{steps('When the provider retires your model', [
    '<b>Calendar</b>: write the retirement date into the manifest and the customer\u2019s release plan the day it is announced.',
    '<b>Candidate</b>: pick the replacement and run the full acceptance suite on it with the current prompts.',
    '<b>Fix</b>: adjust prompts or output parsing until the suite passes the agreed threshold. Each fix is a new prompt version.',
    '<b>Tell</b>: send the customer the scores side by side and the date, in plain words.',
    '<b>Release</b>: ship it in a window, behind a flag or as a canary, with the old model as the rollback.'])}
{table(['Artefact', 'Pin it as', 'Re-test when'], [
    ['Container image', 'Digest (sha256)', 'Every build'],
    ['Model', 'An exact dated version, never an alias like latest', 'Any version change or provider notice'],
    ['Prompt and system prompt', 'Version number plus hash, kept in git', 'Any edit, even one word'],
    ['Retrieval settings and index', 'Chunking settings, embedding model version, index build date', 'Re-index or embedding model change'],
    ['Eval suite', 'Version and threshold signed by the customer', 'New cases added, or the rubric changes'],
    ['Tool and agent permissions', 'The list of tools and scopes', 'Any new tool or scope']])}
{see('fde', 'fd-models', 'Model choice, cost and model change', 'Version pinning, the deprecation calendar and the migration runbook in full.')}
{see('fde', 'fd-evals', 'Evals as acceptance tests', 'How the acceptance suite and its threshold are built and signed off.')}
''', kw=['model version', 'prompt version', 'release manifest', 'model deprecation', 'acceptance suite', 'pinning', 'prompt hash', 'roll forward'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What a rehearsal is worth</h3>
<p>An example calculation. The rehearsal of the way back takes two people half a day: 800 euros. It shows that a step is missing which takes 50 minutes.</p>
<p>Without the rehearsal one finds this out at 3:05. The window closes at four, and the way back is finished at 4:50. At a warehouse where the first lorries leave at four, 30 drivers wait for almost an hour, 60 deliveries arrive late, and next time you get your window in six weeks. Of all of these the six weeks are the most expensive.</p>
<h3>A second example: the mussel farmers of Chiloé</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of Chiloé in the south of Chile a cooperative of 55 mussel farmers sorts and packs in a hall by the harbour. The machine runs from four in the morning until ten at night. A new program was to recognise broken shells using a camera. Paulina Oyarzún was responsible for getting it in there without the belt standing still.</p>
<p>In the first week she asked Ramiro, the head of the hall, when nothing was running. &ldquo;Never.&rdquo; After thinking about it: &ldquo;Between ten at night and four. But at two the lorry with the ice comes.&rdquo; So from ten until half past one.</p>
<p>What had been installed there before nobody knew exactly. She wrote it down, piece by piece, until the plan no longer wanted to change anything. It took three days. A value for the light was different from what was in the manual. She was about to set it &ldquo;right&rdquo; and then asked. In winter, said the old mechanic, Don Eliseo, the hall is darker. He had turned it up in 2023.</p>
<p>The first rehearsal of the way back, in her office in Castro, took 25 minutes. The second, on the real computer, took 70, as the network in the hall was slower. She moved the last moment from half past twelve to a quarter past eleven and cut the change into two nights.</p>
<p>On the first night the program came in, switched off. At four the belt started. Nobody noticed anything, and Ramiro asked whether she had been there at all. On the following Tuesday at nine in the morning, with coffee, she switched it on: for one of the four lanes. The program sorted out twice as many as the women on the other three.</p>
<p>She switched it off. It took four seconds. After that they went through the shells it had thrown out. Many were not broken but wet, with a streak of light that looked like a crack. It would have been two tonnes a day.</p>
<p>She made a lamp the subject of the next version, and not the model. Three weeks later, again one lane, then two, for four days, then all of them. In the meantime the supplier of the model had announced a newer version, &ldquo;even better&rdquo;. She had it tested with 200 photos of shells. It was better with 190 of them, and with ten it called a mussel an oyster. She stayed with the old one.</p>
<p>In the hall there is a red button with a label in Don Eliseo&rsquo;s handwriting: &ldquo;Camera off. You may.&rdquo;</p>
<h3>A wrong belief: whoever releases rarely is careful</h3>
<p>&ldquo;We only change something twice a year, for safety&rsquo;s sake.&rdquo; It sounds sensible. Fewer changes, fewer mistakes.</p>
<p>But in these six months 300 changes gather. All of them come on one night. If something goes wrong afterwards, it is one of 300. Nobody remembers what the thing from February was. The way back would mean giving up all 300. And since it was so awful last time, next time one waits even longer.</p>
<p>Whoever changes something small every week knows what it was if something goes wrong, for it was only the one thing. They go back, and nine minutes later everything is as it was. It feels like more risk. It is less, a great deal less.</p>
<h3>What you should take with you</h3>
<p>Write it down instead of clicking it together. Read the plan, above all the word &ldquo;replace&rdquo;. What differs was done by somebody for a reason, so ask. Build once and take the same thing everywhere. Calculate the last moment and stick it to the screen. First bring in the lamp, then switch it on, first with a ladle. Leave the old bridge standing. And look at the sack of flour.</p>
<p>Something for today: think of the last thing that you changed at home and that went wrong, a setting, a cable, a recipe. Could you have gone back? What would you have had to write down beforehand?</p>
{recap([
    '<b>Why care</b>: Knight Capital lost more than 460 million dollars after one of eight servers missed new code. CrowdStrike\u2019s update reached about 8.5 million devices at once. Automate, stage and keep a way back.',
    '<b>IaC</b>: Terraform or OpenTofu, one module and a small variable file per customer, pinned versions, and a saved plan that a person reads before apply.',
    '<b>State and drift</b>: remote, locked, encrypted and owned by the customer. Find drift with a nightly plan, ask why, then adopt or undo it.',
    '<b>Pipelines</b>: build once, promote the same digest, a named approver at the customer, push through a runner inside their network or pull with GitOps.',
    '<b>Windows and CAB</b>: book early, write the rollback first, rehearse it and fit it inside the window.',
    '<b>Safe release</b>: flags split deploy from turn on, canary or blue green limit the blast, migrations expand before they contract.',
    '<b>AI artefacts</b>: model, prompts, retrieval settings and the eval suite are pinned in the release manifest and re-tested on every change.'],
    'Ship and operate 5.5: observability, SLOs and cost for a customer deployment.')}
{ladder(
    '<p>Write infrastructure in a file, look at the plan, then apply it.</p>',
    '<p>Run a pipeline with an approval step, release behind a flag and roll back on a clear trigger.</p>',
    '<p>Pass a CAB with a timed rollback, run canaries on real traffic and keep migrations reversible.</p>',
    '<p>Design a release process for many customers with pinned AI artefacts, drift detection, GitOps and model retirements handled as ordinary releases.</p>')}
{grow('Run init, plan and apply on the practice main.tf and read every plan line.', 'Write a change request with a rehearsed rollback, and a pipeline with a manual approval.', 'Ship a model change through the acceptance gate, a canary and a window, with release notes the customer signs.')}
{lab('A release you can undo', 'Install Terraform or OpenTofu. Save main.tf and customers/acme.tfvars from this chapter and run init, plan with -out, and apply. Change replicas to 1 and watch the validation stop the plan. Change app_version and read the update line. Then write a change request for that change from the template, with a rollback you have actually run by applying the old tfvars file.')}
{files('Two tasks: name the plan action for a changed resource, and run a canary to its result.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does terraform plan do?', ['Changes the infrastructure', 'Shows what would change, without changing anything', 'Deletes the state', 'Installs providers'], 1, 'Look before you leap.', 'Apply makes the change. Plan only shows it.')
K.quiz('e', 'What is drift?', ['A new release', 'The real infrastructure no longer matches what the state file recorded, usually after a hand change', 'A slow network', 'A model upgrade'], 1, 'Someone changed it outside the code.', 'Find it with plan -refresh-only or a nightly plan with -detailed-exitcode.')
K.quiz('e', 'What does a feature flag let you do?', ['Make code faster', 'Turn a feature on or off without a new deploy', 'Skip tests', 'Encrypt data'], 1, 'A switch in the code.', 'Deploy with it off, turn it on per team, turn it off in seconds if needed.')
K.quiz('e', 'What is a CAB?', ['A cloud service', 'A change advisory board that approves production changes', 'A kind of container', 'A test framework'], 1, 'A committee.', 'It reads change requests and approves them for a window.')
K.quiz('m', 'Your plan shows -/+ for a bucket after you renamed it. What will happen if you apply?', ['A tag changes', 'The old bucket is destroyed and a new one created, with its files lost unless moved', 'Nothing', 'The bucket is copied'], 1, 'Replace.', 'Some attributes cannot change in place, so Terraform replaces the resource.')
K.quiz('m', 'Why save the plan with -out and apply that file?', ['It is faster', 'So what runs is exactly what was reviewed, even if the code or the cloud changed in between', 'It hides the plan', 'It deletes the state'], 1, 'Reviewed equals applied.', 'A fresh apply would make a new plan that nobody read.')
K.quiz('m', 'Why must the Terraform state be treated as a secret?', ['It is large', 'It stores attribute values in plain text, including generated passwords', 'It is encrypted already', 'It holds the source code'], 1, 'Plain text values.', 'Store it remotely, encrypted, with tight access.')
K.quiz('m', 'The customer\u2019s firewall allows no inbound connections to the cluster. Which deploy fits best?', ['Push from a cloud CI runner on the internet', 'Pull with a GitOps agent such as Argo CD inside the cluster', 'Copy files by hand each time', 'Open an inbound port for the CI'], 1, 'Outbound only.', 'The agent pulls from git and the registry, so nothing is opened inbound.')
K.quiz('m', 'Which release order keeps a database change reversible?', ['Drop the old column, then deploy new code', 'Add the new column, switch code to it, and drop the old column in a later window', 'Rename the column in place', 'Change both in one release'], 1, 'Expand and contract.', 'Either code version can run while both columns exist.')
K.quiz('h', 'The SEC order on Knight Capital says the new code missed one of eight servers. Which control addresses that most directly?', ['A bigger server', 'An automated, repeatable deploy plus a check that every server runs the same version, reviewed by a second person', 'More traders', 'A longer change window'], 1, 'Manual and unchecked.', 'The order notes there was no second review and no written procedure.')
K.quiz('h', 'A provider will retire the model your customer uses in 90 days. What is the right move?', ['Change the model name on the last day', 'Treat it as a release: run the acceptance suite on candidates, fix prompts, tell the customer, ship in a window with the old model as rollback', 'Ignore it', 'Switch to the alias latest'], 1, 'A normal release.', 'Pinned versions and a calendar turn a retirement into a planned change.')
K.quiz('h', 'Your release takes 90 minutes, the rollback 40 and you need 15 minutes to decide. How long a window do you need at least?', ['90 minutes', '130 minutes', '145 minutes', '40 minutes'], 2, 'Release plus decide plus undo.', '90 + 15 + 40 = 145 minutes.')
K.quiz('h', 'Why does a canary need a minimum number of requests before it is judged?', ['It does not', 'With very few requests one error looks like a huge rate, so the result is noise', 'To save money', 'Because flags need it'], 1, 'Small samples.', 'One failure in 20 requests reads as 5 percent. Wait for enough traffic.')
K.quiz('x', 'Interview: walk us through shipping an AI feature into a bank\u2019s production for the first time.', ['Deploy on Friday and watch', 'Agree the pipeline and window, write IaC and a saved plan, pass the CAB with a rehearsed rollback, pin model and prompts in a manifest, deploy with the feature flag off, canary, then turn it on per team', 'Ask the bank to deploy it', 'Ship to everyone at once to save time'], 1, 'Code, approval, small steps, way back.', 'A strong answer names IaC, approval, flags, canary, pinned AI artefacts and a timed rollback.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Knight Capital lost more than 460 million dollars in about 45 minutes. Roughly how many million dollars per minute is that, to one decimal place?', '10.2', 'Divide.', ['460 / 45.', '= 10.22.', eq('about 10.2 million dollars a minute')], check=10.2, tol=0.05)
K.calc('e', 'CrowdStrike\u2019s update was released at 04:09 UTC and reverted at 05:27 UTC. How many minutes was it live?', '78', 'Count the minutes.', ['04:09 to 05:09 is 60 minutes.', '05:09 to 05:27 is 18 minutes.', eq('60 + 18 = 78 minutes')], check=78)
K.calc('m', 'A canary gets 5 percent of 1,000 requests a minute for 10 minutes. How many requests reach it?', '500', 'Share times total.', ['Total in 10 minutes: 1,000 &times; 10 = 10,000.', '5 percent of 10,000.', eq('500 requests')], check=500)
K.calc('m', 'A bad release fails 8 percent of requests. On 1,000 requests a minute, how many fewer failed requests in the first 10 minutes if it starts as a 1 percent canary instead of a big bang?', '792', 'Compare both.', ['Big bang: 10,000 &times; 0.08 = 800.', 'Canary at 1 percent: 100 &times; 0.08 = 8.', eq('800 &minus; 8 = 792 fewer')], check=792)
K.calc('m', 'A window runs 01:00 to 04:00. Rollback takes 40 minutes and you keep 15 minutes to decide. By what time must the release finish?', '125', 'Count back from the end. Give minutes after 01:00.', ['Window: 180 minutes.', 'Keep 40 + 15 = 55 minutes at the end.', eq('180 &minus; 55 = 125 minutes, so by 03:05')], check=125)
K.calc('h', 'A plan replaces 2 resources, creates 3 and updates 1. What are the add and destroy counts in the summary? Give add plus destroy.', '7', 'A replace counts once in add and once in destroy.', ['Add: 3 creates + 2 replaces = 5.', 'Destroy: 2 replaces = 2.', eq('5 + 2 = 7')], check=7)
K.calc('h', 'An acceptance suite has 400 cases and the signed threshold is 92 percent. A candidate model passes 362. How many more cases must pass to roll forward?', '6', 'Find the cases needed.', ['400 &times; 0.92 = 368 cases needed.', '368 &minus; 362.', eq('6 more cases')], check=6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('planaction', 'e', 'Name the plan action',
         '<p>Write <code>plan_action(in_code, in_state, changed, forces_new)</code>. in_code and in_state are True or False. changed is a list of attribute names that differ. forces_new is a list of attribute names that cannot change in place. Return <code>"create"</code> if the resource is only in the code, <code>"destroy"</code> if it is only in the state, <code>"replace"</code> if any changed attribute is in forces_new, <code>"update"</code> if something else changed, and <code>"no change"</code> otherwise.</p>',
         '''
def plan_action(in_code, in_state, changed, forces_new):
    # your code here
    pass
''', [('plan_action(True, False, [], ["name"])', 'create'), ('plan_action(False, True, [], ["name"])', 'destroy'),
      ('plan_action(True, True, ["tags", "name"], ["name", "region"])', 'replace'), ('plan_action(True, True, ["tags"], ["name"])', 'update'),
      ('plan_action(True, True, [], ["name"])', 'no change')],
         '''
def plan_action(in_code, in_state, changed, forces_new):
    if in_code and not in_state:
        return "create"
    if in_state and not in_code:
        return "destroy"
    if any(a in forces_new for a in changed):
        return "replace"
    if changed:
        return "update"
    return "no change"
''', 'Check where the resource lives first, then the attributes.', '<p>Reading a plan line by line is the habit that stops a rename from deleting a customer\u2019s data.</p>')
K.assign('canaryrun', 'm', 'Run a canary',
         '<p>Write <code>run_canary(steps, error_rates, line)</code>. steps is a list of traffic percents, for example <code>[1, 5, 25, 100]</code>. error_rates is a list of the same length with the measured error percent at each step. Go through the steps in order. If a step\u2019s error rate is above line, return <code>"rolled back at N"</code> where N is that step\u2019s percent. If every step is at or under line, return <code>"released"</code>. If steps is empty, return <code>"nothing to do"</code>.</p>',
         '''
def run_canary(steps, error_rates, line):
    # your code here
    pass
''', [('run_canary([1, 5, 25, 100], [0.5, 0.8, 1.0, 1.2], 3)', 'released'), ('run_canary([1, 5, 25, 100], [0.5, 4.0, 1.0, 1.2], 3)', 'rolled back at 5'),
      ('run_canary([100], [8], 3)', 'rolled back at 100'), ('run_canary([10, 100], [3, 3], 3)', 'released'), ('run_canary([], [], 3)', 'nothing to do')],
         '''
def run_canary(steps, error_rates, line):
    if not steps:
        return "nothing to do"
    for share, rate in zip(steps, error_rates):
        if rate > line:
            return f"rolled back at {share}"
    return "released"
''', 'Use zip to walk both lists together, and compare with above, not at or above.', '<p>A rollback rule written as code is applied the same way at 2 a.m. as at 2 p.m.</p>')

K.must('Plan before apply', 'Save the plan with -out, have a person read every -/+ and - line, then apply that exact file.')
K.must('State', 'Remote, locked, encrypted, one per customer and environment, owned by the customer. It holds secrets in plain text.')
K.must('Change window', 'Book it early, write the rollback first, rehearse and time it, and make release plus decision plus rollback fit inside the window.')
K.must('Small steps', 'Deploy with the flag off, canary on real traffic, roll back on a written trigger, and expand before you contract a database.')
K.must('AI artefacts', 'Pin the model version, prompt versions and eval suite in a release manifest, and re-run the acceptance suite on every change.')

T = K.topic(
    slug='fd-deliver', topic='fd-deliver', step=(2, 'Release and run', 'fd-s2', 'Infrastructure as code, safe releases, observability, cost and incidents.', 'Advanced'),
    title='Infrastructure as code, pipelines and safe releases', short='IaC and safe releases', badge='5.4', minutes=60,
    lead='Release into a customer\u2019s production without breaking it: Terraform or OpenTofu with reviewed plans, state and drift, pipelines inside their firewall, change windows and the CAB, flags, canaries and blue green, rollbacks you have rehearsed, and model and prompt versions shipped as release artefacts.',
    desc='Terraform, OpenTofu, HCL, plan, state, drift, CI/CD, GitHub Actions, GitLab CI, GitOps, Argo CD, change window, CAB, feature flags, canary, blue green, rollback, expand and contract, model version, prompt version, Knight Capital, CrowdStrike',
    summary='Infrastructure as code, state and drift, pipelines into the customer, change windows, flags, canaries, rollbacks and AI release artefacts.',
    keywords=['Terraform', 'OpenTofu', 'canary', 'feature flag', 'change window', 'rollback'],
    recap='<p>Write it as code, read the plan, get it approved, release in small steps and keep a rehearsed way back.</p>',
    added='2026-12-19')
