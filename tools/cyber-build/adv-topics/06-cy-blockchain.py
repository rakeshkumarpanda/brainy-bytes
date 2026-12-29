# Advanced 3.1: blockchain security. Checked against Haber and Stornetta, "How to Time-Stamp a Digital Document"
# (J. Cryptology 1991), Merkle (1979, CRYPTO 1987), Nakamoto, "Bitcoin: A Peer-to-Peer Electronic Cash System"
# (31 October 2008, sections 4, 7, 8 and 11), the Bitcoin genesis block (3 January 2009), CVE-2010-5139 (the value
# overflow of block 74638, 15 August 2010), BIP 32 and BIP 39, Eyal and Sirer, "Majority is not Enough" (FC 2014),
# Heilman et al., "Eclipse Attacks on Bitcoin's Peer-to-Peer Network" (USENIX Security 2015), Meiklejohn et al.,
# "A Fistful of Bitcoins" (IMC 2013), the Bitcoin Gold (May 2018) and Ethereum Classic (January 2019, August 2020)
# 51% attack reports, the Ethereum Merge (15 September 2022), the Mt. Gox collapse (February 2014), the WazirX theft
# (July 2024), the Bybit theft (21 February 2025, FBI attribution to North Korea) and the US Department of Justice
# recovery of 63.7 bitcoin of the Colonial Pipeline ransom (June 2021).
import hashlib
import math

from cvkit import Kit, fx, fxs, ladder, note, deep, table, steps, viz, eq, scene
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk, attack, safe

chapter('cy-blockchain')
K = Kit()

K.code('hash_chain', r'''
# A tiny blockchain: every block stores the SHA-256 fingerprint of the block before it
import hashlib

def block_hash(number, prev, data):
    text = f"{number}|{prev}|{data}"
    return hashlib.sha256(text.encode()).hexdigest()

def make_chain(payments):
    chain = [{"n": 0, "prev": "0" * 64, "data": "genesis"}]
    chain[0]["hash"] = block_hash(0, chain[0]["prev"], "genesis")
    for i, p in enumerate(payments, start=1):
        prev = chain[-1]["hash"]
        chain.append({"n": i, "prev": prev, "data": p, "hash": block_hash(i, prev, p)})
    return chain

def check(chain):
    for i, b in enumerate(chain):
        if b["hash"] != block_hash(b["n"], b["prev"], b["data"]):
            return f"block {i}: its stored hash does not match its contents"
        if i and b["prev"] != chain[i - 1]["hash"]:
            return f"block {i}: the link to block {i - 1} is broken"
    return "valid"

chain = make_chain(["Asha pays Ravi 5", "Ravi pays Meena 2", "Meena pays Arjun 1"])
for b in chain:
    print(b["n"], b["hash"][:16], "<-", b["prev"][:16], "|", b["data"])
print("check:", check(chain))

chain[1]["data"] = "Asha pays Ravi 50"          # a cheater edits an old block
print("after editing block 1:", check(chain))
chain[1]["hash"] = block_hash(1, chain[1]["prev"], chain[1]["data"])   # and fixes its own hash
print("after fixing block 1's hash:", check(chain))
''')

K.code('mine', r'''
# Proof of work: find a nonce so that the hash starts with enough zeros
import hashlib

def mine(data, zeros):
    target = "0" * zeros
    nonce = 0
    while True:
        h = hashlib.sha256(f"{data}|{nonce}".encode()).hexdigest()
        if h.startswith(target):
            return nonce, h
        nonce += 1

for zeros in (1, 2, 3):
    nonce, h = mine("Block 7: Asha pays Ravi 5", zeros)
    print(f"{zeros} zero(s): nonce {nonce:5d} after {nonce + 1:5d} tries (average {16 ** zeros:5d})  {h[:20]}")

# checking is one hash, whatever the difficulty
nonce, h = mine("Block 7: Asha pays Ravi 5", 3)
check = hashlib.sha256(f"Block 7: Asha pays Ravi 5|{nonce}".encode()).hexdigest()
print("anyone can check the work with one hash:", check == h)
''', long=True)

K.code('difficulty', r'''
# How Bitcoin keeps one block about every 10 minutes: the difficulty retarget every 2016 blocks
TARGET_SECONDS = 2016 * 600              # two weeks

def retarget(old_difficulty, actual_seconds):
    # Bitcoin limits one adjustment to a factor of 4 in either direction
    actual = min(max(actual_seconds, TARGET_SECONDS / 4), TARGET_SECONDS * 4)
    return old_difficulty * TARGET_SECONDS / actual

d = 100.0
for days, why in [(14, "on time"), (10, "new machines joined, blocks came fast"),
                  (20, "miners left after a price fall"), (2, "a huge jump, capped at 4 times")]:
    new = retarget(d, days * 86400)
    print(f"2016 blocks took {days:2d} days ({why}): difficulty {d:7.2f} -> {new:7.2f}")
    d = new

# expected hashes for a given number of leading zero bits
for bits in (20, 40, 78):
    print(f"{bits} zero bits: about 2^{bits} = {2 ** bits:.3e} hashes per block")
''')

K.code('merkle_proof', r'''
# A Merkle tree and a proof that one payment is inside the block (Bitcoin pairs an odd last hash with itself)
import hashlib

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def levels(payments):
    L = [[h(p) for p in payments]]
    while len(L[-1]) > 1:
        cur, nxt = L[-1], []
        for i in range(0, len(cur), 2):
            right = cur[i + 1] if i + 1 < len(cur) else cur[i]
            nxt.append(h(cur[i] + right))
        L.append(nxt)
    return L

def proof(L, index):
    path = []
    for level in L[:-1]:
        sib = index ^ 1
        if sib >= len(level):
            sib = index
        path.append((level[sib], "right" if sib >= index else "left"))
        index //= 2
    return path

def verify(payment, path, root):
    cur = h(payment)
    for sib, side in path:
        cur = h(cur + sib) if side == "right" else h(sib + cur)
    return cur == root

pays = ["Asha pays Ravi 5", "Ravi pays Meena 2", "Meena pays Arjun 1", "Arjun pays Zoya 3", "Zoya pays Asha 4"]
L = levels(pays)
root = L[-1][0]
print("Merkle root:", root[:24], "...")
p = proof(L, 2)
print("proof for payment 3 uses", len(p), "hashes:", [s[:8] for s, _ in p])
print("verify real payment :", verify("Meena pays Arjun 1", p, root))
print("verify fake payment :", verify("Meena pays Arjun 100", p, root))
for n in (4, 4000, 1_000_000):
    print(f"{n:>9} payments need about {max(1, (n - 1).bit_length())} hashes in a proof")
''')

K.code('nakamoto', r'''
# The double spend race (Nakamoto 2008, section 11): chance an attacker with share q ever overtakes after z blocks
import math
import random

def attacker_success(q, z):
    p = 1 - q
    if q >= p:
        return 1.0
    lam = z * q / p
    total = 1.0
    for k in range(z + 1):
        poisson = math.exp(-lam) * lam ** k / math.factorial(k)
        total -= poisson * (1 - (q / p) ** (z - k))
    return total

print("q     z=1      z=3      z=6")
for q in (0.1, 0.2, 0.3, 0.45):
    print(f"{q:<5} " + "  ".join(f"{attacker_success(q, z):.5f}" for z in (1, 3, 6)))

def confirmations_needed(q, risk=0.001):
    z = 0
    while attacker_success(q, z) >= risk:
        z += 1
    return z

for q in (0.1, 0.15, 0.25, 0.3):
    print(f"attacker {q:.0%}: wait for {confirmations_needed(q)} blocks to push the risk below 0.1%")

# check one value by simulating many races
random.seed(5)
def race(q, z, give_up=40):
    honest = attacker = 0
    while honest < z:
        if random.random() < q: attacker += 1
        else: honest += 1
    while honest - attacker < give_up:
        if attacker >= honest: return True      # caught up: Nakamoto counts a tie as success
        if random.random() < q: attacker += 1
        else: honest += 1
    return False
wins = sum(race(0.3, 3) for _ in range(4000))
print(f"simulated q=0.3, z=3: {wins / 4000:.3f}   formula: {attacker_success(0.3, 3):.3f}")
''', long=True)

