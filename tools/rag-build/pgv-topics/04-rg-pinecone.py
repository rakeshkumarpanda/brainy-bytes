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
<h3>Cooking yourself or ordering</h3>
<p>If you cook yourself, you decide about every spice, and it is cheap. You also buy the ingredients, clean the oven and stand there when it breaks. If you order from a restaurant, you say what you want, and it is brought. You do not see the kitchen. You pay more for each meal, and you can only choose what is on the menu.</p>
<p>pgvector is cooking yourself. Pinecone is the restaurant. It is a database only for vectors that you reach over the internet. There is no server to install, no memory to calculate and no index to rebuild at night. You send your documents there, ask questions and receive the best matches.</p>
<p>Neither of the two is better in general. A family that likes cooking and has a kitchen would be foolish to order every day. An office without a kitchen would be foolish to build one for a single lunch.</p>
<h3>Where it comes from and how it works</h3>
<p>Edo Liberty founded Pinecone in 2019. Before that they had worked on search at large scale at Yahoo and Amazon. The first versions rented you fixed machines, so-called pods. You had to say beforehand how many you needed, and you paid for them at night too, when nobody asked anything.</p>
<p>In 2024 this was changed to a serverless design. The word is misleading, because of course there are servers. It only means that you do not see any and do not have to choose any. The vectors lie in cheap storage in the cloud, sorted into blocks. When a question comes, computers look only at the blocks that matter, and blocks that are used often are kept close at hand. Storing and computing are paid for separately. A collection of ten million vectors that is asked twice a day then costs little, since hardly anybody is calculating.</p>
<p>There is a disadvantage to this that you should know. If a collection has not been asked for a long time, its blocks are not at hand, and the first question takes noticeably longer than the following ones.</p>
{wwh('Pinecone is a fully managed, serverless vector database with namespaces, metadata filters, built in embedding and keyword (BM25) search.',
     'You get vector search without running PostgreSQL or servers, and it scales to very large collections and many tenants.',
     'Create a document index with a schema, upsert documents into namespaces, and search with score_by (embed, text or your own vector) plus filters.')}
<h3>One building, many lockers</h3>
{scene('a locker room at the gym', '<p>Each customer gets their own locker, a namespace. The gym staff look after the building, the locks and the cleaning. You only open your own locker, and you never see what is inside anyone else’s.</p>')}
<p>The most important idea in Pinecone is the namespace. It is a separate compartment inside an index. A search always takes place in exactly one namespace. The animation shows a question that belongs to the customer acme.</p>
{viz('rgns')}
<p>The index contains 6 documents from two customers. In the second step half of them disappear at once, before anything is compared. The documents of the other customer were never read. Then a condition on the metadata would come, but none is set here. Of the three remaining documents the two best are returned.</p>
<p>Change the namespace in the controls and run it again. The same question now yields completely different documents. This is just what you want when many companies use your software: every customer has the feeling of having a system of their own.</p>
''', kw=['Pinecone', 'managed vector database', 'serverless', 'document index', 'namespaces'])

K.lesson('concepts', 'Indexes, namespaces, records and filters', f'''
<h3>Four words for the whole thing</h3>
<p>An index is one searchable collection. It has a fixed schema: which fields exist, which of them is turned into vectors, and with which model. You create one index per purpose, for example one for the handbook and one for products. Do not create one for each customer. For this there are namespaces.</p>
<p>A namespace is a compartment inside the index. It does not have to be created beforehand. As soon as you write the first document into &ldquo;acme&rdquo;, it exists.</p>
<p>A document, called a record in older texts, is one entry. It has an identifier <code>_id</code>, a text or a vector, and any other fields you like, such as category, year or price. These other fields are called metadata.</p>
<p>A filter is a condition on the metadata. It is written as a small object: <code>{{"category": {{"$eq": "policy"}}}}</code> means that the category must be equal to policy. <code>$in</code> allows several values, and <code>$gte</code> means greater than or equal to.</p>
{table(['Concept', 'What it is', 'Tip'], [
    ['Index', 'A collection with one schema and one embedding setup', 'One per use case, not per customer'],
    ['Namespace', 'An isolated section of an index', 'One per tenant. Searches stay inside one namespace'],
    ['Document (record)', '_id, embedded text or your own vector, metadata fields', 'Reuse an _id to replace a document'],
    ['Filter', 'JSON conditions on metadata', '$eq, $ne, $in, $nin, $gt, $gte, $lt, $lte, $and, $or'],
    ['score_by', 'How to rank: embed (meaning), text (BM25) or a dense vector', 'Merge two rankings with RRF in your code']])}
