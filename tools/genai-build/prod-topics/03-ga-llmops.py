# Production 1.3: LLMOps. Checked against the Anthropic API documentation as summarised in the claude-api skill (prompt
# caching with cache_control, cache reads at 0.05 times the input price on Opus 5.6 and Sonnet 5.6 (0.1 on older models), cache writes at 1.25 times for 5 minutes and
# 2 times for 1 hour, usage fields cache_read_input_tokens and cache_creation_input_tokens, SDK retries of 408, 409,
# 429 and 5xx errors twice by default with max_retries, the Message Batches API at half price with most batches done
# within 1 hour), the OpenTelemetry semantic conventions for generative AI, and the documentation of Langfuse, LangSmith,
# Arize Phoenix and Helicone. Latency terms (time to first token, p95) follow common practice.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-llmops')
K = Kit()

K.code('latency', r'''
# p50 and p95 latency: the typical request and the slow ones users remember
lat = [820, 760, 910, 1250, 700, 880, 790, 3100, 840, 950, 730, 860, 1020, 770, 2400, 810, 900, 760, 980, 850]

def pct(values, p):
    s = sorted(values)
    k = max(0, min(len(s) - 1, round(p / 100 * len(s) + 0.5) - 1))   # nearest rank
    return s[k]

print("average:", sum(lat) / len(lat), "ms")
print("p50:", pct(lat, 50), "ms")
print("p95:", pct(lat, 95), "ms  <- two slow requests pull this up")
''')

K.code('cache', r'''
# The saving from prompt caching on a long, repeated system prompt
price_in = 4 / 1_000_000            # dollars per input token (example: a large model)
system_tokens, question_tokens, calls = 6000, 200, 10_000

no_cache = calls * (system_tokens + question_tokens) * price_in
write = system_tokens * price_in * 1.25                     # first call writes the cache
reads = (calls - 1) * system_tokens * price_in * 0.05        # later calls read it at a twentieth
fresh = calls * question_tokens * price_in
with_cache = write + reads + fresh
print(f"without caching: ${no_cache:,.2f}")
print(f"with caching:    ${with_cache:,.2f}  (assumes every call hits the cache)")
print(f"saved: {100 * (1 - with_cache / no_cache):.0f}%")
''')

K.code('retry', r'''
# Retry with exponential backoff and jitter when the API says "slow down" (429) or has a server error
import random

random.seed(3)
replies = [429, 429, 529, 200]                 # what the server returns on each try
delay = 1.0
for attempt, status in enumerate(replies, start=1):
    if status == 200:
        print(f"try {attempt}: success")
        break
    wait = delay + random.uniform(0, delay)    # jitter spreads clients out
    print(f"try {attempt}: status {status}, wait {wait:.1f} s")
    delay *= 2                                 # 1, 2, 4 seconds ...
''')

K.code('route', r'''
# Route easy requests to a small model and hard ones to a large model
def route(question):
    hard_words = ["why", "compare", "plan", "design", "prove", "debug"]
    long = len(question.split()) > 25
    return "large" if long or any(w in question.lower() for w in hard_words) else "small"

for q in ["What are your opening hours?",
          "Compare the two broadband plans for a family of five who stream a lot",
          "Track order 5521"]:
    print(f"{route(q):5s} <- {q}")
''')

CACHE = '''import anthropic

client = anthropic.Anthropic(max_retries=4, timeout=60)
POLICY = open("support_policy.md", encoding="utf-8").read()     # a long, unchanging document

def answer(question):
    msg = client.messages.create(
        model="claude-sonnet-5-6",
        max_tokens=4000,
        system=[{"type": "text", "text": POLICY, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": question}],
    )
    u = msg.usage
    print("cache write:", u.cache_creation_input_tokens, "cache read:", u.cache_read_input_tokens,
          "new input:", u.input_tokens, "output:", u.output_tokens)
    return next(b.text for b in msg.content if b.type == "text")

answer("Can I return shoes after 20 days?")
answer("Do you deliver on Sundays?")'''