K.code('seed_phrase', r'''
# Why a 12 word recovery phrase is safe, and why a phrase you invent yourself is not (BIP 39 maths)
import hashlib
import math
import secrets

WORDS = 2048                               # BIP 39 has 2048 words, so each word carries 11 bits
for n_words, ent_bits in ((12, 128), (24, 256)):
    checksum = ent_bits // 32
    print(f"{n_words} words = {n_words * 11} bits = {ent_bits} random bits + {checksum} checksum bits")

entropy = secrets.token_bytes(16)          # 128 random bits from the operating system
check = hashlib.sha256(entropy).digest()[0] >> 4           # the first 4 bits of SHA-256
bits = bin(int.from_bytes(entropy, "big"))[2:].zfill(128) + bin(check)[2:].zfill(4)
indices = [int(bits[i:i + 11], 2) for i in range(0, 132, 11)]
print("word numbers (0 to 2047):", len(indices), "words, all below 2048:", all(i < 2048 for i in indices))

guesses_per_second = 1e12
years = 2 ** 128 / guesses_per_second / (3600 * 24 * 365)
print(f"guessing 2^128 at a trillion a second: {years:.2e} years")

# a human chosen 'brain wallet': 4 common words from a 5,000 word vocabulary
human = 5000 ** 4
print(f"4 common words: {math.log2(human):.1f} bits, found in {human / guesses_per_second:.3f} seconds")
''')

K.code('clustering', r'''
# Following the money: the common input heuristic (Meiklejohn et al. 2013) on a made up ledger
# Coins spent together as inputs of one transaction almost always belong to one owner.
txs = [
    {"id": "t1", "inputs": ["A1", "A2"], "outputs": ["S1"]},        # ransom paid to S1
    {"id": "t2", "inputs": ["S1", "S2"], "outputs": ["S3", "X9"]},
    {"id": "t3", "inputs": ["S3"], "outputs": ["EX1"]},             # EX1 is a known exchange deposit address
    {"id": "t4", "inputs": ["B1", "B2", "B3"], "outputs": ["C1"]},
]

parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a
def union(a, b):
    parent[find(a)] = find(b)

for t in txs:
    first = t["inputs"][0]
    for other in t["inputs"][1:]:
        union(first, other)

clusters = {}
for addr in list(parent):
    clusters.setdefault(find(addr), []).append(addr)
for c in clusters.values():
    print("one owner probably controls:", sorted(c))

flows = {o: t["id"] for t in txs for o in t["outputs"]}
print("the ransom wallet S1 shares an owner with S2, and money moved on to exchange address EX1 in", flows["EX1"])
print("exchanges must know their customers, so investigators can ask who owns EX1")
''')

# ------------------------------------------------------------------------------------------------ lessons
K.lesson('idea', 'What a blockchain is, and what it protects', f'''
<h3>The stone at the bottom of the sea</h3>
<p>On the island of Yap in the Pacific there are round stones with a hole in the middle. Some are as big as a cart wheel, some are taller than a man. They were money. Nobody carried them home from the market. The stone stayed where it was, and everybody in the village simply knew: this one now belongs to the family by the breadfruit tree.</p>
<p>There is a story, written down more than a hundred years ago, about one very large stone. It was being brought over the sea on a raft, a storm came up, and it sank. Everybody agreed that this was nobody&rsquo;s fault. The family was still rich. Nobody had seen the stone for generations, but everybody knew whose it was.</p>
<p>So the money was not the stone. The money was that everybody agreed.</p>
<p>This works in a village. Everybody knows everybody. But how do a few hundred thousand strangers agree, all over the world, among whom there are certainly some who lie? Until 2008 the answer was: they do not. They take a bank, and the bank writes it down.</p>
{wwh('A <b>blockchain</b> is a list of records (blocks) shared by many computers, where each block includes the hash of the one before it, and a <b>consensus</b> rule decides which new block everyone accepts next.',
     'It lets people who do not trust each other keep one shared history that nobody can secretly rewrite, without a central bank, court or company keeping the book.',
     'Hash links make old blocks tamper evident, Merkle trees summarise every payment in one hash, digital signatures prove who may spend, and proof of work or proof of stake makes rewriting history very expensive.')}
<p>On 31 October 2008 somebody using the name Satoshi Nakamoto published nine pages describing how it works without a bank. The first block was made on 3 January 2009. To this day nobody knows who it was. The parts were not new. Linking records with fingerprints goes back to Stuart Haber and Scott Stornetta in 1991, who later had their fingerprints printed every week in the small ads of a big newspaper, so that nobody could swap anything secretly afterwards. What was new was the way in which strangers agree.</p>
{table(['Security goal', 'What a public blockchain gives', 'What it does not give'], [
    ['Integrity', 'Very strong: old blocks are linked by hashes and buried under work or stake', 'It cannot tell whether the data was true when it was written'],
    ['Availability', 'Thousands of copies across the world, no single server to switch off', 'Fees rise and payments slow down when the network is busy'],
    ['Confidentiality', 'Almost none: every payment is public forever', 'Names are hidden behind addresses, but addresses can be linked'],
    ['Authentication', 'Only the holder of a private key can sign a spend', 'Lose or leak the key and nobody can help you']])}
<p>This is a chapter about security, so we go through it with the usual four questions. Look at the first row, last column. The chain guarantees that nobody changes what is written there. It does not know whether it was true. If somebody writes &ldquo;this egg is organic&rdquo;, then it says so for ever, unchangeably, even if it is a lie. This sentence would have saved many companies a lot of money.</p>
<p>And the third row surprises most people. Confidentiality: almost none.</p>
{scene('Around you', '<p>When a friend sends you money on UPI, your bank and theirs keep the record and the NPCI system settles it. In Bitcoin there is no bank. Thousands of computers each keep the record, and they agree on it using maths. That is why a lost Bitcoin password cannot be reset by calling customer care.</p>')}
{src('Haber and Stornetta (1991), Nakamoto (2008), the Bitcoin genesis block (2009), Merkle (1979), Eyal and Sirer (2014), Heilman et al. (2015), Meiklejohn et al. (2013), BIP 32 and BIP 39, public reports on Mt. Gox (2014), Bitcoin Gold (2018), Ethereum Classic (2019, 2020), WazirX (2024) and Bybit (2025).')}
''', kw=['blockchain', 'distributed ledger', 'Haber Stornetta', 'time stamping', 'Satoshi Nakamoto', 'Bitcoin white paper', 'genesis block', 'consensus', 'integrity', 'availability', 'confidentiality'])

