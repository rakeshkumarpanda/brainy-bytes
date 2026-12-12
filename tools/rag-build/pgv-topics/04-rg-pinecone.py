# pgvector and vector databases 4.1: Pinecone. Checked against the Pinecone docs agent references for Python and
# JavaScript (docs.pinecone.io AGENTS-PYTHON.md and AGENTS-JAVASCRIPT.md, read December 2026): pinecone Python SDK 10.1
# or later on Python 3.10+, @pinecone-database/pinecone 9.1 or later on Node.js 22+, schema based document indexes with
# pc.indexes.create(name, schema, deployment), string fields with full_text_search and embed, the default embedding model
# llama-text-embed-v2 with 1,024 dimensions, dense_vector fields for your own vectors, index.documents.upsert with _id
# and up to 96 documents per call when a field is embedded, index.documents.search with score_by of type embed or text
# (BM25), metadata filters with $eq, $in, $gte and friends, namespaces that isolate data, the default namespace,
# merging keyword and meaning results in the client with reciprocal rank fusion, the REST header
# X-Pinecone-Api-Version 2026-07, and the legacy index.upsert and index.query API for indexes created with dimension
# and metric. Pinecone company history from pinecone.io (founded 2019 by Edo Liberty, serverless launched in 2024).
from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow, show
from cykit import talk
from rgkit import see, ts, pg, pglab, lab, setup

chapter('rg-pinecone')
K = Kit()

K.code('mock', r'''
# A tiny in-memory stand in for a Pinecone document index, to learn the shape of the API without an account
class DocumentIndex:
    def __init__(self):
        self.ns = {}                                   # namespace -> {_id: document}

    def upsert(self, namespace, documents):
        store = self.ns.setdefault(namespace, {})
        for d in documents:
            store[d["_id"]] = d                        # same _id replaces the old document
        return len(documents)

    def search(self, namespace, query, top_k, filter=None):
        words = set(query.lower().replace("?", "").split())
        hits = []
        for d in self.ns.get(namespace, {}).values():
            if filter and any(d.get(f) != cond["$eq"] for f, cond in filter.items()):
                continue
            score = len(words & set(d["chunk_text"].lower().replace(".", "").split()))
            if score:
                hits.append({"_id": d["_id"], "score": score, "chunk_text": d["chunk_text"]})
        return sorted(hits, key=lambda h: -h["score"])[:top_k]

index = DocumentIndex()
index.upsert("acme", [{"_id": "1", "chunk_text": "Refunds are paid within 7 days.", "category": "policy"},
                      {"_id": "2", "chunk_text": "The office opens at 9 am.", "category": "faq"}])
index.upsert("bolt", [{"_id": "1", "chunk_text": "Refunds take 14 days.", "category": "policy"}])
print(index.search("acme", "how many days do refunds take?", top_k=3))
print(index.search("bolt", "how many days do refunds take?", top_k=3))
print(index.search("acme", "refunds", top_k=3, filter={"category": {"$eq": "faq"}}))
''', long=True)

K.code('cost', r'''
# Estimate monthly storage for a serverless index: records x (vector bytes + metadata bytes)
def gib(records, dims, metadata_bytes):
    return records * (4 * dims + metadata_bytes) / 2**30

for records in [100_000, 1_000_000, 10_000_000]:
    print(f"{records:>10,} records of 1,024 dims + 500 B metadata: {gib(records, 1024, 500):6.2f} GiB")
''')

RRF_TS = '''// Merge a keyword (BM25) result list and a meaning (embedding) result list with reciprocal rank fusion
type Hit = { id: string };

function rrf(lists: Hit[][], k = 60): { id: string; score: number }[] {
  const score = new Map<string, number>();
  for (const list of lists) {
    list.forEach((hit, rank) => score.set(hit.id, (score.get(hit.id) ?? 0) + 1 / (k + rank + 1)));
  }
  return [...score.entries()].map(([id, s]) => ({ id, score: Number(s.toFixed(5)) })).sort((a, b) => b.score - a.score);
}

const keyword: Hit[] = [{ id: "doc-7" }, { id: "doc-2" }, { id: "doc-9" }];
const meaning: Hit[] = [{ id: "doc-2" }, { id: "doc-4" }, { id: "doc-7" }];
console.log(rrf([keyword, meaning]));'''