<h3>Trying it out without an account</h3>
<p>To understand the interface you do not need an account. The program builds a tiny imitation with the same calls. It counts common words in place of comparing vectors, but the behaviour of namespaces and filters is the same.</p>
{run('mock')}
<p>Look at the three results. The same question about the days for a refund brings &ldquo;7 days&rdquo; for acme and &ldquo;14 days&rdquo; for bolt. Imagine for a moment that these two were mixed up. The customer of bolt would be told the wrong deadline, and nobody would notice that it was the text of another company. So the namespace here is not a matter of order but of correctness.</p>
<p>Both documents have the <code>_id</code> 1, and that does not bother anybody, because they are in different namespaces. Inside one namespace, on the other hand, a second document with <code>_id</code> 1 would replace the first. This is the upsert that you know from PostgreSQL. It has the practical consequence that you can send a changed document again without having to delete the old one first.</p>
<p>The third result is empty. The only document about refunds has the category policy, and we had filtered by faq.</p>
{note('A search in the wrong namespace does not fail. It returns nothing. If you get empty results, check the namespace first.', 'tip')}
<h3>Choosing good identifiers</h3>
<p>You are free to choose the <code>_id</code>, and a good choice will save you work later. Use something that you can calculate again at any time, for example the number of the document and the number of the piece: <code>doc-418#part-3</code>. If the document changes, you know which entries you have to replace. If a document shrinks from 8 to 5 pieces, you know that parts 5 to 7 must be deleted. With random identifiers you would have to keep a list somewhere.</p>
<p>This is also the place where the most frequent mistake happens. The document is shorter now, the five new pieces overwrite the first five old ones, and three old ones stay behind. From then on the search finds sentences that are no longer in the document.</p>
<h3>Written a moment ago and not yet found</h3>
<p>You upload a document, see the message that everything went well, and search for it at once. Nothing. Ten seconds later it is there. Many people think of a mistake in their program here and search for hours.</p>
<p>It is not a mistake. Pinecone is built so that writing and reading are separate paths. A write is first accepted and safely noted. A moment later it is worked into the structures in which the search looks. In between there is a short time during which the document exists but is not yet found. This behaviour is called eventual consistency. The word eventual means &ldquo;in the end, after a while&rdquo;. A letter that you have put into the letter box is not yet at the recipient&rsquo;s, although it can no longer get lost.</p>
<p>For most applications this does not matter. No customer notices whether a new help page can be found after two seconds or after ten. It becomes unpleasant in three places.</p>
<p>The first is your tests. A test that writes and searches immediately afterwards will sometimes succeed and sometimes fail. Let it ask again a few times with short pauses until the document is there, and give up after a fixed limit.</p>
<p>The second is a user who has just uploaded their own file and now wants to ask about it. Show a note such as &ldquo;Your file is being prepared&rdquo;, and only release the question field when a test query finds the file.</p>
<p>The third is deleting. A deleted document may still appear in results for a short time. If it must not be visible under any circumstances, then check the results against your own main database before showing them. That database knows at once that the document is gone.</p>
<p>PostgreSQL behaves differently here. After COMMIT the next query sees the new row, as long as it goes to the same server. This is one of the quiet advantages of having everything in one database.</p>
''', kw=['index', 'namespace', 'record', 'document', '_id', 'metadata', 'filter operators', 'score_by'])

K.lesson('python', 'Pinecone from Python', f'''
<h3>The key belongs in a safe</h3>
<p>Before the first call you need an account and a key. The key is like a bank card with the number written on it: whoever has it can read, change and delete everything, and at your expense.</p>
{setup('Pinecone account and key', [
    ['Sign up', 'Create a free Starter account at pinecone.io and open the console.'],
    ['Key', 'Create an API key and keep it out of your code: <code>export PINECONE_API_KEY=...</code> (PowerShell: <code>$env:PINECONE_API_KEY="..."</code>).'],
    ['Python', '<code>uv add "pinecone>=10.1.0"</code>'],
    ['Node.js', '<code>npm i "@pinecone-database/pinecone@>=9.1.0"</code> on Node.js 22 or newer.'],
    ['Check', 'List your indexes in the console, or call <code>pc.indexes.exists(name="handbook")</code>.']])}
