# Tool use 2.2: code execution in sandboxes. Checked against: the Claude API code execution tool (a server tool that
# runs code in a sandboxed container on Anthropic's side), Anthropic's Claude Code sandboxing write up (October 2025:
# file system and network isolation using operating system features, bubblewrap on Linux and Seatbelt on macOS), the
# gVisor and Firecracker project pages (a user space kernel, and the microVM technology behind AWS Lambda), Pyodide
# (CPython compiled to WebAssembly, which runs inside the browser's own sandbox), and OWASP LLM05 Improper Output
# Handling and the OWASP Agentic Top 10 2026 ASI05 Unexpected Code Execution.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-sandbox')
K = Kit()

K.code('astcheck', r'''
# Layer 1: look at code before running it. Allow only a small safe subset of Python.
import ast

ALLOWED = (ast.Module, ast.Expr, ast.Assign, ast.Name, ast.Load, ast.Store, ast.Constant, ast.BinOp,
           ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Call, ast.List, ast.For, ast.AugAssign, ast.Compare,
           ast.Gt, ast.Lt, ast.If)
SAFE_CALLS = {"print", "sum", "len", "range", "min", "max", "round"}

def review(code):
    for node in ast.walk(ast.parse(code)):
        if not isinstance(node, ALLOWED):
            return "refused: " + type(node).__name__ + " is not allowed"
        if isinstance(node, ast.Call) and not (isinstance(node.func, ast.Name) and node.func.id in SAFE_CALLS):
            return "refused: only simple built in calls are allowed"
    return "ok to run"

print(review("sales = [120, 340, 90]\nprint(sum(sales))"))
print(review("import os\nos.remove('data.csv')"))
print(review("open('/etc/passwd').read()"))
''')

K.code('budget', r'''
# Layer 2: a step budget. A tiny interpreter that stops runaway loops, like a time limit does
def run_limited(program, max_steps):
    env, steps, pc = {"i": 0, "total": 0}, 0, 0
    while pc < len(program):
        steps += 1
        if steps > max_steps:
            return f"stopped after {max_steps} steps (time limit)", env
        op, *args = program[pc]
        if op == "add":
            env[args[0]] += args[1] if isinstance(args[1], int) else env[args[1]]
        elif op == "jump_if_less":
            if env[args[0]] < args[1]:
                pc = args[2]
                continue
        pc += 1
    return "finished in " + str(steps) + " steps", env

count_to_5 = [("add", "i", 1), ("add", "total", "i"), ("jump_if_less", "i", 5, 0)]
forever = [("add", "i", 0), ("jump_if_less", "i", 5, 0)]          # i never grows: an endless loop
print(run_limited(count_to_5, 30))
print(run_limited(forever, 30))
''')

K.code('allow', r'''
# Layer 4: an outgoing network allowlist. Everything not listed is blocked and logged.
from urllib.parse import urlparse

ALLOW = {"pypi.org", "files.pythonhosted.org", "api.example-weather.in"}
log = []

def fetch(url):
    host = urlparse(url).hostname or ""
    if host not in ALLOW:
        log.append(("blocked", host))
        return f"blocked: {host} is not on the allowlist"
    return f"ok: fetched {url}"

for u in ("https://pypi.org/simple/numpy/", "https://unknown-upload.example/drop", "http://169.254.169.254/latest"):
    print(fetch(u))
print("log:", log)
''')

SERVER = '''import anthropic

client = anthropic.Anthropic()
response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=4096,
    tools=[{"type": "code_execution_20250825", "name": "code_execution"}],
    messages=[{"role": "user", "content": "Here are monthly sales: 120, 340, 90, 410. "
               "Compute the mean and the month on month growth in percent."}],
)
for block in response.content:
    print(block.type)          # text, server_tool_use and its result blocks'''

