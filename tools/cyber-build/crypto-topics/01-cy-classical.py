# Cryptography 1.1: classical ciphers and how they were broken. Checked against Katz and Lindell, Introduction to
# Modern Cryptography (3rd edition, chapters 1 and 2), Stinson and Paterson, Cryptography Theory and Practice (4th
# edition, chapter 2), Shannon, Communication Theory of Secrecy Systems (1949), Kahn, The Codebreakers, and NSA's
# public history of the Venona project.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-classical')
K = Kit()

K.code('caesar_brute', r'''
# The Caesar cipher, and breaking it by trying every key
ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def caesar(text, k):
    out = ""
    for ch in text:
        if ch in ABC:
            out = out + ABC[(ABC.index(ch) + k) % 26]
        else:
            out = out + ch            # spaces and punctuation stay as they are
    return out

secret = caesar("MEET AT THE OLD BRIDGE", 3)
print("ciphertext:", secret)
print("decrypted :", caesar(secret, -3))

print("Brute force, all 26 keys:")
for k in range(26):
    print(k, caesar(secret, -k))
''', long=True)

K.code('freq_break', r'''
# Let the computer pick the Caesar key: the shift whose letter counts look most like English
ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ENGLISH = [8.2, 1.5, 2.8, 4.3, 12.7, 2.2, 2.0, 6.1, 7.0, 0.15, 0.77, 4.0, 2.4,
           6.7, 7.5, 1.9, 0.095, 6.0, 6.3, 9.1, 2.8, 0.98, 2.4, 0.15, 2.0, 0.074]

def shift(text, k):
    out = ""
    for ch in text:
        out = out + ABC[(ABC.index(ch) + k) % 26]
    return out

def chi_squared(text):
    score = 0
    for i in range(26):
        observed = text.count(ABC[i])
        expected = ENGLISH[i] / 100 * len(text)
        score = score + (observed - expected) ** 2 / expected
    return score

cipher = "AOLZLJBYPAFVMHZFZALTZOVBSKKLWLUKVUSFVUAOLZLJYLJFVMAOLRLF"
best_k, best_score = 0, None
for k in range(26):
    score = chi_squared(shift(cipher, -k))
    if best_score is None or score < best_score:
        best_k, best_score = k, score

print("best key:", best_k, " score:", round(best_score, 1))
print("message :", shift(cipher, -best_k))
''', long=True)

K.code('vigenere_break', r'''
# Break a Vigenere cipher: find the key length with the index of coincidence, then each letter with chi-squared
ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ENGLISH = [8.2, 1.5, 2.8, 4.3, 12.7, 2.2, 2.0, 6.1, 7.0, 0.15, 0.77, 4.0, 2.4,
           6.7, 7.5, 1.9, 0.095, 6.0, 6.3, 9.1, 2.8, 0.98, 2.4, 0.15, 2.0, 0.074]

def vigenere(text, key, sign):           # sign +1 encrypts, -1 decrypts
    out = ""
    for i in range(len(text)):
        p = ABC.index(text[i])
        k = ABC.index(key[i % len(key)])
        out = out + ABC[(p + sign * k) % 26]
    return out

def coincidence(text):                   # chance that two letters picked at random are equal
    total = 0
    for letter in ABC:
        n = text.count(letter)
        total = total + n * (n - 1)
    return total / (len(text) * (len(text) - 1))

def chi_squared(text):
    score = 0
    for i in range(26):
        expected = ENGLISH[i] / 100 * len(text)
        score = score + (text.count(ABC[i]) - expected) ** 2 / expected
    return score

def best_shift(column):
    best, best_score = 0, None
    for k in range(26):
        score = chi_squared(vigenere(column, ABC[k], -1))
        if best_score is None or score < best_score:
            best, best_score = k, score
    return best

plain = ("THESECURITYOFASYSTEMSHOULDDEPENDONLYONTHESECRECYOFTHEKEYANDNOTONTHESECRECYOFTHEMETHOD"
         "THISIDEAWASWRITTENDOWNBYAUGUSTEKERCKHOFFSINEIGHTEENEIGHTYTHREEANDITISSTILLTHEFIRSTRULE"
         "OFMODERNCRYPTOGRAPHYATTACKERSWILLLEARNHOWYOURSYSTEMWORKSSOONERORLATERBECAUSEPROGRAMS"
         "AREOFTENSTOLENORREVERSEDANDPEOPLETALKTHEONLYTHINGTHATMUSTSTAYSECRETISTHESMALLKEYWHICH"
         "YOUCANCHANGEQUICKLYIFITISEVERLEAKEDTOANATTACKER")
cipher = vigenere(plain, "CIPHER", 1)    # the attacker sees only this

best_m, best_ic = 1, 0
for m in range(1, 9):
    total = 0
    for i in range(m):
        total = total + coincidence(cipher[i::m])
    average = total / m
    print("key length", m, "average IC", round(average, 4))
    if average > best_ic:
        best_m, best_ic = m, average

key = ""
for i in range(best_m):
    key = key + ABC[best_shift(cipher[i::best_m])]
print("key length:", best_m, " key:", key)
print("message starts:", vigenere(cipher, key, -1)[:40])
''', long=True)

K.code('otp_xor', r'''
# The one time pad with XOR, and why a pad must never be used twice
import secrets

def xor(a, b):
    out = []
    for i in range(len(a)):
        out.append(a[i] ^ b[i])
    return bytes(out)

p1 = b"ATTACK AT DAWN"
p2 = b"RETREAT AT TEN"
pad = secrets.token_bytes(len(p1))       # truly random, as long as the message

c1 = xor(p1, pad)
print("c1 (looks random):", c1.hex())
print("decrypt c1       :", xor(c1, pad))

# The mistake: the same pad for a second message
c2 = xor(p2, pad)
print("c1 XOR c2 == p1 XOR p2:", xor(c1, c2) == xor(p1, p2))   # the pad cancels out

# If the attacker can guess p1, they get p2 without ever seeing the pad
print("attacker recovers p2:", xor(xor(c1, c2), p1))
''', long=True)

K.code('keyspace_maths', r'''
# How big are the key spaces, and how many letters does an attacker need?
import math

caesar_keys = 26
affine_keys = 0
for a in range(26):
    if math.gcd(a, 26) == 1:
        affine_keys = affine_keys + 26          # every good a with every b
substitution_keys = math.factorial(26)

print("Caesar keys      :", caesar_keys)
print("affine keys      :", affine_keys)
print("substitution keys:", substitution_keys)
bits = math.log2(substitution_keys)
print("that is about 2 to the power", round(bits, 1))

# Unicity distance: letters needed before only one key gives sensible English
redundancy = 3.2                                  # bits per English letter (textbook estimate)
print("unicity distance:", round(bits / redundancy, 1), "letters")

# A computer trying a billion keys per second against the substitution cipher
seconds = substitution_keys / 2 / 1e9
print("brute force years:", "%.1e" % (seconds / (365.25 * 24 * 3600)))
''')

