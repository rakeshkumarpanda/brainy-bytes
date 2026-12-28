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
<h3>Buying a bicycle</h3>
<p>You need a bicycle. In the first shop there are city bikes, and it is just around the corner. The second one sells racing bikes for people who train every day. The third delivers to your door and takes care of repairs, for a monthly fee. The fourth sells only frames and wheels, and you put it together yourself.</p>
<p>If you ask in a forum which bicycle is the best, you will get fifty answers, and each is right for the person who wrote it. The question is incomplete. It should be: which bicycle is best for me, if I ride three kilometres to work and have no cellar.</p>
<p>With vector databases it is just like that. There are dozens of them, and all of them do the same core job. They store vectors with an identifier and some additional data, they find the nearest ones to a question, and they can filter. The differences lie in everything around it: who runs them, how large they can become, what else they can do, what they cost and under which licence they are published.</p>
{wwh('The vector database landscape: extensions to databases you have (pgvector, OpenSearch, Elasticsearch, Redis, MongoDB Atlas), dedicated vector databases (Pinecone, Qdrant, Weaviate, Milvus), embedded stores (Chroma, LanceDB) and libraries (FAISS).',
     'Choosing well saves running a second system you did not need, or hitting a scale wall later.',
     'List your needs (where data lives, scale, ops, hybrid search, hosting rules), shortlist two or three, and benchmark them on your own data and filters.')}
<h3>First the needs, then the names</h3>
<p>Most people do it the other way round. They read that a certain database is fast, and then look for reasons why they need it. The animation shows the better order. It starts with all options at 0 points and goes through your needs one by one.</p>
{viz('rgpick')}
<p>The first need was that the data is already in PostgreSQL. Only pgvector gets 2 points for it. The second was a search by words and by meaning together. Here five of the specialised systems are strong, and pgvector can do it with a little more work of your own. The result is pgvector with 3 of 4 points.</p>
<p>Now remove the first need and run it again. The order changes completely. No database has become better or worse by this. Only the question was a different one. This is why a ranking from the internet cannot help you: the author had other needs.</p>
<p>Look at the last sentence of the animation as well. The result is not a decision. It is a shortlist, and after it comes a test with your own data.</p>
''', kw=['vector database landscape', 'choosing a vector database', 'shortlist', 'comparison'])

K.lesson('kinds', 'Four families', f'''
<h3>Four families</h3>
<p>There are so many names that it is hard to keep track. It becomes easier if you sort them into four families.</p>
<p>The first family are the extensions. You already have a database, and it has learned to handle vectors. pgvector for PostgreSQL belongs here. Elasticsearch and OpenSearch, two large systems for text search, also have fields for vectors. Redis, which is mostly used as a fast intermediate store, can do it, and so can MongoDB in its cloud version. The advantage is always the same: there is no second system. The drawback is also always the same: the vectors share the machine with everything else.</p>
<p>The second family are the specialists. Pinecone, Qdrant, Weaviate and Milvus were built only for vectors. They usually have more index types, better filters inside the search and ready-made ways to spread over many machines. In return you have one more system that must be kept up to date, secured and supplied with changes.</p>
<p>The third family live inside your program. Chroma and LanceDB have no server. You install a package, name a folder, and that is it. SQLite does the same for ordinary tables. This is ideal for a notebook, a trial or a program on the computer of a single user. If ten servers are to access the same data at the same time, it becomes difficult.</p>
<p>The fourth family are the libraries. FAISS from Meta contains excellent index algorithms, and nothing else. It does not store texts, it knows no users and it has no backup. If the program ends and you have not saved anything, everything is gone. Many databases use such libraries on the inside. You take them yourself if you do research or build your own system.</p>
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
<h3>What they feel like in use</h3>
<p>The names of the calls differ, but the pattern is always the same. Here is Qdrant, which runs as a server of its own.</p>
{show('qdrant_quick.py', QDRANT_PY, {1: 'The qdrant/qdrant Docker image serves on port 6333.', 5: 'A collection with a vector size and a distance.', 6: 'A point has an id, a vector and a payload.', 7: 'query_points with a payload filter.'}, 'python')}
<p>A collection is what a table is in PostgreSQL. A point is a row. The additional data is called payload. The filter consists of conditions under <code>must</code>, which all have to be true. Whoever has understood pgvector can read this without a manual.</p>
<p>And here is Chroma, which needs no server.</p>
{show('chroma_quick.py', CHROMA_PY, {4: 'Data is saved in a local folder, no server.', 6: 'Chroma can embed the documents with its default model.', 7: 'Query by text with a metadata filter.'}, 'python')}
<p>It is even shorter, since Chroma calls an embedding model by itself if you only give it texts. For a first attempt this is wonderful. But remember which model that is. If you later want to add vectors from another model, the two do not fit together.</p>
<h3>One file can be enough</h3>
<p>Before you look at any of these, consider the simplest possibility of all. With 10,000 chunks and 768 numbers each you have 31 megabytes. That fits into a normal file, which you load when the program starts. A comparison with all of them takes a few milliseconds with NumPy and is exact. No server, no index, no operation. For a handbook of a small company this is not a makeshift solution. It is the right one.</p>
''', kw=['Qdrant', 'Weaviate', 'Milvus', 'Chroma', 'LanceDB', 'FAISS', 'Elasticsearch', 'OpenSearch', 'Redis', 'MongoDB Atlas'])

K.lesson('choose', 'How to choose', f'''
<h3>The questions that decide</h3>
<p>In most cases one of five questions brings the decision.</p>
<p>Where is your data today? If it is in PostgreSQL, begin with pgvector. If your company has run Elasticsearch for years, then use the vectors there. Every copy into a second system has to be kept current, and this work never ends.</p>
<p>How many vectors will there be in two years? Up to about ten million nearly everything works, and you should decide by other points. With a hundred million you have to look at memory and distribution carefully. With a billion there are only a few candidates left.</p>
<p>Who will get up at night if it stands still? If nobody wants to do that, take a service that somebody else runs. For nearly every specialist there is also a paid cloud version.</p>
<p>Where may the data be? Hospitals, banks and public offices often have to keep data in their own building or at least in their own country. This removes some options at once, no matter how good they are.</p>
<p>What do your questions look like? If nearly all have strict filters, then the way the filter works is more important than the speed without a filter. If article numbers and names are often searched for, you need a good word search as well.</p>
<h3>From needs to points</h3>
{run('score')}
<p>The program multiplies the importance of each need by how well an option meets it. For pgvector this is 3 × 2 + 2 × 1 + 1 × 1 = 9. For Pinecone it is 3 × 0 + 2 × 2 + 1 × 2 = 6. The result depends entirely on the weights in the first line. Set &ldquo;no servers&rdquo; to 5 and look at how the order changes.</p>
<p>Such a table does not decide for you. Its benefit is another one: everyone involved has to say openly what is important to them. Often it turns out that two people were arguing about databases, although they actually disagreed about whether the data may leave the company.</p>
<h3>The test</h3>
{steps('A fair selection process', [
    'Write down needs with weights: data location, scale, latency, filters, hybrid search, hosting rules, budget, team skills.',
    'Shortlist two or three options that fit the must haves.',
    'Load the same real data and questions into each.',
    'Measure recall, p95 latency, cost and ingest speed with your real filters on.',
    'Try an outage drill and a restore from backup before you commit.'])}
