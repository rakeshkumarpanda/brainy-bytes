# Agents 1.1: what an agent is and the agent loop. Checked against Anthropic's "Building effective agents" (December
# 2024: workflows follow predefined code paths, agents direct their own process and tool use, start simple), Yao et al.
# 2022 (ReAct: synergizing reasoning and acting), Shinn et al. 2023 (Reflexion), Jimenez et al. 2023 (SWE-bench),
# Yao et al. 2024 (tau-bench), the Claude API tool use documentation (the tool loop and stop_reason), and the OWASP
# Top 10 for LLM Applications 2025 (LLM06 Excessive Agency).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-agent')
K = Kit()

K.code('loop', r'''
# A tiny agent: a scripted "model" decides actions, real Python tools run them, the loop feeds results back
import ast, operator
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def calc(node):                                   # a safe calculator: never eval() text from a model
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](calc(node.left), calc(node.right))
    raise ValueError("only numbers and + - * / are allowed")

def calculator(expr):
    try:
        return str(calc(ast.parse(expr, mode="eval").body))
    except (ValueError, SyntaxError) as e:
        return f"error: {e}"

FARES = {("Pune", "Mumbai"): 375}                 # made up demo data
def search_fares(src, dst):
    return f"one ticket costs {FARES[(src, dst)]} rupees" if (src, dst) in FARES else "no fare found"

TOOLS = {"calculator": calculator, "search_fares": search_fares}
script = iter([                                     # what a model might decide, one step at a time
    ("search_fares", {"src": "Pune", "dst": "Mumbai"}),
    ("calculator", {"expr": "375 * 3"}),
    ("final", "Three tickets cost 1125 rupees."),
])

history, MAX_STEPS = [], 5
for step in range(1, MAX_STEPS + 1):
    action, arg = next(script)
    if action == "final":
        print("final answer:", arg)
        break
    result = TOOLS[action](**arg)
    history.append((action, arg, result))
    print(f"step {step}: {action}({arg}) -> {result}")
else:
    print("stopped: step limit reached")
print(calculator("__import__('os')"))             # a malicious "expression" is refused
''')

K.code('budget', r'''
# Agents cost more than single calls: every step resends the growing conversation
system_and_tools = 2000          # tokens sent on every call
step_tokens = 600                # each step adds a thought, a tool call and a result
steps = 8
total_in = sum(system_and_tools + k * step_tokens for k in range(steps))
print("input tokens over", steps, "steps:", total_in)
print("a single call would send about", system_and_tools + 300, "tokens")
print(f"input cost at $2 per million: ${total_in * 2 / 1e6:.4f}")
''')

