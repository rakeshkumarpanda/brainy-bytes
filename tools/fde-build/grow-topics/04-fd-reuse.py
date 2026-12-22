# Hand over and grow 6.4: build vs custom, what to productise and what to throw away. Checked against Latent Space,
# "Forward deployed engineer best practices" (the vinoo.groovy story and "know which fixes to keep"), the Ramp
# Software Engineer, Forward Deployed post on the Thrive Capital board (custom build vs platform build), a16z,
# "Services-led growth" (June 2025, services gross margins at IPO and the "Accenture for X" trap) and the round 2 field
# challenges on hack debt, forks, single tenant installs and ownership of code written onsite. IP points are common
# contract practice for orientation, not legal advice.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-reuse')
K = Kit()

K.code('register', r'''
# The field script register: read each script's header and flag expired, ownerless or long lived one-offs
from datetime import date

TODAY = date(2026, 6, 1)
SCRIPTS = {
    "retention_cleanup.py": """# owner: none
# customers: bank
# expires: never
# purpose: nightly delete of closed accounts older than 7 years""",
    "ticket_import.py": """# owner: priya
# customers: insurer
# expires: 2026-04-30
# purpose: one time import of last year's tickets""",
    "dms_connector.py": """# owner: field-platform-team
# customers: bank, hospital, retailer, insurer
# expires: never
# purpose: connector to a common document system""",
}

def header(text):
    out = {}
    for line in text.splitlines():
        if line.startswith("# ") and ":" in line:
            key, value = line[2:].split(":", 1)
            out[key.strip()] = value.strip()
    return out

for name, text in SCRIPTS.items():
    h = header(text)
    custs = [c.strip() for c in h["customers"].split(",")]
    flags = []
    if h["owner"] == "none":
        flags.append("NO OWNER")
    if h["expires"] == "never" and len(custs) == 1:
        flags.append("one customer, no end date: decide productise or retire")
    elif h["expires"] != "never" and date.fromisoformat(h["expires"]) < TODAY:
        flags.append(f"expired {h['expires']}, delete it")
    if len(custs) >= 3:
        flags.append(f"{len(custs)} customers: product candidate")
    print(f"{name:22s} {', '.join(flags) or 'ok'}")
''')

K.code('keeptoss', r'''
# Keep or toss: score each field fix on reach, lifetime and upkeep
def keep_or_toss(customers, lifetime, hours_a_month):
    reach = 2 if customers >= 3 else 1 if customers == 2 else 0
    life = {"weeks": 0, "months": 1, "years": 2}[lifetime]
    upkeep = 2 if hours_a_month > 8 else 1 if hours_a_month >= 3 else 0
    score = reach + life + upkeep
    if score >= 5:
        return score, "productise"
    if score >= 3:
        return score, "template or connector with an owner"
    return score, "throwaway with an expiry date"

fixes = [
    ("Nightly retention cleanup for one bank", 1, "years", 6),
    ("Connector to a common document system", 4, "years", 10),
    ("One time import of last year's tickets", 1, "weeks", 0),
    ("Report layout for two hospitals", 2, "months", 3),
]
for name, customers, lifetime, hours in fixes:
    score, verdict = keep_or_toss(customers, lifetime, hours)
    print(f"{score} points  {verdict:38s} {name}")
''')

K.code('overlay', r'''
# One artifact, many customers: product defaults plus a small per customer values file, never a fork
DEFAULTS = {
    "tier": "shared",
    "model": {"name": "approved-model-a", "max_tokens": 800},
    "connectors": ["sharepoint"],
    "retention_days": 30,
    "features": {"citations": True, "export_large": False},
}

CUSTOMERS = {
    "bank":     {"tier": "dedicated", "retention_days": 2555, "connectors": ["sharepoint", "dms"]},
    "hospital": {"tier": "onprem", "model": {"name": "approved-open-weights-b"}, "features": {"export_large": True}},
    "retailer": {},
}

ALLOWED = set(DEFAULTS)  # a customer file may only set keys the product knows about

def merge(base, extra):
    out = dict(base)
    for k, v in extra.items():
        if k not in ALLOWED and base is DEFAULTS:
            raise ValueError(f"unknown setting {k}: add an extension point to the product, do not fork")
        out[k] = merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out

for name, values in CUSTOMERS.items():
    cfg = merge(DEFAULTS, values)
    print(f"{name:9s} tier={cfg['tier']:9s} model={cfg['model']['name']:24s} "
          f"retention={cfg['retention_days']:4d}  connectors={','.join(cfg['connectors'])}")

try:
    merge(DEFAULTS, {"custom_sql_patch": "UPDATE ..."})
except ValueError as e:
    print("Rejected:", e)
''')

