# Prompts 2.1: calling LLM APIs from code. Checked against the Claude API documentation and the official Python
# and TypeScript SDK guides: messages.create, messages.stream with text_stream and get_final_message, the TypeScript
# stream with content_block_delta events, usage.input_tokens and output_tokens, automatic retries of connection
# errors, 408, 409, 429 and 500 and above with exponential backoff (2 retries by default, max_retries to change it),
# the 529 overloaded error, the Message Batches API (50% price, most batches within 1 hour, at most 24 hours, up to
# 100,000 requests), prompt caching (writes 1.25x for 5 minutes, reads $0.20 per million on Opus 5.5) and model
# prices (Opus 5.5 $4 / $20, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50 per million tokens, prompts up to 100K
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
    "claude-opus-5-5":   (4.00, 20.00),
    "claude-sonnet-5-5": (2.00, 10.00),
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
    model="claude-sonnet-5-5",
    max_tokens=1024,
    system="You are a helpful cooking assistant.",
    messages=[{"role": "user", "content": "Give me a 3 step recipe for masala chai."}],
)
print(message.content[0].text)
print("stop reason:", message.stop_reason)
print("tokens in:", message.usage.input_tokens, "out:", message.usage.output_tokens)'''

STREAM = '''import anthropic

client = anthropic.Anthropic()
with client.messages.stream(
    model="claude-opus-5-5",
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
  model: "claude-opus-5-5",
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
        max_tokens=200,
        messages=[{"role": "user", "content": "Label this review: 'Arrived broken.'"}],
    )
    print(msg.content[0].text)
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
                model="claude-haiku-5-5", max_tokens=20,
                messages=[{"role": "user", "content": f"Label as positive, negative or mixed: {r}"}]))
    for i, r in enumerate(reviews)
])
print(batch.id, batch.processing_status)    # poll later, then read the results'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What an LLM API is', f'''
{talk('An API is a doorway that lets your program talk to another program over the internet. With an LLM API your code sends a request with the model name, your messages and a few settings, and gets back the model’s reply as data. You never download the model. The company runs it on their servers and charges you for the tokens you send and receive. All the big providers work in a similar way: Anthropic’s Messages API for Claude, OpenAI’s API for GPT models and Google’s Gemini API. Once you understand one, the others feel familiar. This chapter uses the official Claude SDKs in Python and TypeScript, because SDKs handle the boring parts such as retries, streaming and typed errors.')}
{wwh('An LLM API is a web service: you send messages and settings as JSON, and get the model’s reply, the stop reason and token counts back.',
     'Every chatbot, coding helper and AI feature in an app is built on calls like this. Knowing the request, the reply, the errors and the cost is the base of all LLM engineering.',
     'Install the SDK, set your API key as an environment variable, call messages.create with a model, max_tokens and messages, then read content, stop_reason and usage.')}
{table(['Part of the request', 'What it means'], [
    ['model', 'Which model to use, such as claude-sonnet-5-5.'],
    ['max_tokens', 'The most output tokens allowed. A safety stop, not a target length.'],
    ['system', 'Role and lasting rules (Prompts 1.1).'],
    ['messages', 'The conversation so far: user and assistant turns.'],
    ['stream', 'Send the reply in pieces as it is written.'],
    ['tools, output_config', 'Tools the model may call (Prompts 2.3), structured output and effort (Prompts 2.2).']])}
{scene('ordering at a restaurant counter', '<p>You do not walk into the kitchen. You give your order at the counter (the request), the kitchen cooks (the model on the provider’s servers), and the food comes back with a bill (the reply and the token count). The API is the counter.</p>')}
''', kw=['API', 'LLM API', 'Messages API', 'SDK', 'request', 'response', 'model', 'max_tokens'])

K.lesson('setup', 'Setting up: keys, SDKs and your first call', f'''
{talk('Before writing code you need three things: an account with the provider, an API key, and the SDK for your language. The key is a secret password for your account. Anyone who has it can spend your money, so never paste it into code or share it in a screenshot. Store it in an environment variable called ANTHROPIC_API_KEY, which the SDK reads by itself. Then install the SDK with pip for Python or npm for TypeScript. The first call below asks for a short recipe and prints the reply, the stop reason and the token counts. If stop_reason is max_tokens, the answer was cut off and you should allow more tokens.')}
{setup('Set up the Claude SDK', [
    ['Get a key', 'Sign in to the Claude Console, open API keys and create one. Copy it once, it is shown only at creation.'],
    ['Store it (macOS, Linux)', '<code>export ANTHROPIC_API_KEY="sk-ant-..."</code> in your shell profile, or a .env file that git ignores.'],
    ['Store it (Windows PowerShell)', '<code>setx ANTHROPIC_API_KEY "sk-ant-..."</code> then open a new terminal.'],
    ['Python SDK', '<code>python -m venv .venv</code>, activate it, then <code>pip install anthropic</code>.'],
    ['TypeScript SDK', '<code>npm install @anthropic-ai/sdk</code> (Node 18 or newer).'],
    ['Check', 'Run the first call below. You should see a recipe and two token counts.']])}
{api('first_call.py', BASIC, {3: 'The SDK finds the key in the environment, so it never appears in code.', 5: 'Pick the model. Haiku is cheapest, Opus is strongest.', 6: 'A safety cap on output length.', 11: 'end_turn means finished. max_tokens means cut off.', 12: 'Token counts drive the bill.'})}
{note('Never commit an API key to git. If one leaks, delete it in the console at once and make a new one. Secret scanners on GitHub look for exposed keys all the time.', 'warn')}
''', kw=['API key', 'environment variable', 'ANTHROPIC_API_KEY', 'pip install anthropic', 'npm install', 'SDK setup', 'stop_reason', 'usage'])

K.lesson('stream', 'Streaming: show words as they are written', f'''
{talk('A long answer can take many seconds. Waiting for all of it feels slow, so chat apps stream: the server sends small pieces as soon as each is ready, and the screen fills in word by word. Under the hood this uses server sent events, a simple web standard where the server keeps the connection open and writes lines starting with event and data. The SDK reads those lines for you and gives you the text pieces. Streaming does not make the total answer faster, but people see the first words much sooner, which is what feels fast. For very long outputs, streaming also avoids request timeouts. The program below parses a short made up stream so you can see what the SDK does inside.')}
{run('sse')}
{api('stream.py', STREAM, {4: 'messages.stream opens a streaming request.', 9: 'text_stream gives just the text pieces.', 11: 'After the stream ends, get the full message with usage.'})}
{api('stream.ts', TS, {1: 'The official TypeScript SDK.', 9: 'Each text piece arrives as a content_block_delta event.', 13: 'finalMessage waits for the end and returns the full reply.'}, lang='typescript')}
{fx('Time to first token', 'perceived wait = time to first token, not total time', 'Streaming lets the first words appear in well under a second even when the whole answer takes ten.')}
''', kw=['streaming', 'server sent events', 'SSE', 'text_stream', 'time to first token', 'TypeScript SDK', 'finalMessage'])

K.lesson('errors', 'Errors, rate limits and retries', f'''
{talk('Calls over the internet sometimes fail. Some failures are short lived: too many requests at once (status 429), a busy service (529 overloaded on the Claude API) or an error inside the server (500 and above). Waiting a moment and trying again usually works. Other failures are your fault and a retry cannot help: 400 means the request is malformed, and 401 means the key is wrong. The safe pattern is exponential backoff: wait 1 second, then 2, then 4, with a little randomness called jitter so that thousands of clients do not all retry at the same instant. The Claude SDKs already retry connection errors, 408, 409, 429 and 500 and above twice by default. Play with the animation to see which codes get retried.')}
{viz('garetry')}
{run('backoff')}
{api('errors.py', ERRORS, {3: 'Raise the retry count and set a timeout for this client.', 10: 'Still rate limited after retries: read the retry-after header.', 12: 'Other errors carry the status code and a message.', 14: 'The network itself failed.'})}
''', kw=['rate limit', '429', '529 overloaded', 'retries', 'exponential backoff', 'jitter', 'max_retries', 'timeout', 'error handling'])

K.lesson('cost', 'Cost, batches and caching', f'''
{talk('You pay per token, with separate prices for input and output. Output tokens cost about five times more on the current Claude models. Three habits keep bills small. First, pick the smallest model that passes your tests. Haiku costs forty times less than Opus for input. Second, if results can wait, use the Message Batches API: it costs half, and most batches finish within an hour, with a maximum of 24 hours. Third, use prompt caching when many calls share a long prefix such as a big system prompt or a document. The first call writes the cache at a small extra charge, and later calls read it at a fraction of the normal input price. The program compares models for ten thousand calls.')}
{run('cost')}
{fx('Cost of one call', 'cost = (input tokens &times; input price + output tokens &times; output price) / 1,000,000', 'Prices are per million tokens. Batches halve the cost. Cached input is read at a much lower rate.', key=True)}
{table(['Model id', 'Input $ per M tokens', 'Output $ per M tokens', 'Good for'], [
    ['claude-opus-5-5', '4', '20', 'Hard reasoning, long agentic work'],
    ['claude-sonnet-5-5', '2', '10', 'Strong everyday model'],
    ['claude-haiku-5-5', '0.10', '0.50', 'High volume, fast tasks (prompts up to 100K tokens)']])}
{api('batch.py', BATCH, {7: 'One request per item, each with a custom_id to match results later.', 13: 'Poll the batch until it ends, then fetch the results.'})}
{note('Prices change. Always check the provider’s pricing page before you estimate a budget.', 'tip')}
''', kw=['pricing', 'cost', 'tokens', 'Message Batches API', 'batch', 'prompt caching', 'cache_control', 'model choice'])

K.lesson('providers', 'Other providers and gateways', f'''
{talk('Many teams use more than one provider, or run open models themselves. The request shapes differ a little, but the ideas are the same: messages in, text and usage out. You can reach Claude through Anthropic’s own API and also through cloud platforms such as Amazon Bedrock, Google Cloud Vertex AI and Microsoft Foundry. Gateways and wrappers such as LiteLLM give one interface to many providers. Open models such as Llama, Mistral and Qwen can run on your own computer with Ollama or on servers with vLLM, which the Fine tuning section covers.')}
{stack([
    ['Anthropic Claude API', 'Messages API for the Claude models, official SDKs in many languages', 'Strong reasoning, coding and agent work'],
    ['OpenAI API', 'API for the GPT models', 'When you need OpenAI models'],
    ['Google Gemini API', 'API for the Gemini models', 'When you need Google models'],
    ['Cloud platforms', 'Bedrock, Vertex AI and Foundry host several model families', 'Company cloud rules, billing and data location'],
    ['LiteLLM and similar', 'One interface over many providers', 'Switching or comparing providers'],
    ['Ollama, vLLM', 'Run open models locally or on your own servers', 'Privacy, offline use, full control']])}
{see('mlops', 'mlops-serving', 'Model serving in MLOps', 'How models are deployed behind APIs, scaled and monitored.')}
''', kw=['providers', 'OpenAI', 'Gemini', 'Bedrock', 'Vertex AI', 'LiteLLM', 'gateway', 'Ollama', 'vLLM'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner makes a first call and reads the reply. A student streams, handles errors and watches token counts. A professional adds retries with backoff, timeouts, logging of usage and cost, batches and caching. An expert designs for scale: rate limit budgets across teams, fallbacks between models, cost dashboards and load tests.')}
{ladder(
    '<p>Keep the key secret, install the SDK, send messages and print the reply.</p>',
    '<p>Streaming, stop reasons, token usage, and catching errors by type.</p>',
    '<p>Retries with backoff and jitter, timeouts, batches for offline jobs, prompt caching, and logging cost per feature.</p>',
    '<p>Rate limit budgets, queueing, model routing and fallbacks, async clients for high concurrency, and cost and latency monitoring in production.</p>')}
{grow('Make your first API call.', 'Stream, handle errors and count tokens.', 'Run reliable, cheap LLM calls at scale.')}
{lab('Build a tiny command line chat', 'Write a Python script that loops: read a line from the user, append it to a messages list, stream the reply, append the reply as an assistant turn. Print the input and output tokens after each turn and watch the input grow as the history gets longer.')}
''', kw=['beginner', 'expert', 'fallbacks', 'routing', 'async', 'monitoring'])

