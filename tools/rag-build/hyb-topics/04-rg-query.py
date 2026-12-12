# Hybrid search and ranking 5.4: improving the question. Checked against Gao, Ma, Lin and Callan 2022 (HyDE, Precise
# Zero-Shot Dense Retrieval without Relevance Labels, arXiv 2212.10496, ACL 2023), Zheng et al. 2023 (Take a Step Back,
# step-back prompting, Google DeepMind), Ma et al. 2023 (Query Rewriting for Retrieval-Augmented Large Language Models,
# EMNLP), Rackauckas 2024 (RAG-Fusion: multiple queries plus reciprocal rank fusion), the LangChain and LlamaIndex docs
# (MultiQueryRetriever, condense question chat engines, query routing), and Ollama's chat API with JSON output (format).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab

chapter('rg-query')
K = Kit()

K.code('condense', r'''
# Condense a follow up question with the chat history (a rule based stand in for an LLM rewrite)
import re

history = ["I bought an XJ-4471 phone last week.", "It will not turn on."]
followups = ["How long does a refund take?", "Can I return it?", "What about the charger?"]

def last_product(hist):
    for line in reversed(hist):
        m = re.search(r"\b[A-Z]{2}-\d{4}\b", line)
        if m:
            return m.group(0)
    return None

def condense(q, hist):
    prod = last_product(hist)
    if not prod:
        return q
    q = re.sub(r"\bit\b", f"the {prod}", q)
    return q if prod in q else q.rstrip("?") + f" for the {prod}?"

for q in followups:
    print(f"{q!r:34} -> {condense(q, history)!r}")
''')

K.code('multi', r'''
# Multi query retrieval: search several phrasings, fuse with reciprocal rank fusion
docs = {
    "d1": "refunds for the xj-4471 are paid within 7 days",
    "d2": "money goes back to the card you paid with",
    "d3": "returns need the original box",
    "d4": "delivery takes 2 to 5 days",
}
variants = ["xj-4471 refund time", "when do i get my money back", "how many days for a refund"]

def search(q):
    words = set(q.split())
    hits = [(len(words & set(t.split())), d) for d, t in docs.items()]
    return [d for s, d in sorted(hits, key=lambda h: (-h[0], h[1])) if s > 0]

fused = {}
for v in variants:
    ranked = search(v)
    print(f"{v!r:30} -> {ranked}")
    for r, d in enumerate(ranked, start=1):
        fused[d] = fused.get(d, 0) + 1 / (60 + r)
print("fused:", sorted(fused, key=fused.get, reverse=True))
''')

K.code('route', r'''
# Route a question to the right source before searching
ROUTES = [
    ("orders",   ["order", "delivery", "track", "shipped"]),
    ("policies", ["refund", "return", "warranty", "exchange"]),
    ("manuals",  ["battery", "charger", "screen", "settings"]),
]

def route(q):
    words = set(q.lower().replace("?", "").split())
    scored = [(len(words & set(keys)), name) for name, keys in ROUTES]
    best = max(scored)
    return best[1] if best[0] else "all sources"

for q in ["Where is my order?", "Can I return a gift?", "Battery drains fast", "Who founded the company?"]:
    print(f"{q:28} -> {route(q)}")
''')

PROMPT_TS = '''// Prompts for the three most common rewrites. A small, fast model is enough for these.
const condense = (history: string[], q: string): string =>
  `Rewrite the last question so it can be understood without the chat. Keep names and codes exactly.\\n` +
  `Chat:\\n${history.join("\\n")}\\nQuestion: ${q}\\nStandalone question:`;

const multiQuery = (q: string, n = 3): string =>
  `Write ${n} different search queries that would find pages answering this question. One per line.\\nQuestion: ${q}`;

const hyde = (q: string): string =>
  `Write a short passage that could appear in a help page answering this question. It does not need to be true.\\nQuestion: ${q}`;

console.log(condense(["I bought an XJ-4471."], "How long does a refund take?"));
console.log("---");
console.log(multiQuery("How long does a refund take?"));'''

