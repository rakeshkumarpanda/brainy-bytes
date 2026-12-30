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
<h3>Adding up in your head</h3>
<p>Somebody reads out 1,000 receipts to you, one after another, and at the end asks for the sum. You listened, you tried hard, and you say, &ldquo;About 84,000.&rdquo; Nobody would blame you. But nobody would put it into the accounts either.</p>
<p>If on the other hand you are allowed to use a calculator, it is simple. You do not have to be good at adding. You only have to know that it has to be added.</p>
<p>A language model is in exactly this position. It is brilliant with words and astonishingly weak at long sums. It does not calculate, it continues a text, and a text that looks like a sum is not a sum. But it can write a small program that adds up. If somebody runs this program and gives it the result, it is right, with 1,000 receipts and with a million.</p>
<p>This is why nearly all agents that work with data or with software have a tool that runs code.</p>
{wwh('A code execution tool lets the agent write a program, run it in an isolated environment, and read the output.',
     'Code makes maths, data work and file conversions exact and repeatable. But model written code is untrusted.',
     'Run it in a sandbox with layers: check the code, limit time and memory, give it its own small file system, block the network except an allowlist, and put it all in a separate container or virtual machine.')}
<h3>A talented stranger at your computer</h3>
<p>Now comes the other side. Code can do everything that the computer allows. It can add up receipts. It can also delete all your photographs, read your passwords or run round in circles for ever.</p>
<p>The model does not mean any harm. But imagine that you let a very talented stranger use your laptop. They are supposed to repair a table. They are nice and skilled. They type quickly, and you do not understand half of it. At some point they type a command that tidies up a folder, and it is the wrong folder. They are terribly sorry. Your photographs are gone.</p>
<p>There is a second possibility. The stranger is nice, but they do everything that is written on slips of paper lying around. And somebody has put a slip there.</p>
<p>In neither of the two cases does it help to look for a nicer stranger. It helps to give them a room of their own, with a computer of its own on which there is only the table. There they may do whatever they want.</p>
{scene('a science lab with a fume cupboard', '<p>Chemistry students do risky experiments inside a fume cupboard: glass walls, its own air supply, a switch to cut the gas. The experiment can go wrong without hurting anyone in the room. A code sandbox is the fume cupboard for agent written programs.</p>')}
<h3>What a sandbox is</h3>
<p>This room is called a sandbox. The word comes from the playground. Children dig, build and destroy things there, and the garden next to it remains whole. The edge of the box is the important thing. It is not there because the children are bad. It is there so that nobody has to stand next to them and say &ldquo;Careful!&rdquo; all the time.</p>
<p>A good sandbox makes an agent more free. If you know that nothing can happen, you do not have to approve each command. You can let it try out ten things, eight of which fail. Without a sandbox you have to choose between two bad things: either you look at everything, and then you could just as well do it yourself. Or you look away.</p>
''', kw=['code execution', 'untrusted code', 'sandbox', 'data analysis agent', 'coding agent'])

K.lesson('layers', 'Five layers of a sandbox', f'''
<h3>A castle does not have only one wall</h3>
<p>If you visit an old castle, you first come to a moat. Behind it is a wall. Behind it a yard, on which everybody can be seen. Then a second, higher wall. And at the very back, in the tower, is what matters. The builders did not think that the first wall was bad. They knew that every wall falls at some point. One day it is foggy, one day somebody leaves a gate open.</p>
<p>With a sandbox it is the same. There are five layers, and each has a known weakness which the next one covers.</p>
{viz('agsandbox')}
<h3>Send code through the layers</h3>
<p>In the animation you choose what the code wants to do, and then follow it from layer to layer. Start with the endless loop. This is the most common case of all, a mistake that every person who programs has made. The first layer, the check before it runs, lets it through. How could it notice? &ldquo;while true&rdquo; is not forbidden, and it is often correct. The second layer stops it: after 30 seconds the time is up. The model gets the message, &ldquo;stopped after 30 seconds,&rdquo; understands, and corrects its loop.</p>
<p>Now take the code that wants to read keys from your home folder. It is quick, so the time limit does not help. Follow it up to the layer that stops it. In its world the folder simply does not exist. It does not say, &ldquo;Forbidden.&rdquo; It says, &ldquo;There is no such file.&rdquo; This is an elegant kind of protection. You cannot steal what is not there.</p>
<p>Then the normal code. It goes through all five and brings back its result. This is important as well. A sandbox that stops everything is useless. Try all the entries in the list, and each time write down which layer it was. You will find that each of them is needed for at least one.</p>
{table(['Layer', 'Stops', 'Real examples'], [
    ['Checks before running', 'Obvious dangerous calls', 'AST allowlists, linters, policy rules'],
    ['Time, memory and process limits', 'Endless loops, memory bombs', 'Timeouts, cgroups, ulimit'],
    ['File system jail', 'Reading secrets, deleting files', 'A temporary working folder, read only mounts'],
    ['Network allowlist', 'Sending data out, calling unknown sites', 'Egress proxy with a host list'],
    ['Separate container or VM', 'Escapes through bugs', 'Docker, gVisor, Firecracker microVMs, WebAssembly']])}
