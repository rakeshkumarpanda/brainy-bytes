# Prompts 1.2: advanced prompting and reasoning. Checked against Wei et al. 2022 (chain of thought prompting),
# Kojima et al. 2022 (zero shot "Let's think step by step": MultiArith 17.7% to 78.7%, GSM8K 10.4% to 40.7% with
# text-davinci-002), Wang et al. 2022 (self consistency: GSM8K +17.9%), Zhou et al. 2022 (least to most prompting),
# Yao et al. 2023 (tree of thoughts: Game of 24, GPT-4 with chain of thought 4%, tree of thoughts 74%), Khattab et al.
# 2023 (DSPy), Anthropic's prompt chaining guide and the Claude API documentation (adaptive thinking and the effort
# setting, prefill rejected with a 400 on Claude 4.6 and later Opus and Sonnet models and on Claude Haiku 5.5).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab

chapter('ga-reason')
K = Kit()

K.code('cot', r'''
# A chain of thought prompt and a tiny parser that pulls the final answer out of the reasoning
question = "A shop has 4 boxes of 6 eggs. 6 eggs break. How many eggs are left?"
prompt = (question + "\n\nWork it out step by step. "
          "Then write the final answer on its own line as: Answer: <number>")
print(prompt)

reply = """There are 4 boxes with 6 eggs each, so 4 x 6 = 24 eggs.
6 eggs break, so 24 - 6 = 18 eggs remain.
Answer: 18"""   # an example of what a model might write back

def final_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().lower().startswith("answer:"):
            return line.split(":", 1)[1].strip()
    return None

print("\nparsed answer:", final_answer(reply))
''')

K.code('vote', r'''
# Self consistency: sample several reasoning paths, then keep the most common final answer
from collections import Counter
from math import comb

paths = ["18", "18", "20", "18", "16"]   # final answers from 5 sampled paths (made up)
votes = Counter(paths)
print("votes:", dict(votes))
print("majority answer:", votes.most_common(1)[0][0])

# If each path is right with chance p, how often is a strict majority right? (a lower bound,
# because wrong answers usually split their votes)
p = 0.6
for n in [1, 3, 5, 9]:
    need = n // 2 + 1
    prob = sum(comb(n, k) * p**k * (1 - p)**(n - k) for k in range(need, n + 1))
    print(f"{n} paths: majority right with chance {prob:.3f}")
''')

K.code('chain', r'''
# Prompt chaining: split one big job into small prompts, each feeding the next.
# The "model" here is a stand in function so the example runs anywhere.
def model(prompt):
    if prompt.startswith("Extract"):
        return "late delivery; wrong size; polite staff"
    if prompt.startswith("Classify"):
        return "negative"
    if prompt.startswith("Write"):
        return "Sorry about the late delivery and the wrong size. A free exchange is on its way."
    return "?"

review = "The parcel came 5 days late and the shirt was the wrong size, but the staff were polite."
points = model(f"Extract the main points from <review>{review}</review> as a list.")
mood = model(f"Classify the overall mood of these points: {points}")
reply = model(f"Write a short apology that answers these points: {points}")

for name, value in [("points", points), ("mood", mood), ("reply", reply)]:
    print(f"{name:7s}: {value}")
print("Each step is small, easy to test and easy to fix on its own.")
''')

