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
<h3>The tent and the rented flat</h3>
<p>In a tent you know every peg. If it drips, you know where, and you fix it with a bit of tape. If you live in it for a month, you begin to wish for a kitchen, a door that can be locked, and somewhere to put wet boots. In a rented flat all this is there. In return there is a landlord, there are rules, and if the heating makes a noise you do not know why.</p>
<p>Your agent from the first chapter of this section is the tent. Thirty lines, and you know each one. For learning there is nothing better. But then somebody says, &ldquo;It should wait until my boss has agreed, and she is on holiday until Thursday.&rdquo; Or the computer restarts after step 14 of 20. Or six people want to watch what it is doing. Now you begin to build walls and pipes. A framework is the flat in which they are already there.</p>
{wwh('An agent framework is a library that provides the loop, state, tools, memory, human approval and tracing around model calls.',
     'Production agents need persistence, pauses, retries and observability that take a lot of code to build by hand.',
     'You describe agents, tools and the flow between steps. The framework runs the loop, saves state and records each step.')}
{scene('a ready made kitchen', '<p>You can cook rice on a camp stove you built yourself, and you learn a lot doing it. A restaurant kitchen comes with burners, timers, fridges and a fire alarm, so the cooks spend their time on the food. Frameworks are the fitted kitchen for agents. It still helps to have cooked on the camp stove first.</p>')}
<h3>What is in the flat</h3>
<p>Saving how things stand, so that it can go on after a crash. Pausing and waiting for a person. Showing what is happening while it is happening. Trying again if something fails. A log of every step. Connections to MCP servers. Handing over from one agent to another.</p>
<p>You can write each of these yourself in a weekend. All of them together, properly, take a quarter of a year. That is the honest argument in favour.</p>
<h3>And what it costs</h3>
<p>You have to learn its language. Between you and the model there are now several layers, and if something odd comes out, you search in all of them. Some frameworks put sentences into the prompt that you have never seen. And they change. What was right in the spring is called something else in the autumn.</p>
<p>So the advice that comes from Anthropic itself, among others, is: begin with the bare interface. If you are writing the third thing yourself that every framework has, then change over. And be able to show at any moment what is really sent to the model. If a framework does not let you see this, take another one.</p>
<h3>Three sentences that show that it is time</h3>
<p>&ldquo;We have lost the state again.&rdquo; If this happens for the third time because a computer was restarted, then you want checkpoints.</p>
<p>&ldquo;What did it actually do there?&rdquo; If nobody can answer this without reading for an hour, then you want tracing.</p>
<p>&ldquo;It has to wait for a signature.&rdquo; As soon as waiting comes in that is longer than the program is running, writing it yourself gets awkward.</p>
<p>If you have not yet heard any of these sentences, then you probably do not need one yet. This is not a matter of size. There are companies with a million calls a day and a loop of 200 lines, and there are little tools with three users that need a graph, since a person has to sign.</p>
''', kw=['agent framework', 'persistence', 'human in the loop', 'tracing', 'observability', 'build versus buy'])

K.lesson('graphs', 'State graphs: the LangGraph way', f'''
<h3>The plan of the underground</h3>
<p>On the plan of an underground there are stations and lines. At some stations the line forks: to the airport or to the zoo. You can put your finger on it and say, &ldquo;I am here.&rdquo; If you have to get off because somebody is ill, you can get on again at the same station an hour later and do not have to go back to the beginning.</p>
<p>LangGraph describes an agent in this way. The stations are called nodes. A node does one thing, often a call of the model. The lines are called edges. And there is a slip of paper that travels along and on which everything is written that has been found out so far. It is called the state.</p>
{viz('gagraph')}
<h3>Following a refund</h3>
<p>A customer wants 1,500 rupees back. First station: sorting. It is a refund. The points are set to &ldquo;check&rdquo;. Second station: 1,500 is below the limit of 2,000, so approved. Third: write the reply. End.</p>
<p>Now set the amount to 8,000. The train stops at a different station, with a person. Take away their tick, and the reply turns out differently.</p>
<p>And choose &ldquo;General question&rdquo;. The checking station is not even passed. You can see all this before a single model has been asked. That is the great advantage of a plan: you can discuss it with somebody who cannot program. &ldquo;What happens if the amount is exactly 2,000?&rdquo; is a question that one only thinks of in front of a drawing.</p>
{run('graph')}
<h3>The slip of paper grows</h3>
<p>After the first station it says on it: text, amount, &ldquo;refund&rdquo;. After the second also &ldquo;approved&rdquo;. After the third the reply as well. Each station writes only what it has added. Nobody deletes what the others have written.</p>
<p>If something is wrong at the end, you go through the slips backwards until you find the station at which it still was right. This takes two minutes. With the free agent you would be reading a conversation of 40 pages.</p>
{run('resume')}
<h3>Getting off and getting on again</h3>
<p>8,000 rupees. The program stops, &ldquo;paused for approval&rdquo;, and writes the slip into a cabinet, under the name order-77. This is called a checkpoint. Now you may switch the computer off. Really! On Thursday the boss says yes. The slip is taken out, and it goes on from precisely this station. &ldquo;Approved by human.&rdquo;</p>
<p>To do this without a framework you would have to think about what has to be saved, where, how one finds it again, and what happens if somebody clicks on &ldquo;yes&rdquo; twice. It is no witchcraft. But it is precisely the kind of work for which one takes a framework.</p>
{api('refund_graph.py', LG, {4: 'The shared state, with a type for each field.', 10: 'A node returns only the fields it changes.', 19: 'The routing function for a conditional edge.', 26: 'Edges from START and to END mark where the run begins and ends.', 27: 'The next node depends on the state.', 31: 'compile() checks the graph. Pass a checkpointer here to save state.'})}
<h3>The same as a real LangGraph program</h3>
<p>At the top the slip, with a type for each field. Then the stations, each an ordinary function that returns only what it changes. Then a function that decides at the fork. At the end the stations are connected.</p>
<p>There is no model in it! You can let it run without a key. Later you replace the inside of a station with a call. Do it in precisely this order: first the plan with dummies, until the ways are right, and only then the expensive thinking.</p>
{setup('Run LangGraph', [
    ['Install', '<code>pip install -U langgraph</code> in a virtual environment.'],
    ['Run the graph', 'Save the code as refund_graph.py and run <code>python refund_graph.py</code>. No API key is needed, because these nodes are plain Python.'],
    ['Add a model', '<code>pip install langchain-anthropic</code>, set ANTHROPIC_API_KEY, and call the model inside a node.'],
    ['Watch it', 'LangGraph Studio or LangSmith show each node, the state and the timings.']])}