<p>Therefore the key is never in the program. It is in an environment variable, which the program reads when it starts. Every day people search through public repositories for forgotten keys, with programs that need only seconds for it. If a key has once been in a public place, delete it in the console and create a new one. Removing the line is not enough, because the history of the repository still contains it.</p>
<h3>Sending text and not vectors</h3>
<p>With pgvector you have to call the embedding model yourself. Newer Pinecone indexes can do it for you. In the schema you say that the field <code>chunk_text</code> should be embedded, and from then on you only send text.</p>
{show('handbook.py', PY_PC, {7: 'embed={} uses the default model. full_text_search turns on BM25 for this field.', 8: 'Create only if it does not exist yet.', 12: 'Send text. Pinecone makes the embeddings.', 19: 'score_by type embed: rank by meaning.', 21: 'Metadata filter on category.', 27: 'type text: rank by keyword match (BM25).'}, 'python')}
<p>Go through the parts. The schema has one field with two abilities. <code>embed={{}}</code> means that it is turned into a vector, using the standard model with 1,024 numbers. <code>full_text_search</code> means that the words are indexed as well. So you can search this one field by meaning and by exact words.</p>
<p>The index is only created if it does not exist yet. That is useful, because you can start the program several times.</p>
<p>Then two documents are written into the namespace acme. A call may contain at most 96 documents if a field is embedded. So for larger amounts you form groups, as in the last chapter.</p>
<p>The first search has the question &ldquo;how do I get my money back?&rdquo;. The word refund does not appear in the question. Still the search by meaning finds the document about refunds. The second search has the type <code>text</code> and looks for the exact words. It would be better for an article number or a name.</p>
<p>This convenience has a price. You are tied to the models that are offered there. If you want to move away later, you have to calculate all vectors again. And your texts are read by another company, not only your vectors.</p>
<h3>Bringing your own vectors</h3>
<p>If you already have a model of your own, you declare a field for finished vectors.</p>
{show('own_vectors.py', PY_BYO, {3: 'A dense_vector field for vectors you make yourself, for example with Ollama.', 4: 'Where the index runs.', 8: 'Your vector goes in the declared field. Other keys become metadata.', 11: 'Delete one document or a whole namespace.'}, 'python')}
<p>In this case you have to state the number of dimensions and the measure, just as with <code>vector(768)</code> and the operator class in PostgreSQL. After that you send the vectors yourself. The last two lines show how to delete: individual entries by their <code>_id</code>, or a whole namespace. If a customer leaves, a single line removes all of their data. That is a pleasant property when you have to prove that everything was deleted.</p>
''', kw=['Pinecone Python', 'SchemaBuilder', 'indexes.create', 'documents.upsert', 'documents.search', 'llama-text-embed-v2', 'dense_vector'])

K.lesson('ts', 'Pinecone from TypeScript, and hybrid search', f'''
<h3>The same in TypeScript</h3>
{show('handbook.ts', TS_PC, {4: 'Reads the key from PINECONE_API_KEY.', 5: 'The namespace is chosen with the index handle.', 11: 'Meaning search with a filter.'}, 'typescript')}
<p>The TypeScript package follows the same ideas with slightly different names. The namespace is chosen when you fetch the index and not with every call. This is a small protection against forgetting it. <code>scoreBy</code> is the ranking, <code>topK</code> the number of results.</p>
<h3>Two judges and one ranking</h3>
<p>You have now seen that one index can search in two ways. Searching by meaning finds &ldquo;money back&rdquo; when it says &ldquo;refund&rdquo;. Searching by words finds &ldquo;error E-4012&rdquo; exactly. Which one should you use, if you do not know what the user will type.</p>
<p>Use both, and then join the two lists together. This is called hybrid search, and a complete part of this course is devoted to it. The question is only how you join them. The points of the two methods cannot be compared. One gives values between 0 and 1, the other gives numbers such as 14.7. If you added them, the second would always win.</p>
<p>Think of a talent show with two judges. One gives marks from 1 to 10, the other from 1 to 1,000. Instead of the marks you look only at the places: who was first with judge A, who was second with judge B. For places the scale does not matter.</p>
<p>That is precisely what reciprocal rank fusion does, RRF for short. Each document receives points for its place in each list, and the points are added.</p>
{fx('Reciprocal rank fusion', 'RRF(d) = &Sigma;<sub>lists</sub> 1 / (k + rank(d)),  k = 60, rank from 1', 'Cormack, Clarke and Büttcher, SIGIR 2009.', key=True)}
<p>For place 1 there is 1/61, for place 2 it is 1/62, and so on. The number 60 makes sure that the first place is not worth enormously more than the second. Without it, place 1 would be worth 1 and place 2 only a half, and a single judge could decide everything.</p>
{ts('rrf.ts', RRF_TS, {4: 'k = 60 is the usual constant from the original RRF paper.', 7: 'Rank 0 earns 1 / 61, rank 1 earns 1 / 62, and so on.', 14: 'doc-2 and doc-7 appear in both lists, so they rise to the top.'})}
<p>Calculate doc-2 by hand. In the word list it is in second place, so 1/62 = 0.01613. In the meaning list it is in first place, so 1/61 = 0.01639. Together this is 0.03252, and that is what the output says. doc-7 has a first and a third place: 1/61 + 1/63 = 0.03227. It is just behind.</p>
<p>doc-4 is second by meaning but does not occur at all in the word list. It receives only 0.01613, about half. So whoever pleases both judges wins against somebody who impresses only one. For a search this is usually the right behaviour.</p>
''', kw=['Pinecone TypeScript', 'scoreBy', 'hybrid search', 'BM25', 'reciprocal rank fusion', 'RRF'])

K.lesson('ops', 'Running Pinecone well', f'''
<h3>Your database remains the truth</h3>
<p>Pinecone does not replace your main database. The documents, the users and the rights are still kept in PostgreSQL or another system. Pinecone is a copy for searching. And with every copy the question comes up how it is kept up to date.</p>
<p>The simple approach is: when a document is saved, the program writes to both. If the second call fails, the two are no longer in agreement. A more robust way is to note every change in a small table of your own, &ldquo;document 418 changed, not yet transferred&rdquo;. A background program works through this list and ticks off what has succeeded. If the network fails, the note remains and is tried again later. Once a night you can also compare the numbers of documents on both sides. If they differ, you know that something was lost.</p>
<h3>The namespace comes from the login</h3>
<p>A sentence that you should remember: the namespace is chosen by your server, on the basis of who is logged in. Never take it from what the browser sends. The user can change everything there. Someone who types <code>bolt</code> in place of <code>acme</code> would otherwise be in the neighbour&rsquo;s locker. For the same reason the browser must never talk to Pinecone directly, because for that it would need the key.</p>
<h3>Calculate before you decide</h3>
{run('cost')}
<p>One record with 1,024 dimensions takes 4,096 bytes for the vector and in our example 500 bytes for the metadata. A million records make 4.28 gibibytes. The amount stored is easy to foresee. What is harder to estimate is the number of reads and writes, since that depends on how many questions are asked. Look up the current prices on the website, and calculate with your own numbers for one month. Then think about what it costs with ten times as many users.</p>
<p>Keep metadata small. The whole text of a chunk may be useful there, but pictures, complete documents or long lists are not. They are paid for with each record and slow down each answer.</p>
{versus('pgvector or Pinecone', ['', 'pgvector', 'Pinecone'], [
    ['Who runs it', 'You (or a managed PostgreSQL)', 'Pinecone, fully managed'],
    ['Query language', 'SQL with joins and transactions', 'SDK calls with filters'],
    ['Embeddings', 'You call a model', 'Built in models, or your own vectors'],
    ['Keyword search', 'PostgreSQL full text search', 'BM25 on text fields'],
    ['Tenants', 'Partitions or filters', 'Namespaces'],
    ['Data location', 'Your database', 'Pinecone’s cloud region you choose']],
    'Pick pgvector when your data already lives in PostgreSQL. Pick Pinecone when you want no database to run.')}
