# Foundations 1.2: tokens and tokenizers. Checked against Sennrich, Haddow and Birch, "Neural Machine Translation of
# Rare Words with Subword Units" (2016, BPE for NLP), Gage's 1994 byte pair compression, Radford et al. (GPT-2, 2019,
# byte level BPE, vocabulary 50,257), Devlin et al. (BERT, WordPiece, vocabulary about 30,000), Kudo and Richardson
# (SentencePiece, 2018), Kudo (unigram language model tokenizer, 2018), Meta's Llama 3 model card (vocabulary
# 128,256), OpenAI's help article on tokens (about 4 characters or three quarters of an English word per token),
# Petrov et al., "Language Model Tokenizers Introduce Unfairness Between Languages" (2023), and Anthropic's token
# counting endpoint documentation (POST /v1/messages/count_tokens).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api

chapter('ga-tokens')
K = Kit()

K.code('bpe_train', r'''
# Train a tiny byte pair encoding (BPE) tokenizer on a few words
import re
from collections import Counter

words = Counter("low lower lowest new newest low".split())
seqs = {w: ["_" + w[0]] + list(w[1:]) for w in words}    # "_" marks the start of a word

def merge(s, a, b):                          # glue every neighbouring a, b into one token
    pattern = rf"(?<!\S){re.escape(a)} {re.escape(b)}(?!\S)"   # whole tokens only
    return re.sub(pattern, a + b, " ".join(s)).split()

for step in range(4):
    pairs = Counter()
    for w, s in seqs.items():
        pairs.update({p: words[w] for p in zip(s, s[1:])})
    (a, b), n = pairs.most_common(1)[0]
    seqs = {w: merge(s, a, b) for w, s in seqs.items()}
    print(f"merge {step + 1}: {a!r} + {b!r} (seen {n} times)")

for w, s in seqs.items():
    print(f"{w:7s} -> {s}")
''')

K.code('bpe_encode', r'''
# Use learned merge rules, in order, to split words the tokenizer has never seen
import re

merges = [("_l", "o"), ("_lo", "w"), ("e", "s"), ("es", "t")]

def encode(word):
    s = ["_" + word[0]] + list(word[1:])
    for a, b in merges:                     # apply each rule in the order it was learned
        pattern = rf"(?<!\S){re.escape(a)} {re.escape(b)}(?!\S)"
        s = re.sub(pattern, a + b, " ".join(s)).split()
    return s

for w in ["low", "lowest", "lowly", "best"]:
    print(f"{w:7s} -> {encode(w)}  ({len(encode(w))} tokens)")
''')

K.code('bytes', r'''
# Why tokenizers start from bytes: every character in every language becomes 1 to 4 bytes in UTF-8
for text in ["cat", "café", "नमस्ते", "你好", "👋"]:
    b = text.encode("utf-8")
    print(f"{text!r:12} characters={len(text):2d} bytes={len(b):2d}  {list(b)[:8]}")
''')

K.code('estimate', r'''
# A rough token estimate for English text: about 4 characters per token (a rule of thumb, not exact)
text = "Generative AI models read text as tokens, small pieces that are often parts of words."
chars = len(text)
words = len(text.split())
print("characters:", chars, " words:", words)
print("estimate from characters (/4):", round(chars / 4))
print("estimate from words (x 4/3):", round(words * 4 / 3))
print("For exact counts use the provider's own tokenizer or token counting endpoint.")
''')

