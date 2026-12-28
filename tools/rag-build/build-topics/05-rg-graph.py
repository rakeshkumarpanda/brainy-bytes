# Building RAG systems 2.3: graph based retrieval. Checked against Edge et al. 2024 (From Local to Global: A Graph RAG Approach to
# Query-Focused Summarization, Microsoft Research, arXiv 2404.16130: LLM entity and relation extraction, Leiden
# communities, community summaries, global and local search), graphrag 3.3.0 on PyPI (MIT, December 2026), the
# Microsoft Research LazyGraphRAG post of November 2024 as reported by The Stack (indexing cost identical to vector RAG and
# 0.1 percent of full GraphRAG), Guo et al. (LightRAG, arXiv 2410.05779, Findings of EMNLP 2025), the Apache AGE project
# (openCypher queries inside PostgreSQL) and the PostgreSQL docs for WITH RECURSIVE.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-graph')
K = Kit()

K.code('extract', r'''
# Turn sentences into (entity, relation, entity) triples. Real systems ask an LLM to do this.
import re

text = [
    "The XJ-4471 has a Battery B7.",
    "Battery B7 is made by VoltCo.",
    "VoltCo is based in Pune.",
    "The XJ-4471 ships with a Charger C2.",
]
PATTERNS = [
    (r"(?:The )?(.+?) has an? (.+)\.", "has part"),
    (r"(.+?) is made by (.+)\.", "made by"),
    (r"(.+?) is based in (.+)\.", "based in"),
    (r"(?:The )?(.+?) ships with an? (.+)\.", "ships with"),
]
triples = []
for s in text:
    for pat, rel in PATTERNS:
        m = re.fullmatch(pat, s)
        if m:
            triples.append((m.group(1), rel, m.group(2)))
            break
for t in triples:
    print(t)
''')

K.code('hops', r'''
# Multi hop question answering: walk the graph breadth first and keep the path as evidence
from collections import deque

edges = [
    ("XJ-4471", "has part", "Battery B7"), ("XJ-4471", "has part", "Screen S5"),
    ("Battery B7", "made by", "VoltCo"), ("Screen S5", "made by", "LumaTech"),
    ("VoltCo", "based in", "Pune"), ("XJ-4471", "ships with", "Charger C2"),
]

def path(start, goal):
    queue, seen = deque([(start, [start])]), {start}
    while queue:
        node, p = queue.popleft()
        if node == goal:
            return p
        for a, rel, b in edges:
            if a == node and b not in seen:
                seen.add(b)
                queue.append((b, p + [f"-{rel}->", b]))
    return None

print("Who makes the XJ-4471 battery?   ", " ".join(path("XJ-4471", "VoltCo")))
print("Where is the battery maker based?", " ".join(path("XJ-4471", "Pune")))
print("Path to a company with no link:  ", path("XJ-4471", "ACME Bank"))
''')

K.code('community', r'''
# Communities: groups of entities that link mostly to each other. GraphRAG uses the Leiden
# algorithm and writes a summary per community. Here: connected components and a one line summary.
edges = [
    ("XJ-4471", "Battery B7"), ("Battery B7", "VoltCo"), ("VoltCo", "Pune"), ("XJ-4471", "Screen S5"),
    ("Refund policy", "Returns desk"), ("Returns desk", "Gift cards"), ("Refund policy", "Card payments"),
]
nodes = sorted({n for e in edges for n in e})
group = {n: n for n in nodes}

def find(n):
    while group[n] != n:
        n = group[n]
    return n

for a, b in edges:
    group[find(a)] = find(b)

communities = {}
for n in nodes:
    communities.setdefault(find(n), []).append(n)
for i, members in enumerate(communities.values(), start=1):
    print(f"community {i}: {', '.join(members)}")
    print(f"  summary: {len(members)} linked entities, for example {members[0]} and {members[-1]}.")
''')

