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
    model="claude-sonnet-5-6",
    max_tokens=4000,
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
  model: "claude-sonnet-5-6",
  max_tokens: 2048,
  messages: [{ role: "user", content: "Extract the invoice: Chai Point, 2 masala chai at 60, 1 samosa at 40. Total 160 INR." }],
  output_config: { format: zodOutputFormat(Invoice) },
});
console.log(response.parsed_output);   // typed as the Invoice shape'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Why apps need structured output', f'''
<h3>The accident report form</h3>
<p>Anybody who has had a bump with a car knows the European accident form. Two columns, vehicle A and vehicle B. Date, time, place. Then 17 little boxes to tick: &ldquo;was parking&rdquo;, &ldquo;was changing lanes&rdquo;, &ldquo;drove backwards&rdquo;. The two drivers are upset, both of them would like to tell a long story. The form does not let them. And precisely for this reason an insurance company in another country, where nobody can speak the language, can process it in ten minutes.</p>
<p>People like stories. Programs need boxes. If your program asks a model, &ldquo;Is this letter a complaint?&rdquo;, and gets back, &ldquo;That is a good question! The tone suggests on the whole that the customer is rather dissatisfied, although...&rdquo;, then the next line of code can do nothing with it. It wants one word out of a list of three.</p>
<p>Structured output means: the model answers in a fixed form. Which boxes there are, what belongs in each and what is permitted are settled beforehand. This description of the form is called a schema.</p>
{wwh('Structured output is a model reply in a fixed, machine readable shape, usually JSON that matches a schema.',
     'Code cannot reliably read free text. A schema makes replies predictable, so they can feed databases, APIs and the next step of a pipeline.',
     'Define a schema (JSON Schema, Pydantic or Zod), turn on the provider’s structured output mode, then validate the result before you use it.')}
{scene('a railway reservation form', '<p>A clerk can read “Two tickets to Pune on Friday, one senior” but the booking computer needs boxes: from, to, date, passengers, quota. Structured output is the model filling in those boxes for you, every time in the same order and format.</p>')}
{table(['Task', 'Schema fields'], [
    ['Sort support email', 'label (billing, technical, other), urgency (1 to 5), summary'],
    ['Read an invoice', 'vendor, date, total, currency, items with name and price'],
    ['Screen a resume', 'name, years of experience, skills list, location'],
    ['Moderate a comment', 'allowed (true or false), categories list, reason']])}
<h3>What this makes possible</h3>
<p>Look at the list once more. Invoices, applications, comments, letters. All these are heaps of text that somebody types into a table by hand today. This is probably the most useful thing that language models do in companies, and it is quite unspectacular. No chat, no conversation. Text in at the front, a row for the table out at the back, 10,000 times a night.</p>
<p>So do not only think of assistants when you look for an idea. Ask yourself where somebody is sitting and typing something from one window into another.</p>
''', kw=['structured output', 'JSON', 'schema', 'extraction', 'data', 'pipeline'])

K.lesson('schema', 'JSON and JSON Schema in five minutes', f'''
<h3>The shape sorter</h3>
<p>Toddlers have a wooden cube with holes in it, a round one, a square one, a star. The round piece fits only into the round hole. Nobody has to stand next to it and explain it. The cube itself says no.</p>
<p>JSON is the form in which the pieces are written down. It looks like this: curly brackets round an object, inside names and values, for example &ldquo;name&rdquo;: &ldquo;Asha&rdquo;. Square brackets round a list. Besides this there are numbers, true, false and null for &ldquo;nothing&rdquo;. That is all of it. A person can read it, and so can every programming language.</p>
<p>JSON Schema is the cube with the holes. It is itself written in JSON and describes what the pieces have to look like.</p>
{table(['JSON Schema keyword', 'Meaning', 'Example'], [
    ['type', 'Kind of value', '"string", "number", "integer", "boolean", "array", "object"'],
    ['properties', 'The fields of an object', '{"name": {"type": "string"}}'],
    ['required', 'Fields that must be present', '["name", "age"]'],
    ['enum', 'Only these exact values', '["positive", "negative", "mixed"]'],
    ['items', 'The type of each list element', '{"type": "string"}'],
    ['additionalProperties', 'Allow fields not listed', 'false for strict data']])}