LANGFUSE = '''from langfuse import observe
import anthropic

client = anthropic.Anthropic()

@observe()
def retrieve(question):
    return ["Returns are accepted within 30 days with the bill."]

@observe()
def answer(question):
    chunks = retrieve(question)
    msg = client.messages.create(
        model="claude-haiku-5-5", max_tokens=300, thinking={"type": "disabled"},
        messages=[{"role": "user", "content": f"Context: {chunks}\\nQuestion: {question}"}],
    )
    return next(b.text for b in msg.content if b.type == "text")

print(answer("Can I return shoes after 20 days?"))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What LLMOps is', f'''
<h3>The swimming pool on the second day</h3>
<p>On the opening day of an outdoor pool the water is blue, the tiles shine, and the newspaper takes photographs. On the second day the real work begins. Somebody measures the chlorine at six in the morning. Somebody writes it down. In July there are 2,000 people instead of 200, and the same pump is supposed to manage it. A supplier changes the powder without saying so. In August there is a green edge in the corner on the left, where nobody looks.</p>
<p>Nobody has ever written a newspaper article about the man with the measuring stick. But whether the pool is still open in September depends on him.</p>
<p>With AI applications this work is called LLMOps. The building took three weeks. The looking after it lasts as long as people use it.</p>
{wwh('LLMOps is the practice of deploying, monitoring and improving LLM applications in production.',
     'Quality, cost and speed drift as traffic, data and models change. Without operations, problems are found by users.',
     'Version prompts and configs, trace requests, track metrics and costs, cache and route, retry safely, and run evals on every change.')}
<h3>What moves although you do not touch anything</h3>
<p>With an ordinary program one can say: if I do not change anything, nothing changes. Here at least five things move by themselves. The users ask other questions than in spring. The documents in the folder get older. The provider puts a newer model there and switches off the old one. The prices change. And the number of people grows, if you are lucky.</p>
<p>This is why there is the loop. Whoever only repairs when somebody shouts is always two weeks late.</p>
{steps('The LLMOps loop', [
    'Change a prompt, model or retrieval setting in version control.',
    'Run the eval set in CI. Block the change if scores drop.',
    'Release to a small share of users first.',
    'Trace and monitor quality, cost, latency and errors.',
    'Turn real failures into new eval cases.',
    'Repeat.'])}
