# Chapter 12: the Claude API. Keys, the first call, system prompts and conversations, choosing a model and cost,
# streaming, JSON output, effort and caching, and handling errors. SDK code runs against a local stand-in API.
from ckit import part, show, cli, say, quiz, calc, panel, api_run

MODULE = ('🔌', 'Building with the API', 'claude-build-api', 'Call Claude from your own code: the Messages API, tools, agent loops and the Agent SDK.')

HELLO = '''
import anthropic

client = anthropic.Anthropic()   # reads ANTHROPIC_API_KEY from the environment

response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=1000,
    messages=[
        {"role": "user", "content": "What is the capital of India? One sentence."}
    ],
)

for block in response.content:
    if block.type == "text":
        print(block.text)

print("stop_reason:", response.stop_reason)
print("tokens in:", response.usage.input_tokens, "| tokens out:", response.usage.output_tokens)
'''

CHAT = '''
import anthropic

client = anthropic.Anthropic()

SYSTEM = """You are Pinky, a friendly maths tutor for a 9 year old.
Use short sentences and Indian examples like rupees and cricket.
Never give the final answer straight away. Give one hint at a time."""

history = []

def ask(text):
    history.append({"role": "user", "content": text})
    reply = client.messages.create(
        model="claude-sonnet-5-6",
        max_tokens=4000,           # room for thinking and for the answer
        system=SYSTEM,
        messages=history,          # the API remembers nothing, so send the whole chat each time
    )
    answer = "".join(block.text for block in reply.content if block.type == "text")
    history.append({"role": "assistant", "content": reply.content})   # keep the reply exactly as it came
    print("Child:", text)
    print("Pinky:", answer, "\\n")

ask("What is 3 times 4?")
ask("Is it 7?")
ask("Oh! Then it is 12?")
print("messages sent in the last request:", len(history) - 1)
'''

STREAM = '''
import anthropic

client = anthropic.Anthropic()

with client.messages.stream(
    model="claude-sonnet-5-6",
    max_tokens=4000,
    messages=[{"role": "user", "content": "Write a two line poem about monsoon rain."}],
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)    # words appear as they are written
    final = stream.get_final_message()

print("\\n\\nstop_reason:", final.stop_reason, "| tokens out:", final.usage.output_tokens)
'''

JSON_OUT = '''
import json
import anthropic

client = anthropic.Anthropic()

review = "Delivery was 2 days late but the mixer grinder works great. Box was damaged."

response = client.messages.create(
    model="claude-haiku-5-5",
    max_tokens=4000,
    messages=[{"role": "user", "content": f"Read this product review and fill in the fields.\\n\\n<review>{review}</review>"}],
    output_config={
        "format": {
            "type": "json_schema",
            "schema": {
                "type": "object",
                "properties": {
                    "sentiment": {"type": "string", "enum": ["positive", "mixed", "negative"]},
                    "issues": {"type": "array", "items": {"type": "string"}},
                    "stars": {"type": "integer"},
                },
                "required": ["sentiment", "issues", "stars"],
                "additionalProperties": False,
            },
        }
    },
)

text = next(block.text for block in response.content if block.type == "text")
data = json.loads(text)                       # valid JSON in the exact shape asked for
print(data)
print("needs follow-up:", data["sentiment"] != "positive" and len(data["issues"]) > 0)
'''

CACHE = '''
import anthropic

client = anthropic.Anthropic()
POLICY = open("leave-policy.md").read()   # a long document you send with every question

response = client.messages.create(
    model="claude-opus-5-6",
    max_tokens=4000,
    output_config={"effort": "low"},       # low | medium | high | xhigh | max
    system=[
        {"type": "text", "text": "Answer HR questions using only the policy below."},
        {"type": "text", "text": POLICY, "cache_control": {"type": "ephemeral"}},   # cache everything up to here
    ],
    messages=[{"role": "user", "content": "How many casual leaves do I get?"}],
)
print(next(block.text for block in response.content if block.type == "text"))
print("written to cache:", response.usage.cache_creation_input_tokens,
      "| read from cache:", response.usage.cache_read_input_tokens)
'''

ERRORS = '''
import anthropic

client = anthropic.Anthropic(max_retries=4)   # 429, 5xx and connection errors are retried for you (default 2)

try:
    response = client.messages.create(
        model="claude-sonnet-5-6",
        max_tokens=2000,
        messages=[{"role": "user", "content": "Summarise our refund policy"}],
    )
except anthropic.AuthenticationError:
    print("401: the API key is missing or wrong")
except anthropic.RateLimitError:
    print("429: too many requests, slow down and try later")
except anthropic.APIStatusError as e:
    print("API error", e.status_code, e.message)
else:
    if response.stop_reason == "max_tokens":
        print("The answer was cut off. Raise max_tokens.")
    elif response.stop_reason == "refusal":
        print("Claude declined this request.")
    else:
        print("".join(block.text for block in response.content if block.type == "text"))
'''

