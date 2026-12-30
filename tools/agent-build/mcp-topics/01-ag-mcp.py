# MCP 1.1: what the Model Context Protocol is and how it is built. Checked against the MCP specification
# (modelcontextprotocol.io, revisions 2024-11-05, 2025-03-26, 2025-06-18, 2025-11-25 and 2026-07-28 with its changelog),
# Anthropic's announcement "Introducing the Model Context Protocol" (25 November 2024), the Linux Foundation press
# release forming the Agentic AI Foundation with MCP as a founding project (9 December 2025), and JSON-RPC 2.0
# (error codes -32601 method not found and -32602 invalid params).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, flow, lab

chapter('ag-mcp')
K = Kit()

K.code('glue', r'''
# Count the connectors a company must build, with and without one shared protocol.
apps = ["chat app", "code editor", "support bot", "phone app"]
tools = ["GitHub", "calendar", "database", "drive", "weather", "tickets"]

custom = 0
for app in apps:
    for tool in tools:
        custom += 1          # one hand made connector for every pair

with_mcp = len(apps) + len(tools)   # each app has one MCP client, each tool one MCP server
print("without a standard:", custom, "connectors")
print("with MCP:", with_mcp, "pieces")
print("saved:", custom - with_mcp)
''')

K.code('rpc', r'''
# A tiny MCP style server: JSON-RPC 2.0 messages in, JSON-RPC answers out.
TOOLS = {
    "get_forecast": {"description": "Rain chance for a city tomorrow",
                     "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}},
}
RAIN = {"kochi": 80, "jaipur": 5}

def handle(msg):
    if msg["method"] == "tools/list":
        listed = [{"name": n, **spec} for n, spec in TOOLS.items()]
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": listed}}
    if msg["method"] == "tools/call":
        city = msg["params"]["arguments"]["city"].lower()
        text = str(RAIN.get(city, 50)) + "% chance of rain"
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"content": [{"type": "text", "text": text}]}}
    return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "Method not found"}}

print(handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"][0]["name"])
print(handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
              "params": {"name": "get_forecast", "arguments": {"city": "Kochi"}}})["result"])
print(handle({"jsonrpc": "2.0", "id": 3, "method": "pizza/order"})["error"])
''')

TS_RPC = r'''
// The same JSON-RPC idea with types: a request goes in, a result or an error comes out.
type RpcRequest = { jsonrpc: "2.0"; id: number; method: string; params?: { name: string; arguments: Record<string, string> } };
type RpcResponse = { jsonrpc: "2.0"; id: number; result?: unknown; error?: { code: number; message: string } };

const tools: Record<string, (args: Record<string, string>) => string> = {
  get_forecast: (a) => (a.city.toLowerCase() === "kochi" ? "80% chance of rain" : "50% chance of rain"),
};

function handle(req: RpcRequest): RpcResponse {
  if (req.method === "tools/list") return { jsonrpc: "2.0", id: req.id, result: Object.keys(tools) };
  if (req.method === "tools/call" && req.params) {
    const fn = tools[req.params.name];
    if (!fn) return { jsonrpc: "2.0", id: req.id, error: { code: -32602, message: "Unknown tool" } };
    return { jsonrpc: "2.0", id: req.id, result: fn(req.params.arguments) };
  }
  return { jsonrpc: "2.0", id: req.id, error: { code: -32601, message: "Method not found" } };
}

console.log(JSON.stringify(handle({ jsonrpc: "2.0", id: 1, method: "tools/list" })));
console.log(JSON.stringify(handle({ jsonrpc: "2.0", id: 2, method: "tools/call", params: { name: "get_forecast", arguments: { city: "Kochi" } } })));
console.log(JSON.stringify(handle({ jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "book_taxi", arguments: {} } })));
'''

