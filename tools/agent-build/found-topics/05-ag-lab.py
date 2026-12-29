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
<h3>A corner for handicraft</h3>
<p>Somebody wants to learn carpentry. They could go into a workshop once a week, look at everything, and go home again. Or they clear a corner in the cellar. A workbench, a saw, a hammer, good light, and a box in which the dangerous things are locked. It does not have to be large or expensive. But it is always there, and if they feel like trying something at ten in the evening, they do not have to ask anybody.</p>
<p>You do not need any of this in order to understand the chapters in this subject. All the programs run here on the page, with a stand-in in place of a real model. It costs nothing and works everywhere. But at some point you will want to know what it feels like when something real answers. For this you need your corner.</p>
<h3>What belongs in it</h3>
{stack([
    ['uv', 'Installs Python, makes projects and virtual environments, adds packages fast', 'All Python work'],
    ['Node.js LTS with TypeScript and tsx', 'Runs TypeScript files directly with npx tsx file.ts', 'All TypeScript work'],
    ['anthropic and @anthropic-ai/sdk', 'Official Claude SDKs for Python and TypeScript', 'Calling a hosted model'],
    ['openai (Python)', 'Also talks to any OpenAI compatible server, such as Ollama', 'Local models'],
    ['Ollama', 'Runs open models on your own computer', 'Free, private practice'],
    ['mcp and @modelcontextprotocol/sdk', 'Official MCP SDKs', 'The MCP section'],
    ['MCP Inspector', 'A web page to call your MCP server’s tools by hand', 'Testing servers']])}
<h3>What each part is there for</h3>
<p>Five things, and each has one simple task. Python with uv is the workbench for the Python examples. Node with TypeScript is the second bench, for the TypeScript ones. If you only want to use one of the two languages at first, take one and leave the other for later. Nobody has to buy two saws on the first day.</p>
<p>The key is the way to a large model that runs at a provider&rsquo;s. It is like an electricity connection: you do not have to build a power station, and you pay for what you use.</p>
<p>Ollama is the small generator in the garden. A model that runs entirely on your own computer. It is weaker, but it is free, and what you type in never leaves the house.</p>
<p>And the MCP Inspector is the measuring device with which you check a tool before you hand it to an agent. An electrician does not hold a cable in their hand to see whether there is current on it.</p>
''', kw=['agent lab', 'uv', 'Node.js', 'TypeScript', 'Ollama', 'MCP Inspector', 'SDK'])

K.lesson('python', 'Set up Python with uv', f'''
<h3>Your own toolbox for each project</h3>
<p>In a shared flat everybody uses the same kitchen. One person buys a new coffee machine and throws the old one away. On the next morning another person is standing there, and their coffee pads no longer fit. Nobody did anything wrong. They only shared something.</p>
<p>With Python this has been a problem for many years. One project needs version 1 of a library, the other needs version 2. If both are installed in the same place, one of the two breaks. The solution is a toolbox of its own for every project. It is called a virtual environment.</p>
<p>uv is a program that takes this work off your hands. It creates the box, puts the right tools into it, and if there is not even Python on your computer yet, it fetches that too. You do not need an administrator for it.</p>
{setup('Python and uv', [
    ('macOS and Linux:', 'run <code>curl -LsSf https://astral.sh/uv/install.sh | sh</code> in a terminal.'),
    ('Windows:', 'run <code>powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"</code>.'),
    ('Make a project:', '<code>uv init agent-lab</code>, then <code>cd agent-lab</code>.'),
    ('Add packages:', '<code>uv add anthropic openai mcp</code>.'),
    ('Run a file:', '<code>uv run check.py</code>. uv uses the project’s own environment.')])}