PY_PC = '''# uv add "pinecone>=10.1.0"        export PINECONE_API_KEY=...
import os
from pinecone import Pinecone, SchemaBuilder

pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])

# A document index: Pinecone embeds chunk_text with llama-text-embed-v2 (1,024 dims) and also indexes it for BM25
schema = SchemaBuilder().add_string_field("chunk_text", full_text_search={"language": "en"}, embed={}).build()
if not pc.indexes.exists(name="handbook"):
    pc.indexes.create(name="handbook", schema=schema)
index = pc.index(name="handbook")

index.documents.upsert(namespace="acme", documents=[
    {"_id": "refund-1", "chunk_text": "Refunds are paid back within 7 days.", "category": "policy"},
    {"_id": "hours-1", "chunk_text": "The office opens at 9 am on weekdays.", "category": "faq"},
])  # at most 96 documents per call when a field is embedded

# Search by meaning, only policy documents, only this customer's namespace
hits = index.documents.search(
    namespace="acme", top_k=3,
    score_by=[{"type": "embed", "fields": ["chunk_text"], "query": "how do I get my money back?"}],
    filter={"category": {"$eq": "policy"}},
    include_fields=["chunk_text"],
)
print(hits)

# Search by exact words (BM25) with the same call shape
print(index.documents.search(namespace="acme", top_k=3,
      score_by=[{"type": "text", "fields": ["chunk_text"], "query": "refund 7 days"}]))'''

PY_BYO = '''# Bring your own vectors: declare a dense_vector field with its size and metric
pc.indexes.create(
    name="products",
    schema={"fields": {"embedding": {"type": "dense_vector", "dimension": 768, "metric": "cosine"}}},
    deployment={"deployment_type": "managed", "cloud": "aws", "region": "us-east-1"},
)
products = pc.index(name="products")
products.documents.upsert(namespace="shop", documents=[
    {"_id": "p1", "embedding": embed("red running shoes"), "brand": "acme", "price": 2400},
])
# Delete by id, or wipe a whole namespace
products.delete(ids=["p1"], namespace="shop")
products.delete(delete_all=True, namespace="old-data")'''