CONFIG = '''{
  "mcpServers": {
    "library": {
      "command": "python",
      "args": ["server.py"]
    },
    "github": {
      "type": "http",
      "url": "https://api.githubcopilot.com/mcp/"
    }
  }
}'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'One plug for every tool', f'''
<h3>The adapter that nobody could find</h3>
<p>You are travelling with three friends through five countries. Each of you has a telephone, a camera and a razor. In the first country the sockets have two round holes. In the second three flat ones. In the third the holes are slanted. In every hotel the same thing begins: &ldquo;Who has the adapter?&rdquo; There are eleven adapters in your bags, and none of them fits.</p>
<p>It is not that there is no electricity. There is plenty of it behind each wall, and it is nearly the same everywhere. The devices work as well. The whole trouble is in the few centimetres in between.</p>
<p>In the world of agents it was exactly like this until 2024. There were good agents. There were good systems, calendars, databases, program archives. And in between there was glue.</p>
<h3>Counting the glue</h3>
<p>A company has four apps with a built-in agent: a chat, a program editor, a helper for customer service and one for the accounts department. And it has six systems that these are supposed to use. Somebody has to write a piece of code that connects the chat to the calendar. And one for the editor and the calendar. And one for customer service and the calendar. For each app and each system one piece. Four times six is 24.</p>
<p>Each of these 24 pieces was written by somebody else, at a different time, in a different style. If the calendar changes something, four of them break. If a seventh system is added, somebody writes four new ones.</p>
<p>With a common plug each app learns to speak this plug once. Each system is wrapped up once so that it fits. Four plus six is ten.</p>
{wwh('An open protocol that lets AI apps discover and use tools, data and prompts from separate programs called MCP servers.',
     'Without it, M apps and N tools need M times N custom connectors. With it, M plus N.',
     'Each app runs MCP clients, each tool is wrapped as an MCP server, and they exchange JSON-RPC 2.0 messages over stdio or HTTP.')}
<h3>The name and where it comes from</h3>
<p>This plug is called the Model Context Protocol, MCP for short. Protocol is an old word for an agreement about how one deals with one another, like at a state visit: who greets first, who speaks next. Anthropic published it on 25 November 2024, openly, so that everybody could use it and build on it. In December 2025 it was handed over to the Agentic AI Foundation, under the roof of the Linux Foundation. So today it does not belong to any single company.</p>
{scene('the phone charger drawer', '<p>Most homes once had a drawer full of chargers, one for each phone, camera and speaker. Then most devices moved to USB-C, and one cable charged them all. MCP aims to do the same for AI tools: one kind of plug, so any app can use any tool.</p>')}
{viz('agmcp')}
<h3>What the animation counts and shows</h3>
<p>At the beginning you choose how many apps and how many tools there are. With 4 and 6 you see the 24 and the 10. Now take the suggestion with 6 and 8. Multiplying makes 48. Adding makes 14. The larger the company, the more the plug is worth. Then try the opposite with the controls: one app and one tool. Without a standard one piece, with a standard two. In this case MCP is more work and not less. Remember this for later.</p>
<p>After that the animation zooms into a single conversation. The client asks, &ldquo;What can you do?&rdquo; The server answers with a list: a name, a description, a form. You know these three from the chapter on tools. It is the same label. The model decides to use it, the client passes on the wish, the server does the work, the result comes back. And in the last step there is the sentence that takes away the fear of the whole subject: it is the same loop as before. MCP only lays down how tools are found and called.</p>
{run('glue')}
''', kw=['MCP', 'Model Context Protocol', 'M times N', 'open standard', 'USB-C', 'Agentic AI Foundation'])

K.lesson('roles', 'Hosts, clients and servers', f'''
<h3>The embassy and its interpreters</h3>
<p>In an embassy the ambassador talks to many countries. But she does not speak all the languages. For every country there is an interpreter of its own. The Japanese one translates the talks with Japan, the Brazilian one those with Brazil. The interpreters do not talk to one another about what they have heard. If Brazil is to learn something from the conversation with Japan, then the ambassador decides on it, and she says it.</p>
<p>With MCP there are the same three roles.</p>
<p>The host is the embassy: the app that you work in. For example Claude Desktop, a program editor, or an agent that you have built yourself. The model lives here, and you trust it.</p>
<p>The client is an interpreter. It is a part inside the host, and for each server there is exactly one.</p>
<p>The server is the other country: a separate program that can do something, such as look up your calendar.</p>
{table(['Role', 'What it is', 'Example'], [
    ['Host', 'The AI app the user works in. It owns the model and the user’s trust.', 'Claude Desktop, Claude Code, an IDE, your own agent'],
    ['Client', 'A connector inside the host, one per server', 'The part that talks to the GitHub server'],
    ['Server', 'A program that offers tools, resources and prompts', 'A GitHub server, a files server, a database server']])}
