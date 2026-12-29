# Foundations 1.3: the maths for security. Checked against Katz and Lindell, Introduction to Modern Cryptography
# (3rd edition, 2020) appendix A (birthday bound), Shannon, "A Mathematical Theory of Communication" (1948),
# RFC 4648 (Base16, Base32, Base64), RFC 3629 (UTF-8), NIST SP 800-63B (memorised secrets) and Axelsson, "The
# Base-Rate Fallacy and the Difficulty of Intrusion Detection", ACM TISSEC 3(3) 2000.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq, frac, sqrt
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow
from cykit import talk

chapter('cy-maths')
K = Kit()

K.code('to_binary', r'''
# Turn a number into binary by dividing by 2 and keeping the remainders
number = 202
n = number
remainders = []
while n > 0:
    remainders.append(n % 2)     # the remainder is the next bit (from the right)
    n = n // 2

bits = ""
for r in reversed(remainders):   # read the remainders from the bottom up
    bits = bits + str(r)
print(number, "in binary is", bits)
print("Python agrees:", bin(number), hex(number))

# A character is stored as a number too
for ch in "Hi!":
    code = ord(ch)
    print(ch, "->", code, "->", format(code, "08b"), "-> hex", format(code, "02X"))
''')

K.code('xor_cipher', r'''
# XOR every byte of a message with a key byte. Doing it twice gives the message back.
message = "HELLO"
key = "K"

secret = []
for i in range(len(message)):
    m = ord(message[i])
    k = ord(key[i % len(key)])   # repeat the key if it is shorter
    secret.append(m ^ k)         # ^ is XOR in Python
print("encrypted bytes:", secret)
print("as hex:", " ".join(format(b, "02X") for b in secret))

back = ""
for i in range(len(secret)):
    k = ord(key[i % len(key)])
    back = back + chr(secret[i] ^ k)
print("decrypted:", back)

# The three rules that make this work
a = 0b1011
print(a ^ a, "(a xor a is 0)")
print(a ^ 0, "(a xor 0 is a)")
''')

K.code('mod_clock', r'''
# Modular arithmetic: count on a clock with n positions
print("15 mod 12 =", 15 % 12)        # 15:00 is 3 o'clock
print("-3 mod 26 =", -3 % 26)        # Python gives a positive answer
print("(7 + 9) mod 10 =", (7 + 9) % 10)
print("(7 x 9) mod 10 =", (7 * 9) % 10)

# The rules: you may take mod at every step and the answer is the same
a, b, n = 1234, 5678, 97
print((a * b) % n, "==", ((a % n) * (b % n)) % n)

# Caesar shift: each letter moves 3 places on a clock of 26 letters
word = "ATTACK"
shift = 3
out = ""
for ch in word:
    position = ord(ch) - ord("A")             # A=0, B=1, ... Z=25
    out = out + chr((position + shift) % 26 + ord("A"))
print(word, "->", out)
''')

K.code('key_space', r'''
# How many passwords exist, and how long does trying them all take?
guesses_per_second = 1_000_000_000      # an assumed attacker speed: one billion guesses each second
seconds_per_year = 365 * 24 * 3600

choices = [
    ("4 digit PIN", 10, 4),
    ("8 lowercase letters", 26, 8),
    ("8 characters from 95 keyboard symbols", 95, 8),
    ("12 characters from 95 keyboard symbols", 95, 12),
]
for name, symbols, length in choices:
    space = symbols ** length
    worst = space / guesses_per_second               # seconds to try every one
    print(name, "| space", space, "| worst case", round(worst / seconds_per_year, 6), "years")

# Each extra bit of key doubles the work
print("2 ** 128 keys =", 2 ** 128)
''')

K.code('birthday', r'''
import math

# Chance that at least two of k people share a birthday (365 days)
def shared(k, days=365):
    all_different = 1.0
    for i in range(k):
        all_different = all_different * (days - i) / days
    return 1 - all_different

for k in [10, 23, 50, 70]:
    print(k, "people ->", round(shared(k), 4))

# The quick formula: about 1.1774 x sqrt(N) tries give a 50% chance of a repeat
N = 365
print("50% point estimate:", round(1.1774 * math.sqrt(N), 1))

# For a hash with b bits there are N = 2 ** b values. About 2 ** (b / 2) tries find a collision.
for b in [32, 64, 128, 256]:
    print(b, "bit hash -> about 2 **", b // 2, "tries for a collision")
''')

K.code('bayes_alert', r'''
# An intrusion detector catches 99% of attacks and wrongly flags 1% of normal events.
# Only 10 in 10,000 events are attacks. If it raises an alarm, how likely is a real attack?
events = 10000
attacks = 10
normal = events - attacks

detection_rate = 0.99
false_alarm_rate = 0.01

true_alarms = attacks * detection_rate
false_alarms = normal * false_alarm_rate
print("true alarms:", true_alarms)
print("false alarms:", false_alarms)
print("P(attack | alarm) =", round(true_alarms / (true_alarms + false_alarms), 4))

# The same with Bayes rule written with probabilities
p_attack = attacks / events
p_alarm = detection_rate * p_attack + false_alarm_rate * (1 - p_attack)
print("Bayes rule gives  ", round(detection_rate * p_attack / p_alarm, 4))
''')

K.code('entropy', r'''
import math
import random

# Shannon entropy: the average number of bits of surprise per symbol
def entropy(data):
    counts = {}
    for symbol in data:
        counts[symbol] = counts.get(symbol, 0) + 1
    total = len(data)
    h = 0.0
    for c in counts.values():
        p = c / total
        h = h - p * math.log2(p)
    return h

print("aaaaaaaa      ->", round(entropy("aaaaaaaa"), 3), "bits per symbol")
print("abababab      ->", round(entropy("abababab"), 3))
print("english text  ->", round(entropy("the quick brown fox jumps over the lazy dog"), 3))

random.seed(3)
noise = [random.randrange(256) for i in range(4096)]
print("random bytes  ->", round(entropy(noise), 3), "(the most is 8 bits per byte)")

# Strength of a random password: length x log2(number of symbols)
print("random 12 char password from 95 symbols:", round(12 * math.log2(95), 1), "bits")
''', long=True)

K.code('base64_demo', r'''
import base64
import math

# Base64 turns any bytes into 64 safe text characters. Every 3 bytes become 4 characters.
data = "Hi!".encode()
text = base64.b64encode(data).decode()
print(data, "->", text)
print("back:", base64.b64decode(text))

for n in [1, 2, 3, 10, 100]:
    print(n, "bytes ->", 4 * math.ceil(n / 3), "Base64 characters")

# Base64 is an ENCODING, not encryption: anyone can decode it
print(base64.b64decode("cGFzc3dvcmQxMjM=").decode())
''')