<h3>Going through the six words</h3>
<p>type: which hole. Text, number, whole number, yes or no, list, object.</p>
<p>properties: which boxes there are at all.</p>
<p>required: which of them must not be empty.</p>
<p>enum: only these words and no others. This is the most useful one of them all. If a label may be &ldquo;positive&rdquo;, &ldquo;negative&rdquo; or &ldquo;mixed&rdquo;, then &ldquo;rather good&rdquo; can never come out.</p>
<p>items: what is in a list.</p>
<p>additionalProperties: whether boxes may be added that are not on the form. Mostly no.</p>
{run('validate')}
<h3>The little checker</h3>
<p>The program checks three pieces. Asha, 12: fits. Ravi, &ldquo;twelve&rdquo;: &ldquo;age should be int, got str&rdquo;, so a number was wanted and a word came. The third has no name and a nickname that nobody asked for. Two complaints.</p>
<p>Notice that it gives all the complaints and does not stop at the first. This will be useful in a moment, when the model is to repair its own mistakes.</p>
{viz('gaschema')}
<h3>The animation</h3>
<p>The text is first read as JSON. If a bracket is missing, it is already over here. Then each box is checked in turn. The name: not empty. The age: a whole number between 0 and 120. The e-mail: is missing, but it is voluntary. The tags: a list of text.</p>
<p>Try out the other suggestions, and then type something mean yourself. Age minus 5. Age 12.5. A name of nothing but a space. The last one is interesting. For the form it is right. For a person it is not. A schema checks the shape and never whether something is true.</p>
<h3>Nobody writes this by hand</h3>
<p>In Python one writes a small class with Pydantic, in TypeScript a few lines with Zod. Both make the JSON Schema out of it by themselves, and both check the answer. So you describe your form once and get three things for it.</p>
<h3>From the object to the list</h3>
<p>Most real forms have one more level. An invoice has a vendor and a date, once each. But it has several items, and each of them again has a name and a price. In the schema this is called: items is of the type array, and each element is of the type object with two boxes.</p>
<p>Read it like a shopping bag. The bag has a receipt stuck to the outside, and that is the upper level. Inside there are things, and each has a little price label. If you can describe a bag, you can write nearly every schema that you will need in the first year.</p>
''', kw=['JSON', 'JSON Schema', 'type', 'properties', 'required', 'enum', 'additionalProperties', 'Pydantic', 'Zod', 'validation'])

K.lesson('native', 'Structured output modes in the APIs', f'''
<h3>A stencil instead of a request</h3>
<p>Somebody is to write letters into a form. You can ask them, &ldquo;Please stay inside the lines.&rdquo; Mostly they will. Or you lay a metal stencil on top, with holes only where writing is allowed. Now it is not possible any other way.</p>
<p>If you write &ldquo;Please answer only in JSON&rdquo; in the prompt, it is a request. It is followed in perhaps 98 out of 100 cases. With 10,000 letters a night that means 200 that break something. The structured mode is the stencil.</p>
{deep('How constrained decoding works', '<p>The schema is turned into a grammar, a set of rules for which characters may come next. At each step the model computes probabilities for every token as usual. Before sampling, every token that would break the grammar is given zero probability. For example, right after <code>{"label": "</code> only tokens that start one of the enum values survive. Willard and Louf (2023) showed how to do this efficiently with a finite state machine, the idea behind the Outlines library. llama.cpp offers the same idea with GBNF grammars for local models.</p>')}
<h3>How the stencil works</h3>
<p>You remember: at each step the model has a list with a number for each possible next piece. With the stencil the program looks at the list before anything is drawn. What would break the form gets the number zero. After &ldquo;label&rdquo;: only the pieces are left with which one of the permitted words begins. The model still chooses, but only between what is allowed.</p>
<p>This is why it cannot forget a bracket. It does not have to pay attention. There simply is no other hole there.</p>
{api('review_pydantic.py', PYDANTIC, {5: 'The schema is a normal Pydantic class.', 6: 'Literal limits label to three exact values.', 11: 'parse sends the schema and checks the reply.', 17: 'parsed_output is already a Review object.'})}
<h3>The first way: a class in Python</h3>
<p>Review is an ordinary class with three boxes. The label may be one of three words, the score is a number, and the reasons are a list. This class is handed to messages.parse, and what comes back in parsed_output is not text but already a finished Review object. You write review.label and have it.</p>
{api('extract_raw.py', RAW, {8: 'A raw JSON Schema in output_config.', 13: 'enum keeps the plan to known values.', 16: 'Strict schemas set additionalProperties to false.', 19: 'The first text block is guaranteed valid JSON.'})}
<h3>The second way: the bare schema</h3>
<p>Here the form is written out by hand. It is longer, but it works in every language and shows what is really sent. The plan may only be Free, Pro or Team. At the end the text is found and read with json.loads.</p>
{api('invoice.ts', ZOD, {5: 'Zod describes the shape and gives TypeScript types.', 14: 'messages.parse with zodOutputFormat.', 19: 'parsed_output matches the Invoice type.'}, lang='typescript')}
<h3>The third way: TypeScript</h3>
<p>Zod describes an invoice, with a list of items in it. The advantage: the editor afterwards knows that there is an items and what is in it, and it underlines you if you make a typing mistake.</p>
<h3>Two things that can still happen</h3>
<p>If max_tokens is too small, the scissors cut the form in the middle. Half a form is no form. So look at stop_reason here as well before you use anything. With the newest models there is also a reason of its own, &ldquo;schema_enforcement_failed&rdquo;, for the rare case that it did not work out. Then throw it away and ask again.</p>
<p>And the stencil does not make anything true. If the letter contains no telephone number and your form demands one, then a number will be there. A very neat one. An invented one.</p>
<h3>The same letter three times</h3>
<p>Let us send one review through all of it. &ldquo;Fast delivery but the shirt tore in a week.&rdquo;</p>
<p>Without any form you get: &ldquo;The customer was happy with the delivery, but unfortunately the quality...&rdquo; It is right, and useless for the table.</p>
<p>With a request for JSON you mostly get: {{&ldquo;sentiment&rdquo;: &ldquo;Mixed&rdquo;, &ldquo;comment&rdquo;: &ldquo;...&rdquo;}}. Nearly good. But your box was called label, and &ldquo;Mixed&rdquo; has a capital letter. So your program finds nothing.</p>
<p>With the stencil: {{&ldquo;label&rdquo;: &ldquo;mixed&rdquo;, &ldquo;score&rdquo;: 0.4, &ldquo;reasons&rdquo;: [&ldquo;fast delivery&rdquo;, &ldquo;shirt tore after a week&rdquo;]}}. The names are right, the word is on the list, and the reasons are a real list with two entries.</p>
<p>The model understood the review equally well all three times. The only difference is whether the understanding arrives in a place where it can be used.</p>
''', kw=['structured outputs', 'output_config', 'json_schema', 'messages.parse', 'parsed_output', 'Pydantic', 'Zod', 'constrained decoding', 'grammar', 'Outlines', 'strict mode'])

K.lesson('fallback', 'When there is no structured mode: extract, validate, retry', f'''
<h3>The parcel from abroad</h3>
<p>A parcel comes from an aunt overseas. You wanted only the key that she has found. Around it there is a letter, wrapping paper, a bag of biscuits and a photograph. The key is in there. You just have to find it, look whether it is the right one, and if she has sent the wrong one, write to her what is wrong with it.</p>
<p>Some models, above all small ones on your own computer, have no stencil. Then you do precisely this. Three steps: take it out, check it, and ask again if necessary.</p>
{run('extract')}
<h3>Taking it out</h3>
<p>The first answer begins with &ldquo;Sure! Here is the data:&rdquo; and has little fences round it. The program looks for the first curly bracket and the last one and takes what lies between. Asha, 12. Fine.</p>
<p>The second one looks good, but there is a comma too many before the last bracket. To a person this does not matter. The computer says: error at position 26. Nothing usable.</p>
<p>The third one says that it could not find a person. There is no bracket. Nothing usable either, but for a different reason. This one is honest and right! If you asked it again now, you would push it into inventing something. So give the form a permitted way for &ldquo;there is none&rdquo;.</p>
{run('retry')}
<h3>Asking again with the complaints</h3>
<p>First attempt: the label &ldquo;angry&rdquo; is not on the list, and 7 is not a number between 0 and 1. Both complaints are attached to the question: &ldquo;Your last answer had these problems.&rdquo; Second attempt: &ldquo;negative&rdquo;, 0.9. Valid.</p>
<p>It is much better than simply asking the same thing again. Whoever only hears, &ldquo;Wrong, once more,&rdquo; guesses. Whoever hears what is wrong can put it right.</p>
{steps('A safe extraction pipeline', [
    'Prompt with the schema and one example of a valid reply.',
    'Use the API’s structured output mode if it exists.',
    'Parse the JSON and validate it with Pydantic or Zod.',
    'On failure, send the errors back and retry once or twice.',
    'Still failing: log it and send the item to a human queue.'])}
{note('Libraries such as Instructor wrap this validate and retry loop around many providers for Pydantic models.', 'tip')}
<h3>When to stop</h3>
<p>After two attempts, at most three. If it has not worked by then, it is not due to chance. Perhaps the letter is in a language that the model hardly knows. Perhaps your form does not fit what is in the letter. Such cases go to a pile for a person. Look at this pile once a week. It tells you more about your form than all those that worked.</p>
<h3>What this costs</h3>
<p>Asking again is not free. Suppose 8 out of 100 letters fail at the first attempt. Then you have 108 calls instead of 100, plus the extra text with the complaints. So about 10% more. If 40 out of 100 fail, it is 40% more and it also takes twice as long for those people. At that point do not work on the asking again but on the form or the prompt.</p>
<p>Write down each night how many needed a second attempt. If the number suddenly rises from 8 to 25, then something has changed. A new version of the model. A new kind of letter. You will notice it here before anybody complains.</p>
''', kw=['JSON extraction', 'parse error', 'validate and retry', 'fallback', 'Instructor', 'human review'])

K.lesson('design', 'Designing good schemas', f'''
<h3>The form at the registry office</h3>
<p>There are forms on which you despair. &ldquo;Name (if different, see 4b)&rdquo;. A box that is too small for your street. &ldquo;Married / single&rdquo;, and you are a widower. You tick something so that it goes on. Now something false is in the file, and it was not you who lied. It was the form.</p>
<p>Models tick something too, so that it goes on. Most of the wrong values in such tables come from a bad form and not from a bad model.</p>
{versus('Weak and strong schemas', ['', 'Weak', 'Strong'], [
    ['Names', 'd, amt, t', 'delivery_date, total_amount, ticket_type'],
    ['Labels', 'label: string', 'label: enum of positive, negative, mixed'],
    ['Missing data', 'every field required', 'optional or null when the text may not say'],
    ['Order', 'label then reason', 'reason then label']],
    'Clear names, enums, honest optional fields and a sensible order.')}
