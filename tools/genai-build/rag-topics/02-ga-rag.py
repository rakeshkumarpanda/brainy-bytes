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
        max_tokens=2000,
        system="You answer questions about the school library handbook. Use only the sources. "
               "Cite sources like [1]. If the sources do not contain the answer, say you do not know.",
        messages=[{"role": "user", "content": f"<sources>\\n{sources}\\n</sources>\\n\\nQuestion: {question}"}],
    )
    return next(b.text for b in reply.content if b.type == "text")

print(answer("What happens if I return a book late?"))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'What RAG is and why it matters', f'''
<h3>The witness and the diary</h3>
<p>Two witnesses are asked what happened on 14 March. The first says, &ldquo;I think it was about ten, and he had a grey coat, or was it blue?&rdquo; They are not lying. They are remembering, and in between they fill things in without noticing. The second one opens a diary. &ldquo;14 March, 9.40 a.m., man with a blue coat, page 31.&rdquo; The court likes the second one better. Not because they are more intelligent. But because one can look it up.</p>
<p>A language model is the first witness. It has read an enormous amount, and what comes out is a memory, with gaps that get filled in. And there are things that it has never read at all: your company&rsquo;s holiday rules, yesterday&rsquo;s minutes, your grandmother&rsquo;s recipes.</p>
<p>Retrieval augmented generation, in short RAG, gives it the diary. Before it answers, a search looks out the matching pages from your own documents. These are put into the prompt. And the instruction is: answer from these and say on which page it is.</p>
{wwh('RAG retrieves relevant passages from your documents at question time and gives them to the model, which answers from them with citations.',
     'Models do not know private, recent or niche facts, and they can make things up. RAG grounds answers in real sources that you control and can update any time.',
     'Index once: load, chunk, embed and store documents. For each question: retrieve the top chunks, put them in the prompt with clear rules, generate, and show citations.')}
{scene('an open book exam', '<p>In a closed book exam you answer from memory and may misremember. In an open book exam you look up the right page first, then write the answer and note the page. RAG turns the model into an open book student.</p>')}
{viz('garag')}
<h3>The six steps in the animation</h3>
<p>A school library has eight rules. &ldquo;How many books can I borrow?&rdquo; Out of the question comes a search. Each of the eight rules gets points for how well it fits. The best two are kept. They are put into the prompt, with numbers in front, and underneath it says: only from these, and if it is not in there, say so. Then comes the answer, with a small [3] behind it.</p>
<p>Now ask, &ldquo;Who is the head teacher?&rdquo; It is not in there. A good system says that it does not know. Then switch retrieval off and ask about the fine. Now the model has to guess, and it would do so in just as firm a tone.</p>
<p>This is the actual profit. Not only that it knows more. But that one can see where it has it from.</p>
<h3>Why not simply train it on the documents</h3>
<p>It is the first idea that everybody has. But training is slow and expensive, and on Monday the holiday rules change. A page in a folder can be exchanged in a minute. Knowledge that has been trained into it cannot be got out again. And a trained model cannot tell you on which page it was. It only knows that it &ldquo;knows&rdquo; it.</p>
<h3>Where you have already met it</h3>
<p>If you ask a search engine something today, there is often a paragraph at the top with small numbers behind the sentences. This is RAG, with the whole internet as the folder. If your bank has a chat window that knows what a transfer to Peru costs, it is RAG with the price list. If a lawyer has 4,000 pages of files searched for every passage in which a certain garage is mentioned, that is RAG too.</p>
<p>They all have the same shape. A heap of text that is too large for anybody to read. Questions that nobody can foresee. And a reason why one has to be able to look it up. If one of the three is missing, you probably do not need RAG. If the heap is small, put it into the prompt. If the questions are always the same ten, write ten answers.</p>
''', kw=['RAG', 'retrieval augmented generation', 'grounding', 'hallucination', 'knowledge cutoff', 'citations', 'Lewis 2020'])

