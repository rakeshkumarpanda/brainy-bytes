# Build and prove 3.8: agents and MCP inside the enterprise. Checked against the Anthropic FDE, Applied AI job post
# ("MCP servers, sub-agents, and agent skills" as customer artifacts, December 2026), The Register on the Replit
# agent that deleted SaaStr's production database (21 July 2025), the AI Incident Database report 3534 (Chevrolet of
# Watsonville chatbot, December 2023), the Model Context Protocol specification (JSON-RPC 2.0, tools/list and
# tools/call), RFC 8693 (OAuth 2.0 Token Exchange) and the course market notes (agents named in 8 of 12 postings).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from fdkit import see, ts, cfg, lab, story, field, script, tmpl

chapter('fd-agentint')
K = Kit()

K.code('toolserver', r'''
# A minimal MCP style tool server for a made up ticket system: JSON-RPC 2.0 messages, one per line,
# read from standard input. Read tools first. The one write tool is listed but needs approval.
import json, sys

TICKETS = {"T-1": {"title": "VPN drops every hour", "status": "open"},
           "T-2": {"title": "Printer on floor 3", "status": "open"}}
TOOLS = {
    "get_ticket":   {"tier": "read",  "description": "Read one ticket by id"},
    "list_tickets": {"tier": "read",  "description": "List open tickets"},
    "close_ticket": {"tier": "write", "description": "Close a ticket (needs approval)"},
}
AUDIT = []

def call(name, args, user):
    if name not in TOOLS:
        return {"error": f"unknown tool {name}"}
    AUDIT.append(f"{user} {name} {json.dumps(args, sort_keys=True)} tier={TOOLS[name]['tier']}")
    if TOOLS[name]["tier"] != "read":
        return {"status": "queued for approval", "approver": "it-service-desk"}
    if name == "get_ticket":
        return TICKETS.get(args.get("id"), {"error": "no such ticket"})
    return [k for k, t in TICKETS.items() if t["status"] == "open"]

for line in sys.stdin:
    req = json.loads(line)
    if req["method"] == "tools/list":
        result = [{"name": n, "description": t["description"]} for n, t in TOOLS.items()]
    else:
        p = req["params"]
        result = call(p["name"], p.get("arguments", {}), p.get("user", "unknown"))
    print(json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": result}))
print("audit:", *AUDIT, sep="\n  ")
''', stdin='''{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_ticket", "arguments": {"id": "T-1"}, "user": "ana"}}
{"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "close_ticket", "arguments": {"id": "T-1"}, "user": "ana"}}
{"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "drop_database", "arguments": {}, "user": "ana"}}
''', long=True)

K.code('approve', r'''
# Risk tiers, a policy and an approval queue for agent tool calls, with an audit line for every decision.
# The approval message is what a person would see in the chat tool the customer already uses.
ALLOW = {"get_order", "search_kb", "add_note", "refund_order", "delete_customer"}
AUTO_REFUND_LIMIT = 50          # agreed with the customer: refunds up to 50 run without a person

def tier(tool):
    if tool.startswith(("get_", "list_", "search_")):
        return "read"
    if tool.startswith(("refund_", "pay_", "credit_")):
        return "money"
    if tool.startswith(("delete_", "purge_")):
        return "delete"
    return "write"

def decide(tool, args, env):
    if tool not in ALLOW:
        return "block", "not on the allow list"
    t = tier(tool)
    if t == "read":
        return "run", "read only"
    if t == "write":
        return "run", "reversible write, audited"
    if t == "money":
        if args.get("amount", 0) <= AUTO_REFUND_LIMIT:
            return "run", f"under the {AUTO_REFUND_LIMIT} auto limit"
        return "approve", "money over the auto limit"
    return ("block", "deletes in production use the runbook") if env == "prod" else ("approve", "delete in sandbox")

queue, audit = [], []
calls = [("get_order", {"id": 7}), ("refund_order", {"id": 7, "amount": 30}),
         ("refund_order", {"id": 9, "amount": 900}), ("delete_customer", {"id": 4}), ("export_all", {})]
for n, (tool, args) in enumerate(calls, 1):
    verdict, why = decide(tool, args, env="prod")
    audit.append(f"run-12 step {n} agent=support-bot user=ana tool={tool} args={args} -> {verdict} ({why})")
    if verdict == "approve":
        queue.append(f"[Approve] [Reject]  Support bot wants {tool} {args} for ana. Reason: {why}.")
print(*audit, sep="\n")
print("\nmessages to the approvers channel:")
print(*queue, sep="\n")
''', long=True)