PATH_TS = '''// Shortest relation path between two entities with breadth first search
type Edge = [string, string, string];
const edges: Edge[] = [
  ["XJ-4471", "has part", "Battery B7"], ["Battery B7", "made by", "VoltCo"],
  ["VoltCo", "based in", "Pune"], ["XJ-4471", "ships with", "Charger C2"],
];

function shortestPath(start: string, goal: string): string[] | null {
  const queue: [string, string[]][] = [[start, [start]]];
  const seen = new Set([start]);
  while (queue.length) {
    const [node, path] = queue.shift()!;
    if (node === goal) return path;
    for (const [a, rel, b] of edges)
      if (a === node && !seen.has(b)) { seen.add(b); queue.push([b, [...path, rel, b]]); }
  }
  return null;
}

console.log(shortestPath("XJ-4471", "Pune")?.join(" > "));
console.log(shortestPath("Pune", "XJ-4471"));'''

GRAPHRAG_SH = '''# uv add graphrag        (Microsoft GraphRAG, MIT licence)
graphrag init --root ./help-graph        # writes settings.yaml and an input folder
# put .txt files in ./help-graph/input and set your model and API key in settings.yaml
graphrag index --root ./help-graph       # LLM extracts entities and relations, finds communities, writes summaries
graphrag query --root ./help-graph --method global --query "What do customers complain about most?"
graphrag query --root ./help-graph --method local  --query "Who makes the XJ-4471 battery?"'''

EDGES = '''
CREATE TABLE edges (src text, rel text, dst text);
INSERT INTO edges VALUES
 ('XJ-4471','has part','Battery B7'), ('XJ-4471','has part','Screen S5'), ('XJ-4471','ships with','Charger C2'),
 ('XJ-4471','covered by','Refund policy'), ('Battery B7','made by','VoltCo'), ('Screen S5','made by','LumaTech'),
 ('VoltCo','based in','Pune');
'''