K.lesson('idea', 'Secret writing: the words and the one big rule', f'''
<h3>Two sisters and a recipe book</h3>
<p>Two sisters share a room, and the younger one reads everything. So the elder writes her diary in secret writing. Each letter is replaced by another. It works for three days. Then the younger sister has noticed that one sign appears far more often than all the others, and that a certain group of three signs comes at the beginning of many sentences. By the evening she can read it.</p>
<p>The elder now has two possibilities. She can hide the method better, or she can find a method that the younger one may know in full and which still does not help her. The history of cryptography is the way from the first possibility to the second. It took about two thousand years.</p>
{wwh('<b>Cryptography</b> is the science of keeping messages secret and unchanged when an enemy can read the channel. A <b>cipher</b> turns <b>plaintext</b> into <b>ciphertext</b> using a <b>key</b>. Decryption turns it back. <b>Cryptanalysis</b> is the science of breaking ciphers.',
     'Every password, bank payment, phone call and message you send relies on encryption. The classical ciphers are broken, but the ways they broke are the same ways modern systems fail.',
     'Encryption E uses key k to turn a message m into c = E<sub>k</sub>(m). Decryption D gives back m = D<sub>k</sub>(c). The design is public. The key is secret, chosen at random from a set of keys called the <b>key space</b>.')}
{src('Katz and Lindell, Introduction to Modern Cryptography, Stinson and Paterson, Cryptography Theory and Practice, Shannon (1949), Kahn, The Codebreakers.')}
{table(['Word', 'Meaning', 'Example'], [
    ['Plaintext', 'The readable message', 'ATTACK AT DAWN'],
    ['Ciphertext', 'The scrambled message that travels', 'DWWDFN DW GDZQ'],
    ['Key', 'The small secret that controls the cipher', 'shift 3'],
    ['Key space', 'Every possible key', '26 shifts'],
    ['Brute force', 'Trying every key', '26 tries for Caesar'],
    ['Kerckhoffs’ principle', 'Only the key is secret, never the method', 'AES is public, your key is not']])}
<h3>Six words you will need for ten chapters</h3>
<p>The message that anybody can read is the plaintext. What travels is the ciphertext. The little secret that turns one into the other is the key. All possible keys together are the key space, and trying them all is called brute force. Say these words out loud a few times. They will not leave you any more.</p>
<p>The sixth row is the most important. In 1883 Auguste Kerckhoffs wrote down that a cipher has to be safe even if the enemy knows everything about it except the key. At first it sounds strange, for why should one tell them? But think of a door lock. The factory has sold a million of them, anyone can take one apart. It protects all the same, for your key is different. If a lock was only good for as long as nobody has seen the inside, then it would be over for a million doors on the same day.</p>
{table(['Attack model', 'What the attacker has', 'Classical example'], [
    ['Ciphertext only', 'Only intercepted ciphertext', 'Frequency analysis on a Caesar message'],
    ['Known plaintext', 'Some plaintext and ciphertext pairs', 'Guessed weather reports in Enigma traffic'],
    ['Chosen plaintext', 'Can encrypt messages of their choice', 'Planting a word to see how it is encrypted'],
    ['Chosen ciphertext', 'Can get chosen ciphertexts decrypted', 'Padding oracle attacks on web servers']])}
<h3>How much does the other side already have</h3>
<p>The second table asks what an attacker has in their hand. Only the scrambled text. Or also a few pairs, plain and scrambled. Or they may even choose what gets encrypted. Each row is more generous than the one above it.</p>
<p>It would be wrong to assume the first row and to be pleased about it. In the war the weather report began with the same words every morning, and that was a pair. Today anyone can send a web server something of their own choosing. For this reason modern ciphers are only accepted if they withstand even the last row.</p>
{note('Never invent your own cipher for real use. History is full of "unbreakable" home made ciphers broken in days. Use public, studied algorithms such as AES, which this section covers next.', 'warn')}
''', kw=['cryptography', 'cipher', 'plaintext', 'ciphertext', 'key', 'key space', 'brute force', 'Kerckhoffs principle', 'cryptanalysis', 'attack models', 'scytale', 'Enigma', 'al-Kindi'])

K.lesson('caesar', 'The Caesar cipher and modular arithmetic', f'''
<h3>A round table with 26 chairs</h3>
<p>Imagine a round table with 26 chairs. On each sits a letter. Then somebody claps, and all move three chairs on. Where A was, D now has to be read. The last three do not fall off the end, they sit down at the beginning again, for the table is round.</p>
<p>This is all there is to it. The clapping is the method, and the number 3 is the key.</p>
{wwh('The <b>Caesar cipher</b> replaces each letter with the letter k places later, wrapping from Z back to A. The shift k is the key.',
     'It is the simplest example of a key, encryption, decryption and brute force, and it introduces modular arithmetic, which RSA and elliptic curves also use.',
     'Number the letters A = 0 to Z = 25. Encrypt with C = (P + k) mod 26 and decrypt with P = (C &minus; k) mod 26.')}
<h3>Counting with a clock</h3>
<p>If it is 11 o&rsquo;clock and three hours pass, then it is 2 and not 14. In mathematics one says: 14 modulo 12 is 2. One divides and keeps what is left over. With letters it is a clock with 26 hours.</p>
<p>X has number 23, if A is 0. Plus 3 makes 26. With 26 the clock has gone round once and is at 0 again, so X becomes A. Do one by hand: Y is 24. Plus 3 is 27, minus 26 is 1, and 1 is B.</p>
{viz('cycaesar')}
<p>The animation writes the two alphabets below each other and goes through ATTACK AT DAWN letter by letter. T is 19, plus 3 is 22, and that is W. At the end DWWDFN DW GDZQ stands there. In the boxes you can write your own message and move the shift. Take 13 and encrypt the result a second time: then the original stands there again, since 13 and 13 make 26, once round the table.</p>
{fxs(fx('Encrypt', 'C = (P + k) mod 26', 'P and C are letter numbers, A = 0. X (23) with k = 3: 26 mod 26 = 0 = A.', key=True),
     fx('Decrypt', 'P = (C &minus; k) mod 26', 'Python’s % always gives a result from 0 to 25, even for negative numbers: (0 &minus; 3) % 26 = 23.', key=True),
     fx('Mod', 'a mod n = the remainder after dividing a by n', '29 mod 26 = 3, because 29 = 1 &times; 26 + 3.'))}
<h3>Twenty-six attempts</h3>
{run('caesar_brute')}
<p>The program first encrypts, and then it plays the attacker. It knows nothing about the key. It simply writes down all 26 possibilities. Let your eye wander down the lines. OGGV CV VJG, no. NFFU BU UIF, no. And in the line with 3 there suddenly stands MEET AT THE OLD BRIDGE. You did not have to calculate for that. You saw it.</p>
<p>This is a thought that will come back again and again: the attacker does not need to know which key is right. He only has to recognise it when he has it. And real language gives itself away at once.</p>
{note('Exam favourite: the number of Caesar keys is 26 if you count shift 0, and 25 useful ones. On average a brute force finds the key after trying about half of them.', 'exam')}
<h3>Why did it work at all</h3>
<p>For Caesar it was presumably enough. Most of those who could have picked up a messenger&rsquo;s letter could not read, and of those who could, most took it for a foreign language. A protection is always only as good as the person against whom it is supposed to protect. This is why the first question is never &ldquo;Is it secure?&rdquo; but &ldquo;Against whom?&rdquo;.</p>
''', kw=['Caesar cipher', 'shift cipher', 'modular arithmetic', 'mod 26', 'ROT13', 'brute force', 'clock arithmetic'])

