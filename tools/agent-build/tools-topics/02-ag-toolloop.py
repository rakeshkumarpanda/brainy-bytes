# Tool use 1.2: the tool loop in depth. Checked against the Claude API tool use pages: several tool_use blocks can come
# in one reply (parallel tool use), all tool_result blocks for them go back in one user message, tool_choice is auto
# (default with tools), any, tool or none (default without tools), disable_parallel_tool_use, and the newest models
# (Claude Opus 5.5, Sonnet 5.5) reject forced tool_choice any or tool, so strict tool use with auto is the advice. Retry
# advice follows common HTTP practice: retry timeouts, 429 and 5xx with exponential backoff and jitter, never retry a
# 4xx validation error unchanged, and use idempotency keys for actions with side effects.
from cvkit import Kit, fx, ladder, note, table, steps, viz, eq, scene, deep
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from agkit import see, tsrun, sdk, lab

chapter('ag-toolloop')
K = Kit()

K.code('parallel', r'''
# One reply with three independent tool calls. Compare one by one with all at once (a simulated clock)
calls = [("t1", "weather", 0.8), ("t2", "flights", 2.5), ("t3", "hotels", 1.8)]   # id, tool, seconds

sequential = sum(sec for _, _, sec in calls)
parallel = max(sec for _, _, sec in calls)
print(f"one by one: {sequential:.1f} s   all at once: {parallel:.1f} s")

# every result goes back in ONE user message, each tied to its tool_use id
results = [{"type": "tool_result", "tool_use_id": cid, "content": f"{tool} ok"} for cid, tool, _ in calls]
message = {"role": "user", "content": results}
print(len(message["content"]), "tool_result blocks in one message:", [r["tool_use_id"] for r in results])
''')

K.code('retry', r'''
# Retry only errors that may pass on their own, with exponential backoff and jitter
import random
random.seed(7)

RETRYABLE = {408, 429, 500, 502, 503, 504}

def backoff(attempt, base=1.0, cap=20.0):
    wait = min(cap, base * 2 ** attempt)
    return round(random.uniform(0, wait), 2)          # "full jitter" spreads clients apart

def call_with_retry(responses, max_tries=4):
    for attempt, status in enumerate(responses[:max_tries]):
        if status == 200:
            return f"ok after {attempt + 1} tries"
        if status not in RETRYABLE:
            return f"error {status}: do not retry, fix the request"
        print(f"  status {status}, waiting {backoff(attempt)} s")
    return "gave up, report the error to the model"

print(call_with_retry([503, 429, 200]))
print(call_with_retry([400, 200]))
print(call_with_retry([503, 503, 503, 503, 200]))
''')

K.code('idem', r'''
# Idempotency: a retried booking must not book twice
done = {}                      # idempotency key -> earlier result
bookings = []

def book_ticket(train, key):
    if key in done:
        return done[key] + " (repeat, nothing new booked)"
    bookings.append(train)
    done[key] = f"booked {train}, PNR {4500 + len(bookings)}"
    return done[key]

print(book_ticket("Intercity", key="run42-step3"))
print(book_ticket("Intercity", key="run42-step3"))     # the network failed, the harness retried
print("bookings made:", len(bookings))
''')

CHOICE = '''response = client.messages.create(
    model="claude-sonnet-5-5",
    max_tokens=1024,
    tools=tools,
    tool_choice={"type": "auto", "disable_parallel_tool_use": False},
    messages=messages,
)

tool_uses = [b for b in response.content if b.type == "tool_use"]
results = [run_tool(b) for b in tool_uses]            # run them at the same time if you like
messages.append({"role": "assistant", "content": response.content})
messages.append({"role": "user", "content": [         # every result in ONE user message
    {"type": "tool_result", "tool_use_id": b.id, "content": r.text, "is_error": r.failed}
    for b, r in zip(tool_uses, results)
]})'''