<p>The third and the fourth step take the most time and are skipped most often. Use your real texts and your real questions, and leave your filters switched on. A database that is the fastest without a filter may be the slowest with your filter.</p>
<p>The fifth step sounds exaggerated and is worth a lot. Switch off the database in the middle of a test. How does your application behave? Then delete everything and restore it from the backup. How long does it take? If you can answer both questions, you will sleep better.</p>
<p>Also calculate what it really costs. For a service it says so on the website. For your own server you have to add the hours of the people who look after it. A free database that needs two hours of attention every week is not free.</p>
{note('Licences change. Check the current licence of every option at the time you choose, and whether the managed service and the open source version have the same features.', 'warn')}
<h3>Three teams, three decisions</h3>
<p>Let us go through three examples, so that the questions become concrete.</p>
<p>The first team works at a school with 900 pupils. It wants to make the rules, forms and newsletters searchable, about 3,000 chunks in total. The website already runs with PostgreSQL. Here there is nothing to consider for long. pgvector is switched on, there is a new column, and exact search without an index is fast enough. The whole decision took ten minutes. A specialist system would mean a second server for a task that takes two milliseconds.</p>
<p>The second team runs an online shop with 6 million products. The texts are in Elasticsearch, because the search by words has been running there for eight years. Two people know this system very well. Customers filter in nearly every search by size, price and brand. Here the vectors go into Elasticsearch as well. Not because it would be the fastest system for vectors, but because the words, the filters and the people are already there. If they had introduced a specialist, they would have to copy 6 million products including every change of price, and would have to join two lists of results from two systems.</p>
<p>The third team builds a service in which companies can search through their recordings of meetings. After one year there are 400 million chunks from 12,000 customers. The team consists of five developers, and none of them wants to look after databases at night. Each question concerns only one customer. Here a managed specialist with one compartment per customer fits well. The team pays more per month than for a server of its own and saves half a position for it.</p>
<p>All three have decided correctly, and all three have chosen something different. In none of the cases was the speed in a comparison chart the reason. The reasons were: what is there already, who takes care of it, and how do the questions look.</p>
''', kw=['selection', 'requirements', 'licence', 'data residency', 'proof of concept', 'trade offs'])

K.lesson('portable', 'Stay portable', f'''
<h3>Do not cement the furniture to the floor</h3>
<p>You rent a flat. You can put the wardrobe against the wall, or you can brick it in. As long as you stay there, both look the same. The difference shows on the day you move.</p>
<p>You will probably change your vector database at some point. Perhaps because it becomes too small, perhaps because the prices change, or because your company buys another system. It is worth preparing for this day, and it costs almost nothing if you do it from the beginning.</p>
<p>The means for it is a small layer in between. Your application never calls Qdrant or pgvector directly. It calls two functions of your own: upsert and search. Behind them there is one single file that knows how the real database is spoken to. If you change the database, you write this one file again.</p>
{run('adapter')}
<p>In the program MemoryStore is such a file. It keeps everything in the memory and compares every vector. For tests this is exactly right: they run without a database and take milliseconds. In operation you put a PgvectorStore in its place, with the same two methods. The rest of the program does not notice.</p>
<p>Look at the output too. Without a filter a and b are the nearest. With the filter for English, b drops out, since it is in Hindi, and c moves up, although it is far away. So even such a tiny implementation shows whether your program handles filters properly.</p>
{ts('vector_store.ts', STORE_TS, {2: 'Two methods are enough for most RAG apps.', 7: 'One implementation per store.', 19: 'The rest of the app only sees VectorStore.'})}
<p>In TypeScript this agreement has a name of its own: interface. It says which methods must exist, and the compiler checks that every implementation has them.</p>
<h3>How small should the layer be</h3>
<p>Do not make it too clever. A layer that tries to cover all the abilities of all databases becomes larger than the application. Two or three methods are enough for nearly every RAG system. If one day you need something special that only one database can do, then use it, but in this one file.</p>
<h3>What you must keep yourself</h3>
<p>The code is only half of it. The other half is the data. Keep the original documents, the pieces and their identifiers in your own main database, and not only in the vector store. Then you can fill a new store at any time. Changing is then a matter of one night: read all pieces, calculate the vectors if necessary, write them, compare the results of a hundred questions, switch over.</p>
<p>Write down the model for each vector. If you change the model, everything has to be calculated again anyway, whatever the database. So the right moment to change the database is often the moment when you change the model.</p>
{see('genai', 'ga-vectordb', 'Generative AI: vector databases', 'The same choice seen from the wider LLM application stack.')}
<p>A common wrong belief is that the choice of the vector database decides about the quality of the answers. It hardly does. All of them find nearly the same neighbours, since they all calculate the same distances. Whether the answers are good is decided by your documents, by how you cut them, by the embedding model and by the re-ranking. If you have a month, spend two days on the database and the rest on these.</p>
''', kw=['portability', 'interface', 'adapter', 'vendor lock in', 're-index', 'model name'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From names to reasons</h3>
<p>At first you learn names. This is necessary in order to join in the conversation, but it does not help you to decide. Then you learn the families, and suddenly forty names become four questions.</p>
<p>A professional can explain in five sentences why their team uses this database, and also under which circumstances they would change it. The second part is the more important one. If you know at which number of vectors or at which cost your decision becomes wrong, you will notice in time.</p>
<p>In large companies something else is added: ten teams want ten different databases. Then it is less about which one is best and more about how many the company can look after.</p>
{ladder(
    '<p>Vector stores keep vectors and find the nearest.</p>',
    '<p>Four families: database extensions, dedicated databases, embedded stores, libraries.</p>',
    '<p>Weighted needs, shortlists, benchmarks on real data, a portable interface.</p>',
    '<p>Licence and residency reviews, total cost of ownership, multi store platforms.</p>')}
{grow('Name four vector stores.', 'Pick one with reasons.', 'Lead a vector store selection for a company.')}
<h3>Three adapters</h3>
<p>In the lab you write the same two methods three times. After the second time you will notice how similar everything is. After the third you will no longer be impressed by any advertisement.</p>
{lab('Three stores, one dataset', 'Load the same 500 chunks into pgvector, Qdrant in Docker and Chroma in a folder. Write one adapter per store with upsert and search. Ask 20 questions and compare top 3 overlap and timing.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>All vector databases store vectors, find the nearest ones and filter. They differ in their operation, their size and their extras. There are extensions for existing databases, specialists, stores inside your program and pure libraries. Begin with your needs, make a short list, and test two of them with your own data. A small layer of your own and the originals in your own database keep the way open for a change.</p>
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
    title='The vector database landscape', short='Vector DB landscape', badge='2.2', minutes=45,
    lead='The four families of vector stores, from database extensions to dedicated databases, embedded stores and libraries, what Qdrant, Weaviate, Milvus, Chroma, LanceDB and FAISS are good at, how to choose fairly, and how to keep your code portable.',
    desc='vector database comparison, Qdrant, Weaviate, Milvus, Zilliz, Chroma, LanceDB, FAISS, Elasticsearch, OpenSearch, Redis vector search, MongoDB Atlas Vector Search, pgvector, Pinecone, how to choose, vendor lock in',
    summary='Vector store families, the main products, a fair selection process and a portable interface.',
    keywords=['vector database', 'Qdrant', 'Weaviate', 'Milvus', 'Chroma'],
    recap='<p>Start from your needs, shortlist two, test them fairly and keep the code portable.</p>',
    added='2026-12-07')
