# Foundations 1.2: the agent loop and its harness. Checked against the Claude API documentation (Messages API content
# blocks text, tool_use with id, name and input, tool_result with tool_use_id, content and is_error, sent in a user
# turn) and "Handling stop reasons" (end_turn, max_tokens, stop_sequence, tool_use, pause_turn, refusal,
# model_context_window_exceeded), Yao et al. 2022 (ReAct), and Anthropic "Demystifying evals for AI agents" (January
# 2026), which defines the agent harness or scaffold as the system that lets a model act as an agent.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-loop')
K = Kit()

K.code('harness', r'''
# A real shaped harness. The fake client returns replies in the same shape as the Claude Messages API.
replies = iter([
    {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "t1", "name": "get_forecast", "input": {"city": "Kochi"}}]},
    {"stop_reason": "end_turn", "content": [{"type": "text", "text": "80% chance of rain. Take an umbrella."}]},
])

def fake_create(messages):              # stands in for client.messages.create(...)
    return next(replies)

def get_forecast(city):
    return {"city": city, "rain_chance": 80}

TOOLS = {"get_forecast": get_forecast}
messages = [{"role": "user", "content": "Do I need an umbrella in Kochi tomorrow?"}]

for turn in range(1, 6):                  # a hard limit on model calls
    reply = fake_create(messages)
    messages.append({"role": "assistant", "content": reply["content"]})
    print("turn", turn, "stop_reason =", reply["stop_reason"])
    if reply["stop_reason"] != "tool_use":
        break
    results = []
    for block in reply["content"]:
        if block["type"] == "tool_use":
            out = TOOLS[block["name"]](**block["input"])
            results.append({"type": "tool_result", "tool_use_id": block["id"], "content": str(out)})
            print("  ran", block["name"], "->", out)
    messages.append({"role": "user", "content": results})

print("answer:", messages[-1]["content"][0]["text"])
print("messages in the list:", len(messages))
''')

K.code('errors', r'''
# Tool errors go back to the model as data. The harness never crashes on them.
def flaky_search(query, _calls=[0]):
    _calls[0] += 1
    if _calls[0] == 1:
        raise TimeoutError("search took longer than 10 s")
    return "3 results for " + query

def run_tool(fn, args):
    try:
        return {"content": fn(**args), "is_error": False}
    except Exception as e:
        return {"content": type(e).__name__ + ": " + str(e), "is_error": True}

for attempt in range(1, 4):
    r = run_tool(flaky_search, {"query": "monsoon dates"})
    print("attempt", attempt, r)
    if not r["is_error"]:
        break
''')

K.code('growth', r'''
# Every model call resends the whole list. How fast does the input grow?
fixed = 1500          # system prompt + tool definitions, sent every time
per_step = 400        # one tool call plus its result
total = 0
for step in range(1, 9):
    sent = fixed + per_step * (step - 1)
    total += sent
    print(f"call {step}: sends {sent:5} tokens, running total {total:6}")
''')

STOP = '''import anthropic

client = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY from the environment

def handle(reply, messages):
    match reply.stop_reason:
        case "tool_use":
            return "run tools, append tool_result blocks, call again"
        case "end_turn" | "stop_sequence":
            return "done: show the text to the user"
        case "max_tokens":
            return "cut off: raise max_tokens or ask the model to continue"
        case "pause_turn":
            return "a server tool loop paused: send the reply back as is to continue"
        case "refusal":
            return "the model declined: do not retry the same request, explain to the user"
        case "model_context_window_exceeded":
            return "context is full: summarise or trim old turns, then continue"'''