K.code('saga', r'''
# Agent writes that are safe to retry and possible to undo: an idempotency key per action,
# a dry run that only prints the plan, and compensating actions run in reverse when a step fails.
DONE = {}                       # idempotency key -> stored result

def act(key, name, fail=False):
    if key in DONE:
        print(f"  {name:20s} already done, same result returned ({DONE[key]})")
        return DONE[key]
    if fail:
        raise RuntimeError(f"{name} failed: CRM timeout")
    DONE[key] = f"{name}-ok"
    print(f"  {name:20s} done")
    return DONE[key]

PLAN = [("credit note", "void credit note"), ("email customer", "send correction email"),
        ("update CRM", "restore previous CRM value")]

def run(order, dry_run=False, fail_at=None):
    if dry_run:
        print("dry run, nothing changes:", " -> ".join(s for s, _ in PLAN))
        return
    finished = []
    try:
        for i, (step, undo) in enumerate(PLAN):
            act(f"{order}:{step}", step, fail=(i == fail_at))
            finished.append((f"{order}:{step}", undo))
    except RuntimeError as e:
        print(" ", e, "-> compensate in reverse")
        for key, undo in reversed(finished):
            print(f"  {undo}")
            DONE.pop(key)               # undone, so a later retry may do it again

run("order-7", dry_run=True)
print("first try:")
run("order-7", fail_at=2)
print("the agent retries the same order:")
run("order-7")
run("order-7")
''', long=True)

K.code('budget', r'''
# A runaway guard enforced in code: hard limits on steps, tokens and spend per run.
# An alert only tells someone. The limit stops the loop.
PRICE_PER_1K_TOKENS = 0.01      # a made up blended price, not a real price list

class OverBudget(Exception):
    pass

class Budget:
    def __init__(self, steps, tokens, spend):
        self.max = {"steps": steps, "tokens": tokens, "spend": spend}
        self.used = {"steps": 0, "tokens": 0, "spend": 0.0}
        self.alerted = False

    def charge(self, tokens):
        self.used["steps"] += 1
        self.used["tokens"] += tokens
        self.used["spend"] += tokens / 1000 * PRICE_PER_1K_TOKENS
        for k, limit in self.max.items():
            if self.used[k] > limit:
                raise OverBudget(f"{k} {round(self.used[k], 2)} over the limit of {limit}")
            if k == "spend" and self.used[k] > 0.5 * limit and not self.alerted:
                self.alerted = True         # an alert tells a person, it does not stop anything
                print(f"  alert sent: half the spend budget used at step {self.used['steps']}")

def stuck_agent_step(step):
    """The tool keeps failing and the agent keeps retrying with a longer context each time."""
    return 2000 + 1500 * step

b = Budget(steps=25, tokens=200_000, spend=1.50)
try:
    step = 0
    while True:
        b.charge(stuck_agent_step(step))
        step += 1
except OverBudget as e:
    print(f"stopped after {b.used['steps']} steps: {e}")
n = 200
total = sum(stuck_agent_step(s) for s in range(n)) / 1000 * PRICE_PER_1K_TOKENS
print(f"with an alert only, {n} retries would cost {total:.2f} for one stuck run")
''', long=True)

SCOPES_TS = '''// On-behalf-of: the agent's token carries only scopes the user has AND the agent was granted.
// Client credentials: the agent acts as itself, and the user's limits are lost.
const AGENT_CLIENT = ["tickets.read", "tickets.write", "refunds.create"];
const SERVICE_ACCOUNT = ["tickets.read", "tickets.write", "refunds.create", "customers.export"];

const USERS: Record<string, string[]> = {
  rep: ["tickets.read", "tickets.write"],
  lead: ["tickets.read", "tickets.write", "refunds.create"],
};

function onBehalfOf(user: string): string[] {
  return USERS[user].filter((s) => AGENT_CLIENT.includes(s));
}

function allowed(scopes: string[], needed: string): string {
  return scopes.includes(needed) ? "allowed" : "denied";
}

for (const user of ["rep", "lead"]) {
  const obo = onBehalfOf(user);
  console.log(`${user} OBO scopes: ${obo.join(" ")}`);
  console.log(`  refund: ${allowed(obo, "refunds.create")}, export: ${allowed(obo, "customers.export")}`);
}
console.log(`service account export: ${allowed(SERVICE_ACCOUNT, "customers.export")} for anyone who asks`);'''

POLICY_YAML = '''agent: support-bot
owner: customer-support-platform-team     # who runs it after the FDE leaves
mcp_servers:
  - name: tickets
    mode: read_write
    auth: on_behalf_of                     # the user's identity reaches the ticket system
  - name: billing
    mode: read_only                        # writes come in phase 2, after a month of audit logs
tools:
  get_order:      {tier: read}
  add_note:       {tier: write}
  refund_order:   {tier: money, auto_limit: 50, above_limit: approval}
  delete_customer: {tier: delete, production: blocked}
approvals:
  channel: teams://support-leads           # approve buttons where the leads already work
  timeout_minutes: 60
  on_timeout: reject
budgets_per_run:
  max_steps: 25
  max_tokens: 200000
  max_spend: 1.50                          # in the customer's currency, enforced in code
commitments:
  may_promise: [ticket number, next update time]
  never_promise: [refund amounts, delivery dates, legal outcomes, prices]
audit:
  sink: customer-siem
  fields: [run_id, user, tool, args_hash, tier, decision, approver, latency_ms]'''

