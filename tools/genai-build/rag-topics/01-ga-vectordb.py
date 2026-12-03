# RAG 1.1: embeddings and vector databases. Checked against Malkov and Yashunin 2016 (HNSW), Jegou, Douze and Schmid
# 2011 (product quantization), Johnson, Douze and Jegou 2017 (FAISS, billion scale similarity search on GPUs), the
# FAISS wiki (IndexFlat, IndexIVFFlat, nprobe), Muennighoff et al. 2022 (MTEB benchmark), the sentence-transformers
# documentation (all-MiniLM-L6-v2, 384 dimensions), OpenAI's embedding model page (text-embedding-3-small 1536,
# text-embedding-3-large 3072 dimensions), Anthropic's embeddings guide (Claude has no embedding model, Voyage AI is
# suggested), the Chroma documentation (default all-MiniLM-L6-v2 embedding function, PersistentClient) and the pgvector
# README (vector type, operators <-> and <=>, HNSW and IVFFlat indexes).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from gakit import see, api, lab, setup, stack

chapter('ga-vectordb')
K = Kit()

K.code('exact', r'''
# Exact (brute force) vector search: compare the query with every stored vector
import math

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

store = {                       # tiny made up 4 number embeddings
    "refund policy":     [0.9, 0.1, 0.0, 0.2],
    "shipping times":    [0.1, 0.9, 0.1, 0.0],
    "return a product":  [0.8, 0.2, 0.1, 0.3],
    "office address":    [0.0, 0.1, 0.9, 0.1],
}
query = [0.85, 0.15, 0.05, 0.25]          # "how do I get my money back?"

scores = sorted(((cosine(query, v), name) for name, v in store.items()), reverse=True)
for s, name in scores:
    print(f"{s:.3f}  {name}")
print("top 2:", [name for _, name in scores[:2]])
''')

K.code('norm', r'''
# Normalise vectors to length 1 once, and cosine similarity becomes a plain dot product (faster)
import math

def normalise(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]

a, b = [3.0, 4.0], [6.0, 8.0]           # same direction, different lengths
na, nb = normalise(a), normalise(b)
print("normalised a:", na, " length", round(math.sqrt(sum(x * x for x in na)), 6))
print("dot of normalised vectors:", round(sum(x * y for x, y in zip(na, nb)), 6), "= cosine similarity")
print("euclidean distance between them:", round(math.dist(na, nb), 6))
''')

K.code('memory', r'''
# How much memory does a vector index need? float32 = 4 bytes per number
def gb(n_vectors, dims, bytes_per_number=4):
    return n_vectors * dims * bytes_per_number / 1e9

for n, d in [(100_000, 384), (1_000_000, 768), (10_000_000, 1536)]:
    print(f"{n:>10,} vectors x {d:4d} dims = {gb(n, d):7.2f} GB as float32,"
          f" {gb(n, d, 1):6.2f} GB as int8")
print("Product quantization can store a 768 number vector in about 96 bytes (32 times smaller).")
''')

ST = '''from sentence_transformers import SentenceTransformer

model = SentenceTransformer("all-MiniLM-L6-v2")       # small, free, runs on a laptop
docs = ["Refunds take 5 working days.", "We ship to all states in India.", "Our office is in Pune."]
vectors = model.encode(docs, normalize_embeddings=True)
query = model.encode(["How long until I get my money back?"], normalize_embeddings=True)
scores = vectors @ query.T                              # dot product = cosine for unit vectors
print(vectors.shape)                                     # (3, 384)
print(docs[scores.argmax()])'''

CHROMA = '''import chromadb

client = chromadb.PersistentClient(path="./handbook_db")    # saved on disk
col = client.get_or_create_collection("handbook")
col.add(
    ids=["p1", "p2", "p3"],
    documents=["The library opens at 8 am on weekdays.",
               "Students can borrow 3 books for 14 days.",
               "A late book costs 2 rupees per day."],
    metadatas=[{"section": "hours"}, {"section": "loans"}, {"section": "fines"}],
)
res = col.query(query_texts=["How many books can I take home?"], n_results=2)
print(res["documents"][0])
res = col.query(query_texts=["late fee"], n_results=1, where={"section": "fines"})
print(res["documents"][0])'''

