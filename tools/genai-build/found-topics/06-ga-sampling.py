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
    model="claude-opus-5-6",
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
<h3>Choosing at the ice cream stall</h3>
<p>You are standing in front of the ice cream. If somebody asked you for numbers, you would say, &ldquo;Chocolate 50, hazelnut 30, lemon 15, liquorice 5.&rdquo; Now you have to choose. You could always take chocolate. It is the safest choice, and in the hundredth summer it is boring. Or you let the numbers decide: usually chocolate, now and then lemon, and once a year liquorice.</p>
<p>At the end of its work a language model does not have a word. It has a list with a number for each piece in the catalogue. Somebody has to choose. How this is done is decided by the people who use it, and it makes the difference between an official letter and a poem.</p>
<p>Always to take the one with the highest number is called greedy. The answer is the same every time. It is reliable, often a little stiff, and sometimes it gets caught in a loop: &ldquo;very, very, very, very&rdquo;. If you let the numbers decide by lot, it is called sampling.</p>
{viz('gasample')}
<h3>Step by step through the animation</h3>
<p>Think of a sentence such as &ldquo;The cat sat on the&rdquo;. The candidates have scores: mat 4.0, rug 3.2, sofa 2.5, floor 2.2, moon 0.5, banana −1.0.</p>
<p>First they are turned into chances. For each, e is raised to the power of the score, and then one divides by the sum. e to the power of 4 is 54.6, to the power of 3.2 it is 24.5, and so on. Together 102.3. So mat gets 54.6 ÷ 102.3 = 53%.</p>
<p>Then the unlikely ones are cut off. Then a random number is drawn, 0.164, and it lands on &ldquo;mat&rdquo;.</p>
<h3>The temperature</h3>
<p>With one control one can change how daring the drawing is. Before the calculation all the scores are divided by a number, the temperature. Below 1 the differences get larger: the favourite wins nearly always. Above 1 they get smaller: the outsiders get a chance.</p>
<p>Set it to 0. Only &ldquo;mat&rdquo;. Set it to 2 and top p to 1. Now even the banana may be drawn.</p>
{fx('Softmax with temperature', f'P(token i) = {frac("e<sup>z<sub>i</sub> / T</sup>", "&sum;<sub>j</sub> e<sup>z<sub>j</sub> / T</sup>")}', 'z are the logits, T the temperature. T below 1 sharpens the chances, T above 1 flattens them, T near 0 becomes greedy.', key=True)}
{run('temperature')}
<h3>Reading the four rows</h3>
<p>At 0.2: mat 98%, rug 2%, nothing else. At 1.0: 59, 26, 13, 2. At 1.5: 49, 29, 18, 5. The order never changes. Mat always stays in front. Only the distances change.</p>
<p>So the temperature does not make the model cleverer, nor more creative in the sense of having ideas. It only makes it choose more boldly from what it was considering anyway. With 0 it can still tell you nonsense. If the highest number belongs to a wrong word, then it will tell you the same nonsense every time, reliably.</p>
''', kw=['logits', 'softmax', 'greedy decoding', 'sampling', 'temperature', 'decoding'])

K.lesson('filters', 'Top k and top p: cutting off the weird tail', f'''
<h3>The guest list for the raffle</h3>
<p>At a village fête there is a raffle with 10,000 lots. Nine serious prizes and thousands of joke prizes: half a brick, a single sock. Each joke prize has a tiny chance. But as there are so many of them, somebody regularly wins a sock.</p>
<p>In a model&rsquo;s catalogue there are more than 100,000 pieces. Most of them do not fit at all, and each has a chance of 0.0001%. Together it may still be 5%. That would mean that at every twentieth word something strange comes. In an answer with 300 words that is 15 times.</p>
<p>So one clears out before drawing.</p>
<h3>Two ways of clearing out</h3>
<p>Top k: only the best k may take part, for example 40. It is simple. But sometimes 40 is too many. After &ldquo;The capital of France is&rdquo; there is really only one word. And sometimes it is too few. After &ldquo;My favourite animal is&rdquo; there are hundreds of good ones.</p>
<p>Top p: one goes from the top to the bottom and adds up the chances until 90% are reached. Whoever comes after that is out. If the model is sure, one single word is enough for the 90%. If it is unsure, there are 80 of them. The size of the list adapts itself. This is why most people prefer this one.</p>
{run('topp')}
<h3>The numbers in the program</h3>
<p>Top k with 2: only mat and rug are left. Before, they had perhaps 0.50 and 0.20. Now they have to make 1 together, so 0.714 and 0.286. This is called renormalising.</p>
<p>Top p with 0.9: four are left, mat, rug, sofa, floor. 0.573 + 0.229 + 0.115 + 0.083 = 1.</p>
<p>Then five draws: mat, mat, rug, mat, mat. Four times out of five the favourite. This is about what one expects.</p>
{table(['Setting', 'What it does', 'Typical values'], [
    ['temperature', 'Sharpens or flattens the chances', '0 to 0.3 for facts and code, 0.7 to 1.0 for creative writing'],
    ['top_k', 'Keeps only the k best tokens', '20 to 100, or off'],
    ['top_p', 'Keeps the smallest set reaching probability p', '0.9 to 0.95'],
    ['seed', 'Fixes the random draw', 'Any number, for repeatable tests'],
    ['max_tokens', 'Hard limit on answer length', 'Enough room for the whole answer'],
    ['stop sequences', 'Stop when this text appears', 'For example END or a closing tag']])}