<h3>The five in ordinary words</h3>
<p>Checks beforehand are like the look into the bag at the entrance. They find what is obvious. Whoever really wants to hide something will manage it. So they are a filter and never the only wall.</p>
<p>Limits on time and memory are like the parking meter. They do not ask what you want. They only say for how long.</p>
<p>The separate file system is the room with only what is needed for the task. Your photographs are not locked away in it. They are in another house.</p>
<p>The network allowlist is the telephone that can only dial five numbers. Of all the layers this is perhaps the most underestimated. Suppose that code does manage to read something that it should not. As long as it cannot send it anywhere, hardly any harm has been done. A thief who does not get out of the building has not stolen anything.</p>
<p>And the separate machine is the moat. If everything else fails, the code finds itself on a small, empty computer that is thrown away in a minute.</p>
''', kw=['sandbox layers', 'defence in depth', 'timeouts', 'file system jail', 'network allowlist', 'container', 'microVM'])

K.lesson('check', 'Layers you can build yourself', f'''
<h3>Building a small wall yourself</h3>
<p>You only really understand how something protects when you have built it once in small. Here are three of the five layers, each in a few lines. They are models for understanding, like a ship in a bottle. Nobody crosses the ocean in one.</p>
{run('astcheck')}
<h3>The first: looking before running</h3>
<p>The program does not run the code that it is given. It reads it. Python can turn a text into a tree, in which it says, &ldquo;here is an assignment, here is a call, here is an import&rdquo;. The check goes through this tree and has a list of what is permitted.</p>
<p>The first piece of code is ordinary arithmetic: &ldquo;ok to run&rdquo;. The second wants to fetch a module: &ldquo;Import is not allowed&rdquo;. The third calls something that is not on the list: &ldquo;only simple built in calls are allowed&rdquo;.</p>
<p>Notice how the list is built. It says what is permitted, and everything else is forbidden. You could also do it the other way round and list what is forbidden. This is much easier and nearly always wrong. You would have to think of everything that somebody could ever come up with. A list of guests at a wedding is short. A list of all the people who are not invited would be very long, and one would be missing from it.</p>
{run('budget')}
<h3>The second: a budget of steps</h3>
<p>Here a tiny calculating machine runs, and it counts along. The first program adds up the numbers from 1 to 5, needs 15 steps, and the total is 15. The second would never finish. After 30 steps it is over: &ldquo;stopped after 30 steps (time limit)&rdquo;.</p>
<p>You cannot find out beforehand, by looking, whether a program will ever finish. This has been proved, by Alan Turing in 1936, and it applies to every method there will ever be. This is why there is no way round the clock. If you cannot know whether something will end, you have to decide on when it ends.</p>
{run('allow')}
<h3>The third: a telephone with few numbers</h3>
<p>Four lines. pypi.org is on the list, from there you fetch packages for Python. The next is an unknown address, blocked. The third is the interesting one: 169.254.169.254. This is not an address on the internet. Machines that are rented in the cloud find information about themselves there, including, in the worst case, temporary keys for the company&rsquo;s account. Every program that runs on this machine can ask there. This is why this address belongs on no list, and good providers have built in additional protection.</p>
<p>And the last line is a log. It says what was attempted. Blocking alone is half of the job. If a sandbox that is supposed to add up receipts wants to talk to an unknown address, then you want to know this. Perhaps it was a mistake. Perhaps there was a sentence in one of the receipts that did not belong there.</p>
{note('Never pass model output to eval() or exec() in your main process, and never build shell commands by pasting model text into a string. OWASP lists this as improper output handling and unexpected code execution.', 'warn')}
''', kw=['AST check', 'step budget', 'allowlist', 'eval', 'metadata endpoint', 'improper output handling'])

K.lesson('options', 'Sandbox options in practice', f'''
<h3>You do not have to forge your own lock</h3>
<p>For your flat you buy a lock. You do not forge it yourself, although it would be interesting. With sandboxes it is the same. There are people who have been doing nothing else for ten years. Your job is to choose the right strength.</p>
{table(['Option', 'Isolation', 'Good for'], [
    ['WebAssembly (Pyodide in a browser)', 'The browser sandbox', 'Teaching, light data work on the user’s machine'],
    ['Docker container', 'Process and file system isolation, shared kernel', 'Your own trusted jobs, dev machines'],
    ['gVisor', 'A user space kernel between code and host', 'Multi tenant code runners'],
    ['Firecracker microVM', 'A tiny virtual machine per task', 'Running untrusted code at scale'],
    ['Provider code execution tool', 'The provider’s sandbox', 'Analysis without running anything yourself'],
    ['OS sandbox for a local coding agent', 'Folder and network rules on your laptop', 'Coding agents on developer machines']])}
