# Multi agent 1.3: handoffs and agents as tools. Checked against the OpenAI Agents SDK docs and source
# (openai-agents 0.26.2, 1 December 2026: Agent(handoffs=[...]), handoff(agent, input_filter=...), the tool name
# transfer_to_<agent_name>, handoff_description, handoff_filters.remove_all_tools, prompt_with_handoff_instructions,
# Agent.as_tool for the manager pattern, Runner.run and result.last_agent). The listings were built against that
# version while writing. Running them needs an OpenAI API key.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, setup, lab

chapter('ag-handoff')
K = Kit()

K.code('triage', r'''
# A handoff in miniature: the active agent changes, and the conversation moves with it.
AGENTS = {
    "triage":  {"handles": [], "hands_to": ["billing", "tech"]},
    "billing": {"handles": ["charge", "refund", "invoice"], "hands_to": ["triage"]},
    "tech":    {"handles": ["crash", "login", "error"], "hands_to": ["triage"]},
}

def pick(message):
    words = message.lower().split()
    for name, a in AGENTS.items():
        if any(w.strip(".,!?") in a["handles"] for w in words):
            return name
    return None

history = []
active = "triage"
for msg in ["Hi there", "I got a double charge on order 4521", "Also the app shows an error"]:
    history.append(("customer", msg))
    target = pick(msg)
    if target and target != active and target in AGENTS[active]["hands_to"] + AGENTS["triage"]["hands_to"]:
        print(f"{active} -> transfer_to_{target}")
        active = target
    print(f"  {active} answers: {msg[:30]}")
print("history kept:", len(history), "messages")
''')

K.code('filter', r'''
# A history filter: the next agent gets the customer's words, not the last agent's internal tool calls.
history = [
    {"role": "user", "text": "I was charged twice for order 4521"},
    {"role": "tool_call", "text": "lookup_customer(id=88)"},
    {"role": "tool_result", "text": "{name: Asha, plan: gold, notes: ...}"},
    {"role": "assistant", "text": "Let me pass you to billing."},
    {"role": "tool_call", "text": "transfer_to_billing_agent()"},
]

def remove_tools(items):
    return [h for h in items if h["role"] in ("user", "assistant")]

kept = remove_tools(history)
print("before:", len(history), "items | after:", len(kept), "items")
for h in kept:
    print(" ", h["role"], "->", h["text"])
''')

SDK_HANDOFF = '''import asyncio
from agents import Agent, Runner, handoff, function_tool
from agents.extensions import handoff_filters
from agents.extensions.handoff_prompt import prompt_with_handoff_instructions

@function_tool
def find_charges(order_id: str) -> str:
    """List the card charges for an order."""
    return f"order {order_id}: two charges of 2400 rupees on 3 Dec"

billing = Agent(
    name="Billing agent",
    handoff_description="Payments, double charges, refunds and invoices",
    instructions=prompt_with_handoff_instructions("Solve billing problems. Check the charges before you promise anything."),
    tools=[find_charges],
)
tech = Agent(
    name="Tech agent",
    handoff_description="App crashes, login problems and bugs",
    instructions=prompt_with_handoff_instructions("Help with app problems in short, clear steps."),
)
triage = Agent(
    name="Triage agent",
    instructions=prompt_with_handoff_instructions("Find out what the customer needs and hand off to the right specialist."),
    handoffs=[handoff(billing, input_filter=handoff_filters.remove_all_tools), tech],
)

async def main():
    result = await Runner.run(triage, "I was charged twice for my order 4521")
    print(result.last_agent.name)
    print(result.final_output)

if __name__ == "__main__":
    asyncio.run(main())'''

SDK_ASTOOL = '''from agents import Agent, Runner

billing = Agent(name="Billing agent", instructions="Answer billing questions in two short sentences.")
tech = Agent(name="Tech agent", instructions="Answer app questions in two short sentences.")

manager = Agent(
    name="Support manager",
    instructions="Ask the experts what you need, then write one friendly reply yourself.",
    tools=[
        billing.as_tool(tool_name="billing_expert", tool_description="Ask about charges and refunds"),
        tech.as_tool(tool_name="tech_expert", tool_description="Ask about app problems"),
    ],
)

result = Runner.run_sync(manager, "I was charged twice and the app keeps crashing")
print(result.final_output)'''