TS_LOOP = r'''
// The harness loop in TypeScript with typed content blocks, like the Claude Messages API.
type TextBlock = { type: "text"; text: string };
type ToolUse = { type: "tool_use"; id: string; name: string; input: Record<string, string> };
type ToolResult = { type: "tool_result"; tool_use_id: string; content: string; is_error?: boolean };
type Reply = { stop_reason: "tool_use" | "end_turn" | "max_tokens"; content: (TextBlock | ToolUse)[] };
type Message = { role: "user" | "assistant"; content: string | (TextBlock | ToolUse | ToolResult)[] };

const scripted: Reply[] = [
  { stop_reason: "tool_use", content: [{ type: "tool_use", id: "t1", name: "calculator", input: { expr: "3*45+2*12" } }] },
  { stop_reason: "end_turn", content: [{ type: "text", text: "The total is 159 rupees." }] },
];
let call = 0;
const create = (_m: Message[]): Reply => scripted[call++];

const tools: Record<string, (i: Record<string, string>) => string> = {
  calculator: (i) => String(i.expr.split("+").map((t) => t.split("*").map(Number).reduce((a, b) => a * b)).reduce((a, b) => a + b)),
};

const messages: Message[] = [{ role: "user", content: "Total for 3 notebooks at 45 and 2 pens at 12?" }];
for (let turn = 1; turn <= 5; turn++) {
  const reply = create(messages);
  messages.push({ role: "assistant", content: reply.content });
  console.log(`turn ${turn}: stop_reason = ${reply.stop_reason}`);
  if (reply.stop_reason !== "tool_use") break;
  const results: ToolResult[] = [];
  for (const b of reply.content) {
    if (b.type === "tool_use") results.push({ type: "tool_result", tool_use_id: b.id, content: tools[b.name](b.input) });
  }
  messages.push({ role: "user", content: results });
}
const last = messages[messages.length - 1].content;
if (Array.isArray(last) && last[0].type === "text") console.log("answer:", last[0].text);
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('loop', 'The loop every agent runs', f'''
{talk('Every agent, however clever it looks, runs one simple loop. The model looks at everything so far and decides what to do. If it wants a tool, it writes a tool request. Your code runs the tool and adds the result. Then the model looks again. This repeats until the model says it is finished, or until your code stops it. Yao and colleagues called this pattern ReAct in 2022, short for reasoning and acting: think, act, observe, and think again. A cook following a new recipe works the same way. Read the step, do it, taste, and decide what to do next. The model is the cook’s judgement. The loop is the habit of checking after every step.')}
{steps('One turn of the loop', [
    'Send the whole conversation, the system prompt and the tool list to the model.',
    'Read the reply and its stop_reason.',
    'If the model asked for tools, check each request, run it and collect the results.',
    'Add the model’s reply and the tool results to the conversation.',
    'Go round again, unless the model finished or a limit was reached.'])}
{scene('a cook with a new recipe', '<p>Read a step, do it, taste, adjust. If the dal is too thick, add water and taste again. Nobody can write the whole cooking plan in advance, because each taste changes the next step. The agent loop is read, act, check, decide, again and again.</p>')}
{see('genai', 'ga-agent', 'First look at the agent loop', 'The Generative AI subject introduces ReAct with a short example.')}
''', kw=['agent loop', 'ReAct', 'think act observe', 'turn', 'tool request'])

K.lesson('harness', 'The harness: the code around the model', f'''
{talk('The model is only one part. The code around it is called the harness, or sometimes the scaffold. Anthropic’s guide to agent evaluations points out that when you test an agent you are really testing the model and the harness together. The harness keeps the list of messages, sends it to the model, runs tools, catches errors, enforces limits, asks people for approval, logs every step and decides when to stop. A good harness can make an ordinary model look very capable, and a careless one can make a great model fail. Step through the animation to see the list of messages grow and how the harness reacts to each stop reason.')}
{viz('agloop')}
{table(['Job of the harness', 'Why it matters'], [
    ['Keep the message list', 'The model has no memory between calls. The list is its memory.'],
    ['Send tools and system prompt every call', 'The model only knows the tools you list each time.'],
    ['Run tools and return results', 'The model cannot run anything itself.'],
    ['Catch tool errors', 'A failed tool becomes a message, not a crash.'],
    ['Enforce limits', 'Step, time, token and money limits stop runaway loops.'],
    ['Ask for approval', 'Risky actions wait for a person.'],
    ['Log everything', 'You can replay and debug any run later.']])}