TS_SAFE = r'''
// A tiny safe calculator for agent written expressions: a tokenizer and parser, never eval().
function calc(src: string): number {
  const tokens = src.match(/\d+(\.\d+)?|[-+*/()]/g) ?? [];
  if (tokens.join("") !== src.replace(/\s+/g, "")) throw new Error("only numbers and + - * / ( )");
  let i = 0;
  const peek = () => tokens[i];
  const next = () => tokens[i++];
  function factor(): number {
    const t = next();
    if (t === "(") { const v = expr(); next(); return v; }
    if (t === "-") return -factor();
    const n = Number(t);
    if (Number.isNaN(n)) throw new Error("unexpected " + t);
    return n;
  }
  function term(): number {
    let v = factor();
    while (peek() === "*" || peek() === "/") v = next() === "*" ? v * factor() : v / factor();
    return v;
  }
  function expr(): number {
    let v = term();
    while (peek() === "+" || peek() === "-") v = next() === "+" ? v + term() : v - term();
    return v;
  }
  return expr();
}

for (const s of ["3 * 45 + 2 * 12", "(120 + 340 + 90) / 3", "process.exit(1)"]) {
  try { console.log(s, "=", calc(s)); } catch (e) { console.log(s, "->", (e as Error).message); }
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why agents run code', f'''
{talk('Language models are good with words but unreliable with long sums and big tables. Ask a model to add up a thousand sales rows in its head and it may get it slightly wrong. Ask it to write a few lines of Python that add them up, run that code, and read the result, and it gets it right. That is why data analysis agents, coding agents and many research agents have a tool that runs code. The catch is that code can do anything the computer allows: delete files, read secrets, send data across the internet or loop forever. Running code a model wrote is like letting a talented stranger use your laptop. You want them to work, but in a separate room with only the things they need.')}
{wwh('A code execution tool lets the agent write a program, run it in an isolated environment, and read the output.',
     'Code makes maths, data work and file conversions exact and repeatable. But model written code is untrusted.',
     'Run it in a sandbox with layers: check the code, limit time and memory, give it its own small file system, block the network except an allowlist, and put it all in a separate container or virtual machine.')}
{scene('a science lab with a fume cupboard', '<p>Chemistry students do risky experiments inside a fume cupboard: glass walls, its own air supply, a switch to cut the gas. The experiment can go wrong without hurting anyone in the room. A code sandbox is the fume cupboard for agent written programs.</p>')}
''', kw=['code execution', 'untrusted code', 'sandbox', 'data analysis agent', 'coding agent'])

K.lesson('layers', 'Five layers of a sandbox', f'''
{talk('No single wall is enough, so sandboxes stack layers. First, checks before running: refuse obviously dangerous code. These are easy to get around, so they are only a first filter. Second, limits on time, memory and processes, so a mistake cannot freeze the machine. Third, a file system jail: the code sees only its own small working folder, never your home folder or secrets. Fourth, a network allowlist: outgoing connections are blocked except to a short list, such as the package mirror. Fifth, a separate container or virtual machine, so even if the code finds a bug and escapes its process, it lands somewhere with nothing valuable. Step through the animation to see which layer stops which problem.')}
{viz('agsandbox')}
{table(['Layer', 'Stops', 'Real examples'], [
    ['Checks before running', 'Obvious dangerous calls', 'AST allowlists, linters, policy rules'],
    ['Time, memory and process limits', 'Endless loops, memory bombs', 'Timeouts, cgroups, ulimit'],
    ['File system jail', 'Reading secrets, deleting files', 'A temporary working folder, read only mounts'],
    ['Network allowlist', 'Sending data out, calling unknown sites', 'Egress proxy with a host list'],
    ['Separate container or VM', 'Escapes through bugs', 'Docker, gVisor, Firecracker microVMs, WebAssembly']])}
