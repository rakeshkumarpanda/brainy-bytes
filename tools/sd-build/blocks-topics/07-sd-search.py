# Building blocks 2.7: search. Checked against "Introduction to Information Retrieval" (Manning, Raghavan, Schuetze, Stanford:
# chapter 2 on stop lists, Porter, positions and skip pointers, chapter 8 on nDCG, chapter 11 on BM25), the Lucene classes
# BM25Similarity (k1 1.2, b 0.75, the idf with 1 +) and TieredMergePolicy (10 per tier, 5 GB), the Elastic manual (near real
# time: one second, 30 seconds idle; translog; shards 10 to 50 GB; 10,000 hits and search_after; aliases), "Lucene's Handling
# of Deleted Documents" (Elastic), the PostgreSQL manual on text search (GIN is preferred, ranking uses no global information),
# "The technology behind GitHub's new code search" (6 February 2023), "Recent code search outages" (GitHub, 4 February 2013)
# and "The Life of a Typeahead Query" (Facebook, 17 May 2010). The programs ran on PostgreSQL 16 and redis-server 7.0.15.
# Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from coreaikit import wwh, versus, recap
from pykit import chapter, run, files, grow
from sdkit import see, real, pg, story, field, cfg, setup, lab

chapter('sd-search')
K = Kit()
STEP = (2, 'Behind and around the servers', 'sd-b2', 'Queues, rate limits and search: how to do work later, how to say no in time and how to find one thing among millions.', 'Intermediate')

K.code('invert', r'''
# Build an inverted index from five tiny pages, then answer a question with two words.
import re

pages = {1: "The red teapot", 2: "Teapots and cups", 3: "A red scarf, very red",
         4: "Cup with a red lid", 5: "Two small red teapots"}
STOP = {"the", "and", "a", "with"}

def words(text):
    found = re.findall(r"[a-z]+", text.lower())           # small letters, no commas
    return [w.removesuffix("s") for w in found if w not in STOP]

index = {}
for number, text in pages.items():
    for word in sorted(set(words(text))):
        index.setdefault(word, []).append(number)         # pages come in order, so every list is sorted

for word in sorted(index):
    print(f"{word:7s}", index[word])

def both(a, b):
    i = j = steps = 0
    found = []
    while i < len(a) and j < len(b):
        steps += 1
        if a[i] == b[j]:
            found.append(a[i]); i += 1; j += 1
        elif a[i] < b[j]:
            i += 1                                        # the smaller number cannot be in the other list
        else:
            j += 1
    return found, steps

first, second = words("Red Teapots")
print("question:", first, "+", second, "-> pages, steps:", *both(index[first], index[second]))
''')

K.code('bm25', r'''
# BM25 by hand: four tiny pages and the question "red teapot".
from math import log

pages = {"A": "red teapot", "B": "teapot with red lid and cup", "C": "red red red scarf", "D": "green tea for two"}
question = ["red", "teapot"]
k1, b = 1.2, 0.75

texts = {name: text.split() for name, text in pages.items()}
N = len(texts)
average = sum(len(t) for t in texts.values()) / N

idf = {}
for word in question:
    n = sum(word in t for t in texts.values())               # pages that contain the word
    idf[word] = log(1 + (N - n + 0.5) / (n + 0.5))
    print(f"{word:7s} in {n} of {N} pages, weight {idf[word]:.4f}")

for name, text in texts.items():
    size = 1 - b + b * len(text) / average                   # 1 for a page of average length
    score, parts = 0, []
    for word in question:
        f = text.count(word)
        part = idf[word] * f * (k1 + 1) / (f + k1 * size)
        parts.append(round(part, 3))
        score += part
    print(f"{name}: length {len(text)}, size factor {size:.3f}, parts {parts}, score {score:.3f}")
''')

K.code('segments', r'''
# A tiny index made of segments that never change. New pages wait in a buffer until a refresh.
class Index:
    def __init__(self):
        self.buffer, self.segments, self.deleted = {}, [], set()
        self.next = 0

    def add(self, text):
        self.buffer[self.next] = text.split()
        self.next += 1
        return self.next - 1

    def delete(self, page):
        self.buffer.pop(page, None)
        self.deleted.add(page)                       # the segments stay as they are

    def refresh(self):
        if self.buffer:
            lists = {}
            for page, text in self.buffer.items():
                for word in set(text):
                    lists.setdefault(word, []).append(page)
            self.segments.append(lists)              # written once, never changed again
            self.buffer = {}

    def merge(self):
        together = {}
        for lists in self.segments:                  # old to new, so the lists stay sorted
            for word, pages in lists.items():
                alive = [p for p in pages if p not in self.deleted]
                together[word] = together.get(word, []) + alive
        self.segments, self.deleted = [together], set()

    def search(self, word):
        found = [p for lists in self.segments for p in lists.get(word, [])]
        return [p for p in found if p not in self.deleted]

index = Index()
def show(what):
    size = sum(len(p) for lists in index.segments for p in lists.values())
    print(f"{what:26s} teapot: {str(index.search('teapot')):13s} segments {len(index.segments)}, entries {size}, deleted {len(index.deleted)}")

index.add("red teapot")
show("added a page")
index.refresh()
show("refresh")
for text in ("blue teapot", "blue cup"):
    index.add(text)
index.refresh()
show("two more and a refresh")
index.delete(0)
index.add("green teapot")                            # a change is a delete and an add
index.refresh()
show("page 0 became page 3")
index.merge()
show("merge")
''')

K.code('shards', r'''
# One index cut into 5 shards. How much work is page 1 of the results, and how much is page 1,000?
import heapq
import random

random.seed(2)
shards = [sorted((round(random.random(), 6) for _ in range(20_000)), reverse=True) for _ in range(5)]   # scores

def page(number, size=10):
    need = number * size                                     # a shard cannot know which of its hits are too low
    sent = [hits[:need] for hits in shards]
    merged = heapq.nlargest(need, (score for part in sent for score in part))
    return merged[-size:], sum(len(part) for part in sent)

def after(score, size=10):
    sent = [[s for s in hits if s < score][:size] for hits in shards]    # a real shard jumps there
    return heapq.nlargest(size, (s for part in sent for s in part)), sum(len(part) for part in sent)

truth = sorted((s for hits in shards for s in hits), reverse=True)
for number in (1, 10, 1000):
    hits, sent = page(number)
    print(f"page {number:5d}: right {hits == truth[number * 10 - 10:number * 10]}, hits sent by all shards {sent:6d}")
last = page(999)[0][-1]
hits, sent = after(last)
print(f"page  1000 with a bookmark: right {hits == truth[9990:10000]}, hits sent {sent}")
''', long=True)

K.code('trie', r'''
# A trie for suggestions. Every node keeps the best three completions below it.
class Node:
    def __init__(self):
        self.next, self.best = {}, []

root, nodes = Node(), 1

def add(word, count):
    global nodes
    node = root
    for letter in word:
        if letter not in node.next:
            node.next[letter] = Node()
            nodes += 1
        node = node.next[letter]
        node.best = sorted(node.best + [(-count, word)])[:3]      # most wanted first, then by name

def suggest(prefix):
    node = root
    for letter in prefix:
        node = node.next.get(letter)
        if node is None:
            return []
    return [word for _, word in node.best]

for word, count in [("tea", 90), ("teapot", 60), ("teacher", 80), ("team", 95), ("ten", 40), ("toy", 70)]:
    add(word, count)
print("letters in all words:", sum(len(w) for w in ("tea", "teapot", "teacher", "team", "ten", "toy")), " nodes:", nodes)
for prefix in ("t", "te", "tea", "teap", "x"):
    print(f"{prefix:5s}", suggest(prefix))
''')

K.code('quality', r'''
# Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
from math import log2

judged = {"A": 2, "B": 1, "C": 0, "D": 0, "E": 2, "F": 0}
old = ["C", "A", "D", "B", "F"]
new = ["A", "E", "C", "B", "D"]

def precision(hits, k):
    return sum(judged[p] > 0 for p in hits[:k]) / k

def recall(hits, k):
    return sum(judged[p] > 0 for p in hits[:k]) / sum(g > 0 for g in judged.values())

def dcg(grades):
    return sum(g / log2(place + 1) for place, g in enumerate(grades, start=1))     # lower places count less

def ndcg(hits, k):
    best = sorted(judged.values(), reverse=True)[:k]
    return dcg([judged[p] for p in hits[:k]]) / dcg(best)                          # 1 is a perfect order

for name, hits in (("old", old), ("new", new)):
    print(name, hits, f"precision {precision(hits, 5):.2f}  recall {recall(hits, 5):.2f}  nDCG {ndcg(hits, 5):.3f}")
''')

