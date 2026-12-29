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
<h3>The seamstress with 40 wedding dresses</h3>
<p>A seamstress makes wedding dresses. Each one is unique, each takes three weeks, and she is famous for it. She has never had a day without orders, and in 20 years she has never been able to afford a holiday. More customers do not help her. Each new one brings three more weeks of work.</p>
<p>One street further on there is somebody with six basic patterns. They fit each one to the bride in four days. The brides are happy too.</p>
{wwh('Build vs custom is the decision, for each piece of field work, whether it belongs in the shared product, in a reusable template, or only at this customer, and for how long.',
     'Field code that is never shared turns the vendor into a services firm: every customer costs as much as the first, and upkeep grows with every install. a16z calls this the "Accenture for X" trap.',
     'Build through configuration and extension points, not forks. Keep a register of field scripts with owners and expiry dates. Score each fix on reach, lifetime and upkeep. Turn patterns into product, repeats into templates, and one-offs into deliberate throwaways.')}
<p>You sit at the customer and write things. Each of them is one or the other: a dress for one person, or a pattern.</p>
{table(['Measure (a16z, services led growth)', 'Value', 'What it tells an FDE'], [
    ['ServiceNow gross margin at IPO', '63.2 percent', 'Even strong software companies carried services cost at the start'],
    ['Workday gross margin at IPO', '54.1 percent', 'Heavy implementation work pulls the margin down'],
    ['Suggested guardrail', '90 day sprints to production', 'Field work has a clock, it should not run open ended'],
    ['Suggested guardrail', 'Focus on 3 to 5 customers at a time', 'Depth on a few, then reuse what was learned']])}