<h3>A first small round</h3>
<p>An example of one time round. On Tuesday somebody sees that there are many thumbs down for questions about returns. She reads ten of them. The assistant says 14 days. Since the first of the month it has been 30. The old sheet is still in the folder.</p>
<p>She takes it out. She puts two of the ten questions into the collection, with &ldquo;30&rdquo; as the expected answer. All 60 cases run, 60 pass. The change first goes to one in twenty users, for a day. Then to all. Next Tuesday she looks again.</p>
<p>This was not a big thing. Four hours. This is what LLMOps looks like on most days, and it is good if it is so boring.</p>
{see('mlops', 'mlops-serving', 'MLOps foundations', 'The MLOps subject covers serving, monitoring and CI/CD for classic ML models.')}
<h3>Prompts belong in the same cupboard as the program</h3>
<p>In many teams the most important prompt lives in somebody&rsquo;s notes, in a chat, or directly in the website of the provider. On Thursday somebody changes a sentence. On Friday the answers are strange. Nobody knows what was in it on Wednesday.</p>
<p>So treat it like a piece of program. It lies in a file, each change has a date, a name and a reason. &ldquo;Added: always name the deadline, because of the complaint from 3 May.&rdquo; And in each trace it is noted which version was at work. Then you can say on Friday, &ldquo;It has been since version 14&rdquo;, and with one move you are back at 13.</p>
''', kw=['LLMOps', 'MLOps', 'prompt versioning', 'production', 'continuous improvement', 'canary release'])

K.lesson('observe', 'Tracing and monitoring', f'''
<h3>The parcel with the stamps</h3>
<p>If a parcel arrives after nine days, you would like to know where it was. On the label there are stamps. Collected Monday, 9 o&rsquo;clock. Sorting centre Monday evening. Customs: Tuesday to Wednesday of the following week. So that is where it was. Without the stamps you would complain to the postman, and he had it for eleven minutes.</p>
<p>A single question to an assistant goes through many hands. It is turned into numbers, the folder is searched, the finds are sorted, the model answers, the answer is checked. If it takes six seconds, everybody first suspects the database.</p>
{viz('gatrace')}
<h3>Reading the stamps</h3>
<p>In the animation each stage is called a span, and all of them together a trace. Turning it into numbers: 40 milliseconds. Searching: 60. Sorting: 120. The model: 5,700. Checking: 80. Together 6,000, and the model had 95% of it.</p>
<p>So whoever now spends two weeks making the search twice as fast wins 30 milliseconds out of 6,000. Nobody will notice it. Here you see why one measures first.</p>
<p>The costs are there too: 5,000 tokens in and 350 out make 2.7 cents. Now tick the box for caching. Cheaper and quicker. Then take the small model. And then turn the number of chunks up to 10 and see what the additional reading matter costs. Each of these is one of the levers from the next section.</p>
{api('traced_app.py', LANGFUSE, {1: 'Langfuse’s decorator records each function as a span.', 6: 'retrieve becomes one span in the trace.', 10: 'answer becomes the parent span.', 13: 'The model call, with its tokens, appears inside the trace.'})}
<h3>Two lines that do it</h3>
<p>In the program &ldquo;@observe()&rdquo; stands over each function. This is all. From then on each one leaves its stamp: when it began, how long it took, what went in and what came out. Langfuse is one of several tools for this, and one can run it oneself.</p>
<p>Think of the waiting room from the last chapter. What went in is the text of a person. So cover up names and numbers before it is saved, and decide after how many days it is thrown away.</p>
{run('latency')}
<h3>Why the average lies</h3>
<p>Ten requests. The average is 1,054 milliseconds. &ldquo;About a second,&rdquo; one says. But p50, the one in the middle, is 850. So most people had it faster. And p95 is 3,100. So there are a few for whom it took three times as long.</p>
<p>The average describes a person who does not exist. It is like with a river that is one metre deep on average. The two numbers p50 and p95 say what is really going on: how it is for the normal person, and how it is for those who have bad luck. And those with bad luck write the reviews. Whoever uses it 20 times a day is among the slowest 5% about once a day.</p>
{table(['Metric', 'Why it matters'], [
    ['Time to first token', 'How fast the app feels when streaming'],
    ['Latency p50 and p95', 'Typical speed, and the slow requests users remember'],
    ['Tokens and cost per request', 'Budget, and where to optimise'],
    ['Errors, timeouts, 429s', 'Reliability and rate limit pressure'],
    ['Thumbs down, escalations, judge scores', 'Quality, which code metrics alone miss']])}