PGSEARCH = r'''
# 60,000 product texts in a real Postgres. How many pages of 8 KB must be read to find one word?
import json
import os
import random

import psycopg

db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True, client_encoding="utf8")
random.seed(5)
vocabulary = [a + b for a in ("lum", "tor", "vek", "san", "mil", "dra", "pon", "kel", "bri", "zug")
              for b in ("a", "io", "en", "ur", "ix", "ola", "eth", "und", "ist", "ay")]
db.execute("CREATE TABLE product (id int PRIMARY KEY, text text)")
with db.cursor().copy("COPY product FROM STDIN") as copy:
    for i in range(60_000):
        text = " ".join(random.choices(vocabulary, k=25))
        if i % 1000 == 7:
            text += " teapots"                               # 60 of them sell teapots
        copy.write_row((i, text))
db.execute("ALTER TABLE product ADD COLUMN words tsvector GENERATED ALWAYS AS (to_tsvector('english', text)) STORED")
db.execute("VACUUM FULL ANALYZE product")


def explain(title, query):
    plan = db.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query).fetchone()[0][0]["Plan"]
    kinds, todo = [], [plan]
    while todo:
        node = todo.pop()
        kinds.append(node["Node Type"])
        todo += node.get("Plans", [])
    pages = plan["Shared Hit Blocks"] + plan["Shared Read Blocks"]
    print(f"{title:28s} rows {plan['Actual Rows']:3.0f}   pages read {pages:5d}   {kinds[-1]}")


db.execute("SET max_parallel_workers_per_gather = 0")
explain("LIKE '%teapot%'", "SELECT id FROM product WHERE text LIKE '%teapot%'")
MATCH = "SELECT id FROM product WHERE words @@ to_tsquery('english', 'teapot')"
explain("word match, no index", MATCH)
db.execute("CREATE INDEX product_words ON product USING gin (words)")
db.execute("ANALYZE product")
explain("word match, inverted index", MATCH)

print(db.execute("SELECT to_tsvector('english', 'The runners were running past two Teapots')").fetchone()[0])
print(db.execute("""SELECT to_tsvector('english', 'red red red scarf') @@ to_tsquery('english', 'red & teapot'),
                           to_tsvector('english', 'a red teapot') @@ phraseto_tsquery('english', 'teapot red')""").fetchone())
'''

SUGGEST = r'''
# Suggestions from a real Redis, in two ways: one sorted list of all words, and a small ranking for each prefix.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
searches = {"team": 95, "tea": 90, "teacher": 80, "toy": 70, "teapot": 60, "ten": 40, "table": 85, "teal": 5}

r.zadd("words", {word: 0 for word in searches})                       # equal scores, so sorted by name
print("by name  tea:", r.zrange("words", "[tea", "[tea\xff", bylex=True))

TOP = 5
for word, count in searches.items():
    for end in range(1, len(word) + 1):
        key = "top:" + word[:end]
        r.zadd(key, {word: count})
        r.zremrangebyrank(key, 0, -TOP - 1)                          # keep only the best five
print("by count te :", r.zrevrange("top:te", 0, 2))
print("by count tea:", r.zrevrange("top:tea", 0, 2))


def searched(word, times):
    for end in range(1, len(word) + 1):
        r.zincrby("top:" + word[:end], times, word)
        r.zremrangebyrank("top:" + word[:end], 0, -TOP - 1)


searched("teapot", 100)                                               # a teapot is in the news today
print("a day later :", r.zrevrange("top:te", 0, 2, withscores=True))
print("in top:t     :", r.zscore("top:t", "teapot"))
print("keys for prefixes:", len(r.keys("top:*")))
'''

ALIAS = '''
{
  "actions": [
    {"remove": {"index": "products_v1", "alias": "products"}},
    {"add": {"index": "products_v2", "alias": "products"}}
  ]
}
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('index', 'The inverted index: a list for each word', f'''
<h3>The last pages of a cookbook</h3>
<p>You have a thick cookbook and three ripe pears. You could start on page one and read each recipe until pears turn up. For 600 pages that is an evening. Nobody does it. You open the book at the end, where an alphabetical list says: pears, 41, 212, 380. Ten seconds later you are on page 212.</p>
<p>That list is the whole secret of search. The book goes from a page to its words. The list at the end goes from a word to its pages. It is the same information turned around, and so the list is called an inverted index. In this picture the recipes are your documents, the list at the end is the index, and the printer who made it once for all readers is the program that builds the index. The comparison stops at change. A cookbook is printed once. In a shop a hundred products change every minute, and a later lesson is about nothing else.</p>
<h3>What reading everything costs</h3>
<p>Take a shop with one million product pages of 2 KB of text. Together that is 2 GB. A fast processor core that compares bytes may get through about half a gigabyte per second, so one search keeps it busy for four seconds. With 100 searches per second you would need 400 cores that do nothing else, and each customer would still wait.</p>
<p>GitHub did this sum in public when it built its new code search. The fast tool ripgrep searches about 0.6 GB per second on one core. For the 115 TB of code that they wanted to cover, 2,048 cores would be busy for 96 seconds with a single query. Buying machines does not lead out of this. The work must be done before the question comes.</p>
{wwh('An inverted index is a table with one entry for each word. The entry holds the sorted list of all documents that contain the word. This list is called a posting list, and one number in it is a posting.',
     'A search then touches only the lists of the words in the question. Its cost depends on the length of these lists and not on the size of all texts.',
     'Every document is cut into words once, when it is saved. Its number is put at the end of the list of each of its words. A question with two words takes two lists and keeps the numbers that are in both.')}
<h3>Building and asking, step by step</h3>
<p>The animation has five tiny product pages. In the first half it reads them one after the other. Watch how each page adds its number to several lists, and that the lists are sorted without any sorting, simply because the pages come in order. In the second half the question arrives. Two fingers lie on the two lists. Say to yourself which finger will move before you press the button.</p>
{viz('sdsindex')}
<p>The rule of the fingers is short. If both show the same number, the page has both words, and both move on. If they differ, the smaller number can be given up, because the other list is sorted and will never again show something that small. So each step moves at least one finger, and the work is at most the length of both lists together. This walk is called an intersection of the lists.</p>
<p>Work it out once on paper with longer lists. Let red be on the pages 2, 5, 9, 14 and teapot on 5, 6, 14, 20. Compare 2 with 5 and move the first finger. 5 and 5 match. 9 and 6, move the second. 9 and 14, move the first. 14 and 14 match. The first list is at its end, and we stop. Five comparisons gave two answers, and the number 20 was never looked at.</p>
<h3>The same in a program</h3>
<p>The program builds the index for the same five pages and asks for Red Teapots. It has a small trick in it that the next lesson explains: words are written in small letters and lose an s at the end, for the pages and for the question alike.</p>
{run('invert')}
<p>The first lines print the index. Red is on four of five pages, teapot on three, and most words on one. The last line shows the question after the same treatment, red and teapot, and the answer: pages 1 and 5 after 5 steps. If you ask for cup and scarf instead, both lists exist and nothing is in both, so the result is empty after 2 steps. Ask for or in place of and, and you would walk through both lists to their ends and keep every number.</p>
<h3>Three tricks that make lists small and quick</h3>
<p>Real lists have millions of numbers, and three simple ideas keep them fast. The first is to start with the rarest word. For red teapot lid you intersect the two shortest lists first. The result is short, and the long list is only asked for a few numbers.</p>
<p>The second is to jump. Suppose teapot is on 2,000 pages and red on 100,000. Walking both lists costs up to 102,000 steps. But for each of the 2,000 numbers you can also look it up in the long list by halving it again and again, as you do in a dictionary. 100,000 can be halved about 17 times, so that is 2,000 × 17 = 34,000 steps. Search engines store little signposts in the list, called skip pointers, that say what number comes some hundred places later. If it is still too small, everything in between is jumped over.</p>
<p>The third is to store gaps. The list 1000, 1003, 1010, 1011 needs four bytes for each number if you store it plainly. Store the first number and then only the distances 3, 7 and 1, and each of them fits into one byte or less. Common words have many postings, so their gaps are small, and the longest lists shrink the most. This is only possible because the lists are sorted. The order that made the two fingers work pays a second time.</p>
<h3>What the index costs, and when you do not want one</h3>
<p>The index takes space, and it makes each write heavier. A product page with 200 different words touches 200 lists. The database chapter showed the same bargain for normal indexes: reading becomes cheap because writing does more. For a list of 300 cities none of this is worth it. Send all 300 to the browser and let it filter them. For some ten thousand short rows a plain scan in the database is often quick enough, and you save yourself a second truth that must be kept up to date.</p>
<p>An inverted index also answers only what it was built for. It knows whole words. If somebody searches for pot and expects teapot, the lists say nothing. For parts of words you index small pieces, for example all groups of three letters, called trigrams. Teapot becomes tea, eap, apo, pot. A search for eapo then takes the lists of eap and apo and checks the few pages that remain. GitHub uses a refined form of this, because programmers search for brackets and half names and not for words. The price is a larger index, since every text has many more pieces than words.</p>
<h3>A database index is not enough</h3>
<p>Many beginners think that a normal index on the text column will do the same. A normal index is sorted by the beginning of the text. It finds all titles that start with red very quickly. For the word teapot in the middle of the title it is as useless as a phone book for finding everybody whose first name is Anna. The database has to read every row. You will see it do so in the next lesson, with the number of pages it reads.</p>
<p>Keep this: search is fast because the lists were made beforehand. A question only takes the few lists it needs and walks through them with two fingers.</p>
''', kw=['inverted index', 'posting list', 'postings', 'intersection', 'skip pointers', 'delta encoding', 'gap encoding', 'trigram', 'n-gram', 'full text search'])

K.lesson('words', 'From text to words, and why the question is treated the same', f'''
<h3>The clerk with the card box</h3>
<p>An old library has a clerk who writes one card for each subject of a new book. On Monday he writes Cats, on Tuesday his colleague writes cat, and on Wednesday somebody writes KITTENS. A reader asks for cat and gets one book of three. The books are in the house, the cards are in the box, and still the reader goes home with too little. The library then writes a rule for its clerks: always the singular, always small letters, and kittens go to cats. And, this is the important half, the rule hangs at the counter as well, so that the question of the reader is turned into the same form.</p>
<p>The clerk is the part of a search engine called the analyzer. The cards are the entries of the index. The rule at the counter means that the question goes through the same analyzer as the documents. Where the comparison ends: a clerk understands what he reads. The analyzer only follows rules for letters, and it makes mistakes that no clerk would make.</p>
<h3>Six steps from a sentence to entries</h3>
<p>Take the sentence The Runners were running past two Teapots, and follow it.</p>
<p><b>Cut.</b> First the text is cut into pieces, called tokens. Between English words there is a space, so this looks easy. Then come the cases that hurt. Somebody has to decide whether T-shirt is one word or two, whether C++ is more than the letter c, and whether the part number AB-200/7 is one thing. Chinese and Japanese write without spaces at all and need a dictionary for the cut. There is no answer that is right for all, only one that fits what your customers type.</p>
<p><b>Make equal.</b> All letters become small, and marks on letters are removed or unified, so that Café and cafe meet. Usually this is right. For the names of companies you may lose something, since Apple and apple become the same.</p>
<p><b>Throw away.</b> Words such as the, and, of are in almost every text. They were called stop words and left out to save space. Early systems had lists of 200 to 300 of them, later ones 7 to 12, and web search engines have none. The reason is that compression made the long lists cheap, and that some questions consist only of such words, for example the name of the band The Who.</p>
<p><b>Cut the endings.</b> A stemmer removes endings by simple rules. The best known one, by Martin Porter, turns caresses into caress, ponies into poni and cats into cat. Poni is not a word, and it does not have to be. The stem is a meeting point, and pony comes to the same one by another rule. A lemmatizer does it with a dictionary and grammar and returns real words, so it can bring better to good. It is slower and must exist for your language.</p>
<p><b>Add relatives.</b> A list of synonyms says that sofa and couch mean the same. You can add them when you index, which makes the index larger, or when you search, which makes the question longer. The second is easier to live with, because a changed list works at once, and nothing must be built again.</p>
<p><b>Remember the place.</b> For each word the index can also store at which position it stood. Then the question "red teapot" in quotation marks can be answered: both words on the page, and the position of teapot exactly one after that of red. An index with positions is two to four times as large as one without. Most engines pay it, because positions also help with the order of the results.</p>
{table(['Step', 'What it wins', 'What it can break'], [
    ['Small letters, no accents', 'Cafe finds Café', 'Apple the company and apple the fruit become one'],
    ['Stop words out', 'Smaller lists', 'To be or not to be becomes an empty question'],
    ['Stemming', 'Teapots finds teapot', 'Words with different meaning can meet at one stem'],
    ['Synonyms', 'Couch finds sofa', 'Too many of them bury the good hits'],
    ['Positions', 'Phrases, and words close together', 'An index two to four times as large']])}