K.lesson('bits', 'Bits, bytes, binary and hex', f'''
<h3>Lamps in the windows across the street</h3>
<p>Two children live opposite each other. At night they send each other numbers with the lamps in four windows. Lamp on or off. They have agreed that the window on the right counts 1, the next 2, the next 4, and the one on the left 8. If the first and the third from the left are on, that is 8 and 2, so 10.</p>
<p>With four windows they can say 16 different things. The older one says: &ldquo;If we had eight, we could do 256.&rdquo; They have just invented the byte.</p>
{src('RFC 4648 for Base64, RFC 3629 for UTF-8, and Katz and Lindell, Introduction to Modern Cryptography.')}
<p>A computer has nothing but such windows. Every photo, every message and every password is a long row of them, on or off, 1 or 0. One is a bit. Eight together are a byte.</p>
{wwh('A <b>bit</b> is a single 0 or 1. A <b>byte</b> is 8 bits and holds a value from 0 to 255. <b>Binary</b> writes numbers in base 2, <b>hexadecimal</b> (hex) in base 16 with the digits 0 to 9 and A to F.',
     'Keys, hashes, packets and files are all bytes. To read a hash, spot a malware signature or understand a key length, you must be at home with bits and hex.',
     'Each binary place is worth double the one to its right: 1, 2, 4, 8, 16 and so on. To convert to binary, divide by 2 again and again and read the remainders from the bottom up. To convert binary to hex, cut the bits into groups of four, because 2<sup>4</sup> = 16.')}
{viz('cybinary')}
<h3>How 202 turns into lamps</h3>
<p>The animation divides by 2 again and again and notes down whether something was left over. 202 is even, so 0. 101 is odd, so 1. 50, 25, 12, 6, 3, 1. In the end the notes are read from the bottom upwards: 1100 1010.</p>
<p>Check it with the windows: 128 plus 64 plus 8 plus 2. That is 202. If you get lost in between, this check always helps.</p>
<p>Then comes something practical. Eight zeros and ones are difficult to read, and one easily makes a mistake. So one takes four at a time and gives each group a single sign: 0 to 9 and then A to F. 1100 is 12, so C. 1010 is 10, so A. The byte is called CA. This is hexadecimal, and there is nothing more to it.</p>
{run('to_binary')}
{table(['Decimal', 'Binary', 'Hex', 'Where you meet it'], [
    ['0', '0000 0000', '00', 'An empty byte'],
    ['65', '0100 0001', '41', 'The letter A in ASCII'],
    ['127', '0111 1111', '7F', 'The largest value of a signed byte'],
    ['202', '1100 1010', 'CA', 'Any byte in a key or hash'],
    ['255', '1111 1111', 'FF', 'The largest byte. Also 255.255.255.0 in network masks']])}
<h3>Reading with the finger</h3>
<p>In security you will be looking at such pairs of signs all day long: keys, fingerprints, the beginning of a file. Remember three. 00 is empty. FF is full, 255. 41 is a capital A. With these three you will find your way about in most rows.</p>
{fxs(fx('Value of a binary number', 'b<sub>n&minus;1</sub>&middot;2<sup>n&minus;1</sup> + ... + b<sub>1</sub>&middot;2 + b<sub>0</sub>', 'Each bit b times its place value. 1100 1010 = 128 + 64 + 8 + 2 = 202.', key=True),
     fx('How many values n bits can hold', '2<sup>n</sup> values, from 0 to 2<sup>n</sup> &minus; 1', '8 bits: 256 values. 32 bits: about 4.3 billion. 128 bits: about 3.4 &times; 10<sup>38</sup>.', key=True),
     fx('Digits needed', 'one hex digit = 4 bits, one byte = 2 hex digits', 'A 256 bit hash is written as 64 hex characters.'))}
<p>Letters are numbers as well. Somebody once agreed that A is 65. For the letters of all languages one byte is not enough, so an ä or a Hindi letter needs two or three. This is a frequent source of mistakes: a program counts letters where it should count bytes, and reserves too little space.</p>
<h3>The parcel that only looks locked</h3>
<p>There is a way of writing bytes that uses only harmless letters: Base64. It exists because email was once only able to transport text. Three bytes become four letters.</p>
{run('base64_demo')}
<p>Look at the last line. Somebody had written down a strange row of signs, and out of it comes &ldquo;password123&rdquo;. No key was needed, no trick, one single line. This is not a lock. It is a parcel in brown paper: one cannot see what is inside, and anyone can open it.</p>
{fxs(fx('Base64 length', 'characters = 4 &times; &lceil;n / 3&rceil;', 'n is the number of bytes. Every 3 bytes (24 bits) become 4 characters of 6 bits each. Padding with = fills the last group.'))}
{note('Base64 and hex are encodings, not encryption. Anyone can decode them in one line. Attackers often hide data in Base64 hoping a human reviewer will not look closely.', 'warn')}
''', kw=['bit', 'byte', 'binary', 'hexadecimal', 'hex', 'ASCII', 'Unicode', 'UTF-8', 'Base64', 'encoding', 'place value'])

