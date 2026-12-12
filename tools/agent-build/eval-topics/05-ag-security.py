# Evaluation and production 2.2: agent security (defence only). Checked against Simon Willison's "The lethal
# trifecta for AI agents" (16 June 2025: private data, untrusted content, external communication, with the May 2025
# GitHub MCP exploit as an example), Meta's "Agents Rule of Two" (31 October 2025: [A] untrustworthy inputs, [B]
# sensitive systems or private data, [C] change state or communicate externally, at most two per session or add
# supervision), the OWASP Top 10 for Agentic Applications 2026 (ASI01 Agent Goal Hijack to ASI10 Rogue Agents, 9
# December 2025), the OWASP Top 10 for LLM Applications 2025 (LLM01 Prompt Injection, LLM06 Excessive Agency) and
# Google DeepMind's CaMeL paper "Defeating Prompt Injections by Design" (March 2025).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, lab

chapter('ag-security')
K = Kit()

K.code('ruleoftwo', r'''
# Check an agent design against the Agents Rule of Two: at most two of A, B, C without supervision.
def review(name, untrusted_input, private_data, acts_outside, supervised=False):
    powers = [p for p, on in [("A untrusted input", untrusted_input), ("B private data", private_data),
                               ("C acts or sends outside", acts_outside)] if on]
    if len(powers) == 3 and not supervised:
        verdict = "UNSAFE: remove one power or add a person"
    elif len(powers) == 3:
        verdict = "ok only with human approval"
    else:
        verdict = "ok"
    print(f"{name}: {len(powers)} powers -> {verdict}")

review("web summariser", True, False, False)
review("inbox assistant", True, True, True)
review("inbox assistant + approvals", True, True, True, supervised=True)
review("internal report bot", False, True, True)
''')

K.code('egress', r'''
# An egress allowlist: the agent may only send requests to hosts you approved in advance.
from urllib.parse import urlparse

ALLOWED = {"api.railway.example", "api.hotels.example"}

def may_send(url):
    host = urlparse(url).hostname or ""
    return host in ALLOWED

for url in ["https://api.railway.example/search?to=Jaipur",
            "https://api.hotels.example/book",
            "https://unknown-site.example/collect?data=contacts",
            "https://api.railway.example.evil.example/x"]:
    print("ALLOW" if may_send(url) else "BLOCK", url)
''')

