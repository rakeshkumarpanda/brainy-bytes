# Prompts 2.1: calling LLM APIs from code. Checked against the Claude API documentation and the official Python
# and TypeScript SDK guides: messages.create, messages.stream with text_stream and get_final_message, the TypeScript
# stream with content_block_delta events, usage.input_tokens and output_tokens, automatic retries of connection
# errors, 408, 409, 429 and 500 and above with exponential backoff (2 retries by default, max_retries to change it),
# the 529 overloaded error, the Message Batches API (50% price, most batches within 1 hour, at most 24 hours, up to
# 100,000 requests), prompt caching (writes 1.25x for 5 minutes, reads $0.20 per million on Opus 5.6) and model
# prices (Opus 5.6 $4 / $20, Sonnet 5.6 $2 / $10, Haiku 5.5 $0.10 / $0.50 per million tokens, prompts up to 100K
# tokens). Server sent events follow the WHATWG HTML standard.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-api')
K = Kit()

K.code('cost', r'''
# What does one call cost? Prices are dollars per million tokens (Claude API list prices)
PRICES = {
    "claude-opus-5-6":   (4.00, 20.00),
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-haiku-5-5":  (0.10, 0.50),    # for prompts up to 100K tokens
}

def cost(model, input_tokens, output_tokens, batch=False):
    pin, pout = PRICES[model]
    dollars = (input_tokens * pin + output_tokens * pout) / 1_000_000
    return dollars / 2 if batch else dollars     # the Batches API costs half

for model in PRICES:
    one = cost(model, 2_000, 500)
    print(f"{model:18s} one call ${one:.5f}   10,000 calls ${one * 10_000:8.2f}   as a batch ${cost(model, 2_000, 500, True) * 10_000:8.2f}")
''')

K.code('backoff', r'''
# Exponential backoff with jitter: wait base, 2 x base, 4 x base ... with a cap and some randomness
import random
random.seed(42)

def delays(base, retries, cap=30.0, jitter=True):
    out = []
    for attempt in range(retries):
        d = min(cap, base * 2 ** attempt)
        if jitter:
            d = random.uniform(0, d)          # "full jitter": anywhere between 0 and d
        out.append(round(d, 2))
    return out

print("no jitter :", delays(1.0, 6, jitter=False))
print("jitter    :", delays(1.0, 6))
RETRYABLE = {408, 409, 429, 500, 502, 503, 529}
for code in [200, 400, 401, 429, 529]:
    print(code, "retry" if code in RETRYABLE else ("done" if code == 200 else "stop, fix the request"))
''')

K.code('sse', r'''
# Streaming arrives as server sent events: lines that start with "event:" and "data:".
# Here is a shortened, made up stream. The SDK does this parsing for you.
import json
raw = """event: message_start
data: {"type": "message_start"}

event: content_block_delta
data: {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hello"}}

event: content_block_delta
data: {"type": "content_block_delta", "delta": {"type": "text_delta", "text": " there!"}}

event: message_stop
data: {"type": "message_stop"}"""

text = ""
for line in raw.splitlines():
    if line.startswith("data:"):
        event = json.loads(line[5:])
        if event["type"] == "content_block_delta":
            text += event["delta"]["text"]
            print("chunk:", repr(event["delta"]["text"]), "-> screen shows:", repr(text))
print("final:", text)
''')

BASIC = '''import anthropic

client = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY from the environment
message = client.messages.create(
    model="claude-sonnet-5-6",
    max_tokens=1024,
    system="You are a helpful cooking assistant.",
    messages=[{"role": "user", "content": "Give me a 3 step recipe for masala chai."}],
)
print(next(b.text for b in message.content if b.type == "text"))
print("stop reason:", message.stop_reason)
print("tokens in:", message.usage.input_tokens, "out:", message.usage.output_tokens)'''

STREAM = '''import anthropic

client = anthropic.Anthropic()
with client.messages.stream(
    model="claude-opus-5-6",
    max_tokens=64000,
    messages=[{"role": "user", "content": "Write a short story about a lost kite."}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)
    final = stream.get_final_message()
print("\\noutput tokens:", final.usage.output_tokens)'''

TS = '''import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic();          // reads ANTHROPIC_API_KEY
const stream = client.messages.stream({
  model: "claude-opus-5-6",
  max_tokens: 64000,
  messages: [{ role: "user", content: "Explain rainbows to a 7 year old." }],
});
for await (const event of stream) {
  if (event.type === "content_block_delta" && event.delta.type === "text_delta") {
    process.stdout.write(event.delta.text);
  }
}
const final = await stream.finalMessage();
console.log("\\noutput tokens:", final.usage.output_tokens);'''

