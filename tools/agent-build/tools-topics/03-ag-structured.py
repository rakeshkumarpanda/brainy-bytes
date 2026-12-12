# Tool use 2.1: structured output and validation. Checked against the Claude API "Structured outputs" page (stable:
# output_config.format with type json_schema and a schema, strict true on tools, additionalProperties must be false,
# no recursive schemas, no oneOf, minimum and maximum moved into descriptions, Python client.messages.parse with
# output_format set to a Pydantic model and response.parsed_output, TypeScript zodOutputFormat) and the Pydantic and
# Zod documentation.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-structured')
K = Kit()

K.code('validate', r'''
# A tiny schema checker: the same idea as Pydantic or Zod, written out so you can step through it
import json

SCHEMA = {"name": str, "date": str, "seats": int, "class": ("SL", "3A", "2A")}

def validate(text):
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        return None, [f"not valid JSON: {e.msg}"]
    errors = []
    for field, rule in SCHEMA.items():
        if field not in data:
            errors.append(f"{field} is missing")
        elif isinstance(rule, tuple) and data[field] not in rule:
            errors.append(f"{field} must be one of {', '.join(rule)}")
        elif isinstance(rule, type) and (type(data[field]) is not rule):
            errors.append(f"{field} must be {rule.__name__}")
    errors += [f"{k} is not allowed" for k in data if k not in SCHEMA]
    return (data if not errors else None), errors

print(validate('{"name": "Asha", "date": "2026-12-19", "seats": 2, "class": "3A"}'))
print(validate('{"name": "Asha", "date": "19/12", "seats": "2", "class": "1A", "vip": true}'))
print(validate('{"name": "Asha", '))
''')

K.code('repair', r'''
# Validate, send the errors back, try again: the repair loop with a scripted model
import json

attempts = iter([
    '{"city": "Jaipur", "days": "three"}',             # wrong type
    '{"city": "Jaipur", "days": 3, "budget": 15000}',  # fixed
])

def check(data):
    errs = []
    if not isinstance(data.get("city"), str): errs.append("city must be a string")
    if type(data.get("days")) is not int: errs.append("days must be an integer")
    return errs

feedback = ""
for tries in range(1, 4):
    data = json.loads(next(attempts))
    errs = check(data)
    print("try", tries, data, "->", errs or "valid")
    if not errs:
        break
    feedback = "Fix these and reply with JSON only: " + "; ".join(errs)
    print("  sent back:", feedback)
''')

PYD = '''from pydantic import BaseModel, Field
from typing import Literal
import anthropic

class Booking(BaseModel):
    name: str
    date: str = Field(description="YYYY-MM-DD")
    seats: int = Field(ge=1, le=6)
    travel_class: Literal["SL", "3A", "2A"]

client = anthropic.Anthropic()
response = client.messages.parse(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    output_format=Booking,
    messages=[{"role": "user", "content": "Book 2 seats in 3A for Asha Rao on 19 December 2026."}],
)
booking = response.parsed_output        # a Booking object, already checked
print(booking.seats, booking.travel_class)'''

ZOD = '''import Anthropic from "@anthropic-ai/sdk";
import { zodOutputFormat } from "@anthropic-ai/sdk/helpers/zod";
import { z } from "zod";

const Booking = z.object({
  name: z.string(),
  date: z.string().describe("YYYY-MM-DD"),
  seats: z.number().int().min(1).max(6),
  travel_class: z.enum(["SL", "3A", "2A"]),
});

const client = new Anthropic();
const response = await client.messages.parse({
  model: "claude-sonnet-5-5",
  max_tokens: 1024,
  messages: [{ role: "user", content: "Book 2 seats in 3A for Asha Rao on 19 December 2026." }],
  output_config: { format: zodOutputFormat(Booking) },
});
console.log(response.parsed_output?.seats);'''