<h3>The five lines explained</h3>
<p>The first line for your system fetches uv. Read such a line before you carry it out, even if it is on a page that you trust. It says, &ldquo;Fetch a script from this address and run it straight away.&rdquo; With astral.sh this is the official way. With an unknown address it would be like letting a stranger into your flat because he says that he is from the waterworks.</p>
<p>uv init agent-lab makes a folder with a small file in it, pyproject.toml. This is the list of what is in the box. uv add puts something in and writes it on the list. And uv run starts a program with exactly this box. If you give the folder to somebody else, they type uv run, and uv builds the same box on their computer from the list.</p>
{run('check')}
<h3>A look into the empty workshop</h3>
<p>The small program looks at what is there: which Python, and whether three keys are set. Here on the page it says missing three times. This is as it should be, since there are no keys on the computer that built this page. On yours it will hopefully say &ldquo;set&rdquo; at one of them in a moment.</p>
<p>Notice that it only says whether they are there. It never prints the key itself. This is a good habit. Outputs end up in screenshots, in logs and in chats.</p>
''', kw=['uv', 'install Python', 'virtual environment', 'uv add', 'uv run'])

K.lesson('node', 'Set up Node.js and TypeScript', f'''
<h3>The second workbench</h3>
<p>For TypeScript you need Node.js. This is a program that runs JavaScript outside the browser. TypeScript itself is JavaScript with types, and a small helper called tsx lets you start it directly without translating it first.</p>
{setup('Node.js and TypeScript', [
    ('Install Node.js:', 'download the LTS version from nodejs.org, or use a version manager such as nvm or fnm. Check with <code>node --version</code>.'),
    ('Make a project:', '<code>mkdir agent-ts</code>, <code>cd agent-ts</code>, <code>npm init -y</code>.'),
    ('Add tools:', '<code>npm install -D typescript tsx</code>.'),
    ('Add SDKs:', '<code>npm install @anthropic-ai/sdk @modelcontextprotocol/sdk zod</code>.'),
    ('Run a file:', '<code>npx tsx agent.ts</code>.')])}