TS_PC = '''// npm i "@pinecone-database/pinecone@>=9.1.0"   (Node.js 22 or newer, PINECONE_API_KEY set)
import { Pinecone } from "@pinecone-database/pinecone";

const pc = new Pinecone();                                   // reads PINECONE_API_KEY
const index = pc.index({ name: "handbook", namespace: "acme" });

await index.documents.upsert({
  documents: [{ _id: "refund-1", chunk_text: "Refunds are paid back within 7 days.", category: "policy" }],
});

const hits = await index.documents.search({
  topK: 3,
  scoreBy: [{ type: "embed", fields: ["chunk_text"], query: "how do I get my money back?" }],
  filter: { category: { $eq: "policy" } },
});
console.log(hits);'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('what', 'A database made only for vectors', f'''
{talk('Pinecone is a vector database you use over the internet. You do not install or run any server. You create an index, send it documents or vectors, and ask it questions, and Pinecone takes care of machines, scaling and backups. It was founded in 2019 by Edo Liberty, who had worked on large scale search at Yahoo and Amazon, and in 2024 it moved to a serverless design, where storage and computing are separate and you pay for what you store and read rather than for fixed machines. In 2026 its newest indexes are document indexes: you describe your fields in a schema, and Pinecone can create the embeddings for you.')}
{wwh('Pinecone is a fully managed, serverless vector database with namespaces, metadata filters, built in embedding and keyword (BM25) search.',
     'You get vector search without running PostgreSQL or servers, and it scales to very large collections and many tenants.',
     'Create a document index with a schema, upsert documents into namespaces, and search with score_by (embed, text or your own vector) plus filters.')}
{viz('rgns')}
{scene('a locker room at the gym', '<p>Each customer gets their own locker, a namespace. The gym staff look after the building, the locks and the cleaning. You only open your own locker, and you never see what is inside anyone else’s.</p>')}
''', kw=['Pinecone', 'managed vector database', 'serverless', 'document index', 'namespaces'])

K.lesson('concepts', 'Indexes, namespaces, records and filters', f'''
{talk('Four words cover most of Pinecone. An index is one searchable collection with one schema. A namespace is a separate section inside an index. Searches only ever look at one namespace, so a namespace per customer is the usual way to keep tenants apart. A record, or document, has an _id, the field that is embedded or your own vector, and any other fields as metadata. A filter is a condition on that metadata, written as small JSON objects with operators such as $eq, $in and $gte.')}
{table(['Concept', 'What it is', 'Tip'], [
    ['Index', 'A collection with one schema and one embedding setup', 'One per use case, not per customer'],
    ['Namespace', 'An isolated section of an index', 'One per tenant. Searches stay inside one namespace'],
    ['Document (record)', '_id, embedded text or your own vector, metadata fields', 'Reuse an _id to replace a document'],
    ['Filter', 'JSON conditions on metadata', '$eq, $ne, $in, $nin, $gt, $gte, $lt, $lte, $and, $or'],
    ['score_by', 'How to rank: embed (meaning), text (BM25) or a dense vector', 'Merge two rankings with RRF in your code']])}
{run('mock')}
{note('A search in the wrong namespace does not fail. It returns nothing. If you get empty results, check the namespace first.', 'tip')}
''', kw=['index', 'namespace', 'record', 'document', '_id', 'metadata', 'filter operators', 'score_by'])

K.lesson('python', 'Pinecone from Python', f'''
{talk('The Python SDK is the package called pinecone, version 10.1 or newer for document indexes, on Python 3.10 or newer. The program creates a document index where the chunk_text field is embedded with Pinecone’s default model, llama-text-embed-v2, which makes 1,024 number vectors, and is also indexed for keyword search. You upsert plain text, not vectors, and search by meaning or by words with the same call. You need a free Pinecone account and an API key to run it, so it is shown here rather than run.')}
{setup('Pinecone account and key', [
    ['Sign up', 'Create a free Starter account at pinecone.io and open the console.'],
    ['Key', 'Create an API key and keep it out of your code: <code>export PINECONE_API_KEY=...</code> (PowerShell: <code>$env:PINECONE_API_KEY="..."</code>).'],
    ['Python', '<code>uv add "pinecone>=10.1.0"</code>'],
    ['Node.js', '<code>npm i "@pinecone-database/pinecone@>=9.1.0"</code> on Node.js 22 or newer.'],
    ['Check', 'List your indexes in the console, or call <code>pc.indexes.exists(name="handbook")</code>.']])}
{show('handbook.py', PY_PC, {7: 'embed={} uses the default model. full_text_search turns on BM25 for this field.', 8: 'Create only if it does not exist yet.', 12: 'Send text. Pinecone makes the embeddings.', 19: 'score_by type embed: rank by meaning.', 21: 'Metadata filter on category.', 27: 'type text: rank by keyword match (BM25).'}, 'python')}
{show('own_vectors.py', PY_BYO, {3: 'A dense_vector field for vectors you make yourself, for example with Ollama.', 4: 'Where the index runs.', 8: 'Your vector goes in the declared field. Other keys become metadata.', 11: 'Delete one document or a whole namespace.'}, 'python')}
''', kw=['Pinecone Python', 'SchemaBuilder', 'indexes.create', 'documents.upsert', 'documents.search', 'llama-text-embed-v2', 'dense_vector'])

K.lesson('ts', 'Pinecone from TypeScript, and hybrid search', f'''
{talk('The TypeScript client follows the same ideas. You pick the namespace when you get the index handle, upsert documents, and search with scoreBy and a filter. Pinecone can rank by meaning or by keywords, and its docs suggest running both searches and merging the two ranked lists in your own code with reciprocal rank fusion, RRF. Each document earns one divided by sixty plus its rank in every list, and the totals decide the final order. The second program runs here and shows RRF on two short lists.')}
{show('handbook.ts', TS_PC, {4: 'Reads the key from PINECONE_API_KEY.', 5: 'The namespace is chosen with the index handle.', 11: 'Meaning search with a filter.'}, 'typescript')}
{ts('rrf.ts', RRF_TS, {4: 'k = 60 is the usual constant from the original RRF paper.', 7: 'Rank 0 earns 1 / 61, rank 1 earns 1 / 62, and so on.', 14: 'doc-2 and doc-7 appear in both lists, so they rise to the top.'})}
{fx('Reciprocal rank fusion', 'RRF(d) = &Sigma;<sub>lists</sub> 1 / (k + rank(d)),  k = 60, rank from 1', 'Cormack, Clarke and Büttcher, SIGIR 2009.', key=True)}
''', kw=['Pinecone TypeScript', 'scoreBy', 'hybrid search', 'BM25', 'reciprocal rank fusion', 'RRF'])

K.lesson('ops', 'Running Pinecone well', f'''
{talk('A few habits matter. Keep your API key in an environment variable or a secret manager, never in code or a browser. Use a namespace per tenant and choose the namespace on the server from the logged in user, never from what the browser sends. Store your own ids that link back to your database, so you can update and delete documents when the source changes. Batch upserts, remembering the limit of 96 documents per call when Pinecone embeds the text. Older indexes created with a fixed dimension and metric still use the legacy upsert and query calls, so check which kind of index you have before copying code from an old tutorial.')}
{run('cost')}
{versus('pgvector or Pinecone', ['', 'pgvector', 'Pinecone'], [
    ['Who runs it', 'You (or a managed PostgreSQL)', 'Pinecone, fully managed'],
    ['Query language', 'SQL with joins and transactions', 'SDK calls with filters'],
    ['Embeddings', 'You call a model', 'Built in models, or your own vectors'],
    ['Keyword search', 'PostgreSQL full text search', 'BM25 on text fields'],
    ['Tenants', 'Partitions or filters', 'Namespaces'],
    ['Data location', 'Your database', 'Pinecone’s cloud region you choose']],
    'Pick pgvector when your data already lives in PostgreSQL. Pick Pinecone when you want no database to run.')}
{note('Your documents are stored with a third party. Check the region, the data processing terms and whether the content may leave your country before sending private data.', 'warn')}
''', kw=['API key', 'namespaces per tenant', 'batch upsert', 'legacy index', 'data residency', 'pgvector versus Pinecone'])

K.lesson('levels', 'From beginner to expert', f'''
{talk('Beginners create an index and search it. Intermediate learners use namespaces, filters and both kinds of scoring. Professionals design ids, tenants and sync from the source database. Experts plan cost, regions, hybrid ranking and migrations across index types.')}
{ladder(
    '<p>Create an index, upsert text, search by meaning.</p>',
    '<p>Namespaces, metadata filters, BM25 text search, your own vectors.</p>',
    '<p>Tenant isolation on the server, stable ids, sync and deletes, batching, RRF.</p>',
    '<p>Cost and region planning, legacy to document index migrations, evaluation of hybrid ranking.</p>')}
{grow('Search a Pinecone index.', 'Build a multi tenant search with filters.', 'Run Pinecone for a product with many customers.')}
{lab('Pinecone and pgvector side by side', 'With a free Pinecone account, load the same 200 chunks into a Pinecone document index and into your pgvector lab. Ask 20 questions in both and compare the top 3 results, the time per query and the code you had to write.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Pinecone</b>: managed, serverless vector database. Document indexes with a schema.',
    '<b>Built in embedding</b>: llama-text-embed-v2 by default, 1,024 dims. Or bring your own vectors.',
    '<b>Namespaces</b> isolate tenants. Searches stay inside one namespace.',
    '<b>Search</b>: score_by embed or text (BM25), filters with $eq, $in, $gte. Merge with RRF.',
    '<b>Habits</b>: key in env, namespace from the server, stable ids, batches of 96.'],
    'pgvector and vector databases 4.2: the wider vector database landscape.')}
{files('Two tasks: reciprocal rank fusion, and a Pinecone style filter on $eq and $in.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'Who runs the servers for Pinecone?', ['You', 'Pinecone, it is fully managed', 'Your browser', 'Nobody'], 1, 'Managed.', 'Serverless.')
K.quiz('e', 'What keeps one customer’s data apart in a Pinecone index?', ['A filter only', 'A namespace', 'A new account', 'A password per document'], 1, 'Isolated sections.', 'Searches stay inside one namespace.')
K.quiz('e', 'Default embedding model in a document index?', ['text-embedding-3-small', 'llama-text-embed-v2', 'BERT', 'word2vec'], 1, '1,024 dimensions.', 'embed={} picks it.')
K.quiz('m', 'Upserting a document with an existing _id', ['Fails', 'Replaces the old document', 'Makes a copy', 'Deletes the index'], 1, 'Upsert.', 'Insert or update.')
K.quiz('m', 'Which score_by type ranks by keyword match?', ['embed', 'text', 'dense', 'rerank'], 1, 'BM25.', 'Needs full_text_search on the field.')
K.quiz('m', 'Search returns nothing for data you just added. First check?', ['Restart', 'That you searched the same namespace you upserted to', 'Delete the index', 'Change the model'], 1, 'Namespaces.', 'Wrong namespace gives empty results.')
K.quiz('m', 'Max documents per upsert when a field is embedded?', ['10', '96', '1,000', 'No limit'], 1, 'Batching.', 'From the Pinecone docs.')
K.quiz('h', 'Who should choose the namespace for a request?', ['The browser', 'The server, from the logged in user', 'The model', 'A random choice'], 1, 'Trust.', 'Never trust a namespace sent by the client.')
K.quiz('h', 'RRF score of a document ranked 1st in one list and 3rd in another, k = 60?', ['1/61 + 1/63', '1/60 + 1/62', '2/61', '1/64'], 0, 'Ranks from 1.', 'Sum over lists.')
K.quiz('h', 'An old tutorial uses index.upsert and index.query. On a new document index they', ['Work the same', 'Are rejected, because they are for legacy dimension and metric indexes', 'Run slower', 'Return BM25'], 1, 'Two index kinds.', 'Use documents.upsert and documents.search.')
K.quiz('x', 'Interview: your SaaS has 5,000 customers, each with a few thousand documents. Design the Pinecone layout.', ['One index per customer', 'One index, one namespace per customer chosen on the server, stable ids linked to your database, filters for document types, and per namespace deletes for offboarding', 'One namespace for everyone with no filter', 'Store everything in metadata'], 1, 'Namespaces per tenant.', 'Offboarding is delete_all for that namespace.')

K.calc('e', 'RRF with k = 60 for rank 1 in one list only. Score? 5 decimals.', '0.01639', '1 / 61.', ['k + rank = 61.', '1 / 61.', eq('0.01639')], check=round(1 / 61, 5), tol=0.00001)
K.calc('e', '1,000 documents, 96 per upsert. Calls?', '11', 'Round up.', ['1,000 / 96 = 10.4.', 'Round up.', eq('11 calls')], check=11)
K.calc('m', 'RRF for ranks 1 and 3 in two lists, k = 60? 5 decimals.', '0.03227', '1/61 + 1/63.', ['1/61 = 0.016393.', '1/63 = 0.015873.', eq('0.03227')], check=round(1 / 61 + 1 / 63, 5), tol=0.00001)
K.calc('m', 'Bytes for one 1,024 number float32 vector?', '4096', '4 bytes each.', ['1,024 numbers.', '4 bytes.', eq('4,096 bytes')], check=4096)
K.calc('h', '1,000,000 records of 1,024 dims plus 500 B metadata: GiB? 2 decimals.', '4.28', 'records &times; (4,096 + 500).', ['4,596 bytes each.', '4,596,000,000 bytes.', eq('/ 2<sup>30</sup> = 4.28 GiB')], check=round(1_000_000 * 4596 / 2**30, 2), tol=0.005)
K.calc('h', 'Same at 10,000,000 records: GiB? 1 decimal.', '42.8', 'Ten times.', ['45,960,000,000 bytes.', 'Divide by 2<sup>30</sup>.', eq('42.8 GiB')], check=round(10_000_000 * 4596 / 2**30, 1), tol=0.05)

K.assign('rrf', 'e', 'Reciprocal rank fusion',
         '<p>Write <code>rrf(lists, k=60)</code>. lists is a list of ranked id lists, best first. Each id earns 1 / (k + rank) for every list it is in, with rank starting at 1. Return the ids sorted by total score, highest first. Break ties by id.</p>',
         '''
def rrf(lists, k=60):
    # your code here
    pass
''', [('rrf([["a", "b", "c"], ["b", "d", "a"]])', ['b', 'a', 'd', 'c']), ('rrf([["x"]])', ['x']), ('rrf([["p", "q"], ["q", "p"]])', ['p', 'q'])],
         '''
def rrf(lists, k=60):
    score = {}
    for ranked in lists:
        for rank, doc in enumerate(ranked, start=1):
            score[doc] = score.get(doc, 0) + 1 / (k + rank)
    return sorted(score, key=lambda d: (-score[d], d))
''', 'A dict of totals, then sort by minus score and id.', '<p>The same fusion the Pinecone docs suggest for merging keyword and meaning results.</p>')
K.assign('pcfilter', 'm', 'A Pinecone style filter',
         '<p>Write <code>passes(meta, flt)</code>. flt maps a field to one condition: {"$eq": v} or {"$in": [values]}. Return True only if every condition holds. A missing field fails.</p>',
         '''
def passes(meta, flt):
    # your code here
    pass
''', [('passes({"category": "policy"}, {"category": {"$eq": "policy"}})', True), ('passes({"lang": "hi"}, {"lang": {"$in": ["en", "ta"]}})', False), ('passes({}, {"x": {"$eq": 1}})', False)],
         '''
def passes(meta, flt):
    for field, cond in flt.items():
        if field not in meta:
            return False
        if "$eq" in cond and meta[field] != cond["$eq"]:
            return False
        if "$in" in cond and meta[field] not in cond["$in"]:
            return False
    return True
''', 'Return False at the first failing condition.', '<p>Real filters add $ne, $gt, $gte, $lt, $lte, $nin, $and and $or.</p>')

K.must('What', 'Pinecone: fully managed serverless vector database. Document indexes are defined by a schema.')
K.must('Embedding', 'embed={} uses llama-text-embed-v2 (1,024 dims). dense_vector fields hold your own vectors.')
K.must('Namespaces', 'Isolated sections of an index. One per tenant, chosen on the server. Wrong namespace gives empty results.')
K.must('Search', 'documents.search with score_by embed or text (BM25), filters $eq $in $gte. Merge both with RRF (k = 60).')
K.must('Habits', 'API key in env, batches of up to 96 embedded documents, stable ids, legacy indexes use upsert and query.')

T = K.topic(
    slug='rg-pinecone', topic='rg-pinecone', step=(2, 'Vector databases', 'rg-p2', 'Pinecone, the wider vector database landscape, and scaling vector search.', 'pgvector and vector databases'),
    title='Pinecone: a managed vector database', short='Pinecone', badge='2.1', minutes=50,
    lead='How Pinecone works: document indexes with a schema, built in embedding with llama-text-embed-v2, namespaces for tenants, metadata filters, keyword and meaning search merged with reciprocal rank fusion, with current Python and TypeScript code.',
    desc='Pinecone, serverless vector database, document index, SchemaBuilder, namespaces, metadata filter, llama-text-embed-v2, integrated embedding, BM25, full text search, reciprocal rank fusion, Pinecone Python SDK, Pinecone TypeScript',
    summary='Pinecone document indexes, namespaces, filters, built in embedding, BM25 and RRF, in Python and TypeScript.',
    keywords=['Pinecone', 'namespaces', 'serverless', 'RRF', 'filters'],
    recap='<p>Let Pinecone run the database, keep tenants in namespaces, and merge meaning and keyword results with RRF.</p>',
    added='2026-12-07')