TS_RETRY = r'''
// Retry with exponential backoff, written as a reusable wrapper. A fake clock keeps the demo instant.
type Outcome = { status: number; body?: string };
const RETRYABLE = new Set([408, 429, 500, 502, 503, 504]);
let clock = 0;

function withRetry(attempts: Outcome[], maxTries = 4): string {
  for (let i = 0; i < Math.min(maxTries, attempts.length); i++) {
    const r = attempts[i];
    if (r.status === 200) return `ok after ${i + 1} tries at t=${clock}s: ${r.body}`;
    if (!RETRYABLE.has(r.status)) return `error ${r.status}: fix the request, do not retry`;
    const wait = Math.min(20, 2 ** i);
    clock += wait;
    console.log(`  status ${r.status}, wait ${wait}s`);
  }
  return "gave up after retries";
}

console.log(withRetry([{ status: 503 }, { status: 429 }, { status: 200, body: "3 hotels" }]));
console.log(withRetry([{ status: 422 }]));
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('parallel', 'Parallel tool calls', f'''
<h3>The waiter who walks once</h3>
<p>Four people are sitting at a table. The first orders soup. The waiter goes to the kitchen, waits until the soup is ready, brings it and asks, &ldquo;And you?&rdquo; The second orders fish. He goes off again. By the time the fourth has her food, the first one has paid and gone home.</p>
<p>No waiter does this. He takes all four orders, hands them in together, and in the kitchen four people cook at the same time. The table waits as long as the slowest dish takes. The orders have table and seat numbers on them, so that nobody gets the wrong plate.</p>
<h3>When an agent may do this</h3>
<p>If you ask, &ldquo;Plan my weekend in Goa,&rdquo; the model needs several things: the weather, flights, hotels, the exchange rate. None of them depends on another. It does not have to know the weather in order to look for flights. So a good model asks for all four in one single answer. This is called parallel tool use.</p>
<p>What happens then is up to your program. It may run them one after another or all at once. The model does not notice the difference. The person who is waiting does.</p>
{viz('agparallel')}
<h3>Watch the bars</h3>
<p>In the animation each tool has its own duration, and you can change three of them. At first it runs them one by one. The weather from 0.0 to 0.8 seconds. The flights begin only then, up to 3.3. The hotels up to 5.1. The currency up to 5.5. This is simply the sum.</p>
<p>Now switch to parallel. All the bars begin on the left. The end is where the longest one ends, at 2.5 seconds, the flights. Less than half of the time, without anything having become faster.</p>
<p>Then make a small experiment. Turn the weather down to 0.2 seconds. What changes in parallel? Nothing at all. Turn the flight search down to 1.5. Now something happens. When things run side by side, only the slowest one counts. This is a rule for life: if three people are getting ready to go out, it does not help if the one who is already standing at the door hurries up.</p>
<p>In the third suggestion the hotel search breaks off after 3 seconds. Look at what happens with the other three. They finish as if nothing had happened, and their results go back. The hotel goes back too, marked as an error. The model can then say, &ldquo;Weather and flights I have, the hotels I will try again.&rdquo;</p>
{run('parallel')}
<h3>The most common mistake with this</h3>
<p>The program says 5.1 seconds one by one, 2.5 all at once. And underneath it, &ldquo;3 tool_result blocks in one message&rdquo;. This line is more important than the times.</p>
<p>If the model has asked for three things, then all three answers belong together in a single message. If you send the first one back and immediately ask, &ldquo;What now?&rdquo;, the interface refuses, since two answers are missing. There is a second reason that is written in the documentation: if you send the results back separately, in several messages, the model learns from the conversation that it should ask for things one at a time. You train it out of the good habit.</p>
{note('Run calls in parallel only when they are independent. If one call needs another’s result, such as booking after searching, they must run in order.', 'tip')}
<h3>When side by side is wrong</h3>
<p>Two things must not run at the same time when one needs the result of the other. &ldquo;Find the cheapest train and book it.&rdquo; The booking needs the number of the train. A good model knows this and asks for them one after the other.</p>
<p>And you have to be careful with two things that change the same thing. &ldquo;Write a line into the file&rdquo; twice at the same moment, and one line may be lost. Two people should not repair the same tap at the same time. For such tools your program can keep an order, even if the model asked for both at once.</p>
''', kw=['parallel tool use', 'independent calls', 'latency', 'tool_use id', 'one user message'])

K.lesson('choice', 'Controlling tool use: tool_choice', f'''
<h3>&ldquo;You decide&rdquo; and &ldquo;Take the hammer&rdquo;</h3>
<p>You can give somebody a task in different ways. &ldquo;Please hang up this picture.&rdquo; Then they decide on how. &ldquo;Hang it up, and please do not drill.&rdquo; &ldquo;Only tell me what you would do, don&rsquo;t touch anything.&rdquo; &ldquo;Take the hammer, now.&rdquo;</p>
<p>With a model there is a setting for this that is called tool_choice. It says how much freedom it has with the tools in this round.</p>
{table(['tool_choice', 'What it does', 'When to use it'], [
    ['auto', 'The model decides whether to use tools', 'Most agent turns (default with tools)'],
    ['none', 'No tools this turn', 'A final summary turn (default without tools)'],
    ['any', 'Must use one of the tools', 'Older models only, forced extraction'],
    ['tool (with a name)', 'Must use this exact tool', 'Older models only, forced single action'],
    ['disable_parallel_tool_use: true', 'At most one tool per reply', 'When your tools must run strictly in order']])}