<p>Decide per field and not for the whole system. A description may be stemmed. A part number, a name or a tag should be kept as it is, in one piece. Many teams index the title twice, once exactly and once stemmed, and give the exact hit more points.</p>
<h3>A real database does all of it</h3>
<p>Postgres has a full text search inside. A column of the type tsvector holds the words of a row after the analyzer, with their positions. The question becomes a tsquery, and the sign @@ asks whether they fit together. For the index you choose GIN, which the manual calls the preferred type for text search. It has an entry for each word with a compressed list of the places where it occurs. That is our inverted index, with another name.</p>
<p>The program below fills a table with 60,000 products of 25 invented words. Sixty of them sell teapots. It then looks for them in three ways, and asks Postgres how many pages of 8 KB it had to touch each time. Times differ from machine to machine, the number of pages does not. The last two questions show the analyzer itself.</p>
{pg('pgsearch', PGSEARCH, {16: 'Every thousandth product sells teapots, in the plural.', 19: 'The words are computed by Postgres for each new or changed row. Nobody can forget it.', 30: 'Pages found in memory plus pages asked from the disk.', 35: 'A plain search inside the text.', 38: 'The inverted index.', 42: 'What the English analyzer makes of a sentence.'})}
<p>All three find the same 60 rows. The LIKE and the word match without an index read 3,981 pages, which is the whole table, about 33 MB. Then the inverted index is there, and the same question reads 62 pages. That is 64 times less, and with a table ten times as large the first number would grow ten times, while the second depends only on the number of hits.</p>
<p>The fourth line is the analyzer at work. The and were are gone as stop words. Running became run, Teapots became teapot, and each word carries its position, so teapot is number 7. Look at runner. The stemmer did not bring it to run, although a human would say that they belong together. This is the kind of mistake you must expect. The last line shows two answers with no. The first text has red three times and no teapot, so red and teapot do not fit. The second has both words, but the phrase teapot red wants them in the other order.</p>
<h3>Spelling mistakes</h3>
<p>People type tepot. No list exists for this word, so the honest answer is nothing, and the customer goes away. Engines help in two ways. They count how many letters must be changed, added or removed to get from one word to another. This number is called the edit distance, and from tepot to teapot it is 1. Then they also search for words of the index that are one or two changes away. Since that costs time and brings strange results for short words, a good rule is no mistakes for words of one or two letters, one for medium words, two for long ones. The other way is to look at what people typed next. If thousands correct tepot to teapot, a simple table of corrections beats every formula.</p>
<h3>The mistake that costs an afternoon</h3>
<p>Many teams have looked for this bug: the document is in the index, the word is in the document, and the search finds nothing. In most cases the question went through another analyzer than the text. The index has teapot, and the question asks for Teapots with a capital letter and an s. People believe that the engine is broken, or that the index is late. So the first thing to do is to print what the analyzer makes of the document and of the question, and to compare the two. Every engine has a tool for it. In Postgres it is the line with to_tsvector that you have just seen.</p>
<p>There is a second consequence. When you change the analyzer, the old entries are not changed with it. You have to build the whole index again, and the last lesson shows how to do that without a closed shop.</p>
<p>So the quality of a search is decided before anybody searches, in the way text is turned into words, and the same way must be used on both sides of the counter.</p>
{see('system-design', 'sd-db-basics', 'Database basics for design', 'How a plan is read, and what a normal index can do, from the beginning on a real Postgres.')}
''', kw=['tokenizer', 'analyzer', 'stemming', 'lemmatization', 'stop words', 'synonyms', 'phrase query', 'positions', 'tsvector', 'tsquery', 'GIN', 'edit distance', 'fuzzy search'])

K.lesson('bm25', 'BM25: which page comes first', f'''
<h3>Three witnesses</h3>
<p>A policeman asks three people about a red car with a broken left lamp. The first says: I saw a car. The second says: I saw a car, a car, a car, yes, a car. The third says: a small one with a broken left lamp. Nobody needs a formula to know who is worth listening to. The word car helps little, because the street is full of cars. Saying it four times does not make it four times more useful. The broken lamp is rare, and it decides.</p>
<p>An engine that has found 40,000 pages for red teapot stands before the same task. It can show ten. The witnesses are the pages, the words they say are the words on the page, and the usefulness of a statement is a number called the score. A witness who talks for an hour will at some time mention a lamp by chance, so long statements count a little less. The comparison ends with honesty. A policeman notices when somebody lies. The formula counts words, and a page that repeats them on purpose must be caught in another way.</p>
<h3>Counting is not enough</h3>
<p>The simplest score is to count how often the words occur. Take four tiny pages and the question red teapot. A says red teapot. B says teapot with red lid and cup. C says red red red scarf. D says green tea for two. By counting, C has 3 points, A has 2, B has 2. The scarf wins, and the shop looks silly. Three corrections repair this, and together they are the formula called BM25. It was found by trying out many formulas in the 1990s, in a system called Okapi, and it is still the standard in the search library Lucene and so in the engines built on it.</p>
<h3>First correction: rare words weigh more</h3>
<p>Let N be the number of pages and n the number of pages with the word. The weight of the word is the natural logarithm of 1 + (N − n + 0.5) ÷ (n + 0.5). It is called the inverse document frequency, idf for short. Do not fear the logarithm. It only makes sure that a word that is a thousand times rarer counts some times more and not a thousand times more. The halves keep the formula calm when n is 0.</p>
<p>In our four pages red is on 3. (4 − 3 + 0.5) ÷ (3 + 0.5) = 0.4286, and ln(1.4286) = 0.3567. Teapot is on 2. (4 − 2 + 0.5) ÷ (2 + 0.5) = 1, and ln(2) = 0.6931. So one teapot is worth almost two reds. In a real shop with a million pages the difference is much larger.</p>
<h3>Second correction: repeating helps less and less</h3>
<p>Let f be the number of times that the word is on the page. For a page of average length its part is f × (k1 + 1) ÷ (f + k1). The usual value of k1 is 1.2. Put numbers in. For f = 1 you get 2.2 ÷ 2.2 = 1. For f = 2 it is 4.4 ÷ 3.2 = 1.375. For f = 3 it is 6.6 ÷ 4.2 = 1.571. For f = 10 it is 22 ÷ 11.2 = 1.964. It never reaches k1 + 1 = 2.2, however often somebody writes the word. The second time still tells us something. The tenth tells us almost nothing.</p>
<h3>Third correction: long pages are counted down</h3>
<p>A page with 5,000 words contains everything at some place. So k1 is multiplied by a size factor, 1 − b + b × length ÷ average length, with b usually 0.75. For a page of average length it is 1. For a long one it is larger, stands below the line of the fraction and makes the part smaller. With b = 0 the length would not count at all, with b = 1 it would count in full.</p>
{fx('BM25', '<p>score = sum over the words of the question: idf × f × (k1 + 1) ÷ (f + k1 × (1 − b + b × length ÷ average length))</p><p>idf = ln(1 + (N − n + 0.5) ÷ (n + 0.5))</p>', 'N pages in all, n pages with the word, f times on this page. The usual values are k1 = 1.2 and b = 0.75.', key=True)}
<h3>The whole score of page A by hand</h3>
{steps('Red teapot on page A, which has 2 words', [
    'The four pages have 2, 6, 4 and 4 words, together 16. The average length is 4.',
    'Size factor of A: 1 − 0.75 + 0.75 × 2 ÷ 4 = 0.25 + 0.375 = 0.625.',
    'Below the line: f + k1 × 0.625 = 1 + 1.2 × 0.625 = 1.75. Above the line: 1 × 2.2 = 2.2.',
    'The fraction is 2.2 ÷ 1.75 = 1.2571. It is the same for both words, because each is there once.',
    'Red gives 0.3567 × 1.2571 = 0.448. Teapot gives 0.6931 × 1.2571 = 0.871.',
    'Together 0.3567 + 0.6931 = 1.0498, times 1.2571 is 1.320. That is the score of A.'])}