<h3>The measurement that is missing in every machine</h3>
<p>All the lines in the table except the last one can be read off a machine. But an application can be fast, cheap and without any error and give wrong answers all day long. Everything is green, and nobody is helped.</p>
<p>So you need something for quality. The thumb. How often somebody asks the same thing again in other words. How often they want to speak to a person. And each day let a judge grade fifty answers chosen at random. If this value falls slowly over three weeks, it is the green edge in the corner on the left.</p>
<h3>Alarms that one takes seriously</h3>
<p>If a smoke detector goes off each time somebody makes toast, then after a week somebody takes the battery out. It is the same with alarms.</p>
<p>So have few, and only for something for which one would get up at night. More than 5% of the requests fail for ten minutes. The slowest ones take twice as long as usual. The costs since midnight are already higher than normally for a whole day. These three are enough for the beginning.</p>
<p>Everything else belongs on a page that one looks at each morning with one&rsquo;s coffee. The thumbs, the length of the answers, the share of the large model. There it is not about a fire but about a direction.</p>
''', kw=['tracing', 'spans', 'observability', 'Langfuse', 'LangSmith', 'Arize Phoenix', 'Helicone', 'OpenTelemetry', 'time to first token', 'p95 latency', 'cost per request'])

K.lesson('cost', 'Cutting cost and delay', f'''
<h3>The bill of the hotel that changes its sheets</h3>
<p>A hotel washes all the sheets every day, including those of the guests who stay for a week. Somebody puts a card on the pillow: &ldquo;If you want fresh ones, put this on the bed.&rdquo; The laundry bill falls by half. No guest has it worse. Nobody was dismissed and nothing became smaller. One only stopped paying for something that had already been done.</p>
{run('cache')}
<h3>The rules that are read ten thousand times</h3>
<p>A support assistant gets 6,000 tokens of rules in front of each question. The question itself has 200. With 10,000 questions the same rules are paid for 10,000 times. 248 dollars, and 240 of these are for the rules.</p>
<p>With prompt caching the provider keeps what it has already read. Reading it for the first time costs a quarter more. From then on, with the current large models, only a twentieth. In the output you see what comes of it: about 20 dollars instead of 248. More than nine tenths saved, and the answers are the same.</p>
<p>Calculate one of them by hand. 6,000 tokens at 4 dollars per million are 2.4 cents. From the cache 0.12 cents. So each question saves 2.28 cents. With older models one paid a tenth instead of a twentieth for reading from the cache. So look at the price list of the model that you use.</p>
{api('cached_support.py', CACHE, {3: 'Retries and a timeout for every call.', 4: 'A long document that stays the same between calls.', 10: 'cache_control marks the end of the part to cache.', 14: 'Usage shows cache writes, cache reads and new tokens.', 20: 'The second call should read the policy from the cache.'})}
<h3>The catch with it</h3>
<p>It must be the same at the beginning, letter for letter. If somebody writes &ldquo;Today is Tuesday, 14:32&rdquo; in the first line, then it is different every minute, and nothing is ever found again. This is the most frequent mistake, and it is not reported by anything. So the unchanging part goes to the front and the changing part to the back.</p>
<p>In the program the numbers from &ldquo;usage&rdquo; are printed. In the second call there must be something under &ldquo;cache read&rdquo;. If there is a zero, look for the clock. And the note does not last for ever. After five minutes without a question it is cleared away. With three questions a day caching brings you nothing at all.</p>
{run('route')}
<h3>Not everything needs the professor</h3>
<p>&ldquo;What are your opening hours?&rdquo; went to the small model. &ldquo;Compare the two plans for a family of five&rdquo; to the large one. The small one costs a fraction. If two thirds of the questions are easy, then two thirds of the bill nearly disappear.</p>
<p>The program decides according to a few words. This is crude. &ldquo;Why is my parcel late?&rdquo; goes to the large one because of the &ldquo;why&rdquo;, although it is easy. In real life a small model often decides where it goes. But begin like this, it is honest and one can understand it. And run your collection of cases over it, so that you know what the small one cannot do.</p>
{table(['Lever', 'Typical saving', 'Watch out for'], [
    ['Prompt caching', 'Cached input at 0.05 to 0.1 times the price, depending on the model', 'The cached prefix must be identical'],
    ['Model routing', 'Small models cost far less per token', 'Check quality on the small model'],
    ['Batch API', 'Half price for work that can wait', 'Results can take up to 24 hours'],
    ['Shorter prompts and fewer chunks', 'Fewer input tokens on every call', 'Do not drop needed context'],
    ['Response caching', 'No model call for repeated questions', 'Stale answers when data changes']])}