K.lesson('freq', 'Substitution ciphers and frequency analysis', f'''
<h3>The worn stairs</h3>
<p>In an old house you can tell where people walk without ever having met them. The middle of the steps is worn down. The third step from the top, which creaks, is hardly worn on the left, because everybody steps to the right there. If someone painted all the steps a different colour overnight, you would recognise them again by their shape the next morning.</p>
<p>Letters have wear like this too. In English about 13 of 100 letters are an E, 9 are a T, and of Z there is not even one in 1,000. If you replace every letter by another one, you are painting the steps. The hollows stay.</p>
{wwh('A <b>monoalphabetic substitution cipher</b> maps each plain letter to one fixed cipher letter. <b>Frequency analysis</b> breaks it by matching letter counts with the known counts of the language.',
     'It proves that a big key space alone does not make a cipher safe. Modern ciphers are designed so that the ciphertext looks random, with no patterns left to count.',
     'Count each ciphertext letter, compare with English, guess the most common letters first, then use common pairs and words to fix the rest. For a Caesar cipher, the chi-squared score picks the shift automatically.')}
<h3>The number that fooled everybody</h3>
<p>If every letter may be swapped for any other, there are 26 times 25 times 24 and so on possible keys. That is a number with 27 digits. For many centuries people thought: nobody can try that out, so it is secure.</p>
<p>The first half is right. The second does not follow from it. Around the year 850 a scholar in Baghdad, al-Kindi, wrote down what one does instead: count. You do not walk through all the doors. You look at which one is worn.</p>
{viz('cyfreq')}
<h3>Bars with a shape</h3>
<p>In the animation there is an intercepted text with 238 letters. L appears 32 times, more than any other. Behind it are the outlines of normal English. You can see at a glance that the hills are the same, only moved sideways. Then the program tries each shift and calculates how far the bars are away from the outlines. At 7 the distance is smallest. The text can be read.</p>
<p>Now choose the very short message. Seven letters. The best result is wrong. Seven visitors have not worn down any stairs. An attacker needs material, and we will calculate later how much.</p>
{run('freq_break')}
{fxs(fx('Chi-squared score', '&chi;<sup>2</sup> = &Sigma;<sub>i</sub> (O<sub>i</sub> &minus; E<sub>i</sub>)<sup>2</sup> / E<sub>i</sub>', 'O<sub>i</sub> is how often letter i appears, E<sub>i</sub> how often English would have it. The shift with the smallest score wins.', key=True),
     fx('Substitution key space', '26! = 403,291,461,126,605,635,584,000,000 &asymp; 2<sup>88.4</sup>', 'Too many to try, yet frequency analysis needs only a few hundred letters.'))}
<h3>What the score measures</h3>
<p>For each letter one takes the difference between what is there and what one would expect. One squares it, so that too many and too few count equally, and divides by what was expected, so that one Z too many carries more weight than one E too many. Then one adds everything up. A small number means &ldquo;looks like English&rdquo;. The program found 28.2 with key 7, and with every other key far more.</p>
{run('keyspace_maths')}
<h3>Three numbers that contradict each other</h3>
<p>Look at the output calmly. At a billion attempts a second you would need 6.4 billion years to go through all the keys. That is longer than the Earth has existed. And right above it stands: 27.6 letters. With so little text the solution is in principle already fixed.</p>
<p>Both are true at the same time. If somebody tells you that their method has &ldquo;more keys than there are atoms in the world&rdquo;, then nod in a friendly way and ask what remains visible in the ciphertext. The size of the key space is the height of the wall. It says nothing about whether there is a door in it.</p>
{table(['Cipher', 'Rule', 'Keys', 'Broken by'], [
    ['Caesar', 'C = P + k', '26', 'Try all 26'],
    ['Affine', 'C = aP + b, with a coprime to 26', '12 &times; 26 = 312', 'Try all, or solve from two known letters'],
    ['Substitution', 'Any scrambled alphabet', '26! &asymp; 4 &times; 10<sup>26</sup>', 'Frequency analysis'],
    ['Vigenère', 'A repeating key word of length m', '26<sup>m</sup>', 'Find m, then frequency analysis per column'],
    ['One time pad', 'A random key as long as the message, used once', '26<sup>n</sup>', 'Not breakable, if used correctly']])}
''', kw=['substitution cipher', 'monoalphabetic', 'frequency analysis', 'letter frequency', 'chi-squared', '26 factorial', 'affine cipher', 'al-Kindi'])