<h3>What the numbers say</h3>
<p>Both companies in the first two rows are successful and well known. And both earned clearly less on each euro when they went public than a pure software company does, since so many people were needed for setting it up. This is not a disgrace. It becomes a problem if it stays like this.</p>
<p>The way out is in the lower two rows. A time limit, and few customers at a time, but with each one you learn something for the next.</p>
{story('Custom build or platform build', 'December 2026', '<p>Ramp\u2019s Forward Deployed software engineer post lists, among the duties, deciding whether to make a custom build for a customer or a platform build. The same judgement sits inside every FDE role: the code you write today is either a step toward the product or a cost you carry.</p>', 'https://jobs.thrivecap.com/companies/ramp-2/jobs/97905779-software-engineer-forward-deployed')}
<h3>The kind woman in the next room</h3>
<p>There is a person at the customer&rsquo;s who does IT for the whole floor. She is overworked, and you are nice and good at this. &ldquo;Could you quickly take a look at our report?&rdquo; You take a quick look. The next day somebody comes about the printer.</p>
<p>After two months you have made many friends, and what you are there for is three weeks behind. Nobody did this on purpose.</p>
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
<h3>A list instead of a no</h3>
<p>You do not have to become unfriendly. Write each of these requests down and send the list to the person who is paying on Fridays: &ldquo;This also came up this week. Should one of these things take the place of something else?&rdquo; Most of them quietly disappear. And one is really important, and now it is official.</p>
{see('fde', 'fd-pushback', 'Saying no, negotiation and expectations', 'How to word a no to custom work, and how to trade scope for time.')}
''', kw=['build vs custom', 'services margin', 'Accenture for X', 'staff augmentation', 'free consulting', 'platform build'])

K.lesson('hack', 'Hack debt and the field script register', f'''
<h3>The extension cable from 2011</h3>
<p>In the cellar there is an extension cable hanging across the ceiling, held by a coat hanger. Somebody put it up for one evening, for a party. Today the freezer is connected to it, the neighbour&rsquo;s bicycle charger, and something with a small green light that nobody recognises. Nobody dares to pull it out.</p>
{story('The one afternoon script that lived for years', 'Latent Space, 2025', '<p>Vinoo Ganesh tells of a retention script, known by its file name vinoo.groovy, that was written in one afternoon for a customer with about 100,000 people. It kept running, and the team had to maintain it for years. A quick fix became a product nobody chose to build, with none of the testing, ownership or documentation a product gets. His advice to FDEs is to know which fixes to keep.</p>', 'https://latent.space/p/forward-deployed-engineer-best-practices')}
<h3>One afternoon and several years</h3>
<p>It was a good script. It did what it was supposed to do, for a customer with 100,000 people. This is precisely why it stayed. Bad scripts are thrown away. The good quick ones become part of the building.</p>
<p>The error was not in writing it. The error was that on this afternoon nobody wrote down when it would be over.</p>
{cfg('The header every field script carries', """
# owner: priya
# customers: insurer
# expires: 2026-04-30
# purpose: one time import of last year's tickets into the claims assistant
# product status: none, one-off
# runbook: docs/runbooks/ticket-import.md
""", {1: 'A person or a team who answers for it. "none" is a flag, not an answer.', 2: 'Every customer it runs for. Three or more makes it a product candidate.', 3: 'A date, or "never" only after a decision to productise or template it.', 5: 'Links the script to a field note or RFC when it is part of a pattern.'}, lang='text')}
<h3>Five lines on the lid</h3>
<p>Somebody who freezes soup writes on the lid what it is and from when. This costs ten seconds. Whoever does not do this stands in front of the freezer in March and finds four boxes with something brown.</p>
<p>These lines are the lid. Who looks after it? Who uses it? Until when? The third one is the most uncomfortable one. &ldquo;never&rdquo; is allowed, but only if somebody has decided this and not because nothing better came to mind.</p>
{run('register')}
<h3>Three scripts, three judgements</h3>
<p>The program reads the lids. The first: nobody is responsible, it runs for one customer, and it has no end. This is the cable on the ceiling. The second: expired on 30 April, delete it. The third: four customers use it. Nobody planned this, but it has become something that belongs in the product.</p>
<p>It is astonishing how much one learns from five lines. Without them all three would look the same: a file with a name.</p>
{ts('script_register.ts', REGISTER_TS, {2: 'Each script\u2019s header as text, the same three made up scripts.', 9: 'Read every "# key: value" line into an object.', 23: 'A one customer script with no end date needs a decision.', 24: 'Dates in ISO form compare correctly as strings.', 25: 'Three or more customers makes it a product candidate.'})}
{table(['Kind of hack debt', 'Where it hides', 'How to pay it down'], [
    ['One-off scripts that never died', 'Cron jobs, scheduled tasks, a server under a desk', 'Register, owner, expiry, delete on the date'],
    ['Patched product code at one customer', 'A branch or a copied file in their deployment', 'Move the change behind an extension point, then upgrade cleanly'],
    ['Hard coded customer values', 'Constants in code for one tenant', 'Move them to the customer\u2019s values file'],
    ['Copies of the same helper at five customers', 'Five repos, five slightly different versions', 'One versioned template or package with an owner'],
    ['Secrets and paths only the FDE knows', 'A personal notebook', 'Runbook, secret store, account README']])}