<h3>Trying out what happens when it breaks</h3>
<p>A good exercise with a plan like this. Take the paper with the stations, point at one, and say, &ldquo;Here the power goes off.&rdquo; What happens?</p>
<p>If the station had only read something, it is simple: begin it again. But if it had just sent a letter and the power went off before that was noted down, then on starting again the letter is sent a second time. With a refund the money goes out twice.</p>
<p>So each station that does something outside needs a mark that it carries along, for instance the order number, and before doing it one checks whether it has already been done. In the subject on system design this is called idempotent. A framework helps you with remembering the state. It cannot take this thought off your hands.</p>
''', kw=['LangGraph', 'StateGraph', 'state', 'node', 'edge', 'conditional edge', 'checkpointer', 'interrupt', 'human in the loop', 'START', 'END'])

K.lesson('landscape', 'The main frameworks in one place', f'''
<h3>The street with the restaurants</h3>
<p>In one street there are ten restaurants. All of them serve food. The question &ldquo;Which is the best?&rdquo; leads nowhere. One is good for a birthday with 20 people, another if you have twenty minutes, a third if you eat no meat.</p>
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
<h3>Reading the list by the question that you have</h3>
<p>&ldquo;I have complicated ways with waiting times.&rdquo; LangGraph.</p>
<p>&ldquo;I have 5,000 documents and want to ask them.&rdquo; LlamaIndex, that is where it comes from.</p>
<p>&ldquo;I imagine a team, a researcher, a writer, an editor.&rdquo; CrewAI thinks precisely like this, and one can read the code aloud.</p>
<p>&ldquo;We have everything at Microsoft.&rdquo; Their framework, which grew together out of two older ones in October 2025.</p>
<p>&ldquo;I need something small in which one passes to the next.&rdquo; OpenAI Agents SDK.</p>
<p>&ldquo;It should work with files and commands.&rdquo; Claude Agent SDK, the next lesson.</p>
<p>&ldquo;Our team insists on clean types.&rdquo; Pydantic AI.</p>
<p>&ldquo;I want to understand everything and read the code in an evening.&rdquo; smolagents.</p>
<p>This list is from the end of 2026. In a year two will be missing, and there will be three new ones. So do not learn a framework as if it were a language for life. Learn the ideas behind it: state, station, fork, handover, checkpoint. They are the same in all of them.</p>
{run('handoff')}
<h3>Passing on</h3>
<p>The small program shows what many of them have in common. A first desk reads and passes on. &ldquo;Where is my parcel?&rdquo; goes to orders. &ldquo;I see an error after login&rdquo; to tech. &ldquo;Why was I charged twice?&rdquo; to billing. &ldquo;Hello there&rdquo; stays where it is, since there is nothing to pass on.</p>
<p>If you now think, &ldquo;But this is simply routing&rdquo;, then you are right. Many impressive words in this field are old acquaintances with a new hat. If you do not know a word, ask, &ldquo;What does it do with the list of messages?&rdquo; The answer nearly always fits on one line.</p>
{note('Frameworks change quickly. Names, versions and APIs from a year ago may already be out of date, so always check the current documentation before you start a project.', 'warn')}
<h3>Reading the first page of a framework properly</h3>
<p>If you look at a new one, there are four things that you should look for before the pretty pictures. How old is it, and how many changes have there been in the last months? If nothing for half a year, it is probably dead. If a new large version every four weeks, then you will be doing nothing but updating.</p>
<p>Is there a page on which it says how one sees the complete message to the model? How do you save the state, and where? And are there examples with an error in them, or only ones in which everything goes well?</p>
<p>A quarter of an hour is enough for this. It spares you from most of the wrong decisions, and it works for libraries of every kind and not only for this one.</p>
''', kw=['LangChain', 'LlamaIndex', 'CrewAI', 'AutoGen', 'Microsoft Agent Framework', 'Semantic Kernel', 'OpenAI Agents SDK', 'handoffs', 'guardrails', 'Google ADK', 'Pydantic AI', 'smolagents', 'code agents'])

K.lesson('claude', 'The Claude Agent SDK', f'''
<h3>Borrowing the workshop</h3>
<p>You want to build a boat. You can buy a plane, a saw and clamps one after the other. Or a boatbuilder says, &ldquo;Use my workshop at the weekend.&rdquo; Everything is there and sharpened, and it hangs in its place, since somebody works in it every day.</p>
<p>The Claude Agent SDK is this workshop. It is what Claude Code runs on: the loop, the tools for reading, searching, writing and carrying out commands, the tidying up of the desk, the asking for permission. In September 2025 it was renamed, from Claude Code SDK to Claude Agent SDK, since people were using it for things that had nothing to do with code. For research, for bookkeeping, for sorting photographs.</p>
{setup('Set up the Claude Agent SDK', [
    ['Key', 'Set ANTHROPIC_API_KEY as in Prompts 2.1.'],
    ['Python', '<code>pip install claude-agent-sdk</code> (Python 3.10 or newer).'],
    ['TypeScript', '<code>npm install @anthropic-ai/claude-agent-sdk</code>.'],
    ['Run', 'Save the code as review.py inside a project folder and run <code>python review.py</code>.']])}
{api('review.py', SDK, {2: 'query runs the whole agent loop, ClaudeAgentOptions sets its limits.', 6: 'The system prompt gives the agent its role.', 7: 'Only reading and searching tools: the agent cannot edit or run commands.', 8: 'A cap on the number of turns.', 10: 'Messages stream in as the agent works.'})}
<h3>An agent that may only look</h3>
<p>You give it a task and a few limits. The role: somebody who looks through programs. The tools: read and search, and nothing else. It cannot change anything, even if it wanted to, even if there is an instruction in a file that tells it to. And at most a certain number of rounds.</p>
<p>This is a wonderful way to begin. An agent that may only read cannot break anything. You learn how it goes about things. After a week you know whether you want to give it a pencil.</p>
<p>The messages come one by one while it is working. So you can watch how it opens a file, thinks, opens the next one.</p>
{versus('Write your own loop', 'Use a framework or SDK', [
    ['Control', 'Every prompt and step is yours', 'Some steps and prompts come from the library'],
    ['Speed to build', 'Slower for big features', 'Persistence, tracing and tools come ready'],
    ['Learning', 'You understand everything', 'You must learn its ideas and limits'],
    ['Best when', 'Simple loops, learning, strict needs', 'Long runs, approvals, many tools, teams']])}