K.lesson('vigenere', 'The Vigenère cipher, Kasiski and the index of coincidence', f'''
<h3>A relay with five runners</h3>
<p>If one person carries the post, you soon know their gait. So the village has it carried by five people in turn. On Monday Lena, on Tuesday Emil, and so on. Whoever only looks at the street sees a different gait every day and does not recognise any pattern.</p>
<p>Until somebody notices that every sixth day it is the same steps again. Then they simply look at all the Mondays by themselves. And on the Mondays there is only Lena.</p>
{wwh('The <b>Vigenère cipher</b> adds a repeating key word to the message, letter by letter, modulo 26. It is a <b>polyalphabetic</b> cipher because it uses several Caesar alphabets in turn.',
     'It hides single letter frequencies, so plain frequency analysis fails. Breaking it shows a general rule: any repetition in the key is a weakness.',
     'Encrypt with C<sub>i</sub> = (P<sub>i</sub> + K<sub>i mod m</sub>) mod 26. To break it, find the key length m (repeated pieces in the ciphertext appear at distances that are multiples of m, or the index of coincidence jumps at the right m), then break each of the m columns as a Caesar cipher.')}
{viz('cyvigenere')}
<h3>The key word LEMON</h3>
<p>Each letter of the key word is a shift. L is 11, E is 4, M is 12, O is 14, N is 13. Then it begins from the front again. In the animation ATTACKATDAWN is encrypted like this. A plus 11 is L. T plus 4 is X. T plus 12 would be 31, minus 26 is 5, so F.</p>
<p>And now look at the four A in the message. They become L, O, E and N. The same letter, four different disguises. The bars that gave the last cipher away are flattened. For three centuries people called this the unbreakable cipher.</p>
<p>Set the key to A and play it once more. Nothing changes, since A is a shift by 0. There are keys that do not lock, and a good method has to rule them out.</p>
{fxs(fx('Vigenère', 'C<sub>i</sub> = (P<sub>i</sub> + K<sub>i mod m</sub>) mod 26', 'm is the key length. Letters m apart use the same key letter.', key=True),
     fx('Index of coincidence', 'IC = &Sigma;<sub>i</sub> n<sub>i</sub>(n<sub>i</sub> &minus; 1) / ( N(N &minus; 1) )', 'n<sub>i</sub> is the count of letter i, N the text length. English text gives about 0.066. Random letters give 1/26 &asymp; 0.038.', key=True),
     fx('Why IC finds m', 'columns at the right m are Caesar ciphers of English, so their IC &asymp; 0.066', 'At a wrong m the columns mix shifts and look random, so IC stays near 0.038.'))}
<h3>Finding out how many runners there are</h3>
<p>Kasiski published in 1863 how to do it, Babbage had apparently been able to do it before and had told nobody. The idea: the text is laid out in columns. If you guess the right number of columns, then in each column there is only one runner, and each column is a simple Caesar.</p>
<p>To recognise the right number you do not need to read anything. Take two letters from the text at random. How likely is it that they are the same? In English 6.6 percent, for there are so many E and T. In a random jumble 3.8 percent, one in 26. If the columns are right, then each is English with a shift, and the number jumps up.</p>
{run('vigenere_break')}
<h3>Read the jump</h3>
<p>Go down the list. 0.041, 0.046, 0.047, 0.046, 0.040. And then at 6: 0.063. After that 0.038 again. It is as if you were feeling along a wall and suddenly it sounds hollow. The key has six letters. After that each of the six columns is solved like a Caesar, and there stands: CIPHER.</p>
<p>At 2 and 3 the value is slightly raised, you may have noticed. That is no accident. 6 is divisible by 2 and by 3, so a little order remains there too.</p>
{note('The program prints an average IC of about 0.063 at key length 6 and about 0.04 for the wrong lengths. Multiples of the real length, such as 12, would also score high, so pick the smallest length that scores high.', 'exam')}
<h3>What was the mistake</h3>
<p>The mistake was not the disguise. It was the repetition. As long as the key begins from the front at some point, there is a rhythm, and whoever finds the rhythm can take the whole thing apart into easy pieces. The thought that follows from this is obvious: a key that never repeats.</p>
''', kw=['Vigenere', 'polyalphabetic', 'key length', 'Kasiski', 'index of coincidence', 'Friedman', 'Babbage', 'Bellaso', 'repeating key'])

K.lesson('otp', 'The one time pad and perfect secrecy', f'''
<h3>The coin that decides about each letter</h3>
<p>You want to tell a friend yes or no. Yesterday you tossed a coin together, and both of you wrote down the result. If it was heads, you say the truth. If it was tails, you say the opposite. Today you shout &ldquo;Yes!&rdquo; across the market square.</p>
<p>Everybody hears it. And nobody knows anything. Not because it is difficult to find out. There is nothing to find out. &ldquo;Yes&rdquo; would have been shouted with exactly the same probability if you had meant &ldquo;no&rdquo;. Even an infinitely clever person with an infinite amount of time cannot get at it.</p>
{wwh('The <b>one time pad</b> combines the message with a truly random key of the same length, usually with XOR: c = m &oplus; k. The key is used only once and then destroyed.',
     'It is the only cipher proven to be unbreakable, and it explains why modern stream ciphers try to imitate a random pad with a short key.',
     'XOR each message bit with a key bit. Decrypt with the same operation, since (m &oplus; k) &oplus; k = m. If a pad is used twice, c<sub>1</sub> &oplus; c<sub>2</sub> = m<sub>1</sub> &oplus; m<sub>2</sub>, the key disappears, and guessing parts of one message reveals the other.')}
{run('otp_xor')}
<h3>What the program does</h3>
<p>For each bit of the message a coin was tossed. Where it is 1, the bit is turned over. This gives a row that looks random, and it is random. Whoever has the same list of coins turns everything over again and reads ATTACK AT DAWN.</p>
<p>And then comes the mistake. The same list is used for a second message. The attacker lays the two on top of one another, and the coins cancel out. What remains is the difference between the two messages. If he can guess one, &ldquo;ATTACK AT DAWN&rdquo;, the other falls into his lap: RETREAT AT TEN. He never had the key.</p>
{fxs(fx('Perfect secrecy (Shannon)', 'P(M = m | C = c) = P(M = m)', 'Seeing the ciphertext does not change the attacker’s belief about any message.', key=True),
     fx('Shannon’s key size bound', '|K| &ge; |M|', 'Perfect secrecy needs at least as many keys as messages. So the key must be as long as the message.', key=True),
     fx('Two time pad', 'c<sub>1</sub> &oplus; c<sub>2</sub> = (m<sub>1</sub> &oplus; k) &oplus; (m<sub>2</sub> &oplus; k) = m<sub>1</sub> &oplus; m<sub>2</sub>', 'The pad cancels. A guessed word in one message gives the matching letters of the other (crib dragging).'))}
<h3>Every message is possible</h3>
<p>Here is the reason in one sentence: for every message of the same length there is exactly one list of coins that would lead to this ciphertext. For &ldquo;ATTACK AT DAWN&rdquo; one. For &ldquo;PLEASE BUY EGG&rdquo; one. All are equally likely. So the ciphertext does not prefer any message.</p>
{deep('Why the one time pad is perfect: a short proof', '<p>Take any message m and ciphertext c of n bits. Exactly one key gives c from m, namely k = m &oplus; c. Every key has probability 2<sup>&minus;n</sup>. So P(C = c | M = m) = 2<sup>&minus;n</sup> for every m, which does not depend on m. By Bayes’ rule, P(M = m | C = c) = P(C = c | M = m) P(M = m) / P(C = c) = P(M = m), because P(C = c) is also 2<sup>&minus;n</sup>. The ciphertext changes nothing.</p>')}
<h3>Then why does not everybody do it</h3>
<p>Because of the second formula. The key must be as long as everything that you ever want to say. If you want to send a film of 5 gigabytes, you first have to bring your friend 5 gigabytes of coin tosses, secretly. If you can do that, you could also have brought them the film.</p>
<p>It is therefore used only where somebody can travel beforehand with a suitcase. And even there it goes wrong, because somebody is in a hurry.</p>
{scene('the Venona decrypts', '<p>In 1943 the US Army’s Signal Intelligence Service began studying thousands of coded Soviet telegrams. Analyst Richard Hallock noticed that some messages had been encrypted with pad pages already used for other messages. Using that reuse, a small team including Meredith Gardner slowly recovered parts of about 3,000 messages over almost 40 years, revealing Soviet spies inside the atomic bomb project. NSA released the Venona translations to the public in 1995.</p>')}
<h3>The hurry in the printing works</h3>
<p>The mathematics had been perfect. Then at some point during the war somebody in a printing works needed more pages than could be produced, and pages were printed twice. Perhaps it was one person on one bad afternoon. Almost 40 years of work on the other side were based on it.</p>
<p>Remember this for the coming chapters. You will hardly ever come across a broken cipher. You will constantly come across something that was used twice.</p>
''', kw=['one time pad', 'Vernam', 'XOR', 'perfect secrecy', 'Shannon', 'two time pad', 'key reuse', 'Venona', 'crib dragging'])