LLM_PY = '''# uv add ollama      ollama pull llama3.2
import json, ollama

def rewrite(history, question):
    prompt = ("Rewrite the last question so it stands alone. Keep names and codes exactly. "
              "Also write 3 search queries and a one sentence hypothetical answer. "
              'Reply as JSON: {"standalone": str, "queries": [str], "hypothetical": str}\\n'
              f"Chat: {history}\\nQuestion: {question}")
    out = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}], format="json")
    return json.loads(out["message"]["content"])

r = rewrite(["I bought an XJ-4471 phone."], "How long does a refund take?")
searches = [r["standalone"], *r["queries"]]        # run each with hybrid search, then fuse with RRF
hyde_vector = embed(r["hypothetical"])             # HyDE: search with the embedding of the made up answer'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'The question is often the problem', f'''
{talk('People ask questions the way they talk. They say it and that, refer back to earlier messages, use their own words instead of the words in your documents, and pack two questions into one. Search sees only the text it is given. So a whole family of tricks fixes the question before searching: rewrite a follow up so it stands alone, try several phrasings, search with a made up answer instead of the question, break a big question into small ones, or send it to the right library first. The animation shows what each one does to the same follow up.')}
{wwh('Query transformation rewrites, expands, decomposes or routes the user’s question before retrieval, usually with a small language model.',
     'Many retrieval failures are question failures: pronouns, vocabulary mismatch and compound questions. Fixing the question is cheap and effective.',
     'Condense follow ups with the chat history, generate several queries and fuse, try HyDE for short or vague questions, decompose multi part questions, and route to the right source.')}
{viz('rgquery')}
''', kw=['query transformation', 'query rewriting', 'follow up questions', 'vocabulary mismatch'])

K.lesson('condense', 'Follow ups: make the question stand alone', f'''
{talk('In a chat, the second question often makes no sense alone. How long does it take means nothing to a search engine unless you know the user bought an XJ-4471 and wants a refund. The fix is to ask a small language model to rewrite the latest question using the chat history, keeping names and codes exactly. Chat frameworks call this condensing the question. It is the single most useful rewrite for chat based RAG.')}
{run('condense')}
{note('Log both the original and the rewritten question. When an answer is wrong, the rewrite is the first thing to check.', 'tip')}
''', kw=['condense question', 'standalone question', 'chat history', 'pronouns', 'coreference'])

K.lesson('expand', 'Several phrasings and hypothetical answers', f'''
{talk('Multi query retrieval asks a model for three to five different phrasings, searches each, and fuses the result lists with reciprocal rank fusion. This idea is sometimes called RAG Fusion. Each phrasing reaches pages the others miss. HyDE, from Gao and others in 2022, takes a different route: ask a model to write a short passage that might answer the question, even if it is not true, then search with the embedding of that passage. A made up answer looks more like a real answer page than a short question does. Step back prompting, from Google DeepMind in 2023, asks a more general question first, such as what is the refund policy, before the specific one.')}
{run('multi')}
{versus('Expansion methods', ['Method', 'How', 'Best for', 'Watch out'], [
    ['Multi query', 'Several phrasings, fused with RRF', 'Vocabulary mismatch', 'More searches per question'],
    ['HyDE', 'Search with an invented answer', 'Short or vague questions', 'Invented details can mislead'],
    ['Step back', 'Ask a broader question too', 'Questions that need background', 'Extra model call'],
    ['Synonyms', 'Add known synonyms to keyword search', 'Domain jargon', 'Needs a maintained list']],
    'Measure each on labelled questions. They add latency and cost.')}
{ts('rewrite_prompts.ts', PROMPT_TS, {2: 'Condense: keep names and codes exactly.', 6: 'Multi query: one query per line is easy to split.', 9: 'HyDE: the passage need not be true, only answer shaped.'})}
''', kw=['multi query', 'RAG Fusion', 'HyDE', 'hypothetical document', 'step back prompting', 'query expansion'])

K.lesson('split', 'Decompose and route', f'''
{talk('Some questions are really two. Compare the XJ-4471 and XJ-5000 battery life needs one search per phone, then the answers combined. Decomposition asks a model to split the question into sub questions, retrieves for each, and lets the final prompt combine them. Routing decides where to search at all: the order database, the policy pages or the product manuals, or perhaps no search because the question is small talk. A router can be keyword rules, a small classifier, or a model asked to choose from a list.')}
{run('route')}
{show('rewrite_with_llm.py', LLM_PY, {6: 'One call returns all three rewrites as JSON.', 8: 'format="json" asks Ollama for valid JSON.', 12: 'Search the standalone question and each variant, then fuse.', 13: 'HyDE uses the embedding of the hypothetical answer.'}, 'python')}
{see('genai', 'ga-advrag', 'Generative AI: advanced RAG', 'How query transforms fit with agents and multi step retrieval.')}
''', kw=['query decomposition', 'sub questions', 'routing', 'router', 'JSON output', 'Ollama format json'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know a vague question gives vague results. Intermediate learners condense follow ups and try multi query. Professionals measure each transform and keep only the ones that pay. Experts combine routing, decomposition and agents that decide when and where to search.')}
{ladder(
    '<p>Clear questions find better pages.</p>',
    '<p>Condensing, multi query with RRF, HyDE.</p>',
    '<p>Decomposition, routing, JSON rewrites, measured on labelled questions.</p>',
    '<p>Adaptive retrieval: deciding per question whether, where and how often to search.</p>')}
{grow('Explain why the question matters.', 'Add condensing and multi query to an app.', 'Design adaptive retrieval for a product.')}
{lab('Rewrite and measure', 'Take 20 follow up questions from a real chat log in your lab. Search each as typed and after condensing with llama3.2. Count how often the right chunk is in the top 5 before and after.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Condense</b> follow ups into standalone questions with the chat history.',
    '<b>Multi query</b>: several phrasings, fused with RRF.',
    '<b>HyDE</b>: search with the embedding of a made up answer.',
    '<b>Decompose</b> compound questions. <b>Route</b> to the right source.',
    '<b>Measure</b> every transform. Each costs a model call and time.'],
    'Hybrid search and ranking 5.5: measuring retrieval.')}
{files('Two tasks: replace a pronoun with the last named product, and fuse several result lists.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why rewrite "How long does it take?" before searching?', ['To shorten it', '"it" refers to something earlier in the chat that search cannot see', 'To translate it', 'For style'], 1, 'Context.', 'Condense with the history.')
K.quiz('e', 'Multi query retrieval', ['Searches one phrasing twice', 'Searches several phrasings and fuses the results', 'Uses many databases', 'Asks the user again'], 1, 'Phrasings.', 'Fuse with RRF.')
K.quiz('e', 'HyDE searches with', ['The question', 'An invented answer passage', 'Keywords only', 'The chat history'], 1, 'Hypothetical document.', 'Gao et al. 2022.')
K.quiz('m', 'When should names and codes change in a rewrite?', ['Always', 'Never, keep them exactly', 'Only codes', 'Only names'], 1, 'Exact.', 'Tell the model so.')
K.quiz('m', 'Step back prompting first asks', ['A narrower question', 'A broader, more general question', 'The user', 'Nothing'], 1, 'Background.', 'DeepMind 2023.')
K.quiz('m', 'Routing decides', ['The answer', 'Which source to search, or whether to search', 'The model size', 'The font'], 1, 'Where.', 'Orders, policies or manuals.')
K.quiz('m', 'Decomposition helps with', ['Typos', 'Questions that contain several questions', 'Speed', 'Short questions'], 1, 'Compound questions.', 'One search per part.')
K.quiz('h', 'A risk of HyDE is', ['Too fast', 'The invented passage can contain wrong details that pull the wrong pages', 'It needs SQL', 'None'], 1, 'Hallucinated details.', 'Measure it on your data.')
K.quiz('h', 'Why log both original and rewritten questions?', ['Storage', 'A bad rewrite is a common cause of wrong answers, and you need both to debug', 'Law', 'Speed'], 1, 'Debugging.', 'Check the rewrite first.')
K.quiz('h', 'Multi query with 4 variants and hybrid search runs how many searches per question?', ['1', '4', '8, one keyword and one vector each', '16'], 2, 'Per variant two.', 'Cost and latency grow.')
K.quiz('x', 'Interview: chat RAG answers the first question well but fails on follow ups. Fix?', ['Bigger index', 'Condense each follow up into a standalone question with the chat history before retrieval, log both, and measure on real follow ups', 'Lower temperature', 'Delete history'], 1, 'Condense.', 'The classic chat RAG fix.')

K.calc('e', '3 variants, each searched with hybrid search (2 searches). Searches?', '6', 'Multiply.', ['3 variants.', '2 each.', eq('6')], check=6)
K.calc('e', 'Rewrite call 300 ms, search 40 ms. Added ms for one condense?', '300', 'Only the rewrite is extra.', ['Search runs anyway.', 'Rewrite is new.', eq('300 ms')], check=300)
K.calc('m', 'Right chunk in top 5 for 11 of 20 before condensing, 17 after. Gain in points?', '30', 'Percent difference.', ['55% before.', '85% after.', eq('30 points')], check=30)
K.calc('m', 'RRF: a page ranked 1, 2 and 1 in three lists, k = 60. 5 decimals.', '0.04892', 'Sum 1/(60+r).', ['1/61 + 1/62 + 1/61.', '0.016393 + 0.016129 + 0.016393.', eq('0.04892')], check=round(2 / 61 + 1 / 62, 5), tol=0.00001)
K.calc('h', '10,000 questions a day, rewrite costs 0.0002 dollars each. Dollars per 30 days?', '60', 'Multiply.', ['10,000 &times; 0.0002 = 2 dollars a day.', '30 days.', eq('60 dollars')], check=60)
K.calc('h', 'Parallel searches 40 ms each, 3 variants in parallel plus 5 ms fusion. ms?', '45', 'Parallel means the slowest.', ['All three take 40 ms at once.', 'Add fusion.', eq('45 ms')], check=45)

K.assign('pron', 'e', 'Make a follow up stand alone',
         '<p>Write <code>standalone(question, product)</code>. If product is None return the question unchanged. Otherwise replace the whole word <code>it</code> (lower case) with <code>the PRODUCT</code>. If the product still does not appear, add <code> for the PRODUCT</code> before the final question mark. Use the re module.</p>',
         '''