COUNT_API = '''import anthropic

client = anthropic.Anthropic()
count = client.messages.count_tokens(
    model="claude-opus-5-5",
    messages=[{"role": "user", "content": "How many tokens is this sentence?"}],
)
print(count.input_tokens)'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('why', 'Tokens: the pieces a model reads', f'''
{talk('A language model does not read letters or whole words. It reads tokens, which are small pieces of text such as a short word, part of a longer word, a space plus a word, or a punctuation mark. The word “unbelievable” might become three tokens such as “un”, “believ” and “able”. A very common word such as “the” is usually one token. Tokens matter to you for three practical reasons. Providers charge per token, context windows are measured in tokens, and some odd model mistakes, such as miscounting the letters in a word, happen because the model never saw the letters, only the tokens. A handy rule of thumb for English is that one token is about four characters, or about three quarters of a word.')}
{wwh('A token is a piece of text, often part of a word, that the model treats as one symbol. A tokenizer turns text into a list of token ids and back again.',
     'Words are too many to list (new names, typos, languages), and letters are too small (texts become very long). Subword tokens balance the two.',
     'A tokenizer learns a vocabulary of frequent pieces from lots of text, for example with byte pair encoding, then splits any new text into those pieces.')}
{table(['Text', 'Possible tokens', 'Why'], [
    ['the cat', '“the”, “ cat”', 'Common words are one token, and the space is part of the token'],
    ['unbelievable', '“un”, “believ”, “able”', 'Rarer words are split into common pieces'],
    ['GPT-4o', '“G”, “PT”, “-”, “4”, “o”', 'Names and numbers often break into many pieces'],
    ['नमस्ते', 'several byte pieces', 'Languages less common in training data need more tokens']])}
{fx('Rule of thumb for English', '1 token &asymp; 4 characters &asymp; 0.75 words', 'Only an estimate. Code, numbers and other languages often need more tokens per character.', key=True)}
''', kw=['token', 'tokenizer', 'token id', 'subword', 'vocabulary', '4 characters per token', 'pricing per token'])

K.lesson('bpe', 'Byte pair encoding, step by step', f'''
{talk('The most common way to build a tokenizer is byte pair encoding, BPE. It began in 1994 as a data compression trick and was brought to language models by Sennrich and colleagues in 2016. You start with single characters, or bytes. Then you count every pair of neighbours in a big pile of text, glue the most frequent pair into a new token, and repeat thousands of times. Each glue step is a merge rule, kept in order. In the animation, type your own text and watch frequent words collapse into single tokens while rare words stay in pieces. GPT-2 learned about 50,000 merges this way.')}
{viz('gabpe')}
{run('bpe_train')}
{steps('The BPE training loop', ['Split every word into single characters (or bytes), with a mark for the word start.',
       'Count every pair of neighbouring symbols, weighted by how often each word appears.',
       'Merge the most frequent pair into one new symbol everywhere.',
       'Write the merge rule down in order, and add the new symbol to the vocabulary.',
       'Repeat until the vocabulary reaches the target size, such as 50,000 or 100,000.'])}
