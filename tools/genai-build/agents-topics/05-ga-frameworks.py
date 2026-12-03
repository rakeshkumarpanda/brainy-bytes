# Agents 2.2: agent frameworks. Checked against the documentation of LangGraph (StateGraph, conditional edges,
# checkpointers, interrupt) and LangChain (1.0 releases of both in October 2025), LlamaIndex (Workflows), CrewAI (agents,
# tasks, crews), Microsoft AutoGen and the Microsoft Agent Framework announced in October 2025, the OpenAI Agents SDK
# (March 2025: agents, handoffs, guardrails, tracing), the Claude Agent SDK (renamed from the Claude Code SDK in September
# 2025: query, ClaudeAgentOptions), Google's Agent Development Kit (April 2025), Pydantic AI, and Hugging Face smolagents
# (December 2024, code agents).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-frameworks')
K = Kit()

K.code('graph', r'''
# A tiny state graph engine: nodes update a shared state, edges pick the next node
def classify(s):     return {"kind": "refund" if "refund" in s["text"] else "question"}
def check_refund(s): return {"decision": "approved" if s["amount"] <= 2000 else "ask a human"}
def write_reply(s):  return {"reply": f"Your {s['kind']} is handled: {s.get('decision', 'answered')}"}

NODES = {"classify": classify, "check_refund": check_refund, "write_reply": write_reply}
EDGES = {"classify": lambda s: "check_refund" if s["kind"] == "refund" else "write_reply",
         "check_refund": lambda s: "write_reply",
         "write_reply": lambda s: "END"}

def run_graph(state, node="classify"):
    while node != "END":
        state.update(NODES[node](state))       # the node returns only what it changes
        print(f"{node:13s} -> {state}")
        node = EDGES[node](state)
    return state

run_graph({"text": "I want a refund for my shoes", "amount": 1500})
''')

K.code('resume', r'''
# Pause for a human, save the state, and resume later: what checkpointers and interrupts do
import json

saved = {}                                     # stands in for a database of checkpoints

def step_one(thread, state):
    state["decision"] = None
    if state["amount"] > 2000:
        saved[thread] = json.dumps(state)      # save and stop: wait for a person
        return "paused for approval"
    state["decision"] = "approved"
    return state

def resume(thread, human_says):
    state = json.loads(saved.pop(thread))      # load exactly where we stopped
    state["decision"] = "approved by human" if human_says == "yes" else "declined by human"
    return state

print(step_one("order-77", {"amount": 8000}))
print("saved checkpoints:", list(saved))
print(resume("order-77", "yes"))
''')

K.code('handoff', r'''
# Handoffs: a triage agent passes the conversation to the right specialist
AGENTS = {
    "billing": ["bill", "refund", "charge", "payment"],
    "tech": ["error", "crash", "login", "password"],
    "orders": ["delivery", "order", "track", "parcel"],
}

def triage(message):
    words = message.lower().replace("?", "").split()
    scores = {name: sum(w in words for w in keys) for name, keys in AGENTS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "triage keeps it"

for m in ["Where is my parcel? I want to track the order",
          "I see an error after login",
          "Why was I charged twice on my bill?",
          "Hello there"]:
    print(f"{m:45s} -> {triage(m)}")
''')

LG = '''from typing import TypedDict
from langgraph.graph import StateGraph, START, END

class State(TypedDict):
    text: str
    amount: int
    decision: str
    reply: str

def classify(state: State):
    return {"decision": "refund" if "refund" in state["text"] else "question"}

def check_refund(state: State):
    return {"decision": "approved" if state["amount"] <= 2000 else "needs a human"}

def write_reply(state: State):
    return {"reply": f"Result: {state['decision']}"}

def route(state: State):
    return "check_refund" if state["decision"] == "refund" else "write_reply"

g = StateGraph(State)
g.add_node("classify", classify)
g.add_node("check_refund", check_refund)
g.add_node("write_reply", write_reply)
g.add_edge(START, "classify")
g.add_conditional_edges("classify", route)
g.add_edge("check_refund", "write_reply")
g.add_edge("write_reply", END)

app = g.compile()
print(app.invoke({"text": "I want a refund", "amount": 1500, "decision": "", "reply": ""}))'''

