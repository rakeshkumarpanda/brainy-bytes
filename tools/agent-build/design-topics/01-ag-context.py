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
<h3>The desk in the examination</h3>
<p>It is an examination in which all books are allowed. Two students are sitting next to each other. Arun has brought everything: eleven books, three folders, all his notes of two years. His desk is full, and there is another pile on the floor. Every time a question comes, he begins to search. &ldquo;It was somewhere in the green folder.&rdquo; After an hour he has found a great deal and written little.</p>
<p>Meera has one sheet with formulas on her desk and one book, open at the chapter that she needs at the moment. The other books are in the bag at her feet. When question 4 is about something else, she puts one book back and takes out another.</p>
<p>Both had the same books at their disposal. Meera is not cleverer than Arun. She has kept her desk empty.</p>
<h3>The desk of a model</h3>
<p>A model knows only what is on its desk at this moment. This desk is called the context window. On it are the instructions, the labels of the tools, the entire conversation, and every result of every tool that has ever been called. If something is not on it, it does not exist for the model.</p>
<p>The desks have become very large. 200,000 tokens is about a book of 500 pages. This is tempting. &ldquo;Then I simply put everything on it.&rdquo; Arun thought so too.</p>
<p>It turned out that models become worse at finding a certain thing the fuller the window is. Engineers at Anthropic describe it as an attention budget. Each additional token takes away a little of the attention from all the others. The effect has been given a name: context rot. The information is there. It is only no longer seen.</p>
<p>So there is a new task that is called context engineering. The aim can be said in one sentence. Find the smallest amount of text with which the model can do the next step well.</p>
{wwh('Choosing and managing everything the model sees at each step: prompt, tools, history, results and notes.',
     'Windows are limited, and models recall facts less well as the window fills (context rot). Long agents overflow without care.',
     'Keep prompts clear, load data just in time, clear old tool results, compact long histories, take notes, and use sub-agents for big searches.')}
{scene('the exam desk', '<p>In an open book exam, a student who piles every book and note on the desk wastes time searching. A smart student keeps only the formula sheet and the one chapter needed now, and fetches another book when a question needs it. An agent’s context is that desk.</p>')}
{viz('agcontext')}
<h3>Four ways of dealing with a full desk</h3>
<p>The animation shows an agent that calls a tool 20 times. Each result is 12,000 tokens in size. The numbers are a model for learning and not measurements.</p>
<p>Take the suggestion &ldquo;Do nothing&rdquo; first. Calculate along: 20 times 12 is 240,000. The window holds 200,000. Somewhere around the 16th call it is over. The agent did nothing wrong. Its desk simply collapsed.</p>
<p>Now &ldquo;clear&rdquo;. As soon as 100,000 is passed, the oldest results are taken away and a note is left behind: &ldquo;There was a result here.&rdquo; The last three remain. You see the bar rise and fall, rise and fall. At the end it is at about 57,000, after four rounds of tidying up.</p>
<p>With &ldquo;compact&rdquo; the entire conversation so far is turned into a short summary. With &ldquo;sub-agents&rdquo; the reading does not happen on this desk at all. Others read, and bring back only a sheet of paper.</p>
<p>Play with the controls. Make the results very small, 2,000 each. Then none of it is needed. The best trick of all is often the simplest one: a tool that gives back less.</p>
<h3>Working out what a full desk costs</h3>
<p>A full desk is not only confusing, it is also paid for in each round. Do the sum with a small agent that calls a tool ten times. Its instructions and labels are 4,000 tokens, and each result is 5,000.</p>
<p>In the first call it reads 4,000. In the second 9,000, in the third 14,000, and so on up to 49,000 in the tenth. Altogether:</p>
<p>10 × 4,000 + 5,000 × (0 + 1 + 2 + ... + 9) = 40,000 + 5,000 × 45 = 265,000 tokens</p>
<p>Now somebody improves the tool. It no longer gives back the complete page but only the 1,000 tokens that matter:</p>
<p>40,000 + 1,000 × 45 = 85,000 tokens</p>
<p>One third. Nobody summarised anything, nobody cleared anything away, and there was no loss either. The desk was simply never filled.</p>
<p>So go through your tools before you think about techniques. Print out the largest result that each of them can give, and read it as if you were the model. Usually you find half a page of technical details which nobody ever asked about. Mrs Silva at the counter does not hand you the complete register either when you ask for one date.</p>
''', kw=['context engineering', 'context window', 'attention budget', 'context rot', 'tokens'])

K.lesson('prompt', 'Prompts and tools at the right altitude', f'''
<h3>How do you instruct somebody who is minding the house?</h3>
<p>You go away for a week, and a friend is minding your flat. You could leave her a note with 94 points. &ldquo;If it rains and the wind is from the west and it is after 6 in the evening, close the left-hand kitchen window.&rdquo; She would not finish reading it. And on the third day something happens that is not in it, the washing machine leaks, and she stands there with her 94 points.</p>
<p>You could also write, &ldquo;Take good care of everything!&rdquo; She would ring you four times a day.</p>
<p>Or you write, &ldquo;The most important thing is the cat, she gets one tin in the morning and one in the evening. Water the plants when the soil feels dry. If anything leaks, the tap is under the sink, and then call my brother. You may use everything except for the study.&rdquo; With this she can live for a week, including with the washing machine.</p>
<h3>The right altitude</h3>
<p>In the guides this is called the right altitude, like with an aeroplane. If you fly too low, you see each stone and no way. If you fly too high, you only see clouds.</p>
{table(['Too low', 'Right altitude', 'Too high'], [
    ['If the user says refund and the date is under 30 days then...', 'You help customers with orders. Refunds follow the policy in refunds.md. Ask before any refund over 2,000 rupees.', 'Be a great support agent.'],
    ['Breaks on every case you did not foresee', 'Gives rules and lets the model use judgement', 'Gives the model nothing to work with']])}
