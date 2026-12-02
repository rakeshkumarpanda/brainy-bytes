# Prompts 2.2: structured output. Checked against the JSON Schema specification (json-schema.org), the Claude API
# structured outputs documentation (output_config.format with type json_schema, client.messages.parse with a Pydantic
# output_format giving parsed_output, zodOutputFormat in TypeScript, strict tools with additionalProperties false),
# OpenAI's Structured Outputs announcement (August 2024, strict mode), the Pydantic and Zod documentation, and
# Willard and Louf 2023 (Efficient Guided Generation for LLMs, the Outlines library) for constrained decoding.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-structured')
K = Kit()

K.code('validate', r'''
# A tiny schema checker: the same idea Pydantic, Zod and JSON Schema validators use
SCHEMA = {"name": (str, True), "age": (int, True), "email": (str, False)}

def check(obj):
    errors = []
    for field, (typ, required) in SCHEMA.items():
        if field not in obj:
            if required:
                errors.append(f"missing {field}")
        elif not isinstance(obj[field], typ):
            errors.append(f"{field} should be {typ.__name__}, got {type(obj[field]).__name__}")
    for field in obj:
        if field not in SCHEMA:
            errors.append(f"unexpected field {field}")
    return errors

for obj in [{"name": "Asha", "age": 12},
            {"name": "Ravi", "age": "twelve"},
            {"age": 30, "nickname": "Mo"}]:
    print(obj, "->", check(obj) or "valid")
''')

K.code('extract', r'''
# Without a structured output mode, models often wrap JSON in prose or code fences. Pull it out safely.
import json

def extract_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError as e:
        print("  parse error:", e.msg, "at position", e.pos)
        return None

replies = [
    'Sure! Here is the data:\n```json\n{"name": "Asha", "age": 12}\n```\nHope that helps.',
    '{"name": "Ravi", "age": 30,}',           # trailing comma: not valid JSON
    "I could not find any person in the text.",
]
for r in replies:
    print(repr(r[:30]), "->", extract_json(r))
''')

K.code('retry', r'''
# Validate and retry: send the errors back to the model once, then fall back.
# fake_model stands in for a real call so the example runs anywhere.
import json
answers = iter(['{"label": "angry", "score": 7}', '{"label": "negative", "score": 0.9}'])
def fake_model(prompt):
    return next(answers)

LABELS = {"positive", "negative", "mixed"}
def problems(d):
    out = []
    if d.get("label") not in LABELS:
        out.append(f"label must be one of {sorted(LABELS)}")
    if not isinstance(d.get("score"), (int, float)) or not 0 <= d["score"] <= 1:
        out.append("score must be a number from 0 to 1")
    return out

prompt = "Label this review as JSON with label and score: 'The food was cold.'"
for attempt in range(1, 3):
    data = json.loads(fake_model(prompt))
    errs = problems(data)
    print(f"attempt {attempt}: {data} -> {errs or 'valid'}")
    if not errs:
        break
    prompt += "\nYour last answer had these problems: " + "; ".join(errs) + ". Please fix them."
''')

PYDANTIC = '''from pydantic import BaseModel
from typing import Literal
import anthropic

class Review(BaseModel):
    label: Literal["positive", "negative", "mixed"]
    score: float
    reasons: list[str]

client = anthropic.Anthropic()
response = client.messages.parse(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Analyse this review: 'Fast delivery but the shirt tore in a week.'"}],
    output_format=Review,
)
review = response.parsed_output       # a validated Review object
print(review.label, review.score, review.reasons)'''

RAW = '''import anthropic, json

client = anthropic.Anthropic()
response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Extract: Meera Rao (meera@example.com) wants the Pro plan."}],
    output_config={"format": {"type": "json_schema", "schema": {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "email": {"type": "string"},
            "plan": {"type": "string", "enum": ["Free", "Pro", "Team"]},
        },
        "required": ["name", "email", "plan"],
        "additionalProperties": False,
    }}},
)
text = next(b.text for b in response.content if b.type == "text")
print(json.loads(text))'''

