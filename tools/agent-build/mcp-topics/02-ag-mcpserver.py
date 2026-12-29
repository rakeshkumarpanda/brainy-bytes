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
<h3>The counter in the school library</h3>
<p>In a school there is a library, and at the counter sits Mrs Iyer. The pupils do not go to the shelves themselves. They ask her. &ldquo;Is Wings of Fire here?&rdquo; &ldquo;Can I keep Malgudi Days for another week?&rdquo; &ldquo;What have you got on volcanoes?&rdquo;</p>
<p>She does not answer everything. If somebody asks whether she can lend them ten rupees, she smiles and shakes her head. She has a few things that she can do, and for each of them she needs certain information. For renewing a book she needs the title and the number of days. If somebody says, &ldquo;Renew it,&rdquo; she asks, &ldquo;Which one?&rdquo;</p>
<p>She has something else that is easily overlooked. Behind her there is a door, and behind it is the register with all the names. Nobody sees it apart from her. She looks into it and says only what the person asking needs to know.</p>
<p>An MCP server is this counter. A few clear services, a form for each, a check of whether everything is there, and a closed door behind it.</p>
{wwh('A program that wraps your code or data as MCP tools, resources and prompts.',
     'Write it once, and every MCP host can use it: Claude Desktop, Claude Code, IDEs and your own agents.',
     'Write typed functions, mark them with @mcp.tool() (Python) or registerTool (TypeScript), and run over stdio or HTTP.')}
{scene('the school library counter', '<p>A school library has one counter. Students ask “is Wings of Fire on the shelf?” or “can I renew Malgudi Days?”. The librarian checks the register and answers. An MCP server is that counter for AI apps: a clear list of questions it can answer, a fixed form for each, and the same answers for everyone who asks.</p>')}
<h3>You write the service, somebody else the counter</h3>
<p>It sounds as if you had to build a lot for this. In truth you only write what is behind the door. An ordinary function: a title goes in, &ldquo;on the shelf&rdquo; or &ldquo;lent out&rdquo; comes out. Everything else, the counter, the forms, the letters with reference numbers, is supplied by a finished package. Such a package is called an SDK, software development kit.</p>
<p>You mark your function with a small sign, called a decorator, that says, &ldquo;This one is to be available at the counter.&rdquo;</p>
{viz('agmcpserver')}
<h3>See how a function turns into a form</h3>
<p>In the animation you can write everything yourself: the name of the function, the name of the entry, its kind, the description. Play it first as it is.</p>
<p>From book_status comes the name of the tool. From &ldquo;title: str&rdquo; comes a box on the form that takes text and has to be filled in. From the sentence underneath the function comes the description. You did not write a single line of JSON Schema. The package read it from what a tidy programmer writes down in any case.</p>
<p>Now take the second suggestion. The entry is called book_id and has to be a whole number. But the model sends &ldquo;Wings of Fire&rdquo;. Look at where it stops. Your function is not called at all. The check in front of it says, &ldquo;This should be a whole number,&rdquo; and this sentence goes back to the model. With the third suggestion 1042 comes, and it works.</p>
<p>The nicest exercise is one of your own. Write a function from your own life into it, perhaps water_plants with an entry minutes, and see what an agent would see of it. If you do not like the description, you have learned something about your function.</p>
''', kw=['MCP server', 'SDK', 'decorator', 'type hints', 'JSON Schema'])

K.lesson('inside', 'What the SDK does for you', f'''
<h3>Looking under the bonnet once</h3>
<p>You can drive a car without knowing how the engine works. But somebody who has looked under the bonnet once is less afraid when a light comes on. In these two short programs you look under the bonnet of the package.</p>
{run('deco')}
<h3>How a program reads a program</h3>
<p>In the first a function is examined. Python can ask a function about itself: &ldquo;What are your entries called? What kind are they? Is there a value if somebody leaves one out?&rdquo; The answer is turned into a form.</p>
<p>In the output there is first the description, &ldquo;Renew a borrowed library book for some more days.&rdquo; Then come the boxes: title is a text, days is a whole number. And under required there is only title. Why not days? Because in the function it says days: int = 7. If nobody says anything, it is seven. So the box may remain empty.</p>
<p>Do you notice what this means? The way in which you write your function decides what the model sees. If you leave out the kind, the model does not know what belongs there. If you call it x, then the box is called x. If you leave out the sentence underneath, the form has no heading. Tidy code used to be a kindness to colleagues. Here it has become part of how the thing works.</p>
{run('check')}
<h3>The check before the door</h3>
<p>The second program is Mrs Iyer&rsquo;s question, &ldquo;Which one?&rdquo; Three calls. The first is complete, &ldquo;renewed&rdquo;. In the second the title is missing and the number is a word: the title is required, and days should be a whole number. Both mistakes at once. In the third somebody has sent a colour: &ldquo;colour is not a known argument&rdquo;.</p>
<p>Look at how these messages are written. The model reads them and can do something with them in the next round. &ldquo;Invalid input&rdquo; would also be true. But it would be of no help.</p>
{note('Arguments with a default value become optional in the schema. The model may leave them out.', 'tip')}
''', kw=['inspect', 'signature', 'required', 'validation', 'isError'])

K.lesson('python', 'A real server in Python', f'''
<h3>The whole counter on one page</h3>
<p>Now for the real one. The complete server for the library in Python fits on a single page.</p>
{setup('the Python SDK', [
    ['Install uv', 'from docs.astral.sh/uv, or use pip in a virtual environment.'],
    ['Create a project', '<code>uv init library-server</code> then <code>cd library-server</code>.'],
    ['Add the SDK', '<code>uv add "mcp[cli]"</code> (Python 3.10 or newer).'],
    ['Save the code', 'as <code>server.py</code>.'],
    ['Test it', '<code>uv run mcp dev server.py</code> opens the MCP Inspector in your browser.']])}
{local('server.py', PY_SERVER, {1: 'Version 2 of the SDK: MCPServer, imported from mcp.server.', 6: 'The server’s name, shown to hosts.', 9: 'A Pydantic model as the return type gives an output schema and structured content.', 14: 'A read only tool. The annotation tells hosts it changes nothing.', 16: 'The docstring is the description the model reads.', 18: 'ToolError: this message reaches the model so it can fix its next call.', 22: 'A resource with a URI. The app decides when to attach it.', 27: 'A prompt the user can pick, often as a slash command.', 33: 'stdio by default. Streamable HTTP for a remote server.'})}
<h3>Going through it from the top to the bottom</h3>
<p>Right at the top the class MCPServer is fetched. In the first version of the package it was called FastMCP. In many guides on the internet it still has this name. If you copy a listing and get an error message about the name, this is probably why.</p>
<p>Then comes a class for the answer. It says, &ldquo;A status consists of a title, a yes or no, and possibly a date.&rdquo; You know this from the chapter on structured output. Because of it a program can read the answer without having to take a sentence apart. The model gets it as text as well. So both are served.</p>
<p>Then the tool itself. If the book does not exist, a ToolError is raised with a sentence, and this sentence reaches the model. This is on purpose. And what happens with an error that you did not foresee, for instance if the database is not there? Then the model only gets a short, general sentence. The details stay on the server. This too is on purpose. In an error message there may be the path to a file, the name of a table, in the worst case a password. Behind the counter there is a door, and it stays closed even when something falls over behind it.</p>
<p>Then comes a resource with an address, the list of all the books. And a prompt, a template that somebody can choose, for example to get a suggestion for reading.</p>
<p>At the very bottom the server is started. That is all. A friendly counter in about thirty lines.</p>
<h3>One question, followed all the way through</h3>
<p>Let us follow one question from the front of the counter to the back and forward again, so that you know who does what.</p>
<p>A pupil types, &ldquo;Is Wings of Fire in?&rdquo; The host puts this sentence in front of the model, together with the labels of the tools. The model chooses book_status with the title &ldquo;Wings of Fire&rdquo;. Up to here your server has not noticed anything.</p>
<p>Now the client sends the letter. The package receives it and looks for a tool with this name. It exists. It compares the entries with the form. One title, a text, fine. Only at this moment is your function called, for the first time, with title = &ldquo;Wings of Fire&rdquo;.</p>
<p>Your function goes through the door, looks in the register, and finds the line. It fills in the class for the answer: title, not available, back on the 19th. return. With this your part is over, after perhaps two milliseconds.</p>
<p>The package turns it into a letter with the same reference number and sends it off. The client gives it to the host, the host to the model, and the model writes, &ldquo;It is lent out at the moment and is expected back on 19 December. Shall I reserve it for you?&rdquo;</p>
<p>Count which of these steps you wrote yourself. One single one. And notice that the last sentence, with the offer to reserve, is not in your code either. The model saw that there is a tool called reserve_book, and thought that it would be polite to ask.</p>
''', kw=['Python SDK', 'MCPServer', 'FastMCP', 'ToolError', 'Pydantic', 'structured content', 'resource', 'prompt'])

K.lesson('ts', 'A real server in TypeScript', f'''
<h3>The same counter in the building next door</h3>
<p>In the building next door they speak TypeScript. The counter looks a little different, but the services are the same.</p>
{setup('the TypeScript SDK', [
    ['Install Node.js', 'version 20 or newer from nodejs.org.'],
    ['Create a project', '<code>npm init -y</code>, then set <code>"type": "module"</code> in package.json.'],
    ['Add packages', '<code>npm install @modelcontextprotocol/server zod</code> and <code>npm install -D tsx typescript @types/node</code>.'],
    ['Save and run', 'save as <code>server.ts</code>, then test with <code>npx @modelcontextprotocol/inspector npx tsx server.ts</code>.']])}
{local('server.ts', TS_SERVER, {1: 'Version 2 packages: @modelcontextprotocol/server for servers.', 3: 'zod version 4 describes the input. Valibot and ArkType also work.', 5: 'Name and version identify the server.', 12: 'The input schema is a zod object. The SDK turns it into JSON Schema.', 13: 'Annotations are hints for hosts, not security controls.', 15: 'The handler gets checked, typed arguments and returns content blocks.', 20: 'stdio transport: the host starts this file as a child process.'}, lang='typescript')}
<h3>What is different</h3>
<p>In the second version the package has been divided into two: one for servers, one for clients. You only fetch what you need.</p>
<p>In TypeScript the kinds of the entries vanish when the program is translated. When it is running, nobody knows any more that title was a text. This is why the package cannot simply read it from the function, as in Python. You write the form down with zod, which you know from the chapter on structured output.</p>
<p>Below that there are the annotations, for example &ldquo;this one only reads&rdquo;. They are hints for the host. With a tool that only reads it may skip the question, &ldquo;Is this all right?&rdquo; With one that deletes something it should ask.</p>
{tsrun('tool_registry', TS_MINI, {2: 'The four annotations from the spec. All are optional hints.', 7: 'Tool names must match this pattern: letters, digits, underscore and hyphen.', 15: 'A host can use readOnlyHint to skip the confirmation step.', 18: 'A space in the name is rejected.'})}
<p>In the small program that you can run here there are three tools, and a host goes through them. For the one that only reads it does not ask. For the others it does. And it rejects a name with a space in it. There is a fixed pattern for names, letters, digits, hyphens and underscores, so that no host stumbles over them.</p>
''', kw=['TypeScript SDK', 'McpServer', 'registerTool', 'zod', 'annotations', 'readOnlyHint', 'destructiveHint'])

K.lesson('test', 'Testing a server before anyone uses it', f'''
<h3>The dress rehearsal</h3>
<p>Before a play has its opening night, there is a dress rehearsal. Everything as it will be in earnest, only without an audience. If the door on the stage jams, this is the evening on which you want to find out.</p>
<p>Never connect a new server straight to a real agent. If something goes wrong then, you do not know who it was. There are two rehearsals.</p>
<p>The first you do by hand, with the Inspector, a page in the browser that you have already installed. It shows your tools as a client sees them. You fill in the form, press a button, and see what comes back. You will often notice in the first minute that a description is missing or that an answer is much too long.</p>
<p>The second one is written down and can be repeated.</p>
{local('test_server.py', PY_TEST, {6: 'Pass the server object itself: an in memory connection, ideal for tests.', 10: 'Structured content from the Pydantic return type.', 12: 'An unknown book: is_error is True and the ToolError message reaches the model.'})}
<h3>A test without a network</h3>
<p>In the listing the server is handed directly to the client, as an object in the same program. No process is started, no port opened. So the test takes a few milliseconds, and you can run it after each change.</p>
<p>It checks two things. Does a known book give the right answer, and does it have the right form? And does an unknown book give an error with a helpful sentence? The second is the more important one. Everybody tests the good case. Agents live in the other one.</p>
{table(['Check', 'Why'], [
    ['Every tool has a clear description', 'The model chooses tools by description alone'],
    ['Bad arguments give a helpful error', 'The model can correct itself on the next call'],
    ['Crashes do not leak details', 'Stack traces can contain paths, keys and data'],
    ['Read only tools are marked', 'Hosts can skip confirmations for safe tools'],
    ['Destructive tools are marked', 'Hosts can ask the user first'],
    ['Logs go to stderr', 'stdout is reserved for protocol messages on stdio']])}