THINKING = '''import anthropic

client = anthropic.Anthropic()
reply = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=16000,
    output_config={"effort": "high"},      # low, medium, high, xhigh or max
    messages=[{
        "role": "user",
        "content": "A train leaves at 9:40 and the trip takes 2 hours 35 minutes. "
                   "When does it arrive? Give the time only.",
    }],
)
for block in reply.content:
    if block.type == "text":
        print(block.text)
print(reply.usage.output_tokens, "output tokens, thinking included")'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('cot', 'Chain of thought: let the model show its working', f'''
{talk('A language model writes one token at a time, and each token gets the same small amount of computation. If you ask for the answer straight away, the model has to jump to it in one go. If it writes the steps first, every step becomes text the model can read and build on. In 2022 Wei and colleagues showed that adding a few worked examples with their reasoning written out made large models much better at maths and logic puzzles. They called it chain of thought prompting. It works the same way for you at school: a teacher asks you to show your working, because writing the middle steps catches mistakes. The program shows a chain of thought prompt and a small parser that picks out the final answer line.')}
{wwh('Chain of thought prompting asks the model to write its reasoning step by step before the final answer.',
     'Multi step problems such as maths, logic and planning go wrong when the model jumps straight to an answer. Written steps give it room to work and let you check the logic.',
     'Show worked examples with reasoning (few shot), or simply ask it to think step by step, then ask for the final answer in a fixed format you can parse.')}
{run('cot')}
{scene('the bill at a restaurant', '<p>Four friends share a bill of 1,840 rupees and add a 10 percent tip. Doing it in your head in one go is risky. Writing 1,840 plus 184 equals 2,024, then 2,024 divided by 4 equals 506, is slower but almost never wrong. Models gain in the same way.</p>')}
{note('Ask for the final answer in a fixed shape such as “Answer: 18” on its own line. Code can then read it without guessing where the reasoning ends.', 'tip')}
''', kw=['chain of thought', 'CoT', 'step by step', 'reasoning', 'worked examples', 'Wei 2022', 'final answer parsing'])

K.lesson('zeroshot', 'Zero shot reasoning: “Let’s think step by step”', f'''
{talk('Writing worked examples takes effort. Kojima and colleagues found in 2022 that just adding the sentence “Let’s think step by step” before the answer gave a big jump on reasoning tests with no examples at all. On the MultiArith word problems, accuracy of the InstructGPT model text davinci 002 went from 17.7 percent to 78.7 percent, and on GSM8K school maths from 10.4 to 40.7 percent. Later work found the gains are largest on bigger models, and small models can talk themselves into wrong answers. Today the newest models are trained to reason on their own, so this phrase matters much less with them. It is still useful with smaller or older models.')}
{table(['Method', 'What you add', 'Paper', 'Typical use'], [
    ['Few shot chain of thought', 'Worked examples with reasoning', 'Wei et al. 2022', 'A known task with a set format'],
    ['Zero shot chain of thought', '“Let’s think step by step”', 'Kojima et al. 2022', 'Quick boost with no examples'],
    ['Least to most', 'Split into sub questions, answer easiest first', 'Zhou et al. 2022', 'Problems harder than any example'],
    ['Self consistency', 'Sample many paths and vote', 'Wang et al. 2022', 'Answers with one correct value'],
    ['Tree of thoughts', 'Explore and score branches, back up', 'Yao et al. 2023', 'Search and puzzle problems']])}
{fx('MultiArith accuracy, text-davinci-002', '17.7% to 78.7%', 'zero shot, then with “Let’s think step by step” (Kojima et al. 2022)')}
''', kw=['zero shot chain of thought', 'Lets think step by step', 'Kojima 2022', 'MultiArith', 'GSM8K', 'least to most prompting'])

K.lesson('vote', 'Self consistency: ask several times, take the majority', f'''
{talk('With some randomness in sampling, a model can reach different answers on the same question. Wang and colleagues in 2022 used this as a strength. Sample many reasoning paths, read the final answer of each, and take the answer that appears most often. Right answers tend to agree with each other, while wrong answers scatter. On the GSM8K maths test this added 17.9 percentage points over a single chain of thought. The price is simple: five paths cost about five times as much. In the animation, change the chance that one path is right and the number of paths, and watch the vote.')}
{viz('gavote')}
{run('vote')}
{fx('Chance a strict majority of n paths is right', 'P(majority) = sum over k &gt; n/2 of C(n, k) &times; p<sup>k</sup> &times; (1 &minus; p)<sup>n &minus; k</sup>', 'p is the chance one path is right. This is a lower bound, because wrong answers usually split their votes.', key=True)}
{note('Self consistency only helps when answers can be compared exactly, such as a number or a label. For essays, use a judge model or a rubric instead, covered in the Production section.', 'warn')}
''', kw=['self consistency', 'majority vote', 'sampling', 'Wang 2022', 'ensembling', 'binomial'])

K.lesson('chain', 'Prompt chaining: one job, several small prompts', f'''
{talk('A single giant prompt that extracts, classifies, writes and checks all at once is hard to get right and harder to debug. Prompt chaining splits the job into steps. Each prompt does one thing, and its output becomes the input to the next. Anthropic’s guidance lists the benefits: each step gets the model’s full attention, a failing step is easy to find and fix, and you can test each step alone. Good chains pass results between steps inside tags, and can run independent steps in parallel. A common pattern is a final self check step, where the model reviews the draft against the rules before it is sent.')}
{run('chain')}
{steps('A support reply chain', [
    'Extract: list the customer’s problems from the message.',
    'Classify: label urgency and mood from that list.',
    'Retrieve: look up the order and the refund policy (the RAG section shows how).',
    'Write: draft a reply that answers every listed problem.',
    'Check: a review prompt compares the draft with the policy and the list, and returns pass or a fix.'])}
{versus('One prompt or a chain', ['', 'One big prompt', 'Prompt chain'], [
    ['Debugging', 'Hard to tell which part failed', 'Each step can be tested alone'],
    ['Quality', 'Attention split across many tasks', 'One focused task per call'],
    ['Speed and cost', 'One call', 'Several calls (some can run in parallel)'],
    ['Best for', 'Simple tasks', 'Multi stage work and pipelines']],
    'Start with one prompt. Split it when one part keeps failing.')}