K.lesson('xor', 'XOR: the most important operation in cryptography', f'''
<h3>The light switch on the stairs</h3>
<p>In the stairwell there is a lamp with two switches, one at the top and one at the bottom. If you press one, the light changes. If you press the same one again, it is as it was before. It does not matter in which order you press them.</p>
<p>This is XOR. The key is a finger on the switch. Where the key has a 1, it presses. Where it has a 0, it leaves things alone. And whoever has the same key simply presses everything once more, and the message is there again.</p>
{wwh('<b>XOR</b> (exclusive or, written ⊕ or ^) outputs 1 when its two input bits differ and 0 when they match. On bytes, it works on each of the 8 bit pairs separately.',
     'XOR is fast, it undoes itself, and if one input is random the output is random too. This makes it the basic mixing step of almost every cipher.',
     'To encrypt, XOR the message with a key: c = m ⊕ k. To decrypt, XOR again with the same key: c ⊕ k = m ⊕ k ⊕ k = m. The key bits decide which message bits get flipped.')}
{viz('cyxor')}
<h3>Two letters, eight switches each</h3>
<p>In the animation the message is HI and the key is the letter K. H is 01001000, K is 01001011. They differ only in the last two places. So the result is 00000011. With I only one place is different.</p>
<p>What comes out are the bytes 03 and 02. Nobody would think of HI. Then K is put on top once more, and HI is there again.</p>
<p>Set the message and the key to the same word, for example CAT and CAT. Nothing but zeros. If you press each switch that is on, everything is dark. This is the rule &ldquo;a XOR a is 0&rdquo;, and it will help an attacker in a moment.</p>
{run('xor_cipher')}
{table(['a', 'b', 'a AND b', 'a OR b', 'a XOR b'], [['0', '0', '0', '0', '0'], ['0', '1', '0', '1', '1'], ['1', '0', '0', '1', '1'], ['1', '1', '1', '1', '0']])}
<h3>Why not one of the others</h3>
<p>Look at the table row by row and ask: if I know the result and one of the two, can I find the other one? With AND: the result is 0 and a is 0. Then b could be anything. It is lost. With OR likewise. Only with XOR can one always calculate back. This is why it is in nearly every encryption method in the world.</p>
{fxs(fx('XOR rules', 'a ⊕ 0 = a &nbsp;&nbsp; a ⊕ a = 0 &nbsp;&nbsp; a ⊕ b = b ⊕ a &nbsp;&nbsp; (a ⊕ b) ⊕ c = a ⊕ (b ⊕ c)', 'Together these give (m ⊕ k) ⊕ k = m, so XOR with the same key decrypts.', key=True),
     fx('XOR is addition without carry', 'a ⊕ b = (a + b) mod 2', 'For single bits. This is why XOR is "addition" in the field of two elements used inside AES.'))}
<h3>Do not use the same key twice</h3>
{steps('Worked example: why reusing an XOR key is fatal', [
    'Two messages m<sub>1</sub> and m<sub>2</sub> are encrypted with the same key k: c<sub>1</sub> = m<sub>1</sub> ⊕ k and c<sub>2</sub> = m<sub>2</sub> ⊕ k.',
    'An eavesdropper XORs the two ciphertexts: c<sub>1</sub> ⊕ c<sub>2</sub> = m<sub>1</sub> ⊕ k ⊕ m<sub>2</sub> ⊕ k.',
    eq('c<sub>1</sub> ⊕ c<sub>2</sub> = m<sub>1</sub> ⊕ m<sub>2</sub>'),
    'The key has vanished. The attacker now has the XOR of two real messages, and guessing a common word in one reveals the same spot in the other.',
    'This is why a one time pad key must be used only once. Soviet messages that reused pad pages were partly read by the US Venona project.'])}
<p>This is the most important calculation of the lesson, and you can picture it with the stairs. If two people press the same switches on two lamps, then the difference between the two lamps is afterwards the same as before. The pressing has cancelled itself out. The attacker does not know the key. He does not need it either. He puts both secret texts on top of each other, and the key disappears.</p>
<p>It sounds like an oversight that nobody would make. It has happened to states in wartime, to the first encryption for wireless networks, and it still happens in programs today. When you later read &ldquo;never use the nonce twice&rdquo;, think of the two lamps.</p>
''', kw=['XOR', 'exclusive or', 'truth table', 'one time pad', 'Vernam', 'key reuse', 'stream cipher'])

K.lesson('mod', 'Modular arithmetic: maths on a clock', f'''
<h3>The merry-go-round with twelve horses</h3>
<p>A merry-go-round has twelve horses, numbered from 0 to 11. You are standing in front of number 10. It turns five places further. Now 3 is in front of you. It does not matter whether it turned five places or 17 or 29. You only ever see where it stopped.</p>
<p>Calculating with a remainder means exactly this: how many full turns there were is forgotten. Only the place counts.</p>
{wwh('<b>a mod n</b> is the remainder when a is divided by n. Working "mod n" means every result wraps around into the range 0 to n &minus; 1, like the hours on a clock.',
     'Computers have fixed size numbers, so arithmetic wraps naturally. More importantly, public key cryptography is built on operations that are easy mod n but hard to reverse, such as powers mod n.',
     'Add, subtract and multiply as normal, then take the remainder. You can take mod after every step and get the same final answer, which keeps the numbers small.')}
{run('mod_clock')}
<h3>What the program shows</h3>
<p>15 on a clock with 12 hours is 3. Minus 3 on a wheel with 26 places is 23: three steps backwards from zero. Then it calculates 7 plus 9 and 7 times 9 with a wheel of 10.</p>
<p>The line with &ldquo;51 == 51&rdquo; is the important one. It calculates something in two ways: once with the big numbers and the remainder only at the end, and once taking the remainder after each step. The same comes out. You are allowed to throw away the turns at any time. Without this, encryption with numbers of 600 digits would be impossible, since the results in between would not fit into any computer.</p>
<p>And in the end ATTACK becomes DWWDFN. Each letter moves three places on a wheel with 26. Caesar is said to have done it like this.</p>
{fxs(fx('Definition', 'a mod n = r, where a = q &middot; n + r and 0 &le; r &lt; n', 'q is the whole number quotient, r the remainder.', key=True),
     fx('Rules', '(a + b) mod n = ((a mod n) + (b mod n)) mod n <br>(a &times; b) mod n = ((a mod n) &times; (b mod n)) mod n', 'So big products never need to be computed in full.', key=True),
     fx('Congruence', 'a ≡ b (mod n) means n divides a &minus; b', '17 ≡ 5 (mod 12), because 12 divides 12.'),
     fx('Caesar cipher', 'c = (m + k) mod 26 &nbsp;&nbsp; m = (c &minus; k) mod 26', 'Letters A to Z as 0 to 25, shifted by the key k.'))}
{steps('Worked example: a big power mod a small number, without big numbers', [
    'Find 7<sup>4</sup> mod 10.',
    '7<sup>2</sup> = 49, and 49 mod 10 = 9.',
    '7<sup>4</sup> = (7<sup>2</sup>)<sup>2</sup>, so take 9<sup>2</sup> = 81.',
    eq('81 mod 10 = 1, so 7<sup>4</sup> mod 10 = 1'),
    'Check: 7<sup>4</sup> = 2401, which ends in 1. Squaring and reducing at each step is the "square and multiply" method RSA uses on numbers with hundreds of digits.'])}
<h3>Forward easy, back difficult</h3>
<p>Now comes the reason why this subject is at all interested in merry-go-rounds. I tell you: &ldquo;The wheel has 10 places. I have multiplied 7 by itself again and again, and it stopped at 1. How many times?&rdquo; It could have been 4. Or 8. Or 400. You cannot tell by looking at the 1.</p>
<p>With ten places you can try it out. With a wheel that has more places than there are atoms in the universe nobody can. This one-way street is the foundation of a large part of the cryptography on the internet. The chapters after this one build it up step by step.</p>
{note('In maths and Python, &minus;3 mod 26 = 23. In C and Java, &minus;3 % 26 gives &minus;3. Many cipher bugs come from negative remainders.', 'warn')}
''', kw=['modular arithmetic', 'mod', 'remainder', 'congruence', 'clock arithmetic', 'Caesar', 'square and multiply', 'Gauss'])

