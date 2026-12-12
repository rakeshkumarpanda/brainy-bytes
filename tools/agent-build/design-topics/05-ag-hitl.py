# Agent design 2.2: humans in the loop. Checked against OWASP Top 10 for LLM Applications 2025 (LLM06 Excessive
# Agency: limit functionality, permissions and autonomy, require human approval for high impact actions), the OWASP Top
# 10 for Agentic Applications 2026 (ASI09 Human-Agent Trust Exploitation), Article 14 of the EU AI Act (human oversight
# for high risk systems), and LangGraph's interrupt and Command(resume=...) API with a checkpointer. The LangGraph
# listing was run with langgraph 1.2.25 while writing.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, setup, lab

chapter('ag-hitl')
K = Kit()

K.code('policy', r'''
# An approval policy: score each action's risk, then run it, ask a person, or refuse.
RISK = {"read_order": 0, "draft_reply": 1, "send_email": 2, "issue_refund": 3, "delete_account": 4}

def decide(action, amount=0, auto_limit=500):
    r = RISK.get(action, 4)                 # unknown actions count as the riskiest
    if r >= 4:
        return "refuse: needs an admin, not an agent"
    if action == "issue_refund" and amount <= auto_limit:
        return "run (small refund, under the limit)"
    if r >= 2:
        return "ask a person"
    return "run"

for action, amount in [("read_order", 0), ("draft_reply", 0), ("send_email", 0), ("issue_refund", 300), ("issue_refund", 2400), ("delete_account", 0), ("format_disk", 0)]:
    print(action.ljust(15), str(amount).rjust(5), "->", decide(action, amount))
''')

K.code('pause', r'''
# Pause and resume: save the agent's state when it needs approval, and continue later from exactly there.
import json

def agent_step(state, decision=None):
    if state["next"] == "issue_refund" and decision is None:
        state["waiting"] = {"action": "issue_refund", "amount": state["amount"]}
        return state, "paused for approval"
    if decision is not None:
        state.pop("waiting", None)
        if decision["action"] == "reject":
            state["next"] = "send_apology"
            return state, "rejected: " + decision["reason"]
        state["amount"] = decision.get("amount", state["amount"])
        state["next"] = "send_email"
        return state, "refunded " + str(state["amount"]) + " rupees"
    return state, "nothing to do"

state = {"ticket": 4521, "amount": 2400, "next": "issue_refund"}
state, msg = agent_step(state)
print(msg)
saved = json.dumps(state)                    # the checkpoint: could sit in a database for hours
print("checkpoint:", saved)

later = json.loads(saved)                    # a reviewer answers, maybe on another machine
later, msg = agent_step(later, {"action": "approve", "amount": 1200})
print(msg, "| next:", later["next"])
''')

LG = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

class State(TypedDict):
    order: str
    amount: int
    result: str

def refund(state: State):
    decision = interrupt({"question": "Approve this refund?", "order": state["order"], "amount": state["amount"]})
    if decision["action"] == "reject":
        return {"result": "refund declined: " + decision["reason"]}
    amount = decision.get("amount", state["amount"])
    return {"result": f"refunded {amount} rupees on order {state['order']}"}

builder = StateGraph(State)
builder.add_node("refund", refund)
builder.add_edge(START, "refund")
builder.add_edge("refund", END)
graph = builder.compile(checkpointer=InMemorySaver())

config = {"configurable": {"thread_id": "ticket-4521"}}
first = graph.invoke({"order": "4521", "amount": 2400, "result": ""}, config)
print(first["__interrupt__"][0].value)
final = graph.invoke(Command(resume={"action": "approve", "amount": 1200}), config)
print(final["result"])'''

TS_REQ = r'''
// An approval request a person can act on: what, why, the exact arguments, and what happens if nobody answers.
type Approval = { action: string; reason: string; args: Record<string, string | number>; expiresMin: number };
type Answer = { kind: "approve" } | { kind: "edit"; args: Record<string, string | number> } | { kind: "reject"; why: string } | { kind: "timeout" };