TS_GUARD = r'''
// A hand written type guard: after it returns true, TypeScript knows the exact shape.
type Booking = { name: string; seats: number; travelClass: "SL" | "3A" | "2A" };

function isBooking(x: unknown): x is Booking {
  if (typeof x !== "object" || x === null) return false;
  const o = x as Record<string, unknown>;
  return typeof o.name === "string"
    && Number.isInteger(o.seats) && (o.seats as number) >= 1 && (o.seats as number) <= 6
    && (o.travelClass === "SL" || o.travelClass === "3A" || o.travelClass === "2A");
}

const replies = [
  '{"name": "Asha", "seats": 2, "travelClass": "3A"}',
  '{"name": "Asha", "seats": "2", "travelClass": "3A"}',
  '{"name": "Asha", "seats": 9, "travelClass": "1A"}',
];
for (const r of replies) {
  const data: unknown = JSON.parse(r);
  if (isBooking(data)) console.log("valid:", data.name, data.seats, data.travelClass);
  else console.log("rejected:", r);
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why agents need structured output', f'''
{talk('People read sentences. Programs read data. When an agent’s output feeds another program, a booking system, a database or the next step of a workflow, you need it in an exact shape, such as JSON with named fields of fixed types. A reply like “Sure, I booked two seats, I think on Friday” cannot be stored or checked. A form at a bank works the same way: boxes for name, date and amount, so the clerk does not have to guess. Structured output means asking the model to fill in a form, and then checking the form before you act on it.')}
{wwh('Model output in an exact machine readable shape, usually JSON that matches a schema.',
     'Programs, databases and later agent steps need fields they can trust, not free text.',
     'Describe the shape with JSON Schema, Pydantic or Zod. Ask the API to enforce it if it can. Always validate before use, and send errors back for a fix.')}
{scene('a bank form', '<p>A paying in slip has boxes: account number, date, amount in figures and in words. The clerk checks that the two amounts match before accepting it. Structured output is that slip, and validation is that clerk.</p>')}
''', kw=['structured output', 'JSON', 'schema', 'forms', 'machine readable'])

K.lesson('ways', 'Three ways to get a shape', f'''
{talk('There are three ways to get structured output, from weakest to strongest. The first is simply to ask in the prompt, with an example. That works most of the time but not always. The second is to make the model call a tool whose input schema is your shape, because tool inputs are already JSON. The third, and strongest, is API side structured outputs. The Claude API offers JSON outputs through a setting called output config format with a JSON Schema, and strict tool use, which guarantees tool inputs match their schema. The API then constrains generation so the reply always parses and fits the schema. Even then, keep your own validation for business rules the schema cannot express, such as a date being in the future.')}
{table(['Way', 'How', 'Guarantee'], [
    ['Ask in the prompt', 'Describe the JSON and give an example', 'None: usually right, sometimes broken'],
    ['A tool as the form', 'A tool whose input_schema is your shape', 'Valid JSON, shape usually right'],
    ['Structured outputs', 'output_config.format json_schema, or strict tools', 'Parses and matches the schema'],
    ['Your own checks', 'Pydantic, Zod or code after the reply', 'Business rules: ranges, dates, cross field checks']])}
{note('JSON Schema limits for Claude structured outputs: objects need additionalProperties false, recursive schemas and oneOf are not supported, and minimum, maximum, minLength and maxLength are moved into the field description rather than enforced. So check those yourself.', 'warn')}
''', kw=['output_config', 'json_schema', 'strict tool use', 'prompt for JSON', 'tool as form', 'limitations'])

K.lesson('validate', 'Validate before you act', f'''
{talk('Validation means checking the data against the schema and your rules before anything happens. Parse the JSON. Check every required field is present, every type is right, every value is in its allowed set or range, and nothing extra slipped in. Step through the animation with a wrong date format and a number written as text, then fix them and watch the data pass. The program below does the same in Python with a tiny hand written checker, which is what libraries like Pydantic and Zod do for you, with far more care.')}
{viz('agvalidate')}
{run('validate')}
''', kw=['validation', 'parse', 'required fields', 'types', 'enum', 'additionalProperties'])

K.lesson('repair', 'The repair loop', f'''
{talk('When validation fails, do not crash and do not guess. Send the exact errors back to the model and ask it to fix them. Models are good at fixing a specific complaint such as “days must be an integer”. Keep the loop short, two or three tries, and if it still fails, stop and report. With API side structured outputs, the repair loop is rarely needed for shape errors, but it is still how you handle business rule errors, such as a date in the past.')}
{run('repair')}
{steps('The repair loop', [
    'Ask for output in the schema.',
    'Parse and validate.',
    'If valid, use it.',
    'If not, send the list of errors back and ask for a fixed version.',
    'Stop after 2 or 3 tries and report the failure.'])}