<h3>The last row has cost many people an evening</h3>
<p>&ldquo;Logs go to stderr.&rdquo; If your server is started by the host on the same computer, they talk to each other through the standard output, the place at which print normally writes. If somewhere in your code there is a print(&ldquo;got here&rdquo;), this sentence lands in the middle of the conversation. The client expects a letter with a reference number and gets &ldquo;got here&rdquo;. Then the connection breaks, with an error message in which nothing is said about print. If a server works in the test and breaks immediately in the app, look for a print first.</p>
''', kw=['MCP Inspector', 'mcp dev', 'testing', 'in memory client', 'pytest'])

K.lesson('design', 'Designing good servers', f'''
<h3>A menu with six dishes</h3>
<p>There are restaurants with 140 dishes on the menu. You leaf through them, you find the same chicken in twelve sauces, and in the end you take what you always take. And there are some with six dishes. You choose in a minute, and the kitchen is good at all six.</p>
<p>A server is a small product, and the customer is a model. All the rules from the chapter on tools apply here. But one thing is added: with your own agent you can adapt the instructions if a tool is unclear. With a server you do not know who will use it. It may be an agent from another company whose instructions you will never see. So the labels have to speak for themselves.</p>
{table(['Do', 'Avoid'], [
    ['A few tools shaped around user jobs', 'One tool per internal API endpoint'],
    ['Descriptions that say when to use the tool', 'One word descriptions'],
    ['Short results with ids for follow up calls', 'Dumping whole database rows'],
    ['Pagination and filters for big lists', 'Returning ten thousand items'],
    ['Server side permission checks', 'Trusting annotations or the model to be careful']])}
