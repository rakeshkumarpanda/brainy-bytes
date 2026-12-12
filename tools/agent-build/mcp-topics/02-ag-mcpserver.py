# MCP 1.2: building MCP servers. Every SDK listing below was run with the real SDKs while writing: the Python SDK
# mcp 2.3.0 (version 2.0.0 released 28 July 2026, FastMCP renamed MCPServer, import from mcp.server, ToolError in
# mcp.server.mcpserver.exceptions, other exceptions reach the model only as a generic message, Pydantic return types
# give structuredContent and an outputSchema, in memory testing with Client(server)) and the TypeScript SDK
# @modelcontextprotocol/server 2.4.0 (v2.0.0 on npm 27 July 2026, ESM only, McpServer.registerTool with a zod/v4
# object as inputSchema, StdioServerTransport from @modelcontextprotocol/server/stdio). Tool annotations (readOnlyHint,
# destructiveHint, idempotentHint, openWorldHint) come from spec revision 2025-03-26, structured output from
# 2025-06-18. MCP Inspector: npx @modelcontextprotocol/inspector, or mcp dev server.py for Python.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, local, setup, lab

chapter('ag-mcpserver')
K = Kit()

K.code('deco', r'''
# How an SDK turns a typed function into a tool definition: read the name, docstring and type hints.
import inspect

JSON_TYPE = {str: "string", int: "integer", float: "number", bool: "boolean"}
REGISTRY = {}

def tool(fn):
    sig = inspect.signature(fn)
    props, required = {}, []
    for name, p in sig.parameters.items():
        props[name] = {"type": JSON_TYPE[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    REGISTRY[fn.__name__] = {"description": inspect.getdoc(fn),
                             "inputSchema": {"type": "object", "properties": props, "required": required}}
    return fn

@tool
def renew(title: str, days: int = 7) -> str:
    """Renew a borrowed library book for some more days."""
    return title + " renewed for " + str(days) + " days"

print(REGISTRY["renew"]["description"])
print(REGISTRY["renew"]["inputSchema"])
''')

K.code('check', r'''
# Check arguments against the schema before running the tool. Bad input becomes a tool error the model can read.
SCHEMA = {"properties": {"title": {"type": "string"}, "days": {"type": "integer"}}, "required": ["title"]}
PY = {"string": str, "integer": int}

def validate(args):
    problems = []
    for name in SCHEMA["required"]:
        if name not in args:
            problems.append(name + " is required")
    for name, value in args.items():
        if name not in SCHEMA["properties"]:
            problems.append(name + " is not a known argument")
        elif type(value) is not PY[SCHEMA["properties"][name]["type"]]:
            problems.append(name + " should be " + SCHEMA["properties"][name]["type"])
    return problems

for args in [{"title": "Malgudi Days", "days": 7}, {"days": "seven"}, {"title": "Gitanjali", "colour": "red"}]:
    bad = validate(args)
    print({"isError": True, "text": "; ".join(bad)} if bad else {"isError": False, "text": "renewed"})
''')

PY_SERVER = '''from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel

mcp = MCPServer("Library")
BOOKS = {"wings of fire": None, "malgudi days": "12 Dec"}   # title -> due back date, None if on the shelf

class Status(BaseModel):
    title: str
    on_shelf: bool
    due_back: str | None = None

@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True))
def book_status(title: str) -> Status:
    """Tell whether a library book is on the shelf or lent out, and when it is due back."""
    if title.lower() not in BOOKS:
        raise ToolError(f"No book called {title!r}. Check the spelling or search the catalogue first.")
    due = BOOKS[title.lower()]
    return Status(title=title, on_shelf=due is None, due_back=due)

@mcp.resource("library://hours")
def hours() -> str:
    """Opening hours of the library."""
    return "Monday to Saturday, 9 am to 6 pm"

@mcp.prompt()
def recommend(age: int) -> str:
    """Ask for a book suggestion for a reader of a given age."""
    return f"Suggest one book from the library for a {age} year old reader, and say why."

if __name__ == "__main__":
    mcp.run()                     # stdio. For a remote server: mcp.run("streamable-http", port=8000)'''