<p>Now watch the same for all four pages. The bars grow word by word. Try to guess the order before the end. Then play with k1 and b, and look at the small curve at the bottom, which shows how the points of one word grow when it is repeated.</p>
{viz('sdsbm25')}
<p>A wins with 1.320, B follows with 0.872. Both have the same two words once, and only the length makes the difference. C gets 0.560 for its three reds, which is more than one red of the short page A is worth, but it has no teapot. Set b to 0, and A and B become equal. Set k1 to 0, and three reds are worth no more than one.</p>
<h3>Checking the hand with a program</h3>
<p>The program prints each part of the formula, so you can lay your own paper beside it.</p>
{run('bm25')}
<p>The two weights are 0.3567 and 0.6931, as we found. For A the parts are 0.448 and 0.871 and the score is 1.320. For B the size factor is 1.375, because it has 6 words where 4 is normal, and each part is a third smaller than the one of page A. D has none of the words and gets 0, although tea and teapot are related for us. If you add a fifth page without either word, N grows and all weights rise a little. Every score depends on all documents, which becomes interesting when the index is cut into pieces.</p>
<h3>More than words</h3>
<p>BM25 knows the text and nothing else. In a real shop a hit in the title should count more than one in the description, so each field gets its own score and a factor, for example title × 3. A product that is sold out should go down, a popular one up, a news page should lose value with age. These signals are added to the text score or multiplied with it.</p>
<p>Large systems do it in two rounds. The first round uses a cheap score such as BM25 to pick perhaps 500 candidates from millions. The second round looks at these 500 with an expensive model that knows clicks, prices and the customer. The expensive model never sees the rest, so the first round must not lose the good pages.</p>
<p>There is also search by meaning. A model turns each text into a list of some hundred numbers, and texts with a similar meaning get similar numbers. Then car can find automobile without a synonym list. It is weak where BM25 is strong, with part numbers, names and rare words, so many systems ask both and mix the two orders.</p>
<h3>A score is not a grade</h3>
<p>People see 1.320 and ask whether that is good. It means nothing by itself. It can only be compared with the scores of other pages for the same question in the same index. A rule such as show only hits above 1.0 works for one question and hides everything for the next. If you need a border, take it relative to the best hit, and test it with real questions.</p>
<p>Three thoughts are enough to rebuild the formula: rare words say more, repetition says less each time, and long pages are counted down.</p>
''', kw=['BM25', 'tf-idf', 'idf', 'inverse document frequency', 'term frequency', 'relevance', 'ranking', 'k1', 'b', 'Okapi', 'semantic search', 'vector search', 'hybrid search', 'reranking'])

K.lesson('segments', 'Segments: how an index that never changes stays fresh', f'''
<h3>The notebook beside the encyclopedia</h3>
<p>An encyclopedia has thirty heavy volumes. A new country is founded. Nobody prints the volumes again for this. The publisher sends a thin supplement, and the owner puts it beside the others. From now on he looks into the volumes first and into the supplement after. In the next year another supplement comes, then a third. When there are ten of them, looking into each is a nuisance, and the publisher prints one new volume that contains all supplements and leaves out the countries that no longer exist.</p>
<p>The volumes and supplements are called segments in a search engine. A segment is a small complete inverted index that is written once and never changed. The printing of the common volume is called a merge. The comparison is weaker in one point. A supplement comes once a year, and a search engine writes a new segment every second.</p>
<h3>Why the lists cannot be changed in place</h3>
<p>The first lesson packed the lists tightly. Gaps instead of numbers, one byte each, all lists of one segment one after the other in one file. Now page 8,000,001 arrives with 200 different words. In place, its number would have to be put at the end of 200 lists that have no free space behind them. Everything after each of them would have to move. With 100 new pages per second you would rewrite the file 20,000 times per second.</p>
<p>So the rule is turned around. New pages are collected in memory, together with their little lists. After a while the collection is written as a new segment, in one go. A search asks all segments and puts the results together. Old files stay as they are.</p>
<p>Something that never changes has pleasant sides. Many searches can read it at the same time without any lock. The operating system can keep it in memory without fear that it is out of date. It can be copied to another machine while it is in use. You will meet the same idea in the chapter on storage engines, where databases for heavy writing are built from it.</p>
<h3>Watch pages become visible</h3>
<p>In the animation the letter a adds a page, and d2 deletes page 2. Look at the orange box first. A page in there is safe, but a search cannot find it. Then watch what a delete does to its segment, namely nothing, and when the crossed out number finally disappears.</p>
{viz('sdsseg')}
<p>Four words describe what happened. The buffer is the collection in memory. A refresh turns it into a segment, and from this moment the pages are found. A delete only puts the number on a list, and each search removes such numbers from its results. A merge writes several segments as one and leaves the deleted pages out. A changed page is a delete and an add, there is no other kind of change.</p>
<p>Compare the three examples below the picture. With a refresh after each step, pages are found soon, and the merges write 30 pages again, three times as many as there are in the end. With a refresh after five steps there was no merge at all, but at the end four pages could not be found. This is the bargain you make with one setting.</p>
<h3>A tiny engine in forty lines</h3>
<p>The program has the same parts. Look at the column with the entries. An entry is one number in one list.</p>
{run('segments')}
<p>After the first add the search for teapot finds nothing, since no segment exists. The refresh makes it visible. Two more pages come with four words together, so the entries go from 2 to 6. Then page 0 is changed into a green teapot. It gets the new number 3, and the old one goes on the list of deleted pages. The search is right at once and returns 1 and 3, but 8 entries are stored, and two of them are for a page that no longer exists. The merge brings it down to 6 entries in one segment, and the list of deleted pages is empty. If you leave out the merge, everything still works. It only becomes slower with each segment and never gives back any space.</p>
<h3>How the real engines do it</h3>
<p>In Elasticsearch, which is built on Lucene, the refresh comes every second, but only for indexes that were searched within the last 30 seconds. So a new page is found about a second after it was written. This is called near real time. The new segment is first written to the memory that the operating system keeps for files, not to the disk, because waiting for the disk each second would be too slow.</p>
<p>A segment in memory would be lost if the power fails. Therefore each write also goes to a log on the disk, called the translog, before the customer gets an answer. After a crash the log is read again and the lost segments are rebuilt. So visible and safe are two different things. A page is safe when it is in the log, and visible after the next refresh.</p>
<p>Merging is done in layers. Lucene lets about ten segments of similar size come together and then makes one of them, about ten times as large. When ten of those exist, they are merged as well. Follow a single page. If the first segments have 1 MB, the page is written again on its way to 10 MB, again to 100 MB and again to 1 GB. After 1,000 small segments it was copied three times and not a thousand times. By default a segment grows to at most 5 GB by merging, because copying giants costs more than it brings.</p>
{field('segments', [
    ('A user saves a product and does not find it in the next second', 'Shows the saved product from the database on the next page. A forced refresh for each write would create thousands of tiny segments.'),
    ('The first import of ten million pages takes days', 'Switches the refresh off during the import, writes in packets of some thousand pages, switches it on again at the end.'),
    ('Searches become slower in the hour of the nightly update', 'Sees merges fight for the disk. Spreads the updates over the night or gives the merges a limit.'),
    ('Half of the index is deleted pages', 'Looks for a job that writes all products again each night although few have changed, and lets it send only the changes.')])}