<h3>In which order</h3>
<p>First look where the money goes. One prompt often makes up 80% of the bill, and it is not the one that people suspect. Then caching, since this changes nothing about the answers. Then throw out what nobody needs, the seventh chunk, the paragraph from the first version that is no longer true. Then what can wait goes overnight at half the price. And only then a smaller model, since with this one has to test again.</p>
<p>Limits do not make anything cheaper by themselves, but they make it predictable. Cost per user per day, and an alarm if it is twice as much as yesterday. An assistant that goes round in circles can burn a month&rsquo;s money in one night.</p>
''', kw=['cost optimisation', 'prompt caching', 'cache_control', 'cache reads', 'model routing', 'response caching', 'semantic cache', 'Batch API', 'max_tokens'])

K.lesson('reliable', 'Reliability: rate limits, retries and change', f'''
<h3>The full car park</h3>
<p>You drive to a car park, and the barrier stays down. &ldquo;Full.&rdquo; There are drivers who go back two metres and drive up again, back and up again, every three seconds. It does not get any emptier through this. If a hundred do it, then those who want to get out can no longer get through either.</p>
<p>A provider says &ldquo;full&rdquo; with the number 429. If your program asks again immediately, it is this driver.</p>
{run('retry')}
<h3>Waiting longer each time</h3>
<p>First attempt: 429. Wait 1.2 seconds. Second: again. Wait 3.1. Third: 529, the provider is overloaded. Wait 5.5. Fourth: success.</p>
<p>The waiting time doubles each time, 1, 2, 4, and something random is added. The doubling gives the other side time to breathe. The random part is the clever bit. If a thousand programs are thrown out in the same second and all of them wait precisely two seconds, then after two seconds all thousand are standing in front of the barrier again. With a bit of chance they arrive one after the other.</p>
<p>Most official packages already do this twice by themselves. You can raise it. But set an end as well. A person in front of a screen will not wait for 40 seconds. After ten, rather say something honest: &ldquo;It is taking longer today. I will send you the answer by e-mail.&rdquo;</p>
<p>And do not repeat everything. A 429 passes. A 400 means that your request is wrong, and it will be just as wrong the tenth time. With things that have an effect, such as a refund, first find out whether the first attempt perhaps did get through.</p>
<h3>A plan for the day when nothing works</h3>
<p>Every provider has a bad day. Decide beforehand what happens then. A second model that takes over, perhaps somewhat worse. A form instead of the chat. The ten most frequent questions as a simple page. Try it out once by pulling the plug on purpose, on a quiet Wednesday. A fallback that nobody has ever tested is mostly broken as well.</p>
{steps('Before a model upgrade', [
    'Read the provider’s migration notes for breaking changes.',
    'Run the full eval set on the new model.',
    'Compare cost and latency on real traffic samples.',
    'Release to a small share of users, then all.',
    'Keep the old prompt and model id ready for rollback until the old model retires.'])}