<h3>Reading the table from the middle</h3>
<p>The middle column has three sentences. What it is for: you help customers with orders. Where the rules are: in refunds.md. And a firm boundary: ask before a refund of more than 2,000 rupees. There is no list of cases in it. The model is good at recognising cases. It is not good at guessing where your boundary is.</p>
<p>A tip for writing. Begin with a very short text. Try it out with ten real examples. Each time that something goes wrong, ask yourself whether a rule is missing, or whether an example would be better. Two or three good examples often say more than a page of rules. It was the same when you learned to write letters. Nobody explained it to you. They showed you one.</p>
<p>And do not forget the tools. Their labels are on the desk in each round as well. If you have twelve and need four, then eight are lying around there that are in the way.</p>
{note('Put long reference material in files the agent can read on demand, not in the system prompt.', 'tip')}
''', kw=['system prompt', 'right altitude', 'tool set', 'examples'])

K.lesson('jit', 'Load just in time', f'''
<h3>The address book in place of the visit</h3>
<p>You do not carry all your friends about with you. You carry an address book. When you need somebody, you look up the number and call them. This is so natural that you do not notice what a good idea it is: a small thing that leads to a large thing.</p>
<p>With documents you can do it in the same way. Instead of putting the whole manual on the desk, you put the name of the manual on it, together with a tool with which one can look inside. This is called loading just in time. The expression comes from factories, in which the parts arrive when they are needed and not three months earlier.</p>
{run('jit')}
<h3>171 out of 4,573</h3>
<p>The program says to the model only which files there are: a table of orders and the rules for refunds. The model looks at the rules, all of them, because the file is short. It only looks at the first three lines of the table. This is enough to see how it is built up: a number and an amount.</p>
<p>At the end there is the bill: 171 characters of 4,573 that were available. Not even four per cent. And do you notice something else in the three lines? 4001,250 appears twice. The agent could now ask, &ldquo;Are there duplicate entries in it?&rdquo; It saw this from three lines. A person would do it exactly like this. You open a table, look at the top, and get an idea.</p>
<p>Coding agents work in this way. If you ask one why a test fails, it does not read the entire project. It searches for the name of the test, opens one file, sees in it the name of a function, looks for this. It follows a trail.</p>
<h3>What it costs</h3>
<p>Nothing is free. Every time it looks something up, this is an additional round and takes a few seconds. And an agent with bad tools can lose the trail. If a file is needed with every task and is short, put it on the desk straight away. This is what the files CLAUDE.md and AGENTS.md are for: a page or two that are always there, and the rest on request.</p>
''', kw=['just in time retrieval', 'references', 'head', 'grep', 'hybrid'])

K.lesson('long', 'Three ways to keep long tasks in budget', f'''
<h3>The logbook of an expedition</h3>
<p>A group is on its way for 40 days. Nobody can remember everything. So they do three things.</p>
<p>In the evening they throw away what is no longer needed. The wrapping of the food, the map of the part that they have already walked. If they were to carry everything, they would not get any further.</p>
<p>Once a week somebody writes a summary. &ldquo;We are at the second lake. The northern route is blocked, do not try it again. Paul&rsquo;s boot is broken. Next: the pass, only in good weather.&rdquo; If somebody new joins them, they read this page and not all the days.</p>
<p>And when it is unclear which valley is the right one, not everybody goes. One is sent ahead. She walks for six hours, comes back and says, &ldquo;The left one, there is water, two hours.&rdquo; Nobody has to know about the thorns that she went through.</p>
<p>These are the techniques that Anthropic describes for agents that work for hours.</p>
{run('clear')}
<h3>First: throwing away wrappers</h3>
<p>The program has eight long results in the conversation, altogether 48,280 tokens. The five oldest are replaced by a short note. After that it is 18,320. You can see in the list what remains: five times &ldquo;cleared to save space&rdquo; and then the last three.</p>
<p>Why does this do so little harm? Think about what is in such a result: the entire content of a file that the agent read 50 steps ago. It drew its conclusion from it long ago, and the conclusion is in its own message underneath, which remains. If it really does need the file again, it reads it again. The file has not gone away.</p>
<p>It is important that the call itself stays. &ldquo;I read config.py here&rdquo; is still there. Only what came back is gone. Otherwise it would believe that it had never looked.</p>
{tsrun('notes_file', TS_NOTES, {2: 'Three kinds of note: decisions, open tasks and facts.', 9: 'Rebuild a small, focused context from the notes.', 14: 'Each note is one line. The file stays tiny.', 18: 'A few hundred characters instead of the whole history.'})}
<h3>Second: the notebook</h3>
<p>The other program keeps a small file with three kinds of notes: decisions, open tasks, facts. From this a new, short context can be built at any time. A few hundred characters in place of the whole history.</p>
<p>This is stronger than a summary, since the agent writes it itself while it is working, at the moment at which it knows what is important. &ldquo;Do not touch the old login, two other systems depend on it.&rdquo; In a summary at the end such a sentence is easily lost.</p>
{versus('Which technique when', ['', 'What it does', 'Best for'], [
    ['Tool result clearing', 'Drops old raw results, keeps the calls', 'Agents that read many files or pages'],
    ['Compaction', 'Summarises the history into a short brief', 'Long conversations near the limit'],
    ['Note taking', 'Writes key facts to a file, reloads later', 'Work spanning sessions or resets'],
    ['Sub-agents', 'Explores in separate windows, returns summaries', 'Big searches and research']],
    'Most long running agents combine two or more.')}