K.lesson('recap', 'Chapter summary', f'''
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
K.calc('e', 'A call uses 2,000 input tokens on Sonnet 5.5 at 2 dollars per million. Input cost in dollars?', '0.004', 'Tokens times price.', ['2,000 &times; 2.', '= 4,000.', eq('4,000 / 1,000,000 = 0.004 dollars')], check=0.004)
K.calc('e', 'Backoff starts at 1 second and doubles. Wait before the 4th retry (no jitter)?', '8', '1, 2, 4, 8.', ['Retry 1 waits 1.', 'Retry 2 waits 2, retry 3 waits 4.', eq('retry 4 waits 8 seconds')], check=8)
K.calc('m', 'Total waiting time for 4 retries at 1, 2, 4 and 8 seconds?', '15', 'Add.', ['1 + 2 = 3.', '3 + 4 + 8 = 15.', eq('15 seconds')], check=15)
K.calc('m', 'One call: 2,000 input and 500 output tokens on Opus 5.5 (4 and 20 dollars per million). Cost in dollars?', '0.018', 'Input plus output.', ['Input: 2,000 &times; 4 / 10<sup>6</sup> = 0.008.', 'Output: 500 &times; 20 / 10<sup>6</sup> = 0.010.', eq('0.018 dollars')], check=0.018)
K.calc('h', 'The same call on Haiku 5.5 (0.10 and 0.50 dollars per million) for 10,000 calls, sent as a batch (half price). Total dollars?', '2.25', 'One call, times 10,000, halved.', ['One call: (2,000 &times; 0.10 + 500 &times; 0.50) / 10<sup>6</sup> = 0.00045.', 'Times 10,000 = 4.50.', eq('Half for batch: 2.25 dollars')], check=2.25)
K.calc('h', 'A 10,000 token system prompt is reused on 100 calls to Opus 5.5. Uncached it costs 4 dollars per million each time. Cached: one write at 1.25 times, then 99 reads at 0.20 dollars per million. Dollars saved? Give 3 decimals.', '3.752', 'Compare totals.', ['Uncached: 100 &times; 10,000 &times; 4 / 10<sup>6</sup> = 4.000.', 'Cached: write 10,000 &times; 5 / 10<sup>6</sup> = 0.050, reads 99 &times; 10,000 &times; 0.20 / 10<sup>6</sup> = 0.198, total 0.248.', eq('4.000 &minus; 0.248 = 3.752 dollars')], check=3.752)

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
K.must('Cost', 'Opus 5.5 $4 / $20, Sonnet 5.5 $2 / $10, Haiku 5.5 $0.10 / $0.50 per M tokens. Batches half price (within 24 h). Caching for shared prefixes.')

T = K.topic(
    slug='ga-api', topic='ga-api', step=(2, 'Using models from code', 'ga-p2', 'Calling LLM APIs from Python and TypeScript, structured output and tool calling with the real SDKs.', 'Prompts and APIs'),
    title='LLM APIs: calling models from code', short='LLM APIs', badge='2.1', minutes=55,
    lead='The request and the reply, API keys and SDK setup, your first call in Python, streaming in Python and TypeScript, errors and retries with backoff you can play with, and cost with batches and caching.',
    desc='LLM API, Messages API, SDK, API key, environment variable, messages.create, max_tokens, stop_reason, usage, streaming, server sent events, rate limit, 429, 529, retries, exponential backoff, jitter, cost, Message Batches API, prompt caching, providers, LiteLLM',
    summary='Calling LLM APIs from Python and TypeScript with streaming, retries, cost control, batches and caching.',
    keywords=['LLM API', 'streaming', 'retries', 'exponential backoff', 'Batches API', 'prompt caching'],
    recap='<p>Keep the key secret, read stop_reason and usage, stream long replies, retry only short lived errors with backoff, and control cost with the right model, batches and caching.</p>',
    added='2026-12-02')
