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
<h3>A letter and a form</h3>
<p>Your aunt writes to a hotel: &ldquo;We would love to come again! Probably on Friday, the children have holidays, there will be three of us, or four if Ravi comes along. The room with the balcony was so beautiful.&rdquo; The receptionist, Mr Bauer, smiles, reads it twice and calls back. &ldquo;Friday the 12th or the 19th? Is Ravi coming?&rdquo; For a person this letter is nice and nearly complete.</p>
<p>Now imagine that instead of Mr Bauer there is a computer program. It has a table with columns: name, arrival, number of people, type of room. What should it write under &ldquo;number of people&rdquo;? &ldquo;Three, or four if Ravi comes along&rdquo;? It cannot do anything with it. It needs a number.</p>
<p>This is why hotels have forms. Not because they do not like letters, but because behind the counter there is something that cannot read letters.</p>
<h3>When a program reads what the model writes</h3>
<p>As long as a person reads the answer of a model, everything is fine. &ldquo;Sure, I have found two seats, on Friday I think.&rdquo; You know what is meant. But as soon as the answer is passed on to a program, to a booking system, to a database or to the next step of a workflow, it has to have an exact form.</p>
<p>The usual form for this is JSON. It looks like this: {{&ldquo;date&rdquo;: &ldquo;2026-12-19&rdquo;, &ldquo;seats&rdquo;: 2}}. There are names, there are values, and every program in the world can read it. Structured output means that you do not ask the model for a letter but for a filled-in form.</p>
{wwh('Model output in an exact machine readable shape, usually JSON that matches a schema.',
     'Programs, databases and later agent steps need fields they can trust, not free text.',
     'Describe the shape with JSON Schema, Pydantic or Zod. Ask the API to enforce it if it can. Always validate before use, and send errors back for a fix.')}
<h3>Two halves that belong together</h3>
<p>Notice that there are always two halves. The first is to give out the form. The second is to look at it when it comes back. At the bank a clerk stands behind the counter. You have written the amount twice on the slip, once in figures, once in words. She compares them. Why? Because people make mistakes in figures, and in the words it stands out. She does this with every slip, including those from customers whom she has known for 20 years. It has nothing to do with mistrust. Whatever moves money is checked.</p>
{scene('a bank form', '<p>A paying in slip has boxes: account number, date, amount in figures and in words. The clerk checks that the two amounts match before accepting it. Structured output is that slip, and validation is that clerk.</p>')}
<h3>What happens without the check</h3>
<p>Without it nothing bad happens at first. This is the treacherous thing. In 98 of 100 cases the form is right. In the 99th it says &ldquo;seats&rdquo;: &ldquo;two&rdquo;. The program tries to multiply &ldquo;two&rdquo; by the price. If you are lucky, it crashes, loudly, at that moment. If you are unlucky, it writes the value into the database. There it lies. Three weeks later somebody draws up the statistics, and the total is wrong, and nobody knows why. An error is cheapest at the place at which it arises. Each step that it travels further makes it more expensive.</p>
''', kw=['structured output', 'JSON', 'schema', 'forms', 'machine readable'])

K.lesson('ways', 'Three ways to get a shape', f'''
<h3>Three ways of getting tidy handwriting</h3>
<p>A teacher wants the children to write their names at the top right, the date underneath it, and then the answer. She has three possibilities.</p>
<p>She can say so. &ldquo;Please write your name at the top right.&rdquo; Most of them do. Two forget it. One writes it at the bottom, with a heart.</p>
<p>She can hand out a worksheet on which there is a box at the top right with the word &ldquo;Name&rdquo;. Now nearly everybody gets it right. One still writes &ldquo;Batman&rdquo; in it.</p>
<p>She can have them do it on the tablet, on which one cannot go on as long as the field is empty, and in which only a date can be put in the field for the date. Now the form is right with everybody. Whether the answer is correct is a different question.</p>
<h3>The same three with a model</h3>
<p>The first way: ask. &ldquo;Reply only with JSON in this form,&rdquo; and an example of it. This works surprisingly often. But sometimes the model writes &ldquo;Of course! Here is your JSON:&rdquo; in front of it, and your program stumbles over the word &ldquo;Of&rdquo;.</p>
<p>The second: a tool as a form. You define a tool called save_booking, with the fields that you want. You have no intention of saving anything. You only want the filled-in form. Since inputs to a tool are JSON anyway, no friendly introduction gets in between. This was the usual trick for a long time.</p>
<p>The third: the provider makes sure of it. This is called structured outputs. You hand in a schema, and while the model is writing, everything that would not fit is ruled out. You know that a model always chooses the next piece of text from many possibilities. If at this place only a digit is allowed, then all the letters are taken out of the choice. It cannot get it wrong at all. It is like the field on the tablet.</p>
{table(['Way', 'How', 'Guarantee'], [
    ['Ask in the prompt', 'Describe the JSON and give an example', 'None: usually right, sometimes broken'],
    ['A tool as the form', 'A tool whose input_schema is your shape', 'Valid JSON, shape usually right'],
    ['Structured outputs', 'output_config.format json_schema, or strict tools', 'Parses and matches the schema'],
    ['Your own checks', 'Pydantic, Zod or code after the reply', 'Business rules: ranges, dates, cross field checks']])}
