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
<h3>The exam where books are allowed</h3>
<p>Riya sits in a science exam, and today books are allowed on the desk. The first question asks how plants make their food. Riya has read the book, but she does not remember every line of it. She does not start to read from page one either, because the exam lasts one hour and the book has 300 pages. She opens the index at the back, finds the word photosynthesis, turns to page 42, reads half a page, and writes the answer in her own words. At the end she adds &ldquo;see page 42&rdquo;, so that the teacher can check it.</p>
<p>Four things happened there. She looked for the right page. She read only that page. She wrote an answer from what she had just read. She said where it came from. Retrieval augmented generation, called RAG by everybody who works with it, is exactly this procedure, carried out by a computer.</p>
<h3>What each part of the exam stands for</h3>
<p>Riya is the language model. A language model is a program that has read an enormous amount of text and has learned to continue a text in a sensible way. ChatGPT, Claude and Gemini are built on such models. It writes well, and like Riya it does not remember every line of what it once read.</p>
<p>The book is your own collection of documents: a handbook, a set of contracts, the help pages of a shop. The index at the back is a search system. The half page she reads is called a passage or a chunk, which means a piece of a document that is small enough to read quickly and large enough to make sense. The sheet with the question on it is the prompt, the text that we send to the model. The note &ldquo;see page 42&rdquo; is a citation.</p>
<p>Now the name explains itself. Retrieval means fetching the right passages. Augmented means that we add them to the prompt. Generation means that the model writes the answer. The name comes from a paper that Patrick Lewis and his colleagues at Facebook AI Research published in 2020.</p>
<p>The comparison stops being true in one place, and it is an important one. Riya understands that the book is right and her memory may be wrong. A model has no such feeling. It sees one long text, and the passage is simply a part of it. That is why we must tell it in the prompt to answer only from the passages, and why we later check whether it obeyed.</p>
{scene('an open book exam', '<p>Riya has a science exam where books are allowed. She does not read the whole book during the exam. She looks at the index, opens the two right pages, reads them, and writes her answer with “see page 42”. That is exactly what RAG does: index, retrieve, read, answer, cite.</p>')}
<h3>What the model does without the book</h3>
<p>Let us take the same question with and without a search step. The school library has a small rule: each student can borrow 3 books for 14 days. No newspaper ever wrote about this rule, so no model has read it.</p>
<p>Ask a model directly how many books you can borrow, and it has two choices. It can say that it does not know. Or it can write what most libraries do, perhaps five books for three weeks. The second answer sounds perfectly normal, and it is wrong for this school. The model did not lie. It completed the text in the most likely way, which is the only thing it was built to do.</p>
<p>Now we put one sentence in front of the question: &ldquo;Each student can borrow 3 books for 14 days.&rdquo; The most likely way to continue is suddenly the correct answer. Nothing inside the model was changed. We changed what it could see. This is the whole idea of RAG, and everything else in this subject is about finding the right sentence among millions of others, quickly and reliably.</p>
{wwh('RAG means: retrieve the passages that match a question from your own documents, add them to the prompt, and let the model generate an answer from them, with citations.',
     'A language model only knows what it saw in training. It does not know your private files, today’s news or last week’s price list, and when it does not know, it may confidently make something up.',
     'Prepare once: split documents into chunks, turn each chunk into an embedding and store it. Then for every question: embed the question, find the closest chunks, build a prompt with them, and ask the model to answer only from them.')}