SDK = '''import asyncio
from claude_agent_sdk import query, ClaudeAgentOptions

async def main():
    options = ClaudeAgentOptions(
        system_prompt="You are a careful code reviewer.",
        allowed_tools=["Read", "Grep", "Glob"],
        max_turns=10,
    )
    async for message in query(prompt="List every TODO in this project, grouped by file.", options=options):
        print(message)

asyncio.run(main())'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'What an agent framework gives you', f'''
{talk('In Agents 1.1 you wrote the agent loop yourself in about thirty lines. Real products need more around that loop: saving progress so a crashed run can continue, pausing for a person to approve, streaming steps to a screen, retries, tracing every model and tool call, connecting MCP servers, and handing work between agents. Agent frameworks give you these pieces ready made. The price is a new library to learn, extra layers between you and the model, and sometimes hidden prompts you did not write. Anthropic’s own advice in “Building effective agents” is to start with direct API calls, use a framework when it clearly saves work, and always understand what the framework sends to the model.')}
{wwh('An agent framework is a library that provides the loop, state, tools, memory, human approval and tracing around model calls.',
     'Production agents need persistence, pauses, retries and observability that take a lot of code to build by hand.',
     'You describe agents, tools and the flow between steps. The framework runs the loop, saves state and records each step.')}
{scene('a ready made kitchen', '<p>You can cook rice on a camp stove you built yourself, and you learn a lot doing it. A restaurant kitchen comes with burners, timers, fridges and a fire alarm, so the cooks spend their time on the food. Frameworks are the fitted kitchen for agents. It still helps to have cooked on the camp stove first.</p>')}
''', kw=['agent framework', 'persistence', 'human in the loop', 'tracing', 'observability', 'build versus buy'])

K.lesson('graphs', 'State graphs: the LangGraph way', f'''
{talk('LangGraph, from the LangChain team, describes an agent as a graph. The state is a typed dictionary that every step can read. A node is a function, often a model call, that returns only the parts of the state it changes. A normal edge always goes to the same next node. A conditional edge runs a small function on the state and picks the next node, which is how branches and loops are built. When you compile the graph with a checkpointer, the state is saved after every step. Then a run can pause with an interrupt, wait hours for a person, and resume exactly where it stopped. Try the refund graph below: raise the amount above the limit and see it stop at the human node.')}
{viz('gagraph')}
{run('graph')}
{run('resume')}
{api('refund_graph.py', LG, {4: 'The shared state, with a type for each field.', 10: 'A node returns only the fields it changes.', 19: 'The routing function for a conditional edge.', 26: 'Edges from START and to END mark where the run begins and ends.', 27: 'The next node depends on the state.', 31: 'compile() checks the graph. Pass a checkpointer here to save state.'})}
{setup('Run LangGraph', [
    ['Install', '<code>pip install -U langgraph</code> in a virtual environment.'],
    ['Run the graph', 'Save the code as refund_graph.py and run <code>python refund_graph.py</code>. No API key is needed, because these nodes are plain Python.'],
    ['Add a model', '<code>pip install langchain-anthropic</code>, set ANTHROPIC_API_KEY, and call the model inside a node.'],
    ['Watch it', 'LangGraph Studio or LangSmith show each node, the state and the timings.']])}