K.lesson('chain', 'Blocks and hash links: why old pages cannot be changed', f'''
<h3>The family photo with the photo</h3>
<p>A family takes a photo at New Year, always on the same sofa. Grandmother holds something up to the camera: the framed photo of last year. In it she is holding up the photo of the year before. If you have good eyes and a magnifying glass, you can look back quite a long way.</p>
<p>Then in 2019 there is a divorce, and somebody would like to have Uncle Rolf removed from the picture of 2015. Technically no problem. Except that the picture of 2015 can be seen in the picture of 2016, held up by grandmother, with Rolf. So that one has to be changed as well. And that one can be seen in 2017. You would have to redo every single year up to today.</p>
<p>A blockchain is this sofa. Every block contains some payments and the fingerprint of the block before it. You know the fingerprint from the chapter on hashing: 64 characters that come out completely different as soon as you change a single character at the front.</p>
{viz('cyblocks')}
<p>Play it. Three payments, three blocks and a beginning, the so called genesis block. Each new one copies the fingerprint of the one before into its field &ldquo;previous&rdquo;. In step 5 somebody turns &ldquo;5&rdquo; into &ldquo;50&rdquo; in block 1. The fingerprint jumps from a072c715 to 28bd49e9. Block 2 still remembers the old one. The link snaps.</p>
<p>Choose &ldquo;Nobody cheats&rdquo;, and everything holds. Then choose block 2, and look at which link breaks now. And type in your own payments. They are real fingerprints, calculated in your browser.</p>
{run('hash_chain')}
<p>The program plays both attempts of a cheater. First he changes only the amount: &ldquo;its stored hash does not match its contents&rdquo;. Then he is cleverer and calculates the fingerprint anew. The error moves on by one: &ldquo;the link to block 1 is broken&rdquo;. And this is how it would continue, year after year, sofa after sofa.</p>
{fxs(fx('A block hash', 'h<sub>i</sub> = H(i &#8214; h<sub>i&minus;1</sub> &#8214; data<sub>i</sub>)', 'Bitcoin hashes an 80 byte header twice: SHA-256(SHA-256(header)).', key=True),
     fx('The avalanche effect', 'Change 1 input bit and each output bit flips with probability about &frac12;', 'Expected bits changed: 256 &times; &frac12; = 128.'),
     fx('Chance of a random hash matching a stored one', '2<sup>&minus;256</sup>', 'About 8.6 &times; 10<sup>&minus;78</sup>. Forging a link by luck is hopeless.'))}
<p>The third card says how likely it is that the new fingerprint happens to be the same as the old one: 1 divided by a number with 77 zeros. That does not happen.</p>
{steps('How a node checks a chain', ['Start at the genesis block, which every node knows by heart.',
       'For each block, recompute its hash from its contents and compare with the stored hash.',
       'Check that its "previous" field equals the hash of the block before.',
       'Check every payment inside: valid signatures, no coin spent twice, amounts add up.',
       'Check the proof of work (or proof of stake signatures) meets the rule.'])}
<p>This list is the actual security. Every participating computer, called a node, checks all of it for itself, for every block. It does not believe anybody. In August 2010 this went wrong because of a mistake in the software. Somebody created 184 billion bitcoins out of nothing by making a number overflow. The chain was perfect. The check in the fourth line had a hole. Within hours there was a corrected version, and the nodes continued from the block before.</p>
<p>But one question is still open. Calculating fingerprints takes a computer a millionth of a second. If somebody wants to remove Rolf, why does he not just redo all the photos? A few thousand years on the sofa are done in a minute.</p>
''', kw=['block', 'block header', 'hash link', 'previous hash', 'SHA-256', 'avalanche effect', 'tamper evident', 'value overflow incident', 'CVE-2010-5139', 'block 74638'])

K.lesson('pow', 'Proof of work: making the past expensive to rewrite', f'''
<h3>Five sixes</h3>
<p>Take five dice and throw until all five show a six. On average this takes 7,776 throws. An evening, perhaps two, with a sore wrist. Then you call your neighbour. She takes one look at the table and says: &ldquo;Yes. Five sixes.&rdquo;</p>
<p>Hard to do, easy to check. That is proof of work. A block is only valid if its fingerprint starts with a certain number of zeros. You cannot aim for this. In the block there is a field for any number, the nonce, and you try it out: 0, 1, 2, 3. Each time a completely new fingerprint comes out, each time you hope. This is called mining.</p>
{viz('cypow')}
<p>Two zeros are needed. The number 0 gives 3e817, a miss. The number 1 gives 4f602. After that the animation skips ahead, otherwise you would be sitting here for a while. At 230 it is there: <code>00e2aaa8</code>. 231 attempts, and 256 would be average. Now set it to 3 zeros, and it takes about sixteen times as long. Then change one letter in the text and play again. The number that you found with so much effort is worthless.</p>
{run('mine')}
<p>20 attempts, 231, 785. With three zeros 4,096 would be the average, so that was lucky. You can be lucky. You cannot rely on it. And in the last line: checking takes one attempt.</p>
{fxs(fx('Expected tries for k leading hex zeros', 'E[tries] = 16<sup>k</sup> = 2<sup>4k</sup>', 'k = 3: 4,096 tries.', key=True),
     fx('Probability one hash wins', 'p = target / 2<sup>256</sup>', 'For k hex zeros p = 16<sup>&minus;k</sup>. The number of tries is geometric with mean 1/p.', key=True),
     fx('Difficulty retarget', 'new = old &times; (2016 &times; 600 s) / actual time, limited to a factor of 4', '2016 blocks in 10 days: 100 &times; 14 / 10 = 140.', key=True),
     fx('Block reward after n halvings', 'reward = 50 / 2<sup>n</sup>', 'n = 4 (April 2024): 50 / 16 = 3.125 bitcoin.'),
     fx('Total supply', '210,000 &times; 50 &times; (1 + &frac12; + &frac14; + &hellip;) = 21,000,000', 'A geometric series with sum 2.'))}
<p>Today Bitcoin needs almost 79 zeros in binary notation, that is around 500 thousand billion billion attempts per block. All the machines in the world together need about ten minutes for it. Now think of Rolf again. Whoever wants to change a photo that has six more on top of it has to throw six times this amount. And while he is throwing, the others are taking the next photo.</p>
<p>This is the whole trick: the past is protected by the electricity that has already been burnt for it.</p>
<h3>The dice get heavier</h3>
<p>If more people join in, blocks would come faster. So every 2,016 blocks, about every two weeks, everybody looks at the clock.</p>
{run('difficulty')}
<p>If it took 10 days instead of 14, the difficulty rises from 100 to 140. If it took 20, it falls again. It really does fall: 2026 was the first calendar year in which Bitcoin became easier at the end than it was at the beginning, by about 15 percent, because miners switched off their machines. The last example shows a brake. More than four times per step is not allowed, no matter what the clock says.</p>
<p>And why does anybody do this? For each block the finder receives new coins. In 2009 it was 50, halved about every four years, since April 2024 it is 3.125. If you add up all these halvings, you get 21 million, and never more.</p>
''', kw=['proof of work', 'mining', 'nonce', 'target', 'difficulty', 'leading zeros', 'retarget', '2016 blocks', 'block reward', 'halving', '21 million', 'energy use', 'ASIC'])

K.lesson('merkle', 'Merkle trees: one fingerprint for every payment in a block', f'''
<h3>The bill of table 3</h3>
<p>A restaurant, eight tables, 212 in the till. The guest at table 3 paid 31 and would like proof that her 31 are in it. But you do not want to show her what the others had.</p>
<p>So you add up in pairs. Tables 1 and 2: 36. Tables 3 and 4: 49. Then 67 and 60. Then again in pairs: 85 and 127. And finally 212. You give the guest three numbers: 18, 36 and 127. She calculates: 31 and 18 is 49. And 36 is 85. And 127 is 212. Correct. She has seen three numbers instead of eight, and with a thousand tables she would only have needed ten.</p>
<p>There is one snag. With sums you can cheat, somebody could give her made up numbers that happen to fit. With fingerprints you cannot. So you take these instead of sums. Ralph Merkle thought of this in 1979, and it is called a Merkle tree.</p>
{viz('cymerkle')}
<p>Four payments at the bottom, two fingerprints above them, one at the top, the Merkle root. It is in the head of the block. In step 4 payment 3 is to be proved, and only the two orange ones are sent. In step 5 your phone calculates upwards and arrives at the same root.</p>
<p>Add a fifth payment. Then somebody has no partner, and is paired with itself. And choose a different payment to be proved, then others light up.</p>
{run('merkle_proof')}
<p><code>verify real payment: True</code>, <code>verify fake payment: False</code>. And below that the reason why your phone can do this at all: for a million payments you need 20 fingerprints. Not a million.</p>
{fxs(fx('Proof length', 'about &lceil;log<sub>2</sub> n&rceil; sibling hashes', 'n = 4,000: &lceil;11.97&rceil; = 12 hashes, about 384 bytes.', key=True),
     fx('Parent node', 'parent = H(left &#8214; right)', 'With an odd count, the last node is paired with itself.'),
     fx('Saving from a proof', 'n payments versus log<sub>2</sub> n hashes', 'One million payments: 20 hashes instead of a million.'))}
<p>Every doubling of the restaurant costs one more number. You meet this tree again in Git, in cloud storage and in the public lists in which all the certificates of websites are recorded.</p>
{note('A Merkle proof shows that a payment is <b>in</b> a block. It does not show the block is on the longest chain, so light wallets also check the chain of block headers and their proof of work.')}
<p>The note is important. The guest now knows that her 31 are in this bill. She does not know whether this is the real bill of the evening, or one that somebody has written specially for her. For that she has to look at the chain.</p>
''', kw=['Merkle tree', 'Merkle root', 'Ralph Merkle', 'Merkle proof', 'SPV', 'simplified payment verification', 'light wallet', 'CVE-2012-2459', 'log n proof'])