<h3>Watch one question travel through the system</h3>
<p>The animation has five pages of a school handbook. It takes your question, throws away small words such as how, can and I, and counts for every page how many of the remaining words it shares with the question. Before you press Step, read the five pages and decide which one you would open. Then follow the numbers.</p>
{viz('rgloop')}
<p>Three words of the question were important: many, books and borrow. The page about borrowing shares all three, and the other four pages share none. We allowed the system to keep two pages, but it kept only one. That is deliberate. A page with no connection to the question does not help, and it could lead the model to a wrong answer. Then the prompt was put together from three parts, the instruction, the numbered page and the question, and the answer ends with [1]. The number tells the reader which page to open.</p>
<p>Now try the question about the cricket match. No page shares a word, so nothing is retrieved, and the answer is that the handbook does not say. That is not a failure of the system. It is one of its most valuable abilities. A system that answers every question will also answer the ones for which it has no source.</p>
<h3>Why counting words is only the beginning</h3>
<p>Our small search has a weakness that you can find in one try. Ask &ldquo;How long may I keep a novel?&rdquo; The right page is the one about borrowing, but it contains neither the word novel nor the word keep. A person sees at once that a novel is a book. A program that compares words does not.</p>
<p>The answer to this is the embedding, a list of numbers that describes what a text means, so that texts with a similar meaning get similar numbers. You will build this in the third chapter. The steps around it stay the same: find, add to the prompt, answer, cite.</p>
<h3>A belief that causes trouble</h3>
<p>Many people say that RAG teaches the model the documents of the company. It does not. The model learns nothing and remembers nothing. For every single question the passages are fetched again, read again and forgotten again. This has a good side. If you delete a document from the collection, it is gone from the very next answer. It also has a price. If the search step brings the wrong page, the model has no knowledge of its own that could save the answer. The quality of a RAG system is decided mostly by the search, and only then by the model.</p>
''', kw=['RAG', 'retrieval augmented generation', 'open book', 'retrieve', 'generate', 'citations', 'grounding'])

K.lesson('why', 'Why models need retrieval', f'''
<h3>A new employee on the first day</h3>
<p>Imagine a very well read person who starts work in your office on Monday. They have studied for years and can write beautiful letters. On the first morning a customer calls and asks whether the offer from last week is still valid. The new employee has three problems. They do not know what happened last week. They have never seen your price list. And they are eager to help, so they may say something that sounds right instead of saying &ldquo;I do not know, let me look it up&rdquo;.</p>
<p>A language model has the same three problems, and each of them has a name.</p>
<h3>Gap one: the knowledge cutoff</h3>
<p>A model is trained once, on texts collected up to a certain day. That day is called the knowledge cutoff. Training takes weeks and costs a great deal, so nobody repeats it every morning. Everything that happened after the cutoff is missing: the new tax rule, the phone that came out last month, the train timetable that started on Sunday.</p>
<p>The trouble is that the model does not notice the gap. Nothing in it says &ldquo;my information ends here&rdquo;. If you ask who won yesterday, it may name last year&rsquo;s winner in a calm and confident sentence.</p>
<h3>Gap two: private knowledge</h3>
<p>The second gap would stay open even if we trained a new model every night. Your leave policy, the maintenance manual of your machine and the notes from yesterday&rsquo;s meeting were never on the public internet. No public model has read them, and you would not want it to.</p>
<p>You could train your own model on them, but think about what follows. Once a text has gone into a model, you cannot take it out again, you cannot say who may see it, and you cannot tell which sentence of the answer came from it. A model has no drawer that you could lock for the interns.</p>
<h3>Gap three: invented answers</h3>
<p>The third gap is called hallucination. The word means that a model writes something fluent and specific that is not true. It follows directly from how a model works. It chooses likely next words, and a likely sentence is not always a true one.</p>
<p>Two cases became famous because they ended before a judge. In 2023 two lawyers in New York handed in a document with six earlier court decisions that supported their client. The decisions did not exist. A chatbot had made them up, with names, dates and quotations, and in June 2023 the court ordered a fine of 5,000 dollars. The case is called Mata v. Avianca.</p>
<p>In the second case a man had lost his grandmother and asked the chatbot on the website of Air Canada about reduced fares for funerals. The bot told him he could travel first and apply for the reduction within 90 days. The real rule, on another page of the same website, did not allow that. The airline argued that the chatbot was responsible for its own words. In February 2024 a Canadian tribunal did not accept this and ordered the airline to pay him the difference.</p>
<p>Look at what the two stories have in common. In both, the true source existed, or could have been checked in a minute. In both, nobody had given it to the model, and nobody had made the model say where its statement came from.</p>
<h3>How one method helps with all of them</h3>
<p>RAG closes these gaps with a single change. The facts no longer have to be inside the model. They stay in your documents, and at the moment of the question the right piece is placed in front of it.</p>
<p>Freshness follows, because a document that was saved a minute ago can be found a minute later. Private knowledge follows, because the documents never leave your control, and the search can skip every document that this user may not see. Honesty improves, because the instruction can now be strict: answer only from these passages, and if they do not contain the answer, say so. And checking becomes possible, because each statement carries a number that leads to a passage which a person can read.</p>
{table(['Gap', 'Everyday example', 'How RAG helps'], [
    ['Knowledge cutoff', 'Asking about a phone launched last month', 'Retrieve today’s documents at question time'],
    ['Private data', 'Asking about your own leave policy', 'Search your own files, which the model never saw'],
    ['Hallucination', 'A chatbot inventing a refund rule', 'Answer only from retrieved text and show the source'],
    ['Trust and audit', 'A doctor wants to know where advice came from', 'Every claim links to a passage a person can read']])}