TS_PINGPONG = r'''
// Guard against handoff ping pong: two agents passing the customer back and forth forever.
type Name = "triage" | "billing" | "tech";
const wants: Record<Name, Name | null> = { triage: "billing", billing: "tech", tech: "billing" };

function route(start: Name, maxHandoffs: number): string[] {
  const log: string[] = [];
  let active: Name = start;
  for (let i = 0; i < maxHandoffs; i++) {
    const next = wants[active];
    if (next === null) return [...log, `${active} answers`];
    log.push(`${active} -> ${next}`);
    active = next;
  }
  return [...log, `stopped after ${maxHandoffs} handoffs: send to a person`];
}

console.log(route("triage", 4).join("\n"));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Passing work between agents', f'''
{talk('When a customer calls a bank, the first person answers, understands the problem, and transfers the call to the card team. That is a handoff: the conversation moves to a new agent, which now answers directly. The other way is for the first person to put you on hold, ask the card team a question, and come back with the answer. That is an agent used as a tool. The first person stays in charge. Play the animation with both settings and type your own message.')}
{wwh('Two ways for agents to share work: a handoff passes control of the conversation, an agent as a tool answers a question and returns.',
     'Specialists with their own instructions and tools work better than one agent that tries to know everything.',
     'Handoffs for support desks with clear specialists. Agents as tools for a manager that combines several experts into one reply.')}
{scene('the hospital front desk', '<p>At a hospital the front desk listens, then sends you to the right department: skin, bones or eyes. You now talk to that doctor, not the desk. That is a handoff. But when your doctor needs an X ray, they do not send you away for good. They ask radiology, get the report back, and explain it to you themselves. That is an agent used as a tool.</p>')}
{viz('aghandoff')}
''', kw=['handoff', 'agent as tool', 'triage', 'specialist', 'transfer'])

K.lesson('how', 'A handoff is just a tool call', f'''
{talk('Under the hood a handoff is a normal tool. The model sees a tool called transfer to billing agent, with a description, and decides to call it like any other tool. When it does, the framework makes the billing agent the active agent and passes the conversation along. That means everything from the tool use chapters still applies: good names and descriptions decide whether the model hands off at the right moment. The program keeps track of the active agent as messages come in.')}
{run('triage')}
{see('agents', 'ag-tools', 'Tool use: designing tools', 'Handoff names and descriptions follow the same rules as any tool.')}
''', kw=['transfer_to', 'tool call', 'active agent', 'description'])

K.lesson('history', 'What history should move with a handoff', f'''
{talk('When the billing agent takes over, what should it see? The customer’s words, yes. But triage may have made internal tool calls, such as looking up the customer record. Passing all of that wastes the new agent’s context, can leak details it does not need, and can confuse it. A history filter decides what moves. The OpenAI Agents SDK has a ready made filter that removes all tool calls. The program shows the same idea.')}
{run('filter')}
{note('Pass only what the next agent needs. Less context is cheaper, clearer and safer, especially when agents have different permissions.', 'tip')}
''', kw=['history filter', 'input_filter', 'remove_all_tools', 'context'])

K.lesson('sdk', 'Handoffs with the OpenAI Agents SDK', f'''
{talk('The OpenAI Agents SDK is built around these two ideas. An Agent has a name, instructions, tools and a list of handoffs. The handoff description tells other agents when to send work here. The helper prompt with handoff instructions adds a standard paragraph that explains handoffs to the model. After the run, result last agent tells you who finished the conversation. The second listing shows the manager style instead: as tool wraps each specialist so the manager can ask them questions and still write the reply itself.')}
{setup('OpenAI Agents SDK', [
    ['Install', '<code>pip install openai-agents</code> (Python 3.10 or newer). This page was written against version 0.26.2.'],
    ['Key', 'Set <code>OPENAI_API_KEY</code> in your environment. Both listings call a real model.'],
    ['TypeScript', 'The same ideas exist in <code>@openai/agents</code> for Node.']])}
{sdk('support.py', SDK_HANDOFF, {13: 'handoff_description tells the triage model when this agent is the right one.', 14: 'Adds the standard explanation of handoffs to the instructions.', 25: 'handoff() lets you set an input filter: here billing gets no tool call history.', 29: 'Runner.run starts with triage and follows any handoffs.', 30: 'last_agent is whoever finished the conversation.'})}
{sdk('manager.py', SDK_ASTOOL, {6: 'The manager keeps control of the conversation.', 10: 'as_tool wraps an agent so it can be called like a function.'})}
''', kw=['OpenAI Agents SDK', 'Agent', 'handoffs', 'handoff_description', 'as_tool', 'Runner'])

K.lesson('loops', 'Stopping handoff loops', f'''
{talk('Handoffs can go wrong in a loop. Billing thinks the problem is technical and hands to tech. Tech thinks it is about money and hands back. The customer waits while the agents argue. Always cap the number of handoffs in one conversation, and when the cap is hit, escalate to a person. The TypeScript program sets a cap of four.')}
{tsrun('pingpong', TS_PINGPONG, {3: 'Billing wants tech, and tech wants billing: a loop.', 8: 'A hard cap on handoffs.', 10: 'null means this agent answers itself.', 14: 'When the cap is hit, hand to a person.'})}
{versus('Handoff', 'Agent as a tool',
    '<ul><li>The specialist talks to the user directly</li><li>Control moves, the first agent is done</li><li>Good for support desks and phone menus</li></ul>',
    '<ul><li>The manager talks to the user</li><li>The specialist answers and returns</li><li>Good for combining several experts into one reply</li></ul>')}