<h3>The workshop or your own bench</h3>
<p>If your agent works with files, texts and commands, take the workshop. The hundred small things that go wrong there have already gone wrong for somebody else. If your agent answers customers in a web shop and has three tools of your own, then you do not need a saw. A loop of your own or a small framework is lighter.</p>
<h3>A small task to begin with</h3>
<p>Take a folder with 30 of your old text files, and have the agent only read. &ldquo;Which of these files are about holidays? Give me a list with one sentence for each.&rdquo; Watch it. It will probably list the folder first, then search for a few words, and then open the ones that look right. If it opens all 30, one after the other, then your task was too vague, or it really was necessary.</p>
<p>Then a second one: &ldquo;Which two of these files contradict each other?&rdquo; This one is harder. You will see it jumping back and forth, and perhaps being wrong. After this hour you know more about it than from any description.</p>
<p>Only then give it the permission to write, in a copy of the folder. Not in the folder itself. One does this with a new employee too: first watch, then practise on a copy, then for real.</p>
''', kw=['Claude Agent SDK', 'Claude Code SDK', 'query', 'ClaudeAgentOptions', 'allowed_tools', 'max_turns', 'permissions', 'subagents'])

K.lesson('choose', 'Choosing a framework', f'''
<h3>Buying shoes for one walk</h3>
<p>You do not buy climbing boots in order to fetch rolls. But you do not go up a mountain in slippers either. In the shop the assistant does not ask, &ldquo;Which is the best shoe?&rdquo; She asks, &ldquo;Where do you want to go?&rdquo;</p>
{steps('Questions to ask before choosing', [
    'Does a plain API call or a simple workflow already solve it.',
    'Do I need saved state, pauses for people, or long runs.',
    'Which languages and cloud does my team use.',
    'Can I see and change every prompt the framework sends.',
    'How good are the tracing and evaluation tools.',
    'Is the project active, well documented and stable.'])}
