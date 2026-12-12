# Agent design 1.1: context engineering. Checked against Anthropic's "Effective context engineering for AI agents"
# (29 September 2025: context rot, the attention budget, system prompts at the right altitude, just in time retrieval
# with lightweight references, compaction, structured note taking, sub-agents returning condensed summaries of about
# 1,000 to 2,000 tokens, tool result clearing as the lightest compaction) and the Claude API context editing page
# (beta header context-management-2025-06-27, strategy clear_tool_uses_20250919 with trigger default 100,000 input
# tokens, keep default 3 tool uses, clear_at_least, exclude_tools, clear_tool_inputs; clearing invalidates the prompt
# cache; server side compaction is the primary strategy for long conversations).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-context')
K = Kit()

K.code('clear', r'''
# Tool result clearing: once the context passes a trigger, replace old tool results with a short placeholder.
history = [("user", "Find why the build fails", 40)]
for i in range(1, 9):
    history.append(("tool_use", "read_file part " + str(i), 30))
    history.append(("tool_result", "file text part " + str(i), 6000))

def tokens(h):
    return sum(size for _, _, size in h)

def clear_old(h, trigger, keep):
    if tokens(h) <= trigger:
        return h
    results = [i for i, (kind, _, _) in enumerate(h) if kind == "tool_result"]
    for i in results[:-keep]:
        h[i] = ("tool_result", "[cleared to save space]", 8)
    return h

print("before:", tokens(history), "tokens")
history = clear_old(history, trigger=30000, keep=3)
print("after: ", tokens(history), "tokens")
print([text for kind, text, _ in history if kind == "tool_result"])
''')

K.code('jit', r'''
# Just in time retrieval: keep small references in context, load the details only when a step needs them.
FILES = {
    "orders/2026-11.csv": "order_id,amount\n" + "4001,250\n" * 500,      # a big file: 500 rows
    "docs/refunds.md": "Refunds are allowed within 30 days if the item is unused.",
}

context = ["You can read files with head(path, n). Files: " + ", ".join(FILES)]

def head(path, n):
    lines = FILES[path].splitlines()[:n]
    return "\n".join(lines)

context.append(head("docs/refunds.md", 1))          # small and needed now
context.append(head("orders/2026-11.csv", 3))        # only a peek at a big file
print("\n---\n".join(context))
print("characters in context:", sum(len(c) for c in context), "of", sum(len(t) for t in FILES.values()), "available")
''')

API = '''import anthropic

client = anthropic.Anthropic()
reply = client.beta.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=2048,
    betas=["context-management-2025-06-27"],
    tools=tools,                                    # your read_file, search and other tools
    messages=messages,                              # a long agent conversation
    context_management={"edits": [{
        "type": "clear_tool_uses_20250919",
        "trigger": {"type": "input_tokens", "value": 30000},    # start clearing past 30k tokens
        "keep": {"type": "tool_uses", "value": 3},              # keep the 3 newest results
        "clear_at_least": {"type": "input_tokens", "value": 5000},
        "exclude_tools": ["web_search"],                        # never clear these
    }]},
)'''