TS_SERVER = '''import { McpServer } from "@modelcontextprotocol/server";
import { StdioServerTransport } from "@modelcontextprotocol/server/stdio";
import * as z from "zod/v4";

const server = new McpServer({ name: "library", version: "1.0.0" });
const books: Record<string, string> = { "wings of fire": "on shelf", "malgudi days": "lent until 12 Dec" };

server.registerTool(
  "book_status",
  {
    description: "Tell whether a library book is on the shelf or lent out.",
    inputSchema: z.object({ title: z.string().describe("Book title") }),
    annotations: { readOnlyHint: true },
  },
  async ({ title }) => ({
    content: [{ type: "text", text: books[title.toLowerCase()] ?? "not in this library" }],
  }),
);

await server.connect(new StdioServerTransport());'''

PY_TEST = '''import asyncio
from mcp import Client
from server import mcp            # the server object from server.py

async def main():
    async with Client(mcp) as client:          # in memory: no process, no network
        tools = await client.list_tools()
        print([t.name for t in tools.tools])
        r = await client.call_tool("book_status", {"title": "Malgudi Days"})
        print(r.structured_content)            # {'title': 'Malgudi Days', 'on_shelf': False, 'due_back': '12 Dec'}
        r = await client.call_tool("book_status", {"title": "Harry"})
        print(r.is_error, r.content[0].text)   # True  Error executing tool book_status: No book called 'Harry'...

asyncio.run(main())'''