K.lesson('count', 'Counting keys and passwords: how big is big enough?', f'''
<h3>The bicycle lock with four rings</h3>
<p>A bicycle lock has four rings with ten digits each. Ten times ten times ten times ten, 10,000 possibilities. Someone who tries one per second and never gets tired needs at most two hours and 47 minutes. If the lock had a fifth ring, it would be a whole day. A sixth: more than eleven days.</p>
<p>You see what each ring does. It does not add something. It multiplies.</p>
{wwh('The <b>key space</b> is the number of possible keys or passwords. With an alphabet of N symbols and length L, it is N<sup>L</sup>. Its size in bits is L &times; log<sub>2</sub> N.',
     'A cipher is only as strong as its key space allows. If the key space is small, an attacker simply tries every key. Counting tells us how long that takes.',
     'Count the possibilities, divide by the attacker’s guessing speed. On average the right key is found halfway through, so the expected time is half the worst case.')}
{run('key_space')}
<h3>Four rows, and the jump between them</h3>
<p>The program assumes an attacker who tries a billion per second. The PIN: gone at once. Eight small letters: 209 billion possibilities, a good three minutes. Eight characters from the whole keyboard: 77 days. Twelve characters from the whole keyboard: 17 million years.</p>
<p>Between eight and twelve characters there are only four more on the keyboard. But each one multiplies by 95, and 95 four times is 81 million. This is why every expert says &ldquo;longer&rdquo; and not &ldquo;more complicated&rdquo;. One more character is worth more than one more special sign.</p>
<p>The last line shows the number of keys with 128 bits. It has 39 digits. Take the attacker with a billion per second and give him a billion computers. He would still need several times the age of the universe, many hundred times over.</p>
{fxs(fx('Key space', 'N<sup>L</sup>', 'N symbols, length L. A 4 digit PIN: 10<sup>4</sup> = 10,000.', key=True),
     fx('Bits of strength', 'bits = log<sub>2</sub>(N<sup>L</sup>) = L &times; log<sub>2</sub> N', '12 random keyboard symbols: 12 &times; log<sub>2</sub> 95 &asymp; 78.8 bits.', key=True),
     fx('Brute force time', 'worst = space / rate &nbsp;&nbsp; average = space / (2 &times; rate)', 'Rate is guesses per second.'),
     fx('Doubling rule', '2<sup>n+1</sup> = 2 &times; 2<sup>n</sup>', 'One more bit doubles the work. Ten more bits multiply it by 1024.'))}
<h3>Bits are the better unit</h3>
<p>Experts do not say &ldquo;there are 540 trillion billion possibilities&rdquo; but &ldquo;79 bits&rdquo;. Each bit doubles. So 80 bits are twice as difficult as 79, and 89 are a thousand times as difficult. If you know this, you can compare a password with a key: twelve random characters are about 79 bits, a good key has 128.</p>
{scene('the 4 digit phone PIN', '<p>A phone PIN has 10,000 possibilities. A computer could try them all in a blink. Phones stay safe because of a different control: after a few wrong tries they make you wait, and some can wipe themselves. This limits the attacker to maybe a few guesses an hour. Security often combines a small key space with a rate limit. Without the rate limit, the PIN would be useless.</p>')}
<h3>The PIN and the patience of the phone</h3>
<p>10,000 possibilities are ridiculously few. And yet your phone is quite well protected with them, for it does not allow a billion attempts per second. After the fifth mistake it says: &ldquo;Wait.&rdquo; The strength does not lie in the number but in the brake.</p>
<p>This explains a difference that often confuses people. If somebody has to try your password at the login page, the brake helps you. If somebody has stolen the file with all the passwords, they try at home, without a brake. Then only the length counts.</p>
{note('These counts assume random choices. Human passwords are not random: "Password@123" is in every attacker’s list. Real strength depends on how the password was chosen, not just its length.', 'warn')}
''', kw=['key space', 'brute force', 'password strength', 'bits of security', 'combinatorics', 'rate limit', '128 bit'])

K.lesson('prob', 'Probability traps: the birthday paradox and the base rate', f'''
<h3>Two people with the same coat</h3>
<p>At a party with 23 guests two have the same birthday. &ldquo;What a coincidence!&rdquo; But it is not one. The chance of it is a little more than half.</p>
<p>It feels wrong since you think: who has the same birthday as I? But this is not the question. Any two are enough. The first compares himself with 22 others, the second with 21, and so on. That makes 253 pairs. With so many pairs it is no longer surprising that one fits.</p>
{run('birthday')}
<p>With 10 people 12 percent. With 23 a good half. With 50 already 97. With 70 it is practically certain, although there are 365 days and only 70 people.</p>
<h3>What this has to do with fingerprints</h3>
<p>A fingerprint with 64 bits has 18 billion billion possible values. One would think that two files with the same one would never be found. But whoever is looking for any two that match only needs about the square root: 4 billion attempts. A laptop does this in minutes.</p>
<p>So the rule is: half of the bits is what counts here. A fingerprint with 256 bits gives 128 bits of security against this kind of search. This is the reason why fingerprints are twice as long as keys.</p>
<h3>The smoke alarm above the toaster</h3>
<p>In a kitchen hangs a smoke alarm. It is excellent, and it has never missed a fire. But it hangs above the toaster. In a year it goes off a hundred times. Once it really burns. If it beeps, how worried are you? One in a hundred.</p>
<p>The alarm is not bad. Fires are rare. This is the second trap of this lesson, and it costs security departments more nerves than anything else.</p>
{fxs(fx('Birthday bound (exact)', 'P(repeat) = 1 &minus; (N/N)((N&minus;1)/N)...((N&minus;k+1)/N)', 'k tries, N possible values.'),
     fx('Birthday bound (quick)', 'P(repeat) &asymp; 1 &minus; e<sup>&minus;k<sup>2</sup>/(2N)</sup> &nbsp;&nbsp; 50% at k &asymp; 1.1774 ' + sqrt('N'), 'For a b bit hash, N = 2<sup>b</sup>, so about 2<sup>b/2</sup> tries find a collision.', key=True),
     fx('Bayes rule', 'P(attack | alarm) = ' + frac('P(alarm | attack) P(attack)', 'P(alarm)'), 'P(alarm) = P(alarm | attack) P(attack) + P(alarm | normal) P(normal).', key=True))}
{viz('cybayes')}
<h3>10,000 events through one sieve</h3>
<p>The animation sends 10,000 events through a detector. 10 of them are attacks. It recognises 99 percent of the attacks, so practically all ten. And it raises a false alarm with only 1 percent of the harmless ones. That sounds superb. But 1 percent of 9,990 is about 100.</p>
<p>So 110 alarms, and 10 of them are real. Nine out of a hundred. And now it is somebody&rsquo;s job to look at all 110, every day.</p>
{run('bayes_alert')}
<p>The program comes to the same thing in two ways: once by counting, 9.9 real and 99.9 false ones, and once with the rule by Bayes. Both times 0.0902.</p>
{steps('Worked example: an alarm from a 99% accurate detector', [
    'Base rate: 1 attack per 1,000 events, P(attack) = 0.001. Detection rate 0.99, false alarm rate 0.01.',
    'P(alarm) = 0.99 &times; 0.001 + 0.01 &times; 0.999 = 0.00099 + 0.00999 = 0.01098.',
    eq('P(attack | alarm) = 0.00099 / 0.01098 &asymp; 0.090'),
    'Only about 9% of alarms are real attacks. Analysts would chase 10 false alarms for every real one.',
    'Cutting the false alarm rate to 0.001 gives 0.00099 / (0.00099 + 0.000999) &asymp; 0.50. Reducing false alarms helped far more than raising detection could.'])}
<h3>Which control should you turn</h3>
<p>Try it out in the animation. First push the detection rate from 0.99 to 1. Hardly anything happens, since it was nearly perfect already. Set it back, and lower the false alarm rate from 0.01 to 0.001. Now every second alarm is real.</p>
<p>This surprises nearly everyone. The instinct says: we must miss nothing, so more sensitive! But a sensitive detector with a hundred false alarms a day is switched off after three weeks, or people click them away without reading. Then it misses everything.</p>
{note('When someone says a detector is "99% accurate", always ask: how rare is the thing it detects, and what is its false alarm rate? Without the base rate, accuracy means little.', 'exam')}
''', kw=['birthday paradox', 'birthday bound', 'collision', 'base rate fallacy', 'Bayes rule', 'false positive', 'intrusion detection', 'Axelsson'])