<h3>The four, each with a situation</h3>
<p>auto is the normal case. The model decides whether it needs a tool. If somebody says, &ldquo;Thank you, that was all,&rdquo; it needs none, and it should not look anything up out of politeness either.</p>
<p>none is for the moment at which you want an ending. The agent has collected information for ten rounds. Now you want the summary and not another search. You take the tools out of its hands for this one round.</p>
<p>any means, &ldquo;Take any tool, but take one.&rdquo; And with tool you name exactly one. Both were used a great deal in order to get neat data out of a model. You gave it a &ldquo;tool&rdquo; that was in truth a form, and forced it to fill it in.</p>
<h3>What has changed about this</h3>
<p>Here you have to be careful, since instructions on the internet grow old. As of December 2026 the newest large Claude models, Opus and Sonnet from version 5.5 on, no longer accept the two forced settings. If you send any or tool to them, an error comes back. The documentation names what to do in place of it: leave it on auto and use strict tools, for which it is guaranteed that a call fits the form. Or, if you actually wanted a filled-in form, use structured outputs. That is the next chapter.</p>
<p>This is a good example of something general. A program from a blog post of two years ago can be completely correct and still not run any more. If you see an error message about a setting, look first in the current documentation, and then doubt yourself.</p>
<p>The last row, disable_parallel_tool_use, limits the model to one tool per answer. You need it when your tools really must run in order, for example on a machine that can only make one movement at a time.</p>
{sdk('tool_loop.py', CHOICE, {5: 'auto lets the model decide. Parallel calls stay allowed.', 9: 'Collect every tool_use block in the reply.', 10: 'Run them, in parallel if they are independent.', 11: 'Keep the full assistant reply in history.', 12: 'All results go back together in one user message.', 13: 'Each result names its tool_use id and marks errors.'})}
<h3>The listing in ordinary words</h3>
<p>First comes the call with auto. Then the program collects all the wishes from the answer, and not only the first one. Many home-made loops have the mistake exactly here. They take the first tool call that they find and overlook the other two.</p>
<p>Then all of them are run. Then the complete answer of the model is written into the minutes. Then come all the results, together in one message, each with its number, and marked when it was an error. If you ever build a loop yourself, put it next to these lines and compare.</p>
''', kw=['tool_choice', 'auto', 'any', 'none', 'forced tool use', 'disable_parallel_tool_use', 'strict tools'])

K.lesson('errors', 'Timeouts, retries and backoff', f'''
<h3>Ringing at a neighbour&rsquo;s door</h3>
<p>You ring at your neighbour&rsquo;s. Nobody opens. What do you do? You wait a bit and ring again. Perhaps she was in the shower. After the third time you go home and try again in the evening.</p>
<p>At another door you ring, and somebody opens and says, &ldquo;There is no Mrs Khan living here. That is number 14.&rdquo; Would you now ring there again? Of course not. Even if you ring a hundred times, she still does not live there. You need a different number.</p>
<p>And at a third door it says, &ldquo;No entry. Staff only.&rdquo; You do not try the handle again every five minutes. You ask somebody who has a key.</p>
<p>Three kinds of failure, three reactions. Nearly everything that you have to know about errors in tools is in this scene.</p>
<h3>Which error belongs to which door</h3>
<p>The first kind goes away by itself. A time limit was exceeded, since the network was slow. A 429, which means, &ldquo;Too many requests, please slow down.&rdquo; A 500 or 503: the other side has a problem of its own. With these it is worth trying again.</p>
<p>The second kind never goes away by itself. 400 or 422 means that what you sent is wrong. The date is in the wrong form. Sending the same thing again gives the same answer. But the model can correct it if you tell it what is wrong.</p>
<p>The third kind is a matter of permission. 401 and 403. Neither waiting nor correcting helps. A person has to decide on it. An agent that starts looking for another way in here is not hard-working. It is a problem.</p>
{run('retry')}
<h3>Reading the three runs</h3>
<p>In the first run a 503 comes, wait 0.32 seconds, a 429, wait 0.3 seconds, and then &ldquo;ok after 3 tries&rdquo;. Nobody outside noticed anything of it.</p>
<p>In the second a 400 comes. No waiting, no second attempt: &ldquo;do not retry, fix the request&rdquo;.</p>
<p>In the third there are four failures in a row, with waits of 0.65, 0.14, 2.14 and 2.93 seconds. Then it gives up and says so. It is important that there is an end. A program that never gives up is only a program that hangs.</p>
<h3>Why the waiting times are so crooked</h3>
<p>Perhaps you have noticed that after 0.65 comes 0.14, so less. It should be getting longer. This is intentional.</p>
<p>Imagine that a server breaks down at 12:00. A thousand programs notice it at the same moment. All of them wait for exactly one second. At 12:00:01 a thousand requests come at once, and the server, which had just got up again, falls over. All of them wait for exactly two seconds. And again.</p>
<p>This is like after a concert. If everybody goes to the car at the same moment, nobody gets out of the car park. If each person waits for a random time, it flows. This chance is called jitter.</p>
{fx('Exponential backoff with full jitter', 'wait = random(0, min(cap, base &times; 2<sup>attempt</sup>))', 'base about 1 second, cap about 20 seconds. Jitter spreads retries so clients do not all hit at once.', key=True)}
<h3>Calculating with the formula</h3>
<p>base is 1 second, cap is 20. For the attempt with the number 0 the upper limit is 1 × 1 = 1 second. For the next 1 × 2 = 2, then 4, 8, 16. Then it would be 32, but the cap says 20. This upper limit grows. The real waiting time is a random number between 0 and this limit. So with an upper limit of 2 seconds it can be 0.14. On average it is half.</p>
<p>Over five attempts this adds up on average to (1 + 2 + 4 + 8 + 16) ÷ 2 = 15.5 seconds. Is this acceptable? If a person is waiting, probably not. For a job in the night it is nothing. So set the number of attempts according to who is waiting.</p>
{table(['Error', 'Retry?', 'What to do'], [
    ['Timeout, 408', 'Yes, with backoff', 'Maybe raise the timeout a little'],
    ['429 Too Many Requests', 'Yes, with backoff', 'Respect a Retry-After header if sent'],
    ['500, 502, 503, 504', 'Yes, a few times', 'Then report the failure'],
    ['400, 422 bad input', 'No', 'Return the error so the model fixes the input'],
    ['401, 403 not allowed', 'No', 'Stop and tell a human, permissions are wrong']])}