<p>Take the version that is marked LTS on the page. This means &ldquo;long-term support&rdquo;, so it is looked after for years. The newest one next to it has more features and surprises more often. When you are learning, you want as few surprises as possible that have nothing to do with your subject.</p>
{tsrun('models', TS_SWAP, {2: 'An interface: any class with a reply method can be a model.', 6: 'A scripted model for tests and learning.', 9: '?? gives a fallback when the list is empty.', 13: 'Another stand in that echoes the user.', 19: 'The agent code only knows the interface, so models can be swapped.'})}
<h3>A socket for models</h3>
<p>This program shows an idea that will save you a lot of trouble. On the wall there is a socket. You can plug a lamp into it, a radio or a hairdryer. The socket does not know what comes. It only demands that the plug fits.</p>
<p>Here the socket is called an interface, and it demands one single thing: there has to be a method reply. Then there are two &ldquo;devices&rdquo;, a scripted model that says what it has been given, and one that repeats what you say. The agent does not know which of them it has in front of it.</p>
<p>Why is this worth so much? When you are testing, you plug in the scripted model. It is quick, it is free, and it says the same thing each time, so you can check whether your harness does everything right. When it works, you pull it out and plug in the real one. And in half a year, when there is a better or a cheaper one, you change one line. Teams that did not build this socket on the first day have often regretted it.</p>
''', kw=['Node.js', 'TypeScript', 'tsx', 'npm', 'interface'])

K.lesson('keys', 'API keys and safety', f'''
<h3>The key under the doormat</h3>
<p>You get the key to a holiday flat. You could stick it to the front door with tape so that you do not lose it. Nobody would do that. But this is precisely what happens when somebody writes an API key into their program.</p>
<p>An API key is a long line of characters, for example sk-ant-... Whoever has it can use the model in your name, and you get the bill. It does not know you. It does not ask for a password. It is not like a credit card with a PIN. It is like cash.</p>
{viz('agkeys')}
<h3>Follow the key</h3>
<p>In the animation you choose where the key goes. First take the bad habit, typed into the code. Step by step it wanders on. It is in the file. You save the file with git commit, and now it is in the history. You notice it and delete the line. It is still in the history. Then you push everything to GitHub, and the project is public. There are programs that do nothing all day long but search through new public projects for such keys. It takes minutes. In the morning you have a bill.</p>
<p>Now take the second suggestion, a file with the name .env that Git is told to overlook. The key stays on your computer. And the third, for real companies: a safe from which the program fetches the key when it starts, and in which it is written down who opened it and when.</p>
{term(['export ANTHROPIC_API_KEY="sk-ant-..."     # macOS and Linux, this terminal only', 'setx ANTHROPIC_API_KEY "sk-ant-..."       # Windows, new terminals', 'echo ".env" >> .gitignore                 # keep a .env file out of Git'])}
<p>The first line sets the key for this one window. If you close it, it is gone. The second is for Windows and stays, but it is only valid in new windows. This confuses many people: they set it, try it out in the same window, and it says &ldquo;missing&rdquo;. The third line tells Git to overlook the file .env. Do this before you create the file, and not after.</p>
{note('If a key ever leaks, revoke it in the provider console at once and make a new one. Deleting the commit is not enough, because copies already exist.', 'warn')}
<h3>If it has happened</h3>
<p>It happens to experienced people too. Then do not delete the line. Go to the provider&rsquo;s page and make the key invalid. This takes 20 seconds, and after that it is worthless, wherever it may be. Then create a new one. Clearing up the history can come afterwards, at your leisure.</p>
<p>And set a monthly limit on the page of the provider before you write the first line. 10 dollars are plenty for learning. An agent with a mistake in its loop can make a thousand calls in one night. With a limit you wake up and are annoyed for a moment. Without one you wake up and have a problem.</p>
''', kw=['API key', 'environment variable', '.env', '.gitignore', 'secret manager', 'spending limit'])

K.lesson('first', 'Your first real model call', f'''
<h3>The first telephone call</h3>
<p>Do you remember your first telephone call with somebody whose voice you had only read about up to then? You had prepared everything, and then you said, &ldquo;Hello?&rdquo;</p>
<p>The first real call is a small moment. You need three things for it: which model you want to talk to, how long the answer may be at most, and what you want to say.</p>
{sdk('first_call.py', PY_REAL, {1: 'The official Python SDK.', 3: 'The client reads ANTHROPIC_API_KEY from the environment.', 5: 'A small, fast and cheap model id.', 6: 'The longest reply you allow, in tokens.', 9: 'The reply is a list of content blocks. The first is text here.', 10: 'usage tells you the tokens you pay for.'})}
{sdk('first_call.ts', TS_REAL, {1: 'The official TypeScript SDK.', 4: 'await works at the top level of an ES module run with tsx.', 9: 'Check the block type before reading text.'}, 'typescript')}
<h3>The two programs next to each other</h3>
<p>Both do the same. At the top the package is fetched. Then a client is made, this is your telephone. Notice that there is no key anywhere. The package looks for it in the environment by itself. Then comes the call with the three details. And the answer is not a sentence but a list of building blocks, as in the second chapter. The first one is a text here, so .content[0].text in Python.</p>
<p>TypeScript is stricter. It makes you check first whether the block is really a text. This seems a nuisance until the day on which the first block is not one.</p>
<p>Print usage at the end as well. It says how many tokens went in and how many came out. If you multiply these by the price, you have the cost of this one sentence. It is a fraction of a cent. Get used to looking at it from the beginning, and you will develop a feeling for it, as with the petrol gauge in a car.</p>
<h3>If you do not want to pay anything</h3>
<p>Perhaps you do not want to give out a credit card, or you are working with data that must not leave the house. Then take Ollama.</p>
{setup('A free local model with Ollama', [
    ('macOS and Linux:', '<code>curl -fsSL https://ollama.com/install.sh | sh</code>. On a Mac you can also download the app from ollama.com.'),
    ('Windows:', 'run <code>irm https://ollama.com/install.ps1 | iex</code> in PowerShell, or download the installer.'),
    ('Get a model:', '<code>ollama pull llama3.2</code> (about 2 GB).'),
    ('Try it:', '<code>ollama run llama3.2</code> and type a question.')])}
{sdk('local_model.py', OLLAMA, {1: 'The OpenAI SDK can talk to any compatible server.', 4: 'Ollama listens on port 11434 on your own computer.', 6: 'Any model you pulled.'})}
<p>llama3.2 is about 2 gigabytes in size and runs on an ordinary laptop. When you start the last program, the call does not go out into the world but to port 11434 on your own computer. You can pull out the network cable, and it still answers.</p>
<p>Be fair in your expectations. A small model that runs on a laptop is not as clever as one that runs in a hall full of computers. With tools in particular it sometimes gets the form wrong or forgets what it wanted. For learning this is almost an advantage. You see all the mistakes that a harness has to catch. If your harness gets by with a clumsy model, it will get by with a good one.</p>
{run('swap')}
<h3>Swapping the device</h3>
<p>The last program is the socket once more, in Python. The scripted model says, &ldquo;The capital of India is New Delhi.&rdquo; The other repeats the question. The agent did not notice the difference. If you now build a third class in which the real call from above is inside, you have everything together: an agent that you can test for free, run privately with Ollama, and use seriously with a large model, by changing a single word.</p>
''', kw=['first API call', 'model id', 'max_tokens', 'Ollama', 'local model', 'OpenAI compatible'])

K.lesson('inspector', 'The MCP Inspector and your folders', f'''
<h3>Trying out the tap before the guests come</h3>
<p>You have installed a new tap in the bathroom. Before you invite guests, you turn it on yourself. Does water come out? Is it warm on the left? Does anything drip? If you only find out during the party, everybody is standing in the bathroom with towels.</p>
<p>An MCP server is such a tap: a tool that you build so that agents can use it. If you hand it straight to an agent and it does not work, you do not know who is at fault. Did the agent ask wrongly, or did the tool answer wrongly? With the Inspector you turn it on yourself.</p>
{term(['npx @modelcontextprotocol/inspector             # opens the Inspector in your browser', 'npx @modelcontextprotocol/inspector uv run server.py   # start and inspect a Python server'])}
<p>The first line opens a page in your browser on which you can enter which server you want to look at. The second starts a server of your own along with it. Then you see a list of its tools, choose one, fill in the fields and press &ldquo;Call&rdquo;. You see exactly what an agent would see. You will need this in the third part of the subject. For now it is enough that it opens.</p>
<h3>Tidy from the first day</h3>
{table(['Folder', 'What goes in it'], [
    ['agent-lab/', 'Python agents (uv project)'],
    ['agent-ts/', 'TypeScript agents (npm project)'],
    ['mcp-servers/', 'Your MCP servers, one folder each'],
    ['.env', 'Keys for learning, listed in .gitignore'],
    ['evals/', 'Test tasks and graders, from the Evaluation section']])}