<h3>An hour every quarter</h3>
<p>Take an hour every three months, open the list, and start at the top. Is it still running? Does somebody need it? Has the date passed? If nobody knows, switch it off and wait for two weeks, but keep it. If somebody calls, then you now know who is responsible.</p>
<p>Never delete something without asking just because you do not recognise it. The small green light could be the pump.</p>
{see('git', 'workflows', 'Git workflows', 'Branches, reviews and tags, and why long lived per customer branches drift.')}
''', kw=['hack debt', 'field scripts', 'script register', 'vinoo.groovy', 'expiry date', 'ownership'])

K.lesson('keep', 'Productise, template or throw away', f'''
<h3>Clearing out the cellar</h3>
<p>There are three heaps on the lawn. One for the house, one for the attic with a label on it, one for the dump. And there is always a fourth, which emerges by itself next to the door: &ldquo;we will see&rdquo;. In the evening the fourth is the biggest, and it is carried back into the cellar.</p>
{viz('fdreusekeep')}
<h3>Three questions about each thing</h3>
<p>In the animation there is the script from the previous lesson. How many customers need it? One: zero points. How long does it have to live? For years: two. How much work is it? Six hours a month: one. Three together. This makes it a thing for the attic: a version, a name, a label.</p>
<p>Two warnings appear as well: nobody at the customer will look after it after you, and it changes the inside of the product. So the next update will probably break it.</p>
<p>Now try &ldquo;Someone at the customer will own it&rdquo; and see how a warning disappears. Or raise the number of customers to eight. With each customer more it moves a little towards the house.</p>
{run('keeptoss')}
<h3>Six, zero, and twice three</h3>
<p>In the output there are four things. The connector for documents has 6: into the product. The import for last year has 0: throw it away, with a date. And two with 3 lie in between. This is the normal case, and here people have to talk to each other.</p>
<p>The points are not a law. They make sure that one talks about reach, duration and effort, and not about who wrote it. For the one who wrote it always wants to keep it.</p>
{table(['Outcome', 'When', 'What you do next'], [
    ['Productise', 'A pattern across customers, long life, real upkeep', 'Field note and RFC, product team review, delete the field copies when it ships'],
    ['Template or connector', 'A few customers, or not yet ready for the product', 'Version it, name an owner, write a support policy, publish it to the field team'],
    ['Throwaway', 'One customer, short life, low upkeep', 'Expiry date in the header, listed in the register, deleted on the day'],
    ['Decline', 'It only exists because of work the customer should own', 'Hand the need back to the customer team with notes']])}
{deep('Throwaway on purpose is good engineering', '<p>Not every line should be reusable. A one time migration helper that is clearly labelled, has a test for the one job it does and is deleted after the job is the right call. The danger is not throwaway code, it is throwaway code with no end date. The score in the widget is a starting point for a conversation with your team, not a rule. Adjust the weights to your product, write them down, and use them the same way every time.</p>')}
<h3>The pride in throwing things away</h3>
<p>For one customer you moved 80,000 old records in one night. It worked. Now this program lies there, and it was clever. Delete it. If you keep it, in a year somebody finds it, thinks that it is meant for them, and runs it on something else.</p>
<p>The knowledge about how you did it goes into a note. The program may go.</p>
''', kw=['productise', 'template', 'throwaway', 'keep or toss', 'decision rule'])

K.lesson('fork', 'Forks vs configuration and extension points', f'''
<h3>The altered cookbook</h3>
<p>A family gets a cookbook, and the grandmother crosses out things in it and writes in the margin. That is lovely. Two years later a new edition comes out with 40 corrections, one of them important: with the mushrooms it said the wrong thing. Now somebody has to transfer all the notes. Nobody does. They go on cooking from the old one, including the mushrooms.</p>
<p>If she had written her changes on a piece of paper and put it inside, she could simply move the piece of paper to the new book.</p>
{steps('Reach for these in order, and stop at the first that works', [
    '<b>Configuration</b>: a setting the product already has, in the customer\u2019s values file.',
    '<b>Feature flag</b>: a product feature turned on for this customer only.',
    '<b>Extension point</b>: a plugin, hook, webhook or connector the product calls.',
    '<b>Template</b>: a shared, versioned starting point the customer copies and owns.',
    '<b>Fork</b>: last, time boxed, with a plan and a date to merge back or delete.'])}