TS_NOTES = r'''
// Structured note taking: the agent keeps a small notes file and rebuilds its context from it after a reset.
type Note = { kind: "decision" | "todo" | "fact"; text: string };
const notes: Note[] = [];

function remember(kind: Note["kind"], text: string): void {
  notes.push({ kind, text });
}

function freshContext(goal: string): string {
  const pick = (k: Note["kind"]) => notes.filter((n) => n.kind === k).map((n) => "- " + n.text).join("\n");
  return `Goal: ${goal}\nDecisions:\n${pick("decision")}\nOpen tasks:\n${pick("todo")}\nFacts:\n${pick("fact")}`;
}

remember("fact", "Build fails only on Node 20");
remember("decision", "Pin the lockfile, do not upgrade packages");
remember("todo", "Rerun the CI job after the fix");
console.log(freshContext("Fix the failing build"));
console.log("note characters:", freshContext("Fix the failing build").length);
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What the model sees is all it knows', f'''
{talk('Every model call sees only what is in its context window: the system prompt, the tool definitions, the messages so far and every tool result. An agent that runs for many steps fills that window fast. Anthropic’s engineers call the craft of choosing what goes in context engineering. They describe an attention budget: each extra token takes a little of the model’s focus, and as the window fills, the model gets worse at finding the one fact it needs. This drop is called context rot. So more context is not always better. The goal is the smallest set of tokens that lets the model do the next step well. Play the animation and compare the strategies.')}
{wwh('Choosing and managing everything the model sees at each step: prompt, tools, history, results and notes.',
     'Windows are limited, and models recall facts less well as the window fills (context rot). Long agents overflow without care.',
     'Keep prompts clear, load data just in time, clear old tool results, compact long histories, take notes, and use sub-agents for big searches.')}
{scene('the exam desk', '<p>In an open book exam, a student who piles every book and note on the desk wastes time searching. A smart student keeps only the formula sheet and the one chapter needed now, and fetches another book when a question needs it. An agent’s context is that desk.</p>')}
{viz('agcontext')}
''', kw=['context engineering', 'context window', 'attention budget', 'context rot', 'tokens'])

K.lesson('prompt', 'Prompts and tools at the right altitude', f'''
{talk('Start with the parts that are always there. The system prompt should sit at the right altitude: not a brittle list of if this then that rules, and not vague advice like be helpful. Give clear goals, firm rules and good examples, in simple sections. Tool definitions are also context on every call, so keep the tool set small and the descriptions sharp. If two tools overlap, the model wastes attention choosing.')}
{table(['Too low', 'Right altitude', 'Too high'], [
    ['If the user says refund and the date is under 30 days then...', 'You help customers with orders. Refunds follow the policy in refunds.md. Ask before any refund over 2,000 rupees.', 'Be a great support agent.'],
    ['Breaks on every case you did not foresee', 'Gives rules and lets the model use judgement', 'Gives the model nothing to work with']])}
{note('Put long reference material in files the agent can read on demand, not in the system prompt.', 'tip')}
''', kw=['system prompt', 'right altitude', 'tool set', 'examples'])

K.lesson('jit', 'Load just in time', f'''
{talk('Instead of stuffing every document into the prompt, give the agent lightweight references, such as file names, links or saved queries, and tools to fetch details when needed. Claude Code works this way: it reads the first lines of a big file or searches with grep rather than loading the whole thing. The program below keeps a list of file names and only peeks at a large orders file. A mix also works: load a few small, always needed files at the start, such as a project’s CLAUDE dot md, and fetch the rest on demand.')}
{run('jit')}
''', kw=['just in time retrieval', 'references', 'head', 'grep', 'hybrid'])

K.lesson('long', 'Three ways to keep long tasks in budget', f'''
{talk('For tasks that run for hours, Anthropic describes three techniques. Compaction summarises the conversation when it nears the limit and continues from the summary, keeping decisions, open bugs and next steps. The lightest form is tool result clearing: old raw results are replaced by a placeholder, because the model rarely needs a file it read fifty steps ago. Structured note taking means the agent writes a small notes file outside the window and reads it back after a reset. Sub-agents explore in their own clean windows and return short summaries, often one to two thousand tokens, so the lead agent never sees the mess.')}
{run('clear')}
{tsrun('notes_file', TS_NOTES, {2: 'Three kinds of note: decisions, open tasks and facts.', 9: 'Rebuild a small, focused context from the notes.', 14: 'Each note is one line. The file stays tiny.', 18: 'A few hundred characters instead of the whole history.'})}
{versus('Which technique when', ['', 'What it does', 'Best for'], [
    ['Tool result clearing', 'Drops old raw results, keeps the calls', 'Agents that read many files or pages'],
    ['Compaction', 'Summarises the history into a short brief', 'Long conversations near the limit'],
    ['Note taking', 'Writes key facts to a file, reloads later', 'Work spanning sessions or resets'],
    ['Sub-agents', 'Explores in separate windows, returns summaries', 'Big searches and research']],
    'Most long running agents combine two or more.')}