PGV = '''-- PostgreSQL with the pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE chunks (
  id        bigserial PRIMARY KEY,
  body      text,
  embedding vector(384)
);
CREATE INDEX ON chunks USING hnsw (embedding vector_cosine_ops);

-- <=> is cosine distance, <-> is euclidean distance. Smaller means closer.
SELECT body FROM chunks
ORDER BY embedding <=> $1          -- $1 is the query vector from your app
LIMIT 5;'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'Search by meaning: embeddings and vector databases', f'''
{talk('A normal search box matches words. Ask for “money back” and it may miss a page titled “refund policy”, because no word is shared. An embedding model turns any text into a list of numbers, a vector, so that texts with similar meaning get similar vectors. Foundations 1.3 showed how. A vector database stores millions of these vectors and quickly finds the ones closest to a question’s vector. That is semantic search, and it is the memory behind retrieval augmented generation, the subject of this whole section.')}
{wwh('A vector database stores embedding vectors with their text and metadata, and finds the nearest vectors to a query vector very fast.',
     'LLMs do not know your private or recent documents. Finding the right passages by meaning is the first step to answering from them.',
     'Embed each chunk of your documents once and store it. At question time embed the question, find the nearest vectors, and return their text.')}
{scene('a librarian who knows topics', '<p>Ask a good librarian for “books about getting a refund” and they also hand you one called “Consumer rights”. They match the idea, not the words. Embeddings let a computer do the same across millions of pages.</p>')}
{see('genai', 'ga-embed', 'Embeddings in Foundations 1.3', 'How vectors capture meaning and how cosine similarity works.')}
''', kw=['vector database', 'semantic search', 'embeddings', 'vectors', 'nearest neighbour', 'meaning'])

K.lesson('models', 'Embedding models and similarity', f'''
{talk('You choose an embedding model once and must use the same one for documents and questions, because each model has its own map of meaning. Models differ in size, number of dimensions, languages and price. The MTEB benchmark, from Muennighoff and colleagues in 2022, compares them on many retrieval tasks and has a public leaderboard. Small open models such as all-MiniLM-L6-v2 give 384 numbers per text and run on a laptop. OpenAI’s text-embedding-3-small gives 1,536 and text-embedding-3-large gives 3,072. Claude does not offer its own embedding model, and Anthropic’s guide points to Voyage AI. Most systems normalise vectors to length 1, so cosine similarity becomes a simple dot product.')}
{table(['Model', 'Dimensions', 'Where it runs', 'Note'], [
    ['all-MiniLM-L6-v2', '384', 'Your computer (sentence-transformers)', 'Free, fast, English focused'],
    ['BGE and E5 families', '384 to 1,024', 'Your computer or server', 'Strong open models, several languages'],
    ['text-embedding-3-small', '1,536', 'OpenAI API', 'Cheap hosted option'],
    ['text-embedding-3-large', '3,072', 'OpenAI API', 'Higher quality, more storage'],
    ['Voyage AI models', 'varies', 'Voyage API', 'Suggested in Anthropic’s docs']])}
{run('norm')}
{api('embed_local.py', ST, {3: 'Downloads a small model the first time.', 5: 'normalize_embeddings makes every vector length 1.', 7: 'A matrix product scores the question against all documents.', 8: 'Each text became 384 numbers.'})}
{note('Never mix embedding models. If you change model, re-embed every document, otherwise the numbers mean different things.', 'warn')}
''', kw=['embedding model', 'MTEB', 'dimensions', 'all-MiniLM-L6-v2', 'sentence-transformers', 'text-embedding-3', 'Voyage AI', 'normalisation', 'dot product'])

K.lesson('exact', 'Exact search, and why it gets slow', f'''
{talk('The simplest search compares the question with every stored vector and keeps the best few. It is always right, and for a few thousand chunks it is fast enough. But with ten million chunks of 1,536 numbers each, every question needs fifteen billion multiplications. That is too slow for a chat app. The program does exact search on four tiny vectors so you can follow each score.')}
{run('exact')}
{fx('Work for exact search', 'operations per query &asymp; number of vectors &times; dimensions', 'Ten million vectors of 1,536 dimensions need about 15 billion multiply and add steps for one query.', key=True)}
''', kw=['exact search', 'brute force', 'flat index', 'top k', 'complexity'])

K.lesson('ann', 'Approximate search: IVF and HNSW', f'''
{talk('Vector databases trade a tiny bit of accuracy for a huge gain in speed. This is approximate nearest neighbour search, or ANN. One method, IVF, groups vectors into clusters ahead of time and searches only the clusters nearest the question. The setting nprobe says how many clusters to search: more clusters, better recall, slower search. The most popular method today is HNSW, from Malkov and Yashunin. It links every vector to a few close neighbours in a graph with several layers, like a map with motorways on top and small streets below. A search starts on the top layer, hops towards the question, then drops down a layer and repeats. Play the animation and watch recall change with nprobe.')}
{viz('gaivf')}
{deep('HNSW and product quantization in a little more depth', '<p>HNSW keeps a few long links on sparse upper layers and many short links on the bottom layer, which holds every vector. Greedy search on each layer moves to whichever neighbour is closer to the query, so a search touches only a few hundred vectors out of millions. Two settings matter: M, the links per vector (more links, better recall, more memory) and ef, how many candidates a search keeps (higher ef, better recall, slower). Product quantization, from Jégou and colleagues in 2011, splits each vector into pieces and replaces each piece with the id of its nearest code word. A 768 number vector can shrink to around 96 bytes, so billions of vectors fit in memory. FAISS, Meta’s library from 2017, implements all of these.</p>')}
{versus('Index types', ['', 'Flat (exact)', 'IVF', 'HNSW'], [
    ['Recall', '100%', 'Tunable with nprobe', 'Tunable with ef, usually very high'],
    ['Speed', 'Slow at scale', 'Fast', 'Very fast'],
    ['Memory', 'Vectors only', 'Vectors plus centroids', 'Vectors plus graph links'],
    ['Updates', 'Easy', 'Needs retraining when data shifts', 'Inserts are easy, deletes are harder']],
    'Flat for small sets, HNSW for most apps, IVF with quantization for billions.')}