''', kw=['loop', 'ping pong', 'max handoffs', 'escalate'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the difference between passing a call and asking a colleague. A student builds a triage agent with handoffs. A professional filters history, caps handoffs and writes clear handoff descriptions. An expert measures routing accuracy on real conversations and fixes the descriptions that cause wrong handoffs.')}
{ladder(
    '<p>Handoff passes control, agent as tool answers and returns.</p>',
    '<p>A triage agent with two specialists.</p>',
    '<p>History filters, handoff caps, clear descriptions.</p>',
    '<p>Routing accuracy measured and improved from real traffic.</p>')}
{grow('Know the two ways.', 'Build a triage desk.', 'Make routing reliable.')}
{lab('Design a help desk', 'Pick a service you know, such as a school office or a railway enquiry counter. Name a triage agent and three specialists. Write a one line handoff description for each. Then write five customer messages and say which agent each should reach. Check if any message could cause a loop.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Handoff</b>: control of the conversation moves to a specialist, which answers directly.',
    '<b>Agent as a tool</b>: a manager asks a specialist and writes the reply itself.',
    '<b>Under the hood</b>: a handoff is a tool named transfer_to_ plus the agent name, chosen by its description.',
    '<b>History</b>: filter what moves. Pass the user’s words, drop internal tool calls.',
    '<b>Safety</b>: cap handoffs per conversation and escalate to a person.'],
    'Multi agent 2.1: agents across companies with A2A.')}
{files('Two tasks: name the handoff tool, and filter the history.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In a handoff', ['The first agent keeps talking', 'The conversation moves to a specialist who answers directly', 'Nothing happens', 'The user is logged out'], 1, 'Control moves.', 'Like a call transfer.')
K.quiz('e', 'With an agent as a tool', ['The specialist talks to the user', 'The manager asks the specialist and writes the reply itself', 'There is no manager', 'Tools are banned'], 1, 'Manager stays.', 'Ask and return.')
K.quiz('e', 'A triage agent’s job is to', ['Solve every problem', 'Understand the request and choose who should help', 'Charge cards', 'Write code'], 1, 'Route.', 'Like a front desk.')
K.quiz('e', 'To a model, a handoff looks like', ['A new user', 'A tool it can call', 'An image', 'A file'], 1, 'Tool.', 'transfer_to_billing_agent.')
K.quiz('m', 'In the OpenAI Agents SDK, which field tells other agents when to hand off here?', ['name', 'handoff_description', 'model', 'output_type'], 1, 'Description.', 'Used to describe the handoff tool.')
K.quiz('m', 'Why filter history on a handoff?', ['To hide the user', 'To pass only what the next agent needs, saving context and avoiding leaks', 'It is required by law', 'To slow down'], 1, 'Less is clearer.', 'Drop internal tool calls.')
K.quiz('m', 'result.last_agent tells you', ['The cheapest agent', 'Which agent finished the conversation', 'The first agent', 'The model name'], 1, 'Last.', 'Useful for logs.')
K.quiz('m', 'Billing hands to tech, tech hands back to billing, again and again. The fix is', ['More agents', 'Cap handoffs and escalate to a person', 'Bigger model', 'Delete billing'], 1, 'Cap.', 'And improve descriptions.')
K.quiz('h', 'A user wants one combined reply about a refund and a crash. Better choice?', ['Handoff to billing only', 'A manager calling both specialists as tools', 'Ignore one problem', 'Two separate chats'], 1, 'Combine.', 'One voice, two experts.')
K.quiz('h', 'Agent.as_tool in the SDK', ['Deletes the agent', 'Wraps an agent so another agent can call it like a function', 'Makes it faster', 'Changes its model'], 1, 'Wrap.', 'Manager pattern.')
K.quiz('x', 'Interview: design multi agent support for a bank app.', ['One agent with every tool', 'A triage agent with clear handoff descriptions to cards, loans and tech specialists, each with only its own tools, history filtered on handoff, a cap on handoffs, escalation to a person, and routing accuracy measured on real chats', 'Let users pick agents', 'Random routing'], 1, 'Specialists plus guards.', 'Least privilege per specialist.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Triage routes 500 chats: 300 to billing, 150 to tech. How many does triage answer itself?', '50', 'Subtract.', ['500 total.', '450 routed.', eq('50')], check=50)
K.calc('e', 'A handoff cap is 3. Chats that hit it go to a person. 12 of 600 chats hit it. Percent?', '2', 'Divide.', ['12 / 600 = 0.02.', '&times; 100.', eq('2%')], check=2, tol=0.01)
K.calc('m', 'Triage history is 9,000 tokens, of which 6,500 are tool calls. Tokens passed after removing tools?', '2500', 'Subtract.', ['9,000 &minus; 6,500.', 'Filtered.', eq('2,500')], check=2500)
K.calc('m', 'Routing is right 92% of the time on 2,000 chats. How many are routed wrong?', '160', 'The rest.', ['8% of 2,000.', 'Wrong.', eq('160')], check=160)
K.calc('h', 'A wrong route adds 3 minutes. Better descriptions cut wrong routes from 160 to 60 a day. Minutes saved a day?', '300', 'Multiply.', ['100 fewer.', '&times; 3.', eq('300')], check=300)
K.calc('h', 'An agent-as-tool call adds 1,200 tokens. A manager calls 2 experts on 40% of 5,000 chats. Extra tokens? (in thousands)', '4800', 'Multiply.', ['2,000 chats.', '&times; 2 &times; 1,200 = 4,800,000.', eq('4,800 thousand')], check=4800)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('handoff_name', 'e', 'Name the handoff tool',
         '<p>Write <code>handoff_name(agent_name)</code>. Return "transfer_to_" plus the agent name in lower case with spaces turned into underscores. For example "Billing agent" gives "transfer_to_billing_agent".</p>',
         '''