function render(a: Approval): string {
  const lines = Object.entries(a.args).map(([k, v]) => `  ${k}: ${v}`);
  return `${a.action}\nWhy: ${a.reason}\n${lines.join("\n")}\nNo answer in ${a.expiresMin} min means NO.`;
}

function apply(a: Approval, ans: Answer): string {
  switch (ans.kind) {
    case "approve": return `run ${a.action} as shown`;
    case "edit": return `run ${a.action} with ${JSON.stringify({ ...a.args, ...ans.args })}`;
    case "reject": return `skip ${a.action}, tell the agent: ${ans.why}`;
    case "timeout": return `skip ${a.action}: no answer, safe default is no`;
  }
}

const req: Approval = { action: "issue_refund", reason: "Item arrived broken, photo attached", args: { order: 4521, amount: 2400 }, expiresMin: 60 };
console.log(render(req));
console.log(apply(req, { kind: "edit", args: { amount: 1200 } }));
console.log(apply(req, { kind: "timeout" }));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'When the agent should ask', f'''
{talk('An agent that can send emails, move money or delete data can also make expensive mistakes, or be tricked into them. Human in the loop means the agent stops at chosen points and waits for a person to approve, edit or reject the next action. The trick is choosing those points well. Ask about everything and people get tired and click yes without reading. Ask about nothing and one bad step can reach a customer. Play the animation with different policies and answers, and watch where the agent pauses.')}
{wwh('A design where a person approves, edits or rejects chosen agent actions before they take effect.',
     'Some actions are costly or cannot be undone, and agents can be wrong or manipulated. Laws such as the EU AI Act require human oversight for high risk systems.',
     'Score each action’s risk, pause only for risky ones, save the state while waiting, and resume with the person’s answer.')}
{scene('the bank’s maker and checker', '<p>In a bank, one clerk prepares a large transfer and a second officer checks and approves it before the money moves. Small, routine work goes through without the second check. An agent with approvals copies this old and proven idea: the agent is the maker, a person is the checker for the big actions.</p>')}
{viz('aghitl')}
''', kw=['human in the loop', 'approval', 'oversight', 'maker checker', 'risk'])

K.lesson('policy', 'Choosing what needs approval', f'''
{talk('Start by listing every action the agent can take and giving each a risk level. Reading is usually safe. Anything a customer sees, anything that moves money, and anything that cannot be undone deserve a pause. Unknown actions should count as the riskiest. Limits help: small refunds can run on their own, big ones wait for a person, and some actions, such as deleting an account, should not be given to the agent at all. OWASP calls the opposite mistake excessive agency: giving an agent more functions, permissions or freedom than the job needs.')}
{run('policy')}
{table(['Risk', 'Examples', 'Default'], [
    ['Read only', 'Search, read an order, check a policy', 'Run'],
    ['Internal draft', 'Draft a reply, propose a plan', 'Run, show the result'],
    ['Visible to others', 'Send an email, post a comment', 'Ask, or allowlist trusted cases'],
    ['Moves money or data', 'Refund, payment, export data', 'Ask above a limit'],
    ['Cannot be undone', 'Delete, close an account, deploy to production', 'Ask, or do not give the agent this tool']])}
''', kw=['risk levels', 'approval policy', 'limits', 'excessive agency', 'OWASP LLM06'])

K.lesson('pause', 'Pausing and resuming safely', f'''
{talk('A person may answer in two minutes or the next morning. The agent cannot keep a program waiting all night, so it saves its full state as a checkpoint, stops, and resumes from that checkpoint when the answer arrives, maybe on a different machine. The first program does this by hand with JSON. LangGraph, a popular agent framework, builds it in: a node calls interrupt, the graph saves its state with a checkpointer, and you continue later by sending Command with resume and the person’s answer.')}
{run('pause')}
{setup('LangGraph', [
    ['Install', '<code>pip install langgraph</code> (Python 3.10 or newer).'],
    ['Save the code', 'as <code>hitl.py</code> and run <code>python hitl.py</code>. No API key is needed for this example.'],
    ['In production', 'swap InMemorySaver for a database checkpointer, such as the Postgres one, so pauses survive restarts.']])}
{local('hitl.py', LG, {12: 'interrupt pauses here and sends this payload to whoever must decide.', 15: 'The answer can edit the amount before anything runs.', 22: 'A checkpointer saves state at every step, which is what makes pausing possible.', 24: 'Each conversation or ticket gets its own thread id.', 26: 'The first call stops at the interrupt and returns its payload.', 27: 'Later, resume the same thread with the person’s decision.'}, how='Run it on your computer after installing LangGraph. It was run with langgraph 1.2.25 when this page was written.')}
''', kw=['checkpoint', 'pause and resume', 'LangGraph', 'interrupt', 'Command resume', 'checkpointer', 'thread id'])