AGENT = '''import anthropic

client = anthropic.Anthropic()
tools = [
    {"name": "search_fares", "description": "Find the price of one train ticket between two cities.",
     "input_schema": {"type": "object", "properties": {"src": {"type": "string"}, "dst": {"type": "string"}},
                      "required": ["src", "dst"]}},
    {"name": "calculator", "description": "Evaluate an arithmetic expression such as 375 * 3. Use it for all maths.",
     "input_schema": {"type": "object", "properties": {"expr": {"type": "string"}}, "required": ["expr"]}},
]
messages = [{"role": "user", "content": "How much do 3 train tickets from Pune to Mumbai cost?"}]

for step in range(10):                                   # a hard step limit
    reply = client.messages.create(model="claude-sonnet-5-5", max_tokens=2000,
                                   tools=tools, messages=messages)
    messages.append({"role": "assistant", "content": reply.content})
    if reply.stop_reason != "tool_use":
        break
    results = []
    for block in reply.content:
        if block.type == "tool_use":
            output = TOOLS[block.name](**block.input)       # your own Python functions
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
    messages.append({"role": "user", "content": results})
print(next(b.text for b in reply.content if b.type == "text"))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What an AI agent is', f'''
{talk('A chatbot answers one message at a time. An agent is given a goal and works towards it in a loop: it thinks about what to do, uses a tool, looks at the result, and decides the next step, again and again until the goal is met. Anthropic’s guide “Building effective agents” draws a useful line. In a workflow, your code decides the steps in advance and the model fills them in. In an agent, the model itself decides which steps to take and which tools to use. Agents can book, search, code and research over many steps, but they are slower, cost more and can go wrong in more ways. So the same guide gives one strong piece of advice: use the simplest thing that works, and only build an agent when the task really needs flexible, open ended steps.')}
{wwh('An agent is a language model that runs in a loop with tools, deciding its own next step until it reaches a goal or a limit.',
     'Many real tasks need several steps whose order is not known in advance: research, coding, booking, data analysis. A loop with tools can handle them.',
     'Give the model a goal, tools and rules. Loop: the model picks an action, your code runs the tool, the result goes back, until the model gives a final answer or hits a step limit.')}
{versus('Chatbot, workflow and agent', ['', 'Chatbot', 'Workflow', 'Agent'], [
    ['Who decides the steps', 'One reply only', 'Your code, fixed in advance', 'The model, at run time'],
    ['Tools', 'Usually none', 'Called at fixed points', 'Chosen by the model'],
    ['Predictability', 'High', 'High', 'Lower'],
    ['Cost and time', 'Low', 'Medium', 'Higher'],
    ['Good for', 'Questions', 'Known multi step jobs', 'Open ended tasks']],
    'Prefer the simplest option that solves the task. Many “agents” are better built as workflows.')}
{scene('a helpful intern with a phone and a calculator', '<p>You tell an intern “find the cheapest way to send 50 parcels to Jaipur”. They call two courier companies, write down prices, use a calculator, call back to check a discount, and report the answer. Nobody told them each step. That is an agent.</p>')}
''', kw=['AI agent', 'agent loop', 'workflow', 'tools', 'autonomy', 'goal', 'Building effective agents'])

K.lesson('react', 'The loop inside: think, act, observe', f'''
{talk('Yao and colleagues in 2022 called the basic agent pattern ReAct, for reasoning and acting. The model writes a short thought about what it needs, then an action such as a tool call, then reads the observation, the tool’s result. Repeating this lets the model correct itself: if a search finds nothing, the next thought can try a different search. Modern APIs build this in through tool calling, which you met in Prompts 2.3. The agent loop is just that tool loop, run until the model stops asking for tools. Play the animation, then make a tool fail and see the agent recover.')}
{viz('gareact')}
{run('loop')}
{steps('The agent loop in code', [
    'Send the goal, the rules and the tool definitions to the model.',
    'If the model asks for a tool, check the request and run it.',
    'Append the model’s message and the tool result to the history.',
    'Repeat until the model gives a final answer.',
    'Stop anyway at a step, time or cost limit, and report what is done.'])}
''', kw=['ReAct', 'reasoning and acting', 'thought', 'action', 'observation', 'tool loop', 'self correction', 'Yao 2022'])

K.lesson('build', 'Building your first agent with the Claude API', f'''
{talk('Here is a complete small agent with two tools: a fare search and a calculator. The loop sends the conversation, runs any tool the model asks for, adds the results, and repeats, with a hard limit of ten steps. Notice how little code an agent needs. The hard parts are elsewhere: writing tools with clear descriptions, checking what tools are allowed to do, deciding when to stop, and testing that the agent behaves well on many tasks, not just one demo.')}
{api('fare_agent.py', AGENT, {4: 'Each tool: a clear name, a description of when to use it and a schema.', 13: 'A hard step limit stops runaway loops.', 16: 'Always keep the model’s own message in the history.', 17: 'No tool requested: the agent is done.', 21: 'Run your own function for each request.'})}
{run('budget')}
{note('Agents resend the whole conversation on every step, so cost grows faster than the number of steps. Use prompt caching for the fixed system prompt and tools, keep tool results short, and set step and cost limits.', 'tip')}
''', kw=['build an agent', 'Claude API', 'tool loop', 'step limit', 'cost', 'prompt caching'])

K.lesson('reflect', 'Planning, reflection and stopping', f'''
{talk('Good agents do more than react. Planning means writing a short plan first, such as a to do list, then working through it and updating it when something changes. Reflection means looking back at a failed attempt and writing down what to do differently. Reflexion, by Shinn and colleagues in 2023, stored such lessons in memory and improved results on coding and reasoning tasks. Stopping well matters just as much: an agent should stop when the goal is met, when it is stuck, when it would need permission, or when it hits a step, time or money limit. When it stops early, it should say clearly what it finished and what is still missing.')}
{table(['Technique', 'What the agent does', 'Why it helps'], [
    ['Plan first', 'Writes a step list before acting, updates it as it learns', 'Keeps long tasks on track'],
    ['Reflection', 'Reviews a failure and notes what to change', 'Avoids repeating mistakes'],
    ['Verification', 'Checks its own result, such as running tests', 'Catches errors before finishing'],
    ['Asking for help', 'Pauses for a human on unclear or risky steps', 'Safety and correctness'],
    ['Limits', 'Stops at step, time or cost caps and reports', 'Prevents runaway loops and bills']])}