<h3>When the model retires</h3>
<p>Models are switched off, with an announcement, mostly months ahead. It is an e-mail that goes to an address that nobody reads any longer. So put the date in the calendar.</p>
<p>A newer model is mostly better and always different. It takes instructions more literally, it is shorter, it handles your trick with the capital letters differently. So do not just change the name and hope. Let the collection run over it, read what has got worse, adapt the prompt. A small share of the users first. And keep the way back open for as long as the old one still exists.</p>
{lab('Operate a small app', 'Take a RAG or support bot you built earlier. Add tracing with Langfuse or simple JSON logs, prompt caching on the system prompt, and a router between a small and a large model. Send 50 questions. Report p50 and p95 latency, cost per request before and after caching and routing, and any errors you saw.')}
<h3>What the person in front of it should see</h3>
<p>During all of this somebody is sitting there and waiting. A small sentence helps more than half a second less. &ldquo;I am looking in the rules for returns.&rdquo; Now they know that something is happening, and even what.</p>
<p>If words already appear while the model is still writing, then six seconds feel like two. This is called streaming, and it is the cheapest improvement of all, since nothing gets quicker and everybody finds it quicker.</p>
<p>And if it goes wrong, say so and offer a way. &ldquo;I cannot reach the booking system at the moment. Your request is saved, and we will ring you tomorrow by ten.&rdquo; With this one can live. What one cannot live with is a wheel that turns and turns.</p>
''', kw=['rate limits', '429', 'retries', 'exponential backoff', 'jitter', 'timeouts', 'fallback', 'model deprecation', 'model versions', 'rollback'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>After launch, keep checking quality, speed and cost.</p>',
    '<p>Traces and spans, p50 and p95, cost per request, prompt caching.</p>',
    '<p>Routing, batch jobs, retries with backoff, eval gated releases, model upgrade plans.</p>',
    '<p>LLM gateways, team budgets, shared observability, platform governance.</p>')}
{grow('Watch an app in production.', 'Optimise and harden it.', 'Run an LLM platform.')}
<h3>A second example: the ferry canteen of Mrs Oduya</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mrs Oduya runs the canteen on a ferry that crosses a lake four times a day. The first summer goes brilliantly. In the second the complaints come. &ldquo;The soup took ages!&rdquo; She looks at her watch, asks around, and gets an average of six minutes. That is all right. The complaints keep coming.</p>
<p>Her son is studying something with statistics and is on board for the holidays. He writes down for two days on the back of the order slips when what happened. Ordered, soup taken out, bread cut, paid, brought to the table. In the evening he spreads out the slips. Most people wait for four minutes. Some wait for nineteen. &ldquo;The average is nobody,&rdquo; he says.</p>
<p>What do the nineteen have in common? It is not the soup. It is the bread. It is only cut when somebody orders, and if three order at once, they stand in the queue. Mrs Oduya had been about to buy a second stove.</p>
<p>He finds something else. For every guest the cook reads the whole allergy list aloud, all two pages, although it has been the same since May. &ldquo;Hang it up,&rdquo; says her son. Now they only read out what is new. When on Wednesday somebody writes the day&rsquo;s date at the top of the list, everybody begins to read from the beginning again. The date now goes at the bottom.</p>
<p>Coffee and tea no longer have to go through the kitchen at all. A girl at the entrance does this. Once she gives somebody a coffee who had asked, &ldquo;Which of the soups has no celery in it?&rdquo; After that they agree on it: whoever says &ldquo;which&rdquo; or &ldquo;why&rdquo; goes to the cook.</p>
<p>In July the supplier on the mainland does not pick up the telephone. Mrs Oduya rings every ten seconds, for an hour. Later he tells her that all eleven ferries had been doing that, and that he had not been able to ring out. Now she waits for one minute, then two, then five. And she has 40 tins of lentils on board for the day on which nobody comes at all. In June they served them once as a trial. There was no tin opener.</p>
<p>In September the bakery writes, on page two of a letter, that from October there will be a different bread. She reads the letters from suppliers from then on. She has two loaves sent beforehand and serves them at one table by the window. &ldquo;It is good,&rdquo; say the people. &ldquo;But it falls apart in the soup.&rdquo; They cut it thicker from the first of October on.</p>
<p>At the end of the season her son asks her what she would like for next year. She thinks for a while. &ldquo;The slips,&rdquo; she says.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Once it runs, it runs.&rdquo; A bridge is finished when it is finished, and even that has somebody who goes over it with a hammer once a year. An application with a language model stands on ground that moves. It is not a sign of bad work if something is different after three months. It is a sign of bad work if nobody notices it.</p>
''', kw=['beginner', 'expert', 'LLM gateway'])