<p>Three folders for three kinds of things, and each in Git. The most important row is the last. evals is for test tasks, together with the right answers. Nobody creates it on the first day, since there is nothing in it yet. Create it all the same. Each time your agent does something stupid, put this case in there: what was asked, what should have come out. After three months you have 40 real cases, and this is worth more than any collection that you could buy.</p>
{see('agents', 'ag-mcpserver', 'Build your first MCP server', 'Use the Inspector there to call your own tools.')}
<h3>The first five faults and what they mean</h3>
<p>In the first week you will see red text. This is normal, and nearly always it is one of five things. Read the last line first, since it is there that it says what happened.</p>
<p>&ldquo;Module not found&rdquo; or &ldquo;No module named anthropic&rdquo;. The tool is not in this box. Either you forgot uv add, or you started the program without uv run, so with the big shared toolbox in place of your own.</p>
<p>&ldquo;Authentication error&rdquo; or the number 401. The key was not found or is wrong. Usually the window is an old one that was opened before you set the key. Open a new one and run the small check program from above.</p>
<p>&ldquo;Rate limit&rdquo;, number 429. Too many calls in a short time. Wait for a minute. If it comes again and again with a program that is supposed to make only one call, then there is a loop in it that you do not know about.</p>
<p>&ldquo;Model not found&rdquo;, number 404. There is a typing error in the name of the model, or the listing is old and the model has been retired. Look up the current names on the provider&rsquo;s page.</p>
<p>&ldquo;Connection refused&rdquo; with Ollama. The program in the background is not running. Start it, and try again.</p>
<p>Write each new one that you meet on a sheet, with the solution next to it. After a month you will hardly look at it any more. But the colleague who begins after you will copy it.</p>
''', kw=['MCP Inspector', 'npx', 'project layout', 'Git'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Run the programs in the page. No install needed.</p>',
    '<p>uv, Node, TypeScript, an API key in an environment variable, a first real call.</p>',
    '<p>Spending limits, secret managers, Ollama for private data, the MCP Inspector for testing.</p>',
    '<p>A swappable model interface, logged and repeatable runs, local and hosted models side by side.</p>')}
{grow('Run the browser programs.', 'Install the lab and call a model.', 'Make the lab safe and repeatable.')}
<h3>A second example: setting up a kitchen for a cookery course</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A community centre wants to offer a cookery course for beginners. The first idea: a large professional kitchen, with everything. It would be open in a year. Ms Lindqvist, who is to lead the course, has a different idea. She begins on Tuesday with two hotplates.</p>
<p>But she thinks about a few things before that, and they are exactly those in this chapter.</p>
<p>Each group gets its own box with knives, spoons and spices. At first she had one large drawer for everybody, and after ten minutes somebody was looking for the only peeler. This is the virtual environment.</p>
<p>The gas bottle is outside, and she alone has the key to the cupboard. On the bottle there is a valve that closes by itself when too much flows out. She does not expect anybody to do anything stupid. But 14 beginners and a gas flame, one evening per week, for a whole year. This is the API key and the monthly limit.</p>
<p>For the first evening she does not use expensive fish. They practise cutting with potatoes. If somebody cuts them wrongly, it becomes soup. Only in the fourth week does she buy fish. This is the scripted model. You practise the movements with something that costs nothing and that you can repeat as often as you like.</p>
<p>Before the participants come, she switches on each hotplate once and holds her hand above it. One of them does not work. Better now than at half past seven. This is the Inspector, and it is the check program.</p>
<p>And on the wall there hangs a sheet of paper with the heading, &ldquo;What went wrong&rdquo;. After the first evening it says, &ldquo;Too little salt in the water. Onions burnt, plate 2 is hotter than it says.&rdquo; After ten weeks the sheet is full, and it is the best textbook that she has ever had. This is the folder evals.</p>
<p>It cost her an afternoon and hardly any money. The professional kitchen was never built, by the way. Nobody missed it.</p>
<h3>A wrong belief</h3>
<p>&ldquo;First I have to set up everything perfectly, then I can begin.&rdquo; There are people who spend three weekends choosing an editor and a colour scheme. The aim of this chapter is a single sentence on your screen that comes from a real model. If you have it, stop setting things up. You will add the rest when you miss it.</p>
{lab('Build the lab', 'Install uv and Node. Make agent-lab and agent-ts. Put your key in a .env file listed in .gitignore. Run first_call.py and first_call.ts. Install Ollama, pull llama3.2, run local_model.py. Finally start the MCP Inspector once. Write down every version number you installed.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Set yourself a time limit of one hour. In this hour bring one single answer from a model onto your screen, whichever way is the quickest for you: with a key or with Ollama. Write down each point at which you got stuck, and what helped. Then make a second pass through the list and ask with each point whether a friend would get stuck there too. With this you have written the best possible instructions for the next person.</p>
<p>If you have a key, go to the provider&rsquo;s page before you close the window, and look for two things: the monthly limit and the button with which a key is made invalid. You should know where both of them are before you need them.</p>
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
