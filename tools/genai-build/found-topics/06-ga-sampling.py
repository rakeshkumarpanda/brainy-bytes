# Foundations 2.3: sampling, decoding settings and the context window. Checked against Holtzman et al., "The Curious
# Case of Neural Text Degeneration" (2019/2020, nucleus or top p sampling), Fan et al. (2018, top k sampling), Liu et
# al., "Lost in the Middle: How Language Models Use Long Contexts" (2023), Wei et al., "Chain-of-Thought Prompting"
# (2022), the Ollama API documentation (options temperature, top_k, top_p, seed, num_ctx), the Hugging Face
# transformers generate() documentation, and Anthropic's API documentation (max_tokens, stop_sequences,
# stop_reason, adaptive thinking and effort, and that the newest Claude models reject temperature, top_p and top_k).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene, frac
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api

chapter('ga-sampling')
K = Kit()

K.code('temperature', r'''
# Temperature reshapes the chances: divide logits by T, then softmax
import math

logits = {"mat": 4.0, "rug": 3.2, "sofa": 2.5, "moon": 0.5}

def softmax(xs, T):
    m = max(x / T for x in xs)
    e = [math.exp(x / T - m) for x in xs]
    return [v / sum(e) for v in e]

for T in [0.2, 0.7, 1.0, 1.5]:
    p = softmax(list(logits.values()), T)
    print(f"T={T:3.1f}  " + "  ".join(f"{w}={v:.2f}" for w, v in zip(logits, p)))
''')

K.code('topp', r'''
# Top k and top p (nucleus) filtering, then a seeded random draw
import random

probs = {"mat": 0.55, "rug": 0.22, "sofa": 0.11, "floor": 0.08, "moon": 0.03, "banana": 0.01}

def top_k(p, k):
    keep = dict(sorted(p.items(), key=lambda kv: -kv[1])[:k])
    s = sum(keep.values())
    return {w: round(v / s, 3) for w, v in keep.items()}

def top_p(p, limit):
    keep, total = {}, 0.0
    for w, v in sorted(p.items(), key=lambda kv: -kv[1]):
        if total >= limit:
            break
        keep[w] = v
        total += v
    s = sum(keep.values())
    return {w: round(v / s, 3) for w, v in keep.items()}

print("top k=2  :", top_k(probs, 2))
print("top p=0.9:", top_p(probs, 0.9))
random.seed(7)
nucleus = top_p(probs, 0.9)
print("5 draws  :", random.choices(list(nucleus), weights=list(nucleus.values()), k=5))
''')

K.code('budget', r'''
# Budget a context window: everything the model sees and writes must fit
window = 200_000
parts = {"system prompt": 3_000, "tool definitions": 4_000, "retrieved documents": 120_000,
         "chat history": 40_000, "user question": 500}
used = sum(parts.values())
for name, n in parts.items():
    print(f"{name:20s} {n:8,d} tokens")
print(f"{'total input':20s} {used:8,d} tokens")
print(f"room left for the answer: {window - used:,d} tokens")
if window - used < 8_000:
    print("Too tight: trim history or retrieve fewer documents.")
''')

ANSWER_API = '''import anthropic

client = anthropic.Anthropic()
reply = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=2000,
    stop_sequences=["END"],
    output_config={"effort": "low"},
    messages=[{"role": "user", "content": "List three fruits, then write END."}],
)
print(reply.stop_reason)          # "end_turn", "max_tokens" or "stop_sequence"
print(reply.usage.output_tokens)'''

