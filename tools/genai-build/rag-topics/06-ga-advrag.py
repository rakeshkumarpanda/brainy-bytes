# RAG 2.3: advanced RAG patterns. Checked against Asai et al. 2023 (Self-RAG: learning to retrieve, generate and
# critique through self reflection), Yan et al. 2024 (Corrective Retrieval Augmented Generation, a retrieval
# evaluator with a web search fallback), Edge et al. 2024 (From Local to Global: a Graph RAG approach to
# query-focused summarization, Microsoft GraphRAG with entity graphs and community summaries), Faysse et al. 2024
# (ColPali: retrieving document page images with vision language models), Trivedi et al. 2023 (IRCoT, interleaving
# retrieval with chain of thought for multi hop questions), and the Claude API tool use documentation for the
# agentic search example.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-advrag')
K = Kit()

K.code('crag', r'''
# Corrective RAG as plain logic: grade, then answer, search again, or admit the gap
def route(scores, threshold=0.6, web_allowed=True):
    kept = [i for i, s in enumerate(scores) if s >= threshold]
    if kept:
        return f"answer from chunks {kept}"
    if web_allowed:
        return "rewrite the query, search the web, answer from the new sources"
    return "say: I could not find this in our documents"

for scores, web in [([0.82, 0.35, 0.20], True), ([0.31, 0.22], True), ([0.31, 0.22], False)]:
    print(scores, "web" if web else "no web", "->", route(scores, web_allowed=web))
''')

K.code('hops', r'''
# Multi hop questions need several searches, each one using what the last one found.
# search() is a stand in for a real retriever over a tiny set of facts.
FACTS = {
    "author of the book Malgudi Days": "Malgudi Days was written by R. K. Narayan.",
    "birthplace of R. K. Narayan": "R. K. Narayan was born in Madras (now Chennai).",
}
def search(query):
    return FACTS.get(query, "no result")

question = "In which city was the author of Malgudi Days born?"
step1 = search("author of the book Malgudi Days")
print("hop 1:", step1)
author = step1.split(" by ")[1].rstrip(".")
step2 = search(f"birthplace of {author}")
print("hop 2:", step2)
print("answer: Madras (now Chennai), found by chaining two searches")
''')

K.code('graph', r'''
# A tiny knowledge graph: facts as (subject, relation, object), searched by following links
from collections import deque
edges = [("Asha", "works_at", "Acme"), ("Acme", "based_in", "Pune"), ("Ravi", "manages", "Asha"),
         ("Acme", "makes", "solar panels"), ("Pune", "in_state", "Maharashtra")]
graph = {}
for s, r, o in edges:
    graph.setdefault(s, []).append((r, o))

def path(start, goal):
    q, seen = deque([(start, [])]), {start}
    while q:
        node, trail = q.popleft()
        if node == goal:
            return trail
        for r, o in graph.get(node, []):
            if o not in seen:
                seen.add(o)
                q.append((o, trail + [f"{node} {r} {o}"]))
    return None

print("How is Asha linked to Maharashtra?")
for fact in path("Asha", "Maharashtra"):
    print("  ", fact)
''')