CODES = {
    'setup': cli('''
# 1. Create a key at platform.claude.com (Settings, then API keys)
# 2. Keep it in an environment variable, never in code
export ANTHROPIC_API_KEY="sk-ant-..."        # macOS / Linux
setx ANTHROPIC_API_KEY "sk-ant-..."          # Windows (open a new terminal after)

# 3. Install the Python SDK
pip install anthropic                        # Python
''', 'Get a key and install the SDK'),
    'hello': api_run(HELLO, 'Your first API call', {'replies': {'capital': 'The capital of India is New Delhi.'}}),
    'chat': api_run(CHAT, 'A tutor with a system prompt and memory of the chat', {
        'replies': {'oh!': 'Yes! 3 groups of 4 make 12. Well done, champion! 🏏',
                    'is it 7': 'Close, but 7 is what you get when you add 3 and 4. Times means groups. Try counting 4, 8, ...',
                    '3 times 4': 'Think of 3 overs where you score 4 runs in each. How many runs is that in total?'}}),
    'stream': api_run(STREAM, 'Stream the answer as it is written', {'default': 'Grey clouds hum a song on the tin roof,\nand the dry earth smells of first rain.'}),
    'json': api_run(JSON_OUT, 'Get JSON in a fixed shape', {'default': '{"sentiment": "mixed", "issues": ["late delivery", "damaged box"], "stars": 3}'}, log=False),
    'cache': api_run(CACHE, 'Effort and prompt caching', {'default': 'You get 12 casual leaves a year. (stand-in reply)'}, log=False,
                     more={'leave-policy.md': '# Leave policy\n\nCasual leave: 12 days a year.\nSick leave: 10 days a year.\n'}),
    'errors': show(ERRORS, 'errors.py: handle what can go wrong', lang='py', note='📄 Ready to copy'),
}