K.lesson('recap', 'Chapter summary', f'''
<p>For one day write down how long you wait for something that you use often: the lift, the kettle, the bus. Ten values. Calculate the average, then sort them and look at the one in the middle and at the worst. Which of the three numbers would you tell a friend who asks what it is like?</p>
<p>Then calculate: 8,000 tokens of rules, 3 dollars per million, 1,000 questions a day. What do the rules cost per day without a cache and with one, at a twentieth? You should get 24 dollars and about 1.20.</p>
{recap([
    '<b>LLMOps</b>: version prompts, eval in CI, release gradually, monitor, turn failures into tests.',
    '<b>Tracing</b>: spans with time, tokens and cost. Langfuse, LangSmith, Phoenix, Helicone, OpenTelemetry names.',
    '<b>Metrics</b>: time to first token, p50 and p95 latency, cost per request, errors, quality signals.',
    '<b>Cost</b>: prompt caching (reads 0.05 times on current large models, 0.1 on older ones, writes 1.25 times for 5 minutes), routing, batch at half price, response caching.',
    '<b>Reliability</b>: 429 and 5xx retries with backoff and jitter, timeouts, fallbacks, pinned model ids, tested upgrades.'],
    'Production 2.1: serving open models yourself at scale.')}
{files('Two tasks: p95 latency and the cost saving from caching.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'LLMOps is', ['A model', 'Running, monitoring and improving LLM apps in production', 'A programming language', 'A GPU'], 1, 'Operations.', 'Builds on MLOps.')
K.quiz('e', 'A trace shows', ['Only the final answer', 'Every step of one request with time, tokens and cost', 'The GPU colour', 'Nothing'], 1, 'Spans.', 'Used to find slow or costly steps.')
K.quiz('e', 'Status 429 means', ['Success', 'Too many requests, slow down', 'Not found', 'Server is new'], 1, 'Rate limit.', 'Retry with backoff.')
K.quiz('m', 'Why look at p95 latency, not only the average?', ['It is smaller', 'It shows the slow requests that many users still meet', 'It is required', 'No reason'], 1, 'Tail latency.', 'A few slow calls hurt trust.')
K.quiz('m', 'Prompt caching helps most when', ['Every prompt is different', 'A long prefix such as a policy or tool list repeats across calls', 'Outputs are long', 'You use no system prompt'], 1, 'Repeated prefix.', 'Cache reads cost 0.05 to 0.1 times the input price.')
K.quiz('m', 'Exponential backoff with jitter means', ['Retry instantly forever', 'Wait longer after each failure, with a little randomness', 'Never retry', 'Retry once'], 1, 'Spread retries.', 'Avoids every client retrying at once.')
K.quiz('m', 'The Batch API is good for', ['Live chat', 'Work that can wait, at half price', 'Image generation only', 'Nothing'], 1, 'Cheaper, slower.', 'Most batches finish within an hour.')
K.quiz('h', 'Model routing means', ['Routing network cables', 'Sending easy requests to a small model and hard ones to a large model', 'Using one model always', 'Deleting models'], 1, 'Right size model.', 'Check quality on both routes.')
K.quiz('h', 'Before switching to a new model version you should', ['Switch at once', 'Run the eval set, compare cost and latency, release gradually and keep a rollback', 'Delete the old prompt', 'Ask users to test'], 1, 'Safe upgrade.', 'Pin exact model ids.')
K.quiz('h', 'Which should not be stored in traces without care?', ['Token counts', 'Personal data in prompts and answers', 'Latency', 'Model ids'], 1, 'Mask it.', 'Traces are data too.')
K.quiz('x', 'Interview: the monthly LLM bill doubled with flat traffic. How do you investigate?', ['Turn the app off', 'Group traces by route and model, check tokens per request, cache hit rate, retries and long outputs, then fix the biggest cause and add a cost alert', 'Buy credits', 'Raise prices'], 1, 'Use the traces.', 'Data beats guessing.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A request uses 3,000 input tokens at 4 dollars per million and 500 output tokens at 20 dollars per million. Cost in dollars? Give 3 decimals.', '0.022', 'Input plus output.', ['Input: 3,000 &times; 4 / 10<sup>6</sup> = 0.012.', 'Output: 500 &times; 20 / 10<sup>6</sup> = 0.010.', eq('0.022 dollars')], check=0.022)
K.calc('e', 'At 20,000 such requests a day, cost per day in dollars?', '440', 'Per request times count.', ['0.022 per request.', '&times; 20,000.', eq('440 dollars')], check=440)
K.calc('m', 'A 6,000 token system prompt costs 4 dollars per million normally. With a cache read at 0.05 times, how many dollars does each read save? Give 4 decimals.', '0.0228', 'Normal cost minus cached cost.', ['Normal: 6,000 &times; 4 / 10<sup>6</sup> = 0.024.', 'Cached: 0.0012.', eq('0.024 &minus; 0.0012 = 0.0228')], check=0.0228)
K.calc('m', 'Backoff waits 1, 2, 4 and 8 seconds before the 2nd to 5th tries. Total waiting seconds before the 5th try?', '15', 'Add the waits.', ['1 + 2 = 3.', '+ 4 = 7.', eq('+ 8 = 15 seconds')], check=15)
K.calc('h', '70 percent of 10,000 daily requests go to a small model at 0.001 dollars each and 30 percent to a large one at 0.02. Daily cost in dollars?', '67', 'Weighted sum.', ['Small: 7,000 &times; 0.001 = 7.', 'Large: 3,000 &times; 0.02 = 60.', eq('67 dollars')], check=67)
K.calc('h', 'Without routing, all 10,000 go to the large model. What percent does routing save? Round to a whole number.', '67', 'Saving over original.', ['All large: 10,000 &times; 0.02 = 200.', 'Saving: 200 &minus; 67 = 133.', eq('133 / 200 = 66.5, about 67 percent')], check=67)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('p95', 'm', 'Nearest rank percentile',
         '<p>Write <code>p95(values)</code>. Sort the values. Use the nearest rank method: rank = ceil(0.95 &times; n), and return the value at that rank (1 based).</p>',
         '''
import math

def p95(values):
    # your code here
    pass
''', [('p95([820, 760, 910, 1250, 700, 880, 790, 3100, 840, 950, 730, 860, 1020, 770, 2400, 810, 900, 760, 980, 850])', 2400), ('p95([5])', 5), ('p95(list(range(1, 101)))', 95)],
         '''
import math

def p95(values):
    s = sorted(values)
    rank = math.ceil(0.95 * len(s))
    return s[rank - 1]
''', 'Ranks start at 1, list indexes at 0.', '<p>Monitoring tools compute the same number over a moving time window.</p>')
K.assign('cachecost', 'e', 'Cost with prompt caching',
         '<p>Write <code>cachecost(prefix, question, calls, price)</code>. price is dollars per million input tokens. The first call writes the cache at 1.25 times price for the prefix. Every later call reads the prefix at 0.05 times price. Every call also pays full price for the question tokens. Return the total in dollars rounded to 4 decimals.</p>',
         '''
def cachecost(prefix, question, calls, price):
    # your code here
    pass
''', [('cachecost(6000, 200, 10000, 4)', 20.0288), ('cachecost(1000, 100, 1, 2)', 0.0027), ('cachecost(0, 100, 10, 1)', 0.001)],
         '''
def cachecost(prefix, question, calls, price):
    p = price / 1_000_000
    write = prefix * p * 1.25
    reads = (calls - 1) * prefix * p * 0.05
    fresh = calls * question * p
    return round(write + reads + fresh, 4)
''', 'Three parts: one write, calls minus one reads, and the questions.', '<p>Real hit rates are below 100 percent, so measure cache reads in the usage fields.</p>')

K.must('LLMOps loop', 'Version prompts and configs, eval in CI, gradual release, monitor, turn failures into eval cases.')
K.must('Tracing', 'Spans with time, inputs, outputs, tokens and cost. Langfuse, LangSmith, Arize Phoenix, Helicone, OpenTelemetry GenAI names. Mask personal data.')
K.must('Metrics', 'Time to first token, p50 and p95 latency, tokens and cost per request, errors and 429s, quality signals.')
K.must('Cost', 'Prompt caching: reads 0.05 times on current large models (0.1 on older ones), writes 1.25 times (5 minutes) or 2 times (1 hour). Routing, Batch API at half price, response caching, shorter prompts.')
K.must('Reliability', 'Retry 429 and 5xx with exponential backoff and jitter (SDK max_retries), timeouts, fallbacks, pinned model ids, eval tested upgrades with rollback.')

T = K.topic(
    slug='ga-llmops', topic='ga-llmops', step=(1, 'Quality, safety and operations', 'ga-q1', 'Evaluating LLM apps, guarding them against attacks, and running them day to day.', 'Production LLM systems'),
    title='LLMOps: running LLM apps', short='LLMOps', badge='1.3', minutes=50,
    lead='The daily work after launch: tracing and monitoring, the metrics that matter, cutting cost with caching, routing and batches, and staying reliable through rate limits and model changes.',
    desc='LLMOps, tracing, spans, observability, Langfuse, LangSmith, Arize Phoenix, Helicone, OpenTelemetry, time to first token, p95 latency, cost per request, prompt caching, cache_control, model routing, Batch API, rate limits, 429, retries, exponential backoff, jitter, model deprecation',
    summary='Trace, monitor, optimise and harden LLM apps in production.',
    keywords=['LLMOps', 'tracing', 'prompt caching', 'latency', 'rate limits'],
    recap='<p>Watch every request, spend tokens where they matter, and change prompts and models only behind evals and a rollback plan.</p>',
    added='2026-12-02')