<h3>Which setting for what</h3>
<p>A number out of an invoice: temperature 0. There is one right answer, and you want to have the same one each time.</p>
<p>A birthday poem: 0.8 to 1. You are glad if it is different from last year.</p>
<p>Ten suggestions for a name: higher, and then throw out eight of them.</p>
<p>Do not turn two controls at the same time. Otherwise you do not know which one it was. And with the seed, a start number for the lottery, you can repeat a draw. This is useful for tests: if something strange came out, you can have precisely the same thing come out again and look for the reason.</p>
{note('Change temperature or top p, not both at once, when tuning. Changing both makes it hard to know which one helped.', 'tip')}
''', kw=['top k', 'top p', 'nucleus sampling', 'Holtzman', 'seed', 'max_tokens', 'stop sequences', 'renormalise'])

K.lesson('api', 'Decoding settings in real APIs', f'''
<h3>The new coffee machine</h3>
<p>The old machine had five wheels: pressure, temperature, amount, grinding, time. Those who knew about it made wonderful coffee. All the others made bad coffee and did not know which wheel was to blame. The new one has one button, &ldquo;mild, normal, strong&rdquo;, and the rest it does by itself. The experts grumble. Most people drink better coffee.</p>
<p>The same is happening with the models at the moment. The open ones, which you run yourself, still have all the wheels: temperature, top p, top k, seed. The large hosted ones are taking them away.</p>
<p>With Claude it is so by now that a request with temperature, top_p or top_k is rejected with an error. In its place there is one setting called effort, with five steps from low to max. It does not say how daring the words are drawn. It says how thoroughly the model is supposed to think about the matter and how many tokens it may use for this.</p>
{api('decode_claude.py', ANSWER_API, {5: 'claude-opus-5-6 is the current Opus model id.', 6: 'The hard cap on answer length, in tokens.', 7: 'The model stops as soon as it writes END.', 8: 'Effort controls how much the model thinks: low, medium, high, xhigh or max.', 11: 'Check why it stopped before you trust the answer.'})}
<h3>Reading the program</h3>
<p>max_tokens is the hard limit. If the answer is not finished by then, it is cut off, in the middle of a word if need be. With models that think before they answer, the thinking counts too. So do not set it too low. 2,000 for three kinds of fruit looks exaggerated, but it costs nothing if it is not used.</p>
<p>stop_sequences: &ldquo;If you write END, then stop at once.&rdquo; It is useful if a different program reads the text afterwards.</p>
<p>effort low: for three kinds of fruit nobody has to think for long.</p>
<p>And then the most important line, stop_reason. It says why it stopped. &ldquo;end_turn&rdquo;: it was finished. &ldquo;max_tokens&rdquo;: it was cut off. &ldquo;stop_sequence&rdquo;: your word came. Many errors in real programs come about because nobody looks here. A contract is summarised, the summary ends after point 4 of 7, and nobody notices.</p>
{api('decode_ollama.py (open model on your computer)', OLLAMA_API, {3: 'Ollama listens on port 11434 on your own computer.', 7: 'Open models still accept the classic sampling knobs. num_ctx sets the context window size.'})}
<h3>The same with a model of your own</h3>
<p>Ollama is a small program that runs open models on your computer. You talk to it at the address localhost with the door 11434. Here all the old wheels are still there. And one more, num_ctx: how large the desk is supposed to be. With open models this is often set to a small value by default. If you give it a long text and it only talks about the end, then this is the reason. The beginning had fallen off the desk, without any message.</p>
{note('If stop_reason is max_tokens, the answer is incomplete. Never show a cut off JSON or code block to users as if it were whole.', 'warn')}
<h3>How do I get variety without a temperature</h3>
<p>If you need ten different slogans and there is no wheel for it, then simply say it. &ldquo;Give me ten slogans. Each should have a different mood: funny, proud, quiet, angry...&rdquo; This even works better than a high temperature. By lot you get ten variants of the same idea. With words you get ten ideas.</p>
''', kw=['API parameters', 'stop_reason', 'max_tokens', 'end_turn', 'stop_sequences', 'effort', 'Ollama options', 'num_ctx', 'Claude Opus 5.6'])

K.lesson('context', 'The context window', f'''
<h3>The desk</h3>
<p>You are working at a desk. On it there is room for perhaps 20 sheets. What is on it you can see. What is in the drawer does not exist for you at this moment. If a new sheet comes and there is no more room, another one has to go.</p>
<p>The context window is the desk of the model. On it lies everything at the same time: the instructions, the descriptions of the tools, the documents, the whole conversation so far, your question, and also the answer while it is being written. What does not lie on it, the model does not know. It has no other memory.</p>
{run('budget')}
<h3>Doing the household accounts</h3>
<p>The instructions: 3,000. Tools: 4,000. Documents: 120,000. The conversation so far: 40,000. The question: 500. Together 167,500.</p>
<p>With a window of 200,000 there are 32,500 left for the answer. This is enough. But look at how it is distributed. Your question is 500 out of 167,500, so 0.3%. And next time the conversation is longer, and all of it is sent and paid for again. In a long chat a &ldquo;Thank you!&rdquo; at the end may cost as much as a small book.</p>
{fx('Context budget', 'system + tools + documents + history + question + answer &le; context window', 'All counted in tokens. The answer must fit too.', key=True)}
{scene('a student with an open book exam', '<p>A bigger desk lets you spread out more books, but you still read better when the right page is open in front of you. A long context window is a bigger desk. Retrieval, covered in the RAG section, is putting the right page on top.</p>')}
<h3>Larger is not automatically better</h3>
<p>The first models had room for about 2,000. Today a million is possible, several novels at once. It is tempting. &ldquo;I will just put everything in!&rdquo;</p>
<p>In 2023 researchers tried something. They hid one important sentence in a long text, sometimes at the beginning, sometimes in the middle, sometimes at the end. If it was at the beginning or at the end, the model found it. In the middle it often overlooked it. They called their paper &ldquo;Lost in the Middle&rdquo;. You know this from yourself. From a long speech one remembers how it began and how it ended.</p>
<p>Newer models have become a lot better at this, but the tendency has remained. So three rules. Put in only what is needed. Put the most important things at the beginning or at the end. And with long documents the question goes at the end, after the document.</p>
<h3>What to do when the desk is full</h3>
<p>Sooner or later a long conversation no longer fits. There are three ways, and each costs something.</p>
<p>The simplest: the oldest sheets go. It is quick, but perhaps the name of the customer was on the first one.</p>
<p>The second: summarise. A model writes one page out of the first 50, and this page remains. It is good, but a summary leaves things out, and you do not notice what.</p>
<p>The third: put everything into a cupboard and fetch out what is needed. This is what retrieval does. It needs the most work and forgets the least.</p>
<p>Most good assistants do a bit of all three. The last ten messages word for word, the ones before that as a summary, and the important facts on a card that always lies on top.</p>
''', kw=['context window', 'context length', 'one million tokens', 'Lost in the Middle', 'context budget', 'long context'])

K.lesson('thinking', 'Thinking before answering', f'''
<h3>The sum on the back of the envelope</h3>
<p>&ldquo;What is 17 times 24?&rdquo; If somebody asks you this and you have to answer within one second, you guess. If you are given a pen, you write 17 × 20 = 340, 17 × 4 = 68, together 408. You have not become more intelligent. You were allowed to write down the intermediate steps, and then you could look at them.</p>
<p>For a model it is precisely the same, and there is a very simple reason for it. It writes one word after another, and for each it has the same amount of work. If it has to give the number at once, then it has exactly one step for the whole calculation. If it writes the intermediate results down first, they lie on the desk, and the next words can build on them.</p>
<p>In 2022 a team showed how much this brings, only by putting examples with a worked solution into the question. The models from the end of 2024 on do it by themselves. They have been trained to write a rough draft first. You usually do not see it, but you pay for it, since they are tokens like any others.</p>
{versus('Answer styles', ['', 'Answer directly', 'Reason first (chain of thought or thinking)'], [
    ['Speed', 'Fast', 'Slower, more tokens'],
    ['Cost', 'Low', 'Higher, thinking tokens are billed'],
    ['Best for', 'Lookups, short chat, classification', 'Maths, code, multi step plans, tricky questions'],
    ['Control', 'Prompt wording', 'Effort setting or “think step by step”']],
    'Let the task decide: spend thinking where mistakes are expensive.')}
