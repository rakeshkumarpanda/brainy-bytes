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
<h3>Looking for a song without knowing its name</h3>
<p>You go into a record shop and say, &ldquo;I am looking for the song in which somebody drives through the rain at night and is sad about a woman.&rdquo; You know neither the title nor the singer. The man behind the counter thinks for a moment, goes to a shelf and pulls out three records. One of them is the right one. If you had typed the same sentence into the till computer, it would have found nothing, since no title contains the words &ldquo;sad about a woman&rdquo;.</p>
<p>An ordinary search compares letters. If you look for &ldquo;money back&rdquo;, it finds pages with &ldquo;money back&rdquo;. The page that would help you is called &ldquo;Refund policy&rdquo;. Not a single word is the same. So it says: no results.</p>
<p>In the first section you saw how a model turns a text into a list of numbers, and that texts with a similar meaning get similar lists. Such a list is called a vector. If you do this for every page once and store the lists, then you can also turn the question into a list and look which stored lists lie closest. This is searching by meaning.</p>
{wwh('A vector database stores embedding vectors with their text and metadata, and finds the nearest vectors to a query vector very fast.',
     'LLMs do not know your private or recent documents. Finding the right passages by meaning is the first step to answering from them.',
     'Embed each chunk of your documents once and store it. At question time embed the question, find the nearest vectors, and return their text.')}
{scene('a librarian who knows topics', '<p>Ask a good librarian for “books about getting a refund” and they also hand you one called “Consumer rights”. They match the idea, not the words. Embeddings let a computer do the same across millions of pages.</p>')}
<h3>What a vector database adds</h3>
<p>You could keep the lists in an ordinary file. With 200 pages this is completely sufficient. A vector database is a special cupboard for the case that there are more. It can do three things that the file cannot. It finds the nearest lists quickly even among millions. It keeps the text, the page number, the date and the owner together with each list. And it can filter: &ldquo;only from this year, only what this person may see&rdquo;.</p>
<p>It does not understand anything itself. This is important. All the understanding is in the model that made the numbers. The database only measures distances, very quickly.</p>
{see('genai', 'ga-embed', 'Embeddings in Foundations 1.3', 'How vectors capture meaning and how cosine similarity works.')}
<h3>What else can be done with it</h3>
<p>Searching is only the best known use. As soon as each thing has a place on the map, other things become possible as well, and they need the same database.</p>
<p>Sorting out doubles. 4,000 customers have written, and 900 of them mean the same fault. Nobody used the same words. On the map they lie in one heap.</p>
<p>Recommending. &ldquo;Whoever liked this article will also like that one.&rdquo; These are simply the nearest neighbours of what you have just read.</p>
<p>Finding what does not belong. Among 10,000 invoices one lies all alone, far away from the others. It does not have to be a fraud. But somebody should look at it.</p>
<p>A photograph can also have a place on the map, and with some models text and pictures share the same one. Then you can type &ldquo;red bicycle in the snow&rdquo; and get the right picture out of your holiday photographs, without anybody ever having labelled one. The search on your telephone works in this way.</p>
''', kw=['vector database', 'semantic search', 'embeddings', 'vectors', 'nearest neighbour', 'meaning'])

K.lesson('models', 'Embedding models and similarity', f'''
<h3>Two maps of the same town</h3>
<p>Two friends arrange to meet at &ldquo;C4&rdquo;. One has a tourist map, the other a cycling map. On the one C4 is the cathedral, on the other a car park by the river. Both maps are right. They only do not belong together.</p>
<p>Each embedding model draws a map of its own. The numbers of one mean nothing on the other. So there is a rule with no exception: documents and questions have to go through the same model. If you want to change the model one day, you have to turn all the documents into numbers again. All of them. With ten million pieces this is a night and a bill.</p>
{table(['Model', 'Dimensions', 'Where it runs', 'Note'], [
    ['all-MiniLM-L6-v2', '384', 'Your computer (sentence-transformers)', 'Free, fast, English focused'],
    ['BGE and E5 families', '384 to 1,024', 'Your computer or server', 'Strong open models, several languages'],
    ['text-embedding-3-small', '1,536', 'OpenAI API', 'Cheap hosted option'],
    ['text-embedding-3-large', '3,072', 'OpenAI API', 'Higher quality, more storage'],
    ['Voyage AI models', 'varies', 'Voyage API', 'Suggested in Anthropic’s docs']])}
