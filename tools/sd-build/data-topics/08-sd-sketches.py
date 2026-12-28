# Data and storage 3.8: sketches. Bloom filter, count-min sketch and HyperLogLog, with the error worked out by hand. Programs
# are written from nothing in Python, and the last one uses the HyperLogLog of a real Redis. Checked against Bloom, "Space/Time
# Trade-offs in Hash Coding with Allowable Errors", CACM July 1970 (500,000 words for hyphenation, a tenth of them need the
# dictionary on disk), Maggs and Sitaraman, "Algorithmic Nuggets in Content Delivery", ACM SIGCOMM CCR 2015 (74 percent of about
# 400 million objects asked for once, cache on the second request, byte hit rate 74 to 83 percent, 44 percent fewer disk
# writes, 40 million objects at 0.1 percent in 68.6 MB with 10 hash functions), Cormode and Muthukrishnan, "An Improved Data
# Stream Summary: The Count-Min Sketch and its Applications" (w = e / epsilon, d = ln(1 / delta), proof with Markov's
# inequality), Flajolet, Fusy, Gandouet and Meunier, "HyperLogLog", 2007 (alpha for 16 registers 0.673, 0.7213 / (1 + 1.079 / m)
# from 128 on, small range correction, standard error 1.04 / sqrt(m), a billion with 2 percent in 1.5 kB), Heule, Nunkesser and
# Hall, "HyperLogLog in Practice", 2013, and the Redis documentation of PFADD, PFCOUNT and PFMERGE (16,384 registers of 6 bits,
# 12 KB, standard error 0.81 percent). Read December 2026.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, fx
from pykit import chapter, run, files, grow
from coreaikit import recap
from sdkit import see, real, pg, redis, story, field, cfg, setup, lab, tmpl

chapter('sd-sketches')
K = Kit()


def at(src, *pairs):
    """Line notes by a piece of the line, so that they stay right when the program changes."""
    lines = src.strip('\n').split('\n')
    return {next(i for i, l in enumerate(lines, 1) if key in l): text for key, text in pairs}


K.code('bloom', r'''
import hashlib
import math

class Bloom:
    def __init__(self, keys, error):
        self.m = math.ceil(-keys * math.log(error) / math.log(2) ** 2)      # bits
        self.k = max(1, round(self.m / keys * math.log(2)))                 # hash functions
        self.bits = bytearray(self.m // 8 + 1)

    def places(self, key):
        d = hashlib.blake2b(key.encode(), digest_size=16).digest()
        a, b = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:], "big") | 1
        return [(a + i * b) % self.m for i in range(self.k)]                # two hashes make as many as we need

    def add(self, key):
        for p in self.places(key):
            self.bits[p >> 3] |= 1 << (p & 7)

    def __contains__(self, key):
        return all(self.bits[p >> 3] >> (p & 7) & 1 for p in self.places(key))

N = 20_000
for error in (0.1, 0.01, 0.001):
    f = Bloom(N, error)
    for i in range(N):
        f.add(f"user{i}@example.com")
    forgotten = sum(f"user{i}@example.com" not in f for i in range(N))
    wrong = sum(f"stranger{i}@example.com" in f for i in range(N))
    full = sum(b.bit_count() for b in f.bits) / f.m
    print(f"wanted {error:6.1%}: {f.m / N:4.1f} bits a key, {f.k:2d} hashes, {len(f.bits) / 1000:4.1f} KB, "
          f"{full:.0%} full, forgotten {forgotten}, false alarms {wrong / N:.2%}")

f = Bloom(N, 0.01)                          # the same filter, and far more keys than planned
for n in range(1, 4 * N + 1):
    f.add(f"user{n}@example.com")
    if n % N == 0:
        wrong = sum(f"stranger{i}@example.com" in f for i in range(5000))
        print(f"{n:6,} keys in a filter for 20,000: false alarms {wrong / 5000:.1%}")
''', long=True)

K.code('cms', r'''
import hashlib
import heapq
import math
import random
from collections import Counter

class CountMin:
    def __init__(self, share, chance):
        self.w = math.ceil(math.e / share)
        self.d = math.ceil(math.log(1 / chance))
        self.rows = [[0] * self.w for _ in range(self.d)]

    def places(self, key):
        d = hashlib.blake2b(key.encode(), digest_size=16).digest()
        a, b = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:], "big") | 1
        return [(a + i * b) % self.w for i in range(self.d)]

    def add(self, key):
        """Count the key and return the new estimate."""
        places = self.places(key)
        for row, p in zip(self.rows, places):
            row[p] += 1
        return min(row[p] for row, p in zip(self.rows, places))

    def count(self, key):
        return min(row[p] for row, p in zip(self.rows, self.places(key)))

random.seed(11)
names = [f"video{i}" for i in range(50_000)]
stream = random.choices(names, weights=[1 / (i + 1) for i in range(50_000)], k=200_000)

sketch, truth, top = CountMin(share=0.001, chance=0.01), Counter(stream), {}
for key in stream:
    n = sketch.add(key)
    if key in top or len(top) < 10:
        top[key] = n
    elif n > min(top.values()):                 # push out the smallest of the ten
        del top[min(top, key=top.get)]
        top[key] = n

print(f"{sketch.d} rows of {sketch.w}: {sketch.d * sketch.w:,} counters for {len(truth):,} different videos")
for key, n in sorted(top.items(), key=lambda kv: -kv[1])[:5]:
    print(f"  {key:8s} sketch {n:6,}  truth {truth[key]:6,}")
real_top = {k for k, _ in truth.most_common(10)}
print("of the ten real favourites it found", len(real_top & top.keys()))
errors = [sketch.count(k) - c for k, c in truth.items()]
print(f"never too low: {min(errors) >= 0}, average surplus {sum(errors) / len(errors):.1f}, largest {max(errors)}")
print(f"promised: at most {0.001 * len(stream):.0f} too much in 99% of the cases. kept for {sum(e <= 200 for e in errors) / len(errors):.3%}")
rare = next(k for k in truth if truth[k] == 1)
print(f"a video that was seen once: the sketch says {sketch.count(rare)}")
''', long=True)

K.code('hll', r'''
import hashlib
import math

class HyperLogLog:
    def __init__(self, bits):
        self.b, self.m = bits, 1 << bits
        self.reg = bytearray(self.m)

    def add(self, item):
        h = int.from_bytes(hashlib.blake2b(item.encode(), digest_size=8).digest(), "big")
        i = h >> (64 - self.b)                          # the first b bits choose the register
        rest = h & ((1 << (64 - self.b)) - 1)
        rank = 64 - self.b - rest.bit_length() + 1      # place of the first 1 in the rest
        self.reg[i] = max(self.reg[i], rank)

    def count(self):
        a = 0.7213 / (1 + 1.079 / self.m)
        e = a * self.m ** 2 / sum(2.0 ** -r for r in self.reg)
        empty = self.reg.count(0)
        return round(self.m * math.log(self.m / empty)) if e <= 2.5 * self.m and empty else round(e)

    def merge(self, other):
        both = HyperLogLog(self.b)
        both.reg = bytearray(map(max, self.reg, other.reg))
        return both

for bits in (7, 11, 14):
    h, line = HyperLogLog(bits), []
    done = 0
    for n in (100, 1_000, 10_000, 100_000):
        for i in range(done, n):
            h.add(f"visitor{i}")
        done = n
        line.append(f"{(h.count() - n) / n:+7.2%}")
    print(f"{h.m:6,} registers, normal error {1.04 / math.sqrt(h.m):5.2%}:  off by", " ".join(line))

monday, tuesday = HyperLogLog(11), HyperLogLog(11)
for i in range(30_000):
    monday.add(f"visitor{i}")
    tuesday.add(f"visitor{i + 20_000}")                 # 10,000 came on both days
print("monday", monday.count(), " tuesday", tuesday.count(), " both days together", monday.merge(tuesday).count(), "(truth 50000)")
for i in range(30_000):
    monday.add(f"visitor{i}")
print("all of monday's visitors once more:", monday.count())
''', long=True)

