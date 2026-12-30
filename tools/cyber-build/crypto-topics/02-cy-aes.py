# Cryptography 1.2: symmetric encryption, AES and modes of operation. Checked against FIPS 197 (AES, including the
# worked examples {57}+{83} = {d4}, {57}.{83} = {c1}, xtime of {57} and Appendix C.1), NIST SP 800-38A (ECB, CBC,
# CTR), SP 800-38D (GCM), SP 800-131A Rev. 2 (3DES retired after 2023), RFC 8439 (ChaCha20-Poly1305), RFC 5652
# section 6.3 (PKCS 7 padding), Vaudenay (2002) on padding oracles, Bhargavan and Leurent (2016) on Sweet32, and the
# cryptography package documentation for AESGCM.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-aes')
K = Kit()


def _gm(a, b):
    """GF(2^8) multiply, used only to check a problem answer below."""
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = ((a << 1) ^ (0x11B if a & 0x80 else 0)) & 0xFF
        b >>= 1
    return r


K.code('gf_maths', r'''
# Arithmetic in GF(2^8), the field of 256 bytes that AES works in
def xtime(a):                       # multiply by 2: shift left, and reduce if a 9th bit appears
    a = a << 1
    if a & 0x100:
        a = a ^ 0x11B               # x^8 + x^4 + x^3 + x + 1
    return a

def gmul(a, b):                     # multiply: add (XOR) shifted copies, like long multiplication
    result = 0
    while b:
        if b & 1:
            result = result ^ a
        a = xtime(a)
        b = b >> 1
    return result

print("addition is XOR: {57} + {83} =", hex(0x57 ^ 0x83))

a = 0x57
for power in [1, 2, 4, 8, 16]:
    print("{57} x", power, "=", hex(a))
    a = xtime(a)

print("{57} x {83} =", hex(gmul(0x57, 0x83)))
print("{57} x {13} =", hex(gmul(0x57, 0x13)))

for b in range(1, 256):             # every non zero byte has an inverse
    if gmul(0x53, b) == 1:
        print("inverse of {53} is", hex(b))
        break
''', long=True)

K.code('aes_core', r'''
# AES-128 from scratch, checked against the example in FIPS 197 (Appendix C.1). For learning only.
def xtime(a):                       # multiply by 2 in GF(2^8)
    a = a << 1
    if a & 0x100:
        a = a ^ 0x11B
    return a

def gmul(a, b):                     # multiply two bytes in GF(2^8)
    result = 0
    while b:
        if b & 1:
            result = result ^ a
        a = xtime(a)
        b = b >> 1
    return result

# 3 generates every non zero byte: 3^0, 3^1, ..., 3^254. Log tables then give inverses quickly.
EXP = [1] * 255
for i in range(1, 255):
    EXP[i] = gmul(EXP[i - 1], 3)
LOG = [0] * 256
for i in range(255):
    LOG[EXP[i]] = i

def inverse(a):
    if a == 0:
        return 0
    return EXP[(255 - LOG[a]) % 255]

SBOX = []                           # inverse, then a fixed bit mixing (affine) step, then XOR 0x63
for x in range(256):
    b = inverse(x)
    s = 0x63
    for i in range(8):
        bit = (b >> i) ^ (b >> ((i + 4) % 8)) ^ (b >> ((i + 5) % 8)) ^ (b >> ((i + 6) % 8)) ^ (b >> ((i + 7) % 8))
        s = s ^ ((bit & 1) << i)
    SBOX.append(s)

def sub_bytes(state):
    return [SBOX[v] for v in state]

def shift_rows(state):              # state is 16 bytes, column by column
    out = [0] * 16
    for i in range(16):
        row, col = i % 4, i // 4
        out[i] = state[row + 4 * ((col + row) % 4)]
    return out

def mix_columns(state):
    out = []
    for c in range(4):
        a0, a1, a2, a3 = state[4 * c:4 * c + 4]
        out.append(gmul(a0, 2) ^ gmul(a1, 3) ^ a2 ^ a3)
        out.append(a0 ^ gmul(a1, 2) ^ gmul(a2, 3) ^ a3)
        out.append(a0 ^ a1 ^ gmul(a2, 2) ^ gmul(a3, 3))
        out.append(gmul(a0, 3) ^ a1 ^ a2 ^ gmul(a3, 2))
    return out

def add_round_key(state, key):
    return [state[i] ^ key[i] for i in range(16)]

def expand_key(key):                # 11 round keys of 16 bytes from one 16 byte key
    keys = [list(key)]
    rcon = 1
    for r in range(1, 11):
        prev = keys[-1]
        t = [SBOX[prev[13]] ^ rcon, SBOX[prev[14]], SBOX[prev[15]], SBOX[prev[12]]]
        new = []
        for i in range(16):
            if i < 4:
                new.append(prev[i] ^ t[i])
            else:
                new.append(prev[i] ^ new[i - 4])
        keys.append(new)
        rcon = xtime(rcon)
    return keys

def encrypt_block(block, key):
    keys = expand_key(key)
    state = add_round_key(list(block), keys[0])
    for r in range(1, 11):
        state = sub_bytes(state)
        state = shift_rows(state)
        if r < 10:                  # the last round has no MixColumns
            state = mix_columns(state)
        state = add_round_key(state, keys[r])
    return bytes(state)

key = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
plain = bytes.fromhex("00112233445566778899aabbccddeeff")
cipher = encrypt_block(plain, key)
print("S-box of {53}:", hex(SBOX[0x53]), "(FIPS 197 says 0xed)")
print("ciphertext   :", cipher.hex())
print("FIPS 197 says: 69c4e0d86a7b0430d8cdb78070b4c55a")
print("match:", cipher.hex() == "69c4e0d86a7b0430d8cdb78070b4c55a")
''', long=True)

K.code('modes_demo', r'''
# Block cipher modes: why ECB leaks patterns and CBC and CTR do not
import hashlib
import hmac

def round_function(half, key, r):           # any mixing function works inside a Feistel network
    return hmac.new(key, bytes([r]) + half, hashlib.sha256).digest()[:8]

def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

def encrypt_block(block, key):              # a 16 byte Feistel block cipher, the structure DES used
    left, right = block[:8], block[8:]
    for r in range(4):
        left, right = right, xor(left, round_function(right, key, r))
    return left + right

def decrypt_block(block, key):              # the same rounds backwards: round_function is never inverted
    left, right = block[:8], block[8:]
    for r in range(3, -1, -1):
        left, right = xor(right, round_function(left, key, r)), left
    return left + right

def blocks(data):
    return [data[i:i + 16] for i in range(0, len(data), 16)]

key = b"a demo key only"
message = b"PAY RIYA 100 RS." * 3 + b"PAY AMIT 500 RS."      # four 16 byte blocks, three the same

ecb = [encrypt_block(b, key) for b in blocks(message)]
print("ECB:")
for c in ecb:
    print("  ", c.hex())

iv = bytes(16)                               # use a random IV in real life: secrets.token_bytes(16)
prev, cbc = iv, []
for b in blocks(message):
    c = encrypt_block(xor(b, prev), key)
    cbc.append(c)
    prev = c
print("CBC:")
for c in cbc:
    print("  ", c.hex())

nonce = b"nonce123"
ctr = []
for i, b in enumerate(blocks(message)):
    pad = encrypt_block(nonce + i.to_bytes(8, "big"), key)
    ctr.append(xor(b, pad))
print("CTR:")
for c in ctr:
    print("  ", c.hex())

back = b"".join(decrypt_block(c, key) for c in ecb)
print("ECB decrypts back:", back == message)
''', long=True)