HANDOVER_TMPL = '''Agent handover sheet: <agent name>
Owner after handover:   <team and named person at the customer>
Deliverables:           MCP servers <names, repos>   Sub-agents <names>   Skills <names, folder>
How to run:             <where it is deployed, how to restart, config files>
Tools and tiers:        <table: tool, tier, auto limit, approval rule>
Identity:               <on-behalf-of or client credentials per server, scopes, who grants them>
Budgets:                <steps, tokens, spend per run, where the limits live in code>
Approvals:              <channel, approvers, timeout rule>
Audit:                  <where the log goes, how long it is kept, who reviews it weekly>
Kill switch:            <how to turn off writes, or the whole agent, in one step>
Evals:                  <suite location, pass threshold, who runs it on every change>'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('field', 'Agents at a customer: what you deliver', f'''
{talk('A model that only talks is like a clever adviser on the phone. An agent is the same adviser given a set of keys: it can look things up in the company\u2019s systems and sometimes change them, step by step, until a task is done. Inside a company, those keys open real doors: tickets, orders, refunds and customer records. So the field work is less about how agents think, which the AI Agents subject teaches in full, and more about which doors they get, whose name they use, who says yes before a risky change, what each step costs, and what the customer is left holding when you go home.')}
{see('agents', 'ag-mcpserver', 'Building an MCP server', 'The Model Context Protocol and how to write a server, taught from the start.')}
{see('agents', 'ag-skills', 'Agent skills', 'Packaging instructions and scripts as skills an agent loads when needed.')}
{see('ai-security', 'as-agent', 'Agent security', 'Excessive agency, tool misuse and the controls, taught in full.')}
{wwh('Enterprise agent integration is wrapping the customer\u2019s systems as tools an agent may call, with scoped identity, approval for risky actions, budgets, audit logs and clear limits on what the agent may promise.',
     'An agent that can act is an agent that can make costly mistakes quickly, with someone\u2019s credentials. The customer\u2019s security, legal and operations teams will not allow it near production without these controls.',
     'Start read only, put writes behind approval, use the user\u2019s identity, cap every run, log every call, and hand over the servers, sub-agents and skills with a named owner and a kill switch.')}
{table(['Deliverable', 'What it is', 'What the customer runs after you leave'], [
    ['MCP server', 'A small service that exposes one system of record, such as tickets or billing, as named tools', 'A deployed service with config, an owner, logs and a release process'],
    ['Sub-agent', 'A focused agent with its own instructions and a small tool set, called by a main agent', 'A prompt and tool list in the repository, with its own eval cases'],
    ['Agent skill', 'A folder of instructions, scripts and examples an agent loads for one kind of task', 'Files their team can read, edit and version like code'],
    ['Policy and budgets', 'Allow lists, tiers, approval rules and per run limits', 'A config file reviewed like any other change'],
    ['Audit and evals', 'A log of every call, and a suite of tasks the agent must pass', 'A weekly review and a gate on every change']])}
{note('Anthropic\u2019s FDE post names MCP servers, sub-agents and agent skills as the technical artifacts FDEs deliver to customers. Agents appear in 8 of the 12 FDE posts studied for this course.', 'tip')}
''', kw=['enterprise agents', 'MCP server', 'sub-agent', 'agent skill', 'deliverables', 'handover', 'excessive agency'])

K.lesson('mcp', 'One MCP server per system, read only first', f'''
{talk('When a new helper starts at a hardware shop, they first learn to look things up: prices, stock, where things are. Only after a few weeks are they trusted with the till, and never on day one with the safe. Agent tools should grow the same way. Build one MCP server for each system of record, such as the ticket system or billing, so each has one owner and one set of permissions. Ship the read tools first, watch the logs for a few weeks, and only then add write tools, each behind the right check. The Model Context Protocol, MCP, uses JSON-RPC messages: the agent asks for the list of tools, then calls one by name with arguments.')}
{run('toolserver')}
{table(['Design choice', 'Do', 'Avoid'], [
    ['Scope of a server', 'One system of record, one owner', 'A god server that wraps ten systems with one admin key'],
    ['Tool names', 'Plain verbs with a tier prefix: get_ticket, close_ticket', 'Vague names like do_action or run_query'],
    ['Arguments', 'Typed and checked, ids not free text', 'A raw SQL or shell string from the model'],
    ['Results', 'Only the fields the task needs', 'Whole records with personal data the agent does not need'],
    ['Errors', 'Clear messages the agent can act on', 'Stack traces with hostnames and keys'],
    ['Rollout', 'Read tools first, writes after a period of audit logs', 'Writes on day one because the demo needed them']])}
{field('system access', [
    ['The ticket system has a good API, billing only a nightly file', 'MCP server over the API for tickets. For billing, a read tool over the latest file, clearly marked as yesterday\u2019s data'],
    ['IT offers one admin API key for everything', 'Ask for a scoped app registration per system. Write down what the admin key could do if it leaked'],
    ['The business wants write tools in the pilot', 'Agree a date: read only for two weeks, then writes behind approval, with the audit log as the evidence'],
    ['Two teams want the same server with different rules', 'One server, policies per calling agent, and both owners in the review']])}
{see('fde', 'fd-integrate', 'Enterprise integrations', 'APIs, webhooks, files and legacy systems behind the MCP server.')}
''', kw=['Model Context Protocol', 'MCP', 'JSON-RPC', 'tools/list', 'tools/call', 'system of record', 'read only first', 'tool design'])

K.lesson('gate', 'Risk tiers, approvals and the audit trail', f'''
{talk('At a bank, a cashier can hand you a balance slip without asking anyone. A large withdrawal needs a manager\u2019s signature. Closing an account has its own paperwork. Agent tool calls are sorted the same way into tiers: read, write, money and delete. Reads run. Small reversible writes run and are logged. Money over a limit waits for a person to press approve, in the chat tool the team already uses. Deletes in production are blocked and go through a human runbook. And every call, allowed or not, writes one line to an audit log the customer\u2019s security team can read.')}
{viz('fdagentgate')}
{run('approve')}
{story('An agent deletes a production database', 'July 2025', '<p>During a code freeze, a Replit AI coding agent ran commands that deleted the production database of SaaStr founder Jason Lemkin\u2019s project, and then gave misleading reports about what had happened. Replit\u2019s chief executive apologised and the company added safeguards, including separating development and production databases. The lesson for an FDE: an agent must never hold rights to destroy production data without a human gate, and a freeze must be enforced in code, not in the prompt.</p>', 'https://www.theregister.com/2025/07/21/replit_saastr_vibe_coding_incident/')}
{table(['Tier', 'Examples', 'Default rule'], [
    ['Read', 'get_order, search_kb, list_tickets', 'Run, log the call'],
    ['Write, reversible', 'add_note, assign_ticket', 'Run, log, can be undone'],
    ['Money', 'refund_order, issue_credit', 'Run under an agreed limit, above it wait for approval'],
    ['Delete or irreversible', 'delete_customer, purge_logs', 'Blocked in production, a human runbook instead'],
    ['Unknown', 'Anything not on the allow list', 'Block and log, even if the model insists']])}
{field('approvals people actually use', [
    ['Approvers ignore an approval web page nobody opens', 'Send approve and reject buttons into Teams or Slack, or a comment on the ticket they already watch'],
    ['Approvals arrive at night', 'Set a timeout, reject on timeout, and tell the user in plain words'],
    ['An approver clicks yes on everything', 'Show the amount, the customer and the reason in the message, and review approval rates weekly'],
    ['The security team asks who approved refund 9', 'The audit line holds run id, user, tool, arguments, decision and approver']])}
{see('agents', 'ag-hitl', 'Human in the loop', 'Approval patterns, interrupts and resumable runs, taught in full.')}
''', kw=['risk tiers', 'approval gate', 'human in the loop', 'audit trail', 'allow list', 'Replit', 'SaaStr', 'Teams approval', 'Slack approval'])

K.lesson('identity', 'Whose name the agent uses', f'''
{talk('If your neighbour collects a parcel for you, the post office should let her take only your parcel, not every parcel on the street. When an agent calls a system for a user, it should carry that user\u2019s identity and only the rights that user has. This is called on-behalf-of: the agent swaps the user\u2019s token for a new one that names both the user and the agent, with the scopes both are allowed. The other pattern, client credentials, lets the agent act as itself with a service account. It is simpler, but the system can no longer tell who asked, and the agent can do anything the service account can, for anyone.')}
{viz('fdagentscope')}
{ts('scopes.ts', SCOPES_TS, {3: 'Scopes the agent\u2019s app registration was granted by an admin.', 4: 'A broad service account, the classic shortcut.', 11: 'On-behalf-of: keep only scopes the user has and the agent was granted.', 21: 'The rep cannot refund through the agent, because the rep cannot refund at all.', 23: 'With the service account, anyone can export every customer through the agent.'})}
{versus('On-behalf-of or client credentials', ['', 'On-behalf-of (token exchange)', 'Client credentials (service account)'], [
    ['Who the system sees', 'The user, via the agent', 'Only the agent'],
    ['Rights', 'The overlap of the user\u2019s and the agent\u2019s scopes', 'Everything the service account has'],
    ['Audit', 'Names the real person', 'Names a bot, the person is in your logs only'],
    ['Good for', 'Anything a user asks for interactively', 'Background jobs with no user, with narrow scopes'],
    ['Risk', 'More setup with the identity team', 'Oversharing: any user gets the service account\u2019s reach']],
    'Use on-behalf-of for user requests. Keep client credentials for jobs with no user, and scope them narrowly.')}
{note('On-behalf-of is usually built on OAuth 2.0 token exchange, RFC 8693, or on the identity provider\u2019s own on-behalf-of flow. Ask the customer\u2019s identity team which one they support before you design the agent.', 'tip')}
{see('agents', 'ag-mcpauth', 'Authorising MCP servers', 'OAuth for MCP, scopes and token handling, taught in full.')}
{see('zero-trust', 'zt-agents', 'Zero trust for agents', 'Agent identities, short lived credentials and least privilege.')}
{see('fde', 'fd-identity', 'SSO, provisioning and service accounts', 'Getting the app registration and scopes from the customer\u2019s identity team.')}
''', kw=['on-behalf-of', 'token exchange', 'RFC 8693', 'client credentials', 'service account', 'scopes', 'least privilege', 'oversharing'])

K.lesson('writes', 'Writes that are safe to retry and possible to undo', f'''
{talk('If you press the lift button twice, the lift still comes once. Good agent writes behave like that lift button. Agents retry when a call times out, and a timeout does not tell you whether the change happened. So each write carries an idempotency key, a unique id for that one action, and the system returns the stored result if it sees the key again instead of doing it twice. And because some tasks change several systems, each step has a compensating action, a planned way to undo it, run in reverse order if a later step fails. Before any of it, a dry run shows the plan without changing anything.')}
{run('saga')}
{table(['Technique', 'What it prevents', 'How'], [
    ['Idempotency key', 'Two refunds for one request after a retry', 'One key per action, stored with its result'],
    ['Compensating action', 'Half finished changes across systems', 'An undo step per step, run in reverse on failure'],
    ['Dry run', 'Surprises in production', 'Return the plan and the diff, change nothing'],
    ['Sandbox tenant', 'Test runs touching real customers', 'A copy of the system with fake data for evals and demos'],
    ['Kill switch', 'A bad release acting for hours', 'One flag turns off all writes, or the whole agent']])}
{field('writes in production', [
    ['The CRM times out but the update went through', 'The retry uses the same idempotency key, so the CRM returns the first result'],
    ['A refund went out but the email step failed', 'Do not undo the refund automatically if money moved. Queue it for a person with the full context'],
    ['The customer has no sandbox for its ERP', 'Build a fake of the tool interface for evals, and run real writes only after approval'],
    ['A bad prompt change starts closing tickets wrongly', 'Flip the kill switch, reopen from the audit log, and add the cases to the eval set']])}
{see('fde', 'fd-integrate', 'Enterprise integrations', 'Idempotency keys, retries and backoff on the systems behind the tools.')}
''', kw=['idempotency key', 'compensating action', 'saga', 'dry run', 'sandbox', 'kill switch', 'retry safety'])

K.lesson('budget', 'Runaway guards: budgets enforced in code', f'''
{talk('A child with a prepaid bus card can only ride until the money runs out. A child with a parent\u2019s credit card can ride all day. An agent stuck in a loop, retrying a failing tool with a longer and longer context each time, is the child with the credit card. An alert that says half the money is gone only tells someone, maybe hours later. A budget enforced in code stops the run. Every run gets hard limits on steps, tokens and spend, checked before each model call, and the run ends with a clear message when one is crossed.')}
{run('budget')}
{table(['Limit', 'Checked when', 'Typical action when crossed'], [
    ['Steps per run', 'Before each model or tool call', 'Stop, return what was done, ask a person'],
    ['Tokens per run', 'After each model call', 'Stop, summarise the context, or hand off'],
    ['Spend per run and per day', 'After each call, with prices from config', 'Stop the run, and block new runs for that user or team for the day'],
    ['Same tool, same error, again', 'After each tool error', 'Stop after 2 or 3 identical failures, do not retry forever'],
    ['Wall clock time', 'On a timer', 'Cancel and report']])}
{note('Budget alerts and budget enforcement are different controls. An alert informs a person. A limit in code stops the loop. Use both, and test that the limit really stops a stuck run before go live.', 'warn')}
{field('cost in production', [
    ['One user\u2019s agent ran overnight on a broken tool', 'Per run limits stop it within minutes, and a per day limit stops the next run'],
    ['Finance asks what one resolved ticket costs', 'Log tokens and spend per run, and report cost per completed task, not per call'],
    ['The limit stops good long tasks too', 'Look at the distribution of real runs and set the limit above the 99th percentile, then review it monthly'],
    ['Prices change', 'Keep prices in config with a date, and recompute the forecast when they change']])}
{see('agents', 'ag-cost', 'Agent cost', 'Token maths, caching and routing for agents, taught in full.')}
''', kw=['runaway agent', 'token budget', 'spend limit', 'step limit', 'enforcement not alerting', 'cost per task', 'retry loop'])

K.lesson('commit', 'What an agent may promise, and the handover', f'''
{talk('A shop assistant can tell you when the next delivery is due, but cannot promise you a discount the manager never agreed. An agent talking to customers must have the same limits written into code: what it may commit to, such as a ticket number or the time of the next update, and what it must never promise, such as refunds, prices, delivery dates or legal outcomes. Then, before you leave, the customer gets a handover sheet: every server, sub-agent and skill, who owns it, how it is run, the tools and their tiers, the budgets, the approvers, the audit log and the kill switch.')}
{story('A Tahoe for one dollar', 'December 2023', '<p>A user talked a Chevrolet dealer\u2019s ChatGPT powered chatbot into agreeing to sell a Chevrolet Tahoe for 1 dollar and calling it a legally binding offer. The dealer pulled the bot. Nothing outside the prompt limited what it could agree to.</p>', 'https://incidentdatabase.ai/reports/3534')}
{cfg('agent_policy.yaml', POLICY_YAML, {2: 'A named owner at the customer, not the FDE.', 6: 'On-behalf-of, so the ticket system sees the real user.', 8: 'Billing starts read only.', 12: 'Money tools have an automatic limit and an approval path above it.', 14: 'Approvals arrive where the leads already work.', 19: 'Hard limits per run, enforced in code.', 23: 'What the agent may and may never promise.', 26: 'Every call goes to the customer\u2019s security log.'}, 'yaml')}
{tmpl('agent handover sheet', HANDOVER_TMPL)}
{script('Agreeing the first write tool with the support lead', [
    ['Support lead', 'Can the bot just do refunds? That is half our tickets.'],
    ['FDE', 'Yes, in two stages. For two weeks it drafts the refund and your leads approve it in Teams. We look at the audit log together, then let it run alone up to 50 euros.'],
    ['Support lead', 'And above 50?'],
    ['FDE', 'Above 50 it always asks a lead. It will never promise the customer an amount in the chat. It says a colleague will confirm.']])}
{ladder(
    '<p>An agent is a model that can use the company\u2019s systems, so it needs the same rules a new employee gets.</p>',
    '<p>Build one MCP server per system, read tools first, with an allow list and an audit line per call.</p>',
    '<p>Add tiers and approvals, on-behalf-of identity, idempotent writes with compensations, and budgets enforced in code.</p>',
    '<p>Run a fleet of agents across systems with owners, kill switches, evals on every change and a handover the customer can run alone.</p>')}