<p>The four cases have one root. Every write costs a merge later. So the best improvement is nearly always to write less often and in larger packets.</p>
<h3>Deleted pages still take part</h3>
<p>Here is a small thing that surprises people. The deleted pages remain in the lists until the merge, and so they are still counted in N and n of the BM25 formula. After a large update the scores can shift a little and shift back after the merge, although nobody touched the page you are looking at. Lucene accepts that, because an exact count would cost more than it is worth. If a test of yours compares scores to three digits, it will fail one day for this reason. Compare the order of clearly different pages.</p>
<p>The wrong belief that goes with this lesson is that delete frees space. In a busy index it adds work first. If you want to get rid of all pages of last month, do not delete them one by one. Keep one index for each month, and throw the whole index away. That is a matter of removing a few files.</p>
<p>To close the encyclopedia: write new small pieces, never change old ones, and merge them quietly when there are too many.</p>
{see('system-design', 'sd-storage-engines', 'Storage engines', 'The same idea of files that never change, used for a whole database.')}
''', kw=['segment', 'Lucene', 'refresh', 'near real time', 'merge', 'tiered merge', 'translog', 'immutable', 'deleted documents', 'write amplification', 'bulk indexing'])

K.lesson('shards', 'Many machines, one question', f'''
<h3>Six examiners and the best three essays</h3>
<p>A competition has 6,000 essays and wants the best three. One teacher cannot read them all, so six teachers get 1,000 each. In the evening each one brings a small pile to the table. The size of this pile is the interesting point. If a teacher brings only his best one, the competition can go wrong, because the best three may all have been in his thousand. So each brings three. On the table lie 18 essays, and from these the right three are chosen, with certainty.</p>
<p>The teachers are called shards. A shard is a part of the index that is a complete little index with its own documents. The table is the coordinator, a server that sends the question to all shards and merges what comes back. Sending out is called scatter, collecting is called gather. The comparison hides one thing. Teachers may have different tastes, and in a moment we will see that shards do too.</p>
<h3>When one machine is not enough</h3>
<p>An index is cut for two reasons. It does not fit any more, or one search takes too long. Take 300 million documents with 2 KB of index each. That is 600 GB. Elastic, the company behind Elasticsearch, recommends shards between 10 and 50 GB. With 30 GB you get 20 shards. They can lie on five machines with four each, and each search uses 20 processor threads at the same time, one for each shard.</p>
<p>So far this shortens the time of one search. To serve more searches per second you need copies, called replicas. If each shard exists twice, a search can take either copy, and twice as many searches fit. The copy also takes over when a machine dies. Remember it as two different screws: more shards for more data, more replicas for more questions.</p>
<h3>Cut by documents or by words</h3>
<p>There are two ways to cut. By documents, each shard has some of the documents and all words that occur in them. By words, each shard has some of the words with their complete lists.</p>
<p>By words sounds clever, since a question with two words would need two servers and not twenty. But think of red teapot. The list of red lies on one server and that of teapot on another. To compare them, a list with perhaps 100,000 numbers must travel through the network. The server that has the word new is asked by everybody. And one new document with 200 words must be written on up to 20 servers. By documents, each shard can do the whole work alone and sends only a few hits. That is why the large engines cut by documents, and pay with asking everybody.</p>
{versus('Two ways to cut an index', ['Cut by documents', 'Cut by words'], [
    ['A search asks', 'all shards', 'only the shards of its words'],
    ['Over the network goes', 'a few hits from each shard', 'long lists of numbers'],
    ['A new document touches', 'one shard', 'many shards'],
    ['Load is', 'spread evenly', 'high where the common words live']],
    'For nearly every system the answer is by documents. If all searches of a user stay inside one customer, cut by customer, and a search asks a single shard.')}
<p>The last sentence is worth money. In software for companies nobody searches over all companies at once. If the shard is chosen by the number of the company, each search goes to one shard and the other 19 can rest. The price is that a very large customer makes one shard fat.</p>
<h3>Scatter, gather and the pile on the table</h3>
<p>In the animation each shard has its hits sorted by score. Look at the orange ones, which travel to the coordinator. Then see how the merge only ever compares the front of each list. Try page 3 and count again.</p>
{viz('sdsshard')}
<p>For the first page with three results, four shards send 12 hits. For the third page each shard must send 9, because it cannot know that some of its hits belong to page 1 or 2. So 36 hits travel for three on the screen. The merge itself is cheap. The coordinator keeps the front hit of each list in a small heap, a structure that always gives the largest one quickly, takes it out and puts in the next hit from the same list.</p>
<h3>Page 1,000 and the bookmark</h3>
<p>The program does the same with 5 shards of 20,000 hits and ten results per page. It goes from page 1 to page 1,000. Then it asks for the same page 1,000 in another way: give me ten hits below the last score that I have seen.</p>
{run('shards')}
<p>For page 1 the shards send 50 hits. For page 10 it is 500. For page 1,000 they send 50,000, and 49,990 of them are thrown away. The coordinator needs memory for all of them, for each user who does this. The bookmark gets the same ten hits with 50 sent. That is why Elasticsearch refuses to go beyond 10,000 hits with page numbers unless you change a setting, and offers search_after, which is our bookmark. The price is that you can only go forward from where you are. Nobody can jump to page 700, and almost nobody wants to. Two hits can have the same score, so a real bookmark contains the score and the number of the document.</p>
<h3>The slowest teacher decides</h3>
<p>The evening ends when the last teacher has arrived. Suppose each shard is slow in 1 of 100 searches. With one shard, 1 percent of the searches are slow. With 20 shards a search is quick only if all 20 are quick: 0.99<sup>20</sup> = 0.818. So 18 percent of the searches are slow, although each single shard is as good as before. The chapter on numbers called this the tail at scale. It is the reason not to make more shards than you need. Two hundred tiny shards for 20 GB are a common mistake, and the cure is to have fewer.</p>
<p>Against the tail, set a time limit for each shard. If 19 of 20 have answered after 200 ms, you may show what you have. In a shop that is right, a missing teapot hurts nobody. In a search through contracts for a court it would be wrong, and the page has to say that the result is not complete. Engines tell you how many shards answered. Read this field. Many programs never look at it and show half a result as if it were the whole.</p>
<h3>Shards with different tastes</h3>
<p>The weight of a word in BM25 depends on how many documents contain it. Each shard counts only its own. If a shard has few teapots by chance, the word is rare there, and its pages get higher scores than the same pages elsewhere. With millions of documents that are spread by chance the differences vanish. With 50 documents in a test and five shards the order looks wrong, and people report a bug that is none. Use one shard for small indexes. It is also possible to collect the counts from all shards first, which costs one more round.</p>
<h3>You cannot simply add a shard</h3>
<p>The shard of a document is found by a calculation, usually the hash of its number modulo the number of shards. A hash turns a name into a number that looks like chance. If you change the number of shards from 20 to 21, nearly every document belongs somewhere else. So the number is fixed when the index is made, and to change it you build a new index. Plan for the size in one or two years, not for ten. Building again is routine work if you prepare it, and the last lesson prepares it.</p>
<p>What you should be able to say about it: every shard sends its best k, the coordinator merges them, deep pages multiply k, and the slowest shard sets the time.</p>
{see('system-design', 'sd-partitioning', 'Sharding and rebalancing', 'How data is spread over machines in general, and how to add a machine without moving everything.')}
''', kw=['shard', 'replica', 'scatter gather', 'coordinator', 'top k', 'heap', 'deep paging', 'search_after', 'tail latency', 'document partitioning', 'term partitioning', 'routing'])

K.lesson('typeahead', 'Typeahead: suggestions before the word is finished', f'''
<h3>The waiter who knows his guests</h3>
<p>In a small café the waiter begins to nod after your first word. You say cap, and he has already written cappuccino. He does not go through the whole menu in his head. For each beginning he knows what most people want next. When a stranger says ca, he offers cappuccino and café au lait, in this order, because the first is ordered more often.</p>
<p>The box that completes your search does the same. Your letters are the beginning of the word, called the prefix. The menu is the list of all things that people have searched for. The knowledge of what is ordered often is a count for each of them. Where the waiter is better: he sees your face and knows that you had tea yesterday. For the machine this is an extra step, and we come to it at the end.</p>
<h3>Less than a tenth of a second</h3>
<p>Two letters of a quick writer are perhaps 150 ms apart. A suggestion that comes after the next letter is a suggestion for something else. Facebook described its search box in 2010 and gave a limit: if it takes more than 100 ms, the box begins to stutter. In these 100 ms the request has to travel to the server and back. That leaves perhaps 10 to 20 ms for the work itself.</p>
<p>And there are many requests. With 5 million searches per day and 6 letters typed for each, 30 million questions for suggestions arrive. That is 347 per second on average and several times more in the evening. The search itself gets only 58 per second. So this small helper is asked more often than the system it helps, and it must be the cheapest thing you run.</p>
<h3>A tree of letters</h3>
<p>The structure for this is called a trie, from the word retrieval, and people pronounce it like try. Each node stands for a beginning. From it one branch leads to each possible next letter. The words tea, teapot, teacher and team share the path t, e, a and split after it. To find everything that begins with tea you walk three steps. The size of the dictionary does not matter for that.</p>
<p>The walk is quick. What comes after it can be slow. Below the node t there may be a million words, and you want the best three. Looking at the million each time is too much. So you do the waiter's trick and write the best three on each node beforehand. In the animation the green rings are ends of words with their counts. Watch the number of steps on the lower right, first with prepared answers, then without.</p>
{viz('sdstrie')}
<p>With the lists on the nodes, te is answered in 2 steps. Without them, 12 steps are needed, because the ten nodes below te are visited as well. In a tree with ten million words the first number is still 2. The second would be in the millions.</p>
{run('trie')}
<p>The six words have 26 letters and need only 15 nodes, because common beginnings are stored once. One of the 15 is the root. For t, te and tea the list is team, tea, teacher, since these three are the most searched. Teap has only one word below it, and x has none and returns an empty list at once. The function that adds a word passes each node on the path and keeps its three best there. A word with a count of 200 would change the lists of all its beginnings, and no other node.</p>
<p>The price is memory and heavier changes. Each node has a list of its own, and one changed count touches as many nodes as the word has letters. Since questions are far more frequent than changes, this is a good trade. You can also cap the depth. After ten or twelve letters few words are left, and looking at all of them is cheap.</p>
<h3>The same with Redis</h3>
<p>You do not have to write a trie yourself. A trie with lists on its nodes is, seen from outside, a table from a beginning to its best words. A sorted set of Redis can hold one such list. The program shows two ways. The first puts all words into one sorted set with equal scores. Redis then sorts them by name, and everything that starts with tea lies side by side. The second keeps a small ranking for each beginning.</p>
{real('suggest', SUGGEST, {10: 'All words from tea up to the last word that begins with tea. The byte ff is larger than every letter.', 16: 'The word goes into the ranking of each of its beginnings.', 17: 'Throw out everything behind the fifth place.', 18: 'The three best, the most searched first.', 24: 'One hundred more searches for the word, for each beginning.', 30: 'The count that the ranking of t has for teapot.'},
       why='It needs a Redis server.', needs=('redis',))}