WALK = '''WITH RECURSIVE walk(node, hops, path) AS (
  SELECT 'XJ-4471'::text, 0, 'XJ-4471'::text
  UNION ALL
  SELECT e.dst, w.hops + 1, w.path || ' -' || e.rel || '-> ' || e.dst
  FROM walk w JOIN edges e ON e.src = w.node
  WHERE w.hops < 3
)
SELECT hops, node, path FROM walk WHERE hops > 0 ORDER BY hops, node;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'When facts are spread across pages', f'''
<h3>The detective and the notes on the wall</h3>
<p>A detective is investigating a case. On one slip of paper it says: the car belonged to the gardener. On another: the gardener is the brother of the cook. On a third: the cook was in Pune on the evening in question. None of these slips says anything about who drove the car to Pune. Only when the detective pins them to the wall and connects them with threads does the picture become visible.</p>
<p>Up to now our search has been looking for a single slip. For many questions that is enough. &ldquo;How long does a refund take?&rdquo; is answered by exactly one paragraph. But there are questions whose answer is not written on any page.</p>
<p>&ldquo;In which city is the maker of the XJ-4471&rsquo;s battery based?&rdquo; The first page says that the phone has a Battery B7. The second says that VoltCo makes the B7. The third says that VoltCo is based in Pune. All three facts are there. But the third page contains neither &ldquo;XJ-4471&rdquo; nor &ldquo;battery&rdquo;. To the vector search it looks as if it had nothing to do with the question. It will not be found, and the assistant answers that it does not know.</p>
<p>A question that needs several facts one after another is called a multi-hop question. Each connection from one fact to the next is a hop.</p>
<h3>Facts as threads</h3>
<p>A knowledge graph stores the threads. Each fact is noted in the same form: a thing, a relation, another thing. &ldquo;XJ-4471, has part, Battery B7.&rdquo; &ldquo;Battery B7, made by, VoltCo.&rdquo; Such a group of three is called a triple. The things are called entities.</p>
{wwh('Graph based retrieval stores entities and their relations as a graph and answers by walking relations or by reading summaries of groups of related entities.',
     'Multi hop questions and questions about a whole collection, such as what are the main themes, are hard for chunk search alone.',
     'Extract triples with an LLM, store them in a graph or a table, link them to source chunks, walk relations for multi hop questions, and use community summaries for big picture questions.')}
{viz('rggraph')}
<p>The animation looks for the company behind the battery. It begins with the phone, because this is named in the question. With the first hop it reaches everything that hangs directly on the phone: the battery, the screen, the charger and the refund policy. With the second hop it goes on from each of them and reaches VoltCo and LumaTech. There is VoltCo, and we are done.</p>
<p>The path itself is the proof: the phone has the part B7, and the B7 is made by VoltCo. With this you can explain to the user why the answer is right. With a vector you could only have said that some number was 0.83.</p>
<p>Now reduce the number of permitted hops to 1. The answer is no longer found, although all the facts are there. Then look at how many things are added with each hop. With the third it becomes confusing even in this tiny graph. This is the other side of the matter, and we will come back to it.</p>
''', kw=['GraphRAG', 'knowledge graph', 'multi hop', 'entities', 'relations', 'triples'])

K.lesson('build', 'From text to a knowledge graph', f'''
<h3>Who writes the slips</h3>
<p>Somebody has to turn sentences into triples. In former times this was done by experts, by hand, and it took years. Today a language model does it. It gets a paragraph and the task: list all entities and their relations as JSON.</p>
{run('extract')}
<p>The program does it with four fixed patterns, so that you can see what happens. &ldquo;Battery B7 is made by VoltCo.&rdquo; matches the second pattern and becomes a triple. For real texts patterns are not enough. &ldquo;The cell, supplied by VoltCo since March&rdquo; says the same thing and matches none of them. A language model understands it.</p>
<h3>Two tasks after that</h3>
<p>The first is tidying up the names. In one text it says VoltCo, in another VoltCo Ltd, in a third &ldquo;the supplier from Pune&rdquo;. For the program these are three different companies, and the threads do not come together. So you have to recognise which names mean the same thing, and merge them. This is called entity resolution, and it is the most laborious part of the whole matter. If two different people with the name Sharma are merged by mistake, you get facts that nobody ever wrote.</p>
<p>The second is noting where the fact comes from. Each triple gets the number of the chunk in which it was found. Without this number the assistant could say something but not prove it. With it you can go from the thread back to the original page.</p>
<h3>You do not need a graph database</h3>
<p>A triple is a row with three columns. So a normal table is enough.</p>
{pg('Walk the graph with a recursive query', WALK, {1: 'WITH RECURSIVE builds the walk one hop at a time.', 2: 'Start from the entity named in the question.', 4: 'Each round follows every edge out of the nodes found last round.', 6: 'Stop after 3 hops so the walk cannot run forever.'}, setup_sql=EDGES)}
<p>The query is called recursive because it takes its own result as the starting point for the next round. It begins with XJ-4471. In the first round it looks for all rows that begin there. In the second it looks for all rows that begin with one of the things just found, and so on. The condition <code>hops &lt; 3</code> ends it. Without this line it could run for ever if two things point to each other.</p>
<p>Read the last row of the output: &ldquo;XJ-4471 -has part-> Battery B7 -made by-> VoltCo -based in-> Pune&rdquo;. This is the answer to the question from the beginning together with its reasoning.</p>
<p>If you have a great deal of such data and complicated questions, a graph database is worthwhile, or the extension Apache AGE, which teaches PostgreSQL the query language Cypher. For the beginning a table is easier to understand and easier to maintain.</p>
{pglab('Two hops with a self join', 'Using <code>edges</code>, return <b>dst</b> for every company that makes a part of the XJ-4471: follow <code>has part</code> from <code>XJ-4471</code>, then <code>made by</code>. Order by dst.',
       "SELECT dst\nFROM edges\nWHERE src = 'XJ-4471'\nORDER BY dst;",
       "SELECT e2.dst\nFROM edges e1\nJOIN edges e2 ON e2.src = e1.dst\nWHERE e1.src = 'XJ-4471' AND e1.rel = 'has part' AND e2.rel = 'made by'\nORDER BY e2.dst;",
       setup_sql=EDGES, hint='Join edges to itself where the second edge starts at the end of the first.')}
