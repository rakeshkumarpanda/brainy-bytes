# Building RAG systems 2.1: the full pipeline. Checked against Liu et al. 2023 (Lost in the Middle: How Language Models Use Long
# Contexts, arXiv 2307.03172, TACL 2024: accuracy is highest when the relevant passage is at the start or end of the
# context), the Ollama API docs (chat with stream=True, format with a JSON schema), the PostgreSQL docs for window
# functions (row_number is computed after WHERE), and the earlier chapters of this subject for retrieval and re-ranking.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-pipeline')
K = Kit()

K.code('assemble', r'''
# Context assembly: remove duplicates, keep within a token budget, put the best passages at the edges
hits = [  # (score, source, text) after hybrid search and re-ranking, best first
    (0.92, "refunds.md#2", "Refunds for the XJ-4471 are paid within 7 days of the return."),
    (0.88, "refunds.md#3", "Money goes back to the card you paid with."),
    (0.88, "faq.md#9",     "Money goes back to the card you paid with."),
    (0.61, "returns.md#1", "Returns need the original box and receipt."),
    (0.40, "battery.md#1", "The XJ-4471 battery lasts about two days."),
]
BUDGET = 30          # tokens allowed for sources in this tiny example
MIN_SCORE = 0.5

def tokens(text):
    return len(text.split())                 # a rough count, real code uses the model tokenizer

seen, picked, used = set(), [], 0
for score, src, text in hits:
    if score < MIN_SCORE or text in seen:
        continue
    if used + tokens(text) > BUDGET:
        break
    seen.add(text)
    picked.append((src, text))
    used += tokens(text)

# best first and second best last: models read the start and end of a prompt most reliably
order = picked[0::2] + picked[1::2][::-1]
for n, (src, text) in enumerate(order, start=1):
    print(f"[{n}] ({src}) {text}")
print("tokens used:", used)
''')

K.code('pipeline', r'''
# The whole pipeline as small steps. Each function stands in for a chapter of this course.
DOCS = {
    "refunds.md": "Refunds for the XJ-4471 are paid within 7 days of the return.",
    "card.md": "Money goes back to the card you paid with.",
    "battery.md": "The XJ-4471 battery lasts about two days.",
}
STOP = {"the", "a", "for", "of", "to", "how", "long", "does", "do", "is", "an", "it", "with", "you", "are"}

def words(s):
    return {w.strip(".,?").lower() for w in s.split()} - STOP

def condense(question, history):             # query rewriting chapter
    product = "XJ-4471" if any("XJ-4471" in h for h in history) else None
    return question.rstrip("?") + f" for the {product}?" if product and product not in question else question

def retrieve(q, k=3):                        # hybrid and re-ranking chapters
    scored = [(len(words(q) & words(t)), src) for src, t in DOCS.items()]
    return [src for s, src in sorted(scored, reverse=True) if s > 0][:k]

def build_prompt(q, sources):
    lines = [f"[{n}] {DOCS[s]}" for n, s in enumerate(sources, start=1)]
    return ("Answer only from the sources and cite them like [1]. "
            "If they do not contain the answer, say you do not know.\n" + "\n".join(lines) + f"\nQuestion: {q}")

def generate(prompt, sources):               # a real app calls a language model here
    return "Refunds are paid within 7 days [1]." if sources else "I do not know."

def check(answer, sources):
    cited = {int(c) for c in __import__("re").findall(r"\[(\d+)\]", answer)}
    return all(1 <= c <= len(sources) for c in cited)

history = ["I bought an XJ-4471."]
q = condense("How long does it take to get a refund?", history)
src = retrieve(q)
prompt = build_prompt(q, src)
answer = generate(prompt, src)
print("standalone:", q)
print("sources:   ", src)
print(prompt)
print("answer:    ", answer, "| citations ok:", check(answer, src))
''')

