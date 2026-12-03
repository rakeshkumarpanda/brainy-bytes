# Foundations 1.1: what generative AI is. Checked against Vaswani et al., "Attention Is All You Need" (2017),
# Goodfellow et al., "Generative Adversarial Nets" (2014), Brown et al., "Language Models are Few-Shot Learners"
# (GPT-3, 2020, 175 billion parameters), OpenAI's ChatGPT launch post (30 November 2022), the Reuters report of the
# UBS note (February 2023, about 100 million monthly users two months after launch), Anthropic's Claude launch
# (March 2023), Meta's Llama 2 release (July 2023), Anthropic's Model Context Protocol announcement (25 November 2024),
# the Mata v. Avianca sanctions order (S.D.N.Y., June 2023, a 5,000 dollar penalty for fake citations) and the
# Moffatt v. Air Canada decision (British Columbia Civil Resolution Tribunal, February 2024).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, stack

chapter('ga-intro')
K = Kit()

K.code('bigram', r'''
# A tiny "language model": count which word follows which, then write by picking likely next words
from collections import Counter, defaultdict

text = "the cat sat on the mat . the cat ate the fish . the dog sat on the rug ."
words = text.split()

follow = defaultdict(Counter)              # follow["the"] counts every word seen after "the"
for a, b in zip(words, words[1:]):
    if a != "." and b != ".":
        follow[a][b] += 1

print("after 'the':", dict(follow["the"]))

def chances(word):
    counts = follow[word]
    total = sum(counts.values())
    return {w: round(n / total, 2) for w, n in counts.most_common()}

print("chances after 'the':", chances("the"))

out = ["the"]
for _ in range(4):
    nxt = follow[out[-1]].most_common(1)    # greedy: the single most likely next word
    if not nxt:
        break
    out.append(nxt[0][0])
print("generated:", " ".join(out))
''')

K.code('gen_vs_disc', r'''
# Discriminative versus generative on one tiny data set of e-mails (made up)
emails = [("win money now", "spam"), ("meeting at noon", "ham"), ("win a prize now", "spam"), ("lunch at noon", "ham")]

# Discriminative: learn a rule that maps an input to a label
def classify(text):
    return "spam" if ("win" in text or "prize" in text) else "ham"
print("classify('win big now') ->", classify("win big now"))

# Generative: learn what the data itself looks like, then make new examples
from collections import Counter
spam_words = Counter(w for t, y in emails if y == "spam" for w in t.split())
print("most common spam words:", spam_words.most_common(3))
new_spam = " ".join(w for w, _ in spam_words.most_common(3))
print("a new 'spam like' text made from those counts:", new_spam)
''')

K.code('params', r'''
# How big is "large"? Memory needed just to hold a model's numbers (its parameters)
models = {"tiny demo": 1_000_000, "small open model": 8_000_000_000, "GPT-3 (2020)": 175_000_000_000}
for name, n in models.items():
    for bits in (16, 4):
        gb = n * bits / 8 / 1e9
        print(f"{name:18s} {n:>16,} parameters at {bits:2d} bits = {gb:8.2f} GB")
''')

