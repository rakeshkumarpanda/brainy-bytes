# Tool use 1.1: designing tools. Checked against the Claude API "Define tools" page (name must match
# ^[a-zA-Z0-9_-]{1,128}$, description, input_schema as JSON Schema, optional input_examples, strict, defer_loading,
# best practices: very detailed descriptions of 3 to 4 sentences or more, consolidate related operations, namespace
# names such as github_list_prs, return only high signal information with stable identifiers), Anthropic "Writing
# effective tools for agents" (September 2025) and "Building effective agents" (December 2024, the agent computer
# interface and poka-yoke tools).
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-tools')
K = Kit()

K.code('schema', r'''
# Turn a typed Python function into a tool definition automatically, the way SDK helpers do
import inspect, json

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}

def train_status(train_number: str, date: str = "today") -> str:
    """Live running status and delay of an Indian Railways train.
    Use it when the user asks if a train is late or where it is now.
    train_number is the 5 digit number, such as 12127. date is YYYY-MM-DD or today."""
    return f"{train_number} is running 12 minutes late on {date}"

def to_tool(fn):
    sig = inspect.signature(fn)
    props, required = {}, []
    for name, p in sig.parameters.items():
        props[name] = {"type": TYPES[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    return {"name": fn.__name__, "description": inspect.getdoc(fn),
            "input_schema": {"type": "object", "properties": props, "required": required}}

print(json.dumps(to_tool(train_status), indent=2))
''')

K.code('shape', r'''
# Shape tool output for a model: short, stable ids, only the fields that matter, and a hint to page
orders = [{"id": f"ORD-{1000 + i}", "item": f"item {i}", "status": "shipped" if i % 3 else "delayed",
           "internal_row": 88123 + i, "warehouse_blob": "x" * 40} for i in range(1, 26)]

def list_orders(status=None, page=1, per_page=5):
    rows = [o for o in orders if status is None or o["status"] == status]
    start = (page - 1) * per_page
    slim = [{"id": o["id"], "item": o["item"], "status": o["status"]} for o in rows[start:start + per_page]]
    more = start + per_page < len(rows)
    return {"orders": slim, "total": len(rows), "next_page": page + 1 if more else None}

print(list_orders(status="delayed"))
print(list_orders(page=5))
''')

K.code('poka', r'''
# Poka-yoke: make mistakes hard. Absolute paths, enums and checked ranges instead of free text
from pathlib import PurePosixPath

ALLOWED_ROOT = PurePosixPath("/workspace")

def read_file(path: str) -> str:
    p = PurePosixPath(path)
    if not p.is_absolute():
        return "error: use an absolute path such as /workspace/notes.txt"
    if ".." in p.parts or ALLOWED_ROOT not in (p, *p.parents):
        return "error: only files under /workspace may be read"
    return f"(contents of {p})"

for path in ("notes.txt", "/workspace/notes.txt", "/workspace/../etc/passwd", "/etc/passwd"):
    print(f"{path:28} -> {read_file(path)}")
''')

TOOLDEF = '''tools = [{
    "name": "railway_train_status",
    "description": (
        "Live running status of an Indian Railways train: current station, delay in minutes and "
        "expected arrival. Use it when the user asks whether a train is late or where it is now. "
        "Do not use it to search for trains or fares, use railway_search_trains for that. "
        "Returns only today's or a past date's status, never a forecast."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "train_number": {"type": "string", "description": "5 digit train number, for example 12127"},
            "date": {"type": "string", "format": "date", "description": "YYYY-MM-DD. Leave out for today."},
        },
        "required": ["train_number"],
        "additionalProperties": False,
    },
    "input_examples": [{"train_number": "12127"}, {"train_number": "12951", "date": "2026-12-05"}],
    "strict": True,
}]'''

