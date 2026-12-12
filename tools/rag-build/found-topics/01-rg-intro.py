# Foundations 1.1: what RAG is and why it exists. Checked against Lewis et al. 2020 (Retrieval-Augmented Generation for
# Knowledge-Intensive NLP Tasks, Facebook AI Research, NeurIPS 2020), Guu et al. 2020 (REALM), the Moffatt v. Air Canada
# decision (BC Civil Resolution Tribunal, February 2024), Mata v. Avianca (US District Court SDNY, June 2023 sanctions),
# Anthropic's contextual retrieval post (September 2024) and the Pinecone and pgvector documentation.
from cvkit import Kit, fx, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from cykit import talk
from rgkit import see, ts, lab

chapter('rg-intro')
K = Kit()

K.code('tiny', r'''
# The smallest RAG system: find the best page, then answer only from it
handbook = {
    "Library hours": "The library opens at 8 am and closes at 5 pm on weekdays.",
    "Borrowing": "Each student can borrow 3 books for 14 days.",
    "Late fees": "A late book costs 2 rupees for every day it is late.",
}
STOP = {"how", "many", "can", "i", "the", "a", "is", "for", "what", "do", "of"}

def words(text):
    return {w.strip(".,?").lower() for w in text.split()} - STOP

def retrieve(question):
    q = words(question)
    best = max(handbook, key=lambda title: len(q & words(title + " " + handbook[title])))
    return best, handbook[best]

question = "How many books can I borrow?"
title, page = retrieve(question)
print("Retrieved page:", title)
prompt = f"Answer only from this page.\nPage [1]: {page}\nQuestion: {question}"
print(prompt)
''')

K.code('cutoff', r'''
# Why a model alone is not enough: it only knows what it saw before its training cutoff
model_memory = {"capital of india": "New Delhi", "speed of light": "about 300,000 km per second"}
fresh_documents = {"today's canteen menu": "Paneer rice and dal", "exam date": "14 March"}

for question in ["capital of india", "exam date"]:
    if question in model_memory:
        print(question, "->", model_memory[question], "(from training)")
    elif question in fresh_documents:
        print(question, "->", fresh_documents[question], "(retrieved from your documents)")
    else:
        print(question, "-> not known")
''')

K.code('cost', r'''
# Rough monthly cost of putting a whole 2,000 page manual in every prompt, against RAG with 5 chunks
pages, tokens_per_page = 2000, 500
questions_per_month = 30_000
price_per_million_input_tokens = 3.00      # an example price in US dollars, check your provider

whole = pages * tokens_per_page
rag = 5 * 400 + 200                          # 5 chunks of about 400 tokens plus the question and instructions
for name, tokens in [("whole manual", whole), ("RAG, 5 chunks", rag)]:
    dollars = tokens * questions_per_month / 1_000_000 * price_per_million_input_tokens
    print(f"{name:14s} {tokens:>9,} tokens per question  about ${dollars:>10,.2f} a month")
''')