<p>In the exercise you go exactly two hops, with an ordinary JOIN of the table with itself. This is how to do it if you know beforehand which path you are looking for.</p>
{note('Entity extraction calls the model on every chunk, so indexing a large library this way costs far more than embedding it. Try it on a sample and measure the gain first.', 'warn')}
<p>This cost is easily underestimated. For the embeddings of a million chunks you pay a small amount. For the extraction, a language model has to read every chunk and write an answer. That can be a hundred or a thousand times more expensive. So try it with 200 chunks first.</p>
<h3>Merging names, step by step</h3>
<p>Let us take a closer look at the tidying up of names, since most graphs fail because of it. The language model has read 5,000 pieces and found among other things these names: VoltCo, VoltCo Ltd, Voltco Limited, Volt Co., VoltCorp.</p>
<p>The first step is mechanical. Turn everything into small letters, remove full stops and spaces, and cut off endings such as ltd, limited, inc and gmbh. Then the first four all become &ldquo;voltco&rdquo;. The fifth becomes &ldquo;voltcorp&rdquo; and remains separate. That may be right, since it could be a different company.</p>
<p>The second step makes suggestions. For all names that are left, compare the spelling and also the vectors of a short description, &ldquo;manufacturer of batteries in Pune&rdquo;. Pairs that are very similar come onto a list. VoltCorp and VoltCo will be on it.</p>
<p>The third step decides. If both have the same city and the same product, then they are probably the same. If one makes batteries and the other bicycles, then not. For a few hundred pairs a person can do this in an afternoon. With many thousands a language model decides, with the facts about both in front of it, and a person checks a sample.</p>
<p>Two mistakes are possible here, and they are not equally bad. If you do not merge two names that belong together, then a thread is missing. The assistant says that it found no connection. This is a pity. If you merge two that do not belong together, then facts about one are suddenly facts about the other. The assistant says something false with a proof. So when in doubt, leave them separate.</p>
<p>And never delete the original names. Store them as other spellings of the same thing. Then you can undo a wrong merger, and you also find the entity when a user types &ldquo;Volt Co.&rdquo; in their question.</p>
''', kw=['entity extraction', 'relation extraction', 'entity resolution', 'Apache AGE', 'recursive CTE', 'WITH RECURSIVE', 'graph database'])

K.lesson('ms', 'GraphRAG, LazyGraphRAG and LightRAG', f'''
<h3>What do all of them say together</h3>
<p>There is a second kind of question at which the normal search fails. &ldquo;What do customers complain about the most?&rdquo; The answer is not in any single complaint. It arises only when you look at all of them. If you fetch the ten nearest pieces, you get ten complaints, and these are ten out of eight thousand.</p>
<p>A person would do it like this: sort the complaints into piles, write a summary for each pile, and then read the summaries. That is precisely the idea of GraphRAG, which Microsoft Research published in 2024.</p>
<h3>The three steps of GraphRAG</h3>
<p>First a language model extracts entities and relations from all texts. Then an algorithm called Leiden looks for groups of things that are closely connected with each other and only loosely with the rest. Such a group is called a community. Finally the language model writes a summary for each community.</p>
{run('community')}
<p>The program finds two groups with a simple method. One contains the phone with its battery, screen and maker. The other contains the refund policy with the returns desk and the gift cards. There is no connection between them. In real data everything is somehow connected with everything, and that is why a cleverer algorithm is needed that finds the dense areas.</p>
<p>With this preparation there are two kinds of search. Local search begins with the things named in the question and gathers their surroundings. It is good for &ldquo;Who makes the battery of the XJ-4471?&rdquo;. Global search has the summaries of all communities read, has a partial answer written for each and puts these together. It is good for &ldquo;What are the most important subjects?&rdquo;.</p>
{show('graphrag_cli.sh', GRAPHRAG_SH, {2: 'Creates the project folder and settings.', 4: 'The expensive step: an LLM reads every chunk.', 5: 'Global search reads community summaries for big picture questions.', 6: 'Local search starts from the entities in the question.'}, 'bash')}
<h3>Too expensive for many</h3>
<p>The problem was the price. Every text has to be read by a language model, often several times, and in addition every summary has to be written. For large collections that was more than most were willing to pay. And when documents change, part of it has to be done again.</p>
<p>In November 2024 Microsoft presented LazyGraphRAG. &ldquo;Lazy&rdquo; here means: do nothing in advance that you may never need. When indexing, no language model is used, only a simple analysis of which terms appear together. The expensive work happens only when somebody asks a question, and only for the parts that matter. According to Microsoft the cost of indexing is the same as for normal vector RAG and 0.1 percent of the cost of full GraphRAG.</p>
<p>LightRAG from the University of Hong Kong takes a middle way. It builds a graph and also stores vectors for the entities and relations. So it can search for single things as well as for larger subjects, and new documents can be added without starting again.</p>
{versus('Which retrieval for which question', ['Question type', 'Example', 'Good fit'], [
    ['Single fact', 'How long does a refund take?', 'Hybrid search with re-ranking'],
    ['Multi hop', 'Where is the battery maker based?', 'Graph walk, or agentic multi step search'],
    ['Whole collection', 'What do customers complain about most?', 'GraphRAG global search or LazyGraphRAG'],
    ['Exact records', 'Orders shipped last week', 'SQL on the database, not RAG']],
    'Most products need hybrid search first. Add a graph when your golden set shows multi hop or big picture questions failing.')}