CITE_TS = '''// Turn [n] markers in an answer into links, and flag any number that has no source
type Source = { n: number; title: string; url: string };

function linkCitations(answer: string, sources: Source[]): { html: string; bad: number[] } {
  const byN = new Map(sources.map(s => [s.n, s]));
  const bad: number[] = [];
  const html = answer.replace(/\\[(\\d+)\\]/g, (m, d) => {
    const s = byN.get(Number(d));
    if (!s) { bad.push(Number(d)); return m; }
    return `<a href="${s.url}" title="${s.title}">[${d}]</a>`;
  });
  return { html, bad };
}

const sources = [{ n: 1, title: "Refund policy", url: "/help/refunds#2" }];
console.log(linkCitations("Refunds take 7 days [1].", sources));
console.log(linkCitations("You also get a gift [2].", sources).bad);'''

STREAM_PY = '''# uv add ollama      ollama pull llama3.2
import ollama

def answer(question, sources):
    numbered = "\\n".join(f"[{n}] {s}" for n, s in enumerate(sources, start=1))
    prompt = ("Answer only from the sources and cite them like [1]. "
              "If they do not answer the question, say you do not know.\\n"
              f"{numbered}\\nQuestion: {question}")
    stream = ollama.chat(model="llama3.2", messages=[{"role": "user", "content": prompt}], stream=True)
    for part in stream:                       # words appear as soon as they are generated
        print(part["message"]["content"], end="", flush=True)

answer("How long does a refund take?", ["Refunds for the XJ-4471 are paid within 7 days."])'''

KB = '''
CREATE TABLE kb (id int PRIMARY KEY, source text, body text, embedding vector(3));
INSERT INTO kb VALUES
 (1, 'refunds.md', 'Refunds for the XJ-4471 are paid within 7 days.', '[0.9,0.1,0.0]'),
 (2, 'refunds.md', 'Money goes back to the card you paid with.', '[0.7,0.3,0.1]'),
 (3, 'battery.md', 'The XJ-4471 battery lasts about two days.', '[0.0,0.2,0.9]'),
 (4, 'delivery.md', 'Delivery takes 2 to 5 days.', '[0.3,0.9,0.1]');
'''

