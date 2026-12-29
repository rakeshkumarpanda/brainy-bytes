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
<h3>Two signatures</h3>
<p>In a bank Mr Costa prepares a transfer: 400,000 for a building company. He enters the number of the account, the amount and the reason. Then he presses &ldquo;Submit&rdquo;, and nothing happens. The money does not move. On another screen, two desks further on, something appears at Mrs Adebayo&rsquo;s. She looks at the invoice, compares the number of the account, picks up the telephone and asks something. Only then does she press &ldquo;Release&rdquo;.</p>
<p>Mr Costa is not under suspicion. He has been working there for 18 years. And Mrs Adebayo is not cleverer than he is. But two people seldom make the same mistake at the same time, and nobody can be tricked as easily when a second person has to be tricked as well.</p>
<p>With a transfer of 40 for office coffee it is different. Mr Costa does this alone. If Mrs Adebayo had to release these as well, she would have 300 of them a day. By the 50th at the latest she would no longer be reading.</p>
<p>This old custom is called the maker and checker principle. For agents it is called human in the loop. The agent is the maker. At certain points a person is the checker.</p>
<h3>The art is in the choice</h3>
<p>An agent that can send e-mails, transfer money or delete something can also do it wrongly, or be talked into it. So somebody has to be asked. But how often?</p>
<p>If it asks before everything, people get tired. They press &ldquo;Yes&rdquo; without looking. That is worse than not asking at all, since everybody believes that somebody has checked it.</p>
<p>If it never asks, one bad moment is enough.</p>
{wwh('A design where a person approves, edits or rejects chosen agent actions before they take effect.',
     'Some actions are costly or cannot be undone, and agents can be wrong or manipulated. Laws such as the EU AI Act require human oversight for high risk systems.',
     'Score each action’s risk, pause only for risky ones, save the state while waiting, and resume with the person’s answer.')}
{scene('the bank’s maker and checker', '<p>In a bank, one clerk prepares a large transfer and a second officer checks and approves it before the money moves. Small, routine work goes through without the second check. An agent with approvals copies this old and proven idea: the agent is the maker, a person is the checker for the big actions.</p>')}
{viz('aghitl')}
<h3>Four settings and three answers</h3>
<p>In the animation an agent for customer service handles a refund of 2,400 rupees. There are six actions, and each has a level: read, visible to the customer, moves money.</p>
<p>At the start it only asks about money. Read the fourth step carefully. It does not only pause. It says that its entire state is saved. We will come to this in a later lesson. Then somebody says yes, and it goes on. One pause in total.</p>
<p>Now choose &ldquo;every action&rdquo;. The same task, six pauses, and three of them for reading. Imagine doing this 80 times a day. Then choose &ldquo;never&rdquo;. It is wonderfully quick. Until the day comes.</p>
<p>After that try out the three answers. &ldquo;Yes&rdquo; is clear. &ldquo;Edit&rdquo; is the most interesting one: the person changes the amount to 1,200, and exactly this is carried out. With &ldquo;no&rdquo; look at what the agent does. It does not break off. It writes a polite message to the customer. A no is an answer and not an accident.</p>
<p>Finally set the limit to 3,000. No pause any more. The money is still being checked, by a rule in place of a person.</p>
''', kw=['human in the loop', 'approval', 'oversight', 'maker checker', 'risk'])

K.lesson('policy', 'Choosing what needs approval', f'''
<h3>A list on the wall</h3>
<p>In a large kitchen there is a list on the wall. &ldquo;Salt, flour, vegetables: just take it. Wine for cooking: write it down. The truffles: ask the chef. The key to the safe: there is not one here.&rdquo;</p>
<p>This list was not made by somebody who was afraid. It was made by somebody who had thought about it once so that nobody has to think about it any more in the evening when it is hectic.</p>
<p>For an agent one makes the same list. Write down everything that it can do. And next to it, what happens if it does it wrongly.</p>
{table(['Risk', 'Examples', 'Default'], [
    ['Read only', 'Search, read an order, check a policy', 'Run'],
    ['Internal draft', 'Draft a reply, propose a plan', 'Run, show the result'],
    ['Visible to others', 'Send an email, post a comment', 'Ask, or allowlist trusted cases'],
    ['Moves money or data', 'Refund, payment, export data', 'Ask above a limit'],
    ['Cannot be undone', 'Delete, close an account, deploy to production', 'Ask, or do not give the agent this tool']])}
