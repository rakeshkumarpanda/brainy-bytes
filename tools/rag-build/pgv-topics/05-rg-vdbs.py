# pgvector and vector databases 4.2: the vector database landscape. Checked against each project's own site and
# repository (licences and languages): Qdrant (Rust, Apache 2.0, payload indexes, filterable HNSW, sparse vectors),
# Weaviate (Go, BSD 3-Clause, hybrid search with BM25 and vectors, modules), Milvus (Go and C++, Apache 2.0, LF AI and
# Data Foundation, Milvus Lite, many index types including DiskANN), Zilliz Cloud (managed Milvus), Chroma (Apache 2.0,
# embedded and client server), LanceDB (Apache 2.0, Lance columnar format, embedded), FAISS (Meta, MIT, a library not a
# database), Elasticsearch (dense_vector with HNSW kNN search), OpenSearch (Apache 2.0, k-NN plugin), Redis (vector
# search in the Redis Query Engine), MongoDB Atlas Vector Search ($vectorSearch stage), and the pgvector README.
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup, stack

chapter('rg-vdbs')
K = Kit()

K.code('adapter', r'''
# One small interface in front of any vector store makes switching stores a one file change
class MemoryStore:
    def __init__(self):
        self.rows = {}
    def upsert(self, items):
        for i, vec, meta in items:
            self.rows[i] = (vec, meta)
    def search(self, vec, k, where=None):
        def cos(a, b):
            dot = sum(x * y for x, y in zip(a, b))
            na = sum(x * x for x in a) ** 0.5
            nb = sum(x * x for x in b) ** 0.5
            return dot / (na * nb)
        hits = [(cos(vec, v), i) for i, (v, m) in self.rows.items() if not where or all(m.get(f) == x for f, x in where.items())]
        return [i for _, i in sorted(hits, reverse=True)[:k]]

store = MemoryStore()            # swap for a PgvectorStore, QdrantStore or PineconeStore with the same methods
store.upsert([("a", [1, 0], {"lang": "en"}), ("b", [0.9, 0.2], {"lang": "hi"}), ("c", [0, 1], {"lang": "en"})])
print(store.search([1, 0.1], k=2))
print(store.search([1, 0.1], k=2, where={"lang": "en"}))
''')

K.code('score', r'''
# Turn a requirement list into a weighted shortlist (weights are yours, scores are rough rules of thumb)
needs = {"already on postgres": 3, "hybrid search": 2, "no servers": 1}
fit = {
    "pgvector": {"already on postgres": 2, "hybrid search": 1, "no servers": 1},
    "Pinecone": {"already on postgres": 0, "hybrid search": 2, "no servers": 2},
    "Qdrant":   {"already on postgres": 0, "hybrid search": 2, "no servers": 1},
}
ranked = sorted(fit, key=lambda o: -sum(w * fit[o][n] for n, w in needs.items()))
for o in ranked:
    print(f"{o:9s} {sum(w * fit[o][n] for n, w in needs.items())} points")
''')

STORE_TS = '''// The same idea in TypeScript: code against an interface, not a vendor
interface VectorStore {
  upsert(items: { id: string; vector: number[]; meta: Record<string, string> }[]): void;
  search(vector: number[], k: number): string[];
}

class ArrayStore implements VectorStore {
  private rows: { id: string; vector: number[] }[] = [];
  upsert(items: { id: string; vector: number[]; meta: Record<string, string> }[]): void {
    for (const it of items) this.rows = this.rows.filter((r) => r.id !== it.id).concat({ id: it.id, vector: it.vector });
  }
  search(v: number[], k: number): string[] {
    const d = (a: number[]) => Math.hypot(...a.map((x, i) => x - v[i]));
    return [...this.rows].sort((a, b) => d(a.vector) - d(b.vector)).slice(0, k).map((r) => r.id);
  }
}

const store: VectorStore = new ArrayStore();
store.upsert([{ id: "a", vector: [1, 0], meta: {} }, { id: "b", vector: [0, 1], meta: {} }]);
console.log(store.search([0.9, 0.2], 1));'''