<p>The last row of this table is important and is often overlooked. &ldquo;How many orders were shipped last week?&rdquo; is a question for SQL. No search in texts can count reliably, with or without a graph. If the facts are already in tables, then ask the tables.</p>
''', kw=['Microsoft GraphRAG', 'Leiden', 'community summaries', 'global search', 'local search', 'LazyGraphRAG', 'LightRAG'])

K.lesson('hybrid', 'Graphs and vectors together', f'''
<h3>The map and the photograph</h3>
<p>A map shows how places are connected. A photograph shows what it looks like there. For a journey you need both.</p>
<p>A graph knows relations but contains hardly any details. &ldquo;Refund policy, applies to, XJ-4471&rdquo; does not say how many days it takes. The text says that, but not what it is connected with. So combine them.</p>
<p>It goes like this. First find out which things are named in the question, with word or vector search. Then walk one or two hops from there in the graph and collect the facts. Then fetch the original chunks from which these facts come. Give the language model both, the facts as a short list and the chunks as sources.</p>
{run('hops')}
<p>The program walks the graph broadly: first all direct neighbours, then their neighbours. This is called breadth-first search. It has a good property: the first path that it finds is always the shortest. For the third question there is no path, and the result is None. This is valuable. If two things are not connected, the system can say so and does not have to invent a connection.</p>
{ts('shortest_path.ts', PATH_TS, {8: 'A queue holds each node with the path that reached it.', 13: 'Follow every relation out of the current node to unseen nodes.', 20: 'Edges have a direction, so the reverse walk finds nothing.'})}
<p>In the TypeScript version you see one more property. From XJ-4471 to Pune there is a path. In the opposite direction, from Pune to XJ-4471, there is none, because the relations have a direction. If somebody asks &ldquo;Which phones contain parts from Pune?&rdquo;, you have to walk backwards. Think about beforehand whether you also want to store or search for the opposite direction.</p>
<h3>Not too far</h3>
<p>Every hop multiplies the number of things. If each has ten connections, then there are 10 after one hop, 100 after two and 1,000 after three. Most of them have nothing to do with the question. With names that occur everywhere, such as &ldquo;India&rdquo; or &ldquo;customer service&rdquo;, it becomes extreme. Whoever comes across such a point is suddenly connected with everything.</p>
<p>In practice one or two hops are enough for nearly all questions. You can also leave out points with too many connections, or sort the facts collected by their similarity to the question and keep only the best twenty.</p>
<p>There is an alternative without a graph. A language model can ask one after another: first &ldquo;Which battery does the XJ-4471 have?&rdquo;, then with the answer &ldquo;Who makes the B7?&rdquo;, then &ldquo;Where is VoltCo based?&rdquo;. Each of these is a normal search. This is called agentic search. It takes longer per question, but needs no preparation at all. If multi-hop questions are rare with you, it is usually the better choice.</p>
{see('genai', 'ga-advrag', 'Generative AI: advanced RAG', 'GraphRAG next to corrective, self reflective and agentic RAG.')}
''', kw=['graph plus vector', 'entity linking', 'paths as evidence', 'breadth first search', 'hops'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>A tool for certain questions</h3>
<p>Graphs are fascinating. On a slide they look wonderful, and many people want one before they have a reason for it. So go back to your golden set. Count the questions that fail and that need more than one page. If there are 3 of 100, then improve the normal search. If there are 30, then a graph is worth a serious attempt.</p>
<p>In some fields the answer is clear from the beginning. With spare parts, supply chains, research on medicines and money laundering everything is about connections. In a help centre for an app it rarely is.</p>
{ladder(
    '<p>Facts can be joined across pages.</p>',
    '<p>Triples, recursive queries and breadth first walks.</p>',
    '<p>Entity linking, graph plus vector retrieval, measured on multi hop questions.</p>',
    '<p>Community summaries, global search, LazyGraphRAG style cost control.</p>')}
<p>A wrong belief: a knowledge graph contains the truth, because it looks so orderly. It contains what a language model has read out of texts. If it misunderstood a sentence, then there is a wrong thread in the graph, and it looks just like the right ones. So take samples here too, and keep the link to the source for every fact.</p>
{grow('Explain when a graph helps retrieval.', 'Build a small triple store and answer two hop questions.', 'Decide whether a product needs GraphRAG, with numbers.')}
<h3>Thirty pieces are enough</h3>
<p>In the lab you build a graph from 30 of your chunks. Read the triples before you use them. You will see how good the extraction is, and also which names appear in three different spellings.</p>
{lab('A graph for your help pages', 'Ask llama3.2 with format json to extract triples from 30 of your lab chunks. Store them in an edges table with a chunk_id column. Write 10 two hop questions and compare graph walk answers with plain hybrid search.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Some questions need several facts one after another, and no single page answers them. A knowledge graph stores facts as triples of thing, relation and thing, with a link to the source. You walk from the thing in the question over one or two hops, and the path is the proof. GraphRAG additionally summarises groups of connected things and answers questions about the whole collection. LazyGraphRAG and LightRAG save on the preparation. Build a graph only when your test questions show that you need one.</p>
{recap([
    'Knowledge graphs store facts as <b>entity, relation, entity</b>, linked to source chunks.',
    'Graph walks answer <b>multi hop</b> questions, and the path is the evidence. In PostgreSQL use <b>WITH RECURSIVE</b> or Apache AGE.',
    '<b>GraphRAG</b> (2024): LLM extraction, Leiden communities, summaries, local and global search.',
    '<b>LazyGraphRAG</b> (Nov 2024) cuts indexing cost to vector RAG levels. <b>LightRAG</b> mixes graph and vectors.',
    'Add a graph only when your golden set shows multi hop or big picture failures.'],
    'Production and careers 1.1: keeping the index fresh.')}
{files('Two tasks: neighbours within k hops, and a relation path.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'A knowledge graph stores facts as', ['Vectors only', 'Entity, relation, entity triples', 'PDF pages', 'Images'], 1, 'Triples.', 'Phone has part battery.')
K.quiz('e', 'A multi hop question needs', ['One page', 'Facts joined from several places', 'No retrieval', 'Only keywords'], 1, 'Several facts.', 'Walk the relations.')
K.quiz('e', 'Why keep a link from each triple to its source chunk?', ['Speed', 'So answers can still cite the page the fact came from', 'Storage', 'It is required by SQL'], 1, 'Citations.', 'Evidence.')
K.quiz('e', 'In PostgreSQL a graph walk can be written with', ['GROUP BY', 'WITH RECURSIVE', 'LIMIT', 'CREATE INDEX'], 1, 'Recursive CTE.', 'Or Apache AGE.')
K.quiz('m', 'GraphRAG groups entities into communities with', ['k-means', 'The Leiden algorithm', 'HNSW', 'BM25'], 1, 'Community detection.', 'Edge et al. 2024.')
K.quiz('m', 'GraphRAG global search answers questions like', ['What is order 123?', 'What are the main themes across all documents?', 'Who is the CEO?', 'What time is it?'], 1, 'Big picture.', 'Reads community summaries.')
K.quiz('m', 'Entity resolution means', ['Finding vectors', 'Merging different names for the same thing', 'Deleting entities', 'Sorting'], 1, 'VoltCo and VoltCo Ltd.', 'One node.')
K.quiz('m', 'Apache AGE adds what to PostgreSQL?', ['Vectors', 'Graph queries in openCypher', 'Full text search', 'Replication'], 1, 'Cypher.', 'Graph inside Postgres.')
K.quiz('h', 'Microsoft said LazyGraphRAG indexing costs', ['10 times GraphRAG', 'The same as vector RAG and 0.1% of full GraphRAG', 'Nothing at all', 'Twice vector RAG'], 1, 'Lazy.', 'Nov 2024.')
K.quiz('h', 'Why keep graph walks to a few hops?', ['SQL limit', 'Each hop multiplies the facts, and most extra ones are noise', 'Graphs are slow', 'Required by GraphRAG'], 1, 'Explosion.', 'Short walks.')
K.quiz('x', 'Interview: should we add GraphRAG to our support bot?', ['Yes, always', 'Only if the golden set shows multi hop or big picture questions failing with hybrid search, and the indexing cost is worth the measured gain', 'Never', 'Only for small data'], 1, 'Measure first.', 'Cost versus gain.')

K.calc('e', 'Each entity has 4 relations. Facts reached after 1 hop from one entity?', '4', 'One layer.', ['4 relations.', 'One hop.', eq('4')], check=4)
K.calc('e', 'Same graph. New entities at hop 2 if each of the 4 has 4 relations of its own?', '16', 'Multiply.', ['4 &times; 4.', 'Assume no repeats.', eq('16')], check=16)
K.calc('m', 'Branching factor 5, 3 hops. Entities at hop 3 if none repeat?', '125', '5 cubed.', ['5 &times; 5 &times; 5.', 'Grows fast.', eq('125')], check=125)
K.calc('m', '20,000 chunks, extraction costs 0.001 dollars per chunk. Indexing dollars?', '20', 'Multiply.', ['20,000 &times; 0.001.', 'Once.', eq('20 dollars')], check=20)
K.calc('h', 'Full GraphRAG indexing would cost 500 dollars. At 0.1 percent of that, dollars?', '0.5', '0.001 times.', ['500 &times; 0.001.', 'LazyGraphRAG claim.', eq('0.5 dollars')], check=0.5)
K.calc('h', 'Multi hop questions are 15% of 2,000 golden questions. Graph lifts their accuracy from 40% to 70%. Extra correct answers?', '90', 'Count, then gain.', ['300 multi hop questions.', '30 points of 300.', eq('90')], check=90)

K.assign('khop', 'e', 'Neighbours within k hops',
         '<p>Write <code>within(edges, start, k)</code>. <code>edges</code> is a list of <code>(src, rel, dst)</code>. Return a sorted list of every node reachable from <code>start</code> in 1 to k hops, following edges forward, without the start itself.</p>',
         '''