TS_TOOL = r'''
// A tool registry in TypeScript: each tool carries its schema, and inputs are checked before running.
type Schema = { [field: string]: { type: "string" | "number"; required?: boolean; pattern?: RegExp } };
type Tool = { name: string; description: string; schema: Schema; run: (a: Record<string, unknown>) => string };

const NAME_RULE = /^[a-zA-Z0-9_-]{1,128}$/;

const trainStatus: Tool = {
  name: "railway_train_status",
  description: "Live running status and delay of a train. Use for 'is my train late'. Not for fares.",
  schema: { train_number: { type: "string", required: true, pattern: /^\d{5}$/ } },
  run: (a) => `${a.train_number} is 12 minutes late`,
};

function call(tool: Tool, input: Record<string, unknown>): string {
  if (!NAME_RULE.test(tool.name)) return "error: bad tool name";
  for (const [field, rule] of Object.entries(tool.schema)) {
    const v = input[field];
    if (v === undefined) { if (rule.required) return `error: ${field} is required`; continue; }
    if (typeof v !== rule.type) return `error: ${field} must be a ${rule.type}`;
    if (rule.pattern && !rule.pattern.test(String(v))) return `error: ${field} has the wrong format`;
  }
  return tool.run(input);
}

console.log(call(trainStatus, { train_number: "12127" }));
console.log(call(trainStatus, { train_number: 12127 }));
console.log(call(trainStatus, { train_number: "121" }));
console.log(call(trainStatus, {}));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'A tool is a function with a label', f'''
{talk('A tool is a normal function in your program, such as one that checks a train’s status, plus a label the model can read. The label has three parts: a name, a description in plain words, and an input schema, which lists each input, its type and whether it is required, written in a format called JSON Schema. The model never sees your code. It only sees the label. So the label is everything. If a new colleague had only the label, could they use the tool correctly? If not, neither can the model. Anthropic’s documentation calls detailed descriptions by far the most important factor in tool performance, and suggests at least three or four sentences for each tool.')}
{wwh('A tool is a function your harness runs, described to the model by a name, a description and an input schema.',
     'The model chooses tools and fills in their inputs only from these labels. Good labels mean the right tool with the right inputs.',
     'Write the description for a new colleague: what it does, when to use it and when not, what each input means, what it returns and its limits.')}
{run('schema')}
{table(['Part', 'Rule', 'Example'], [
    ['name', 'Letters, digits, _ and -, 1 to 128 characters. Namespace by service.', 'railway_train_status'],
    ['description', 'What, when to use, when not, inputs, output, limits. 3 to 4 sentences or more.', 'Live running status ... Not for fares.'],
    ['input_schema', 'JSON Schema object with properties and required', 'train_number: string, required'],
    ['input_examples (optional)', 'Valid sample inputs for tricky formats', '{"train_number": "12127"}'],
    ['strict (optional)', 'The API guarantees inputs match the schema', 'true']])}
''', kw=['tool', 'tool definition', 'name', 'description', 'input_schema', 'JSON Schema', 'input_examples'])

K.lesson('pick', 'How a model picks a tool', f'''
{talk('When a request comes in, the model reads every tool label and decides which tool, if any, fits. Overlapping or vague labels confuse it, just as two shop counters both labelled “enquiries” would confuse you. The animation uses a very simple stand in for the model, counting shared words, to show the effect. Real models understand meaning, not just words, but the lesson holds: say when to use each tool and when not to, give tools distinct names, and do not offer five tools that do nearly the same thing.')}
{viz('agpick')}
{sdk('tool_definition.py', TOOLDEF, {2: 'Namespaced name: service first, then the action.', 4: 'What it does.', 5: 'When to use it.', 6: 'When not to use it, and which tool to use instead.', 7: 'A limit the model should know.', 12: 'format date tells the model the exact shape.', 15: 'Reject any field not listed.', 17: 'Examples for tricky formats.', 18: 'strict: the API guarantees inputs match the schema.'})}
''', kw=['tool selection', 'ambiguity', 'when to use', 'namespacing', 'strict'])

K.lesson('fewer', 'Fewer, better tools', f'''
{talk('A common mistake is to wrap every API endpoint as its own tool. An agent with forty tiny tools has to read forty labels every turn and often picks the wrong one. Anthropic’s advice is to consolidate related operations into fewer tools, for example one tool with an action input of create, review or merge instead of three tools, and to build tools around the tasks people actually do. A tool that finds a free meeting slot for three people is better than three tools that list each person’s calendar, because the agent would have to read three long lists and do the work itself. When you really do have hundreds of tools, providers offer tool search, where tool labels are loaded only when needed.')}
{versus('Many thin tools against fewer task tools', ['', 'Thin tools', 'Task tools'], [
    ['Example', 'list_users, list_events, get_event, create_event', 'schedule_meeting(people, length, window)'],
    ['Labels read every turn', 'Many', 'Few'],
    ['Steps for the agent', 'Many calls, much reading', 'One call'],
    ['Context used', 'Large raw lists', 'Only the answer'],
    ['Chance of a wrong pick', 'Higher', 'Lower']],
    'Design tools around the jobs people ask for, not around your database tables.')}