PF = r'''
import os

import redis

r = redis.Redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)


def visitors(day):                       # 40,000 each day, and half of them come back the next day
    return [f"user:{i}" for i in range(day * 20_000, day * 20_000 + 40_000)]


for day in range(7):
    people = visitors(day)
    for i in range(0, len(people), 1000):
        r.pfadd(f"day:{day}", *people[i:i + 1000])
        r.sadd(f"exact:{day}", *people[i:i + 1000])

week = [f"day:{d}" for d in range(7)]
exact = r.scard("exact:0")
print("monday exactly", exact, " by the sketch", r.pfcount("day:0"))
print("bytes of the set above 1 million:", r.memory_usage("exact:0", samples=0) > 1_000_000, " bytes of the sketch", r.strlen("day:0"))

truth = len(r.sunion([f"exact:{d}" for d in range(7)]))
print("sum of the seven days", sum(r.pfcount(d) for d in week), " which counts people twice")
print("the week exactly", truth, " by the sketches", r.pfcount(*week))
r.pfmerge("week", *week)
print("one merged sketch for the week:", r.pfcount("week"), "in", r.strlen("week"), "bytes")
print("does adding an old visitor change anything:", bool(r.pfadd("day:0", "user:1")))
'''

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('forget', 'Answers that are almost right', f'''
<h3>The doorman at the fair</h3>
<p>At the gate of a fair stands a man who is asked the same three questions every evening. Has this person been here before? What do people ask for most often? How many different visitors came today? He could write each name into a book and look it up each time. With 200 guests that works. With 200,000 the book has thousands of pages, and the queue reaches the car park while he turns them. So he thinks of tricks. He puts coloured stamps on a board, he makes a few tallies, and he remembers the rarest thing he saw. In the evening his answers are not exact, but he can tell you how far they may be off, and all his notes fit onto one card.</p>
<p>The guests are keys in a stream of events, the book is an exact set or table, and the card is a sketch. A sketch is a small data structure of a fixed size that gives approximate answers with an error that is known in advance. The comparison fails in one respect. A tired doorman makes mistakes that nobody can predict. The mistakes of a sketch come from hash functions, they follow the laws of chance, and we can calculate them with a pencil. We will do that for all three.</p>
<h3>What exactness costs</h3>
<p>Take a video site with a billion different visitor names in a month, each stored with 50 bytes, including what the table itself needs. The set of all visitors has 50 GB, and it must be in memory, because each visit asks it a question. If you want the number for each page and each day as well, you need such a set for every page and every day.</p>
<p>Could a cleverer exact method do with less? For counting different things, it cannot. Imagine a structure that knows the exact number at any time. Then you could show it any name and see whether the number rises. If it does, the name was new. So the structure can tell for each name whether it was there, which means that it contains the whole set, however it is packed. Exactness and small memory exclude each other here. Whoever wants less memory has to give up something.</p>
<h3>What we can give up</h3>
<p>Fortunately, few of these questions need exactness. A page that shows 1.2 million views may be off by one percent, and nobody will ever know. A cache that asks the database once too often loses a millisecond. What matters is the direction of the error and its size. The three sketches of this chapter differ in exactly this.</p>
{table(['Question', 'Sketch', 'How it errs'], [
    ['Have I seen this before?', 'Bloom filter', 'It sometimes says yes to something new. It never says no to something seen'],
    ['How often did this occur?', 'Count-min sketch', 'It sometimes says too much, never too little'],
    ['How many different ones were there?', 'HyperLogLog', 'Up or down, by about one percent']])}
<p>In words: the first two err to one side only, and good designs make use of that. If a wrong yes costs one extra look and a wrong no would lose data, the Bloom filter is wrong on the harmless side. HyperLogLog errs to both sides, and it is therefore good for reports and not for invoices.</p>
<h3>A stream passes only once</h3>
<p>There is a second reason for sketches beside the memory. Events arrive in a stream, perhaps 500,000 per second, and nobody can store them all first and look through them later. Every event may be touched once, for a very short time, and then it is gone. A sketch needs the same few steps for each event, whether it is the first or the ten billionth: calculate a hash, look at a few places in memory, change them. There is no table that must be enlarged in the middle of the day, and no moment at which everything stops because something has to be sorted. The speed can be planned as well as the size.</p>
<h3>The common trick</h3>
<p>All three begin with a hash function. You know it from the ring in the chapter on partitioning: it turns a name into a number that looks random, and the same name always gives the same number. Both halves of this sentence are needed. Because the number looks random, we can calculate as if we were throwing dice, whatever the names look like. Because it is always the same, a visitor who returns has no further effect in the first and the third sketch.</p>
{steps('Three questions to ask before you use a sketch', [
    '<b>What happens after a wrong answer?</b> If the next step checks it anyway, the error costs only time. If money or access depends on it, take the exact way.',
    '<b>Is the exact way really too expensive?</b> A million names in a set need some tens of megabytes. That is not a problem that needs mathematics.',
    '<b>Can the parts be put together?</b> Sketches of the same size and with the same hash functions can be merged. Ten servers each keep one, and in the evening they become one. With exact counts of different visitors this would be impossible without sending all names.'])}
<p>The third point is often the real reason. Think of the number of different visitors for each hour. You cannot add 24 such numbers, since people who came in two hours would be counted twice. But 24 sketches can be merged into one for the day, and seven days into one for the week, without ever looking at the names again. The names may have been deleted long before, and data protection is pleased as well.</p>
<h3>Approximate does not mean careless</h3>
<p>There is a feeling that a serious system must count exactly. Yet the exact numbers are often less exact than they seem. A server restarts and loses the last second. A phone sends an event twice. A visitor has two devices. An error of 0.8 percent with a known limit is more honest than a figure with nine digits and an unknown one. Write the limit beside the number, and everybody knows what they are looking at.</p>
<p>So the question for the rest of this chapter is not whether to err, but in which direction, how far, and at what price in memory.</p>
''', kw=['sketch', 'approximate counting', 'probabilistic data structure', 'streaming algorithms', 'distinct count', 'mergeable', 'error bound'])