<p>There is one row about which people often forget the second half. With a 429 the server sometimes sends a note along, Retry-After: 30. Come back in 30 seconds. If you are told, then do that and not your own calculation. If the doctor&rsquo;s receptionist says, &ldquo;Come back at three,&rdquo; you do not come at half past two because of a formula.</p>
<h3>Who should try again, the program or the model</h3>
<p>Both could do it. As a rule, whatever goes away by waiting is dealt with by the program, silently. The model does not need to know about it. Each round with the model costs money and time, and it has nothing better to say than, &ldquo;Try again.&rdquo; Whatever needs thinking goes to the model: a wrong form, a city that does not exist, a date in the past. And what needs permission goes to the person.</p>
''', kw=['timeout', 'retry', 'exponential backoff', 'jitter', '429', 'Retry-After', '5xx', '4xx'])

K.lesson('idem', 'Side effects and idempotency', f'''
<h3>The lift button</h3>
<p>You press the button for the lift. It does not come. You press again. And three more times, because you are in a hurry. How many lifts come? One.</p>
<p>Now you are standing at a machine for train tickets. You press &ldquo;Buy&rdquo;. The screen freezes. Did it work? You do not know. You press again. How many tickets do you have now?</p>
<p>The lift button is harmless, however often it is pressed. For this there is a clumsy word: idempotent. It comes from the Latin for &ldquo;the same&rdquo; and &ldquo;power&rdquo;, and it means that doing it twice has the same effect as doing it once. &ldquo;Switch the light on&rdquo; is idempotent. &ldquo;Press the light switch&rdquo; is not, since the second time it goes off again.</p>
{scene('pressing the lift button twice', '<p>Pressing a lift button five times does not call five lifts. The button is idempotent: the same request again has no extra effect. Booking and payment tools must behave like that button, because agents and networks repeat requests.</p>')}
<h3>The answer that got lost</h3>
<p>Now you will see why this has to do with trying again. The agent sends off, &ldquo;Book the Intercity.&rdquo; The railway books it. It sends back, &ldquo;Done, number 4501.&rdquo; On the way the connection breaks. The agent sees: time exceeded. According to the rule from the previous lesson you may try again after this. It sends again. The railway books again.</p>
<p>From the agent&rsquo;s point of view there are two cases that look exactly the same. In one, the request never arrived. In the other, it arrived and only the answer was lost. It cannot tell them apart. No program in the world can. So the solution must come from the other side.</p>
<h3>A number for the intention</h3>
<p>The solution is a slip of paper with a number. Before you go to the counter, you write a unique number on it: &ldquo;Order A-17&rdquo;. You say, &ldquo;I would like to have a ticket, order A-17.&rdquo; The clerk notes it down and gives you the ticket. If you come back with the same slip because you dropped the ticket on the way, she looks in her book: &ldquo;A-17, I have done that already. Here is a copy of it.&rdquo;</p>
<p>If on the other hand you come with a new slip, A-18, then you really want a second one.</p>
{run('idem')}
<p>In the output it says first, &ldquo;booked Intercity, PNR 4501&rdquo;. Then the same request comes again with the same key: &ldquo;booked Intercity, PNR 4501 (repeat, nothing new booked)&rdquo;. And at the end, &ldquo;bookings made: 1&rdquo;. Notice that the second answer is not an error. It is the same answer as before. The one asking does not even have to know that it was a repetition.</p>
<p>Payment services such as Stripe work like this. The number is called an idempotency key.</p>
<h3>Where the number has to come from</h3>
<p>There is a trap here. If the program makes a new random number with each attempt, the whole thing is useless. Then each attempt is a new intention. The number has to be made before the first attempt and has to remain the same with all the repetitions. The number of the run together with the number of the step is good, for example run-311-step-4. If the entire agent crashes and starts again at step 4, it makes the same number again.</p>
<p>And what if the other side does not offer this? Then look first before you repeat. &ldquo;Is there already a booking for tomorrow in my name?&rdquo; It costs an additional request, but no second ticket. If you cannot look either, then do not repeat it automatically. Tell a person, &ldquo;I do not know whether it worked. Please have a look.&rdquo; This is not a failure. This is the honest answer.</p>
''', kw=['idempotency', 'idempotency key', 'side effects', 'double booking', 'safe retries'])

K.lesson('cache', 'Caching and the cost of tools', f'''
<h3>The note on the fridge</h3>
<p>In a family of five somebody asks every ten minutes, &ldquo;What is there to eat today?&rdquo; The father answers patiently four times. Then he writes it on a note on the fridge. From then on everybody reads it there.</p>
<p>The note is good for today. If it is still hanging there tomorrow, it is wrong. And there are things that you do not write on a note, for example how much money is in the household purse at the moment. By the time somebody reads it, it has changed.</p>
<p>This is a cache. You keep an answer for a while so that you do not have to fetch it again. And the whole art of it lies in the question, for how long.</p>
{table(['Tool kind', 'Cache it?', 'Time to live'], [
    ['Exchange rates, weather', 'Yes', 'Minutes'],
    ['Product catalogue, docs', 'Yes', 'Hours'],
    ['Search results', 'Yes, briefly', 'Minutes'],
    ['Account balance, seat availability', 'Rarely', 'Seconds, or never'],
    ['Booking, payment, email', 'Never', 'These change the world']])}
