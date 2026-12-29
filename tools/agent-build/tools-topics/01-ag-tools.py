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
<h3>A new colleague and a wall of keys</h3>
<p>It is Mr Tanaka&rsquo;s first day in a large hotel. The caretaker shows him a wall with 60 keys and goes on holiday. On the first key it says &ldquo;B7&rdquo;. On the second &ldquo;alt&rdquo;. On the third somebody has stuck a small label: &ldquo;Boiler room. Use this when the hot water fails. Not for the heating, that is the red key next to it. Turn it to the left, it jams.&rdquo;</p>
<p>In the evening a guest calls. There is no hot water. Which key does Mr Tanaka take? He has never seen the boiler room. He does not know the building. But he goes straight to the third key, he does not take the red one, and he turns it to the left. With the key &ldquo;B7&rdquo; he would have wandered round the cellar for half an hour.</p>
<p>He was the same person with the same abilities in both cases. The only difference was the label.</p>
<h3>The model never sees your program</h3>
<p>A tool for an agent is an ordinary function in your program. It could be called check_train, and inside there may be 200 lines of excellent code. The model does not see any of it. What it sees is a label with three parts.</p>
<p>The name, for example train_status. The description in ordinary words: what does it do, when do you need it, when not? And the list of what has to be put in, with the kind of each entry. This list is written in a fixed format called JSON Schema, so that both people and programs can read it. A schema is like the form at the post office. It does not say what you should send, but it does say that there has to be a postcode, and that it consists of six digits.</p>
<p>The model reads all the labels, chooses one, and fills in the form. Your program does the rest.</p>
{wwh('A tool is a function your harness runs, described to the model by a name, a description and an input schema.',
     'The model chooses tools and fills in their inputs only from these labels. Good labels mean the right tool with the right inputs.',
     'Write the description for a new colleague: what it does, when to use it and when not, what each input means, what it returns and its limits.')}
<h3>Why the label is so important</h3>
<p>In the documentation of Anthropic there is a sentence that surprises many people. Detailed descriptions are said to be by far the most important factor in how well a tool works. Not the model, not the code behind it, but the description. They recommend at least three to four sentences for each tool.</p>
<p>Three to four sentences feel like a lot if you have written the function yourself. &ldquo;It&rsquo;s obvious what check_train does.&rdquo; To you it is. You know that it needs the number and not the name of the train. You know that it only knows today and tomorrow. You know that there is a second function for prices. The new colleague does not know any of this, and with an agent every day is the first day.</p>
{run('schema')}
<h3>Reading the label that the program printed</h3>
<p>The program builds such a label and prints it. Go through it from the top.</p>
<p>&ldquo;Live running status and delay of an Indian Railways train.&rdquo; This is what it does. &ldquo;Use it when the user asks if a train is late or where it is now.&rdquo; This is when. &ldquo;train_number is the 5 digit number, such as 12127.&rdquo; An example, so that nobody types in &ldquo;Deccan Queen&rdquo;. &ldquo;date is YYYY-MM-DD or today.&rdquo; A form in which there can be no misunderstanding. 03/04 is the third of April in one country and the fourth of March in another.</p>
<p>Below it are the two entries, both of them text. And right at the bottom, under required, only train_number is listed. So the date may be left out. If it is missing, the program takes today. Think about it for a moment: would you have written this into the description as well? Somebody who fills in the form wants to know what happens if they leave a box empty.</p>
{table(['Part', 'Rule', 'Example'], [
    ['name', 'Letters, digits, _ and -, 1 to 128 characters. Namespace by service.', 'railway_train_status'],
    ['description', 'What, when to use, when not, inputs, output, limits. 3 to 4 sentences or more.', 'Live running status ... Not for fares.'],
    ['input_schema', 'JSON Schema object with properties and required', 'train_number: string, required'],
    ['input_examples (optional)', 'Valid sample inputs for tricky formats', '{"train_number": "12127"}'],
    ['strict (optional)', 'The API guarantees inputs match the schema', 'true']])}