''', kw=['repair loop', 'retry with feedback', 'error messages', 'business rules'])

K.lesson('libs', 'Pydantic and Zod', f'''
{talk('In real code you describe the shape once with a library. In Python, Pydantic turns a class with typed fields into a validator and a JSON Schema. In TypeScript, Zod does the same and also gives you the TypeScript type for free. The Claude SDKs accept these directly: in Python, messages dot parse with output format set to a Pydantic class, and in TypeScript, messages dot parse with zod output format. The reply comes back already parsed and checked as parsed output. These two listings need a key, so run them at home.')}
{sdk('booking_pydantic.py', PYD, {5: 'A Pydantic class is the schema and the validator.', 7: 'Field descriptions are sent to the model.', 8: 'ge and le: 1 to 6. The SDK checks this after the reply.', 9: 'Literal gives an enum of three allowed values.', 12: 'parse instead of create.', 15: 'output_format is the SDK name. It becomes output_config.format.', 18: 'Already an object of class Booking.'})}
{sdk('booking_zod.ts', ZOD, {2: 'The Zod helper from the official SDK.', 5: 'A Zod object is the schema, the validator and the TypeScript type.', 8: 'int, min and max are checked when parsing.', 9: 'An enum of three classes.', 17: 'zodOutputFormat turns the Zod schema into output_config.format.', 19: 'parsed_output is typed as the Booking shape.'}, 'typescript')}
''', kw=['Pydantic', 'Zod', 'messages.parse', 'parsed_output', 'zodOutputFormat', 'output_format'])

K.lesson('ts', 'A type guard in TypeScript', f'''
{talk('Without a library, TypeScript uses a type guard: a function that checks a value at run time and tells the compiler its shape. JSON dot parse returns unknown, which TypeScript will not let you use until you check it. After the guard returns true, the compiler knows the exact fields. This is the safest habit for anything a model writes.')}
{tsrun('guard', TS_GUARD, {2: 'The shape we want.', 4: 'x is Booking: a type guard.', 6: 'Look at the value as a plain record first.', 7: 'Check every field and every range.', 18: 'JSON.parse gives unknown, not any.', 19: 'Inside this branch TypeScript knows data is a Booking.'})}
''', kw=['TypeScript', 'type guard', 'unknown', 'runtime validation'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner asks for JSON in the prompt. A student validates every field and sends errors back. A professional uses API side structured outputs with Pydantic or Zod and adds business rule checks. An expert designs schemas that are easy for models to fill, keeps them versioned, and measures how often each field fails.')}
{ladder(
    '<p>Ask the model to fill in a form, then check the form.</p>',
    '<p>JSON Schema, validation of types, enums and extra fields, a repair loop.</p>',
    '<p>output_config.format and strict tools, Pydantic and Zod, business rule checks.</p>',
    '<p>Model friendly, versioned schemas with failure rates tracked per field.</p>')}
{grow('Ask for JSON.', 'Validate and repair.', 'Enforce with the API and measure.')}
{lab('Extract invoices', 'Write a schema for an invoice: number, date, seller, items (name, qty, price) and total. Paste three invoices as text. Ask a model (or write the JSON yourself, pretending to be one) and validate. Add one business rule: total must equal the sum of qty times price.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Why</b>: programs need exact shapes. Ask the model to fill a form, then check the form.',
    '<b>Three ways</b>: prompt with an example, a tool as the form, API structured outputs (output_config.format json_schema, strict tools).',
    '<b>Validate</b>: parse, required, types, enums, ranges, no extra fields. Then business rules.',
    '<b>Repair</b>: send exact errors back, 2 or 3 tries, then stop.',
    '<b>Libraries</b>: Pydantic (messages.parse, output_format) and Zod (zodOutputFormat). parsed_output comes back checked.'],
    'Tool use 2.2: letting agents run code in a sandbox.')}
{files('Two tasks: validate a booking dict, and run a repair loop over attempts.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Why ask an agent for JSON instead of a sentence?', ['JSON is shorter', 'Programs need fields they can read and check', 'Models prefer JSON', 'It is cheaper'], 1, 'Programs read data.', 'Free text cannot be stored or checked reliably.')
K.quiz('e', 'What should you do before acting on model JSON?', ['Nothing', 'Validate it against the schema and rules', 'Print it', 'Translate it'], 1, 'Check the form.', 'Validation first, action second.')
K.quiz('e', 'Pydantic is used in', ['TypeScript', 'Python', 'SQL', 'CSS'], 1, 'A Python library.', 'Zod is its TypeScript cousin.')
K.quiz('e', 'Which is the strongest way to get a fixed shape from the Claude API?', ['Ask nicely', 'Structured outputs or strict tools', 'Higher temperature', 'Longer prompts'], 1, 'API enforced.', 'output_config.format or strict: true.')
K.quiz('m', 'Validation fails. Best next step?', ['Crash', 'Send the exact errors back and ask for a fix, up to 2 or 3 tries', 'Guess the values', 'Ignore it'], 1, 'Repair loop.', 'Models fix specific complaints well.')
K.quiz('m', 'Why set additionalProperties false?', ['Speed', 'So no extra unexpected fields slip in', 'JSON needs it', 'For colour'], 1, 'Only known fields.', 'Required for Claude structured outputs too.')
K.quiz('m', 'Which schema feature does Claude structured outputs NOT enforce, moving it into the description?', ['type', 'minimum and maximum', 'required', 'enum'], 1, 'Number limits.', 'Check ranges yourself, or use an SDK helper that validates.')
K.quiz('m', 'In TypeScript, JSON.parse should be treated as returning', ['any', 'unknown, checked with a type guard', 'string', 'never'], 1, 'Untrusted.', 'unknown forces a check before use.')
K.quiz('h', 'A schema passes but the date is in the past. What catches it?', ['The schema', 'A business rule check in your code', 'The model', 'Nothing can'], 1, 'Beyond the schema.', 'Schemas check shape, not meaning.')
K.quiz('h', 'Which is NOT supported by Claude structured outputs?', ['enum', 'oneOf (use anyOf instead)', 'required', '$ref'], 1, 'Check the limits list.', 'Also no recursive schemas.')
K.quiz('x', 'Interview: 4% of agent replies break your parser in production. Plan?', ['Retry forever', 'Move to API structured outputs or strict tools, keep validation and a short repair loop, log failures per field', 'Remove the schema', 'Use a regex'], 1, 'Enforce, validate, measure.', 'Each layer covers what the others miss.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A schema has 5 fields and a reply has 2 wrong. How many are right?', '3', 'Subtract.', ['5 fields.', '2 wrong.', eq('3 right')], check=3)
K.calc('e', '1,000 replies, 4% fail to parse. How many fail?', '40', 'Percent of total.', ['4 / 100.', '&times; 1,000.', eq('40 replies')], check=40)
K.calc('m', 'Each repair try fixes 80% of the remaining failures. Start with 40 failures. How many remain after 2 tries?', '1.6', 'Multiply by 0.2 twice.', ['After try 1: 40 &times; 0.2 = 8.', 'After try 2: 8 &times; 0.2.', eq('1.6 failures')], check=1.6)
K.calc('m', 'A repair try costs 0.003 dollars. Trying the 40, then the 8 left, costs how much?', '0.144', 'Count the tries.', ['First round: 40 tries.', 'Second round: 8 tries.', eq('48 &times; 0.003 = 0.144 dollars')], check=0.144)
K.calc('h', 'Seats must be 1 to 6, class one of 3. How many valid (seats, class) pairs?', '18', 'Multiply the choices.', ['6 seat values.', '3 classes.', eq('6 &times; 3 = 18')], check=18)
K.calc('h', 'Final failure rate after 2 repair rounds starting from 4%, each fixing 80% of what is left? Give percent.', '0.16', 'Multiply by 0.2 twice.', ['4% &times; 0.2 = 0.8%.', '0.8% &times; 0.2.', eq('0.16%')], check=0.16)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('book', 'e', 'Validate a booking',
         '<p>Write <code>check_booking(d)</code> for a dict d. Return a list of problems in this order: "name missing" if no non empty string name, "seats 1 to 6" unless seats is an int (not bool) from 1 to 6, "class SL, 3A or 2A" unless class is one of those, then "extra FIELD" for each other key in d, in order. Return [] if valid.</p>',
         '''