<h3>What the columns mean</h3>
<p>Dimensions are how many numbers there are per text. 384 or 3,072. More numbers can record finer differences, but they need more space and more time. For a handbook with 500 pages the small one is nearly always enough.</p>
<p>Where it runs: on your own computer, or in somebody else&rsquo;s hall. With the second your texts leave the house. For recipes this does not matter. For patients&rsquo; files it does.</p>
<p>And the language. A model that has seen mostly English does not find much in a Tamil handbook. Test it with your own language before you decide.</p>
{run('norm')}
<h3>Why the length is brought to 1</h3>
<p>In the program there are two arrows, one is (3, 4), the other points in the same direction and is twice as long. After normalising both are (0.6, 0.8). The length is 1. Their similarity is 1.0 and their distance 0.0.</p>
<p>By hand: 3 × 3 + 4 × 4 = 25, the root of it is 5. So 3 ÷ 5 = 0.6 and 4 ÷ 5 = 0.8.</p>
<p>Why is this done? A long text and a short one about the same thing should count as equal. Only the direction is supposed to matter, not how long the arrow is. And the calculation becomes easier. Afterwards a simple multiplying and adding is enough, without a root. With ten million comparisons one notices this.</p>
{api('embed_local.py', ST, {3: 'Downloads a small model the first time.', 5: 'normalize_embeddings makes every vector length 1.', 7: 'A matrix product scores the question against all documents.', 8: 'Each text became 384 numbers.'})}
<h3>In your own four walls</h3>
<p>Eleven lines, and no account anywhere. The first time a small model is downloaded. Three sentences become three lists with 384 numbers each. The question is, &ldquo;How long until I get my money back?&rdquo; It shares no important word with &ldquo;Refunds take 5 working days.&rdquo; And precisely this one is found.</p>
<p>Change the question and try to fool it. &ldquo;When does the postman come?&rdquo; &ldquo;What is the address?&rdquo; After ten minutes you will know what it is good at better than from any table.</p>
{note('Never mix embedding models. If you change model, re-embed every document, otherwise the numbers mean different things.', 'warn')}
<h3>How to put a model to the test</h3>
<p>Take 30 questions and 30 texts that belong to them. For each question you let the model find the five nearest texts. Then you count how often the right one is among them.</p>
<p>Let us say the small one manages 24 and the large one 27. Three more out of 30. Now look at what the three have in common. Perhaps they are all in Hindi. Then the large one is worth it if a third of your people write in Hindi, and not if it is one in a hundred.</p>
<p>There are ranking lists on the internet, the best known is called MTEB. They are good for choosing five candidates out of 200. They are bad for making the final decision, since none of your texts is in them.</p>
''', kw=['embedding model', 'MTEB', 'dimensions', 'all-MiniLM-L6-v2', 'sentence-transformers', 'text-embedding-3', 'Voyage AI', 'normalisation', 'dot product'])

K.lesson('exact', 'Exact search, and why it gets slow', f'''
<h3>Comparing with everybody in the stadium</h3>
<p>You have found a glove and are looking for the owner in a stadium. The safest way: you go to each person and hold it against their hand. You will certainly find the right one. With 40 people this is no problem. With 60,000 the match is over long before.</p>
<p>This is called exact search. The question is compared with each stored list, one by one. It never makes a mistake.</p>
{run('exact')}
<h3>The numbers</h3>
<p>Four texts with four numbers each. The question &ldquo;How do I get my money back?&rdquo; has the list 0.85, 0.15, 0.05, 0.25. Against &ldquo;refund policy&rdquo;: 0.994. Against &ldquo;return a product&rdquo;: 0.994. Shipping times: 0.274. Office address: 0.104.</p>
<p>The gap is what counts. Two are close together at the top, and then for a long time there is nothing. This is a good result. If all four were between 0.6 and 0.7, then you should be suspicious. Then the model has no real opinion.</p>
{fx('Work for exact search', 'operations per query &asymp; number of vectors &times; dimensions', 'Ten million vectors of 1,536 dimensions need about 15 billion multiply and add steps for one query.', key=True)}
<h3>When it becomes too slow</h3>
<p>Multiply the number of lists by the number of dimensions. 5,000 pieces × 384 = about two million steps. A computer does this in a few thousandths of a second. Ten million × 1,536 = 15 billion. That takes seconds, and with 100 people asking at once it stands still.</p>
<p>Many people buy a large vector database for 3,000 pieces of text. They do not need it. Up to about 100,000 pieces exact search is quick enough on an ordinary computer, and it is always right. Keep this in mind before you build something complicated.</p>
''', kw=['exact search', 'brute force', 'flat index', 'top k', 'complexity'])

K.lesson('ann', 'Approximate search: IVF and HNSW', f'''
<h3>Looking for the house in the right district</h3>
<p>You are looking for the nearest baker&rsquo;s from where you are standing. You do not measure the distance to every baker&rsquo;s in the country. You look in your district. Mostly this is right. But if you live on the edge, then the nearest one may be across the street, and there another district begins. You do not find it.</p>
<p>This is precisely the bargain. Search less, be much faster, and miss something now and then. It is called approximate nearest neighbour search.</p>
{viz('gaivf')}
<h3>The animation</h3>
<p>There are 32 points in four groups. The groups were formed once beforehand, and each has a centre. The question lies at 4 and 4, rather in between.</p>
<p>First the question is compared with the four centres only. The nearest one is chosen. Then only the 8 points in this group are measured. Altogether 12 measurements instead of 32.</p>
<p>And now the honest part. The three found were 1, 5 and 2. The three that are really nearest are 1, 11 and 13. Only one of three was found! The question lay on the edge of the district. This share is called recall, and here it is 33%.</p>
<p>Set the number of groups to be searched to 2. It gets better at once, for a few more measurements. This little wheel is called nprobe. Then move the question into the middle of a group. There one is enough.</p>
{deep('HNSW and product quantization in a little more depth', '<p>HNSW keeps a few long links on sparse upper layers and many short links on the bottom layer, which holds every vector. Greedy search on each layer moves to whichever neighbour is closer to the query, so a search touches only a few hundred vectors out of millions. Two settings matter: M, the links per vector (more links, better recall, more memory) and ef, how many candidates a search keeps (higher ef, better recall, slower). Product quantization, from Jégou and colleagues in 2011, splits each vector into pieces and replaces each piece with the id of its nearest code word. A 768 number vector can shrink to around 96 bytes, so billions of vectors fit in memory. FAISS, Meta’s library from 2017, implements all of these.</p>')}
<h3>Motorway, main road, side street</h3>
<p>The other method is used most today. It is called HNSW. Think of how you drive to a house in a strange town. First the motorway, in large jumps. Then a main road. Then the side street. Nobody drives through the whole country on side streets.</p>
<p>Each point has a few connections to its neighbours. On the top level there are only a few points with long connections, at the bottom there are all of them with short ones. The search begins at the top, jumps as close as possible, goes down one level and jumps again. For ten million points a few hundred comparisons are enough.</p>
{versus('Index types', ['', 'Flat (exact)', 'IVF', 'HNSW'], [
    ['Recall', '100%', 'Tunable with nprobe', 'Tunable with ef, usually very high'],
    ['Speed', 'Slow at scale', 'Fast', 'Very fast'],
    ['Memory', 'Vectors only', 'Vectors plus centroids', 'Vectors plus graph links'],
    ['Updates', 'Easy', 'Needs retraining when data shifts', 'Inserts are easy, deletes are harder']],
    'Flat for small sets, HNSW for most apps, IVF with quantization for billions.')}