''', kw=['consolidate tools', 'task oriented tools', 'tool search', 'defer_loading', 'tool count'])

K.lesson('output', 'Tool results the model can use', f'''
{talk('Whatever a tool returns goes straight into the model’s context, and every token there costs money and attention. So shape results for a reader with limited room. Return only the fields the model needs for its next step. Use stable, meaningful ids, such as an order number, rather than internal row numbers. If a result can be long, page it and say how to get the next page. And when something goes wrong, return a helpful error that says what to do differently, such as “use an absolute path”, rather than a bare error code.')}
{run('shape')}
{table(['Do', 'Do not'], [
    ['Return the 3 fields the next step needs', 'Dump the whole database row'],
    ['Stable ids like ORD-1004', 'Internal ids like row 88127'],
    ['Pages with total and next_page', 'Ten thousand lines at once'],
    ['Errors that say how to fix the call', 'Error 500 with a stack trace'],
    ['Plain units and names', 'Codes the model cannot decode']])}
''', kw=['tool output', 'token efficiency', 'pagination', 'stable ids', 'helpful errors'])

K.lesson('poka', 'Mistake proof tools', f'''
{talk('Japanese factories use poka yoke, mistake proofing: a plug that only fits one way round. “Building effective agents” suggests the same for tools. Make wrong calls hard. If relative paths cause bugs, require absolute ones. If a field has five possible values, make it an enum instead of free text. Check ranges and formats inside the tool, and return a clear message when a check fails. Never trust inputs just because a model wrote them. A model can be confused, and with prompt injection it can be steered by text it read, so every tool must check its own inputs like any public API.')}
{run('poka')}
{scene('a plug that only fits one way', '<p>A USB C plug works either way up, and a three pin plug only goes in one way. Nobody has to read a manual. Good tools are shaped so the wrong call is hard to make, and the right one is the easy one.</p>')}
{note('Treat every tool input as untrusted. Check types, ranges, paths and permissions inside the tool, even when the schema already describes them.', 'warn')}
''', kw=['poka-yoke', 'mistake proofing', 'enum', 'validation', 'untrusted input', 'agent computer interface'])

K.lesson('ts', 'A tool registry in TypeScript', f'''
{talk('Here is a small tool registry in TypeScript. Each tool carries its schema and a run function, and a call helper checks the tool name rule and every input before running. Run it and watch three bad calls get clear errors while the good call goes through.')}
{tsrun('registry', TS_TOOL, {2: 'A tiny schema type: field types, required flags and patterns.', 5: 'The same name rule the Claude API uses.', 9: 'A description that says when to use it and when not.', 10: 'A five digit pattern for the train number.', 16: 'Check every input before running the tool.', 19: 'Wrong type, such as a number instead of a string.', 25: 'Four calls: one good, three with helpful errors.'})}
''', kw=['TypeScript', 'tool registry', 'validation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows a tool is a function with a label. A student writes clear names, descriptions and schemas. A professional designs fewer task shaped tools, shapes results for the context window and makes tools mistake proof. An expert tests tools with real agent runs, reads transcripts to see where the model misuses them, and rewrites labels based on evidence.')}
{ladder(
    '<p>A tool is a function plus a name, description and input list.</p>',
    '<p>Detailed descriptions with when and when not, JSON Schema, examples, strict mode.</p>',
    '<p>Consolidated task tools, short paged results with stable ids, poka-yoke checks.</p>',
    '<p>Evaluate tools with agent transcripts and improve labels from measured failures.</p>')}
{grow('Write a tool label.', 'Design a clean tool set.', 'Improve tools from evaluation data.')}
{lab('Rewrite three bad tools', 'Take three labels: get_data with description “gets data”, update with “updates stuff”, and search with “search”. Rewrite each for a college library system with a namespaced name, a four sentence description saying when and when not to use it, a schema with types and an example input.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Tool</b>: name (^[a-zA-Z0-9_-]{{1,128}}$), description, input_schema. The model sees only the label.',
    '<b>Descriptions</b>: what, when, when not, inputs, output, limits. Namespace names by service.',
    '<b>Fewer tools</b>: consolidate around tasks people ask for. Tool search for very large sets.',
    '<b>Results</b>: only needed fields, stable ids, pages, errors that explain the fix.',
    '<b>Poka-yoke</b>: enums, absolute paths, checks inside the tool. Inputs are untrusted.'],
    'Tool use 1.2: the tool loop in depth, with parallel calls, tool_choice and retries.')}
{files('Two tasks: build a tool definition from a field list, and check a call against it.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does the model see of a tool?', ['Its source code', 'Its name, description and input schema', 'Its database', 'Nothing'], 1, 'Only the label.', 'The code stays in your harness.')
K.quiz('e', 'Which is a valid tool name for the Claude API?', ['train status!', 'railway_train_status', 'a name with spaces', ''], 1, 'Letters, digits, _ and -.', 'Pattern ^[a-zA-Z0-9_-]{1,128}$.')
K.quiz('e', 'What is the most important factor in tool performance, per the docs?', ['Tool colour', 'Detailed descriptions', 'Short names', 'Many tools'], 1, 'The label text.', 'At least 3 to 4 sentences per tool.')
K.quiz('e', 'input_schema is written in', ['YAML', 'JSON Schema', 'SQL', 'HTML'], 1, 'A JSON standard.', 'An object with properties and required.')
K.quiz('m', 'Why consolidate create_pr, review_pr, merge_pr into one tool?', ['To save code', 'Fewer, clearer tools reduce wrong picks', 'APIs require it', 'It is faster to type'], 1, 'Less ambiguity.', 'One tool with an action input.')
K.quiz('m', 'A tool returns 10,000 rows. Better design?', ['Return all', 'Page the results with total and next_page', 'Return nothing', 'Return random rows'], 1, 'Context is limited.', 'Short pages keep context small.')
K.quiz('m', 'Why namespace tool names like github_list_prs?', ['Style', 'Clear choice when tools from many services are loaded', 'Required by JSON', 'Shorter'], 1, 'Many services.', 'Especially with tool search.')
K.quiz('m', 'What does strict true on a tool give you?', ['Faster replies', 'Inputs guaranteed to match the schema', 'No tool calls', 'Free tokens'], 1, 'Schema validation.', 'Strict tool use.')
K.quiz('h', 'Which is poka-yoke for a file tool?', ['Accept any string', 'Require absolute paths under an allowed folder and reject ..', 'Let the model decide', 'Log only'], 1, 'Mistake proof.', 'Make wrong calls hard and clearly reported.')
K.quiz('h', 'Why check inputs inside the tool if the schema already says the types?', ['No need', 'Models can be wrong or steered by injected text, so tools must defend themselves', 'For speed', 'For logs'], 1, 'Untrusted input.', 'Treat inputs like a public API.')
K.quiz('x', 'Interview: an agent keeps calling search_trains when users ask about delays. Fix?', ['Bigger model', 'Rewrite both descriptions with when and when not to use each, rename to distinct namespaced names, add examples', 'Remove both tools', 'Raise temperature'], 1, 'Labels decide.', 'Disambiguate the labels.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'An agent has 12 tools, each label about 150 tokens. Tokens for labels per call?', '1800', 'Multiply.', ['12 labels.', '150 tokens each.', eq('1,800 tokens')], check=1800)
K.calc('e', 'Results come 5 per page. How many pages for 23 orders?', '5', 'Round up.', ['23 / 5 = 4.6.', 'A part page still counts.', eq('5 pages')], check=5)
K.calc('m', 'Merging 12 tools into 4 task tools of 250 tokens each saves how many tokens per call?', '800', 'Before minus after.', ['Before: 1,800.', 'After: 4 &times; 250 = 1,000.', eq('800 tokens saved')], check=800)
K.calc('m', 'That saving over 30 calls per run and 1,000 runs a day is how many million tokens a day?', '24', 'Multiply then divide.', ['800 &times; 30 = 24,000 per run.', '&times; 1,000 runs = 24,000,000.', eq('24 million tokens')], check=24)
K.calc('h', 'A raw result of 40 rows &times; 60 tokens is cut to 5 rows &times; 12 tokens. Percent saved?', '97.5', 'Compare sizes.', ['Raw: 2,400 tokens.', 'Slim: 60 tokens.', eq('(2,400 &minus; 60) / 2,400 = 97.5%')], check=97.5)
K.calc('h', 'With 3 overlapping tools a model picks right 70% of the time, with clear labels 95%. On 200 calls, how many fewer wrong picks?', '50', 'Wrong picks before and after.', ['Before: 30% of 200 = 60.', 'After: 5% of 200 = 10.', eq('60 &minus; 10 = 50')], check=50)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('build', 'e', 'Build a tool definition',
         '<p>Write <code>make_tool(name, description, fields)</code>. fields is a list of [field, type, required]. Return a dict with "name", "description" and "input_schema", where input_schema is {"type": "object", "properties": {field: {"type": type}}, "required": [required fields in order], "additionalProperties": False}.</p>',
         '''