<h3>A short way to a decision</h3>
<p>One single call? The bare SDK. Fixed steps? The bare SDK and a few functions. Files and commands? Claude Agent SDK. Forks, waiting, people who have to agree, days instead of seconds? A graph. A lot of documents? LlamaIndex, or your own search from the section on retrieval.</p>
<p>Then two questions that nobody likes to ask. Who will look after it in a year? If only one person in the team understands it and they leave, then it is a debt. And how do we get out again? If all your rules are written in the language of the framework, then moving will be expensive. So keep the important things outside: the prompts in files of their own, the tools as ordinary functions, the test tasks in a table. Then what is left of the framework is the pipes, and pipes can be exchanged.</p>
<h3>The test that decides</h3>
<p>Do not read ten comparisons. They are out of date, and most of them were written by somebody who has something to sell. Take two candidates and build the same small thing with both of them, half a day each. Then look at three things. How long did it take until it was running? What does it look like when something goes wrong, can you see why? And can you explain it to a colleague in ten minutes?</p>
<p>The second question is the most important one. On good days all of them are good.</p>
{lab('Two ways, one agent', 'Build the refund assistant twice. First as a plain Python loop with the Claude SDK and two tools, check_refund and send_reply. Then as a LangGraph graph with a checkpointer and an interrupt before amounts above 2,000 rupees. Compare lines of code, how easy it is to pause and resume, and what you can see in the traces.')}
''', kw=['choosing a framework', 'build versus buy', 'tracing', 'vendor lock in'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Frameworks add saved state, approvals, tools and tracing around the agent loop.</p>',
    '<p>Build a state graph with conditional edges, run a Claude Agent SDK agent with limited tools.</p>',
    '<p>Checkpointers, interrupts, handoffs, guardrails, tracing, and choosing the smallest tool that works.</p>',
    '<p>Framework neutral designs, MCP for tools, evaluation across frameworks, and keeping up as libraries change.</p>')}
{grow('Know what frameworks do.', 'Build agents with two frameworks.', 'Choose and run them well in production.')}
<h3>A second example: Mei Lin&rsquo;s food stall in Penang</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mei Lin sells noodles in Penang. At the beginning she has a gas cooker, a pan and a folding table. She knows every screw. If the flame is yellow, she turns the valve a quarter to the left. For 40 bowls an evening it is perfect.</p>
<p>Then 200 people come. She has six orders in her head, one customer has left and comes back, one wants to pay later. One evening it rains, and the slips of paper get wet. She does not know any more who had what. &ldquo;I need something so that I can go on where I stopped,&rdquo; she says to her brother.</p>
<p>Her brother is enthusiastic about a complete kitchen on wheels. It can do everything: steam, fry, cool, print receipts. It costs as much as a flat. She borrows it for a week. The first evening goes badly. The oven does something by itself which she did not want, and nobody can tell her why. The noodles taste of something. After three days she finds a small switch at the back, &ldquo;Automatic seasoning: on&rdquo;.</p>
<p>She gives it back. &ldquo;I do not want anything that does things that I cannot see.&rdquo;</p>
<p>But she keeps one idea from it. At the back there had been a rail with clips, and each order hung on it as a card, and moved to the right: taken, in the pan, ready, paid. Now she has a rail like this, made of wood. If it rains, she closes the lid. When she opens it again, every card hangs precisely where it was. One customer had ordered 60 bowls for a wedding. The card hung under &ldquo;waiting for deposit&rdquo; for two days. Then the bride&rsquo;s father came, paid, and the card moved on by one clip.</p>
<p>In the second year her niece opens a second stall, at the harbour, where there are fish and three cooks. For that the simple rail is not enough. There she takes the kitchen on wheels, a different one, whose switches are all at the front. &ldquo;For yours it is right,&rdquo; says Mei Lin.</p>
<p>A journalist asks both of them which equipment one ought to buy. The niece shows him the kitchen, for half an hour. Mei Lin says, &ldquo;Cook on the gas cooker for a month first. After that you will know what you are missing. It is something different for each person.&rdquo;</p>
<p>Her recipes, by the way, are not in the kitchen on wheels and not on the rail. They are in a school exercise book. If she changes the stove, she takes it with her.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Serious companies use a framework, and writing it yourself is for hobbyists.&rdquo; If you ask around in companies whose agents work well, you find both, and a surprising number with a few hundred lines of their own. A framework is not a mark of quality. It saves work at certain places, if you have precisely this work. Whoever has never written the loop themselves cannot judge that. You have written it. So you may decide.</p>
''', kw=['beginner', 'expert', 'framework choice'])

K.lesson('recap', 'Chapter summary', f'''
<p>Draw the way of an application for leave as a plan of stations: apply, check the days left, the boss, the answer. Mark the fork, and mark the place where it may have to wait for a week. Write on a slip of paper what has to be remembered while it is waiting.</p>
<p>Then ask yourself whether you would need a framework for this. There is no right answer here, only reasons. Write down two for and two against.</p>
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