def check_booking(d):
    # your code here
    pass
''', [('check_booking({"name": "Asha", "seats": 2, "class": "3A"})', []),
      ('check_booking({"seats": "2", "class": "1A"})', ['name missing', 'seats 1 to 6', 'class SL, 3A or 2A']),
      ('check_booking({"name": "A", "seats": True, "class": "SL", "vip": 1})', ['seats 1 to 6', 'extra vip'])],
         '''
def check_booking(d):
    out = []
    name = d.get("name")
    if not (isinstance(name, str) and name.strip()):
        out.append("name missing")
    s = d.get("seats")
    if not (type(s) is int and 1 <= s <= 6):
        out.append("seats 1 to 6")
    if d.get("class") not in ("SL", "3A", "2A"):
        out.append("class SL, 3A or 2A")
    out += ["extra " + k for k in d if k not in ("name", "seats", "class")]
    return out
''', 'type(s) is int rejects True, which isinstance would accept.', '<p>This is the check you keep even when the API enforces the shape.</p>')
K.assign('repair', 'm', 'A repair loop',
         '<p>Write <code>repair(attempts, check, max_tries)</code>. attempts is a list of dicts the model would give, in order. check(d) returns a list of errors. Go through at most max_tries attempts. Return [tries_used, d] for the first valid one, or [tries_used, None] if none was valid.</p>',
         '''