K.lesson('entropy', 'The maths of breaking: key space, redundancy and unicity distance', f'''
<h3>The crossword with three letters</h3>
<p>&ldquo;Animal with six letters, begins with G.&rdquo; There are several. &ldquo;Second letter I.&rdquo; Now there is only one more that you can think of. After a certain number of hints there is only one solution left, and from then on it is no longer a matter of luck but of diligence.</p>
<p>With ciphers there is such a point as well. Shannon worked out where it lies.</p>
{wwh('The <b>key space</b> size sets the brute force cost. <b>Redundancy</b> is how predictable a language is. The <b>unicity distance</b> is roughly how much ciphertext is needed before only one key makes sense.',
     'These numbers tell you whether an attack is possible in principle (enough ciphertext) and practical (small enough key space or a shortcut).',
     'Key entropy H(K) = log<sub>2</sub>(number of keys) for a random key. English redundancy D &asymp; 3.2 bits per letter. Unicity distance U &asymp; H(K) / D.')}
<h3>Language is chatty</h3>
<p>After a Q there is almost always a U. After &ldquo;Dear Sir or&rdquo; you do not have to read on. Letters could carry 4.7 bits each if all were equally likely. In real English it is only about 1.5. The rest, a good 3.2 bits, is padding: things that you could have guessed.</p>
<p>For reading this padding is wonderful. You understand a sentence even if a coffee stain has swallowed three letters. For the attacker it is wonderful as well. It is from this that he recognises that he has the right key.</p>
{fxs(fx('Key entropy', 'H(K) = log<sub>2</sub> |K|', 'Caesar: log<sub>2</sub> 26 &asymp; 4.7 bits. Substitution: log<sub>2</sub> 26! &asymp; 88.4 bits. AES-128: 128 bits.', key=True),
     fx('Redundancy of English', 'D = log<sub>2</sub> 26 &minus; H<sub>English</sub> &asymp; 4.7 &minus; 1.5 = 3.2 bits per letter', 'A common textbook estimate. Shannon measured 0.6 to 1.3 bits for H<sub>English</sub> with long context.'),
     fx('Unicity distance', 'U &asymp; H(K) / D', 'Substitution: 88.4 / 3.2 &asymp; 28 letters. Caesar: 4.7 / 3.2 &asymp; 1.5 letters, so two letters already pin down the key.', key=True),
     fx('Brute force time', 'average time = |K| / (2 &times; speed)', 'Half the key space on average. 2<sup>128</sup> keys at 10<sup>12</sup> per second still needs about 5 &times; 10<sup>18</sup> years.'))}
<h3>Two divisions by hand</h3>
<p>The key of the swapped alphabet is worth 88.4 bits. Each letter of the ciphertext gives away 3.2 bits. 88.4 divided by 3.2 is 27.6. After 28 letters there is only one sensible solution left. That is less than this sentence has.</p>
<p>With Caesar: 4.7 divided by 3.2 is about 1.5. This is an average and the formula is a rough one, so do not take it too literally. Two letters such as BU can also come from several words. But you see the order of magnitude: practically nothing is needed.</p>
<p>And with the list of coins the key grows with the message. Each new letter brings 3.2 bits of hints and 4.7 bits of new secret. The attacker runs after it and never catches up. This is the same result as in the last lesson, from a different direction.</p>
<h3>The number that calms us</h3>
<p>The last formula is about pure trying. 2 to the power of 128 keys, a trillion attempts a second: 5 times 10 to the power of 18 years. The universe is around 14 billion years old, that is 1.4 times 10 to the power of 10. So more than 300 million times the age of the universe. From here on nobody goes through the wall. They look for the door.</p>
{steps('How to judge a cipher', [
    'Count the keys: if a computer can try them all, it is broken.',
    'Look for patterns that survive encryption: letter counts, repeated blocks, repeated keys.',
    'Ask how much ciphertext the attacker gets compared with the unicity distance.',
    'Check the attack models: can the attacker choose plaintexts or get ciphertexts decrypted.',
    'Prefer ciphers whose security has been studied publicly for years.'])}
''', kw=['key space', 'entropy', 'redundancy', 'unicity distance', 'Shannon', 'brute force time', 'information theory', 'bits'])