import re

def standalone(question, product):
    # your code here
    pass
''', [('standalone("Can I return it?", "XJ-4471")', 'Can I return the XJ-4471?'), ('standalone("How long does a refund take?", "XJ-4471")', 'How long does a refund take for the XJ-4471?'), ('standalone("Hi?", None)', 'Hi?')],
         '''
import re

def standalone(question, product):
    if product is None:
        return question
    q = re.sub(r"\\bit\\b", f"the {product}", question)
    if product not in q:
        q = q.rstrip("?") + f" for the {product}?"
    return q
''', 'Use re.sub with word boundaries, then check whether the product appears.', '<p>Real systems ask a small LLM, but the goal is the same.</p>')
K.assign('fuse', 'm', 'Fuse several result lists',
         '<p>Write <code>fuse(lists, k=60)</code> that returns ids sorted by summed 1 / (k + rank), rank from 1, highest first, ties by id.</p>',
         '''
def fuse(lists, k=60):
    # your code here
    pass
''', [('fuse([["d1", "d2"], ["d2", "d1"], ["d1"]])', ['d1', 'd2']), ('fuse([["x"], ["y"]])', ['x', 'y'])],
         '''
def fuse(lists, k=60):
    s = {}
    for ranked in lists:
        for r, d in enumerate(ranked, start=1):
            s[d] = s.get(d, 0) + 1 / (k + r)
    return sorted(s, key=lambda d: (-s[d], d))