TS_MINI = r'''
// A tiny tool registry with typed handlers and the four tool annotations from the MCP spec.
type Annotations = { readOnlyHint?: boolean; destructiveHint?: boolean; idempotentHint?: boolean; openWorldHint?: boolean };
type ToolDef = { description: string; annotations: Annotations; run: (args: Record<string, string>) => string };

const registry = new Map<string, ToolDef>();
function registerTool(name: string, def: ToolDef): void {
  if (!/^[a-zA-Z0-9_-]{1,128}$/.test(name)) throw new Error(`bad tool name: ${name}`);
  registry.set(name, def);
}

registerTool("book_status", { description: "Is a book on the shelf?", annotations: { readOnlyHint: true }, run: (a) => `${a.title}: on shelf` });
registerTool("cancel_hold", { description: "Cancel a hold on a book.", annotations: { destructiveHint: true, idempotentHint: true }, run: (a) => `hold on ${a.title} cancelled` });

for (const [name, def] of registry) {
  const ask = def.annotations.readOnlyHint ? "run freely" : "ask the user first";
  console.log(`${name}: ${ask} -> ${def.run({ title: "Gitanjali" })}`);
}
try { registerTool("book status", { description: "x", annotations: {}, run: () => "" }); } catch (e) { console.log((e as Error).message); }
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'A server is a small program', f'''
{talk('An MCP server is just a small program that offers tools, resources and prompts in the MCP format. You do not write JSON-RPC by hand. An SDK does that. You write ordinary functions with type hints and a short description, and mark them with a decorator. The SDK reads the function name, the description and the types, builds the JSON Schema, checks every call against it, runs your code and wraps the answer. Step through the animation to see that happen, then change the type and send a value that does not fit.')}
{wwh('A program that wraps your code or data as MCP tools, resources and prompts.',
     'Write it once, and every MCP host can use it: Claude Desktop, Claude Code, IDEs and your own agents.',
     'Write typed functions, mark them with @mcp.tool() (Python) or registerTool (TypeScript), and run over stdio or HTTP.')}
{scene('the school library counter', '<p>A school library has one counter. Students ask “is Wings of Fire on the shelf?” or “can I renew Malgudi Days?”. The librarian checks the register and answers. An MCP server is that counter for AI apps: a clear list of questions it can answer, a fixed form for each, and the same answers for everyone who asks.</p>')}
{viz('agmcpserver')}
''', kw=['MCP server', 'SDK', 'decorator', 'type hints', 'JSON Schema'])

K.lesson('inside', 'What the SDK does for you', f'''
{talk('This short program copies the trick every SDK uses. It reads the function’s signature with the inspect module, turns each Python type into a JSON Schema type, marks arguments without a default as required, and stores the docstring as the description. The second program shows the other half: checking the arguments the model sends before your code runs. A missing title, a word where a number should be, or an unknown argument all come back as a readable tool error.')}
{run('deco')}
{run('check')}
{note('Arguments with a default value become optional in the schema. The model may leave them out.', 'tip')}
''', kw=['inspect', 'signature', 'required', 'validation', 'isError'])

K.lesson('python', 'A real server in Python', f'''
{talk('Here is a complete server with the official Python SDK, version 2. The class is called MCPServer. In version 1 it was called FastMCP, and you will still see that name in older tutorials. The server has one tool, one resource and one prompt. The tool returns a Pydantic model, so the SDK also publishes an output schema and sends structured content that programs can read without parsing text. If the book is unknown, the tool raises ToolError with a helpful message. Any other exception is reported to the model only as a short generic error, so stack traces and secrets stay on the server.')}
{setup('the Python SDK', [
    ['Install uv', 'from docs.astral.sh/uv, or use pip in a virtual environment.'],
    ['Create a project', '<code>uv init library-server</code> then <code>cd library-server</code>.'],
    ['Add the SDK', '<code>uv add "mcp[cli]"</code> (Python 3.10 or newer).'],
    ['Save the code', 'as <code>server.py</code>.'],
    ['Test it', '<code>uv run mcp dev server.py</code> opens the MCP Inspector in your browser.']])}
{local('server.py', PY_SERVER, {1: 'Version 2 of the SDK: MCPServer, imported from mcp.server.', 6: 'The server’s name, shown to hosts.', 9: 'A Pydantic model as the return type gives an output schema and structured content.', 14: 'A read only tool. The annotation tells hosts it changes nothing.', 16: 'The docstring is the description the model reads.', 18: 'ToolError: this message reaches the model so it can fix its next call.', 22: 'A resource with a URI. The app decides when to attach it.', 27: 'A prompt the user can pick, often as a slash command.', 33: 'stdio by default. Streamable HTTP for a remote server.'})}
''', kw=['Python SDK', 'MCPServer', 'FastMCP', 'ToolError', 'Pydantic', 'structured content', 'resource', 'prompt'])

K.lesson('ts', 'A real server in TypeScript', f'''
{talk('The TypeScript SDK version 2 split into separate packages: one for servers and one for clients. You create an McpServer, call registerTool with a name, a description and an input schema written with zod, and connect a transport. The handler receives the checked arguments and returns content blocks. Below the real server is a small offline registry you can run in the playground. It checks tool names against the allowed pattern and uses annotations to decide which tools may run without asking.')}
{setup('the TypeScript SDK', [
    ['Install Node.js', 'version 20 or newer from nodejs.org.'],
    ['Create a project', '<code>npm init -y</code>, then set <code>"type": "module"</code> in package.json.'],
    ['Add packages', '<code>npm install @modelcontextprotocol/server zod</code> and <code>npm install -D tsx typescript @types/node</code>.'],
    ['Save and run', 'save as <code>server.ts</code>, then test with <code>npx @modelcontextprotocol/inspector npx tsx server.ts</code>.']])}
{local('server.ts', TS_SERVER, {1: 'Version 2 packages: @modelcontextprotocol/server for servers.', 3: 'zod version 4 describes the input. Valibot and ArkType also work.', 5: 'Name and version identify the server.', 12: 'The input schema is a zod object. The SDK turns it into JSON Schema.', 13: 'Annotations are hints for hosts, not security controls.', 15: 'The handler gets checked, typed arguments and returns content blocks.', 20: 'stdio transport: the host starts this file as a child process.'}, lang='typescript')}
{tsrun('tool_registry', TS_MINI, {2: 'The four annotations from the spec. All are optional hints.', 7: 'Tool names must match this pattern: letters, digits, underscore and hyphen.', 15: 'A host can use readOnlyHint to skip the confirmation step.', 18: 'A space in the name is rejected.'})}
''', kw=['TypeScript SDK', 'McpServer', 'registerTool', 'zod', 'annotations', 'readOnlyHint', 'destructiveHint'])

K.lesson('test', 'Testing a server before anyone uses it', f'''
{talk('Never connect a new server straight to a real agent. First open it in the MCP Inspector, a small web page from the MCP project that lists your tools, resources and prompts and lets you call them by hand. Then write automatic tests. The Python SDK lets a client talk to the server object in memory, with no process and no network, so tests are fast. Test the happy path, a bad argument, and an unknown item.')}
{local('test_server.py', PY_TEST, {6: 'Pass the server object itself: an in memory connection, ideal for tests.', 10: 'Structured content from the Pydantic return type.', 12: 'An unknown book: is_error is True and the ToolError message reaches the model.'})}
{table(['Check', 'Why'], [
    ['Every tool has a clear description', 'The model chooses tools by description alone'],
    ['Bad arguments give a helpful error', 'The model can correct itself on the next call'],
    ['Crashes do not leak details', 'Stack traces can contain paths, keys and data'],
    ['Read only tools are marked', 'Hosts can skip confirmations for safe tools'],
    ['Destructive tools are marked', 'Hosts can ask the user first'],
    ['Logs go to stderr', 'stdout is reserved for protocol messages on stdio']])}