TINY_TS = '''// The same tiny retriever in TypeScript: score each page by shared words
const handbook: Record<string, string> = {
  "Library hours": "The library opens at 8 am and closes at 5 pm on weekdays.",
  "Borrowing": "Each student can borrow 3 books for 14 days.",
  "Late fees": "A late book costs 2 rupees for every day it is late.",
};
const STOP = new Set(["how", "many", "can", "i", "the", "a", "is", "for", "what"]);

function words(text: string): Set<string> {
  return new Set(text.toLowerCase().replace(/[.,?]/g, "").split(/\\s+/).filter((w) => !STOP.has(w)));
}

function retrieve(question: string): string {
  const q = words(question);
  let best = "";
  let bestScore = -1;
  for (const [title, page] of Object.entries(handbook)) {
    const score = [...words(title + " " + page)].filter((w) => q.has(w)).length;
    if (score > bestScore) { best = title; bestScore = score; }
  }
  return best;
}

console.log(retrieve("How many books can I borrow?"));
console.log(retrieve("What does a late book cost?"));'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What RAG is', f'''
{talk('Imagine an open book exam. You do not need to remember every page. You need to find the right page quickly and then write the answer in your own words. Retrieval augmented generation, RAG for short, gives a language model the same open book. When a question arrives, a search step finds the few passages that matter, and those passages are pasted into the prompt. The model then writes its answer from them and can point to where each fact came from. The name comes from a 2020 paper by Patrick Lewis and colleagues at Facebook AI Research. Today almost every company chatbot that answers from its own documents uses this idea.')}
{wwh('RAG means: retrieve the passages that match a question from your own documents, add them to the prompt, and let the model generate an answer from them, with citations.',
     'A language model only knows what it saw in training. It does not know your private files, today’s news or last week’s price list, and when it does not know, it may confidently make something up.',
     'Prepare once: split documents into chunks, turn each chunk into an embedding and store it. Then for every question: embed the question, find the closest chunks, build a prompt with them, and ask the model to answer only from them.')}
{scene('an open book exam', '<p>Riya has a science exam where books are allowed. She does not read the whole book during the exam. She looks at the index, opens the two right pages, reads them, and writes her answer with “see page 42”. That is exactly what RAG does: index, retrieve, read, answer, cite.</p>')}
{viz('rgloop')}
''', kw=['RAG', 'retrieval augmented generation', 'open book', 'retrieve', 'generate', 'citations', 'grounding'])

K.lesson('why', 'Why models need retrieval', f'''
{talk('Three gaps push teams towards RAG. The first is the knowledge cutoff. A model is trained up to some date and knows nothing after it. The second is private knowledge. Your company handbook, your hospital’s procedures or your school timetable were never on the public internet. The third is hallucination, which means a fluent answer that is simply not true. In 2023 a New York lawyer was fined after filing a brief with court cases that a chatbot had invented. In February 2024 a Canadian tribunal ordered Air Canada to honour a refund rule that its website chatbot had made up. In both stories the model was not given the real source and was not made to cite it. RAG attacks all three gaps at once.')}
{table(['Gap', 'Everyday example', 'How RAG helps'], [
    ['Knowledge cutoff', 'Asking about a phone launched last month', 'Retrieve today’s documents at question time'],
    ['Private data', 'Asking about your own leave policy', 'Search your own files, which the model never saw'],
    ['Hallucination', 'A chatbot inventing a refund rule', 'Answer only from retrieved text and show the source'],
    ['Trust and audit', 'A doctor wants to know where advice came from', 'Every claim links to a passage a person can read']])}
{run('cutoff')}
{note('RAG lowers hallucination but does not remove it. A model can still misread a passage. Later chapters measure this with faithfulness scores.', 'warn')}
''', kw=['knowledge cutoff', 'private data', 'hallucination', 'Air Canada chatbot', 'Mata v. Avianca', 'trust', 'audit'])

K.lesson('pipeline', 'The two halves of every RAG system', f'''
{talk('Every RAG system has two halves that run at different times. The indexing half runs ahead of time, often every night or whenever a document changes. It loads documents, cleans them, cuts them into chunks, turns each chunk into a vector with an embedding model and stores the vectors in a vector database. The query half runs every time someone asks. It turns the question into a vector, searches for the nearest chunks, often combines that with keyword search and a reranker, and then builds the prompt for the language model. Keeping these halves apart in your head makes every later chapter easier.')}
{steps('Indexing, done ahead of time', [
    '<b>Load</b> documents: PDFs, web pages, tickets, database rows.',
    '<b>Clean and chunk</b>: remove menus and footers, cut into passages of a few hundred words.',
    '<b>Embed</b>: turn every chunk into a vector with one embedding model.',
    '<b>Store</b>: save vector, text and metadata (source, page, date, owner) in a vector database such as pgvector or Pinecone.'])}
{steps('Querying, done for every question', [
    '<b>Embed the question</b> with the same model.',
    '<b>Retrieve</b> the nearest chunks, often mixed with keyword search (hybrid search).',
    '<b>Rerank</b> the candidates and keep the best few.',
    '<b>Generate</b>: prompt the model with the chunks and ask for an answer with citations.'])}
{run('tiny')}
{ts('tiny_retriever.ts', TINY_TS, {10: 'Lower case, drop punctuation, split into words and remove filler words.', 18: 'Score each page by how many question words it shares.', 24: 'Prints Borrowing.'})}
''', kw=['indexing', 'query time', 'chunking', 'embedding', 'vector database', 'retrieve', 'rerank', 'generate'])

K.lesson('versus', 'RAG, fine tuning or a long prompt', f'''
{talk('People often ask whether they should fine tune a model or use RAG. They solve different problems. Fine tuning changes how a model behaves, such as its tone, format or a special skill. RAG changes what facts it can see right now. Long context models can read hundreds of thousands of tokens, so you might paste a whole manual into every prompt. That works for small, fixed documents, but you pay for every token on every question, answers get slower, and models can miss facts buried in the middle of very long inputs. For large or changing knowledge, RAG is cheaper, faster and easier to keep fresh, and teams often combine it with a little fine tuning.')}
{versus('Three ways to give a model knowledge', ['', 'RAG', 'Fine tuning', 'Whole document in the prompt'], [
    ['Best for', 'Large or changing facts', 'Style, format, special skills', 'Small fixed documents'],
    ['Update a fact', 'Re-index one document', 'Train again', 'Edit the prompt'],
    ['Cost per question', 'Low (a few chunks)', 'Low after training', 'High (every token, every time)'],
    ['Shows sources', 'Yes', 'No', 'Possible but harder'],
    ['Private data access control', 'Filter per user', 'Mixed into weights', 'Per prompt']],
    'Use RAG for knowledge, fine tuning for behaviour, and long prompts only for small documents.')}
{run('cost')}
{see('genai', 'ga-rag', 'RAG end to end in Generative AI', 'The short tour of RAG inside the Generative AI subject. This subject goes much deeper.')}
''', kw=['fine tuning', 'long context', 'cost', 'freshness', 'lost in the middle', 'RAG vs fine tuning'])

K.lesson('where', 'Where you meet RAG every day', f'''
{talk('You have probably used RAG without knowing it. Search engines that show an AI answer above the links retrieve pages first and then summarise them with sources. Help desk chatbots on bank, airline and telecom websites look up the right policy page before answering. Coding assistants search your code base before suggesting a change. Hospitals test assistants that answer from approved clinical guidelines, and law firms search case files the same way. Inside companies, employees ask questions about HR policies, sales decks and engineering wikis, and the answer comes with links to the source pages.')}
{table(['Where', 'What is retrieved', 'Why it matters'], [
    ['AI answers in search engines', 'Web pages', 'Fresh facts with links'],
    ['Customer support chatbots', 'Policy and help pages', 'Correct, checkable answers'],
    ['Coding assistants', 'Your repository files', 'Suggestions that fit your code'],
    ['Company knowledge assistants', 'Wikis, tickets, documents', 'Find answers across many tools'],
    ['Legal and medical research tools', 'Cases, guidelines, papers', 'Every claim needs a source']])}
{deep('Where the idea came from', '<p>Search engines and question answering systems were combined long before chatbots. IBM Watson won the quiz show Jeopardy in 2011 by searching a large text collection and scoring candidate answers. In 2020 two papers joined neural retrieval with neural generation: REALM by Guu and colleagues at Google, and RAG by Lewis and colleagues at Facebook AI Research, which gave the method its name. The RAG paper trained a retriever based on dense passage retrieval together with a BART generator. Modern systems usually keep the retriever and the large language model separate and connect them with a prompt.</p>')}
''', kw=['search engines', 'support chatbots', 'coding assistants', 'enterprise search', 'REALM', 'Lewis 2020', 'IBM Watson'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner can build a tiny RAG system in an afternoon. The hard part is making it correct for thousands of users and millions of documents. This subject climbs that ladder step by step. You will first learn keyword search and embeddings, then open up the vector indexes, then use pgvector and Pinecone, then learn hybrid search and reranking, then build and evaluate full pipelines, and finally run them in production.')}
{ladder(
    '<p>A question finds the right page, the model reads it and answers with a source.</p>',
    '<p>Chunk documents, embed them, store them in a vector database, retrieve top k and prompt the model to cite.</p>',
    '<p>Hybrid search, reranking, metadata filters, evaluation of retrieval and answers, access control per user.</p>',
    '<p>Index internals and tuning, quantisation at billions of vectors, GraphRAG and agentic retrieval, continuous evaluation in production.</p>')}
{grow('Explain RAG with the open book exam.', 'Build a working pipeline with pgvector.', 'Design, measure and scale retrieval for a whole company.')}
{lab('Spot RAG in the wild', 'Open any AI search answer or a company help chatbot. Ask a question about a recent event or a specific policy. Write down whether it shows sources, whether the sources really say what the answer claims, and what it does when you ask something it cannot find.')}
''', kw=['beginner', 'expert', 'roadmap', 'learning path'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>RAG</b>: retrieve passages from your own documents, put them in the prompt, generate an answer with citations.',
    '<b>Why</b>: knowledge cutoff, private data, hallucination, trust.',
    '<b>Two halves</b>: indexing (load, chunk, embed, store) and querying (embed, retrieve, rerank, generate).',
    '<b>Versus</b>: RAG for knowledge, fine tuning for behaviour, long prompts for small documents.',
    '<b>Origin</b>: Lewis et al. 2020 named it. Today it powers search answers, support bots and coding assistants.'],
    'Foundations 1.2: classic keyword search and BM25, the first retriever.')}
{files('Two tasks: build a prompt with numbered sources, and check that an answer only cites sources it was given.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does the R in RAG stand for?', ['Random', 'Retrieval', 'Rewrite', 'Recurrent'], 1, 'The search step.', 'Retrieval augmented generation.')
K.quiz('e', 'RAG is most like', ['A closed book exam', 'An open book exam where you find the right page first', 'A typing test', 'A memory game'], 1, 'Books allowed.', 'Find, read, answer, cite.')
K.quiz('e', 'Which problem does RAG NOT solve by itself?', ['Knowledge cutoff', 'Private documents', 'Changing the model’s writing style', 'Showing sources'], 2, 'That is behaviour.', 'Style is a fine tuning or prompting job.')
K.quiz('m', 'Which step runs ahead of time, not for every question?', ['Embedding the question', 'Chunking and embedding the documents', 'Generating the answer', 'Reranking'], 1, 'Indexing.', 'Documents are prepared once and updated when they change.')
K.quiz('m', 'Why must the same embedding model be used for documents and questions?', ['It is cheaper', 'Each model places meanings at different points, so vectors from two models cannot be compared', 'Licences require it', 'It is not needed'], 1, 'Same map.', 'Mixing models makes distances meaningless.')
K.quiz('m', 'In February 2024 a tribunal made Air Canada honour a rule its chatbot invented. Which RAG habit would have helped most?', ['Bigger GPUs', 'Answering only from the real policy page and citing it', 'A longer prompt', 'More emojis'], 1, 'Grounding.', 'Grounded answers with sources can be checked.')
K.quiz('m', 'Who named retrieval augmented generation in a 2020 paper?', ['Lewis and colleagues at Facebook AI Research', 'Turing', 'Malkov and Yashunin', 'Robertson and Zaragoza'], 0, 'NeurIPS 2020.', 'REALM by Guu et al. appeared the same year.')
K.quiz('h', 'A team pastes a 2,000 page manual into every prompt. What is the main problem?', ['It is impossible', 'Every question pays for and waits for every token, and facts in the middle can be missed', 'Models cannot read manuals', 'Nothing'], 1, 'Cost and attention.', 'RAG sends only the relevant chunks.')
K.quiz('h', 'A RAG bot finds no relevant passage. The best behaviour is', ['Guess', 'Say it could not find the answer in the documents', 'Answer from memory without saying so', 'Repeat the question'], 1, 'Honesty.', 'Refusing is better than inventing.')
K.quiz('h', 'Fine tuning is the better choice when you want', ['Fresh daily prices', 'A consistent output format and tone', 'Citations', 'Per user access control'], 1, 'Behaviour.', 'Facts belong in retrieval.')
K.quiz('x', 'Interview: your manager asks for a chatbot over 50,000 internal documents that change daily, with answers employees can verify. Outline your approach.', ['Fine tune weekly', 'RAG: index documents with metadata and access lists, update the index on change, hybrid retrieval with reranking, prompt with numbered chunks, require citations, and evaluate retrieval and answers', 'Paste all documents into the prompt', 'Use keyword search only and no model'], 1, 'Changing knowledge plus verification.', 'This is the standard RAG design.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A model’s training data ends in March 2025. A user asks about a law passed in June 2026. How many months after the cutoff was the law passed?', '15', 'Count the months.', ['March 2025 to March 2026 is 12 months.', 'March 2026 to June 2026 is 3 more.', eq('12 + 3 = 15 months')], check=15)
K.calc('e', 'A handbook has 5 pages and RAG keeps the top 2. What fraction of the handbook goes into the prompt, in percent?', '40', 'Kept over total.', ['2 / 5 = 0.4.', 'Times 100.', eq('40%')], check=40)
K.calc('m', 'A 2,000 page manual has 500 tokens per page. How many tokens is that in total?', '1000000', 'Multiply.', ['2,000 pages.', 'Times 500 tokens.', eq('1,000,000 tokens')], check=1000000)
K.calc('m', 'RAG sends 5 chunks of 400 tokens plus 200 tokens of instructions and question. How many input tokens per question?', '2200', 'Add.', ['5 &times; 400 = 2,000.', 'Plus 200.', eq('2,200 tokens')], check=2200)
K.calc('h', 'Input costs 3 dollars per million tokens. How much do 30,000 questions of 2,200 tokens cost?', '198', 'Tokens times price.', ['30,000 &times; 2,200 = 66,000,000 tokens.', '66 million tokens &times; 3 dollars per million.', eq('198 dollars')], check=198)
K.calc('h', 'Sending the whole 1,000,000 token manual costs 3,000 dollars per 1,000 questions. How many times more is that than RAG at 2,200 tokens per question?', '454.5', 'Ratio of tokens. Give 1 decimal.', ['1,000,000 / 2,200.', '= 454.54...', eq('about 454.5 times')], check=1000000 / 2200, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('prompt', 'e', 'Build a prompt with numbered sources',
         '<p>Write <code>build_prompt(question, chunks)</code>. chunks is a list of strings. Return one string made of the line <code>Answer only from the sources below. Cite them like [1].</code>, then one line per chunk written as <code>[n] text</code> starting at 1, then the line <code>Question: </code> followed by the question. Join lines with a newline.</p>',
         '''
def build_prompt(question, chunks):
    # your code here
    pass
''', [('build_prompt("When?", ["Opens at 8."])', 'Answer only from the sources below. Cite them like [1].\n[1] Opens at 8.\nQuestion: When?'),
      ('build_prompt("Q", ["a", "b"]).splitlines()[2]', '[2] b'),
      ('build_prompt("Q", []).splitlines()', ['Answer only from the sources below. Cite them like [1].', 'Question: Q'])],
         '''
def build_prompt(question, chunks):
    lines = ["Answer only from the sources below. Cite them like [1]."]
    lines += [f"[{i}] {c}" for i, c in enumerate(chunks, 1)]
    lines.append("Question: " + question)
    return "\\n".join(lines)
''', 'enumerate(chunks, 1) gives numbers starting at 1.', '<p>Numbered sources let the model cite and let your code check the citations.</p>')
K.assign('cites', 'm', 'Check the citations in an answer',
         '<p>Write <code>bad_citations(answer, n_sources)</code>. Find every citation written as <code>[number]</code> in answer. Return a sorted list of the distinct numbers that are not between 1 and n_sources. Use the re module.</p>',
         '''
import re

def bad_citations(answer, n_sources):
    # your code here
    pass
''', [('bad_citations("Open at 8 [1]. Closed Sunday [3].", 2)', [3]), ('bad_citations("No cites.", 3)', []), ('bad_citations("[0] [2] [2] [5]", 4)', [0, 5])],
         '''
import re

def bad_citations(answer, n_sources):
    nums = {int(x) for x in re.findall(r"\\[(\\d+)\\]", answer)}
    return sorted(n for n in nums if not 1 <= n <= n_sources)
''', 'Use re.findall with a pattern for a number inside square brackets.', '<p>A citation to a source that was never given is a sure sign of a made up claim.</p>')

K.must('RAG', 'Retrieve passages from your own documents, add them to the prompt, generate an answer that cites them. Named by Lewis et al. 2020.')
K.must('Why', 'Knowledge cutoff, private data, hallucination (Air Canada 2024, Mata v. Avianca 2023), need for sources.')
K.must('Pipeline', 'Indexing: load, clean, chunk, embed, store. Query: embed question, retrieve, rerank, generate with citations.')
K.must('Choosing', 'RAG for knowledge that is large or changes. Fine tuning for behaviour. Whole document prompts only for small fixed text.')
K.must('Honesty', 'If nothing relevant is retrieved, say so. Check that every citation points to a source that was given.')

T = K.topic(
    slug='rg-intro', topic='rg-intro', step=(1, 'Why retrieval', 'rg-f1', 'What RAG is, how classic keyword search ranks pages, and why it still matters.', 'Foundations'),
    title='What RAG is and why language models need it', short='What RAG is', badge='1.1', minutes=45,
    lead='The open book exam idea behind retrieval augmented generation, the gaps it fills, the two halves of every RAG system, how it compares with fine tuning and long prompts, and where you already use it.',
    desc='RAG, retrieval augmented generation, knowledge cutoff, hallucination, grounding, citations, indexing, query pipeline, fine tuning vs RAG, long context, Lewis 2020',
    summary='What retrieval augmented generation is, why models need it, and the indexing and query halves of every system.',
    keywords=['RAG', 'retrieval augmented generation', 'hallucination', 'citations', 'pipeline'],
    recap='<p>Find the right passages first, answer only from them, and show where each fact came from.</p>',
    added='2026-12-07')