K.lesson('entropy', 'Entropy: measuring surprise and randomness', f'''
<h3>The parrot and the child</h3>
<p>A parrot always says &ldquo;Hello&rdquo;. If you go to it and it says &ldquo;Hello&rdquo;, you have learned nothing. A three-year-old says something different every time. When she opens her mouth, you listen.</p>
<p>How surprised you are on average can be measured. If you are never surprised, it is zero. If every answer was equally possible, it is as large as it can be. This number is called entropy, and its unit is the bit.</p>
{wwh('<b>Shannon entropy</b> is the average surprise of a symbol, in bits. If one symbol is certain, entropy is 0. If all N symbols are equally likely, entropy is the largest possible, log<sub>2</sub> N.',
     'It measures how hard a secret is to guess and whether data looks random. A key with low entropy can be guessed, however long it looks.',
     'Count how often each symbol appears, turn the counts into probabilities p, and add up &minus;p log<sub>2</sub> p over every symbol.')}
{run('entropy')}
<h3>Four texts on the scales</h3>
<p>Eight times the letter a: 0 bits. You know what comes next. Always a and b by turns: 1 bit, as with a coin, if you only look at how often each one occurs. An English text: 4.4 bits per character. Random bytes: 7.95 out of a possible 8.</p>
<p>The last but one line of the program says why this matters. A random password with 12 characters has almost 79 bits. &ldquo;Random&rdquo; is the word that counts there.</p>
{fxs(fx('Shannon entropy', 'H = &minus; &Sigma; p<sub>i</sub> log<sub>2</sub> p<sub>i</sub>', 'Sum over every symbol i with probability p<sub>i</sub>. Units: bits per symbol.', key=True),
     fx('Maximum entropy', 'H<sub>max</sub> = log<sub>2</sub> N', 'All N symbols equally likely. For bytes N = 256, so at most 8 bits per byte.'),
     fx('Entropy of a random secret', 'H = L &times; log<sub>2</sub> N', 'L symbols chosen uniformly at random from N. A random 4 word passphrase from a 7,776 word list: 4 &times; 12.9 &asymp; 51.7 bits.'))}
<h3>What an investigator sees in it</h3>
<p>If you measure a normal program, piece by piece, you get values between 4 and 6. If somewhere in the middle there is a large piece with 7.9, then something is packed or encrypted there. This may be harmless, a picture perhaps. But an investigator will look there first. In the same way one notices when somebody smuggles data out in a place where normally there is only ordinary text.</p>
<p>It is a hint and no proof. A zip file has 7.9 too.</p>
{deep('Min entropy, the measure cryptographers really use', '<p>Shannon entropy is an average. An attacker cares about the <b>most likely</b> guess. Min entropy is H<sub>&infin;</sub> = &minus;log<sub>2</sub>(max p<sub>i</sub>). If a password scheme gives "123456" with probability 1/100, its min entropy is only log<sub>2</sub> 100 &asymp; 6.6 bits, however many other passwords are possible. Random number generators for keys (NIST SP 800-90B) are assessed with min entropy for exactly this reason.</p>')}
<h3>The average deceives</h3>
<p>This box is worth a second reading. Suppose of a hundred people one takes &ldquo;123456&rdquo; and all the others have wonderful random passwords. The average is excellent. But the attacker tries &ldquo;123456&rdquo; first, with everybody, and has one in a hundred. He is not interested in the average. He is interested in the weakest place.</p>
<p>You will meet this thought again and again: with protection the average does not count, the easiest way in does.</p>
''', kw=['entropy', 'Shannon', 'information theory', 'randomness', 'min entropy', 'password entropy', 'passphrase', 'packed malware'])