<p>The first line finds all five words with tea in the order of the alphabet. That is right and not useful, since teal, which almost nobody wants, stands before team. The second way gives team, tea, teacher for te. Then a teapot is in the news and is searched 100 times more. Its count goes from 60 to 160, and it jumps to the first place.</p>
<p>The line after it shows a trap. In the ranking of the letter t the teapot has only 100. It had been thrown out there earlier, because five other words were better, and with it its 60 old searches were forgotten. A short list forgets everybody who falls out. So the full counts must live somewhere else, in a table with all words, and the small rankings are made from it. They are a copy for quick reading and never the truth.</p>
<h3>Where the counts come from</h3>
<p>Do not change the tree for each search. Write each search into a log, through a queue as in the chapter on queues. Once per hour a job adds them up, with recent days counting more than old ones, and builds a new tree. The servers load it beside the old one and switch over. Nothing is locked, and if the new tree is bad, you switch back. For news that cannot wait an hour, keep a second small tree with the words of the last minutes, and mix both answers.</p>
<p>Before anything goes into the tree it must pass a filter. A query that only one person has ever typed can be a name, an address or a password that landed in the wrong box. Take only what many different people have searched. Remove insults and slander by a list that can be changed in a minute, because one day a suggestion about a living person will be in the newspaper.</p>
<h3>Half of the speed is in the browser</h3>
<p>The best request is the one that is not sent. Wait until the writer pauses, perhaps 100 to 150 ms, before asking. This is called debouncing, and it removes most of the requests of quick writers. Keep the answers, so that a step back with the delete key costs nothing. Short beginnings are few. With the letters a to z there are 26 + 676 + 17,576 = 18,278 beginnings of up to three letters, and all of them fit into the memory of each server and into the CDN.</p>
<p>And there is an old bug to avoid. The user types te and then tea. Two requests are on the way, and the answer for te arrives last. A careless page now shows the suggestions for te under the word tea. Give each request a number, and ignore each answer that does not belong to the newest one. Facebook also loaded a user's friends into the browser as soon as the box was touched, so that the first letters needed no server at all.</p>
<p>Many people build typeahead by sending each letter to the normal search. It works with ten users. Afterwards the search cluster is busy with half words, and both become slow. Suggestions are a system of their own, with their own data, prepared in advance.</p>
<p>In short: walk one step per letter, find the answer lying there, and build the tree again elsewhere while people type.</p>
''', kw=['typeahead', 'autocomplete', 'trie', 'prefix', 'top k', 'debounce', 'ZRANGEBYLEX', 'sorted set', 'suggestions', 'search as you type', 'trending'])

K.lesson('system', 'The whole system, from the database to a good result', f'''
<h3>The library catalogue and the shelves</h3>
<p>In a library the shelves are the truth. The catalogue is only a help to find things. If a book is moved and the catalogue is not told, the reader stands before an empty place. If the catalogue burns down, that is a bad week, and it can be written again from the shelves. If the shelves burn down, the catalogue is worth nothing.</p>
<p>Your database is the shelves. The search index is the catalogue. This order decides most questions of the design. The index is a copy that may be late, that may be thrown away and that can always be built again. The comparison is only too kind in one point. A library moves a few books per day, and your shop changes thousands of prices per hour, so the way from the shelf to the catalogue has to be a machine that does not forget.</p>
<h3>How a change reaches the index</h3>
<p>The obvious way is to write twice. The program saves the product in the database and then sends it to the index. Between these two lines the server can crash, or the index can be away for a moment. Then the database says 20 euros and the search says 30, for ever, and nothing repairs it. Reversing the two lines only reverses the error.</p>
<p>The safe way has one write. The product is saved in the database, and in the same transaction a row is written into a table of changes. A worker reads this table, sends the documents to the index in packets and marks them as done. If it crashes, it starts again at the last mark. Some documents are then sent twice, which does no harm, because sending the same document again gives the same result. The later chapter on delivery teaches this pattern in full under the name outbox, and also how to read the changes directly from the log of the database.</p>
<p>One more thing can go wrong. Two changes of the same product may overtake each other, and the older one arrives last. So each document carries a version number that grows, for example the number of the change. The index takes a document only if its version is higher than the one it has.</p>
<h3>Building everything again without closing</h3>
<p>You change the analyzer, or you want more shards. Both need a new index. Nobody asks for the index by its real name. The program asks for products, and products is an alias, a second name that points to an index.</p>
{steps('From products_v1 to products_v2', [
    'Create products_v2 with the new rules. It is empty, and nobody uses it.',
    'Remember the number of the last change in the table of changes. From now on send new changes to both indexes.',
    'Copy all products from the database into v2, in packets, slowly enough that the shop does not notice.',
    'The version numbers decide when a copy and a newer change meet. The newer one wins in any order.',
    'Compare. The number of documents must be equal, and a list of 200 known questions is asked of both.',
    'Move the alias from v1 to v2 in one step. Keep v1 for some days, so that you can go back.'])}
{cfg('Moving the alias, for Elasticsearch', ALIAS, {2: 'Both changes are done in one atomic step, so no search ever meets a missing or a double name.', 3: 'Take the name away from the old index.', 4: 'Give it to the new one.'}, lang='json')}
<p>This is sent with POST to _aliases. The manual promises that the alias has no downtime and never points to both at once. Practise this path in the first month, when the index is small. A team that can build its index again at any time is not afraid of a broken index. It is also how you find out how long it takes. At 5,000 documents per second, 300 million documents need 60,000 seconds, which is almost 17 hours. You want to know this number before the bad day.</p>
<h3>Measuring whether the result is good</h3>
<p>A search that answers in 20 ms with the wrong pages is a quick disappointment. Quality can be measured. Take 200 real questions from your log, common and rare ones. For each question let people mark which pages are right, with 2 for perfect, 1 for acceptable and 0 for wrong. Then three numbers describe a version of your search.</p>
<p>Precision asks how many of the shown pages are good. Recall asks how many of all good pages were shown. Both ignore the order. The third, nDCG, looks at the order. Each page gives its mark divided by the logarithm of its place plus one, so that a good page on place one counts in full and on place five much less. The sum is divided by the sum of the best possible order. 1 is perfect.</p>
{run('quality')}
<p>The old version shows C first, which is wrong, and does not show the perfect page E at all. Two of five pages are good, so precision is 0.40. Two of the three good pages were found, so recall is 0.67. The new version finds all three and has the two perfect ones on top. Its nDCG is 0.982 and not 1, because the acceptable page B stands behind the wrong page C. If you swap these two, it becomes 1. Run this list for each change, as you run tests for code. Afterwards let a part of the real users see the new version, and compare how often they click on one of the first three results and how often they search again with other words.</p>
<p>The most useful report costs nothing: the questions with no result, sorted by how often they were asked. It shows missing synonyms, typical spelling mistakes, and things that your customers would buy if you sold them.</p>
<h3>Who may see what</h3>
<p>A search over private documents must never show a title that the person may not open. Do not filter after the search. If the ten best hits are taken away, an empty page remains although there are allowed hits behind them, and the number of hits tells a secret. Put the groups that may read a document into the document itself, and add the groups of the person as a condition to each question. The conditions are lists in the index like any other word. When a right is taken away, the index is late by some seconds, so check the right again in the database when the document is opened.</p>
<h3>A bad week in January</h3>
{story('When the search cluster fell into pieces', '17 to 28 January 2013, GitHub', '<p>GitHub had put code search on a cluster of Elasticsearch and then upgraded it during a time of trouble. Servers under heavy load were taken for dead by the others. The cluster had no rule for how many servers must agree before one of them may lead. So groups of servers formed clusters of their own, each with its own leader and its own idea of who had the data. Seven of 510 shards had lost both the main copy and the replica, and in the end 23 main shards could not be repaired. They were built again from the repositories.</p>', 'https://github.blog/news-insights/the-library/recent-code-search-outages/')}
<p>Two lessons fit to this chapter. The team could build the lost parts again, because the index was a copy and the truth lay elsewhere. And a group of servers needs a majority to choose a leader, otherwise a broken network makes two leaders. The section on distributed systems explains why it has to be more than half.</p>
<h3>When you do not need a search engine</h3>
<p>A cluster for search is a second big system with its own upgrades, its own alarms and its own bad nights. The Postgres search from the second lesson needs none of this. The index is changed in the same transaction as the row, so it is never late, and rights are normal conditions. Its limits are the order of results and the work for it. The ranking functions of Postgres use no knowledge about all documents, so there is no idf. And to rank, it has to read each row that fits, which hurts when a word has 100,000 hits.</p>
{table(['Situation', 'A good start', 'When to move on'], [
    ['A few hundred things', 'Send all of them to the browser and filter there', 'When the list takes longer than a picture to load'],
    ['Up to some million rows, one database', 'Full text search in Postgres', 'When ranking is slow or customers complain about the order'],
    ['Search is how people use the product', 'A search engine fed by the changes of the database', 'When you need a second ranking round with a model'],
    ['Logs that are searched for an hour and then thrown away', 'One index per day, deleted as a whole', 'When the memory costs more than the logs are worth']])}
