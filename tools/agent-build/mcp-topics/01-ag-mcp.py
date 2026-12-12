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
{talk('In the Tool use section you wrote tools by hand inside your own agent. That works for one agent. But a company may have a chat app, a code editor plugin and a support bot, and each needs the same tools: GitHub, the calendar, the database. Without a standard, every app builds its own connector to every tool, and every connector breaks in its own way. The Model Context Protocol, MCP for short, fixes this. Anthropic released it as an open standard on 25 November 2024. A tool is wrapped once as an MCP server, and any app that speaks MCP can use it. In December 2025 MCP became a founding project of the Agentic AI Foundation under the Linux Foundation, so no single company owns it.')}
{wwh('An open protocol that lets AI apps discover and use tools, data and prompts from separate programs called MCP servers.',
     'Without it, M apps and N tools need M times N custom connectors. With it, M plus N.',
     'Each app runs MCP clients, each tool is wrapped as an MCP server, and they exchange JSON-RPC 2.0 messages over stdio or HTTP.')}
{scene('the phone charger drawer', '<p>Most homes once had a drawer full of chargers, one for each phone, camera and speaker. Then most devices moved to USB-C, and one cable charged them all. MCP aims to do the same for AI tools: one kind of plug, so any app can use any tool.</p>')}
{viz('agmcp')}
{run('glue')}
''', kw=['MCP', 'Model Context Protocol', 'M times N', 'open standard', 'USB-C', 'Agentic AI Foundation'])

K.lesson('roles', 'Hosts, clients and servers', f'''
{talk('MCP has three roles. The host is the app you use, such as Claude Desktop, Claude Code, an IDE or your own agent. The host creates one MCP client for each server it connects to, and each client keeps one connection. The server is a separate program that offers capabilities. Keeping one client per server means servers cannot see each other, and the host decides what the model sees. This matters for safety: a weather server should never be able to read what your email server returned.')}
{table(['Role', 'What it is', 'Example'], [
    ['Host', 'The AI app the user works in. It owns the model and the user’s trust.', 'Claude Desktop, Claude Code, an IDE, your own agent'],
    ['Client', 'A connector inside the host, one per server', 'The part that talks to the GitHub server'],
    ['Server', 'A program that offers tools, resources and prompts', 'A GitHub server, a files server, a database server']])}
{steps('What happens when a host starts', [
    'The host reads its configuration and starts or connects one client per server.',
    'Each client learns what its server offers (tools/list, resources/list, prompts/list).',
    'The host gives the tool definitions to the model, together with the user’s message.',
    'When the model asks for a tool, the host routes the call through the right client.',
    'The server does the work and returns content. The host decides what goes back to the model.'])}
{note('One client per server is a security boundary. Servers never talk to each other directly through the host.', 'tip')}
''', kw=['host', 'client', 'server', 'one client per server', 'isolation'])

K.lesson('prims', 'Tools, resources and prompts', f'''
{talk('A server can offer three kinds of things, called primitives. Tools are actions the model decides to call, like get forecast or create issue. Resources are pieces of data the app can read and attach as context, such as a file, a database schema or a log, each with a URI such as file colon slash slash. Prompts are ready made templates a user picks, often shown as slash commands, such as review this pull request. The difference is who is in control: the model picks tools, the application picks resources, and the user picks prompts.')}
{table(['Primitive', 'Who controls it', 'Example', 'Methods'], [
    ['Tools', 'The model decides when to call', 'search_issues, send_message', 'tools/list, tools/call'],
    ['Resources', 'The application decides what to attach', 'file:///notes.md, db://schema', 'resources/list, resources/read'],
    ['Prompts', 'The user picks one, often as a slash command', '/review-pr, /summarise-meeting', 'prompts/list, prompts/get']])}
{versus('Older client features', ['Feature', 'What it did', 'Status in 2026-07-28'], [
    ['Sampling', 'A server asks the host’s model to write text', 'Deprecated. Call a model API directly.'],
    ['Roots', 'The host tells a server which folders it may use', 'Deprecated. Pass folders as tool arguments or config.'],
    ['Elicitation', 'A server asks the user a question mid call', 'Now done with input_required results (chapter 2.2)']],
    'Deprecated features still work for at least twelve months, but new servers should not depend on them.')}
