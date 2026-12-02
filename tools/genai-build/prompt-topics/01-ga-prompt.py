# Prompts 1.1: prompt engineering. Checked against Anthropic's prompt engineering documentation (be clear and direct,
# use examples, give Claude a role with a system prompt, use XML tags, let Claude say it does not know, put long
# documents before the question), OpenAI's prompt engineering guide (write clear instructions, provide reference
# text, split complex tasks), Brown et al. (GPT-3, 2020, few shot prompting in context), and the Google Gemini prompting
# strategies guide. The prompt template code is plain Python string formatting.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab

chapter('ga-prompt')
K = Kit()

K.code('template', r'''
# A reusable prompt template: fixed instructions, variable parts filled in safely
TEMPLATE = """You are a friendly science teacher for {age} year olds.
Summarise the article inside <article> tags in {n} bullet points, under {words} words in total.
Use only facts from the article. If something is unclear, write "The article does not say."

<article>
{article}
</article>"""

article = "Plants make their own food using sunlight, water and carbon dioxide. This is called photosynthesis."
prompt = TEMPLATE.format(age=12, n=3, words=60, article=article)
print(prompt)
print("\nprompt length:", len(prompt), "characters, about", round(len(prompt) / 4), "tokens")
''')

K.code('messages', r'''
# The message list most chat APIs use: a system prompt plus alternating user and assistant turns
system = "You are a concise travel assistant. Answer in at most two sentences."
messages = [
    {"role": "user", "content": "Best month to visit Kerala?"},
    {"role": "assistant", "content": "October to March, when it is cooler and drier."},
    {"role": "user", "content": "And for the monsoon festivals?"},     # depends on the earlier turns
]
print("system:", system)
for m in messages:
    print(f"{m['role']:9s}: {m['content']}")
print("The API is stateless: you send the whole list every time, so the model can see the earlier turns.")
''')

K.code('compare', r'''
# Testing prompts: run two versions on the same inputs and score them with simple checks (made up outputs)
outputs = {
    "v1 (vague)": ["Plants are cool and make food...", "Photosynthesis is a process that plants use. It is very important for life on Earth and many other things too."],
    "v2 (clear)": ["- Plants make food from sunlight.", "- Plants use water and carbon dioxide.\n- This is called photosynthesis."],
}
def score(text):
    checks = [text.strip().startswith("-"), len(text.split()) <= 20, "photosynthesis" in text.lower() or "food" in text.lower()]
    return sum(checks)

for name, outs in outputs.items():
    s = [score(o) for o in outs]
    print(f"{name:11s} scores per input {s}  average {sum(s) / len(s):.1f} of 3")
''')