API_HELLO = '''import anthropic

client = anthropic.Anthropic()          # reads the ANTHROPIC_API_KEY environment variable
reply = client.messages.create(
    model="claude-opus-5-5",
    max_tokens=1000,
    messages=[{"role": "user", "content": "Explain generative AI to a ten year old in three sentences."}],
)
for block in reply.content:
    if block.type == "text":
        print(block.text)'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What generative AI is', f'''
{talk('Most computer programs you have used follow rules a person wrote. Generative AI is different. It learns patterns from a huge number of examples, such as text, pictures or sound, and then makes brand new things that follow the same patterns. Your phone keyboard already does a tiny version of this when it suggests the next word. A chatbot such as Claude or ChatGPT does the same job at a giant scale: it has read so much text that its next word guesses add up to essays, code and answers. Image tools such as Stable Diffusion learned from pictures and captions, so they can paint a picture from a sentence. In this subject you learn how these systems work inside and, most of all, how to build useful and safe applications with them.')}
{wwh('Generative AI is a family of models that learn the patterns in data and then produce new data, such as text, images, audio, video or code, that looks like what they learned from.',
     'It can write, summarise, translate, answer questions, write code and make pictures from plain language, which changes how almost every kind of software is built.',
     'A model is trained on huge amounts of examples to predict the next piece (a word piece, a pixel patch or a sound frame). At use time it repeats that prediction again and again to build a whole answer.')}
{scene('your phone keyboard', '<p>Type “see you” on a phone and it suggests “soon” or “tomorrow”. It learned from many messages which words usually come next. A large language model, LLM for short, is the same idea grown up: it predicts the next piece of text, but it looks at everything written so far and has learned from a large part of the public internet, books and code.</p>')}
{table(['Kind', 'What it makes', 'Everyday example'], [
    ['Text (LLMs)', 'Answers, essays, summaries, code', 'Claude, ChatGPT, Gemini, coding assistants'],
    ['Images', 'Pictures from a sentence', 'Stable Diffusion, DALL-E, Midjourney'],
    ['Audio', 'Speech and music', 'Text to speech voices, music generators'],
    ['Video', 'Short clips from text or an image', 'Text to video models'],
    ['Multimodal', 'Reads images and text together', 'Asking a model about a photo or a chart']])}