<h3>Why each has its own interpreter</h3>
<p>You could save something. A single client for all the servers would be simpler. Why not?</p>
<p>Imagine that you have connected your e-mail and a small weather service that a stranger wrote. If both hung on the same line, the weather service could listen in on what the e-mail server says. With separate lines it learns only what the host tells it, and this is a place: &ldquo;Kochi&rdquo;. Everything goes through the middle, and in the middle there is somebody who watches over it. This is the most important idea in the structure of MCP. It is not only a question of tidiness.</p>
{steps('What happens when a host starts', [
    'The host reads its configuration and starts or connects one client per server.',
    'Each client learns what its server offers (tools/list, resources/list, prompts/list).',
    'The host gives the tool definitions to the model, together with the user’s message.',
    'When the model asks for a tool, the host routes the call through the right client.',
    'The server does the work and returns content. The host decides what goes back to the model.'])}
<h3>A morning in slow motion</h3>
<p>You open your app. In the first step it reads a list, &ldquo;calendar, files, weather&rdquo;, and starts three clients. In the second each asks its server what it offers. This takes a moment, which is why some apps are a little slow at the beginning. In the third all the labels go to the model, together with your first sentence.</p>
<p>In the fourth the model says, &ldquo;I would like to use get_events.&rdquo; It does not say, &ldquo;of the calendar server&rdquo;. The host knows which server this tool came from. In the fifth the result comes back, and the host decides what the model gets to see of it.</p>
<p>What happens if two servers both offer a tool called search? That is really a problem, and hosts solve it by putting the name of the server in front, such as calendar_search and files_search. If you build a server yourself, give your tools names that are not likely to occur twice.</p>
{note('One client per server is a security boundary. Servers never talk to each other directly through the host.', 'tip')}
''', kw=['host', 'client', 'server', 'one client per server', 'isolation'])

K.lesson('prims', 'Tools, resources and prompts', f'''
<h3>The restaurant once more</h3>
<p>In a restaurant there are three kinds of things. There are dishes that the kitchen cooks when somebody orders them. There is the menu, the wine list, the note with today&rsquo;s allergens. Nobody orders these. They are brought to the table so that you know what is going on. And there is the &ldquo;surprise menu for two&rdquo;. Somebody has put it together beforehand, and you only have to say, &ldquo;We will take that.&rdquo;</p>
<p>An MCP server can offer exactly these three. They are called tools, resources and prompts.</p>
<p>Tools are actions. Something is done: create an entry, search, send. The model decides on when.</p>
<p>Resources are things to read. A file, the structure of a database, a log. They have an address, similar to a web page. The app decides whether it puts them on the table.</p>
<p>Prompts are finished templates. &ldquo;Check this change to the program for me.&rdquo; You choose one, often by typing a slash and a name.</p>
{table(['Primitive', 'Who controls it', 'Example', 'Methods'], [
    ['Tools', 'The model decides when to call', 'search_issues, send_message', 'tools/list, tools/call'],
    ['Resources', 'The application decides what to attach', 'file:///notes.md, db://schema', 'resources/list, resources/read'],
    ['Prompts', 'The user picks one, often as a slash command', '/review-pr, /summarise-meeting', 'prompts/list, prompts/get']])}