<h3>Go through the rows with the note in your head</h3>
<p>Exchange rates change slowly. Ten minutes old is all right for a rough calculation. The catalogue of a shop: a few hours. A search on the internet: a few minutes, since the agent often asks nearly the same thing twice in one run. With free seats in a train you have to be careful. If you say, &ldquo;There are two left,&rdquo; and this is five minutes old, then somebody may have taken them. For looking around this is acceptable. Before booking you have to ask again.</p>
<p>And the last row: never for something that changes the world. A cached booking would mean, &ldquo;Yes, booked,&rdquo; without anything having been booked.</p>
<h3>What belongs on the label of the note</h3>
<p>The label, by which you find the note again, consists of the name of the tool and the exact input. &ldquo;Weather, Goa, 14 December&rdquo; is a different note from &ldquo;Weather, Goa, 15 December&rdquo;. This sounds obvious. The mistake that really happens is a different one. In a system with many users somebody forgets the user. Then the label says &ldquo;my orders&rdquo;, and the second person who asks gets to see the orders of the first. If an answer depends on who is asking, then who is asking has to be on the label.</p>
<h3>A second cache that belongs to somebody else</h3>
<p>There is a second store of this kind, at the provider of the model. You know that in each round everything is sent again, and that the beginning is always the same: the instructions and the tool labels. The provider can remember this beginning and charge you much less for it.</p>
<p>But only if it is really the same, letter by letter, from the start up to a certain point. If your program sends the tools in a different order each time, because it takes them out of an unordered set, then nothing fits any more. If at the very top of the instructions there is the current time, to the second, then neither. It is astonishing how many teams pay a multiple of what is necessary because of one single line, &ldquo;It is now 14:03:27&rdquo;. Put everything that is fixed at the front and everything that changes at the back.</p>
''', kw=['caching', 'time to live', 'read only tools', 'prompt caching', 'cost'])

K.lesson('ts', 'A retry wrapper in TypeScript', f'''
<h3>A helper for all the doors</h3>
<p>You do not want to think anew at each door about how often you should ring. It would be good to have somebody whom you can say it to once: &ldquo;Ring up to four times, wait a bit longer each time, and if somebody says that they do not live here, come back straight away.&rdquo;</p>
{tsrun('retry', TS_RETRY, {3: 'Status codes worth retrying.', 7: 'Never more than maxTries attempts.', 10: 'Do not retry errors that waiting cannot fix.', 11: 'Exponential backoff with a 20 second cap.', 18: 'Two failures, then success.', 19: '422 means the request is wrong: no retry.'})}
<h3>A wrapper that fits round everything</h3>
<p>In the program this helper is a function that takes another function and carries it out with patience. It does not know what is in there. It may be a weather query or a search. It only looks at the number of the error. If it is on the list of those that go away, it waits and tries again. If not, it passes the error on at once.</p>
<p>The clock is a pretend one. When it is supposed to wait for 8 seconds, it only writes down that it would have waited. This is a trick that you should remember. A test that really waits for 30 seconds is run by nobody after a week. If you hand in the clock from outside, the test takes a millisecond and checks the same thing.</p>
<p>Look at the two runs. The first fails twice and then succeeds. The second gets a 422 and stops after a single attempt. If in your own program the 422 is attempted four times, you have the mistake that is most often found in such helpers: they repeat everything, including what can never work.</p>
''', kw=['TypeScript', 'retry wrapper', 'backoff'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Independent tools can run at the same time.</p>',
    '<p>Parallel tool_use blocks, one user message of results, tool_choice auto, none, any, tool.</p>',
    '<p>Retry 408, 429, 5xx with backoff and jitter. Idempotency keys. Caches for read only tools.</p>',
    '<p>Tune timeouts, concurrency and caches from measured latency and failure data.</p>')}
{grow('Spot independent calls.', 'Return results correctly.', 'Make retries and side effects safe.')}
<h3>A second example: a pharmacy orders its stock</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Mensah runs a pharmacy. Every evening he orders from the wholesaler. For a few weeks now an agent has been helping him with this. Let us go through one evening on which nearly everything goes wrong.</p>
<p>At 18:30 it needs three things: today&rsquo;s sales, the stock on the shelves and the wholesaler&rsquo;s price list. None depends on another, so it asks for all three at once. The price list takes 4 seconds, the other two less than one. After 4 seconds it has everything. The price list comes from the cache of the last hour, by the way. No, wait. Today there is a new month, and the prices change on the first. The note has expired at midnight. So it is fetched anew. Somebody thought about this.</p>
<p>At 18:31 it asks for the delivery times. 503. Wait for half a second. 503. Wait for 1.3 seconds. Then it works. Mr Mensah did not notice anything of it.</p>
<p>At 18:32 it orders 20 packets of a cough syrup and puts in &ldquo;20 bottles&rdquo; where a number is expected. 422: &ldquo;quantity must be a whole number.&rdquo; The program does not try again. It hands the sentence to the model. This corrects it to 20. Good.</p>
<p>At 18:33 comes the order itself. 34 items, 2,100 euros. It sends it off with the key order-2026-11-01. Time exceeded. Did it arrive? Nobody knows. Without a key it would now be a question of luck. If it does nothing, there may be no insulin tomorrow. If it orders again, there may be twice as much, and it has to be kept cool, and there is only one fridge. With the key it simply sends it again. &ldquo;Already received at 18:33:04, order number 7781.&rdquo; One order, no worries.</p>
<p>At 18:34 it wants to order a strong painkiller, for which a special permission is needed. 403. It does not look for a way round it. It writes to Mr Mensah, &ldquo;For this one I need you.&rdquo; He takes his card, logs in, and orders it himself. It takes him one minute.</p>
<p>It is worth going through the evening with the table of the errors and to notice something. No single step of it was clever. Everything was decided on beforehand, by somebody who asked at each step, &ldquo;And what if the answer does not come?&rdquo; The good evenings do not need this. It was built for the first of November.</p>
<h3>A wrong belief</h3>
<p>&ldquo;If there is a timeout, nothing has happened.&rdquo; This is the most expensive misunderstanding in this chapter. A timeout says something about your patience and nothing about the other side. Perhaps the request got lost on the way there. Perhaps it was carried out long ago. Perhaps it is being carried out at this very moment. Everything that changes the world needs a key or a look beforehand.</p>
{lab('Make a flaky tool safe', 'Write a weather tool that fails at random 30% of the time with 503 and 5% with 400. Wrap it with retry and backoff. Then write a book tool with an idempotency key and prove that calling it three times with one key books once.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>For one day pay attention to everything that you do twice because you did not get an answer: a message, a button, a telephone call, a knock on a door. For each of them ask yourself two things. Would it be bad if both had arrived? And how could the other side have recognised that it was the same thing?</p>
<p>Then set the animation in such a way that parallel is hardly any faster than one by one. You will have to make one tool very slow and the others very fast. What does this tell you about where it is worth making something quicker?</p>
{recap([
    '<b>Parallel</b>: several tool_use blocks in one reply. Run independent ones together. All results in one user message.',
    '<b>tool_choice</b>: auto (default with tools), none, any, tool. Newest models reject any and tool: use strict tools with auto.',
    '<b>Retries</b>: 408, 429, 5xx with exponential backoff and jitter, capped. Never retry 4xx input errors unchanged.',
    '<b>Idempotency</b>: a unique key per action so a retry never books twice.',
    '<b>Caching</b>: read only tools with a time to live. Stable tool order helps prompt caching.'],
    'Tool use 2.1: structured output and validation.')}
{files('Two tasks: decide whether to retry, and make a booking tool idempotent.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is parallel tool use?', ['Two models at once', 'Several tool calls in one model reply', 'A faster GPU', 'Tools that run forever'], 1, 'One reply, many calls.', 'Independent calls can run together.')
K.quiz('e', 'Where do the results of three parallel calls go?', ['Three separate messages', 'One user message with three tool_result blocks', 'The system prompt', 'A log only'], 1, 'Together.', 'Each tied to its tool_use id.')
K.quiz('e', 'Which tool_choice lets the model decide?', ['none', 'auto', 'tool', 'any'], 1, 'The default.', 'auto is the default when tools are given.')
K.quiz('e', 'Which error is worth retrying?', ['400 bad request', '503 service unavailable', '403 forbidden', '422 invalid input'], 1, 'Might pass on its own.', 'Server and rate errors can pass.')
K.quiz('m', 'Three independent tools take 1, 3 and 2 seconds. In parallel the wait is about', ['6 s', '3 s', '1 s', '2 s'], 1, 'The slowest.', 'Wall clock is the maximum.')
K.quiz('m', 'Why add jitter to backoff?', ['To slow down', 'So many clients do not retry at the same moment', 'For logs', 'It is required'], 1, 'Spread out.', 'Avoids waves of retries.')
K.quiz('m', 'A booking succeeded but the reply was lost. What prevents a double booking on retry?', ['A bigger timeout', 'An idempotency key', 'Parallel calls', 'tool_choice none'], 1, 'Same key, same result.', 'The service returns the first result.')
K.quiz('m', 'What do the newest Claude models do with tool_choice any?', ['Speed up', 'Return a 400 error, use strict tools with auto instead', 'Ignore tools', 'Call every tool'], 1, 'Forced use not supported.', 'Per the December 2026 docs.')
K.quiz('h', 'Which tool result should never be cached?', ['Exchange rates', 'A payment', 'Product docs', 'Weather'], 1, 'Side effects.', 'Never cache actions that change the world.')
K.quiz('h', 'Why keep tools in the same order every call?', ['Looks nice', 'Prompt caching can reuse the tool definitions', 'The model needs alphabetical order', 'It is faster to type'], 1, 'Cache hits.', 'Changes break the cached prefix.')
K.quiz('x', 'Interview: the agent sometimes sends two emails. Two fixes?', ['Bigger model and more tools', 'Idempotency key per send and a human approval gate before sending', 'Remove logging and retries', 'Use temperature 0'], 1, 'Safe side effects.', 'Dedupe and approve.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Tools take 0.8, 2.5 and 1.8 seconds. Total one by one?', '5.1', 'Add them.', ['0.8 + 2.5 = 3.3.', '3.3 + 1.8.', eq('5.1 seconds')], check=5.1)
K.calc('e', 'Same tools in parallel. Wall clock time?', '2.5', 'The slowest one.', ['max(0.8, 2.5, 1.8).', 'The others finish earlier.', eq('2.5 seconds')], check=2.5)
K.calc('m', 'Backoff base 1 s doubling, cap 20 s. What are the caps for attempts 0 to 5, summed?', '55', 'Doubling then capped.', ['1, 2, 4, 8, 16.', 'Attempt 5 would be 32, capped to 20.', eq('1 + 2 + 4 + 8 + 16 + 20 = 55')], check=55)
K.calc('m', 'A tool fails 20% of the time, independently. With 3 tries, chance all 3 fail?', '0.008', 'Multiply failures.', ['0.2 &times; 0.2 = 0.04.', '&times; 0.2.', eq('0.008')], check=0.008)
K.calc('h', 'So the chance of success within 3 tries, in percent?', '99.2', 'One minus all fail.', ['All fail: 0.008.', '1 &minus; 0.008 = 0.992.', eq('99.2%')], check=99.2)
K.calc('h', 'A cache answers 60% of 500 weather calls. Each call costs 0.002 dollars. Dollars saved?', '0.6', 'Saved calls times price.', ['60% of 500 = 300 calls.', '300 &times; 0.002.', eq('0.6 dollars')], check=0.6)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('retry', 'e', 'Should we retry?',
         '<p>Write <code>should_retry(status, attempt, max_tries)</code>. Return False if attempt + 1 &gt;= max_tries. Otherwise return True for 408, 429, 500, 502, 503 and 504, and False for any other status.</p>',
         '''