<h3>Five steps, and the last one is a cliff</h3>
<p>Go through them from top to bottom, and with each ask: &ldquo;Is this enough?&rdquo; A setting is nearly always enough, if somebody takes the trouble to look. With the third, the product has a place where one is allowed to plug something in. With the fourth the customer gets a copy of a template, and it belongs to them.</p>
<p>The fifth changes the product itself, for one customer. From this day on there are two products. With ten customers eleven.</p>
{versus('A fork or configuration', ['', 'Per customer fork', 'One artifact plus values'], [
    ['Upgrade', 'Merge by hand into every fork', 'Same release everywhere, values unchanged'],
    ['Security fix', 'Patch N copies, miss one', 'Ship once'],
    ['Testing', 'Each fork needs its own suite', 'One suite, plus a check of each values file'],
    ['Knowledge', 'Only the FDE knows the fork', 'The values file says what is different'],
    ['Cost over time', 'Grows with every customer', 'Grows slowly']],
    'If the product has no setting for what the customer needs, ask the product team for an extension point. That request is itself a field note.')}
{run('overlay')}
<h3>Three customers, one program</h3>
<p>In the output there are three lines. The bank keeps things for 2,555 days, seven years. The hospital has a different model and its own location. The retailer has practically only what everybody has. Three different customers, and the same program with three pieces of paper in it.</p>
<p>The last line is the best. Somebody wrote a setting that the product does not know: &ldquo;custom_sql_patch&rdquo;. It was refused. A piece of paper with something on it that nobody can read must not slip through. For otherwise the customer thinks it applies.</p>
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
<h3>If there is no setting for it</h3>
<p>Then you are standing there. The customer needs it on Friday, and the product cannot do it. Now the saw is lying on the table.</p>
<p>Ask the product team first: &ldquo;Where could there be a hole here that one could plug something into?&rdquo; Often it is an afternoon&rsquo;s work for them, and afterwards all customers have it. If it really will not do before Friday, then change it, but with a date and the name of the person who will change it back. And tell the customer that it is temporary.</p>
{see('agents', 'ag-frameworks', 'Agent frameworks', 'How frameworks expose tools, hooks and plugins, which are the extension points this lesson asks for.')}
''', kw=['fork', 'configuration', 'feature flag', 'extension point', 'plugin', 'values file', 'upgrade'])

K.lesson('tenant', 'Multi-tenant platform or custom single tenant installs', f'''
<h3>Flat, house, tent</h3>
<p>In a block of flats the roof is repaired once, and 40 families are dry. In a housing estate with 40 houses it is 40 roofs. This is more expensive, but nobody hears anybody else&rsquo;s music. And then there is somebody who lives on an island to which no road leads. Everything has to be brought there by boat.</p>
<p>There are reasons for all three. A bank does not want to live in a block of flats. A ministry sometimes has to live on the island.</p>
{table(['Tier', 'What the customer gets', 'Who asks for it', 'What stays the same'], [
    ['Shared (multi-tenant)', 'A tenant in the vendor\u2019s shared service, data walled off per tenant', 'Most customers', 'Everything, values set per tenant'],
    ['Dedicated (single tenant, vendor cloud)', 'Their own copy of the service and data store, run by the vendor', 'Customers with stricter isolation rules', 'Same images and charts, a dedicated values file'],
    ['Customer cloud or on-prem', 'The same artifact installed in their account or data centre', 'Regulated and public sector customers', 'Same images and charts, run by or with the customer'],
    ['Air-gapped', 'An offline bundle of the same artifact', 'Defence and sites with no internet', 'Same artifact, delivered as a signed bundle']])}