''', kw=['compaction', 'tool result clearing', 'structured note taking', 'sub-agents', 'long horizon'])

K.lesson('api', 'Context editing in the Claude API', f'''
{talk('The Claude API can clear old tool results for you. You add a context management setting with the strategy clear tool uses. Once the prompt passes the trigger, the API replaces the oldest results with placeholder text and keeps the newest few. Clearing changes the start of the prompt, so the prompt cache must be written again. That is why clear at least exists: clear a big chunk at once, so the cache is rebuilt rarely. For whole conversations, the API also offers server side compaction.')}
{sdk('context_editing.py', API, {7: 'Context editing is a beta feature with this header.', 11: 'The strategy that clears old tool results.', 12: 'Start once the prompt passes 30,000 input tokens. The default is 100,000.', 13: 'Keep the 3 newest tool uses. This is also the default.', 14: 'Clear at least 5,000 tokens each time, so cache rebuilds are worth it.', 15: 'Results from these tools are never cleared.'})}
''', kw=['context editing', 'clear_tool_uses', 'trigger', 'keep', 'clear_at_least', 'prompt cache', 'server side compaction'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the model only sees its context. A student writes clear prompts and loads data on demand. A professional sets up clearing, compaction and notes for long agents, and watches token use. An expert measures how each change affects task success, keeps prompt caches warm, and designs whole systems of sub-agents around context.')}
{ladder(
    '<p>The model knows only what is in its window.</p>',
    '<p>Clear prompts, a small tool set, just in time loading.</p>',
    '<p>Clearing, compaction, notes and sub-agents for long tasks.</p>',
    '<p>Measures success against context choices, cache aware design.</p>')}
{grow('Know the window.', 'Keep it lean.', 'Engineer it for long tasks.')}
{lab('Measure a context', 'Pick a long chat you had with an AI assistant. Paste it into a token counter (the provider’s token counting endpoint, or a rough rule of four characters per token). Mark which parts were really needed for the last answer. Then write a five line summary that would let a fresh chat continue, and compare the sizes.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Context engineering</b>: choose the smallest set of tokens that lets the model do the next step well.',
    '<b>Context rot</b>: recall gets worse as the window fills. Attention is a budget.',
    '<b>Always there</b>: system prompt at the right altitude, a small sharp tool set.',
    '<b>On demand</b>: references plus tools, just in time loading.',
    '<b>Long tasks</b>: clear tool results, compact, take notes, use sub-agents. API: clear_tool_uses_20250919.'],
    'Agent design 1.2: memory that lasts between sessions.')}
{files('Two tasks: clear old results, and estimate tokens.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What can a model use when it answers?', ['Everything on the internet', 'Only what is in its context window', 'Your thoughts', 'Yesterday’s chats always'], 1, 'The window.', 'Prompt, tools, messages, results.')
K.quiz('e', 'Context rot means', ['Files getting old', 'Recall gets worse as the window fills', 'The model forgets its name', 'A virus'], 1, 'Too much in the window.', 'Attention is limited.')
K.quiz('e', 'Just in time retrieval keeps in context', ['Every file', 'Small references, with tools to fetch details', 'Nothing', 'Only images'], 1, 'References.', 'Load when needed.')
K.quiz('e', 'Which is the lightest form of compaction?', ['Deleting the system prompt', 'Clearing old tool results', 'Retraining the model', 'Buying more memory'], 1, 'Light.', 'Old raw results go first.')
K.quiz('m', 'A good system prompt is at the right altitude, meaning', ['As long as possible', 'Clear goals and rules without brittle if-then logic or vague advice', 'One word', 'All in capital letters'], 1, 'Middle ground.', 'Specific but flexible.')
K.quiz('m', 'Why do sub-agents help with context?', ['They are cheaper models', 'They explore in their own windows and return short summaries', 'They delete files', 'They skip tools'], 1, 'Clean windows.', 'Often 1,000 to 2,000 token summaries.')
K.quiz('m', 'In clear_tool_uses_20250919, keep means', ['Keep all results', 'How many newest tool uses stay', 'How long to wait', 'The model name'], 1, 'Newest.', 'Default 3.')
K.quiz('m', 'Why use clear_at_least?', ['To clear nothing', 'Clearing rebuilds the prompt cache, so clear big chunks at once', 'For security', 'It is required'], 1, 'Cache cost.', 'Make each rebuild worth it.')
K.quiz('h', 'An agent keeps a NOTES.md and rereads it after a reset. This is', ['Compaction', 'Structured note taking', 'Routing', 'Voting'], 1, 'Notes.', 'Memory outside the window.')
K.quiz('h', 'What should a compaction summary keep first?', ['Greetings', 'Decisions, open problems and next steps', 'Every tool result', 'Random lines'], 1, 'Recall first.', 'Then trim for precision.')
K.quiz('x', 'Interview: a research agent fails after about 40 steps with worse answers, not errors. Diagnose and fix.', ['Use a smaller window', 'Context rot from piled up tool results: clear old results, compact with a brief that keeps findings, move searches into sub-agents, keep a notes file, and measure task success before and after', 'Add more tools', 'Raise temperature'], 1, 'Too much context.', 'Quality drops before the hard limit.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent reads 8 files of 6,000 tokens each. How many tokens of results?', '48000', 'Multiply.', ['8 &times; 6,000.', 'All results.', eq('48,000')], check=48000)
K.calc('e', 'Rough rule: 4 characters per token. A 2,000 character note is about how many tokens?', '500', 'Divide.', ['2,000 / 4.', 'Estimate.', eq('500 tokens')], check=500)
K.calc('m', 'Keep only the newest 3 of those 8 results. Tokens of results left (placeholders count as 0)?', '18000', 'Multiply.', ['3 &times; 6,000.', 'The rest cleared.', eq('18,000')], check=18000)
K.calc('m', 'A window is 200,000 tokens. The trigger is half of it. At what token count does clearing start?', '100000', 'Half.', ['200,000 / 2.', 'The trigger.', eq('100,000')], check=100000)
K.calc('h', 'A sub-agent reads 60,000 tokens and returns a 1,500 token summary. What percent of the reading reaches the lead agent?', '2.5', 'Divide.', ['1,500 / 60,000.', '= 0.025.', eq('2.5%')], check=2.5)
K.calc('h', 'Three sub-agents each return 1,500 tokens. The lead agent also has a 4,000 token prompt and tools. Lead context in tokens?', '8500', 'Add.', ['3 &times; 1,500 = 4,500.', '+ 4,000.', eq('8,500')], check=8500)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('clearold', 'm', 'Clear old tool results',
         '<p>Write <code>clear(history, keep)</code>. history is a list of (kind, text) tuples. Replace the text of every "tool_result" except the newest keep of them with "[cleared]". Return the new list. Other kinds stay as they are.</p>',
         '''