K.lesson('bloom', 'The Bloom filter: surely not, or probably', f'''
<h3>Lamps in a hallway</h3>
<p>A hotel has a long hallway with 16 lamps. The porter agrees on a rule with himself: each guest has two lamps, found from the letters of the name. When a guest arrives, he switches on both. Later somebody asks whether Mrs Owl is in the house. The porter looks at her two lamps. If one of them is dark, she cannot have arrived, because he would have switched it on. If both are on, she is probably there. But the two lamps may also have been switched on by two other guests.</p>
<p>The hallway is a row of bits, all zero at the beginning. The rule is a set of k hash functions, each of which gives one place in the row. Adding a key sets its k bits to one. Asking looks at the same k bits. This is all there is to a Bloom filter, and it was described by Burton Bloom in 1970. The porter could ask the guest for her name if he was in doubt. The filter does not know any names. It has only lamps, and so it can never list who is there.</p>
{viz('sdbloom')}
<p>Three words switched on 5 of 16 lamps, as cat and dog share lamp 1. Asked for cat, both lamps were on, and the answer was right. For fox, lamp 8 was dark, and this single dark lamp is a proof. For bat, lamps 1 and 4 were on, one because of cat and one because of owl. The filter said probably, and it was wrong. This is called a false positive. Now play the second preset with eight words. More lamps are on, and more strangers are taken for guests.</p>
<h3>Why one side is certain</h3>
<p>Bits are only ever switched on and never off. So a key that was added finds its bits set for ever. There is no way to a false no. All the uncertainty is on the yes side. This is the property that makes the filter useful, and every use of it follows the same pattern. In front of an expensive store stands the filter. If it says no, the expensive question is not asked at all. If it says yes, you ask, and in a small share of the cases you ask for nothing.</p>
<h3>One question, step by step</h3>
<p>Follow a question through a program that has a filter in memory and a table on the disk. Asking the filter takes about a microsecond, asking the disk 100 microseconds. A thousand questions come in, and 900 of them ask for keys that do not exist. Without the filter all thousand go to the disk, which takes 100,000 microseconds. With a filter of one percent error, the 100 real keys pass, and 9 of the 900 strangers pass as well. That makes 109 questions to the disk, 10,900 microseconds, plus 1,000 for asking the filter a thousand times. The whole work has become about eight times less.</p>
<p>Now turn the numbers round. If 950 of the 1,000 questions ask for keys that exist, the filter can reject at most 50. The disk still gets about 950 questions, and the filter itself costs a little time. So the gain does not depend on the filter alone. It depends on how many questions deserve a no. Measure this share first. A filter in front of a store that nearly always finds what is asked is decoration.</p>
<h3>What it saves</h3>
<p>Bloom's own example was a program that divides English words at the end of a line. Of about 500,000 words, nine tenths follow simple rules, and one tenth, 50,000 words, needs a dictionary on the disk. The filter holds these 50,000. With an error of 1 in 16, only the 50,000 real cases and 450,000 ÷ 16 = 28,125 false alarms go to the disk, 78,125 in place of 500,000. That is 84 percent fewer disk accesses, with a filter small enough for the memory of 1970.</p>
<p>You have met the modern version of this in the chapter on storage engines. An LSM tree has many files, and a key that does not exist would have to be looked up in all of them. Each file carries a Bloom filter in memory. With 10 bits per key, about 99 of 100 useless reads are avoided. We promised to explain that number, and the next lesson keeps the promise.</p>
<h3>Build it</h3>
{run('bloom')}
<p>Read the class first. The number of bits and of hash functions are calculated from two wishes: how many keys, and what error. The method places uses a small trick. Ten different hash functions would be slow, so one long hash is cut into two numbers a and b, and the places are a, a + b, a + 2b and so on. In practice this is as good as separate functions.</p>
<p>In the output, look at the word forgotten. It is 0 each time, as it must be. The false alarms are near the values that were wanted, 9.69, 0.89 and 0.12 percent. All three filters are about half full. The memory is the surprise: 24 KB for 20,000 mail addresses at one percent. The length of the addresses does not matter at all. A filter for whole books would be just as small.</p>
<p>The second part does what happens in real systems sooner or later. The filter was built for 20,000 keys and got more. At 40,000 the false alarms were at 15 percent, at 80,000 at 68 percent. A Bloom filter does not become full in the sense of an error message. It becomes useless, slowly and silently.</p>
<h3>Yes does not mean yes</h3>
<p>The most frequent mistake in programs is to treat the answer probably as certain. Somebody checks new user names against a filter and tells the visitor that the name is taken. In one percent of the cases that is a lie. Used well, the filter lets free names through at once and checks the others in the database. The certain answer is the no. Build your program around the no.</p>
''', kw=['Bloom filter', 'false positive', 'no false negatives', 'hash functions', 'bit array', 'membership', 'double hashing', 'Burton Bloom'])

K.lesson('bloommath', 'How large must the filter be: the calculation', f'''
<h3>Darts on a board with many fields</h3>
<p>Somebody throws darts blindly at a board with 16 fields, 6 darts in all. How many fields stay empty? You cannot say which ones, but you can say about how many. Each single dart misses a given field with a chance of 15 out of 16. That all six miss it has the chance (15/16) multiplied six times, 0.679. So about 68 percent of the fields stay empty and 32 percent are hit.</p>
<p>These are three words with two lamps each in 16 lamps. The board is the row of bits, and each hash function throws a dart for each word. A human player aims, and a good hash function does not. This is exactly why we may calculate with chance.</p>
<h3>From empty fields to false alarms</h3>
<p>A stranger, a word that was never put in, throws two darts of his own. A false alarm happens if both land on fields that were already hit. Each does so with a chance of 0.321. Both together: 0.321 × 0.321 = 0.103. So with three words in 16 lamps we expect a false alarm for one stranger in ten. In the animation, 5 of 16 lamps were on, and 5/16 squared is 0.098. Close enough.</p>
<p>Now with letters, in the same order. The filter has m bits, n keys and k hash functions. There are k × n darts. A given bit stays dark with the chance (1 − 1/m)<sup>kn</sup>. For large m this is very nearly e<sup>−kn/m</sup>, where e is the number 2.718. The share of bits that are on is one minus that, and a stranger must hit them k times.</p>
{fx('False alarms of a Bloom filter', 'p ≈ (1 − e<sup>−kn/m</sup>)<sup>k</sup>', 'm bits, n keys, k hash functions. Only the ratio m/n counts, the bits for each key, and not the size of the keys.', key=True)}
{steps('Ten bits for each key and seven hash functions', [
    'Write the exponent. k × n ÷ m = 7 × 1 ÷ 10 = 0.7.',
    'Share of dark bits: e<sup>−0.7</sup> = 0.4966.',
    'Share of bits that are on: 1 − 0.4966 = 0.5034.',
    'All seven on by chance: 0.5034<sup>7</sup> = 0.0082.',
    'That is 0.82 percent, a little less than one in a hundred. Here is the number from the chapter on storage engines.'])}
<h3>How many hash functions</h3>
<p>Two forces pull in opposite directions. More hash functions mean that a stranger must pass more tests. But each key also switches on more bits, and the filter fills up, so that each test becomes easier. Somewhere between them is the best number.</p>
{viz('sdbloomk')}
<p>With one function 9.5 percent of the strangers get through. The bars fall down to seven functions and then rise again. The lowest point has a beautiful property: about half of the bits are on. One can understand that. If only a few are on, space was wasted. If nearly all are on, the tests are worth nothing. A bit tells the most when both answers are equally likely. From the condition e<sup>−kn/m</sup> = 1/2 follows k = (m/n) × 0.693, where 0.693 is the natural logarithm of 2.</p>
<h3>The other way round</h3>
<p>Normally you know the error that you can accept and want to know the memory. At the best point each test lets half of the strangers through. Seven tests let through one half multiplied seven times, which is 1/128. To reach one in a hundred you need log<sub>2</sub>(100) = 6.64 tests, so to speak, and each test costs 1 ÷ 0.693 = 1.44 bits for each key. That gives a formula you can use in your head.</p>
{fx('Memory of a Bloom filter', 'bits for each key ≈ 1.44 × log<sub>2</sub>(1 ÷ p)', 'Each time the error is to be halved, another 1.44 bits for each key are needed. Ten times fewer errors cost about 4.8 bits.', key=True)}
<p>Try it. For one percent: 1.44 × 6.64 = 9.6 bits. For one in a thousand: 1.44 × 9.97 = 14.4 bits. Compare this with the program in the last lesson, which printed 9.6 and 14.4. For a billion keys at one percent you need 9.6 billion bits, 1.2 GB. The set of names at 50 bytes each had 50 GB.</p>
{table(['Wanted error', 'Bits for each key', 'Hash functions', 'For 100 million keys'], [
    ['10 percent', '4.8', '3', '60 MB'],
    ['1 percent', '9.6', '7', '120 MB'],
    ['0.1 percent', '14.4', '10', '180 MB'],
    ['0.01 percent', '19.2', '13', '240 MB']])}
<p>How to choose from this table: multiply the error by the price of a useless question. If a million requests per second ask for unknown keys, one percent means 10,000 useless reads per second, and the extra 60 MB for a tenth of that are well spent. If there are a hundred such requests per second, take ten bits and think no further.</p>
{deep('Is the formula exactly right?', '<p>Not quite. It treats the bits as independent of one another, and they are not entirely. If one bit is on, that says a tiny bit about the others. The true error is slightly larger than the formula says, and for filters with more than a few thousand bits the difference is far below anything you can measure. For the small rows in the animation you can see it. The program measured 0.89 percent where 1 percent was wanted, partly because the number of functions is rounded to a whole number and partly by plain luck.</p>')}
<h3>More functions are not more safety</h3>
<p>People who read that hash functions reduce errors sometimes set k to 20 to be on the safe side. With 10 bits for each key, 86 percent of the bits are then on, and the error rises to about 5.5 percent. Let the program calculate m and k together from the two wishes, and never set one of them by feeling.</p>
<p>You can now work out the famous ten bits yourself, and for a billion keys as well as for a hundred, because only the ratio counts.</p>
''', kw=['false positive rate', 'bits per key', 'optimal k', 'ln 2', 'half full', 'error maths', 'Bloom filter sizing'])