<h3>Going through the table with a second tool</h3>
<p>Let us use the table to build a label for something quite different, a tool that waters the plants in a greenhouse.</p>
<p>Name: greenhouse_water_bed. Not water, since there may soon be a second tool for the lawn. Description: &ldquo;Waters one bed in the greenhouse for a given number of minutes. Use it when the soil moisture of the bed is below 30 per cent. Do not use it when it is raining through the open roof, check roof_status first. One minute is about 4 litres. The maximum is 15 minutes per call.&rdquo; Input: bed, a number from 1 to 12, required. minutes, a whole number from 1 to 15, required.</p>
<p>This is five sentences. A model that has never heard of a greenhouse can use it correctly. And if you read it through once more, you will notice that a person could as well. This is the test. Give the label to somebody who does not know your program, without explaining anything, and ask them to fill in the form. Wherever they ask you a question, a sentence is missing.</p>
''', kw=['tool', 'tool definition', 'name', 'description', 'input_schema', 'JSON Schema', 'input_examples'])

K.lesson('pick', 'How a model picks a tool', f'''
<h3>Three counters in one office</h3>
<p>You come into an office with a letter in your hand. There are three counters. Over the first it says &ldquo;Information&rdquo;. Over the second &ldquo;Enquiries&rdquo;. Over the third &ldquo;Citizen services&rdquo;. You stand in the middle and look from one to the other. It does not matter where you go. You will probably be wrong.</p>
<p>In the office next door it says: &ldquo;Passports and identity cards&rdquo;, &ldquo;Register a car&rdquo;, &ldquo;Everything else&rdquo;. You go straight to the right one.</p>
<p>A model stands in front of its tools in the same way. With each request it reads all the labels and asks itself which one fits. If two of them sound alike, it is a toss of a coin. It does not say that it was unsure either. It simply takes one.</p>
{viz('agpick')}
<h3>Try to confuse it</h3>
<p>The animation uses a very simple stand-in for the model. It counts how many words the request and the description have in common. A real model understands the meaning, so it knows that &ldquo;late&rdquo; and &ldquo;delayed&rdquo; belong together. But the effect that you see here exists there as well.</p>
<p>Leave everything as it is first and play it. The question is, &ldquo;Is my train from Pune on time today?&rdquo; The first tool shares three words with it: train, time, today. The second shares one, namely train. The third, get_data with the description &ldquo;Gets data&rdquo;, shares none. It is clear who wins.</p>
<p>Now click on the suggestion in which the description of the first tool is shortened to &ldquo;Train info&rdquo;. Suddenly the lead is gone. The tool can do exactly the same as before. Nobody changed a line of its code. But from the outside it now looks no better than its neighbour.</p>
<p>Then take the third suggestion, in which somebody is looking for trains with prices. Now the second one wins, and rightly. Finally write a request of your own into the field, in the way in which a tired person would really type it: &ldquo;is 12127 late&rdquo;. Look at what happens. People do not use the words that you have put into your description. So put in several ways in which one can say it.</p>
{sdk('tool_definition.py', TOOLDEF, {2: 'Namespaced name: service first, then the action.', 4: 'What it does.', 5: 'When to use it.', 6: 'When not to use it, and which tool to use instead.', 7: 'A limit the model should know.', 12: 'format date tells the model the exact shape.', 15: 'Reject any field not listed.', 17: 'Examples for tricky formats.', 18: 'strict: the API guarantees inputs match the schema.'})}
<h3>Going through the listing line by line</h3>
<p>This is how it looks in real code. Look at the name first, railway_train_status. The service first, then what it does. If a second service is added next month, for flights, then flight_status will be there, and nobody mixes them up.</p>
<p>Then come the sentences: what it does, when to use it, and then the line that is nearly always missing, when not to use it and which tool to take instead. This line is like the sentence on the hotel key: &ldquo;Not for the heating, that is the red one next to it.&rdquo; With two tools that are similar it does more than all the others.</p>
<p>Further down there are a few finer points. A format for the date. A rule that nothing may be filled in that is not listed. Examples of completed forms for entries that are difficult. And strict, with which the provider guarantees that what comes back fits the schema. This guarantee is about the form and not about the content. A train number with five digits can still be the wrong train.</p>
''', kw=['tool selection', 'ambiguity', 'when to use', 'namespacing', 'strict'])

K.lesson('fewer', 'Fewer, better tools', f'''
<h3>The drawer with forty knives</h3>
<p>A good cook has three knives and uses all of them. In a shop for kitchen equipment you can buy a set with forty: one for tomatoes, one for grapefruit, one for cheese with holes. If you have it at home, you stand in front of the drawer each time and search. In the end you take the big one.</p>
<p>A frequent mistake when people build an agent goes like this. The company has an interface with 40 functions. Somebody writes a small program that turns each of them into a tool. It takes a morning. Then the agent has 40 tools: list_users, get_user, list_events, get_event, list_rooms, and so on. And it becomes astonishingly bad.</p>
<h3>What goes wrong with it</h3>
<p>Firstly, it has to read all 40 labels in every round. You remember the bill in the chapter on the loop. With 200 tokens per label this is 8,000 tokens each time before anybody has said a word.</p>
<p>Secondly, they sound alike, so it takes the wrong one more often.</p>
<p>Thirdly, and this is the worst part, it has to do all the work by itself. Imagine the request, &ldquo;Find an hour next week in which Asha, Ben and Chen all have time.&rdquo; With the small tools: list the users to get the numbers. Fetch the calendar of Asha, 60 entries. The one of Ben, 45. The one of Chen, 80. Then compare 185 entries in its head and find the gap. In its head, that is, by continuing a text. This is exactly what a language model is bad at.</p>
<p>With one single tool, find_meeting_slot(people, length, week), your program does it. It compares the lists in a thousandth of a second, without any mistake, and sends back three suggestions.</p>
{versus('Many thin tools against fewer task tools', ['', 'Thin tools', 'Task tools'], [
    ['Example', 'list_users, list_events, get_event, create_event', 'schedule_meeting(people, length, window)'],
    ['Labels read every turn', 'Many', 'Few'],
    ['Steps for the agent', 'Many calls, much reading', 'One call'],
    ['Context used', 'Large raw lists', 'Only the answer'],
    ['Chance of a wrong pick', 'Higher', 'Lower']],
    'Design tools around the jobs people ask for, not around your database tables.')}