OLLAMA_API = '''import requests

r = requests.post("http://localhost:11434/api/generate", json={
    "model": "llama3.2",
    "prompt": "Write a one line poem about rain.",
    "stream": False,
    "options": {"temperature": 0.8, "top_p": 0.9, "top_k": 40, "seed": 42, "num_ctx": 8192},
})
print(r.json()["response"])'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'From scores to a choice', f'''
{talk('At the very end of each forward pass, the model gives every token in its vocabulary a raw score called a logit. Softmax turns those scores into chances that add up to one. Now the system must choose one token. The simplest rule is greedy decoding: always take the most likely token. Greedy is predictable, but it often makes dull and repetitive text, and it can get stuck in loops. Sampling instead draws a random token according to the chances, so the writing is more varied and natural. Decoding settings such as temperature, top k and top p control how adventurous that draw is. Play with all of them in the animation, including your own candidates and scores.')}
{viz('gasample')}
{fx('Softmax with temperature', f'P(token i) = {frac("e<sup>z<sub>i</sub> / T</sup>", "&sum;<sub>j</sub> e<sup>z<sub>j</sub> / T</sup>")}', 'z are the logits, T the temperature. T below 1 sharpens the chances, T above 1 flattens them, T near 0 becomes greedy.', key=True)}
{run('temperature')}
''', kw=['logits', 'softmax', 'greedy decoding', 'sampling', 'temperature', 'decoding'])

K.lesson('filters', 'Top k and top p: cutting off the weird tail', f'''
{talk('Even with a sensible temperature, thousands of strange tokens each keep a tiny chance, and together they add up. Draw enough times and something odd slips through. Top k sampling, used by Fan and colleagues in 2018, keeps only the k most likely tokens. Its weakness is that k is fixed: sometimes only two tokens make sense, sometimes fifty do. Top p, also called nucleus sampling, from Holtzman and colleagues, keeps the smallest set of tokens whose chances add up to p, such as 0.9, so the set grows and shrinks with the model’s confidence. After cutting, the survivors are renormalised and one is drawn. A random seed makes the draw repeatable for testing.')}
{run('topp')}
{table(['Setting', 'What it does', 'Typical values'], [
    ['temperature', 'Sharpens or flattens the chances', '0 to 0.3 for facts and code, 0.7 to 1.0 for creative writing'],
    ['top_k', 'Keeps only the k best tokens', '20 to 100, or off'],
    ['top_p', 'Keeps the smallest set reaching probability p', '0.9 to 0.95'],
    ['seed', 'Fixes the random draw', 'Any number, for repeatable tests'],
    ['max_tokens', 'Hard limit on answer length', 'Enough room for the whole answer'],
    ['stop sequences', 'Stop when this text appears', 'For example END or a closing tag']])}
{note('Change temperature or top p, not both at once, when tuning. Changing both makes it hard to know which one helped.', 'tip')}
''', kw=['top k', 'top p', 'nucleus sampling', 'Holtzman', 'seed', 'max_tokens', 'stop sequences', 'renormalise'])

K.lesson('api', 'Decoding settings in real APIs', f'''
{talk('Open models served by Ollama, vLLM or Hugging Face expose temperature, top p, top k and seed directly. Hosted frontier models are moving away from these knobs. The newest Claude models, including Claude Opus 5.5, reject temperature, top p and top k with an error, and instead you guide them with clear prompts and an effort setting that controls how hard the model thinks. Every API still has a maximum answer length, max tokens, and stop sequences. Always read the stop reason of the reply: end turn means the model finished, max tokens means the answer was cut off and you should allow more room or ask it to continue.')}
{api('decode_claude.py', ANSWER_API, {5: 'claude-opus-5-5 is the current Opus model id.', 6: 'The hard cap on answer length, in tokens.', 7: 'The model stops as soon as it writes END.', 8: 'Effort controls how much the model thinks: low, medium, high, xhigh or max.', 11: 'Check why it stopped before you trust the answer.'})}
{api('decode_ollama.py (open model on your computer)', OLLAMA_API, {3: 'Ollama listens on port 11434 on your own computer.', 7: 'Open models still accept the classic sampling knobs. num_ctx sets the context window size.'})}
{note('If stop_reason is max_tokens, the answer is incomplete. Never show a cut off JSON or code block to users as if it were whole.', 'warn')}
''', kw=['API parameters', 'stop_reason', 'max_tokens', 'end_turn', 'stop_sequences', 'effort', 'Ollama options', 'num_ctx', 'Claude Opus 5.5'])

K.lesson('context', 'The context window', f'''
{talk('The context window is the most tokens a model can handle at once: the system prompt, tool definitions, any documents, the whole conversation so far, and the answer it is writing. Early GPT models handled about two thousand tokens. Today many frontier models, including current Claude models, accept up to a million tokens, about the length of several long novels. But more context is not free and not always better. Every token costs money, adds time, and makes attention work harder. And in 2023 Liu and colleagues showed in their paper Lost in the Middle that models use information at the start and end of a long input better than information buried in the middle. So keep prompts focused, put the most important material near the start or the end, and retrieve only what is relevant.')}
{run('budget')}
{fx('Context budget', 'system + tools + documents + history + question + answer &le; context window', 'All counted in tokens. The answer must fit too.', key=True)}
{scene('a student with an open book exam', '<p>A bigger desk lets you spread out more books, but you still read better when the right page is open in front of you. A long context window is a bigger desk. Retrieval, covered in the RAG section, is putting the right page on top.</p>')}
''', kw=['context window', 'context length', 'one million tokens', 'Lost in the Middle', 'context budget', 'long context'])

K.lesson('thinking', 'Thinking before answering', f'''
{talk('Every token the model writes becomes part of the context for the next token. That simple fact is why asking a model to reason step by step often improves answers to hard problems: the intermediate steps give the later tokens more to work with. Wei and colleagues showed this in 2022 with chain of thought prompting. Newer models do it built in. They write hidden reasoning tokens before the visible answer, and you pay for those tokens as output. With Claude this is adaptive thinking, and the effort setting trades depth of thought against speed and cost. Use more effort for maths, coding and planning, and less for quick lookups and chat.')}
{versus('Answer styles', ['', 'Answer directly', 'Reason first (chain of thought or thinking)'], [
    ['Speed', 'Fast', 'Slower, more tokens'],
    ['Cost', 'Low', 'Higher, thinking tokens are billed'],
    ['Best for', 'Lookups, short chat, classification', 'Maths, code, multi step plans, tricky questions'],
    ['Control', 'Prompt wording', 'Effort setting or “think step by step”']],
    'Let the task decide: spend thinking where mistakes are expensive.')}