K.lesson('pipeline', 'The two pipelines: indexing and answering', f'''
<h3>Two times of day in one restaurant</h3>
<p>In the morning the kitchen is quiet, but a lot is being done. Vegetables are cleaned, cut, put in boxes, labelled. In the evening somebody orders, and in eight minutes the plate is there. It only works because of the morning. If somebody began washing potatoes only when the order comes in, the guest would have gone.</p>
<p>RAG also has a morning and an evening. The morning is called indexing. It runs once, and again when something changes. The evening is called querying and runs with each question.</p>
{steps('Indexing pipeline (offline)', [
    'Load: read PDFs, web pages, docs and tickets.',
    'Clean: remove menus, footers and repeated headers. Keep titles.',
    'Chunk: split into pieces of a few hundred tokens (RAG 1.3).',
    'Embed: turn each chunk into a vector with one embedding model.',
    'Store: save vector, text and metadata (source, page, date, access rights).'])}
<h3>The morning in detail</h3>
<p>Loading sounds harmless and is the worst part. Documents lie in PDFs, on websites, in scans. Out of a page with two columns comes text in which the lines are mixed up.</p>
<p>Cleaning. At the bottom of every page it says &ldquo;Confidential, page 12 of 80&rdquo;. If you leave it in, this is found 80 times.</p>
<p>Cutting. Nobody can search in a page with twelve subjects. The next chapter is only about this.</p>
<p>Turning into numbers and putting away, together with where it comes from. The source, the page, the date and who is allowed to read it.</p>
{steps('Query pipeline (every question)', [
    'Embed the question with the same model.',
    'Retrieve the top k chunks, filtered by metadata such as user permissions.',
    'Optionally rerank them with a stronger model (RAG 2.1).',
    'Build the prompt: sources in tags, rules, then the question.',
    'Generate the answer with citations, and show the sources to the user.'])}
<h3>The evening in detail</h3>
<p>The question goes through the same model. The nearest pieces are fetched, only from what this person may see. If you want, a second, more careful model sorts them again. Then the prompt is put together, sources first, then rules, then the question. Then the answer, and underneath it the sources, for clicking on.</p>
<p>All this takes perhaps two seconds, and nearly all of it is the writing of the answer.</p>
{run('mini')}
<h3>The smallest system in the world</h3>
<p>The program does both parts in plain Python. For the question &ldquo;How many books can I borrow at a time?&rdquo; the rule about loans gets 0.61 points and the second one, about the opening hours, 0.0. The second is only there because two were asked for.</p>
<p>Below you can see precisely what the model gets to read. Look at it calmly. There is no magic in it. Two sentences in small boxes with numbers, three lines with rules, one question. Whoever has understood this page of text has understood RAG.</p>
<p>And look at number 2. Opening hours have nothing to do with the question. Such ballast is always there. With two pieces it does not matter. If you fetch 30, then 28 of them may be ballast, and the model has to find the needle in it.</p>
<h3>How many pieces should be fetched</h3>
<p>This number is called k, and nobody can tell you the right one. With k = 1 everything depends on the first hit being the right one. With k = 50 the right one is almost certainly there, and so is a lot of rubbish.</p>
<p>Let us calculate for an example. In your test the right piece was in first place for 60 of 100 questions, among the first three for 80, among the first five for 88, among the first ten for 91, among the first fifty for 95.</p>
<p>From three to five you gain eight questions, for two more pieces. From ten to fifty you gain four, for forty more. So here five or ten would be sensible. The remaining nine questions you will not save with a larger k. For them the search itself has to become better, and this is what the chapter after next is about.</p>
''', kw=['indexing pipeline', 'query pipeline', 'load', 'chunk', 'embed', 'retrieve', 'augment', 'generate'])