def should_retry(status, attempt, max_tries):
    # your code here
    pass
''', [('should_retry(503, 0, 4)', True), ('should_retry(429, 2, 4)', True), ('should_retry(503, 3, 4)', False), ('should_retry(400, 0, 4)', False), ('should_retry(200, 0, 4)', False)],
         '''
def should_retry(status, attempt, max_tries):
    if attempt + 1 >= max_tries:
        return False
    return status in {408, 429, 500, 502, 503, 504}
''', 'Check the try limit first, then the status set.', '<p>Getting this wrong either wastes money or hides real bugs.</p>')
K.assign('idem', 'm', 'An idempotent booking tool',
         '<p>Write a class <code>Booker</code> with a method <code>book(train, key)</code>. The first call with a new key adds train to <code>self.made</code> (a list) and returns "PNR-" followed by the number of bookings so far. A call with a key seen before returns the same string as the first time and books nothing. Test call: <code>run_bookings(calls)</code> is given, it returns the list of results plus the number of bookings.</p>',
         '''
class Booker:
    def __init__(self):
        self.made = []
        # your code here

    def book(self, train, key):
        # your code here
        pass

def run_bookings(calls):
    b = Booker()
    out = [b.book(t, k) for t, k in calls]
    return out + [len(b.made)]
''', [('run_bookings([["A", "k1"], ["A", "k1"], ["B", "k2"]])', ['PNR-1', 'PNR-1', 'PNR-2', 2]), ('run_bookings([])', [0]), ('run_bookings([["A", "x"], ["A", "y"]])', ['PNR-1', 'PNR-2', 2])],
         '''