AGENTIC = '''import anthropic

client = anthropic.Anthropic()
tools = [{
    "name": "search_docs",
    "description": "Search the company knowledge base. Returns the 5 most relevant passages with ids. "
                   "Call it several times with different queries when one search is not enough.",
    "input_schema": {"type": "object",
                     "properties": {"query": {"type": "string", "description": "A focused search query"}},
                     "required": ["query"]},
}]
messages = [{"role": "user", "content": "Which of our offices opened most recently, and who leads it?"}]
while True:
    reply = client.messages.create(model="claude-sonnet-5-6", max_tokens=8000, tools=tools,
                                   system="Answer from search results only and cite passage ids.",
                                   messages=messages)
    messages.append({"role": "assistant", "content": reply.content})
    if reply.stop_reason != "tool_use":
        break
    results = [{"type": "tool_result", "tool_use_id": b.id, "content": search_docs(b.input["query"])}
               for b in reply.content if b.type == "tool_use"]      # your own retriever
    messages.append({"role": "user", "content": results})
print(next(b.text for b in reply.content if b.type == "text"))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('beyond', 'Beyond retrieve once, answer once', f'''
<h3>The first telephone call is not always enough</h3>
<p>You want to find out who repaired the roof of your parents&rsquo; house in 1998. You ring your aunt. &ldquo;I do not know, but Karl was often there at that time.&rdquo; You ring Karl. &ldquo;It was somebody from the next village, his brother had the pub.&rdquo; You ring the pub. Three calls, and you could not have known before the first one whom you would ring third.</p>
<p>The search so far makes one single call. For &ldquo;What are the opening hours?&rdquo; this is enough. For the roof it is not.</p>
<p>There are five situations in which one search does not suffice. Nothing good was found at the first attempt. It was not necessary to search at all. One needs several things one after the other. The question is about the whole heap and not about one page. Or the answer is in a picture.</p>
{wwh('Advanced RAG adds steps around retrieval: grading results, searching again, letting an agent plan searches, using knowledge graphs and indexing images of pages.',
     'Simple RAG fails on weak first results, multi step questions, whole collection questions and visual documents.',
     'Grade chunks and correct course (corrective RAG), let the model decide when and what to search (agentic RAG), build entity graphs and summaries (GraphRAG), and retrieve page images (multimodal RAG).')}
{table(['Problem', 'Pattern', 'Idea'], [
    ['Weak or off topic first results', 'Corrective RAG', 'Grade chunks, then rewrite and search again or refuse'],
    ['Model retrieves when it does not need to', 'Self-RAG', 'The model decides when to retrieve and critiques its own output'],
    ['Multi step questions', 'Agentic or iterative RAG', 'Search, read, search again with what was learned'],
    ['Questions about the whole collection', 'GraphRAG', 'Entity graph and community summaries'],
    ['Answers in charts, scans, slides', 'Multimodal RAG', 'Embed page images, answer with a vision model']])}