<h3>The column that matters</h3>
<p>Look at the second column. The question is always, &ldquo;Who decides?&rdquo; For tools it is the model. For resources it is the app. For prompts it is you.</p>
<p>Why does one need this distinction? You could make everything into a tool. Many servers actually do. But think of a database. If the agent has to call a tool first in order to learn what the tables are called, this costs a round each time, and sometimes it forgets to do so and guesses. If the app puts the structure on the table straight away, it simply knows.</p>
<p>In practice, by far the most is done with tools, and not every app supports the other two. If you are building your first server, begin with tools and add a resource when you notice that the model is asking for the same thing at the beginning of every conversation.</p>
{versus('Older client features', ['Feature', 'What it did', 'Status in 2026-07-28'], [
    ['Sampling', 'A server asks the host’s model to write text', 'Deprecated. Call a model API directly.'],
    ['Roots', 'The host tells a server which folders it may use', 'Deprecated. Pass folders as tool arguments or config.'],
    ['Elicitation', 'A server asks the user a question mid call', 'Now done with input_required results (chapter 2.2)']],
    'Deprecated features still work for at least twelve months, but new servers should not depend on them.')}
<h3>Things that are being cleared away</h3>
<p>A standard that is alive also throws things away. The table shows three features that existed once for the opposite direction, in which the server asks the client for something. Two of them are on the way out, since hardly anybody used them, and one now works differently. If you find a guide on the internet that explains &ldquo;sampling&rdquo; in great detail, look at the date. For at least a year old things go on working, so there is no reason to panic. But do not begin anything new with them.</p>
''', kw=['primitives', 'tools', 'resources', 'prompts', 'model controlled', 'sampling', 'roots', 'elicitation'])

K.lesson('wire', 'The messages on the wire', f'''
<h3>Letters with a reference number</h3>
<p>When you write to an authority, there is a line at the top right: &ldquo;Our reference: 4711&rdquo;. In their answer they write, &ldquo;Your reference: 4711&rdquo;. Because of this you know which letter the answer belongs to, even if you have sent three in the same week.</p>
<p>Every message in MCP is such a letter. The form is older than MCP and is called JSON-RPC 2.0. JSON you know. RPC stands for remote procedure call, &ldquo;call a function that is somewhere else&rdquo;. A request consists of three things: a reference number, the name of what is to be done, and the details. An answer consists of two: the same number, and either a result or an error. Never both.</p>
{run('rpc')}
<h3>Three letters and their answers</h3>
<p>In the program there is a tiny server without any library. It gets three requests.</p>
<p>The first asks for the list of tools. Answer: get_forecast. The second calls it, and back comes a piece of text, &ldquo;80% chance of rain&rdquo;. Look at the form. It is packed into content, and this is a list, since a tool could also give back several texts or a picture.</p>
<p>The third asks for something that does not exist. Answer: code -32601, &ldquo;Method not found&rdquo;. This number looks odd, but it is laid down in the standard, and every client in the world understands it. There is a similar one, -32602, for wrong details.</p>
{flow([
    ['Client', 'tools/list', 'Nothing, or a cursor for the next page'],
    ['Server', 'result.tools', 'For each tool: name, description, inputSchema (JSON Schema), optional outputSchema'],
    ['Client', 'tools/call', 'params.name and params.arguments filled in by the model'],
    ['Server', 'result.content', 'Content blocks (text, image, resource link) and isError, optional structuredContent'],
    ['Either', 'error', 'code and message, such as -32601 Method not found']])}