<h3>Which one when</h3>
<p>If your agent reads many files, begin with clearing away. It is the cheapest, and it hardly ever does harm. If it talks to somebody for a long time, take the summary, and check carefully what is in it, since what is missing in it is gone. If the work goes on tomorrow, it needs a notebook. If it has to search a great deal, send somebody ahead.</p>
<p>There is a mistake that is made often with summaries. They keep what was achieved and lose what did not work. Then the agent tries out the northern route a second time. Say explicitly that dead ends belong in there.</p>
''', kw=['compaction', 'tool result clearing', 'structured note taking', 'sub-agents', 'long horizon'])

K.lesson('api', 'Context editing in the Claude API', f'''
<h3>Somebody else clears the table</h3>
<p>In a good restaurant you do not have to carry your empty plates away yourself. Somebody comes, takes them, and you go on talking.</p>
<p>At the Claude API you can hand over the clearing in the same way.</p>
{sdk('context_editing.py', API, {7: 'Context editing is a beta feature with this header.', 11: 'The strategy that clears old tool results.', 12: 'Start once the prompt passes 30,000 input tokens. The default is 100,000.', 13: 'Keep the 3 newest tool uses. This is also the default.', 14: 'Clear at least 5,000 tokens each time, so cache rebuilds are worth it.', 15: 'Results from these tools are never cleared.'})}
<h3>The settings, translated</h3>
<p>trigger: &ldquo;Begin when there are more than 30,000 on the table.&rdquo; If you do not say anything, it begins at 100,000.</p>
<p>keep: &ldquo;Leave the last three alone.&rdquo; These are what is being worked on at the moment.</p>
<p>clear_at_least: &ldquo;If you clear, then at least 5,000.&rdquo; This one needs an explanation. You remember that the provider charges little for a beginning that it knows already. If something is taken away from the middle, the beginning is no longer the same from there on, and has to be paid for in full once. If you took away a little in each round, you would pay the full price each time. So it is better to clear up seldom and then properly. With dishes it is the same. Nobody starts the dishwasher for a spoon.</p>
<p>exclude_tools: &ldquo;Never take away the results of these tools.&rdquo; For example those of the memory or of the rules. These have to stay in view.</p>
<p>Check in the documentation whether this function still has the same name. It is marked as beta, and such things change.</p>
<h3>Clearing is not saving</h3>
<p>You may wonder whether clearing makes the agent stupid. Try it out, it is easy to measure. Take ten long tasks, once with and once without, and compare the results. In most cases it does not get worse but better, since the attention is no longer scattered. But if you have a task in which details from the beginning matter at the end, a contract with 60 clauses for instance, then let the agent take notes before anything is cleared away.</p>
''', kw=['context editing', 'clear_tool_uses', 'trigger', 'keep', 'clear_at_least', 'prompt cache', 'server side compaction'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The model knows only what is in its window.</p>',
    '<p>Clear prompts, a small tool set, just in time loading.</p>',
    '<p>Clearing, compaction, notes and sub-agents for long tasks.</p>',
    '<p>Measures success against context choices, cache aware design.</p>')}
{grow('Know the window.', 'Keep it lean.', 'Engineer it for long tasks.')}
<h3>A second example: the investigator and the wall</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In films detectives have a wall with photographs, red threads and slips of paper. In reality Inspector Halvorsen once had such a wall too, in a case with 3,000 pages of files. After four months he took a photograph of it and had everything taken down.</p>
<p>&ldquo;I no longer saw anything,&rdquo; he says. &ldquo;There were 200 things hanging there. Each of them had been important at some point.&rdquo; On the empty wall he hung up five sheets. What we know for certain. What we have decided. Which three questions are open. What we have already ruled out, and why. Who is doing what until Friday.</p>
<p>The files were not gone. They stood in the cupboard, with numbers. On the sheets it said, &ldquo;Statement of the neighbour, file 14, page 220.&rdquo; If somebody needed it, they fetched it, read it, and put it back.</p>
<p>When there was a new question, for example, &ldquo;Did anybody buy blue paint in this month?&rdquo;, he did not send the whole team through 40 shops. One colleague went. She did not come back with 40 receipts. She came back with one sentence: &ldquo;Two shops, three buyers, one of them paid in cash, here is the date.&rdquo; If she had put the 40 receipts on the table, the evening would have been over.</p>
<p>A new colleague joined them in the sixth month. In the past it would have taken three weeks until she was able to help. She read the five sheets in ten minutes, asked two questions, and on the same afternoon noticed something. On the sheet &ldquo;ruled out&rdquo; it said, &ldquo;The brother: was in Bergen.&rdquo; She asked, &ldquo;Who checked that?&rdquo; Nobody had. Somebody had said it in the second week, and since then it had been hanging there.</p>
<p>This too belongs to the subject. A wall with five sheets is powerful, because everybody believes it. So whatever is on it has to be right. With an agent it is the same with its summary and its notebook. What is written in there, it will never question again. Write down next to it where it comes from.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The new model has a window of a million tokens, so this chapter is out of date.&rdquo; A larger desk is a good thing. But Arun would not have been any faster with a desk twice the size. He would have brought twice as many books. The size says how much fits on it. It does not say how much one can keep an eye on. And you pay for each token, in each round, whether it was of use or not.</p>
{lab('Measure a context', 'Pick a long chat you had with an AI assistant. Paste it into a token counter (the provider’s token counting endpoint, or a rough rule of four characters per token). Mark which parts were really needed for the last answer. Then write a five line summary that would let a fresh chat continue, and compare the sizes.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Clear your real desk completely, right down to the wood. Then work on one single task, and only fetch what you need, when you need it. After an hour look at what is lying there. That was your context. Compare it with what was lying there before.</p>
<p>Then find out in the animation how many tool calls are possible without any strategy if each result has 12,000 tokens, and how many if you halve the results. What is cheaper for you: a cleverer strategy or a smaller result?</p>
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