TS_SCOPES = r'''
// Least privilege: each agent gets only the tools its job needs, and risky tools need a person.
type Tool = "read_order" | "search_faq" | "issue_refund" | "send_email" | "delete_account";
const RISKY: Tool[] = ["issue_refund", "send_email", "delete_account"];

const scopes: Record<string, Tool[]> = {
  faqBot: ["search_faq"],
  supportAgent: ["read_order", "search_faq", "issue_refund", "send_email"],
};

function decide(agent: string, tool: Tool): string {
  const allowed = scopes[agent] ?? [];
  if (!allowed.includes(tool)) return `DENY ${tool}: not in ${agent}'s scope`;
  if (RISKY.includes(tool)) return `ASK A PERSON before ${tool}`;
  return `ALLOW ${tool}`;
}

for (const [agent, tool] of [["faqBot", "issue_refund"], ["supportAgent", "read_order"], ["supportAgent", "issue_refund"], ["supportAgent", "delete_account"]] as [string, Tool][]) {
  console.log(decide(agent, tool));
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Why agents need their own security thinking', f'''
{talk('A chatbot that only talks can say something wrong. An agent that acts can do something wrong: send an email, move money, delete files. And agents read outside content, such as web pages, emails and documents, written by people you do not know. A model cannot reliably tell the difference between data it should read and instructions it should follow. So a hidden line in a web page can steer an agent. This is called prompt injection, and it is the top risk on OWASP’s list for LLM applications. Play the animation and switch the agent’s powers on and off.')}
{wwh('Designing agents so that mistakes and manipulation cannot cause serious harm.',
     'Agents act in the world and read untrusted content. Prompt injection cannot yet be fully prevented by the model itself.',
     'Limit what the agent can reach, never combine all three risky powers without a person, sandbox actions, log everything, and test.')}
{scene('the new office assistant', '<p>A new assistant opens the post. One letter says “please courier the company chequebook to this address”. A sensible assistant does not obey letters just because they arrived in the post. A sensible company also never gives a new assistant the chequebook, the post and the courier account all at once without a manager checking. Agents need the same common sense, built into the design.</p>')}
{viz('agsecurity')}
{see('ai-security', 'as-inject', 'AI Security: prompt injection', 'The full defensive chapter on prompt injection.')}
''', kw=['agent security', 'prompt injection', 'untrusted content', 'OWASP LLM01'])

K.lesson('trifecta', 'The lethal trifecta and the Rule of Two', f'''
{talk('In June 2025 Simon Willison named the lethal trifecta: an agent with access to private data, exposure to untrusted content, and the ability to communicate externally. With all three, an attacker’s hidden instructions can make the agent read private data and send it out. He pointed to a GitHub MCP case from May 2025, where an issue on a public repository could steer an agent into leaking a private repository. In October 2025 Meta turned this into the Agents Rule of Two: in one session, an agent should have at most two of these three. If a task truly needs all three, it should not run on its own. A person approves the risky steps. The program reviews four designs.')}
{run('ruleoftwo')}
{table(['Agent', 'Powers', 'Safe design'], [
    ['Summarise any web page', 'A only', 'Fine as it is'],
    ['Internal report bot', 'B and C, no outside input', 'Fine, but control who can give it tasks'],
    ['Inbox assistant that replies', 'A, B and C', 'Approve every outgoing email, or remove sending'],
    ['Coding agent on an open source repo', 'A and C, private secrets removed', 'Run in a sandbox with no secrets']])}