K.code('ratio', r'''
# Reuse ratio per engagement and the monthly upkeep of everything custom
engagements = [("Bank", 2, 8), ("Hospital", 5, 5), ("Retailer", 7, 3), ("Insurer", 8, 2), ("Logistics", 9, 2)]
HOURS_PER_CUSTOM_MODULE = 4   # made up hours a month to keep one custom module working

load = 0
for name, shared, custom in engagements:
    ratio = shared / (shared + custom)
    load += custom * HOURS_PER_CUSTOM_MODULE
    print(f"{name:10s} reuse {ratio:4.0%}  custom upkeep now {load:3d} hours a month")
print(f"With no reuse at all, the same work would carry {sum(s + c for _, s, c in engagements) * HOURS_PER_CUSTOM_MODULE} hours a month")
''')

REGISTER_TS = '''// The field script register in TypeScript: parse headers and flag scripts that need a decision
const scripts: Record<string, string> = {
  "retention_cleanup.py": "# owner: none\\n# customers: bank\\n# expires: never",
  "ticket_import.py": "# owner: priya\\n# customers: insurer\\n# expires: 2026-04-30",
  "dms_connector.py": "# owner: field-platform-team\\n# customers: bank, hospital, retailer\\n# expires: never",
};
const today = "2026-06-01";

function header(text: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const line of text.split("\\n")) {
    const m = /^# (\\w+): (.*)$/.exec(line);
    if (m) out[m[1]] = m[2].trim();
  }
  return out;
}

for (const [name, text] of Object.entries(scripts)) {
  const h = header(text);
  const customers = h.customers.split(",").length;
  const flags: string[] = [];
  if (h.owner === "none") flags.push("no owner");
  if (h.expires === "never" && customers === 1) flags.push("one customer, no end date");
  if (h.expires !== "never" && h.expires < today) flags.push("expired, delete it");
  if (customers >= 3) flags.push("product candidate");
  console.log(`${name}: ${flags.join(", ") || "ok"}`);
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('trap', 'Custom work and the services margin trap', f'''
{talk('A baker who makes a special cake for every single customer is busy all day and never gets richer, because every cake starts from zero. A baker who finds that most people want one of five cakes, bakes those well, and decorates them to order, serves far more people with the same hands. Software companies face the same choice. Every custom build for one customer is like the special cake. It pays once and then needs care forever. An FDE writes a lot of custom code, so an FDE must also judge which pieces to turn into shared parts that make the next customer faster.')}
{wwh('Build vs custom is the decision, for each piece of field work, whether it belongs in the shared product, in a reusable template, or only at this customer, and for how long.',
     'Field code that is never shared turns the vendor into a services firm: every customer costs as much as the first, and upkeep grows with every install. a16z calls this the "Accenture for X" trap.',
     'Build through configuration and extension points, not forks. Keep a register of field scripts with owners and expiry dates. Score each fix on reach, lifetime and upkeep. Turn patterns into product, repeats into templates, and one-offs into deliberate throwaways.')}
{table(['Measure (a16z, services led growth)', 'Value', 'What it tells an FDE'], [
    ['ServiceNow gross margin at IPO', '63.2 percent', 'Even strong software companies carried services cost at the start'],
    ['Workday gross margin at IPO', '54.1 percent', 'Heavy implementation work pulls the margin down'],
    ['Suggested guardrail', '90 day sprints to production', 'Field work has a clock, it should not run open ended'],
    ['Suggested guardrail', 'Focus on 3 to 5 customers at a time', 'Depth on a few, then reuse what was learned']])}
{story('Custom build or platform build', 'December 2026', '<p>Ramp\u2019s Forward Deployed software engineer post lists, among the duties, deciding whether to make a custom build for a customer or a platform build. The same judgement sits inside every FDE role: the code you write today is either a step toward the product or a cost you carry.</p>', 'https://jobs.thrivecap.com/companies/ramp-2/jobs/97905779-software-engineer-forward-deployed')}
{table(['Work that should stay with the customer\u2019s team', 'Why'], [
    ['Their own reports and dashboards on their own data', 'They know the questions, and they will need to change them'],
    ['Changes inside their other systems', 'They own those systems and their change process'],
    ['Day to day running after handover', 'That is what handover is for'],
    ['Staff augmentation: general coding tickets from their backlog', 'It does not use or improve your product, so it is consulting under another name']])}
{field('being used as free consulting', [
    ['Teams bring their whole backlog to the engineer in the room', 'Tie every task to the signed outcome. Log the rest as change requests and let the account owner decide'],
    ['A task will never help another customer', 'Track the hours as non reusable, and show the total to your manager every month'],
    ['The customer wants a bespoke feature fast', 'Look for a config, a template or an extension point first. Write custom code last'],
    ['Your manager asks why the account is slow to scale', 'Show the reuse ratio and the upkeep from the register, with the top product candidates']])}
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to word a no to custom work, and how to trade scope for time.')}
''', kw=['build vs custom', 'services margin', 'Accenture for X', 'staff augmentation', 'free consulting', 'platform build'])

K.lesson('hack', 'Hack debt and the field script register', f'''
{talk('Everyone has a drawer at home full of things kept just in case: a cable, a key, a charger for a phone you no longer own. Nobody remembers what half of it is for, but nobody dares to throw it away. Field scripts end up the same way. You write a quick script on a Tuesday to fix one customer\u2019s problem, it works, and years later someone is still keeping it alive without knowing why. This is hack debt. The cure is a simple habit: every field script gets a header with its owner, the customers it serves and an expiry date, and a register lists them all, so each one is kept on purpose or deleted on time.')}
{story('The one afternoon script that lived for years', 'Latent Space, 2025', '<p>Vinoo Ganesh tells of a retention script, known by its file name vinoo.groovy, that was written in one afternoon for a customer with about 100,000 people. It kept running, and the team had to maintain it for years. A quick fix became a product nobody chose to build, with none of the testing, ownership or documentation a product gets. His advice to FDEs is to know which fixes to keep.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
{cfg('The header every field script carries', """
# owner: priya
# customers: insurer
# expires: 2026-04-30
# purpose: one time import of last year's tickets into the claims assistant
# product status: none, one-off
# runbook: docs/runbooks/ticket-import.md
""", {1: 'A person or a team who answers for it. "none" is a flag, not an answer.', 2: 'Every customer it runs for. Three or more makes it a product candidate.', 3: 'A date, or "never" only after a decision to productise or template it.', 5: 'Links the script to a field note or RFC when it is part of a pattern.'}, lang='text')}
{run('register')}
{ts('script_register.ts', REGISTER_TS, {2: 'Each script\u2019s header as text, the same three made up scripts.', 9: 'Read every "# key: value" line into an object.', 23: 'A one customer script with no end date needs a decision.', 24: 'Dates in ISO form compare correctly as strings.', 25: 'Three or more customers makes it a product candidate.'})}
{table(['Kind of hack debt', 'Where it hides', 'How to pay it down'], [
    ['One-off scripts that never died', 'Cron jobs, scheduled tasks, a server under a desk', 'Register, owner, expiry, delete on the date'],
    ['Patched product code at one customer', 'A branch or a copied file in their deployment', 'Move the change behind an extension point, then upgrade cleanly'],
    ['Hard coded customer values', 'Constants in code for one tenant', 'Move them to the customer\u2019s values file'],
    ['Copies of the same helper at five customers', 'Five repos, five slightly different versions', 'One versioned template or package with an owner'],
    ['Secrets and paths only the FDE knows', 'A personal notebook', 'Runbook, secret store, account README']])}
{see('git', 'workflows', 'Git workflows', 'Branches, reviews and tags, and why long lived per customer branches drift.')}
''', kw=['hack debt', 'field scripts', 'script register', 'vinoo.groovy', 'expiry date', 'ownership'])

K.lesson('keep', 'Productise, template or throw away', f'''
{talk('When you clear out a cupboard, every item goes into one of three boxes: keep it in the house where everyone can use it, put it in storage with a label, or throw it away. Field fixes go into the same three boxes. If many customers need it for a long time, it belongs in the product. If a few customers need it, or it is not ready for the product yet, it becomes a template or a connector with an owner. If it served one customer for a short job, it is thrown away on a set date. The mistake is a fourth box nobody chooses: keep it forever by accident.')}
{viz('fdreusekeep')}
{run('keeptoss')}
{table(['Outcome', 'When', 'What you do next'], [
    ['Productise', 'A pattern across customers, long life, real upkeep', 'Field note and RFC, product team review, delete the field copies when it ships'],
    ['Template or connector', 'A few customers, or not yet ready for the product', 'Version it, name an owner, write a support policy, publish it to the field team'],
    ['Throwaway', 'One customer, short life, low upkeep', 'Expiry date in the header, listed in the register, deleted on the day'],
    ['Decline', 'It only exists because of work the customer should own', 'Hand the need back to the customer team with notes']])}
{deep('Throwaway on purpose is good engineering', '<p>Not every line should be reusable. A one time migration helper that is clearly labelled, has a test for the one job it does and is deleted after the job is the right call. The danger is not throwaway code, it is throwaway code with no end date. The score in the widget is a starting point for a conversation with your team, not a rule. Adjust the weights to your product, write them down, and use them the same way every time.</p>')}
''', kw=['productise', 'template', 'throwaway', 'keep or toss', 'decision rule'])

K.lesson('fork', 'Forks vs configuration and extension points', f'''
{talk('When you buy a bookshelf, you can move the shelves up and down using the holes already drilled, or you can saw the sides to fit a tall vase. The holes are configuration: the maker planned for them, and the shelf still fits the next house. The saw is a fork: it works today, but you can never fit the standard door that came with the next model. In software, a fork is a copy of the product code changed for one customer. Every product upgrade then has to be merged by hand into every fork, and soon nobody dares to upgrade.')}
{steps('Reach for these in order, and stop at the first that works', [
    '<b>Configuration</b>: a setting the product already has, in the customer\u2019s values file.',
    '<b>Feature flag</b>: a product feature turned on for this customer only.',
    '<b>Extension point</b>: a plugin, hook, webhook or connector the product calls.',
    '<b>Template</b>: a shared, versioned starting point the customer copies and owns.',
    '<b>Fork</b>: last, time boxed, with a plan and a date to merge back or delete.'])}
{versus('A fork or configuration', ['', 'Per customer fork', 'One artifact plus values'], [
    ['Upgrade', 'Merge by hand into every fork', 'Same release everywhere, values unchanged'],
    ['Security fix', 'Patch N copies, miss one', 'Ship once'],
    ['Testing', 'Each fork needs its own suite', 'One suite, plus a check of each values file'],
    ['Knowledge', 'Only the FDE knows the fork', 'The values file says what is different'],
    ['Cost over time', 'Grows with every customer', 'Grows slowly']],
    'If the product has no setting for what the customer needs, ask the product team for an extension point. That request is itself a field note.')}
{run('overlay')}
{cfg('values-bank.yaml, the only file that differs for this customer', """
tier: dedicated
retention_days: 2555
connectors:
  - sharepoint
  - dms
features:
  citations: true
  export_large: false
""", {1: 'One of the fixed tiers, not a custom deployment shape.', 2: 'Seven years, a rule of this made up bank, set as a value.', 5: 'A connector from the shared catalogue, not custom code in the core.'})}
{see('agents', 'ag-frameworks', 'Agent frameworks', 'How frameworks expose tools, hooks and plugins, which are the extension points this lesson asks for.')}
''', kw=['fork', 'configuration', 'feature flag', 'extension point', 'plugin', 'values file', 'upgrade'])

K.lesson('tenant', 'Multi-tenant platform or custom single tenant installs', f'''
{talk('A block of flats shares one roof, one lift and one set of pipes, and each flat has its own front door and key. A detached house has everything to itself, and costs much more to build and look after. Software can be sold both ways. Multi-tenant means many customers share one running system, each walled off from the others. Single tenant means one customer gets their own copy, in the vendor\u2019s cloud or in their own data centre. Regulated customers often need their own copy. The trap is letting every copy become a different house. The fix is a small set of fixed tiers, all built from the same artifact, with only the values file changing.')}
{table(['Tier', 'What the customer gets', 'Who asks for it', 'What stays the same'], [
    ['Shared (multi-tenant)', 'A tenant in the vendor\u2019s shared service, data walled off per tenant', 'Most customers', 'Everything, values set per tenant'],
    ['Dedicated (single tenant, vendor cloud)', 'Their own copy of the service and data store, run by the vendor', 'Customers with stricter isolation rules', 'Same images and charts, a dedicated values file'],
    ['Customer cloud or on-prem', 'The same artifact installed in their account or data centre', 'Regulated and public sector customers', 'Same images and charts, run by or with the customer'],
    ['Air-gapped', 'An offline bundle of the same artifact', 'Defence and sites with no internet', 'Same artifact, delivered as a signed bundle']])}
{field('tiers at real customers', [
    ['A customer asks for a special network layout nobody else has', 'Map it to the nearest tier, then list the gap as a field note'],
    ['Each dedicated install runs a different version', 'Agree an upgrade window in the contract, and keep every install within one or two versions'],
    ['A fix is needed for one on-prem customer only', 'Ship it in the main release behind a flag, never as a patched image'],
    ['Sales offers a tier that does not exist', 'Bring it to the account team before it reaches the SOW']])}
{note('The tier list is a product decision. An FDE can propose one, but the price, the support terms and the upgrade promises belong to the product and account teams.', 'tip')}
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Single vs multi-tenant designs and tenant isolation.')}
{see('fde', 'fd-onprem', 'On-prem, private cloud and air-gapped deployments', 'Offline bundles of the same artifact.')}
''', kw=['multi-tenant', 'single tenant', 'dedicated', 'on-prem', 'air-gapped', 'tiers', 'one artifact'])

K.lesson('assets', 'Accelerators: connectors, templates and skills with owners', f'''
{talk('A carpenter who builds many kitchens keeps a set of jigs: wooden guides that make every cut the same, in minutes instead of hours. The jigs are not the kitchen, but they make each new kitchen faster and better. Solution accelerators are the jigs of a field team: a connector to a document system many customers use, a starter repo for an AI assistant with evals built in, a set of agent skills for common tasks. They only help if someone owns them, versions them and says how long each version will be supported. An unowned accelerator is just shared hack debt.')}
{table(['Accelerator', 'Example', 'Owner', 'Support policy'], [
    ['Connector', 'Reads a common document management system with the user\u2019s permissions', 'Field platform team', 'Two latest versions supported, security fixes for a year'],
    ['Starter template', 'An assistant repo with tracing, an eval suite and a kill switch', 'Field platform team', 'Customers copy it and own their copy, the template keeps improving'],
    ['Agent skill or MCP server', 'A packaged tool for a common task, such as reading invoices', 'The team that wrote it, named', 'Versioned, with a deprecation notice period'],
    ['Playbook', 'How to get through a typical bank security review', 'Field lead', 'Reviewed every quarter']])}
{viz('fdreuseratio')}
{run('ratio')}
{steps('Contributing to the core product as an FDE (inner-source)', [
    'Talk to the owning product team first, with the field note and the evidence.',
    'Follow their contribution guide: tests, review rules, code style, design notes.',
    'Send a small pull request that solves the general case, with the customer detail left out.',
    'Answer the review like any product engineer, and expect to change the design.',
    'Once it ships, remove the field copy and update the register and the playbook.'])}
{see('agents', 'ag-mcpserver', 'Building an MCP server', 'A connector packaged as an MCP server is one of the most reusable accelerators an FDE can build.')}
''', kw=['solution accelerators', 'connectors', 'templates', 'agent skills', 'MCP server', 'inner-source', 'support policy', 'reuse ratio'])

K.lesson('ip', 'Who owns the code written onsite', f'''
{talk('If you help a neighbour build a treehouse with your own tools, the treehouse is theirs, but your toolbox is still yours. Code written at a customer works the same way, except that nothing is obvious unless the contract says it. Some code is clearly the customer\u2019s, such as a report built only for them. Some is clearly the vendor\u2019s, such as the product itself. The hard part is the middle: a connector you wrote onsite that would help every customer. If the contract is silent, the customer may later say it is theirs. So the IP terms must be agreed before you write reusable parts, and you must check them before any customer fix enters the product.')}
{table(['Kind of code', 'Usual owner (common practice, check the contract)', 'Can it enter the product'], [
    ['The vendor\u2019s product and tools brought in (background IP)', 'Vendor', 'It is already the product'],
    ['Customer specific deliverables, such as their reports and their config', 'Often the customer', 'No, unless the contract grants a licence back'],
    ['General improvements to the product made onsite', 'Often the vendor, if the SOW says so', 'Yes, if the SOW and the review allow it'],
    ['Connectors and templates built onsite', 'Varies, the clause that matters most', 'Only when the SOW says who owns them'],
    ['Open source packages used', 'Their authors, under their licence', 'Only if the licence fits how the product is shipped']])}
{tmpl('Questions to settle in the SOW before writing reusable code', """
1. Background IP: what each side owned before, and that each keeps it.
2. Deliverables: which named items the customer will own.
3. Vendor improvements: that general improvements to the vendor's product, made during the work,
   belong to the vendor (or are licensed back to it).
4. Connectors and templates: who owns them, and whether the customer gets a licence to use them.
5. Customer data and confidential information: never part of any reusable code or example.
6. Open source: which licences are allowed, and that a list (an SBOM with licences) is delivered.
Send these to your legal team. Do not agree IP terms yourself.
""")}
{script('The connector question', [
    ['Customer', 'You built this connector here, on our time. Surely it is ours.'],
    ['FDE', 'Good question, and it matters. I will check what our agreement says before I put it in the product. If it is unclear, our legal teams should settle it.'],
    ['Customer', 'And if it goes in the product?'],
    ['FDE', 'Then you would get updates and fixes with every release, instead of maintaining your own copy. No data or settings of yours would be in it.']])}
{note('This lesson is orientation for engineers, not legal advice. Contracts differ, and only your company\u2019s legal team can say what a clause means.', 'warn')}
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'The SOW sections, including IP ownership of code written onsite.')}
{see('fde', 'fd-comply', 'Privacy and compliance for vendor engineers', 'Licences of open source packages and open weight models, and the SBOM.')}
''', kw=['IP ownership', 'background IP', 'deliverables', 'licence back', 'SOW', 'open source licence', 'SBOM'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Build vs custom</b>: each piece of field work goes to the product, a template, or the customer only, and for a set time.',
    '<b>The trap</b>: custom work that is never shared turns a product company into a services firm with growing upkeep.',
    '<b>Hack debt</b>: every field script has an owner, customers and an expiry date in its header, and a register lists them all.',
    '<b>Keep or toss</b>: score reach, lifetime and upkeep. Productise patterns, template repeats, throw away one-offs on a date.',
    '<b>No forks</b>: configuration, flags, extension points and templates first. A fork is last, time boxed, with a merge plan.',
    '<b>Tiers</b>: shared, dedicated, customer cloud and air-gapped, all from one artifact with a values file.',
    '<b>Accelerators and IP</b>: owned, versioned connectors and templates, inner-source pull requests, and IP terms settled in the SOW first.'],
    'Hand over and grow 6.5: the FDE career path.')}
{ladder(
    '<p>Some fixes help many customers and belong in the product. Some are for one job and should be thrown away.</p>',
    '<p>Put a header with owner and expiry on every field script and keep a register.</p>',
    '<p>Use configuration and extension points instead of forks, score fixes, and turn patterns into templates and RFCs.</p>',
    '<p>Shape the tier model and the accelerator catalogue, watch the reuse ratio across a field team and settle IP early.</p>')}
{grow('Explain build vs custom with the baker.', 'Run the register and the keep or toss score on your own scripts.', 'Run a field platform team that turns field work into product.')}
{lab('Clean out your own drawer of scripts', 'List every script or notebook you have written in the last year. Give each one an owner, the people who use it and an expiry date. Score each with keep or toss. Delete at least one, and turn one into a small reusable package with a README and a version number.')}
{files('Two tasks: score a field fix, and flag scripts from their headers.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is hack debt?', ['Money owed to hackers', 'Quick field fixes that live on with no owner, tests or end date', 'A security breach', 'A loan for servers'], 1, 'Quick fixes that stay.', 'They become products nobody chose to build.')
K.quiz('e', 'What should every field script header hold?', ['A joke', 'Owner, customers it serves and an expiry date', 'The FDE\u2019s phone number', 'Nothing'], 1, 'Who, for whom, until when.', 'The register reads these fields.')
K.quiz('e', 'Which should you try first to meet one customer\u2019s need?', ['Fork the product', 'A configuration setting the product already has', 'Rewrite the product', 'A new repo'], 1, 'Holes already drilled.', 'Configuration keeps the customer on the same release as everyone.')
K.quiz('m', 'What did the vinoo.groovy story teach?', ['Groovy is a bad language', 'A one afternoon script for one customer was maintained for years, so decide early what to keep', 'Scripts never need owners', 'Always write scripts'], 1, 'Know which fixes to keep.', 'A quick fix with no end date became long term upkeep.')
K.quiz('m', 'A fix is needed by 4 customers, will live for years and costs 10 hours a month. What is it?', ['A throwaway', 'A product candidate', 'A fork', 'Nothing'], 1, 'Reach, lifetime, upkeep.', 'Score 2 + 2 + 2 = 6.')
K.quiz('m', 'Why are per customer forks costly?', ['They are not', 'Every upgrade and security fix must be merged by hand into every fork', 'Git cannot store them', 'They are slower to run'], 1, 'N copies.', 'Cost grows with every customer.')
K.quiz('m', 'A regulated customer needs isolation. What is the sound offer?', ['A one-off custom architecture', 'A fixed dedicated or on-prem tier built from the same artifact with a values file', 'Refuse them', 'A fork'], 1, 'Tiers from one artifact.', 'Isolation without a snowflake.')
K.quiz('h', 'An accelerator connector has no owner. What is the risk?', ['None', 'It becomes shared hack debt: nobody fixes it when the system it reads changes', 'It runs faster', 'It is legally safer'], 1, 'Owner and support policy.', 'An unowned shared part fails at every customer at once.')
K.quiz('h', 'Before a connector written onsite enters the product, you must', ['Just merge it', 'Check what the SOW says about ownership, and remove all customer data and settings', 'Ask the customer\u2019s intern', 'Rename it'], 1, 'IP first.', 'If the contract is unclear, legal teams settle it.')
K.quiz('h', 'Which work should stay with the customer\u2019s own team?', ['Integrating your product with their identity provider', 'General coding tickets from their backlog that do not use your product', 'Your product\u2019s connector', 'The eval suite design'], 1, 'Staff augmentation.', 'That is consulting under another name.')
K.quiz('h', 'Reuse went from 20 to 80 percent over five engagements. What does it show?', ['Nothing', 'Field work is turning into shared accelerators, so new customers cost less to start and keep', 'The team is lazy', 'Forks are working'], 1, 'Rising reuse.', 'The services margin trap is being avoided.')
K.quiz('m', 'When is a fork acceptable?', ['Always', 'As a last resort, time boxed, with a plan to merge back or delete', 'Never in any case', 'When it is easier'], 1, 'Last, and dated.', 'Try config, flags, extension points and templates first.')
K.quiz('x', 'Interview: how do you decide what to productise from your field work?', ['Productise everything', 'Score reach across customers, lifetime and upkeep, productise patterns through RFCs and product review, template repeats with owners, and throw away one-offs on a date, while avoiding forks', 'Never productise, the product team decides', 'Whatever the biggest customer wants'], 1, 'A clear rule.', 'A strong answer names the axes, the three outcomes and the hygiene that keeps it honest.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An engagement used 6 shared modules and 4 custom ones. What is its reuse ratio in percent?', '60', 'Shared over all.', ['All modules: 6 + 4 = 10.', '6 / 10 = 0.6.', eq('60 percent')], check=60)
K.calc('e', 'A fix serves 3 customers (2 points), lives for months (1 point) and costs 2 hours a month (0 points). What is its score?', '3', 'Add the parts.', ['Reach 2.', 'Lifetime 1, upkeep 0.', eq('2 + 1 + 0 = 3, a template')], check=3)
K.calc('m', 'Five engagements carry 8, 5, 3, 2 and 2 custom modules, each costing 4 hours a month. What is the total upkeep?', '80', 'Modules times hours.', ['Modules: 8 + 5 + 3 + 2 + 2 = 20.', '20 &times; 4.', eq('80 hours a month')], check=80)
K.calc('m', 'A security fix takes 2 hours to apply to one install. How many hours for 12 customer forks, against one shared release taking 3 hours?', '21', 'Forks minus shared.', ['Forks: 12 &times; 2 = 24 hours.', 'Shared release: 3 hours.', eq('24 &minus; 3 = 21 hours saved')], check=21)
K.calc('h', 'A services heavy company had a 54.1 percent gross margin at IPO and a peer had 63.2 percent. How many percentage points apart are they?', '9.1', 'Subtract.', ['63.2 &minus; 54.1.', '= 9.1.', eq('9.1 percentage points')], check=9.1, tol=0.01)
K.calc('h', 'A one-off script costs 6 hours a month and ran for 5 years. How many hours of upkeep did it cost in total?', '360', 'Months times hours.', ['5 years = 60 months.', '60 &times; 6.', eq('360 hours')], check=360)
K.calc('m', 'A register lists 40 field scripts. 10 are expired and 6 have no owner (none of them expired). How many need action?', '16', 'Add the two groups.', ['Expired: 10.', 'No owner: 6, not overlapping.', eq('10 + 6 = 16 scripts')], check=16)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('keepscore', 'e', 'Keep or toss',
         '<p>Write <code>keep_or_toss(customers, lifetime, hours)</code>. Reach is 2 for 3 or more customers, 1 for exactly 2, else 0. Lifetime is <code>"weeks"</code>, <code>"months"</code> or <code>"years"</code>, worth 0, 1 and 2. Upkeep is 2 when hours is more than 8, 1 when hours is 3 or more, else 0. Return <code>"productise"</code> for a total of 5 or more, <code>"template"</code> for 3 or 4, otherwise <code>"throwaway"</code>.</p>',
         '''