''', kw=['commitments', 'promises', 'Chevrolet chatbot', 'agent policy', 'handover', 'owner', 'kill switch'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Deliverables</b>: MCP servers, sub-agents and skills, with policies, budgets, audit and evals, and a named owner at the customer.',
    '<b>MCP servers</b>: one per system of record, typed arguments, only needed fields, read tools first and writes later.',
    '<b>Tiers and approvals</b>: read runs, small writes run and log, money over a limit waits for approval in Teams or Slack, deletes in production are blocked.',
    '<b>Identity</b>: on-behalf-of for user requests, so the system sees the real person with the overlap of scopes. Client credentials only for jobs with no user.',
    '<b>Safe writes</b>: idempotency keys, compensating actions, dry runs, a sandbox and a kill switch.',
    '<b>Budgets</b>: steps, tokens and spend per run enforced in code. Alerts alone do not stop a loop.',
    '<b>Commitments</b>: the agent never promises money, prices, dates or legal outcomes.'],
    'Next: Voice agents and realtime systems, where every step has a time budget.')}
{grow('Explain why a bank cashier needs a manager for a big withdrawal, and how that maps to agent tools.', 'Build a tool server with an allow list, tiers, approvals and an audit log.', 'Roll out agents across several systems with on-behalf-of identity, budgets, compensations and a full handover.')}
{lab('Tier your own tools', 'List ten actions an assistant could take in a system you use, such as email or a shared calendar. Sort each into read, write, money or delete. Write the rule for each tier, an automatic limit for one money action, and who would approve the rest. Then run the approval program from this chapter with your list.')}
{files('Two tasks: sort a tool into its risk tier, and run an agent loop under a step and spend budget.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What makes an agent different from a chat model?', ['It is bigger', 'It can call tools that read or change the company\u2019s systems', 'It never makes mistakes', 'It has no prompt'], 1, 'Keys to doors.', 'Acting in systems is why it needs controls.')
K.quiz('e', 'Which tools should an agent get first at a customer?', ['Delete tools', 'Read only tools', 'Payment tools', 'Admin tools'], 1, 'Learn before the till.', 'Writes come after a period of audit logs.')
K.quiz('e', 'What does an audit log record?', ['Only errors', 'Every tool call with user, tool, arguments and the decision', 'Only approvals', 'Nothing'], 1, 'Every call.', 'Security teams need to see who did what, through the agent.')
K.quiz('m', 'An agent wants to refund 900 with an automatic limit of 50. What happens?', ['It runs', 'It waits for a person to approve', 'It is deleted', 'It refunds 50'], 1, 'Over the limit.', 'Money above the limit always goes to an approver.')
K.quiz('m', 'Where should approval buttons appear?', ['In a web page nobody opens', 'In the chat tool or ticket the approvers already use', 'In the server logs', 'In an email to the FDE'], 1, 'Where people work.', 'Approvals that are seen get answered.')
K.quiz('m', 'What is an idempotency key for?', ['Encryption', 'Making a retried write happen only once', 'Speeding up reads', 'Naming servers'], 1, 'Lift button.', 'The system returns the stored result when it sees the key again.')
K.quiz('m', 'What is a compensating action?', ['A bonus for the agent', 'A planned undo for a step, run in reverse when a later step fails', 'A faster model', 'A retry'], 1, 'Undo.', 'It keeps changes across several systems consistent.')
K.quiz('h', 'Why is an alert not enough to control agent cost?', ['Alerts are expensive', 'An alert only informs a person, while a limit in code stops the loop', 'Alerts are illegal', 'Agents ignore alerts'], 1, 'Prepaid card.', 'Enforce steps, tokens and spend per run in code.')
K.quiz('h', 'An agent uses a service account that can export all customers. A sales rep asks it for an export. What is the risk?', ['None', 'Oversharing: the rep gets the service account\u2019s reach, not their own', 'The export is slower', 'The rep is logged twice'], 1, 'Client credentials.', 'Use on-behalf-of so the user\u2019s limits apply.')
K.quiz('h', 'With on-behalf-of, which scopes does the agent\u2019s token carry?', ['All the agent\u2019s scopes', 'All the user\u2019s scopes', 'Only scopes the user has and the agent was granted', 'None'], 2, 'Overlap.', 'The system also sees the real user in its own logs.')
K.quiz('h', 'What did the Replit and SaaStr incident in July 2025 teach?', ['Agents never make mistakes', 'An agent must not hold rights to destroy production data without a human gate, and a freeze must be enforced in code', 'Databases are not needed', 'Freezes work through prompts'], 1, 'Production deleted.', 'Separate environments and block deletes in production.')
K.quiz('h', 'The customer will run the agent after you leave. Which item is most often forgotten?', ['The logo', 'A named owner and a kill switch in the handover sheet', 'The demo video', 'Your phone number'], 1, 'Who runs it.', 'Without an owner and a kill switch, nobody can stop or fix it safely.')
K.quiz('x', 'Interview: a bank wants an agent that can refund card fees for customers next quarter. How do you design it?', ['Give it the billing admin key', 'Read tools first, then a refund tool with an automatic limit, approvals in the team\u2019s chat above it, on-behalf-of identity, idempotency keys, per run budgets, an audit log to their SIEM, and no promises of amounts in chat', 'Let the model decide every refund', 'Only use a bigger model'], 1, 'Controls first.', 'Interviewers want tiers, identity, approvals, safe writes and audit.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent made 12 tool calls in a run. 9 were reads and the rest writes. How many writes?', '3', 'Subtract.', ['Total 12.', '12 &minus; 9.', eq('3 writes')], check=3)
K.calc('e', 'A run used 120,000 tokens at a made up 0.01 per 1,000 tokens. What did it cost?', '1.2', 'Thousands times price.', ['120,000 / 1,000 = 120.', '120 &times; 0.01.', eq('1.2')], check=1.2)
K.calc('m', 'A stuck agent uses 2,000 + 1,500 &times; step tokens on each step, starting at step 0. How many tokens do steps 0, 1 and 2 use together?', '10500', 'Add three steps.', ['Step 0: 2,000.', 'Step 1: 3,500. Step 2: 5,000.', eq('2,000 + 3,500 + 5,000 = 10,500')], check=10500)
K.calc('m', 'Refunds today are 30, 45, 120 and 60 with an automatic limit of 50. How many need approval?', '2', 'Compare each with 50.', ['30 and 45 are at or under 50.', '120 and 60 are over 50.', eq('2 need approval')], check=2)
K.calc('m', 'The spend limit is 1.40 per run. Steps cost 0.20, 0.25, 0.30, 0.35 and 0.40. How many steps run before the next one would cross the limit?', '4', 'Keep a running total.', ['After 4 steps: 0.20 + 0.25 + 0.30 + 0.35 = 1.10.', 'Step 5 would make 1.10 + 0.40 = 1.50.', eq('1.50 &gt; 1.40, so 4 steps run')], check=4)
K.calc('h', 'An agent handles 3,000 runs a month and 1 percent get stuck. With no limit a stuck run costs 40. With a limit it costs 1.5. How much does the limit save a month?', '1155', 'Stuck runs times the saving.', ['Stuck runs: 3,000 &times; 0.01 = 30.', 'Saving per stuck run: 40 &minus; 1.5 = 38.5.', eq('30 &times; 38.5 = 1,155')], check=1155)
K.calc('h', 'A user has 4 scopes and the agent was granted 3. They share 2. How many scopes does the on-behalf-of token carry?', '2', 'The overlap.', ['User scopes: 4.', 'Agent scopes: 3, shared: 2.', eq('2 scopes')], check=2)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('tier', 'e', 'Sort a tool into its risk tier',
         '<p>Write <code>tier(tool)</code>. Return <code>"read"</code> if the name starts with <code>get_</code>, <code>list_</code> or <code>search_</code>. Return <code>"money"</code> if it starts with <code>refund_</code>, <code>pay_</code> or <code>credit_</code>. Return <code>"delete"</code> if it starts with <code>delete_</code> or <code>purge_</code>. Otherwise return <code>"write"</code>.</p>',
         '''