<h3>Four doors, and no fifth</h3>
<p>Look at the right-hand column. The same thing is there every time in different words: the same images. What is different is where it stands and who has the key, not what it is.</p>
<p>The trouble begins when somebody says: &ldquo;We need something between the second and the third.&rdquo; With this a fifth kind comes into the world, and it has its own mistakes, its own instructions, and exactly one person who knows it.</p>
{field('tiers at real customers', [
    ['A customer asks for a special network layout nobody else has', 'Map it to the nearest tier, then list the gap as a field note'],
    ['Each dedicated install runs a different version', 'Agree an upgrade window in the contract, and keep every install within one or two versions'],
    ['A fix is needed for one on-prem customer only', 'Ship it in the main release behind a flag, never as a patched image'],
    ['Sales offers a tier that does not exist', 'Bring it to the account team before it reaches the SOW']])}
{note('The tier list is a product decision. An FDE can propose one, but the price, the support terms and the upgrade promises belong to the product and account teams.', 'tip')}
<h3>Which version is running over there</h3>
<p>With one block of flats there is one version. With 40 houses there soon are eleven, if nobody pays attention. Then a customer reports an error, and the first half hour is spent on finding out which one they have.</p>
<p>Agree from the start how old something may become. &ldquo;At most two versions behind, and twice a year we have a window for it.&rdquo; It sounds like bureaucracy. It is what makes it possible to repair the roof everywhere when something is discovered in it at night.</p>
<h3>Start in the block of flats</h3>
<p>If a customer does not know what they need, begin with the simplest one, with well separated flats, and explain how it is separated. Often the wish for a house of their own comes from somebody having heard that shared is unsafe. Show them the walls. If a rule of their supervisory authority says otherwise, then the house. But then for this reason and not out of a feeling.</p>
{see('fde', 'fd-sysdesign', 'System design for FDEs', 'Single vs multi-tenant designs and tenant isolation.')}
{see('fde', 'fd-onprem', 'On-prem, private cloud and air-gapped deployments', 'Offline bundles of the same artifact.')}
''', kw=['multi-tenant', 'single tenant', 'dedicated', 'on-prem', 'air-gapped', 'tiers', 'one artifact'])

K.lesson('assets', 'Accelerators: connectors, templates and skills with owners', f'''
<h3>The decorator&rsquo;s cardboard templates</h3>
<p>A decorator cuts out a template from cardboard for the corners around sockets. The first takes 20 minutes. From then on each corner takes one. After ten years they have a box with 30 templates. This box is the reason why they finish at four.</p>
<p>If you look closely, it says on each who made it and for which kind of socket. Three have been crossed out: &ldquo;old standard, do not use any more&rdquo;.</p>
{table(['Accelerator', 'Example', 'Owner', 'Support policy'], [
    ['Connector', 'Reads a common document management system with the user\u2019s permissions', 'Field platform team', 'Two latest versions supported, security fixes for a year'],
    ['Starter template', 'An assistant repo with tracing, an eval suite and a kill switch', 'Field platform team', 'Customers copy it and own their copy, the template keeps improving'],
    ['Agent skill or MCP server', 'A packaged tool for a common task, such as reading invoices', 'The team that wrote it, named', 'Versioned, with a deprecation notice period'],
    ['Playbook', 'How to get through a typical bank security review', 'Field lead', 'Reviewed every quarter']])}
<h3>The column that is usually missing</h3>
<p>A connector, a template, a tool: every company has these things lying about somewhere. What it usually does not have is the third column. Who looks after it? If there is no name there, then nobody will use it a second time. They tried it once, it did not work, and nobody answered.</p>
<p>And the fourth: how long will it be supported? Five lines in a document save many conversations.</p>
{viz('fdreuseratio')}
<h3>The fifth customer</h3>
<p>In the animation a team has five customers. With the first, two out of ten building blocks came out of the box: 20 percent. With the fifth nine out of eleven: 82. Next to it grows the work that remains: 32 hours a month, 52, 64, 72, 80.</p>
<p>Look closely at this second line. It keeps on rising! But it rises more and more slowly. The first added 32 hours, the last only 8. Without the box it would be 204 hours a month at the end. This is more than one whole person, who does nothing else but hold together old things.</p>
<p>Change the hours per building block and see how quickly it becomes too much for a small team.</p>
{run('ratio')}
{steps('Contributing to the core product as an FDE (inner-source)', [
    'Talk to the owning product team first, with the field note and the evidence.',
    'Follow their contribution guide: tests, review rules, code style, design notes.',
    'Send a small pull request that solves the general case, with the customer detail left out.',
    'Answer the review like any product engineer, and expect to change the design.',
    'Once it ships, remove the field copy and update the register and the playbook.'])}