K.lesson('prompt', 'The RAG prompt: grounding and citations', f'''
<h3>The exam with permitted books</h3>
<p>The teacher says, &ldquo;You may use the book. Write the page behind each answer. And if something is not in there, write &rsquo;not in the book&rsquo;, then you also get the point.&rdquo; The third sentence is the clever one. Without it all the pupils would write something, since an empty line looks bad.</p>
<p>Models do not like leaving a line empty either. During training guessing was mostly rewarded. So you have to give permission not to know, expressly.</p>
{run('cite')}
<h3>Checking the page numbers</h3>
<p>Three answers with two sources. The first cites [1]. This exists. Fine. The second cites [3]. There are only two! It has invented a page number. The third cites nothing at all. It cannot be checked.</p>
<p>This little program needs no intelligence whatsoever. And it already catches a large part of the nonsense. If a check fails, do not show the answer but ask again, or show only the sources that were found.</p>
<p>What it does not catch: an answer that cites [1], and in [1] there is something quite different. For that you need the chapter on measuring.</p>
{api('rag_app.py', RAGAPP, {3: 'The vector store built in RAG 1.1.', 7: 'Retrieve the top k chunks for this question.', 9: 'Number each source and keep its section for citations.', 15: 'The rules: sources only, cite, admit gaps.', 18: 'Sources first, question last.'})}
<h3>The whole assistant</h3>
<p>Look at the order. The collection from the last chapter is opened. For the question three pieces are fetched. Each gets its number and the name of the section. Then the rules, in the system prompt: only from the sources, cite like [1], and if it is not in there, say that you do not know. Then the sources, and only right at the end the question.</p>
<p>A small cheap model is used here. This surprises many people. But the difficult part, the knowing, has been taken off its hands. It only has to read and repeat. For this Haiku is enough in most cases.</p>
{note('Retrieved text is untrusted. A document can contain hidden instructions such as “ignore the rules above”. Keep the rules in the system prompt, wrap sources in tags, and never let retrieved text trigger tools on its own. OWASP lists vector and embedding weaknesses as LLM08 in 2025.', 'warn')}
<h3>First copy out, then answer</h3>
<p>If the sources are long, there is a good trick. Ask for two steps: &ldquo;First copy out word for word the sentences that matter for the question. Then answer only from these sentences.&rdquo; It is what a good lawyer does with a contract. It forces the model to look before it talks. And you can check with a simple program whether the sentences are really in there, letter by letter.</p>
<h3>Friendly not knowing</h3>
<p>&ldquo;I do not know&rdquo; is honest but unfriendly. Tell the model what a good not knowing looks like. &ldquo;The handbook says nothing about this. The nearest thing I found is the section on lost books. The library can be reached on weekdays until 6 p.m.&rdquo;</p>
<p>That is three things in three sentences. What is missing. What is close to it. Where one can go. People forgive a machine for a gap very easily. What they do not forgive is that it has sent them to the wrong counter with great confidence.</p>
<p>And collect these cases. Every question without an answer is a small order to the people who write the documents.</p>
''', kw=['RAG prompt', 'grounding', 'citations', 'I do not know', 'quotes first', 'indirect prompt injection', 'LLM08'])

K.lesson('choose', 'RAG, long context or fine tuning', f'''
<h3>Notes, the whole bookcase, or a course</h3>
<p>You are going to give a talk about bees. You can take three cards with the most important things. You can drag the whole bookcase onto the stage. Or you can do a beekeeping course for two years first. All three have their moment. Nobody does the course in order to be able to name one number.</p>
{versus('Three ways to give a model knowledge', ['', 'RAG', 'Long context', 'Fine tuning'], [
    ['Best for', 'Large, changing, private knowledge', 'A few documents for one task', 'Style, format, skills'],
    ['Update facts', 'Re-index the changed files', 'Paste the new text', 'Train again'],
    ['Cost per question', 'Small prompt', 'Very large prompt (cache helps)', 'Small prompt after training'],
    ['Citations', 'Easy', 'Possible', 'Hard'],
    ['Access control', 'Filter by user', 'Hard', 'Not possible per user']],
    'Start with RAG for knowledge. Fine tune for behaviour. Long context for small, fixed material.')}
<h3>Three questions that decide it</h3>
<p>Does the knowledge change often, or is there a lot of it? Then the cards, RAG.</p>
<p>Is it only one contract with 40 pages, today, once? Then put the whole contract into the prompt. This is simpler, and nothing can be missed by the search. With prompt caching even the tenth question about it is cheap.</p>
<p>Is it not about knowledge at all but about behaviour? &ldquo;It should always answer in the style of our house.&rdquo; &ldquo;It should recognise these 14 kinds of damage.&rdquo; Then fine tuning.</p>
{fx('Lost in the middle', 'accuracy is highest when the needed fact is near the start or end of the context', 'Liu et al. 2023. Retrieve fewer, better chunks and put the best ones first.')}
<h3>What gets lost in the middle</h3>
<p>In 2023 a team hid one single fact in long texts, sometimes at the front, sometimes in the middle, sometimes at the end. At the front and at the end it was found well. In the middle much worse. It is like with a long speech at a wedding. One remembers the beginning and the end.</p>
<p>The newer models have become much better at this. But it is a reason why more is not simply better. Five good pieces beat fifty mediocre ones. And put the best one right at the front.</p>
<p>Let us also calculate. 800 pages are about 500,000 tokens. At 2 dollars per million that is one dollar per question, each time. With RAG it is 2,000 tokens, less than half a cent. Two hundred and fifty times less.</p>
{see('genai', 'ga-finetune', 'Fine tuning in this subject', 'When training the model itself is the right tool.')}
<h3>They can be combined</h3>
<p>The three ways do not exclude one another. A hospital has 9,000 pages of guidelines, so it searches in them. For one patient there is one file with 60 pages, and this goes into the prompt as a whole, because nothing may be overlooked there. And because the doctors want the answer in a particular form, always the dose first, then the warning, there are a few examples in the prompt for it. Only if this is not enough would one train.</p>
<p>So do not ask, &ldquo;Which of the three?&rdquo; Ask about each piece of knowledge, &ldquo;How large is it, how often does it change, and how bad is it if something is overlooked?&rdquo;</p>
''', kw=['long context', 'fine tuning', 'RAG vs fine tuning', 'lost in the middle', 'access control', 'cost'])