''', kw=['LangGraph', 'StateGraph', 'state', 'node', 'edge', 'conditional edge', 'checkpointer', 'interrupt', 'human in the loop', 'START', 'END'])

K.lesson('landscape', 'The main frameworks in one place', f'''
{talk('There are many frameworks, and each one has a favourite shape. LangChain gives building blocks for models, tools and retrieval, and LangGraph gives graphs with saved state. Both reached version 1.0 in October 2025. LlamaIndex started as a framework for connecting data to models and is strong for RAG, with event driven workflows for agents. CrewAI organises agents as a crew with roles, goals and tasks. Microsoft’s AutoGen popularised agents that chat with each other, and in October 2025 Microsoft announced the Microsoft Agent Framework, which brings AutoGen and Semantic Kernel together. The OpenAI Agents SDK, from March 2025, is small: agents, tools, handoffs, guardrails and tracing. Google’s Agent Development Kit, from April 2025, builds agents for Gemini and Google Cloud. Pydantic AI brings type checked inputs and outputs. Hugging Face’s smolagents lets the model write its actions as Python code. The Claude Agent SDK gives you the same agent loop and tools that power Claude Code.')}
{stack([
    ['LangGraph', 'Graphs of steps with saved state, interrupts and streaming', 'Long running agents with branches, loops and human approval'],
    ['LangChain', 'Model, tool and retriever building blocks, a ready made agent', 'Quick agents and wide integration choice'],
    ['LlamaIndex', 'Data connectors, indexes, query engines, workflows', 'RAG heavy apps over your documents'],
    ['CrewAI', 'Agents with roles and goals, tasks, crews', 'Role based teams such as researcher and writer'],
    ['AutoGen and Microsoft Agent Framework', 'Agents that talk to each other, .NET and Python', 'Multi agent chat, Microsoft and Azure shops'],
    ['OpenAI Agents SDK', 'Agents, handoffs, guardrails, tracing', 'Small handoff based apps'],
    ['Claude Agent SDK', 'The Claude Code loop: files, shell, search, MCP, subagents, permissions', 'Agents that work on files and code'],
    ['Google ADK', 'Agents, tools and multi agent setups for Gemini', 'Google Cloud and Vertex AI projects'],
    ['Pydantic AI', 'Typed agents with validated outputs', 'Python teams that want type safety'],
    ['smolagents', 'Code agents: the model writes Python as its action', 'Small, readable agents and research']])}
{run('handoff')}
{note('Frameworks change quickly. Names, versions and APIs from a year ago may already be out of date, so always check the current documentation before you start a project.', 'warn')}
''', kw=['LangChain', 'LlamaIndex', 'CrewAI', 'AutoGen', 'Microsoft Agent Framework', 'Semantic Kernel', 'OpenAI Agents SDK', 'handoffs', 'guardrails', 'Google ADK', 'Pydantic AI', 'smolagents', 'code agents'])

K.lesson('claude', 'The Claude Agent SDK', f'''
{talk('The Claude Agent SDK is the engine of Claude Code, offered as a library for Python and TypeScript. Anthropic renamed it from the Claude Code SDK in September 2025, because people were using it for far more than code: research, support, finance and personal assistants. You call query with a prompt and options, and the SDK runs the full loop: the model reads files, searches, runs commands, calls MCP tools and starts subagents, while the SDK handles context compaction and permissions. You choose which tools are allowed, how many turns it may take, and when it must ask before acting. The example lets the agent read and search a project but not change anything, which is a safe way to start.')}
{setup('Set up the Claude Agent SDK', [
    ['Key', 'Set ANTHROPIC_API_KEY as in Prompts 2.1.'],
    ['Python', '<code>pip install claude-agent-sdk</code> (Python 3.10 or newer).'],
    ['TypeScript', '<code>npm install @anthropic-ai/claude-agent-sdk</code>.'],
    ['Run', 'Save the code as review.py inside a project folder and run <code>python review.py</code>.']])}
{api('review.py', SDK, {2: 'query runs the whole agent loop, ClaudeAgentOptions sets its limits.', 6: 'The system prompt gives the agent its role.', 7: 'Only reading and searching tools: the agent cannot edit or run commands.', 8: 'A cap on the number of turns.', 10: 'Messages stream in as the agent works.'})}
{versus('Write your own loop', 'Use a framework or SDK', [
    ['Control', 'Every prompt and step is yours', 'Some steps and prompts come from the library'],
    ['Speed to build', 'Slower for big features', 'Persistence, tracing and tools come ready'],
    ['Learning', 'You understand everything', 'You must learn its ideas and limits'],
    ['Best when', 'Simple loops, learning, strict needs', 'Long runs, approvals, many tools, teams']])}