<h3>Build for errands and not for database tables</h3>
<p>The rule at the end of the table is worth learning by heart. Design tools around what people ask for. Nobody asks, &ldquo;Please list all events.&rdquo; People ask, &ldquo;When do we all have time?&rdquo;</p>
<p>A good way to get there: collect 20 real requests and write next to each one what a helpful person in your office would do. Then look for what is repeated. From this come five or six tools, seldom more. Anthropic suggests the same in its guides: put related things together into one tool, for example one for code reviews with an entry that says whether something should be created, checked or merged, in place of three separate ones.</p>
<h3>How far should you go</h3>
<p>You can overdo it in the other direction too. A single tool called do_everything, with an entry &ldquo;what&rdquo; into which any text may be written, is not a tool any more. It only moves the problem to another place. Its description would have to be ten pages long.</p>
<p>A good middle is reached when you can say in one sentence what a tool is for, without using &ldquo;and also&rdquo;. And if you really do need hundreds, for example in a large company with many systems, the providers offer a search for tools. The model then first sees a search field and only loads the labels that it needs. This is like the library, where nobody carries all the books to the table either.</p>
''', kw=['consolidate tools', 'task oriented tools', 'tool search', 'defer_loading', 'tool count'])

K.lesson('output', 'Tool results the model can use', f'''
<h3>The clerk who brings the entire archive</h3>
<p>You go to the counter and ask, &ldquo;Has my parcel already been sent?&rdquo; The clerk goes into the back room, comes back with a trolley, and puts 14 folders in front of you. &ldquo;It&rsquo;s in there somewhere.&rdquo; He did not lie. Everything is in there. But you wanted one word.</p>
<p>Whatever a tool returns, the model has to read. All of it. And it stays in the minutes until the end, and is sent again in each round. A tool that returns 10,000 tokens where 200 would have been enough does not cost you this once. It costs you this in each round that is still to come.</p>
<p>But the money is not even the worst part. A model that has to find one line in 5,000 finds the wrong one more often. It is the same with people.</p>
{run('shape')}
<h3>Five orders and not eight hundred</h3>
<p>The program has a list of orders and answers in a short form. Look at the first line. For each order there are three details: the number, the item, the status. The real database would have 40 columns, with the time of the last change, the internal number of the warehouse and the colour of the box. None of this helps with the next step.</p>
<p>At the end it says &rsquo;total&rsquo;: 8, &rsquo;next_page&rsquo;: 2. This is a small courtesy with a great effect. The model now knows that there are eight, that it has seen five, and how it can get at the others. Without this detail it would say to the user in all innocence, &ldquo;You have five delayed orders.&rdquo; This is a false statement, and nobody would notice it.</p>
<p>In the second line it says &rsquo;next_page&rsquo;: None. So it was the last page. This has to be said as well. Otherwise it keeps on asking.</p>
{table(['Do', 'Do not'], [
    ['Return the 3 fields the next step needs', 'Dump the whole database row'],
    ['Stable ids like ORD-1004', 'Internal ids like row 88127'],
    ['Pages with total and next_page', 'Ten thousand lines at once'],
    ['Errors that say how to fix the call', 'Error 500 with a stack trace'],
    ['Plain units and names', 'Codes the model cannot decode']])}