<h3>First the warning, then the rest</h3>
<p>For each of these five there is something, and all of it costs. More calls, more seconds, more places at which something can break. So please do not begin with it. Begin with the simple thing from the last chapters, measure, and look at the worst answers. If 14 of 20 mistakes are questions with two steps, then build something for two steps. If they are pieces that were cut badly, then no clever method will help you.</p>
<p>It is like with a cough. First tea, and only then the hospital.</p>
<h3>How often it is needed</h3>
<p>In most company assistants four out of five questions are simple. &ldquo;How do I apply for leave?&rdquo; For these one search is right, and everything else would only be slower. So the sensible way is a fork right at the front: a small, cheap model looks at the question and says &ldquo;simple&rdquo; or &ldquo;several steps&rdquo;. The simple ones take the short road. Only the others go the long way.</p>
<h3>An order in which to build it</h3>
<p>If you have measured and the simple way is not enough, then go in this order. First the search by words in addition. Then a reranker. Then the tasting, with an honest &ldquo;not found&rdquo;. Then several searches, for the questions that need it. Pictures only if your answers really are in pictures. The graph last, and only if somebody asks about connections every week.</p>
<p>After each step measure again, with the same questions. If a step brings less than two out of a hundred, then take it out again. It would only be one more thing that can break at three in the morning.</p>
''', kw=['advanced RAG', 'corrective RAG', 'Self-RAG', 'agentic RAG', 'GraphRAG', 'multimodal RAG', 'multi hop'])

K.lesson('corrective', 'Corrective and self reflective RAG', f'''
<h3>The cook who tastes</h3>
<p>An ordinary kitchen helper brings the tomatoes, and the cook cuts them up. A good cook takes one, smells it, tastes it. &ldquo;No. These are from yesterday. Go to the other stall.&rdquo; If there is no other stall, then there is no tomato salad today, and that is what it says on the blackboard. The worst thing would be to make it all the same and hope that nobody notices.</p>
<p>In ordinary RAG nobody tastes. What was found is used, whether it is any good or not. In corrective RAG, from 2024, there is somebody in between who looks at each piece: does it have anything to do with the question?</p>
{viz('gacrag')}
<h3>The animation</h3>
<p>Three pieces came back, with the marks 0.82, 0.35 and 0.20. The limit is 0.6. One passes, two go into the bin. Then it is answered from this single one, and at the end there is another look at whether every sentence is covered.</p>
<p>Look at the bin too. Throwing away is half of the benefit. A weak piece is not harmless ballast. It may contain a number that looks right.</p>
<p>Now take the second suggestion, all of them weak. The question is written anew, and a different place is searched, here the internet. And with the third suggestion there is no internet. Then it says, &ldquo;I could not find this in our documents.&rdquo;</p>
{run('crag')}
<h3>Three cases, three ways</h3>
<p>0.82, 0.35, 0.20: answer from piece 0. 0.31 and 0.22 with the internet: write the question anew, search again, answer from the new sources. The same without: say it honestly.</p>
<p>You can build this yourself with what you already have. The marks come from the reranker from the last chapter but one, or from a small model that is asked, &ldquo;Does this text help with this question? Yes or no.&rdquo; The three ways are an ordinary &ldquo;if, otherwise&rdquo;.</p>
<h3>Where to put the limit</h3>
<p>Too high, and it constantly says, &ldquo;I could not find anything&rdquo;, although it was there. Too low, and rubbish slips through. Nobody can tell you the number. Take your set of questions, and look at which marks the right pieces have and which the wrong ones. Mostly there is a gap somewhere. That is where it belongs.</p>
<p>And be careful with the internet as a way out. As soon as strangers&rsquo; websites come in, there may be instructions in them which are meant for your model. And the user should be able to see whether an answer comes from your handbook or from some forum.</p>
<h3>An honest calculation</h3>
<p>What does the tasting cost? Suppose you have a small model judge ten pieces per question. Ten little calls with 400 tokens each are 4,000 tokens, with a cheap model less than a twentieth of a cent. They can run at the same time, so half a second.</p>
<p>And what does it bring? In your test there were 100 questions. Before, 14 answers were wrong with confidence. Afterwards 5 are wrong with confidence and 9 say, &ldquo;I could not find anything.&rdquo; The number of right answers has hardly changed! Some people then say that it has brought nothing.</p>
<p>But for the person asking, there is a great difference between the two. After a &ldquo;not found&rdquo; they pick up the telephone. After a wrong answer they drive to the wrong place.</p>
''', kw=['corrective RAG', 'CRAG', 'retrieval grader', 'relevance threshold', 'web search fallback', 'Self-RAG', 'self reflection'])

K.lesson('agentic', 'Agentic RAG: let the model plan its searches', f'''
<h3>The treasure hunt at the children&rsquo;s birthday party</h3>
<p>&ldquo;Look under the bench.&rdquo; Under the bench there is a note: &ldquo;Go to where the bread is cut.&rdquo; In the kitchen there is another: &ldquo;Count the steps to the cellar.&rdquo; If you give a child all the notes at once, it is no longer a treasure hunt. And no child can plan the third step at the beginning.</p>
<p>&ldquo;In which city was the author of Malgudi Days born?&rdquo; Nobody can look for that directly unless it happens to be in one sentence. First: who wrote it? Then: where was this person born? The second question can only be put once one knows the first answer. This is called multi hop.</p>
{run('hops')}
<h3>Two jumps</h3>
<p>First jump: &ldquo;Malgudi Days was written by R. K. Narayan.&rdquo; With this name the second question is formed. Second jump: &ldquo;R. K. Narayan was born in Madras (now Chennai).&rdquo; The answer has been put together out of two notes, and in neither of them was it complete.</p>
<p>In the program the order is fixed. In reality the model decides it. The search becomes a tool, just like the weather in the chapter on tools. The model asks for something, reads, thinks, asks for the next thing, and stops when it has enough.</p>
{api('agentic_rag.py', AGENTIC, {4: 'The retriever, described as a tool.', 6: 'The description invites several focused searches.', 14: 'The usual tool loop.', 20: 'Run each requested search with your own retriever.'})}
<h3>The search as a tool</h3>
<p>The description of the tool is what matters: &ldquo;Search the handbook. Use short, focused queries. You may call it several times.&rdquo; The last sentence is important. Without it most would put everything into one search.</p>
<p>The loop below is the one that you know. As long as it asks for tools, you search and give the pieces back.</p>
<p>With a question such as &ldquo;What is the difference between the warranty for the K200 and the K300?&rdquo; you can watch it searching twice, once for each. Nobody has programmed this. It has read the question.</p>
{note('Set a limit on search calls per question, such as 5, and return the best answer found so far when it is reached. Unbounded loops waste money and time.', 'warn')}
<h3>The price of freedom</h3>
<p>A fixed search costs one call and takes two seconds. This one here takes five calls and perhaps fifteen seconds, and sometimes it gets lost. It searches for the same thing three times with slightly different words. It follows an interesting side path.</p>
<p>So: a limit of five or six searches. After that it has to answer with what it has, or say that it is not enough. Write down each search. If you see that for certain questions it always does the same three, then you can build these three in as a fixed order. Then it is cheap again.</p>
{see('genai', 'ga-agent', 'Agents in this subject', 'The agent loop, planning, memory and tools in depth.')}
<h3>Watching one run</h3>
<p>&ldquo;Who is my contact person if my laptop breaks down in the Pune office on a Saturday?&rdquo; A fixed search finds something about laptops.</p>
<p>The agent searches for &ldquo;laptop defect&rdquo;. It reads: &ldquo;Contact the IT desk of your office.&rdquo; It searches for &ldquo;IT desk Pune&rdquo;. It reads: &ldquo;Monday to Friday, 9 to 6. At weekends the central emergency service.&rdquo; It searches for &ldquo;central emergency service IT&rdquo;. It reads a telephone number. Now it answers, with three sources.</p>
<p>Look at the second result. &ldquo;Monday to Friday&rdquo; was not what was wanted, but there was a pointer to the next step in it. A fixed search would have given out precisely this page and would have been satisfied. The ability to read &ldquo;this does not answer it yet, but it says where to look&rdquo; is the whole difference.</p>
''', kw=['agentic RAG', 'multi hop questions', 'iterative retrieval', 'search tool', 'IRCoT', 'search limit'])

K.lesson('graph', 'GraphRAG and knowledge graphs', f'''
<h3>The wall in the detective film</h3>
<p>In every detective film there is this wall. Photographs, and between them red threads. &ldquo;He knows her. She worked there. This company belongs to his cousin.&rdquo; Every single piece of information was in some file or other. But only on the wall does one see that all the threads lead to the same garage.</p>
<p>Files are what we have had so far. One finds the page that fits the question. The threads are a knowledge graph. In it there are not texts but things, and connections between them. Asha works at Acme. Acme is based in Pune. Pune is in Maharashtra.</p>
{run('graph')}
<h3>Following the thread</h3>
<p>&ldquo;How is Asha linked to Maharashtra?&rdquo; In no text do both words appear together. A search by meaning finds perhaps something about Asha and something about Maharashtra, and nothing in between. The program begins with Asha and walks along the threads: Acme, Pune, Maharashtra. Three steps, and the way is the answer at the same time.</p>
<h3>Questions about the whole heap</h3>
<p>There is a second kind of question at which every ordinary search fails. &ldquo;What are people mostly complaining about in these 5,000 reports?&rdquo; There is no page on which this is written. It is in all of them.</p>
<p>In 2024 Microsoft described a way of doing this, called GraphRAG. A model reads all the documents once and notes down people, places, things and their connections. Then groups are formed from what is closely connected. And for each group it writes a summary, half a page. If somebody asks about the whole, it is not 5,000 reports that are read but 80 summaries.</p>
<p>It is like in a large company. The boss does not read every slip of paper. She reads what the heads of department have written.</p>
{versus('Vector RAG and GraphRAG', ['', 'Vector RAG', 'GraphRAG'], [
    ['Good at', 'Finding a passage like the question', 'Connections and whole collection themes'],
    ['Index cost', 'Embed each chunk once', 'Many model calls to extract entities and summaries'],
    ['Updates', 'Easy, re-embed changed chunks', 'Harder, the graph and summaries change'],
    ['Best for', 'Most question answering', 'Investigations, research, global summaries']],
    'Start with vector or hybrid RAG. Add a graph for connection and global questions.')}