<h3>Going into somebody else&rsquo;s kitchen</h3>
<p>If you want to put your thing into the product, then you are a guest. Ask first. Wash your hands. Leave out what only your customer needs. And be prepared for somebody to say: &ldquo;Nice, but the other way round.&rdquo;</p>
<p>Many field engineers do this once, are offended by 14 comments, and never do it again. The 14 comments are the normal case. Ask anybody who works there.</p>
{see('agents', 'ag-mcpserver', 'Building an MCP server', 'A connector packaged as an MCP server is one of the most reusable accelerators an FDE can build.')}
''', kw=['solution accelerators', 'connectors', 'templates', 'agent skills', 'MCP server', 'inner-source', 'support policy', 'reuse ratio'])

K.lesson('ip', 'Who owns the code written onsite', f'''
<h3>The gardener and the rose</h3>
<p>A gardener looks after a park for a family. In the evenings he crosses roses there, in their greenhouse, with his knowledge. A new variety comes out of it. Whose is it? The family says: our greenhouse. He says: my hands. If they had talked about it beforehand, it would have been two sentences. Now it is two lawyers.</p>
{table(['Kind of code', 'Usual owner (common practice, check the contract)', 'Can it enter the product'], [
    ['The vendor\u2019s product and tools brought in (background IP)', 'Vendor', 'It is already the product'],
    ['Customer specific deliverables, such as their reports and their config', 'Often the customer', 'No, unless the contract grants a licence back'],
    ['General improvements to the product made onsite', 'Often the vendor, if the SOW says so', 'Yes, if the SOW and the review allow it'],
    ['Connectors and templates built onsite', 'Varies, the clause that matters most', 'Only when the SOW says who owns them'],
    ['Open source packages used', 'Their authors, under their licence', 'Only if the licence fits how the product is shipped']])}
<h3>The fourth row</h3>
<p>The top two rows are simple. The product belongs to those who brought it. The customer&rsquo;s reports belong to the customer, mostly. But the fourth: a connector that you wrote there, on their time and for their system, and that would help 30 others. &ldquo;Varies, the clause that matters most.&rdquo;</p>
<p>If it says nothing about this in the contract, then do not write it for reuse. First ask, then write. Not the other way round.</p>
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
<h3>You ask, others decide</h3>
<p>This list is there for you to take to your legal department and not to the customer. You are not the person who agrees on something like this. If you say nicely in the corridor &ldquo;Sure, it belongs to you&rdquo;, then you have perhaps just given away something that was not yours.</p>
{script('The connector question', [
    ['Customer', 'You built this connector here, on our time. Surely it is ours.'],
    ['FDE', 'Good question, and it matters. I will check what our agreement says before I put it in the product. If it is unclear, our legal teams should settle it.'],
    ['Customer', 'And if it goes in the product?'],
    ['FDE', 'Then you would get updates and fixes with every release, instead of maintaining your own copy. No data or settings of yours would be in it.']])}