ZOD = '''import Anthropic from "@anthropic-ai/sdk";
import { z } from "zod";
import { zodOutputFormat } from "@anthropic-ai/sdk/helpers/zod";

const Invoice = z.object({
  vendor: z.string(),
  total: z.number(),
  currency: z.enum(["INR", "USD", "EUR"]),
  items: z.array(z.object({ name: z.string(), price: z.number() })),
});

const client = new Anthropic();
const response = await client.messages.parse({
  model: "claude-sonnet-5-5",
  max_tokens: 2048,
  messages: [{ role: "user", content: "Extract the invoice: Chai Point, 2 masala chai at 60, 1 samosa at 40. Total 160 INR." }],
  output_config: { format: zodOutputFormat(Invoice) },
});
console.log(response.parsed_output);   // typed as the Invoice shape'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why apps need structured output', f'''
{talk('People read sentences, but programs need data. If your app asks a model to sort support emails, the next line of code wants a field called label with one of three exact values, not a friendly paragraph. Structured output means the model replies in a fixed shape, usually JSON, that matches a schema you define: which fields exist, what type each one has, and which values are allowed. Then your code can save it to a database, show it in a table or pass it to another step without guessing. This is how LLMs turn messy text such as invoices, forms, chats and resumes into clean rows of data.')}
{wwh('Structured output is a model reply in a fixed, machine readable shape, usually JSON that matches a schema.',
     'Code cannot reliably read free text. A schema makes replies predictable, so they can feed databases, APIs and the next step of a pipeline.',
     'Define a schema (JSON Schema, Pydantic or Zod), turn on the provider’s structured output mode, then validate the result before you use it.')}
{scene('a railway reservation form', '<p>A clerk can read “Two tickets to Pune on Friday, one senior” but the booking computer needs boxes: from, to, date, passengers, quota. Structured output is the model filling in those boxes for you, every time in the same order and format.</p>')}
{table(['Task', 'Schema fields'], [
    ['Sort support email', 'label (billing, technical, other), urgency (1 to 5), summary'],
    ['Read an invoice', 'vendor, date, total, currency, items with name and price'],
    ['Screen a resume', 'name, years of experience, skills list, location'],
    ['Moderate a comment', 'allowed (true or false), categories list, reason']])}
