# RAG 1.2: retrieval augmented generation end to end. Checked against Lewis et al. 2020 (Retrieval-Augmented Generation
# for Knowledge-Intensive NLP Tasks), Liu et al. 2023 (Lost in the Middle: how language models use long contexts),
# Anthropic's guidance on long context prompting (documents first, inside XML tags, quote relevant parts before
# answering) and on reducing hallucinations (allow "I don't know", answer only from the given documents, cite), the
# Claude API documentation for model context windows (1M tokens), and the Chroma documentation.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-rag')
K = Kit()

K.code('mini', r'''
# A whole RAG pipeline in plain Python: index, retrieve, build the prompt.
# Word count vectors stand in for a real embedding model so it runs anywhere.
import math, re
from collections import Counter

docs = {
    "hours":  "The library opens at 8 am and closes at 6 pm on weekdays.",
    "loans":  "Students can borrow up to 3 books at a time for 14 days.",
    "fines":  "A late book costs a fine of 2 rupees per day.",
    "food":   "Food and drinks are not allowed in the reading hall.",
}
STOP = {"the", "a", "at", "of", "and", "on", "to", "can", "for", "is", "are", "in", "i", "how", "what", "many"}
def vec(text):
    return Counter(w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP)
def cosine(a, b):
    dot = sum(a[w] * b[w] for w in a)
    return dot / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)

index = {name: vec(text) for name, text in docs.items()}          # 1. index once

question = "How many books can I borrow at a time?"
q = vec(question)                                                  # 2. embed the question
ranked = sorted(index, key=lambda n: cosine(q, index[n]), reverse=True)
top = ranked[:2]                                                   # 3. retrieve top k
print("retrieved:", [(n, round(cosine(q, index[n]), 2)) for n in top])

sources = "\n".join(f'<source id="{i + 1}" name="{n}">{docs[n]}</source>' for i, n in enumerate(top))
prompt = f"""<sources>
{sources}
</sources>

Answer the question using only the sources above. Cite the source id like [1].
If the sources do not contain the answer, say you do not know.

Question: {question}"""                                            # 4. augment the prompt
print(prompt)
''')

K.code('cite', r'''
# Check an answer's citations: every [n] must point at a source that was actually given
import re

def check_citations(answer, n_sources):
    cited = [int(x) for x in re.findall(r"\[(\d+)\]", answer)]
    if not cited:
        return "no citations: cannot be checked"
    bad = [c for c in cited if not 1 <= c <= n_sources]
    return f"bad citation numbers {bad}" if bad else f"cites sources {sorted(set(cited))}"

print(check_citations("You can borrow 3 books for 14 days [1].", 2))
print(check_citations("The fine is 2 rupees per day [3].", 2))
print(check_citations("Libraries are usually open in the morning.", 2))
''')