<h3>Two questions, two sources</h3>
<p>The next program shows the difference in its smallest form. It has two dictionaries. One stands for what the model learned in training. The other stands for documents that arrived later. Before you look at the output, decide for both questions which of the two can answer.</p>
{run('cutoff')}
<p>The capital of India was answered from training, because this fact is old, public and repeated in thousands of texts. The exam date could not come from there. It was decided after the training, and it is known only to this school. The program found it in the documents that arrived later. If you remove the exam date from the second dictionary and run the program again, it prints &ldquo;not known&rdquo;. A real model without RAG has no such line. It would give you a date.</p>
<p>A real system does not first ask which of the two sources knows the answer, as this small program does. It usually searches the documents every time, since it cannot tell from the question alone what the model really knows.</p>
<h3>What RAG does not repair</h3>
<p>It would be comfortable to believe that a system with sources cannot be wrong. It can, in three ways. The search may bring a page that looks similar and is about something else, for example the rule for teachers instead of the rule for students. The document itself may be out of date, and then the system repeats an old mistake with a neat citation. And the model may read the right passage and still draw the wrong conclusion from it.</p>
<p>So a citation is not a proof. It is an invitation to check, and it is worth much, because checking takes ten seconds instead of an hour. How often an answer really agrees with its passages can be measured. The measure is called faithfulness, and a whole chapter of this subject is about it.</p>
{note('RAG lowers hallucination but does not remove it. A model can still misread a passage. Later chapters measure this with faithfulness scores.', 'warn')}
''', kw=['knowledge cutoff', 'private data', 'hallucination', 'Air Canada chatbot', 'Mata v. Avianca', 'trust', 'audit'])

K.lesson('pipeline', 'The two halves of every RAG system', f'''
<h3>The library before opening time</h3>
<p>Think of a public library early in the morning. The doors are still closed, but there is a lot to do. New books are unpacked, each gets a number, a card is written for the catalogue, and the book is placed on the correct shelf. None of this is done for a particular visitor. At nine the doors open. A visitor asks for something about bees, the librarian looks into the catalogue, walks to one shelf, and comes back with two books after a minute.</p>
<p>The minute is only possible because of the morning. If nobody had sorted the books, the librarian would have to open all of them while the visitor waits.</p>
<p>Every RAG system is divided in the same way. The first half prepares the documents. It is called indexing, and it runs before anybody asks. The second half answers one question. It is called query time, and it must be finished in a second or two, because a person is waiting.</p>
<h3>The first half, step by step</h3>
<p>We start with files as they are: PDFs, web pages, support tickets, rows in a database. The first step is to load them and to pull out the plain text. This sounds easy and often is not, because a PDF knows where each letter stands on the page and nothing about sentences or tables.</p>
<p>The text then contains things that nobody will ever ask about, such as menus, page numbers and the same footer on every page. So we clean it.</p>
<p>Now we have a clean document of perhaps 80 pages, and it is much too long to be handed over as an answer to one small question. So we cut it into chunks of a few hundred words. Where to cut is a real decision. If a chunk is very short, it loses its context, and nobody knows any more what &ldquo;this rule&rdquo; refers to. If it is very long, it covers five subjects at once and fits none of them well.</p>
<p>Next, every chunk has to become searchable by meaning. An embedding model reads the chunk and gives back a list of numbers, for example 768 of them. This list is called a vector. Texts about similar things get vectors that lie close to each other.</p>
<p>Finally we store three things together: the vector, so that we can search, the text, so that we can show it to the model, and the metadata, which means facts about the chunk such as the file name, the page, the date and who may read it. The place where all this is stored is called a vector database.</p>
{steps('Indexing, done ahead of time', [
    '<b>Load</b> documents: PDFs, web pages, tickets, database rows.',
    '<b>Clean and chunk</b>: remove menus and footers, cut into passages of a few hundred words.',
    '<b>Embed</b>: turn every chunk into a vector with one embedding model.',
    '<b>Store</b>: save vector, text and metadata (source, page, date, owner) in a vector database such as pgvector or Pinecone.'])}