<h3>Four rules with the reasons for them</h3>
<p>Clear names. d could be date, distance or discount. delivery_date can only be one thing. The names are part of the prompt! The model reads them and orients itself by them. You may also write a sentence to it as a description: &ldquo;Date on which the goods arrived, not the date of the invoice.&rdquo;</p>
<p>Fixed words. If the label is free text, then you get &ldquo;positive&rdquo;, &ldquo;Positive&rdquo;, &ldquo;good&rdquo; and &ldquo;very positive&rdquo;. For counting, this is four different things.</p>
<p>An honest way out. If something may be missing, allow null. &ldquo;Phone number, or null if none is mentioned.&rdquo; Without this it invents one.</p>
<p>The right order. The model fills the form in from top to bottom, piece by piece. If the label comes first and the reason after it, then it decides and afterwards looks for a reason. If the reason comes first, it has thought before it decides. It costs nothing to swap two lines.</p>
<h3>How big a form may be</h3>
<p>Ten boxes are fine. With 60 mistakes creep in, as with a person who is supposed to fill in six pages. Then rather take two forms one after the other. And do not nest too deeply. A list of items with name and price is fine. A list of orders with a list of deliveries with a list of parcels is asking for trouble.</p>
<h3>Checking what the form cannot check</h3>
<p>At the end calculate. If there are three items and a total on the invoice, add them up. 60 + 60 + 40 = 160. Does it fit? Then it is very probably right. If not, then onto the pile. The form says that a number is there. Only your calculation says that it is the right one.</p>
{lab('Turn receipts into rows', 'Take five shopping receipts or screenshots of bills. Write a Pydantic or Zod schema with vendor, date, items and total. Ask any model with structured output to fill it for each receipt, save the rows to a CSV file and check every total by hand. Note which fields were wrong most often and improve their names and descriptions.')}
''', kw=['schema design', 'enums', 'optional fields', 'null', 'field order', 'descriptions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Ask for JSON with named fields and check it by eye.</p>',
    '<p>JSON Schema, Pydantic and Zod, enums and optional fields, and the API’s structured output mode.</p>',
    '<p>Validate and retry loops, human review for failures, per field accuracy on a labelled set, and strict tool schemas.</p>',
    '<p>Constrained decoding with grammars (Outlines, llama.cpp GBNF), schema size against quality and cost, and nested extraction at scale.</p>')}
{grow('Get clean JSON back.', 'Define schemas and validate every reply.', 'Run reliable extraction pipelines at scale.')}
<h3>A second example: the lost property office at Leiden station</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At the lost property office in Leiden Mrs Dekker has been working for 19 years. People write to her. &ldquo;I have lost my umbrella, it is a very special one, my late husband gave it to me in Paris, it was raining.&rdquo; In this letter there is an umbrella, and everything else is a life. Mrs Dekker reads each one to the end. But on the shelf the umbrella has the number 4471, and to find it she needs three things: what, what colour, when.</p>
<p>Her young colleague Joris wants to help. He has a model read the letters. &ldquo;Please write what it is about.&rdquo; The answers are beautiful. &ldquo;The lady is missing an umbrella of great sentimental value.&rdquo; The colour? Not in there. Joris searches in the list for &ldquo;umbrella&rdquo;. There are 212.</p>
<p>So they make a form. Mrs Dekker draws it, she knows it by heart. Object. Colour. Date. Line. Special marks. Joris types it in. The first evening: the object is &ldquo;umbrella&rdquo;, &ldquo;an umbrella&rdquo;, &ldquo;brolly&rdquo;, &ldquo;Umbrella (black)&rdquo;. &ldquo;You have to give it the list,&rdquo; says Mrs Dekker and takes the old wooden box with the 40 index cards down from the cupboard. Umbrella, bag, glove, telephone, child&rsquo;s shoe, false teeth. &ldquo;False teeth?&rdquo; &ldquo;Every month.&rdquo;</p>
<p>Now it fits. Nearly. After a week a man comes to collect a blue suitcase that he never owned. In his letter there had been nothing about the colour. The form had demanded one. The model had taken blue. Joris is horrified. Mrs Dekker is not. &ldquo;In the past we had an apprentice who did the same. He did not dare to leave a box empty.&rdquo; They write next to it: &ldquo;or: not mentioned&rdquo;. Suddenly a third of the colours are &ldquo;not mentioned&rdquo;. It had been a third all along.</p>
<p>The date gives trouble as well. &ldquo;Last Friday&rdquo;, people write. Joris now sends the date of the letter along, and next to the box it says, &ldquo;As a calendar date. If only a day of the week is mentioned, work it out from the date of the letter.&rdquo;</p>
<p>Mrs Dekker has an idea for the line. The train to The Hague does not run at night. If the form says &ldquo;The Hague, 3 a.m.&rdquo;, then something is wrong. Joris builds in a check with the timetable. Nine letters a week land on the pile with the red clip. She reads these herself, with a cup of tea.</p>
<p>In the autumn they find the owner in 71 out of 100 cases. Before that it was 48. And one afternoon the lady with the umbrella from Paris stands there. In the field &ldquo;special marks&rdquo; it says: &ldquo;gift from her late husband&rdquo;. There had been no box for it. The model had put it there because Mrs Dekker had said that a form needs one place in which there is room for a person.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If the output is valid, it is correct.&rdquo; Valid only means that the shape fits. {{&ldquo;name&rdquo;: &ldquo;Asha&rdquo;, &ldquo;age&rdquo;: 12}} is valid even if Asha is 47. This mistake is dangerous because neat data looks so trustworthy. A messy sentence one reads critically. A tidy table one believes. So take a sample of 20 rows every week and compare them with the original, by hand.</p>
''', kw=['beginner', 'expert', 'GBNF', 'grammar', 'extraction accuracy'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take three receipts from your wallet. Write down on paper a form with at most six boxes into which all three fit. Give the form and one receipt to somebody at home and have them fill it in without asking you anything. Where they hesitate, your form is bad. Improve it until nobody asks any more. Only then is it the model&rsquo;s turn.</p>
<p>Then look at each box and ask: what happens if this is not on the receipt?</p>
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