<h3>Which one to take</h3>
<p>Few pieces: exact. Everything in the middle: HNSW, it is preset in most databases. Billions of pieces, and the memory is no longer enough: IVF together with compression.</p>
<p>And measure what you lose. Take 100 real questions, let them be searched exactly once and quickly once, and count how many of the same ones are found. If it is 97 out of 100, everything is fine. If it is 80, then turn the wheel up. Few people do this, and many of them are then surprised about their assistant.</p>
<h3>Adding and throwing away</h3>
<p>A shop does not stand still. New texts come, old ones go. With the plain list this is easy, one line more, one line less.</p>
<p>With the groups a problem creeps in. The centres were calculated in January for the texts from January. By June there are many new ones about a subject that did not exist before. They get stuffed into the nearest group, which becomes huge. The search gets slower and misses more, a little every week. So the groups have to be formed anew from time to time.</p>
<p>With the motorway net adding is easy. Throwing away is not, since others drive over this point. Most databases only put up a sign, &ldquo;closed&rdquo;, and clear it away at night. If you delete a lot, then find out how your database handles it. And if somebody demands that their data be deleted, then &ldquo;closed&rdquo; may not be enough.</p>
''', kw=['approximate nearest neighbour', 'ANN', 'IVF', 'nprobe', 'HNSW', 'graph index', 'product quantization', 'FAISS', 'recall'])

K.lesson('tools', 'Vector databases you can use', f'''
<h3>The shed, the garage and the warehouse</h3>
<p>For a few tools a shed is enough. For a car you need a garage. If you sell spare parts for the whole country, then a warehouse with a forklift truck. Nobody buys a forklift truck for a rake.</p>
{stack([
    ['Chroma', 'Simple embedded vector store for Python and JavaScript', 'Learning, prototypes, small apps'],
    ['FAISS', 'A library of fast index types, not a full database', 'Custom search inside your own service'],
    ['pgvector', 'Vector type and indexes inside PostgreSQL', 'You already use Postgres'],
    ['Qdrant, Weaviate, Milvus', 'Open source vector databases with filtering and scaling', 'Self hosted production systems'],
    ['Pinecone', 'Managed cloud vector database', 'No servers to run'],
    ['Elasticsearch, OpenSearch', 'Search engines with keyword and vector search', 'Hybrid search on existing search stacks']])}