K.lesson('bloomuse', 'Bloom filters at work, and what they cannot do', f'''
<h3>The librarian who waits for the second request</h3>
<p>A small library has room for few books. Each day somebody asks for a strange title from the central store, reads it once, and nobody ever wants it again. If the librarian puts each of these on the shelf, she throws out books that people like. So she makes a rule. At the first request she fetches the book and makes a small mark in her notebook, but does not give it a place on the shelf. Only at the second request does it get a place.</p>
<p>The shelf is a cache, and the notebook would have to remember every title that was ever requested. That is a task for a Bloom filter. If it errs, a book gets onto the shelf at the first request, and nothing bad has happened. In one respect the librarian is ahead: she can tear out old pages. With the filter we need another way to forget.</p>
{story('One-hit wonders', '2015, Akamai', '<p>Akamai runs a very large content delivery network. Its engineers looked at two days of traffic on one group of 45 servers, with about 400 million different objects. 74 percent of the objects were requested exactly once. Three quarters of the work of storing them on disk was for nothing. They put a Bloom filter in front of the disk cache, and an object is stored only when it is requested for the second time. The share of bytes served from the cache rose from about 74 to 83 percent. The disks had 44 percent fewer writes, and the time for reading from the disk fell by about a quarter. The paper gives an example of the size: for 40 million objects with an error of 0.1 percent, 68.6 MB and ten hash functions are enough.</p>', 'https://people.cs.umass.edu/%7Eramesh/Site/HOME_files/CCRpaper_1.pdf')}
<p>Check the last sentence with our formula. 14.4 bits × 40,000,000 = 576,000,000 bits, which is 72 million bytes, or 68.6 MB if a megabyte has 1,048,576 bytes. A calculation on paper meets the practice of a worldwide network.</p>
<h3>Where else you find them</h3>
<p>In databases that write files, each file has one, so that a read skips files that cannot have the key. In front of a cache, it protects from questions about things that do not exist. In the chapter on caching we stored the answer that a product does not exist for a few seconds. That does not help against somebody who invents a new product number for each request, because each of them is a miss and goes to the database. A filter with all real numbers answers nearly all of them without it. In a crawler, it remembers which addresses have already been visited. There, a false alarm means that a page is skipped, so one has to be willing to miss one page in a thousand.</p>
<p>And two computers can save traffic with it. One sends the other a filter of its keys, a few megabytes. The other sends back only those rows whose key passes the filter. Distributed databases use this for joins.</p>
<h3>You cannot take anything out</h3>
<p>If a guest leaves, may the porter switch off her two lamps? No. One of them may also belong to another guest, who would then be denied, and the only certain promise would be broken. A plain Bloom filter does not know how to delete.</p>
<p>There are three ways out. You can use small counters in place of bits. Adding counts up, removing counts down, and a lamp is on as long as its counter is above zero. This is a counting Bloom filter, and with four bits for each counter it needs four times the memory. Or you use a related structure such as the cuckoo filter, which stores short fingerprints of the keys and can remove them again. The third way is the most common in practice: throw the whole filter away and build a new one.</p>
<h3>Forgetting with two filters</h3>
<p>For a question such as whether something was seen in the last 24 hours, two filters are enough. Every key goes into the current one. A question looks into both. Every 24 hours the older one is thrown away, the current one becomes the older one, and an empty one begins. A key is remembered for at least 24 and at most 48 hours. Both filters stay at their planned size, because each only ever receives the keys of one day.</p>
{steps('Plan a filter for a mail service that must not send the same notice twice in a day', [
    'Count: 30 million notices per day, and the peak day has 50 million. Plan for 50 million.',
    'Direction of the error: a false alarm means that a person does not get a notice. One in 10,000 is acceptable for a birthday greeting, but not for a password reset.',
    'Memory: 1.44 × log<sub>2</sub>(10,000) = 1.44 × 13.3 = 19.2 bits. 50 million × 19.2 bits = 960 million bits = 120 MB. Two filters need 240 MB.',
    'False alarms: up to two filters are asked, so the errors nearly add up, 2 in 10,000.',
    'Decision: birthday greetings go through the filter. Password resets are checked with a unique index in the database.'])}
<h3>When the number of keys is unknown</h3>
<p>The size must be fixed at the beginning. If more keys arrive than planned, a row of filters helps: when the first one is full, begin a second one that is larger and stricter, and ask all of them. Many libraries offer this under the name scalable Bloom filter. The alternative is to watch the share of ones. At half full the filter has reached its plan. At 60 percent it is time for a new one.</p>
{field('Bloom filters', [
    ['The false alarms rise from month to month', 'More keys than planned. Measure the share of ones and rebuild in time'],
    ['After a restart, everything looks new', 'The filter was only in memory. Save it, or fill it again from the source before it answers'],
    ['Two programs do not agree about the same key', 'Different hash functions or a different text encoding. Fix both in writing, with a test example'],
    ['An attacker finds keys that all pass', 'He knows the hash function. Use one with a secret key when strangers choose the keys']])}
<h3>It is not a compressed set</h3>
<p>The filter is sometimes described as a set in little memory. Then somebody tries to list its contents, to count them exactly or to remove one. None of this works, because no key is in it. It is a gatekeeper with one certain word. Put it where a no saves you something, and leave the truth in the store behind it.</p>
''', kw=['one-hit wonder', 'Akamai', 'cache penetration', 'counting Bloom filter', 'cuckoo filter', 'scalable Bloom filter', 'rotating filters', 'deduplication'])