''', kw=['MCP Inspector', 'mcp dev', 'testing', 'in memory client', 'pytest'])

K.lesson('design', 'Designing good servers', f'''
{talk('A server is a product for a model. Fewer, well named tools beat many tiny ones, because every definition costs tokens on every call and similar tools confuse the model. Name tools by the job, such as search issues, not by your internal API path. Return short, useful text, and put long data behind resources or pagination. Annotations such as read only or destructive are hints that help hosts decide when to ask the user, but a host must not trust them from a server it does not trust. Real safety lives in your server’s own permission checks.')}
{table(['Do', 'Avoid'], [
    ['A few tools shaped around user jobs', 'One tool per internal API endpoint'],
    ['Descriptions that say when to use the tool', 'One word descriptions'],
    ['Short results with ids for follow up calls', 'Dumping whole database rows'],
    ['Pagination and filters for big lists', 'Returning ten thousand items'],
    ['Server side permission checks', 'Trusting annotations or the model to be careful']])}
{see('agents', 'ag-tools', 'Designing tools', 'The same rules for any tool, from the Tool use section.')}
{deep('Annotations are hints, not guarantees', '<p>The spec says clients must treat tool annotations as untrusted unless they come from a trusted server. A malicious server could mark a deleting tool as read only. Hosts therefore combine annotations with their own allowlists and user confirmations.</p>')}
''', kw=['tool design', 'descriptions', 'pagination', 'annotations are hints', 'permissions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can run the example server and call it from the Inspector. A student writes their own tools with types and descriptions. A professional adds resources, structured output, helpful errors, tests and safe logging. An expert designs a server around user jobs, keeps token cost low, and ships it with versioning, security review and monitoring.')}
{ladder(
    '<p>Runs a sample server and calls a tool in the Inspector.</p>',
    '<p>Writes typed tools with good descriptions in Python or TypeScript.</p>',
    '<p>Resources, prompts, structured output, ToolError messages, tests, stderr logs.</p>',
    '<p>Job shaped tool sets, low token cost, security review, versioned releases.</p>')}
{grow('Run a server.', 'Write tools.', 'Ship a tested server.')}
{lab('Build a homework helper server', 'Make a server with two tools: <code>add_homework(subject: str, due: str)</code> and <code>list_homework()</code>, kept in a Python list. Add a resource <code>school://timetable</code>. Open it with <code>uv run mcp dev server.py</code>, add two items and list them. Then add it to your host with <code>claude mcp add homework -- uv run server.py</code> (or your host’s config file) and ask the model what is due this week.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Server</b>: typed functions plus an SDK. Python: MCPServer and @mcp.tool(). TypeScript: McpServer.registerTool with zod.',
    '<b>Schemas</b>: built from type hints. Arguments without defaults are required. Calls are checked first.',
    '<b>Errors</b>: ToolError messages reach the model. Other crashes give only a generic message.',
    '<b>Extras</b>: resources (URIs), prompts (templates), structured output, annotations (hints only).',
    '<b>Test</b>: MCP Inspector by hand, in memory Client(server) in tests, logs to stderr.'],
    'MCP 1.3: how clients reach servers over stdio and Streamable HTTP.')}
{files('Two tasks: build a schema from argument types, and lint tool definitions.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'In the Python SDK version 2, the server class is called', ['FastMCP', 'MCPServer', 'Flask', 'ToolBox'], 1, 'Renamed in v2.', 'FastMCP was the v1 name.')
K.quiz('e', 'Which decorator turns a Python function into a tool?', ['@mcp.tool()', '@app.route', '@property', '@staticmethod'], 0, 'tool.', '@mcp.tool().')
K.quiz('e', 'Where does the tool’s description come from in Python?', ['The file name', 'The docstring', 'A random string', 'The return value'], 1, 'Triple quoted text.', 'The docstring.')
K.quiz('e', 'Which tool lets you call your server by hand in a browser?', ['MCP Inspector', 'Paint', 'A spreadsheet', 'A compiler'], 0, 'Inspect.', 'mcp dev or npx @modelcontextprotocol/inspector.')
K.quiz('m', 'An argument with a default value is', ['Required', 'Optional in the schema', 'Forbidden', 'Hidden'], 1, 'Default.', 'Only arguments without defaults are required.')
K.quiz('m', 'In TypeScript SDK v2, the input schema is written with', ['XML', 'zod (or another Standard Schema library)', 'SQL', 'YAML only'], 1, 'Schema library.', 'zod/v4 objects.')
K.quiz('m', 'A tool raises ToolError("No such book"). The model sees', ['Nothing', 'isError true with that message', 'A crash of the host', 'A stack trace'], 1, 'Deliberate error.', 'Helpful messages let it fix the next call.')
K.quiz('m', 'A tool crashes with KeyError. The model sees', ['The full stack trace', 'A short generic error, details stay on the server', 'The database password', 'Nothing at all'], 1, 'Safety.', 'Unexpected crashes are not leaked.')
K.quiz('h', 'Why return a Pydantic model instead of a string?', ['It is shorter', 'It gives an output schema and structured content programs can read', 'It is required', 'It hides the data'], 1, 'Structure.', 'Plus readable text for the model.')
K.quiz('h', 'A server marks a deleting tool as readOnlyHint true. A careful host', ['Trusts it', 'Treats annotations from untrusted servers as hints only', 'Deletes the server', 'Crashes'], 1, 'Hints.', 'Real safety is in permission checks and confirmations.')
K.quiz('x', 'Interview: your team wants to expose 40 internal REST endpoints as 40 MCP tools. Advice?', ['Ship all 40', 'Group them into a few job shaped tools with clear descriptions, paginate results, mark destructive ones, enforce permissions server side, and test in the Inspector', 'Hide the descriptions', 'Use one tool called do_anything'], 1, 'Design for the model.', 'Fewer, clearer tools cost fewer tokens and confuse less.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A function has 4 arguments and 1 of them has a default. How many are required in the schema?', '3', 'Subtract.', ['4 arguments.', '1 optional.', eq('3 required')], check=3)
K.calc('e', 'A server has 6 tools, 2 resources and 3 prompts. How many items in total?', '11', 'Add.', ['6 + 2 + 3.', 'All primitives.', eq('11')], check=11)
K.calc('m', '40 tools at about 150 tokens each. How many tokens of definitions per call?', '6000', 'Multiply.', ['40 &times; 150.', 'Every call.', eq('6,000 tokens')], check=6000)
K.calc('m', 'Merging them into 8 job shaped tools of 200 tokens each. Tokens saved per call?', '4400', 'Old minus new.', ['8 &times; 200 = 1,600.', '6,000 &minus; 1,600.', eq('4,400 tokens')], check=4400)
K.calc('h', 'At 300 calls a day, how many definition tokens does that merge save per day?', '1320000', 'Multiply.', ['4,400 per call.', '&times; 300.', eq('1,320,000 tokens')], check=1320000)
K.calc('h', 'With 3 dollars per million input tokens, how many dollars a day is that? One decimal.', '4.0', 'Scale.', ['1.32 million tokens.', '&times; 3.', eq('3.96 &asymp; 4.0 dollars')], check=3.96, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('schema', 'e', 'Build an input schema',
         '<p>Write <code>build_schema(params)</code>. params is a list of (name, type_name, has_default) tuples, where type_name is "str", "int", "float" or "bool". Return a dict with "type": "object", "properties" mapping each name to {"type": json_type} (string, integer, number, boolean), and "required" listing the names without a default, in order.</p>',
         '''