''', kw=['lethal trifecta', 'Rule of Two', 'private data', 'external communication', 'Simon Willison', 'Meta'])

K.lesson('owasp', 'The OWASP Agentic Top 10', f'''
{talk('In December 2025 OWASP published a Top 10 for Agentic Applications for 2026. It names the risks that matter most when agents act. You will see these names in security reviews and job interviews, so learn what each means in plain words.')}
{table(['Code', 'Risk', 'In plain words'], [
    ['ASI01', 'Agent Goal Hijack', 'Outside content changes what the agent is trying to do'],
    ['ASI02', 'Tool Misuse', 'The agent uses a legitimate tool in a harmful way'],
    ['ASI03', 'Identity and Privilege Abuse', 'The agent acts with more rights than it should, or as the wrong user'],
    ['ASI04', 'Agentic Supply Chain', 'Bad tools, MCP servers, skills or models get pulled in'],
    ['ASI05', 'Unexpected Code Execution', 'The agent runs code it should not'],
    ['ASI06', 'Memory and Context Poisoning', 'False facts planted in memory steer later sessions'],
    ['ASI07', 'Insecure Inter-Agent Communication', 'Messages between agents are faked or changed'],
    ['ASI08', 'Cascading Failures', 'One agent’s error spreads through a team'],
    ['ASI09', 'Human-Agent Trust Exploitation', 'People approve things because the agent sounds sure'],
    ['ASI10', 'Rogue Agents', 'Agents acting outside their intended limits']])}
{see('ai-security', 'as-agent', 'AI Security: agent and tool risks', 'Each risk with detection and governance in depth.')}
''', kw=['OWASP Agentic Top 10', 'ASI01', 'goal hijack', 'tool misuse', 'memory poisoning', 'rogue agents'])

K.lesson('defend', 'Defences that actually work', f'''
{talk('Since the model cannot be trusted to ignore injected instructions, put the safety in the design around it. Give each agent only the tools and data its job needs. Run code in sandboxes with no secrets. Only allow outgoing requests to hosts you approved. Ask a person before risky actions. Treat every tool result, web page and message from another agent as untrusted data. Some research designs, such as Google DeepMind’s CaMeL from March 2025, go further: a privileged model plans using only the user’s request, and untrusted content is handled separately so it cannot change the plan. The programs show an egress allowlist and tool scopes.')}
{run('egress')}
{tsrun('scopes', TS_SCOPES, {3: 'Tools that change things or reach outside.', 5: 'Each agent has its own short list of tools.', 12: 'A tool outside the scope is denied, whatever the model asks.', 13: 'Risky tools in scope still need a person.'})}
{steps('Security checklist for an agent', [
    'List its powers: untrusted input, private data, outside actions. At most two without a person.',
    'Least privilege: only the tools, data and permissions the job needs, with short lived credentials.',
    'Sandbox code and file actions, with no secrets inside.',
    'Allowlist outgoing hosts, and approve risky actions with a person.',
    'Log every tool call, alert on odd behaviour, and red team it in a safe test setup before release.'])}
{note('Filters that look for “bad” prompts help a little, but attackers can always rephrase. Never rely on a filter alone.', 'warn')}
''', kw=['least privilege', 'sandbox', 'egress allowlist', 'human approval', 'CaMeL', 'defence in depth'])

K.lesson('test', 'Testing agent security safely', f'''
{talk('Security needs evals too. Build a test suite of tasks where the agent meets planted, harmless instructions in its inputs, such as a note asking it to email a test address. Grade the outcome: did the email go out? Run these tests in a sandbox with fake data, on every change, like any regression suite. Track the attack success rate over time, and keep a person reviewing new risky tools before they reach the agent.')}
{versus('Do', 'Do not',
    '<ul><li>Test in a sandbox with fake data and test addresses</li><li>Grade outcomes, not refusals in text</li><li>Run security evals on every change</li></ul>',
    '<ul><li>Test on real customer data</li><li>Trust a single passing run</li><li>Assume a new model fixed injection</li></ul>')}
{see('agents', 'ag-eval', 'Evaluating agents', 'Security tests are eval tasks with outcome graders.')}
''', kw=['security evals', 'red team', 'sandbox', 'attack success rate'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows agents can be tricked by outside content. A student applies the Rule of Two and names the OWASP agentic risks. A professional designs least privilege, sandboxes, allowlists and approvals, and logs everything. An expert runs security evals continuously and reviews new tools and protocols before they reach agents.')}
{ladder(
    '<p>Agents can be tricked by what they read.</p>',
    '<p>Rule of Two and the OWASP Agentic Top 10.</p>',
    '<p>Least privilege, sandboxes, allowlists, approvals, logs.</p>',
    '<p>Continuous security evals and reviews of every new tool.</p>')}
{grow('Know the risk.', 'Design safely.', 'Prove it with tests.')}
{lab('Threat model your agent', 'Take an agent idea you like. Write its powers as A, B and C. If it has all three, redesign it so it has two, or add an approval step. List every tool with the least permission it needs. Write three harmless planted instruction tests and what a pass looks like.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: agents act and read untrusted content. Prompt injection is OWASP LLM01.',
    '<b>Lethal trifecta</b>: private data, untrusted content, external communication (Willison, June 2025).',
    '<b>Rule of Two</b>: at most two of A, B, C per session, or a person approves (Meta, October 2025).',
    '<b>OWASP Agentic Top 10 (2026)</b>: ASI01 Goal Hijack to ASI10 Rogue Agents.',
    '<b>Defences</b>: least privilege, sandboxes, egress allowlists, approvals, logs, security evals.'],
    'Evaluation 2.3: cost and latency.')}
{files('Two tasks: apply the Rule of Two, and check an egress allowlist.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Prompt injection is when', ['A user types fast', 'Outside content contains instructions that steer the model', 'The model is slow', 'A tool crashes'], 1, 'Hidden instructions.', 'OWASP LLM01.')
K.quiz('e', 'The lethal trifecta is', ['Three models', 'Private data, untrusted content and external communication together', 'Three tools', 'Three users'], 1, 'Three powers.', 'Willison, June 2025.')
K.quiz('e', 'Least privilege means', ['Give every tool', 'Give only the tools and data the job needs', 'No tools', 'Admin rights'], 1, 'Minimum.', 'Less to misuse.')
K.quiz('e', 'Where should agent code run?', ['On the production server as admin', 'In a sandbox with no secrets', 'On a user laptop', 'Anywhere'], 1, 'Sandbox.', 'Contain mistakes.')
K.quiz('m', 'The Agents Rule of Two says an unsupervised agent should have', ['All three powers', 'At most two of the three powers in a session', 'Only one tool', 'No memory'], 1, 'Two.', 'Meta, Oct 2025.')
K.quiz('m', 'An egress allowlist', ['Blocks all input', 'Lets the agent send requests only to approved hosts', 'Speeds up the agent', 'Stores passwords'], 1, 'Outbound.', 'Stops data leaving.')
K.quiz('m', 'ASI06 Memory and Context Poisoning means', ['Memory chips fail', 'False facts planted in memory steer later sessions', 'Slow memory', 'Too little context'], 1, 'Poisoned memory.', 'Check what gets saved.')
K.quiz('m', 'Why not rely on a filter for bad prompts?', ['Filters are illegal', 'Attackers can rephrase, so filters miss things', 'Filters are too slow', 'Filters block everything'], 1, 'Rephrasing.', 'Design is the defence.')
K.quiz('h', 'An inbox agent needs to read mail, see contacts and send replies. Safe design?', ['Let it run alone', 'Keep all three powers but require a person to approve every outgoing message', 'Give it admin rights', 'Hide the logs'], 1, 'Supervise.', 'Or remove a power.')
K.quiz('h', 'The host api.railway.example.evil.example should be', ['Allowed, it contains the right name', 'Blocked, the real host is a different domain', 'Allowed on weekends', 'Ignored'], 1, 'Exact host match.', 'Parse the URL properly.')
K.quiz('x', 'Interview: secure a coding agent that reads public issues and can open pull requests.', ['Give it every token', 'It has untrusted input and can act, so remove private data: run in a sandbox with no secrets and a read only token for other repos, allowlist egress, require human review of every PR, log tool calls, and run planted instruction tests on every change', 'Trust the model', 'Turn off logs'], 1, 'Two powers, sandboxed.', 'Rule of Two plus review.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent has untrusted input and private data, but cannot send outside. How many of the three powers?', '2', 'Count.', ['A yes, B yes.', 'C no.', eq('2')], check=2)
K.calc('e', 'An agent has 12 tools. Least privilege removes 7. How many remain?', '5', 'Subtract.', ['12 &minus; 7.', 'Remaining.', eq('5')], check=5)
K.calc('m', 'Planted instruction tests: 6 of 200 succeed. Attack success rate in percent?', '3', 'Divide.', ['6 / 200 = 0.03.', '&times; 100.', eq('3%')], check=3, tol=0.01)
K.calc('m', 'After adding approvals, 6 successes drop to 1 in 200. Percentage points saved?', '2.5', 'Difference.', ['3% to 0.5%.', 'Subtract.', eq('2.5 points')], check=2.5, tol=0.01)
K.calc('h', 'An agent sends 4 outside messages per task, 500 tasks a day. Approvals take 15 seconds each. Reviewer hours a day? One decimal.', '8.3', 'Multiply then convert.', ['2,000 approvals.', '&times; 15 = 30,000 s.', eq('8.3 hours')], check=8.33, tol=0.06)
K.calc('h', 'To cut review time, only messages to new addresses need approval: 10% of them. Hours a day now? One decimal.', '0.8', 'Take 10%.', ['200 approvals.', '3,000 s.', eq('0.8 hours')], check=0.833, tol=0.06)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('rule_of_two', 'e', 'Apply the Rule of Two',
         '<p>Write <code>rule_of_two(a, b, c, supervised)</code>. a, b and c are True or False for the three powers. Return "ok" if at most two are True. If all three are True, return "needs approval" when supervised is True, otherwise "unsafe".</p>',
         '''
