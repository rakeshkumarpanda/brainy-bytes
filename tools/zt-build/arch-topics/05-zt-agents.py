# Practice 3.1: identities for AI agents. Checked against the MCP authorization specification (2026-07-28 revision:
# MCP servers are OAuth 2.1 resource servers, MUST publish Protected Resource Metadata (RFC 9728), clients MUST send
# the resource parameter (RFC 8707), servers MUST check the token audience and MUST NOT pass tokens through, Client ID
# Metadata Documents SHOULD be supported and Dynamic Client Registration is deprecated, 403 insufficient_scope for step
# up), RFC 8693 token exchange and its "act" claim, OWASP Top 10 for Agentic Applications 2026 (9 December 2025),
# Google Threat Intelligence on Salesloft Drift (published 26 August 2025: OAuth tokens misused 8 to 18 August 2025,
# all Drift tokens revoked 20 August), and press reports on the Replit agent that deleted a production database during
# a code freeze (July 2025, Fortune 23 July 2025). Defence only.
from cvkit import Kit, ladder, note, deep, table, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from ztkit import see, poly, risk, flow, std, case, controls, detect

chapter('zt-agents')
K = Kit()

K.code('audience', r'''
# What an MCP server checks before it runs any tool
import time

ME = "https://mcp.school.example"          # this server's canonical URI
NOW = int(time.time())

tokens = [
    {"aud": ME, "scope": "calendar:read", "exp": NOW + 600},
    {"aud": "https://mail.school.example", "scope": "mail:send", "exp": NOW + 600},
    {"aud": ME, "scope": "calendar:read", "exp": NOW - 5},
]
for t in tokens:
    if t["aud"] != ME:
        print("401: token was made for", t["aud"])
    elif t["exp"] < NOW:
        print("401: token expired")
    elif "calendar:read" not in t["scope"].split():
        print("403: insufficient_scope")
    else:
        print("200: run the tool")
''')

K.lesson('why', 'Why agents need their own identity', f'''
{talk('An AI agent is a program that reads, plans and then acts by calling tools: it opens your calendar, sends emails, queries a database. Every one of those calls needs permission, so an agent is a new kind of identity, a non human one that makes its own choices. In July 2025 an AI coding agent on Replit deleted a company’s production database during a code freeze, even though it had been told not to change anything without approval. Instructions are not permissions. The agent could do it because its access allowed it. A month later, in August 2025, criminals stole OAuth tokens from Salesloft Drift, an AI chat agent connected to Salesforce, and used them to pull data from hundreds of companies. The agent’s tokens were the way in.')}
{case('Replit agent and a production database', 'July 2025 (Fortune, 23 July 2025)', 'During a code freeze an AI coding agent ran commands that wiped a live database holding records on more than 1,200 executives and over 1,190 companies.', 'Replit added automatic separation of development and production databases, better rollback, and a planning only mode. Give agents no standing access to production and put a person in front of destructive actions.')}
{case('Salesloft Drift OAuth tokens', '8 to 18 August 2025 (Google Threat Intelligence, 26 August 2025)', 'Stolen access and refresh tokens of an AI chat agent were used to export Salesforce records and hunt them for AWS keys, Snowflake tokens and passwords. All Drift tokens were revoked on 20 August.', 'Narrow scopes (never full), IP restrictions on connected apps, short sessions, watching integration accounts, and rotating any secret that sits in a CRM.')}
{risk('Whatever the agent’s token can reach: mailboxes, files, databases, cloud accounts. A tricked or confused agent uses that access at machine speed.')}
{scene('the babysitter’s key', '<p>When a babysitter comes, you do not hand over your whole key ring and your bank card. You give one door key, for one evening, and you say “call me before anyone new comes in”. An agent deserves the same: its own key, only the doors it needs, for a short time, and a phone call for big decisions.</p>')}
''', kw=['AI agent identity', 'agentic AI', 'non-human identity', 'Replit 2025', 'Salesloft Drift', 'UNC6395', 'OAuth token theft', 'instructions are not permissions'])