''', kw=['Claude Agent SDK', 'Claude Code SDK', 'query', 'ClaudeAgentOptions', 'allowed_tools', 'max_turns', 'permissions', 'subagents'])

K.lesson('choose', 'Choosing a framework', f'''
{talk('Pick the smallest thing that does the job. For a single model call or a fixed chain of steps, use the plain SDK. For an agent that works on files, code or a computer, the Claude Agent SDK gives you a tested loop and tools. For complex flows with branches, loops, approvals and long runs, a graph framework such as LangGraph fits well. For RAG over many documents, LlamaIndex has the most data tools. For role based teams, CrewAI is easy to read. Look also at what your team already uses, which cloud you are on, how good the tracing is, and whether you can see every prompt the framework sends.')}
{steps('Questions to ask before choosing', [
    'Does a plain API call or a simple workflow already solve it.',
    'Do I need saved state, pauses for people, or long runs.',
    'Which languages and cloud does my team use.',
    'Can I see and change every prompt the framework sends.',
    'How good are the tracing and evaluation tools.',
    'Is the project active, well documented and stable.'])}
{lab('Two ways, one agent', 'Build the refund assistant twice. First as a plain Python loop with the Claude SDK and two tools, check_refund and send_reply. Then as a LangGraph graph with a checkpointer and an interrupt before amounts above 2,000 rupees. Compare lines of code, how easy it is to pause and resume, and what you can see in the traces.')}
''', kw=['choosing a framework', 'build versus buy', 'tracing', 'vendor lock in'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows frameworks wrap the agent loop with useful extras. A student runs a LangGraph graph and a Claude Agent SDK agent. A professional chooses frameworks on purpose, uses checkpointing, interrupts and tracing, and still reads the prompts underneath. An expert designs agent platforms that can swap frameworks and models, and judges new frameworks quickly against real needs.')}
{ladder(
    '<p>Frameworks add saved state, approvals, tools and tracing around the agent loop.</p>',
    '<p>Build a state graph with conditional edges, run a Claude Agent SDK agent with limited tools.</p>',
    '<p>Checkpointers, interrupts, handoffs, guardrails, tracing, and choosing the smallest tool that works.</p>',
    '<p>Framework neutral designs, MCP for tools, evaluation across frameworks, and keeping up as libraries change.</p>')}
{grow('Know what frameworks do.', 'Build agents with two frameworks.', 'Choose and run them well in production.')}
''', kw=['beginner', 'expert', 'framework choice'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: frameworks add saved state, pauses, retries, tracing, tools and handoffs. Start simple and understand what they send.',
    '<b>LangGraph</b>: typed state, nodes return updates, conditional edges, checkpointers, interrupts for people.',
    '<b>Landscape</b>: LangChain, LlamaIndex, CrewAI, AutoGen and Microsoft Agent Framework, OpenAI Agents SDK, Google ADK, Pydantic AI, smolagents.',
    '<b>Claude Agent SDK</b>: the Claude Code loop as a library. query with allowed tools, turn limits and permissions.',
    '<b>Choosing</b>: smallest tool that works, team and cloud fit, visible prompts, good tracing, an active project.'],
    'Fine tuning 1.1: when and how to teach a model new behaviour with your own data.')}
{files('Two tasks: walk a state graph and route a message to the right agent.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is an agent framework?', ['A GPU', 'A library that runs the agent loop with state, tools and tracing', 'A type of model', 'A database'], 1, 'Ready made parts.', 'It wraps the loop you can also write yourself.')
K.quiz('e', 'In LangGraph, what does a node return?', ['The whole program', 'Only the parts of the state it changes', 'Nothing', 'A picture'], 1, 'State updates.', 'The framework merges them into the state.')
K.quiz('e', 'Which SDK is the engine of Claude Code?', ['Claude Agent SDK', 'A spreadsheet', 'smolagents', 'None'], 0, 'Renamed in September 2025.', 'It was called the Claude Code SDK.')
K.quiz('m', 'What does a conditional edge do?', ['Always goes to the same node', 'Reads the state and picks the next node', 'Deletes the state', 'Calls the user'], 1, 'Branching.', 'Loops and branches are built from these.')
K.quiz('m', 'What does a checkpointer give you?', ['Faster GPUs', 'Saved state after each step, so runs can pause and resume', 'Cheaper tokens', 'Better prompts'], 1, 'Persistence.', 'It makes interrupts for human approval possible.')
K.quiz('m', 'A handoff in the OpenAI Agents SDK means', ['Ending the chat', 'One agent passing the conversation to another agent', 'Calling a tool', 'Printing a log'], 1, 'Pass to a specialist.', 'Common in triage.')
K.quiz('m', 'smolagents is known for', ['Image generation', 'Code agents that write their actions as Python', 'Vector search', 'Speech'], 1, 'Actions as code.', 'From Hugging Face, December 2024.')
K.quiz('h', 'Which framework is built around roles, goals and tasks for a crew of agents?', ['CrewAI', 'LlamaIndex', 'Pydantic AI', 'The plain SDK'], 0, 'Crew.', 'Each agent has a role such as researcher or writer.')
K.quiz('h', 'What did Microsoft announce in October 2025?', ['The end of agents', 'The Microsoft Agent Framework, bringing AutoGen and Semantic Kernel together', 'A new GPU', 'A search engine'], 1, 'A merge.', 'For Python and .NET.')
K.quiz('h', 'What is Anthropic’s advice about frameworks in “Building effective agents”?', ['Always use three frameworks', 'Start with direct API calls, use frameworks when they help, and understand what they send', 'Never use code', 'Frameworks are banned'], 1, 'Simple first.', 'Hidden prompts can surprise you.')
K.quiz('x', 'Interview: a refund agent must wait up to a day for a manager and survive server restarts. Which features do you need?', ['Only a bigger model', 'A persistent checkpointer, an interrupt before approval, resume by thread id, and tracing', 'A longer prompt', 'More GPUs'], 1, 'Durable pauses.', 'State must live outside the process.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Your own agent loop is 30 lines. Adding saving, resume, retries and tracing by hand adds 270 lines. Total lines?', '300', 'Add.', ['Loop: 30.', 'Extras: 270.', eq('300 lines')], check=300)
K.calc('e', 'A graph has 6 nodes and runs through 4 of them. How many state checkpoints are saved, one after each node run?', '4', 'One per node run.', ['Nodes run: 4.', 'One checkpoint each.', eq('4 checkpoints')], check=4)
K.calc('m', 'A reply agent loops between write and check until the check passes. It passes on the 3rd write. How many node runs, counting write and check each time?', '6', 'Two nodes per round.', ['Rounds: 3.', 'Each round: write plus check = 2.', eq('3 &times; 2 = 6 node runs')], check=6)
K.calc('m', 'A framework adds a 900 token hidden system prompt to each of 20 model calls. How many extra tokens?', '18000', 'Per call times calls.', ['900 per call.', '20 calls.', eq('900 &times; 20 = 18,000 tokens')], check=18000)
K.calc('h', 'Those 18,000 extra input tokens cost 2 dollars per million. A run happens 5,000 times a month. Monthly cost in dollars?', '180', 'Cost per run times runs.', ['Per run: 18,000 &times; 2 / 10<sup>6</sup> = 0.036.', '&times; 5,000 runs.', eq('180 dollars a month')], check=180)
K.calc('h', 'Of 200 refund requests, 30 percent are above the limit and wait for a manager. How many runs pause at the interrupt?', '60', 'Percent of total.', ['200 requests.', '30 percent = 0.3.', eq('200 &times; 0.3 = 60 pauses')], check=60)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('walk', 'm', 'Walk a state graph',
         '<p>Write <code>walk(graph, start, state)</code>. graph maps each node to its next step. A next step is either a node name, "END", or a dict <code>{"key": k, "cases": {value: node}}</code>, which means look up state[k] and go to cases[state[k]]. Return the list of nodes visited, from start up to but not including "END". Stop after 20 nodes to avoid endless loops.</p>',
         '''
def walk(graph, start, state):
    # your code here
    pass
''', [('walk({"classify": {"key": "kind", "cases": {"refund": "check", "question": "reply"}}, "check": "reply", "reply": "END"}, "classify", {"kind": "refund"})', ['classify', 'check', 'reply']),
      ('walk({"classify": {"key": "kind", "cases": {"refund": "check", "question": "reply"}}, "check": "reply", "reply": "END"}, "classify", {"kind": "question"})', ['classify', 'reply']),
      ('len(walk({"a": "b", "b": "a"}, "a", {}))', 20)],
         '''
def walk(graph, start, state):
    path, node = [], start
    while node != "END" and len(path) < 20:
        path.append(node)
        nxt = graph[node]
        node = nxt["cases"][state[nxt["key"]]] if isinstance(nxt, dict) else nxt
    return path
''', 'Loop while the node is not END, and resolve dict steps through the state.', '<p>This is what a graph framework’s runner does between nodes.</p>')
K.assign('route', 'e', 'Hand off to the right agent',
         '<p>Write <code>route(message, agents)</code>. agents maps an agent name to a list of keywords. Lower case the message, remove "?", split it into words, and count how many of each agent’s keywords appear. Return the name with the highest count (the first one listed on ties), or "triage" if every count is 0.</p>',
         '''
def route(message, agents):
    # your code here
    pass
''', [('route("Where is my parcel?", {"billing": ["refund", "bill"], "orders": ["parcel", "order"]})', 'orders'),
      ('route("Refund my bill", {"billing": ["refund", "bill"], "orders": ["parcel"]})', 'billing'),
      ('route("Hello", {"billing": ["bill"]})', 'triage')],
         '''
def route(message, agents):
    words = message.lower().replace("?", "").split()
    best, top = "triage", 0
    for name, keys in agents.items():
        score = sum(k in words for k in keys)
        if score > top:
            best, top = name, score
    return best
''', 'Keep the best name and score, and only replace on a strictly higher score.', '<p>Real triage agents let the model choose the handoff, but the idea is the same.</p>')

K.must('Why frameworks', 'They add saved state, pauses for people, retries, tracing, tools and handoffs. Start with direct API calls and know what the framework sends.')
K.must('LangGraph', 'Typed state, nodes return updates, edges and conditional edges, START and END, compile with a checkpointer, interrupt and resume. 1.0 in October 2025.')
K.must('Landscape', 'LangChain, LlamaIndex (data and RAG), CrewAI (roles), AutoGen and Microsoft Agent Framework, OpenAI Agents SDK (handoffs), Google ADK, Pydantic AI (types), smolagents (code agents).')
K.must('Claude Agent SDK', 'Claude Code’s loop as a library, renamed September 2025. query(prompt, options) with allowed_tools, max_turns, permissions, MCP and subagents.')
K.must('Choosing', 'Smallest thing that works, team and cloud fit, visible prompts, tracing and evaluation, active and stable project.')

T = K.topic(
    slug='ga-frameworks', topic='ga-frameworks', step=(2, 'Connecting agents to the world', 'ga-a2', 'The Model Context Protocol for tools and data, and the frameworks people use to build agents.', 'Agents and MCP'),
    title='Agent frameworks', short='Agent frameworks', badge='2.2', minutes=50,
    lead='What frameworks add around the agent loop, state graphs with LangGraph, the main frameworks side by side, the Claude Agent SDK, and how to choose without overbuilding.',
    desc='agent framework, LangGraph, StateGraph, conditional edges, checkpointer, interrupt, LangChain, LlamaIndex, CrewAI, AutoGen, Microsoft Agent Framework, OpenAI Agents SDK, handoffs, Claude Agent SDK, Google ADK, Pydantic AI, smolagents',
    summary='Frameworks for agents: state graphs, the main options, the Claude Agent SDK, and choosing well.',
    keywords=['agent frameworks', 'LangGraph', 'CrewAI', 'Claude Agent SDK', 'OpenAI Agents SDK'],
    recap='<p>A framework should save you real work, such as saved state, approvals and tracing, so learn the loop underneath first and pick the smallest tool that does the job.</p>',
    added='2026-12-02')