def handoff_name(agent_name):
    # your code here
    pass
''', [('handoff_name("Billing agent")', 'transfer_to_billing_agent'), ('handoff_name("Tech")', 'transfer_to_tech'), ('handoff_name("Loans Desk Agent")', 'transfer_to_loans_desk_agent')],
         '''
def handoff_name(agent_name):
    return "transfer_to_" + agent_name.lower().replace(" ", "_")
''', 'lower() then replace().', '<p>This is the same naming the OpenAI Agents SDK uses by default.</p>')
K.assign('keep_chat', 'm', 'Filter the history',
         '<p>Write <code>keep_chat(items)</code>. items is a list of dicts with a "role". Return a new list with only the items whose role is "user" or "assistant", in the same order.</p>',
         '''
def keep_chat(items):
    # your code here
    pass
''', [('keep_chat([{"role": "user"}, {"role": "tool_call"}, {"role": "assistant"}])', [{'role': 'user'}, {'role': 'assistant'}]), ('keep_chat([])', []), ('keep_chat([{"role": "tool_result"}])', [])],
         '''
def keep_chat(items):
    return [i for i in items if i["role"] in ("user", "assistant")]
''', 'A list comprehension with a condition.', '<p>Filtering on handoff keeps the next agent focused and cuts token cost.</p>')

K.must('Handoff', 'Control of the conversation moves to a specialist agent, which answers the user directly. Good for support desks.')
K.must('Agent as a tool', 'A manager calls a specialist like a function and writes the reply itself. Good for combining experts. SDK: agent.as_tool().')
K.must('It is a tool call', 'The model sees a tool named transfer_to_ plus the agent name, with the handoff_description. Clear names and descriptions decide routing.')
K.must('History filters', 'Decide what moves on a handoff. Pass the user’s words, drop internal tool calls (handoff_filters.remove_all_tools).')
K.must('Guards', 'Cap handoffs per conversation, escalate to a person, give each specialist only its own tools, and measure routing accuracy.')

T = K.topic(
    slug='ag-handoff', topic='ag-handoff', step=(1, 'Teams of agents', 'ag-x1', 'When many agents beat one, how a lead agent directs helpers, and how agents pass work to each other.', 'Multi agent systems'),
    title='Handoffs and agents as tools', short='Handoffs', badge='1.3', minutes=40,
    lead='Pass work between agents in two ways: a handoff that moves the conversation to a specialist, and an agent used as a tool by a manager. Build both with the OpenAI Agents SDK, filter history, and stop handoff loops.',
    desc='handoff, agent as tool, triage, specialist, transfer_to, handoff_description, input_filter, remove_all_tools, history filter, OpenAI Agents SDK, Runner, last_agent, as_tool, manager pattern, handoff loop, escalate, TypeScript',
    summary='Pass the conversation to a specialist, or ask one as a tool and reply yourself.',
    keywords=['handoffs', 'agents as tools', 'triage', 'OpenAI Agents SDK'],
    recap='<p>A handoff moves control to a specialist. An agent as a tool answers and returns. Both are tool calls, so names, descriptions, history filters and caps decide how well they work.</p>',
    added='2026-12-08')