<h3>How you choose</h3>
<p>If you only want to learn: Chroma. It lives inside your Python program, needs no server, and writes everything into a folder.</p>
<p>If you already have a PostgreSQL database: pgvector. This is the best answer for more companies than one would think. Your customers, orders and texts are then in one place, with the backups and the rights that already exist.</p>
<p>If you have many millions of pieces and people who like running servers: Qdrant, Weaviate or Milvus. If you have no such people: Pinecone, for money.</p>
<p>If your search already runs on Elasticsearch: stay there. It can do it as well now.</p>
<p>FAISS is none of these. It is only the engine, without a body. For people who build their own car.</p>
{setup('Try Chroma on your laptop', [
    ['Create a project', '<code>python -m venv .venv</code> then activate it.'],
    ['Install', '<code>pip install chromadb</code>. Its default embedding model is all-MiniLM-L6-v2, downloaded on first use.'],
    ['Run', 'Save the code below as handbook.py and run <code>python handbook.py</code>.'],
    ['Look', 'A handbook_db folder appears. Your vectors survive restarts.']])}
{api('handbook.py', CHROMA, {3: 'PersistentClient saves the data in a folder.', 5: 'Chroma embeds the documents for you.', 11: 'Metadata travels with each chunk.', 13: 'Ask by meaning: no word “borrow” in the question.', 15: 'A where filter narrows the search by metadata.'})}
<h3>A handbook in twenty lines</h3>
<p>The client gets a folder. A collection is a drawer in it. Then the texts go in, each with a number and a note about which section it comes from. The turning into numbers is done by Chroma itself, with the small model.</p>
<p>Then the question, without the word &ldquo;borrow&rdquo; being in it. And at the end a second one with a filter: only from the section &ldquo;fines&rdquo;. Filters are not a small matter. &ldquo;Search only in what this person is allowed to read&rdquo; is a filter. It has to take effect before the search and not afterwards, otherwise something slips through.</p>
{api('pgvector.sql', PGV, {2: 'Turn on the extension once per database.', 6: 'A column of 384 number vectors.', 8: 'An HNSW index for cosine distance.', 12: 'Order by distance to the query and take 5.'}, lang='sql')}
<h3>The same in a normal database</h3>
<p>The first line switches the ability on. Then a table with a column that is of the type vector(384). Then an index of the kind that you already know, with the motorway. And in the question it says: sort by distance to this list and give me five.</p>
<p>If you know SQL, nothing else is new here. You can write WHERE created_at > ... in front of it, join it with other tables, all as usual.</p>
''', kw=['Chroma', 'FAISS', 'pgvector', 'Qdrant', 'Weaviate', 'Milvus', 'Pinecone', 'Elasticsearch', 'metadata', 'filtering'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder(
    '<p>Text becomes a vector. Close vectors mean similar meaning. Store them and ask by meaning.</p>',
    '<p>Choose a model from MTEB, normalise, use Chroma or pgvector, add metadata and filters.</p>',
    '<p>HNSW settings M and ef, IVF nprobe, memory planning, re-embedding on model change, deletes and updates.</p>',
    '<p>Product quantization, GPU search with FAISS, sharding and replicas, recall against latency curves at billions of vectors.</p>')}
{grow('Search by meaning.', 'Run a vector store with metadata.', 'Design and tune vector search at scale.')}
{run('memory')}
<h3>What it needs in memory</h3>
<p>Each number takes four bytes. 100,000 texts with 384 numbers: 0.15 gigabytes. This fits on a telephone. A million with 768: 3.07. Ten million with 1,536: 61.44. For this you need a large computer, since for a quick search all of it has to lie in the main memory.</p>
<p>Then there is the trick of rounding. If each number gets one byte instead of four, 61 become 15. The results get hardly worse. With an even stronger compression a list of 768 numbers fits into 96 bytes, so a thirty-second part.</p>
<p>Work this out before you choose the model with the most dimensions. The difference between 384 and 3,072 is a factor of eight, in memory, in time and on the bill.</p>
<h3>A second example: the button drawers of Mrs Kowalczyk</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Łódź there is a shop that sells nothing but buttons. Mrs Kowalczyk has 11,000 different ones. People come with a coat on which one is missing and hold it out to her.</p>
<p>When she took over the shop from her mother, all the buttons lay sorted by name. &ldquo;Baltic amber 14&rdquo;, &ldquo;Dora&rdquo;, &ldquo;Cavalry&rdquo;. Whoever knew the name was served in ten seconds. But nobody knows the name of their button. They say, &ldquo;Something brown, a bit shiny, for a winter coat.&rdquo;</p>
<p>She begins to give each button numbers. How large, how dark, how shiny, how thick, how many holes, how old it looks. Six numbers on each drawer. If somebody holds out a button, she estimates the six numbers for it as well and looks for the drawer that comes closest. Suddenly she finds things that she herself had forgotten.</p>
<p>At first she goes through all the drawers. With 11,000 this takes until closing time. So she puts them together, over a long weekend, in 40 groups, and writes the average on a card in front of each group. Now she only compares with the 40 cards and then searches in one cabinet. Two minutes.</p>
<p>One day a man comes with a button that is neither quite brown nor quite red. She looks in the brown cabinet and gives him one that nearly fits. A week later she finds the perfect one, in the red cabinet, right at the front. Since then she always looks in two cabinets if she hesitates. With three hesitations in three. It takes longer. The man never came back, and this still annoys her.</p>
<p>In spring her nephew helps in the shop. He estimates the numbers too. But for him &ldquo;very shiny&rdquo; is an 8 and for her a 5. For three weeks they find nothing any more. &ldquo;One of us two has to do it,&rdquo; she says, &ldquo;and it has to be the same person for the drawers and for the coats.&rdquo; The nephew now makes the coffee.</p>
<p>There is a sentence that he said, though, and she kept it. &ldquo;Aunt, why do you have six numbers? Colour, size and holes would be enough.&rdquo; They try it out with 50 old coats. With three numbers 31 are found. With six 47. With twelve, which he had also suggested, 48. She stays with six.</p>
<p>And if somebody comes in and says, &ldquo;I need the Cavalry, 22 millimetres,&rdquo; then she does not measure anything at all. She goes to the old index card box of her mother&rsquo;s. For that it is still the best.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A vector database understands my documents.&rdquo; It does not even read them. It gets lists of numbers and finds similar lists. If something is found badly, then it is nearly never the database&rsquo;s fault. It is the model, or the way in which the texts were cut up, or the question. People change the database three times, and nothing gets better. Look at the texts first that come back.</p>
{lab('Your own notes search', 'Copy 20 paragraphs from your class notes or a favourite website into a list. Store them in Chroma with the page title as metadata. Ask five questions in your own words and write down whether the top result was the right paragraph. Then try a question that uses none of the words in the paragraph and see if it still works.')}
''', kw=['beginner', 'expert', 'sharding', 'quantization', 'latency'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take 20 things from a kitchen drawer. Give each three numbers from 0 to 10: how large, how sharp, how often used. Write them on slips of paper. Then think of a new object, a pizza cutter for example, give it three numbers, and calculate the three nearest ones. Are they the ones that you would have chosen too?</p>
<p>If not, then the numbers are missing something. Which fourth number would help? With this question you have understood what dimensions are.</p>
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