K.lesson('countmin', 'Counting in a table that is too small', f'''
<h3>Three tally sheets</h3>
<p>At a market somebody wants to know how often each kind of vegetable is sold. There are thousands of kinds and only small sheets with a few boxes. So she takes three sheets. On the first, the box is found from the first letter, on the second from the last letter, and on the third from the length of the word. For each sale she makes a stroke on each of the three sheets. In the evening somebody asks for leeks. All three boxes also contain strokes of other vegetables. But the box with the fewest strokes contains the fewest strangers, and so its number is the closest.</p>
<p>The sheets are rows of counters, the rules are hash functions, and the sales are events in a stream. This is the count-min sketch by Cormode and Muthukrishnan. The name says how it works: count, then take the minimum. Letters are a bad rule, because many words begin with s. A hash function spreads the words without regard to their letters.</p>
{viz('sdcms')}
<p>Sixteen words went in, and tea was there seven times. Its three counters say 9, 8 and 9, so the answer is 8, one too many. Milk came three times, and the second row got no stranger, so the answer is exactly 3. Plum came once and is counted as 4, because in every row it shares a counter with something more frequent. Four of eight answers are too high, and none is too low. In the second preset with one row it is seven of eight. With twelve counters in each row all are right.</p>
<h3>How wrong can it be</h3>
<p>We go through the proof, since it needs only one idea. Take a single row with w counters and a stream of N events. Look at one word. All other events, at most N, are spread over w counters by chance. So on average, N/w of them land in the counter of our word. With one million events and 2,719 counters that is 368 strangers on average.</p>
<p>An average says little about bad luck. Here helps a simple thought that is known as Markov's inequality. If the average income in a village is 100, at most one person in three can have 300 or more. Otherwise these people alone would raise the average above 100. In the same way, the chance that our counter has more than 2.718 times the average is at most 1 in 2.718, about 37 percent.</p>
<p>That sounds bad, and now the rows come in. Each has its own hash function, so their bad luck is independent. The minimum is too large only if all rows had bad luck at once. With five rows the chance is 0.37 multiplied five times, less than 0.7 percent.</p>
{fx('Size of a count-min sketch', 'w = 2.718 ÷ ε, &nbsp; d = ln(1 ÷ δ)', 'With a chance of at least 1 − δ, the answer is too high by at most ε × N. N is the number of all events, w the counters in a row, d the rows. Both are rounded up.', key=True)}
{steps('A sketch for a million events', [
    'Wish: at most 1,000 too much, that is ε = 0.001 of one million.',
    'Width: 2.718 ÷ 0.001 = 2,718.3, rounded up 2,719 counters.',
    'Wish: kept in 99 percent of the cases, so δ = 0.01.',
    'Rows: ln(100) = 4.6, rounded up 5.',
    'Memory: 5 × 2,719 = 13,595 counters of 4 bytes, about 54 KB. It stays the same for ten different words and for ten million.'])}
<h3>Find the favourites</h3>
<p>The error is a share of all events and not of the word itself. This has an important consequence. A video with 17,000 views that is counted 12 too high is measured excellently. A video with one view that is counted 14 is measured terribly. The sketch is good for the frequent and useless for the rare. Luckily, one mostly looks for the frequent ones: hot keys, the most played songs, addresses that send too many requests.</p>
<p>One thing is missing. The sketch contains no names, so it cannot say who the favourites are. So we keep a small list of ten names beside it. After each event we ask the sketch for the new estimate of this name. If it is larger than the smallest in the list, it takes its place.</p>
{run('cms')}
<p>The stream has 200,000 events and 28,719 different videos. The sketch with its 13,595 counters has fewer counters than there are videos. All the same, the five favourites are nearly exact, 17,621 in place of 17,609, and all ten true favourites were found. The promise was at most 200 too much in 99 percent of the cases. It was kept in 99.997 percent, because the proof assumes the worst. A single video was 618 too high. The last line is the warning: a video that was seen once is reported with 14.</p>
<h3>Use it for hot keys</h3>
<p>Here is the answer to a question that the chapter on partitioning left open. Each app server keeps a sketch and a short list for the last ten seconds. Every ten seconds it sends both to one place. There the sketches are added, counter by counter, since a sum of two tables with the same hash functions is the table for both streams. The keys that exceed a limit are told to all servers, and these keep them in their own memory or add salt.</p>
<p>For a sliding window, take one table for each ten seconds and add the last six for a minute. Old tables are thrown away. If only the frequent ones matter, there is a well known improvement: when adding, raise only those counters that are equal to the current minimum. The answers become more exact, but then tables can no longer be added so simply.</p>
{field('frequency sketches', [
    ['A quiet key is reported as busy', 'It shares counters with a hot one in every row. Compare with the limit ε × N, and do not trust anything below it'],
    ['The counts only ever grow', 'Begin a new table for each period. Otherwise yesterday\'s favourite wins for ever'],
    ['A person is blocked because of the count', 'Never by the sketch alone. It says too much, never too little. Count this one exactly first, then decide']])}
<h3>A larger table for more words is not needed</h3>
<p>A common assumption is that the table must grow with the number of different words. Look at the formula: the number of words does not appear in it. Only the share ε and the certainty δ count. What grows with the stream is the absolute error, because ε is a share of all events. If the stream becomes ten times longer and the error is to remain at 1,000, the table must become ten times wider.</p>
<p>So decide first from which size on something counts as frequent, and take a tenth of that as the error. The width follows from it.</p>
''', kw=['count-min sketch', 'heavy hitters', 'top k', 'frequency estimation', 'Markov inequality', 'epsilon', 'delta', 'hot key detection', 'conservative update'])

K.lesson('hll', 'HyperLogLog: counting without a list', f'''
<h3>The longest run of heads</h3>
<p>A friend tells you that he spent the afternoon tossing a coin and writing down how many times heads came in a row before the first tails. His record was 3. You guess that he did not play long. Another friend has a record of 15. She must have tried thousands of times, because fifteen heads in a row happen about once in 32,768 attempts. From a single number, the record, you can guess how many attempts there were.</p>
<p>The attempts are different visitors, and the coin is a hash function. Its bits look like coin tosses, so we count the zeros at the beginning until the first 1 appears. The first 1 stands at place 1 for half of all visitors, at place 2 for a quarter, and at place r for one in 2<sup>r</sup>. If the highest place so far is r, there were probably about 2<sup>r</sup> different visitors. And here is what a coin cannot do. The same visitor always has the same hash, so if he comes a thousand times, the record does not change. The coin of your friend would give a new result each time.</p>
<h3>One record is too unreliable</h3>
<p>A single lucky visitor at the beginning can have ten zeros, and the estimate jumps to a thousand with one visitor. The guess can also only be a power of two. So we do what one always does against chance: measure often and take an average. We could use many hash functions, but calculating a thousand hashes for each visitor would be slow. The better way uses one hash. Its first bits choose a register, and the rest are the coin tosses. With 4 bits there are 16 registers, and each of them sees about a sixteenth of the visitors.</p>
{viz('sdhll')}
<p>Watch the first visitors one by one. The first four bits choose the register, and in the rest we count to the first 1. Nearly every visitor sets a new record at the beginning. Later the changes become rare. For the hundred visitors in the first run, the registers in the end hold numbers between 2 and 10, and the answer is 113, 13 percent too high. In the second preset everybody comes twice, and not a single register changes.</p>
<h3>From sixteen records to one number</h3>
<p>Now the calculation. The registers in the end were 4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4 and 3. Each record M stands for a guess of 2<sup>M</sup> visitors in this register. A normal average of such guesses would be ruined by the 10, since 2<sup>10</sup> = 1,024 is larger than all others together. So another average is used, the harmonic one, in which large outliers have little weight. For this you add up the reciprocals, one half to the power of each record.</p>
{steps('Work it out with a pencil', [
    'Three registers hold 2: 3 × 1/4 = 0.75. Four hold 3: 4 × 1/8 = 0.5. Three hold 4: 3 × 1/16 = 0.1875.',
    'Two hold 5: 2 × 1/32 = 0.0625. One holds 6: 1/64 = 0.0156. Two hold 8: 2 × 1/256 = 0.0078. One holds 10: 1/1024 = 0.001.',
    'The sum is 1.524. The outlier with 10 has added only 0.001 to it.',
    'The formula: 0.673 × 16 × 16 ÷ 1.524 = 172.3 ÷ 1.524 = 113.',
    'The factor 16 × 16 has two reasons. Once for turning the sum into an average, and once because each register saw only a sixteenth of the visitors.'])}
<p>The number 0.673 is a correction. Records tend to lie a little too high, since one lucky visitor is enough, and the inventors calculated exactly how much. For 128 registers and more the correction is 0.7213 ÷ (1 + 1.079 ÷ m).</p>
{fx('HyperLogLog', 'E = α × m² ÷ (2<sup>−M₁</sup> + 2<sup>−M₂</sup> + …), &nbsp; normal error = 1.04 ÷ √m', 'm registers, M their records, α the correction. The error does not depend on the number of visitors.', key=True)}
<h3>Why the records grow so slowly</h3>
<p>Suppose the number of visitors doubles from 100 to 200. Each register now sees about 12 of them and not 6. To beat a record of 4, a visitor needs five or more tosses until the first 1, and only one in 16 has that. So on average each record grows by one when the crowd doubles. This is the reason for the powers of two in the formula, and also for the small memory. Between a hundred and a million visitors lie about 13 doublings, and the numbers in the registers rise only from about 4 to about 17. In the third preset with 400 visitors the crowd has doubled twice. The lucky high bars have not moved, the low ones have caught up, and the average record has risen from 4.5 to 6.25, close to the two steps that one expects.</p>
<h3>When few have come</h3>
<p>With ten visitors and 16 registers, several registers are still at 0, and the formula gives nonsense. In this case it is better to count the empty ones. You know that from the darts: after n throws at m fields, a share of e<sup>−n/m</sup> stays empty. Turned round, n = m × ln(m ÷ empty). If 8 of 16 registers are empty, that is 16 × ln(2) = 11.1 visitors. The original method switches to this when the estimate is below 2.5 times m and there are empty registers.</p>
<h3>It cannot tell you who</h3>
<p>Some expect that one can ask the sketch whether a certain visitor was there. That is not possible, and one can see why: 16 small numbers cannot remember 100 names. Also, one cannot remove anybody, since nobody knows which visitor set a record. And the difference of two days, those who came on Monday and not on Tuesday, can only be calculated roughly, by way of the union. The registers answer one question, and they do it with almost no memory.</p>
<p>In the next lesson we make the 16 registers into 16,384 and find out where the strange number 1.04 comes from.</p>
''', kw=['HyperLogLog', 'cardinality estimation', 'distinct count', 'leading zeros', 'register', 'harmonic mean', 'linear counting', 'Flajolet', 'alpha'])