QDRANT_PY = '''# uv add qdrant-client     docker run -p 6333:6333 qdrant/qdrant
from qdrant_client import QdrantClient, models

client = QdrantClient(url="http://localhost:6333")
client.create_collection("chunks", vectors_config=models.VectorParams(size=768, distance=models.Distance.COSINE))
client.upsert("chunks", points=[models.PointStruct(id=1, vector=embed("Refunds take 7 days."), payload={"lang": "en"})])
hits = client.query_points("chunks", query=embed("how long do refunds take?"), limit=3,
                           query_filter=models.Filter(must=[models.FieldCondition(key="lang", match=models.MatchValue(value="en"))]))'''

CHROMA_PY = '''# uv add chromadb     runs inside your Python process, data saved in a folder
import chromadb

client = chromadb.PersistentClient(path="./chroma")
col = client.get_or_create_collection("chunks")
col.add(ids=["1", "2"], documents=["Refunds take 7 days.", "Orders ship in 2 days."], metadatas=[{"lang": "en"}, {"lang": "en"}])
print(col.query(query_texts=["how long do refunds take?"], n_results=1, where={"lang": "en"}))'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Many shops sell the same thing', f'''
{talk('Every vector store does the same core job: keep vectors with an id and some metadata, find the nearest ones to a question, and filter. They differ in who runs them, how they scale, which extras they bundle, what licence they use and which language they are written in. Think of buying a bicycle. Every shop sells two wheels and pedals, but one is near your house, one delivers, and one sells racing bikes. The animation scores options against your own needs to build a shortlist.')}
{wwh('The vector database landscape: extensions to databases you have (pgvector, OpenSearch, Elasticsearch, Redis, MongoDB Atlas), dedicated vector databases (Pinecone, Qdrant, Weaviate, Milvus), embedded stores (Chroma, LanceDB) and libraries (FAISS).',
     'Choosing well saves running a second system you did not need, or hitting a scale wall later.',
     'List your needs (where data lives, scale, ops, hybrid search, hosting rules), shortlist two or three, and benchmark them on your own data and filters.')}
{viz('rgpick')}
''', kw=['vector database landscape', 'choosing a vector database', 'shortlist', 'comparison'])

K.lesson('kinds', 'Four families', f'''
{talk('The first family adds vectors to a database you may already run: pgvector for PostgreSQL, the dense_vector field and kNN search in Elasticsearch, the k-NN plugin in OpenSearch, vector search in Redis and $vectorSearch in MongoDB Atlas. The second family is databases built only for vectors: Pinecone, Qdrant, Weaviate and Milvus. The third runs inside your program with no server, like SQLite does for tables: Chroma and LanceDB. The fourth is libraries such as FAISS from Meta, which give you fast index code but no storage, filters or server at all.')}
{stack([
    ['pgvector', 'Vectors in PostgreSQL with SQL, joins and transactions', 'Your data is already in PostgreSQL'],
    ['Elasticsearch, OpenSearch', 'Search engines with dense vector fields, HNSW and strong BM25', 'You already run search on them'],
    ['Redis, MongoDB Atlas', 'Vector search inside a cache or document database', 'Your app already lives there'],
    ['Pinecone', 'Managed serverless vector database', 'No servers to run'],
    ['Qdrant', 'Open source (Apache 2.0, Rust), payload filters, sparse vectors', 'Self hosted or cloud, heavy filtering'],
    ['Weaviate', 'Open source (BSD 3-Clause, Go), built in hybrid search and modules', 'Hybrid search with an object model'],
    ['Milvus, Zilliz Cloud', 'Open source (Apache 2.0), many index types, very large scale', 'Billions of vectors'],
    ['Chroma, LanceDB', 'Embedded stores inside your process', 'Notebooks, prototypes, desktop apps'],
    ['FAISS', 'A library of index algorithms (MIT)', 'Research and custom systems']])}
{show('qdrant_quick.py', QDRANT_PY, {1: 'The qdrant/qdrant Docker image serves on port 6333.', 5: 'A collection with a vector size and a distance.', 6: 'A point has an id, a vector and a payload.', 7: 'query_points with a payload filter.'}, 'python')}
{show('chroma_quick.py', CHROMA_PY, {4: 'Data is saved in a local folder, no server.', 6: 'Chroma can embed the documents with its default model.', 7: 'Query by text with a metadata filter.'}, 'python')}
''', kw=['Qdrant', 'Weaviate', 'Milvus', 'Chroma', 'LanceDB', 'FAISS', 'Elasticsearch', 'OpenSearch', 'Redis', 'MongoDB Atlas'])

K.lesson('choose', 'How to choose', f'''
{talk('Start from where your data lives. If it is already in PostgreSQL, pgvector avoids a second system and lets you join vectors with everything else. If nobody on the team wants to run servers, a managed service such as Pinecone, or the cloud versions of Qdrant, Weaviate and Milvus, makes sense. If you need hundreds of millions of vectors with heavy writes, look at systems built for that scale. Check licences and where the data may be stored, because some companies must keep data on their own machines or inside one country. Then test the top two on your data, your filters and your traffic.')}
{steps('A fair selection process', [
    'Write down needs with weights: data location, scale, latency, filters, hybrid search, hosting rules, budget, team skills.',
    'Shortlist two or three options that fit the must haves.',
    'Load the same real data and questions into each.',
    'Measure recall, p95 latency, cost and ingest speed with your real filters on.',
    'Try an outage drill and a restore from backup before you commit.'])}
{run('score')}
{note('Licences change. Check the current licence of every option at the time you choose, and whether the managed service and the open source version have the same features.', 'warn')}
''', kw=['selection', 'requirements', 'licence', 'data residency', 'proof of concept', 'trade offs'])

K.lesson('portable', 'Stay portable', f'''
{talk('Whatever you choose, keep the choice easy to change. Put the vector store behind a small interface in your code with two methods, upsert and search, and keep your source documents and their ids in your own primary database. Then a later move to another store is mostly a re-index job, not a rewrite. Store the name of the embedding model with every vector, because a model change means re-embedding everything, in any store.')}
{run('adapter')}
{ts('vector_store.ts', STORE_TS, {2: 'Two methods are enough for most RAG apps.', 7: 'One implementation per store.', 19: 'The rest of the app only sees VectorStore.'})}
{see('genai', 'ga-vectordb', 'Generative AI: vector databases', 'The same choice seen from the wider LLM application stack.')}
''', kw=['portability', 'interface', 'adapter', 'vendor lock in', 're-index', 'model name'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners know that several vector stores exist. Intermediate learners can name the families and when each fits. Professionals run fair bake offs and keep the code portable. Experts weigh licences, hosting rules, total cost and long term operations across many teams.')}
{ladder(
    '<p>Vector stores keep vectors and find the nearest.</p>',
    '<p>Four families: database extensions, dedicated databases, embedded stores, libraries.</p>',
    '<p>Weighted needs, shortlists, benchmarks on real data, a portable interface.</p>',
    '<p>Licence and residency reviews, total cost of ownership, multi store platforms.</p>')}
{grow('Name four vector stores.', 'Pick one with reasons.', 'Lead a vector store selection for a company.')}
{lab('Three stores, one dataset', 'Load the same 500 chunks into pgvector, Qdrant in Docker and Chroma in a folder. Write one adapter per store with upsert and search. Ask 20 questions and compare top 3 overlap and timing.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Same core job</b>: store vectors with ids and metadata, find the nearest, filter.',
    '<b>Families</b>: database extensions, dedicated vector databases, embedded stores, libraries.',
    '<b>Choose</b> from where data lives, scale, ops, hybrid needs, hosting rules and licence.',
    '<b>Test</b> the top two on your own data and filters.',
    '<b>Stay portable</b>: a small interface, source data in your own database, model name stored.'],
    'pgvector and vector databases 4.3: scaling vector search.')}
{files('Two tasks: weighted scoring of options, and an in memory store with upsert and search.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Which of these is a library, not a database?', ['Qdrant', 'FAISS', 'Pinecone', 'Milvus'], 1, 'No server or storage.', 'From Meta.')
K.quiz('e', 'Which runs inside your Python process with no server?', ['Chroma', 'Pinecone', 'Elasticsearch', 'Redis'], 0, 'Embedded.', 'LanceDB too.')
K.quiz('e', 'Your data is all in PostgreSQL. A natural first choice?', ['Milvus', 'pgvector', 'FAISS', 'A spreadsheet'], 1, 'No second system.', 'Joins and transactions.')
K.quiz('m', 'Qdrant is written in', ['Go', 'Rust', 'Java', 'Python'], 1, 'Systems language.', 'Apache 2.0 licence.')
K.quiz('m', 'Milvus is hosted by which foundation?', ['Apache', 'LF AI and Data', 'CNCF', 'Python'], 1, 'Linux Foundation.', 'Zilliz Cloud is managed Milvus.')
K.quiz('m', 'Why keep source documents in your own database?', ['Speed', 'So moving vector stores is a re-index, not data loss', 'Licences', 'Style'], 1, 'Portability.', 'The store holds a copy.')
K.quiz('m', 'MongoDB Atlas vector search uses which stage?', ['$match', '$vectorSearch', '$lookup', '$knn'], 1, 'Aggregation pipeline.', 'Atlas only.')
K.quiz('h', 'What must happen in any store when you change embedding models?', ['Nothing', 'Re-embed and re-index every vector', 'Change the metric only', 'Restart'], 1, 'Different spaces.', 'Store the model name per vector.')
K.quiz('h', 'A bake off compares stores. Which is unfair?', ['Same data and questions', 'Defaults on one store and tuned settings on another', 'Same filters', 'Same hardware'], 1, 'Like with like.', 'Tune both or neither.')
K.quiz('h', 'A bank must keep data on its own machines. Which option needs extra checking?', ['Self hosted pgvector', 'A managed cloud only service', 'Self hosted Qdrant', 'FAISS on their servers'], 1, 'Hosting rules.', 'Check regions and private deployment options.')
K.quiz('x', 'Interview: argue for pgvector over a dedicated vector database for a 5 million chunk RAG app.', ['It is newer', 'Data and permissions already in PostgreSQL, joins and transactions, one system to back up and secure, HNSW handles 5 million well, and the team knows SQL. Revisit at much larger scale or very high write rates', 'It is always faster', 'No reason'], 1, 'Fit and ops.', 'Name when you would switch.')

K.calc('e', 'Weights 3, 2, 1 and scores 2, 1, 1. Total?', '9', 'Sum of products.', ['3 &times; 2 = 6.', '2 &times; 1 = 2, 1 &times; 1 = 1.', eq('9')], check=9)
K.calc('e', 'Scores 0, 2, 2 with the same weights. Total?', '6', 'Sum of products.', ['3 &times; 0 = 0.', '2 &times; 2 = 4, 1 &times; 2 = 2.', eq('6')], check=6)
K.calc('m', '6 needs, 2 points max each. Max score?', '12', 'Multiply.', ['6 needs.', '2 each.', eq('12')], check=12)
K.calc('m', 'Re-embed 5,000,000 chunks at 2,000 per second. Hours? 2 decimals.', '0.69', 'Divide.', ['5,000,000 / 2,000 = 2,500 s.', '2,500 / 3,600.', eq('0.69 hours')], check=round(2500 / 3600, 2), tol=0.005)
K.calc('h', 'Embedding cost at 0.02 dollars per million tokens, 5,000,000 chunks of 300 tokens. Dollars?', '30', 'Tokens / 1M &times; price.', ['1,500,000,000 tokens.', '1,500 million.', eq('1,500 &times; 0.02 = 30 dollars')], check=30)
K.calc('h', 'Two stores, each 4 GiB RAM per million vectors. RAM for 12 million in one store?', '48', 'Multiply.', ['12 million.', '4 GiB each million.', eq('48 GiB')], check=48)

K.assign('weighted', 'e', 'Weighted shortlist',
         '<p>Write <code>shortlist(needs, fit)</code>. needs maps a need to its weight. fit maps an option to a dict of need scores. Return the options sorted by total weighted score, highest first, ties by name.</p>',
         '''