''', kw=['approximate nearest neighbour', 'ANN', 'IVF', 'nprobe', 'HNSW', 'graph index', 'product quantization', 'FAISS', 'recall'])

K.lesson('tools', 'Vector databases you can use', f'''
{talk('Many tools can store vectors. Chroma is easy for learning and small apps, and runs inside Python. Qdrant, Weaviate and Milvus are open source databases built for vectors at scale. Pinecone is a fully managed cloud service. If you already run PostgreSQL, the pgvector extension adds a vector column type and HNSW indexes, so your vectors live next to your normal tables. Search engines such as Elasticsearch and OpenSearch also do vector search alongside keyword search. Besides the vector, every good store keeps metadata such as the source file, page, date and owner, so you can filter results and show citations.')}
{stack([
    ['Chroma', 'Simple embedded vector store for Python and JavaScript', 'Learning, prototypes, small apps'],
    ['FAISS', 'A library of fast index types, not a full database', 'Custom search inside your own service'],
    ['pgvector', 'Vector type and indexes inside PostgreSQL', 'You already use Postgres'],
    ['Qdrant, Weaviate, Milvus', 'Open source vector databases with filtering and scaling', 'Self hosted production systems'],
    ['Pinecone', 'Managed cloud vector database', 'No servers to run'],
    ['Elasticsearch, OpenSearch', 'Search engines with keyword and vector search', 'Hybrid search on existing search stacks']])}
{setup('Try Chroma on your laptop', [
    ['Create a project', '<code>python -m venv .venv</code> then activate it.'],
    ['Install', '<code>pip install chromadb</code>. Its default embedding model is all-MiniLM-L6-v2, downloaded on first use.'],
    ['Run', 'Save the code below as handbook.py and run <code>python handbook.py</code>.'],
    ['Look', 'A handbook_db folder appears. Your vectors survive restarts.']])}
{api('handbook.py', CHROMA, {3: 'PersistentClient saves the data in a folder.', 5: 'Chroma embeds the documents for you.', 11: 'Metadata travels with each chunk.', 13: 'Ask by meaning: no word “borrow” in the question.', 15: 'A where filter narrows the search by metadata.'})}
{api('pgvector.sql', PGV, {2: 'Turn on the extension once per database.', 6: 'A column of 384 number vectors.', 8: 'An HNSW index for cosine distance.', 12: 'Order by distance to the query and take 5.'}, lang='sql')}
''', kw=['Chroma', 'FAISS', 'pgvector', 'Qdrant', 'Weaviate', 'Milvus', 'Pinecone', 'Elasticsearch', 'metadata', 'filtering'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('A beginner embeds a few documents and finds the nearest one. A student picks an embedding model on purpose, normalises vectors, and uses a vector store with metadata filters. A professional chooses and tunes the index, plans memory, and keeps embeddings in sync with changing documents. An expert works at billions of vectors with quantization, sharding and replicas, and measures recall against latency.')}
{ladder(
    '<p>Text becomes a vector. Close vectors mean similar meaning. Store them and ask by meaning.</p>',
    '<p>Choose a model from MTEB, normalise, use Chroma or pgvector, add metadata and filters.</p>',
    '<p>HNSW settings M and ef, IVF nprobe, memory planning, re-embedding on model change, deletes and updates.</p>',
    '<p>Product quantization, GPU search with FAISS, sharding and replicas, recall against latency curves at billions of vectors.</p>')}
{grow('Search by meaning.', 'Run a vector store with metadata.', 'Design and tune vector search at scale.')}
{run('memory')}
{lab('Your own notes search', 'Copy 20 paragraphs from your class notes or a favourite website into a list. Store them in Chroma with the page title as metadata. Ask five questions in your own words and write down whether the top result was the right paragraph. Then try a question that uses none of the words in the paragraph and see if it still works.')}
''', kw=['beginner', 'expert', 'sharding', 'quantization', 'latency'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Vector database</b>: stores embeddings with text and metadata, finds nearest vectors fast.',
    '<b>Embedding model</b>: same one for documents and questions. Compare on MTEB. Normalise so cosine is a dot product.',
    '<b>Exact search</b> costs vectors &times; dimensions per query. Fine for small sets.',
    '<b>ANN</b>: IVF searches nprobe clusters. HNSW hops through a layered graph. PQ compresses vectors.',
    '<b>Tools</b>: Chroma, FAISS, pgvector, Qdrant, Weaviate, Milvus, Pinecone, Elasticsearch.'],
    'RAG 1.2: the full RAG pipeline from question to cited answer.')}
{files('Two tasks: exact top k search with cosine, and recall of an approximate search.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does an embedding model produce?', ['An image', 'A list of numbers (a vector) for a text', 'A summary', 'A password'], 1, 'Numbers.', 'Similar meanings give similar vectors.')
K.quiz('e', 'Semantic search finds documents by', ['Exact word match only', 'Similar meaning', 'File size', 'Date only'], 1, 'Meaning.', 'Vectors close together share meaning.')
K.quiz('e', 'Which is a vector extension for PostgreSQL?', ['pgvector', 'pandas', 'pytest', 'pip'], 0, 'pg.', 'It adds a vector column type and indexes.')
K.quiz('m', 'You embedded documents with model A. Questions must be embedded with', ['Any model', 'The same model A', 'A bigger model', 'No model'], 1, 'Same map.', 'Different models make incompatible vectors.')
K.quiz('m', 'After normalising vectors to length 1, cosine similarity equals', ['Euclidean distance', 'The dot product', 'Zero', 'The vector length'], 1, 'Unit vectors.', 'Dividing by lengths of 1 changes nothing.')
K.quiz('m', 'In an IVF index, raising nprobe', ['Lowers recall', 'Searches more clusters, raising recall and time', 'Deletes vectors', 'Changes the model'], 1, 'More clusters.', 'Recall against speed.')
K.quiz('m', 'What is HNSW?', ['A file format', 'A layered graph index for approximate nearest neighbour search', 'An embedding model', 'A database company'], 1, 'Graph.', 'Malkov and Yashunin.')
K.quiz('h', 'Why store metadata with each vector?', ['It is required by maths', 'To filter results and show sources', 'To make vectors smaller', 'For colour'], 1, 'Filters and citations.', 'Source, page, date and owner travel with the text.')
K.quiz('h', 'Product quantization mainly reduces', ['Recall to zero', 'Memory per vector', 'The number of documents', 'Latency to zero'], 1, 'Compression.', 'Vectors become short codes.')
K.quiz('h', 'Which benchmark compares embedding models?', ['ImageNet', 'MTEB', 'GLUE only', 'MNIST'], 1, 'Massive Text Embedding Benchmark.', 'Muennighoff et al. 2022.')
K.quiz('x', 'Interview: 50 million chunks, 99th percentile latency must stay under 100 ms, memory is tight. A sensible plan?', ['Flat exact search', 'An ANN index such as HNSW or IVF with quantization, tuned for recall against latency on a test set', 'No index', 'Bigger embeddings'], 1, 'Tune ANN.', 'Measure recall and latency together.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Vectors (1, 0) and (0, 1). Cosine similarity?', '0', 'Dot product over lengths.', ['Dot: 1 &times; 0 + 0 &times; 1 = 0.', 'Lengths are 1 and 1.', eq('cos = 0 / 1 = 0')], check=0)
K.calc('e', 'An approximate search found 9 of the true top 10 neighbours. Recall in percent?', '90', 'Found over total.', ['9 / 10.', '= 0.9.', eq('90%')], check=90)
K.calc('m', '1,000,000 vectors of 768 float32 numbers (4 bytes each). Memory in GB (1 GB = 10<sup>9</sup> bytes)? Give 3 decimals.', '3.072', 'n &times; d &times; 4.', ['1,000,000 &times; 768 = 768,000,000 numbers.', '&times; 4 bytes = 3,072,000,000 bytes.', eq('3.072 GB')], check=3.072)
K.calc('m', 'Cosine similarity of (3, 4) and (4, 3)? Give 2 decimals.', '0.96', 'Dot over lengths.', ['Dot: 12 + 12 = 24.', 'Lengths: 5 and 5, product 25.', eq('24 / 25 = 0.96')], check=0.96)
K.calc('h', 'A 768 number float32 vector (3,072 bytes) is compressed by product quantization to 96 bytes. How many times smaller?', '32', 'Divide.', ['Before 3,072 bytes.', 'After 96 bytes.', eq('3,072 / 96 = 32 times')], check=32)
K.calc('h', 'IVF with 1,000 equal clusters over 1,000,000 vectors and nprobe 10. About how many vectors are compared per query (ignore the centroids)?', '10000', 'Vectors per cluster times nprobe.', ['Per cluster: 1,000,000 / 1,000 = 1,000.', 'Search 10 clusters.', eq('10 &times; 1,000 = 10,000 vectors')], check=10000)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('topk', 'e', 'Exact top k search',
         '<p>Write <code>top_k(query, store, k)</code>. store maps a name to a vector (list of numbers). Return the k names with the highest cosine similarity to query, best first. Break ties by name in alphabetical order.</p>',
         '''
import math

def top_k(query, store, k):
    # your code here
    pass
''', [('top_k([1, 0], {"a": [1, 0], "b": [0, 1], "c": [1, 1]}, 2)', ['a', 'c']), ('top_k([0, 2], {"x": [0, 5], "y": [3, 4]}, 1)', ['x']), ('top_k([1, 1], {"p": [2, 2], "q": [1, 1], "r": [1, -1]}, 3)', ['p', 'q', 'r'])],
         '''
import math

def top_k(query, store, k):
    def cos(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))
    ranked = sorted(store, key=lambda n: (-round(cos(query, store[n]), 12), n))
    return ranked[:k]
''', 'Sort names by minus the cosine, then by name. Rounding avoids tiny float differences.', '<p>This is a flat index, the exact baseline every ANN index is measured against.</p>')
K.assign('recall', 'm', 'Recall of an approximate search',
         '<p>Write <code>recall_at_k(approx, exact)</code>. Both are lists of ids, the approximate result and the true top k. Return the fraction of exact ids that appear in approx, rounded to 3 decimals. Return 1.0 if exact is empty.</p>',
         '''
def recall_at_k(approx, exact):
    # your code here
    pass
''', [('recall_at_k([1, 2, 3], [1, 2, 3])', 1.0), ('recall_at_k([1, 5, 9], [1, 2, 3])', 0.333), ('recall_at_k([4, 2, 1, 7], [1, 2, 3, 4])', 0.75), ('recall_at_k([], [])', 1.0)],
         '''
def recall_at_k(approx, exact):
    if not exact:
        return 1.0
    got = set(approx)
    return round(sum(1 for e in exact if e in got) / len(exact), 3)
''', 'Turn approx into a set and count the exact ids found.', '<p>Teams plot this against latency to pick index settings.</p>')

K.must('Vector database', 'Stores embeddings plus text and metadata. Finds nearest vectors to a query vector fast. The memory of RAG.')
K.must('Embeddings', 'Same model for documents and questions. MTEB to compare. MiniLM 384 dims, text-embedding-3-small 1,536, large 3,072. Normalise: cosine = dot.')
K.must('Exact vs ANN', 'Flat search costs n &times; d per query. ANN trades a little recall for big speed. Measure recall@k.')
K.must('Indexes', 'IVF: clusters, nprobe. HNSW: layered graph, M and ef. PQ compresses vectors (about 32 times). FAISS implements them.')
K.must('Tools', 'Chroma (prototype), pgvector (Postgres), Qdrant, Weaviate, Milvus (self hosted), Pinecone (managed), Elasticsearch or OpenSearch (hybrid).')

T = K.topic(
    slug='ga-vectordb', topic='ga-vectordb', step=(1, 'Search by meaning', 'ga-r1', 'Vector databases, the RAG pipeline from question to cited answer, and how to chunk documents.', 'Retrieval augmented generation'),
    title='Vector databases: search by meaning at scale', short='Vector databases', badge='1.1', minutes=55,
    lead='Embedding models and similarity, exact search and why it gets slow, approximate search with IVF you can play with and HNSW, the vector databases people use, and hands on Chroma and pgvector.',
    desc='vector database, semantic search, embeddings, embedding model, MTEB, cosine similarity, dot product, normalisation, exact search, approximate nearest neighbour, ANN, IVF, nprobe, HNSW, product quantization, FAISS, Chroma, pgvector, Qdrant, Weaviate, Milvus, Pinecone, metadata filtering',
    summary='Embedding models, exact and approximate search with IVF and HNSW, and vector databases such as Chroma and pgvector.',
    keywords=['vector database', 'HNSW', 'IVF', 'embeddings', 'pgvector', 'Chroma'],
    recap='<p>Embed every chunk once with one model, store it with metadata, and use an approximate index tuned for recall and speed.</p>',
    added='2026-12-02')