K.lesson('race', 'Consensus, forks, double spending and the 51% attack', f'''
<h3>Two towers of bricks</h3>
<p>In a village one rule applies: the highest tower is the real one. Everybody builds on it, and whatever is scratched into its bricks counts.</p>
<p>Bruno buys a goat. &ldquo;Bruno pays Hanna 300&rdquo; is scratched into the next brick, and Hanna hands over the goat. But behind the barn Bruno has started a second tower at the same time. It is identical up to the brick before. After that it says &ldquo;Bruno pays Bruno 300&rdquo;. If at some point his tower is taller, he pulls it out from behind the barn. The rule is the rule. Hanna has neither goat nor money.</p>
<p>This is called a double spend, and it is the most important attack of all, because it does not need to break anything.</p>
{viz('cy51')}
<p>The attacker has 30 percent of all the power, and the shop waits for three blocks. In step 5 the goods are handed over: honest 3, secret 1. It looks good for the shop. Then the attacker is lucky twice. 3 to 3. One more lucky block, and everything is different.</p>
<p>Play the other races as well, &ldquo;Race 2&rdquo; to &ldquo;Race 4&rdquo;. Mostly he gives up. Then set it to 55 percent. Now he only needs patience. Whoever builds faster than all the others together overtakes them at some point, always. This is where the name 51 percent attack comes from.</p>
{run('nakamoto')}
{fxs(fx('Attacker catch up from z behind (gambler’s ruin)', 'q<sub>z</sub> = 1 if q &ge; p, else (q / p)<sup>z</sup>, with p = 1 &minus; q', 'q = 0.3, z = 3: (0.3/0.7)<sup>3</sup> &asymp; 0.0787.', key=True),
     fx('Nakamoto’s formula', 'P = 1 &minus; &Sigma;<sub>k=0</sub><sup>z</sup> (&lambda;<sup>k</sup> e<sup>&minus;&lambda;</sup> / k!) (1 &minus; (q/p)<sup>z&minus;k</sup>), &lambda; = z q / p', 'q = 0.1, z = 6: P &asymp; 0.00024.', key=True),
     fx('Expected attacker progress', '&lambda; = z q / p', 'While honest miners add z blocks, the attacker adds about this many.'))}
<p>Read the table row by row. An attacker with 10 percent has a chance of 20 percent after one block, and of 0.024 percent after six. This is where the custom comes from of waiting for six blocks, about an hour. With 30 percent it is still 13 percent after six, and you would have to wait for 24. With 45 percent waiting is hardly any help at all.</p>
<p>So &ldquo;how long do I have to wait?&rdquo; depends on two things: how much power a single one could have, and what the goat is worth. For a coffee nobody builds a tower behind a barn. For a house you wait.</p>
{table(['Attack on consensus', 'How it works', 'Defence'], [
    ['51% attack and double spend', 'A miner with most of the power rewrites recent blocks', 'Wait for more confirmations, use chains with huge total work, watch for deep reorganisations'],
    ['Selfish mining (Eyal and Sirer 2014)', 'Hold found blocks back and release them to waste honest work', 'Profitable from about one third of the power in their model, so no pool should be that big'],
    ['Eclipse attack (Heilman et al. 2015)', 'Surround one node with attacker peers so it sees a fake view', 'Many diverse outgoing connections, random peer choice, anchor peers'],
    ['Sybil attack', 'Create thousands of fake nodes', 'Voting power comes from work or stake, not from node count'],
    ['Zero confirmation double spend', 'Send two conflicting payments to different nodes at once', 'Never treat an unconfirmed payment as final for valuable goods']])}
<p>With Bitcoin such an attack would be absurdly expensive. With small currencies the power can simply be hired. Bitcoin Gold lost around 18 million dollars in 2018, and Ethereum Classic was hit several times in 2019 and 2020. The rule was the same as with the big ones. There were just not enough bricks.</p>
<p>Notice the fourth row as well. In the chapter before last somebody won a vote with forty hats. Here hats are no use to him. What counts is how much he builds.</p>
''', kw=['fork', 'longest chain', 'most work', 'orphan block', 'confirmations', 'double spend', '51% attack', 'Nakamoto formula', 'gambler’s ruin', 'selfish mining', 'eclipse attack', 'Sybil attack', 'Bitcoin Gold', 'Ethereum Classic', 'reorganisation'])

K.lesson('pos', 'Proof of stake: security from locked money instead of electricity', f'''
<h3>The deposit for the hall</h3>
<p>If you rent the village hall, you leave 500 as a deposit. If the hall is clean on Sunday, you get it back. If not, not. Nobody has to stand next to you while you sweep.</p>
<p>Proof of stake is this deposit. Instead of burning electricity, you lock away money. On Ethereum it is at least 32 ether per participant, called a validator. Every 12 seconds one is drawn who may propose the next block, and many others vote on whether it is right. If somebody signs two different blocks for the same place, then the two signatures are the proof, and part of his deposit is gone. This is called slashing.</p>
{fxs(fx('Epoch length on Ethereum', '32 slots &times; 12 s = 384 s = 6.4 minutes', 'Finality usually takes 2 epochs, about 12.8 minutes.', key=True),
     fx('Finality rule', 'a checkpoint is final when validators holding &ge; &frac23; of the stake vote for it', 'Reverting it needs &ge; &frac13; of all stake to be slashable.', key=True),
     fx('Cost of breaking finality', '&ge; &frac13; &times; total stake', 'With about 44 million ether staked at the end of 2026: more than 14 million ether at risk.'))}
<p>The difference to the bricks is in the second card. With proof of work a block becomes safer and safer but is never quite final. Here there is a point after about 13 minutes at which it is finished. If somebody wanted to turn it back, at least a third of the whole deposit would have to be destroyed. At the end of 2026 around 44 million ether were locked in, so that would be more than 14 million. The attack is not forbidden. It just costs everything you own.</p>
<p>Ethereum changed over in September 2022, while running, and has used more than 99.9 percent less electricity since then.</p>
<p>What does it cost instead? The keys of the validators have to be online day and night, so somebody has to guard them well. And if a few big companies manage the deposits of very many people, then in the end there are only a few sitting at the table again.</p>
{versus('Ways to agree on the next block', ['', 'Proof of work', 'Proof of stake', 'Permissioned (PBFT style)'], [
    ['Who votes', 'Whoever has computing power', 'Whoever has locked coins', 'A fixed list of known organisations'],
    ['What an attack costs', 'Hardware and electricity, more than half the hash power', 'One third to two thirds of all stake, which gets slashed', 'Corrupting one third of the members'],
    ['Finality', 'Probabilistic, grows with confirmations', 'Explicit after two epochs', 'Immediate after a vote'],
    ['Energy', 'Very high', 'Low', 'Low'],
    ['Examples', 'Bitcoin, Litecoin, Ethereum Classic', 'Ethereum since 2022, Cardano, Solana', 'Hyperledger Fabric, bank settlement networks']],
    'Public money networks need open voting, so they use work or stake. A group of banks that already know each other can use a permissioned chain, which is fast but trusts its members.')}
<p>The third column is for the case that everybody at the table knows each other: ten banks, say. Then you need neither electricity nor deposit. You just vote. But then you may also ask whether an ordinary database would not do.</p>
''', kw=['proof of stake', 'validator', '32 ether', 'slot', 'epoch', 'attestation', 'finality', 'slashing', 'the Merge', 'long range attack', 'weak subjectivity', 'PBFT', 'permissioned blockchain', 'Hyperledger'])

