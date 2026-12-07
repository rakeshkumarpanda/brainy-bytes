# Foundations 2.2: set up the agent lab. Install steps checked against the official pages: uv (astral.sh install.sh and
# install.ps1, uv init, uv add), Node.js LTS downloads, the Anthropic Python SDK (pip package anthropic, reads
# ANTHROPIC_API_KEY) and TypeScript SDK (@anthropic-ai/sdk), the MCP SDKs (Python package mcp, TypeScript
# @modelcontextprotocol/sdk) and MCP Inspector (npx @modelcontextprotocol/inspector), and Ollama (install.sh,
# install.ps1, ollama pull, OpenAI compatible endpoint at http://localhost:11434/v1).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, term
from cykit import talk
from agkit import see, tsrun, sdk, lab, setup, stack

chapter('ag-lab')
K = Kit()

K.code('check', r'''
# Check your lab: which keys are set (never print a whole key) and which Python you run
import os, sys, platform

def mask(value):
    return value[:7] + "..." + value[-4:] if value and len(value) > 12 else ("set" if value else "missing")

print("Python", sys.version.split()[0], "on", platform.system() or "the browser")
for name in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "OLLAMA_HOST"):
    print(f"{name:18} {mask(os.environ.get(name, ''))}")
''')

K.code('swap', r'''
# One small interface, many providers. Swap the model without touching the agent.
class ScriptedModel:                       # free, offline, for learning and for tests
    def __init__(self, replies):
        self.replies = list(replies)
    def reply(self, messages):
        return self.replies.pop(0)

class EchoModel:                           # another stand in: repeats the last user message
    def reply(self, messages):
        return "You said: " + messages[-1]["content"]

def ask(model, question):
    messages = [{"role": "user", "content": question}]
    return model.reply(messages)

for model in (ScriptedModel(["The capital of India is New Delhi."]), EchoModel()):
    print(type(model).__name__, "->", ask(model, "What is the capital of India?"))
''')

PY_REAL = '''import anthropic

client = anthropic.Anthropic()               # reads ANTHROPIC_API_KEY
reply = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=300,
    messages=[{"role": "user", "content": "Say hello to a new agent builder in one line."}],
)
print(reply.content[0].text)
print(reply.usage.input_tokens, "tokens in,", reply.usage.output_tokens, "tokens out")'''

TS_REAL = '''import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic();               // reads ANTHROPIC_API_KEY
const reply = await client.messages.create({
  model: "claude-haiku-5-5",
  max_tokens: 300,
  messages: [{ role: "user", content: "Say hello to a new agent builder in one line." }],
});
const first = reply.content[0];
if (first.type === "text") console.log(first.text);'''

OLLAMA = '''from openai import OpenAI

# Ollama serves an OpenAI compatible API on your own computer. No key leaves your machine.
client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")   # the key is ignored
reply = client.chat.completions.create(
    model="llama3.2",
    messages=[{"role": "user", "content": "Name three tools a travel agent needs."}],
)
print(reply.choices[0].message.content)'''

TS_SWAP = r'''
// One interface, many models. The agent code only knows the interface.
interface Model {
  reply(messages: { role: string; content: string }[]): string;
}

class Scripted implements Model {
  constructor(private replies: string[]) {}
  reply(): string {
    return this.replies.shift() ?? "(no more replies)";
  }
}

class Echo implements Model {
  reply(messages: { role: string; content: string }[]): string {
    return "You said: " + messages[messages.length - 1].content;
  }
}

function ask(model: Model, q: string): string {
  return model.reply([{ role: "user", content: q }]);
}

for (const m of [new Scripted(["New Delhi."]), new Echo()]) {
  console.log(m.constructor.name, "->", ask(m, "Capital of India?"));
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('plan', 'What your agent lab needs', f'''
{talk('Before building real agents you need a small lab on your own computer. It has five parts. Python, managed by a fast tool called uv. Node.js with TypeScript for the TypeScript examples. An API key for at least one hosted model, kept safely. Optionally a local model through Ollama, which is free and keeps data on your machine. And the MCP Inspector, a small web tool for testing MCP servers. Every program in this subject’s lessons also runs in your browser with a scripted model, so you can learn without spending anything. The lab is for when you want a real model to do the thinking.')}
{stack([
    ['uv', 'Installs Python, makes projects and virtual environments, adds packages fast', 'All Python work'],
    ['Node.js LTS with TypeScript and tsx', 'Runs TypeScript files directly with npx tsx file.ts', 'All TypeScript work'],
    ['anthropic and @anthropic-ai/sdk', 'Official Claude SDKs for Python and TypeScript', 'Calling a hosted model'],
    ['openai (Python)', 'Also talks to any OpenAI compatible server, such as Ollama', 'Local models'],
    ['Ollama', 'Runs open models on your own computer', 'Free, private practice'],
    ['mcp and @modelcontextprotocol/sdk', 'Official MCP SDKs', 'The MCP section'],
    ['MCP Inspector', 'A web page to call your MCP server’s tools by hand', 'Testing servers']])}