ERRORS = '''import anthropic

client = anthropic.Anthropic(max_retries=4, timeout=60.0)   # default is 2 retries
try:
    msg = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=1000,
        messages=[{"role": "user", "content": "Label this review: 'Arrived broken.'"}],
    )
    print(next(b.text for b in msg.content if b.type == "text"))
except anthropic.RateLimitError as e:       # 429 after all retries
    print("Rate limited. Retry after", e.response.headers.get("retry-after"), "seconds")
except anthropic.APIStatusError as e:       # any other non 2xx status
    print("API error", e.status_code, e.message)
except anthropic.APIConnectionError:
    print("Network problem. Check the connection.")'''

BATCH = '''import anthropic
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

client = anthropic.Anthropic()
reviews = ["Loved it", "Arrived broken", "Okay for the price"]
batch = client.messages.batches.create(requests=[
    Request(custom_id=f"review-{i}",
            params=MessageCreateParamsNonStreaming(
                model="claude-haiku-5-5", max_tokens=20, thinking={"type": "disabled"},
                messages=[{"role": "user", "content": f"Label as positive, negative or mixed: {r}"}]))
    for i, r in enumerate(reviews)
])
print(batch.id, batch.processing_status)    # poll later, then read the results'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What an LLM API is', f'''
<h3>The hatch in the wall of the bakery</h3>
<p>In some villages there is a bakery without a shop. There is only a hatch in the wall, and next to it a slip of paper with fixed rules: write down what you want, how many, and your name. You push the slip in. After a while a bag comes out with a receipt. You never see the ovens. You do not know how many bakers there are. If they change all the ovens tomorrow, you notice nothing, as long as the slip of paper stays the same.</p>
<p>An API is such a hatch. API is the abbreviation for application programming interface, and it means: the fixed place and the fixed form in which one program asks another for something. For a language model your program writes a request with the name of the model, your messages and a few settings. After a few seconds the answer comes back, with a receipt on it, the number of tokens.</p>
<p>The model itself never comes to you. It would not fit either. It stands in a hall with thousands of others, and you pay for what goes in and what comes out.</p>
{wwh('An LLM API is a web service: you send messages and settings as JSON, and get the model’s reply, the stop reason and token counts back.',
     'Every chatbot, coding helper and AI feature in an app is built on calls like this. Knowing the request, the reply, the errors and the cost is the base of all LLM engineering.',
     'Install the SDK, set your API key as an environment variable, call messages.create with a model, max_tokens and messages, then read content, stop_reason and usage.')}
{table(['Part of the request', 'What it means'], [
    ['model', 'Which model to use, such as claude-sonnet-5-6.'],
    ['max_tokens', 'The most output tokens allowed. A safety stop, not a target length.'],
    ['system', 'Role and lasting rules (Prompts 1.1).'],
    ['messages', 'The conversation so far: user and assistant turns.'],
    ['stream', 'Send the reply in pieces as it is written.'],
    ['tools, output_config', 'Tools the model may call (Prompts 2.3), structured output and effort (Prompts 2.2).']])}
<h3>The six fields on the slip of paper</h3>
<p>model: which one is to work. In a restaurant this would be the choice between the snack bar and the chef.</p>
<p>max_tokens: a limit for the length. Attention, this is the most common misunderstanding. It is not a wish. The model does not know that there is this number, and it does not write in such a way that it fits. It is a pair of scissors. If you put 100 there, then after 100 tokens it is cut off, in the middle of a sentence if necessary. How long the answer should be you write in the prompt.</p>
<p>system: the notice on the wall, from the chapter on prompts.</p>
<p>messages: the conversation so far, complete, each time.</p>
<p>stream: do you want everything at once or word by word?</p>
<p>tools and output_config: for tools, for fixed forms and for the effort. The next two chapters are about these.</p>
{scene('ordering at a restaurant counter', '<p>You do not walk into the kitchen. You give your order at the counter (the request), the kitchen cooks (the model on the provider’s servers), and the food comes back with a bill (the reply and the token count). The API is the counter.</p>')}
<h3>The same slip in other bakeries</h3>
<p>OpenAI, Google and the others have hatches of their own. The slips look a little different, one says &ldquo;max_output_tokens&rdquo;, another &ldquo;contents&rdquo; instead of &ldquo;messages&rdquo;. The idea is the same everywhere. If you can do it with one, you need an afternoon for the next one. In this chapter it is Claude, with the official packages for Python and TypeScript. These packages are called SDK, a tool case that has been put together for you. They fill in the slip properly, wait, ring again if nobody opens, and give you the answer as a neat object.</p>
''', kw=['API', 'LLM API', 'Messages API', 'SDK', 'request', 'response', 'model', 'max_tokens'])

K.lesson('setup', 'Setting up: keys, SDKs and your first call', f'''
<h3>The key to the garden shed</h3>
<p>You need three things: an account, a key and the tool case. The key deserves a story.</p>
<p>A man has lent his garden shed to the whole street, and the key hangs next to it on a nail. Practical. One Monday the lawnmower is gone, and he has a bill for 40 litres of petrol. An API key is just such a key, and petrol is what it is about. Whoever has it can work at your expense. There are programs that do nothing all day but search public code for such keys. Often it takes only minutes between the upload and the first misuse.</p>
{setup('Set up the Claude SDK', [
    ['Get a key', 'Sign in to the Claude Console, open API keys and create one. Copy it once, it is shown only at creation.'],
    ['Store it (macOS, Linux)', '<code>export ANTHROPIC_API_KEY="sk-ant-..."</code> in your shell profile, or a .env file that git ignores.'],
    ['Store it (Windows PowerShell)', '<code>setx ANTHROPIC_API_KEY "sk-ant-..."</code> then open a new terminal.'],
    ['Python SDK', '<code>python -m venv .venv</code>, activate it, then <code>pip install anthropic</code>.'],
    ['TypeScript SDK', '<code>npm install @anthropic-ai/sdk</code> (Node 18 or newer).'],
    ['Check', 'Run the first call below. You should see a recipe and two token counts.']])}