''', kw=['harness', 'scaffold', 'message list', 'limits', 'approval', 'logging'])

K.lesson('blocks', 'Messages and content blocks', f'''
{talk('Model APIs send structured messages, not plain strings. In the Claude Messages API each message has a role, user or assistant, and a list of content blocks. A text block holds words. When the model wants a tool, its reply holds a tool use block with an id, the tool name and the input. Your harness answers in the next user message with a tool result block that carries the same id in a field called tool use id, plus the output. If the tool failed, you set is error to true. Matching ids matter because a model can ask for several tools at once, and each result must find its request. The program below uses a fake client that returns replies in exactly this shape, so you can step through a real harness without an API key.')}
{run('harness')}
{table(['Block', 'Who writes it', 'Key fields'], [
    ['text', 'User or model', 'text'],
    ['tool_use', 'Model, in an assistant message', 'id, name, input'],
    ['tool_result', 'Your harness, in the next user message', 'tool_use_id, content, is_error']])}
{note('Always add the model’s whole reply to the list before the tool results, even the parts you do not show. Dropping the tool_use block makes the next call fail, because a tool_result must answer a tool_use the model can see.', 'warn')}
''', kw=['content blocks', 'tool_use', 'tool_result', 'tool_use_id', 'is_error', 'Messages API'])

K.lesson('stop', 'Stop reasons: what the harness does next', f'''
{talk('Every reply tells you why the model stopped writing, in a field called stop reason. The harness must handle each one. End turn means the model finished. Tool use means it is waiting for your tools. Max tokens means the reply hit the length you allowed and was cut off, so it is not a real final answer. Stop sequence means it wrote one of your custom stop markers. Pause turn appears when a tool that runs on the provider’s side, like web search, reached its own step limit, and you continue by sending the reply back. Refusal means the model declined for safety reasons. Model context window exceeded means the conversation filled the whole context window. A harness that only checks for tool use will treat a cut off reply as finished, which is a common bug.')}
{table(['stop_reason', 'Meaning', 'What the harness does'], [
    ['end_turn', 'The model finished naturally', 'Return the answer'],
    ['tool_use', 'The model wants your tools to run', 'Run them, append tool_result blocks, call again'],
    ['max_tokens', 'Hit your max_tokens limit, cut off', 'Raise the limit or ask it to continue'],
    ['stop_sequence', 'Wrote one of your stop_sequences', 'Handle as your format says'],
    ['pause_turn', 'A server side tool loop paused', 'Send the reply back as is to continue'],
    ['refusal', 'The model declined', 'Do not loop on the same request, tell the user'],
    ['model_context_window_exceeded', 'The context window is full', 'Trim or summarise, then continue']])}
{sdk('stop_reasons.py', STOP, {1: 'The official Python SDK.', 5: 'match on the stop reason, Python 3.10 and later.', 6: 'The common case inside the loop.', 10: 'A cut off reply is not finished.', 12: 'Only for tools that run on the provider side, such as web search.', 14: 'Retrying the same request will not help.'})}
''', kw=['stop_reason', 'end_turn', 'tool_use', 'max_tokens', 'pause_turn', 'refusal', 'model_context_window_exceeded'])

K.lesson('limits', 'Errors, retries and limits', f'''
{talk('Real tools fail. A website times out, an API returns an error, a file is missing. A good harness catches the error and gives it back to the model as a tool result marked as an error, so the model can try another way or explain the problem. It also retries short network hiccups a few times with a growing wait, called exponential backoff. And it always has limits: a maximum number of steps, a maximum time and a budget in tokens or money. Without limits a confused agent can loop forever and run up a bill. Remember that every step resends the whole conversation, so the cost of a long run grows faster than the number of steps.')}
{run('errors')}
{run('growth')}
{fx('Input tokens over n calls', 'total = n &times; F + s &times; n(n &minus; 1) / 2', 'F is the fixed part sent every time (system prompt and tools), s is what each step adds. The second term grows with n squared.', key=True)}
''', kw=['tool errors', 'is_error', 'retry', 'exponential backoff', 'step limit', 'budget', 'token growth'])

K.lesson('ts', 'The harness in TypeScript', f'''
{talk('Here is the same harness in TypeScript. The content blocks become types, so the compiler checks that every tool result carries a tool use id and that you only read text from a text block. This is a big reason teams like TypeScript for agents: many harness bugs are shape mistakes, and types catch them before the program runs.')}
{tsrun('harness', TS_LOOP, {2: 'Each block type is a TypeScript type with a literal type field.', 5: 'stop_reason is a union of string literals, so a typo is a compile error.', 13: 'A scripted stand in for the real API call.', 20: 'The loop with a hard limit of 5 model calls.', 22: 'Always keep the model’s reply in the list.', 24: 'No tool requested: stop.', 27: 'Answer each tool_use with a tool_result carrying the same id.'})}
''', kw=['TypeScript harness', 'discriminated union', 'types'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can describe the think, act, observe loop. A student can write a harness that runs tools and stops on end turn. A professional handles every stop reason, returns tool errors as data, retries with backoff, enforces step, time and money limits and logs every turn. An expert designs the harness for long tasks: trimming and summarising context, resuming after crashes, and measuring how the harness changes success rates.')}
{ladder(
    '<p>The agent decides, uses a tool, looks at the result and repeats.</p>',
    '<p>Keep a message list, run tool_use requests, return tool_result blocks, stop on end_turn.</p>',
    '<p>Handle every stop_reason, errors as data, retries, limits, approvals and logs.</p>',
    '<p>Long running harnesses with context management, checkpoints and measured success rates.</p>')}
{grow('Explain the loop.', 'Write a working harness.', 'Make the harness robust and measured.')}
{lab('Break the harness on purpose', 'Take the Python harness above. Make the fake client return stop_reason max_tokens once, then end_turn. Does your loop treat the cut off reply as the answer? Fix it. Then make get_forecast raise an error and return it with is_error true.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>The loop</b>: send everything, read stop_reason, run tools, append results, repeat.',
    '<b>Harness</b>: the code around the model. It keeps messages, runs tools, catches errors, enforces limits, asks for approval and logs.',
    '<b>Blocks</b>: tool_use (id, name, input) from the model, tool_result (tool_use_id, content, is_error) from you.',
    '<b>Stop reasons</b>: end_turn, tool_use, max_tokens, stop_sequence, pause_turn, refusal, model_context_window_exceeded.',
    '<b>Limits</b>: steps, time and money. Input grows as n &times; F + s &times; n(n &minus; 1)/2.'],
    'Foundations 1.3: when a workflow is better than an agent.')}
{files('Two tasks: route each stop_reason, and compute how many tokens a run sends.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does stop_reason tool_use mean?', ['The model finished', 'The model wants your code to run a tool', 'The tool broke', 'The context is full'], 1, 'Waiting for you.', 'Run the tools and call the model again.')
K.quiz('e', 'Where do tool results go?', ['In the system prompt', 'In the next user message as tool_result blocks', 'Nowhere', 'In a file'], 1, 'The model reads them next turn.', 'Each result carries the tool_use_id of its request.')
K.quiz('e', 'Who actually runs a tool?', ['The model', 'The harness', 'The API key', 'The user'], 1, 'The model only asks.', 'Your code runs it and returns the result.')
K.quiz('e', 'Why does an agent need a step limit?', ['To look tidy', 'To stop runaway loops and bills', 'Models need it', 'To save memory only'], 1, 'Safety stop.', 'A confused agent can loop forever.')
K.quiz('m', 'stop_reason is max_tokens. What should the harness do?', ['Show it as the final answer', 'Treat it as cut off: raise max_tokens or ask to continue', 'Delete the reply', 'Run a tool'], 1, 'It is unfinished.', 'Treating a cut off reply as final is a common bug.')
K.quiz('m', 'A tool times out. Best harness behaviour?', ['Crash', 'Return a tool_result with is_error true and the message', 'Invent a result', 'Remove the tool'], 1, 'Errors are data.', 'The model can then retry or explain.')
K.quiz('m', 'Why must the model’s tool_use block stay in the message list?', ['For logging only', 'A tool_result must answer a tool_use the model can see', 'To save tokens', 'It does not matter'], 1, 'Matching ids.', 'The next call fails without it.')
K.quiz('m', 'pause_turn appears when', ['The user pauses', 'A server side tool loop reached its iteration limit', 'The network drops', 'The model refuses'], 1, 'Provider side tools.', 'Send the reply back to continue.')
K.quiz('h', 'Fixed part 1,500 tokens, each step adds 400. Why does a 20 step run cost much more than 2 times a 10 step run?', ['It does not', 'The growing part scales with n squared', 'Tools cost extra', 'Caching'], 1, 'n(n &minus; 1)/2.', 'Each call resends all earlier steps.')
K.quiz('h', 'The evals guide says testing an agent tests', ['Only the model', 'The model and the harness together', 'Only the prompt', 'Only the tools'], 1, 'Scaffold matters.', 'The same model can score very differently with different harnesses.')
K.quiz('x', 'Interview: users report the agent sometimes gives half sentences. Most likely bug?', ['Bad model', 'The harness ignores stop_reason max_tokens and returns the cut off text', 'Slow network', 'Too many tools'], 1, 'Check the stop reasons.', 'Handle max_tokens and model_context_window_exceeded explicitly.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A run had 5 model calls. 4 replies had stop_reason tool_use. How many tool_result messages did the harness send?', '4', 'One per tool_use turn here.', ['Each tool_use reply gets one user message with results.', '4 tool_use replies.', eq('4 messages')], check=4)
K.calc('e', 'The message list starts with 1 user message. Each of 3 tool rounds adds 2 messages, and the final answer adds 1. Length at the end?', '8', 'Count the pieces.', ['Start: 1.', 'Tool rounds: 3 &times; 2 = 6.', eq('1 + 6 + 1 = 8 messages')], check=8)
K.calc('m', 'F = 1,500 and s = 400. How many input tokens does call number 6 send?', '3500', 'F + s &times; (n &minus; 1).', ['n &minus; 1 = 5 earlier steps.', '400 &times; 5 = 2,000.', eq('1,500 + 2,000 = 3,500 tokens')], check=3500)
K.calc('m', 'Same F and s. Total input tokens over 8 calls?', '23200', 'n &times; F + s &times; n(n &minus; 1)/2.', ['8 &times; 1,500 = 12,000.', '400 &times; 8 &times; 7 / 2 = 11,200.', eq('23,200 tokens')], check=23200)
K.calc('h', 'Backoff waits 1, 2, 4, 8 seconds before retries 1 to 4. Total wait if all 4 retries happen?', '15', 'Add the doubling waits.', ['1 + 2 = 3.', '3 + 4 = 7.', eq('7 + 8 = 15 seconds')], check=15)
K.calc('h', 'Input costs 3 dollars per million tokens. What does the 8 call run above cost for input, in dollars?', '0.0696', 'Tokens times price.', ['23,200 tokens.', '23,200 / 1,000,000 &times; 3.', eq('0.0696 dollars')], check=0.0696)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('route', 'e', 'Route every stop reason',
         '<p>Write <code>next_step(stop_reason)</code> that returns "run_tools" for tool_use, "done" for end_turn and stop_sequence, "continue" for max_tokens and pause_turn, "tell_user" for refusal, "trim" for model_context_window_exceeded, and "unknown" for anything else.</p>',
         '''