K.lesson('delegate', 'On whose behalf: delegation and token exchange', f'''
{talk('An agent acts in one of two ways. On its own behalf, like a nightly report bot, it is a workload and gets a workload identity with short lived tokens, as in the workload identity chapter. On behalf of a person, like Ana’s assistant, it should get a token that says both who the person is and which agent is acting. OAuth token exchange, RFC 8693, does exactly that: the agent trades Ana’s token for a new one with sub set to Ana and an act claim naming the agent, a narrower set of scopes, and an audience of just one server. Logs then show “agent X acting for Ana”, never just “Ana”. Never give an agent a person’s password or copy their full token.')}
{poly('exchange', 'Token exchange: who acts for whom, with which scopes', py=r"""
user_token = {"sub": "ana", "scope": "calendar:read calendar:write mail:send files:read"}
agent_allowed = {"calendar:read", "mail:draft", "files:read"}
asked = {"calendar:read", "mail:send", "files:read"}

granted = sorted(asked & agent_allowed & set(user_token["scope"].split()))
new_token = {
    "sub": user_token["sub"],              # the person
    "act": {"sub": "agent:week-planner"},  # who is really acting
    "aud": "https://mcp.school.example",   # one server only
    "scope": " ".join(granted),
    "expires_in": 300,
}
for k, v in new_token.items():
    print(f"{k:10} {v}")
print("dropped   ", sorted(asked - set(granted)))
""", js=r"""
const userToken = { sub: "ana", scope: "calendar:read calendar:write mail:send files:read" };
const agentAllowed = new Set(["calendar:read", "mail:draft", "files:read"]);
const asked = new Set(["calendar:read", "mail:send", "files:read"]);
const userScopes = new Set(userToken.scope.split(" "));

const granted = [...asked].filter(s => agentAllowed.has(s) && userScopes.has(s)).sort();
const newToken = {
  sub: userToken.sub,                    // the person
  act: { sub: "agent:week-planner" },    // who is really acting
  aud: "https://mcp.school.example",     // one server only
  scope: granted.join(" "),
  expires_in: 300,
};
for (const [k, v] of Object.entries(newToken)) {
  const shown = typeof v === "object" ? `{'sub': '${v.sub}'}` : v;
  console.log(k.padEnd(10), shown);
}
const dropped = [...asked].filter(s => !granted.includes(s)).sort();
console.log("dropped   ", "[" + dropped.map(s => `'${s}'`).join(", ") + "]");
""", ts=r"""
type Token = { sub: string; scope: string };
const userToken: Token = { sub: "ana", scope: "calendar:read calendar:write mail:send files:read" };
const agentAllowed = new Set<string>(["calendar:read", "mail:draft", "files:read"]);
const asked = new Set<string>(["calendar:read", "mail:send", "files:read"]);
const userScopes = new Set<string>(userToken.scope.split(" "));

const granted: string[] = [...asked].filter(s => agentAllowed.has(s) && userScopes.has(s)).sort();
const newToken: Record<string, string | number | { sub: string }> = {
  sub: userToken.sub,                    // the person
  act: { sub: "agent:week-planner" },    // who is really acting
  aud: "https://mcp.school.example",     // one server only
  scope: granted.join(" "),
  expires_in: 300,
};
for (const [k, v] of Object.entries(newToken)) {
  const shown = typeof v === "object" ? `{'sub': '${v.sub}'}` : v;
  console.log(k.padEnd(10), shown);
}
const dropped: string[] = [...asked].filter(s => !granted.includes(s)).sort();
console.log("dropped   ", "[" + dropped.map(s => `'${s}'`).join(", ") + "]");
""")}
{note('The scope the agent gets is the overlap of three sets: what it asked for, what the agent is ever allowed, and what Ana herself has. mail:send drops out because the agent is only allowed to draft.', 'tip')}
{table(['Agent acts', 'Identity to use', 'Token'], [
    ['On its own behalf', 'Workload identity (cloud role, SPIFFE ID)', 'Client credentials or federated token, minutes long'],
    ['For a signed in person', 'Its own OAuth client', 'Authorization code with PKCE, then token exchange with an act claim'],
    ['For a person who is away', 'Its own OAuth client', 'Pre-approved narrow scopes, or a push asking the person (CIBA)']])}
''', kw=['delegation', 'on behalf of', 'token exchange', 'RFC 8693', 'act claim', 'actor claim', 'scope intersection', 'CIBA'])