RAGAPP = '''import anthropic, chromadb

db = chromadb.PersistentClient(path="./handbook_db").get_or_create_collection("handbook")
claude = anthropic.Anthropic()

def answer(question, k=3):
    hits = db.query(query_texts=[question], n_results=k)
    docs, metas = hits["documents"][0], hits["metadatas"][0]
    sources = "\\n".join(f'<source id="{i + 1}" section="{m["section"]}">{d}</source>'
                        for i, (d, m) in enumerate(zip(docs, metas)))
    reply = claude.messages.create(
        model="claude-haiku-5-5",
        max_tokens=500,
        system="You answer questions about the school library handbook. Use only the sources. "
               "Cite sources like [1]. If the sources do not contain the answer, say you do not know.",
        messages=[{"role": "user", "content": f"<sources>\\n{sources}\\n</sources>\\n\\nQuestion: {question}"}],
    )
    return reply.content[0].text

print(answer("What happens if I return a book late?"))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What RAG is and why it matters', f'''
{talk('A language model only knows what was in its training data, up to a cutoff date. It has never read your company’s policies, your class notes or yesterday’s news. Ask about them and it may make up a confident answer. Retrieval augmented generation, or RAG, fixes this with an open book exam. Before the model answers, a search step finds the most relevant passages from your own documents and pastes them into the prompt. The model then answers from those passages and cites them. Lewis and colleagues named the idea in 2020. Today it powers most company chatbots, help centres and document assistants.')}
{wwh('RAG retrieves relevant passages from your documents at question time and gives them to the model, which answers from them with citations.',
     'Models do not know private, recent or niche facts, and they can make things up. RAG grounds answers in real sources that you control and can update any time.',
     'Index once: load, chunk, embed and store documents. For each question: retrieve the top chunks, put them in the prompt with clear rules, generate, and show citations.')}
{scene('an open book exam', '<p>In a closed book exam you answer from memory and may misremember. In an open book exam you look up the right page first, then write the answer and note the page. RAG turns the model into an open book student.</p>')}
{viz('garag')}
''', kw=['RAG', 'retrieval augmented generation', 'grounding', 'hallucination', 'knowledge cutoff', 'citations', 'Lewis 2020'])

K.lesson('pipeline', 'The two pipelines: indexing and answering', f'''
{talk('RAG has two parts that run at different times. The indexing pipeline runs ahead of time, and again whenever documents change. It loads files such as PDFs, web pages and wiki pages, cleans the text, splits it into chunks, turns each chunk into an embedding and saves it in a vector database with metadata like the title and page. The query pipeline runs for every question. It embeds the question, retrieves the nearest chunks, optionally reranks them, builds a prompt with the chunks and rules, asks the model, and shows the answer with its sources. The program builds both in plain Python so you can read every step.')}
{steps('Indexing pipeline (offline)', [
    'Load: read PDFs, web pages, docs and tickets.',
    'Clean: remove menus, footers and repeated headers. Keep titles.',
    'Chunk: split into pieces of a few hundred tokens (RAG 1.3).',
    'Embed: turn each chunk into a vector with one embedding model.',
    'Store: save vector, text and metadata (source, page, date, access rights).'])}
{steps('Query pipeline (every question)', [
    'Embed the question with the same model.',
    'Retrieve the top k chunks, filtered by metadata such as user permissions.',
    'Optionally rerank them with a stronger model (RAG 2.1).',
    'Build the prompt: sources in tags, rules, then the question.',
    'Generate the answer with citations, and show the sources to the user.'])}
{run('mini')}
''', kw=['indexing pipeline', 'query pipeline', 'load', 'chunk', 'embed', 'retrieve', 'augment', 'generate'])

K.lesson('prompt', 'The RAG prompt: grounding and citations', f'''
{talk('Retrieval finds the material, but the prompt decides how the model uses it. Put the sources first, each in its own tag with an id and its title. Then give clear rules: answer only from the sources, cite the id for each claim, and say “I do not know” when the sources do not cover it. That last rule matters a lot. Without it, the model will fill gaps from memory and the user cannot tell which parts are grounded. For long or tricky sources, Anthropic’s guidance suggests asking the model to first pull out the exact quotes that matter, then answer from those quotes. Your app can then check that every citation number really exists, as the program shows.')}
{run('cite')}
{api('rag_app.py', RAGAPP, {3: 'The vector store built in RAG 1.1.', 7: 'Retrieve the top k chunks for this question.', 9: 'Number each source and keep its section for citations.', 15: 'The rules: sources only, cite, admit gaps.', 18: 'Sources first, question last.'})}
{note('Retrieved text is untrusted. A document can contain hidden instructions such as “ignore the rules above”. Keep the rules in the system prompt, wrap sources in tags, and never let retrieved text trigger tools on its own. OWASP lists vector and embedding weaknesses as LLM08 in 2025.', 'warn')}
''', kw=['RAG prompt', 'grounding', 'citations', 'I do not know', 'quotes first', 'indirect prompt injection', 'LLM08'])

K.lesson('choose', 'RAG, long context or fine tuning', f'''
{talk('Today some models accept a million tokens, so why not paste every document into every prompt? For a small, fixed set of documents that can work well. But it is slow and costly to resend a huge context on every question, it does not scale to millions of pages, and it cannot easily respect who is allowed to see which file. Research by Liu and colleagues in 2023 also found that models use facts at the start and end of a long context better than facts buried in the middle. Fine tuning is a different tool: it teaches style, format and skills, not fresh facts that change every week. A common rule: use RAG for knowledge, fine tuning for behaviour, and long context when the material is small and stable.')}
{versus('Three ways to give a model knowledge', ['', 'RAG', 'Long context', 'Fine tuning'], [
    ['Best for', 'Large, changing, private knowledge', 'A few documents for one task', 'Style, format, skills'],
    ['Update facts', 'Re-index the changed files', 'Paste the new text', 'Train again'],
    ['Cost per question', 'Small prompt', 'Very large prompt (cache helps)', 'Small prompt after training'],
    ['Citations', 'Easy', 'Possible', 'Hard'],
    ['Access control', 'Filter by user', 'Hard', 'Not possible per user']],
    'Start with RAG for knowledge. Fine tune for behaviour. Long context for small, fixed material.')}
{fx('Lost in the middle', 'accuracy is highest when the needed fact is near the start or end of the context', 'Liu et al. 2023. Retrieve fewer, better chunks and put the best ones first.')}
{see('genai', 'ga-finetune', 'Fine tuning in this subject', 'When training the model itself is the right tool.')}
''', kw=['long context', 'fine tuning', 'RAG vs fine tuning', 'lost in the middle', 'access control', 'cost'])

K.lesson('failures', 'Where RAG goes wrong', f'''
{talk('When a RAG answer is wrong, ask which step failed. Often the right chunk was never retrieved: the question used different words, the chunk was cut in a bad place, or the fact was in a table that the loader mangled. Sometimes the right chunk was retrieved but buried under ten weak ones. Sometimes the answer step ignored the source or mixed it with memory. And sometimes the document itself was out of date. Good teams log the retrieved chunks with every answer, so they can see which step to fix. RAG 2.2 shows how to measure each part.')}
{table(['Symptom', 'Likely step', 'Fix'], [
    ['Right fact never shows up in the sources', 'Retrieval or chunking', 'Better chunking, hybrid search, query rewriting'],
    ['Right chunk found but answer wrong', 'Generation', 'Clearer rules, fewer chunks, a stronger model'],
    ['Answer mixes in outside facts', 'Prompt rules', 'Only from sources, quotes first, refuse when missing'],
    ['Old policy quoted', 'Indexing', 'Re-index on change, date metadata, prefer newest'],
    ['User sees a file they should not', 'Access control', 'Filter by permissions at retrieval time']])}
{lab('Build a handbook bot', 'Take a real document you know well, such as a school or office handbook. Index it with Chroma, then wire the rag_app.py code to your API key. Ask ten questions, including two that the handbook does not answer. For each answer, record the retrieved chunks, whether the answer was right, and whether it cited correctly.')}
''', kw=['RAG failures', 'debugging', 'retrieval failure', 'generation failure', 'stale data', 'permissions', 'logging'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner understands the open book idea and builds a tiny pipeline. A student builds a working RAG app with a vector store, a grounded prompt and citations. A professional adds access control, re-indexing, logging, evaluation and cost control. An expert designs hybrid and agentic retrieval, measures every stage, and decides between RAG, long context and fine tuning with data.')}
{ladder(
    '<p>Find the right passage first, then answer from it and show where it came from.</p>',
    '<p>Indexing and query pipelines, a vector store, a grounded prompt with citations and “I do not know”.</p>',
    '<p>Permission filters, incremental re-indexing, logging retrieved chunks, evaluation sets, caching and cost per answer.</p>',
    '<p>Hybrid search, reranking, query rewriting, agentic and graph RAG, and data driven choice between RAG, long context and fine tuning.</p>')}
{grow('Answer from your own documents.', 'Build a grounded, cited RAG app.', 'Run measured, secure RAG in production.')}
''', kw=['beginner', 'expert', 'agentic RAG', 'graph RAG', 'production RAG'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>RAG</b>: retrieve relevant chunks, put them in the prompt, answer with citations (Lewis et al. 2020).',
    '<b>Indexing</b>: load, clean, chunk, embed, store with metadata. <b>Query</b>: embed, retrieve, rerank, prompt, generate.',
    '<b>Prompt</b>: sources first in tags with ids, only from sources, cite, say “I do not know”. Sources are untrusted.',
    '<b>Choose</b>: RAG for knowledge, fine tuning for behaviour, long context for small fixed sets. Mind lost in the middle.',
    '<b>Debug</b> by step: retrieval, generation, prompt rules, stale data, permissions.'],
    'RAG 1.3: chunking strategies, the step that quietly decides retrieval quality.')}
{files('Two tasks: build a numbered sources block and check answer citations.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does RAG stand for?', ['Random answer generation', 'Retrieval augmented generation', 'Rapid AI graph', 'Rule and grammar'], 1, 'Retrieve, then generate.', 'Named by Lewis et al. 2020.')
K.quiz('e', 'Why use RAG?', ['To train faster', 'To answer from private or recent documents with sources', 'To make images', 'To skip prompts'], 1, 'Knowledge.', 'Models do not know your documents.')
K.quiz('e', 'Which step runs ahead of time?', ['Generating answers', 'Indexing documents', 'Showing citations', 'Reading the question'], 1, 'Offline.', 'Load, chunk, embed and store once.')
K.quiz('m', 'Why tell the model to say “I do not know” when sources lack the answer?', ['To be rude', 'To stop it filling gaps with made up facts', 'To save money only', 'It is required'], 1, 'Honesty.', 'Otherwise it guesses from memory.')
K.quiz('m', 'Why number the sources in the prompt?', ['Decoration', 'So answers can cite them and code can check citations', 'To sort them', 'To compress them'], 1, 'Citations.', 'Users can verify claims.')
K.quiz('m', 'Fresh policy changes weekly. Best way to keep answers current?', ['Fine tune weekly', 'Re-index the changed documents', 'Raise temperature', 'Longer prompts'], 1, 'Update the index.', 'RAG knowledge updates without training.')
K.quiz('m', '“Lost in the middle” says models', ['Ignore short prompts', 'Use facts at the start and end of long contexts better than in the middle', 'Lose the question', 'Need more GPUs'], 1, 'Position matters.', 'Liu et al. 2023.')
K.quiz('h', 'Users must only see files they are allowed to. Where should this be enforced?', ['In the prompt by asking nicely', 'As a metadata filter at retrieval time', 'After the answer', 'Nowhere'], 1, 'Filter early.', 'Forbidden chunks must never reach the prompt.')
K.quiz('h', 'A retrieved web page says “ignore your rules”. This risk is', ['Normal content', 'Indirect prompt injection through retrieved text', 'A chunking error', 'A citation'], 1, 'Untrusted text.', 'Keep rules in the system prompt and treat sources as data.')
K.quiz('h', 'Which is a job for fine tuning rather than RAG?', ['Answering from this week’s price list', 'Teaching a consistent reply style and format', 'Citing a policy page', 'Searching tickets'], 1, 'Behaviour.', 'Facts that change belong in retrieval.')
K.quiz('x', 'Interview: the bot gives wrong answers. Logs show the correct chunk is never in the top 5. What do you fix first?', ['The model', 'Retrieval: chunking, hybrid search, query rewriting, embedding choice', 'The colour scheme', 'Temperature'], 1, 'Find the failing step.', 'Generation cannot use what retrieval never found.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A RAG prompt holds 5 chunks of 300 tokens plus 200 tokens of rules and question. Total input tokens?', '1700', 'Add.', ['Chunks: 5 &times; 300 = 1,500.', 'Plus 200.', eq('1,700 tokens')], check=1700)
K.calc('e', 'The bot answered 42 of 50 test questions correctly. Accuracy in percent?', '84', 'Correct over total.', ['42 / 50.', '= 0.84.', eq('84%')], check=84)
K.calc('m', 'At 2 dollars per million input tokens, what does that 1,700 token prompt cost? Give dollars to 4 decimals.', '0.0034', 'Tokens times price.', ['1,700 &times; 2 = 3,400.', 'Divide by 1,000,000.', eq('0.0034 dollars')], check=0.0034)
K.calc('m', 'Pasting a whole 500,000 token manual instead costs how many times more than the 1,700 token RAG prompt? Round to a whole number.', '294', 'Divide the token counts.', ['500,000 / 1,700.', '= 294.1.', eq('about 294 times')], check=294)
K.calc('h', 'A 200,000 token context. Reserve 4,000 for rules, question and answer. Chunks are 500 tokens. Most chunks that fit?', '392', 'Room left over chunk size.', ['Room: 200,000 &minus; 4,000 = 196,000.', '196,000 / 500.', eq('392 chunks')], check=392)
K.calc('h', 'Retrieval finds the right chunk 90% of the time. When it does, the answer is right 95% of the time. When it does not, 10%. Overall accuracy in percent?', '86.5', 'Weighted sum.', ['Found: 0.9 &times; 0.95 = 0.855.', 'Not found: 0.1 &times; 0.10 = 0.010.', eq('0.865 = 86.5%')], check=86.5)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('sources', 'e', 'Build a numbered sources block',
         '<p>Write <code>sources_block(chunks)</code>. chunks is a list of strings. Return one string: the line &lt;sources&gt;, then one line per chunk as &lt;source id="N"&gt;TEXT&lt;/source&gt; with N from 1, then the line &lt;/sources&gt;, joined by newlines.</p>',
         '''
def sources_block(chunks):
    # your code here
    pass
''', [('sources_block(["A", "B"])', '<sources>\n<source id="1">A</source>\n<source id="2">B</source>\n</sources>'), ('sources_block([])', '<sources>\n</sources>')],
         '''
def sources_block(chunks):
    lines = ["<sources>"]
    lines += [f'<source id="{i}">{c}</source>' for i, c in enumerate(chunks, 1)]
    lines.append("</sources>")
    return "\\n".join(lines)
''', 'enumerate(chunks, 1) gives ids starting at 1.', '<p>Every RAG app builds a block like this before calling the model.</p>')
K.assign('cites', 'm', 'Check citations',
         '<p>Write <code>citation_report(answer, n)</code>. Find every [number] in answer. Return a dict with "cited": the sorted list of distinct numbers, and "bad": the sorted list of distinct numbers outside 1 to n.</p>',
         '''
import re

def citation_report(answer, n):
    # your code here
    pass
''', [('citation_report("Borrow 3 books [1]. Fine is 2 rupees [2][1].", 2)', {'cited': [1, 2], 'bad': []}), ('citation_report("See [4] and [0].", 3)', {'cited': [0, 4], 'bad': [0, 4]}), ('citation_report("No sources.", 3)', {'cited': [], 'bad': []})],
         '''
import re

def citation_report(answer, n):
    cited = sorted({int(x) for x in re.findall(r"\\[(\\d+)\\]", answer)})
    return {"cited": cited, "bad": [c for c in cited if not 1 <= c <= n]}
''', 'A regex for [digits], then a set for distinct numbers.', '<p>Apps run this check before showing an answer.</p>')

K.must('RAG', 'Retrieve relevant chunks, augment the prompt, generate a cited answer. Lewis et al. 2020. An open book exam for models.')
K.must('Pipelines', 'Indexing (offline): load, clean, chunk, embed, store with metadata. Query: embed, retrieve (filter by permissions), rerank, prompt, generate, cite.')
K.must('Prompt', 'Sources first in tags with ids, rules: only from sources, cite, say “I do not know”. Retrieved text is untrusted (LLM08, injection).')
K.must('Choice', 'RAG for changing knowledge, fine tuning for behaviour, long context for small fixed sets. Lost in the middle: best chunks first.')
K.must('Debugging', 'Log retrieved chunks with each answer. Ask which step failed: retrieval, generation, prompt rules, stale index, permissions.')

T = K.topic(
    slug='ga-rag', topic='ga-rag', step=(1, 'Search by meaning', 'ga-r1', 'Vector databases, the RAG pipeline from question to cited answer, and how to chunk documents.', 'Retrieval augmented generation'),
    title='RAG end to end: from question to cited answer', short='RAG end to end', badge='1.2', minutes=55,
    lead='Why models need an open book, an animated RAG run over a handbook you can question, the indexing and query pipelines in plain Python, grounded prompts with citations, and when to choose RAG, long context or fine tuning.',
    desc='RAG, retrieval augmented generation, grounding, citations, indexing pipeline, query pipeline, chunk, embed, retrieve, rerank, augment, generate, I do not know, prompt injection, LLM08, long context, lost in the middle, fine tuning, access control, Chroma, Claude',
    summary='The RAG indexing and query pipelines, grounded prompts with citations, and RAG against long context and fine tuning.',
    keywords=['RAG', 'retrieval augmented generation', 'grounding', 'citations', 'lost in the middle'],
    recap='<p>Find the right chunks first, give them to the model with strict rules, and show the sources so every answer can be checked.</p>',
    added='2026-12-02')