<h3>Where the key belongs</h3>
{note('Never commit an API key to git. If one leaks, delete it in the console at once and make a new one. Secret scanners on GitHub look for exposed keys all the time.', 'warn')}
<p>Not in the code. Not in a screenshot. Not in a chat with a colleague. It belongs in an environment variable, a slip of paper that lies next to your program on the computer without belonging to it. It has the name ANTHROPIC_API_KEY, and the package looks there by itself. In the program there is therefore no key at all, and you can show it to anybody.</p>
<p>If you put it into a file called .env, write this name into .gitignore before you save anything for the first time. The order matters. What was once in the history stays there, even if you delete it.</p>
<p>And if it does happen: do not think about whether somebody has seen it. Switch the key off on the website and make a new one. It takes a minute. Then set a spending limit there too, 10 dollars for practising. It is the most important setting of all.</p>
{api('first_call.py', BASIC, {3: 'The SDK finds the key in the environment, so it never appears in code.', 5: 'Pick the model. Haiku is cheapest, Opus is strongest.', 6: 'A safety cap on output length.', 11: 'end_turn means finished. max_tokens means cut off.', 12: 'Token counts drive the bill.'})}
<h3>The first call, line by line</h3>
<p>A client is created. No key is mentioned, it is found by itself. Then the slip: the model, the scissors at 1,024, the role of a cooking helper, and one message, a recipe for tea in three steps.</p>
<p>What comes back is not simply a text but an object with several compartments. In content lies a list. With the newer models a compartment with thinking may come first, and then the text. So the program looks for the first compartment that is called &ldquo;text&rdquo; and prints it.</p>
<p>stop_reason says why it stopped. &ldquo;end_turn&rdquo;: I was finished. &ldquo;max_tokens&rdquo;: the scissors came. Always look at it. A contract that has been cut off after two thirds looks, at a quick glance, like a finished one.</p>
<p>And usage is the receipt. So many in, so many out. In the first weeks have it printed every time. You will get a feeling for what is expensive.</p>
''', kw=['API key', 'environment variable', 'ANTHROPIC_API_KEY', 'pip install anthropic', 'npm install', 'SDK setup', 'stop_reason', 'usage'])

K.lesson('stream', 'Streaming: show words as they are written', f'''
<h3>The letter and the telephone call</h3>
<p>You ask your brother how to repair the washing machine. He can write you a letter. It arrives after three days, and everything is in it. Or he rings you. The telling takes just as long as the writing. But after two seconds you know the first thing: &ldquo;Pull the plug out first.&rdquo;</p>
<p>It is the same with long answers. The model needs perhaps 12 seconds. If you wait until everything is ready, somebody looks at an empty screen for 12 seconds and thinks that it has broken. If you send on each word straight away, the first one is there after half a second, and people read along.</p>
{fx('Time to first token', 'perceived wait = time to first token, not total time', 'Streaming lets the first words appear in well under a second even when the whole answer takes ten.')}
{run('sse')}
<h3>What comes through the line</h3>
<p>Technically it is called server sent events. The connection stays open, and the other side writes small blocks into it, again and again. Each has two lines: what kind of event it is, and the contents.</p>
<p>First comes &ldquo;the message begins&rdquo;, with the number of tokens that you have sent. Then piece by piece the text. Then &ldquo;the message is finished&rdquo;, with the reason. The program takes the pieces out and puts them together.</p>
<p>You will hardly ever write this yourself. But it is good to have seen it once, for the day when something gets stuck. Often it is a server in between which collects everything and passes it on in one go at the end. Then your program is right, and it is still not streaming.</p>
{api('stream.py', STREAM, {4: 'messages.stream opens a streaming request.', 9: 'text_stream gives just the text pieces.', 11: 'After the stream ends, get the full message with usage.'})}
<h3>In Python</h3>
<p>stream opens the connection, and text_stream gives out only the pieces of text. The loop prints each one immediately, without a new line. At the end get_final_message fetches the complete message, with the receipt.</p>
<p>max_tokens is set to 64,000 here. With such lengths streaming is not a luxury any more. An ordinary connection on which nothing happens for ten minutes gets cut by some device along the way.</p>
{api('stream.ts', TS, {1: 'The official TypeScript SDK.', 9: 'Each text piece arrives as a content_block_delta event.', 13: 'finalMessage waits for the end and returns the full reply.'}, lang='typescript')}
<h3>In TypeScript</h3>
<p>It is the same thought. Here you see the events directly: each content_block_delta with a text_delta is a small piece. finalMessage waits for the end.</p>
<h3>When not to stream</h3>
<p>If a program is reading and not a person. A nightly job that sorts 5,000 letters gains nothing from it. It is also awkward if you want to check the answer before somebody sees it. What has been shown cannot be taken back. In a chat for children you should rather wait, check, and only then show it.</p>
''', kw=['streaming', 'server sent events', 'SSE', 'text_stream', 'time to first token', 'TypeScript SDK', 'finalMessage'])

K.lesson('errors', 'Errors, rate limits and retries', f'''
<h3>Ringing at a doctor&rsquo;s surgery on Monday morning</h3>
<p>At eight o&rsquo;clock everybody rings. Engaged. What do you do? If you press redial every second, you make it worse, and so do the other 40 who are doing just that. If you wait a minute, then two, then five, you will get through.</p>
<p>But if a voice says, &ldquo;This number does not exist&rdquo;, then you do not need to wait. You can ring a hundred times. You have the wrong number.</p>
<p>These are the two kinds of errors. The first kind goes away by itself. 429: too many requests from you. 529: the service is overloaded right now. 500 and above: something has stumbled there. The second kind is your own fault. 400: the slip is filled in wrongly. 401: wrong key. Here repeating is senseless.</p>
{viz('garetry')}
<h3>The animation</h3>
<p>The codes are 429, 529, 200. The first attempt: &ldquo;too many&rdquo;. Wait one second. The second: &ldquo;overloaded&rdquo;. Wait two seconds. The third: it works. Altogether three seconds have passed, and the user has only noticed that it took a little longer.</p>
<p>Try &ldquo;401 200&rdquo; as well. The client stops at once, although the second attempt would have succeeded here. That is right. It cannot know this, and with a wrong key it would never be so in reality.</p>
{run('backoff')}
<h3>Waiting longer and longer, and not all at once</h3>
<p>Without chance the waiting times are 1, 2, 4, 8, 16, 30. Doubled each time, but never more than 30.</p>
<p>In the second line there is chance in it: 0.64, 0.05, 1.1, 1.79, 11.78, 20.3. Each time a random number between zero and the upper limit is taken. Why? Imagine that a server is gone for a moment and 1,000 programs notice it at the same time. All of them wait precisely one second. After precisely one second all 1,000 come at once, and it falls over again. With chance they arrive spread out. This little bit of disorder is called jitter.</p>
<p>Below that there is the list: 200 done, 400 and 401 stop, 429 and 529 repeat.</p>
{api('errors.py', ERRORS, {3: 'Raise the retry count and set a timeout for this client.', 10: 'Still rate limited after retries: read the retry-after header.', 12: 'Other errors carry the status code and a message.', 14: 'The network itself failed.'})}
<h3>What the package does by itself</h3>
<p>The good news: you need to write none of this. The official packages repeat twice by themselves. In the example this is set to four, and a time limit of 60 seconds is set. You only have to decide what happens if it still does not work. Tell the user something honest. &ldquo;It is very busy right now, please try again in a minute&rdquo; is better than an empty field.</p>
<p>And watch out that you do not build a second loop round it. Three attempts of yours times three of the package are nine, and all of a sudden a small fault at the other end becomes a large bill at yours.</p>
''', kw=['rate limit', '429', '529 overloaded', 'retries', 'exponential backoff', 'jitter', 'max_retries', 'timeout', 'error handling'])

K.lesson('cost', 'Cost, batches and caching', f'''
<h3>The bill of the telephone from the past</h3>
<p>In the past there was a pair of scales next to the telephone in some families: long distance calls only after six, and please keep it short. The minutes were counted, and at the end of the month the paper came. With the API it is like this again. You pay for each token, one price for what goes in, and a higher one for what comes out. Mostly five times as high.</p>
{fx('Cost of one call', 'cost = (input tokens &times; input price + output tokens &times; output price) / 1,000,000', 'Prices are per million tokens. Batches halve the cost. Cached input is read at a much lower rate.', key=True)}
{run('cost')}
<h3>Ten thousand calls</h3>
<p>In the program one call has 2,000 tokens in and 500 out. Let us check the first line. Opus costs 4 dollars per million in and 20 out. So 2,000 × 4 + 500 × 20 = 8,000 + 10,000 = 18,000, divided by a million: 0.018 dollars. Nearly two cents. Ten thousand of them: 180 dollars.</p>
<p>Sonnet: exactly half, 90. Haiku: 4.50.</p>
<p>Look closely at the addition. In has four times as many tokens as out, and yet out makes up more than half of the bill. This is why &ldquo;Answer briefly&rdquo; is not only a question of style but also of money. And with models that think first, the thinking counts as out.</p>
{table(['Model id', 'Input $ per M tokens', 'Output $ per M tokens', 'Good for'], [
    ['claude-opus-5-6', '4', '20', 'Hard reasoning, long agentic work'],
    ['claude-sonnet-5-6', '2', '10', 'Strong everyday model'],
    ['claude-haiku-5-5', '0.10', '0.50', 'High volume, fast tasks (prompts up to 100K tokens)']])}