<h3>What it costs</h3>
<p>A model has to read every document in full, and write something to it. For 5,000 reports of ten pages that is around 35 million tokens, just for reading. And if 200 change on Monday, then groups and summaries no longer fit.</p>
<p>And the model makes mistakes when writing it down. &ldquo;Dr Meier&rdquo;, &ldquo;H. Meier&rdquo; and &ldquo;Meier, Hans&rdquo; turn into three people, and the thread is broken at precisely this place. Somebody has to tidy up.</p>
<p>So it is worth it for things that are looked at for years: files of a large trial, research, a network of suppliers. For the holiday rules it would be far too much effort. In most cases a small table with &ldquo;belongs to&rdquo; would do the job as well.</p>
<h3>Building a small one yourself</h3>
<p>You do not need any special database for trying it out. A table with three columns is enough: from, connection, to. &ldquo;Asha, works at, Acme.&rdquo; Each row is a thread.</p>
<p>Take 30 short texts, for example the pages of your favourite series on the internet, and let a model write such rows. Then look at them. You will find the same person under three names. You will find &ldquo;is related to&rdquo;, &ldquo;is brother of&rdquo; and &ldquo;family&rdquo; for the same thing. Give it a fixed list of ten connections that are allowed, and a list of the people with their other names. Then once more.</p>
<p>After an evening you will know two things. How good such a wall is. And why companies have two people who do nothing but tidy it up.</p>
''', kw=['GraphRAG', 'knowledge graph', 'entities', 'relations', 'community summaries', 'global questions', 'Edge 2024'])

K.lesson('more', 'Multimodal, structured and cached RAG', f'''
<h3>Three doors in one house</h3>
<p>In a town hall you do not ask the archive how many dogs are registered. For that there is a counter with a list. You do not ask at the counter what the old town looked like. For that there are pictures on the first floor. And if the porter has already answered the same question 30 times today, then he does not go to look any more.</p>
{table(['Pattern', 'What is retrieved', 'Watch out for'], [
    ['Multimodal RAG', 'Page images, figures, slides', 'Image tokens cost more, check readability'],
    ['Text to SQL', 'Rows from a database via a generated query', 'Read only access, validate the SQL, limit rows'],
    ['Semantic cache', 'An earlier answer to a similar question', 'Staleness, per user permissions, threshold choice'],
    ['Long context plus RAG', 'A few whole documents chosen by search', 'Cost per call, lost in the middle']])}