class Booker:
    def __init__(self):
        self.made = []
        self.seen = {}

    def book(self, train, key):
        if key in self.seen:
            return self.seen[key]
        self.made.append(train)
        self.seen[key] = "PNR-" + str(len(self.made))
        return self.seen[key]

def run_bookings(calls):
    b = Booker()
    out = [b.book(t, k) for t, k in calls]
    return out + [len(b.made)]
''', 'Remember each key with its result in a dictionary.', '<p>Every tool with side effects in a real agent should work this way.</p>')

K.must('Parallel', 'Several tool_use blocks per reply. Run independent ones together (wall clock = slowest). All tool_result blocks in one user message.')
K.must('tool_choice', 'auto (default with tools), none (default without), any, tool (name). disable_parallel_tool_use. Newest models: forced any/tool give 400, use strict + auto.')
K.must('Retries', 'Retry 408, 429, 500, 502, 503, 504 with backoff random(0, min(cap, base 2<sup>n</sup>)). Never retry 4xx input errors unchanged. Cap tries.')
K.must('Idempotency', 'Unique key per action (run id + step). Repeat key returns the first result. Plus human approval for side effects.')
K.must('Caching', 'Read only tools with a time to live, never side effects. Stable tool order helps prompt caching.')

T = K.topic(
    slug='ag-toolloop', topic='ag-toolloop', step=(1, 'Tools and the tool loop', 'ag-t1', 'Designing tools models use well, and running the tool loop safely.', 'Tool use'),
    title='The tool loop in depth: parallel calls, retries and side effects', short='The tool loop in depth', badge='1.2', minutes=45,
    lead='Parallel tool calls and how to return their results, tool_choice and the newest model rules, timeouts, retries with backoff and jitter, idempotency keys for safe side effects, and caching, in Python and TypeScript.',
    desc='parallel tool use, tool_result, tool_choice, auto, any, none, forced tool use, disable_parallel_tool_use, strict tools, timeout, retry, exponential backoff, jitter, 429, Retry-After, idempotency key, side effects, caching, time to live, prompt caching, TypeScript',
    summary='Parallel calls, tool_choice, retries with backoff and jitter, idempotency and caching.',
    keywords=['parallel tool use', 'tool_choice', 'retry', 'idempotency'],
    recap='<p>Run independent tools together, return every result in one message, retry only what may pass, protect side effects with idempotency keys and cache read only tools.</p>',
    added='2026-12-07')