PARTS = [
    part('setup', '🔑', 'Get a key and install the SDK', '''
<h3>The company&rsquo;s fuel card</h3>
<p>A firm has five vans. In each glove compartment there is a card for filling up. The driver does not need any money and does not have to ask anyone. She drives up, fills the tank, holds out the card, and at the end of the month the firm gets a bill.</p>
<p>It is very practical, and that is exactly why nobody leaves the card lying on the dashboard. Whoever has it can fill up. The petrol pump does not ask whose van it is.</p>
<p>An <b>API key</b> is such a card.</p>
<p class="key">With the Claude API your own program talks to Claude, and the API key decides who pays, so it is kept as secret as a bank card.</p>
<p>Up to now a person has always been sitting in front of Claude and typing. The letters API stand for application programming interface. That is a counter for programs. Your shop, your little script, your app can go to it, hand in a text and get an answer. No window, no mouse.</p>
<p>You pay for what you use, just as with petrol. This has nothing to do with a subscription to claude.ai. They are two separate bills.</p>
<ol class="steps"><li>Sign in at <code>platform.claude.com</code> and add billing.</li><li>Create an API key.</li><li>Store it in the <code>ANTHROPIC_API_KEY</code> environment variable.</li><li>Install the official SDK.</li></ol>
[[setup]]
<p>Look at step 2. The key is put into an <b>environment variable</b>. That is a little note that is stuck to your computer and not to the program. The program looks to see what it says there. If you pass the program on, the note stays with you.</p>
<p>For your own computer there is also a way without a card: the small tool <code>ant</code> signs you in through the browser with <code>ant auth login</code>, and the SDK finds this login on its own. For a program that runs on a server you still take a key.</p>
<div class="cl-put"><b>Never</b> put the key in code, in a Git repository or in a web page. Anyone with the key can spend your money. Keep it in an environment variable or a secrets manager.</div>
<p>If it does happen, do not be ashamed, and be quick. Delete the key at the counter where you got it, and make a new one. It takes a minute. Deleting only the line from the code is not enough, because git remembers everything that was ever there.</p>
''', easy=True, kw=['API key', 'ANTHROPIC_API_KEY', 'pip install anthropic', 'Claude Console']),
    part('first', '👋', 'Your first call, line by line', '''
<h3>The slip in the sushi restaurant</h3>
<p>In some restaurants there is a slip of paper and a pencil on the table. You tick what you want, how many, and hand in the slip. A little later a tray comes, with the food and with the bill. If you have forgotten to fill in a line, the waiter brings the slip back.</p>
<p>A call to Claude is a slip like this. Three lines are compulsory.</p>
<p class="key">Every call says which model, how much it may write at most, and what the message is, and the reply brings the text, the reason for stopping and the bill.</p>
[[hello]]
<p><code>client</code> is the waiter. He finds the key on his own, so there is nothing about it in the program.</p>
<p>Then the slip. <code>model</code> says who is to answer. <code>max_tokens</code> says after how much text it has to stop. <code>messages</code> is a list, and in it is one single message, from the user.</p>
<p>What comes back is a tray with several things on it. The answer is not simply a text. It is a <b>list of blocks</b>. In one there may be text, in another there may be Claude&rsquo;s thinking, in a third a request for a tool. That is why the program goes through them and takes only those on which it says <code>text</code>. If you just grab the first one, one day you will get hold of the wrong one.</p>
<div class="tw"><table class="jt"><tr><th>Part</th><th>What it means</th></tr>
<tr><td><code>model</code></td><td>which Claude to use</td></tr>
<tr><td><code>max_tokens</code></td><td>the most it may write. A token is about three quarters of an English word.</td></tr>
<tr><td><code>messages</code></td><td>the conversation so far, as a list of user and assistant turns</td></tr>
<tr><td><code>response.content</code></td><td>a list of blocks. Check <code>block.type</code> before reading <code>.text</code>.</td></tr>
<tr><td><code>stop_reason</code></td><td><code>end_turn</code> (finished), <code>max_tokens</code> (cut off), <code>tool_use</code>, or <code>refusal</code> (Claude declined)</td></tr>
<tr><td><code>usage</code></td><td>tokens in and out, which is what you pay for</td></tr></table></div>
<p>At the bottom of the output are the last two lines, and beginners like to ignore them. <code>stop_reason: end_turn</code> means: I had finished. And the number of tokens is your bill, in and out separately.</p>
<p>One word about <code>max_tokens</code>. The newer models think before they answer, and this thinking counts too. If you set the limit at 100, it may be that Claude has thought and then there is no room left for the answer. So be generous. You pay only for what was really written, and not for the limit.</p>
''', easy=True, kw=['messages.create', 'model', 'max_tokens', 'messages', 'stop_reason', 'usage']),
    part('system', '🧑‍🏫', 'System prompts and conversations', '''
<h3>The stand-in at the theatre</h3>
<p>An actor has fallen ill. In the evening somebody stands in for him. He is good, but he was not there yesterday or the day before. So before the curtain goes up he gets two things. A sheet about his part: &ldquo;You are the uncle, grumpy, fond of the niece, never raises his voice.&rdquo; And the text of what has been said so far.</p>
<p>The next evening another stand-in comes. He too gets both.</p>
<p>That is what each call to Claude is like. Each time somebody comes who knows nothing about yesterday.</p>
<p class="key">The system prompt describes the role, and because the API remembers nothing, your program sends the whole conversation again with every call.</p>
[[chat]]
<p><code>SYSTEM</code> is the sheet with the part: Pinky, a maths tutor for a nine-year-old child, short sentences, only one hint at a time.</p>
<p><code>history</code> is the text so far. The function <code>ask</code> always does the same four things. It adds the new question. It sends <b>everything</b>. It takes the text out of the answer. And it adds the answer to the list, exactly as it came, so that next time it is part of the text.</p>
<p>Now look at the last line of the output. The child asked three questions, and nevertheless five messages were sent in the last call: three from the child and two from Pinky. After twenty questions it would be 39. So a long conversation gets more expensive with every sentence, even if the sentences are short.</p>
<p>Without the list the third question would have been a riddle. &ldquo;Oh! Then it is 12?&rdquo; Then what is? A stand-in who gets only this one line can do nothing with it.</p>
<div class="cl-put"><b>What goes in a system prompt:</b> who Claude is in this app, who the user is, the tone, the rules it must always follow, and the format of answers. The same advice as chapter 2 applies: be clear, give reasons, use examples and XML tags.</div>
''', easy=True, kw=['system prompt', 'conversation history', 'stateless', 'multi-turn']),
    part('models', '⚖️', 'Choose a model and know the cost', '''
<h3>The roller and the fine brush</h3>
<p>If you are painting a room, you take the broad roller for the wall. For the window frame you take a fine brush. You could paint the wall with the fine brush too. It would be wonderfully neat, and you would be finished at Easter.</p>
<p>There are four Claude models, and the question is not which is the best. The question is what you are painting.</p>
<p class="key">Take the smallest model that does your task well, and find out which one that is by trying it on your own examples.</p>
<div class="tw"><table class="jt"><tr><th>Model</th><th>Id</th><th>$ per million in / out</th><th>Good for</th></tr>
<tr><td>Fable 5.2</td><td><code>claude-fable-5-2</code></td><td>8 / 40</td><td>the hardest, longest tasks</td></tr>
<tr><td>Opus 5.6</td><td><code>claude-opus-5-6</code></td><td>4 / 20</td><td>complex agents, coding, deep analysis</td></tr>
<tr><td>Sonnet 5.6</td><td><code>claude-sonnet-5-6</code></td><td>2 / 10</td><td>most apps: strong and quick</td></tr>
<tr><td>Haiku 5.5</td><td><code>claude-haiku-5-5</code></td><td>0.10 / 0.50</td><td>sorting, extracting, high volume</td></tr></table></div>
<p>The two numbers in the third column are the price in dollars for a million tokens, first for what you send, then for what comes back. What comes back always costs more, five times as much here. A million tokens is about 750,000 English words, a whole shelf of novels.</p>
<p class="eq">cost = (input tokens × input price + output tokens × output price) ÷ 1,000,000</p>
<p>In words: count what you send, times the price for it. Count what comes back, times the price for that. Add them together, divide by a million.</p>
<div class="scenario"><b>🎫 Worked example: a support team</b>The team summarises 2,000 tickets a day, about 1,500 tokens in and 200 tokens out each, for 30 days.</div>
<p>We work it out once with Haiku. One ticket: 1,500 tokens in at 0.10 make 150. 200 tokens out at 0.50 make 100. Together 250, divided by a million, that is $0.00025. Times 2,000 tickets is 50 cents a day. Times 30 days is 15 dollars.</p>
<div class="tw"><table class="jt"><tr><th>Model</th><th>Per day</th><th>Per month</th></tr>
<tr><td>Fable 5.2</td><td>$40.00</td><td>$1,200</td></tr>
<tr><td>Opus 5.6</td><td>$20.00</td><td>$600</td></tr>
<tr><td>Sonnet 5.6</td><td>$10.00</td><td>$300</td></tr>
<tr><td>Haiku 5.5</td><td>$0.50</td><td>$15</td></tr></table></div>
<p>The same work, four prices: from 15 up to 1,200 dollars a month. If Haiku sums up the tickets well enough, then you would be paying 1,185 dollars for nothing. And if in one case out of ten it gets the customer&rsquo;s problem wrong, then the cheap model is the dear one. You find that out only by laying fifty real tickets next to each other.</p>
<p>The 200 tokens are a simplification, by the way. As the models think before they answer, a little more often comes back. Look at <code>usage</code> in your first hundred calls and put these numbers into the formula, instead of guessing.</p>
''', easy=True, kw=['models', 'pricing', 'Haiku', 'Sonnet', 'Opus', 'Fable', 'tokens', 'cost']),
    part('stream', '🌊', 'Streaming: show words as they arrive', '''
<h3>The subtitles in a live programme</h3>
<p>In a film that was made long ago the subtitles are finished. In a live programme somebody types along, and the words appear one after the other. You do not mind. On the contrary: you are reading already while the end of the sentence has not even been spoken.</p>
<p>If you had to wait until the whole programme was over and then got all the subtitles at once, you would have switched off long before.</p>
<p class="key">With streaming the answer arrives piece by piece while it is being written, so nobody sits in front of an empty window.</p>
[[stream]]
<p>The difference is small. Instead of <code>create</code> it says <code>stream</code>, and there is a loop that prints each little piece as soon as it arrives. In the end <code>get_final_message</code> gives you the whole answer once more in one piece, with the bill and the reason for stopping.</p>
<p>It is not finished any earlier. The last word comes at the same time as without streaming. But the first one comes after a second or two instead of after half a minute, and for a person who is waiting this is something quite different.</p>
<p>There is also a technical reason. If a line is silent for a long time, some device on the way may think that nobody is there any more, and hang up. For long answers you should therefore always use streaming, even if no person is watching.</p>
''', kw=['streaming', 'messages.stream', 'text_stream', 'get_final_message']),
    part('json', '🧾', 'Get JSON your code can trust', '''
<h3>The tray in the cutlery drawer</h3>
<p>Open a kitchen drawer in which everything lies loose. If you need a teaspoon, you rummage. Then put a tray in it, with a compartment for knives, one for forks, one for spoons. Now you can find the teaspoon in the dark.</p>
<p>For a program it is always dark. It cannot look at a friendly text and think to itself what was meant.</p>
<p class="key">With a JSON schema in <code>output_config.format</code> you lay down the compartments, and the answer comes back sorted into them.</p>
[[json]]
<p>It is about a review: delivered two days late, the mixer grinder works great, the box was damaged. A person immediately understands: a bit of both.</p>
<p>The schema has three compartments. <code>sentiment</code> accepts only three words, positive, mixed or negative. That is what <code>enum</code> stands for, a list of permitted answers. <code>issues</code> is a list of texts. <code>stars</code> is a whole number. All three must be there, and <code>additionalProperties: False</code> means: nothing else, please.</p>
<p>What comes back is <code>mixed</code>, two issues and 3 stars. The last line then makes a decision out of it: not positive <b>and</b> at least one issue, so somebody should get in touch. The program can do that, because it knows exactly in which compartment to look.</p>
<p>A warning goes with it. The schema makes sure that the <b>shape</b> is right. It does not make sure that the content is true. In the compartment for stars there will always be a number, even if the customer had given none at all. If something may be missing, then provide a compartment for that.</p>
''', kw=['structured outputs', 'json_schema', 'output_config', 'JSON']),
    part('cache', '💾', 'Effort and prompt caching', '''
<h3>The reading room</h3>
<p>In a library there is a reading room. Somebody has asked for a heavy book from the cellar, and it is lying open on the desk. If the next question comes within the next few minutes, she only has to turn a page. If she goes home, the book is carried back to the cellar. Tomorrow it has to be fetched again.</p>
<p>Your program often sends the same thick book with every question: a policy with 60 pages, a manual, the rules for the answers. Each time it is carried up from the cellar, and each time you pay for that.</p>
<p class="key">Prompt caching leaves the unchanged beginning of your prompt lying on the desk for a few minutes, and reading it again costs only a small part of the price.</p>
<ul><li><b>Effort</b> (<code>output_config.effort</code>) sets how hard Claude thinks: <code>low</code>, <code>medium</code>, <code>high</code>, <code>xhigh</code> or <code>max</code>. Opus 5.6, Sonnet 5.6 and Haiku 5.5 use <code>medium</code> if you say nothing, Fable 5.2 uses <code>high</code>. Low is faster and cheaper, high is better for hard problems.</li>
<li><b>Prompt caching</b> stores the start of a prompt you send again and again, such as a long policy. Later calls read it from the cache at a fraction of the price: $0.20 per million instead of $4 on Opus 5.6.</li></ul>
[[cache]]
<p>The one line that matters is <code>cache_control</code>. It says: everything up to here is to remain on the desk.</p>
<p>Carrying it up the first time costs a little more than usual, one and a quarter times the price. After that each reading on Opus costs a twentieth. The desk is cleared after five minutes without a question, and each question starts the five minutes again.</p>
<p>An example with numbers: a policy with 50,000 tokens, 400 questions a day. Without the cache that is 20 million tokens at 4 dollars, so 80 dollars a day. With reading from the cache at 0.20 dollars it is 4. The 76 dollars in between are the reason for this section.</p>
<p>But the beginning has to be <b>exactly</b> the same, letter for letter. If you put the time of day at the very top, there is a different book each time. So put what stays the same at the front, and what changes at the back.</p>
<p>And the effort, in the same program? That is the question of how long somebody ponders. For &ldquo;How many days of casual leave do I get?&rdquo; nobody needs to sit in the armchair with a pipe. <code>low</code> is enough.</p>
''', kw=['effort', 'prompt caching', 'cache_control', 'ephemeral', 'cache_read_input_tokens']),
    part('errors', '🧯', 'When things go wrong', '''
<h3>Four ways of not getting through</h3>
<p>You ring up a tradesman. It may be engaged. Then you try again in five minutes. It may be that there is no such number. Then trying again is of no use, and you have to look for the mistake with yourself. It may be that he says: &ldquo;I don&rsquo;t do that kind of thing.&rdquo; And it may be that the line goes dead in the middle of a sentence.</p>
<p>Four cases, and a sensible person does something different each time. Your program should do so too.</p>
<p class="key">Temporary errors are repeated by the SDK on its own, mistakes in your request you have to repair, and a successful call can still be cut off or declined.</p>
[[errors]]
<p><code>max_retries=4</code> in the first line is the patience. The SDK waits a moment, tries again, waits a little longer, and so on. For &ldquo;engaged&rdquo; that is all you need.</p>
<p>The <code>except</code> lines are for what is left over. No valid key: trying again would be pointless.</p>
<p>And then comes the part that many forget, the one after <code>else</code>. The call has worked, no error far and wide, and still you have to look. At <code>max_tokens</code> the line went dead in the middle of the sentence. At <code>refusal</code> Claude has declined. Only when it is neither of the two do you take the text.</p>
<div class="tw"><table class="jt"><tr><th>Code</th><th>Meaning</th><th>What to do</th></tr>
<tr><td>400</td><td>the request is wrong</td><td>read the message, fix the field</td></tr>
<tr><td>401</td><td>bad or missing key</td><td>check <code>ANTHROPIC_API_KEY</code></td></tr>
<tr><td>429</td><td>rate limit</td><td>the SDK retries. Slow down if it keeps happening.</td></tr>
<tr><td>500, 529</td><td>server busy or error</td><td>the SDK retries. Try again later.</td></tr></table></div>
<p>Remember it by the first digit. With a 4 the mistake is usually on your side, with a 5 on the other. The 429 is the exception: that one means that you are dialling too fast.</p>
<h3>A second example: the campsite near Cuenca</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Lucía&rsquo;s father has a campsite near Cuenca, with 70 pitches among pine trees. The bookings arrive by e-mail, in five languages, and every evening he sits there with a dictionary. &ldquo;Arrival Friday, 2 adults, 1 tent, 1 big dog but he is very calm.&rdquo;</p>
<p>Lucía is studying something with computers and has a week off. She writes a little program that reads each e-mail and fills four compartments: day of arrival, number of nights, number of people, animals yes or no. She takes Haiku, because it is a simple sorting task, and a JSON schema.</p>
<p>She tests it with 30 old e-mails for which her father knows the right answer. 26 are correct. The four wrong ones all have the same mistake: &ldquo;next Friday&rdquo;. Claude had put in some Friday or other. Lucía thinks it over. Where should it have known from which day it was? The API knows nothing about today. So she writes a line at the front of each e-mail: &ldquo;This message was received on Tuesday, 14 April 2026.&rdquo; Now 30 are right.</p>
<p>Then she sees that the compartment for nights always has a number in it, even where nobody had written one. Usually 2. It is a sensible guess, and it is a guess. She adds a compartment with the name <code>missing</code>, a list of everything that is not in the e-mail. If anything is in it, the program drafts a friendly question in the language of the guest. Her father reads it and presses send.</p>
<p>He wants to know what it costs. She works it out on the back of a map. 40 e-mails a day, each with about 900 tokens in and 300 out. 900 times 0.10 is 90, 300 times 0.50 is 150, together 240, times 40 is 9,600, divided by a million. Not quite one cent a day. For a season of 150 days it is 1 dollar 44.</p>
<p>&ldquo;And what if somebody finds this key of yours?&rdquo; he asks. He has been listening. Lucía looks at her program. The key is in the second line. She had only wanted to try something out quickly, on Monday, and on Tuesday she had sent the file to a friend. She deletes the key, makes a new one, and puts it where it belongs.</p>
<p>In August a family arrives with the big dog. It really is very calm. It lies down across the entrance to the washrooms and does not move until Sunday.</p>
<h3>A wrong belief: the API remembers our conversation</h3>
<p>It feels like that, because in the app Claude does know what you said a minute ago. But there the app sends the conversation along each time. If your program sends only the last sentence, Claude knows only the last sentence. Everything it is to know has to be on the slip.</p>
<h3>What you should take with you</h3>
<p>A call is a slip with a model, a limit and messages. The answer is a list of blocks, with a reason for stopping and a bill. The system prompt is the part, the list of messages is the text so far, and you send both each time. Choose the smallest model that is good enough, and check this on real examples. Stream long answers, give your program compartments with a schema, leave the thick book on the desk, and look at <code>stop_reason</code> before you believe the text.</p>
<p>Something for today: work out what your own idea would cost. Guess how many requests a day, how long they are and how long the answers are, and put the numbers into the formula. For most ideas you will be surprised at how little it is.</p>
''', kw=['errors', '429', 'retries', 'max_tokens', 'refusal']),
]

