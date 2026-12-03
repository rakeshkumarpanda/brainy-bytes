# Agents 1.3: multi agent systems and memory. Checked against Anthropic's "How we built our multi-agent research system"
# (June 2025: a Claude Opus 4 lead with Claude Sonnet 4 subagents beat single agent Claude Opus 4 by 90.2% on an
# internal research evaluation, agents use about 4 times the tokens of chat and multi agent systems about 15 times,
# less suited to tasks that need shared context such as most coding), Du et al. 2023 (multiagent debate), Sumers et al.
# 2023 (CoALA: working, episodic, semantic and procedural memory for language agents), Packer et al. 2023 (MemGPT),
# Google's Agent2Agent protocol announcement (April 2025), and the OpenAI Agents SDK documentation (handoffs).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-multi')
K = Kit()

K.code('compact', r'''
# Compaction: when the history is too long, replace the oldest turns with a summary
def summarise(turns):                    # stand in for a model call that writes a short summary
    return "summary of " + ", ".join(t.split(":")[0] for t in turns)

def compact(history, limit_chars, keep_recent):
    size = sum(len(t) for t in history)
    if size <= limit_chars or len(history) <= keep_recent:
        return history
    old, recent = history[:-keep_recent], history[-keep_recent:]
    return [summarise(old)] + recent

history = [f"turn{i}: " + "x" * 40 for i in range(1, 8)]
print("before:", len(history), "turns,", sum(len(t) for t in history), "characters")
after = compact(history, limit_chars=200, keep_recent=2)
for t in after:
    print("  ", t[:60])
''')

K.code('memory', r'''
# Long term memory: save facts with tags, recall the ones that match the new request
memory = []

def remember(fact, tags):
    memory.append({"fact": fact, "tags": set(tags)})

def recall(request, k=2):
    words = set(request.lower().replace("?", "").split())
    scored = sorted(memory, key=lambda m: -len(m["tags"] & words))
    return [m["fact"] for m in scored[:k] if m["tags"] & words]

remember("Asha prefers vegetarian food", ["food", "restaurant", "dinner"])
remember("Asha's flights must be after 9 am", ["flight", "travel", "morning"])
remember("Asha lives in Pune", ["home", "city", "travel"])

print(recall("book a dinner restaurant for Friday"))
print(recall("find a flight to Delhi for travel next week"))
''')

K.code('budget', r'''
# Multi agent systems spend more tokens: a rough comparison
chat = 3_000                          # tokens for a normal chat exchange
single_agent = 4 * chat               # about 4 times a chat (Anthropic, 2025)
multi_agent = 15 * chat               # about 15 times a chat
price = 10 / 1_000_000                # dollars per token, a mid range model
for name, t in [("chat", chat), ("single agent", single_agent), ("multi agent", multi_agent)]:
    print(f"{name:13s} {t:7,d} tokens  about ${t * price:.3f}")
''')