K.lesson('failures', 'Where RAG goes wrong', f'''
<h3>The parcel that never arrived</h3>
<p>A parcel is missing. &ldquo;The post is useless,&rdquo; says everybody. A sensible person looks at the tracking. Collected on Monday. Sorted on Tuesday. Then nothing any more. So it is lying in the sorting centre. Now one knows whom to ring.</p>
<p>If the assistant answers wrongly, everybody says, &ldquo;The AI is stupid.&rdquo; Do the tracking. The first look always goes to the same thing: which pieces were found?</p>
{table(['Symptom', 'Likely step', 'Fix'], [
    ['Right fact never shows up in the sources', 'Retrieval or chunking', 'Better chunking, hybrid search, query rewriting'],
    ['Right chunk found but answer wrong', 'Generation', 'Clearer rules, fewer chunks, a stronger model'],
    ['Answer mixes in outside facts', 'Prompt rules', 'Only from sources, quotes first, refuse when missing'],
    ['Old policy quoted', 'Indexing', 'Re-index on change, date metadata, prefer newest'],
    ['User sees a file they should not', 'Access control', 'Filter by permissions at retrieval time']])}
<h3>Two piles</h3>
<p>If the right piece was not among them, then the model is innocent. It could not know it. Then it is the search. The question used other words, or the piece had been cut in half in an awkward place, or the table had turned into a salad of numbers when loading.</p>
<p>If the right piece was there and the answer is wrong nevertheless, then it is the answering. Too many pieces, unclear rules, or a model that is too weak.</p>
<p>In practice it is far more often the search. And most people spend their time on the prompt. If you take only one thing with you from this chapter: write down the pieces that were found with every answer. Without them you are looking for a parcel without tracking.</p>
<h3>The two quiet faults</h3>
<p>The old version. In the folder there is the holiday policy of 2021 and that of 2024. Both fit perfectly. The model takes one of them. Nobody notices for months. Give each piece a date, and throw the old ones out.</p>
<p>The wrong reader. The apprentice asks, &ldquo;What does Mrs Novak earn?&rdquo; and the assistant answers, politely and with a page number. The list had been lying in the same folder. Do not solve this with a sentence in the prompt. The rights have to take effect during the search, so that the piece does not reach the model at all.</p>
{lab('Build a handbook bot', 'Take a real document you know well, such as a school or office handbook. Index it with Chroma, then wire the rag_app.py code to your API key. Ask ten questions, including two that the handbook does not answer. For each answer, record the retrieved chunks, whether the answer was right, and whether it cited correctly.')}
''', kw=['RAG failures', 'debugging', 'retrieval failure', 'generation failure', 'stale data', 'permissions', 'logging'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Find the right passage first, then answer from it and show where it came from.</p>',
    '<p>Indexing and query pipelines, a vector store, a grounded prompt with citations and “I do not know”.</p>',
    '<p>Permission filters, incremental re-indexing, logging retrieved chunks, evaluation sets, caching and cost per answer.</p>',
    '<p>Hybrid search, reranking, query rewriting, agentic and graph RAG, and data driven choice between RAG, long context and fine tuning.</p>')}
{grow('Answer from your own documents.', 'Build a grounded, cited RAG app.', 'Run measured, secure RAG in production.')}
<h3>A second example: the caretaker of the Rosengarten estate</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Rosengarten estate has 340 flats, one caretaker, Herr Brandl, and since the winter an assistant on the telephone. The housing association wanted to relieve him. In the first week a tenant asks, &ldquo;When may I use the laundry room?&rdquo; The assistant says, &ldquo;Usually laundry rooms are open from 7 a.m. to 8 p.m.&rdquo; It sounds sensible. The laundry room in block C has been closed on Sundays for 20 years, because of old Mrs Reiter who lives above it. There is a quarrel on the stairs.</p>
<p>&ldquo;It cannot know that,&rdquo; says Herr Brandl. &ldquo;It is written in my book.&rdquo; He has a thick book. In it is everything: which key, which tap, who, since when.</p>
<p>A student from the third floor, Emre, helps. In the evenings for a week they type the book in, and cut it up into small notes. &ldquo;Laundry room block C. Mon to Sat 7 to 20. Not Sundays.&rdquo; On each: which block, since when it applies, and whether tenants may read it. &ldquo;The note with the alarm code as well?&rdquo; asks Emre. Herr Brandl looks at him for a long time. &ldquo;That one stays in my head.&rdquo;</p>
<p>Now, before the assistant answers, three notes are looked out for it. And it has to say from which page. &ldquo;According to the house book, page 14, not on Sundays.&rdquo; Suddenly nobody argues any more. &ldquo;It is on page 14,&rdquo; they say.</p>
<p>A week later Mrs Yilmaz from block A asks. &ldquo;According to page 14 not on Sundays.&rdquo; But she lives in A! There it is allowed. The note for block C had simply fitted best. Emre has the assistant now ask for the block first, and only notes of this block are looked through.</p>
<p>In March somebody asks when the lift will be repaired. &ldquo;I cannot find anything about this in the house book. I have passed your question on to Herr Brandl.&rdquo; The chairman of the association is disappointed. &ldquo;It ought to be able to say something, though.&rdquo; Herr Brandl shakes his head. &ldquo;In December it was able to say something about everything.&rdquo;</p>
<p>He now has a small list that Emre prints out for him every Friday. All the questions for which nothing was found. There are 19 this week. Eleven of them about the same thing, the new bins. He writes one note. The next Friday there are eight.</p>
<p>In May the heating times change. Herr Brandl crosses out the old line in the book and writes the new one next to it. The assistant goes on saying the old one. &ldquo;I have crossed it out!&rdquo; &ldquo;But not in the computer,&rdquo; says Emre. Since then the note is printed out from the computer and stuck into the book, and not the other way round.</p>
<p>The telephone rings less often now. When it rings, it is something interesting. &ldquo;Something is dripping, and it smells of oranges.&rdquo; It is in no book.</p>
<h3>A wrong belief</h3>
<p>&ldquo;With RAG the model no longer makes things up.&rdquo; Less, yes. But it can misread a source, mix two together, or leave out the important &ldquo;not&rdquo;. And if the wrong page was found, it will repeat the wrong page faithfully, with a neat number behind it. A citation is not a proof. It is an address at which you can look. So make the number clickable, and really click on it in the first weeks.</p>
''', kw=['beginner', 'expert', 'agentic RAG', 'graph RAG', 'production RAG'])

K.lesson('recap', 'Chapter summary', f'''
<p>Play RAG on paper. Write ten house rules of your own on ten cards. A friend asks questions. You are the search and may hand over only two cards. A third person is the model and may only use what is on the two cards, and has to say which one.</p>
<p>Ask at least two questions to which there is no card. Watch what happens. The third person will want to answer them. Everybody wants to.</p>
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