def shortlist(needs, fit):
    # your code here
    pass
''', [('shortlist({"a": 2, "b": 1}, {"X": {"a": 2, "b": 0}, "Y": {"a": 1, "b": 2}})', ['X', 'Y']), ('shortlist({"a": 1}, {"P": {"a": 1}, "M": {"a": 1}})', ['M', 'P'])],
         '''
def shortlist(needs, fit):
    total = {o: sum(w * fit[o].get(n, 0) for n, w in needs.items()) for o in fit}
    return sorted(total, key=lambda o: (-total[o], o))
''', 'Compute a total per option, then sort by minus total and name.', '<p>Write the weights before you look at the options.</p>')
K.assign('memstore', 'm', 'A tiny vector store',
         '<p>Write a class <code>Store</code> with <code>upsert(id, vec)</code> (replace if the id exists) and <code>search(vec, k)</code> returning the ids of the k nearest by Euclidean distance (math.dist), ties by id. Then <code>demo()</code> returns the result of the calls in the test.</p>',
         '''
import math

class Store:
    def __init__(self):
        self.rows = {}
    # your code here

def demo():
    s = Store()
    s.upsert("a", [0, 0]); s.upsert("b", [5, 5]); s.upsert("a", [9, 9])
    return s.search([8, 8], 2)