''', kw=['byte pair encoding', 'BPE', 'merge rule', 'Sennrich 2016', 'Gage 1994', 'GPT-2 50,257', 'vocabulary size'])

K.lesson('encode', 'Encoding new text and the byte fallback', f'''
{talk('Once the merge rules exist, the tokenizer can split text it has never seen. It starts from characters and applies the merge rules in the same order they were learned. A new word such as “lowly” still gets the familiar piece “low”, plus leftover letters. Modern tokenizers work on bytes rather than characters. Every character in every language, and every emoji, is one to four bytes in UTF-8, so a byte level tokenizer can always write any text without an unknown token. The price is that text in languages that were rare in the training data is split into many small pieces, which makes it slower and more expensive to process.')}
{run('bpe_encode')}
{run('bytes')}
{note('Because the space is usually glued to the following word, “ cat” and “cat” are different tokens. That is why tiny changes in spacing can change model behaviour.', 'warn')}
''', kw=['encode', 'decode', 'byte level BPE', 'UTF-8', 'unknown token', 'byte fallback', 'leading space'])

K.lesson('kinds', 'BPE, WordPiece, Unigram and SentencePiece', f'''
{talk('Byte pair encoding is not the only method. BERT uses WordPiece, which picks merges that most increase the likelihood of the training text rather than the raw pair count. The unigram method, from Kudo in 2018, starts with a big vocabulary and removes the pieces that matter least. SentencePiece is a toolkit that treats the input as a raw stream, including spaces, so it works for languages such as Japanese and Chinese that do not separate words with spaces. Vocabulary sizes have grown over time: about 30,000 for BERT, 50,257 for GPT-2, and 128,256 for Llama 3. A bigger vocabulary means fewer tokens per text but a bigger embedding table.')}
{versus('Tokenizer families', ['', 'BPE', 'WordPiece', 'Unigram'], [
    ['How it grows', 'Merge the most frequent pair', 'Merge the pair that best raises likelihood', 'Start big, remove the least useful pieces'],
    ['Used by', 'GPT family, Llama, many open models', 'BERT and its relatives', 'T5 and others, through SentencePiece'],
    ['Splitting new text', 'Apply merges in order', 'Longest match first', 'Most likely split (Viterbi)']],
    'All three learn subword pieces from data. Byte level BPE is the most common choice for chat models today.')}
{see('nlp', 'tokenisation', 'Classic tokenisation in the NLP subject', 'Sentence splitting, word tokens and vocabularies with NLTK, the older word based view.')}
''', kw=['WordPiece', 'Unigram', 'SentencePiece', 'BERT', 'Llama 3 128,256', 'vocabulary size', 'Viterbi'])

K.lesson('cost', 'Why tokens matter: cost, limits and odd mistakes', f'''
{talk('Tokens are the unit of money and memory for language models. Providers price input tokens and output tokens separately, usually per million tokens, and output tokens cost more. The context window, the most text a model can look at in one go, is also counted in tokens, and it includes your prompt, any documents, the conversation so far and the answer. Tokens also explain some famous mistakes. Asked how many times the letter r appears in “strawberry”, models used to answer wrongly, because they see a few tokens, not ten letters. And a 2023 study by Petrov and colleagues found that the same text can need many times more tokens in some languages than in English, so users of those languages pay more and fit less into the context window.')}
{run('estimate')}
{fx('Cost of one request', 'cost = input tokens &times; input price + output tokens &times; output price', 'Prices are quoted per million tokens, so divide by 1,000,000. Output tokens usually cost several times more than input tokens.', key=True)}
{api('count_tokens.py', COUNT_API, {4: 'The token counting endpoint returns the exact count for this model without generating an answer.', 6: 'Send exactly the messages you plan to send for real.', 8: 'input_tokens is the number you will be billed for as input.'})}
{note('Never estimate tokens with another provider’s tokenizer. Each model family has its own vocabulary, and even a new model from the same provider can count differently.', 'warn')}
''', kw=['token pricing', 'input tokens', 'output tokens', 'context window', 'count_tokens', 'strawberry problem', 'tokenizer unfairness', 'Petrov 2023'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows that models read tokens, not words, and that one token is about four English characters. A student can train a small BPE tokenizer and explain merges. A professional counts tokens before sending requests, budgets context windows and watches token costs per feature. An expert studies how tokenizer choices affect multilingual fairness, arithmetic and code, and research on models that read raw bytes.')}
{ladder(
    '<p>Models chop text into small pieces called tokens. Common words are one piece, rare words are several. You pay per piece.</p>',
    '<p>Byte level BPE learns merge rules from data. Encoding applies the rules in order. Vocabulary sizes range from about 30,000 to over 100,000.</p>',
    '<p>Count tokens with the provider endpoint, budget the context window (prompt plus documents plus history plus answer), and track input and output tokens per request for cost.</p>',
    '<p>Tokenization affects arithmetic, spelling tasks and fairness across languages. Research explores byte level and tokenizer free models and better multilingual vocabularies.</p>')}
{grow('Explain tokens and estimate counts.', 'Train and apply a BPE tokenizer.', 'Plan budgets and study tokenizer effects on quality.')}
''', kw=['beginner', 'expert', 'tokenizer free', 'byte level models'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Tokens</b> are subword pieces. English: about 4 characters or 0.75 words per token.',
    '<b>BPE</b>: start from bytes, merge the most frequent neighbour pair, repeat. Keep merge rules in order.',
    '<b>Encoding</b> applies the merges in order. Byte level means no unknown tokens, ever.',
    '<b>Families</b>: BPE (GPT, Llama), WordPiece (BERT), Unigram through SentencePiece. Vocab 30k to 128k+.',
    '<b>Why it matters</b>: price per token, context window in tokens, spelling and counting mistakes, language unfairness.',
    '<b>Count exactly</b> with the provider’s tokenizer or count_tokens endpoint.'],
    'Foundations 1.3: embeddings, the vectors that carry meaning.')}
{files('Two tasks: count neighbour pairs and apply merge rules to a word.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What is a token?', ['Always one whole word', 'A small piece of text the model treats as one symbol', 'A password for the API', 'One letter'], 1, 'Pieces.', 'Often part of a word, sometimes a whole word or a symbol.')
K.quiz('e', 'Roughly how many English characters is one token?', ['1', '4', '20', '100'], 1, 'Rule of thumb.', 'About 4 characters, or 0.75 words.')
K.quiz('e', 'Which costs more per token with most providers?', ['Input tokens', 'Output tokens', 'They are always equal', 'Neither is charged'], 1, 'Writing is harder.', 'Output tokens are priced several times higher.')
K.quiz('e', 'In BPE training, what gets merged at each step?', ['The rarest pair', 'The most frequent pair of neighbours', 'Two random letters', 'Whole sentences'], 1, 'Frequency.', 'The top pair becomes one new token.')
K.quiz('m', 'Why do modern tokenizers start from bytes?', ['Bytes are faster to type', 'Any text in any language can always be written, so no unknown tokens', 'It makes the vocabulary smaller than 10', 'Bytes cost less'], 1, 'UTF-8.', 'Every character is 1 to 4 bytes.')
K.quiz('m', 'Which model family is known for WordPiece?', ['GPT-2', 'BERT', 'Llama 3', 'Stable Diffusion'], 1, 'Google, 2018.', 'BERT uses WordPiece with about 30,000 pieces.')
K.quiz('m', 'Why did models miscount the r’s in “strawberry”?', ['They cannot count', 'They see tokens, not individual letters', 'The word is too long', 'r is a rare letter'], 1, 'The letters are hidden inside tokens.', 'Spelling tasks fight the tokenizer.')
K.quiz('m', 'What does the context window count?', ['Only the answer', 'Prompt, documents, history and answer, in tokens', 'Characters of the question only', 'The number of API calls'], 1, 'Everything the model sees and writes.', 'All of it must fit, measured in tokens.')
K.quiz('h', 'How does a BPE tokenizer split a new word?', ['It looks it up in a dictionary', 'It applies the learned merge rules in the order they were learned', 'It picks random pieces', 'It always uses single letters'], 1, 'Order matters.', 'Merges are applied in training order.')
K.quiz('h', 'What did Petrov and colleagues (2023) find?', ['All languages need the same number of tokens', 'Some languages need many more tokens for the same text, so cost and context differ', 'Tokenizers are not needed', 'Emojis are free'], 1, 'Unfairness.', 'Users of under represented languages pay more and fit less.')
K.quiz('x', 'A larger vocabulary has which trade off?', ['Fewer tokens per text but a bigger embedding table and output layer', 'More tokens per text and a smaller model', 'No effect', 'It removes the need for training'], 0, 'Two sides.', 'Each vocabulary entry needs its own embedding row and output weight.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A 2,000 character English document. Estimate the tokens with 4 characters per token.', '500', 'Divide by 4.', ['Rule of thumb: 1 token per 4 characters.', '2,000 / 4.', eq('500 tokens')], check=500)
K.calc('e', 'A reply has 300 words. Estimate tokens with 0.75 words per token.', '400', 'Words divided by 0.75.', ['tokens = words / 0.75.', '300 / 0.75.', eq('400 tokens')], check=400)
K.calc('m', 'Input price 4 dollars per million tokens, output 20 dollars per million. A request uses 3,000 input and 500 output tokens. Cost in dollars?', '0.022', 'Two parts.', ['Input: 3,000 &times; 4 / 1,000,000 = 0.012.', 'Output: 500 &times; 20 / 1,000,000 = 0.010.', eq('0.012 + 0.010 = 0.022 dollars')], check=round(3000 * 4 / 1e6 + 500 * 20 / 1e6, 4))
K.calc('m', 'The same request runs 10,000 times a day. Daily cost in dollars?', '220', 'Multiply.', ['One request costs 0.022 dollars.', '0.022 &times; 10,000.', eq('220 dollars per day')], check=round(0.022 * 10000, 2))
K.calc('m', 'Words with counts: low 2, lower 1. Split as _l o w and _l o w e r. How many times does the pair (_l, o) appear?', '3', 'Weight by word counts.', ['low has the pair once and appears 2 times: 2.', 'lower has it once and appears 1 time: 1.', eq('2 + 1 = 3')], check=3)
K.calc('h', 'A context window holds 200,000 tokens. The system prompt is 2,000, documents 150,000, history 30,000. How many tokens are left for the answer?', '18000', 'Subtract everything.', ['Used: 2,000 + 150,000 + 30,000 = 182,000.', '200,000 &minus; 182,000.', eq('18,000 tokens')], check=18000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('pair_counts', 'e', 'Count neighbour pairs',
         '<p>Write <code>pair_counts(seqs)</code>. seqs is a dict that maps a tuple of symbols to how many times that word appears. Return a dict that maps each pair of neighbouring symbols, written as the string <code>a + " " + b</code>, to its total weighted count.</p>',
         '''
def pair_counts(seqs):
    # your code here
    pass
''', [('pair_counts({("l", "o", "w"): 2, ("l", "o"): 1})', {'l o': 3, 'o w': 2}), ('pair_counts({("a",): 5})', {}), ('pair_counts({})', {})],
         '''
def pair_counts(seqs):
    out = {}
    for s, n in seqs.items():
        for a, b in zip(s, s[1:]):
            key = a + " " + b
            out[key] = out.get(key, 0) + n
    return out
''', 'Loop over neighbours with zip(s, s[1:]) and add the word count.', '<p>This is the counting half of BPE training. The other half merges the winner.</p>')
K.assign('apply_merges', 'm', 'Apply merge rules',
         '<p>Write <code>apply_merges(symbols, merges)</code>. symbols is a list of strings, merges a list of (a, b) pairs in learned order. For each rule in order, replace every neighbouring a, b (left to right, no overlaps) with a + b. Return the final list.</p>',
         '''
def apply_merges(symbols, merges):
    # your code here
    pass
''', [('apply_merges(["l", "o", "w"], [("l", "o"), ("lo", "w")])', ['low']), ('apply_merges(["a", "a", "a"], [("a", "a")])', ['aa', 'a']), ('apply_merges(["x", "y"], [])', ['x', 'y'])],
         '''
def apply_merges(symbols, merges):
    s = list(symbols)
    for a, b in merges:
        out, i = [], 0
        while i < len(s):
            if i + 1 < len(s) and s[i] == a and s[i + 1] == b:
                out.append(a + b)
                i += 2
            else:
                out.append(s[i])
                i += 1
        s = out
    return s
''', 'Walk with an index, and skip two places after a merge.', '<p>This is exactly how a BPE tokenizer encodes new text.</p>')

K.must('Tokens', 'Subword pieces with ids. English: about 4 characters or 0.75 words per token. Spaces are usually glued to the next word.')
K.must('BPE', 'Start from bytes. Count neighbour pairs, merge the most frequent, record the rule, repeat to the target vocabulary size. Encode by applying rules in order.')
K.must('Families', 'BPE (GPT-2 50,257, Llama 3 128,256), WordPiece (BERT about 30,000), Unigram through SentencePiece. Bigger vocab: fewer tokens, bigger embedding table.')
K.must('Why it matters', 'Pricing per input and output token, context windows in tokens, letter counting mistakes, more tokens for under represented languages.')
K.must('Count exactly', 'Use the provider tokenizer or count_tokens endpoint. Never use another model family’s tokenizer.')

T = K.topic(
    slug='ga-tokens', topic='ga-tokens', step=(1, 'What a language model is', 'ga-f1', 'What generative AI is, the tokens a model reads and the vectors that carry meaning.', 'How LLMs work'),
    title='Tokens and tokenizers: how text becomes pieces', short='Tokens and tokenizers', badge='1.2', minutes=55,
    lead='What tokens are and why they matter, byte pair encoding trained step by step on your own text, encoding new words, byte fallback, WordPiece and Unigram, and how tokens drive cost, context windows and odd mistakes.',
    desc='token, tokenizer, subword, byte pair encoding, BPE, merge rules, byte level, UTF-8, WordPiece, Unigram, SentencePiece, vocabulary size, GPT-2, BERT, Llama 3, token pricing, context window, count_tokens, strawberry, tokenizer unfairness',
    summary='Tokens, BPE training and encoding, byte fallback, tokenizer families, and token counts for cost and context.',
    keywords=['token', 'tokenizer', 'BPE', 'WordPiece', 'SentencePiece', 'count tokens'],
    recap='<p>Models read tokens learned by BPE from bytes. Tokens set the price, fill the context window and explain some odd mistakes. Count them with the provider’s own tools.</p>',
    added='2026-12-02')