<h3>Finding the right row</h3>
<p>Three questions help with sorting. Does anybody outside notice? Does something move that is worth something? Can one take it back?</p>
<p>Reading: nobody notices, nothing moves. Go ahead. A draft: only you see it. Go ahead, and show it. An e-mail to a customer: cannot be taken back. Whoever has once sent off a message to the wrong group knows this. Money: it can be got back sometimes, with effort. Deleting: gone.</p>
<p>The answer also depends on the situation. An e-mail to a colleague is something other than one to 5,000 customers. So the level can depend on the details and not only on the name of the tool.</p>
{run('policy')}
<h3>Seven lines, one decision each</h3>
<p>read_order and draft_reply run. send_email asks. Then comes the same tool twice: issue_refund with 300 runs, &ldquo;small refund, under the limit&rdquo;, and with 2,400 it asks. The tool is the same, the amount decides.</p>
<p>delete_account is refused, &ldquo;needs an admin, not an agent&rdquo;. This is a fourth category, next to run, ask and show: things that do not belong in the hands of an agent at all. If it never needs to delete accounts, do not give it the tool. What it does not have, it cannot misuse, and nobody has to approve it.</p>
<p>And the last line is the cleverest. format_disk is not on the list. Nobody had thought of it. The program refuses. Whatever is unknown counts as the most dangerous. If it were the other way round, &ldquo;unknown, so probably harmless,&rdquo; then each new tool that somebody adds and forgets to enter would be an open door.</p>
<p>OWASP has a name for the opposite of this list: excessive agency. Too many tools, too many rights, too much freedom. It is among the most frequent weaknesses, and it hardly ever arises from bad intentions. It arises because somebody says, &ldquo;Let&rsquo;s just give it everything for now, then it will work.&rdquo;</p>
<h3>Working out the limit</h3>
<p>The limit of 2,000 rupees did not fall from the sky. You can work out a sensible one with a pencil, and it is worth doing so, since otherwise somebody simply picks a round number.</p>
<p>Suppose that there are 100 refunds a day. 85 of them are under 500, 12 are between 500 and 2,000, and 3 are above that. A person needs half a minute for a proper look at one.</p>
<p>If everything is asked about: 100 × 0.5 = 50 minutes a day, and after the 30th nobody is reading any more.</p>
<p>If the limit is 500: 15 × 0.5 = 7.5 minutes.</p>
<p>If the limit is 2,000: 3 × 0.5 = 1.5 minutes.</p>
<p>Now the other side. What can go wrong below the limit? Assume that the agent makes a mistake in one of 200 small refunds. With a limit of 2,000 there are 97 small ones a day, so roughly one mistake every two days, and it costs at most 2,000, usually about 300. This is a sum that a shop can live with. A single mistake with 40,000 is not.</p>
<p>So the limit is where the damage of one mistake is about as small as the time of the person who would have looked at it. Mr Costa&rsquo;s bank did exactly the same thing with the office coffee.</p>
<p>One gap remains. Somebody could split 10,000 into 20 refunds of 500 each. Every one of them is under the limit. This is why there is a second number next to the limit for a single case: a total per customer and per day. Banks have it too. You may withdraw 200 without anybody asking, but not 50 times in an afternoon.</p>
''', kw=['risk levels', 'approval policy', 'limits', 'excessive agency', 'OWASP LLM06'])

K.lesson('pause', 'Pausing and resuming safely', f'''
<h3>A bookmark for the night</h3>
<p>You are reading an exciting book, and at eleven somebody turns off the light. You put in a bookmark. On the next evening you open it and carry on. You do not have to begin at page 1, and you did not have to stay awake all night with your finger on the line either.</p>
<p>When an agent asks for approval, the answer may come in two minutes. Or tomorrow at nine. Until then it cannot simply stand there. The program would have to run all night, and if the computer is restarted, everything is gone.</p>
<p>So it puts in a bookmark. It writes down everything that it knows and what was to come next, saves it, and ends. Really ends. It is not running any more. When the answer comes, somebody starts it anew, it reads the bookmark, and goes on. Perhaps on a completely different computer.</p>
{run('pause')}
<h3>What is written on the bookmark</h3>
<p>&ldquo;paused for approval&rdquo;, and then the bookmark itself: ticket 4521, amount 2,400, next is issue_refund, it is waiting for this decision. It is a small piece of text. You could print it out and read it.</p>
<p>Then the answer comes, with a change: 1,200. &ldquo;refunded 1200 rupees | next: send_email&rdquo;.</p>
<p>Notice something in this: what was carried out was what the person had approved, and not what the agent had suggested. This sounds obvious. But imagine a program in which, after the approval, the model is asked once more, &ldquo;All right, then do it now.&rdquo; It writes a new call, and in it there might be 2,400 again. The person released one thing, and another was carried out. So keep to this: exactly what was shown is what is run.</p>
{setup('LangGraph', [
    ['Install', '<code>pip install langgraph</code> (Python 3.10 or newer).'],
    ['Save the code', 'as <code>hitl.py</code> and run <code>python hitl.py</code>. No API key is needed for this example.'],
    ['In production', 'swap InMemorySaver for a database checkpointer, such as the Postgres one, so pauses survive restarts.']])}
{local('hitl.py', LG, {12: 'interrupt pauses here and sends this payload to whoever must decide.', 15: 'The answer can edit the amount before anything runs.', 22: 'A checkpointer saves state at every step, which is what makes pausing possible.', 24: 'Each conversation or ticket gets its own thread id.', 26: 'The first call stops at the interrupt and returns its payload.', 27: 'Later, resume the same thread with the person’s decision.'}, how='Run it on your computer after installing LangGraph. It was run with langgraph 1.2.25 when this page was written.')}
<h3>The same with a framework</h3>
<p>LangGraph has this built in. In a step there is the word interrupt. The program stops there, saves everything under a number, and gives back what is to be asked. Later you call it again with the same number and with the answer.</p>
<p>The number is important. If 40 cases are waiting at the same time, the answer has to go to the right one. And in the example the store is in the memory of the computer. This is good for trying it out. In earnest it has to be a database. A bookmark that disappears when the light goes out is not one.</p>
<p>There is something to pay attention to when the person takes a long time. The world goes on. If the answer comes on the next day, the order may have been cancelled in the meantime. So look once more before carrying it out: is what we asked about still true?</p>
<h3>Three things that go wrong with bookmarks</h3>
<p>The first is the double answer. Mrs Adebayo presses &ldquo;Release&rdquo;, the page does not react, she presses again. If each press starts the agent, the money is paid twice. So a bookmark is used up with the first answer. Whoever comes with the second one reads, &ldquo;Has already been decided on, at 9:14, by you.&rdquo;</p>
<p>The second is the old bookmark. In the meantime you have published a new version of the agent, and the step that is on the bookmark is now called something else. It is like a bookmark on page 120 in a new edition in which the chapter begins on page 135. Write the version on it, and either finish old cases with the old version or tell the person that they have to start again.</p>
<p>The third is the bookmark that nobody ever opens. Somebody goes on holiday, and 14 requests are waiting on their screen. So each needs a time by which it expires and a second person who is asked after that. In the bank there is a deputy for Mrs Adebayo. An agent needs one too.</p>
''', kw=['checkpoint', 'pause and resume', 'LangGraph', 'interrupt', 'Command resume', 'checkpointer', 'thread id'])

K.lesson('ux', 'Approvals people can actually judge', f'''
<h3>The form that nobody reads</h3>
<p>You install a program. A window: &ldquo;Do you accept the 34 pages?&rdquo; You click on Accept. Everybody does. So this window does not protect anybody. It only looks like it.</p>
<p>An approval is worth exactly as much as the person understands of it. Compare two messages.</p>
<p>&ldquo;The agent would like to call the tool issue_refund. Approve? Yes / No&rdquo;</p>
<p>&ldquo;Refund 2,400 rupees for order 4521 (blue vase). Reason: arrived broken, photograph attached. The customer has been with us since 2019, first refund. Yes / Change the amount / No. If you do not answer within an hour, nothing is paid.&rdquo;</p>
<p>With the first you cannot decide at all. You can only trust or not. With the second you need five seconds.</p>
{tsrun('approval_request', TS_REQ, {2: 'Everything a reviewer needs: action, reason, exact arguments, expiry.', 3: 'Four possible answers, including silence.', 7: 'The request says plainly that silence means no.', 13: 'An edit changes only the fields the reviewer touched.', 15: 'Timeout: the action is skipped, not run.'})}
<h3>Four answers, including silence</h3>
<p>The program knows four outcomes: yes, no, changed and no answer. The fourth is the one that is forgotten. What happens if nobody answers? There has to be a fixed rule, and the safe one is: nothing. Silence is not agreement. And this is said to the person beforehand, so that nobody relies on it.</p>
<p>With &ldquo;changed&rdquo; only those fields change which the person has touched. The rest stays exactly as it was shown.</p>
{table(['Good approval request', 'Poor approval request'], [
    ['Refund 2,400 rupees on order 4521. Why: broken item, photo attached.', 'Approve tool call?'],
    ['Editable amount and message', 'Yes or no only'],
    ['Expires in 60 minutes, then no', 'Waits forever, or defaults to yes'],
    ['Shows the evidence the agent used', 'Shows only the agent’s summary']])}