K.code('pkcs7', r'''
# PKCS 7 padding: fill the last block with N bytes of value N
def pad(data, size=16):
    n = size - len(data) % size            # always 1 to 16 bytes, never 0
    return data + bytes([n]) * n

def unpad(data, size=16):
    n = data[-1]
    if n < 1 or n > size or data[-n:] != bytes([n]) * n:
        raise ValueError("bad padding")
    return data[:-n]

for msg in [b"HELLO", b"EXACTLY16BYTES!!", b""]:
    padded = pad(msg)
    print(len(msg), "bytes ->", len(padded), "bytes, ends with", padded[-3:].hex())

print(unpad(pad(b"HELLO")))
try:
    unpad(b"HELLO" + bytes([3, 3, 2]))
except ValueError as error:
    print("rejected:", error)
''')

K.code('aes_gcm', r'''
# Real AES-256-GCM with the cryptography package (pip install cryptography)
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

key = AESGCM.generate_key(bit_length=256)
aes = AESGCM(key)
nonce = os.urandom(12)                     # 96 bits, NEW for every message with this key
header = b"order 1044"                     # sent in clear, but protected against changes

sealed = aes.encrypt(nonce, b"PAY RIYA 100 RS.", header)
print(len(sealed), "bytes = 16 bytes of message + 16 byte tag")
print("opened:", aes.decrypt(nonce, sealed, header))

changed = bytearray(sealed)
changed[0] = changed[0] ^ 1                # an attacker flips one bit
try:
    aes.decrypt(nonce, bytes(changed), header)
except InvalidTag:
    print("changed message rejected")

try:
    aes.decrypt(nonce, sealed, b"order 9999")
except InvalidTag:
    print("changed header rejected")
''')

K.lesson('idea', 'Symmetric encryption and block ciphers', f'''
<h3>A bread mixer for messages</h3>
<p>You put flour, water, salt and a small piece of yeast into a machine. It kneads, folds, turns, and kneads again. After a minute you can still see where the salt was. After ten minutes nobody in the world can say which grain was where.</p>
<p>A block cipher is such a machine. Into it go 16 bytes of message and the key. Out come 16 bytes that look like chance. The only difference from the dough: whoever has the key can let the machine run backwards, and out of the dough come flour, water and salt.</p>
{wwh('<b>Symmetric encryption</b> uses the same secret key to encrypt and decrypt. A <b>block cipher</b> such as AES encrypts one fixed size block (128 bits for AES) at a time. A <b>mode of operation</b> says how to use it for longer messages.',
     'Symmetric ciphers are fast, so they encrypt almost all real data. Public key cryptography, covered later, is mostly used to agree on a symmetric key.',
     'A block cipher is a keyed permutation: for each key it shuffles all 2<sup>128</sup> possible blocks in a way that looks random. It is built from many rounds of simple steps that create <b>confusion</b> (the key is mixed in non linearly) and <b>diffusion</b> (each input bit affects every output bit).')}
{src('FIPS 197, NIST SP 800-38A and 800-38D, SP 800-131A Rev. 2, RFC 8439, RFC 5652, Vaudenay (2002), Bhargavan and Leurent (2016).')}
{table(['Cipher', 'Year', 'Block', 'Key', 'Status'], [
    ['DES', '1977', '64 bits', '56 bits', 'Broken by brute force (1998)'],
    ['3DES', '1998', '64 bits', '112 bits effective', 'Retired by NIST after 2023, small block (Sweet32)'],
    ['AES', '2001', '128 bits', '128, 192 or 256 bits', 'The standard. No practical attack'],
    ['ChaCha20', '2008', 'Stream cipher', '256 bits', 'Standard in TLS 1.3, fast without AES hardware']])}
<h3>How the world looked for a cipher</h3>
<p>The first row is the story of a lock that grew old. DES had 56 bits. In 1977 this was a lot. In 1998 some people built a machine for a quarter of a million dollars that opened it in 56 hours. Nothing about the cipher itself had become worse. The computers had become faster.</p>
<p>For the successor people did something clever. They held a competition and asked everybody to attack the candidates. For three years the best in the subject tried to break each other&rsquo;s designs. In October 2000 a design by two Belgians won, Rijndael, and it has been called AES ever since. It is used by your phone, your wireless and nearly every website.</p>
<p>It is worth looking at the way it came about. The trust in AES does not come from someone saying &ldquo;This is good&rdquo;. It comes from hundreds of people who would have become famous if they had shown that it is bad. So far nobody has.</p>
<h3>Two words from 1949</h3>
<p>Confusion: you should not be able to tell from the result how the key was involved. Diffusion: if one grain of salt is moved, the whole dough changes. Every step that you will see in this chapter serves one of these two.</p>
{note('Shannon named the two goals in 1949: confusion hides how the key relates to the ciphertext, diffusion spreads each plaintext bit over the whole ciphertext. Every modern block cipher is built around them.', 'exam')}
''', kw=['symmetric encryption', 'block cipher', 'DES', '3DES', 'AES', 'Rijndael', 'Deep Crack', 'confusion', 'diffusion', 'permutation', 'ChaCha20'])

K.lesson('gf', 'The maths inside AES: the field GF(2<sup>8</sup>)', f'''
<h3>Money that always lies on the table</h3>
<p>Four people play a game for matches. There are exactly 256 matches in the box, and however one plays, adds, multiplies or divides, there is always a number between 0 and 255 in the end. Never a half, never 300. With normal arithmetic that would not work. 200 plus 100 is already too much.</p>
<p>AES needs exactly such a game, since it calculates with bytes, and a byte has nothing but 256 possibilities. And because it has to be possible to go backwards, every step has to be reversible. So people took a set of rules that a Frenchman had thought of at the age of 20.</p>
{wwh('<b>GF(2<sup>8</sup>)</b> is a set of 256 elements (the bytes) where addition is XOR and multiplication is polynomial multiplication modulo m(x) = x<sup>8</sup> + x<sup>4</sup> + x<sup>3</sup> + x + 1.',
     'AES needs byte operations that can be undone (a field has inverses) and that mix bits in a non linear way. GF(2<sup>8</sup>) gives both, and it fits exactly in one byte.',
     'Add with XOR. Multiply by 2 with <code>xtime</code>: shift left one bit and, if a 9th bit appears, XOR with 0x11B. Multiply by any byte by adding shifted copies. The inverse of a is the byte b with a &middot; b = 1.')}
{run('gf_maths')}
<h3>Adding is turning over</h3>
<p>Adding is XOR: the same gives 0, different gives 1. 57 plus 83 is d4. And as you have already seen with the coins: if one adds the same thing twice, it is gone again. Here adding and subtracting are the same, and that is handy.</p>
<h3>Doubling with a rule for overflowing</h3>
<p>Multiplying by two means moving all the bits one place to the left. 57 becomes ae. If one falls out at the left end, one has a ninth bit and is outside the 256. Then one adds a fixed number, 11B, and is back inside again.</p>
<p>Follow it in the output: 57, ae, 47, 8e, 7. From ae to 47 something fell out. ae moved to the left is 15c, and 15c XOR 11b is 47. You can do that with pencil and paper.</p>
<p>All the rest is composed of this. 13 in hexadecimal is 16 and 2 and 1. So 57 times 13 is 7 plus ae plus 57, all with XOR, and that gives fe.</p>
{fxs(fx('Addition', 'a + b = a &oplus; b', '{{57}} + {{83}} = {{d4}}. Subtraction is the same as addition.', key=True),
     fx('Multiply by 2 (xtime)', 'xtime(a) = (a &laquo; 1) &oplus; (0x11B if bit 7 of a was 1)', '{{57}} &middot; 2 = {{ae}}, &middot; 4 = {{47}}, &middot; 8 = {{8e}}, &middot; 16 = {{07}}.', key=True),
     fx('General multiply', '{{57}} &middot; {{13}} = {{57}} &middot; (16 + 2 + 1) = {{07}} &oplus; {{ae}} &oplus; {{57}} = {{fe}}', 'Write the second byte as a sum of powers of 2 and add the xtime results.'),
     fx('Inverse', 'a<sup>&minus;1</sup> = a<sup>254</sup>, because a<sup>255</sup> = 1 for a &ne; 0', 'The inverse of {{53}} is {{ca}}. The S-box applies an affine map to this inverse: S(53) = {{ed}}.'))}
<h3>What do we need the inverse for</h3>
<p>For every number except 0 there is a partner, so that both multiplied give 1. For 53 it is ca. This partner jumps back and forth wildly: neighbours have partners that have nothing to do with one another. AES uses exactly this. Its swapping table consists of partners, stirred once more.</p>
<p>It could also have been a table with random numbers. But then people would have asked: &ldquo;Why these ones in particular? Is there a back door in them?&rdquo; That had happened with DES, and the mistrust lasted for years. Here everybody can calculate the table themselves. A design which explains itself does not need to be believed.</p>
{deep('Why the S-box resists attacks', '<p>Linear cryptanalysis (Matsui, 1993) looks for linear equations between input, output and key bits that hold more often than half the time. Differential cryptanalysis (Biham and Shamir, 1990) looks for input differences that cause one output difference with high probability. Inversion in GF(2<sup>8</sup>) has the best possible behaviour for an 8 bit map: no input difference leads to any output difference with probability above 4/256, and the best linear approximation holds with probability at most 1/2 + 16/256. AES then uses ShiftRows and MixColumns so that any 4 round path must pass through at least 25 S-boxes, which makes both attacks far more expensive than brute force.</p>')}
''', kw=['GF(2^8)', 'finite field', 'Galois field', 'polynomial', 'xtime', '0x11B', 'irreducible polynomial', 'inverse', 'S-box', 'linear cryptanalysis', 'differential cryptanalysis'])