<h3>When it is worth it and when not</h3>
<p>An example with an assumed price of 20 per million. A direct answer with 200 tokens: 0.4 cents. With 3,000 tokens of thinking in front: 6.4 cents. Sixteen times as much. And it takes 20 seconds instead of 2.</p>
<p>For &ldquo;What are your opening hours?&rdquo; this is waste. For &ldquo;Is this contract in contradiction to the other one?&rdquo; it is the best money you can spend. Do not decide once for everything. Decide for each kind of question.</p>
<p>And be careful with one thing. What the model writes down as its line of thought is not a record of what really happened inside it. It is a text that helps it. Sometimes the reasoning is wrong and the result right, or the other way round. Read it as a draft and not as a confession.</p>
''', kw=['chain of thought', 'reasoning tokens', 'adaptive thinking', 'effort', 'test time compute', 'Wei 2022'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>The model has a list of next word chances and picks one. Low temperature plays it safe, high temperature takes risks.</p>',
    '<p>Softmax with temperature, top k, top p, seeds, max tokens, stop sequences and stop reasons. The context window holds everything in and out.</p>',
    '<p>Pick settings per route (0 to 0.3 for extraction, higher for ideas), handle max_tokens cut offs, budget context and order content to avoid lost in the middle.</p>',
    '<p>Speculative decoding, constrained decoding to grammars, min p and typical sampling, and scaling test time compute for reasoning.</p>')}
{grow('Explain temperature and greedy decoding.', 'Implement and tune sampling filters.', 'Design decoding and context strategies for production.')}
<h3>A second example: Radio Baltimar and the night presenter</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>At Radio Baltimar the night programme is presented by Teodor. People ring up, wish for a song, and he says something about it. He has 5,000 songs in his head, and for each moment he has a feeling: this one would be a nine, that one a seven, that one a two.</p>
<p>In his first year he always played the nine. After a rainy call there came the same rain song every time. The listeners could set their clocks by it. &ldquo;Reliable,&rdquo; wrote one. &ldquo;Asleep,&rdquo; wrote another.</p>
<p>His boss builds a small box with a wheel for him. If it is turned to the left, he takes the highest number. If it is turned to the right, he sometimes takes a seven, sometimes a five. On Friday nights they turn it to the right. For the wedding wishes on Saturday to the left, since there nobody wants any experiments.</p>
<p>One Friday the wheel is all the way to the right, and at half past two a children&rsquo;s song comes on in Hungarian. In between there had been a love song. The telephone does not stop ringing. &ldquo;It was in the drum,&rdquo; says Teodor. &ldquo;I have 4,000 songs with a one in my head. Together they are quite a lot.&rdquo; From then on he first sorts out. Only those that together make up nine tenths of his feeling go into the drum. After a call about a dog that has died there are three songs in it. After &ldquo;Play something cheerful!&rdquo; there are eighty.</p>
<p>There is not much room on his table. The notes on the callers lie there, the news, the list from the boss. When a new note comes, the oldest one falls into the waste paper basket. At four in the morning a woman rings up again. &ldquo;I told you my name at eleven!&rdquo; He does not know it any more. The note is gone. Since then he writes the most important things on one card, &ldquo;Regular callers, names, dogs,&rdquo; and it always lies on top. What is in the middle of the pile he regularly overlooks.</p>
<p>Sometimes somebody asks something difficult. &ldquo;Which song did they play in 1994 when our team won and the lights went out?&rdquo; In the past he gave an answer straight away, and it was wrong. Now he says, &ldquo;One moment, I will put on a long one.&rdquo; Then he takes a pencil. 1994, so before the renovation. The lights went out, so it was in the evening. Who was on duty? After four minutes he has it. Not every question deserves four minutes. When somebody asks what time it is, he looks at the clock.</p>
<p>Later the station gets a new desk. The wheel is gone. In its place there are three buttons, &ldquo;short&rdquo;, &ldquo;normal&rdquo;, &ldquo;thorough&rdquo;. Teodor grumbles for a week. Then somebody wants a colourful night, and he simply says to the desk, &ldquo;Give me ten songs, each from a different country.&rdquo; It is more colourful than it ever was with the wheel.</p>
<p>At the end of each night he writes one word in the book. Either &ldquo;finished&rdquo; or &ldquo;cut off&rdquo;. When the news at six cut into his last sentence, he writes &ldquo;cut off&rdquo;. The colleague who comes after him looks at this first.</p>
<h3>A wrong belief</h3>
<p>&ldquo;At temperature 0 it does not make anything up.&rdquo; At 0 it makes the same thing up every time. If the model believes that a book is from 1987, and it is from 1978, then at 0 you will get 1987 a hundred times out of a hundred. It looks reliable, and this makes it more dangerous. Against invention there helps something else: giving it the right document, asking for the passage, checking. And there is a second surprise. Even at 0 the answers are not always completely identical, since on large machines the tiny roundings come in a different order each time. So never build something that relies on it to the letter.</p>
''', kw=['beginner', 'expert', 'speculative decoding', 'constrained decoding', 'min p'])

K.lesson('recap', 'Chapter summary', f'''
<p>Play a drawing game with a friend. Write down six ways to continue the sentence &ldquo;In the fridge I found&rdquo;. Give each points and turn them into shares. Then put lots into a bowl and draw five times. After that remove the two weakest and draw again. Which list would you like for a recipe book and which for a comic?</p>
<p>Then look at a long conversation that you had with a chatbot. Estimate with &ldquo;a page is 400 tokens&rdquo; how much is lying on the desk by now. Would it be worth beginning a new one?</p>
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