NUMBERED = '''SELECT row_number() OVER (ORDER BY dist) AS n, source, body, round(dist::numeric, 3) AS dist
FROM (
  SELECT source, body, embedding <=> '[0.85,0.2,0.05]' AS dist
  FROM kb
  ORDER BY dist
  LIMIT 3
) top
WHERE dist < 0.2
ORDER BY n;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Putting every piece together', f'''
{talk('So far we built the parts one at a time: clean documents, good chunks, vector and keyword search, re-ranking and better questions. A real RAG system chains them for every question. Rewrite the question if it is a follow up. Search two ways and fuse. Re-rank. Choose which passages fit in the prompt and in what order. Ask the model to answer only from them and to cite them. Check the citations. Then show the answer with links, ideally word by word as it is written. The animation walks one question through the main stages.')}
{wwh('The RAG pipeline is the full chain from user question to cited answer: rewrite, retrieve, re-rank, assemble context, generate, verify and display.',
     'Each part works in isolation, but the answer is only as good as the weakest link, and the joins between parts are where many bugs live.',
     'Keep each stage a small function with logged inputs and outputs, set a relevance floor and a token budget, ask for citations, and verify them before display.')}
{viz('rgpipeline')}
{see('rag', 'rg-pgapp', 'pgvector and vector databases 1.3: a RAG app', 'The database side of the same pipeline in Python and TypeScript.')}
''', kw=['RAG pipeline', 'end to end', 'architecture', 'orchestration'])

K.lesson('assemble', 'Choosing what goes into the prompt', f'''
{talk('Retrieval returns candidates. Context assembly decides which of them the model actually sees. Drop passages below a relevance floor, because a weak passage can mislead the model more than no passage. Remove duplicates, which are common when the same text sits in two files. Stop when the token budget is spent, leaving room for the instructions, the chat history and the answer. Order matters too. Liu and others showed in 2023 that models use information at the start and end of a long context better than information in the middle, so put the strongest passages at the edges.')}
{run('assemble')}
{pg('Numbered sources with a relevance floor', NUMBERED, {1: 'row_number gives the [n] each source will have in the prompt.', 3: 'Cosine distance to the question vector.', 6: 'Take the three nearest first.', 8: 'Then drop anything too far away. row_number runs after this filter, so numbering stays 1, 2, 3.'}, setup_sql=KB)}
{pglab('Only close enough passages', 'Return <b>id</b> and <b>source</b> of every row in <code>kb</code> whose cosine distance (<code>&lt;=&gt;</code>) to <code>[0.1,0.2,0.95]</code> is below 0.1, nearest first.',
       "SELECT id, source\nFROM kb\nORDER BY embedding <=> '[0.1,0.2,0.95]'\nLIMIT 3;",
       "SELECT id, source\nFROM kb\nWHERE embedding <=> '[0.1,0.2,0.95]' < 0.1\nORDER BY embedding <=> '[0.1,0.2,0.95]';",
       setup_sql=KB, hint='Put the same distance expression in WHERE with &lt; 0.1 and in ORDER BY.')}
{note('Pick the relevance floor from data. Look at the scores of right and wrong passages on your golden set and choose a value that separates them.', 'tip')}
''', kw=['context assembly', 'token budget', 'deduplication', 'relevance threshold', 'lost in the middle', 'ordering'])

K.lesson('generate', 'Prompting, citations and saying no', f'''
{talk('The prompt gives numbered sources, the question and three rules: answer only from the sources, cite them like [1], and say you do not know when they do not contain the answer. That last rule is what stops a support bot inventing a refund policy. After the model answers, check every citation number against the sources you sent, and turn them into links so the reader can open the page. Streaming the answer word by word makes a two second wait feel much shorter.')}
{run('pipeline')}
{ts('citations.ts', CITE_TS, {7: 'Find every [n] in the answer.', 9: 'A number with no source is recorded as bad.', 10: 'A good citation becomes a link to the source page.'})}
{show('stream_answer.py', STREAM_PY, {6: 'The three rules: only the sources, cite, and admit when you do not know.', 9: 'stream=True returns pieces as they are generated.', 10: 'Print each piece straight away so the user sees progress.'}, 'python')}
{see('genai', 'ga-rag', 'Generative AI: the RAG prompt', 'More on grounding prompts and when to choose RAG over long context or fine tuning.')}
''', kw=['RAG prompt', 'citations', 'grounding', 'refusal', 'I do not know', 'streaming', 'Ollama'])

K.lesson('ops', 'Logging every stage', f'''
{talk('When an answer is wrong you need to know which stage failed. So log, for every question, the original and rewritten question, the ids and scores that came back from each search, what the re-ranker kept, the final prompt, the answer, and the time each step took. With that record you can tell at a glance whether the right page was never found, found but dropped, or used badly by the model. The monitoring chapter turns these logs into dashboards.')}
{table(['Stage', 'Log this', 'A failure looks like'], [
    ['Rewrite', 'Original and standalone question', 'A product code changed or dropped'],
    ['Retrieve', 'Ids and scores from keyword and vector search', 'The right page is not in either list'],
    ['Re-rank', 'Ids and new scores', 'The right page found, then pushed out'],
    ['Assemble', 'Ids that made it into the prompt, tokens used', 'Budget spent on duplicates'],
    ['Generate', 'Prompt, answer, model, time', 'Answer ignores or contradicts the sources'],
    ['Verify', 'Citation check result', 'A citation number with no source']])}
{note('Logs contain user questions and document text. Treat them with the same access rules as the documents themselves.', 'warn')}
''', kw=['logging', 'tracing', 'debugging', 'latency per stage'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners retrieve and paste the top results into a prompt. Intermediate learners add rewrites, hybrid search, re-ranking and citations. Professionals add relevance floors, budgets, ordering, verification, streaming and per stage logs. Experts let the system decide when to search again or ask a clarifying question.')}
{ladder(
    '<p>Search, paste, ask.</p>',
    '<p>Rewrite, hybrid search, re-rank, cite.</p>',
    '<p>Floors, budgets, ordering, verification, streaming and stage logs.</p>',
    '<p>Adaptive pipelines that search again, ask for clarification or hand over to a person.</p>')}
{grow('Explain the stages of a RAG pipeline.', 'Build the full pipeline on your lab data.', 'Design a pipeline with logging and fallbacks for a product.')}
{lab('Wire it all together', 'Combine your code from the pgvector app, hybrid search, re-ranking and query rewriting chapters into one ask() function. Log each stage to a JSON line per question. Ask 10 questions, including 2 the documents cannot answer, and read the logs.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    'The pipeline: <b>rewrite, retrieve, re-rank, assemble, generate, verify, display</b>.',
    'Assembly uses a <b>relevance floor</b>, <b>removes duplicates</b> and keeps a <b>token budget</b>.',
    'Put the strongest passages at the <b>start and end</b> (lost in the middle, 2023).',
    'Prompt rules: only the sources, <b>cite</b>, and <b>say you do not know</b>. Check citations before display.',
    '<b>Log every stage</b> so a wrong answer can be traced to its cause.'],
    'Building RAG systems 2.2: evaluating RAG end to end.')}
{files('Two tasks: assemble context within a budget, and check citation numbers.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Why set a relevance floor?', ['To save disk', 'A weak passage can mislead the model more than no passage', 'It is required by SQL', 'Speed only'], 1, 'Bad context.', 'Drop what is too far.')
K.quiz('e', 'The prompt rule that stops a bot inventing policies is', ['Be brief', 'Say you do not know when the sources do not answer', 'Use bullet points', 'Be polite'], 1, 'Refusal.', 'Grounding.')
K.quiz('e', 'Why stream the answer?', ['Cheaper', 'Users see words straight away, so the wait feels shorter', 'More accurate', 'Required'], 1, 'Perceived speed.', 'stream=True.')
K.quiz('e', 'Duplicate passages in the prompt', ['Help', 'Waste the token budget', 'Are required', 'Improve citations'], 1, 'Budget.', 'Remove them.')
K.quiz('m', 'Lost in the middle means models', ['Forget the question', 'Use information at the start and end of a long context better than in the middle', 'Lose tokens', 'Skip the sources'], 1, 'Position.', 'Liu et al. 2023.')
K.quiz('m', 'An answer cites [4] but only 3 sources were sent. You should', ['Show it', 'Treat it as invalid and warn or retry', 'Add a fourth source', 'Ignore it'], 1, 'Verify.', 'Citations must point somewhere.')
K.quiz('m', 'row_number() OVER (ORDER BY dist) with WHERE dist &lt; 0.2 numbers', ['All rows', 'Only rows that pass the WHERE filter', 'Random rows', 'Nothing'], 1, 'Window after WHERE.', 'Numbers stay 1, 2, 3.')
K.quiz('m', 'The token budget must leave room for', ['Nothing', 'Instructions, chat history and the answer', 'Embeddings', 'Indexes'], 1, 'Whole prompt.', 'Plus the reply.')
K.quiz('h', 'The right page appears in vector results but not in the prompt. Which stage do you inspect?', ['Ingestion', 'Re-ranking and assembly', 'Embedding', 'Display'], 1, 'Found then dropped.', 'Check logs.')
K.quiz('h', 'Why log scores, not only ids?', ['Storage', 'Scores show how close a miss was and help set floors', 'Required by law', 'Speed'], 1, 'Tuning.', 'Pick floors from data.')
K.quiz('x', 'Interview: walk through your RAG pipeline for a support bot.', ['Search and ask', 'Condense follow ups, hybrid search with RRF, cross encoder re-rank, floor, dedupe and budget, grounded prompt with citations, verify, stream, and log every stage', 'Fine tune only', 'Long context only'], 1, 'Every stage.', 'With logs.')

K.calc('e', 'Budget 3,000 tokens, passages of 400 tokens each. Passages that fit?', '7', 'Whole passages.', ['3,000 / 400 = 7.5.', 'Round down.', eq('7')], check=7)
K.calc('e', '5 hits, 2 below the floor, 1 duplicate. Passages left?', '2', 'Subtract.', ['5 - 2 = 3.', '3 - 1 = 2.', eq('2')], check=2)
K.calc('m', 'Context window 8,000 tokens. Instructions 300, history 700, answer reserve 1,000. Tokens for sources?', '6000', 'Subtract the rest.', ['300 + 700 + 1,000 = 2,000.', '8,000 - 2,000.', eq('6,000')], check=6000)
K.calc('m', 'Rewrite 300 ms, search 60 ms, re-rank 150 ms, first token 400 ms. ms until the first word appears?', '910', 'Add the stages before streaming starts.', ['300 + 60 + 150 = 510.', 'Plus 400.', eq('910 ms')], check=910)
K.calc('h', 'Edge ordering of 4 passages ranked 1 to 4 as picked[0::2] + reversed(picked[1::2]). Rank in the last position?', '2', 'Evens reversed at the end.', ['picked[0::2] = ranks 1 and 3.', 'picked[1::2] reversed = ranks 4 and 2.', eq('order 1, 3, 4, 2')], check=2)
K.calc('h', '1 in 50 answers had a bad citation before checks. 20,000 answers a day. Bad citations caught per day?', '400', 'Share times total.', ['20,000 / 50.', 'All caught by the check.', eq('400')], check=400)

K.assign('budget', 'e', 'Assemble context within a budget',
         '<p>Write <code>assemble(hits, budget, floor)</code>. <code>hits</code> is a list of <code>(score, text)</code>, best first. Skip hits with score below <code>floor</code> and texts already taken. Count tokens as words. Stop at the first hit that would go over the budget. Return the list of texts.</p>',
         '''