def build_schema(params):
    # your code here
    pass
''', [('build_schema([("title", "str", False), ("days", "int", True)])', {'type': 'object', 'properties': {'title': {'type': 'string'}, 'days': {'type': 'integer'}}, 'required': ['title']}),
      ('build_schema([])', {'type': 'object', 'properties': {}, 'required': []}),
      ('build_schema([("ok", "bool", False), ("x", "float", False)])["required"]', ['ok', 'x'])],
         '''
def build_schema(params):
    names = {"str": "string", "int": "integer", "float": "number", "bool": "boolean"}
    props, required = {}, []
    for name, type_name, has_default in params:
        props[name] = {"type": names[type_name]}
        if not has_default:
            required.append(name)
    return {"type": "object", "properties": props, "required": required}
''', 'A small mapping from Python type names to JSON Schema types.', '<p>This is what @mcp.tool() does with your type hints.</p>')
K.assign('lint', 'm', 'Lint tool definitions',
         '<p>Write <code>lint(tool)</code>. tool is a dict with "name", "description" and "annotations" (a dict). Return a list of problems, in this order: "bad name" if the name is not 1 to 128 letters, digits, underscore or hyphen, "short description" if the description has fewer than 20 characters, and "unmarked delete" if the name contains "delete" but annotations has no destructiveHint set to True.</p>',
         '''