<p>Choose the highest line that solves your problem. To move down later is a known path, since the database remains the truth in each of them. To run a cluster for 5,000 rows is a burden that nobody will thank you for.</p>
<h3>What to watch</h3>
<p>Measure the age of the newest change that is visible in the index. This one number shows a stuck worker, a full disk and a merge that takes too long. Then the time of a search at the 99th percentile, the share of searches with an answer from all shards, the free space on the disks, and the share of questions with no result. If the search is down, the shop should stay open. Show the categories and the best sellers, and say in one line that the search will be back soon.</p>
{ladder(
    '<p>A search engine keeps a list for each word that says on which pages it is. When you type two words, it looks for pages that are in both lists and shows the best ones first.</p>',
    '<p>I index products in an inverted index with an analyzer, and rank with BM25. The index gets its data from the database through a queue, and suggestions come from a prefix index with prepared top lists.</p>',
    '<p>I size shards for data and replicas for load, use a cursor for deep pages, and rebuild behind an alias. Changes come from an outbox with versions. I measure nDCG on judged questions and the delay from commit to visible.</p>',
    '<p>I start by asking whether search is a feature or the product. The index stays a copy that we can rebuild within a known time. I separate retrieval from ranking so both can improve alone, put access rights into the query, decide when partial results are allowed, and make quality a number that blocks a release.</p>')}
<p>Many candidates in interviews say that they put Elasticsearch there, and go on. The box is not an answer. Say how data gets into it, how late it may be, how it is built again, what a search costs over all shards and how you would know that the results are good. That is five sentences, and they are this chapter.</p>
{setup('Postgres with its command line', [
    ('Windows', 'Install Ubuntu in WSL with <code>wsl --install</code>, then follow the Linux line inside it.'),
    ('macOS', '<code>brew install postgresql@16</code>, then <code>brew services start postgresql@16</code>.'),
    ('Linux', '<code>sudo apt install postgresql</code> on Debian or Ubuntu, then <code>sudo -u postgres psql</code>.'),
    ('Python client', 'In a virtual environment: <code>pip install psycopg redis</code>.')])}
{lab('A search for your own notes', 'Put 1,000 texts into Postgres, for example your notes or the pages of a free book. Add the column with the words and the GIN index, and look at the plan of a search with EXPLAIN. Then write the index of the first lesson and the score of the third in Python over the same texts, and ask both for ten questions. Mark the hits yourself with 0, 1 and 2, and compute nDCG for both orders. At last add a trie of all words with their counts, and let a small page ask it while you type, with a pause of 120 ms and numbered requests.')}
{grow('Print what the analyzer makes of ten real questions of your product.', 'Build your index again from the database with an alias, and write down how long it takes.', 'Collect 100 questions with marks, and let nDCG run for each change of the ranking.')}
<p>A search system is a copy of the truth, arranged for questions. Keep the way from the truth to the copy safe, be able to make the copy again, and measure whether people find what they came for.</p>
{see('system-design', 'sd-delivery', 'Idempotency, exactly once, outbox and CDC', 'The safe way from a database to an index, built in full on a real Postgres.')}
''', kw=['Elasticsearch', 'OpenSearch', 'reindex', 'alias', 'outbox', 'change data capture', 'precision', 'recall', 'nDCG', 'access control', 'split brain', 'zero results', 'search quality'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Index</b>: one sorted list of pages for each word. Two fingers find what is in both.',
    '<b>Words</b>: text and question go through the same analyzer, or they never meet.',
    '<b>BM25</b>: rare words weigh more, repetition helps less each time, long pages are counted down.',
    '<b>Segments</b>: written once, visible after a refresh, cleaned up by merges.',
    '<b>Shards</b>: each sends its best k, a coordinator merges. Deep pages need a bookmark.',
    '<b>Typeahead</b>: a trie with the best words prepared on each node, built again in the background.',
    '<b>System</b>: the index is a copy. Feed it from a table of changes, rebuild behind an alias, measure quality.'],
    'Next section: data and storage, beginning with the basics of databases for design.')}
{files('Two tasks: write BM25 yourself, and merge the hits of many shards with a bookmark.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does an inverted index store?', ['For each page, its words', 'For each word, the pages that contain it', 'All pages in reverse order', 'The most popular pages'], 1, 'The last pages of a cookbook.', 'It goes from the word to the pages. From the page to its words is the text itself, and that is the direction which forces you to read everything.')
K.quiz('e', 'Which of these words gets the largest weight in BM25?', ['A word on nearly every page', 'A word on half of the pages', 'A word on three pages of a million', 'All words weigh the same'], 2, 'The broken lamp.', 'The rarer the word, the more it tells about the page. A word on nearly every page has a weight close to zero, however often it is repeated.')
K.quiz('e', 'A trie holds ten million words. How many steps does it take to reach the node of the prefix tea?', ['3', 'About 24', 'Ten million', 'As many as there are words with tea'], 0, 'One step for each letter.', 'The walk depends only on the letters typed. About 24 would be right for halving a sorted list of ten million. Visiting the words below the node is a separate matter.')
K.quiz('e', 'You add a page to a search engine, and a search a moment later does not find it. What is the most likely reason?', ['The page is lost', 'The next refresh has not happened yet', 'The index is full', 'The page is too long'], 1, 'The orange box.', 'New pages become visible with the next refresh, often after about a second. They are safe already, because they were written to a log first.')
K.quiz('m', 'The index contains teapot. A search for Teapots finds nothing, although the page is there. What went wrong?', ['The index is broken', 'The question did not go through the same analyzer as the text', 'BM25 gave the page a score of zero', 'The shard is too large'], 1, 'The rule must hang at the counter too.', 'The text was made small and lost its s, the question was not. A score only matters for pages that were found, so BM25 is not even reached.')
K.quiz('m', 'A search goes to 8 shards and wants the best 10 hits. How many must each shard send to be sure?', ['1 or 2', '10', '80', 'All of its hits'], 1, 'All of the best ones may be with one teacher.', 'Ten from each are enough, since no shard can own more than ten of the best ten. With fewer you may lose a good one. 80 is what arrives in total.')
K.quiz('m', 'What happens in a segment when a page in it is deleted?', ['The lists are written again at once', 'Nothing. The page is marked and left out of results until a merge removes it', 'The segment is thrown away', 'The page is replaced with zeros'], 1, 'A segment never changes.', 'Changing the packed lists would be expensive, so a mark is enough. The space comes back with the next merge of this segment.')
K.quiz('m', 'You need to serve three times more searches per second over the same data. What do you add?', ['More shards', 'More replicas', 'More stop words', 'More segments'], 1, 'Two different screws.', 'Each copy can answer complete searches, so more copies serve more of them. More shards make each search work on more machines at once, which helps with more data and not with more questions.')
K.quiz('h', 'Page A has the word 2 times and page B 20 times. Both have average length, k1 is 1.2. How do the points compare?', ['B has ten times more', 'B has about one and a half times as many', 'They are equal', 'A has more'], 1, 'Put f = 2 and f = 20 into f × 2.2 ÷ (f + 1.2).', 'A gets 4.4 ÷ 3.2 = 1.375 and B gets 44 ÷ 21.2 = 2.075, which is 1.5 times as much. Equal would need k1 = 0, and ten times would need a formula that only counts.')
K.quiz('h', 'The program saves a product in the database and then sends it to the index. What is the weakness?', ['It is too slow', 'If the second step fails, database and index disagree and nothing repairs it', 'The index needs the product first', 'The database is locked'], 1, 'Think of a crash between the two lines.', 'Two writes to two systems cannot succeed or fail together. A table of changes, written in the same transaction, can be read again after a crash. Sending to the index first only turns the error around.')
K.quiz('h', 'Each shard is slow in 1 percent of the cases. An index goes from 5 to 50 shards of a tenth of the size. What can happen?', ['Every search becomes ten times faster', 'More searches meet at least one slow shard, and the slow ones become common', 'Nothing changes', 'The results become more exact'], 1, 'The last teacher decides when the evening ends.', 'With 5 shards 4.9 percent of the searches meet a slow one, with 50 it is 39.5 percent. The normal search gets quicker, but the tail grows, and small shards also make the word counts less exact.')
K.quiz('x', 'A search over private files takes the ten best hits and then removes those that the person may not see. What is wrong?', ['Nothing, it is safe', 'The person may see an empty page although allowed hits exist, and the number of hits can betray secrets', 'It needs too much memory', 'BM25 does not allow it'], 1, 'Filter before you take ten.', 'All ten can be forbidden while the eleventh is allowed. The rights must be a condition of the search itself, and they are checked again when the file is opened.')

# ------------------------------------------------------------------------------------------------ worked problems
K.calc('e', 'A shop has 3 million pages of 1.5 KB. A core reads 0.5 GB per second. How many seconds does one search by reading everything take? (1 GB = 1,000,000 KB)', '9', 'Size ÷ speed.', ['3,000,000 × 1.5 KB = 4,500,000 KB.', 'That is 4.5 GB.', eq('4.5 ÷ 0.5 = 9 s')], check=9)
K.calc('e', '6 shards answer a search for page 5 with 20 results per page. How many hits travel to the coordinator?', '600', 'Each shard sends page × size.', ['5 × 20 = 100 hits from each shard.', 'There are 6 shards.', eq('6 × 100 = 600')], check=600)
K.calc('m', 'An index has 10 pages, and a word is on 1 of them. What is its weight in BM25? (three digits)', '1.992', 'ln(1 + (N − n + 0.5) ÷ (n + 0.5)).', ['N − n + 0.5 = 9.5 and n + 0.5 = 1.5.', '9.5 ÷ 1.5 = 6.3333.', eq('ln(7.3333) = 1.992')], check=1.992, tol=0.005)
K.calc('m', 'k1 = 1.2 and b = 0.75. A page has 300 words, the average is 200. The word occurs 4 times and has the weight 2. How many points does it give? (two digits)', '3.11', 'First the size factor.', ['Size factor: 0.25 + 0.75 × 300 ÷ 200 = 1.375.', 'Below the line: 4 + 1.2 × 1.375 = 5.65. Above the line: 4 × 2.2 = 8.8.', '8.8 ÷ 5.65 = 1.5575.', eq('2 × 1.5575 = 3.115')], check=3.115, tol=0.01)
K.calc('m', 'A site has 8 million searches per day. For each one 5 requests for suggestions are sent. The peak is 4 times the average. How many requests per second is the peak? (a day has 86,400 seconds, round to a whole number)', '1852', 'Average first.', ['8,000,000 × 5 = 40,000,000 per day.', '40,000,000 ÷ 86,400 = 462.96 per second.', eq('462.96 × 4 = 1,852')], check=1852, tol=1, alt=['1,852'])
K.calc('h', 'Each of 30 shards answers in time in 99.5 percent of the cases. What percent of the searches meet at least one slow shard? (one digit)', '14.0', 'Quick only if all are quick.', ['All quick: 0.995 to the power of 30.', 'That is 0.8604.', eq('1 − 0.8604 = 0.1396, so 14.0 percent')], check=13.96, tol=0.1)
K.calc('h', '200 million documents must be indexed again. The index takes 8,000 per second, and the normal changes of 500 per second go on and are sent to the new index as well. How many hours does the copy take? (one digit)', '7.4', 'The changes use a part of the speed.', ['8,000 − 500 = 7,500 per second are left for the copy.', '200,000,000 ÷ 7,500 = 26,667 seconds.', eq('26,667 ÷ 3,600 = 7.4 hours')], check=7.4, tol=0.05)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('bmtask', 'm', 'Write BM25 and sort the pages',
         '<p>Write <code>search(pages, question, k1, b)</code>. pages is a list of texts, question is a text. Words are separated by spaces, and everything is in small letters. Score each page with BM25 as in the third lesson. Return a list of pairs (position of the page, score rounded to 3 digits), the best first. Pages with a score of 0 are left out. If two pages have the same rounded score, the smaller position comes first. A word that appears twice in the question counts once.</p>',
         '''