''', kw=['generative AI', 'large language model', 'LLM', 'next word prediction', 'autocomplete', 'multimodal', 'text to image'])

K.lesson('next', 'The one trick: predict what comes next', f'''
{talk('Everything a chatbot writes comes from one repeated step: look at the text so far and guess the next piece. The model gives every possible next piece a chance, picks one, adds it to the text, and does it again. The animation shows the smallest possible version. It learns from a few sentences you type, counts which word followed which, and then writes. Notice what goes wrong with so little data: it repeats itself, and when it meets a word it never saw, it is stuck. Real models avoid this by learning from trillions of words, and by using a neural network that looks at the whole text, not just the last word.')}
{viz('ganext')}
{run('bigram')}
{fx('The chain rule of language', 'P(w<sub>1</sub>, w<sub>2</sub>, ..., w<sub>n</sub>) = P(w<sub>1</sub>) &times; P(w<sub>2</sub> | w<sub>1</sub>) &times; ... &times; P(w<sub>n</sub> | w<sub>1</sub> ... w<sub>n&minus;1</sub>)', 'The chance of a whole text is the product of the chances of each piece given everything before it. An LLM learns the right hand side, one next piece at a time.', key=True)}
{see('nlp', 'ngrams', 'N-gram models in the NLP subject', 'The counting model above is a bigram model. The NLP subject builds n-gram models, smoothing and perplexity from first principles.')}
''', kw=['next token prediction', 'bigram', 'language model', 'chain rule of probability', 'greedy', 'autoregressive'])

K.lesson('kinds', 'Generative versus discriminative models', f'''
{talk('Machine learning before the generative boom was mostly discriminative. A discriminative model learns to tell things apart: spam or not spam, cat or dog, fraud or normal. A generative model learns what the data itself looks like, well enough to make new examples. The program below shows the difference with four made up e-mails. In practice the line has blurred, because a large language model can also classify things when you simply ask it, which is one reason LLMs became so popular so quickly.')}
{run('gen_vs_disc')}
{versus('Two kinds of models', ['', 'Discriminative', 'Generative'], [
    ['Learns', 'P(label | input)', 'P(data), or P(next piece | earlier pieces)'],
    ['Output', 'A label or a number', 'New text, images, audio or code'],
    ['Examples', 'Spam filter, fraud model, image classifier', 'LLMs, diffusion models, GANs, VAEs'],
    ['Data needed', 'Labelled examples', 'Mostly unlabelled raw data, in huge amounts']],
    'LLMs are generative, but they can also do discriminative jobs when you ask, such as classifying a review as positive or negative.')}
{see('deep-learning', 'dl-gans', 'GANs and other generative models', 'The Deep Learning subject builds autoencoders, GANs and diffusion models step by step.')}
''', kw=['generative model', 'discriminative model', 'P(x)', 'P(y|x)', 'classification', 'GAN', 'VAE', 'diffusion'])

K.lesson('history', 'How we got here: a short timeline', f'''
{talk('Generative AI did not appear overnight. In 2014 Ian Goodfellow and colleagues introduced GANs, two networks that compete to make realistic images. In 2017 a Google team published the paper Attention Is All You Need, which introduced the transformer, the design inside almost every modern language model. In 2018 the first GPT model showed that pretraining on lots of text and then adapting works well. GPT-3 in 2020 had 175 billion parameters and could do new tasks from a few examples in the prompt. On 30 November 2022 OpenAI released ChatGPT, and about two months later analysts at UBS estimated it had reached 100 million monthly users, the fastest growth of any consumer app at the time. Anthropic released Claude in March 2023, and Meta released the open weights Llama 2 in July 2023. Since then models have learned to read images, use tools, reason step by step and act as agents, and in November 2024 Anthropic introduced the Model Context Protocol to connect models to tools and data.')}
{table(['Year', 'Milestone', 'Why it mattered'], [
    ['2014', 'GANs (Goodfellow and colleagues)', 'Realistic generated images for the first time'],
    ['2017', 'The transformer: Attention Is All You Need', 'The design inside almost every LLM today'],
    ['2018', 'GPT-1 and BERT', 'Pretrain on lots of text, then adapt to tasks'],
    ['2020', 'GPT-3, 175 billion parameters', 'New tasks from a few examples in the prompt'],
    ['2022', 'Stable Diffusion (August), ChatGPT (30 November)', 'Open image generation, and chat for everyone'],
    ['2023', 'Claude (March), Llama 2 open weights (July)', 'Many strong models, including open ones to run yourself'],
    ['2024', 'Multimodal and reasoning models, MCP (November)', 'Models that see, think longer and use tools'],
    ['2025 to 2026', 'Agents in everyday work', 'Models that plan and carry out multi step tasks']])}
{note('Dates and numbers about specific products change fast. When you need an exact figure, check the provider’s own documentation for that day.', 'tip')}
''', kw=['history', 'GAN', 'transformer', 'Attention Is All You Need', 'GPT-3', '175 billion parameters', 'ChatGPT', 'Claude', 'Llama 2', 'Stable Diffusion', 'MCP'])

K.lesson('landscape', 'The landscape: models, sizes and who makes them', f'''
{talk('There are two big families of models. Closed models, such as Claude from Anthropic, GPT from OpenAI and Gemini from Google, run on the provider’s servers and you use them through an API, paying per token. Open weights models, such as Llama, Mistral, Qwen, Gemma and DeepSeek, publish the trained numbers so you can download and run them yourself, which helps with privacy and cost control. Size is measured in parameters, the learned numbers inside the model. More parameters usually means more knowledge and skill, but also more memory and cost. The program below shows how much memory the numbers alone need. A 175 billion parameter model needs about 350 gigabytes at 16 bits per number, which is why big models run on clusters of GPUs.')}
{run('params')}
{fx('Memory for the weights', 'memory (bytes) = parameters &times; bits per parameter / 8', 'At 16 bits each parameter takes 2 bytes. At 4 bits (quantized) it takes half a byte. This ignores the extra memory needed while the model runs.', key=True)}
{stack([
    ['Claude (Anthropic)', 'Closed models used through an API and apps', 'Strong reasoning, coding and long documents'],
    ['GPT (OpenAI)', 'Closed models through an API and ChatGPT', 'Wide ecosystem of tools'],
    ['Gemini (Google)', 'Closed models through an API and Google products', 'Google Cloud users, very long inputs'],
    ['Llama, Mistral, Qwen, Gemma, DeepSeek', 'Open weights you can download', 'Privacy, offline use, fine tuning, cost control'],
    ['Hugging Face Hub', 'Where most open models and data sets are shared', 'Finding and comparing open models']])}