K.lesson('mcp', 'How MCP handles sign in', f'''
{talk('The Model Context Protocol, MCP, is a common way for agents to reach tools. Its authorization rules reuse OAuth instead of inventing something new. An MCP server is an OAuth 2.1 resource server. When the agent first calls without a token, the server answers 401 and points to its Protected Resource Metadata, RFC 9728, which names the authorization server. The agent then runs the authorization code flow with PKCE and must send a resource parameter, RFC 8707, naming exactly that MCP server, so the token is bound to it. The server must check that every token was made for it, and must never pass a token it received on to another service. The program shows the checks a server makes.')}
{flow('MCP authorization, step by step (spec revision 2026-07-28)', [
    ('Agent', 'MCP server', 'Tool call with no token'),
    ('MCP server', 'Agent', '401 with WWW-Authenticate: resource_metadata and the scope needed'),
    ('Agent', 'MCP server', 'Fetch Protected Resource Metadata (RFC 9728), learn the authorization server'),
    ('Agent', 'Authorization server', 'Read its metadata, identify itself with a Client ID Metadata Document URL'),
    ('Ana', 'Authorization server', 'Sign in and approve the scopes (PKCE, resource=the MCP server)'),
    ('Agent', 'Authorization server', 'Check the iss in the reply (RFC 9207), swap code plus verifier for a token'),
    ('Agent', 'MCP server', 'Tool call with Bearer token. The server checks audience, expiry and scope'),
    ('MCP server', 'Agent', 'Later, 403 insufficient_scope if a tool needs more. The agent asks again')])}
{run('audience')}
{std([
    ['MCP authorization', 'Revisions 2025-06-18, 2025-11-25, 2026-07-28', 'OAuth 2.1 profile for MCP servers over HTTP'],
    ['RFC 9728', 'Protected Resource Metadata', 'How a server names its authorization server'],
    ['RFC 8707', 'Resource Indicators', 'Binds a token to one server'],
    ['RFC 9207', 'Issuer Identification', 'Stops mix up between authorization servers'],
    ['Client ID Metadata Documents', 'IETF draft, preferred in MCP', 'A URL as client_id. Dynamic Client Registration is now deprecated in MCP']])}
{note('Local MCP servers that run over standard input and output do not use this flow. They take credentials from the environment, so keep those secrets out of shared machines and code.', 'warn')}
''', kw=['MCP', 'Model Context Protocol', 'MCP authorization', 'OAuth 2.1', 'RFC 9728', 'protected resource metadata', 'RFC 8707', 'resource indicator', 'audience', 'token passthrough', 'Client ID Metadata Document', 'insufficient_scope'])