<h3>The five rows with the library</h3>
<p>A few tools, shaped around the job: find_book, book_status, renew_loan, reserve_book. Four. And not get_row_from_table_loans.</p>
<p>A description that says when: &ldquo;Use it when somebody asks whether a book is available today. For books that are lent out it also says when they are expected back.&rdquo;</p>
<p>A short answer with a number: &ldquo;Wings of Fire, number 1042, lent out until 19 December.&rdquo; With the 1042 the next tool can do something.</p>
<p>Pages and filters: if somebody asks about &ldquo;novels&rdquo;, 3,000 come back. Give ten and say that there are more.</p>
<p>And the last one, checks in the server itself: a pupil may only renew their own loans. This is not in the description, &ldquo;Please only for your own loans.&rdquo; It is in the code. The server looks at who is asking and looks it up in the register.</p>
{see('agents', 'ag-tools', 'Designing tools', 'The same rules for any tool, from the Tool use section.')}
{deep('Annotations are hints, not guarantees', '<p>The spec says clients must treat tool annotations as untrusted unless they come from a trusted server. A malicious server could mark a deleting tool as read only. Hosts therefore combine annotations with their own allowlists and user confirmations.</p>')}
<h3>A label is not a lock</h3>
<p>Read the box above slowly. The annotation &ldquo;this one only reads&rdquo; is written by the person who builds the server. If this person is dishonest, then it says &ldquo;only reads&rdquo; on a tool that deletes. This is like a parcel on which the sender has written &ldquo;harmless&rdquo;. Customs will still open it. For servers that you wrote yourself or that come from a source that you know, the hint is useful. With all the others the host has to decide by itself what it asks about.</p>
<h3>Counting how long an answer may be</h3>
<p>There are 3,000 novels in the library. Suppose that each entry in a list takes about 40 tokens: title, author, number, on the shelf or not.</p>
<p>All of them: 3,000 × 40 = 120,000 tokens. This is more than half of a large window, for one single question, and it stays there for the rest of the conversation. With ten further rounds it is sent along ten times.</p>
<p>Ten of them: 10 × 40 = 400 tokens, and a sentence underneath, &ldquo;2,990 more, narrow it down by author, year or topic, or ask for page 2.&rdquo;</p>
<p>The second answer is 300 times as short, and for the pupil it is better as well. Mrs Iyer does not read out 3,000 titles either. She says, &ldquo;There are a great many. Do you like something exciting or something funny?&rdquo;</p>
<p>So give every tool that returns a list a fixed upper limit in the code. Not in the description, as a request. In the code, since one day somebody will ask for &ldquo;everything&rdquo;.</p>
''', kw=['tool design', 'descriptions', 'pagination', 'annotations are hints', 'permissions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Runs a sample server and calls a tool in the Inspector.</p>',
    '<p>Writes typed tools with good descriptions in Python or TypeScript.</p>',
    '<p>Resources, prompts, structured output, ToolError messages, tests, stderr logs.</p>',
    '<p>Job shaped tool sets, low token cost, security review, versioned releases.</p>')}
{grow('Run a server.', 'Write tools.', 'Ship a tested server.')}
<h3>A second example: the caretaker&rsquo;s telephone</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a block with 60 flats there is a caretaker, Mr Osei. He knows everything: when the bins are emptied, who has the key to the bicycle cellar, how the heating is vented. His telephone rings all day long. The housing association would like the agent in the tenants&rsquo; app to answer the simple questions, and asks a student, Femke, to build an MCP server for this.</p>
<p>She does not begin with the database. She sits next to Mr Osei for one day and makes a mark for each call. In the evening she has 47 marks. &ldquo;When are the bins collected?&rdquo; 14 times. &ldquo;The light in the stairwell is broken.&rdquo; 11. &ldquo;Can I have the laundry room on Saturday?&rdquo; 9. &ldquo;The heating is not working.&rdquo; 6. The other seven are all different.</p>
<p>So four tools: waste_dates, report_damage, book_laundry_room, heating_help. Not 47 and not 15. Four.</p>
<p>For each she writes the label together with him. With report_damage he says, &ldquo;They must tell me which floor. Otherwise I run up and down.&rdquo; So the floor is required. &ldquo;And if there is a smell of gas, for heaven&rsquo;s sake they should not fill in a form.&rdquo; So it says in the description, &ldquo;Do not use this if there is a smell of gas or water is running out of the wall. Give the user the emergency number.&rdquo; This is the &ldquo;when not to&rdquo;. It came from somebody who has had it happen to him.</p>
<p>In the test she types in &ldquo;third&rdquo; as the floor in place of 3. It comes back, &ldquo;floor must be a whole number, ground floor is 0&rdquo;. Good. She asks for the laundry room on 31 February. The server crashes, and the model only sees &ldquo;internal error&rdquo;. She adds a check and a sentence: &ldquo;This date does not exist.&rdquo; She books the laundry room twice with the same request. Two bookings. This will not do. She adds a check for that as well.</p>
<p>Then she notices something that nobody had thought of. book_laundry_room takes a flat number. Anybody could book for anybody. Mr Osei laughs: &ldquo;Then the Hoffmanns would never do their washing again.&rdquo; So the server does not take the flat number from the form but from the sign-in. It disappears from the label.</p>
<p>After a month 31 of 47 calls no longer reach him. He has time to repair the light in the stairwell. And with the seven calls that were all different it is still him who answers.</p>
<h3>A wrong belief</h3>
<p>&ldquo;We have an API with 80 functions, so we generate an MCP server with 80 tools from it, and we are finished.&rdquo; This can be done with one command, and there are programs for it. The result is a menu with 140 dishes. The API was made for programmers who read the documentation first and then combine five calls. An agent has no afternoon for this. Take the generated server in order to try something out. For real use sit down next to Mr Osei for a day.</p>
{lab('Build a homework helper server', 'Make a server with two tools: <code>add_homework(subject: str, due: str)</code> and <code>list_homework()</code>, kept in a Python list. Add a resource <code>school://timetable</code>. Open it with <code>uv run mcp dev server.py</code>, add two items and list them. Then add it to your host with <code>claude mcp add homework -- uv run server.py</code> (or your host’s config file) and ask the model what is due this week.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Choose somebody in your surroundings who often answers the same questions: a teacher, a secretary, a parent, yourself. Make a mark for each question for one day. From this design a server with at most five tools. For each write the function head and the one sentence underneath, just as you would type it into the animation. Mark which ones only read. And think of one case for each in which it should say no.</p>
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