''', [('demo()', ['a', 'b'])],
         '''
import math

class Store:
    def __init__(self):
        self.rows = {}
    def upsert(self, id, vec):
        self.rows[id] = vec
    def search(self, vec, k):
        return sorted(self.rows, key=lambda i: (math.dist(self.rows[i], vec), i))[:k]

def demo():
    s = Store()
    s.upsert("a", [0, 0]); s.upsert("b", [5, 5]); s.upsert("a", [9, 9])
    return s.search([8, 8], 2)
''', 'A dict keeps one vector per id, so upsert is just assignment.', '<p>Every real store adds indexes, filters and persistence on top of this.</p>')

K.must('Families', 'Extensions (pgvector, Elasticsearch, OpenSearch, Redis, MongoDB Atlas), dedicated (Pinecone, Qdrant, Weaviate, Milvus), embedded (Chroma, LanceDB), libraries (FAISS).')
K.must('Open source', 'Qdrant Rust Apache 2.0, Weaviate Go BSD 3-Clause, Milvus Apache 2.0 under LF AI and Data, FAISS MIT. Check licences when you choose.')
K.must('Choose', 'Start from where data lives, then scale, ops, hybrid needs, hosting rules, cost, team skills.')
K.must('Test', 'Same data, questions, filters and tuning for each finalist. Measure recall, p95, cost, ingest.')
K.must('Portable', 'A small upsert and search interface, sources in your own database, model name per vector.')

T = K.topic(
    slug='rg-vdbs', topic='rg-vdbs', step=(2, 'Vector databases', 'rg-p2', 'Pinecone, the wider vector database landscape, and scaling vector search.', 'pgvector and vector databases'),
    title='The vector database landscape', short='Vector DB landscape', badge='4.2', minutes=45,
    lead='The four families of vector stores, from database extensions to dedicated databases, embedded stores and libraries, what Qdrant, Weaviate, Milvus, Chroma, LanceDB and FAISS are good at, how to choose fairly, and how to keep your code portable.',
    desc='vector database comparison, Qdrant, Weaviate, Milvus, Zilliz, Chroma, LanceDB, FAISS, Elasticsearch, OpenSearch, Redis vector search, MongoDB Atlas Vector Search, pgvector, Pinecone, how to choose, vendor lock in',
    summary='Vector store families, the main products, a fair selection process and a portable interface.',
    keywords=['vector database', 'Qdrant', 'Weaviate', 'Milvus', 'Chroma'],
    recap='<p>Start from your needs, shortlist two, test them fairly and keep the code portable.</p>',
    added='2026-12-07')