INFO = {'title': 'The Claude API in one page', 'panels': [
    panel([['e', '🔑'], ['t', 'ANTHROPIC_API_KEY', {'b': 1, 'size': 11}]], 'Key', 'From platform.claude.com.', 'Only in the environment.'),
    panel([['e', '📨'], ['t', 'messages.create', {'b': 1}]], 'Call', 'model, max_tokens, messages.', 'Optional system prompt.'),
    panel([['e', '🧾'], ['t', 'json_schema', {'b': 1}]], 'Shape', 'JSON your code can trust.', 'Stream long answers.'),
    panel([['e', '💰'], ['t', 'usage', {'b': 1}]], 'Cost', 'Pay per token in and out.', 'Haiku for volume, Opus for hard.')],
    'remember': 'The API remembers nothing. Your code sends the history every time.'}

REAL = [
    ['🛍️', 'An online store', 'Sends each new review to Haiku with a JSON schema. Mixed and negative reviews with issues go straight to the support queue.'],
    ['📚', 'An edtech startup', 'Built a maths tutor like Pinky above with a system prompt and saved chat history, then streamed answers to the app.'],
    ['🏢', 'An HR team', 'Caches a 60 page policy in the system prompt so each employee question costs a fraction of the first one.'],
]

SAY = [
    say('top', 'Welcome', 'This chapter calls Claude from your own code with the Messages API, step by step.',
        'यह अध्याय आपके code से Messages API के ज़रिए Claude को बुलाता है।',
        'ಈ ಅಧ್ಯಾಯ ನಿಮ್ಮ code ನಿಂದ Messages API ಮೂಲಕ Claude ಅನ್ನು ಕರೆಯುತ್ತದೆ.',
        'ଏହି ଅଧ୍ୟାୟ ଆପଣଙ୍କ code ରୁ Messages API ଦ୍ୱାରା Claude କୁ ଡାକେ।',
        'يستدعي هذا الفصل Claude من شيفرتك عبر واجهة الرسائل خطوة بخطوة.',
        'Dieses Kapitel ruft Claude Schritt für Schritt aus deinem Code über die Messages API auf.'),
    say('setup', 'Setup', 'Create a key, keep it in an environment variable, and install the SDK.',
        'Key बनाएँ, environment variable में रखें, SDK install करें।',
        'Key ರಚಿಸಿ, environment variable ನಲ್ಲಿ ಇಡಿ, SDK install ಮಾಡಿ.',
        'Key ତିଆରି କରି environment variable ରେ ରଖନ୍ତୁ, SDK install କରନ୍ତୁ।',
        'أنشئ مفتاحًا واحفظه في متغير بيئة وثبّت الحزمة.',
        'Erstelle einen Schlüssel, lege ihn in eine Umgebungsvariable und installiere das SDK.'),
    say('first', 'First call', 'Send a model, max tokens and messages. Read the text blocks, the stop reason and the token usage.',
        'Model, max_tokens और messages भेजें। Text, stop_reason और usage पढ़ें।',
        'Model, max_tokens, messages ಕಳುಹಿಸಿ. Text, stop_reason, usage ಓದಿ.',
        'Model, max_tokens ଓ messages ପଠାନ୍ତୁ। Text, stop_reason ଓ usage ପଢନ୍ତୁ।',
        'أرسل النموذج والحد الأقصى والرسائل، ثم اقرأ النص وسبب التوقف والاستهلاك.',
        'Sende Modell, max_tokens und Nachrichten. Lies Text, Stoppgrund und Verbrauch.'),
    say('system', 'System prompt', 'The system prompt sets the role. The API remembers nothing, so send the whole history each time.',
        'System prompt भूमिका तय करता है। पूरा history हर बार भेजें।',
        'System prompt ಪಾತ್ರ ನಿರ್ಧರಿಸುತ್ತದೆ. ಪೂರ್ಣ history ಪ್ರತಿಬಾರಿ ಕಳುಹಿಸಿ.',
        'System prompt ଭୂମିକା ସ୍ଥିର କରେ। ପୂରା history ପ୍ରତିଥର ପଠାନ୍ତୁ।',
        'موجّه النظام يحدد الدور، والواجهة لا تتذكر، فأرسل السجل كاملًا كل مرة.',
        'Der Systemprompt legt die Rolle fest. Sende jedes Mal den ganzen Verlauf.'),
    say('models', 'Models', 'Haiku is cheapest, Sonnet suits most apps, Opus and Fable handle the hardest work. Cost is tokens times price.',
        'Haiku सबसे सस्ता, Sonnet ज़्यादातर apps के लिए, Opus कठिन काम के लिए।',
        'Haiku ಅಗ್ಗ, Sonnet ಹೆಚ್ಚಿನ apps ಗೆ, Opus ಕಠಿಣ ಕೆಲಸಕ್ಕೆ.',
        'Haiku ଶସ୍ତା, Sonnet ଅଧିକାଂଶ apps ପାଇଁ, Opus କଠିନ କାମ ପାଇଁ।',
        'Haiku الأرخص وSonnet لمعظم التطبيقات وOpus للأصعب.',
        'Haiku ist am günstigsten, Sonnet für die meisten Apps, Opus für das Schwerste.'),
    say('stream', 'Streaming', 'Streaming shows words as they arrive and avoids timeouts on long answers.',
        'Streaming शब्दों को आते ही दिखाता है।',
        'Streaming ಪದಗಳನ್ನು ಬಂದಂತೆ ತೋರಿಸುತ್ತದೆ.',
        'Streaming ଶବ୍ଦ ଆସୁଆସୁ ଦେଖାଏ।',
        'البث يعرض الكلمات فور وصولها.',
        'Streaming zeigt Wörter sofort an.'),
    say('json', 'JSON', 'A JSON schema in output config makes the reply valid JSON in exactly that shape.',
        'Output config में JSON schema देने से जवाब सही JSON होता है।',
        'Output config ನಲ್ಲಿ JSON schema ಕೊಟ್ಟರೆ ಸರಿಯಾದ JSON ಬರುತ್ತದೆ.',
        'Output config ରେ JSON schema ଦେଲେ ଠିକ୍ JSON ଆସେ।',
        'مخطط JSON في الإعدادات يجعل الرد JSON صالحًا بالشكل المطلوب.',
        'Ein JSON-Schema sorgt für gültiges JSON in genau dieser Form.'),
    say('cache', 'Effort and caching', 'Effort sets how hard Claude thinks. Caching makes a repeated long prompt much cheaper.',
        'Effort सोचने की गहराई तय करता है। Caching दोहराए prompt को सस्ता करता है।',
        'Effort ಆಲೋಚನೆಯ ಆಳ, caching ಪುನರಾವರ್ತಿತ prompt ಅಗ್ಗ.',
        'Effort ଚିନ୍ତାର ଗଭୀରତା, caching ପୁନରାବୃତ୍ତ prompt ଶସ୍ତା କରେ।',
        'الجهد يحدد عمق التفكير والتخزين المؤقت يخفض كلفة الموجّه المكرر.',
        'Effort steuert die Denktiefe, Caching verbilligt wiederholte Prompts.'),
    say('errors', 'Errors', 'The SDK retries rate limits and server errors. Check the stop reason for cut off answers and refusals.',
        'SDK 429 और 5xx पर फिर कोशिश करता है। Stop reason जाँचें।',
        'SDK 429, 5xx ಗೆ ಮರುಪ್ರಯತ್ನಿಸುತ್ತದೆ. Stop reason ನೋಡಿ.',
        'SDK 429 ଓ 5xx ରେ ପୁଣି ଚେଷ୍ଟା କରେ। Stop reason ଦେଖନ୍ତୁ।',
        'تعيد الحزمة المحاولة عند 429 و5xx. افحص سبب التوقف.',
        'Das SDK wiederholt bei 429 und 5xx. Prüfe den Stoppgrund.'),
    say('practice', 'Practice', 'Test yourself on tokens, prices and message lists.',
        'Tokens, कीमत और message lists का अभ्यास।',
        'Tokens, ಬೆಲೆ, message lists ಅಭ್ಯಾಸ.',
        'Tokens, ମୂଲ୍ୟ ଓ message lists ଅଭ୍ୟାସ।',
        'تدرّب على حساب الرموز والكلفة وبناء قوائم الرسائل.',
        'Übe Tokens, Preise und Nachrichtenlisten.'),
]

