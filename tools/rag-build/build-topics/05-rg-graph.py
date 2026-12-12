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
{talk('Some questions need facts joined from different places. In which city is the maker of the XJ-4471 battery based? One page says the phone has a Battery B7. Another says VoltCo makes the B7. A third says VoltCo is in Pune. Vector search finds pages that look like the question, but no single page looks like this question. A knowledge graph stores each fact as entity, relation, entity, so a program can walk from the phone to the battery to the maker to the city, and the path itself becomes the evidence. The animation lets you change the question and the number of hops allowed.')}
{wwh('Graph based retrieval stores entities and their relations as a graph and answers by walking relations or by reading summaries of groups of related entities.',
     'Multi hop questions and questions about a whole collection, such as what are the main themes, are hard for chunk search alone.',
     'Extract triples with an LLM, store them in a graph or a table, link them to source chunks, walk relations for multi hop questions, and use community summaries for big picture questions.')}
{viz('rggraph')}
''', kw=['GraphRAG', 'knowledge graph', 'multi hop', 'entities', 'relations', 'triples'])

K.lesson('build', 'From text to a knowledge graph', f'''
{talk('Building the graph means reading every chunk and pulling out entities, such as products, people and companies, and the relations between them. Today a language model usually does this with a prompt that asks for triples in JSON. Two clean up jobs follow. The same thing may appear under several names, such as VoltCo and VoltCo Ltd, so names are merged. And each triple keeps a link to the chunk it came from, so answers can still cite a page. The graph can live in a graph database, in PostgreSQL with the Apache AGE extension for Cypher queries, or in a plain table of edges.')}
{run('extract')}
{pg('Walk the graph with a recursive query', WALK, {1: 'WITH RECURSIVE builds the walk one hop at a time.', 2: 'Start from the entity named in the question.', 4: 'Each round follows every edge out of the nodes found last round.', 6: 'Stop after 3 hops so the walk cannot run forever.'}, setup_sql=EDGES)}
{pglab('Two hops with a self join', 'Using <code>edges</code>, return <b>dst</b> for every company that makes a part of the XJ-4471: follow <code>has part</code> from <code>XJ-4471</code>, then <code>made by</code>. Order by dst.',
       "SELECT dst\nFROM edges\nWHERE src = 'XJ-4471'\nORDER BY dst;",
       "SELECT e2.dst\nFROM edges e1\nJOIN edges e2 ON e2.src = e1.dst\nWHERE e1.src = 'XJ-4471' AND e1.rel = 'has part' AND e2.rel = 'made by'\nORDER BY e2.dst;",
       setup_sql=EDGES, hint='Join edges to itself where the second edge starts at the end of the first.')}
{note('Entity extraction calls the model on every chunk, so indexing a large library this way costs far more than embedding it. Try it on a sample and measure the gain first.', 'warn')}
''', kw=['entity extraction', 'relation extraction', 'entity resolution', 'Apache AGE', 'recursive CTE', 'WITH RECURSIVE', 'graph database'])

K.lesson('ms', 'GraphRAG, LazyGraphRAG and LightRAG', f'''
{talk('Microsoft Research published GraphRAG in 2024. It extracts entities and relations with an LLM, groups tightly linked entities into communities with the Leiden algorithm, and writes a summary for each community. Local search starts from entities in the question and gathers their neighbours and source chunks. Global search answers big picture questions by reading community summaries and combining the partial answers. The catch was indexing cost. In November 2024 Microsoft announced LazyGraphRAG, which postpones LLM work until query time. Microsoft said its indexing cost is the same as vector RAG and 0.1 percent of full GraphRAG. LightRAG, from the University of Hong Kong, is another lighter design that combines graph structure with vector retrieval at two levels, specific entities and broader themes.')}
{run('community')}
{show('graphrag_cli.sh', GRAPHRAG_SH, {2: 'Creates the project folder and settings.', 4: 'The expensive step: an LLM reads every chunk.', 5: 'Global search reads community summaries for big picture questions.', 6: 'Local search starts from the entities in the question.'}, 'bash')}
{versus('Which retrieval for which question', ['Question type', 'Example', 'Good fit'], [
    ['Single fact', 'How long does a refund take?', 'Hybrid search with re-ranking'],
    ['Multi hop', 'Where is the battery maker based?', 'Graph walk, or agentic multi step search'],
    ['Whole collection', 'What do customers complain about most?', 'GraphRAG global search or LazyGraphRAG'],
    ['Exact records', 'Orders shipped last week', 'SQL on the database, not RAG']],
    'Most products need hybrid search first. Add a graph when your golden set shows multi hop or big picture questions failing.')}
''', kw=['Microsoft GraphRAG', 'Leiden', 'community summaries', 'global search', 'local search', 'LazyGraphRAG', 'LightRAG'])

K.lesson('hybrid', 'Graphs and vectors together', f'''
{talk('Graphs and vectors are not rivals. A common pattern finds the entities in a question with vector or keyword search, walks the graph a hop or two from them, and then hands the model both the related facts and the source chunks they came from. The path also explains the answer: phone has part battery, battery made by VoltCo. Keep graph walks short, because every extra hop multiplies the number of facts, and most of them are noise.')}
{run('hops')}
{ts('shortest_path.ts', PATH_TS, {8: 'A queue holds each node with the path that reached it.', 13: 'Follow every relation out of the current node to unseen nodes.', 20: 'Edges have a direction, so the reverse walk finds nothing.'})}
{see('genai', 'ga-advrag', 'Generative AI: advanced RAG', 'GraphRAG next to corrective, self reflective and agentic RAG.')}
''', kw=['graph plus vector', 'entity linking', 'paths as evidence', 'breadth first search', 'hops'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know that some answers need facts from several pages. Intermediate learners store triples and walk them with recursive queries. Professionals combine entity linking, short graph walks and source chunks, and measure whether the graph helps. Experts run GraphRAG style community summaries or lighter variants where big picture questions matter, and keep indexing cost under control.')}
{ladder(
    '<p>Facts can be joined across pages.</p>',
    '<p>Triples, recursive queries and breadth first walks.</p>',
    '<p>Entity linking, graph plus vector retrieval, measured on multi hop questions.</p>',
    '<p>Community summaries, global search, LazyGraphRAG style cost control.</p>')}
{grow('Explain when a graph helps retrieval.', 'Build a small triple store and answer two hop questions.', 'Decide whether a product needs GraphRAG, with numbers.')}
{lab('A graph for your help pages', 'Ask llama3.2 with format json to extract triples from 30 of your lab chunks. Store them in an edges table with a chunk_id column. Write 10 two hop questions and compare graph walk answers with plain hybrid search.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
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