''', kw=['primitives', 'tools', 'resources', 'prompts', 'model controlled', 'sampling', 'roots', 'elicitation'])

K.lesson('wire', 'The messages on the wire', f'''
{talk('Every MCP message is JSON-RPC 2.0, a small and old standard for remote calls. A request has a method name, an id and parameters. A response has the same id and either a result or an error. Standard error codes are reused: minus 32601 means the method does not exist, and minus 32602 means the parameters are wrong. Step through this tiny server, written in plain Python with no libraries, to see the exact shapes. Real SDKs do this part for you.')}
{run('rpc')}
{flow([
    ['Client', 'tools/list', 'Nothing, or a cursor for the next page'],
    ['Server', 'result.tools', 'For each tool: name, description, inputSchema (JSON Schema), optional outputSchema'],
    ['Client', 'tools/call', 'params.name and params.arguments filled in by the model'],
    ['Server', 'result.content', 'Content blocks (text, image, resource link) and isError, optional structuredContent'],
    ['Either', 'error', 'code and message, such as -32601 Method not found']])}
''', kw=['JSON-RPC 2.0', 'request', 'response', 'id', 'error codes', '-32601', '-32602', 'tools/call'])

K.lesson('ts', 'The same exchange in TypeScript', f'''
{talk('Here is the same tiny server in TypeScript, with types for requests and responses. The compiler checks that every reply has the right shape. Run it in the playground and step through each line, then try calling a tool that does not exist.')}
{tsrun('json_rpc', TS_RPC, {2: 'A request: version, id, method and optional params.', 3: 'A response carries the same id and either a result or an error.', 5: 'The tools this server offers, by name.', 10: 'tools/list returns the names.', 13: 'An unknown tool name is bad params: -32602.', 16: 'Any other method: -32601 Method not found.'})}
''', kw=['TypeScript', 'JSON-RPC types', 'Record'])

K.lesson('use', 'Connecting a server to a host', f'''
{talk('Most hosts read a small JSON file that lists servers. A local server gives the command to start it. A remote server gives its URL. In Claude Code you can also add one from the terminal, for example claude mcp add library, two dashes, python server dot py. After connecting, the host lists the tools and you can ask the model to use them. Only add servers you trust, because a server’s tool descriptions and results go straight into your model’s context.')}
{local('mcp.json (host configuration)', CONFIG, {3: 'A local server: the host starts this command as a child process (stdio).', 8: 'A remote server: the host connects over Streamable HTTP and signs in with OAuth.'}, lang='json', how='Hosts such as Claude Desktop, Claude Code, VS Code and Cursor each read a file shaped like this. Check your host’s documentation for the exact file name and location.')}
{table(['Version', 'What it added'], [
    ['2024-11-05', 'The first public revision: tools, resources, prompts, stdio and HTTP with SSE'],
    ['2025-03-26', 'Streamable HTTP transport, OAuth based authorization, tool annotations'],
    ['2025-06-18', 'Structured tool output, elicitation, resource links, removed JSON-RPC batching'],
    ['2025-11-25', 'Tasks (experimental), URL mode elicitation, icons, Client ID Metadata Documents'],
    ['2026-07-28', 'Stateless: no handshake, no sessions, server/discover, input_required round trips']])}
{see('genai', 'ga-mcp', 'MCP in the Generative AI subject', 'A shorter first look at MCP, if you want a warm up.')}
''', kw=['configuration', 'mcp.json', 'claude mcp add', 'versions', 'revisions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows MCP is a standard plug for tools. A student can name the roles and the three primitives and read a JSON-RPC message. A professional chooses which servers to trust, configures hosts and builds servers. An expert designs servers for many clients, follows the spec revisions and knows the security model well enough to review someone else’s server.')}
{ladder(
    '<p>MCP lets any AI app use any tool through one standard.</p>',
    '<p>Host, client, server. Tools, resources, prompts. JSON-RPC requests and results.</p>',
    '<p>Configures hosts, builds and tests servers, vets third party servers.</p>',
    '<p>Designs servers for scale and safety, tracks spec revisions, reviews others’ servers.</p>')}
{grow('Know why MCP exists.', 'Read the messages.', 'Build and vet servers.')}
{lab('Count your own glue', 'List the AI apps you or your team use and the tools each one connects to. Count the connectors today (apps times tools, roughly), then count apps plus tools. Then open the official MCP servers list on GitHub (modelcontextprotocol/servers) and find servers for three of your tools.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