K.lesson('aes', 'How AES works: rounds, state and key schedule', f'''
<h3>Four steps of a dance</h3>
<p>A folk dance for 16 people in a square, four by four. First step: everybody changes their hat according to a fixed list. Second step: the rows move sideways, the first not at all, the second by one, the third by two, the fourth by three. Third step: in each column all four join hands and mix. Fourth step: the caller whispers something into everybody&rsquo;s ear, and what he whispers is known only to whoever has the sheet of paper.</p>
<p>Then from the beginning. Ten times.</p>
{wwh('<b>AES</b> encrypts a 128 bit block with a 128, 192 or 256 bit key, using 10, 12 or 14 rounds of SubBytes, ShiftRows, MixColumns and AddRoundKey on a 4 &times; 4 byte state.',
     'It is the most used cipher in the world. Understanding its steps tells you why a key alone is not enough: the mode, the IV and the integrity check matter just as much.',
     'Start with AddRoundKey using the first round key. Then do the full round 9 times (for AES-128) and a last round without MixColumns. Decryption runs the inverse steps in reverse order.')}
{viz('cyaesround')}
<h3>Follow one byte</h3>
<p>The animation uses the example from the official document. In the top left corner there is 00, and the key there is 00 as well. XOR gives 00. The hat list turns 00 into 63. The first row does not move. Then the column mixes: 2 times 63, 3 times 53, e0 and 8c. This gives 5f.</p>
<p>In this one number there are now four bytes. After the next round there are sixteen in it, all of them. So after two rounds each place depends on every other. The remaining eight rounds are the kneading until nobody can find anything any more.</p>
<p>Use the second tip and change the last digit of the message from f to e. One bit. At the end about half of all bits are different.</p>
{run('aes_core')}
<h3>The best line in this chapter</h3>
<p>&ldquo;match: True&rdquo;. The program is built from scratch, with the arithmetic from the last lesson, and what comes out is exactly the row of characters that is printed in the standard. 69c4e0d8. Every AES in the world, in your phone, in a bank, in a satellite, gives the same 16 bytes for this input. If one bit were different, it would not be AES.</p>
{table(['Step', 'What it does', 'Purpose'], [
    ['SubBytes', 'Each byte through the S-box', 'Confusion: the only non linear step'],
    ['ShiftRows', 'Row r rotates left by r places', 'Diffusion across columns'],
    ['MixColumns', 'Each column times a fixed 4 &times; 4 matrix in GF(2<sup>8</sup>)', 'Diffusion within a column'],
    ['AddRoundKey', 'XOR with the round key', 'Mixes in the secret key'],
    ['Key schedule', 'RotWord, SubWord and a round constant', 'A different key for every round']])}
{fx('MixColumns', '[b<sub>0</sub>, b<sub>1</sub>, b<sub>2</sub>, b<sub>3</sub>] = [[2,3,1,1],[1,2,3,1],[1,1,2,3],[3,1,1,2]] &middot; [a<sub>0</sub>, a<sub>1</sub>, a<sub>2</sub>, a<sub>3</sub>]', 'All products and sums in GF(2<sup>8</sup>). Change one input byte and all four outputs change.', key=True)}
<h3>Without which step would it fall apart</h3>
<p>Read the right-hand column of the table and leave out one row in your thoughts. Without the hats everything would be only adding and moving, and that can be solved as a system of equations, like in school. Without moving the rows the four columns would never have anything to do with one another, and one would have four small ciphers instead of one big one. Without the whispering there would be no secret, and anybody could dance it backwards.</p>
{note('The program is for learning only. Real code must use a tested library, because simple implementations leak the key through timing and cache use (table lookups take different times for different bytes). Modern CPUs offer AES instructions (AES-NI) that run in constant time.', 'warn')}
<h3>Why you should never use this program</h3>
<p>It gives the right answer. But it does not always take equally long, and the time depends on the key. If you measure for long enough, you learn something about it. It is like with a person who gives nothing away but goes red with certain questions. Processors today have commands of their own for AES that always take the same time. Use a library that uses them.</p>
''', kw=['AES', 'rounds', 'state', 'SubBytes', 'ShiftRows', 'MixColumns', 'AddRoundKey', 'key schedule', 'AES-128', 'AES-256', 'biclique', 'AES-NI', 'FIPS 197'])