LEAD = '''import asyncio, json
import anthropic

client = anthropic.AsyncAnthropic()

async def subagent(task):
    reply = await client.messages.create(
        model="claude-sonnet-5-5", max_tokens=1500,
        system="You are a research subagent. Do only your task. Return short findings with sources.",
        messages=[{"role": "user", "content": task}])
    return reply.content[0].text

async def lead(question):
    plan = await client.messages.create(
        model="claude-opus-5-5", max_tokens=1000,
        output_config={"format": {"type": "json_schema", "schema": {
            "type": "object", "properties": {"tasks": {"type": "array", "items": {"type": "string"}}},
            "required": ["tasks"], "additionalProperties": False}}},
        messages=[{"role": "user", "content": f"Split this research question into 2 to 4 independent tasks: {question}"}])
    tasks = json.loads(plan.content[0].text)["tasks"]
    findings = await asyncio.gather(*(subagent(t) for t in tasks))      # subagents run in parallel
    final = await client.messages.create(
        model="claude-opus-5-5", max_tokens=2000,
        messages=[{"role": "user", "content": "Combine these findings into one answer with sources:\\n\\n"
                   + "\\n\\n".join(findings)}])
    return final.content[0].text

print(asyncio.run(lead("How are Indian cities adopting electric buses?")))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why use several agents', f'''
{talk('One agent holds everything in one context window. For a big research question, that window fills with search results from many directions and the agent loses focus. A multi agent system splits the work. A lead agent plans, starts several subagents that each explore one direction in their own fresh context, and combines what they bring back. In June 2025 Anthropic described their research system built this way: a Claude Opus 4 lead with Claude Sonnet 4 subagents beat a single Claude Opus 4 agent by 90.2 percent on their internal research evaluation. The price was tokens. They measured agents using about 4 times the tokens of a chat, and multi agent systems about 15 times. So multi agent designs fit valuable, broad tasks that split into independent parts, and not tightly linked work such as most coding, where every part needs the same shared context.')}
{wwh('A multi agent system splits a task between several model instances, usually a lead that plans and subagents that each handle a part in their own context.',
     'Broad tasks overflow one context window. Separate contexts let many directions be explored in parallel and keep each agent focused.',
     'A lead breaks the task into independent subtasks, starts subagents with clear instructions and limits, gathers their short reports and writes the final result.')}
{run('budget')}
{scene('a group project', '<p>For a project on rivers of India, one student researches the Ganga, one the Godavari, one the Narmada, and the group leader stitches the report together. It is faster and deeper than one student doing everything, but it needs a clear plan, and it would be silly for a two line answer.</p>')}
''', kw=['multi agent system', 'lead agent', 'subagents', 'separate contexts', 'token cost', 'research agent'])

K.lesson('shapes', 'Ways to organise agents', f'''
{talk('Multi agent systems come in a few shapes. In the orchestrator, or supervisor, shape a lead plans and subagents report back. It is the most common and the easiest to control. A hierarchy adds middle managers for very large jobs. In a handoff shape, agents pass the conversation to each other: a triage agent hands a billing question to the billing agent, as in the OpenAI Agents SDK. In debate, several agents answer, criticise each other’s answers and refine them. Du and colleagues reported better factual accuracy and reasoning this way in 2023. Agents built by different companies can talk through open protocols such as Google’s Agent2Agent, announced in April 2025, while MCP, in the next chapter, connects agents to tools.')}
{table(['Shape', 'How it works', 'Good for'], [
    ['Orchestrator and subagents', 'A lead plans, subagents work in parallel and report', 'Research, large analyses'],
    ['Hierarchy', 'Leads of leads, for very big jobs', 'Large projects with many parts'],
    ['Handoffs', 'One agent passes the conversation to a specialist', 'Customer service triage'],
    ['Debate', 'Agents answer, criticise and refine', 'Hard reasoning, fact checking'],
    ['Agent to agent protocol', 'Agents from different vendors exchange tasks', 'Cross company workflows']])}
{api('research_lead.py', LEAD, {6: 'A subagent: one task, its own context, a short report.', 16: 'The lead plans subtasks as structured output.', 22: 'Subagents run at the same time.', 24: 'The lead combines the findings.'})}
''', kw=['orchestrator', 'supervisor', 'hierarchy', 'handoffs', 'debate', 'Agent2Agent', 'A2A', 'OpenAI Agents SDK'])

K.lesson('pitfalls', 'What goes wrong with many agents', f'''
{talk('More agents means more ways to fail. Subagents may duplicate each other’s work if the lead’s instructions are vague, so every subtask needs a clear goal, an output format, the tools to use and where its boundaries are. Early versions of Anthropic’s system spawned 50 subagents for simple questions, so they taught the lead to scale effort to the question: a simple fact needs one agent and a few tool calls, a broad comparison needs several. Errors also pass between agents: a wrong finding from one subagent can poison the final report. And debugging is harder, so log every agent’s inputs, tool calls and outputs, and trace them together.')}
{steps('A good subagent brief', [
    'The goal of this subtask in one sentence.',
    'What to return: format and length.',
    'Which tools and sources to use.',
    'What is out of scope, so it does not overlap other subagents.',
    'A limit on tool calls or time.'])}
{note('Match effort to the task. A simple question should not start ten subagents. Give the lead explicit rules, such as “1 agent for simple facts, 2 to 4 for comparisons, more only for broad research”.', 'tip')}
''', kw=['duplicate work', 'subagent brief', 'effort scaling', 'error propagation', 'tracing', 'observability'])

K.lesson('memory', 'Memory: short term and long term', f'''
{talk('A model remembers nothing between calls. Everything it knows about the conversation is in the context window, which is its short term or working memory. Long conversations and long agent runs fill that window. Compaction keeps them going: the oldest turns are replaced by a short summary while recent turns stay word for word. The animation shows a window filling and compacting. Long term memory lives outside the model, in files or a database, and lasts across sessions. The CoALA paper by Sumers and colleagues in 2023 names three kinds: episodic memory of past events, semantic memory of facts such as “Asha prefers vegetarian food”, and procedural memory of how to do things, such as instructions and tools. MemGPT, from Packer and colleagues, treated the context like computer memory, moving information in and out as needed.')}
{viz('gamemory')}
{run('compact')}
{run('memory')}
''', kw=['memory', 'short term memory', 'context window', 'compaction', 'summarisation', 'long term memory', 'episodic', 'semantic', 'procedural', 'CoALA', 'MemGPT'])

K.lesson('memrisk', 'Using memory well and safely', f'''
{talk('Memory makes assistants feel personal, but it brings new problems. Facts go stale: an address saved last year may be wrong now, so store dates and let users correct or delete memories. Memory can be poisoned: if an agent saves text from a web page into memory, hidden instructions can come back in every future session. Private information must be protected, with clear rules about what is stored, who can see it, and how long it is kept, following laws such as India’s Digital Personal Data Protection Act. And more memory is not always better: recalling irrelevant memories clutters the context. Save only what will help later, and recall only what matches the task.')}
{table(['Risk', 'Example', 'Defence'], [
    ['Stale facts', 'An old address used for a delivery', 'Dates on memories, user can edit and delete'],
    ['Memory poisoning', 'A web page’s hidden instruction saved as a “fact”', 'Save only from trusted sources, review writes'],
    ['Privacy', 'Health details kept forever', 'Consent, minimal storage, retention limits'],
    ['Clutter', 'Twenty unrelated memories in every prompt', 'Recall by relevance, keep memories short']])}
{lab('A remembering assistant', 'Write a small chat loop that saves any sentence starting with “Remember that” into a JSON file with the date. On each new message, recall up to two saved facts whose words overlap the message and add them to the prompt. Restart the program and check the assistant still knows your favourite colour.')}
''', kw=['memory poisoning', 'stale memory', 'privacy', 'DPDP Act', 'retention', 'relevance'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that models forget between calls and that several agents can share a job. A student builds a lead with parallel subagents and a simple long term memory. A professional writes precise subagent briefs, scales effort to the task, compacts context and traces every agent. An expert designs multi agent systems with evaluation of the whole and the parts, memory with governance, and cross vendor agent protocols.')}
{ladder(
    '<p>Models forget between calls. Big jobs can be split between several agents.</p>',
    '<p>Lead and subagents with parallel calls, compaction of long histories, a simple memory store.</p>',
    '<p>Clear subagent briefs, effort scaling, tracing across agents, memory with dates, consent and deletion.</p>',
    '<p>Hierarchies and debate, end to end and per agent evaluation, memory governance, and agent to agent protocols.</p>')}
{grow('Understand agents and memory.', 'Build a lead with subagents and memory.', 'Run reliable, governed multi agent systems.')}
''', kw=['beginner', 'expert', 'governance'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Multi agent</b>: a lead plans, subagents explore in their own contexts, the lead combines. Big gains on broad research (90.2% in Anthropic’s evaluation), about 15 times chat tokens.',
    '<b>Shapes</b>: orchestrator, hierarchy, handoffs, debate. A2A between vendors, MCP to tools.',
    '<b>Pitfalls</b>: vague briefs, too many agents, error passing, hard debugging. Brief well, scale effort, trace.',
    '<b>Memory</b>: context is working memory. Compaction summarises old turns. Long term: episodic, semantic, procedural (CoALA).',
    '<b>Safe memory</b>: dates, edit and delete, no poisoning from untrusted text, privacy rules, recall by relevance.'],
    'Agents 2.1: the Model Context Protocol, the standard way to plug tools into AI apps.')}
{files('Two tasks: compact a long history and recall memories by tag overlap.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a lead agent do?', ['Only runs tools', 'Plans the work, starts subagents and combines their results', 'Stores files', 'Nothing'], 1, 'Orchestrates.', 'Subagents do the parts.')
K.quiz('e', 'Where is an agent’s short term memory?', ['On a hard disk', 'In the context window', 'In the GPU fan', 'Nowhere'], 1, 'Working memory.', 'The model sees only what is in the window.')
K.quiz('e', 'Compaction means', ['Deleting the model', 'Replacing old turns with a short summary', 'Compressing images', 'Adding more turns'], 1, 'Summarise old parts.', 'Recent turns stay word for word.')
K.quiz('m', 'Why do subagents help on broad research?', ['They are free', 'Each explores one direction in its own fresh context, in parallel', 'They share one context', 'They never fail'], 1, 'Separate contexts.', 'The lead stays focused.')
K.quiz('m', 'About how many times the tokens of a chat did Anthropic measure for multi agent systems?', ['1', '4', '15', '100'], 2, 'Costly.', 'Single agents used about 4 times.')
K.quiz('m', 'Semantic memory stores', ['How to ride a bicycle', 'Facts such as preferences', 'Exact past conversations only', 'Images'], 1, 'Facts.', 'Episodic stores events, procedural stores how to do things.')
K.quiz('m', 'In a handoff design', ['All agents work at once', 'One agent passes the conversation to a specialist agent', 'Agents debate', 'No agents'], 1, 'Pass the baton.', 'Common in customer service triage.')
K.quiz('h', 'Which task fits multi agent design worst?', ['Broad market research', 'Tightly linked code changes that need one shared context', 'Comparing ten companies', 'Literature review'], 1, 'Shared context.', 'Parallel parts must be independent.')
K.quiz('h', 'Memory poisoning is', ['A slow disk', 'Untrusted text saved to memory that injects instructions in later sessions', 'Too few memories', 'A GPU error'], 1, 'Persistent injection.', 'Save only from trusted sources.')
K.quiz('h', 'Early research agents spawned 50 subagents for simple questions. The fix was', ['More subagents', 'Teaching the lead to scale effort to the question', 'Removing the lead', 'Bigger windows'], 1, 'Effort scaling.', 'Simple facts need one agent.')
K.quiz('x', 'Interview: design memory for a travel assistant used over months. Key points?', ['Store everything forever', 'Short facts with dates and sources, user view, edit and delete, recall by relevance, no saving of untrusted web text, privacy rules', 'No memory', 'Only the last message'], 1, 'Useful and safe memory.', 'Freshness, control, relevance and safety.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A chat costs 3,000 tokens. A multi agent run uses about 15 times that. Tokens?', '45000', 'Multiply.', ['3,000.', '&times; 15.', eq('45,000 tokens')], check=45000)
K.calc('e', 'A context window holds 10,000 tokens. The system prompt uses 800 and each turn 1,500. How many full turns fit?', '6', 'Room left over turn size, rounded down.', ['Room: 10,000 &minus; 800 = 9,200.', '9,200 / 1,500 = 6.13.', eq('6 turns')], check=6)
K.calc('m', 'Four subagents take 20, 35, 25 and 30 seconds in parallel, then the lead takes 15 seconds to combine. Total seconds?', '50', 'Slowest subagent plus the lead.', ['Parallel part: the slowest, 35.', 'Plus 15.', eq('50 seconds')], check=50)
K.calc('m', 'The same four run one after another, plus the 15 second lead. Total seconds?', '125', 'Add all.', ['20 + 35 + 25 + 30 = 110.', '+ 15.', eq('125 seconds')], check=125)
K.calc('h', '8 turns of 1,500 tokens are compacted: all but the last 2 become a 600 token summary. Tokens saved?', '8400', 'Old size minus summary.', ['Old turns: 6 &times; 1,500 = 9,000.', 'Replaced by 600.', eq('9,000 &minus; 600 = 8,400 tokens')], check=8400)
K.calc('h', 'A multi agent run uses 45,000 tokens at 10 dollars per million. It solves 90% of tasks, a single agent run uses 12,000 tokens and solves 60%. Cost per solved task for the multi agent system in dollars? Give 3 decimals.', '0.5', 'Cost over success rate.', ['Cost per run: 45,000 &times; 10 / 10<sup>6</sup> = 0.45.', 'Divide by 0.9.', eq('0.500 dollars')], check=0.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('compact', 'e', 'Compact a history',
         '<p>Write <code>compact(turns, limit, keep)</code>. turns is a list of token counts per turn. If the total is at most limit, or there are at most keep turns, return turns unchanged. Otherwise replace all but the last keep turns with one summary of 600 tokens and return the new list, summary first.</p>',
         '''
def compact(turns, limit, keep):
    # your code here
    pass
''', [('compact([1500] * 8, 10000, 2)', [600, 1500, 1500]), ('compact([1000, 1000], 10000, 2)', [1000, 1000]), ('compact([5000, 6000], 10000, 2)', [5000, 6000]), ('compact([4000, 4000, 4000], 10000, 1)', [600, 4000])],
         '''
def compact(turns, limit, keep):
    if sum(turns) <= limit or len(turns) <= keep:
        return turns
    return [600] + turns[-keep:]
''', 'Check the two easy cases first, then build the new list.', '<p>Real compaction writes a summary with a model. Here we only count tokens.</p>')
K.assign('recall', 'm', 'Recall memories by tags',
         '<p>Write <code>recall(memories, request, k)</code>. memories is a list of [fact, tags]. Split request into lower case words (remove "?" and "."). Score each memory by how many of its tags are in those words. Return up to k facts with score above 0, highest score first, keeping the original order on ties.</p>',
         '''
def recall(memories, request, k):
    # your code here
    pass
''', [('recall([["veg food", ["food", "dinner"]], ["after 9 am", ["flight"]]], "Book dinner food.", 2)', ['veg food']), ('recall([["a", ["x"]], ["b", ["x", "y"]]], "x y", 1)', ['b']), ('recall([["a", ["x"]]], "nothing", 3)', [])],
         '''
def recall(memories, request, k):
    words = set(request.lower().replace("?", "").replace(".", "").split())
    scored = [(len(set(tags) & words), i, fact) for i, (fact, tags) in enumerate(memories)]
    scored = [s for s in scored if s[0] > 0]
    scored.sort(key=lambda s: (-s[0], s[1]))
    return [fact for _, _, fact in scored[:k]]
''', 'Score with set intersection, keep the index for stable ties, then sort.', '<p>Vector stores do the same job by meaning instead of tags.</p>')

K.must('Multi agent', 'Lead plans, subagents work in fresh contexts in parallel, lead combines. Anthropic 2025: +90.2% on research evaluation, about 15 times chat tokens (single agent about 4 times).')
K.must('Shapes', 'Orchestrator or supervisor, hierarchy, handoffs (OpenAI Agents SDK), debate (Du 2023). A2A protocol between agents, MCP to tools.')
K.must('Pitfalls', 'Vague briefs cause duplication, too many agents for simple tasks, errors pass along. Brief: goal, output, tools, scope, limit. Trace everything.')
K.must('Memory', 'Context = working memory. Compaction summarises old turns. Long term: episodic, semantic, procedural (CoALA 2023). MemGPT moves data in and out.')
K.must('Safe memory', 'Dates and sources, user edit and delete, no saving untrusted text (poisoning), privacy and retention rules, recall by relevance.')

T = K.topic(
    slug='ga-multi', topic='ga-multi', step=(1, 'How agents think and act', 'ga-a1', 'The agent loop, workflow patterns, and multi agent systems with memory.', 'Agents and MCP'),
    title='Multi agent systems and memory', short='Multi agent and memory', badge='1.3', minutes=50,
    lead='When several agents beat one, the shapes multi agent systems take, a lead with parallel subagents, what goes wrong, and memory: a context window that fills and compacts, long term memory and how to keep it safe.',
    desc='multi agent system, lead agent, subagents, orchestrator, supervisor, handoffs, debate, Agent2Agent, A2A, token cost, effort scaling, memory, context window, compaction, long term memory, episodic, semantic, procedural, CoALA, MemGPT, memory poisoning, privacy',
    summary='Lead and subagent systems, handoffs and debate, compaction and long term memory, and memory safety.',
    keywords=['multi agent', 'subagents', 'agent memory', 'compaction', 'A2A'],
    recap='<p>Split broad work between focused agents only when it pays for the extra tokens, and give agents memory that is relevant, fresh, private and safe.</p>',
    added='2026-12-02')