def next_step(stop_reason):
    # your code here
    pass
''', [('next_step("tool_use")', 'run_tools'), ('next_step("end_turn")', 'done'), ('next_step("stop_sequence")', 'done'), ('next_step("max_tokens")', 'continue'),
      ('next_step("pause_turn")', 'continue'), ('next_step("refusal")', 'tell_user'), ('next_step("model_context_window_exceeded")', 'trim'), ('next_step("x")', 'unknown')],
         '''
def next_step(stop_reason):
    table = {"tool_use": "run_tools", "end_turn": "done", "stop_sequence": "done",
             "max_tokens": "continue", "pause_turn": "continue", "refusal": "tell_user",
             "model_context_window_exceeded": "trim"}
    return table.get(stop_reason, "unknown")
''', 'A dictionary with .get and a default is the cleanest way.', '<p>Every production harness has this switch somewhere.</p>')
K.assign('tokens', 'm', 'Tokens sent by a run',
         '<p>Write <code>sent(fixed, per_step, calls)</code> that returns a list with the input tokens of each call (call k sends fixed + per_step &times; (k &minus; 1)) and the total as the last item.</p>',
         '''
def sent(fixed, per_step, calls):
    # your code here
    pass
''', [('sent(100, 10, 3)', [100, 110, 120, 330]), ('sent(1500, 400, 2)', [1500, 1900, 3400]), ('sent(5, 5, 0)', [0])],
         '''