''', kw=['chain of thought', 'reasoning tokens', 'adaptive thinking', 'effort', 'test time compute', 'Wei 2022'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows the model picks each word from a list of chances, and that temperature makes it more or less creative. A student implements softmax with temperature, top k and top p. A professional chooses decoding settings per task, checks stop reasons and budgets the context window. An expert studies decoding algorithms such as speculative decoding, constrained decoding and how test time compute improves reasoning.')}
{ladder(
    '<p>The model has a list of next word chances and picks one. Low temperature plays it safe, high temperature takes risks.</p>',
    '<p>Softmax with temperature, top k, top p, seeds, max tokens, stop sequences and stop reasons. The context window holds everything in and out.</p>',
    '<p>Pick settings per route (0 to 0.3 for extraction, higher for ideas), handle max_tokens cut offs, budget context and order content to avoid lost in the middle.</p>',
    '<p>Speculative decoding, constrained decoding to grammars, min p and typical sampling, and scaling test time compute for reasoning.</p>')}
{grow('Explain temperature and greedy decoding.', 'Implement and tune sampling filters.', 'Design decoding and context strategies for production.')}
''', kw=['beginner', 'expert', 'speculative decoding', 'constrained decoding', 'min p'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Logits</b> to chances with softmax. <b>Greedy</b> takes the top token. <b>Sampling</b> draws by chance.',
    '<b>Temperature</b> divides logits: below 1 sharper, above 1 flatter, 0 greedy.',
    '<b>Top k</b> keeps k best. <b>Top p</b> keeps the smallest set reaching p. Renormalise, then draw. Seeds repeat.',
    '<b>APIs</b>: open models expose the knobs. Newest Claude models use effort and prompts instead. Check stop_reason.',
    '<b>Context window</b>: everything in and out, in tokens. Lost in the Middle (2023): put key facts at the start or end.',
    '<b>Thinking</b>: reasoning tokens before the answer help hard tasks and cost more.'],
    'Prompts and APIs 1.1: prompt engineering.')}
{files('Two tasks: softmax with temperature and nucleus filtering.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does temperature 0 give?', ['Random words', 'Greedy decoding: always the most likely token', 'No output', 'Longer answers'], 1, 'No randomness.', 'The top token every time.')
K.quiz('e', 'Higher temperature makes the output…', ['More predictable', 'More varied and adventurous', 'Shorter', 'Faster'], 1, 'Flatter chances.', 'Unlikely tokens get more chance.')
K.quiz('e', 'What does max_tokens limit?', ['The prompt length', 'The length of the answer', 'The number of users', 'The price per token'], 1, 'Output cap.', 'The model stops when it reaches it.')
K.quiz('m', 'What does top p = 0.9 keep?', ['The 9 best tokens', 'The smallest set of tokens whose chances add up to 0.9', 'Tokens above 0.9 each', 'Every token'], 1, 'Nucleus.', 'The set grows and shrinks with confidence.')
K.quiz('m', 'Why is top p often preferred to top k?', ['It is faster', 'The number kept adapts to how confident the model is', 'It removes randomness', 'It needs no softmax'], 1, 'Fixed k is rigid.', 'Sometimes 2 tokens make sense, sometimes 50.')
K.quiz('m', 'stop_reason is max_tokens. What does it mean?', ['The answer is complete', 'The answer was cut off at the limit', 'The model refused', 'A stop sequence appeared'], 1, 'Cut off.', 'Allow more room or ask to continue.')
K.quiz('m', 'What did Lost in the Middle (2023) show?', ['Models ignore the start', 'Information in the middle of long inputs is used worst', 'Long contexts are free', 'Models cannot read numbers'], 1, 'U shaped.', 'Start and end are used best.')
K.quiz('h', 'How do you control the newest Claude models instead of temperature?', ['You cannot control them', 'Clear prompts and the effort setting', 'top_k', 'A higher max_tokens only'], 1, 'Effort.', 'They reject temperature, top_p and top_k.')
K.quiz('h', 'Why does reasoning step by step help on hard problems?', ['It hides the answer', 'Each written step becomes context the later tokens can use', 'It lowers cost', 'It removes the context window'], 1, 'Tokens build on tokens.', 'Intermediate steps give the model more to work with.')
K.quiz('h', 'Why fix a random seed in tests?', ['To make answers better', 'To make sampled outputs repeatable', 'To save tokens', 'To increase temperature'], 1, 'Repeatable draws.', 'Same seed and settings, same draw on the same server setup.')
K.quiz('x', 'In an interview: a JSON extraction service sometimes returns odd values. Which change helps first?', ['Raise temperature', 'Lower temperature (or use structured output), check stop_reason for cut offs', 'Remove max_tokens', 'Use top_k = 1000'], 1, 'Deterministic tasks.', 'Low randomness plus validation suits extraction.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Logits 2 and 0, temperature 1. Chance of the first? Round to 3 decimals.', '0.881', 'Softmax.', ['e<sup>2</sup> = 7.389, e<sup>0</sup> = 1.', 'Sum = 8.389.', eq('7.389 / 8.389 &asymp; 0.881')], check=0.881)
K.calc('m', 'Logits 2 and 0, temperature 2. Chance of the first? Round to 3 decimals.', '0.731', 'Divide by 2 first.', ['Logits become 1 and 0.', 'e<sup>1</sup> = 2.718.', eq('2.718 / 3.718 &asymp; 0.731')], check=0.731)
K.calc('m', 'Chances sorted: 0.5, 0.3, 0.15, 0.05. With top p = 0.8, how many tokens are kept?', '2', 'Add until reaching 0.8.', ['After 1 token: 0.5, below 0.8.', 'After 2 tokens: 0.8, reached.', eq('2 tokens')], check=2)
K.calc('m', 'Kept chances 0.5 and 0.3. After renormalising, the chance of the first?', '0.625', 'Divide by the sum.', ['Sum = 0.8.', '0.5 / 0.8.', eq('0.625')], check=0.625)
K.calc('e', 'Window 200,000 tokens. Input uses 185,000. Tokens left for the answer?', '15000', 'Subtract.', ['Everything shares one window.', '200,000 &minus; 185,000.', eq('15,000')], check=15000)
K.calc('h', 'An answer of 800 visible tokens plus 3,200 thinking tokens at 20 dollars per million output tokens. Cost in dollars?', '0.08', 'Thinking is billed as output.', ['Output tokens = 800 + 3,200 = 4,000.', '4,000 &times; 20 / 1,000,000.', eq('0.08 dollars')], check=0.08)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('soft_t', 'e', 'Softmax with temperature',
         '<p>Write <code>soft_t(logits, T)</code>. Return the softmax of logits divided by T, each rounded to 3 decimals. If T is 0, return 1.0 for the first highest logit and 0.0 for the rest.</p>',
         '''
import math

def soft_t(logits, T):
    # your code here
    pass
''', [('soft_t([2, 0], 1)', [0.881, 0.119]), ('soft_t([2, 0], 2)', [0.731, 0.269]), ('soft_t([1, 3, 3], 0)', [0.0, 1.0, 0.0])],
         '''
import math

def soft_t(logits, T):
    if T == 0:
        best = logits.index(max(logits))
        return [1.0 if i == best else 0.0 for i in range(len(logits))]
    m = max(x / T for x in logits)
    e = [math.exp(x / T - m) for x in logits]
    s = sum(e)
    return [round(v / s, 3) for v in e]
''', 'Subtract the max before exp for numerical safety.', '<p>Every sampler in every LLM library starts with exactly this.</p>')
K.assign('nucleus', 'm', 'Nucleus filter',
         '<p>Write <code>nucleus(probs, p)</code>. probs is a dict from token to chance. Keep the most likely tokens, in order, until their total reaches p (keep the token that crosses p). Return a dict of the kept tokens renormalised, rounded to 3 decimals.</p>',
         '''
def nucleus(probs, p):
    # your code here
    pass
''', [('nucleus({"a": 0.5, "b": 0.3, "c": 0.2}, 0.8)', {'a': 0.625, 'b': 0.375}), ('nucleus({"a": 0.9, "b": 0.1}, 0.5)', {'a': 1.0}), ('nucleus({"a": 0.4, "b": 0.4, "c": 0.2}, 1.0)', {'a': 0.4, 'b': 0.4, 'c': 0.2})],
         '''
def nucleus(probs, p):
    kept, total = {}, 0.0
    for tok, v in sorted(probs.items(), key=lambda kv: -kv[1]):
        if total >= p - 1e-9:
            break
        kept[tok] = v
        total += v
    s = sum(kept.values())
    return {t: round(v / s, 3) for t, v in kept.items()}
''', 'Sort by chance, accumulate, stop once the total reaches p.', '<p>This is the top p filter used by most open model servers.</p>')

K.must('Decoding', 'Logits, softmax, then greedy (top token) or sampling (random draw). Greedy is repeatable but can be dull and loop.')
K.must('Temperature', 'P = softmax(z / T). T &lt; 1 sharper, T &gt; 1 flatter, T = 0 greedy. Low for facts and code, higher for ideas.')
K.must('Top k and top p', 'Top k keeps k best. Top p (nucleus, Holtzman) keeps the smallest set reaching p. Renormalise, then draw. Seed for repeatability.')
K.must('Real APIs', 'max_tokens, stop sequences, stop_reason (end_turn, max_tokens, stop_sequence). Newest Claude models reject temperature, top_p, top_k and use effort. Open models keep the knobs.')
K.must('Context window', 'Everything in and out, in tokens. Long is costly. Lost in the Middle (2023): key facts at the start or end. Thinking tokens are billed output.')

T = K.topic(
    slug='ga-sampling', topic='ga-sampling', step=(2, 'Inside the model', 'ga-f2', 'The transformer, how pretraining and scale give a model its skills, and how it picks each next token.', 'How LLMs work'),
    title='Sampling and the context window: how the next token is chosen', short='Sampling and context', badge='2.3', minutes=55,
    lead='How logits become one chosen token, temperature, top k and top p on your own candidates, decoding settings in Claude and Ollama, stop reasons, budgeting the context window, lost in the middle, and thinking before answering.',
    desc='logits, softmax, greedy decoding, sampling, temperature, top k, top p, nucleus sampling, seed, max_tokens, stop sequences, stop_reason, effort, Ollama, context window, Lost in the Middle, chain of thought, adaptive thinking, reasoning tokens',
    summary='Greedy and sampled decoding, temperature, top k and top p, API settings and stop reasons, the context window and thinking tokens.',
    keywords=['temperature', 'top p', 'top k', 'context window', 'max_tokens', 'stop_reason'],
    recap='<p>The model scores every token, settings shape the chances, and one token is drawn. Check stop reasons, budget the context window, and spend thinking where it pays.</p>',
    added='2026-12-02')