<h3>Three levers</h3>
<p>The first: take the smallest model that passes your test. For the question &ldquo;Complaint or praise?&rdquo; the small one is nearly always enough. 4.50 instead of 180.</p>
<p>The second: are you in a hurry? If the results are needed only tomorrow morning, hand the work in as a batch. It costs half. Most are ready within an hour, and it never takes more than 24. This is the night rate from the past.</p>
<p>The third: prompt caching. If you send the same long text again and again, for example a manual of 30,000 tokens with each question, then it can stay lying ready. Putting it there costs a quarter more than normal, once. Each further reading then costs only a small fraction, with the large models about a twentieth. With 100 questions about the same manual this is the biggest saving there is.</p>
{api('batch.py', BATCH, {7: 'One request per item, each with a custom_id to match results later.', 10: 'A one word label needs no thinking, so it is switched off. With it on, 20 tokens would be used up before the answer.', 13: 'Poll the batch until it ends, then fetch the results.'})}
<h3>Handing in a batch</h3>
<p>Each task gets a name of its own, &ldquo;review-0&rdquo;, &ldquo;review-1&rdquo;. It is needed, since the results do not have to come back in the same order. Look also at the line with the switched off thinking. Here only one word is wanted as the answer, and max_tokens is 20. If the model began to think first, the 20 would be used up before the word came. For such tiny tasks one switches it off, and Haiku allows this.</p>
{note('Prices change. Always check the provider’s pricing page before you estimate a budget.', 'tip')}
''', kw=['pricing', 'cost', 'tokens', 'Message Batches API', 'batch', 'prompt caching', 'cache_control', 'model choice'])

K.lesson('providers', 'Other providers and gateways', f'''
<h3>Several bakeries, one breakfast table</h3>
<p>A café that has only one bakery has a problem on the day when the oven is broken there. The sensible ones have a second one, whose number hangs next to the telephone. And for some rolls the second one is even better.</p>
<p>It is the same with models. Many companies use two or three. And some bake for themselves, with open models on their own computers.</p>
{stack([
    ['Anthropic Claude API', 'Messages API for the Claude models, official SDKs in many languages', 'Strong reasoning, coding and agent work'],
    ['OpenAI API', 'API for the GPT models', 'When you need OpenAI models'],
    ['Google Gemini API', 'API for the Gemini models', 'When you need Google models'],
    ['Cloud platforms', 'Bedrock, Vertex AI and Foundry host several model families', 'Company cloud rules, billing and data location'],
    ['LiteLLM and similar', 'One interface over many providers', 'Switching or comparing providers'],
    ['Ollama, vLLM', 'Run open models locally or on your own servers', 'Privacy, offline use, full control']])}
