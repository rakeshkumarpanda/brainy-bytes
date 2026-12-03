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
    reply = client.messages.create(model="claude-sonnet-5-5", max_tokens=2000, tools=tools,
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
{talk('The basic RAG pipeline searches once and answers once. That works for simple questions with one clear passage. It struggles when the first search returns weak results, when the answer needs facts from several places that must be found one after another, when the question is about the whole collection, such as “what are the main themes in all these reports”, or when the answer is inside a chart or a table. Advanced RAG patterns add checking, looping, graphs and images to handle these cases. Each one adds cost and complexity, so use them only when your evaluation shows the simple pipeline failing.')}
{wwh('Advanced RAG adds steps around retrieval: grading results, searching again, letting an agent plan searches, using knowledge graphs and indexing images of pages.',
     'Simple RAG fails on weak first results, multi step questions, whole collection questions and visual documents.',
     'Grade chunks and correct course (corrective RAG), let the model decide when and what to search (agentic RAG), build entity graphs and summaries (GraphRAG), and retrieve page images (multimodal RAG).')}
{table(['Problem', 'Pattern', 'Idea'], [
    ['Weak or off topic first results', 'Corrective RAG', 'Grade chunks, then rewrite and search again or refuse'],
    ['Model retrieves when it does not need to', 'Self-RAG', 'The model decides when to retrieve and critiques its own output'],
    ['Multi step questions', 'Agentic or iterative RAG', 'Search, read, search again with what was learned'],
    ['Questions about the whole collection', 'GraphRAG', 'Entity graph and community summaries'],
    ['Answers in charts, scans, slides', 'Multimodal RAG', 'Embed page images, answer with a vision model']])}
''', kw=['advanced RAG', 'corrective RAG', 'Self-RAG', 'agentic RAG', 'GraphRAG', 'multimodal RAG', 'multi hop'])

K.lesson('corrective', 'Corrective and self reflective RAG', f'''
{talk('Corrective RAG, from Yan and colleagues in 2024, adds a grader after retrieval. A small model or a reranker scores how relevant each chunk is. Good chunks go to the answer step. If nothing is good enough, the system rewrites the question and searches again, for example on the web, instead of answering from rubbish. If no other source is allowed, the honest answer is that the documents do not say. Self-RAG, from Asai and colleagues in 2023, trains the model itself to decide when retrieval is needed and to critique whether its answer is supported. You can build a simple version of both with prompts: ask a model to grade relevance, and ask another call to check groundedness before replying.')}
{viz('gacrag')}
{run('crag')}
''', kw=['corrective RAG', 'CRAG', 'retrieval grader', 'relevance threshold', 'web search fallback', 'Self-RAG', 'self reflection'])

K.lesson('agentic', 'Agentic RAG: let the model plan its searches', f'''
{talk('Some questions need several searches in a row. “In which city was the author of Malgudi Days born?” first needs the author, then the author’s birthplace. A fixed pipeline cannot know the second query in advance. In agentic RAG the retriever becomes a tool. The model decides what to search, reads the results, decides whether it needs another search, and stops when it has enough. This is the tool loop from Prompts 2.3 with a search tool. It handles multi hop and comparison questions far better, but it costs more calls and can wander, so cap the number of searches and log every query.')}
{run('hops')}
{api('agentic_rag.py', AGENTIC, {4: 'The retriever, described as a tool.', 6: 'The description invites several focused searches.', 14: 'The usual tool loop.', 20: 'Run each requested search with your own retriever.'})}
{note('Set a limit on search calls per question, such as 5, and return the best answer found so far when it is reached. Unbounded loops waste money and time.', 'warn')}
{see('genai', 'ga-agent', 'Agents in this subject', 'The agent loop, planning, memory and tools in depth.')}
''', kw=['agentic RAG', 'multi hop questions', 'iterative retrieval', 'search tool', 'IRCoT', 'search limit'])

K.lesson('graph', 'GraphRAG and knowledge graphs', f'''
{talk('Vector search finds passages that look like the question. It is weak at questions that need connections across many documents, such as “how are these suppliers linked to the delayed project?”, or summaries of a whole collection. A knowledge graph stores facts as links between entities: Asha works at Acme, Acme is based in Pune. Following links answers connection questions directly. Microsoft’s GraphRAG, described by Edge and colleagues in 2024, uses a language model to extract entities and relations from every document, groups closely linked entities into communities, and writes a summary for each community. Global questions are answered from those summaries. It is powerful, but building the graph costs many model calls, so it suits stable, high value collections.')}
{run('graph')}
{versus('Vector RAG and GraphRAG', ['', 'Vector RAG', 'GraphRAG'], [
    ['Good at', 'Finding a passage like the question', 'Connections and whole collection themes'],
    ['Index cost', 'Embed each chunk once', 'Many model calls to extract entities and summaries'],
    ['Updates', 'Easy, re-embed changed chunks', 'Harder, the graph and summaries change'],
    ['Best for', 'Most question answering', 'Investigations, research, global summaries']],
    'Start with vector or hybrid RAG. Add a graph for connection and global questions.')}
''', kw=['GraphRAG', 'knowledge graph', 'entities', 'relations', 'community summaries', 'global questions', 'Edge 2024'])

K.lesson('more', 'Multimodal, structured and cached RAG', f'''
{talk('Many documents hide facts in charts, scanned forms and slides. Multimodal RAG embeds images of whole pages with a vision language model, as in ColPali from Faysse and colleagues in 2024, retrieves the right page image and lets a vision capable model read it. When the facts sit in a database, such as sales figures, retrieval can mean writing a SQL query instead of searching text, often called text to SQL, with strict read only access. And when many users ask the same thing, a semantic cache stores earlier answers and returns them when a new question is close enough in meaning, saving time and money. Be careful that cached answers do not go stale or leak between users with different permissions.')}
{table(['Pattern', 'What is retrieved', 'Watch out for'], [
    ['Multimodal RAG', 'Page images, figures, slides', 'Image tokens cost more, check readability'],
    ['Text to SQL', 'Rows from a database via a generated query', 'Read only access, validate the SQL, limit rows'],
    ['Semantic cache', 'An earlier answer to a similar question', 'Staleness, per user permissions, threshold choice'],
    ['Long context plus RAG', 'A few whole documents chosen by search', 'Cost per call, lost in the middle']])}
{see('sql', 'sql-select', 'SQL in the SQL and Databases subject', 'Read queries, filters and joins, the skills text to SQL relies on.')}
{lab('Two hop questions', 'Write six facts as short sentences in a list, where answering a question needs two of them in order. Build the hops program into a loop that asks a model which search to run next, using the agentic_rag.py pattern. Log every query and count how many searches each question needed.')}
''', kw=['multimodal RAG', 'ColPali', 'page images', 'text to SQL', 'semantic cache', 'structured data', 'permissions'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner knows when simple RAG is not enough. A student adds a relevance grader and an honest fallback. A professional builds agentic retrieval with limits and logs, and picks patterns by measured gains. An expert runs GraphRAG and multimodal retrieval on large collections and keeps cost, speed and freshness in balance.')}
{ladder(
    '<p>Some questions need checking, several searches, links between facts or pictures of pages.</p>',
    '<p>Corrective RAG with a grader and fallback, agentic RAG with a search tool and a limit, simple knowledge graphs.</p>',
    '<p>Pattern choice by evaluation, logging every query, semantic caching with permissions, text to SQL with read only access.</p>',
    '<p>GraphRAG with community summaries, Self-RAG style training, ColPali style multimodal retrieval, and cost against quality at scale.</p>')}
{grow('Spot where simple RAG fails.', 'Add grading, loops and fallbacks.', 'Choose and run advanced patterns by measured results.')}
''', kw=['beginner', 'expert', 'pattern choice'])

K.lesson('recap', 'Chapter summary', f'''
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