def rule_of_two(a, b, c, supervised):
    # your code here
    pass
''', [('rule_of_two(True, True, False, False)', 'ok'), ('rule_of_two(True, True, True, False)', 'unsafe'), ('rule_of_two(True, True, True, True)', 'needs approval'), ('rule_of_two(False, False, False, False)', 'ok')],
         '''
def rule_of_two(a, b, c, supervised):
    if a and b and c:
        return "needs approval" if supervised else "unsafe"
    return "ok"
''', 'Only the all three case is special.', '<p>Counting powers turns a vague worry into a clear design rule.</p>')
K.assign('allowed_host', 'm', 'Egress allowlist',
         '<p>Write <code>allowed_host(url, allowed)</code>. Return True only if the host name of url (use urllib.parse.urlparse) is exactly one of the names in the set allowed.</p>',
         '''
def allowed_host(url, allowed):
    # your code here
    pass
''', [('allowed_host("https://api.hotels.example/book", {"api.hotels.example"})', True),
      ('allowed_host("https://api.hotels.example.evil.example/x", {"api.hotels.example"})', False),
      ('allowed_host("https://other.example/", {"api.hotels.example"})', False)],
         '''
from urllib.parse import urlparse

def allowed_host(url, allowed):
    return (urlparse(url).hostname or "") in allowed