def make_tool(name, description, fields):
    # your code here
    pass
''', [('make_tool("t", "d", [["a", "string", True], ["b", "integer", False]])', {'name': 't', 'description': 'd', 'input_schema': {'type': 'object', 'properties': {'a': {'type': 'string'}, 'b': {'type': 'integer'}}, 'required': ['a'], 'additionalProperties': False}}),
      ('make_tool("x", "y", [])', {'name': 'x', 'description': 'y', 'input_schema': {'type': 'object', 'properties': {}, 'required': [], 'additionalProperties': False}})],
         '''
def make_tool(name, description, fields):
    props = {f: {"type": t} for f, t, req in fields}
    required = [f for f, t, req in fields if req]
    return {"name": name, "description": description,
            "input_schema": {"type": "object", "properties": props, "required": required,
                             "additionalProperties": False}}
''', 'Build properties with a dict comprehension and required with a list comprehension.', '<p>SDK helpers do exactly this from function signatures, Pydantic models or Zod schemas.</p>')
K.assign('check', 'm', 'Check a call against the schema',
         '<p>Write <code>validate(schema, args)</code> for an input_schema like the one above. Return a list of problems in this order: for each required field missing, "missing FIELD". For each given field not in properties, "unknown FIELD". For each known field with the wrong type, "FIELD must be TYPE". Types: string is str, integer is int (not bool), boolean is bool. Return [] if all is well.</p>',
         '''