def sent(fixed, per_step, calls):
    out = [fixed + per_step * k for k in range(calls)]
    return out + [sum(out)]
''', 'Build the list with a comprehension, then add its sum.', '<p>This is how you predict the cost of a long agent run.</p>')

K.must('Loop', 'Send messages, read stop_reason, run tools, append tool_result, repeat until end_turn or a limit. ReAct: think, act, observe.')
K.must('Harness', 'Code around the model: message list, tools every call, error catching, limits, approvals, logs. Agent quality is model plus harness.')
K.must('Blocks', 'tool_use {id, name, input} in the assistant turn. tool_result {tool_use_id, content, is_error} in the next user turn. Keep the tool_use in history.')
K.must('Stop reasons', 'end_turn, tool_use, max_tokens (cut off), stop_sequence, pause_turn (server tool paused), refusal, model_context_window_exceeded.')
K.must('Limits and cost', 'Steps, time, money. Errors as data, retries with backoff 1, 2, 4, 8 s. Input tokens: nF + s n(n &minus; 1)/2.')

T = K.topic(
    slug='ag-loop', topic='ag-loop', step=(1, 'What agents are', 'ag-f1', 'What an agent is, the loop every agent runs, and when to use one.', 'Foundations'),
    title='The agent loop and its harness', short='Loop and harness', badge='1.2', minutes=50,
    lead='The loop every agent runs, the harness code around the model, messages and content blocks, every stop reason and what to do with it, errors, retries and limits, in Python and TypeScript.',
    desc='agent loop, harness, scaffold, ReAct, messages, content blocks, tool_use, tool_result, tool_use_id, is_error, stop_reason, end_turn, max_tokens, pause_turn, refusal, model_context_window_exceeded, retries, exponential backoff, step limit, token growth, TypeScript',
    summary='The loop, the harness, content blocks, every stop reason, errors, retries and limits.',
    keywords=['agent loop', 'harness', 'stop_reason', 'tool_result', 'limits'],
    recap='<p>The harness keeps the message list, runs tools, handles every stop reason, turns errors into data and stops at limits.</p>',
    added='2026-12-07')