<h3>From the light to the heavy one</h3>
<p>The lightest is the browser. A web page has never been allowed to read your files, and people have been working on this protection for 30 years. If you run Python in it, compiled to WebAssembly and called Pyodide, it inherits this protection. This is how the programs on this page run when you press the button. It costs nobody anything, and if something goes wrong, you close the tab.</p>
<p>A Docker container is like a flat in an apartment building. It has its own door, its own rooms. But all of them share the foundation, the kernel of the operating system. If somebody finds a hole in the foundation, they get to the neighbours. For your own code this is quite sufficient. For code from strangers it is thought to be too little.</p>
<p>gVisor puts a second floor in between. The code talks to a copy of the kernel, and only this one talks to the real one. Firecracker goes further and gives each task a tiny computer of its own that starts in a fraction of a second. A great part of what is called &ldquo;serverless&rdquo; at Amazon runs on it. This is the detached house with a garden all round.</p>
<p>And you can let somebody else do it. The large providers of models run the code themselves, in a container without internet. You do not even see the computer.</p>
<p>The last row concerns you personally when you let a coding agent work on your laptop. Such agents can put their own commands in a cage, with means that the operating system already has, bubblewrap on Linux and Seatbelt on macOS. You determine which folders may be written to and which addresses may be reached. If you use such an agent, look for this setting today.</p>
{sdk('server_code_execution.py', SERVER, {7: 'A server tool: the code runs in a sandbox on Anthropic’s side, not on your machine.', 8: 'The model writes and runs code to answer.', 11: 'Server tool calls and their results come back as content blocks.'})}
<h3>How little code it is</h3>
<p>In the listing one line is new: among the tools there is one that you did not write. The model writes a program, the provider runs it, and what came out is in the answer. You carried out nothing yourself and had to protect nothing.</p>
<p>The price for this is that your data go there. If there are names of patients in the table, then this is a question for somebody other than you.</p>
<h3>How do you choose</h3>
<p>Ask who writes the code and what is lying next to it. Code from a model that works on your data and on nothing else: a container without network access is a good start. Code from a model that reads websites or e-mails, so that strangers have an influence on it: a real separate machine. Code for many different customers on the same hardware: a separate machine per task, always. And if you only need some arithmetic, read the next lesson. Perhaps you do not need any of it.</p>
''', kw=['Pyodide', 'WebAssembly', 'Docker', 'gVisor', 'Firecracker', 'code execution tool', 'Claude Code sandbox', 'bubblewrap', 'Seatbelt'])

K.lesson('ts', 'A safe calculator in TypeScript', f'''
<h3>A pocket calculator does not need a guard</h3>
<p>In a school the children need something to calculate with. You could give each of them a laptop, and then put up filters, rules and supervision. Or you give them a pocket calculator. It has twelve keys for numbers and signs. You cannot do anything bad with it, since there is no key for it.</p>
<p>This is the most beautiful form of safety. Not a guard who says no but a thing that cannot do it.</p>
{tsrun('safe_calc', TS_SAFE, {3: 'Split the text into numbers and operators only.', 4: 'If anything else was in the text, refuse.', 8: 'factor: a number, a minus sign or a bracketed expression.', 16: 'term: multiplication and division bind tighter.', 21: 'expr: addition and subtraction.', 29: 'Three inputs, the last one is refused.'})}
<h3>A calculator with no back door</h3>
<p>The easy way in JavaScript would be eval, a function that runs any text as a program. &ldquo;2 + 3 * 4&rdquo; gives 14. But the text could just as well say, &ldquo;End the program.&rdquo; It would do that too.</p>
<p>The version here reads the text by itself. In the first step it cuts it up into numbers and signs. If anything is left over that is neither of the two, it refuses. &ldquo;process.exit()&rdquo; consists of letters, and there are no letters in this world. It was not recognised as dangerous. It was simply not understood.</p>
<p>Then there are three small functions that call one another. The first deals with a single number or a bracket. The second with times and divided by. The third with plus and minus. Since the third asks the second first, multiplication comes before addition, as you learned at school. This is called a recursive descent parser, and it is one of the most beautiful small programs that you can write yourself.</p>
<p>Before you build a sandbox, ask yourself every time what the agent really needs. &ldquo;It has to be able to calculate.&rdquo; Then give it a calculator. &ldquo;It has to filter tables.&rdquo; Then perhaps give it a tool with five kinds of filter. Only when you notice that you are adding something new to it every week does it need a real programming language, and with it a real cage.</p>
''', kw=['TypeScript', 'parser', 'safe calculator', 'no eval'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run agent code in a separate, fenced space.</p>',
    '<p>Code checks, time and memory limits, a folder jail, a network allowlist.</p>',
    '<p>Containers, gVisor, Firecracker or provider sandboxes, chosen by risk. Logs for every run.</p>',
    '<p>Fresh sandboxes per task with no secrets, tested isolation and monitoring.</p>')}
{grow('Never run agent code unprotected.', 'Build the simple layers.', 'Pick and test real isolation.')}
<h3>A second example: the kitchen of a television show</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a television show amateurs cook. They are nervous, the lights are hot, and sometimes something burns. The production manager, Mr Ferreira, has to make sure that the studio is still standing in the evening. Let us look at how he has thought about it.</p>
<p>Before the recording somebody goes through the recipes. &ldquo;You want to flambé with half a bottle of rum? No.&rdquo; This is the check beforehand. It catches what is obvious. It does not catch that somebody forgets a tea towel on the stove.</p>
<p>Each cooker has a clock. After 60 minutes the power goes off, no matter what is in the pot. There was a lot of discussion about that. A candidate once lost her cake because of it. But since then nobody has had to run back into the studio at night because of a hotplate that was left on. This is the time limit.</p>
<p>In each kitchen there are only the things that belong to it. The knives of the professional chef, the wine of the sponsor and the handbags of the audience are in another room. If a candidate spills something, it lands on a tiled floor. This is the separate file system.</p>
<p>The candidates have no telephones on them. It is a competition, after all. They can call one single number, the first-aid room. This is the allowlist.</p>
<p>And the whole set of kitchens is not in the television building but in a hall of its own, across the yard. If there really is a fire, the hall burns down and not the station. In twenty years this has never been necessary. He still pays the rent for the hall every month. This is the separate machine.</p>
<p>Once a journalist asked him whether all this was not rather a lot of mistrust towards some nice people. He answered, &ldquo;On the contrary. Because of it they may do whatever they like. In my mother&rsquo;s kitchen I was not even allowed to touch the pepper mill.&rdquo;</p>
<p>This is the best sentence that one can say about sandboxes. Boundaries that are fixed on the outside make freedom on the inside possible. An agent in a good sandbox may try things out, fail, delete everything and start again. An agent without one needs somebody standing next to it who holds their breath.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I read through the code before it runs, so I do not need a sandbox.&rdquo; With the first ten pieces of code you do that carefully. With the fiftieth you look at the beginning. With the two-hundredth you press Enter. This is not because of a weak character. It is how attention works, and it is the same with pilots and with nurses. A sandbox does not get tired.</p>
<p>And the opposite is wrong too: &ldquo;I have a container, so I am safe.&rdquo; Look at what you have passed into it. If your home folder is mounted in there and a key for the cloud is in the environment, you have built a beautiful cage and put the family silver in it.</p>
{lab('Test your own limits safely', 'On your own computer, run a Docker container with no network (docker run --network none --memory 256m --cpus 1 python:3.14-slim) and a short script that loops forever. Watch the timeout you set kill it. Only ever test on your own machine.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Imagine that a neighbour&rsquo;s child, nine years old, clever and curious, is to spend an afternoon in your flat, and you have to work in the next room. Write down what you would do beforehand. Next to each point write which of the five layers it is. Is there one that you have not used at all? Is there something that you would rather say than do, &ldquo;Please do not go into the bedroom&rdquo;, although there is a key for it?</p>
<p>Then look at the last computer program that you let run without knowing it. What could it have reached?</p>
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