def validate(schema, args):
    # your code here
    pass
''', [('validate({"properties": {"a": {"type": "string"}}, "required": ["a"]}, {})', ['missing a']),
      ('validate({"properties": {"a": {"type": "integer"}}, "required": []}, {"a": "5", "z": 1})', ['unknown z', 'a must be integer']),
      ('validate({"properties": {"a": {"type": "integer"}}, "required": ["a"]}, {"a": True})', ['a must be integer']),
      ('validate({"properties": {"a": {"type": "boolean"}}, "required": ["a"]}, {"a": False})', [])],
         '''
def validate(schema, args):
    kinds = {"string": str, "integer": int, "boolean": bool}
    props = schema["properties"]
    out = ["missing " + f for f in schema["required"] if f not in args]
    out += ["unknown " + f for f in args if f not in props]
    for f, v in args.items():
        if f in props:
            t = props[f]["type"]
            ok = isinstance(v, kinds[t]) and not (t == "integer" and isinstance(v, bool))
            if not ok:
                out.append(f + " must be " + t)
    return out
''', 'In Python True is an int, so check bool separately for integer fields.', '<p>Your harness should run a check like this before every tool, even with strict mode on.</p>')

K.must('Tool label', 'name (^[a-zA-Z0-9_-]{1,128}$), description, input_schema (JSON Schema). Optional input_examples, strict. The model sees only the label.')
K.must('Descriptions', 'Most important factor. What, when, when not, inputs, output, limits. 3 to 4 sentences or more. Namespace by service.')
K.must('Fewer tools', 'Consolidate around real tasks (action parameter). Tool search and defer_loading for very large sets.')
K.must('Results', 'High signal fields only, stable ids, pagination with total and next_page, errors that explain the fix.')
K.must('Poka-yoke', 'Enums, absolute paths, range and format checks inside the tool. Every input is untrusted.')

T = K.topic(
    slug='ag-tools', topic='ag-tools', step=(1, 'Tools and the tool loop', 'ag-t1', 'Designing tools models use well, and running the tool loop safely.', 'Tool use'),
    title='Designing tools that models use well', short='Designing tools', badge='1.1', minutes=50,
    lead='What a tool is to a model, how a model picks a tool, why fewer task shaped tools win, how to shape results for the context window, and mistake proof tools, in Python and TypeScript.',
    desc='tool design, tool definition, name, description, input_schema, JSON Schema, input_examples, strict tool use, tool selection, namespacing, consolidate tools, tool search, tool output, pagination, stable ids, helpful errors, poka-yoke, validation, TypeScript',
    summary='Tool labels, how models pick tools, fewer task tools, shaped results and mistake proof inputs.',
    keywords=['tool design', 'input_schema', 'tool description', 'poka-yoke'],
    recap='<p>The model only sees the label, so write it for a new colleague. Fewer task shaped tools, short results with stable ids, and checks inside every tool.</p>',
    added='2026-12-07')