''', kw=['agent lab', 'uv', 'Node.js', 'TypeScript', 'Ollama', 'MCP Inspector', 'SDK'])

K.lesson('python', 'Set up Python with uv', f'''
{talk('uv is a fast Python package and project manager from Astral. One command installs it, and it can install Python itself, so you do not need an admin to set up anything. uv init makes a new project folder with a pyproject file, and uv add installs packages into the project’s own virtual environment. uv run runs a file inside that environment. Follow the steps for your system, then run the check program below on your own computer to see which keys are set.')}
{setup('Python and uv', [
    ('macOS and Linux:', 'run <code>curl -LsSf https://astral.sh/uv/install.sh | sh</code> in a terminal.'),
    ('Windows:', 'run <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>.'),
    ('Make a project:', '<code>uv init agent-lab</code>, then <code>cd agent-lab</code>.'),
    ('Add packages:', '<code>uv add anthropic openai mcp</code>.'),
    ('Run a file:', '<code>uv run check.py</code>. uv uses the project’s own environment.')])}
{run('check')}
''', kw=['uv', 'install Python', 'virtual environment', 'uv add', 'uv run'])

K.lesson('node', 'Set up Node.js and TypeScript', f'''
{talk('For TypeScript you need Node.js. Install the current long term support version from the official Node.js site or with a version manager. Then, inside a project folder, add TypeScript and tsx, a tool that runs TypeScript files directly. The Claude SDK and the MCP SDK are normal npm packages. Every TypeScript program on these pages also opens in the Code Playground with the Try button, where it runs line by line without installing anything.')}
{setup('Node.js and TypeScript', [
    ('Install Node.js:', 'download the LTS version from nodejs.org, or use a version manager such as nvm or fnm. Check with <code>node --version</code>.'),
    ('Make a project:', '<code>mkdir agent-ts</code>, <code>cd agent-ts</code>, <code>npm init -y</code>.'),
    ('Add tools:', '<code>npm install -D typescript tsx</code>.'),
    ('Add SDKs:', '<code>npm install @anthropic-ai/sdk @modelcontextprotocol/sdk zod</code>.'),
    ('Run a file:', '<code>npx tsx agent.ts</code>.')])}
{tsrun('models', TS_SWAP, {2: 'An interface: any class with a reply method can be a model.', 6: 'A scripted model for tests and learning.', 9: '?? gives a fallback when the list is empty.', 13: 'Another stand in that echoes the user.', 19: 'The agent code only knows the interface, so models can be swapped.'})}
''', kw=['Node.js', 'TypeScript', 'tsx', 'npm', 'interface'])

K.lesson('keys', 'API keys and safety', f'''
{talk('A hosted model needs an API key, a long secret string that bills your account. Treat it like a bank card number. Never type it into code, because code gets copied, shared and committed to Git, and bots scan public GitHub for keys within minutes. Put it in an environment variable, or for learning in a file called dot env that is listed in dot gitignore. The official SDKs read the variable ANTHROPIC API KEY or OPENAI API KEY by themselves. In companies, keys live in a secret manager. Always set a monthly spending limit in the provider console, so a looping agent cannot run up a big bill. Step through the animation to see where a key leaks.')}
{viz('agkeys')}
{term(['export ANTHROPIC_API_KEY="sk-ant-..."     # macOS and Linux, this terminal only', 'setx ANTHROPIC_API_KEY "sk-ant-..."       # Windows, new terminals', 'echo ".env" >> .gitignore                 # keep a .env file out of Git'])}
{note('If a key ever leaks, revoke it in the provider console at once and make a new one. Deleting the commit is not enough, because copies already exist.', 'warn')}
''', kw=['API key', 'environment variable', '.env', '.gitignore', 'secret manager', 'spending limit'])

K.lesson('first', 'Your first real model call', f'''
{talk('With a key set, here is a first real call in each language. Both send one user message and print the text of the reply. The model id names which model to use, and max tokens caps the length of the reply. These two listings run on your own computer only, because they need your key and cost a tiny amount. If you prefer free and private, install Ollama, pull a small open model and call it through its OpenAI compatible endpoint. Smaller local models are weaker at tool use than large hosted ones, which is fine for learning the plumbing.')}
{sdk('first_call.py', PY_REAL, {1: 'The official Python SDK.', 3: 'The client reads ANTHROPIC_API_KEY from the environment.', 5: 'A small, fast and cheap model id.', 6: 'The longest reply you allow, in tokens.', 9: 'The reply is a list of content blocks. The first is text here.', 10: 'usage tells you the tokens you pay for.'})}
{sdk('first_call.ts', TS_REAL, {1: 'The official TypeScript SDK.', 4: 'await works at the top level of an ES module run with tsx.', 9: 'Check the block type before reading text.'}, 'typescript')}
{setup('A free local model with Ollama', [
    ('macOS and Linux:', '<code>curl -fsSL https://ollama.com/install.sh | sh</code>. On a Mac you can also download the app from ollama.com.'),
    ('Windows:', 'run <code>irm https://ollama.com/install.ps1 | iex</code> in PowerShell, or download the installer.'),
    ('Get a model:', '<code>ollama pull llama3.2</code> (about 2 GB).'),
    ('Try it:', '<code>ollama run llama3.2</code> and type a question.')])}
{sdk('local_model.py', OLLAMA, {1: 'The OpenAI SDK can talk to any compatible server.', 4: 'Ollama listens on port 11434 on your own computer.', 6: 'Any model you pulled.'})}
{run('swap')}
''', kw=['first API call', 'model id', 'max_tokens', 'Ollama', 'local model', 'OpenAI compatible'])

K.lesson('inspector', 'The MCP Inspector and your folders', f'''
{talk('The last tool is the MCP Inspector. It is a small web app you start with one npx command. It connects to an MCP server, lists its tools and lets you call them by hand, which is the fastest way to test a server before any model touches it. Then make a tidy folder layout: one folder for Python experiments, one for TypeScript, and one for MCP servers, each in Git with a gitignore that lists dot env.')}
{term(['npx @modelcontextprotocol/inspector             # opens the Inspector in your browser', 'npx @modelcontextprotocol/inspector uv run server.py   # start and inspect a Python server'])}
{table(['Folder', 'What goes in it'], [
    ['agent-lab/', 'Python agents (uv project)'],
    ['agent-ts/', 'TypeScript agents (npm project)'],
    ['mcp-servers/', 'Your MCP servers, one folder each'],
    ['.env', 'Keys for learning, listed in .gitignore'],
    ['evals/', 'Test tasks and graders, from the Evaluation section']])}
{see('agents', 'ag-mcpserver', 'Build your first MCP server', 'Use the Inspector there to call your own tools.')}
''', kw=['MCP Inspector', 'npx', 'project layout', 'Git'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner runs the in browser programs. A student installs uv and Node, keeps keys safe and makes a first real call. A professional sets spending limits, uses secret managers and local models for private data. An expert builds a lab where models can be swapped behind one interface and every run is logged and repeatable.')}
{ladder(
    '<p>Run the programs in the page. No install needed.</p>',
    '<p>uv, Node, TypeScript, an API key in an environment variable, a first real call.</p>',
    '<p>Spending limits, secret managers, Ollama for private data, the MCP Inspector for testing.</p>',
    '<p>A swappable model interface, logged and repeatable runs, local and hosted models side by side.</p>')}
{grow('Run the browser programs.', 'Install the lab and call a model.', 'Make the lab safe and repeatable.')}
{lab('Build the lab', 'Install uv and Node. Make agent-lab and agent-ts. Put your key in a .env file listed in .gitignore. Run first_call.py and first_call.ts. Install Ollama, pull llama3.2, run local_model.py. Finally start the MCP Inspector once. Write down every version number you installed.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Lab</b>: uv for Python, Node LTS with TypeScript and tsx, official SDKs, Ollama, MCP Inspector.',
    '<b>Keys</b>: environment variables or a secret manager, never in code. Set spending limits. Revoke at once if leaked.',
    '<b>First call</b>: client.messages.create with model, max_tokens and messages. Read text from content blocks.',
    '<b>Local</b>: Ollama serves an OpenAI compatible API at localhost:11434/v1.',
    '<b>Design</b>: one model interface so you can swap scripted, local and hosted models.'],
    'Tool use 1.1: designing tools that models use well.')}
{files('Two tasks: mask a secret safely, and pick a model from a simple config.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Where should an API key go for learning?', ['In the code', 'In an environment variable or a .env file in .gitignore', 'In a public chat', 'In the file name'], 1, 'Out of the code.', 'Code gets shared and committed.')
K.quiz('e', 'What does uv do?', ['Draws diagrams', 'Installs Python and packages and runs projects', 'Trains models', 'Hosts websites'], 1, 'Python tool.', 'A fast package and project manager.')
K.quiz('e', 'Which command runs a TypeScript file directly?', ['python file.ts', 'npx tsx file.ts', 'java file.ts', 'go run file.ts'], 1, 'tsx.', 'tsx compiles and runs in one step.')
K.quiz('e', 'Why use Ollama?', ['It is a hosted model', 'It runs open models free on your own computer', 'It replaces Python', 'It stores keys'], 1, 'Local.', 'Data stays on your machine.')
K.quiz('m', 'A key was pushed to a public repo. First action?', ['Delete the commit and relax', 'Revoke the key in the console and make a new one', 'Change the file name', 'Ignore it'], 1, 'Copies already exist.', 'Bots scan public repos within minutes.')
K.quiz('m', 'Which environment variable do the Claude SDKs read?', ['CLAUDE_KEY', 'ANTHROPIC_API_KEY', 'API', 'KEY'], 1, 'Company name.', 'The client reads it by itself.')
K.quiz('m', 'What does max_tokens control?', ['The input size', 'The longest reply the model may write', 'The price per token', 'The number of tools'], 1, 'Output cap.', 'A reply that hits it stops with max_tokens.')
K.quiz('m', 'What is the MCP Inspector for?', ['Training', 'Calling an MCP server’s tools by hand to test it', 'Billing', 'Writing prompts'], 1, 'Testing servers.', 'Started with npx @modelcontextprotocol/inspector.')
K.quiz('h', 'Why program against a small Model interface?', ['Speed', 'You can swap scripted, local and hosted models without changing the agent', 'It is required', 'Fewer tokens'], 1, 'Swap freely.', 'Scripted models also make tests free and repeatable.')
K.quiz('h', 'Ollama’s OpenAI compatible endpoint is at', ['https://ollama.com/api', 'http://localhost:11434/v1', 'http://localhost:3000', 'https://api.ollama.ai'], 1, 'Your own machine.', 'Port 11434.')
K.quiz('x', 'Interview: how do you keep an agent from running up a huge bill?', ['Hope', 'Spending limits on the key, step and token limits in the harness, alerts on cost', 'Use a slower model', 'Turn off logging'], 1, 'Limits at two levels.', 'Provider limits plus harness limits.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A key is 108 characters. You show the first 7 and the last 4. How many characters are hidden?', '97', 'Subtract the shown ones.', ['Shown: 7 + 4 = 11.', '108 &minus; 11.', eq('97 hidden')], check=97)
K.calc('e', 'A model call used 1,200 input and 300 output tokens. Total tokens?', '1500', 'Add them.', ['Input 1,200.', 'Output 300.', eq('1,500 tokens')], check=1500)
K.calc('m', 'Input costs 1 dollar and output 5 dollars per million tokens. Cost of that call in dollars?', '0.0027', 'Two parts.', ['Input: 1,200 / 10<sup>6</sup> &times; 1 = 0.0012.', 'Output: 300 / 10<sup>6</sup> &times; 5 = 0.0015.', eq('0.0027 dollars')], check=0.0027)
K.calc('m', 'How many such calls fit in a 10 dollar monthly limit? Round down.', '3703', 'Limit over cost.', ['10 / 0.0027.', '= 3703.7.', eq('3,703 calls')], check=3703)
K.calc('h', 'A local 2 GB model downloads at 25 MB per second. How many seconds? (1 GB = 1,000 MB)', '80', 'Size over speed.', ['2 GB = 2,000 MB.', '2,000 / 25.', eq('80 seconds')], check=80)
K.calc('h', 'An agent run makes 40 calls like the one above. Cost of 100 runs in dollars?', '10.8', 'Calls times cost times runs.', ['One run: 40 &times; 0.0027 = 0.108.', '100 runs.', eq('10.8 dollars')], check=10.8)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('mask', 'e', 'Mask a secret',
         '<p>Write <code>mask(value)</code>. If value is empty return "missing". If it has 12 characters or fewer return "set". Otherwise return the first 7 characters, then "...", then the last 4.</p>',
         '''