K.lesson('modes', 'Modes of operation: ECB, CBC and CTR', f'''
<h3>The stamp and the picture</h3>
<p>A child has a stamp for every coloured tile. Red tile: star. White tile: moon. It covers a whole mosaic with it. Nobody knows what colour a star means. But if you step back, you can still see the dolphin.</p>
<p>If you encrypt each block of 16 bytes by itself and always with the same key, this is exactly what you get. The colours are secret. The dolphin is not.</p>
{wwh('A <b>mode of operation</b> turns a block cipher into a way to encrypt messages of any length. <b>ECB</b> encrypts blocks separately, <b>CBC</b> chains each block to the previous ciphertext, <b>CTR</b> XORs the message with an encrypted counter.',
     'The mode decides what an attacker can see. ECB shows repeated blocks. A repeated CTR nonce reveals the XOR of two messages. A predictable CBC IV allowed the BEAST attack on TLS 1.0 in 2011.',
     'ECB: C<sub>i</sub> = E(P<sub>i</sub>). CBC: C<sub>i</sub> = E(P<sub>i</sub> &oplus; C<sub>i&minus;1</sub>), C<sub>0</sub> = IV. CTR: C<sub>i</sub> = P<sub>i</sub> &oplus; E(nonce &#8214; i).')}
{viz('cyecb')}
<h3>The padlock that you still see</h3>
<p>In the animation the picture consists of 64 small blocks. After encryption there are only 13 different ones, since most were the same in the first place, white and dark. In the left-hand picture the padlock is still there. Change the key: other colours, the same padlock. A stronger cipher does not help. The mistake is in how it is used.</p>
<p>In the two pictures beside it there is only noise. There the same tile looks different in every place.</p>
{viz('cycbc')}
<h3>Chaining</h3>
<p>One way: before a block is encrypted, it is mixed with the previous result. The first A is mixed with a random number, 3C, and becomes 98. The second A is mixed with 98 and becomes 5A. The same letter, two results. Without chaining there would have been 1D and 1D.</p>
<p>The random number at the beginning is called the initialisation vector. It is not secret. It merely has to be new and unpredictable every time, so that the same letter sent twice does not look the same twice.</p>
{run('modes_demo')}
<h3>Look at the first three lines</h3>
<p>The message says &ldquo;PAY RIYA 100 RS.&rdquo; three times and then &ldquo;PAY AMIT 500 RS.&rdquo;. With ECB there are three identical lines. Without knowing a single letter one knows: this person paid the same three times, and then something else. For some people this is already everything that they wanted to know.</p>
<p>With CBC and CTR there are four different lines.</p>
<h3>Counting instead of chaining</h3>
<p>The third way encrypts not the message at all but a counter: 1, 2, 3, 4. This gives a long row that looks random, and it is laid over the message like the coins in the last chapter. A list of coins from a small key. It is fast, for one can calculate all the blocks at the same time.</p>
<p>And it has inherited the old rule. The same counter values with the same key a second time, and the two rows cancel each other out. Hector would have had fun with it.</p>
{table(['Mode', 'Encrypt', 'Decrypt', 'Parallel', 'Rule'], [
    ['ECB', 'C<sub>i</sub> = E(P<sub>i</sub>)', 'P<sub>i</sub> = D(C<sub>i</sub>)', 'Yes', 'Never use for real data'],
    ['CBC', 'C<sub>i</sub> = E(P<sub>i</sub> &oplus; C<sub>i&minus;1</sub>)', 'P<sub>i</sub> = D(C<sub>i</sub>) &oplus; C<sub>i&minus;1</sub>', 'Decrypt only', 'Random, unpredictable IV. Add a MAC'],
    ['CTR', 'C<sub>i</sub> = P<sub>i</sub> &oplus; E(N &#8214; i)', 'Same as encrypt', 'Yes', 'Never repeat nonce and counter. Add a MAC'],
    ['GCM', 'CTR plus a GHASH tag', 'Check tag, then CTR', 'Yes', 'Unique 96 bit nonce. The default choice'],
    ['XTS', 'Tweaked per disk sector', 'Same idea', 'Yes', 'Disk encryption (BitLocker, FileVault, LUKS)']])}
{note('The program uses a small Feistel network as its block cipher, the structure of DES: split the block in halves, and in each round XOR one half with a function of the other half. A Feistel cipher decrypts by running the rounds backwards, even if the round function cannot be inverted.', 'tip')}
''', kw=['mode of operation', 'ECB', 'CBC', 'CTR', 'GCM', 'XTS', 'IV', 'nonce', 'ECB penguin', 'BEAST', 'Feistel network', 'parallel encryption'])

K.lesson('padding', 'Padding and the padding oracle attack', f'''
<h3>The egg box</h3>
<p>Eggs are sold in boxes of ten. You have 13. So the second box has seven empty hollows, and in transport the eggs would roll around. You put in something, and in such a way that the recipient knows what is an egg and what is filling.</p>
<p>The usual rule is pretty: if three places are missing, you write a 3 three times. If eleven are missing, you write 11 eleven times. The recipient looks at the last place, reads the number and takes away that many.</p>
{wwh('<b>PKCS 7 padding</b> adds N bytes of value N (1 &le; N &le; 16) so the message fills whole blocks. A <b>padding oracle</b> is any behaviour that tells an attacker whether a ciphertext decrypted to valid padding.',
     'It shows why "encrypt only" designs fail. The fix is authenticated encryption, which rejects any changed ciphertext before looking at its padding.',
     'The attacker changes the previous ciphertext block byte by byte. When the server says the padding is valid, the attacker knows that the last decrypted byte equals 01 (then 02 02, and so on) and can solve for the real plaintext byte with XOR.')}
{run('pkcs7')}
<h3>The full box</h3>
<p>5 bytes need 11 filling bytes, and in hexadecimal 11 is 0b. That fits. But look at the second line: 16 bytes, exactly full. And still a whole block is added, 16 times the number 16. This seems wasteful. If it were not done, the recipient would not know whether the last byte is a real one that happens to be a 1. There has to be filling always, so that one can always take it away without asking.</p>
{fxs(fx('Padding length', 'N = 16 &minus; (L mod 16)', 'L = 13 gives N = 3. L = 16 gives N = 16, a full extra block.', key=True),
     fx('Padding oracle cost', 'about 128 tries per byte on average, at most 256', 'A 16 byte block needs at most 16 &times; 256 = 4,096 requests.'))}
<h3>The shop assistant who says too much</h3>
<p>Now it becomes interesting. Somebody sends a box to the shop that they have changed a little. The assistant opens it. &ldquo;The filling is wrong&rdquo;, they say. Or: &ldquo;The filling is right, but I do not understand the content.&rdquo; Two different answers.</p>
<p>In 2002 Serge Vaudenay showed that this small difference is enough. Whoever may ask often enough and learns yes or no each time can read out the content, a byte at a time, without ever having the key. It is like the game with &ldquo;warmer&rdquo; and &ldquo;colder&rdquo;. The cipher was not broken. The assistant had been chatting.</p>
{attack([
    ['Sends changed CBC ciphertexts and watches for "bad padding" errors', 'Use authenticated encryption (AES-GCM). Check the MAC before decrypting'],
    ['Measures tiny timing differences between padding and MAC errors', 'Constant time checks and one generic error for every failure'],
    ['Flips bits in a CBC block to change the next plaintext block', 'Encrypt then MAC, or an AEAD mode']])}
<h3>Two remedies</h3>
<p>The smaller one: always the same answer. &ldquo;It did not work.&rdquo; No reason, no difference in time. This is right, but it is difficult to do perfectly, for a few millionths of a second are enough.</p>
<p>The bigger one: do not open anything that you have not checked. The box gets a seal. If the seal is broken, it goes back unopened. Then the assistant does not get as far as looking at the filling at all. This is the next lesson.</p>
<p>Remember in general: an error message is an answer. Each time when you write one, think about whom you are answering.</p>
''', kw=['padding', 'PKCS 7', 'padding oracle', 'Vaudenay', 'POODLE', 'Lucky Thirteen', 'CBC bit flipping', 'encrypt then MAC'])