<h3>Tiredness can be measured</h3>
<p>Write down two numbers: how often people say yes and how long they need for it. If 99 per cent are yes, with an average of two seconds, then nobody is reading any more. This does not mean that your colleagues are lazy. It means that your list is wrong. Take the actions that have never been refused, and let them run with a limit. Then five requests a day are left, and these will be read.</p>
<p>You can test it as well. Now and then put in a request that is obviously wrong, for example a refund that is higher than the price. If it goes through, you know more than any statistics can tell you. Say beforehand that you will do this. It is about the procedure and not about catching anybody.</p>
<p>And be careful with friendly summaries. An agent that has been tricked will also describe its wish convincingly. Show the real data next to it, taken from the database by your program: the order, the photograph, the account number. Mrs Adebayo does not ask Mr Costa whether the invoice is all right. She looks at the invoice.</p>
<h3>Building a good question from its parts</h3>
<p>If you write such a message, go through six parts, always in the same order. People then know after a week where to look.</p>
<ul><li>What is going to happen, as a verb with a number: refund 2,400 rupees.</li><li>To whom or to what: order 4521, blue vase, customer since 2019.</li><li>Why the agent wants it: arrived broken, photograph attached.</li><li>Where one can check it: the photograph, the invoice, the account, each one click away.</li><li>What happens if I say no, and what happens if I say nothing.</li><li>Whether it can be taken back afterwards, and for how long.</li></ul>
<p>The last one is the one that most people forget, and it changes how one reads. If it says, &ldquo;Can be cancelled within 24 hours,&rdquo; one may decide quickly. If it says, &ldquo;Cannot be undone,&rdquo; one puts the coffee down.</p>
<p>Then read it aloud to somebody who has nothing to do with it. If they say, &ldquo;And what should I do now?&rdquo; there is something missing.</p>
''', kw=['approval UX', 'edit before approve', 'safe default', 'approval fatigue', 'trust exploitation', 'ASI09'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Risky actions wait for a person.</p>',
    '<p>A risk table, and pause and resume with saved state.</p>',
    '<p>Clear editable approvals, safe timeouts, limits, full logs.</p>',
    '<p>Policy tuned with data, approval fatigue watched, dangerous tools removed.</p>')}
{grow('Know when to ask.', 'Pause and resume.', 'Design approvals people trust.')}
<h3>A second example: the medicine in the nursing home</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a nursing home an assistant system helps with the medicines. It reads the doctors&rsquo; letters, notices changes and prepares the plan for the day. The head of nursing, Ms Okoro, had to decide on what it may do by itself.</p>
<p>The manufacturer&rsquo;s first suggestion was a button for everything: &ldquo;Confirm all changes&rdquo;. In the first week she watched. There were 60 changes a day. After three days people pressed the button without having opened the list. She turned it off.</p>
<p>Then she sat down with a sheet of paper. What happens there every day? Reading letters: may run. Reminding somebody that a packet will be empty in five days: may run. Moving the time of a vitamin tablet from 8 to 9: may run, but it is on a list that somebody looks at in the evening. Changing a dose: ask. Starting a new medicine: ask, two people. Stopping a medicine for the heart: this does not exist in the system. For this you have to call the doctor.</p>
<p>60 confirmations became four.</p>
<p>These four looked different. &ldquo;Mrs Lehmann, room 12. The doctor&rsquo;s letter of today says: blood pressure tablet from 5 mg to 10 mg. So far she has had 5 mg since March. Last three readings: 158, 162, 155. Extract from the letter: [picture]. Yes / Change / No / Call the doctor.&rdquo; The nurse, Tomasz, looks at the picture. It says 7.5 there. The scan is blurred, and the system had read 10. He changes it to 7.5 and writes a note.</p>
<p>If it had only said, &ldquo;Dose has been increased. OK?&rdquo; he would have pressed OK. And he would have been right to do so, since how was he supposed to know?</p>
<p>One evening a request came at 22:40. The night shift was busy with somebody who had fallen. Nobody answered. At midnight the system wrote, &ldquo;No answer. The old dose stays in place. Marked for the morning.&rdquo; This is not the best of all possible results. But it is one that everybody knew beforehand.</p>
<p>After half a year Ms Okoro looked at the figures. Of the four daily requests, on average one was changed or refused. This is a good number. If it had been zero, she would have thought about whether to abolish the question. If it had been three, about whether the system was any good.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A human is in the loop, so somebody is responsible, and we are on the safe side.&rdquo; A person who has two seconds, sees no data and has said yes 200 times today is not a safeguard. They are somebody who can be blamed later on. That is unfair to them, and it helps nobody. If you put a person in the loop, give them what they need: few questions, clear facts, enough time, and the power to say no without having to explain themselves.</p>
{lab('Write an approval policy', 'Pick an agent you would like at home or school, such as one that manages a class WhatsApp group or orders groceries. List eight actions it could take. Give each a risk level from the table, decide run, ask or never, and add one money or count limit. Then write one approval request in the good style for the riskiest action.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a household and imagine that a very capable helper is running it, with a bank card, a key and your telephone. Write down 15 things that they could do, and sort them: just do it, do it and tell me, ask first, never. For each entry under &ldquo;ask first&rdquo; write the question exactly as you would like to receive it on your telephone while you are standing in a queue at the supermarket. Is there everything in it that you need in order to decide?</p>
<p>Then look for the setting in the animation with which there are as few pauses as possible and still no refund of more than 2,000 rupees runs without anybody having looked at it.</p>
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