FIRST_PROMPT = '''import anthropic

client = anthropic.Anthropic()
reply = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=1000,
    system="You are a friendly science teacher for 12 year olds.",
    messages=[{
        "role": "user",
        "content": "<article>Plants make food from sunlight...</article>\\n\\n"
                   "Summarise the article in 3 bullet points, under 60 words. "
                   "Use only facts from the article.",
    }],
)
print(reply.content[0].text)'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What a prompt is, and why wording matters', f'''
{talk('A prompt is everything you send the model: your instructions, any documents, examples and the question. The model cannot read your mind. It only sees the text you give it, and it fills every gap with its best guess. Ask for a summary and you might get two lines or two pages, for an expert or for a child. Prompt engineering is simply writing so clearly that the model does not have to guess. A good test from Anthropic’s guidance: show your prompt to a smart colleague who knows nothing about your project. If they would be confused about what you want, so will the model. In the animation, paste your own prompt and see which building blocks it has.')}
{wwh('Prompt engineering is the craft of writing instructions, context and examples so a model reliably produces the output you need.',
     'The same model can be useless or excellent depending on the prompt. Clear prompts are the cheapest way to improve quality, long before fine tuning.',
     'State the role, the task, the context, the format, examples and the boundaries. Separate instructions from material with tags. Test on real inputs and keep improving.')}
{viz('gaprompt')}
{scene('ordering food for a friend', '<p>“Get me something to eat” could mean a samosa or a three course dinner. “Get me a vegetarian wrap under 200 rupees, no onions, from the place near the station” always gets the right thing. Models need the second kind of request.</p>')}
''', kw=['prompt', 'prompt engineering', 'clear instructions', 'context', 'role', 'format', 'examples'])

K.lesson('blocks', 'The building blocks of a good prompt', f'''
{talk('Most strong prompts contain the same few parts. A role tells the model who to be, such as a careful lawyer or a patient tutor, and it changes tone and depth. The task is the action, stated with a clear verb. Context explains who the answer is for and why, so the model can judge what matters. The format says what shape the answer takes and how long it is. Examples show exactly what good looks like, and models copy examples closely. Boundaries say what to avoid and, most importantly, what to do when unsure, which cuts down made up answers. Finally, delimiters such as XML style tags keep pasted material apart from your instructions. You will not need all seven every time, but check for each one.')}
{table(['Block', 'Weak', 'Strong'], [
    ['Role', '(none)', 'You are a patient maths tutor for 10 year olds.'],
    ['Task', 'Help with this.', 'Explain why 3/4 is bigger than 2/3.'],
    ['Context', '(none)', 'The student keeps comparing the bottom numbers only.'],
    ['Format', '(none)', 'Two short paragraphs and one drawing described in words.'],
    ['Examples', '(none)', 'Like this: “Imagine a pizza cut into 4 slices...”'],
    ['Boundaries', '(none)', 'Do not give the rule without a picture. If unsure, ask one question.'],
    ['Delimiters', 'Pasted text mixed in', 'The student’s work is inside &lt;work&gt; tags.']])}
{run('template')}
{note('Put long documents first and your question at the end. Anthropic’s guidance says this can noticeably improve answers on long inputs.', 'tip')}
''', kw=['role prompting', 'system prompt', 'task', 'context', 'output format', 'examples', 'boundaries', 'XML tags', 'delimiters', 'prompt template'])

K.lesson('system', 'System prompts and conversations', f'''
{talk('Chat APIs take a list of messages. The system prompt sets the stage for the whole conversation: the role, the rules and any facts the model should always keep in mind. Then come alternating user and assistant messages. One surprise for beginners: the API remembers nothing between calls. To continue a conversation you send the whole list again, including the model’s earlier replies. That is why long chats get slower and more expensive, and why apps trim or summarise old turns. Put stable instructions in the system prompt, and the changing request in the latest user message.')}
{run('messages')}
{api('first_prompt.py', FIRST_PROMPT, {7: 'The system prompt holds the role and lasting rules.', 10: 'Material goes inside tags, before the instructions.', 11: 'The task, format, length and boundary are explicit.', 15: 'The reply is a list of content blocks. The first is text here.'})}
{note('Do not put secrets such as passwords or private keys in a system prompt. Users can sometimes coax a model into revealing it. OWASP lists system prompt leakage as LLM07 in its 2025 Top 10 for LLM applications.', 'warn')}
''', kw=['system prompt', 'messages', 'user role', 'assistant role', 'stateless API', 'conversation history', 'system prompt leakage'])

K.lesson('fewshot', 'Show, do not just tell: few shot examples', f'''
{talk('The GPT-3 paper in 2020 showed that a model can learn a new task from a few examples placed in the prompt, with no training at all. This is called in context learning, or few shot prompting. Zero shot means no examples, one shot means one, few shot means several. Examples are powerful because the model copies their style, length and structure very closely. That is also the danger: if all your examples are short and positive, the model will lean short and positive. Choose examples that are varied, cover tricky edge cases, and match exactly the format you want back. Wrap them in tags so the model knows where examples end and the real input begins.')}
{versus('How many examples', ['', 'Zero shot', 'Few shot'], [
    ['Prompt', 'Only instructions', 'Instructions plus 2 to 5 worked examples'],
    ['Good for', 'Common tasks the model already knows', 'Your own format, style or labels'],
    ['Risk', 'Format drifts between answers', 'Model over copies the examples'],
    ['Cost', 'Fewest tokens', 'More tokens per call (cache them)']],
    'Start zero shot, add examples when the format or labels drift.')}
{steps('A few shot classification prompt', [
    'Instruction: Label each support message as billing, technical or other. Answer with the label only.',
    '&lt;example&gt; Message: I was charged twice. Label: billing &lt;/example&gt;',
    '&lt;example&gt; Message: The app crashes on login. Label: technical &lt;/example&gt;',
    '&lt;example&gt; Message: Do you have a office in Pune? Label: other &lt;/example&gt;',
    'Message: My card was declined but money left my account. Label:'])}