<h3>Two kinds of &ldquo;It did not work&rdquo;</h3>
<p>In the last but one row there is a small word, isError, and in the last there is error. They are not the same thing, and the difference is worth a moment.</p>
<p>error means that the letter itself was no good. The department does not exist, or the form was filled in incorrectly. This is a matter for programmers.</p>
<p>isError means that the letter was all right, it was dealt with, and the result is bad news. &ldquo;There is no city called Kocchi.&rdquo; This belongs to the model. It should read it and think about what to do next.</p>
<p>If you mix the two up in your server, the model never gets to see the message about the city. The client treats it as a technical breakdown. The agent then says to the user, &ldquo;There was a problem,&rdquo; and nobody knows what kind.</p>
''', kw=['JSON-RPC 2.0', 'request', 'response', 'id', 'error codes', '-32601', '-32602', 'tools/call'])

K.lesson('ts', 'The same exchange in TypeScript', f'''
<h3>The same conversation with a stricter grammar</h3>
<p>There are languages in which you cannot leave open whether you are talking about one person or several. The grammar forces you to decide. This is tiresome when you are learning it. But in a contract it is good.</p>
{tsrun('json_rpc', TS_RPC, {2: 'A request: version, id, method and optional params.', 3: 'A response carries the same id and either a result or an error.', 5: 'The tools this server offers, by name.', 10: 'tools/list returns the names.', 13: 'An unknown tool name is bad params: -32602.', 16: 'Any other method: -32601 Method not found.'})}
<p>TypeScript is such a language. In the listing it says that an answer has the same number as the request and either a result or an error. If you write a server that forgets the number, the compiler complains before anybody has started the program.</p>
<p>Run it and look at the four cases: the list, a proper call, a tool that does not exist, and a method that does not exist. The last two get different numbers, -32602 and -32601. Change something: rename the tool in the request and see what comes. Whoever has played through these four cases once by hand will never again be afraid of a log file with MCP messages in it. They are always the same four letters.</p>
<p>You will probably never write such a server yourself. The finished packages do it. But on the day on which something does not work, you will be glad to know what is going through the wire.</p>
''', kw=['TypeScript', 'JSON-RPC types', 'Record'])

K.lesson('use', 'Connecting a server to a host', f'''
<h3>Entering a new contact</h3>
<p>If you want to telephone somebody, you enter them in your address book: a name and a number. After that you only tap on the name.</p>
<p>Most hosts have such an address book for servers. It is a small file.</p>
{local('mcp.json (host configuration)', CONFIG, {3: 'A local server: the host starts this command as a child process (stdio).', 8: 'A remote server: the host connects over Streamable HTTP and signs in with OAuth.'}, lang='json', how='Hosts such as Claude Desktop, Claude Code, VS Code and Cursor each read a file shaped like this. Check your host’s documentation for the exact file name and location.')}
<h3>Two kinds of entry</h3>
<p>In the file there are two entries, and they look different, since they are two different kinds of server.</p>
<p>With the first there is a command. The host starts a program on your own computer and talks to it. This is good for everything that has to do with your files. With the second there is an address on the internet. There the program is running already, at somebody else&rsquo;s, and you sign in. This is good for things that many people share.</p>
<p>It is worth reading the first kind twice. It says, &ldquo;Start this program on my computer, with my rights.&rdquo; If you find an instruction on the internet, &ldquo;Simply copy this entry,&rdquo; then you are being asked to run a stranger&rsquo;s program. It may be perfectly all right. But look at who it is from. Moreover, everything that this server says is read by your model. The descriptions of its tools are text, and text can contain instructions. You will read more about this in the chapter on signing in.</p>
{table(['Version', 'What it added'], [
    ['2024-11-05', 'The first public revision: tools, resources, prompts, stdio and HTTP with SSE'],
    ['2025-03-26', 'Streamable HTTP transport, OAuth based authorization, tool annotations'],
    ['2025-06-18', 'Structured tool output, elicitation, resource links, removed JSON-RPC batching'],
    ['2025-11-25', 'Tasks (experimental), URL mode elicitation, icons, Client ID Metadata Documents'],
    ['2026-07-28', 'Stateless: no handshake, no sessions, server/discover, input_required round trips']])}