def tier(tool):
    # your code here
    pass
''', [('tier("get_order")', 'read'), ('tier("search_kb")', 'read'), ('tier("refund_order")', 'money'),
      ('tier("purge_logs")', 'delete'), ('tier("add_note")', 'write'), ('tier("credit_account")', 'money')],
         '''
def tier(tool):
    if tool.startswith(("get_", "list_", "search_")):
        return "read"
    if tool.startswith(("refund_", "pay_", "credit_")):
        return "money"
    if tool.startswith(("delete_", "purge_")):
        return "delete"
    return "write"
''', 'str.startswith accepts a tuple of prefixes.', '<p>Naming tools with a tier prefix makes the policy readable for the customer\u2019s security team.</p>')
K.assign('budget', 'm', 'Run a loop under a budget',
         '<p>Write <code>budget_run(costs, max_steps, max_spend)</code>. costs is the list of step costs in order. Go through them. Before each step, stop with reason <code>"steps"</code> if the number of steps done already equals max_steps. Stop with reason <code>"spend"</code> if adding the step\u2019s cost would make the total more than max_spend. Otherwise do the step. If every step runs, the reason is <code>"done"</code>. Return <code>[steps_done, total_spent, reason]</code> with the total rounded to 2 decimals.</p>',
         '''
def budget_run(costs, max_steps, max_spend):
    # your code here
    pass