K.lesson('aead', 'Authenticated encryption: AES-GCM and ChaCha20-Poly1305', f'''
<h3>Sealed and readable</h3>
<p>You send a parcel. The content is nobody&rsquo;s business. The address has to be legible, or it will not arrive. But no one should be able to change the address on the way without it being noticed. You would like one thing hidden and both protected.</p>
<p>This is what these methods do that have such an unwieldy name. They encrypt the message, and at the end they calculate a short seal over everything, over the hidden part and also over the part that was left open.</p>
{wwh('<b>AEAD</b> (authenticated encryption with associated data) gives confidentiality and integrity together. <b>AES-GCM</b> and <b>ChaCha20-Poly1305</b> encrypt the message and produce a 16 byte tag over the ciphertext and the associated data.',
     'An attacker who changes even one bit is caught before the data is used. This removes padding oracles and bit flipping attacks at once.',
     'Encrypt with a key, a unique nonce, the plaintext and optional associated data. Decrypt with the same key, nonce and associated data. If the tag does not match, the library raises an error and returns nothing.')}
<h3>Changing without reading</h3>
<p>Why is encryption by itself not enough? In counter mode the message lies under a row of coins. If somebody turns over one bit in the ciphertext, exactly this bit is turned over in the message. If they know that the amount is in the ninth place, they can make a 1 into a 9 without being able to read a single letter.</p>
<p>Most people think that what one cannot read, one cannot change either. That is wrong, and it is one of the most expensive mistakes in this subject.</p>
{local('aes_gcm', 'It needs the cryptography package: python3 -m pip install cryptography.')}
<h3>Three times rejected, once opened</h3>
<p>The output says: 32 bytes are 16 bytes of message and 16 bytes of seal. Then it is opened, everything is right. Then somebody changes a single bit: rejected. Then somebody changes the header, which was never encrypted at all: rejected. The library does not even give out half the content. If the seal does not fit, there is nothing.</p>
{table(['Choice', 'Use it for', 'Nonce rule'], [
    ['AES-256-GCM', 'Most data on servers and laptops with AES hardware', '96 bit, unique per key. Random nonces are fine up to about 2<sup>32</sup> messages per key'],
    ['ChaCha20-Poly1305', 'Phones and devices without AES hardware, and TLS 1.3', '96 bit, unique per key'],
    ['XChaCha20-Poly1305', 'Many messages with random nonces', '192 bit nonce, so random nonces are always safe'],
    ['AES-GCM-SIV', 'When a nonce might accidentally repeat', 'A repeat only reveals that two messages were equal']])}
<h3>The number that may only be used once</h3>
<p>For each message there is a nonce, a number that is used once. It may be public. It must merely never come twice with the same key. With GCM the punishment is particularly hard: the attacker does not only get the difference between the two messages, they can also forge seals from then on.</p>
<p>How does something like this happen? A server restarts and begins to count at 1 again. Somebody restores a backup, and the counter is back where it was on Tuesday. Two machines have the same key and both count from 1. Nobody has done anything stupid. So write next to each key who does the counting and what happens after a restart.</p>
<p>If you cannot say that with certainty, look at the third and fourth rows of the table.</p>
{note('Order matters if you build it yourself: encrypt, then compute a MAC over the ciphertext (encrypt then MAC). MAC then encrypt led to the padding oracle attacks on TLS. Better still, use an AEAD from a library and do not build it yourself.', 'exam')}
''', kw=['AEAD', 'authenticated encryption', 'AES-GCM', 'ChaCha20-Poly1305', 'tag', 'associated data', 'nonce reuse', 'forbidden attack', 'GCM-SIV', 'TLS 1.3', 'encrypt then MAC'])

K.lesson('keysize', 'Key sizes, brute force and the birthday bound', f'''
<h3>The chessboard and the grains of rice</h3>
<p>One grain on the first square, two on the second, four on the third. The king laughs. On the last square there would have to be more rice than the whole country harvests in centuries.</p>
<p>Every bit that you add to a key is another square. This is why there is a difference between 56 and 128 which one cannot feel. It is not a good twice as much. It is 72 doublings more, about 4.7 sextillion times as much.</p>
{wwh('The <b>key size</b> sets brute force cost: 2<sup>n</sup> keys for an n bit key. The <b>block size</b> sets how much data one key can safely encrypt before random collisions leak information.',
     'Choosing sizes is a real engineering decision: AES-128 is enough today against classical computers, AES-256 adds a margin against quantum search, and 64 bit blocks are no longer acceptable.',
     'Average brute force time = 2<sup>n&minus;1</sup> / speed. Grover reduces this to about 2<sup>n/2</sup>. Collisions among b bit blocks appear after about 2<sup>b/2</sup> blocks.')}
<h3>Calculate it once</h3>
<p>DES: 2 to the power of 55 attempts on average, the machine managed 90 billion a second. That is 4.6 days. With AES-128 let every person on Earth have a computer which manages a billion billion attempts a second. All together they still need more than 600 years. And such a computer does not exist.</p>
{fxs(fx('Brute force', 'average tries = 2<sup>n</sup> / 2 = 2<sup>n&minus;1</sup>', 'DES at 9 &times; 10<sup>10</sup> keys per second: 2<sup>55</sup> / (9 &times; 10<sup>10</sup>) s &asymp; 4.6 days.', key=True),
     fx('Grover’s quantum search', 'about 2<sup>n/2</sup> steps', 'AES-128 drops to about 64 bit security, AES-256 to 128 bits. Grover cannot be run in parallel efficiently, so the real cost is even higher.', key=True),
     fx('Birthday bound for blocks', 'collisions after about 2<sup>b/2</sup> blocks', '64 bit blocks: 2<sup>32</sup> blocks &times; 8 bytes = 32 GiB. 128 bit blocks: 2<sup>64</sup> blocks, about 256 billion GiB.'))}
<h3>Two things that make the wall smaller</h3>
<p>The first are quantum computers. In theory they can search with the square root of the number of steps. From 128 it becomes 64, from 256 it becomes 128. Therefore 256 is recommended for things that have to stay secret for a long time. It costs hardly any time, so there is little reason not to do it.</p>
<p>The second is less well known and has already done harm. It is not about the key but about the size of the block. If a block has only 64 bits, then after about 4 billion blocks two are the same by chance, and then patterns begin to shine through. 4 billion blocks of 8 bytes are 32 gigabytes. In 1977 that was more than anybody could imagine. Today it is one evening of films.</p>
{table(['Key', 'Classical security', 'Against Grover', 'Verdict'], [
    ['56 bit (DES)', '2<sup>56</sup>', '2<sup>28</sup>', 'Broken'],
    ['112 bit (3DES)', '2<sup>112</sup>', '2<sup>56</sup>', 'Retired: small block'],
    ['128 bit (AES-128)', '2<sup>128</sup>', '2<sup>64</sup>', 'Safe today'],
    ['256 bit (AES-256)', '2<sup>256</sup>', '2<sup>128</sup>', 'Safe long term']])}
<h3>A number is not a promise</h3>
<p>Take the last column with you, and one sentence too: 128 bits only count if they are 128 random bits. If the key consists of a password that somebody typed in, then the attacker does not try out keys but passwords, and of these there are not 2 to the power of 128. The next chapter is about this.</p>
''', kw=['key size', 'brute force', 'Grover', 'quantum', 'AES-256', 'birthday bound', 'block size', 'Sweet32', '3DES', '2^128'])