from math import log

def search(pages, question, k1=1.2, b=0.75):
    # your code here
    return []
''', [("search(['red teapot', 'teapot with red lid and cup', 'red red red scarf', 'green tea for two'], 'red teapot')", [(0, 1.32), (1, 0.872), (2, 0.56)]), ("search(['a b', 'a b'], 'b b')", [(0, 0.182), (1, 0.182)]), ("search(['a a a', 'a b c'], 'a', 0, 0.75)", [(0, 0.182), (1, 0.182)]), ("search(['x y'], 'z')", []), ("search([], 'red')", [])],
         '''
from math import log

def search(pages, question, k1=1.2, b=0.75):
    if not pages:
        return []
    texts = [page.split() for page in pages]
    average = sum(len(t) for t in texts) / len(texts)
    scores = [0.0] * len(texts)
    for word in set(question.split()):
        n = sum(word in t for t in texts)
        idf = log(1 + (len(texts) - n + 0.5) / (n + 0.5))
        for i, t in enumerate(texts):
            f = t.count(word)
            if f:
                scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / average))
    hits = [(i, round(s, 3)) for i, s in enumerate(scores) if s > 0]
    return sorted(hits, key=lambda hit: (-hit[1], hit[0]))
''', 'Compute the weight of each word once, before you go through the pages.', '<p>The first test is the example that we did by hand. In the third k1 is 0, and the page with three a gets no more than the page with one. This solution reads all pages, so it is slow. With the inverted index of the first lesson you would only touch the pages in the lists of the words, and you would store f beside each number in the list.</p>')
K.assign('mergetask', 'h', 'Merge the hits of the shards, with a bookmark',
         '<p>Write <code>next_page(shards, size, after)</code>. shards is a list of lists. Each inner list has the hits of one shard as pairs (score, page), the highest score first, and for equal scores the smaller page number first. after is <code>None</code> or the last hit that the user has seen, as such a pair. Return the next <code>size</code> hits over all shards in the same order. Take at most <code>size</code> hits from each shard.</p>',
         '''
def next_page(shards, size, after=None):
    # your code here
    return []
''', [('next_page([[(9, 1), (5, 4)], [(8, 2), (7, 3)]], 2)', [(9, 1), (8, 2)]), ('next_page([[(9, 1), (5, 4)], [(8, 2), (7, 3)]], 2, (8, 2))', [(7, 3), (5, 4)]), ('next_page([[(5, 1), (5, 3)], [(5, 2), (4, 9)]], 2, (5, 1))', [(5, 2), (5, 3)]), ('next_page([[], [(1, 7)]], 5)', [(1, 7)]), ('next_page([[(3, 1)]], 2, (3, 1))', [])],
         '''
def next_page(shards, size, after=None):
    def place(hit):
        return (-hit[0], hit[1])
    sent = []
    for hits in shards:
        later = [h for h in hits if after is None or place(h) > place(after)]
        sent += later[:size]
    return sorted(sent, key=place)[:size]
''', 'Turn a hit into something that sorts the right way: (minus score, page).', '<p>The third test is the reason for the page number in the bookmark. Three hits have the score 5. A bookmark that only says below 5 would jump over pages 2 and 3, and nobody would ever see them. One that says 5 or below would show page 1 again. A real shard does not go through its list to find the place. It uses the bookmark as a border while it collects hits.</p>')

K.must('Inverted index', 'Word → sorted list of documents. AND walks two sorted lists. The question goes through the same analyzer as the text.')
K.must('BM25', 'idf × f (k1 + 1) ÷ (f + k1 × (1 − b + b × length ÷ average)). Rare words count more, repetition saturates, length is corrected.')
K.must('Segments', 'Written once. A refresh makes pages visible, a delete is a mark, a merge cleans up. Safe and visible are two different moments.')
K.must('Shards', 'Each shard sends its best k, the coordinator merges. More shards for data, more replicas for load, a cursor for deep pages.')
K.must('Typeahead and the copy', 'A trie with the top words on each node, rebuilt in the background. The index is a copy: feed it by an outbox, rebuild behind an alias.')

T = K.topic(
    slug='sd-search', topic='sd-search', step=STEP,
    title='Search and typeahead', short='Search', badge='2.7', minutes=130,
    lead='How to find one thing among millions in milliseconds, and put the best one first. The inverted index built by hand, from text to words with a real Postgres, BM25 worked out on paper, segments and refresh, shards with scatter and gather, suggestions with a trie and a real Redis, and the whole system from the database to a measured result.',
    desc='search engine, inverted index, posting list, tokenizer, analyzer, stemming, BM25, idf, relevance, Lucene, Elasticsearch, segments, refresh, merge, shards, replicas, scatter gather, deep paging, typeahead, autocomplete, trie, top k, nDCG, reindex, alias, Postgres full text search',
    summary='Search from the ground: the inverted index, words, BM25 by hand, segments, shards, typeahead with tries, and how the index is fed, rebuilt and judged.',
    keywords=['inverted index', 'BM25', 'segments', 'shards', 'typeahead', 'trie', 'Elasticsearch', 'full text search'],
    recap='<p>Make the lists before the question comes, treat both sides alike, weigh rare words, merge the best of each shard, and keep the index a copy that you can make again.</p>',
    added='2026-12-25')