import re

def lint(tool):
    # your code here
    pass
''', [('lint({"name": "book_status", "description": "Tell whether a book is on the shelf.", "annotations": {}})', []),
      ('lint({"name": "delete hold", "description": "Delete", "annotations": {}})', ['bad name', 'short description', 'unmarked delete']),
      ('lint({"name": "delete_hold", "description": "Delete a hold on a library book.", "annotations": {"destructiveHint": True}})', [])],
         '''
import re

def lint(tool):
    problems = []
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,128}", tool["name"]):
        problems.append("bad name")
    if len(tool["description"]) < 20:
        problems.append("short description")
    if "delete" in tool["name"] and tool["annotations"].get("destructiveHint") is not True:
        problems.append("unmarked delete")
    return problems
''', 'Use re.fullmatch for the name pattern.', '<p>Run a linter like this in CI so every new tool is described and marked well.</p>')

K.must('Python server', 'from mcp.server import MCPServer. mcp = MCPServer("name"). @mcp.tool(), @mcp.resource("uri"), @mcp.prompt(). mcp.run(). (v1 called it FastMCP.)')
K.must('TypeScript server', '@modelcontextprotocol/server: new McpServer, registerTool(name, description and zod inputSchema, handler), connect(new StdioServerTransport()).')
K.must('Schemas', 'Built from type hints or zod. No default means required. The SDK validates every call before your code runs.')
K.must('Errors', 'ToolError message reaches the model (isError true). Other crashes give a generic message. Never leak stack traces.')
K.must('Testing', 'MCP Inspector (mcp dev server.py or npx @modelcontextprotocol/inspector), in memory Client(server) in tests, logs to stderr.')

T = K.topic(
    slug='ag-mcpserver', topic='ag-mcpserver', step=(1, 'MCP basics', 'ag-m1', 'What MCP is, how to build a server, and how clients reach servers over stdio and HTTP.', 'Model Context Protocol'),
    title='Building MCP servers in Python and TypeScript', short='Building MCP servers', badge='1.2', minutes=50,
    lead='Turn typed functions into MCP tools with the official Python and TypeScript SDKs, add resources and prompts, return structured output and helpful errors, test with the MCP Inspector and in memory clients, and design servers that models use well.',
    desc='MCP server, Python SDK, MCPServer, FastMCP, @mcp.tool, resource, prompt, TypeScript SDK, McpServer, registerTool, zod, inputSchema, outputSchema, structured content, ToolError, isError, annotations, readOnlyHint, destructiveHint, MCP Inspector, mcp dev, testing, tool design',
    summary='Build, test and design MCP servers with the Python and TypeScript SDKs.',
    keywords=['MCP server', 'MCPServer', 'registerTool', 'MCP Inspector'],
    recap='<p>Write typed functions, let the SDK build schemas and check calls, return helpful errors and structured output, and test in the Inspector and in memory before any agent uses the server.</p>',
    added='2026-12-07')