K.lesson('versus', 'Symmetric choices compared', f'''
<h3>Which pan</h3>
<p>Nobody asks in the kitchen which pan is the most secure. They ask what is going to be cooked. For encryption it is the same: the ciphers themselves are all good. The choice depends on the job.</p>
{versus('Picking a symmetric scheme', ['', 'AES-GCM', 'ChaCha20-Poly1305', 'AES-CBC + HMAC', 'AES-XTS', 'AES-ECB'], [
    ['Integrity', 'Yes (tag)', 'Yes (tag)', 'Yes, if MAC is checked first', 'No', 'No'],
    ['Speed', 'Very fast with AES-NI', 'Very fast in software', 'Slower, two passes', 'Fast', 'Fast'],
    ['Main risk', 'Nonce reuse is fatal', 'Nonce reuse is fatal', 'Padding oracles if done in the wrong order', 'Tampering not detected', 'Leaks patterns'],
    ['Where used', 'TLS, SSH, cloud storage', 'TLS on phones, WireGuard', 'Older systems', 'Disk encryption', 'Nowhere, for real data'],
    ['Verdict', 'Default choice', 'Default without AES hardware', 'Legacy, acceptable', 'Disks only', 'Avoid']],
    'Use an AEAD (AES-GCM or ChaCha20-Poly1305) for data in motion and in files, XTS for whole disks, and never ECB. The weakest part is usually nonce and key handling, not the cipher.')}
<h3>Three questions, and you know it</h3>
<p>Does it go over a network or into a file? Then a method with a seal: AES-GCM, or ChaCha20-Poly1305 if the device has no commands for AES. Is it a whole hard disk? Then XTS, since there every sector has to stay the same size and there is no room for a seal. Do many machines send with the same key, and nobody counts reliably? Then XChaCha20.</p>
<p>And the last column is there so that you recognise it. If you see ECB in a program, somebody took the first example they came across.</p>
''', kw=['comparison', 'AES-GCM vs ChaCha20', 'CBC HMAC', 'XTS', 'ECB', 'WireGuard', 'libsodium'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The lock and the person who listens at it</h3>
<p>A beginner tries a door and says &ldquo;Closed&rdquo;. A craftsperson knows what the bolt is made of. And then there are people who do not even touch the lock. They hold a stethoscope against it.</p>
<p>This is how it is with symmetric encryption. The mathematics has held for more than 20 years. What has been broken since then was always broken from the side: by time, by electricity consumption, by a noise.</p>
{ladder(
    '<p>One secret key locks and unlocks. AES is the cipher everyone uses. Never encrypt a picture or file block by block with ECB.</p>',
    '<p>Explain the AES round and the four steps, multiply in GF(2<sup>8</sup>), compare ECB, CBC, CTR and GCM, apply PKCS 7 padding, and use AES-GCM from a library with unique nonces.</p>',
    '<p>Pseudorandom permutations and the PRP/PRF switching lemma, IND-CPA security of CBC and CTR, IND-CCA and authenticated encryption (GCM, encrypt then MAC), padding oracles as chosen ciphertext attacks, and side channels: cache timing attacks on table based AES (Bernstein in 2005, and Osvik, Shamir and Tromer in 2006) and power analysis.</p>',
    '<p>Lightweight cryptography (Ascon, NIST SP 800-232, 2025), nonce misuse resistant AEAD (GCM-SIV, RFC 8452), wide block and tweakable ciphers, formal verification of constant time code, and the effect of quantum algorithms beyond Grover, such as Simon’s algorithm breaking some modes in the quantum query model.</p>')}
<h3>Small things need locks too</h3>
<p>At the last level stands Ascon, published as a standard in 2025. It is made for things that hardly have any computing power: a sensor in the ground, a label, a pacemaker. AES is not too weak for them. It is a little too heavy. So in 25 years the question has shifted from &ldquo;What is strong enough?&rdquo; to &ldquo;What is small enough?&rdquo;.</p>
{grow('Explain symmetric keys, AES and why ECB fails.',
      'Describe the AES round, compute in GF(2<sup>8</sup>), choose modes and use AES-GCM correctly.',
      'Define PRP and IND-CCA security, analyse padding oracles and side channels, and follow lightweight and misuse resistant designs.')}
''', kw=['beginner', 'expert', 'PRP', 'IND-CCA', 'side channel', 'cache timing', 'power analysis', 'Ascon', 'GCM-SIV', 'lightweight cryptography'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What the choice of a mode is worth</h3>
<p>One example. A program encrypts 200,000 customer records, each field with AES-256, but in ECB. The key is strong, the cipher excellent. Whoever gets a copy of the table sees at once which customers have the same birthday, the same postcode, the same diagnosis. With a public list they can put names to it.</p>
<p>Rectifying it afterwards takes 14 days at 480 euros, that is 6,720 euros. The difference at the beginning was one word in one line.</p>
<h3>A second example: the seed bank of Aleppo pepper in Kilis</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Kilis in the south of Turkey a cooperative of growers keeps a list of its seed: which variety, from whom, which field, what yield. The list is valuable, for two large companies would like to have it. Therefore Zeynep Aydın, who had studied computer science for two years before she took over her father&rsquo;s fields, had encrypted it. &ldquo;With AES&rdquo;, she said, and the older ones nodded, because it sounded good.</p>
<p>Every evening the encrypted list went to a storage service. One day her cousin Baran, who was staying with them over the holidays, opened the file and scrolled. He knew nothing about encryption. He was a carpet dealer. After a while he said: &ldquo;You have a pattern in there.&rdquo;</p>
<p>She looked. In a column, always at the same distance, stood the same row of 32 characters. Again and again. Then for a while another one. Then the first again.</p>
<p>&ldquo;That is the variety&rdquo;, said Baran. &ldquo;The one that you grow most of.&rdquo; He counted. 61 times. Zeynep went pale, for that was right. There are only 61 fields with this pepper. And next to it another row told which fields belonged to the same family.</p>
<p>She had encrypted each field of the table separately, and in the way the first example on the internet had shown. That evening she learnt the word ECB. It annoyed her for years that nobody had told her before, although it is in every book.</p>
<p>The repair took an afternoon. AES-GCM, a new number for every record, the name of the table in the open header, so that nobody can swap two rows. Then she remembered the counter. The program ran on two computers, hers and that of the cooperative. Both would have started at 1. She took random numbers and wrote next to them on a piece of paper: with around 300 records an evening this is enough for tens of thousands of years.</p>
<p>Baran looked over the new file. He scrolled for ten minutes. &ldquo;Ugly&rdquo;, he said then. &ldquo;You could not sell a carpet like that.&rdquo; It was the nicest thing that anyone said about her work that year.</p>
<h3>A wrong belief: AES-256 is on the box, so it is secure</h3>
<p>It is written on USB sticks, on apps and in tenders. &ldquo;Military grade encryption, AES-256.&rdquo; It is even true. The cipher is in there.</p>
<p>But this is as if a house had a very good front door. You do not know who has the key, or whether it is hanging next to it on a nail. You do not know if there is a window. In this chapter you saw four ways in which something with AES went wrong: the wrong mode, a number used twice, an assistant who talks, a program which goes red. In none of them was AES broken.</p>
<p>If somebody says AES-256, ask three questions: in which mode, where does the key come from, and who makes sure that the number does not repeat?</p>
<h3>What you should take with you</h3>
<p>Adding is turning over, and turning over twice is nothing. Hats, rows, columns, whisper, ten times. Never each tile by itself. There is always filling, even in a full box. An error message is an answer. What one cannot read, one can still change, so take a seal. The number is only used once, also after a restart. And ask about the mode, not about the 256.</p>
<p>Something for today: open the settings of your home wireless or those of your hard disk and see which method is named there. If it says AES with GCM, CCM or XTS, that is fine. If the word TKIP or WEP appears, there is something to do this evening.</p>
{recap([
    'Symmetric encryption uses one shared key. A <b>block cipher</b> encrypts fixed blocks. DES (56 bit) fell in 1998. <b>AES</b> (128 bit block, 128, 192 or 256 bit key) has been the standard since 2001.',
    'AES works in <b>GF(2<sup>8</sup>)</b>: add = XOR, multiply mod x<sup>8</sup> + x<sup>4</sup> + x<sup>3</sup> + x + 1 (0x11B). {{57}} + {{83}} = {{d4}}, {{57}} &middot; {{83}} = {{c1}}.',
    'Each AES round: <b>SubBytes</b> (S-box, non linear), <b>ShiftRows</b>, <b>MixColumns</b>, <b>AddRoundKey</b>. 10, 12 or 14 rounds. The last round has no MixColumns.',
    '<b>ECB</b> leaks repeated blocks. <b>CBC</b>: C<sub>i</sub> = E(P<sub>i</sub> &oplus; C<sub>i&minus;1</sub>) with a random IV. <b>CTR</b>: C<sub>i</sub> = P<sub>i</sub> &oplus; E(nonce &#8214; i), never repeat a nonce.',
    '<b>PKCS 7</b> adds N bytes of value N. A padding oracle decrypts CBC in about 128 tries per byte.',
    'Use <b>AEAD</b>: AES-GCM or ChaCha20-Poly1305, 96 bit unique nonce, 16 byte tag. Nonce reuse in GCM is catastrophic.',
    'Brute force: 2<sup>n&minus;1</sup> tries on average. Grover gives about 2<sup>n/2</sup>, so AES-256 for long term secrets. 64 bit blocks collide after about 2<sup>32</sup> blocks (Sweet32).'],
    'Cryptography 1.3 covers hash functions in depth, message authentication codes, and how to store passwords safely.')}
{files('Three tasks: PKCS 7 padding, checking and removing padding, and multiplying by 2 in GF(2<sup>8</sup>).')}
''', kw=['summary', 'recap'])

K.quiz('e', 'In symmetric encryption, the sender and receiver use', ['Different keys', 'The same secret key', 'No key', 'A public key'], 1, 'Symmetric means the same.', 'Both sides share one secret key.')
K.quiz('e', 'What is the AES block size?', ['64 bits', '128 bits', '256 bits', 'Any size'], 1, 'Always the same for AES.', 'AES always uses 128 bit blocks. Only the key size varies.')
K.quiz('e', 'How many rounds does AES-128 use?', ['8', '10', '12', '14'], 1, '128 bits: 10, 192: 12, 256: 14.', 'AES-128 has 10 rounds.')
K.quiz('e', 'Why is ECB mode unsafe?', ['It is slow', 'Identical plaintext blocks give identical ciphertext blocks', 'It needs a long key', 'It cannot decrypt'], 1, 'Think of the penguin.', 'Patterns in the data stay visible.')
K.quiz('m', 'In GF(2<sup>8</sup>), what is {57} + {83}?', ['{da}', '{d4}', '{c1}', '{140}'], 1, 'Addition is XOR.', '0x57 XOR 0x83 = 0xd4.')
K.quiz('m', 'Which AES step is the only non linear one?', ['ShiftRows', 'MixColumns', 'SubBytes', 'AddRoundKey'], 2, 'The S-box.', 'SubBytes uses inversion in GF(2<sup>8</sup>), which is non linear.')
K.quiz('m', 'CBC decryption of block i is', ['D(C<sub>i</sub>)', 'D(C<sub>i</sub>) XOR C<sub>i&minus;1</sub>', 'C<sub>i</sub> XOR IV', 'E(C<sub>i</sub>)'], 1, 'Undo the chain.', 'Encryption XORed with C<sub>i&minus;1</sub> before E, so XOR it after D.')
K.quiz('m', 'A 13 byte message with PKCS 7 and 16 byte blocks ends with', ['13 zero bytes', '03 03 03', '0D 0D 0D', '10 repeated 16 times'], 1, '16 &minus; 13.', 'Three bytes of value 3.')
K.quiz('m', 'What does the GCM tag protect?', ['Only the key', 'The ciphertext and the associated data', 'Only the nonce', 'Nothing'], 1, 'Integrity of what was sent.', 'The tag covers ciphertext and associated data, so any change is detected.')
K.quiz('h', 'Two messages are encrypted with AES-CTR, the same key and the same nonce. What leaks?', ['Nothing', 'The XOR of the two plaintexts', 'The key', 'Only the length'], 1, 'Same key stream.', 'C1 XOR C2 = P1 XOR P2, a two time pad.')
K.quiz('h', 'Why was 3DES retired even though 112 bit keys are hard to brute force?', ['It is too fast', 'Its 64 bit blocks collide after about 2<sup>32</sup> blocks (Sweet32)', 'It has no key schedule', 'It is not a block cipher'], 1, 'Block size, not key size.', 'The birthday bound on 64 bit blocks lets long connections leak.')
K.quiz('h', 'A server returns "bad padding" for some CBC ciphertexts and "bad data" for others. This enables', ['A brute force attack', 'A padding oracle attack that decrypts messages', 'Nothing harmful', 'A replay only'], 1, 'Vaudenay 2002.', 'Different errors tell the attacker when padding is valid, which leaks plaintext byte by byte.')
K.quiz('x', 'In the style of a Stanford CS 255 exam: what effective security does AES-128 keep against Grover’s algorithm?', ['128 bits', 'About 64 bits', '32 bits', 'None'], 1, 'Square root of 2<sup>128</sup>.', 'Grover searches N keys in about &radic;N steps, 2<sup>64</sup>.')
K.quiz('x', 'In the style of an MIT 6.857 problem: why does a Feistel network decrypt even when its round function F cannot be inverted?', ['F is always invertible', 'Each round computes L XOR F(R), and XOR with the same F(R) undoes it, so F is only ever evaluated', 'Decryption uses a different key', 'It does not decrypt'], 1, 'Look at what each round changes.', 'A round maps (L, R) to (R, L XOR F(R)). Knowing R you recompute F(R) and XOR again.')

K.calc('e', 'What is the AES block size in bits?', '128', 'Same for every key size.', ['AES fixes the block.', 'It is 16 bytes.', eq('16 &times; 8 = 128 bits')], check=16 * 8)
K.calc('e', 'How many rounds does AES-256 use?', '14', '10, 12, 14.', ['AES-128: 10.', 'AES-192: 12.', eq('AES-256: 14')], check=14)
K.calc('e', 'In GF(2<sup>8</sup>), what is {57} + {83}? Answer in hex, two digits.', 'd4', 'XOR.', ['0x57 = 0101 0111.', '0x83 = 1000 0011.', eq('XOR = 1101 0100 = d4')], check=format(0x57 ^ 0x83, '02x'))
K.calc('m', 'xtime({57}): multiply 0x57 by 2 in GF(2<sup>8</sup>). Answer in hex.', 'ae', 'Bit 7 of 0x57 is 0.', ['0x57 &laquo; 1 = 0xae.', 'No 9th bit, no reduction.', eq('= ae')], check=format(_gm(0x57, 2), '02x'))
K.calc('m', 'PKCS 7 padding for a 13 byte message with 16 byte blocks: how many padding bytes?', '3', 'N = 16 &minus; (L mod 16).', ['13 mod 16 = 13.', '16 &minus; 13 = 3.', eq('3 bytes, each 0x03')], check=16 - 13 % 16)
K.calc('m', 'PKCS 7 padding for a 32 byte message: how many padding bytes?', '16', 'Padding is never zero.', ['32 mod 16 = 0.', '16 &minus; 0 = 16.', eq('a whole extra block of 16 bytes')], check=16 - 32 % 16)
K.calc('m', 'DES with 9 &times; 10<sup>10</sup> keys per second. Average days to find the key (half of 2<sup>56</sup>), rounded?', '5', '2<sup>55</sup> / speed.', ['2<sup>55</sup> &asymp; 3.6 &times; 10<sup>16</sup>.', 'Divide by 9 &times; 10<sup>10</sup>: about 400,000 seconds.', eq('400,000 / 86,400 &asymp; 4.6, about 5 days')], check=round(2 ** 55 / 9e10 / 86400))
K.calc('h', 'What is {57} &middot; {83} in GF(2<sup>8</sup>)? Answer in hex.', 'c1', '{83} = 128 + 2 + 1.', ['{57}&middot;2 = ae, &middot;4 = 47, &middot;8 = 8e, &middot;16 = 07, &middot;32 = 0e, &middot;64 = 1c, &middot;128 = 38.', '{57}&middot;{83} = 38 &oplus; ae &oplus; 57.', eq('= c1')], check=format(_gm(0x57, 0x83), '02x'))
K.calc('h', 'How many 16 byte blocks does CTR need for a 1 MiB (2<sup>20</sup> byte) message?', '65536', 'Divide by 16.', ['2<sup>20</sup> bytes.', '16 = 2<sup>4</sup> bytes per block.', eq('2<sup>16</sup> = 65,536 blocks')], check=2 ** 20 // 16)
K.calc('h', 'Sweet32: 64 bit blocks collide after about 2<sup>32</sup> blocks. How many GiB is that?', '32', '8 bytes per block.', ['2<sup>32</sup> &times; 8 bytes = 2<sup>35</sup> bytes.', '1 GiB = 2<sup>30</sup> bytes.', eq('2<sup>35</sup> / 2<sup>30</sup> = 32 GiB')], check=2 ** 32 * 8 // 2 ** 30)
K.calc('x', 'In the style of an IIT Madras cryptography problem: MixColumns on the column d4 bf 5d 30. Top output byte = 2&middot;d4 &oplus; 3&middot;bf &oplus; 5d &oplus; 30. Answer in hex.', '04', '2&middot;d4: bit 7 set, so reduce.', ['2&middot;d4 = 1a8 &oplus; 11b = b3.', '3&middot;bf = 2&middot;bf &oplus; bf = 65 &oplus; bf = da.', eq('b3 &oplus; da &oplus; 5d &oplus; 30 = 04')], check=format(_gm(0xd4, 2) ^ _gm(0xbf, 3) ^ 0x5d ^ 0x30, '02x'))

K.assign('pad', 'e', 'PKCS 7 padding',
         '<p>Write <code>pad(data, size)</code> that adds N bytes of value N, where N = size &minus; (len(data) mod size). N is never 0.</p>',
         '''
def pad(data, size):
    # your code here
    pass
''', [('pad(b"HELLO", 8).hex()', '48454c4c4f030303'), ('len(pad(b"12345678", 8))', 16), ('pad(b"", 4).hex()', '04040404')],
         '''
def pad(data, size):
    n = size - len(data) % size
    return data + bytes([n]) * n
''', 'Compute n with %, then add bytes([n]) * n.', '<p>A message that already fills its last block still gets a full block of padding, so unpad never has to guess.</p>')
K.assign('unpad', 'm', 'Check and remove padding',
         '<p>Write <code>unpad(data, size)</code>. Read N from the last byte. Return the data without padding if 1 &le; N &le; size and the last N bytes all equal N. Otherwise return None.</p>',
         '''
def unpad(data, size):
    # your code here
    pass
''', [('unpad(bytes.fromhex("48454c4c4f030303"), 8)', 'HELLO'), ('unpad(bytes.fromhex("48454c4c4f030302"), 8)', None), ('unpad(bytes.fromhex("4142434400000000"), 8)', None)],
         '''
def unpad(data, size):
    n = data[-1]
    if n < 1 or n > size:
        return None
    if data[-n:] != bytes([n]) * n:
        return None
    return data[:-n].decode()
''', 'Check the range of N first, then compare the tail with bytes([n]) * n.', '<p>In a real system, never tell the sender which check failed. Different answers for bad padding and bad data are exactly the padding oracle.</p>')
K.assign('xtime', 'm', 'Multiply by 2 in GF(2<sup>8</sup>)',
         '<p>Write <code>xtime(a)</code> for a byte a: shift left by one bit, and if the result has bit 8 set (it is 256 or more), XOR it with 0x11B.</p>',
         '''
def xtime(a):
    # your code here
    pass
''', [('xtime(0x57)', 0xae), ('xtime(0xae)', 0x47), ('xtime(0x80)', 0x1b), ('xtime(0)', 0)],
         '''
def xtime(a):
    a = a << 1
    if a & 0x100:
        a = a ^ 0x11B
    return a
''', 'Shift with a << 1, test bit 8 with a & 0x100, and reduce with ^ 0x11B.', '<p>These are the FIPS 197 values: {57}&middot;2 = {ae} and {57}&middot;4 = {47}. Every AES multiplication is built from this one step.</p>')

K.must('AES', '128 bit block. Keys 128, 192, 256 bits with 10, 12, 14 rounds. SubBytes, ShiftRows, MixColumns, AddRoundKey. Last round no MixColumns.')
K.must('GF(2<sup>8</sup>)', 'Add = XOR. xtime: shift left, XOR 0x11B on overflow. {57}+{83} = {d4}, {57}&middot;{83} = {c1}. Inverse = a<sup>254</sup>.')
K.must('Modes', 'ECB leaks patterns. CBC: C<sub>i</sub> = E(P<sub>i</sub> &oplus; C<sub>i&minus;1</sub>), random IV. CTR: P<sub>i</sub> &oplus; E(N &#8214; i), unique nonce.')
K.must('Padding', 'PKCS 7: N bytes of value N, N = 16 &minus; L mod 16, never 0. Padding oracles decrypt CBC.')
K.must('AEAD', 'AES-GCM or ChaCha20-Poly1305. 96 bit nonce, 16 byte tag. Never reuse a nonce. TLS 1.3 allows only AEAD.')
K.must('Sizes', 'Brute force 2<sup>n&minus;1</sup>. Grover 2<sup>n/2</sup>. Block collisions after 2<sup>b/2</sup> blocks (Sweet32 on 64 bit blocks).')

T = K.topic(
    slug='cy-aes', topic='cy-aes', step=(1, 'Classical and symmetric cryptography', 'cy-c1', 'From Caesar to AES: how ciphers were broken, how modern block ciphers work, and how hashes and MACs protect data.', 'Intermediate'),
    title='Symmetric encryption: AES, GF(2⁸) and modes of operation', short='AES and modes', badge='1.2', minutes=75,
    lead='How modern symmetric encryption works: block ciphers from DES to AES, the field GF(2⁸) behind the S-box, the AES round step by step on real FIPS 197 numbers, ECB, CBC and CTR modes, PKCS 7 padding and the padding oracle, authenticated encryption with AES-GCM and ChaCha20-Poly1305, and key and block sizes against brute force, Grover and the birthday bound.',
    desc='symmetric encryption, block cipher, DES, 3DES, AES, Rijndael, GF(2^8), finite field, xtime, S-box, SubBytes, ShiftRows, MixColumns, AddRoundKey, key schedule, FIPS 197, modes of operation, ECB penguin, CBC, CTR, GCM, XTS, IV, nonce, Feistel network, PKCS 7 padding, padding oracle, POODLE, AEAD, AES-GCM, ChaCha20-Poly1305, nonce reuse, brute force, Grover, birthday bound, Sweet32',
    summary='GF(2⁸), the AES round, ECB, CBC and CTR, padding oracles, AES-GCM and key sizes.',
    keywords=['AES', 'GF(2^8)', 'S-box', 'ECB', 'CBC', 'CTR', 'GCM', 'padding oracle', 'ChaCha20', 'Grover'],
    recap='<p>AES itself is safe. Real failures come from the mode, the nonce and missing integrity: use an AEAD with unique nonces.</p>',
    added='2026-11-14')