<h3>The second half, step by step</h3>
<p>A question arrives. It is a text, and our store is ordered by vectors, so the question goes through the same embedding model and becomes a vector too. It must be the same model. Two models place the same meaning at completely different points, just as two cities can both have a street number 12 that has nothing to do with the other one.</p>
<p>Then the database looks for the chunks whose vectors are nearest to the vector of the question. It returns the best few, often 20 or 50. How many it returns is called k, and the search is called a top k search. Many systems also run an old fashioned word search next to it, because product codes and names are found better by their letters than by their meaning. The combination is called hybrid search.</p>
<p>The first search is fast and a little rough. So a second, slower model may look at each of the 50 candidates together with the question and sort them again. This step is called reranking, and we keep perhaps the best five.</p>
<p>Now the prompt is written: the instruction, the five chunks with numbers in front of them, and the question. The language model reads all of it and writes an answer with citations.</p>
{steps('Querying, done for every question', [
    '<b>Embed the question</b> with the same model.',
    '<b>Retrieve</b> the nearest chunks, often mixed with keyword search (hybrid search).',
    '<b>Rerank</b> the candidates and keep the best few.',
    '<b>Generate</b>: prompt the model with the chunks and ask for an answer with citations.'])}
<h3>The whole thing in twenty lines</h3>
<p>The next program is a complete system, only with a very simple search. It has a handbook of three pages. The function <code>words</code> turns a text into a set of important words, and <code>retrieve</code> returns the page that shares most of them with the question. The program stops before the last step, so you can see exactly what the model would receive.</p>
{run('tiny')}
<p>Follow the question by hand. &ldquo;How many books can I borrow?&rdquo; loses the words how, many, can and I, because they are on the list of words to ignore. Two words remain, books and borrow. The page Borrowing contains both of them. The other two pages contain neither. So the page about borrowing wins with 2 to 0 to 0.</p>
<p>One detail is easy to overlook. The page about late fees contains the word book, and the question contains books. For a person this is the same word. For the program these are different sets of letters, so it gives no point. Here it did no harm. In a larger handbook such small differences decide whether a page is found, and that is one of the reasons for the next two chapters.</p>
<p>The last three lines of the output are the prompt. Read them as if you were the model: an instruction, one numbered source, one question. You have never heard of this school, and you can still answer correctly. That is all the magic there is.</p>
<p>The same retriever in TypeScript looks nearly the same, which shows that nothing here depends on a language.</p>
{ts('tiny_retriever.ts', TINY_TS, {10: 'Lower case, drop punctuation, split into words and remove filler words.', 18: 'Score each page by how many question words it shares.', 24: 'Prints Borrowing.'})}
<h3>Two halves, two kinds of trouble</h3>
<p>It is worth keeping the two halves apart in your head, because they fail in different ways and are repaired by different people.</p>
<p>If a document is missing from the answers, the fault is usually in the first half. The file was never loaded, the text was not pulled out of the PDF, or the nightly job stopped on Tuesday. The question was fine, and you can ask it as often as you like without success.</p>
<p>If the right document is in the store but does not appear for this question, look at the second half. Perhaps k is too small, or a filter removed the document, or the question uses other words.</p>
<p>And if the right passage was in the prompt and the answer is still wrong, then the search did its work, and the last step needs attention. The first thing an experienced person asks about a wrong answer is therefore always the same: was the right passage in the prompt. That one check tells you in which half to look.</p>
<p>The halves also have different prices. Indexing is paid once per document, and again when the document changes. The second half is paid for every question. That is why it is sensible to put a lot of care into the first half, and to do as little as possible while somebody is waiting.</p>
''', kw=['indexing', 'query time', 'chunking', 'embedding', 'vector database', 'retrieve', 'rerank', 'generate'])

K.lesson('versus', 'RAG, fine tuning or a long prompt', f'''
<h3>Three ways to prepare a new colleague</h3>
<p>A colleague is going to answer the phone for you next week, and you want them to do it well. You have three possibilities.</p>
<p>You can send them to a training course for a month. Afterwards they speak in the right tone, fill in the forms correctly and know the usual procedure without thinking. But the course does not help with a price that changes tomorrow.</p>
<p>You can put a good folder with an index on their desk. They look things up while the customer waits for a few seconds, and when a price changes, you replace one sheet.</p>
<p>Or you can print the entire folder and ask them to read all of it before every single call. For a folder of two pages this is a fine idea. For a folder of 2,000 pages it is not.</p>
<p>The course is fine tuning. The folder with the index is RAG. Reading everything before each call is the long prompt.</p>
<h3>What fine tuning changes</h3>
<p>Fine tuning means that you continue the training of a finished model with your own examples, a few hundred or a few thousand pairs of a question and the answer you want. The numbers inside the model change a little, and with them its habits. It learns to answer in your tone, to return a fixed format every time, or to use the terms of your field.</p>
<p>What it does not learn well are single facts. A fact that appears in a few examples becomes a weak tendency and not a reliable entry. You cannot look it up, you cannot correct it alone, and you cannot see whether an answer used it. When the return period changes from 30 to 14 days, you would have to train again and hope that the old number is really gone.</p>
<p>So the simple rule is that fine tuning changes how the model behaves, and RAG changes what it can see.</p>
<h3>What a long prompt can do</h3>
<p>A model can read only a limited amount of text at once. This limit is called the context window, and it is counted in tokens. A token is a piece of a word, and 100 tokens are about 75 English words. Modern models have windows of hundreds of thousands of tokens, some of a million or more, so a whole manual can fit.</p>
<p>For a contract of ten pages this is often the best solution. There is no index to build and no search that could miss something. For large collections three problems appear. You pay for every token of every question. The answer takes longer, since the model has to read everything first. And models do not read all places in a long text equally well. A study from 2023 with the title &ldquo;Lost in the Middle&rdquo; showed that several models used facts at the beginning and the end of a long input better than facts in the middle. Newer models have become better at this, but you should test it with your own documents before you rely on it.</p>
{versus('Three ways to give a model knowledge', ['', 'RAG', 'Fine tuning', 'Whole document in the prompt'], [
    ['Best for', 'Large or changing facts', 'Style, format, special skills', 'Small fixed documents'],
    ['Update a fact', 'Re-index one document', 'Train again', 'Edit the prompt'],
    ['Cost per question', 'Low (a few chunks)', 'Low after training', 'High (every token, every time)'],
    ['Shows sources', 'Yes', 'No', 'Possible but harder'],
    ['Private data access control', 'Filter per user', 'Mixed into weights', 'Per prompt']],
    'Use RAG for knowledge, fine tuning for behaviour, and long prompts only for small documents.')}