K.lesson('keys', 'Wallets and keys: where most money is actually lost', f'''
<h3>Glass lockers</h3>
<p>Imagine a swimming pool in which the lockers are made of glass. Everybody sees how much is in each one. There is no name on it, only a number. And there is no attendant. Whoever has the key opens it. If you lose the key, you can stand in front of it for the rest of your life and look at your money.</p>
<p>A wallet is therefore not a purse. There is nothing in it. It is the key ring. The coins are on the chain, visible to everybody. What you own is the ability to sign.</p>
{viz('cyecdh')}
<p>The animation shows how number and key belong together, on a very small curve that you know from the chapter on elliptic curves. The secret is how many times you jump, here 3. The public number is where you land, (10, 6). Jumping there is easy. From the landing place back to the number of jumps, nobody knows a way that would be finished before the end of the universe, as long as the curve is big enough. Bitcoin and Ethereum use one like this with 256 bits.</p>
{fxs(fx('Seed phrase size (BIP 39)', 'words = (ENT + ENT/32) / 11', '128 bits: (128 + 4) / 11 = 12 words. 256 bits: (256 + 8) / 11 = 24 words.', key=True),
     fx('Strength of a human phrase', 'bits = k &times; log<sub>2</sub>(vocabulary)', '4 words from 5,000: 4 &times; 12.29 &asymp; 49.2 bits, weak.', key=True),
     fx('m of n multisig', 'any m of the n keys must sign', '2 of 3: one lost or stolen key alone can neither spend nor block spending.'))}
<p>So that you can write the key down, it is translated into 12 words from a fixed list of 2,048 words.</p>
{run('seed_phrase')}
<p>Read the last two lines one after another. For twelve words that the computer has drawn, you would need ten billion billion years at a trillion attempts per second. For four words that a person has thought up: 625 seconds. A person thinks of &ldquo;correct&rdquo;, &ldquo;horse&rdquo;, &ldquo;sunshine&rdquo;, &ldquo;love&rdquo;. The thief does as well. In the early years people used favourite sentences as keys, and programs emptied these lockers within minutes.</p>
<h3>Where the money really disappears</h3>
<p>Almost never at the curve. Almost always here:</p>
{table(['Wallet type', 'Where the key lives', 'Main risk', 'Good for'], [
    ['Hot wallet', 'A phone app or exchange server, online', 'Malware, phishing, server breach', 'Small daily amounts'],
    ['Hardware wallet', 'A small device that signs inside a secure chip', 'Lost device without a backup, fake devices', 'Personal savings'],
    ['Cold storage', 'Offline, sometimes on paper or metal', 'Fire, theft, mistakes when moving funds', 'Large long term holdings'],
    ['Multisig', 'Several keys held by different people or devices', 'Signers tricked into approving a bad payment (WazirX, Bybit)', 'Companies and exchanges'],
    ['Custodial account', 'The exchange holds the key for you', 'Exchange failure or theft (Mt. Gox)', 'Beginners, with care']])}
{attack([
    ('Phishing sites and fake wallet apps that ask for the 12 words', 'Never type the seed phrase into any website or app. Real support never asks for it.'),
    ('Clipboard malware that swaps a copied address for the attacker’s', 'Check the first and last characters of the address on the hardware wallet screen.'),
    ('Blind signing: approving a payment whose details you cannot read', 'Use devices that show the real destination and amount, and verify on a second device.'),
    ('SIM swap to steal the phone number that resets an exchange account', 'Use an authenticator app or passkey, not SMS, for exchange logins.')])}
<p>In 2014 the exchange Mt. Gox collapsed, 850,000 bitcoins were missing. In July 2024 the Indian exchange WazirX lost about 230 million dollars, and in February 2025 Bybit lost around 1.5 billion, the biggest theft of this kind up to then. In the last two cases several people had to sign, exactly as recommended. All of them signed. They just saw something different on their screens from what they were really signing.</p>
<p>That is why the third row of the attacks is so important. Several keys help against a lost one. They do not help if everybody looks at the same manipulated screen.</p>
<p>And one rule for everyday life that has no exception: nobody who asks you for the 12 words is on your side. No support, no form, no app that &ldquo;needs to check something&rdquo;.</p>
''', kw=['wallet', 'private key', 'public key', 'address', 'secp256k1', 'BIP 39', 'seed phrase', 'mnemonic', 'BIP 32', 'brain wallet', 'hot wallet', 'hardware wallet', 'cold storage', 'multisig', 'Mt. Gox', 'WazirX', 'Bybit', 'blind signing', 'clipboard hijacker'])

K.lesson('privacy', 'Privacy and crime: pseudonyms, tracing and ransomware', f'''
<h3>The carnival with the blackboard</h3>
<p>At carnival everybody wears a mask. At the sausage stand somebody writes everything on a blackboard: &ldquo;Fox buys 3.&rdquo; &ldquo;Bear gives fox 10.&rdquo; No names. You feel unobserved.</p>
<p>Then the fox and the badger pay for one round together, out of one purse. Aha. So the two are one person or a couple. Later the badger buys a raffle ticket, and for this you have to give your real name. From this moment on everybody knows everything that the fox has done the whole evening. The blackboard is not wiped.</p>
<p>Bitcoin is not anonymous. It is pseudonymous: a mask that you keep on all evening, and a blackboard for eternity.</p>
{run('clustering')}
<p>The program works with exactly this rule. If several addresses pay together, they belong to one owner. That turns A1 and A2 into one person, S1 and S2 into one. The ransom went to S1, S2 belongs to it, S3 comes after that, and from there it goes to EX1. EX1 is the raffle stand. It is an exchange, and exchanges have to know who their customers are.</p>
{table(['Idea', 'What it means', 'Example'], [
    ['Pseudonymity', 'Addresses instead of names, but every payment is public', 'Bitcoin, Ethereum'],
    ['Common input heuristic', 'Inputs spent together share one owner', 'Meiklejohn et al. 2013'],
    ['Know your customer (KYC)', 'Exchanges record who owns each account', 'Indian exchanges register with the Financial Intelligence Unit'],
    ['Mixers and privacy coins', 'Break the link between sender and receiver', 'CoinJoin, Monero'],
    ['Cryptojacking', 'Stealing computing power to mine', 'Coinhive scripts on hacked sites, 2017 to 2019']])}
<p>In May 2021 the American company Colonial Pipeline paid 75 bitcoins in ransom. A month later the authorities announced that they had got 63.7 of them back, by walking along the blackboard. For blackmailers that was a surprise. For everybody who pays their rent or their doctor like this, it should be one as well.</p>
{safe('Explore a public block explorer for a famous old transaction, such as the 10,000 bitcoin pizza payment of 22 May 2010. Reading the public chain is legal and harmless. Never send coins to an address you found in a message, and never try to trace or contact real people from what you see.')}
''', kw=['pseudonymity', 'anonymity', 'blockchain analysis', 'common input heuristic', 'address clustering', 'Meiklejohn', 'Colonial Pipeline', 'ransomware tracing', 'mixer', 'CoinJoin', 'Monero', 'KYC', 'cryptojacking', 'Coinhive', 'rug pull'])

K.lesson('versus', 'Blockchain compared with an ordinary database', f'''
<h3>The cleaning list and the notary</h3>
<p>In a shared flat there is a cleaning list on the fridge, and everybody ticks it off themselves. That is enough. Nobody would hire a notary for it, and nobody would have the list checked by ten thousand strangers.</p>
<p>A blockchain is a very expensive way of writing something down. It has one single superpower: it works even if nobody trusts anybody. If this is not your problem, then you are paying for something you do not need.</p>
{versus('Where should the record live', ['', 'Ordinary database', 'Signed audit log', 'Public blockchain'], [
    ['Who controls it', 'One organisation', 'One organisation, with tamper evidence', 'Nobody alone'],
    ['Speed', 'Thousands of writes a second', 'Fast', 'Bitcoin about 7 payments a second, minutes to settle'],
    ['Privacy', 'Private by default', 'Private', 'Public forever'],
    ['Fixing mistakes', 'An administrator can correct them', 'Corrections are new entries', 'Practically impossible, by design'],
    ['Best when', 'One trusted owner', 'You must prove logs were not changed', 'Many parties with no shared trust']],
    'The hash chained logs of the SIEM chapter give tamper evidence without any of the cost. Reach for a blockchain only when no single party may hold the pen.')}
<p>Ask three questions one after another. Is there somebody whom all the participants trust? Then take the left column. Is there somebody, but you want to be able to prove later that nothing was changed? Then the middle one, a log with linked fingerprints like in the lesson with the sofa, only without the dice. Is there really nobody? Then the right one.</p>
<p>And whichever you take, the row &ldquo;Fixing mistakes&rdquo; is worth reading twice. &ldquo;Practically impossible, by design&rdquo; sounds like a strength, until you have transferred something to the wrong address.</p>
''', kw=['blockchain versus database', 'audit log', 'when to use blockchain', 'throughput', 'immutability'])