K.lesson('versus', 'Classical ciphers compared', f'''
<h3>Five locks in the shop window</h3>
<p>Someone has a shop for old locks. On the left is a hook, on the right a modern one. The interesting thing is not that each is better than the one before. It is that each was built because of the way in which the last one was opened.</p>
{versus('From Caesar to the one time pad', ['', 'Caesar', 'Substitution', 'Vigenère', 'One time pad', 'Modern (AES)'], [
    ['Key', 'One shift', 'A scrambled alphabet', 'A short word, repeated', 'Random, as long as the message', '128 or 256 random bits'],
    ['Key space', '26', '2<sup>88</sup>', '26<sup>m</sup>', '26<sup>n</sup> (or 2<sup>n</sup> bits)', '2<sup>128</sup> or 2<sup>256</sup>'],
    ['Hides letter counts', 'No', 'No', 'Partly', 'Yes', 'Yes'],
    ['Broken by', 'Trying 26 keys', 'Frequency analysis', 'Key length, then frequencies', 'Nothing, unless the pad is reused', 'No practical attack known'],
    ['Practical', 'Very', 'Very', 'Yes', 'No: huge keys to share', 'Yes']],
    'Each step fixed the last weakness. The one time pad is perfect but impractical. Modern ciphers trade perfect secrecy for computational security: breaking them is possible in theory, but would take longer than the age of the universe.')}
<h3>Read it like a conversation</h3>
<p>&ldquo;I will try all 26.&rdquo; Good, then we take more keys. &ldquo;I will count the letters.&rdquo; Good, then we disguise them. &ldquo;I will look for the rhythm.&rdquo; Good, then there is no rhythm. &ldquo;Then I will wait until you use it twice.&rdquo; And for the last answer there was for a long time nothing to say to that except: &ldquo;Then just do not do it.&rdquo;</p>
<p>Modern ciphers answer something different. They give up on being perfect. They say: it could be broken in principle, but it would take longer than there is time. For this the key fits on a scrap of paper. This exchange, perfect against practical, is the reason why you can do your shopping online today.</p>
''', kw=['comparison', 'Caesar vs Vigenere', 'one time pad vs AES', 'Enigma', 'computational security'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Letters from a queen</h3>
<p>In a French library lay a pile of letters with strange signs. They were filed under Italian matters. For centuries people leafed past them. In 2023 three people, a computer scientist, a musician and a physicist, turned to them in their spare time. There were 57 letters, written by Mary, Queen of Scots, during her imprisonment.</p>
<p>They used counting, columns, a computer that tries things out, and a great deal of patience. Nothing in it would have been completely foreign to al-Kindi.</p>
{ladder(
    '<p>A cipher scrambles a message with a key. Caesar shifts letters and has only 26 keys, so anyone can try them all. Counting letters breaks more complex letter swaps.</p>',
    '<p>Use C = (P + k) mod 26, break Caesar by brute force or chi-squared, break substitution by frequency analysis, break Vigenère with the index of coincidence and per column analysis, and explain why one time pads must never be reused.</p>',
    '<p>Prove the one time pad perfectly secret and the bound |K| &ge; |M|. Use entropy, redundancy and unicity distance. Move to computational security: indistinguishability under chosen plaintext attack (IND-CPA), where an efficient attacker must not tell apart encryptions of two messages they choose, with advantage only negligibly above 1/2.</p>',
    '<p>Reduction proofs link a scheme’s security to hard problems. Pseudorandom generators stretch a short key into a long pad, and stream cipher security is defined by indistinguishability from a truly random string. Historical cryptanalysis continues with computer search: in 2023 Lasry, Biermann and Tomokiyo decrypted 57 letters of Mary, Queen of Scots, found in the Bibliothèque nationale de France.</p>')}
<h3>Why begin with old things</h3>
<p>No one will ask you at work to break a Vigenère. All the same it is worth learning. All the mistakes that are still made today are here in small form: a key space that is too small, a pattern that shines through, something that is used twice, a method that was only good as long as nobody knew it. If you have once broken it with your own hands, you will recognise it later in a different dress.</p>
{grow('Explain keys, ciphertext and why Caesar is weak.',
      'Break Caesar, substitution and Vigenère with code, and explain the one time pad and its reuse failure.',
      'Prove perfect secrecy, compute unicity distance and state IND-CPA security.')}
''', kw=['beginner', 'expert', 'IND-CPA', 'computational security', 'reduction', 'pseudorandom generator', 'Mary Queen of Scots'])

K.lesson('recap', 'Chapter summary', f'''
<h3>What self-made secret writing costs</h3>
<p>One example. A small firm wants to scramble the customer data in its app. A developer invents something for it over four days. It looks beautifully random. Two years later somebody finds out that identical customers give identical rows. Now 60,000 records have to be converted, the app rebuilt and everybody informed: 25 days of work at 480 euros, 12,000 euros, not counting the letter to the customers.</p>
<p>A tested library would have cost half a day, and nothing after that.</p>
<h3>A second example: the logbooks of Stanley</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Stanley on the Falkland Islands Marjorie Clifton was clearing out the shed of her great-uncle, who had been a whaler. Between ropes and tins lay eleven logbooks. Weather, course, provisions, all legible. And on every Sunday there were a few lines in which the letters made no sense.</p>
<p>Her neighbour Hector, who repaired radios and liked crosswords, took one of the books home. The next evening he was back. &ldquo;I have counted&rdquo;, he said. In the Sunday lines of the first book X was the most frequent. If X is an E, then everything is shifted by 19. He had tried it. It said: &ldquo;MISSED THE BOY TODAY.&rdquo; Marjorie put the kettle on.</p>
<p>The first three books were all written like this, always with 19. In the fourth it no longer worked. All letters appeared about equally often. Hector was offended for two days. Then he wrote the lines out in columns, first two, then three, then four, and in each column he counted the most frequent letter. With five columns something stood out. Each column had a letter that was clearly ahead. He wrote down the five shifts and turned them into letters. ELLEN.</p>
<p>It took him a while until he dared to say it to her. Ellen had been the name of the great-aunt. She had died in the year in which the fourth book begins.</p>
<p>There was still one book left, the last one. In it the Sunday lines had no pattern, whether with five columns or with 30. Hector tried for a whole winter. In spring Marjorie found a hymn book in the same shed. On one page there was a pencil line. The great-uncle had taken the text of a hymn as the key, as long as the message, and on each Sunday the next verse. Even this could have been broken, said Hector, because a hymn is language and not chance. But he had not managed it.</p>
<p>They laid the hymn book beside it and read the last page together. It did not contain any secret. It said that the tea had run out and that he was looking forward to coming home.</p>
<h3>A wrong belief: if nobody knows how it works, it is secure</h3>
<p>This is the most tempting idea in the whole subject. One hides the method and feels safe, since who is supposed to guess it?</p>
<p>But a method cannot be kept secret for long. It is in the program that is on every phone. It is known by the colleague who left. It can be recognised by its patterns, as with Hector, to whom nobody had told anything. And as soon as it is known, it is known for everybody and for ever. A key can be changed in one second. A method cannot.</p>
<p>There is a second drawback: if nobody knows it, then nobody can tell you either that it is bad.</p>
<h3>What you should take with you</h3>
<p>Only the key is secret. 26 attempts are none at all. A lot of keys make a high wall, but count the letters and you will find the door. Whatever repeats has a rhythm, and whoever has the rhythm has the whole. A list of coins is perfect, once and never again. And after 28 letters there is only one solution.</p>
<p>Something for today: write a sentence, shift it by a number and give it to somebody at the breakfast table. Do not say how it works. Then watch what they do first. Almost everybody starts to count.</p>
{recap([
    'A cipher turns plaintext into ciphertext with a key. <b>Kerckhoffs</b>: the method is public, only the key is secret.',
    '<b>Caesar</b>: C = (P + k) mod 26. Only 26 keys, so brute force breaks it at once.',
    '<b>Substitution</b> has 26! &asymp; 2<sup>88</sup> keys but keeps letter counts, so <b>frequency analysis</b> breaks it. &chi;<sup>2</sup> = &Sigma; (O &minus; E)<sup>2</sup> / E scores how English a text looks.',
    '<b>Vigenère</b>: C<sub>i</sub> = (P<sub>i</sub> + K<sub>i mod m</sub>) mod 26. Find m with Kasiski or the <b>index of coincidence</b> (English &asymp; 0.066, random &asymp; 0.038), then break each column.',
    'The <b>one time pad</b> (c = m &oplus; k, random key as long as the message, used once) has <b>perfect secrecy</b>: P(M | C) = P(M). It needs |K| &ge; |M|.',
    'Reusing a pad gives c<sub>1</sub> &oplus; c<sub>2</sub> = m<sub>1</sub> &oplus; m<sub>2</sub>. Venona read Soviet messages this way.',
    'Unicity distance U &asymp; H(K) / D with D &asymp; 3.2 bits per English letter. Substitution: about 28 letters.',
    'A big key space is necessary but not enough. A good cipher must also leave no patterns.'],
    'Cryptography 1.2 moves to modern symmetric ciphers: block ciphers, AES and its rounds, and the modes that make a block cipher safe for long messages.')}
{files('Three tasks: a Caesar cipher that keeps spaces, Vigenère decryption, and XOR of two byte strings.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is the key in a Caesar cipher?', ['The alphabet', 'The shift', 'The message length', 'The first letter'], 1, 'What changes between users?', 'The shift (for example 3) is the secret key.')
K.quiz('e', 'Kerckhoffs’ principle says that', ['The method must be secret', 'Only the key needs to be secret', 'Keys should be short', 'Ciphers should change daily'], 1, 'What may the enemy know?', 'A good cipher stays safe even if the enemy knows the method.')
K.quiz('e', 'Which letter is most common in English text?', ['A', 'E', 'T', 'S'], 1, 'About 12.7%.', 'E is about 12.7% of English letters.')
K.quiz('e', 'With Caesar shift 3, what does X become?', ['A', 'Z', 'B', 'Y'], 0, '23 + 3 = 26.', '26 mod 26 = 0 = A.')
K.quiz('m', 'Why does a substitution cipher with 26! keys still fall quickly?', ['Computers try all keys', 'It keeps the letter frequencies of the language', 'The key is printed on the message', 'It only works on short texts'], 1, 'What survives encryption?', 'Letter counts survive, so frequency analysis matches them to English.')
K.quiz('m', 'What weakness of Vigenère do Kasiski and the index of coincidence use?', ['The alphabet is public', 'The key repeats every m letters', 'It uses XOR', 'It needs long keys'], 1, 'Repetition.', 'Letters m apart share a key letter, so the cipher splits into m Caesar ciphers.')
K.quiz('m', 'What index of coincidence does English text have, roughly?', ['0.038', '0.066', '0.5', '1.0'], 1, 'Higher than random.', 'English is about 0.066, random letters about 1/26 = 0.038.')
K.quiz('m', 'One time pad: c = m XOR k. How do you decrypt?', ['c XOR k', 'c minus k', 'c AND k', 'You cannot'], 0, 'XOR undoes itself.', '(m XOR k) XOR k = m.')
K.quiz('m', 'How many keys does the affine cipher C = aP + b mod 26 have?', ['26', '312', '676', '26!'], 1, 'a must be coprime to 26.', '12 good values of a times 26 values of b = 312.')
K.quiz('h', 'Two messages were encrypted with the same one time pad. What does c1 XOR c2 give?', ['The key', 'm1 XOR m2', 'Nothing useful', 'm1 + m2'], 1, 'The pad cancels.', '(m1 XOR k) XOR (m2 XOR k) = m1 XOR m2.')
K.quiz('h', 'Perfect secrecy means', ['The cipher is fast', 'P(M = m | C = c) = P(M = m) for every m and c', 'The key is 128 bits', 'Nobody knows the method'], 1, 'The ciphertext changes nothing.', 'Seeing c does not change the probability of any message.')
K.quiz('h', 'Average IC per column is 0.041 at m = 5, 0.063 at m = 6 and 0.062 at m = 12. The key length is most likely', ['5', '6', '12', '18'], 1, 'Multiples score high too.', 'Pick the smallest length with an English like IC. 12 is a multiple of 6.')
K.quiz('x', 'In the style of a Stanford CS 255 exam: Shannon proved perfect secrecy requires', ['|K| &ge; |M|', '|K| = 2', 'A public key', 'A 128 bit key'], 0, 'Count keys and messages.', 'Every message must be reachable from each ciphertext, so there are at least as many keys as messages.')
K.quiz('x', 'In the style of an MIT 6.857 problem: the unicity distance of simple substitution on English is about', ['2 letters', '28 letters', '1,000 letters', 'Infinite'], 1, 'H(K) / D = 88.4 / 3.2.', '88.4 bits divided by about 3.2 bits of redundancy per letter is about 28 letters.')

K.calc('e', 'Caesar shift 3: which letter does X become? Answer the letter.', 'A', 'X is 23.', ['X = 23.', '23 + 3 = 26.', eq('26 mod 26 = 0 = A')], check='ABCDEFGHIJKLMNOPQRSTUVWXYZ'[(23 + 3) % 26])
K.calc('e', 'How many Caesar keys are there, counting shift 0?', '26', 'One per letter.', ['Shifts 0 to 25.', 'Count them.', eq('26 keys')], check=26)
K.calc('e', 'ROT13 applied twice shifts each letter by how much, mod 26?', '0', '13 + 13.', ['13 + 13 = 26.', '26 mod 26.', eq('= 0, so the text comes back')], check=(13 + 13) % 26)
K.calc('m', 'Vigenère: plain letter T with key letter E. Which cipher letter? Answer the letter.', 'X', 'T = 19, E = 4.', ['T = 19, E = 4.', '19 + 4 = 23.', eq('23 = X')], check='ABCDEFGHIJKLMNOPQRSTUVWXYZ'[(19 + 4) % 26])
K.calc('m', 'log<sub>2</sub>(26!) to the nearest whole number?', '88', 'Use the program, or Stirling.', ['26! &asymp; 4.03 &times; 10<sup>26</sup>.', 'log<sub>2</sub> 10 &asymp; 3.32, so 26.6 &times; 3.32.', eq('&asymp; 88.4, so 88')], check=round(__import__('math').log2(__import__('math').factorial(26))))
K.calc('m', 'Brute forcing Caesar with keys 1 to 25 equally likely, trying them in order. Average number of tries?', '13', 'Average of 1 to 25.', ['Sum 1 + ... + 25 = 325.', 'Divide by 25.', eq('325 / 25 = 13')], check=sum(range(1, 26)) // 25)
K.calc('m', 'A one time pad for a 1,000 byte message needs how many bits of key?', '8000', 'Key as long as the message.', ['1,000 bytes of key.', '8 bits per byte.', eq('1000 &times; 8 = 8000 bits')], check=1000 * 8)
K.calc('h', 'Unicity distance of substitution with H(K) = 88.4 bits and D = 3.2 bits per letter, to the nearest letter?', '28', 'U = H(K) / D.', ['88.4 / 3.2.', '= 27.6.', eq('&asymp; 28 letters')], check=round(88.4 / 3.2))
K.calc('h', 'How many Vigenère keys of length exactly 5 are there?', '11881376', '26 choices per letter.', ['26 per position.', '5 positions.', eq('26<sup>5</sup> = 11,881,376')], check=26 ** 5)
K.calc('h', 'Two time pad: c1 byte 0x3A, c2 byte 0x5C, and the attacker knows m1 byte is 0x41. What is m2 in decimal?', '39', 'm2 = c1 XOR c2 XOR m1.', ['0x3A XOR 0x5C = 0x66.', '0x66 XOR 0x41 = 0x27.', eq('0x27 = 39 (an apostrophe)')], check=0x3A ^ 0x5C ^ 0x41)
K.calc('x', 'In the style of an IIT Kharagpur cryptography problem: how many keys (a, b) does the affine cipher mod 26 have, with a coprime to 26?', '312', 'Count a with gcd(a, 26) = 1.', ['26 = 2 &times; 13, so a must be odd and not 13.', 'That gives &phi;(26) = 12 values of a, and 26 values of b.', eq('12 &times; 26 = 312')], check=sum(1 for a in range(26) if __import__('math').gcd(a, 26) == 1) * 26)

K.assign('caesar', 'e', 'A Caesar cipher that keeps spaces',
         '<p>Write <code>caesar(text, k)</code> for upper case text. Shift every letter A to Z by k places with wrap round. Keep every other character as it is. A negative k decrypts.</p>',
         '''
def caesar(text, k):
    # your code here
    pass
''', [('caesar("ATTACK AT DAWN", 3)', 'DWWDFN DW GDZQ'), ('caesar("XYZ", 3)', 'ABC'), ('caesar("DWWDFN", -3)', 'ATTACK'), ('caesar("HI, YOU!", 13)', 'UV, LBH!')],
         '''
def caesar(text, k):
    abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    for ch in text:
        if ch in abc:
            out = out + abc[(abc.index(ch) + k) % 26]
        else:
            out = out + ch
    return out
''', 'Find the letter number with abc.index, add k, take % 26, and look the result up again.', '<p>Python’s % gives a result from 0 to 25 even when k is negative, so the same function decrypts.</p>')
K.assign('vigdec', 'm', 'Vigenère decryption',
         '<p>Write <code>vig_decrypt(cipher, key)</code>. Both are upper case letters only. Subtract the key letter numbers (repeating the key) modulo 26.</p>',
         '''
def vig_decrypt(cipher, key):
    # your code here
    pass
''', [('vig_decrypt("LXFOPVEFRNHR", "LEMON")', 'ATTACKATDAWN'), ('vig_decrypt("ABC", "A")', 'ABC'), ('vig_decrypt("B", "B")', 'A')],
         '''
def vig_decrypt(cipher, key):
    abc = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out = ""
    for i in range(len(cipher)):
        c = abc.index(cipher[i])
        k = abc.index(key[i % len(key)])
        out = out + abc[(c - k) % 26]
    return out
''', 'Use key[i % len(key)] to repeat the key, and (c - k) % 26 to subtract.', '<p>LXFOPVEFRNHR with LEMON is the classic textbook example. The key position i % len(key) is exactly the repetition that Kasiski exploits.</p>')
K.assign('xor', 'm', 'XOR two byte strings',
         '<p>Write <code>xor_bytes(a, b)</code> that returns a bytes object where each byte is a[i] XOR b[i]. Both inputs have the same length.</p>',
         '''
def xor_bytes(a, b):
    # your code here
    pass
''', [('xor_bytes(b"AB", b"  ").decode()', 'ab'), ('len(xor_bytes(b"", b""))', 0), ('list(xor_bytes(bytes([255, 0]), bytes([15, 15])))', [240, 15])],
         '''
def xor_bytes(a, b):
    out = []
    for i in range(len(a)):
        out.append(a[i] ^ b[i])
    return bytes(out)
''', 'Loop over the positions, use ^ on the two numbers, collect them in a list and call bytes() at the end.', '<p>XOR with a space (32) flips upper case letters to lower case, which is why the first test gives b"ab". This same function is the one time pad, and later the heart of stream ciphers and AES rounds.</p>')

K.must('Words', 'Plaintext, ciphertext, key, key space, brute force. Kerckhoffs: only the key is secret.')
K.must('Caesar', 'C = (P + k) mod 26, P = (C &minus; k) mod 26, A = 0. 26 keys. ROT13 is its own inverse.')
K.must('Frequency analysis', 'Substitution keeps letter counts. &chi;<sup>2</sup> = &Sigma; (O &minus; E)<sup>2</sup> / E. E 12.7%, T 9.1%, A 8.2%.')
K.must('Vigenère', 'C<sub>i</sub> = (P<sub>i</sub> + K<sub>i mod m</sub>) mod 26. IC = &Sigma; n(n &minus; 1) / N(N &minus; 1): English 0.066, random 0.038.')
K.must('One time pad', 'c = m &oplus; k, random key as long as the message, once. P(M | C) = P(M). |K| &ge; |M|. Reuse gives m<sub>1</sub> &oplus; m<sub>2</sub>.')
K.must('Unicity distance', 'U &asymp; H(K) / D, D &asymp; 3.2 bits per letter. 26! &asymp; 2<sup>88.4</sup>, so about 28 letters.')

T = K.topic(
    slug='cy-classical', topic='cy-classical', step=(1, 'Classical and symmetric cryptography', 'cy-c1', 'From Caesar to AES: how ciphers were broken, how modern block ciphers work, and how hashes and MACs protect data.', 'Intermediate'),
    title='Classical ciphers: Caesar, substitution, Vigenère and the one time pad', short='Classical ciphers', badge='1.1', minutes=60,
    lead='How secret writing started and how each cipher was broken: Caesar and modular arithmetic, substitution and frequency analysis with chi-squared, Vigenère with Kasiski and the index of coincidence, the one time pad and Shannon’s perfect secrecy, and the maths of key space and unicity distance.',
    desc='classical cryptography, Kerckhoffs principle, attack models, Caesar cipher, mod 26, ROT13, brute force, substitution cipher, frequency analysis, chi-squared, affine cipher, 26 factorial, Vigenere, Kasiski, index of coincidence, Friedman, one time pad, XOR, perfect secrecy, Shannon, two time pad, Venona, entropy, redundancy, unicity distance, Enigma',
    summary='Caesar and mod 26, frequency analysis, Vigenère and the index of coincidence, the one time pad and perfect secrecy, unicity distance.',
    keywords=['Caesar', 'frequency analysis', 'Vigenere', 'index of coincidence', 'one time pad', 'perfect secrecy', 'Kerckhoffs', 'unicity distance'],
    recap='<p>A big key space is not enough: a cipher must hide every pattern. The one time pad is perfect but only if the key is random, as long as the message, and never reused.</p>',
    added='2026-11-14')