''', kw=['sandbox layers', 'defence in depth', 'timeouts', 'file system jail', 'network allowlist', 'container', 'microVM'])

K.lesson('check', 'Layers you can build yourself', f'''
{talk('Here are three layers in small, readable Python. The first reads the code’s syntax tree and refuses anything outside a tiny safe set, such as imports or opening files. The second is a toy interpreter with a step budget, which is what a time limit does: the endless loop is stopped at 30 steps. The third is a network allowlist that blocks every host not on the list, including the special address that cloud machines use for their own credentials, which attackers love. In real systems these layers come from the operating system and from tools like containers and microVMs, but the ideas are exactly these.')}
{run('astcheck')}
{run('budget')}
{run('allow')}
{note('Never pass model output to eval() or exec() in your main process, and never build shell commands by pasting model text into a string. OWASP lists this as improper output handling and unexpected code execution.', 'warn')}
''', kw=['AST check', 'step budget', 'allowlist', 'eval', 'metadata endpoint', 'improper output handling'])

K.lesson('options', 'Sandbox options in practice', f'''
{talk('You rarely build a sandbox from scratch. Options range from the browser itself, where Python compiled to WebAssembly, called Pyodide, runs inside the browser’s own sandbox, as on these pages, to containers with Docker, to stronger isolation with gVisor, a kernel that runs in user space, or Firecracker, the microVM technology behind AWS Lambda. Hosted services give an agent a fresh sandbox per task. Model providers also offer server side code execution: Anthropic’s code execution tool runs the model’s code in a sandboxed container on Anthropic’s side with no internet access, so you never run it yourself. Coding agents on your laptop, such as Claude Code, can sandbox their own commands with operating system features, bubblewrap on Linux and Seatbelt on macOS, limiting which folders and network hosts commands may reach.')}
{table(['Option', 'Isolation', 'Good for'], [
    ['WebAssembly (Pyodide in a browser)', 'The browser sandbox', 'Teaching, light data work on the user’s machine'],
    ['Docker container', 'Process and file system isolation, shared kernel', 'Your own trusted jobs, dev machines'],
    ['gVisor', 'A user space kernel between code and host', 'Multi tenant code runners'],
    ['Firecracker microVM', 'A tiny virtual machine per task', 'Running untrusted code at scale'],
    ['Provider code execution tool', 'The provider’s sandbox', 'Analysis without running anything yourself'],
    ['OS sandbox for a local coding agent', 'Folder and network rules on your laptop', 'Coding agents on developer machines']])}
{sdk('server_code_execution.py', SERVER, {7: 'A server tool: the code runs in a sandbox on Anthropic’s side, not on your machine.', 8: 'The model writes and runs code to answer.', 11: 'Server tool calls and their results come back as content blocks.'})}
''', kw=['Pyodide', 'WebAssembly', 'Docker', 'gVisor', 'Firecracker', 'code execution tool', 'Claude Code sandbox', 'bubblewrap', 'Seatbelt'])

K.lesson('ts', 'A safe calculator in TypeScript', f'''
{talk('Sometimes the safest sandbox is no code at all. If an agent only needs arithmetic, give it a calculator that parses numbers and operators itself and refuses anything else. This TypeScript version is a small recursive descent parser. Feed it process dot exit and it refuses, because those characters are not numbers or operators.')}
{tsrun('safe_calc', TS_SAFE, {3: 'Split the text into numbers and operators only.', 4: 'If anything else was in the text, refuse.', 8: 'factor: a number, a minus sign or a bracketed expression.', 16: 'term: multiplication and division bind tighter.', 21: 'expr: addition and subtraction.', 29: 'Three inputs, the last one is refused.'})}
''', kw=['TypeScript', 'parser', 'safe calculator', 'no eval'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows model written code must not run on the main machine unprotected. A student builds checks, time limits and allowlists. A professional picks the right isolation, from WebAssembly to microVMs, and logs every run. An expert designs per task sandboxes with no secrets inside, tests escapes in an authorised lab and monitors for unusual behaviour.')}
{ladder(
    '<p>Run agent code in a separate, fenced space.</p>',
    '<p>Code checks, time and memory limits, a folder jail, a network allowlist.</p>',
    '<p>Containers, gVisor, Firecracker or provider sandboxes, chosen by risk. Logs for every run.</p>',
    '<p>Fresh sandboxes per task with no secrets, tested isolation and monitoring.</p>')}
{grow('Never run agent code unprotected.', 'Build the simple layers.', 'Pick and test real isolation.')}
{lab('Test your own limits safely', 'On your own computer, run a Docker container with no network (docker run --network none --memory 256m --cpus 1 python:3.14-slim) and a short script that loops forever. Watch the timeout you set kill it. Only ever test on your own machine.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: code makes maths and data work exact, but model written code is untrusted.',
    '<b>Five layers</b>: checks before running, time and memory limits, file system jail, network allowlist, separate container or VM.',
    '<b>Build</b>: AST allowlists, step budgets, egress allowlists. Never eval() model text.',
    '<b>Options</b>: Pyodide, Docker, gVisor, Firecracker, the provider code execution tool, OS sandboxes for coding agents.',
    '<b>No code at all</b> is safest when a parser or calculator will do.'],
    'Tool use 2.3: agents that use screens and browsers.')}
{files('Two tasks: check calls against an allowlist, and stop a loop with a step budget.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why let an agent write and run code?', ['It looks clever', 'Code makes maths and data work exact', 'It is free', 'Models cannot write text'], 1, 'Exact answers.', 'Better than adding in its head.')
K.quiz('e', 'Where should agent written code run?', ['On your main laptop as admin', 'In a sandbox', 'In the browser address bar', 'Nowhere'], 1, 'Fenced space.', 'Untrusted code needs isolation.')
K.quiz('e', 'Which layer stops an endless loop?', ['Network allowlist', 'Time limit', 'File jail', 'Code review'], 1, 'Time.', 'A timeout kills it.')
K.quiz('e', 'Which layer stops reading your SSH keys?', ['Time limit', 'File system jail', 'Memory limit', 'Jitter'], 1, 'Files.', 'The sandbox only sees its own folder.')
K.quiz('m', 'Why are code checks before running not enough alone?', ['They are slow', 'They are easy to get around', 'They are illegal', 'They need a GPU'], 1, 'Bypass.', 'So other layers stand behind them.')
K.quiz('m', 'What does a network allowlist do?', ['Speeds up the internet', 'Blocks outgoing connections except to listed hosts', 'Lists users', 'Encrypts files'], 1, 'Only listed hosts.', 'Stops data being sent out.')
K.quiz('m', 'Firecracker is', ['A browser', 'MicroVM technology behind AWS Lambda', 'A linter', 'A model'], 1, 'Tiny VMs.', 'Strong isolation per task.')
K.quiz('m', 'Anthropic’s code execution tool runs code', ['On your laptop', 'In a sandboxed container on Anthropic’s side', 'Inside the model', 'In your database'], 1, 'Server tool.', 'You never run it yourself.')
K.quiz('h', 'Why block 169.254.169.254 from a sandbox?', ['It is slow', 'Cloud machines serve their own credentials there', 'It is a game', 'It is IPv6'], 1, 'Metadata endpoint.', 'A classic way to steal cloud keys.')
K.quiz('h', 'Which is never acceptable?', ['A timeout', 'Passing model text to eval() in your main process', 'A read only mount', 'An allowlist'], 1, 'Improper output handling.', 'OWASP LLM05 and ASI05.')
K.quiz('x', 'Interview: design code execution for a multi customer data agent.', ['One shared container', 'A fresh microVM or gVisor sandbox per task, no secrets inside, egress allowlist, CPU, memory and time caps, logs', 'eval in the API server', 'Trust the model'], 1, 'Isolation per task.', 'Defence in depth plus monitoring.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A sandbox allows 30 seconds per run. A task makes 8 runs at most. Maximum seconds?', '240', 'Multiply.', ['30 s each.', '8 runs.', eq('240 seconds')], check=240)
K.calc('e', 'An allowlist has 3 hosts. The code tries 5 different hosts, 2 of them listed. How many are blocked?', '3', 'Subtract.', ['5 tried.', '2 allowed.', eq('3 blocked')], check=3)
K.calc('m', 'A microVM starts in 0.15 s and a task runs 1.35 s. What share of the time is start up, in percent?', '10', 'Start over total.', ['Total = 0.15 + 1.35 = 1.5 s.', '0.15 / 1.5 = 0.1.', eq('10%')], check=10)
K.calc('m', 'Memory cap 512 MB. A list of n numbers takes 8 bytes each (1 MB = 1,048,576 bytes). Largest n that fits?', '67108864', 'Bytes over 8.', ['512 &times; 1,048,576 = 536,870,912 bytes.', 'Divide by 8.', eq('67,108,864 numbers')], check=67108864)
K.calc('h', 'Each layer independently misses an attack with chance 0.1. With 4 layers, chance all miss?', '0.0001', 'Multiply misses.', ['0.1 &times; 0.1 = 0.01.', '&times; 0.1 &times; 0.1.', eq('0.0001')], check=0.0001)
K.calc('h', 'A step budget of 100 runs a loop of 3 steps per pass. How many full passes fit?', '33', 'Divide and round down.', ['100 / 3 = 33.3.', 'Only full passes count.', eq('33 passes')], check=33)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('calls', 'e', 'Allowlist the calls',
         '<p>Write <code>blocked_calls(calls, allowed)</code>. calls is a list of function names a program would call, allowed is a set. Return the sorted list of distinct names not in allowed.</p>',
         '''