def clear(history, keep):
    # your code here
    pass
''', [('clear([("user", "q"), ("tool_result", "a"), ("tool_result", "b"), ("tool_result", "c")], 2)', [('user', 'q'), ('tool_result', '[cleared]'), ('tool_result', 'b'), ('tool_result', 'c')]),
      ('clear([("tool_result", "a")], 3)', [('tool_result', 'a')]),
      ('clear([("tool_use", "x"), ("tool_result", "a")], 0)', [('tool_use', 'x'), ('tool_result', '[cleared]')])],
         '''
def clear(history, keep):
    idx = [i for i, (kind, _) in enumerate(history) if kind == "tool_result"]
    old = idx[:len(idx) - keep] if keep < len(idx) else []
    return [("tool_result", "[cleared]") if i in old else item for i, item in enumerate(history)]
''', 'Find the indexes of the results first, then decide which are old.', '<p>This is the idea behind clear_tool_uses, done by hand.</p>')
K.assign('estimate', 'e', 'Estimate tokens',
         '<p>Write <code>estimate(parts)</code>. parts is a list of strings. Use the rough rule of 4 characters per token, rounding each part up. Return the total.</p>',
         '''
def estimate(parts):
    # your code here
    pass
''', [('estimate(["abcd", "abcde"])', 3), ('estimate([])', 0), ('estimate(["x" * 400])', 100)],
         '''
def estimate(parts):
    total = 0
    for p in parts:
        total += (len(p) + 3) // 4
    return total
''', 'Rounding up: (n + 3) // 4.', '<p>For real counts, use the provider’s token counting endpoint.</p>')

K.must('Context engineering', 'Curate the smallest set of tokens that lets the model take the next step well. The model knows only its window.')
K.must('Context rot', 'Recall falls as the window fills. Treat attention as a budget, not a bin.')
K.must('Just in time', 'Keep references (paths, links, queries) and tools to fetch details. Load small always needed files up front.')
K.must('Long tasks', 'Clear old tool results, compact into a brief, take structured notes, use sub-agents that return 1,000 to 2,000 token summaries.')
K.must('Claude API', 'context_management edits clear_tool_uses_20250919: trigger (default 100k), keep (default 3), clear_at_least, exclude_tools. Beta context-management-2025-06-27.')

T = K.topic(
    slug='ag-context', topic='ag-context', step=(1, 'Context, memory and planning', 'ag-d1', 'What the model sees, what it remembers, and how it plans ahead.', 'Agent design'),
    title='Context engineering for agents', short='Context engineering', badge='1.1', minutes=45,
    lead='Decide what the model sees at every step: context rot and the attention budget, prompts at the right altitude, just in time loading, tool result clearing, compaction, structured notes, sub-agents, and context editing in the Claude API.',
    desc='context engineering, context window, attention budget, context rot, system prompt, right altitude, just in time retrieval, references, compaction, tool result clearing, structured note taking, sub-agents, context editing, clear_tool_uses, prompt cache, TypeScript',
    summary='Keeping an agent’s context small, focused and within budget over long tasks.',
    keywords=['context engineering', 'context rot', 'compaction', 'tool result clearing'],
    recap='<p>Treat context as a budget. Keep prompts clear and tools few, load details just in time, and use clearing, compaction, notes and sub-agents to keep long tasks focused.</p>',
    added='2026-12-08')