<h3>Pictures</h3>
<p>In many documents the important thing is in a diagram. &ldquo;See figure 4.&rdquo; When loading, figure 4 falls under the table. With multimodal RAG one takes a photograph of each page and stores this. The search finds the page by its appearance, and a model that can see reads off it. Since 2024 this has worked surprisingly well, and it saves one the whole trouble with badly read PDFs. A picture costs more tokens than its text, though, often a thousand or two per page.</p>
<h3>Numbers from a database</h3>
<p>&ldquo;How many orders did we have from Pune in March?&rdquo; No page says this. The model writes a database query, your program runs it, and the answer is a number. This is called text to SQL.</p>
<p>It needs strict rules. An account that may only read and never change. A list of the tables that may be used. At most 1,000 rows. And show the query, at least when somebody clicks on it. A wrong number looks just as good as a right one. &ldquo;March of which year?&rdquo; is the most frequent mistake.</p>
{see('sql', 'sql-select', 'SQL in the SQL and Databases subject', 'Read queries, filters and joins, the skills text to SQL relies on.')}
<h3>The porter&rsquo;s memory</h3>
<p>If 400 people a day ask, &ldquo;What time do you close?&rdquo; then you do not need 400 searches. A semantic cache keeps the answers, and with a new question it looks whether there has been one that means nearly the same.</p>
<p>Watch out for two things. &ldquo;Are you open on Sunday?&rdquo; and &ldquo;Are you open on Monday?&rdquo; lie very close together on the map. If the limit is too loose, the Sunday person gets the Monday answer. And what somebody with special rights has asked must not go to somebody without them. &ldquo;What does my colleague earn?&rdquo; is a question that would be very quick to answer from the cache.</p>
{lab('Two hop questions', 'Write six facts as short sentences in a list, where answering a question needs two of them in order. Build the hops program into a loop that asks a model which search to run next, using the agentic_rag.py pattern. Log every query and count how many searches each question needed.')}
''', kw=['multimodal RAG', 'ColPali', 'page images', 'text to SQL', 'semantic cache', 'structured data', 'permissions'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Some questions need checking, several searches, links between facts or pictures of pages.</p>',
    '<p>Corrective RAG with a grader and fallback, agentic RAG with a search tool and a limit, simple knowledge graphs.</p>',
    '<p>Pattern choice by evaluation, logging every query, semantic caching with permissions, text to SQL with read only access.</p>',
    '<p>GraphRAG with community summaries, Self-RAG style training, ColPali style multimodal retrieval, and cost against quality at scale.</p>')}
{grow('Spot where simple RAG fails.', 'Add grading, loops and fallbacks.', 'Choose and run advanced patterns by measured results.')}
<h3>A second example: the village chronicle of Oberfeld</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Oberfeld three pensioners are writing the chronicle of the village. They have 1,100 documents: parish registers, minutes of the fire brigade, letters, a shoebox of photographs. The nephew of one of them has built a search with which one can ask in ordinary language. &ldquo;When was the school built?&rdquo; &ldquo;1904, minutes of the council, page 3.&rdquo; They clink glasses.</p>
<p>Then Mrs Lindner asks, &ldquo;Who owned the mill before the fire?&rdquo; A long answer comes about how mills work. It had found a school essay. Mr Pohl, who used to be a customs officer, says, &ldquo;It should look at what it has got in its hand before it starts talking.&rdquo; The nephew builds this in. Each find gets a mark now, and if none is any good, it searches again with other words: &ldquo;miller&rdquo;, &ldquo;mill, sale&rdquo;, &ldquo;fire 1887&rdquo;. If there is still nothing, it says so. In the first week it says so eleven times. Mr Pohl is happier about it than about the answers.</p>
<p>&ldquo;Did the man who bought the mill have children?&rdquo; It says that it cannot find anything. In truth it is all there. In one document there is the purchase, by a certain Josef Haas. In the parish register there are Haas&rsquo;s four children. But no document says &ldquo;the buyer of the mill had four children&rdquo;. &ldquo;You have to ask twice,&rdquo; says Mrs Lindner. &ldquo;First who, and then about him.&rdquo; Now the machine is allowed to do so by itself. It takes a while. One can watch it: &ldquo;Searching: buyer of the mill 1889. Searching: Josef Haas, baptisms.&rdquo; With one question about a dispute over a well it searched 23 times and was then sitting in Portugal. Now it may do it six times.</p>
<p>In the winter they hang a large piece of paper on the wall of the community hall. Names, and strokes between them. Who married whom, who sold to whom, who was godfather. Mr Pohl does the strokes with a ruler. In February he steps back. &ldquo;All of them go through the Haas woman.&rdquo; A maid, Anna Haas, had been godmother to eleven children in nine families. She is in no headline. Nobody had ever asked about her. No search would have found her, because nobody would have known what to look for.</p>
<p>The mayor wants to know what the main subject was in all these years. That is written nowhere. The nephew has each decade summarised, half a page each, and then reads the twelve summaries. &ldquo;Water,&rdquo; he says. &ldquo;They argued about water for a hundred years.&rdquo;</p>
<p>And the photographs? On one there is a sign in the background: &ldquo;Bakery Lindner 1921.&rdquo; In no document is there anything about this bakery. Mrs Lindner had not known that her family had one.</p>
<p>At the presentation somebody asks whether the machine has written the chronicle. &ldquo;It fetched things,&rdquo; says Mr Pohl. &ldquo;It fetched very well.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;Agentic and graph RAG are the modern way, and the simple kind is out of date.&rdquo; It is a toolbox and not a staircase. The simple search with good pieces, by words and by meaning together, with a reranker behind it, is what most of the good systems in the world run on. Whoever builds in the complicated things first has a slow system with badly cut pieces. Whoever has cut well mostly finds that they no longer need them.</p>
''', kw=['beginner', 'expert', 'pattern choice'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a detective story or a family that you know well. Write down ten facts on ten cards, one sentence each. Now think of three questions: one for which one card is enough, one that needs two cards in the right order, and one about all of them.</p>
<p>Have somebody answer who may only draw a card by naming a key word. Count the draws. Then lay the cards out on the table with threads between them and ask again. Notice for which of the three questions the threads were of any use.</p>
{recap([
    '<b>Corrective RAG</b>: grade chunks, keep the good ones, otherwise rewrite and search again or say “not found” (Yan 2024).',
    '<b>Self-RAG</b>: the model decides when to retrieve and critiques its answer (Asai 2023).',
    '<b>Agentic RAG</b>: the retriever is a tool. The model plans multi hop searches. Cap the calls.',
    '<b>GraphRAG</b>: entities, relations and community summaries for connection and global questions (Edge 2024).',
    '<b>More</b>: multimodal page retrieval (ColPali), text to SQL, semantic caching with care.'],
    'Agents 1.1: what an AI agent is and the loop behind it.')}
{files('Two tasks: a corrective RAG router and a breadth first path in a knowledge graph.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'Corrective RAG adds what after retrieval?', ['Nothing', 'A grader that checks how relevant each chunk is', 'A bigger index', 'A new model'], 1, 'Check first.', 'Weak chunks are dropped or replaced.')
K.quiz('e', 'A multi hop question needs', ['One search', 'Several searches, each using what the last found', 'No search', 'A picture'], 1, 'Chained.', 'The second query depends on the first answer.')
K.quiz('e', 'A knowledge graph stores facts as', ['Images', 'Links between entities', 'Random numbers', 'Audio'], 1, 'Subject, relation, object.', 'Asha works_at Acme.')
K.quiz('m', 'In agentic RAG, who decides what to search next?', ['A fixed script', 'The model, using a search tool', 'The user every time', 'The database'], 1, 'Retriever as a tool.', 'The tool loop runs the searches.')
K.quiz('m', 'All retrieved chunks score below the threshold and no web search is allowed. Best reply?', ['Guess', 'Say the documents do not contain the answer', 'Use the weakest chunk', 'Crash'], 1, 'Honesty.', 'Better than a confident wrong answer.')
K.quiz('m', 'GraphRAG is especially good at', ['Exact codes', 'Questions about connections and whole collection themes', 'Short FAQs only', 'Speed'], 1, 'Global questions.', 'Community summaries cover the whole corpus.')
K.quiz('m', 'ColPali style multimodal RAG retrieves', ['Audio clips', 'Images of document pages', 'SQL rows', 'Only titles'], 1, 'Page images.', 'Charts and scans stay readable.')
K.quiz('h', 'Main risk of agentic RAG loops?', ['Too cheap', 'Unbounded searches costing time and money', 'No tools', 'Too accurate'], 1, 'Wandering.', 'Cap search calls and log queries.')
K.quiz('h', 'A semantic cache returns an answer meant for a manager to an intern. The problem is', ['Speed', 'Ignoring per user permissions in the cache', 'The embedding size', 'Chunk overlap'], 1, 'Leak.', 'Caches must respect access rights.')
K.quiz('h', 'Text to SQL retrieval should run with', ['Admin rights', 'Read only access and validated queries', 'No limits', 'Write access'], 1, 'Least privilege.', 'Generated SQL must never change data.')
K.quiz('x', 'Interview: analysts ask “what themes run through 3,000 incident reports?” Plain RAG returns a few random reports. Approach?', ['Bigger k', 'A GraphRAG style index with entity extraction and community summaries, answering from summaries', 'Smaller chunks', 'Lower temperature'], 1, 'Global question.', 'Retrieving a few passages cannot summarise a whole collection.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Chunk scores 0.82, 0.35, 0.20 with threshold 0.6. How many chunks are kept?', '1', 'Count scores at or above 0.6.', ['0.82 passes.', '0.35 and 0.20 fail.', eq('1 chunk kept')], check=1)
K.calc('e', 'An agent uses 3 searches and 4 model calls per question for 1,000 questions. Total model calls?', '4000', 'Multiply.', ['4 calls per question.', '1,000 questions.', eq('4,000 calls')], check=4000)
K.calc('m', 'Simple RAG costs 0.004 dollars per question. Agentic RAG makes 4 model calls of similar size. Cost per question in dollars?', '0.016', 'Four times.', ['One call 0.004.', '4 calls.', eq('0.016 dollars')], check=0.016)
K.calc('m', 'A semantic cache answers 30% of 10,000 daily questions. How many model calls are saved each day?', '3000', 'Percent of total.', ['30% = 0.3.', '0.3 &times; 10,000.', eq('3,000 calls')], check=3000)
K.calc('h', 'Each hop of a multi hop search finds the right fact 90% of the time. Chance a 3 hop question gets all hops right? Give 3 decimals.', '0.729', 'Multiply.', ['All three hops must succeed.', '0.9<sup>3</sup>.', eq('0.729')], check=0.729)
K.calc('h', 'Building a graph index needs one model call per chunk to extract entities. 20,000 chunks at 0.002 dollars per call, plus 500 community summaries at 0.01 dollars. Total dollars?', '45', 'Add both parts.', ['Extraction: 20,000 &times; 0.002 = 40.', 'Summaries: 500 &times; 0.01 = 5.', eq('45 dollars')], check=45)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('route', 'e', 'Corrective RAG router',
         '<p>Write <code>route(scores, threshold, web_allowed)</code>. Return ["answer", kept] where kept is the list of indexes with score at least threshold, if any. Otherwise return ["web", []] when web_allowed is True, else ["refuse", []].</p>',
         '''
def route(scores, threshold, web_allowed):
    # your code here
    pass
''', [('route([0.82, 0.35, 0.7], 0.6, True)', ['answer', [0, 2]]), ('route([0.3, 0.2], 0.6, True)', ['web', []]), ('route([0.3], 0.6, False)', ['refuse', []]), ('route([], 0.5, False)', ['refuse', []])],
         '''
def route(scores, threshold, web_allowed):
    kept = [i for i, s in enumerate(scores) if s >= threshold]
    if kept:
        return ["answer", kept]
    return ["web", []] if web_allowed else ["refuse", []]
''', 'A list comprehension for kept, then two simple branches.', '<p>This is the decision step of corrective RAG.</p>')
K.assign('kg', 'm', 'Shortest link path in a knowledge graph',
         '<p>Write <code>link_path(edges, start, goal)</code>. edges is a list of [subject, relation, object] triples, followed from subject to object. Use breadth first search and return the list of nodes on a shortest path from start to goal, including both. Return [start] if start equals goal, and [] if there is no path. When several neighbours exist, visit them in the order the edges are listed.</p>',
         '''
from collections import deque

def link_path(edges, start, goal):
    # your code here
    pass
''', [('link_path([["Asha", "works_at", "Acme"], ["Acme", "based_in", "Pune"]], "Asha", "Pune")', ['Asha', 'Acme', 'Pune']), ('link_path([["a", "r", "b"]], "b", "a")', []), ('link_path([], "x", "x")', ['x']), ('link_path([["a", "r", "b"], ["b", "r", "d"], ["a", "r", "c"], ["c", "r", "d"]], "a", "d")', ['a', 'b', 'd'])],
         '''
from collections import deque

def link_path(edges, start, goal):
    nxt = {}
    for s, _, o in edges:
        nxt.setdefault(s, []).append(o)
    q, prev = deque([start]), {start: None}
    while q:
        node = q.popleft()
        if node == goal:
            path = []
            while node is not None:
                path.append(node)
                node = prev[node]
            return path[::-1]
        for o in nxt.get(node, []):
            if o not in prev:
                prev[o] = node
                q.append(o)
    return []
''', 'Keep a prev dict for each visited node, then walk back from the goal.', '<p>Graph retrieval answers connection questions by following links like this.</p>')

K.must('Corrective RAG', 'Grade chunks after retrieval. Keep good ones. Otherwise rewrite and search again (web) or say not found (Yan 2024).')
K.must('Self-RAG', 'Model decides when to retrieve and critiques whether its answer is supported (Asai 2023).')
K.must('Agentic RAG', 'Retriever as a tool in the tool loop. Multi hop and comparison questions. Cap search calls, log every query.')
K.must('GraphRAG', 'Extract entities and relations, community summaries, answer connection and global questions (Edge 2024). Costly to build.')
K.must('More patterns', 'Multimodal page image retrieval (ColPali 2024), text to SQL with read only access, semantic cache that respects permissions and freshness.')

T = K.topic(
    slug='ga-advrag', topic='ga-advrag', step=(2, 'Better retrieval and answers', 'ga-r2', 'Hybrid search and reranking, measuring RAG, and advanced patterns such as corrective, agentic and graph RAG.', 'Retrieval augmented generation'),
    title='Advanced RAG: corrective, agentic and graph RAG', short='Advanced RAG', badge='2.3', minutes=50,
    lead='Where simple RAG fails, corrective RAG with a grader you can drive, Self-RAG, agentic RAG with a search tool, multi hop questions, GraphRAG and knowledge graphs, and multimodal, SQL and cached retrieval.',
    desc='advanced RAG, corrective RAG, CRAG, Self-RAG, retrieval grader, agentic RAG, multi hop, search tool, GraphRAG, knowledge graph, community summaries, multimodal RAG, ColPali, text to SQL, semantic cache',
    summary='Corrective RAG, Self-RAG, agentic multi hop retrieval, GraphRAG and multimodal, SQL and cached retrieval.',
    keywords=['corrective RAG', 'agentic RAG', 'GraphRAG', 'multi hop', 'multimodal RAG'],
    recap='<p>Check what you retrieved, let the model search again when one search is not enough, and use graphs or page images only where simple RAG measurably fails.</p>',
    added='2026-12-02')