QUIZ = [
    quiz('e', 'Where should your API key live?', ['In an environment variable', 'In the code', 'In the README', 'In a web page'], 0, 'Keep it secret.', 'The SDK reads ANTHROPIC_API_KEY.'),
    quiz('e', 'Which three fields does every messages.create call need?', ['model, max_tokens, messages', 'key, prompt, model', 'system, tools, model', 'model, temperature, user'], 0, 'Model, limit, conversation.', 'system and tools are optional.'),
    quiz('e', 'Does the API remember earlier calls?', ['No, send the history each time', 'Yes, for one hour', 'Yes, forever', 'Only with Opus'], 0, 'Stateless.', 'Your code keeps the history.'),
    quiz('m', 'stop_reason is max_tokens. What happened?', ['The answer was cut off', 'It finished normally', 'It wants a tool', 'It refused'], 0, 'It hit the limit.', 'Raise max_tokens or ask for less.'),
    quiz('m', 'Which model is cheapest for sorting thousands of short messages?', ['claude-haiku-5-5', 'claude-fable-5-2', 'claude-opus-5-6', 'claude-sonnet-5-6'], 0, 'High volume.', 'Haiku is built for fast, simple, high volume work.'),
    quiz('m', 'Why stream a long answer?', ['Show text sooner and avoid timeouts', 'It is cheaper', 'It is more accurate', 'It skips the key'], 0, 'Speed for the user.', 'Streaming sends text as it is written.'),
    quiz('h', 'What guarantees the reply is valid JSON in your shape?', ['output_config.format with a json_schema', 'Asking nicely', 'A higher max_tokens', 'Streaming'], 0, 'Structured outputs.', 'The schema constrains the output.'),
    quiz('h', 'What does cache_control on a long system block do?', ['Later calls read that prefix cheaply', 'Hides it from Claude', 'Saves it to disk', 'Deletes it after use'], 0, 'Prompt caching.', 'Cache reads cost a small fraction of normal input.'),
    quiz('x', 'Which errors does the SDK retry on its own?', ['429, 5xx and connection errors', '400 and 401', 'Only 404', 'None'], 0, 'Temporary ones.', 'Fix 400 and 401 yourself.'),
    quiz('x', 'Which effort value is best for a quick, simple extraction?', ['low', 'max', 'xhigh', 'high'], 0, 'Speed and cost.', 'Low effort answers faster and cheaper.'),
]