''', 'Same RRF as the hybrid chapter.', '<p>Multi query retrieval is RRF over the lists from each phrasing.</p>')

K.must('Why', 'Pronouns, vocabulary mismatch and compound questions break retrieval. Fix the question first.')
K.must('Condense', 'Rewrite follow ups into standalone questions with the chat history, names and codes kept exactly.')
K.must('Expand', 'Multi query plus RRF (RAG Fusion), HyDE (2022) with an invented answer, step back (2023) for background.')
K.must('Split and route', 'Decompose compound questions. Route to the right source or skip retrieval.')
K.must('Measure', 'Each transform adds a model call and searches. Keep only those that raise hit rate on labelled questions.')

T = K.topic(
    slug='rg-query', topic='rg-query', step=(2, 'Better ranking', 'rg-h2', 'Re-rank results, improve the question and measure retrieval quality.', 'Hybrid search and ranking'),
    title='Improving the question', short='Query rewriting', badge='5.4', minutes=40,
    lead='Why many retrieval failures are really question failures, and how condensing follow ups, multi query fusion, HyDE, step back prompting, decomposition and routing fix them, with prompts and code.',
    desc='query rewriting, query transformation, condense question, standalone question, multi query, RAG Fusion, HyDE, hypothetical document embeddings, step back prompting, query decomposition, query routing',
    summary='Condensing, multi query, HyDE, step back, decomposition and routing, measured.',
    keywords=['query rewriting', 'HyDE', 'multi query', 'routing', 'condense'],
    recap='<p>Fix the question before you search, and keep only the fixes that measurably help.</p>',
    added='2026-12-07')