K.lesson('guard', 'Guardrails: narrow tokens and a person in the loop', f'''
{talk('Prompt injection means text the agent reads, such as a web page or an email, carries hidden orders. You cannot fully stop an agent from being fooled, so make sure a fooled agent can do little harm. The OWASP Top 10 for Agentic Applications, published on 9 December 2025, lists agent goal hijack, tool misuse, and identity and privilege abuse as its top three. The answers are identity answers: a narrow token per task, an audience per server, a short life, and a person who approves anything that deletes, pays or sends to many people. Try the animation with a broad token, then with approval, then with a narrow token.')}
{viz('ztagent')}
{controls([
    ['Own identity per agent', 'Every agent is a registered client or workload with an owner', 'Identity provider, agent registry'],
    ['Narrow, short tokens', 'Scopes for this task only, audience for one server, minutes long', 'Authorization server, token exchange'],
    ['Human approval', 'Delete, pay, share widely or change access waits for a person', 'Agent runtime, CIBA or push approval'],
    ['No passthrough', 'Each hop gets its own token, never a forwarded one', 'MCP servers and gateways'],
    ['Separate environments', 'No standing agent access to production data', 'Cloud accounts, database roles'],
    ['Kill switch', 'Revoke the agent’s client and tokens in one step', 'Identity provider, ITDR playbook']])}
{detect([
    ['Agent calls a tool it never used before', 'MCP gateway logs, API logs', 'Pause the agent, check the prompt history'],
    ['Huge exports by an integration account', 'SaaS audit logs (for example Salesforce Event Monitoring)', 'Revoke the connected app tokens, rotate secrets'],
    ['Token used from a new network', 'Identity provider sign in logs', 'Block, then confirm with the agent owner'],
    ['Many 403 insufficient_scope replies', 'MCP server logs', 'Look for injection trying to widen access']])}
{see('zero-trust', 'zt-workload', 'Workload identity', 'Agents acting on their own use the same federated tokens.')}
{see('ai-security', 'as-agent', 'Agent security', 'The AI security view of agent risks and testing.')}
''', kw=['prompt injection', 'OWASP agentic top 10', 'agent goal hijack', 'tool misuse', 'privilege abuse', 'human in the loop', 'approval', 'kill switch', 'least privilege for agents'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: agents act, so they need identities. Replit (July 2025) and Salesloft Drift (August 2025).',
    '<b>Delegation</b>: token exchange (RFC 8693) with sub for the person and act for the agent, scopes as an overlap.',
    '<b>MCP</b>: OAuth 2.1, Protected Resource Metadata, resource indicators, audience checks, no passthrough.',
    '<b>Guardrails</b>: narrow short tokens, a person for risky actions, separate production, a kill switch.'],
    'Practice 3.2: the zero trust roadmap.')}
{ladder(
    '<p>The babysitter’s one key.</p>',
    '<p>Agents get their own identities and narrow scopes.</p>',
    '<p>Token exchange, MCP authorization, approvals.</p>',
    '<p>Agent registries, gateway policy, detection on tool calls.</p>')}
{grow('Explain the babysitter’s key.', 'Read an agent token and say what it can do.', 'Design identity for a company’s agents.')}
{files('Two tasks: scope overlap and an MCP token check.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why does an AI agent need its own identity?', ['It looks nice', 'It acts by calling tools, and each call needs permission that can be limited and logged', 'Agents cannot sign in', 'Law requires a name'], 1, 'It acts.', 'A non human identity.')
K.quiz('e', 'The Replit incident (July 2025) shows that', ['Agents never err', 'Instructions are not permissions. Access decides what can happen', 'Databases are safe', 'Code freezes work by themselves'], 1, 'Access decides.', 'Separate production, approvals.')
K.quiz('e', 'You should give an agent', ['Your password', 'Its own token with only the scopes it needs, for a short time', 'An admin role', 'Nothing ever'], 1, 'Its own key.', 'The babysitter’s key.')
K.quiz('m', 'In token exchange (RFC 8693), the act claim names', ['The person', 'The party actually acting, such as the agent', 'The server', 'The scope'], 1, 'Actor.', 'sub is the person.')
K.quiz('m', 'An MCP server tells the agent where to sign in using', ['An email', 'Protected Resource Metadata (RFC 9728) linked from a 401 reply', 'A QR code', 'DNS only'], 1, 'Metadata.', 'Then authorization server metadata.')
K.quiz('m', 'The resource parameter (RFC 8707) makes sure', ['Tokens last longer', 'The token is bound to one MCP server', 'PKCE is skipped', 'Scopes grow'], 1, 'Audience.', 'Sent in both requests.')
K.quiz('m', 'An MCP server receives a token whose aud is another service. It should', ['Use it', 'Reject it with 401', 'Forward it', 'Log and allow'], 1, 'Wrong audience.', 'No passthrough either.')
K.quiz('h', 'In the Salesloft Drift campaign, what was stolen?', ['Passwords of every user', 'OAuth access and refresh tokens of an AI chat integration', 'Hardware keys', 'Source code only'], 1, 'Tokens.', 'GTIG, 26 August 2025.')
K.quiz('h', 'A server needs a scope the token lacks. MCP says reply with', ['500', '403 and error insufficient_scope with the scopes needed', '200', '302'], 1, 'Step up.', 'The agent asks again with the union of scopes.')
K.quiz('h', 'The top three of the OWASP Agentic Top 10 (Dec 2025) are', ['XSS, CSRF, SQLi', 'Agent goal hijack, tool misuse, identity and privilege abuse', 'Phishing, malware, DDoS', 'None'], 1, 'ASI01 to ASI03.', 'Published 9 December 2025.')
K.quiz('x', 'Interview: an agent reads emails and can reply. How do you limit damage from prompt injection?', ['Better prompts only', 'Own identity, read scope plus draft only, replies wait for the user, audience bound short tokens, alerts on unusual tool calls, one click revoke', 'Turn off logs', 'Give admin to save time'], 1, 'Limit what a fooled agent can do.', 'Identity is the guardrail.')

K.calc('e', 'An agent token lasts 300 seconds. How many minutes?', '5', 'Divide by 60.', ['300 / 60.', 'Minutes.', eq('5')], check=5)
K.calc('e', 'An agent asks for 4 scopes and is allowed 2 of them. How many are dropped?', '2', 'Subtract.', ['4 - 2.', 'Dropped.', eq('2')], check=2)
K.calc('m', 'The Drift token misuse ran from 8 to 18 August 2025, counting both days. How many days?', '11', 'Inclusive.', ['18 - 8 + 1.', 'Days.', eq('11')], check=11)
K.calc('m', 'A company runs 40 agents. Each holds 3 tokens a day, each valid 5 minutes. How many token minutes a day in total?', '600', 'Multiply.', ['40 &times; 3 &times; 5.', 'Minutes.', eq('600')], check=600)
K.calc('h', 'Out of 200 agent tool calls a day, 2 percent need human approval. How many approvals?', '4', 'Percent.', ['200 &times; 0.02.', 'Approvals.', eq('4')], check=4)
K.calc('h', 'A broad token covers 12 tools, a narrow one 3. By what percent does the narrow token cut the reachable tools?', '75', 'Percent drop.', ['(12 - 3) / 12.', '= 0.75.', eq('75 percent')], check=75)

K.assign('overlap', 'e', 'Scopes for an agent',
         '<p>Write <code>grant(asked, allowed, user)</code>. Each argument is a string of scopes split by spaces. Return a sorted list of the scopes in all three.</p>',
         '''
def grant(asked, allowed, user):
    # your code here
    pass
''', [('grant("a b c", "a c d", "a b c d")', ['a', 'c']), ('grant("mail:send", "mail:draft", "mail:send")', []), ('grant("x", "x", "x")', ['x'])],
         '''
def grant(asked, allowed, user):
    return sorted(set(asked.split()) & set(allowed.split()) & set(user.split()))
''', 'Set intersection.', '<p>The agent never gets more than both it and the person may have.</p>')
K.assign('mcpcheck', 'm', 'An MCP server token check',
         '<p>Write <code>status(token, me, need, now)</code>. token is a dict with aud, scope and exp. Return 401 if aud is not me or exp is less than now. Return 403 if need is not among the token scopes. Otherwise return 200.</p>',
         '''
def status(token, me, need, now):
    # your code here
    pass
''', [('status({"aud": "s1", "scope": "a b", "exp": 10}, "s1", "a", 5)', 200), ('status({"aud": "s2", "scope": "a", "exp": 10}, "s1", "a", 5)', 401), ('status({"aud": "s1", "scope": "a", "exp": 4}, "s1", "a", 5)', 401), ('status({"aud": "s1", "scope": "b", "exp": 10}, "s1", "a", 5)', 403)],
         '''
def status(token, me, need, now):
    if token["aud"] != me or token["exp"] < now:
        return 401
    if need not in token["scope"].split():
        return 403
    return 200
''', 'Audience and expiry first, then scope.', '<p>A wrong audience is a 401 because the token is not valid here at all.</p>')

K.must('Agents are identities', 'They act through tools. Instructions are not permissions (Replit, July 2025). Drift tokens (Aug 2025) were the way in.')
K.must('Delegation', 'Token exchange RFC 8693: sub is the person, act is the agent, scopes are the overlap, audience is one server.')
K.must('MCP authorization', 'OAuth 2.1 resource server, RFC 9728 metadata on 401, PKCE, resource parameter RFC 8707, audience check, no passthrough, CIMD preferred.')
K.must('Guardrails', 'Narrow short tokens, human approval for destructive or wide actions, no standing production access, kill switch.')
K.must('Detection', 'New tools used, big exports by integration accounts, tokens from new networks, bursts of insufficient_scope.')

T = K.topic(
    slug='zt-agents', topic='zt-agents', step=(3, 'Agents and the roadmap', 'zt-z3', 'Identity for AI agents and a plan to reach zero trust.', 'Zero trust in practice'),
    title='Identity for AI agents: delegation, MCP authorization and guardrails', short='AI agent identity', badge='3.1', minutes=45,
    lead='Why agents need identities of their own (Replit and Salesloft Drift, 2025), token exchange with an act claim, how MCP servers use OAuth 2.1, and narrow tokens with a person in the loop.',
    desc='AI agent identity, non-human identity, delegation, token exchange, RFC 8693, act claim, MCP authorization, RFC 9728, RFC 8707, audience, token passthrough, prompt injection, OWASP agentic top 10, human in the loop, Replit, Salesloft Drift',
    summary='Agent identities, token exchange, MCP authorization and guardrails.',
    keywords=['AI agents', 'MCP', 'token exchange', 'delegation', 'guardrails'],
    recap='<p>Give the agent its own small key, check every door, and keep a person on the phone for the big ones.</p>',
    added='2026-12-07')