def mask(value):
    # your code here
    pass
''', [('mask("")', 'missing'), ('mask("short")', 'set'), ('mask("sk-ant-api03-abcdefgh1234")', 'sk-ant-...1234')],
         '''
def mask(value):
    if not value:
        return "missing"
    if len(value) <= 12:
        return "set"
    return value[:7] + "..." + value[-4:]
''', 'Slices value[:7] and value[-4:] do the work.', '<p>Logs and screenshots should only ever show masked keys.</p>')
K.assign('pick', 'm', 'Pick a model from config',
         '<p>Write <code>pick(config, private)</code>. config is a dict with "hosted" and "local" model names. If private is True return config["local"] when it exists, else "refuse". If private is False return config["hosted"] when it exists, else config.get("local", "refuse").</p>',
         '''
def pick(config, private):
    # your code here
    pass
''', [('pick({"hosted": "claude-haiku-5-5", "local": "llama3.2"}, True)', 'llama3.2'), ('pick({"hosted": "claude-haiku-5-5"}, True)', 'refuse'),
      ('pick({"hosted": "claude-haiku-5-5", "local": "llama3.2"}, False)', 'claude-haiku-5-5'), ('pick({"local": "llama3.2"}, False)', 'llama3.2')],
         '''
def pick(config, private):
    if private:
        return config.get("local", "refuse")
    return config.get("hosted", config.get("local", "refuse"))