CALC = [
    calc('e', 'A call uses 2,000 input tokens on Sonnet 5.6 at $2 per million. Input cost in dollars?', '0.004', 'Tokens times price, divided by a million.', ['<span class="eq">2,000 × 2 ÷ 1,000,000 = 0.004</span>'], alt=['$0.004']),
    calc('e', 'It also writes 500 tokens at $10 per million. Output cost in dollars?', '0.005', 'Same formula.', ['<span class="eq">500 × 10 ÷ 1,000,000 = 0.005</span>'], alt=['$0.005']),
    calc('m', '2,000 tickets a day, 1,500 tokens in and 200 out each, for 30 days. How many dollars a month on Haiku 5.5?', '15', 'Use the cost formula, then times 30.', ['<span class="eq">2,000 × (1,500 × 0.10 + 200 × 0.50) ÷ 10⁶ × 30 = 15</span>'], alt=['$15']),
    calc('m', 'And Sonnet 5.6 for the same job, per month?', '300', 'Same formula with $2 and $10.', ['<span class="eq">2,000 × (1,500 × 2 + 200 × 10) ÷ 10⁶ × 30 = 300</span>'], alt=['$300']),
    calc('h', 'In the tutor run, how many messages were in the last request?', '5', 'Read the last line.', ['Three child turns and two Pinky turns.']),
    calc('x', 'A 50,000 token policy is read 400 times a day on Opus 5.6. Saving per day with cache reads at $0.20 instead of $4 per million?', '76', 'Tokens per day × price difference.', ['<span class="eq">50,000 × 400 × (4 − 0.20) ÷ 10⁶ = 76</span>'], alt=['$76']),
]