<h3>What is hard to change later</h3>
<p>With every service from outside it is worth asking how you would leave it again. The vectors can be exported if you made them yourself. If they were made by the built-in model, you have to calculate them again elsewhere. The program code with its own calls must be rewritten. This is not a reason against it. But hide the calls behind a small function of your own, <code>search(question, customer)</code>. Then you change one file later and not forty.</p>
{note('Your documents are stored with a third party. Check the region, the data processing terms and whether the content may leave your country before sending private data.', 'warn')}
<p>A common wrong belief is that a managed service needs no care at all. The care for the machines falls away. What remains is everything that has to do with the content: are the documents current, are the pieces cut well, does the search find the right things. No provider can take this off your hands, because they do not know your documents.</p>
''', kw=['API key', 'namespaces per tenant', 'batch upsert', 'legacy index', 'data residency', 'pgvector versus Pinecone'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From an account to a decision</h3>
<p>At the beginning it is pleasant how quickly something appears. After ten minutes you have a working search. This is the strength of such services, and for a trial there is hardly anything quicker.</p>
<p>Then the questions of daily work come: how do changes get there, how do I separate the customers, what happens if the service does not answer for five minutes. For the last question you need an answer in your program. An honest message such as &ldquo;The search is not available at the moment&rdquo; is better than a page that hangs.</p>
<p>In the end you decide with numbers. Not &ldquo;Pinecone is modern&rdquo; or &ldquo;PostgreSQL is free&rdquo;, but: with us it costs this much per month, answers in this many milliseconds, finds this many of the right documents, and takes this many hours of work.</p>
{ladder(
    '<p>Create an index, upsert text, search by meaning.</p>',
    '<p>Namespaces, metadata filters, BM25 text search, your own vectors.</p>',
    '<p>Tenant isolation on the server, stable ids, sync and deletes, batching, RRF.</p>',
    '<p>Cost and region planning, legacy to document index migrations, evaluation of hybrid ranking.</p>')}
{grow('Search a Pinecone index.', 'Build a multi tenant search with filters.', 'Run Pinecone for a product with many customers.')}
<h3>The fair comparison</h3>
<p>The lab gives you precisely these numbers. Use the same chunks and the same questions on both sides. Otherwise you are comparing the preparation and not the databases.</p>
{lab('Pinecone and pgvector side by side', 'With a free Pinecone account, load the same 200 chunks into a Pinecone document index and into your pgvector lab. Ask 20 questions in both and compare the top 3 results, the time per query and the code you had to write.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Pinecone is a vector database that somebody else runs for you. An index has a schema, namespaces separate the customers, and filters restrict by metadata. It can turn texts into vectors itself or accept yours, and it can search by meaning and by words. The two lists are joined by RRF through the places and not the points. The key and the choice of the namespace belong on the server, and your own database remains the truth.</p>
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