def repair(attempts, check, max_tries):
    # your code here
    pass
''', [('repair([{"a": 1}, {"a": 2}], lambda d: [] if d["a"] == 2 else ["bad"], 3)', [2, {'a': 2}]),
      ('repair([{"a": 1}, {"a": 1}, {"a": 2}], lambda d: [] if d["a"] == 2 else ["bad"], 2)', [2, None]),
      ('repair([], lambda d: [], 3)', [0, None])],
         '''
def repair(attempts, check, max_tries):
    tries = 0
    for d in attempts[:max_tries]:
        tries += 1
        if not check(d):
            return [tries, d]
    return [tries, None]
''', 'Slice the attempts to max_tries and count as you go.', '<p>A short, capped repair loop is standard in every agent that writes data.</p>')

K.must('Why', 'Programs need exact shapes. Ask for a form (JSON matching a schema), then validate before acting.')
K.must('Ways', 'Prompt with example (no guarantee), a tool as the form, API structured outputs: output_config.format json_schema or strict: true tools.')
K.must('Claude limits', 'additionalProperties false, no recursive schemas, no oneOf (use anyOf), min/max/length moved to descriptions: check them yourself.')
K.must('Repair loop', 'Parse, validate, send exact errors back, 2 or 3 tries, then stop and report.')
K.must('Libraries', 'Pydantic: messages.parse(output_format=Model). Zod: zodOutputFormat(schema). parsed_output. TypeScript: JSON.parse gives unknown, use type guards.')

T = K.topic(
    slug='ag-structured', topic='ag-structured', step=(2, 'Structured output, code and screens', 'ag-t2', 'Getting data in an exact shape, running code in a sandbox, and using screens and browsers.', 'Tool use'),
    title='Structured output: exact shapes you can trust', short='Structured output', badge='2.1', minutes=45,
    lead='Why agents need exact shapes, three ways to get them including API structured outputs and strict tools, validation before action, the repair loop, Pydantic and Zod, and type guards in TypeScript.',
    desc='structured output, JSON, JSON Schema, output_config.format, json_schema, strict tool use, additionalProperties, validation, repair loop, Pydantic, Zod, messages.parse, parsed_output, zodOutputFormat, type guard, unknown, business rules, TypeScript',
    summary='Structured outputs, strict tools, validation, the repair loop, Pydantic and Zod.',
    keywords=['structured output', 'JSON Schema', 'Pydantic', 'Zod', 'validation'],
    recap='<p>Ask the model to fill a form, let the API enforce the shape where it can, and always validate types, ranges and business rules before you act.</p>',
    added='2026-12-07')