<h3>How the conversation remains friendly</h3>
<p>She says: &ldquo;Surely it is ours.&rdquo; He does not disagree and does not agree. He says that he will look it up. And then he explains what she gets out of it: updates, without having to look after it herself. And that nothing of hers will be in it. This last sentence is what people are really worried about.</p>
{note('This lesson is orientation for engineers, not legal advice. Contracts differ, and only your company\u2019s legal team can say what a clause means.', 'warn')}
<h3>Going out with empty hands</h3>
<p>On the last day you have a lot on your computer. Take nothing with you that belongs to the customer. No data, no configuration, no &ldquo;I will keep it as an example&rdquo;. Not even for you alone. If you need the idea, write the idea down, without names and without lines of their code.</p>
<p>And with packages from the internet: note down which licences they have. One of these can say: &ldquo;Whoever uses this must publish everything.&rdquo; You want to know that before it is in the product.</p>
{see('fde', 'fd-scope', 'Scope, estimates and the statement of work', 'The SOW sections, including IP ownership of code written onsite.')}
{see('fde', 'fd-comply', 'Privacy and compliance for vendor engineers', 'Licences of open source packages and open weight models, and the SBOM.')}
''', kw=['IP ownership', 'background IP', 'deliverables', 'licence back', 'SOW', 'open source licence', 'SBOM'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What the box is worth</h3>
<p>Let us take the numbers from the animation. Five customers, 80 hours a month for everything specially made. Without shared parts 204. The difference is 124 hours a month. At 120 euros, 14,880 a month, nearly 180,000 a year.</p>
<p>Against this stands the effort for the box. Say one person spends two days a week on it: 70 hours a month, 8,400 euros. It pays off, but not by itself, and in the first three months not at all.</p>
<h3>A second example: the ski lift operators of Bansko</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Bansko in the Bulgarian Pirin mountains there is a ski area, and in the valleys around it five more, small ones. A software company from Sofia looked after a program for all six that reads the lift logs and says which part will soon have to be replaced. Kalina Dimitrova had set it up at the first one.</p>
<p>There had been something odd there. The oldest lift wrote its times without a year. She had made a small script for it in one evening. On the lid it said: &ldquo;Kalina, Bansko, until the end of the season, adds the year.&rdquo;</p>
<p>At the second, in Dobrinishte, her colleague Stoyan was working. He rang her: his lift did not write the year either. She sent him the script. At the third there was a lift of the same make. Stoyan sent it on. He changed two things in it, without telling her.</p>
<p>In April she opened the list, as she did every quarter. Her script was at the top: &ldquo;expired&rdquo;. She wanted to delete it and asked first. Four people answered. There were now five versions of it. In one of them a leap year was missing.</p>
<p>They sat together for an afternoon. Whose was it? Kalina called the legal department. In four contracts there was a sentence saying that improvements of the reading part belonged to the company. In the fifth there was nothing. There they asked, and the operator, Mr Petkov, said that he had thought it was theirs anyway, but he would like to have it in writing that nothing of his was in it.</p>
<p>Then she wrote to the product team. Not &ldquo;Please build this in&rdquo; but: &ldquo;Five of six customers have lifts that write no year. Here are the five solutions and what each one does wrong.&rdquo; They took it in, but the other way round to what she had expected. They did not add the year, they compared with the file&rsquo;s date. She thought that hers was nicer. After two days she thought that theirs was right.</p>
<p>In October the seventh customer came along, in Borovets. Stoyan needed nine days for everything. The first one had taken 11 weeks. He called Kalina in the evening and said that there had been nothing to do about the year. He sounded almost disappointed.</p>
<p>She deleted the old script. On the list there was now a line less. She looked at it for a while and then she closed the laptop.</p>
<h3>A wrong belief: write everything so that it can be reused</h3>
<p>After this chapter one could think that everything needs to be a pattern from the start. A module with settings, documentation, tests for five cases which do not exist yet.</p>
<p>But at the first customer you do not know what will be the same at the next one. You guess, and mostly you guess wrong. Then you have something that is complicated and yet does not fit.</p>
<p>The first time write it simply, with a label on the lid. The second time copy it and grumble. The third time you know what is really the same, and then make a pattern of it. Three is a good number for it, since with three you can see what they have in common.</p>
<h3>What you should take with you</h3>
<p>A dress or a pattern: know what you are making at the moment. Five lines on every lid, and one hour each quarter to read them. Three heaps and no fourth. A piece of paper in the cookbook instead of notes in the margin. Four kinds of house, and no fifth. The box needs somebody who looks after it. And talk about the rose beforehand.</p>
<p>Something for today: look in your freezer, your cellar or your downloads folder. Find three things without a label. Give each a label, or throw it away.</p>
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