K.lesson('versus', 'Encoding, encryption and hashing compared', f'''
<h3>The postcard, the safe and the wax seal</h3>
<p>You can write a message in Morse code. Whoever knows Morse can read it, so everybody who looks for the table. You can put it in a safe. Whoever has the key can read it. Or you can put a drop of wax on it and press your ring into it. Then one sees whether someone has opened it, but the seal does not tell you what is in the letter.</p>
<p>Three quite different things. In computer programs they are mixed up every day, since afterwards all three look like a jumble of letters.</p>
{versus('Encoding, encryption and hashing', ['', 'Encoding', 'Encryption', 'Hashing'], [
    ['Purpose', 'Change format so data can travel or be shown', 'Keep data secret', 'Make a fingerprint to check integrity or store passwords'],
    ['Needs a key?', 'No', 'Yes', 'No (a keyed hash, HMAC, uses one)'],
    ['Reversible?', 'Yes, by anyone', 'Yes, only with the key', 'No, one way'],
    ['Output size', 'Grows with input (Base64 adds about a third)', 'About the same as the input', 'Always the same size (SHA-256: 256 bits)'],
    ['Examples', 'Base64, hex, URL encoding, UTF-8', 'AES, ChaCha20, RSA', 'SHA-256, SHA-3, bcrypt for passwords'],
    ['Protects', 'Nothing', 'Confidentiality', 'Integrity']],
    'Encoding is for transport, encryption is for secrecy, hashing is for fingerprints. Never use encoding to protect anything.')}
<h3>A test with one question</h3>
<p>If you see a jumble and somebody says &ldquo;It is protected&rdquo;, ask: &ldquo;What do I need to get it back?&rdquo; Nothing at all: then it is encoded, and it protects nothing. A key: then it is encrypted. It does not work at all: then it is a hash.</p>
<p>You would be astonished how often the honest answer in a real company is &ldquo;nothing at all&rdquo;. Somebody had written passwords in Base64 in a file because it looked secret.</p>
{table(['Maths tool', 'Where it is used later in this subject'], [
    ['Binary and hex', 'Reading packets, hashes, keys and malware'],
    ['XOR', 'One time pad, stream ciphers, AES, CBC and CTR modes'],
    ['Modular arithmetic', 'Caesar and Vigenère ciphers, RSA, Diffie-Hellman, elliptic curves, TOTP codes'],
    ['Counting and powers of 2', 'Key lengths, password policy, brute force estimates'],
    ['Birthday bound', 'Hash collisions, nonce reuse, why 64 bit blocks are too small'],
    ['Bayes rule', 'Intrusion detection, SIEM alert tuning, spam filters'],
    ['Entropy', 'Password strength, random number generators, packed malware detection']])}
<h3>Why you need these seven tools</h3>
<p>This table is a promise. Each one comes up again, and in some places you will think: &ldquo;Ah, that is what it was for.&rdquo; You do not have to have mastered all of them today. It is enough if you know where to look it up.</p>
''', kw=['encoding vs encryption vs hashing', 'Base64 is not encryption', 'comparison', 'where maths is used'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From counting to proving</h3>
<p>A child counts the steps up to the first floor. A pupil calculates how many steps there are in the whole building without climbing them. An engineer calculates what load they bear. And somebody proves that no staircase in the world can be steeper than so and so without people falling.</p>
<p>Mathematics in security goes the same way. In the beginning you count possibilities. In the end you prove that nobody, however clever, can succeed with fewer than so and so many attempts. The first is not worth less. All the rest stands on it.</p>
{ladder(
    '<p>Computers store everything as 0s and 1s. Hex is a short way to write them. XOR flips bits where the key has a 1, and doing it twice undoes it. Longer passwords have many more possibilities.</p>',
    '<p>Convert between bases, use mod n rules, compute key spaces as N<sup>L</sup> and bits as L log<sub>2</sub> N, apply the birthday bound 2<sup>b/2</sup> for collisions, and Bayes rule for alert accuracy.</p>',
    '<p>The integers mod n form a ring, and mod a prime p they form a field where every non zero number has an inverse. XOR on bytes is addition in GF(2<sup>8</sup>), the field inside AES. The birthday bound comes from 1 &minus; e<sup>&minus;k(k&minus;1)/(2N)</sup>, and min entropy measures guessing resistance.</p>',
    '<p>Provable security bounds an adversary’s advantage, for example q<sup>2</sup>/2<sup>n</sup> for a block cipher modelled as a random permutation after q queries (the PRP to PRF switching lemma). Such birthday type bounds are why 64 bit block ciphers fell to the Sweet32 attack (2016) and why modes limit how much data one key may encrypt.</p>')}
<h3>One line from the top</h3>
<p>At the fourth level there is a formula with q squared. If you leave away everything else, it says something you already know: it is the party with the birthdays. If a method works with blocks of 64 bits and you send a lot of data with it, then at some point two blocks are the same by chance. In 2016 researchers showed that after some hundred gigabytes this can be used. So one single evening with birthdays decided how large the blocks in modern encryption are.</p>
{grow('Convert numbers to binary and hex, use XOR, and count possible passwords.',
      'Do mod n arithmetic, compute bits of strength, apply the birthday bound and Bayes rule, and compute entropy.',
      'Work in finite fields, use min entropy, and read birthday type advantage bounds in security proofs.')}
''', kw=['beginner', 'expert', 'finite field', 'GF(2^8)', 'advantage', 'Sweet32', 'switching lemma'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What four more characters cost</h3>
<p>One example to take along. Typing 12 characters instead of 8 takes you about two seconds longer. Ten times a day, 250 days a year: a good 80 minutes a year. For this the thief with the stolen file needs 17 million years instead of 77 days.</p>
<p>With a password manager it is not even the 80 minutes. There are few places in this subject at which so little effort achieves so much.</p>
<h3>A second example: the coral watchers of Rangiroa</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>On Rangiroa, an atoll in French Polynesia, a small station has hydrophones in the water. They listen for the engines of boats that fish in the protected area at night. Hina Teriitahi evaluated the alarms. She was a biologist and had learned mathematics as far as was necessary.</p>
<p>The device was new, and the manufacturer had written &ldquo;99 percent accuracy&rdquo; on it. In the first week there were 74 alarms. Each time somebody got up, put on a wet jacket, and drove out. 71 times it was the ferry, a wave, or a whale.</p>
<p>After a week her colleague Teva said that the device was rubbish. Hina asked how many noises it heard in a night. They looked it up: about 1,000. And how many poachers were there? Perhaps one every other night.</p>
<p>She did it with shells on the table. A thousand white ones, half a black one. One percent of the white ones are ten. &ldquo;It does exactly what it says on it,&rdquo; she said. &ldquo;Ten false ones per night. It is only that we have so few poachers.&rdquo;</p>
<p>Teva asked if one could make it more sensitive. She pushed the shells back and forth. Then it would find the half black one more certainly, and there would be thirty white ones as well.</p>
<p>They did it the other way round. Two hydrophones, 300 metres apart. An alarm only if both heard it within a minute. Waves are local. The ferry has a timetable, so they took it out. The next week there were four alarms. Two were boats.</p>
<p>There was a second thing that bothered her. The device sent its messages to the mainland, and the manual said &ldquo;encrypted&rdquo;. She looked at one. It ended in two equals signs. She copied it into a program, one line, and it said: &ldquo;zone 4 battery low&rdquo;. Everybody with a receiver could know which zone could not hear at the moment.</p>
<p>She wrote to the manufacturer. They answered that it was encoded. She wrote back that this was what she had seen.</p>
<p>It took until August for an update to come. Until then they sent the battery messages by telephone. Teva kept the black shell. It is on the edge of his monitor.</p>
<h3>A wrong belief: I cannot do maths, so this is not for me</h3>
<p>Many people stop here since at school there was a teacher and a blackboard and a bad feeling. They think that for security one needs a talent.</p>
<p>Look at what was needed in this chapter. Dividing by two. A light switch. A merry-go-round. Multiplying. Shells on a table. Nothing of it goes beyond what one learns up to the age of 14, and with the rest the computer helps.</p>
<p>What one does need is something else: the patience to write down a number before one has an opinion. Hina was not better at mathematics than Teva. She had asked how many noises there were in a night.</p>
<h3>What you should take with you</h3>
<p>Eight windows are a byte, and four make a sign from 0 to F. XOR is a switch on the stairs, and the same finger twice undoes it. A wheel forgets its turns. Every ring on the lock multiplies. With pairs the square root is enough. If something is rare, most alarms are false. And if you need nothing to get it back, it was not encrypted.</p>
<p>Something for today: count the alarms on your phone for one day, all the sounds and red dots. How many were important? Divide the two. You now know what an alarm is worth to you, and which control you ought to turn.</p>
{recap([
    'A byte is 8 bits (0 to 255). Convert to binary by repeated division by 2, to hex by groups of 4 bits. One byte = 2 hex digits.',
    '<b>Encoding</b> (Base64, hex, UTF-8) is not encryption. Base64 makes 4 characters from every 3 bytes.',
    '<b>XOR</b>: 1 when bits differ. a ⊕ a = 0 and a ⊕ 0 = a, so (m ⊕ k) ⊕ k = m. Reusing an XOR key leaks m<sub>1</sub> ⊕ m<sub>2</sub>.',
    '<b>a mod n</b> is the remainder. You may reduce mod n after every step. Caesar: c = (m + k) mod 26.',
    'Key space N<sup>L</sup>, strength L log<sub>2</sub> N bits, average brute force time = space / (2 &times; rate). Each bit doubles the work.',
    '<b>Birthday bound</b>: about 2<sup>b/2</sup> tries find a collision in a b bit hash. 23 people give a 50% chance of a shared birthday.',
    '<b>Base rate</b>: P(attack | alarm) = TP / (TP + FP). Rare attacks make most alarms false, so false alarm rate matters most.',
    '<b>Entropy</b> H = &minus;&Sigma; p log<sub>2</sub> p. Random bytes are near 8 bits per byte, a sign of encryption or packing.'],
    'Foundations 2.1 shows how operating systems keep users apart: accounts, permissions, processes and the octal maths of chmod.')}
{files('Three tasks: a number to binary by hand, XOR of two byte lists, and the Shannon entropy of a string.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'How many different values can one byte hold?', ['8', '128', '256', '1024'], 2, '2 to the power 8.', '2<sup>8</sup> = 256 values, from 0 to 255.')
K.quiz('e', 'What is 1 XOR 1?', ['0', '1', '2', '11'], 0, 'Same bits.', 'XOR gives 0 when the bits match.')
K.quiz('e', 'What is 17 mod 5?', ['2', '3', '5', '12'],0, 'Remainder.', '17 = 3 &times; 5 + 2.')
K.quiz('e', 'Base64 is', ['A strong encryption method', 'An encoding anyone can reverse', 'A hash function', 'A password manager'], 1, 'No key.', 'Base64 only changes the format. Anyone can decode it.')
K.quiz('m', 'The hex number FF equals', ['15', '16', '255', '256'], 2, '15 &times; 16 + 15.', 'F = 15, so 15 &times; 16 + 15 = 255.')
K.quiz('m', 'Why does XOR with the same key decrypt?', ['XOR is slow', 'Because k ⊕ k = 0 and m ⊕ 0 = m', 'Because XOR is a hash', 'It does not'], 1, 'Two rules together.', '(m ⊕ k) ⊕ k = m ⊕ (k ⊕ k) = m ⊕ 0 = m.')
K.quiz('m', 'How many possible 6 digit PINs are there?', ['60', '10<sup>6</sup>', '6<sup>10</sup>', '2<sup>6</sup>'], 1, 'N<sup>L</sup>.', '10 choices for each of 6 places: 10<sup>6</sup>.')
K.quiz('m', 'Adding 10 random bits to a key multiplies brute force work by about', ['10', '20', '100', '1024'], 3, '2<sup>10</sup>.', 'Each bit doubles the work: 2<sup>10</sup> = 1024.')
K.quiz('m', 'About how many tries find a collision in a 64 bit hash?', ['2<sup>64</sup>', '2<sup>32</sup>', '64', '2<sup>8</sup>'], 1, 'Birthday bound.', 'About 2<sup>b/2</sup> = 2<sup>32</sup>.')
K.quiz('h', 'A detector catches 99% of attacks with a 1% false alarm rate. Attacks are 1 in 10,000 events. An alarm is most likely', ['A real attack', 'A false alarm', 'Exactly 99% likely to be real', 'Impossible to judge'], 1, 'Compare TP and FP.', 'TP &asymp; 0.99, FP &asymp; 100 per 10,000 events, so about 1% of alarms are real.')
K.quiz('h', 'A file section has entropy 7.98 bits per byte. It is most likely', ['Plain English text', 'Encrypted or compressed data', 'All zeros', 'A list of names'], 1, 'Maximum is 8.', 'Near 8 bits per byte means the bytes look random, as encrypted or compressed data does.')
K.quiz('h', 'Two ciphertexts were made with the same XOR key. XORing them gives', ['The key', 'm<sub>1</sub> ⊕ m<sub>2</sub>', 'Zero', 'Random noise with no information'], 1, 'The key cancels.', 'c<sub>1</sub> ⊕ c<sub>2</sub> = m<sub>1</sub> ⊕ m<sub>2</sub>, which leaks both messages.')
K.quiz('x', 'In the style of an MIT 6.875 problem: what is the min entropy of a password scheme where the most common password has probability 1/1024?', ['1024 bits', '10 bits', '32 bits', '0 bits'], 1, '&minus;log<sub>2</sub> of the max probability.', '&minus;log<sub>2</sub>(1/1024) = 10 bits.')
K.quiz('x', 'In the style of a Stanford CS255 problem: a 64 bit block cipher in CBC mode starts to leak when two cipher blocks collide. After roughly how much data with one key does this become likely?', ['About 2<sup>64</sup> blocks', 'About 2<sup>32</sup> blocks (about 32 GB)', 'About 64 blocks', 'Never'], 1, 'Birthday bound on 64 bit blocks.', '2<sup>32</sup> blocks of 8 bytes is 32 GiB. This is the Sweet32 attack on 3DES and Blowfish.')

K.calc('e', 'Convert the binary number 1010 to decimal.', '10', 'Place values 8, 4, 2, 1.', ['1 &times; 8 = 8.', '0 &times; 4 + 1 &times; 2 + 0 &times; 1 = 2.', eq('8 + 2 = 10')], check=0b1010)
K.calc('e', 'What is 23 mod 7?', '2', 'Remainder after dividing.', ['7 &times; 3 = 21.', '23 &minus; 21 = 2.', eq('23 mod 7 = 2')], check=23 % 7)
K.calc('e', 'How many possible 3 letter codes use only A to Z?', '17576', '26<sup>3</sup>.', ['26 choices for each place.', '26 &times; 26 = 676.', eq('676 &times; 26 = 17,576')], check=26 ** 3)
K.calc('m', 'What is 202 XOR 75 (as a decimal number)?', '129', 'Write both in binary first.', ['202 = 1100 1010, 75 = 0100 1011.', 'XOR bit by bit: 1000 0001.', eq('1000 0001 = 128 + 1 = 129')], check=202 ^ 75)
K.calc('m', 'Convert hex 0x3C to decimal.', '60', '3 &times; 16 + 12.', ['3 &times; 16 = 48.', 'C = 12.', eq('48 + 12 = 60')], check=0x3C)
K.calc('m', 'How many Base64 characters encode 10 bytes?', '16', '4 &times; ceil(10 / 3).', ['10 / 3 = 3.33, round up to 4 groups.', 'Each group is 4 characters.', eq('4 &times; 4 = 16')], check=4 * -(-10 // 3))
K.calc('m', 'How many bits of strength has a random 8 character password from 64 symbols?', '48', 'L &times; log<sub>2</sub> N.', ['log<sub>2</sub> 64 = 6.', 'L = 8.', eq('8 &times; 6 = 48 bits')], check=8 * 6)
K.calc('h', 'What is the Shannon entropy of the string "aabb" in bits per symbol?', '1', 'Two symbols, each with p = 0.5.', ['p(a) = p(b) = 0.5.', 'H = &minus;2 &times; 0.5 &times; log<sub>2</sub> 0.5.', eq('H = 1 bit')], check=1.0)
K.calc('h', 'A detector has detection rate 0.9 and false alarm rate 0.05. Attacks are 100 of 10,000 events. What share of alarms are real? Round to 4 decimal places.', '0.1538', 'TP / (TP + FP).', ['TP = 100 &times; 0.9 = 90.', 'FP = 9,900 &times; 0.05 = 495.', eq('90 / 585 &asymp; 0.1538')], check=round(90 / (90 + 9900 * 0.05), 4))
K.calc('h', 'Use the quick birthday formula: roughly how many random 32 bit IDs give a 50% chance of a repeat? Round to the nearest whole number.', '77163', '1.1774 &times; &radic;(2<sup>32</sup>).', ['&radic;(2<sup>32</sup>) = 2<sup>16</sup> = 65,536.', '1.1774 &times; 65,536 = 77,162.1.', eq('&asymp; 77,162 to 77,163')], check=77163, tol=2)
K.calc('x', 'In the style of an IIT CS6xx problem: compute 3<sup>13</sup> mod 7 with square and multiply.', '3', '13 = 8 + 4 + 1.', ['3<sup>1</sup> = 3, 3<sup>2</sup> = 9 ≡ 2, 3<sup>4</sup> ≡ 4, 3<sup>8</sup> ≡ 16 ≡ 2 (mod 7).', '3<sup>13</sup> = 3<sup>8</sup> &times; 3<sup>4</sup> &times; 3<sup>1</sup> ≡ 2 &times; 4 &times; 3 = 24.', eq('24 mod 7 = 3')], check=pow(3, 13, 7))

K.assign('binary', 'e', 'A number to binary by hand',
         '<p>Write <code>to_binary(n)</code> that returns the binary digits of a whole number n as a string, using repeated division by 2 (do not use <code>bin()</code>). <code>to_binary(0)</code> returns "0".</p>',
         '''
def to_binary(n):
    # your code here
    pass
''', [('to_binary(202)', '11001010'), ('to_binary(0)', '0'), ('to_binary(1)', '1'), ('to_binary(255)', '11111111')],
         '''
def to_binary(n):
    if n == 0:
        return "0"
    bits = ""
    while n > 0:
        bits = str(n % 2) + bits
        n = n // 2
    return bits
''', 'Take n % 2 for the next bit and put it in FRONT of the string, then n // 2. Stop when n is 0.', '<p>This is the same repeated division the animation shows. Reading the remainders from the bottom up is the same as putting each new bit at the front.</p>')
K.assign('xor', 'e', 'XOR two byte lists',
         '<p>Write <code>xor_bytes(data, key)</code>. data and key are lists of numbers from 0 to 255. Return a new list where each data byte is XORed with a key byte, repeating the key when it is shorter.</p>',
         '''
def xor_bytes(data, key):
    # your code here
    pass
''', [('xor_bytes([72, 73], [75])', [3, 2]), ('xor_bytes([1, 2, 3], [1, 2, 3])', [0, 0, 0]), ('xor_bytes(xor_bytes([10, 20, 30], [7, 9]), [7, 9])', [10, 20, 30])],
         '''
def xor_bytes(data, key):
    out = []
    for i in range(len(data)):
        out.append(data[i] ^ key[i % len(key)])
    return out
''', 'Loop over the positions. Use i % len(key) to pick the key byte, and ^ for XOR.', '<p>The third test shows that XOR twice with the same key returns the data. A repeating key like this is weak, as you will see in the Cryptography section, but every stream cipher uses this XOR step.</p>')
K.assign('entropy', 'm', 'Shannon entropy of a string',
         '<p>Write <code>entropy(text)</code> that returns the Shannon entropy of the characters in text, in bits per character, rounded to 3 decimal places. Use <code>math.log2</code>.</p>',
         '''
import math

def entropy(text):
    # your code here
    pass
''', [('entropy("aaaa")', 0.0), ('entropy("aabb")', 1.0), ('entropy("abcd")', 2.0), ('entropy("aab")', 0.918)],
         '''
import math

def entropy(text):
    counts = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    h = 0.0
    for c in counts.values():
        p = c / len(text)
        h = h - p * math.log2(p)
    return round(abs(h), 3)
''', 'Count each character in a dict, turn counts into probabilities, add up &minus;p log<sub>2</sub> p.', '<p>Analysts run exactly this over chunks of a file. Chunks near 8 bits per byte are probably encrypted or compressed, which in a program often means hidden malware code.</p>')

K.must('Bits and hex', 'Byte = 8 bits = 0 to 255 = 2 hex digits. n bits hold 2<sup>n</sup> values. Encoding (Base64, hex) is not encryption.')
K.must('XOR', '1 when bits differ. (m ⊕ k) ⊕ k = m. Same key twice leaks m<sub>1</sub> ⊕ m<sub>2</sub>.')
K.must('Mod', 'a mod n = remainder. Reduce after every step. Caesar c = (m + k) mod 26.')
K.must('Counting', 'Key space N<sup>L</sup>, strength L log<sub>2</sub> N bits. Each bit doubles brute force work.')
K.must('Birthday and Bayes', 'Collisions after about 2<sup>b/2</sup> tries. P(attack | alarm) = TP / (TP + FP): rare attacks make most alarms false.')
K.must('Entropy', 'H = &minus;&Sigma; p log<sub>2</sub> p. Max log<sub>2</sub> N. Random or encrypted bytes are near 8 bits per byte.')

T = K.topic(
    slug='cy-maths', topic='cy-maths', step=(1, 'Start here', 'cy-f1', 'What security protects and from whom, how risk is measured, and the maths every security decision uses.', 'Beginner'),
    title='The maths for security: bits, XOR, mod, counting, probability and entropy', short='Maths for security', badge='1.3', minutes=65,
    lead='Learn the maths every later chapter uses: binary, hex and Base64, XOR and why it undoes itself, modular arithmetic on a clock, key spaces and brute force, the birthday paradox, the base rate trap with Bayes rule, and Shannon entropy.',
    desc='bits, bytes, binary, hexadecimal, ASCII, Unicode, UTF-8, Base64, XOR truth table and rules, one time pad, key reuse, modular arithmetic, congruence, Caesar cipher, square and multiply, key space, brute force time, bits of strength, birthday paradox and bound, hash collisions, base rate fallacy, Bayes rule, intrusion detection alerts, Shannon entropy, min entropy, encoding vs encryption vs hashing, finite fields, Sweet32.',
    summary='binary and hex, XOR, modular arithmetic, key spaces, the birthday bound, the base rate trap and entropy.',
    keywords=['binary', 'hex', 'XOR', 'modular arithmetic', 'key space', 'brute force', 'birthday paradox', 'Bayes rule', 'base rate', 'entropy'],
    recap='<p>Bits and hex to read data, XOR and mod to build ciphers, counting to size keys, and probability to judge collisions and alarms.</p>',
    added='2026-11-14')