<h3>The bill for both ways</h3>
<p>Let us calculate it. A manual has 2,000 pages with 500 tokens each. That is 2,000 × 500 = 1,000,000 tokens. With RAG we send 5 chunks of 400 tokens, which is 2,000, and 200 more for the instruction and the question. That is 2,200 tokens.</p>
<p>The team gets 30,000 questions a month, and we assume a price of 3 dollars for one million input tokens. With the whole manual, one question costs 3 dollars. With RAG it costs 2,200 ÷ 1,000,000 × 3 = 0.0066 dollars, less than one cent. The program does the same calculation for the whole month.</p>
{run('cost')}
<p>The two lines describe the same questions and the same answers, and one bill is about 455 times higher than the other. That factor is simply 1,000,000 divided by 2,200. It does not depend on the price, so it stays the same when prices fall. Change <code>pages</code> to 4 and run it again. Now the manual has 2,000 tokens, and both lines are nearly equal. For four pages it makes no sense to build a search system.</p>
<p>Some providers offer prompt caching. The part of the prompt that stays the same is then stored on their side, and reading it again costs a fraction of the normal price. This makes the long prompt cheaper for a fixed document with many questions. It does not help with a million documents, because they do not fit into any window.</p>
<h3>How to choose</h3>
<p>Ask three questions in this order. The first is whether the problem is about facts or about behaviour. If the answers are true but have the wrong tone or format, first try a better instruction, and then think about fine tuning. The second is how much text there is. If all of it fits into the prompt and you have few questions, put it there and be done. The third is how often the facts change and who may see them. With daily changes or with access rights for different people, RAG is the natural choice.</p>
<p>The three do not exclude each other. A support assistant may be fine tuned to answer in the friendly and short style of the company, get its facts through RAG, and carry a fixed page of house rules in every prompt.</p>
<p>The most common wrong idea in this field is that fine tuning is the serious solution and RAG is the cheap one. Teams spend weeks on training a model with their handbook and then find that it answers in the tone of the handbook and still invents the numbers. They changed the behaviour and needed the facts.</p>
{see('genai', 'ga-rag', 'RAG end to end in Generative AI', 'The short tour of RAG inside the Generative AI subject. This subject goes much deeper.')}
''', kw=['fine tuning', 'long context', 'cost', 'freshness', 'lost in the middle', 'RAG vs fine tuning'])

K.lesson('where', 'Where you meet RAG every day', f'''
<h3>You have used it already</h3>
<p>You type a question into a search engine, and above the usual list of links stands a short written answer with little source numbers. Behind it is the procedure from the first lesson. The engine searched its index of web pages, took passages from a few of them, gave them to a language model and asked for a summary with sources. The index existed for many years before. The new part is the last step, where a model reads the results for you.</p>
<p>This also explains a mistake that you may have seen. If one of the pages found was a joke or an old forum post, the summary can repeat it in a serious tone. The model wrote correctly what the page said. The choice of the page was wrong.</p>
<h3>The same machine in four different jobs</h3>
<p>A support assistant of a phone company retrieves help pages and tariff rules. What counts here is that the rule is the current one, so the date in the metadata matters as much as the text. A customer who gets last year&rsquo;s rule is in the same position as the passenger of Air Canada.</p>
<p>A coding assistant retrieves files from your own project. If you ask for a new function, it first looks for similar functions that already exist, so the suggestion uses your names and your style. Here the documents change every few minutes, while you type. So the first half of the system, the indexing, must run all the time and not once a night.</p>
<p>An assistant inside a company searches in wikis, tickets, presentations and mails. The hard part there is not the search. It is that every employee may see different things. If someone from sales asks about salaries, the salary list must not be found, not even for the internal steps. A passage that reaches the prompt can reach the answer.</p>
<p>Assistants in hospitals and law firms retrieve guidelines, studies and court decisions. A doctor will not act on a sentence without knowing its origin, so the citation is the actual product, and the text around it is a convenience.</p>
{table(['Where', 'What is retrieved', 'Why it matters'], [
    ['AI answers in search engines', 'Web pages', 'Fresh facts with links'],
    ['Customer support chatbots', 'Policy and help pages', 'Correct, checkable answers'],
    ['Coding assistants', 'Your repository files', 'Suggestions that fit your code'],
    ['Company knowledge assistants', 'Wikis, tickets, documents', 'Find answers across many tools'],
    ['Legal and medical research tools', 'Cases, guidelines, papers', 'Every claim needs a source']])}