<h3>Look at the last row</h3>
<p>In the last row it says &ldquo;Your own checks&rdquo;, and it is there although the third way guarantees the form. Why?</p>
<p>Because the form is only the form. &ldquo;date&rdquo;: &ldquo;1987-02-30&rdquo; is a text of the right length and pattern. This day has never existed. &ldquo;seats&rdquo;: 6 is a whole number between 1 and 6, but there are only two seats left in this train. &ldquo;from&rdquo;: &ldquo;Pune&rdquo;, &ldquo;to&rdquo;: &ldquo;Pune&rdquo; is valid from the point of view of the form. The schema checks whether the boxes have been filled in properly. Whether it makes sense is something that only you know.</p>
{note('JSON Schema limits for Claude structured outputs: objects need additionalProperties false, recursive schemas and oneOf are not supported, and minimum, maximum, minLength and maxLength are moved into the field description rather than enforced. So check those yourself.', 'warn')}
''', kw=['output_config', 'json_schema', 'strict tool use', 'prompt for JSON', 'tool as form', 'limitations'])

K.lesson('validate', 'Validate before you act', f'''
<h3>The check at the airport</h3>
<p>At the airport there are several checks one after the other. First: do you have a ticket and a passport at all? Then: does the name on the ticket match the one in the passport? Is the passport still valid? Then: what is in the bag? Nobody checks the bag before it is clear that you are flying at all. There is a sensible order.</p>
<p>When data are checked it is similar. First: is it JSON at all? If a bracket is missing, there is nothing further to look at. Second: are all the required fields there? Third: does each have the right kind, a number where a number belongs? Fourth: is the value permitted? And fifth, which is often forgotten: is there something in it that does not belong there?</p>
{viz('agvalidate')}
<h3>Fix the form in the animation</h3>
<p>In the box there is the JSON of a model. It looks all right at first glance: name, date, seats, class. Play it and see what happens at each field.</p>
<p>The name is all right. With the date it says that it must look like 2026-12-19. The model had written 19/12/2026. With the seats: it must be a whole number. But it says 2 there. Look closely. It says &ldquo;2&rdquo;, in quotation marks. For a computer this is a text that looks like a two. If you add &ldquo;2&rdquo; and &ldquo;2&rdquo;, in many languages you get &ldquo;22&rdquo;. So this small thing can turn two seats into twenty-two.</p>
<p>At the end the trace puts together the message that is sent back to the model. Both errors are in there, not only the first one. This is important. If you only report the first, the model fixes it, comes back, and learns of the second. Two rounds in place of one.</p>
<p>Now take the corrected version, it goes through. Then the broken one, in which the text stops in the middle. It fails at the first step, before a field has been looked at. And the last one: there is a field called discount with 100 per cent. Nobody asked for it. The model invented it, or somebody talked it into it. With the rule that nothing additional is permitted it is noticed. Without it, the field would travel on silently, and perhaps there is a program somewhere further back that knows a field called discount.</p>
{run('validate')}
<h3>The three results of the program</h3>
<p>The first form comes back with an empty list of errors. Asha, 19 December, two seats, class 3A. The second has three: the seats are not a whole number, the class does not exist, and vip is not allowed. With the third, reading already failed, and it says at which point.</p>
<p>The function always gives back two things: the data or nothing, and a list of errors. Never something half finished. This is a good habit. If a form has three mistakes, you should not take the fields that are right and go on with those. Either it is in order, or it is not.</p>
<p>The whole checker consists of about twenty lines. You could write it yourself, and you should do it once in order to understand it. After that take a library, since these twenty lines do not know anything about nested lists, about optional fields and about the 29th of February.</p>
''', kw=['validation', 'parse', 'required fields', 'types', 'enum', 'additionalProperties'])

K.lesson('repair', 'The repair loop', f'''
<h3>The tax office sends it back</h3>
<p>You send off your tax return. Two weeks later you get a letter. There are two kinds of such letters. The first says, &ldquo;Your return is incorrect. Please submit it again.&rdquo; You look at 14 pages and despair. The second says, &ldquo;On page 3, line 41, the amount is missing. On page 7 you wrote 2025 instead of 2026.&rdquo; Five minutes later you are finished.</p>
<p>A model is in the same position. If you only say to it, &ldquo;That was wrong, try again,&rdquo; it guesses, and perhaps it changes something that was right. If you say exactly what and where, it nearly always puts it right.</p>
{run('repair')}
<h3>Two attempts</h3>
<p>In the first attempt it gets {{&rsquo;city&rsquo;: &rsquo;Jaipur&rsquo;, &rsquo;days&rsquo;: &rsquo;three&rsquo;}}. The checker says, &ldquo;days must be an integer&rdquo;. This sentence is sent back, together with the request to reply with JSON only. In the second attempt it says &rsquo;days&rsquo;: 3, and a budget has been added as well. Valid.</p>
<p>Observe that nobody had to write a program here that translates &ldquo;three&rdquo; into 3. One could be tempted to. &ldquo;If the text says three, then take 3.&rdquo; Next comes &ldquo;a couple&rdquo;, then &ldquo;one week&rdquo;, then &ldquo;3-4&rdquo;. Such repair programs become longer and longer, and at some point they turn something wrong into something that looks right. Let the one that wrote it repair it.</p>
{steps('The repair loop', [
    'Ask for output in the schema.',
    'Parse and validate.',
    'If valid, use it.',
    'If not, send the list of errors back and ask for a fixed version.',
    'Stop after 2 or 3 tries and report the failure.'])}