EX = []

T = {
    'slug': 'claude-api', 'title': 'The Claude API Step by Step', 'short': 'Claude API', 'emoji': '🧩', 'module': MODULE, 'minutes': 20,
    'lead': 'Get a key and install the SDK, make your first call and read every field of the reply, build a tutor with a system prompt and chat history, choose a model and price a job, stream answers, get JSON in a fixed shape, use effort and prompt caching, and handle errors.',
    'plain': 'The API is a way for your own program to send Claude a message and get the answer back, the same as chatting, but from code.',
    'desc': 'Claude API tutorial with the Python SDK: API keys, messages.create, system prompts, conversation history, model choice and pricing, streaming, JSON structured outputs, effort, prompt caching and error handling.',
    'summary': 'API keys and SDK install, a first call with every response field explained, a tutor with a system prompt and history, models and prices with a worked cost table, streaming, json_schema outputs, effort and cache_control, and error codes with retries.',
    'keywords': ['Claude API', 'Messages API', 'anthropic', 'messages.create', 'system prompt', 'streaming', 'structured outputs', 'pricing', 'prompt caching', 'effort', 'errors'],
    'parts': PARTS, 'codes': CODES, 'info': INFO, 'real': REAL, 'say': SAY, 'quiz': QUIZ, 'calc': CALC, 'ex': EX,
}