<p>Compare the four, and you see that the steps are always the same while the difficulty lies in a different place each time: in freshness, in speed of indexing, in access rights, or in proof. When you design your own system, first find out which of these is hard in your case.</p>
<h3>Where it is the wrong tool</h3>
<p>RAG finds passages. Some questions are not answered by any passage. &ldquo;How many orders did we have in March&rdquo; needs a sum over a table, and no document contains that sentence. A database query answers it exactly, and a search over text can only guess. &ldquo;What are the main themes in these 5,000 customer letters&rdquo; needs all the letters and not the five nearest ones. For this there are special methods, and GraphRAG later in this subject is one of them.</p>
<p>It is also the wrong tool when there is nothing to look up. To correct the grammar of a sentence or to translate it, the model has everything it needs.</p>
{deep('Where the idea came from', '<p>Search engines and question answering systems were combined long before chatbots. IBM Watson won the quiz show Jeopardy in 2011 by searching a large text collection and scoring candidate answers. In 2020 two papers joined neural retrieval with neural generation: REALM by Guu and colleagues at Google, and RAG by Lewis and colleagues at Facebook AI Research, which gave the method its name. The RAG paper trained a retriever based on dense passage retrieval together with a BART generator. Modern systems usually keep the retriever and the large language model separate and connect them with a prompt.</p>')}
''', kw=['search engines', 'support chatbots', 'coding assistants', 'enterprise search', 'REALM', 'Lewis 2020', 'IBM Watson'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>An afternoon and a year</h3>
<p>The program in this chapter needs twenty lines, and a first version with real embeddings and a real model can be built in an afternoon. It will answer the first five questions so well that people are impressed. Then someone asks for product X-200 and gets a passage about X-300. Someone uses the word &ldquo;holidays&rdquo; while the handbook says &ldquo;annual leave&rdquo;. Someone receives an answer from a policy that was replaced last spring. The way from the first version to one that you can trust is the real content of this subject.</p>
<p>It is good to know the order of the way. First you learn how text is searched at all, by words and by meaning. Then you open the vector index and see how a computer finds the nearest among ten million vectors without looking at all of them. Then you use it in a real database, PostgreSQL with pgvector, and in a hosted one, Pinecone. After that come the methods that make the results better, then the complete pipeline with measured quality, and at the end everything that is needed to keep it running: updates, cost, safety and monitoring.</p>
{ladder(
    '<p>A question finds the right page, the model reads it and answers with a source.</p>',
    '<p>Chunk documents, embed them, store them in a vector database, retrieve top k and prompt the model to cite.</p>',
    '<p>Hybrid search, reranking, metadata filters, evaluation of retrieval and answers, access control per user.</p>',
    '<p>Index internals and tuning, quantisation at billions of vectors, GraphRAG and agentic retrieval, continuous evaluation in production.</p>')}
<p>Read the four levels as a list of things that you can do, and not as a list of words that you know. You have reached a level when you can explain a mistake that belongs to it. A beginner can explain why a model invents a rule. A professional can explain why the right document was in the database and still not in the answer.</p>
{grow('Explain RAG with the open book exam.', 'Build a working pipeline with pgvector.', 'Design, measure and scale retrieval for a whole company.')}
<h3>Look at a system from outside</h3>
<p>Before you build one, watch one. The next task needs no code and about fifteen minutes. Pay attention to the last question in it, the one the system cannot answer, because it tells you most about the care of its builders.</p>
{lab('Spot RAG in the wild', 'Open any AI search answer or a company help chatbot. Ask a question about a recent event or a specific policy. Write down whether it shows sources, whether the sources really say what the answer claims, and what it does when you ask something it cannot find.')}
''', kw=['beginner', 'expert', 'roadmap', 'learning path'])

K.lesson('recap', 'Chapter summary', f'''
<p>If you remember one sentence, take this one: the model writes, and the search decides what it writes about. A question goes through a store that was prepared earlier, the best passages are placed into the prompt with numbers, and the answer points back to them. The list below repeats the main points in the order of the lessons.</p>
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