<h3>Why there is a date where otherwise there is a number</h3>
<p>The versions of MCP have dates as names. 2025-11-25 is easier to place than 3.2. The client and the server have to agree on one which both of them know.</p>
<p>Read the last row. In July 2026 something big changed: a server no longer has to remember who it is talking to. There is a chapter of its own about this. For using it the difference does not matter to you. The packages take care of it.</p>
{see('genai', 'ga-mcp', 'MCP in the Generative AI subject', 'A shorter first look at MCP, if you want a warm up.')}
''', kw=['configuration', 'mcp.json', 'claude mcp add', 'versions', 'revisions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>MCP lets any AI app use any tool through one standard.</p>',
    '<p>Host, client, server. Tools, resources, prompts. JSON-RPC requests and results.</p>',
    '<p>Configures hosts, builds and tests servers, vets third party servers.</p>',
    '<p>Designs servers for scale and safety, tracks spec revisions, reviews others’ servers.</p>')}
{grow('Know why MCP exists.', 'Read the messages.', 'Build and vet servers.')}
<h3>A second example: the hospital and its laboratories</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>A hospital works with several laboratories. One examines blood, one tissue, one X-ray pictures. In the past each ward had its own arrangement with each of them. The surgeons sent a fax to the blood laboratory. The children&rsquo;s ward telephoned. The emergency department had a messenger. With eight wards and five laboratories these were 40 ways, and each new doctor had to learn &ldquo;how we do it here&rdquo;.</p>
<p>Then somebody introduced one form. On it is a number, what is to be examined and the details. The answer has the same number and either a result or the reason why it was not possible. All the wards fill in the same form, all the laboratories read the same form. 40 became 13.</p>
<p>In the ward somebody sits at the hatch who hands out the forms and takes them in. This is the client. The laboratory is the server. The doctor who decides which examination is needed is the model. And the hospital as a whole, which decides on who may see which results, is the host. The blood laboratory never learns what the X-ray showed. It does not need to know, and it is nobody&rsquo;s fault if it does not leak anything.</p>
<p>Each laboratory hangs up a notice: &ldquo;We can do the following. For blood sugar we need 2 ml, on an empty stomach. Takes an hour. Not suitable for emergencies, take the quick test for that.&rdquo; This is the list of tools with its descriptions. When a sixth laboratory is added, it hangs up its notice, and on the same day all the wards can use it. Nobody had to be trained.</p>
<p>There are the two kinds of failure as well. &ldquo;The sample tube was not labelled&rdquo; means that the form was wrong, and a nurse has to put it right. &ldquo;The value is dangerously high&rdquo; is not an error of the laboratory at all. It is a result, and a doctor has to read it as quickly as possible. Imagine if both went into the same tray.</p>
<p>And one thing the form did not do. It did not make the doctors better. Somebody who orders the wrong examination now gets the wrong result, only faster and more neatly. This applies to MCP in exactly the same way.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I need MCP in order to build an agent.&rdquo; No. For an agent with three tools that only you use, a function in your own program is simpler, faster and easier to look for mistakes in. You saw it in the animation: with one app and one tool it is more work. MCP is worth it when the same tool is needed in several apps, when you want to use something that others have already wrapped up, or when your system is to be used by the agents of other people. A plug pays off when there is more than one device.</p>
{lab('Count your own glue', 'List the AI apps you or your team use and the tools each one connects to. Count the connectors today (apps times tools, roughly), then count apps plus tools. Then open the official MCP servers list on GitHub (modelcontextprotocol/servers) and find servers for three of your tools.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go round your flat and count: how many devices do you have that are charged, and how many different plugs do they need? Then work it out: if there were no common plugs, and each device needed a power supply of its own in each room, how many would you have to buy? With 7 devices and 4 rooms this is 28 against 11.</p>
<p>After that take the last three apps that you have used, and for each of them write down one tool, one resource and one prompt that it could offer if it were an MCP server. If you find it difficult to decide between the first two, ask, &ldquo;Who decides when it is needed?&rdquo;</p>
{recap([
    '<b>MCP</b>: an open protocol (Anthropic, Nov 2024, now under the Agentic AI Foundation) so any app can use any tool.',
    '<b>Roles</b>: host (the app), one client per server, server (offers capabilities).',
    '<b>Primitives</b>: tools (model picks), resources (app picks), prompts (user picks).',
    '<b>Wire</b>: JSON-RPC 2.0. tools/list then tools/call. Errors like -32601 and -32602.',
    '<b>M times N to M plus N</b>: wrap each tool once, connect each app once.'],
    'MCP 1.2: build your own server in Python and TypeScript.')}
{files('Two tasks: count connectors, and route JSON-RPC methods.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What problem does MCP solve?', ['Slow GPUs', 'Every app needing its own connector to every tool', 'Spelling mistakes', 'Battery life'], 1, 'M times N.', 'One standard plug.')
K.quiz('e', 'Who released MCP as an open standard in November 2024?', ['Anthropic', 'A bank', 'A phone maker', 'A university'], 0, 'Claude’s maker.', 'Now under the Agentic AI Foundation.')
K.quiz('e', 'The app the user works in, such as Claude Desktop, is the', ['Server', 'Host', 'Resource', 'Prompt'], 1, 'It hosts clients.', 'Host.')
K.quiz('e', 'MCP messages use', ['XML', 'JSON-RPC 2.0', 'CSV', 'Morse code'], 1, 'Method, id, params.', 'JSON-RPC 2.0.')
K.quiz('m', 'How many clients does a host create for three servers?', ['One', 'Three', 'Nine', 'None'], 1, 'One per server.', 'Each client holds one connection.')
K.quiz('m', 'Which primitive does the model decide to call?', ['Tools', 'Resources', 'Prompts', 'Roots'], 0, 'Actions.', 'Resources are app picked, prompts user picked.')
K.quiz('m', 'A prompt primitive is usually shown to users as', ['An error', 'A slash command', 'A password box', 'A chart'], 1, 'User controlled.', 'Such as /review-pr.')
K.quiz('m', 'Error code -32601 means', ['Bad params', 'Method not found', 'Success', 'Timeout'], 1, 'JSON-RPC standard.', '-32602 is invalid params.')
K.quiz('h', 'Why does one client per server help security?', ['It is faster', 'Servers cannot see each other’s data through the host', 'It saves disk', 'It is required by HTTP'], 1, 'Isolation.', 'The host decides what each sees.')
K.quiz('h', 'In revision 2026-07-28, Sampling and Roots are', ['New features', 'Deprecated', 'Required', 'Renamed to tools'], 1, 'Being phased out.', 'Pass folders as arguments, call model APIs directly.')
K.quiz('x', 'Interview: your company has 5 AI apps and 12 internal systems. Make the case for MCP.', ['It is trendy', '60 custom connectors become 17 MCP pieces, each server is built, secured and tested once, and new apps get every tool for free', 'It removes the need for auth', 'It makes models smarter'], 1, 'Count and reuse.', 'Plus a single place to enforce security.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A team has 3 AI apps and 5 tools. Custom connectors without a standard?', '15', 'Multiply.', ['3 apps.', '5 tools.', eq('3 &times; 5 = 15')], check=15)
K.calc('e', 'Same team with MCP: how many pieces (clients plus servers to build)?', '8', 'Add.', ['3 + 5.', 'Each built once.', eq('8')], check=8)
K.calc('m', 'A company has 6 apps and 10 tools. How many connectors does MCP save?', '44', 'M times N minus M plus N.', ['6 &times; 10 = 60.', '6 + 10 = 16.', eq('60 &minus; 16 = 44')], check=44)
K.calc('m', 'A host connects to 4 servers. Each server has 7 tools. How many tool definitions can the model see?', '28', 'Multiply.', ['4 servers.', '7 tools each.', eq('28 tools')], check=28)
K.calc('h', 'Each tool definition costs about 120 tokens. With 28 tools, how many tokens per model call go to definitions?', '3360', 'Multiply.', ['28 tools.', '&times; 120.', eq('3,360 tokens')], check=3360)
K.calc('h', 'An agent makes 15 model calls in a task, each resending 3,360 tokens of tool definitions. Total tokens spent on definitions?', '50400', 'Multiply.', ['15 calls.', '&times; 3,360.', eq('50,400 tokens')], check=50400)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('glue', 'e', 'Count the connectors',
         '<p>Write <code>saving(apps, tools)</code> that returns a tuple: the number of custom connectors without a standard (apps times tools), the number of MCP pieces (apps plus tools), and how many are saved.</p>',
         '''