def assemble(hits, budget, floor):
    # your code here
    pass
''', [('assemble([(0.9, "a b"), (0.8, "a b"), (0.7, "c d e"), (0.6, "f")], 5, 0.5)', ['a b', 'c d e']), ('assemble([(0.9, "x y z"), (0.4, "w")], 10, 0.5)', ['x y z']), ('assemble([(0.9, "a b c")], 2, 0.1)', [])],
         '''
def assemble(hits, budget, floor):
    out, used = [], 0
    for score, text in hits:
        if score < floor or text in out:
            continue
        n = len(text.split())
        if used + n > budget:
            break
        out.append(text)
        used += n
    return out
''', 'Skip, then check the budget, then add.', '<p>This is the assembly step from the lesson.</p>')
K.assign('cites', 'm', 'Check citation numbers',
         '<p>Write <code>bad_citations(answer, n_sources)</code> that returns a sorted list of the distinct numbers in <code>[n]</code> markers that are not between 1 and <code>n_sources</code>. Use the re module.</p>',
         '''
import re

def bad_citations(answer, n_sources):
    # your code here
    pass
''', [('bad_citations("A [1] and B [3].", 2)', [3]), ('bad_citations("Fine [1][2].", 2)', []), ('bad_citations("[0] [5] [5]", 4)', [0, 5])],
         '''