K.lesson('levels', 'From beginner to expert', f'''
<p>Try to explain it to a child with the family photo. If it asks why you cannot just redo all the photos, then you may get out the dice.</p>
{ladder(
    '<p>A blockchain is a shared notebook. Each page includes a seal made from the page before, so nobody can change old pages without everyone noticing. Your secret key is your money, so never share your recovery words.</p>',
    '<p>Hash links h<sub>i</sub> = H(i &#8214; h<sub>i&minus;1</sub> &#8214; data), proof of work with 16<sup>k</sup> expected tries, retarget every 2016 blocks, Merkle proofs of log<sub>2</sub> n hashes, Nakamoto’s double spend formula, BIP 39 sizes.</p>',
    '<p>Run key ceremonies, hardware security modules and multisig policies, verify transactions on independent screens, monitor reorganisations, and use chain analysis in incident response.</p>',
    '<p>Research consensus security (selfish mining, eclipse, long range attacks), formal proofs of protocols, privacy with zero knowledge proofs, and the economics of attacks on small chains.</p>')}
{grow('Explain how hash links and keys protect a blockchain.',
      'Compute mining work, Merkle proofs and double spend risk.',
      'Secure wallets and judge when a blockchain is the right tool.')}
''', kw=['beginner', 'expert', 'key ceremony', 'HSM', 'consensus research'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the cocoa of São Tomé</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On the island of São Tomé, off the west coast of Africa, forty two families run a cocoa cooperative together. A buyer from abroad pays a third more if he can prove to his customers that the beans really come from there and that no child had to work for them. A salesman appears with a laptop. &ldquo;Blockchain,&rdquo; he says. &ldquo;Nobody can forge that.&rdquo; It would cost as much as the new drying roof.</p>
<p>Celeste runs the cooperative&rsquo;s books. She asks him to show her with an example. He types: &ldquo;Bag 118, plantation Monte Verde, 60 kilos.&rdquo; &ldquo;And now nobody can change that any more?&rdquo; &ldquo;Nobody. Never.&rdquo; &ldquo;Bag 118 weighs 54,&rdquo; says Celeste. &ldquo;And it is from Água Clara. I just told you something wrong, to see.&rdquo;</p>
<p>The salesman explains that you naturally have to enter it correctly. &ldquo;Yes,&rdquo; says Celeste. &ldquo;That is what I thought.&rdquo;</p>
<p>In the evening she sits on the steps with her nephew Edson, who is studying in Lisbon and is home for the holidays. They write down who would actually like to cheat. The growers, perhaps, with the weight. The driver, who could swap bags. The cooperative itself, by adding bags later when the price is good. And the buyer does not trust any of them, that is his job.</p>
<p>For the first two no chain in the world is any help. For that you need scales that two people read together, and seals on the bags. For the third there really is something to be done. &ldquo;They do not need to believe that we are honest,&rdquo; says Edson. &ldquo;They only need to be able to see that we did not change anything afterwards.&rdquo;</p>
<p>They build something very small. Each evening the list of the day is saved, with the fingerprint of the day before. That is a file. And then Edson has an idea that makes Celeste laugh. The fingerprint, 64 characters, goes to the buyer every evening as a text message. And to the priest. And onto the notice board at the harbour, in chalk. &ldquo;If I want to change something in March, then I have to get to the priest as well,&rdquo; she says.</p>
<p>In October the buyer sends an inspector. She picks out a day in June, calculates, and compares it with the message on her phone. It is right. Then she goes to the scales and stands next to them for two hours without saying anything. This takes longer, and she writes more down about it.</p>
<p>The drying roof is finished before the rainy season. The salesman writes once more. Celeste replies politely that they already have something with fingerprints.</p>
<h3>A wrong belief: &ldquo;The blockchain cannot be hacked&rdquo;</h3>
<p>The chain of Bitcoin itself has held since 2010, that is true and remarkable. But all around it billions have been stolen. From exchanges, from wallets, from programs that run on the chain, and from people who were asked for twelve words.</p>
<p>It is like a street with an unbreakable surface. It says nothing about the cars.</p>
<p>And the unchangeability makes every other mistake worse. In a bank a wrong transfer can be called back if you are quick. Here there is nobody whom you could call. So the correct sentence is: nobody can change the past here, including the past in which you were robbed.</p>
<h3>What you should take with you</h3>
<ul><li>A blockchain does not store truth. It stores what everybody agreed on, and nobody can change it secretly.</li><li>Linked fingerprints make cheating visible. Work or deposit makes it expensive.</li><li>Checking is easy, creating is hard. That is why everybody can check for themselves.</li><li>Wait for more blocks, the more is at stake.</li><li>You do not own coins, you own a key. There is no attendant.</li><li>Nobody honest ever asks for the 12 words.</li><li>A mask is not a cloak of invisibility, and the blackboard stays.</li><li>First ask whether you need it at all.</li></ul>
<p>Something for today: take five dice, or five pieces of paper with a number on each, and count how long it takes you to get even just two sixes at once with two dice. On average it is 36 throws. Then ask somebody to check it. That is the difference on which everything is built.</p>
{recap([
    '<b>What</b>: a shared list of blocks, each holding the hash of the one before (Haber and Stornetta 1991, Nakamoto 2008). Strong integrity and availability, almost no confidentiality.',
    '<b>Proof of work</b>: find a nonce so the hash is below a target, 16<sup>k</sup> tries for k hex zeros, retarget every 2016 blocks, reward 50 / 2<sup>n</sup>, at most 21 million.',
    '<b>Merkle trees</b>: one root for all payments, proofs of about log<sub>2</sub> n hashes, used by light wallets.',
    '<b>Consensus attacks</b>: double spend race, (q/p)<sup>z</sup> and Nakamoto’s formula, 51% attacks on Bitcoin Gold and Ethereum Classic, selfish mining, eclipse, Sybil.',
    '<b>Proof of stake</b>: 32 ether validators, slots, epochs, finality at two thirds, slashing. Ethereum Merge 15 September 2022.',
    '<b>Keys</b>: whoever holds the key owns the coins. BIP 39 12 words = 128 + 4 bits. Mt. Gox, WazirX and Bybit were key and people failures, not broken maths.',
    '<b>Privacy</b>: pseudonymous, not anonymous. Common input clustering, Colonial Pipeline recovery, mixers and KYC.'],
    'Advanced 3.2: Ethereum and smart contract security, where the code on the chain is the next thing attackers target.')}
{files('Three tasks: check a chain, check a proof of work, and build a Merkle root.')}
''', kw=['summary', 'recap'])

# ------------------------------------------------------------------------------------------------ quiz
K.quiz('e', 'What does each block in a blockchain store to link it to the past?', ['The name of the miner', 'The hash of the previous block', 'A copy of every earlier block', 'The current price'], 1, 'The chain part.', 'Changing an old block changes its hash, so the next block’s link breaks.')
K.quiz('e', 'Who owns the coins at an address?', ['The bank', 'Whoever knows the private key', 'The miner who found the block', 'The exchange'], 1, 'Signatures.', 'Only the private key can sign a valid spend, and it cannot be reset.')
K.quiz('e', 'Which security goal does a public blockchain give least of?', ['Integrity', 'Availability', 'Confidentiality', 'Tamper evidence'], 2, 'Who can read it?', 'Every payment is public forever.')
K.quiz('e', 'A support agent on a chat app asks for your 12 recovery words to fix your wallet. What should you do?', ['Send them', 'Send half of them', 'Refuse, because anyone with the words can take everything', 'Send them in a photo'], 2, 'The words are the key.', 'Real support never needs the seed phrase. This is the most common crypto scam.')
K.quiz('m', 'Each extra hex zero in the target makes mining about', ['2 times harder', '16 times harder', '256 times harder', 'No harder'], 1, 'One hex digit has 16 values.', 'Expected tries 16<sup>k</sup>.')
K.quiz('m', 'Why can a light wallet check a payment without downloading the whole block?', ['It trusts the sender', 'A Merkle proof of about log<sub>2</sub> n hashes leads to the root in the header', 'It uses a password', 'Blocks are tiny'], 1, 'Sibling hashes.', '4,000 payments need about 12 hashes.')
K.quiz('m', 'What is a double spend?', ['Paying twice by mistake', 'Spending the same coins in two conflicting payments so that one is later undone', 'Paying double fees', 'Two miners finding a block'], 1, 'The race.', 'The attacker’s secret chain removes the payment to the shop.')
K.quiz('m', 'Why do shops wait for several confirmations?', ['To collect fees', 'Each extra block makes rewriting the payment much less likely', 'The law requires it', 'To save energy'], 1, 'Nakamoto’s formula.', 'With q = 0.1, six blocks push the risk to about 0.02%.')
K.quiz('m', 'In Ethereum proof of stake, what happens to a validator that signs two different blocks for the same slot?', ['Nothing', 'It is slashed and loses part of its deposit', 'It earns a bonus', 'Its block is accepted twice'], 1, 'Cheating costs stake.', 'The two signatures are proof of misbehaviour.')
K.quiz('h', 'What did the common input heuristic (Meiklejohn et al. 2013) assume?', ['All addresses belong to exchanges', 'Coins spent together as inputs of one transaction share an owner', 'Every output is change', 'Miners are honest'], 1, 'Spending together.', 'This rule clusters addresses and makes many flows traceable.')
K.quiz('h', 'Why are small proof of work chains more exposed to 51% attacks?', ['Their code is older', 'Renting more than half of their small total hash power can be cheap', 'They have no blocks', 'They use SHA-1'], 1, 'Cost of majority.', 'Ethereum Classic and Bitcoin Gold were both attacked this way.')
K.quiz('h', 'The Bybit theft of February 2025 happened mainly because', ['SHA-256 was broken', 'Attackers changed what multisig signers saw and they approved a malicious transaction', 'The chain had a 51% attack', 'A miner stole the block reward'], 1, 'People and software around the key.', 'A compromised developer machine at the wallet provider served altered content.')
K.quiz('h', 'A 12 word BIP 39 phrase holds how many random bits?', ['132', '128', '144', '256'], 1, '12 &times; 11 = 132 total.', '128 bits of entropy plus a 4 bit checksum.')
K.quiz('x', 'In the style of a Stanford CS 251 question: an attacker with q = 0.3 is z = 3 blocks behind. What is the chance they ever catch up (gambler’s ruin)?', ['0.3', 'About 0.079', 'About 0.43', '1'], 1, '(q/p)<sup>z</sup>.', '(3/7)<sup>3</sup> &asymp; 0.0787.')
K.quiz('x', 'In the style of an IIT Kanpur blockchain course: why does proof of stake need weak subjectivity checkpoints?', ['To save energy', 'Old validators could sell keys that let anyone build a fake history from long ago', 'Blocks are too big', 'To pay rewards'], 1, 'Long range attacks.', 'Keys that are no longer staked cost nothing to misuse, so new nodes start from a recent trusted checkpoint.')

# ------------------------------------------------------------------------------------------------ problems
K.calc('e', 'Expected tries to find a hash starting with 3 hex zeros?', '4096', '16<sup>k</sup>.', ['Each hex digit is 0 with probability 1/16.', '16 &times; 16 &times; 16.', eq('4096')], check=16 ** 3)
K.calc('e', 'Block reward after 4 halvings, starting from 50?', '3.125', '50 / 2<sup>n</sup>.', ['2<sup>4</sup> = 16.', '50 / 16.', eq('3.125')], check=50 / 2 ** 4)
K.calc('e', 'A BIP 39 phrase with 256 bits of entropy has how many words?', '24', '(ENT + ENT/32) / 11.', ['Checksum 256 / 32 = 8 bits.', '264 / 11.', eq('24')], check=(256 + 8) // 11)
K.calc('m', 'Hashes in a Merkle proof for 4,000 payments?', '12', '&lceil;log<sub>2</sub> n&rceil;.', ['2<sup>11</sup> = 2048 &lt; 4000.', '2<sup>12</sup> = 4096 &ge; 4000.', eq('12')], check=math.ceil(math.log2(4000)))
K.calc('m', 'Difficulty 100. The last 2016 blocks took 10 days instead of 14. New difficulty?', '140', 'old &times; 14 / actual.', ['14 / 10 = 1.4.', '100 &times; 1.4.', eq('140')], check=100 * 14 / 10)
K.calc('m', 'Difficulty 100 and the blocks took 2 days. New difficulty after the factor of 4 limit?', '400', 'Cap the change at 4 times.', ['Unlimited it would be 100 &times; 7 = 700.', 'The rule caps it at 4 times.', eq('400')], check=100 * 4)
K.calc('m', 'Gambler’s ruin: q = 0.3, z = 3. Chance the attacker ever catches up? Round to 4 decimals.', '0.0787', '(q/p)<sup>z</sup>.', ['p = 0.7, q/p = 0.4286.', 'Cubed.', eq('&asymp; 0.0787')], check=round((0.3 / 0.7) ** 3, 4))
K.calc('m', 'Ethereum: 32 slots of 12 seconds. Epoch length in minutes?', '6.4', '32 &times; 12 / 60.', ['384 seconds.', 'Divide by 60.', eq('6.4')], check=32 * 12 / 60)
K.calc('h', 'Nakamoto’s formula with q = 0.1 and z = 6. Probability? Round to 5 decimals.', '0.00024', '&lambda; = z q / p.', ['&lambda; = 6 &times; 0.1 / 0.9 = 0.6667.', 'Sum the Poisson terms times (1 &minus; (q/p)<sup>z&minus;k</sup>) and subtract from 1.', eq('&asymp; 0.00024')], check=round(1 - sum(math.exp(-6 * 0.1 / 0.9) * (6 * 0.1 / 0.9) ** k / math.factorial(k) * (1 - (0.1 / 0.9) ** (6 - k)) for k in range(7)), 5))
K.calc('h', 'A human made phrase of 4 words from 5,000. Bits of strength? Round to 1 decimal.', '49.2', '4 &times; log<sub>2</sub> 5000.', ['log<sub>2</sub> 5000 &asymp; 12.288.', 'Times 4.', eq('&asymp; 49.2')], check=round(4 * math.log2(5000), 1))
K.calc('h', 'Total Bitcoin supply: 210,000 blocks per era, starting reward 50, halving forever. Total in millions?', '21', '210,000 &times; 50 &times; 2.', ['First era: 10.5 million.', 'Geometric series 1 + &frac12; + &frac14; + &hellip; = 2.', eq('21 million')], check=210000 * 50 * 2 / 1e6)
K.calc('x', 'Proof of stake: 30 million ether staked. Minimum ether slashable to break finality, in millions?', '10', '&frac13; of the stake.', ['Two conflicting finalised checkpoints need two thirds each.', 'Their overlap is at least one third.', eq('10 million')], check=30 / 3)

# ------------------------------------------------------------------------------------------------ assignments
K.assign('chain_valid', 'e', 'Check a hash chain',
         '<p>Each block is a dict with keys <code>n</code>, <code>prev</code>, <code>data</code> and <code>hash</code>, where hash is the SHA-256 hex of <code>f"{n}|{prev}|{data}"</code>. Write <code>chain_valid(chain)</code> that returns the index of the first bad block (stored hash wrong, or prev not equal to the hash before), or <code>-1</code> if the chain is valid.</p>',
         '''
import hashlib

def bh(n, prev, data):
    return hashlib.sha256(f"{n}|{prev}|{data}".encode()).hexdigest()

def make(datas):
    chain, prev = [], "0" * 64
    for i, d in enumerate(datas):
        h = bh(i, prev, d)
        chain.append({"n": i, "prev": prev, "data": d, "hash": h})
        prev = h
    return chain

def chain_valid(chain):
    # your code here
    pass
''', [('chain_valid(make(["genesis", "a pays b 5", "b pays c 2"]))', -1),
      ('chain_valid([dict(b, data="a pays b 50") if b["n"] == 1 else b for b in make(["genesis", "a pays b 5", "b pays c 2"])])', 1),
      ('chain_valid([dict(b, prev="0" * 64) if b["n"] == 2 else b for b in make(["genesis", "x", "y"])])', 2),
      ('chain_valid([])', -1)],
         '''
import hashlib

def bh(n, prev, data):
    return hashlib.sha256(f"{n}|{prev}|{data}".encode()).hexdigest()

def make(datas):
    chain, prev = [], "0" * 64
    for i, d in enumerate(datas):
        h = bh(i, prev, d)
        chain.append({"n": i, "prev": prev, "data": d, "hash": h})
        prev = h
    return chain

def chain_valid(chain):
    for i, b in enumerate(chain):
        if b["hash"] != bh(b["n"], b["prev"], b["data"]):
            return i
        if i > 0 and b["prev"] != chain[i - 1]["hash"]:
            return i
    return -1
''', 'Loop with enumerate. Recompute each hash with bh, then compare prev with the previous block’s hash.', '<p>Real nodes do exactly this, plus checking signatures and proof of work, for every block they receive. Never trust a block because a peer says it is fine.</p>')
K.assign('meets_target', 'm', 'Check a proof of work',
         '<p>Write <code>meets_target(data, nonce, zeros)</code> that returns True when the SHA-256 hex of <code>f"{data}|{nonce}"</code> starts with <code>zeros</code> zero characters. Then write <code>first_nonce(data, zeros)</code> that returns the smallest nonce from 0 upward that meets the target.</p>',
         '''
import hashlib

def meets_target(data, nonce, zeros):
    # your code here
    pass

def first_nonce(data, zeros):
    # your code here
    pass
''', [('meets_target("x", first_nonce("x", 2), 2)', True),
      ('all(not meets_target("x", n, 2) for n in range(first_nonce("x", 2)))', True),
      ('meets_target("anything", 0, 0)', True),
      ('first_nonce("Block 7", 1) < 200', True)],
         '''
import hashlib

def meets_target(data, nonce, zeros):
    h = hashlib.sha256(f"{data}|{nonce}".encode()).hexdigest()
    return h.startswith("0" * zeros)

def first_nonce(data, zeros):
    nonce = 0
    while not meets_target(data, nonce, zeros):
        nonce += 1
    return nonce
''', 'startswith("0" * zeros) does the check. first_nonce keeps adding 1 until meets_target is True.', '<p>Notice the asymmetry: first_nonce may take thousands of hashes, while meets_target takes one. That gap between finding and checking is the whole idea of proof of work.</p>')
K.assign('merkle_root', 'h', 'Build a Merkle root',
         '<p>Write <code>merkle_root(items)</code> for a non empty list of strings. Hash each item with SHA-256 (hex). Then, while more than one hash is left, join neighbours as <code>h(left + right)</code>, pairing an odd last hash with itself. Return the final hex string.</p>',
         '''
import hashlib

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def merkle_root(items):
    # your code here
    pass
''', [('merkle_root(["a"]) == h("a")', True),
      ('merkle_root(["a", "b"]) == h(h("a") + h("b"))', True),
      ('merkle_root(["a", "b", "c"]) == h(h(h("a") + h("b")) + h(h("c") + h("c")))', True),
      ('merkle_root(["a", "b", "c", "d"]) != merkle_root(["a", "b", "d", "c"])', True)],
         '''
import hashlib

def h(s):
    return hashlib.sha256(s.encode()).hexdigest()

def merkle_root(items):
    level = [h(x) for x in items]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [h(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
    return level[0]
''', 'Make the first level with a list comprehension. In the loop, copy the last hash when the length is odd, then hash pairs.', '<p>The last test shows that order matters: swapping two payments changes the root. Duplicating the odd hash is what made CVE-2012-2459 possible, so real nodes also reject blocks that repeat a payment.</p>')

K.must('What a blockchain is', 'Blocks linked by hashes, shared by many nodes, plus a consensus rule. Haber and Stornetta 1991, Nakamoto 31 October 2008, genesis block 3 January 2009. Strong integrity and availability, weak confidentiality.')
K.must('Proof of work', 'Hash below a target, 16<sup>k</sup> expected tries for k hex zeros, one hash to check. Retarget every 2016 blocks to 10 minutes, capped at 4 times. Reward 50 / 2<sup>n</sup>, 3.125 since April 2024, 21 million cap.')
K.must('Merkle trees', 'Parent = H(left &#8214; right), odd node paired with itself, root in the header, proofs of &lceil;log<sub>2</sub> n&rceil; hashes (SPV). CVE-2012-2459 duplicate weakness.')
K.must('Consensus attacks', 'Double spend race, catch up (q/p)<sup>z</sup>, Nakamoto formula (q = 0.1, z = 6: 0.024%). 51% attacks: Bitcoin Gold 2018, Ethereum Classic 2019 and 2020. Selfish mining (one third), eclipse, Sybil.')
K.must('Proof of stake', 'Ethereum since the Merge (15 September 2022): 32 ether validators, 12 s slots, 32 slot epochs, finality at two thirds after two epochs, slashing for double signing, weak subjectivity checkpoints.')
K.must('Keys and wallets', 'Key = ownership. secp256k1, address = hash of public key. BIP 39: 128 + 4 bits = 12 words of 2048. Hot, hardware, cold, multisig. Mt. Gox 2014, WazirX 2024, Bybit 2025 (about 1.5 billion dollars). Never share the seed phrase, check what you sign.')
K.must('Privacy and tracing', 'Pseudonymous, not anonymous. Common input clustering (Meiklejohn 2013), KYC at exchanges, Colonial Pipeline 63.7 of 75 bitcoin seized (2021), mixers, Monero, cryptojacking.')

T = K.topic(
    slug='cy-blockchain', topic='cy-blockchain', step=(3, 'Blockchain and emerging systems', 'cy-a3', 'How blockchains, cryptocurrencies and smart contracts are secured, and how they are attacked.', 'Advanced'),
    title='Blockchain security: hash chains, mining, consensus and wallets', short='Blockchain security', badge='3.1', minutes=90,
    lead='How a blockchain keeps one honest history among strangers: hash linked blocks, proof of work and its maths, Merkle proofs, the double spend race and 51% attacks, proof of stake and slashing, and the keys and wallets where most real losses happen, with tracing and privacy at the end.',
    desc='blockchain, Bitcoin, distributed ledger, hash chain, block header, SHA-256, proof of work, mining, nonce, difficulty, retarget, halving, block reward, Merkle tree, Merkle proof, SPV, consensus, fork, longest chain, double spend, 51% attack, Nakamoto formula, selfish mining, eclipse attack, Sybil attack, proof of stake, validator, slashing, finality, Ethereum Merge, wallet, private key, seed phrase, BIP 39, multisig, hardware wallet, Mt. Gox, WazirX, Bybit, blockchain analysis, common input heuristic, Colonial Pipeline, cryptojacking',
    summary='Hash linked blocks, proof of work maths, Merkle proofs, forks and double spends, 51% attacks, proof of stake and slashing, wallets and key theft, and tracing on a public chain.',
    keywords=['blockchain', 'Bitcoin', 'proof of work', 'Merkle tree', 'double spend', '51% attack', 'proof of stake', 'wallet', 'seed phrase', 'blockchain analysis'],
    recap='<p>Hashes make history tamper evident, work or stake makes it expensive to rewrite, and keys decide who can spend. Most losses come from stolen keys and tricked people, not broken maths.</p>',
    added='2026-11-22')