def keep_or_toss(customers, lifetime, hours):
    # your code here
    pass
''', [('keep_or_toss(4, "years", 10)', 'productise'), ('keep_or_toss(1, "weeks", 0)', 'throwaway'), ('keep_or_toss(2, "months", 3)', 'template'), ('keep_or_toss(1, "years", 6)', 'template'), ('keep_or_toss(3, "weeks", 8)', 'template')],
         '''
def keep_or_toss(customers, lifetime, hours):
    reach = 2 if customers >= 3 else 1 if customers == 2 else 0
    life = {"weeks": 0, "months": 1, "years": 2}[lifetime]
    upkeep = 2 if hours > 8 else 1 if hours >= 3 else 0
    total = reach + life + upkeep
    if total >= 5:
        return "productise"
    if total >= 3:
        return "template"
    return "throwaway"
''', 'Three small scores, then two thresholds.', '<p>A shared rule makes the whole field team sort fixes the same way.</p>')
K.assign('flagscripts', 'm', 'Flag scripts from their headers',
         '<p>Write <code>flags(header, today)</code>. <code>header</code> is a string of lines like <code># owner: priya</code>, with keys owner, customers (comma separated) and expires (a date like 2026-04-30, or never). <code>today</code> is a date string in the same form. Return a list in this order: <code>"no owner"</code> if owner is none, <code>"expired"</code> if expires is a date before today, <code>"no end date"</code> if expires is never and there is exactly one customer, and <code>"product candidate"</code> if there are 3 or more customers.</p>',
         '''