def blocked_calls(calls, allowed):
    # your code here
    pass
''', [('blocked_calls(["print", "open", "eval", "open"], {"print", "sum"})', ['eval', 'open']), ('blocked_calls([], {"x"})', []), ('blocked_calls(["sum"], {"sum"})', [])],
         '''
def blocked_calls(calls, allowed):
    return sorted(set(calls) - set(allowed))
''', 'A set difference, then sorted.', '<p>An allowlist beats a blocklist: anything not named is refused.</p>')
K.assign('budget', 'm', 'A step budget',
         '<p>Write <code>count_steps(n, budget)</code> for a loop that runs n passes of 3 steps each. Return ["finished", steps] if 3n fits in the budget, else ["stopped", budget].</p>',
         '''
def count_steps(n, budget):
    # your code here
    pass
''', [('count_steps(5, 100)', ['finished', 15]), ('count_steps(50, 100)', ['stopped', 100]), ('count_steps(0, 10)', ['finished', 0])],
         '''
def count_steps(n, budget):
    steps = 3 * n
    return ["finished", steps] if steps <= budget else ["stopped", budget]
''', 'Compare 3n with the budget.', '<p>Every sandbox has a budget like this, in seconds or in instructions.</p>')

K.must('Why', 'Code makes maths and data exact. Model written code is untrusted, so it runs in a sandbox, never via eval() in your process.')
K.must('Five layers', 'Checks before running, time/memory/process limits, file system jail, network allowlist, separate container or VM.')
K.must('Options', 'Pyodide (WebAssembly), Docker, gVisor (user space kernel), Firecracker microVMs (AWS Lambda), provider code execution tool, OS sandboxes (bubblewrap, Seatbelt).')
K.must('Network', 'Egress allowlist. Block the cloud metadata address 169.254.169.254. Log blocked hosts.')
K.must('Simplest', 'If a calculator or parser will do, give that instead of a code runner.')

T = K.topic(
    slug='ag-sandbox', topic='ag-sandbox', step=(2, 'Structured output, code and screens', 'ag-t2', 'Getting data in an exact shape, running code in a sandbox, and using screens and browsers.', 'Tool use'),
    title='Letting agents run code safely: sandboxes', short='Code sandboxes', badge='2.2', minutes=45,
    lead='Why agents run code, the five layers of a sandbox, layers you can build yourself, real options from WebAssembly to Firecracker microVMs and provider code execution, and a safe calculator in TypeScript.',
    desc='code execution, sandbox, untrusted code, defence in depth, AST check, step budget, timeout, memory limit, file system jail, network allowlist, metadata endpoint, Docker, gVisor, Firecracker, Pyodide, WebAssembly, code execution tool, Claude Code sandbox, eval, TypeScript',
    summary='Why agents run code, sandbox layers, allowlists and budgets, and real isolation options.',
    keywords=['code execution', 'sandbox', 'isolation', 'allowlist'],
    recap='<p>Model written code is untrusted. Run it behind several layers: checks, limits, a folder jail, a network allowlist and a separate container or microVM.</p>',
    added='2026-12-07')