def within(edges, start, k):
    # your code here
    pass
''', [('within([("a", "r", "b"), ("b", "r", "c"), ("c", "r", "d")], "a", 2)', ['b', 'c']), ('within([("a", "r", "b")], "b", 3)', []), ('within([("a", "r", "b"), ("b", "r", "a")], "a", 5)', ['b'])],
         '''
def within(edges, start, k):
    seen, frontier = {start}, {start}
    for _ in range(k):
        frontier = {d for s, r, d in edges if s in frontier and d not in seen}
        seen |= frontier
    return sorted(seen - {start})
''', 'Keep a frontier set and grow it k times.', '<p>Same idea as the recursive SQL query with a hop limit.</p>')
K.assign('relpath', 'm', 'A relation path',
         '<p>Write <code>rel_path(edges, start, goal)</code> that returns the list of relation names along a shortest forward path from start to goal, using breadth first search, or None if there is none. Visit edges in list order.</p>',
         '''
from collections import deque

def rel_path(edges, start, goal):
    # your code here
    pass
''', [('rel_path([("p", "has part", "b"), ("b", "made by", "v")], "p", "v")', ['has part', 'made by']), ('rel_path([("p", "x", "q")], "q", "p")', None), ('rel_path([("a", "r", "b")], "a", "a")', [])],
         '''