''', kw=['structured output', 'JSON', 'schema', 'extraction', 'data', 'pipeline'])

K.lesson('schema', 'JSON and JSON Schema in five minutes', f'''
{talk('JSON is a simple text format for data: objects in curly braces with names and values, lists in square brackets, plus strings, numbers, true, false and null. JSON Schema is a standard way to describe what a valid JSON object looks like. It says the type of each property, which ones are required, which exact values are allowed with enum, and whether extra fields are allowed with additionalProperties. Python teams usually write schemas as Pydantic classes, and TypeScript teams use Zod. Both turn into JSON Schema for the model and also check the reply for you. The program below is a tiny checker that shows what a validator actually does.')}
{table(['JSON Schema keyword', 'Meaning', 'Example'], [
    ['type', 'Kind of value', '"string", "number", "integer", "boolean", "array", "object"'],
    ['properties', 'The fields of an object', '{{"name": {{"type": "string"}}}}'],
    ['required', 'Fields that must be present', '["name", "age"]'],
    ['enum', 'Only these exact values', '["positive", "negative", "mixed"]'],
    ['items', 'The type of each list element', '{{"type": "string"}}'],
    ['additionalProperties', 'Allow fields not listed', 'false for strict data']])}
{run('validate')}
{viz('gaschema')}
''', kw=['JSON', 'JSON Schema', 'type', 'properties', 'required', 'enum', 'additionalProperties', 'Pydantic', 'Zod', 'validation'])

K.lesson('native', 'Structured output modes in the APIs', f'''
{talk('Asking nicely for JSON works most of the time, but most of the time is not good enough for a program that runs a million times. Modern APIs offer a structured output mode. You pass the schema, and the provider guarantees the reply is valid JSON that matches it. On the Claude API you can pass a Pydantic class to messages.parse and get back a ready, checked Python object, pass a raw JSON Schema in output_config, or use Zod in TypeScript. OpenAI added a similar strict mode in August 2024. Inside, this uses constrained decoding: at every step, tokens that would break the schema are blocked, so the model can only write valid output.')}
{api('review_pydantic.py', PYDANTIC, {5: 'The schema is a normal Pydantic class.', 6: 'Literal limits label to three exact values.', 11: 'parse sends the schema and checks the reply.', 17: 'parsed_output is already a Review object.'})}
{api('extract_raw.py', RAW, {8: 'A raw JSON Schema in output_config.', 13: 'enum keeps the plan to known values.', 16: 'Strict schemas set additionalProperties to false.', 19: 'The first text block is guaranteed valid JSON.'})}
{api('invoice.ts', ZOD, {5: 'Zod describes the shape and gives TypeScript types.', 14: 'messages.parse with zodOutputFormat.', 19: 'parsed_output matches the Invoice type.'}, lang='typescript')}
{deep('How constrained decoding works', '<p>The schema is turned into a grammar, a set of rules for which characters may come next. At each step the model computes probabilities for every token as usual. Before sampling, every token that would break the grammar is given zero probability. For example, right after <code>{{"label": "</code> only tokens that start one of the enum values survive. Willard and Louf (2023) showed how to do this efficiently with a finite state machine, the idea behind the Outlines library. llama.cpp offers the same idea with GBNF grammars for local models.</p>')}
''', kw=['structured outputs', 'output_config', 'json_schema', 'messages.parse', 'parsed_output', 'Pydantic', 'Zod', 'constrained decoding', 'grammar', 'Outlines', 'strict mode'])

K.lesson('fallback', 'When there is no structured mode: extract, validate, retry', f'''
{talk('Some models and local setups have no strict mode. Then you protect yourself in three layers. First, prompt clearly: show the exact JSON shape and one example, and ask for JSON only. Second, extract and parse carefully, because models like to add a friendly sentence or code fences around the JSON. Third, validate against the schema, and if it fails, send the list of errors back and ask once more. If the second try fails too, fall back: log it, mark the item for a human, or use a default. Never let unchecked model output reach your database.')}
{run('extract')}
{run('retry')}
{steps('A safe extraction pipeline', [
    'Prompt with the schema and one example of a valid reply.',
    'Use the API’s structured output mode if it exists.',
    'Parse the JSON and validate it with Pydantic or Zod.',
    'On failure, send the errors back and retry once or twice.',
    'Still failing: log it and send the item to a human queue.'])}
{note('Libraries such as Instructor wrap this validate and retry loop around many providers for Pydantic models.', 'tip')}
''', kw=['JSON extraction', 'parse error', 'validate and retry', 'fallback', 'Instructor', 'human review'])

K.lesson('design', 'Designing good schemas', f'''
{talk('The schema is also a prompt. Field names and descriptions tell the model what you mean, so name fields clearly, such as delivery_date rather than d. Use enums for anything with a fixed set of values, because free text labels drift: positive, Positive and good all mean the same to a person but not to code. Make a field optional, or allow null, when the information might not be in the text, or the model may invent a value just to fill the box. If you want a short reason with a label, put the reason field first, since the model writes fields in order and can then base the label on its reason. Keep nesting shallow and schemas small. Very large schemas are harder to fill and cost more tokens.')}
{versus('Weak and strong schemas', ['', 'Weak', 'Strong'], [
    ['Names', 'd, amt, t', 'delivery_date, total_amount, ticket_type'],
    ['Labels', 'label: string', 'label: enum of positive, negative, mixed'],
    ['Missing data', 'every field required', 'optional or null when the text may not say'],
    ['Order', 'label then reason', 'reason then label']],
    'Clear names, enums, honest optional fields and a sensible order.')}
{lab('Turn receipts into rows', 'Take five shopping receipts or screenshots of bills. Write a Pydantic or Zod schema with vendor, date, items and total. Ask any model with structured output to fill it for each receipt, save the rows to a CSV file and check every total by hand. Note which fields were wrong most often and improve their names and descriptions.')}
''', kw=['schema design', 'enums', 'optional fields', 'null', 'field order', 'descriptions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner asks for JSON and reads it. A student writes Pydantic or Zod schemas and turns on structured output. A professional builds extraction pipelines with validation, retries, human review queues and accuracy measured per field. An expert understands constrained decoding, uses grammars with local models, and tunes schemas and prompts on large labelled sets.')}
{ladder(
    '<p>Ask for JSON with named fields and check it by eye.</p>',
    '<p>JSON Schema, Pydantic and Zod, enums and optional fields, and the API’s structured output mode.</p>',
    '<p>Validate and retry loops, human review for failures, per field accuracy on a labelled set, and strict tool schemas.</p>',
    '<p>Constrained decoding with grammars (Outlines, llama.cpp GBNF), schema size against quality and cost, and nested extraction at scale.</p>')}
{grow('Get clean JSON back.', 'Define schemas and validate every reply.', 'Run reliable extraction pipelines at scale.')}
''', kw=['beginner', 'expert', 'GBNF', 'grammar', 'extraction accuracy'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Structured output</b>: replies in a fixed JSON shape so code can use them.',
    '<b>JSON Schema</b>: type, properties, required, enum, items, additionalProperties. Pydantic and Zod produce it.',
    '<b>Native modes</b>: messages.parse with Pydantic, output_config json_schema, zodOutputFormat. Constrained decoding blocks invalid tokens.',
    '<b>No native mode</b>: show the shape, extract, validate, retry with errors, then fall back to a human.',
    '<b>Schema design</b>: clear names, enums, optional when unknown, reason before label.'],
    'Prompts 2.3: tool calling, letting the model ask your code to act.')}
{files('Two tasks: validate an object against a small schema and pull JSON out of a chatty reply.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why do apps want structured output?', ['It looks nicer', 'Code can use fields reliably', 'It is cheaper', 'Models prefer it'], 1, 'Data, not prose.', 'Programs need predictable fields.')
K.quiz('e', 'Which JSON Schema keyword limits a field to fixed values?', ['type', 'enum', 'items', 'title'], 1, 'Allowed list.', 'enum lists the only allowed values.')
K.quiz('e', 'Pydantic is used in which language?', ['TypeScript', 'Python', 'Go', 'SQL'], 1, 'Python classes.', 'Zod plays the same role in TypeScript.')
K.quiz('m', 'What does additionalProperties false do?', ['Makes all fields optional', 'Rejects fields not listed in the schema', 'Adds default values', 'Allows any type'], 1, 'No extras.', 'Strict schemas require it.')
K.quiz('m', 'On the Claude API, what does messages.parse with a Pydantic class return?', ['Raw text only', 'parsed_output as a validated object', 'An image', 'A tool call'], 1, 'Parsed.', 'The SDK sends the schema and checks the reply.')
K.quiz('m', 'A model wraps JSON in “Sure! Here it is:” and code fences. Without a strict mode, what should code do?', ['Crash', 'Extract the JSON part, parse it, validate it', 'Use the text as is', 'Retry forever'], 1, 'Careful parsing.', 'Then validate before use.')
K.quiz('m', 'A field might not be in the text. Best schema choice?', ['Make it required', 'Make it optional or nullable', 'Remove all fields', 'Use a number'], 1, 'Honest gaps.', 'Required fields push models to invent values.')
K.quiz('h', 'What is constrained decoding?', ['Training on JSON', 'Blocking tokens that would break the grammar at each step', 'Compressing output', 'Lowering temperature'], 1, 'Masking.', 'Invalid tokens get zero probability.')
K.quiz('h', 'Why put a reason field before the label field?', ['Alphabetical order', 'The model writes in order, so it can base the label on its reason', 'It saves tokens', 'JSON requires it'], 1, 'Order matters.', 'Generation is left to right.')
K.quiz('h', 'Validation fails twice. Sound next step?', ['Save it anyway', 'Log it and send the item for human review or a safe default', 'Retry 100 times', 'Delete the input'], 1, 'Fallback.', 'Never let unchecked output reach the database.')
K.quiz('x', 'Interview: you must extract 15 fields from contracts, and 3 of them are often absent. What do you design?', ['One free text answer', 'A schema with enums where possible, the 3 fields optional, structured output mode, validation and per field accuracy tests', 'All fields required strings', 'Regex only'], 1, 'Full pipeline.', 'Schema, native mode, validation and measurement.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Out of 1,000 replies, 3% are invalid JSON. How many is that?', '30', 'Percent of total.', ['3% = 0.03.', '0.03 &times; 1,000.', eq('30 replies')], check=30)
K.calc('e', 'An extractor got 45 of 50 fields right. Field accuracy in percent?', '90', 'Right over total.', ['45 / 50.', '= 0.9.', eq('90%')], check=90)
K.calc('m', 'Each call fails validation 3% of the time, independently. With one retry, how many of 100,000 items fail both times?', '90', 'Multiply the chances.', ['Both fail: 0.03 &times; 0.03 = 0.0009.', 'Times 100,000.', eq('90 items')], check=90)
K.calc('m', 'A schema adds 300 input tokens to each of 10,000 calls at 2 dollars per million. Extra cost in dollars?', '6', 'Total tokens times price.', ['300 &times; 10,000 = 3,000,000 tokens.', '3,000,000 &times; 2 / 1,000,000.', eq('6 dollars')], check=6)
K.calc('h', 'Five required fields, each filled correctly with chance 0.98, independently. Chance the whole record is right? Give 3 decimals.', '0.904', 'Power.', ['All five must be right.', '0.98<sup>5</sup>.', eq('0.904')], check=0.904)
K.calc('h', '2,400 invoices take 1.5 seconds each one after another. With 8 parallel workers, how many minutes?', '7.5', 'Divide the work.', ['Total: 2,400 &times; 1.5 = 3,600 seconds.', 'Split over 8: 450 seconds.', eq('450 / 60 = 7.5 minutes')], check=7.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('check', 'e', 'Validate against a small schema',
         '<p>Write <code>validate(obj, schema)</code>. schema maps a field name to [type_name, required], where type_name is "str", "int" or "list". Return a sorted list of messages: "missing X" for a required field that is absent, "type X" when a present field has the wrong type, and "extra X" for fields not in the schema. Treat True and False as not int.</p>',
         '''
def validate(obj, schema):
    # your code here
    pass
''', [('validate({"name": "Asha", "age": 12}, {"name": ["str", True], "age": ["int", True]})', []),
      ('validate({"age": "12"}, {"name": ["str", True], "age": ["int", True]})', ['missing name', 'type age']),
      ('validate({"name": "Mo", "x": 1, "tags": "a"}, {"name": ["str", True], "tags": ["list", False]})', ['extra x', 'type tags']),
      ('validate({"name": "A", "age": True}, {"name": ["str", True], "age": ["int", True]})', ['type age'])],
         '''
def validate(obj, schema):
    types = {"str": str, "int": int, "list": list}
    out = []
    for field, (tname, required) in schema.items():
        if field not in obj:
            if required:
                out.append("missing " + field)
            continue
        v = obj[field]
        ok = isinstance(v, types[tname]) and not (tname == "int" and isinstance(v, bool))
        if not ok:
            out.append("type " + field)
    out += ["extra " + f for f in obj if f not in schema]
    return sorted(out)
''', 'Map type names to Python types, and remember bool is a subclass of int.', '<p>This is a mini version of what Pydantic does on every reply.</p>')
K.assign('pull', 'm', 'Pull JSON out of a chatty reply',
         '<p>Write <code>pull_json(text)</code>. Take the text from the first “{“ to the last “}”, parse it with json.loads and return the result. Return None if there are no braces or the JSON is invalid.</p>',
         '''
import json

def pull_json(text):
    # your code here
    pass
''', [('pull_json("Here you go: {\\"a\\": 1} thanks")', {'a': 1}), ('pull_json("{\\"a\\": 1,}")', None), ('pull_json("no json here")', None), ('pull_json("x {\\"b\\": {\\"c\\": [1, 2]}} y")', {'b': {'c': [1, 2]}})],
         '''
import json

def pull_json(text):
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end < start:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
''', 'find and rfind give the outer braces. Catch json.JSONDecodeError.', '<p>A common helper when a model has no strict JSON mode.</p>')

K.must('Why', 'Programs need fields, not prose. Structured output = JSON that matches a schema.')
K.must('JSON Schema', 'type, properties, required, enum, items, additionalProperties (false for strict). Pydantic (Python) and Zod (TypeScript) generate it and validate.')
K.must('Native modes', 'Claude: messages.parse(output_format=Model) gives parsed_output, output_config format json_schema, zodOutputFormat. Constrained decoding masks invalid tokens.')
K.must('Fallback', 'Show the shape, extract between braces, validate, retry with the error list once or twice, then human review.')
K.must('Design', 'Clear field names, enums for fixed values, optional when the text may not say, reason before label, small shallow schemas.')

T = K.topic(
    slug='ga-structured', topic='ga-structured', step=(2, 'Using models from code', 'ga-p2', 'Calling LLM APIs from Python and TypeScript, structured output and tool calling with the real SDKs.', 'Prompts and APIs'),
    title='Structured output: JSON, schemas, Pydantic and Zod', short='Structured output', badge='2.2', minutes=50,
    lead='Why programs need data instead of prose, JSON Schema in five minutes with a checker you can play with, structured output modes with Pydantic and Zod, constrained decoding, and a safe extract, validate and retry pipeline.',
    desc='structured output, JSON, JSON Schema, enum, required, additionalProperties, Pydantic, Zod, messages.parse, parsed_output, output_config, json_schema, constrained decoding, grammar, Outlines, validation, retry, extraction, schema design',
    summary='JSON Schema, Pydantic and Zod with native structured output modes, constrained decoding and validate and retry pipelines.',
    keywords=['structured output', 'JSON Schema', 'Pydantic', 'Zod', 'constrained decoding'],
    recap='<p>Describe the shape with a schema, let the API enforce it when it can, and always validate before the data reaches your system.</p>',
    added='2026-12-02')