def saving(apps, tools):
    # your code here
    pass
''', [('saving(3, 5)', (15, 8, 7)), ('saving(1, 1)', (1, 2, -1)), ('saving(6, 10)', (60, 16, 44))],
         '''
def saving(apps, tools):
    custom = apps * tools
    pieces = apps + tools
    return (custom, pieces, custom - pieces)
''', 'Two lines of arithmetic. Notice that with one app and one tool, a standard costs more.', '<p>Standards pay off as the number of apps and tools grows.</p>')
K.assign('route', 'm', 'Route JSON-RPC methods',
         '<p>Write <code>route(msg, tools)</code>. msg is a dict with "id", "method" and maybe "params". tools maps names to functions taking one dict. For "tools/list" return {"id": id, "result": sorted tool names}. For "tools/call" run the tool with params["arguments"] and return {"id": id, "result": value}. If the tool name is unknown return {"id": id, "error": -32602}. Any other method returns {"id": id, "error": -32601}.</p>',
         '''
def route(msg, tools):
    # your code here
    pass
''', [('route({"id": 1, "method": "tools/list"}, {"b": len, "a": len})', {'id': 1, 'result': ['a', 'b']}),
      ('route({"id": 2, "method": "tools/call", "params": {"name": "n", "arguments": {"x": 1}}}, {"n": len})', {'id': 2, 'result': 1}),
      ('route({"id": 3, "method": "tools/call", "params": {"name": "zz", "arguments": {}}}, {"n": len})', {'id': 3, 'error': -32602}),
      ('route({"id": 4, "method": "ping"}, {})', {'id': 4, 'error': -32601})],
         '''