def flags(header, today):
    # your code here
    pass
''', [('flags("# owner: none\\n# customers: bank\\n# expires: never", "2026-06-01")', ['no owner', 'no end date']),
      ('flags("# owner: priya\\n# customers: insurer\\n# expires: 2026-04-30", "2026-06-01")', ['expired']),
      ('flags("# owner: team\\n# customers: a, b, c\\n# expires: never", "2026-06-01")', ['product candidate']),
      ('flags("# owner: sam\\n# customers: a, b\\n# expires: 2027-01-01", "2026-06-01")', [])],
         '''
def flags(header, today):
    h = {}
    for line in header.splitlines():
        if line.startswith("# ") and ":" in line:
            key, value = line[2:].split(":", 1)
            h[key.strip()] = value.strip()
    customers = [c for c in h["customers"].split(",") if c.strip()]
    out = []
    if h["owner"] == "none":
        out.append("no owner")
    if h["expires"] != "never" and h["expires"] < today:
        out.append("expired")
    if h["expires"] == "never" and len(customers) == 1:
        out.append("no end date")
    if len(customers) >= 3:
        out.append("product candidate")
    return out
''', 'Split each line once on the first colon. ISO dates compare correctly as strings.', '<p>A register that flags itself is one the team will keep using.</p>')

K.must('Build vs custom', 'Each piece of field work goes to the product, a template, or this customer only, and for a set time. Never forever by accident.')
K.must('Hack debt', 'Every field script carries owner, customers and expiry in its header, and a register lists them all.')
K.must('Keep or toss', 'Score reach, lifetime and upkeep: productise patterns, template repeats, throw away one-offs on a date.')
K.must('No forks', 'Configuration, flags, extension points and templates first. A fork is last, time boxed, with a merge plan. Tiers come from one artifact.')
K.must('Accelerators and IP', 'Connectors and templates need owners, versions and a support policy. Settle IP for code written onsite in the SOW before you build reusable parts.')

T = K.topic(
    slug='fd-reuse', topic='fd-reuse', step=(1, 'Hand over and feed back', 'fd-g1', 'Leave the customer in good hands and turn field lessons into product.', 'Advanced'),
    title='Build vs custom: what to productise and what to throw away', short='Build vs custom', badge='6.4', minutes=55,
    lead='Judge what field work becomes product, template or throwaway: the services margin trap, hack debt and the script register, keep or toss scoring, forks vs configuration, multi-tenant tiers from one artifact, owned accelerators and who owns code written onsite.',
    desc='build vs custom, productise, hack debt, field script register, vinoo.groovy, fork vs configuration, extension points, multi-tenant, single tenant, tiers, solution accelerators, connectors, inner-source, IP ownership, services margin',
    summary='Score field fixes on reach, lifetime and upkeep, keep a script register, avoid forks with config and extension points, ship tiers from one artifact and settle IP early.',
    keywords=['build vs custom', 'hack debt', 'fork', 'multi-tenant', 'accelerators'],
    recap='<p>Productise patterns, template repeats, throw away one-offs on a date, and never fork by default.</p>',
    added='2026-12-19')