from collections import deque

def rel_path(edges, start, goal):
    queue, seen = deque([(start, [])]), {start}
    while queue:
        node, rels = queue.popleft()
        if node == goal:
            return rels
        for s, r, d in edges:
            if s == node and d not in seen:
                seen.add(d)
                queue.append((d, rels + [r]))
    return None
''', 'Store the relations taken so far with each queued node.', '<p>The relations are the explanation you can show beside an answer.</p>')

K.must('Graphs', 'Facts as entity, relation, entity, linked to source chunks for citations.')
K.must('Walks', 'Multi hop answers by walking relations. In PostgreSQL WITH RECURSIVE or Apache AGE. Keep hops few.')
K.must('GraphRAG', 'Microsoft 2024: LLM extraction, Leiden communities, summaries, local and global search.')
K.must('Cheaper variants', 'LazyGraphRAG (Nov 2024) indexing like vector RAG. LightRAG combines graph and vectors.')
K.must('When', 'Add a graph only when the golden set shows multi hop or big picture failures worth the indexing cost.')

T = K.topic(
    slug='rg-graph', topic='rg-graph', step=(2, 'Answers you can trust', 'rg-b2', 'Wire the full pipeline with citations, evaluate it end to end, and add graph based retrieval.', 'Building RAG systems'),
    title='Graph based retrieval', short='GraphRAG', badge='2.3', minutes=45,
    lead='How knowledge graphs answer questions whose facts are spread across pages: extracting triples, walking relations in PostgreSQL, Microsoft GraphRAG with communities and summaries, LazyGraphRAG and LightRAG, and when a graph is worth its cost.',
    desc='GraphRAG, knowledge graph, triples, entity extraction, entity resolution, multi hop retrieval, WITH RECURSIVE, Apache AGE, Leiden communities, community summaries, global search, local search, LazyGraphRAG, LightRAG',
    summary='Triples, graph walks, GraphRAG communities, and lighter variants.',
    keywords=['GraphRAG', 'knowledge graph', 'multi hop', 'LazyGraphRAG', 'LightRAG'],
    recap='<p>Use a graph when answers need facts joined across pages, and measure that it pays for its indexing cost.</p>',
    added='2026-12-07')