<h3>Why there has to be an end</h3>
<p>The last step is the most important. After two or three attempts stop. If a model does not manage it after three clear explanations, then the fourth will not help either. Usually it is because of something else. Perhaps the information does not exist at all. The customer never said how many days. Then the model can fill in the field ten times, and it will be made up each time.</p>
<p>This is a sign that you should pay attention to. If the repair loop often runs to its end for a certain field, then the problem is not the model. The form demands something that nobody knows. Allow the field to be empty, or let the agent ask the customer.</p>
<h3>The date in the past</h3>
<p>With structured outputs the loop hardly ever starts because of the form. But it is still needed for the rules that only you know. &ldquo;The departure date is 3 December, but today is 14 December.&rdquo; &ldquo;The return is before the departure.&rdquo; &ldquo;In this hotel the minimum stay is two nights.&rdquo; You write such sentences yourself, and the model understands them, since they are in ordinary language. Write them so that a person would know what to do. Then the model will know it too.</p>
''', kw=['repair loop', 'retry with feedback', 'error messages', 'business rules'])

K.lesson('libs', 'Pydantic and Zod', f'''
<h3>A template for forms</h3>
<p>In an office somebody draws every form by hand with a ruler. In another there is a template: you write down once which fields there are, and from it come the printed form, the instructions for filling it in and the check at the counter. If a field changes, you change it in one place, and all three are right.</p>
<p>Without a template you have to write down the same thing three times: once as a schema for the model, once as a check in the program and once as a type for the editor. And in six months somebody changes two of them.</p>
<p>In Python the template is called Pydantic. In TypeScript it is called Zod.</p>
{sdk('booking_pydantic.py', PYD, {5: 'A Pydantic class is the schema and the validator.', 7: 'Field descriptions are sent to the model.', 8: 'ge and le: 1 to 6. The SDK checks this after the reply.', 9: 'Literal gives an enum of three allowed values.', 12: 'parse instead of create.', 15: 'output_format is the SDK name. It becomes output_config.format.', 18: 'Already an object of class Booking.'})}
<h3>Reading the Python version</h3>
<p>The class Booking has a few fields, and with each it says what is allowed. With the seats it says ge=1 and le=6: greater or equal to 1, less or equal to 6. For the class there are exactly three permitted words. And there are descriptions next to them which are sent to the model. This is the small print on a form, &ldquo;as in your passport&rdquo;, and it helps just as much here.</p>
<p>Then there is not create but parse. This is create plus unpacking plus checking. What comes back is not text any more but a finished object. You write booking.seats, and it is a number. The editor knows it too and suggests the names to you.</p>
{sdk('booking_zod.ts', ZOD, {2: 'The Zod helper from the official SDK.', 5: 'A Zod object is the schema, the validator and the TypeScript type.', 8: 'int, min and max are checked when parsing.', 9: 'An enum of three classes.', 17: 'zodOutputFormat turns the Zod schema into output_config.format.', 19: 'parsed_output is typed as the Booking shape.'}, 'typescript')}
<h3>The same in TypeScript</h3>
<p>Zod looks different and does the same. The object is the schema, the check and the type in one. The last one is a real relief in TypeScript. You do not write the type down again. It is derived from the schema, so the two can never be different.</p>
<p>You need a key in order to run these two listings. If you do not have one, look at the check alone. You can create a class Booking in Pydantic and give it a wrong dictionary by hand. The error message that comes is worth reading: it lists every field, says what was expected and what came. You can send precisely this back to the model.</p>
<h3>How large may a form be</h3>
<p>It is tempting to put everything into one form. Forty fields, five levels deep. Do you like filling in forms with forty fields? A model makes more mistakes with them as well, and leaves out things towards the end. If you need a lot, divide it up: first the customer, then the items, then the delivery. And only ask for what somebody really uses afterwards. Every field that nobody reads is one that can be wrong without anyone noticing.</p>
''', kw=['Pydantic', 'Zod', 'messages.parse', 'parsed_output', 'zodOutputFormat', 'output_format'])

K.lesson('ts', 'A type guard in TypeScript', f'''
<h3>The customs officer</h3>
<p>A parcel arrives from abroad. On the outside it says, &ldquo;Contents: books.&rdquo; The customs officer does not write &ldquo;books&rdquo; into her list. She writes &ldquo;unknown&rdquo;, opens it and looks. Only when she has seen the books does she put a stamp on it. From this point on everybody trusts the stamp, and nobody opens the parcel again.</p>
{tsrun('guard', TS_GUARD, {2: 'The shape we want.', 4: 'x is Booking: a type guard.', 6: 'Look at the value as a plain record first.', 7: 'Check every field and every range.', 18: 'JSON.parse gives unknown, not any.', 19: 'Inside this branch TypeScript knows data is a Booking.'})}
<h3>unknown is a good word</h3>
<p>If in TypeScript you read in a text with JSON.parse, you could say straight away, &ldquo;This is a booking.&rdquo; The compiler would believe you. It would be like the officer who copies down the label. The program would run until somebody opens the parcel.</p>
<p>In the listing it is done differently. The result is given the type unknown. TypeScript now does not allow you to do anything with it. You cannot write data.seats, since it might not have any seats. You have to look first.</p>
<p>The looking is done by a small function whose result is a promise to the compiler: &ldquo;x is Booking&rdquo;. It checks every field and every range. Afterwards, in the branch in which it said yes, the compiler knows what is in there. This is the stamp. In the other branch it is still unknown, and you can only deal with the error.</p>
<p>Everything that comes from outside deserves this treatment: answers from a model, files, forms on a web page, data from other companies. Everything that is inside and has a stamp does not need it any more. A good program has a border, and at the border everything is looked at, and inside everybody lives without fear.</p>
''', kw=['TypeScript', 'type guard', 'unknown', 'runtime validation'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Ask the model to fill in a form, then check the form.</p>',
    '<p>JSON Schema, validation of types, enums and extra fields, a repair loop.</p>',
    '<p>output_config.format and strict tools, Pydantic and Zod, business rule checks.</p>',
    '<p>Model friendly, versioned schemas with failure rates tracked per field.</p>')}
{grow('Ask for JSON.', 'Validate and repair.', 'Enforce with the API and measure.')}
<h3>A second example: the emergency call</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Somebody dials the emergency number. &ldquo;Come quickly, my husband, he&rsquo;s lying there, he&rsquo;s not saying anything, please, we are at my sister&rsquo;s!&rdquo; At the other end sits Ms Oyelaran. She has a form on her screen.</p>
<p>She lets the woman speak for a moment. Then she asks, &ldquo;What is the address?&rdquo; It is the first field, and the most important. If the line breaks off now, she can at least send somebody. &ldquo;At my sister&rsquo;s.&rdquo; This is an answer, but it is not an address. She does not write it into the field. She asks again, and precisely: &ldquo;Which street, and which number?&rdquo; &ldquo;Lime Road.&rdquo; &ldquo;Which number in Lime Road?&rdquo; &ldquo;42.&rdquo; This is the repair loop. She did not say, &ldquo;Your information is incomplete.&rdquo; She said which part was missing.</p>
<p>She repeats it: &ldquo;Lime Road 42, is that right?&rdquo; The system shows three Lime Roads in the district. The form is all right. A street, a number, everything filled in. But the content is ambiguous. No schema in the world would have noticed this. A rule that only the control centre knows did: if there are several, ask for the town. &ldquo;In Northfield.&rdquo;</p>
<p>&ldquo;Is he breathing?&rdquo; Three answers are permitted: yes, no, not sure. The woman says, &ldquo;A little, I think, sort of strangely.&rdquo; Ms Oyelaran chooses &ldquo;not sure&rdquo;, and she does not write a novel into it. The next program, which decides on which vehicle goes, only knows these three. For it &ldquo;sort of strangely&rdquo; would be the same as nothing.</p>
<p>And there is a field for remarks. In it she writes, &ldquo;Caller says strange breathing. Dog in the flat.&rdquo; Here free text is allowed, because people read it, the ones in the ambulance.</p>
<p>The whole thing took 40 seconds. Now imagine the two extremes. If she had only recorded the call and passed it on, each person after her would have had to listen to it again. If she had stuck to her form rigidly and demanded a number first, before the woman was allowed to say what had happened, valuable time would have been lost. A good form has few fields, in the right order, with clear choices where a program goes on working, and one free field where a person does.</p>
<p>This is a very good picture for what you are building. The model is Ms Oyelaran: it turns a mess of words into a form. Your check is the system that says, &ldquo;There are three Lime Roads.&rdquo; And you are the one who decided which fields there are.</p>
<h3>A wrong belief</h3>
<p>&ldquo;With structured outputs I no longer have to check anything.&rdquo; You no longer have to check whether it is JSON and whether the fields are there. That is a great relief. But the guarantee is like an envelope that has been addressed correctly. It says that the letter will arrive. It says nothing about whether what is in it is true. A model that does not know the date will write one down all the same if the field demands it, and it will look very tidy.</p>
{lab('Extract invoices', 'Write a schema for an invoice: number, date, seller, items (name, qty, price) and total. Paste three invoices as text. Ask a model (or write the JSON yourself, pretending to be one) and validate. Add one business rule: total must equal the sum of qty times price.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take the last long message that somebody wrote to you in which something was arranged. Design a form for it with at most six fields: name, kind, permitted values, required or not. Fill it in with what is in the message. At which field did you have to guess? This is where your form should be allowed to say &ldquo;not known&rdquo;.</p>
<p>Then type into the animation a JSON that is right in form and still nonsense, for example a date in the past. It will get through. Write down in one sentence the rule that would have caught it, in such a way that a model could correct the mistake with it.</p>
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