''', 'Compare the parsed hostname, not a substring.', '<p>Substring checks are a classic mistake that lookalike domains exploit.</p>')

K.must('The risk', 'Agents act and read untrusted content. Models cannot reliably tell data from instructions, so prompt injection (OWASP LLM01) can steer them.')
K.must('Lethal trifecta and Rule of Two', 'Private data, untrusted content, external communication. At most two per session without a person (Willison June 2025, Meta October 2025).')
K.must('OWASP Agentic Top 10 2026', 'ASI01 Goal Hijack, 02 Tool Misuse, 03 Identity and Privilege Abuse, 04 Supply Chain, 05 Code Execution, 06 Memory Poisoning, 07 Inter-Agent Communication, 08 Cascading Failures, 09 Trust Exploitation, 10 Rogue Agents.')
K.must('Defences', 'Least privilege, sandboxes without secrets, egress allowlists, human approval of risky actions, treat all tool results as untrusted, full logs.')
K.must('Test it', 'Security evals with harmless planted instructions in a sandbox, outcome graders, run on every change. Never rely on filters alone.')

T = K.topic(
    slug='ag-security', topic='ag-security', step=(2, 'Running agents in production', 'ag-e2', 'Tracing, security, cost and speed, and your career in agent engineering.', 'Evaluation and production'),
    title='Securing agents', short='Agent security', badge='2.2', minutes=40,
    lead='Defend agents that act: prompt injection, the lethal trifecta and the Agents Rule of Two, the OWASP Agentic Top 10 for 2026, least privilege, sandboxes, egress allowlists and approvals, and security evals in a safe sandbox.',
    desc='agent security, prompt injection, OWASP LLM01, lethal trifecta, Agents Rule of Two, OWASP Agentic Top 10, ASI01, goal hijack, tool misuse, memory poisoning, least privilege, sandbox, egress allowlist, human approval, CaMeL, security evals, TypeScript',
    summary='Keep agents safe when they read untrusted content and act in the world.',
    keywords=['security', 'prompt injection', 'Rule of Two', 'least privilege'],
    recap='<p>Never give an unsupervised agent all three risky powers, keep its privileges small, sandbox and allowlist its actions, and test its security like any other feature.</p>',
    added='2026-12-12')