K.lesson('hlluse', 'HyperLogLog: error, merging and Redis', f'''
<h3>Asking more people</h3>
<p>If you ask one passer-by how tall people in this town are, you learn little. The average of 100 is far better, and that of 10,000 is better still. But the improvement slows down. To halve the error, you must ask four times as many. This is the law of the square root, and it holds for heights, for opinion polls and for the registers of our sketch.</p>
<p>Each register is a passer-by who gives a rough guess. A single guess is typically wrong by about its own size, by a factor near 1. The average of m independent guesses is wrong by about 1 divided by the square root of m. The exact calculation in the paper of 2007 gives 1.04 in place of 1. Unlike people, all registers cost the same small amount of memory, so we can simply take more.</p>
{table(['Registers', 'Normal error', 'Memory with 6 bits for each'], [
    ['16', '1.04 ÷ 4 = 26 percent', '12 bytes'],
    ['1,024', '1.04 ÷ 32 = 3.25 percent', '768 bytes'],
    ['16,384', '1.04 ÷ 128 = 0.81 percent', '12,288 bytes'],
    ['65,536', '1.04 ÷ 256 = 0.41 percent', '49,152 bytes']])}
<p>To choose from it: 16,384 is a good standard, and Redis uses it. Only if you have millions of such counters is it worth going smaller. The word normal error means that about two thirds of all results lie within this distance, and about 95 percent within twice of it. So with 0.81 percent, do not be surprised by 1.5.</p>
<h3>Why such small numbers are enough</h3>
<p>A register holds only the place of the first 1. For a billion visitors and 16,384 registers, each register sees about 61,000 of them, and the record is about 16. Even with the largest numbers one can imagine it stays below 64, and 6 bits are enough for that. If the count of visitors doubles, the records grow by one. The memory thus depends on the logarithm of the logarithm of the count, and this gave the method its name.</p>
{run('hll')}
<p>In the first line, with 128 registers, the results are off by 10, 18, 9 and 19 percent. The normal error is 9, so two of the four are at about twice this value. That can happen. With 2,048 registers all are below 2 percent, and with 16,384 below half a percent. The error does not grow with the number of visitors.</p>
<p>Then come two days with 30,000 visitors each, of whom 10,000 were there on both. Added together, the days would give 61,622. The merged sketch says 51,699, and the truth is 50,000. Merging is as simple as it can be: for each register, take the larger of the two records. This is exactly the state that a single sketch would have if it had seen both days. In the last line all visitors of Monday come once more, and the number stays the same to the last digit.</p>
<h3>In Redis it is three commands</h3>
{redis('pf', PF, at(PF, ('r.pfadd(', 'PFADD adds names to the sketch. It returns 1 if a register has changed.'), ('r.sadd(', 'For comparison an exact set.'), ('sum(r.pfcount(d)', 'The wrong way: people who come on two days are counted twice.'), ('r.pfcount(*week)', 'With several keys Redis merges them for the answer.'), ('r.pfmerge(', 'And this keeps the merged sketch.')), title='pf.py, a week of visitors in Redis', why='It adds 280,000 visits to a Redis server, once exactly and once as a sketch.')}
<p>Monday had 40,000 visitors, and the sketch says 39,707, which is 0.7 percent too low. The exact set needs more than a million bytes for one day and the sketch 12,304, that is 12,288 for the registers and 16 for a header. The sum of the seven days is above 280,000. In truth 160,000 different people came in the week, and the merged sketch says 160,248. This week needs no more memory than a day.</p>
<p>The two letters PF are in honour of Philippe Flajolet, the mathematician who worked on this kind of counting for decades.</p>
<h3>Plan it</h3>
{steps('Visitors for each of 50,000 pages, for each day, kept for a year', [
    'Exact sets: a page has 2,000 different visitors a day on average, at 60 bytes each. 50,000 × 2,000 × 60 = 6 GB a day, 2.2 TB a year.',
    'Sketches of 12 KB: 50,000 × 12 KB = 600 MB a day, 219 GB a year. Better, but still a lot.',
    'Many pages have only ten visitors. Good implementations store such sketches in a compressed form of a few hundred bytes until they fill up. Redis does this by itself.',
    'After a month, merge the days into weeks and delete the days, if nobody asks for them any more.',
    'The month of any page: merge its sketches, one command, no names.'])}
{field('distinct counts', [
    ['The number for the week is smaller than for one of its days', 'The errors of two estimates. Round what you show: 1.2 million and not 1,203,417'],
    ['Two systems cannot merge their sketches', 'Different hash function or number of registers. Agree on one library for the whole company'],
    ['The finance team bills by unique users', 'Not with this. Count exactly, from the stored events'],
    ['Visitors are counted twice after logging in', 'The key was first a cookie and then a user id. No sketch can repair this']])}
<h3>Which sketch for which question</h3>
<p>Go back to the doorman. Was this one here before: a Bloom filter, 10 bits for each name, and a wrong yes in one percent. What is asked for most: a count-min sketch with a list of ten, some tens of kilobytes, never too low. How many different ones: HyperLogLog, 12 KB, about one percent up or down. If you need two of the answers, use two sketches. They are small enough.</p>
{ladder(
    '<p>If there are far too many names to write down, use tricks. Switch on lamps, make tallies on a few sheets, or remember the rarest thing you saw. The answer is nearly right, and the note fits onto one card.</p>',
    '<p>A Bloom filter says surely not or probably. A count-min sketch counts too high but never too low. HyperLogLog estimates how many different ones there were, in 12 KB.</p>',
    '<p>Choose by the direction of the error. Size the Bloom filter for the largest expected number and rebuild it in time. Start new frequency tables for each period. Merge HyperLogLogs for longer periods and never add their counts.</p>',
    '<p>All three project a stream through hash functions into a fixed state with an operation that can be merged, OR, sum and maximum. OR and maximum are idempotent, so repeated or reordered delivery does no harm to them. The sum is not, so count-min needs each event exactly once.</p>')}
{grow('Take the Bloom filter from this chapter and find by trying how many keys fit before the error reaches 5 percent. Then calculate it.', 'Extend the count-min program by a window: one table for each 10,000 events, and the top ten of the last five tables.', 'Think of a dashboard you know that shows unique users. Find out how the number is made, and whether days are added together anywhere.')}
{setup('Tools for this chapter', [
    ('Python', 'All three sketches need only the standard library.'),
    ('Redis', '<code>brew install redis</code> on macOS, <code>sudo apt install redis-server</code> on Debian, Ubuntu or Ubuntu in WSL on Windows. PFADD and its relatives are part of every normal Redis.'),
    ('The driver', '<code>pip install redis</code> in a virtual environment.')])}
{lab('Three questions to a real log', 'Take a log file with at least 100,000 lines, for example the access log of a web server of yours, or create one with a program. Answer three questions exactly with sets and dictionaries, and note the memory: which addresses came for the first time today, which ten paths were requested most, how many different addresses there were. Then answer them with your own three sketches. Make a table with question, exact answer, answer of the sketch, error, and memory of both. In the end add one sentence for each: would you use the sketch here, or is the exact way cheap enough?')}
<h3>The merge is the real gift</h3>
<p>Most people remember of this chapter that sketches save memory. In a system with many machines, the other property is worth more. A thousand servers can each fill their own, at their own speed, and in the end a simple maximum or a sum makes one out of them. No server had to wait for another one. When you meet a number that a whole fleet of machines must find together, look first for a structure that can be merged.</p>
''', kw=['HyperLogLog', 'PFADD', 'PFCOUNT', 'PFMERGE', 'standard error', 'unique visitors', 'merge', 'Redis', 'idempotent'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Sketches</b>: small and of fixed size, with an error that is known in advance. Ask first in which direction they err.',
    '<b>Bloom filter</b>: one dark bit is a proof. 10 bits for each key give about one percent of false alarms, and the best filter is half full.',
    '<b>Its limits</b>: no deleting, no listing, and it fails silently when more keys arrive than planned.',
    '<b>Count-min</b>: add in every row, answer with the smallest. Never too low, good for the frequent and useless for the rare.',
    '<b>HyperLogLog</b>: records of random bits in many registers. 12 KB, 0.81 percent, whatever the number.',
    '<b>Merging</b>: OR, sum and maximum. Sketches of days become sketches of weeks, while their numbers must never be added.'],
    'This ends the section on data and storage. Next: The trouble with distributed systems, when machines and networks fail only in part.')}
{files('Two tasks: size a Bloom filter by the rules, and count different visitors with registers.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'A Bloom filter says no. What do you know?', ['The key is probably not there', 'The key was certainly never added', 'The filter is full', 'Nothing'], 1, 'What does a dark lamp prove.', 'If the key had been added, all of its bits would be on. Only the answer yes is uncertain.')
K.quiz('e', 'A count-min sketch gives 40 for a word. How often did it really occur?', ['Exactly 40 times', 'At least 40 times', 'At most 40 times', 'Between 30 and 50 times'], 2, 'What else lands in a counter.', 'Each counter has all strokes of the word and perhaps some of strangers. So the truth is 40 or less.')
K.quiz('e', 'A visitor opens a page 500 times. How does the HyperLogLog of the page change after the first visit?', ['It rises by 499', 'Not at all', 'It becomes less exact', 'It rises by about 1 percent'], 1, 'Is the hash of the same name always the same.', 'The same hash means the same register and the same record. This is why it counts different visitors and not visits.')
K.quiz('m', 'Why must you not switch bits off in a Bloom filter in order to delete a key?', ['The bits are write protected', 'They may belong to other keys too, and those would then be denied', 'The filter would become larger', 'The hash functions would change'], 1, 'Cat and dog shared a lamp.', 'The filter would lose its only certain promise. Counters in place of bits, or a new filter, solve the task.')
K.quiz('m', 'A Bloom filter was built for 1 million keys and now holds 4 million. What do you notice?', ['An error message', 'Keys are forgotten', 'Most strangers are waved through, and the store behind it gets nearly all questions', 'It becomes slower to ask'], 2, 'Look at the second half of the program.', 'It never forgets and never complains. It only loses its use. Watch the share of ones.')
K.quiz('m', 'You have 24 HyperLogLogs, one for each hour. How do you get the different visitors of the day?', ['Add the 24 numbers', 'Take the largest number', 'Merge the registers by maximum and then calculate', 'It is impossible'], 2, 'People come in several hours.', 'Adding counts those people several times. The merged sketch is the same as if one sketch had watched the whole day.')
K.quiz('m', 'With 10 bits for each key somebody sets 20 hash functions in place of 7. What happens?', ['Fewer false alarms', 'More false alarms, because the filter is too full', 'Keys are forgotten', 'Nothing changes'], 1, 'Where is the lowest point of the curve.', 'Each key now sets up to 20 bits, and about 86 percent of all bits are on. The tests have become easy. 0.86 to the power of 20 is about 5 percent.')
K.quiz('m', 'You want to halve the error of a HyperLogLog. How many registers do you need?', ['Twice as many', 'Four times as many', 'Eight times as many', 'One more bit in each register'], 1, 'The law of the square root.', 'The error is 1.04 ÷ √m, and √4 = 2. Larger registers would only allow larger counts.')
K.quiz('h', 'Events can be delivered twice. Which sketch suffers from it?', ['The Bloom filter', 'HyperLogLog', 'The count-min sketch', 'All three'], 2, 'Which operation is not the same when done twice.', 'Setting a bit twice and taking a maximum twice change nothing. Adding one twice counts too much. So the events for a count-min sketch need duplicates removed first.')
K.quiz('h', 'A login service uses a Bloom filter of revoked tokens. If the filter says yes, the token is refused. What is wrong with that?', ['Revoked tokens may slip through', 'About one percent of the valid users are thrown out', 'The filter is too slow', 'Nothing, it is a good design'], 1, 'In which direction does it err.', 'Revoked tokens are always recognised, that part is safe. But a false alarm hits an innocent user. After a yes, the exact list must be asked.')
K.quiz('h', 'A count-min sketch with ε = 0.001 has seen 50 million events. A key is reported with 30,000. What can you say?', ['It is certainly a hot key', 'It may well be a rare key, since up to 50,000 too much are within the promise', 'The sketch is broken', 'The true value is between 29,000 and 31,000'], 1, 'Calculate ε × N.', '0.001 × 50,000,000 = 50,000. A value below that says nothing. Make the table wider or count shorter periods.')
K.quiz('x', 'A shop wants to show the number of different buyers of each product, and pay suppliers by exactly this number. What do you propose?', ['HyperLogLog for both', 'HyperLogLog for the page, and an exact count from the stored orders for the payment', 'A Bloom filter for both', 'Exact sets in memory for both'], 1, 'Who is hurt by an error of one percent.', 'The page is asked constantly and may be off a little. The payment is calculated once a month and must be right, and the orders are in the database anyway.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'A Bloom filter has 40 percent of its bits on and uses 3 hash functions. What share of strangers causes a false alarm? In percent, one digit after the point.', '6.4', 'All three must hit a one.', ['Each test is passed with a chance of 0.4.', '0.4 × 0.4 × 0.4 = 0.064.', eq('6.4 percent')], check=6.4, tol=0.05)
K.calc('m', 'A filter has 8 bits for each key and 4 hash functions. What is the share of bits that are on? In percent, one digit after the point. (e to the power of −0.5 is 0.6065.)', '39.3', 'The exponent is k ÷ (bits for each key).', ['4 ÷ 8 = 0.5.', 'Dark: 0.6065.', eq('1 − 0.6065 = 39.3 percent')], check=39.3, tol=0.1)
K.calc('m', 'How many megabytes (one million bytes) does a Bloom filter for 200 million keys with an error of 1 percent need? Use 9.6 bits for each key.', '240', 'Bits first, then bytes.', ['200,000,000 × 9.6 = 1,920,000,000 bits.', '÷ 8 = 240,000,000 bytes.', eq('240 MB')], check=240)
K.calc('m', 'A count-min sketch should be at most 500 too high for 2 million events. How many counters does each row need? Use 2.71828 and round up.', '10874', 'First ε.', ['ε = 500 ÷ 2,000,000 = 0.00025.', '2.71828 ÷ 0.00025 = 10,873.1.', eq('rounded up 10,874')], check=10874)
K.calc('m', 'What is the normal error of a HyperLogLog with 4,096 registers? In percent, three digits after the point.', '1.625', 'The square root of 4,096 is 64.', ['√4,096 = 64.', '1.04 ÷ 64 = 0.01625.', eq('1.625 percent')], check=1.625, tol=0.001)
K.calc('h', 'A HyperLogLog with 4 registers holds the records 3, 2, 4 and 2. Calculate α × m² ÷ sum with α = 0.5 (made up for this example). One digit after the point.', '11.6', 'Add one half to the power of each record.', ['1/8 + 1/4 + 1/16 + 1/4 = 0.6875.', '0.5 × 16 = 8.', eq('8 ÷ 0.6875 = 11.6')], check=11.6, tol=0.05)
K.calc('h', 'Of 1,000 registers, 368 are still empty. About how many different visitors came? Use n = m × ln(m ÷ empty), and round to whole hundreds.', '1000', 'What is 1,000 ÷ 368.', ['1,000 ÷ 368 = 2.717.', 'ln(2.717) ≈ 1.0.', eq('1,000 × 1.0 = 1,000')], check=1000, tol=1)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('bloomplan', 'm', 'Size a Bloom filter',
         '<p>Write <code>plan(keys, error)</code>. It returns the pair (m, k): the number of bits <code>−keys × ln(error) ÷ ln(2)²</code>, rounded up, and the number of hash functions <code>m ÷ keys × ln(2)</code>, rounded to a whole number and at least 1. Then write <code>alarms(m, k, keys)</code>, which returns the expected share of false alarms <code>(1 − e<sup>−k × keys ÷ m</sup>)<sup>k</sup></code>, rounded to 4 digits. At last write <code>too_full(m, k, keys, limit)</code>, which returns the smallest number of keys that is a multiple of <code>keys</code> and has more alarms than <code>limit</code>.</p>',
         '''
import math


def plan(keys, error):
    # your code here
    return 0, 0


def alarms(m, k, keys):
    # your code here
    return 0.0


def too_full(m, k, keys, limit):
    # your code here
    return 0
''', [('plan(1000, 0.01)', (9586, 7)), ('plan(1000, 0.9)[1]', 1),
      ('alarms(10000, 7, 1000)', 0.0082), ('alarms(16, 2, 3)', 0.0978),
      ('too_full(9586, 7, 1000, 0.1)', 2000), ('too_full(9586, 7, 1000, 0.5)', 4000)],
         '''
import math


def plan(keys, error):
    m = math.ceil(-keys * math.log(error) / math.log(2) ** 2)
    return m, max(1, round(m / keys * math.log(2)))


def alarms(m, k, keys):
    return round((1 - math.exp(-k * keys / m)) ** k, 4)


def too_full(m, k, keys, limit):
    n = keys
    while alarms(m, k, n) <= limit:
        n += keys
    return n
''', 'math.log is the natural logarithm, and math.exp is e to the power of its argument.', '<p>The last two tests are the ones to remember. Twice the planned number of keys turns one percent into about sixteen, and four times makes more than half of all strangers pass. A filter should therefore always be planned for the largest day and watched.</p>')
K.assign('registers', 'h', 'Count with registers',
         '<p>The hash values are given as texts of bits, so that everything can be checked by hand. Write <code>add(regs, bits, b)</code>. The first <code>b</code> bits choose the register, the rest are read up to the first 1, and its place, beginning with 1, is the rank. If there is no 1 in the rest, the rank is its length plus 1. Return a new list in which this register holds the larger of old value and rank. Write <code>merge(x, y)</code>, which returns the registers for both together. Write <code>estimate(regs, alpha)</code>: E = alpha × m² ÷ sum of 2 to the power of −M. If E is at most 2.5 × m and at least one register is 0, return m × ln(m ÷ number of zeros) instead. Round to one digit.</p>',
         '''
import math


def add(regs, bits, b):
    # your code here
    return regs


def merge(x, y):
    # your code here
    return x


def estimate(regs, alpha):
    # your code here
    return 0.0
''', [('add([0, 0, 0, 0], "10001", 2)', [0, 0, 3, 0]), ('add([0, 0, 5, 0], "10001", 2)', [0, 0, 5, 0]),
      ('add([0, 0], "0000", 1)', [4, 0]), ('merge([1, 4, 0], [2, 3, 0])', [2, 4, 0]),
      ('estimate([1, 0, 0, 2], 0.7)', 2.8), ('estimate([3, 2, 4, 2], 0.5)', 11.6),
      ('estimate([4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)', 113.0)],
         '''
import math


def add(regs, bits, b):
    i, rest = int(bits[:b], 2), bits[b:]
    rank = rest.find("1") + 1 or len(rest) + 1
    out = list(regs)
    out[i] = max(out[i], rank)
    return out


def merge(x, y):
    return [max(a, b) for a, b in zip(x, y)]


def estimate(regs, alpha):
    m, empty = len(regs), regs.count(0)
    e = alpha * m * m / sum(2.0 ** -r for r in regs)
    if e <= 2.5 * m and empty:
        e = m * math.log(m / empty)
    return round(e, 1)
''', 'find returns −1 if there is no 1, and −1 + 1 is 0, which counts as false.', '<p>The last test uses the registers of the animation, and the answer is the same 113. With merge and add you have a complete HyperLogLog. A real one only takes more registers and a proper 64 bit hash.</p>')

K.must('Which sketch', 'Seen before: Bloom. How often: count-min. How many different: HyperLogLog.')
K.must('Bloom filter', 'No is certain, yes is probable. 1.44 × log2(1/p) bits for each key, about 10 for one percent, half full at best.')
K.must('Count-min', 'Take the smallest of the rows. Never too low, too high by at most ε × N in most cases. Only the frequent ones are measured well.')
K.must('HyperLogLog', 'Records of leading zeros in m registers, error 1.04 ÷ √m. Redis: 12 KB and 0.81 percent.')
K.must('Merge, do not add', 'OR, sum and maximum put sketches together. Numbers of different visitors must never be added.')

T = K.topic(
    slug='sd-sketches', topic='sd-sketches', step=(2, 'Data on many machines', 'sd-d2', 'Copies of the same data and what happens when they disagree, data divided over many machines, how real databases grow, and counting with very little memory.', 'Intermediate'),
    title='Sketches: Bloom, count-min and HyperLogLog', short='Sketches', badge='3.8', minutes=130,
    lead='How to answer questions about billions of things with a few kilobytes. You build the three famous sketches from nothing, work out their errors with a pencil, see them fail when they are used wrongly, and count a week of visitors in a real Redis with 12 KB.',
    desc='Bloom filter, false positive rate, bits per key, counting Bloom filter, count-min sketch, heavy hitters, top k, HyperLogLog, cardinality estimation, distinct count, PFADD, PFCOUNT, PFMERGE, merge, error bound, probabilistic data structures',
    summary='Bloom filter, count-min sketch and HyperLogLog built from nothing, with the error worked out by hand.',
    keywords=['Bloom filter', 'count-min sketch', 'HyperLogLog', 'false positive', 'heavy hitters', 'distinct count'],
    recap='<p>Ask first in which direction an answer may be wrong. Then a few kilobytes can replace a table of many gigabytes.</p>',
    added='2026-12-25')