''', kw=['planning', 'reflection', 'Reflexion', 'verification', 'stopping conditions', 'human in the loop', 'limits'])

K.lesson('risks', 'What agents are good at, and the risks', f'''
{talk('Agents shine where results can be checked: code with tests, data that can be validated, searches with clear answers. Benchmarks such as SWE-bench, where agents fix real GitHub issues and the project’s tests judge the fix, and tau-bench, where agents serve simulated customers under company rules, track how well they do. The risks grow with autonomy. Errors compound over many steps. Text from web pages or files can carry hidden instructions, which is prompt injection. And an agent with too many permissions can do real damage, which OWASP calls excessive agency. Keep agents in a sandbox, give the fewest permissions needed, require a human yes for anything irreversible, and log every action.')}
{fx('Errors compound over steps', 'P(all n steps right) = p<sup>n</sup>', 'With 95% per step, 10 steps succeed only about 60% of the time. Checks between steps raise this.', key=True)}
{steps('An agent safety checklist', [
    'Run in a sandbox: a container or a test account, not production.',
    'Least privilege: only the tools and permissions the task needs.',
    'Human approval for payments, deletes, emails and deployments.',
    'Treat all tool results and web text as untrusted data.',
    'Log every step and set step, time and cost limits.'])}
{see('genai', 'ga-guard', 'Guardrails and the OWASP LLM Top 10', 'Prompt injection, excessive agency and defences in depth.')}
''', kw=['SWE-bench', 'tau-bench', 'benchmarks', 'compounding errors', 'prompt injection', 'excessive agency', 'sandbox', 'least privilege'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands the think, act, observe loop. A student builds an agent with a few tools, a step limit and clear tool descriptions. A professional adds planning, verification, approval gates, logging and evaluation on many tasks. An expert designs long running agents with memory and sub agents, measures success rates and cost per task, and hardens them against injection.')}
{ladder(
    '<p>An agent is a model in a loop that uses tools until the goal is reached.</p>',
    '<p>ReAct style loops with tool calling, step limits, good tool descriptions and simple planning.</p>',
    '<p>Verification steps, human approval, sandboxing, logs, cost tracking and task success rates on test suites.</p>',
    '<p>Long horizon agents with memory and sub agents, benchmark driven improvement, and injection resistant designs.</p>')}
{grow('Understand the agent loop.', 'Build a safe tool using agent.', 'Run measured, hardened agents in production.')}
{lab('A homework helper agent', 'Give an agent a calculator tool and a unit converter tool. Ask it five word problems that need both, such as “a 2.5 km walk at 5 km per hour, how many minutes?”. Print every step. Then remove the step limit by mistake on purpose, ask an impossible question, and see why limits matter.')}
''', kw=['beginner', 'expert', 'long horizon agents'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Agent</b>: a model in a loop with tools that decides its own next step. Workflows fix the steps in code.',
    '<b>ReAct</b>: thought, action, observation, repeat (Yao et al. 2022). In practice: the tool loop until end_turn.',
    '<b>Build</b>: clear tools, the loop, a hard step limit, short tool results, caching for fixed parts.',
    '<b>Plan, reflect, verify, stop</b> on goal, stuck, permission or limits, and report what is missing.',
    '<b>Risks</b>: errors compound (p<sup>n</sup>), prompt injection, excessive agency. Sandbox, least privilege, human approval, logs.'],
    'Agents 1.2: workflow patterns that are often better than a free agent.')}
{files('Two tasks: run a scripted agent loop with a step limit and compute compounded success.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What makes something an agent rather than a chatbot?', ['A nicer voice', 'It works in a loop with tools and decides its own next steps', 'It is bigger', 'It has no prompt'], 1, 'Loop and tools.', 'It acts towards a goal over many steps.')
K.quiz('e', 'ReAct stands for', ['React.js', 'Reasoning and acting', 'Retrieval and action', 'Reactive training'], 1, 'Think and do.', 'Thought, action, observation.')
K.quiz('e', 'Why set a step limit on an agent?', ['To slow it', 'To stop runaway loops and costs', 'It is required by Python', 'For style'], 1, 'Safety stop.', 'Agents can loop forever.')
K.quiz('m', 'In a workflow, who decides the steps?', ['The model', 'Your code, in advance', 'The user each time', 'Nobody'], 1, 'Predefined paths.', 'Agents decide at run time.')
K.quiz('m', 'A tool returns an error. A good agent', ['Crashes', 'Reads the error and tries another approach or retries', 'Invents a result', 'Stops forever'], 1, 'Observe and adapt.', 'The observation guides the next thought.')
K.quiz('m', 'Why do agent costs grow faster than the number of steps?', ['They do not', 'Each step resends the growing conversation', 'Tools are expensive', 'Tokens double'], 1, 'History.', 'Input tokens add up step after step.')
K.quiz('m', 'Reflexion improves agents by', ['Bigger models', 'Writing lessons from failures into memory', 'Removing tools', 'Higher temperature'], 1, 'Learn from mistakes.', 'Shinn et al. 2023.')
K.quiz('h', 'With 95% success per step, chance of 10 correct steps in a row is about', ['95%', '60%', '10%', '99%'], 1, '0.95<sup>10</sup>.', 'About 0.599.')
K.quiz('h', 'SWE-bench measures', ['Image quality', 'Agents fixing real GitHub issues judged by tests', 'Translation', 'Typing speed'], 1, 'Real code.', 'Jimenez et al. 2023.')
K.quiz('h', 'Which action should need human approval?', ['Reading a public page', 'Deleting customer data', 'Adding two numbers', 'Listing files'], 1, 'Irreversible.', 'Deletes, payments, emails and deploys.')
K.quiz('x', 'Interview: when would you NOT build an agent?', ['Never', 'When the steps are known in advance, so a workflow or one call is simpler, cheaper and more predictable', 'When tools exist', 'When users want answers'], 1, 'Simplest thing that works.', 'Anthropic’s advice: add complexity only when needed.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent took 4 tool calls and 5 model calls. A model call costs 0.003 dollars. Model cost?', '0.015', 'Multiply model calls.', ['5 model calls.', '0.003 each.', eq('0.015 dollars')], check=0.015)
K.calc('e', 'An agent finished 42 of 60 test tasks. Success rate in percent?', '70', 'Finished over total.', ['42 / 60.', '= 0.7.', eq('70%')], check=70)
K.calc('m', 'Each step is right with chance 0.95. Chance 10 steps are all right? Give 3 decimals.', '0.599', 'Power.', ['0.95<sup>10</sup>.', 'Multiply 0.95 ten times.', eq('0.599')], check=0.599)
K.calc('m', 'A fixed 2,000 token prompt is resent on 8 steps, plus 600 tokens per earlier step. Total input tokens = sum over k = 0 to 7 of (2,000 + 600k)?', '32800', 'Two parts.', ['Fixed: 8 &times; 2,000 = 16,000.', 'Growing: 600 &times; (0 + 1 + ... + 7) = 600 &times; 28 = 16,800.', eq('32,800 tokens')], check=32800)
K.calc('h', 'With a check after every step that catches 80% of errors (then the step is redone correctly), per step success becomes 0.95 + 0.05 &times; 0.8. Chance 10 steps all right? Give 3 decimals.', '0.904', 'New per step rate, then power.', ['Per step: 0.95 + 0.04 = 0.99.', '0.99<sup>10</sup>.', eq('0.904')], check=0.904)
K.calc('h', 'An agent costs 0.12 dollars per task and succeeds 75% of the time. Cost per successful task in dollars?', '0.16', 'Divide by the success rate.', ['Every attempt costs 0.12.', 'Only 75% succeed.', eq('0.12 / 0.75 = 0.16 dollars')], check=0.16)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('loop', 'e', 'A scripted agent loop',
         '<p>Write <code>run_agent(actions, tools, max_steps)</code>. actions is a list of [name, args] pairs the model chooses in order. ["final", text] ends the run. For other names call tools[name](**args) and record the result. Return a dict: "results" (list of tool results in order), and "answer" (the final text, or "stopped" if max_steps tool calls were used before a final action, or "no answer" if actions ran out).</p>',
         '''
def run_agent(actions, tools, max_steps):
    # your code here
    pass
''', [('run_agent([["add", {"a": 1, "b": 2}], ["final", "3"]], {"add": lambda a, b: a + b}, 5)', {'results': [3], 'answer': '3'}),
      ('run_agent([["add", {"a": 1, "b": 1}], ["add", {"a": 2, "b": 2}], ["final", "x"]], {"add": lambda a, b: a + b}, 1)', {'results': [2], 'answer': 'stopped'}),
      ('run_agent([], {}, 3)', {'results': [], 'answer': 'no answer'})],
         '''
def run_agent(actions, tools, max_steps):
    results, used = [], 0
    for name, arg in actions:
        if name == "final":
            return {"results": results, "answer": arg}
        if used >= max_steps:
            return {"results": results, "answer": "stopped"}
        results.append(tools[name](**arg))
        used += 1
    return {"results": results, "answer": "no answer"}
''', 'Count tool calls, and check the limit before running the next tool.', '<p>This is the agent loop with a scripted model in place of a real one.</p>')
K.assign('chain', 'm', 'Compounded success',
         '<p>Write <code>success(p, n, catch)</code>. Each of n steps is right with chance p. A check after each step catches a fraction catch of the errors and fixes them. Return the chance all n steps end up right, (p + (1 &minus; p) &times; catch) to the power n, rounded to 3 decimals.</p>',
         '''
def success(p, n, catch):
    # your code here
    pass
''', [('success(0.95, 10, 0)', 0.599), ('success(0.95, 10, 0.8)', 0.904), ('success(0.9, 3, 0)', 0.729), ('success(1, 50, 0)', 1.0)],
         '''
def success(p, n, catch):
    step = float(p + (1 - p) * catch)
    return round(step ** n, 3)
''', 'Work out the per step rate first, then raise it to the power n.', '<p>This is why agents need checks between steps.</p>')

K.must('Agent', 'A model in a loop with tools, deciding its own next step until a goal or a limit. Workflows: steps fixed in code. Start with the simplest option.')
K.must('ReAct', 'Thought, action, observation, repeat (Yao 2022). In APIs: run tool_use blocks, return tool_result, loop until end_turn.')
K.must('Build', 'Clear tools, hard step limit, short results, cache fixed prompt and tools. Cost grows with every step.')
K.must('Plan and stop', 'Plan first, reflect on failures (Reflexion 2023), verify results, stop on goal, stuck, permission or limit, and report gaps.')
K.must('Risk', 'Errors compound (p<sup>n</sup>). Prompt injection, excessive agency (LLM06). Sandbox, least privilege, human approval, logs. Benchmarks: SWE-bench, tau-bench.')

T = K.topic(
    slug='ga-agent', topic='ga-agent', step=(1, 'How agents think and act', 'ga-a1', 'The agent loop, workflow patterns, and multi agent systems with memory.', 'Agents and MCP'),
    title='AI agents: the loop that thinks and acts', short='The agent loop', badge='1.1', minutes=55,
    lead='What an agent is and how it differs from a workflow, the think, act, observe loop you can step through, a complete agent with the Claude API, planning, reflection and stopping, and the risks that grow with autonomy.',
    desc='AI agent, agent loop, workflow, ReAct, thought, action, observation, tool calling, step limit, planning, reflection, Reflexion, verification, SWE-bench, tau-bench, compounding errors, excessive agency, prompt injection, sandbox, human approval',
    summary='The agent loop, ReAct, building an agent with tools and limits, planning and reflection, and agent risks.',
    keywords=['AI agent', 'ReAct', 'agent loop', 'tool use', 'excessive agency'],
    recap='<p>An agent is a model in a loop with tools. Give it clear tools and hard limits, let it plan and check its work, and keep risky actions behind a human yes.</p>',
    added='2026-12-02')