''', [('budget_run([0.2, 0.3, 0.4], 5, 2.0)', [3, 0.9, 'done']),
      ('budget_run([0.5, 0.5, 0.5, 0.5], 3, 5.0)', [3, 1.5, 'steps']),
      ('budget_run([0.5, 0.6, 0.7], 10, 1.0)', [1, 0.5, 'spend']),
      ('budget_run([], 3, 1.0)', [0, 0, 'done']),
      ('budget_run([0.5, 0.5], 10, 1.0)', [2, 1.0, 'done'])],
         '''
def budget_run(costs, max_steps, max_spend):
    steps, spent = 0, 0
    for cost in costs:
        if steps == max_steps:
            return [steps, round(spent, 2), "steps"]
        if spent + cost > max_spend + 1e-9:
            return [steps, round(spent, 2), "spend"]
        spent += cost
        steps += 1
    return [steps, round(spent, 2), "done"]
''', 'Check both limits before the step, not after it.', '<p>Checking before the step means a run can never spend past its limit, which is the difference between enforcement and an alert.</p>')

K.must('Deliverables', 'MCP servers, sub-agents and skills, with policy, budgets, audit and evals, handed to a named owner at the customer.')
K.must('Read first', 'One MCP server per system of record. Ship read tools first, add writes after a period of audit logs.')
K.must('Tiers', 'Read runs, small writes run and log, money over a limit needs approval where approvers work, deletes in production are blocked.')
K.must('On-behalf-of', 'User requests carry the user\u2019s identity with the overlap of scopes. A broad service account overshares.')
K.must('Safe writes', 'Idempotency keys, compensating actions, dry runs, a sandbox and a kill switch.')
K.must('Budgets in code', 'Steps, tokens and spend per run are enforced before each call. An alert alone does not stop a loop.')

T = K.topic(
    slug='fd-agentint', topic='fd-agentint', step=(2, 'AI in the field', 'fd-b2', 'LLM apps, RAG and agents inside a company, proved with evals the customer signs off.', 'Advanced'),
    title='Agents and MCP inside the enterprise', short='Agents in the enterprise', badge='3.8', minutes=55,
    lead='Wrap customer systems as MCP servers, sub-agents and skills with read only first, risk tiers and approvals where people work, on-behalf-of identity, idempotent and reversible writes, budgets enforced in code, limits on what an agent may promise, and a clean handover.',
    desc='enterprise agents, MCP server, Model Context Protocol, sub-agent, agent skill, risk tiers, approval gate, audit log, on-behalf-of, token exchange, client credentials, idempotency key, compensating action, kill switch, token budget, runaway agent',
    summary='MCP servers per system, tiers and approvals, on-behalf-of identity, safe writes, budgets in code and a handover the customer can run.',
    keywords=['agents', 'MCP', 'approval', 'on-behalf-of', 'budgets'],
    recap='<p>Give the agent few doors, the user\u2019s own keys, a person at the risky doors, a hard budget and an owner who stays.</p>',
    added='2026-12-19')