K.lesson('ux', 'Approvals people can actually judge', f'''
{talk('An approval is only as good as the person’s understanding. Show what the agent wants to do, why, and the exact arguments, not just “approve action?”. Let the person edit the arguments, not only say yes or no. Decide in advance what happens if nobody answers, and make the safe default no. And watch for approval fatigue: if people approve 99 percent of requests in two seconds, the policy is too strict and the checks are no longer real. OWASP’s agentic list warns about agents that win human trust and then exploit it, which is another reason to show the evidence, not just a summary.')}
{tsrun('approval_request', TS_REQ, {2: 'Everything a reviewer needs: action, reason, exact arguments, expiry.', 3: 'Four possible answers, including silence.', 7: 'The request says plainly that silence means no.', 13: 'An edit changes only the fields the reviewer touched.', 15: 'Timeout: the action is skipped, not run.'})}
{table(['Good approval request', 'Poor approval request'], [
    ['Refund 2,400 rupees on order 4521. Why: broken item, photo attached.', 'Approve tool call?'],
    ['Editable amount and message', 'Yes or no only'],
    ['Expires in 60 minutes, then no', 'Waits forever, or defaults to yes'],
    ['Shows the evidence the agent used', 'Shows only the agent’s summary']])}
''', kw=['approval UX', 'edit before approve', 'safe default', 'approval fatigue', 'trust exploitation', 'ASI09'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows risky actions should wait for a person. A student builds a risk table and a pause that saves state. A professional designs clear, editable approvals with safe timeouts and limits, and logs every decision. An expert tunes the policy with data, watching approval rates and incidents, and removes dangerous tools from the agent entirely.')}
{ladder(
    '<p>Risky actions wait for a person.</p>',
    '<p>A risk table, and pause and resume with saved state.</p>',
    '<p>Clear editable approvals, safe timeouts, limits, full logs.</p>',
    '<p>Policy tuned with data, approval fatigue watched, dangerous tools removed.</p>')}
{grow('Know when to ask.', 'Pause and resume.', 'Design approvals people trust.')}
{lab('Write an approval policy', 'Pick an agent you would like at home or school, such as one that manages a class WhatsApp group or orders groceries. List eight actions it could take. Give each a risk level from the table, decide run, ask or never, and add one money or count limit. Then write one approval request in the good style for the riskiest action.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Human in the loop</b>: the agent pauses at chosen points so a person can approve, edit or reject.',
    '<b>Policy</b>: score every action. Read runs, visible or money actions ask above a limit, irreversible ones ask or are not given.',
    '<b>Pause and resume</b>: save a checkpoint, wait as long as needed, resume from it. LangGraph: interrupt, checkpointer, Command(resume=...).',
    '<b>Good approvals</b>: what, why, exact arguments, editable, safe default no on timeout.',
    '<b>Watch</b>: approval fatigue, excessive agency (OWASP LLM06), trust exploitation (ASI09).'],
    'Agent design 2.3: agents that survive crashes.')}
{files('Two tasks: decide run, ask or refuse, and apply a reviewer’s answer.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Human in the loop means', ['A person types every answer', 'The agent pauses so a person can approve, edit or reject chosen actions', 'No automation', 'A person watches the screen'], 1, 'Chosen points.', 'Approve, edit or reject.')
K.quiz('e', 'Which action most needs approval?', ['Read an order', 'Refund 2,400 rupees', 'Search the FAQ', 'Draft a reply'], 1, 'Money.', 'It moves value.')
K.quiz('e', 'If nobody answers an approval request, the safe default is', ['Yes', 'No', 'Random', 'Retry forever'], 1, 'Safe.', 'Skip the action.')
K.quiz('e', 'An unknown action should be treated as', ['Safe', 'The riskiest', 'Read only', 'Free'], 1, 'Unknown.', 'Deny or ask.')
K.quiz('m', 'Why save a checkpoint when pausing?', ['To look busy', 'So the agent can resume hours later, even on another machine', 'To use more memory', 'It is not needed'], 1, 'Resume.', 'Nothing waits in RAM all night.')
K.quiz('m', 'In LangGraph, which call pauses a node for a person?', ['pause()', 'interrupt()', 'stop()', 'wait()'], 1, 'Interrupt.', 'Resume with Command(resume=...).')
K.quiz('m', 'People approve 99% of requests in two seconds. This suggests', ['Perfect safety', 'Approval fatigue: the checks have become rubber stamps', 'A fast network', 'Nothing'], 1, 'Fatigue.', 'Ask less, show more.')
K.quiz('m', 'OWASP LLM06 excessive agency means', ['Too few tools', 'More functions, permissions or autonomy than the job needs', 'Slow agents', 'Short prompts'], 1, 'Too much power.', 'Trim tools and permissions.')
K.quiz('h', 'What should an approval show?', ['Only Approve?', 'The action, the reason, the exact arguments and the evidence', 'The model name', 'Nothing'], 1, 'Judge with facts.', 'And allow edits.')
K.quiz('h', 'An agent should never be given a delete account tool because', ['It is slow', 'Some actions are too dangerous to automate at all', 'Tools must be read only', 'Deleting is illegal'], 1, 'Remove the tool.', 'The best gate is not having the power.')
K.quiz('x', 'Interview: a finance agent pays supplier invoices. Design the human in the loop.', ['Pay everything automatically', 'Auto pay only known suppliers under a limit, ask above it with invoice, purchase order and bank details shown, block bank detail changes without a second person, safe timeout no, log every decision, review approval rates monthly', 'Ask about every invoice forever', 'Let suppliers approve themselves'], 1, 'Limits and evidence.', 'Bank detail changes are a classic fraud path.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent takes 40 actions. 6 need approval. How many run without asking?', '34', 'Subtract.', ['40 total.', '6 asked.', eq('34')], check=34)
K.calc('e', 'Each approval takes a reviewer 30 seconds. Minutes for 6 approvals?', '3', 'Multiply.', ['6 &times; 30 = 180 s.', '/ 60.', eq('3 minutes')], check=3)
K.calc('m', '1,000 refunds a day. 85% are under the 500 rupee auto limit. How many need a person?', '150', 'The rest.', ['15% of 1,000.', 'Above the limit.', eq('150')], check=150)
K.calc('m', 'At 30 seconds each, how many reviewer hours a day for those 150? One decimal.', '1.3', 'Convert.', ['150 &times; 30 = 4,500 s.', '/ 3,600.', eq('1.25 &asymp; 1.3 hours')], check=1.25, tol=0.06)
K.calc('h', 'Without approvals, 0.4% of 1,000 daily refunds are wrong, averaging 1,800 rupees. Daily loss in rupees?', '7200', 'Multiply.', ['4 wrong refunds.', '&times; 1,800.', eq('7,200 rupees')], check=7200)
K.calc('h', 'Approvals catch 90% of wrong refunds above the limit, and 70% of wrong ones are above it. Fraction of wrong refunds still paid? 2 decimals.', '0.37', 'One minus caught.', ['Caught: 0.7 &times; 0.9 = 0.63.', '1 &minus; 0.63.', eq('0.37')], check=0.37, tol=0.005)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('decide', 'e', 'Run, ask or refuse',
         '<p>Write <code>decide(risk, amount, limit)</code>. risk is 0 to 4. Return "refuse" if risk is 4 or more, "run" if risk is 0 or 1, and for risk 2 or 3 return "run" if amount is at most limit, otherwise "ask".</p>',
         '''
def decide(risk, amount, limit):
    # your code here
    pass
''', [('decide(0, 0, 500)', 'run'), ('decide(3, 300, 500)', 'run'), ('decide(3, 2400, 500)', 'ask'), ('decide(4, 0, 500)', 'refuse'), ('decide(2, 500, 500)', 'run')],
         '''
def decide(risk, amount, limit):
    if risk >= 4:
        return "refuse"
    if risk <= 1:
        return "run"
    return "run" if amount <= limit else "ask"
''', 'Check the highest risk first.', '<p>Limits let small, common cases flow and keep people for the big ones.</p>')
K.assign('answer', 'm', 'Apply a reviewer’s answer',
         '<p>Write <code>apply(args, answer)</code>. args is a dict of the action’s arguments. answer is a dict with "kind": "approve" (return ("run", args)), "edit" with "changes" (return ("run", args updated with changes, without changing the original dict)), "reject" with "why" (return ("skip", why)), or "timeout" (return ("skip", "no answer")).</p>',
         '''
def apply(args, answer):
    # your code here
    pass
''', [('apply({"amount": 2400}, {"kind": "approve"})', ('run', {'amount': 2400})),
      ('apply({"amount": 2400, "order": 1}, {"kind": "edit", "changes": {"amount": 1200}})', ('run', {'amount': 1200, 'order': 1})),
      ('apply({"amount": 1}, {"kind": "reject", "why": "policy"})', ('skip', 'policy')),
      ('apply({}, {"kind": "timeout"})', ('skip', 'no answer'))],
         '''
def apply(args, answer):
    kind = answer["kind"]
    if kind == "approve":
        return ("run", args)
    if kind == "edit":
        return ("run", {**args, **answer["changes"]})
    if kind == "reject":
        return ("skip", answer["why"])
    return ("skip", "no answer")
''', '{**a, **b} makes a new dict with b’s values winning.', '<p>Edits beat yes or no: the reviewer fixes the detail instead of blocking the whole task.</p>')

K.must('Human in the loop', 'The agent pauses at chosen points. A person approves, edits or rejects. EU AI Act Article 14 requires oversight for high risk systems.')
K.must('Policy', 'Risk table per action. Read runs. Visible, money and irreversible actions ask above limits. Unknown counts as riskiest. Some tools are never given.')
K.must('Pause and resume', 'Save a checkpoint, wait, resume from it. LangGraph: interrupt(payload), a checkpointer, graph.invoke(Command(resume=answer), config).')
K.must('Good approvals', 'Show action, reason, exact arguments and evidence. Allow edits. Timeout means no. Log every decision.')
K.must('Risks', 'Approval fatigue turns checks into rubber stamps. OWASP LLM06 excessive agency. OWASP ASI09 human-agent trust exploitation.')

T = K.topic(
    slug='ag-hitl', topic='ag-hitl', step=(2, 'Patterns, people and reliability', 'ag-d2', 'Proven workflow shapes, people in the loop, and agents that survive crashes.', 'Agent design'),
    title='Humans in the loop', short='Humans in the loop', badge='2.2', minutes=40,
    lead='Decide which agent actions need a person, score risk and set limits, pause with a saved checkpoint and resume later, build approvals people can judge and edit, and avoid approval fatigue and excessive agency.',
    desc='human in the loop, approval, oversight, risk levels, limits, excessive agency, OWASP LLM06, checkpoint, pause and resume, LangGraph, interrupt, Command resume, checkpointer, approval UX, safe default, approval fatigue, ASI09, EU AI Act Article 14, TypeScript',
    summary='When agents should stop and ask, and how to pause, resume and ask well.',
    keywords=['human in the loop', 'approvals', 'interrupt', 'excessive agency'],
    recap='<p>Give the agent only the power it needs, ask a person before risky actions with clear editable requests, save state while waiting, and treat silence as no.</p>',
    added='2026-12-08')