<h3>Reading the list</h3>
<p>The first three are the bakeries themselves. You go to them directly and get new things first.</p>
<p>The cloud platforms are the supermarket. There you find the rolls of several bakeries on one shelf, and it all goes on one bill. For a company that already has everything at Amazon, Google or Microsoft this is often decisive, because of the contracts and because it is settled in which country the data lies.</p>
<p>LiteLLM and similar things are a waiter who takes your order and passes it on to whichever bakery you want. You write one form, and it is translated. Good for comparing and for switching over.</p>
<p>Ollama and vLLM are your own oven. Nobody else sees the dough. But you have to heat it yourself.</p>
{see('mlops', 'mlops-serving', 'Model serving in MLOps', 'How models are deployed behind APIs, scaled and monitored.')}
<h3>Do not build too much too early</h3>
<p>It is tempting to build a waiter of your own on the first day, &ldquo;so that we can change at any time&rdquo;. Mostly this is a waste. The bakeries are different in what they are good at, and a common form only knows what all of them can do. It is more sensible to put all calls in one single file of your program. If you do want to change one day, you will only have to look there. And what you really need for changing is something different: a list of test questions, so that you can see whether the other one is any good.</p>
''', kw=['providers', 'OpenAI', 'Gemini', 'Bedrock', 'Vertex AI', 'LiteLLM', 'gateway', 'Ollama', 'vLLM'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Keep the key secret, install the SDK, send messages and print the reply.</p>',
    '<p>Streaming, stop reasons, token usage, and catching errors by type.</p>',
    '<p>Retries with backoff and jitter, timeouts, batches for offline jobs, prompt caching, and logging cost per feature.</p>',
    '<p>Rate limit budgets, queueing, model routing and fallbacks, async clients for high concurrency, and cost and latency monitoring in production.</p>')}
{grow('Make your first API call.', 'Stream, handle errors and count tokens.', 'Run reliable, cheap LLM calls at scale.')}
<h3>A second example: the translation office of Mr Benedetti</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Benedetti has a small translation office in Trieste, with three employees and a cat. In January his nephew says, &ldquo;Uncle, we ought to have the drafts made by a model.&rdquo; The nephew builds something in an afternoon. It works at once. In February the bill comes.</p>
<p>They look at it together. 412 euros. &ldquo;For what?&rdquo; The nephew looks through it. Each morning they had sent the whole glossary of the shipping company along, 180 pages, with every single letter. With &ldquo;Dear Sir or Madam&rdquo; as well. &ldquo;It is as if I sent the whole dictionary along by post with every postcard,&rdquo; says Mr Benedetti. The glossary now stays lying ready. In March it is 96.</p>
<p>One of the employees, Lucia, notices something else. The catalogues of the furniture company never have to be finished before the next day. &ldquo;Why are we paying the express rate?&rdquo; From then on they hand them in as a bundle at six in the evening. Half price.</p>
<p>On a Tuesday in April nothing works. &ldquo;Error,&rdquo; it says on the screen, and nothing else. The nephew has written a loop that tries again at once, over and over. In the log there are 11,000 attempts in an hour. &ldquo;If somebody rings me 11,000 times, I pull the plug out,&rdquo; says Mr Benedetti. Now the program waits, one second, two, four, and after five attempts it says, &ldquo;There is a lot going on there. I will try again at half past two. You can carry on by hand until then.&rdquo;</p>
<p>The next fault is a quiet one. A customer calls. In the contract for the crane the last two paragraphs are missing. Mr Benedetti turns pale. The draft had been cut off since it was longer than allowed, and the program had not said anything. The text ended with a full stop by chance. Lucia writes a single line: if the reason for stopping is not &ldquo;finished&rdquo;, the page turns red.</p>
<p>In May they are on the train, and the nephew shows his program to a friend. She looks at it for five seconds. &ldquo;Is that your key there?&rdquo; It had been in the code since January, and the code had been lying openly on the internet since March. Nothing had happened. He switched it off while they were still in the tunnel.</p>
<p>Today there is a slip of paper on the wall over the cat&rsquo;s basket. Reading it takes ten seconds: &ldquo;Look at the receipt. Look at why it stopped. No key in the code. If it is not urgent, then at night.&rdquo; The cat has a key of her own. It opens the flap.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I set max_tokens low, so the answers will be short.&rdquo; The answers do not get short. They get cut off. The model does not know the limit and writes as it always does, until the scissors come. If you want three sentences, write &ldquo;three sentences&rdquo; in the prompt. Set max_tokens generously, with a model that thinks even very generously, and regard it as what it is: a fuse against the case that something runs away.</p>
{lab('Build a tiny command line chat', 'Write a Python script that loops: read a line from the user, append it to a messages list, stream the reply, append the reply as an assistant turn. Print the input and output tokens after each turn and watch the input grow as the history gets longer.')}
''', kw=['beginner', 'expert', 'fallbacks', 'routing', 'async', 'monitoring'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a pen and a receipt. You want to have 3,000 letters from customers sorted each month. Each has 400 tokens, your instruction has 600, and the answer is 10 tokens long. Work out what this costs per month with Opus and what with Haiku. Then calculate again with the batch price. You should get 12.60 and 0.32 dollars, and then half of that.</p>
<p>Then answer for yourself whether the thinking about the choice of model was worth it here. And at what number of letters it would be.</p>
{recap([
    '<b>Request</b>: model, max_tokens, system, messages. <b>Reply</b>: content blocks, stop_reason, usage.',
    '<b>Keys</b> live in ANTHROPIC_API_KEY, never in code or git.',
    '<b>Streaming</b> uses server sent events. The first words arrive sooner.',
    '<b>Errors</b>: retry 408, 409, 429, 5xx and 529 with exponential backoff and jitter. Stop on 400 and 401.',
    '<b>Cost</b> per million tokens. Smallest model that passes, batches at half price, prompt caching for shared prefixes.'],
    'Prompts 2.2: structured output with JSON schemas, Pydantic and Zod.')}
{files('Two tasks: build a backoff schedule and estimate the cost of a job.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Where should your API key live?', ['In the code', 'In an environment variable or secret store', 'In a public README', 'In the prompt'], 1, 'Secret.', 'The SDK reads ANTHROPIC_API_KEY itself.')
K.quiz('e', 'What does max_tokens set?', ['The exact length of the answer', 'The most output tokens allowed', 'The input size', 'The price'], 1, 'A cap.', 'It is a safety stop, not a target.')
K.quiz('e', 'Why stream a reply?', ['It is cheaper', 'The first words appear sooner', 'It uses fewer tokens', 'It is required'], 1, 'Perceived speed.', 'Total time is similar but people see text at once.')
K.quiz('m', 'stop_reason is max_tokens. What happened?', ['The model finished normally', 'The answer was cut off at the token cap', 'A tool was called', 'An error'], 1, 'Cut off.', 'Raise max_tokens or ask for shorter output.')
K.quiz('m', 'Which status should NOT be retried?', ['429', '529', '401', '500'], 2, 'Wrong key.', 'Waiting will not fix a bad key.')
K.quiz('m', 'Why add jitter to backoff?', ['To slow everyone down', 'So many clients do not retry at the same instant', 'To save tokens', 'It is decoration'], 1, 'Spread out.', 'Synchronised retries cause another spike.')
K.quiz('m', 'How much does the Message Batches API cost compared with normal calls?', ['The same', 'Half', 'Double', 'Free'], 1, 'Discount.', '50% on all token usage, results within 24 hours.')
K.quiz('h', 'How many times do the Claude SDKs retry by default?', ['0', '2', '5', 'Forever'], 1, 'Default.', 'Change it with max_retries.')
K.quiz('h', 'Prompt caching helps most when', ['Every prompt is different', 'Many calls share a long identical prefix', 'Outputs are long', 'You use streaming'], 1, 'Shared prefix.', 'Cache reads cost a fraction of normal input.')
K.quiz('h', 'Streaming works over which web standard?', ['FTP', 'Server sent events', 'SMTP', 'WebRTC'], 1, 'event: and data: lines.', 'The server keeps the connection open and writes events.')
K.quiz('x', 'Your nightly job labels 1 million reviews and nobody waits for it. Cheapest sound plan?', ['Opus with streaming', 'The smallest model that passes your test set, sent through the Batches API', 'One request per second forever', 'Fine tune at once'], 1, 'Cheap and async.', 'Small model plus half price batches.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A call uses 2,000 input tokens on Sonnet 5.6 at 2 dollars per million. Input cost in dollars?', '0.004', 'Tokens times price.', ['2,000 &times; 2.', '= 4,000.', eq('4,000 / 1,000,000 = 0.004 dollars')], check=0.004)
K.calc('e', 'Backoff starts at 1 second and doubles. Wait before the 4th retry (no jitter)?', '8', '1, 2, 4, 8.', ['Retry 1 waits 1.', 'Retry 2 waits 2, retry 3 waits 4.', eq('retry 4 waits 8 seconds')], check=8)
K.calc('m', 'Total waiting time for 4 retries at 1, 2, 4 and 8 seconds?', '15', 'Add.', ['1 + 2 = 3.', '3 + 4 + 8 = 15.', eq('15 seconds')], check=15)
K.calc('m', 'One call: 2,000 input and 500 output tokens on Opus 5.6 (4 and 20 dollars per million). Cost in dollars?', '0.018', 'Input plus output.', ['Input: 2,000 &times; 4 / 10<sup>6</sup> = 0.008.', 'Output: 500 &times; 20 / 10<sup>6</sup> = 0.010.', eq('0.018 dollars')], check=0.018)
K.calc('h', 'The same call on Haiku 5.5 (0.10 and 0.50 dollars per million) for 10,000 calls, sent as a batch (half price). Total dollars?', '2.25', 'One call, times 10,000, halved.', ['One call: (2,000 &times; 0.10 + 500 &times; 0.50) / 10<sup>6</sup> = 0.00045.', 'Times 10,000 = 4.50.', eq('Half for batch: 2.25 dollars')], check=2.25)
K.calc('h', 'A 10,000 token system prompt is reused on 100 calls to Opus 5.6. Uncached it costs 4 dollars per million each time. Cached: one write at 1.25 times, then 99 reads at 0.20 dollars per million. Dollars saved? Give 3 decimals.', '3.752', 'Compare totals.', ['Uncached: 100 &times; 10,000 &times; 4 / 10<sup>6</sup> = 4.000.', 'Cached: write 10,000 &times; 5 / 10<sup>6</sup> = 0.050, reads 99 &times; 10,000 &times; 0.20 / 10<sup>6</sup> = 0.198, total 0.248.', eq('4.000 &minus; 0.248 = 3.752 dollars')], check=3.752)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('backoff', 'e', 'Backoff schedule',
         '<p>Write <code>backoff(base, retries, cap)</code>. Return a list of the waits before each retry: base, 2 &times; base, 4 &times; base and so on, each capped at cap. No jitter.</p>',
         '''
def backoff(base, retries, cap):
    # your code here
    pass
''', [('backoff(1, 4, 30)', [1, 2, 4, 8]), ('backoff(0.5, 3, 30)', [0.5, 1.0, 2.0]), ('backoff(2, 6, 20)', [2, 4, 8, 16, 20, 20]), ('backoff(1, 0, 10)', [])],
         '''
def backoff(base, retries, cap):
    return [min(cap, base * 2 ** i) for i in range(retries)]
''', 'A list comprehension over range(retries) with min for the cap.', '<p>The SDK uses the same idea with jitter added.</p>')
K.assign('job', 'm', 'Estimate a job’s cost',
         '<p>Write <code>job_cost(calls, input_tokens, output_tokens, price_in, price_out, batch)</code>. Prices are dollars per million tokens. Each call uses the given tokens. If batch is True, halve the total. Return the total rounded to 4 decimals.</p>',
         '''
def job_cost(calls, input_tokens, output_tokens, price_in, price_out, batch):
    # your code here
    pass
''', [('job_cost(1, 2000, 500, 4, 20, False)', 0.018), ('job_cost(10000, 2000, 500, 0.1, 0.5, True)', 2.25), ('job_cost(100, 1000, 1000, 2, 10, False)', 1.2)],
         '''
def job_cost(calls, input_tokens, output_tokens, price_in, price_out, batch):
    one = (input_tokens * price_in + output_tokens * price_out) / 1_000_000
    total = one * calls
    if batch:
        total /= 2
    return round(total, 4)
''', 'Cost of one call, times calls, halve for batch, then round.', '<p>Teams run this sum before launching any large job.</p>')

K.must('Request and reply', 'model, max_tokens, system, messages in. content, stop_reason (end_turn, max_tokens, tool_use), usage out.')
K.must('Keys', 'ANTHROPIC_API_KEY in the environment or a secret store. Never in code or git. Rotate if leaked.')
K.must('Streaming', 'Server sent events. text_stream in Python, content_block_delta events in TypeScript. Faster first words, avoids timeouts on long output.')
K.must('Retries', 'Retry 408, 409, 429, 5xx, 529 with exponential backoff and jitter. Stop on 400 and 401. SDK default: 2 retries.')
K.must('Cost', 'Opus 5.6 $4 / $20, Sonnet 5.6 $2 / $10, Haiku 5.5 $0.10 / $0.50 per M tokens. Batches half price (within 24 h). Caching for shared prefixes.')

T = K.topic(
    slug='ga-api', topic='ga-api', step=(2, 'Using models from code', 'ga-p2', 'Calling LLM APIs from Python and TypeScript, structured output and tool calling with the real SDKs.', 'Prompts and APIs'),
    title='LLM APIs: calling models from code', short='LLM APIs', badge='2.1', minutes=55,
    lead='The request and the reply, API keys and SDK setup, your first call in Python, streaming in Python and TypeScript, errors and retries with backoff you can play with, and cost with batches and caching.',
    desc='LLM API, Messages API, SDK, API key, environment variable, messages.create, max_tokens, stop_reason, usage, streaming, server sent events, rate limit, 429, 529, retries, exponential backoff, jitter, cost, Message Batches API, prompt caching, providers, LiteLLM',
    summary='Calling LLM APIs from Python and TypeScript with streaming, retries, cost control, batches and caching.',
    keywords=['LLM API', 'streaming', 'retries', 'exponential backoff', 'Batches API', 'prompt caching'],
    recap='<p>Keep the key secret, read stop_reason and usage, stream long replies, retry only short lived errors with backoff, and control cost with the right model, batches and caching.</p>',
    added='2026-12-02')