<h3>Four small habits</h3>
<p>Give back numbers that make sense to people. ORD-1004 can be passed on, looked up and said on the telephone. Row 88127 is an internal matter and may be a different one tomorrow.</p>
<p>Write units with the numbers. &ldquo;weight: 500&rdquo; leaves the reader guessing. &ldquo;weight_grams: 500&rdquo; does not.</p>
<p>Shorten long texts and say that you have done so. &ldquo;The first 2,000 of 9,400 characters. Call again with offset 2000 for more.&rdquo; A text that simply stops looks complete.</p>
<p>And write errors so that one can do something with them. &ldquo;Error 500&rdquo; is a closed door. &ldquo;No train with the number 1212. Train numbers have five digits. Did you mean 12127?&rdquo; is a signpost. The model reads this sentence and does better in the next round, without anybody having to step in. In practice hardly anything improves an agent as quickly as an afternoon on which you rewrite its error messages.</p>
''', kw=['tool output', 'token efficiency', 'pagination', 'stable ids', 'helpful errors'])

K.lesson('poka', 'Mistake proof tools', f'''
<h3>The plug that fits only one way</h3>
<p>In the 1960s the engineer Shigeo Shingo visited a factory in Japan in which small switches were put together. Each switch needed two springs. Every now and then a worker forgot one, and the customer complained. The managers admonished the workers. They were to pay more attention. It helped for a week.</p>
<p>Shingo did something else. He put a small dish on the table. Before each switch the worker first took two springs out of the big box and laid them on the dish. Then he built them in. If one was still on the dish at the end, he saw it straight away. The mistake was practically gone, and nobody had to pay more attention than before.</p>
<p>This is called poka yoke, protection against mistakes. The idea behind it is kind: people make mistakes, and it is no use being angry about it. Change the thing so that the mistake cannot be made.</p>
{scene('a plug that only fits one way', '<p>A USB C plug works either way up, and a three pin plug only goes in one way. Nobody has to read a manual. Good tools are shaped so the wrong call is hard to make, and the right one is the easy one.</p>')}
<h3>The same for tools</h3>
<p>In the guide &ldquo;Building effective agents&rdquo; the authors tell a story from their own work. They had built an agent that repairs programs, and it kept on getting confused about files as soon as it had moved to another folder. It wrote notes.txt, and this now meant a different file. They could have written into the instructions, &ldquo;Please pay attention to which folder you are in.&rdquo; Instead they changed the tool. It now only accepts complete paths, such as /workspace/notes.txt. The mistake was gone.</p>
<p>They say that they spent more time on the tools than on the instructions for the model. This is worth thinking about.</p>
{run('poka')}
<h3>Four attempts, one success</h3>
<p>The tool in the program reads files, but only in the folder /workspace. Let us look at the four lines.</p>
<p>notes.txt is refused, and in a helpful way: &ldquo;use an absolute path such as /workspace/notes.txt&rdquo;. In the second line it has done exactly this, and gets the content.</p>
<p>The third is /workspace/../etc/passwd. It begins with /workspace, so it looks all right. But the two dots mean &ldquo;one folder up&rdquo;. If you follow it, you end up in the folder etc, where the list of users is. A careless check that only looks at the beginning would have let it through. The program first works out where the path really leads and then checks.</p>
<p>The fourth goes there directly, and is refused too.</p>
<h3>Why the tool itself has to check</h3>
<p>You could think, &ldquo;The model would never ask for that.&rdquo; Probably not. But remember the second chapter: results of tools are in the same conversation as your instructions. If the agent reads a web page on which somebody has hidden a sentence, it could be led to ask for it all the same. And sometimes a model is simply confused.</p>
<p>So a tool treats every input like a form that a stranger has handed in at the counter. Friendly, but it is checked. Is the number a number? Is it in the range? Does this order belong to this customer? If there are only five permitted values, then list them in the schema, so that nobody can type in a sixth. And everything that must never happen has to be made impossible in the tool. A sentence in the instructions is a request. A check in the code is a wall.</p>
{note('Treat every tool input as untrusted. Check types, ranges, paths and permissions inside the tool, even when the schema already describes them.', 'warn')}
''', kw=['poka-yoke', 'mistake proofing', 'enum', 'validation', 'untrusted input', 'agent computer interface'])

K.lesson('ts', 'A tool registry in TypeScript', f'''
<h3>The doorman with a list</h3>
<p>At the entrance of an office building stands a doorman. Whoever wants to come in has to give a name. He looks at the list. Not on it, so no. On it, but the pass has expired, so also no, and he says why. Only then does the door open. The people upstairs in the offices do not have to worry about any of this. When somebody comes to them, they have been checked.</p>
{tsrun('registry', TS_TOOL, {2: 'A tiny schema type: field types, required flags and patterns.', 5: 'The same name rule the Claude API uses.', 9: 'A description that says when to use it and when not.', 10: 'A five digit pattern for the train number.', 16: 'Check every input before running the tool.', 19: 'Wrong type, such as a number instead of a string.', 25: 'Four calls: one good, three with helpful errors.'})}
<h3>What happens with the four calls</h3>
<p>In the program there is a small register of tools. Each tool brings along its form. In front of all of them stands a single function, call, which does the doorman&rsquo;s work. It checks whether the name of the tool is allowed and whether it exists, whether every entry that is required is there, whether the kind is right and whether the number has five digits. Only after this is the actual tool run.</p>
<p>Then four calls come. One is in order. In one the train number is a number instead of a text. This sounds petty, but there are train numbers that begin with a zero, and as a number 01027 becomes 1027. One does not match the pattern, and one leaves out something that is required. With each of them it says what is wrong and not only that something is wrong.</p>
<p>The advantage of this construction is that the checks are in one place. If you build the tenth tool, you write its form, and it is protected automatically. If each tool did its own checks, one of the ten would forget it. It is always the one that somebody built on a Friday afternoon.</p>
''', kw=['TypeScript', 'tool registry', 'validation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>A tool is a function plus a name, description and input list.</p>',
    '<p>Detailed descriptions with when and when not, JSON Schema, examples, strict mode.</p>',
    '<p>Consolidated task tools, short paged results with stable ids, poka-yoke checks.</p>',
    '<p>Evaluate tools with agent transcripts and improve labels from measured failures.</p>')}
{grow('Write a tool label.', 'Design a clean tool set.', 'Improve tools from evaluation data.')}
<h3>A second example: the medicine cabinet</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In a care home there are 40 residents and a cabinet with medicines. For years everybody had simply been trained to be careful. Then a new manager came, Mrs Nowak, and she looked at the cabinet with the eyes of somebody who builds tools.</p>
<p>The boxes were labelled with the names of the substances. Two of them differed in only two letters. She did not write a warning. She put one of them on a different shelf, and on the label she wrote in addition what it is for: &ldquo;For blood pressure, in the morning.&rdquo; This is a distinct name and a description.</p>
<p>On a third she wrote, &ldquo;Not together with the green box.&rdquo; This is the line &ldquo;when not to use it&rdquo;.</p>
<p>The tablets used to be in big tins, and each nurse counted them out. Now there is a small tray for each resident with four compartments: morning, noon, evening, night. On Monday a single person fills the trays for the whole week, in peace and quiet, and a second one checks them. During the week nobody has to count any more. Many small steps have become one single tool that fits the errand. The errand was never &ldquo;Fetch tablets from the tin&rdquo;. It was &ldquo;Give Mr Weber what he needs in the morning.&rdquo;</p>
<p>For one strong painkiller there is a cabinet with two locks, and two people have the keys. You cannot forget to ask the second person. It is not possible without them. This is poka yoke.</p>
<p>And if something is wrong, the sheet does not say &ldquo;Error&rdquo;. It says, &ldquo;The evening compartment for room 12 is still full. Ask whether she was in hospital.&rdquo;</p>
<p>After a year the number of mistakes had gone down to a fifth. The staff were the same. Mrs Nowak had not told anybody to be more careful. She had changed the labels, the size of the steps and the locks. If your agent makes mistakes, begin there, and not with the model.</p>
<h3>A wrong belief</h3>
<p>&ldquo;The more tools an agent has, the more it can do.&rdquo; On paper that is right. In reality an agent with six well-labelled tools does more than one with sixty. With each additional tool the choice becomes harder, the text longer, and the chance of a mix-up greater. Before you add one, ask whether one of the existing ones could do it with a single additional entry. And once a month look at which ones have never been called. Take them out. Nobody will miss them.</p>
{lab('Rewrite three bad tools', 'Take three labels: get_data with description “gets data”, update with “updates stuff”, and search with “search”. Rewrite each for a college library system with a namespaced name, a four sentence description saying when and when not to use it, a schema with types and an example input.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go into your kitchen and choose three devices. For each of them write a label that would allow somebody from another planet to use it: name, what it does, when you need it, when you do not and what to take instead, what you have to put in, in which unit, and what comes out. Give the labels to somebody and let them tell you which device is meant and how they would operate it. You will be surprised at which sentence was missing.</p>
<p>Then go back to the animation and try to write descriptions for all three tools that are so good that five different ways of asking the same question always lead to the right one.</p>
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