''', kw=['prompt chaining', 'pipeline', 'decomposition', 'self check', 'parallel steps', 'workflow'])

K.lesson('tot', 'Tree of thoughts and least to most: searching for an answer', f'''
{talk('Some problems need trying, failing and going back, like a maze. In the Game of 24 you must combine four numbers with plus, minus, times and divide to make 24. Yao and colleagues in 2023 found GPT-4 with chain of thought solved only 4 percent of these puzzles. Their tree of thoughts method let the model propose several next steps, score how promising each one looked, keep the best few and back up from dead ends. That solved 74 percent. Least to most prompting, from Zhou and colleagues, works differently: first ask the model to break a hard problem into smaller sub questions, then solve them from easiest to hardest, feeding each answer forward. Both cost many more calls, so keep them for problems that really need search.')}
{deep('How a tree of thoughts run works', '<p>1. Propose: from the current partial solution, the model suggests a few possible next steps. 2. Evaluate: the model, or code, rates each one as sure, likely or impossible. 3. Search: keep the best few branches (breadth first) or follow one deeply and back up on failure (depth first). 4. Stop when a branch reaches a full answer that passes the check. In the Game of 24, code can verify the final sum exactly, which makes search very reliable.</p>')}
{fx('Game of 24 success, GPT-4', '4% to 74%', 'chain of thought, then tree of thoughts (Yao et al. 2023)')}
{see('ai', 'search-problems', 'Search problems in the AI subject', 'Breadth first, depth first and best first search, the same ideas tree of thoughts uses.')}
''', kw=['tree of thoughts', 'ToT', 'Game of 24', 'Yao 2023', 'least to most', 'search', 'backtracking', 'decomposition'])

K.lesson('thinking', 'Reasoning models and thinking settings', f'''
{talk('Since late 2024 many models are trained to reason before they answer. OpenAI’s o1 in September 2024 and DeepSeek R1 in January 2025 are well known examples, and Claude models can think before replying too. The model writes hidden reasoning tokens first, then the visible answer. You pay for those thinking tokens as output tokens, and harder problems use more of them. On the newest Claude models you steer this with an effort setting, from low to max, instead of writing “think step by step”. Some older tricks are now out of date: prefilling the start of the assistant reply returns an error on recent Claude models, and structured output settings replace it. The lesson is simple. Read the current documentation for your model, because good practice moves fast.')}
{api('thinking.py', THINKING, {7: 'Effort trades thinking depth for speed and cost. The default on Opus 5.5 is medium.', 13: 'Ask for the exact output shape you want.', 15: 'The reply holds content blocks. Print the text ones.', 18: 'Thinking counts as output tokens, so watch the bill.'})}
{versus('Prompted or trained reasoning', ['', 'Chain of thought prompt', 'Reasoning model'], [
    ['How', 'You ask for steps in the prompt', 'Trained to think before answering'],
    ['Control', 'Wording and examples', 'Effort or thinking settings in the API'],
    ['Cost', 'Visible steps in the answer', 'Thinking tokens billed as output'],
    ['Old tricks', 'Useful on small models', '“Think step by step” and prefill no longer needed']],
    'Use the reasoning setting the model offers. Keep prompts clear about the goal and the output shape.')}
{note('Prefill (writing the first words of the assistant reply yourself) returns a 400 error on Claude 4.6 and later Opus and Sonnet models and on Claude Haiku 5.5. Use structured outputs, covered in Prompts 2.2, to force a format.', 'exam')}
''', kw=['reasoning models', 'thinking', 'effort', 'o1', 'DeepSeek R1', 'adaptive thinking', 'prefill', 'thinking tokens'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner asks the model to show its working and to put the answer on its own line. A student picks between few shot reasoning, self consistency and chaining for each task. A professional builds chains with checks between steps and measures cost against accuracy. An expert uses search methods, automatic prompt optimisers such as DSPy, and the reasoning controls of each model family.')}
{ladder(
    '<p>Ask for steps, then a final answer in a fixed line. Break big jobs into smaller questions.</p>',
    '<p>Few shot and zero shot chain of thought, self consistency votes, least to most, and parsing answers with code.</p>',
    '<p>Prompt chains with tags between steps, self check steps, parallel calls, and cost against accuracy curves on a test set.</p>',
    '<p>Tree of thoughts style search with verifiers, DSPy (Khattab et al. 2023) to compile and tune prompts from data, and effort tuning on reasoning models.</p>')}
{grow('Ask for steps and a clear final answer.', 'Choose a reasoning method per task.', 'Build, measure and tune reasoning pipelines.')}
{lab('Compare three ways', 'Pick five word problems from a school maths book. In any chat app, ask each one three ways: answer only, with “show your working”, and three separate times to take a vote. Note which way gets the most right and how much longer the answers are.')}
''', kw=['beginner', 'expert', 'DSPy', 'prompt optimisation', 'verifier'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Chain of thought</b>: steps before the answer give the model room to work (Wei et al. 2022).',
    '<b>Zero shot</b>: “Let’s think step by step” lifted MultiArith from 17.7% to 78.7% (Kojima et al. 2022).',
    '<b>Self consistency</b>: sample many paths, majority vote, about n times the cost (Wang et al. 2022).',
    '<b>Prompt chaining</b>: one focused prompt per step, outputs passed in tags, a check step at the end.',
    '<b>Tree of thoughts</b>: propose, score and back up. Game of 24 went from 4% to 74% (Yao et al. 2023).',
    '<b>Reasoning models</b>: thinking is trained in. Use effort settings, not old tricks like prefill.'],
    'Prompts 2.1: calling LLM APIs from code, streaming, retries and cost.')}
{files('Two tasks: parse a final answer from reasoning text and take a self consistency vote.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does chain of thought prompting ask for?', ['A shorter answer', 'Reasoning steps before the final answer', 'A different model', 'A higher temperature'], 1, 'Show your working.', 'Steps give the model room to work.')
K.quiz('e', 'Which sentence did Kojima et al. add for zero shot reasoning?', ['Be brief', 'Let’s think step by step', 'You are an expert', 'Answer in JSON'], 1, 'Famous phrase.', 'It lifted MultiArith from 17.7% to 78.7%.')
K.quiz('e', 'Self consistency picks the final answer by', ['The first answer', 'A majority vote across several sampled paths', 'The longest answer', 'Asking the user'], 1, 'Vote.', 'Right answers tend to agree.')
K.quiz('m', 'Why ask for the final answer on its own line like “Answer: 18”?', ['It looks nicer', 'Code can parse it reliably', 'It saves tokens', 'The API needs it'], 1, 'Parsing.', 'Reasoning text varies, a fixed line does not.')
K.quiz('m', 'Main cost of self consistency with 5 paths?', ['No cost', 'About 5 times the tokens of one path', 'It needs fine tuning', 'It needs a bigger context'], 1, 'Five calls.', 'Each path is a full answer.')
K.quiz('m', 'A big prompt keeps failing on one part. Good fix?', ['Add capital letters', 'Split it into a prompt chain and fix the failing step', 'Raise max tokens', 'Remove examples'], 1, 'Decompose.', 'Each step can be tested alone.')
K.quiz('m', 'Least to most prompting first', ['Answers the hardest part', 'Breaks the problem into sub questions, then solves easiest first', 'Samples many answers', 'Searches a tree'], 1, 'Zhou et al. 2022.', 'Each answer feeds the next.')
K.quiz('h', 'Self consistency fits best when answers are', ['Long essays', 'Exact values such as a number or label', 'Images', 'Code with many valid styles'], 1, 'Comparable.', 'Votes need exact matches.')
K.quiz('h', 'Tree of thoughts adds what to chain of thought?', ['Nothing', 'Proposing several steps, scoring them and backing up from dead ends', 'Larger tokens', 'Fine tuning'], 1, 'Search.', 'Game of 24 went from 4% to 74%.')
K.quiz('h', 'How are thinking tokens of a reasoning model billed?', ['Free', 'As output tokens', 'As input tokens', 'Per request flat'], 1, 'Generated text.', 'They are generated, so they cost like output.')
K.quiz('x', 'On a recent Claude model, your old code prefills the assistant reply with “{” to force JSON and gets a 400. Best fix?', ['Retry it', 'Use structured outputs with a JSON schema instead of prefill', 'Lower temperature', 'Shorten the prompt'], 1, 'Replaced feature.', 'Prefill is rejected on these models. Structured outputs force the format.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Zero shot chain of thought lifted MultiArith accuracy from 17.7% to 78.7%. How many percentage points is that?', '61', 'Subtract.', ['After: 78.7.', 'Before: 17.7.', eq('78.7 &minus; 17.7 = 61 points')], check=61)
K.calc('e', 'Tree of thoughts lifted Game of 24 success from 4% to 74%. How many times higher is the new rate? Round to 1 decimal.', '18.5', 'Divide.', ['New rate 74.', 'Old rate 4.', eq('74 / 4 = 18.5 times')], check=18.5)
K.calc('m', 'Each reasoning path is right with chance 0.6. With 3 paths, what is the chance at least 2 are right? Give 3 decimals.', '0.648', 'Exactly 2 plus exactly 3.', ['Exactly 2: 3 &times; 0.6<sup>2</sup> &times; 0.4 = 0.432.', 'Exactly 3: 0.6<sup>3</sup> = 0.216.', eq('0.432 + 0.216 = 0.648')], check=0.648)
K.calc('m', 'Self consistency with 5 paths, each 400 output tokens, at 10 dollars per million output tokens. Output cost per question in dollars?', '0.02', 'Total tokens times price.', ['Tokens: 5 &times; 400 = 2,000.', '2,000 &times; 10 / 1,000,000.', eq('0.02 dollars')], check=0.02)
K.calc('h', 'A 3 step prompt chain. Each step is right 95% of the time, independently. Chance the whole chain is right? Give 3 decimals.', '0.857', 'Multiply.', ['All three must succeed.', '0.95 &times; 0.95 &times; 0.95.', eq('0.857')], check=0.857)
K.calc('h', 'A reasoning model uses 3,000 thinking tokens and 200 answer tokens at 20 dollars per million output tokens. Output cost in dollars?', '0.064', 'Thinking counts as output.', ['Output tokens: 3,000 + 200 = 3,200.', '3,200 &times; 20 / 1,000,000.', eq('0.064 dollars')], check=0.064)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('answer', 'e', 'Parse the final answer',
         '<p>Write <code>final_answer(text)</code>. Look at the lines of text from the last to the first. Return the part after the first colon of the last line that starts with “answer:” (case insensitive, ignore spaces around it). Return None if no such line exists.</p>',
         '''
def final_answer(text):
    # your code here
    pass
''', [('final_answer("4 x 6 = 24\\n24 - 6 = 18\\nAnswer: 18")', '18'), ('final_answer("answer: 3\\nThen more\\nANSWER:  7 ")', '7'), ('final_answer("no idea")', None)],
         '''
def final_answer(text):
    for line in reversed(text.splitlines()):
        if line.strip().lower().startswith("answer:"):
            return line.split(":", 1)[1].strip()
    return None
''', 'Loop over reversed(text.splitlines()) and check each stripped, lowercased line.', '<p>Every reasoning pipeline needs a reliable way to read the final answer.</p>')
K.assign('majority', 'm', 'Self consistency vote',
         '<p>Write <code>majority(answers)</code>. Ignore None values. Return the answer that appears most often. If two answers tie, return the one that appeared first in the list. Return None for an empty list or all None.</p>',
         '''
def majority(answers):
    # your code here
    pass
''', [('majority(["18", "20", "18", "16"])', '18'), ('majority(["7", "5", "5", "7"])', '7'), ('majority([None, "3", None])', '3'), ('majority([])', None)],
         '''
def majority(answers):
    counts, first = {}, {}
    for i, a in enumerate(answers):
        if a is None:
            continue
        counts[a] = counts.get(a, 0) + 1
        first.setdefault(a, i)
    if not counts:
        return None
    return max(counts, key=lambda a: (counts[a], -first[a]))
''', 'Count with a dict and remember the first position of each answer for ties.', '<p>This is the voting step of self consistency.</p>')

K.must('Chain of thought', 'Ask for steps, then a fixed final answer line. Few shot (Wei 2022) or zero shot “Let’s think step by step” (Kojima 2022, MultiArith 17.7% to 78.7%).')
K.must('Self consistency', 'Sample n paths, majority vote on exact answers (Wang 2022, GSM8K +17.9 points). Costs about n times.')
K.must('Prompt chaining', 'One focused prompt per step, outputs passed in tags, check step at the end. Easier to test and debug.')
K.must('Search', 'Least to most (Zhou 2022) splits into sub questions. Tree of thoughts (Yao 2023) proposes, scores and backs up: Game of 24 4% to 74%.')
K.must('Reasoning models', 'Thinking trained in (o1, R1, Claude). Steer with effort. Thinking billed as output. Prefill gives a 400 on recent Claude models.')

T = K.topic(
    slug='ga-reason', topic='ga-reason', step=(1, 'Talking to models well', 'ga-p1', 'Prompt engineering from the building blocks to reasoning, examples and prompt chains.', 'Prompts and APIs'),
    title='Advanced prompting: reasoning, voting and prompt chains', short='Reasoning and chains', badge='1.2', minutes=50,
    lead='Chain of thought and “Let’s think step by step”, self consistency votes you can run, prompt chaining for multi step jobs, tree of thoughts search, and how reasoning models with effort settings change the old tricks.',
    desc='chain of thought, CoT, zero shot chain of thought, lets think step by step, self consistency, majority vote, least to most, tree of thoughts, Game of 24, prompt chaining, reasoning models, thinking tokens, effort, prefill, DSPy',
    summary='Chain of thought, self consistency, prompt chaining, tree of thoughts and reasoning models with effort settings.',
    keywords=['chain of thought', 'self consistency', 'prompt chaining', 'tree of thoughts', 'reasoning models'],
    recap='<p>Give the model room to reason, vote across samples when answers are exact, split big jobs into a chain, and use the model’s own reasoning settings.</p>',
    added='2026-12-02')