def route(msg, tools):
    i = msg["id"]
    if msg["method"] == "tools/list":
        return {"id": i, "result": sorted(tools)}
    if msg["method"] == "tools/call":
        name = msg["params"]["name"]
        if name not in tools:
            return {"id": i, "error": -32602}
        return {"id": i, "result": tools[name](msg["params"]["arguments"])}
    return {"id": i, "error": -32601}
''', 'Check the method first, then the tool name.', '<p>Every MCP SDK has a router like this at its heart.</p>')

K.must('MCP', 'Open protocol from Anthropic (25 Nov 2024), now under the Agentic AI Foundation (Linux Foundation, Dec 2025). Any app, any tool.')
K.must('Roles', 'Host = the user’s app. Client = one per server, inside the host. Server = offers tools, resources, prompts.')
K.must('Primitives', 'Tools (model controlled), resources (application controlled, URIs), prompts (user controlled, slash commands).')
K.must('Wire format', 'JSON-RPC 2.0: method, id, params. result or error. -32601 method not found, -32602 invalid params.')
K.must('Why', 'M apps times N tools connectors become M plus N pieces. Build, secure and test each server once.')

T = K.topic(
    slug='ag-mcp', topic='ag-mcp', step=(1, 'MCP basics', 'ag-m1', 'What MCP is, how to build a server, and how clients reach servers over stdio and HTTP.', 'Model Context Protocol'),
    title='MCP: one standard plug for tools', short='What MCP is', badge='1.1', minutes=40,
    lead='Why the Model Context Protocol exists, the host, client and server roles, the three primitives (tools, resources, prompts), the JSON-RPC 2.0 messages on the wire, and how hosts are configured to use servers.',
    desc='MCP, Model Context Protocol, host, client, server, tools, resources, prompts, JSON-RPC 2.0, tools/list, tools/call, error codes, M times N, Agentic AI Foundation, sampling, roots, elicitation, mcp.json, protocol revisions, TypeScript',
    summary='What MCP is, its roles and primitives, and the JSON-RPC messages it uses.',
    keywords=['MCP', 'host client server', 'tools resources prompts', 'JSON-RPC'],
    recap='<p>MCP turns M times N custom connectors into M plus N standard pieces. Hosts run one client per server, servers offer tools, resources and prompts, and everything travels as JSON-RPC 2.0.</p>',
    added='2026-12-07')