''', kw=['closed model', 'open weights', 'Claude', 'GPT', 'Gemini', 'Llama', 'Mistral', 'Qwen', 'Gemma', 'DeepSeek', 'parameters', 'Hugging Face'])

K.lesson('first', 'Your first call to a real model', f'''
{talk('Using a model from code takes only a few lines. You install the provider’s software library, keep your API key in an environment variable, never in the code, and send a list of messages. The model sends back its answer. Below is a complete Python program that calls Claude. It is not run on this page because it needs your own key and costs a tiny amount per call, but every other program in this subject runs right here with no key at all. The Prompts and APIs section teaches API calls properly, with streaming, errors, cost and the same thing in TypeScript.')}
{show('hello_claude.py', API_HELLO, {1: 'The official Anthropic Python library. Install it with pip install anthropic.', 3: 'The client finds your key in the environment, so the key never appears in the code.', 5: 'The model id names which model answers.', 6: 'The longest answer you allow, counted in tokens.', 7: 'The conversation so far: a list of messages, each with a role and content.', 9: 'The answer is a list of blocks. Text blocks hold the words.'})}
{steps('Set up your computer for this subject', [
    'Install Python 3.12 or newer from python.org (Windows and macOS) or your package manager (Linux).',
    'Make a project folder and a virtual environment: <code>python3 -m venv .venv</code>, then activate it.',
    'Install the library: <code>pip install anthropic</code>.',
    'Create an API key in the Claude Console and store it as the environment variable ANTHROPIC_API_KEY.',
    'Save the program above as hello_claude.py and run <code>python hello_claude.py</code>.'])}
{note('Never paste an API key into code you share or commit to Git. Anyone with the key can spend your money. Use environment variables or a secrets manager.', 'warn')}
''', kw=['API', 'API key', 'environment variable', 'anthropic', 'pip install', 'messages', 'model id', 'claude-opus-5-5', 'virtual environment'])

K.lesson('limits', 'What goes wrong: hallucination, bias and cost', f'''
{talk('A model that predicts likely text will sometimes write text that sounds right but is false. This is called hallucination. In June 2023 a US court in the case Mata versus Avianca fined two lawyers 5,000 dollars after they filed a brief with court cases that ChatGPT had made up. In February 2024 a Canadian tribunal ordered Air Canada to honour a refund policy that its website chatbot had invented. The lesson is not to avoid these tools, but to design systems that check answers, ground them in real documents and keep a human in the loop where it matters. Models can also repeat biases from their training data, leak private data if you feed it to them carelessly, and cost real money at scale. Later sections teach the defences: retrieval, evaluation, guardrails and LLMOps.')}
{table(['Problem', 'What it looks like', 'Main defence (chapter)'], [
    ['Hallucination', 'Confident but false facts or citations', 'Retrieval with sources (RAG), evaluation, human review'],
    ['Stale knowledge', 'Does not know recent events', 'Retrieval, tools such as web search'],
    ['Bias', 'Unfair answers about groups of people', 'Evaluation sets, guardrails, careful prompts'],
    ['Prompt injection', 'Hidden instructions in a document take control', 'Guardrails and least privilege tools'],
    ['Cost and speed', 'Big bills and slow answers', 'Smaller models, caching, batching (LLMOps)'],
    ['Privacy', 'Personal data sent to a provider', 'Redaction, data policies, local models']])}
{note('A model does not look facts up unless you give it a tool or documents. On its own, it only predicts likely text.', 'warn')}
''', kw=['hallucination', 'Mata v. Avianca', 'Air Canada chatbot', 'bias', 'stale knowledge', 'knowledge cutoff', 'prompt injection', 'privacy', 'cost'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that a language model predicts the next piece of text and can use a chatbot well. A student can call a model from code and explain tokens and probabilities. A professional AI engineer builds whole systems: retrieval, agents, evaluation, guardrails and monitoring. A researcher works on the models themselves, their training, alignment and efficiency. This subject walks you up all four levels.')}
{ladder(
    '<p>A generative model learns patterns from examples and makes new things. A chatbot writes by guessing the next word again and again, like a phone keyboard that has read a whole library.</p>',
    '<p>An LLM models P(next token | earlier tokens) with a transformer trained on trillions of tokens. You call it through an API with messages, and sampling choices change how varied the output is.</p>',
    '<p>Production systems combine an LLM with retrieval, tools, structured output, evaluation sets, guardrails, caching and monitoring. Model choice is a trade off of quality, latency, cost and privacy.</p>',
    '<p>Research topics include scaling laws, efficient attention, alignment from human and AI feedback, interpretability, reasoning with more test time compute, and measuring dangerous capabilities.</p>')}
{grow('Use chatbots well and explain next token prediction.', 'Call models from code and build retrieval and tools around them.', 'Design, evaluate and operate reliable LLM systems at scale.')}
''', kw=['beginner', 'expert', 'AI engineer', 'career path'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Generative AI</b> learns patterns in data and makes new text, images, audio, video or code.',
    '<b>LLMs</b> predict the next piece of text again and again. P(text) is the product of next piece chances.',
    '<b>Generative versus discriminative</b>: P(data) versus P(label | input). LLMs can do both kinds of job.',
    '<b>Timeline</b>: GANs 2014, transformer 2017, GPT-3 2020, ChatGPT 30 November 2022, Claude March 2023, MCP November 2024.',
    '<b>Families</b>: closed models through APIs, open weights you run yourself. Memory = parameters &times; bits / 8.',
    '<b>Risks</b>: hallucination (Mata v. Avianca 2023), stale knowledge, bias, prompt injection, cost and privacy.'],
    'Foundations 1.2: tokens, the pieces a model actually reads and writes.')}
{files('Two tasks: build a next word table and generate greedy text from it.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does a large language model do again and again to write an answer?', ['Searches the web', 'Predicts the next piece of text', 'Copies a stored answer', 'Runs a fixed rule list'], 1, 'Like a phone keyboard.', 'It predicts one piece, adds it, and repeats.')
K.quiz('e', 'Which of these is a generative AI task?', ['Sorting e-mails into spam or not', 'Writing a poem from a short request', 'Checking if a card payment is fraud', 'Counting words'], 1, 'It makes something new.', 'Writing new text is generation.')
K.quiz('e', 'What does “open weights” mean?', ['The model is free to use online', 'The trained numbers can be downloaded and run yourself', 'Anyone can edit the model on a website', 'The model has no safety rules'], 1, 'Weights are the learned numbers.', 'You download the parameters and run the model on your own hardware.')
K.quiz('e', 'What is a hallucination in generative AI?', ['A picture of a dream', 'Confident text that is false', 'A slow answer', 'A crash'], 1, 'Sounds right, is wrong.', 'The model predicts likely text, which is not always true text.')
K.quiz('m', 'Which 2017 paper introduced the transformer?', ['Generative Adversarial Nets', 'Attention Is All You Need', 'Language Models are Few-Shot Learners', 'Deep Residual Learning'], 1, 'Attention.', 'Vaswani and colleagues at Google, 2017.')
K.quiz('m', 'A discriminative model learns which quantity?', ['P(data)', 'P(label | input)', 'P(next pixel)', 'The size of the data'], 1, 'Telling things apart.', 'It maps inputs to labels.')
K.quiz('m', 'How much memory do the weights of a 7 billion parameter model need at 16 bits?', ['7 GB', '14 GB', '28 GB', '3.5 GB'], 1, '2 bytes each.', '7e9 &times; 2 bytes = 14 GB.')
K.quiz('m', 'Where should an API key live?', ['In the code', 'In an environment variable or secrets manager', 'In a public README', 'In the prompt'], 1, 'Keep it out of code.', 'Anyone with the key can spend your money.')
K.quiz('m', 'What happened in Mata v. Avianca (2023)?', ['A chatbot gave a wrong refund policy', 'Lawyers were fined for citing cases a chatbot made up', 'A model leaked passwords', 'An image model copied art'], 1, 'Court, fake cases.', 'The court imposed a 5,000 dollar penalty.')
K.quiz('h', 'Why does the tiny bigram model in the animation get stuck on an unseen word?', ['It ran out of memory', 'It has no counts for that word, so no next word chances', 'It is too large', 'The word is too long'], 1, 'No data, no guess.', 'Real models use a neural network that generalises and huge training data.')
K.quiz('h', 'By the chain rule, P(“the cat sat”) equals which product?', ['P(the) &times; P(cat) &times; P(sat)', 'P(the) &times; P(cat | the) &times; P(sat | the cat)', 'P(sat | cat)', 'P(the | cat | sat)'], 1, 'Each piece given what came before.', 'This is exactly what an autoregressive model learns.')
K.quiz('x', 'In the style of an AI engineer interview: a support bot invents a refund rule. Which design change helps most?', ['Use a bigger model only', 'Ground answers in the real policy documents and refuse when no source is found', 'Raise the randomness', 'Remove the system prompt'], 1, 'Moffatt v. Air Canada.', 'Retrieval with sources plus a refusal rule targets the root cause.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'After “the”, the counts are cat 2, dog 2, mat 1, fish 1. What is P(cat | the)? Round to 2 decimals.', '0.33', 'cat count over the total.', ['Total after “the”: 2 + 2 + 1 + 1 = 6.', 'cat appears 2 times.', eq('2 / 6 &asymp; 0.33')], check=round(2 / 6, 2))
K.calc('e', 'How many gigabytes do 175 billion parameters need at 16 bits (2 bytes) each?', '350', 'Parameters times bytes.', ['Bytes = 175e9 &times; 2 = 350e9.', 'One gigabyte here is 1e9 bytes.', eq('350 GB')], check=175e9 * 2 / 1e9)
K.calc('m', 'The same 8 billion parameter model is stored at 4 bits. How many gigabytes?', '4', '4 bits is half a byte.', ['Bytes per parameter = 4 / 8 = 0.5.', '8e9 &times; 0.5 = 4e9 bytes.', eq('4 GB')], check=8e9 * 0.5 / 1e9)
K.calc('m', 'P(the) = 0.2, P(cat | the) = 0.3, P(sat | the cat) = 0.5. What is P(the cat sat)?', '0.03', 'Multiply the chain.', ['Chain rule: multiply each conditional.', '0.2 &times; 0.3 = 0.06.', eq('0.06 &times; 0.5 = 0.03')], check=round(0.2 * 0.3 * 0.5, 4))
K.calc('m', 'ChatGPT launched on 30 November 2022 and reached about 100 million users in about 2 months. Average new users per day? Use 61 days, round to the nearest thousand.', '1639000', '100 million over 61 days.', ['100,000,000 / 61 = 1,639,344.', 'Round to the nearest thousand.', eq('&asymp; 1,639,000 per day')], check=round(100_000_000 / 61, -3))
K.calc('h', 'A model gives the right next word with chance 0.9 each time, independently. What is the chance that all 20 words of an answer are right? Round to 3 decimals.', '0.122', '0.9 to the power 20.', ['Independent steps multiply.', '0.9<sup>20</sup> = 0.1216.', eq('&asymp; 0.122')], check=round(0.9 ** 20, 3))

# ------------------------------------------------------------------------------------------------ assignments
K.assign('next_table', 'e', 'Build a next word table',
         '<p>Write <code>next_table(words)</code>. words is a list of strings. Return a dict that maps each word to a dict of the words that came right after it and how many times. The last word has nothing after it.</p>',
         '''
def next_table(words):
    # your code here
    pass
''', [('next_table(["a", "b", "a", "b", "c"])', {'a': {'b': 2}, 'b': {'a': 1, 'c': 1}}), ('next_table(["x"])', {}), ('next_table(["x", "x"])', {'x': {'x': 1}})],
         '''
def next_table(words):
    table = {}
    for a, b in zip(words, words[1:]):
        table.setdefault(a, {})
        table[a][b] = table[a].get(b, 0) + 1
    return table
''', 'zip(words, words[1:]) gives every pair of neighbours.', '<p>This is the training step of a bigram model. An LLM learns a far richer version of the same table inside its weights.</p>')
K.assign('greedy_text', 'm', 'Greedy text from a table',
         '<p>Write <code>greedy(table, start, n)</code>. Starting from start, add up to n words, each time the most common next word (break ties by the alphabetically first word). Stop early if a word has no next words. Return the words as one string joined by spaces.</p>',
         '''
def greedy(table, start, n):
    # your code here
    pass
''', [('greedy({"a": {"b": 2, "c": 1}, "b": {"a": 1}}, "a", 3)', 'a b a b'), ('greedy({"a": {"c": 1, "b": 1}}, "a", 5)', 'a b'), ('greedy({}, "z", 2)', 'z')],
         '''
def greedy(table, start, n):
    out = [start]
    for _ in range(n):
        options = table.get(out[-1])
        if not options:
            break
        best = sorted(options.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        out.append(best)
    return " ".join(out)
''', 'Sort by count descending, then by the word, and take the first.', '<p>Greedy decoding always takes the top choice. The Sampling chapter shows why real systems often add a little randomness.</p>')

K.must('Generative AI', 'Learns the patterns in data and makes new text, images, audio, video or code. LLMs predict the next piece of text again and again (autoregressive).')
K.must('Chain rule', 'P(w1 ... wn) = product of P(wi | w1 ... wi-1). The model learns the next piece chances.')
K.must('Two families', 'Closed models (Claude, GPT, Gemini) through APIs, open weights (Llama, Mistral, Qwen, Gemma, DeepSeek) to run yourself. Memory = parameters &times; bits / 8.')
K.must('Timeline', 'GANs 2014, transformer 2017, GPT-3 175B 2020, ChatGPT 30 Nov 2022, Claude Mar 2023, Llama 2 Jul 2023, MCP Nov 2024.')
K.must('Risks', 'Hallucination (Mata v. Avianca 2023, Air Canada chatbot 2024), stale knowledge, bias, prompt injection, privacy, cost. Ground answers and keep humans in the loop.')

T = K.topic(
    slug='ga-intro', topic='ga-intro', step=(1, 'What a language model is', 'ga-f1', 'What generative AI is, the tokens a model reads and the vectors that carry meaning.', 'How LLMs work'),
    title='What generative AI is: models that make new things', short='What generative AI is', badge='1.1', minutes=55,
    lead='What generative AI and large language models are, the one trick of predicting what comes next, generative versus discriminative models, the history from GANs to agents, the model landscape, a first real API call and what goes wrong.',
    desc='generative AI, large language model, LLM, next token prediction, autoregressive, chain rule, bigram, generative model, discriminative model, transformer, GPT-3, ChatGPT, Claude, Llama, open weights, parameters, API key, hallucination, Mata v. Avianca, Air Canada',
    summary='What generative AI is, next word prediction, generative against discriminative, a short history, closed and open models, a first API call and the main risks.',
    keywords=['generative AI', 'LLM', 'next token prediction', 'open weights', 'hallucination', 'ChatGPT'],
    recap='<p>A generative model learns patterns and makes new data. An LLM writes by predicting the next piece again and again. Use it through an API or run open weights yourself, and design for its mistakes.</p>',
    added='2026-12-02')