''', 'dict.get with a default handles a missing name.', '<p>Private data stays on local models. This rule belongs in config, not scattered in code.</p>')

K.must('Lab', 'uv (Python), Node LTS + TypeScript + tsx, SDKs anthropic, @anthropic-ai/sdk, openai, mcp, @modelcontextprotocol/sdk, Ollama, MCP Inspector.')
K.must('Keys', 'Environment variable or secret manager. Never in code. .env in .gitignore. Spending limits. Leaked: revoke now.')
K.must('First call', 'client.messages.create(model, max_tokens, messages). Reply content is a list of blocks. usage has input and output tokens.')
K.must('Local models', 'Ollama: install.sh or install.ps1, ollama pull llama3.2, OpenAI compatible API at http://localhost:11434/v1.')
K.must('Swappable models', 'Code against a small Model interface. Scripted models make learning and tests free and repeatable.')

T = K.topic(
    slug='ag-lab', topic='ag-lab', step=(2, 'History and your lab', 'ag-f2', 'How agents grew from 1966 to today, and setting up your own agent lab.', 'Foundations'),
    title='Set up your agent lab: Python, TypeScript, keys and local models', short='Your agent lab', badge='2.2', minutes=45,
    lead='Install uv, Node and TypeScript, keep API keys safe, make your first real model call in Python and TypeScript, run a free local model with Ollama, and start the MCP Inspector.',
    desc='agent lab, uv, Python, Node.js, TypeScript, tsx, npm, Anthropic SDK, OpenAI SDK, MCP SDK, API key, environment variable, .env, .gitignore, secret manager, spending limit, Ollama, local model, MCP Inspector',
    summary='Install the tools, keep keys safe, make a first real call and run a local model.',
    keywords=['agent lab', 'uv', 'TypeScript', 'API key', 'Ollama'],
    recap='<p>uv and Node for code, keys in the environment with spending limits, a first real call, Ollama for free private practice and the Inspector for MCP.</p>',
    added='2026-12-07')