import re

def bad_citations(answer, n_sources):
    nums = {int(d) for d in re.findall(r"\\[(\\d+)\\]", answer)}
    return sorted(n for n in nums if not 1 <= n <= n_sources)
''', 'findall the digits, make a set, keep the ones out of range.', '<p>Run this before showing any answer.</p>')

K.must('Stages', 'Rewrite, retrieve, re-rank, assemble, generate, verify, display.')
K.must('Assembly', 'Relevance floor, no duplicates, a token budget that leaves room for history and the answer.')
K.must('Order', 'Strongest passages at the start and end of the context (Liu et al. 2023).')
K.must('Grounding', 'Only the sources, cite like [1], say you do not know. Verify citations before display.')
K.must('Logs', 'Log every stage with ids, scores and times so failures can be traced.')

T = K.topic(
    slug='rg-pipeline', topic='rg-pipeline', step=(2, 'Answers you can trust', 'rg-b2', 'Wire the full pipeline with citations, evaluate it end to end, and add graph based retrieval.', 'Building RAG systems'),
    title='The full RAG pipeline', short='Full pipeline', badge='2.1', minutes=45,
    lead='How the parts become one system: rewriting, hybrid retrieval and re-ranking feeding a context assembly step with a relevance floor, duplicates removed and a token budget, then a grounded prompt, verified citations, streaming and per stage logs.',
    desc='RAG pipeline, context assembly, token budget, relevance threshold, deduplication, lost in the middle, citations, grounding, refusal, streaming, logging, tracing',
    summary='Rewrite, retrieve, re-rank, assemble, generate, verify, display, with logs.',
    keywords=['RAG pipeline', 'context assembly', 'citations', 'streaming', 'lost in the middle'],
    recap='<p>Chain small, logged stages and verify citations before anything reaches the user.</p>',
    added='2026-12-07')