''', kw=['few shot', 'zero shot', 'one shot', 'in context learning', 'examples', 'GPT-3', 'example bias'])

K.lesson('iterate', 'Prompts are code: test and iterate', f'''
{talk('A prompt that worked on one example can fail on the next hundred. Treat prompts like code. Write down what success means, collect a small set of real test inputs, including hard and odd ones, run every prompt version on all of them and compare scores. Change one thing at a time. Keep prompts in version control with notes on why each change was made. The program below compares a vague and a clear prompt on the same inputs with three simple checks. The Production section covers evaluation in depth, including using a model as a judge.')}
{run('compare')}
{steps('A simple prompt improvement loop', [
    'Write the success criteria: what a perfect answer must contain and must not contain.',
    'Collect 10 to 50 real inputs, including edge cases.',
    'Run the current prompt on all of them and score each output.',
    'Read the failures and change one thing in the prompt.',
    'Run again on the whole set. Keep the change only if the score went up and nothing broke.'])}
{lab('Your first prompt experiment', 'Pick a task you do every week, such as summarising meeting notes. Write a one line prompt and a full prompt with all seven building blocks. Run both on five real notes in any chat app and compare the answers side by side. Write down which block made the biggest difference.')}
''', kw=['prompt testing', 'iteration', 'evaluation set', 'version control', 'success criteria', 'regression'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner writes clear requests with a task, context and format. A student uses roles, examples, tags and templates. A professional builds prompt libraries with test sets and version control, and measures every change. An expert optimises prompts automatically, studies robustness to rewording and designs prompts for agents and long running tasks.')}
{ladder(
    '<p>Say exactly what you want, who it is for, and how long it should be. Give an example if you can.</p>',
    '<p>Role in the system prompt, task verb, context, format, few shot examples, boundaries for uncertainty, and XML tags around documents.</p>',
    '<p>Templates in version control, test sets with scores, one change at a time, caching long stable prefixes, and guarding against prompt injection in pasted text.</p>',
    '<p>Automatic prompt optimisation (for example DSPy), sensitivity of models to small wording changes, prompts for long horizon agents, and prompt based evaluation.</p>')}
{grow('Write clear, complete prompts.', 'Use templates, examples and tags.', 'Test, version and optimise prompts at scale.')}
''', kw=['beginner', 'expert', 'DSPy', 'prompt optimisation', 'robustness'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Prompt</b>: everything the model sees. Write so it does not have to guess (the smart colleague test).',
    '<b>Seven blocks</b>: role, task, context, format, examples, boundaries (what to do when unsure), delimiters.',
    '<b>System prompt</b> holds the role and lasting rules. APIs are stateless: resend the whole message list.',
    '<b>Few shot</b>: examples teach format and labels in context (GPT-3, 2020). Vary them to avoid copying bias.',
    '<b>Long documents first</b>, question last. Wrap material in tags.',
    '<b>Test</b> prompts on a fixed set, change one thing at a time, keep them in version control.'],
    'Prompts 1.2: advanced prompting, chain of thought and prompt chaining.')}
{files('Two tasks: fill a prompt template safely and check a prompt for building blocks.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a prompt?', ['The model’s weights', 'Everything you send the model: instructions, material, examples and question', 'Only the question', 'The API key'], 1, 'All input.', 'The model sees nothing else.')
K.quiz('e', 'Which prompt is clearer?', ['Summarise this.', 'Summarise this article in 3 bullet points for 12 year olds, under 60 words.', 'Do your best.', 'Help.'], 1, 'Specific.', 'Task, audience, format and length are stated.')
K.quiz('e', 'What does a system prompt usually hold?', ['The user’s latest question', 'The role and lasting rules for the conversation', 'The API key', 'The answer'], 1, 'Stage setting.', 'It applies to the whole conversation.')
K.quiz('m', 'Why wrap a pasted document in tags like &lt;article&gt;?', ['To make it bold', 'To keep material apart from instructions', 'To save tokens', 'It is required by HTML'], 1, 'Separation.', 'The model can tell what to follow and what to read.')
K.quiz('m', 'What is few shot prompting?', ['Training the model again', 'Putting a few examples of the task in the prompt', 'Asking several models', 'Using a short prompt'], 1, 'In context learning.', 'Shown in the GPT-3 paper, 2020.')
K.quiz('m', 'All your examples are short. What may happen?', ['Nothing', 'The model leans towards short answers', 'The model refuses', 'The API errors'], 1, 'Copying.', 'Models mirror examples closely.')
K.quiz('m', 'Why must you resend earlier messages in each API call?', ['For billing', 'The API is stateless and remembers nothing between calls', 'To test the model', 'It is optional'], 1, 'No memory.', 'The model only sees what you send now.')
K.quiz('h', 'Where should a long document go relative to the question?', ['After the question', 'Before the question, with the question at the end', 'In a separate call', 'It does not matter at all'], 1, 'Documents first.', 'Recommended in Anthropic’s guidance for long inputs.')
K.quiz('h', 'Which boundary reduces made up answers?', ['Be creative', 'If the answer is not in the document, say you do not know', 'Use long sentences', 'Answer fast'], 1, 'Permission to not know.', 'It gives the model a safe alternative to guessing.')
K.quiz('h', 'Why keep prompts in version control?', ['They are secret', 'To track changes, review them and roll back when quality drops', 'Git makes them faster', 'It is required by the API'], 1, 'Prompts are code.', 'Changes need history and review.')
K.quiz('x', 'In an interview: a prompt works on your 3 test inputs but fails in production. Best next step?', ['Add more capital letters', 'Build a larger, varied test set from real inputs and measure every change', 'Switch to the largest model immediately', 'Raise temperature'], 1, 'Evidence.', 'Three inputs cannot show robustness.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A prompt has 1,200 characters. Estimate its tokens at 4 characters per token.', '300', 'Divide by 4.', ['Rule of thumb: 4 characters per token.', '1,200 / 4.', eq('300 tokens')], check=300)
K.calc('e', 'Prompt v1 scores 12 of 20 test inputs, v2 scores 17. By how many percentage points did v2 improve?', '25', 'Turn both into percents.', ['v1: 12 / 20 = 60%.', 'v2: 17 / 20 = 85%.', eq('85 &minus; 60 = 25 points')], check=25)
K.calc('m', 'Each of 4 few shot examples is 150 tokens. The rest of the prompt is 400 tokens. Total prompt tokens?', '1000', 'Add them.', ['Examples: 4 &times; 150 = 600.', 'Plus 400.', eq('1,000 tokens')], check=1000)
K.calc('m', 'A chat resends history each turn. Each turn adds 200 tokens. Input tokens sent on turn 10 (history of 9 turns plus the new 200)?', '2000', 'All turns so far.', ['History: 9 &times; 200 = 1,800.', 'Plus the new message: 200.', eq('2,000 tokens')], check=2000)
K.calc('m', 'Same chat: total input tokens over turns 1 to 10?', '11000', 'Sum 200 + 400 + ... + 2,000.', ['Turn k sends 200k tokens.', '200 &times; (1 + 2 + ... + 10) = 200 &times; 55.', eq('11,000 tokens')], check=11000)
K.calc('h', 'Input price 4 dollars per million tokens. The 10 turn chat above costs how much in input? Give dollars to 3 decimals.', '0.044', 'Tokens times price.', ['Input tokens: 11,000.', '11,000 &times; 4 / 1,000,000.', eq('0.044 dollars')], check=0.044)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('fill', 'e', 'Fill a prompt template',
         '<p>Write <code>fill(template, values)</code>. Replace every <code>{name}</code> in template with values[name]. If a name in the template is missing from values, raise KeyError. Return the filled string.</p>',
         '''
def fill(template, values):
    # your code here
    pass
''', [('fill("Hi {who}, you are {age}.", {"who": "Asha", "age": 12})', 'Hi Asha, you are 12.'), ('fill("No fields", {})', 'No fields'), ('fill("{a}{a}", {"a": "x"})', 'xx')],
         '''
def fill(template, values):
    return template.format(**values)
''', 'str.format with ** unpacking does exactly this and raises KeyError for missing names.', '<p>Real apps keep prompt templates in files and fill them per request.</p>')
K.assign('blocks', 'm', 'A prompt building block checker',
         '<p>Write <code>missing_blocks(prompt)</code>. Check (case insensitive) for: role (contains "you are"), format (contains any of "bullet", "json", "table", "words"), boundary (contains "if" and "not sure", or "do not"), delimiter (contains "&lt;" and "&gt;"). Return the sorted list of missing block names from "boundary", "delimiter", "format", "role".</p>',
         '''
def missing_blocks(prompt):
    # your code here
    pass
''', [('missing_blocks("Summarise this.")', ['boundary', 'delimiter', 'format', 'role']),
      ('missing_blocks("You are a tutor. Use 3 bullet points. Do not guess. <doc>x</doc>")', []),
      ('missing_blocks("you are kind. If you are not sure, ask.")', ['delimiter', 'format'])],
         '''
def missing_blocks(prompt):
    p = prompt.lower()
    found = {
        "role": "you are" in p,
        "format": any(w in p for w in ["bullet", "json", "table", "words"]),
        "boundary": ("if" in p and "not sure" in p) or "do not" in p,
        "delimiter": "<" in p and ">" in p,
    }
    return sorted(k for k, ok in found.items() if not ok)
''', 'A dict of checks, then keep the names that failed.', '<p>Teams often lint prompts like code before they reach review.</p>')

K.must('Prompt', 'Everything the model sees. Write so it does not have to guess. Smart colleague test.')
K.must('Seven blocks', 'Role, task (verb), context (who, why), format (shape, length), examples, boundaries (what to do when unsure), delimiters (XML tags).')
K.must('Messages', 'System prompt for role and lasting rules, then user and assistant turns. Stateless: resend history. No secrets in system prompts (LLM07).')
K.must('Few shot', 'Examples in the prompt teach format and labels (in context learning, GPT-3 2020). Vary them. Long documents first, question last.')
K.must('Iterate', 'Success criteria, real test set, one change at a time, score every version, keep prompts in version control.')

T = K.topic(
    slug='ga-prompt', topic='ga-prompt', step=(1, 'Talking to models well', 'ga-p1', 'Prompt engineering from the building blocks to reasoning, examples and prompt chains.', 'Prompts and APIs'),
    title='Prompt engineering: clear instructions that work', short='Prompt engineering', badge='1.1', minutes=50,
    lead='What a prompt is and why wording matters, the seven building blocks checked on your own prompt, system prompts and stateless conversations, few shot examples, and testing prompts like code.',
    desc='prompt, prompt engineering, role, task, context, format, examples, boundaries, XML tags, delimiters, system prompt, messages, stateless, few shot, zero shot, in context learning, prompt template, prompt testing, version control, system prompt leakage',
    summary='The building blocks of good prompts, system prompts and messages, few shot examples and an improvement loop.',
    keywords=['prompt engineering', 'system prompt', 'few shot', 'XML tags', 'prompt template'],
    recap='<p>Say who, what, for whom, in what shape, with examples and boundaries, and keep material in tags. Then test prompts on real inputs like code.</p>',
    added='2026-12-02')
