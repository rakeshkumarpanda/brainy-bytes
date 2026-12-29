# Application Security 2.1: memory safety. Checked against Aleph One, Smashing the Stack for Fun and Profit
# (Phrack 49, 1996), Cowan et al., StackGuard (USENIX Security 1998), Shacham et al., On the Effectiveness of
# Address-Space Randomization (ACM CCS 2004), Shacham, The Geometry of Innocent Flesh on the Bone (ACM CCS 2007),
# Microsoft MSRC and Chromium statements on memory safety bugs (2019, 2020), Google Security Blog on Android memory
# safety (2024), the US ONCD report Back to the Building Blocks (2024), CISA and NSA memory safety guidance, the
# Linux kernel ASLR settings and the Rust reference.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, local, files, grow, show, term
from cykit import talk, safe, attack

chapter('cy-memsafe')
K = Kit()

K.code('stack_overflow', r'''
# A stack buffer overflow, modelled with a bytearray: what C's strcpy does when the input is too long.
# Layout of one stack frame (simplified, low to high addresses): buf[16] | canary[8] | saved return address[8]
import struct

def make_frame(canary):
    frame = bytearray(32)
    frame[16:24] = struct.pack("<Q", canary)
    frame[24:32] = struct.pack("<Q", 0x401136)            # where the function should return to
    return frame

def strcpy_unchecked(frame, data):
    frame[0:len(data)] = data                              # copies every byte, however many there are

def strcpy_checked(frame, data):
    if len(data) > 16:
        raise ValueError("input longer than the 16 byte buffer")
    frame[0:len(data)] = data

def function_return(frame, canary, check_canary):
    if check_canary and struct.unpack("<Q", frame[16:24])[0] != canary:
        return "*** stack smashing detected ***: program aborted"
    ret = struct.unpack("<Q", frame[24:32])[0]
    return f"returns to 0x{ret:x}" + ("  <- attacker chose this address" if ret != 0x401136 else "")

CANARY = 0x8a1f3c5e7b2d9400                                  # random per run, low byte 0 to stop string copies
good = b"alice"
evil = b"A" * 16 + b"B" * 8 + struct.pack("<Q", 0xdeadbeef)  # fill buf, smash canary, set return address

for label, data in [("normal input", good), ("long input", evil)]:
    for check in (False, True):
        f = make_frame(CANARY)
        strcpy_unchecked(f, data)
        print(f"{label:12} canary check {'on ' if check else 'off'}: {function_return(f, CANARY, check)}")
f = make_frame(CANARY)
try:
    strcpy_checked(f, evil)
except ValueError as e:
    print("bounds checked copy:        refused,", e)
''', long=True)

K.code('aslr_entropy', r'''
# How much does address space layout randomisation (ASLR) help? It depends on the bits of randomness
# and on whether a crash gives the attacker a fresh random layout or the same one again.
def expected_tries(bits, rerandomised):
    n = 2 ** bits
    return n if rerandomised else (n + 1) / 2          # with replacement versus without replacement

def p_success(bits, tries, rerandomised):
    n = 2 ** bits
    return 1 - (1 - 1 / n) ** tries if rerandomised else min(1.0, tries / n)

for name, bits in [("32 bit Linux mmap (about 8 bits)", 8), ("Shacham et al. 2004 target (16 bits)", 16),
                   ("64 bit Linux mmap (28 bits)", 28)]:
    e = expected_tries(bits, False)
    print(f"{name:38} expected guesses {e:>16,.1f}   P(win in 1000 tries) = {p_success(bits, 1000, False):.6f}")

print("\nA forking server keeps the same layout in every child, so each guess rules one address out.")
print("Re-randomising on every restart turns guessing into a fresh lottery each time:")
for bits in (8, 16):
    print(f"   {bits} bits: same layout {expected_tries(bits, False):>8,.1f} tries, fresh layout {expected_tries(bits, True):>8,} tries")
print("\nAn information leak of one pointer reveals the whole offset and makes ASLR worthless for that run.")
''', long=True)

K.code('integer_overflow', r'''
# Integer overflow: in C a 32 bit unsigned number wraps around, so a size check can be fooled.
# Python integers never overflow, so the wrap is modelled with "& 0xFFFFFFFF".
MASK = 0xFFFFFFFF

def alloc_size_buggy(count, item_size):
    return (count * item_size) & MASK             # what uint32_t size = count * item_size gives in C

def alloc_size_safe(count, item_size):
    if item_size and count > MASK // item_size:   # check before multiplying
        raise OverflowError("count * item_size does not fit in 32 bits")
    return count * item_size

for count in (1000, 0x40000001):
    size = alloc_size_buggy(count, 4)
    print(f"count {count:>11}: buffer of {size:>10} bytes, loop writes {count * 4:>11} bytes"
          + ("  <- heap overflow" if size < count * 4 else ""))
try:
    alloc_size_safe(0x40000001, 4)
except OverflowError as e:
    print("safe version:", e)

# Signed wrap: a length that looks negative passes a "too big?" check
def to_int32(x):
    x &= MASK
    return x - 2 ** 32 if x >= 2 ** 31 else x

length = to_int32(0xFFFFFFF0)                      # attacker sends 4294967280
print("as signed 32 bit:", length, "| check 'length > 1024' passes:", not length > 1024)
print("as unsigned size for memcpy:", length & MASK, "bytes")
''', long=True)

K.code('use_after_free', r'''
# Use after free on a toy heap: a freed block is reused, and an old pointer now sees someone else's data
class Heap:
    def __init__(self, blocks):
        self.mem = [None] * blocks
        self.free_list = list(range(blocks))
        self.gen = [0] * blocks                   # generation counter for the safe handle version

    def malloc(self, value):
        addr = self.free_list.pop()               # the most recently freed block is reused first (LIFO)
        self.mem[addr] = value
        return addr

    def free(self, addr):
        self.mem[addr] = None
        self.gen[addr] += 1
        self.free_list.append(addr)

heap = Heap(4)
session = heap.malloc({"user": "alice", "is_admin": False})
heap.free(session)                                # alice logs out, but the code keeps the pointer "session"
attacker = heap.malloc({"user": "mallory", "is_admin": True})
print("same block reused:", session == attacker)
print("old pointer now reads:", heap.mem[session], " <- dangling pointer sees mallory's object")

# Fix idea 1: set pointers to None after free. Fix idea 2: handles that remember the generation.
def deref(heap, handle):
    addr, gen = handle
    if heap.gen[addr] != gen:
        raise RuntimeError("use after free detected: block was freed and reused")
    return heap.mem[addr]

addr = heap.malloc({"user": "bob"})
h = (addr, heap.gen[addr])                        # a handle is the address plus its generation
heap.free(addr)
heap.malloc({"user": "eve"})
try:
    deref(heap, h)
except RuntimeError as e:
    print("generation check:", e)
print("Rust prevents this at compile time: a value cannot be used after it has been moved or dropped.")
''', long=True)

K.lesson('idea', 'Memory safety: why C and C++ bugs become exploits', f'''
<h3>Too much batter in the tin</h3>
<p>You have a baking tray with six small tins in a row. In the first there is batter for vanilla, in the second chocolate, in the third lemon. You pour vanilla batter into the first one and are thinking of something else. The tin is full, you go on pouring, and the batter runs over the edge into the chocolate. Nobody shouts &ldquo;Stop!&rdquo; The tray does not know that there are edges.</p>
<p>The memory of a computer is such a tray, only with billions of tins. A program says: &ldquo;I need sixteen tins for a name.&rdquo; It gets sixteen. If a name comes with thirty letters, a careful language stops at the edge and complains. The old language C does not. It goes on pouring. What was in the seventeenth tin is gone.</p>
{wwh('<b>Memory safety</b> means a program can only access memory it is allowed to: within the bounds of each object, only while the object is alive, and only as the right type.',
     'Most severe vulnerabilities in operating systems, browsers and network services are memory safety bugs, and they often give the attacker full control of the process.',
     'Avoid the bugs by checking bounds and lifetimes (or by using a language that enforces them), and make the remaining bugs hard to exploit with canaries, non executable memory, ASLR, control flow integrity and hardware tagging.')}
<h3>Why the language does not say anything</h3>
<p>It would have to look before each tin whether there is still an edge coming. That costs a little time. In the 1970s a little time was a lot, and the inventors of C thought: whoever writes the program knows how long the name is. They were right about themselves. They did not know that half the world would one day run on it.</p>
{table(['Bug class', 'What goes wrong', 'Typical result', 'Famous case'], [
    ['Stack buffer overflow', 'Write past a local array', 'Overwrite the return address', 'Morris worm 1988, Code Red 2001'],
    ['Heap buffer overflow', 'Write past a heap object', 'Corrupt neighbouring objects', 'Slammer 2003, EternalBlue 2017'],
    ['Out of bounds read', 'Read past an object', 'Leak secrets or pointers', 'Heartbleed 2014'],
    ['Use after free', 'Use memory after freeing it', 'Attacker controlled object used', 'Many browser exploits'],
    ['Double free', 'Free the same block twice', 'Allocator corruption', 'CVE-2019-11932, WhatsApp GIF bug'],
    ['Integer overflow', 'Arithmetic wraps around', 'Too small buffer, then overflow', 'Stagefright, Android 2015'],
    ['Format string', 'User text used as printf format', 'Read or write memory', 'Many Unix tools around 2000']])}
<h3>The neighbour is the problem</h3>
<p>If batter ran only into empty tins, that would be a pity and nothing more. It gets dangerous because of what is next to it. In a program there is a password next to a name, or a price, or the note that says what is to be done next. Whoever decides what is poured can decide what is in the neighbouring tin afterwards.</p>
<p>Two big companies have independently counted how many of their serious security gaps come from this family of mistakes. Both came to about 70 percent.</p>
{safe('Every program here models memory with Python lists and bytearrays, so nothing real is overflowed. To study real exploitation, use deliberately vulnerable binaries in a virtual machine, such as the exercises in pwn.college or picoCTF.')}
{src('Aleph One, Smashing the Stack for Fun and Profit, Phrack 49 (1996), Cowan et al., StackGuard: Automatic Adaptive Detection and Prevention of Buffer-Overflow Attacks (USENIX Security 1998), Shacham, Page, Pfaff, Goh, Modadugu and Boneh, On the Effectiveness of Address-Space Randomization (ACM CCS 2004), Shacham, The Geometry of Innocent Flesh on the Bone: Return-into-libc without Function Calls (ACM CCS 2007), Matt Miller, Trends, Challenges and Strategic Shifts in the Software Vulnerability Mitigation Landscape (BlueHat IL 2019), Chromium Project, Memory Safety (2020), Google Security Blog, Eliminating Memory Safety Vulnerabilities at the Source (2024), US ONCD, Back to the Building Blocks (2024), Linux kernel documentation on randomize_va_space and mmap_rnd_bits, The Rust Programming Language book.')}
''', kw=['memory safety', 'stack', 'heap', 'undefined behaviour', 'buffer overflow', 'use after free', 'double free', 'integer overflow', 'format string', 'Aleph One', 'Phrack', 'Morris worm', '70 percent', 'memory safe languages'])

K.lesson('overflow', 'Stack overflows, canaries, NX and return oriented programming', f'''
<h3>The slip of paper under the tray</h3>
<p>A cook is interrupted in the middle of a recipe: &ldquo;Could you quickly peel the potatoes?&rdquo; So that he knows how to go on afterwards, he puts a slip of paper next to him: &ldquo;After that, back to page 12, line 3.&rdquo; He peels, looks at the slip, and goes on there.</p>
<p>A program does this every time it calls a small helper program. Before it starts, it writes down where to go on. This slip lies in the memory, and right in front of it lies the space that the helper uses for its own things. The tins for the name are next to the slip.</p>
<p>You can guess what happens if somebody pours too much.</p>
{viz('cystack')}
<h3>Thirty two characters for sixteen places</h3>
<p>In the animation there are three areas: 16 tins for the input, then 8 for the seal, then the slip. With &ldquo;alice&rdquo; everything stays in the first area. With 20 characters it runs over the edge. With 32 the slip is reached, and now it says something else on it. The helper has finished, looks at the slip and goes where it says. It is no longer the page from the recipe.</p>
<h3>The wax seal</h3>
<p>Now switch the canary on. The name comes from the small birds that miners used to take along into the mine: if the bird fell silent, there was something in the air, and everybody ran. Here it is a random number between the tins and the slip. Whoever wants to pour as far as the slip has to go through the seal first. Before the cook looks at the slip, he looks at the seal. Broken? Then he does not read the slip at all. He stops everything.</p>
{run('stack_overflow')}
<h3>Four lines and a fifth</h3>
<p>The short name: comes back to the right place, with a seal and without. The long one without a seal goes to an address that somebody else chose. The long one with a seal: &ldquo;stack smashing detected&rdquo;, program aborted.</p>
<p>Now read the fifth line: &ldquo;refused, input longer than the 16 byte buffer&rdquo;. This is the only version in which nothing ran over. All the others are about noticing it in time. This one looks before pouring. If you take only one line out of this lesson, take this one.</p>
{fxs(fx('Overflow reaches the return address when', 'input length &gt; buffer size + canary size + saved frame pointer', 'Here 16 + 8 = 24 bytes, so bytes 24 to 31 land on the return address.', key=True),
     fx('Guessing a canary at once', 'P = 2<sup>&minus;56</sup>', 'A 64 bit canary with its low byte fixed at 0 (to stop string copies) has 56 random bits.', key=True),
     fx('Byte by byte canary leak (forking servers)', 'tries &le; 7 &times; 256 = 1792', 'If a child crash keeps the same canary, an attacker can guess one byte at a time, as in the 2014 BROP attack.'))}
{table(['Defence', 'Year', 'Stops', 'Bypassed by'], [
    ['Stack canary', '1998', 'Linear overwrite of the return address', 'Info leaks, overwriting other pointers, byte by byte guessing'],
    ['NX / DEP', '2003 to 2004', 'Running injected code on stack or heap', 'Return oriented programming'],
    ['ASLR', '2001 (PaX), 2005 (Linux), 2007 (Windows)', 'Jumping to known addresses', 'Info leaks, brute force with few bits'],
    ['Shadow stack (CET)', '2020', 'Corrupted return addresses', 'Attacks on forward edges, such as function pointers'],
    ['Safe functions', 'always', 'The bug itself', 'Nothing, if used everywhere: strncpy_s, snprintf, std::string']])}
<h3>Thirty years of ping pong</h3>
<p>The table tells a story. Row by row the one side invents a protection, and in the last column there is how the other side got past it. The seal can be read if another gap gives it away. Then the tins are marked &ldquo;Only for ingredients, instructions are not carried out from here&rdquo;. After that nobody brings their own instructions any more. They use scraps of the cook&rsquo;s own recipe book, in a different order.</p>
<p>Each of these protections is worth it. Each makes it more expensive, and many attackers give up. But in the last row in the column &ldquo;Bypassed by&rdquo; there is one word that is in no other row: &ldquo;Nothing&rdquo;.</p>
''', kw=['stack overflow', 'return address', 'strcpy', 'gets', 'shellcode', 'stack canary', 'StackGuard', 'fstack-protector', 'NX bit', 'DEP', 'return oriented programming', 'ROP', 'gadgets', 'Shacham', 'shadow stack', 'Intel CET', 'BROP'])

K.lesson('aslr', 'ASLR: randomness against exploits', f'''
<h3>The market that moves every night</h3>
<p>At a market the cheese stall is always in the same place, third row on the left. Anyone who has been there once finds it with their eyes shut. Now the market decides that all the stalls are given a new place each night by drawing lots. The regular customers have a map every morning. Whoever comes with last week&rsquo;s directions ends up at the fish.</p>
<p>The slip of paper from the last lesson has to contain an address. Somebody who wants to forge it must know where something lies. So the system puts everything in a new place each time a program starts. This is called ASLR.</p>
{viz('cyaslr')}
<h3>Searching with and without memory</h3>
<p>In the animation there are 16 places, and you do not know which one is right. If you guess wrong, the program crashes. But a lot depends on what happens then.</p>
<p>&ldquo;Same layout&rdquo;: the stall stays where it was. You go along the row, cross off, and after 16 attempts at the latest you have it, 8.5 on average. &ldquo;Fresh layout&rdquo;: after each wrong attempt lots are drawn again. What you have crossed off is worth nothing. On average it takes 16, and it can also be 50.</p>
{run('aslr_entropy')}
<h3>From 128 to 134 million</h3>
<p>It is the number of places that decides. With 256 it takes 128 attempts on average, a few seconds. With 65,536 it takes 32,768, and in 2004 some researchers needed less than four minutes for this. With 28 bits there are 134 million, and every attempt makes a program crash. Somebody ought to notice that.</p>
{fxs(fx('Expected guesses, same layout every time', 'E = (2<sup>n</sup> + 1) / 2', 'Each failure removes one candidate: sampling without replacement. 8 bits: 128.5 tries.', key=True),
     fx('Expected guesses, fresh layout every time', 'E = 2<sup>n</sup>', 'A geometric distribution with p = 2<sup>&minus;n</sup>. 8 bits: 256 tries.', key=True),
     fx('Chance within k tries', 'same layout: k / 2<sup>n</sup>,  fresh layout: 1 &minus; (1 &minus; 2<sup>&minus;n</sup>)<sup>k</sup>', '16 bits, 1000 tries: 0.0153 with the same layout.'))}
<p>The last sentence of the output is the weak spot. All the stalls move together, as if the whole market were pushed along by ten metres. If you know where a single one is today, you know all of them. That is why gaps through which something can only be read are so valuable. They give nothing away except one address, and that is enough.</p>
{deep('Where the bits go on 64 bit Linux', '<p>The kernel setting /proc/sys/kernel/randomize_va_space = 2 turns on full randomisation. The mmap base, where shared libraries go, gets mmap_rnd_bits of randomness, 28 by default on x86-64, and the stack and heap have their own random offsets. A position independent executable (PIE), the default in most distributions since around 2017, lets the main program move too. Kernel ASLR (KASLR) randomises the kernel itself, though side channels such as timing attacks on the CPU’s caches have repeatedly leaked its offset.</p>')}
''', kw=['ASLR', 'address space layout randomisation', 'entropy', 'brute force', 'PaX', 'PIE', 'KASLR', 'information leak', 'fork server', 'mmap_rnd_bits', 'geometric distribution'])

K.lesson('heap', 'Heap bugs: use after free, integer overflow and friends', f'''
<h3>The key to the holiday flat</h3>
<p>You rented a holiday flat for a week and have kept the key by mistake. The next week a family moves in. You go back once more, because you think you have left your sunglasses there, open the door and go to the drawer. In it there is somebody else&rsquo;s passport.</p>
<p>Nothing was broken open. The flat is the same, the drawer is the same, the key is genuine. Only the contents belong to somebody else.</p>
<p>This is what happens in memory if a program gives back a piece and still keeps the address. The piece is given to the next one. The old address still works.</p>
{viz('cyuaf')}
<h3>Four steps, three habits</h3>
<p>In the first version alice logs out, and her drawer is given back. Then mallory comes and gets the same drawer. The program looks into &ldquo;alice&rsquo;s drawer&rdquo; once more and reads there: administrator, yes. It was not alice who wrote that.</p>
<p>Then choose the second habit: whoever gives the flat back throws the key into the sea. If you look for it afterwards, you grasp at nothing, and the program crashes. That is unpleasant, and it is much better than a stranger&rsquo;s passport. In the third version the language does not even let you write a program in which a key is left over.</p>
{run('use_after_free')}
{fxs(fx('Unsigned wrap', 'result = (a &times; b) mod 2<sup>32</sup>', '0x40000001 &times; 4 = 2<sup>32</sup> + 4, which wraps to 4: a 4 byte buffer for 4 GB of data.', key=True),
     fx('Safe multiplication check', 'if b &ne; 0 and a &gt; (2<sup>32</sup> &minus; 1) / b: refuse', 'Check before multiplying. C23 adds ckd_mul, GCC and Clang have __builtin_mul_overflow.', key=True),
     fx('Two’s complement', 'signed(x) = x &minus; 2<sup>32</sup> if x &ge; 2<sup>31</sup>', '0xFFFFFFF0 is &minus;16 as signed and 4294967280 as unsigned.'))}
<h3>The mileage counter</h3>
<p>Old cars had a mileage counter with five digits. After 99,999 came 00,000. The car was not new. The counter had simply run out of digits.</p>
<p>Numbers in C also have a fixed number of digits. A program calculates: &ldquo;1,073,741,825 things of 4 bytes each, so I need...&rdquo;. The result has one digit too many, the front one falls off, and what is left is 4.</p>
{run('integer_overflow')}
<p>Look at the second line. Space was ordered for 4 bytes, and more than 4 billion are being written into it. That is the batter again, only this time nobody poured carelessly. The mistake was in the shopping list. The safe version in the third line does the sum the other way round first and says: &ldquo;That does not fit.&rdquo;</p>
<p>The last two lines are the same trick with a minus sign. A length that looks like −16 passes the question &ldquo;Is it more than 1024?&rdquo; with flying colours. Read without a minus sign, the same row of digits is over four billion.</p>
''', kw=['heap', 'malloc', 'free', 'use after free', 'dangling pointer', 'double free', 'integer overflow', 'wraparound', 'signedness', 'Stagefright', 'memory tagging', 'Arm MTE', 'hardened allocator'])

K.lesson('defences', 'Finding and stopping memory bugs', f'''
<h3>Crash tests, belts and a different kind of car</h3>
<p>With cars there have been three ways of making accidents less bad. One tests: drive into a wall on purpose and look at what breaks. One builds in belts and airbags for the case that it happens. And one builds a car that brakes by itself.</p>
<p>With memory it is the same, and you should not mix up the three.</p>
{table(['Tool or feature', 'Kind', 'What it does'], [
    ['AddressSanitizer (ASan)', 'Testing', 'Detects out of bounds and use after free at runtime in test builds'],
    ['UndefinedBehaviorSanitizer', 'Testing', 'Detects integer overflow, bad shifts and other undefined behaviour'],
    ['AFL, libFuzzer, OSS-Fuzz', 'Testing', 'Coverage guided fuzzing with millions of generated inputs'],
    ['Stack canaries, NX, ASLR, PIE', 'Mitigation', 'Raise the cost of turning a bug into an exploit'],
    ['CFI, Intel CET, Arm PAC', 'Mitigation', 'Protect return addresses and indirect calls'],
    ['Arm MTE', 'Hardware', 'Tags memory and pointers, catches mismatches'],
    ['CHERI capabilities', 'Hardware', 'Pointers that carry bounds and permissions'],
    ['Rust, Go, Java, Swift, Python', 'Language', 'Remove the bug classes for new code']])}
<h3>Find, soften, make impossible</h3>
<p>The first three rows find mistakes. A tool puts a freshly painted strip around each tin, and whoever touches it gets caught with paint on their fingers. This makes the program about twice as slow, so it is done in testing and not at the customer&rsquo;s.</p>
<p>The next ones soften the blow. The mistake is still there, but it leads to a crash and no longer to a takeover.</p>
<p>The last row takes the mistake away. In Rust, Java, Go or Python there is an edge around every tin that you cannot pour over. In 2024 Google published figures on this. They had not rewritten the old code. They had only written the new code in a safe language. The share of memory gaps in Android fell from 76 percent to 24 within six years. Old mistakes are found over time, and no new ones were added.</p>
{steps('A modern plan for an old C or C++ code base', [
    'Turn on every compiler hardening flag: -fstack-protector-strong, -D_FORTIFY_SOURCE=3, PIE, RELRO, CET where available.',
    'Run tests and fuzzers under AddressSanitizer and UndefinedBehaviorSanitizer in continuous integration.',
    'Replace unsafe functions (gets, strcpy, sprintf) and raw arrays with bounded alternatives.',
    'Write new components in a memory safe language and connect them through narrow interfaces.',
    'Rewrite the riskiest parts first: parsers of untrusted input such as image, font and network code.'])}
<h3>Why the last step begins with pictures</h3>
<p>&ldquo;First the parsers of untrusted input.&rdquo; If you have an old house and can replace only three windows this year, you take those towards the street. In a program the street is everywhere where something comes in from outside and has to be read: pictures, fonts, messages. It is no coincidence that several of the most famous gaps in phones were in the display of a picture.</p>
''', kw=['AddressSanitizer', 'sanitizers', 'fuzzing', 'AFL', 'libFuzzer', 'OSS-Fuzz', 'CFI', 'pointer authentication', 'CHERI', 'Morello', 'Rust', 'borrow checker', 'FORTIFY_SOURCE', 'hardening flags'])

K.lesson('versus', 'Languages and memory safety compared', f'''
<h3>The knife and the food processor</h3>
<p>A good cook is faster with a knife than you with your food processor, and he hardly ever cuts himself. The food processor only starts when the lid is closed. That is sometimes a nuisance. And in a kitchen with a thousand cooks who work for ten years, the difference between &ldquo;hardly ever&rdquo; and &ldquo;cannot happen&rdquo; is a very big one.</p>
{versus('What each language guarantees', ['', 'C', 'C++ (modern)', 'Rust', 'Go, Java, C#', 'Python'], [
    ['Bounds checks', 'No', 'Optional (at(), spans)', 'Yes, by default', 'Yes', 'Yes'],
    ['Use after free possible', 'Yes', 'Yes, fewer with smart pointers', 'No, outside unsafe blocks', 'No, garbage collected', 'No'],
    ['Integer overflow', 'Silent wrap or undefined', 'Silent wrap or undefined', 'Panics in debug, wraps explicitly in release', 'Wraps (Go, Java), checked option in C#', 'Never, integers grow'],
    ['Speed', 'Fastest', 'Fastest', 'Close to C', 'Fast, GC pauses', 'Slower'],
    ['Typical use', 'Kernels, embedded', 'Browsers, games', 'New systems code', 'Servers, apps', 'Scripts, ML, tools']],
    'Write new systems code in Rust or another safe language where you can, harden and fuzz the C and C++ you must keep, and remember that safe languages still have logic bugs, injection and unsafe escape hatches.')}
<h3>What the table does not say</h3>
<p>In the last sentence it does say that safe languages have mistakes too. The music school from the chapter on websites would have sent the wrong invoice in every one of these languages. Only one family of mistakes disappears. But it is the biggest one.</p>
''', kw=['comparison', 'C', 'C++', 'Rust', 'Go', 'Java', 'Python', 'unsafe', 'smart pointers'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>The potter</h3>
<p>In the beginning the bowl tips over. Then it stands, but it leaks. After years the potter feels with his thumb where the wall is too thin, before it goes into the kiln. And somebody at the clay works is thinking about a mixture that cannot crack in the first place.</p>
{ladder(
    '<p>Install updates promptly, because many of them fix memory bugs that could let a web page or file take over your device.</p>',
    '<p>Stack and heap layout, buffer overflows, canaries, NX, ASLR maths, use after free, integer overflow, and why Rust removes these classes.</p>',
    '<p>Compiler hardening flags, ASan and UBSan in CI, coverage guided fuzzing with AFL++ or libFuzzer, binary analysis with Ghidra, and migration plans to memory safe languages.</p>',
    '<p>Exploit development against modern mitigations in CTFs, heap exploitation techniques, control flow integrity design, CHERI and MTE, and formal proofs of safety such as RustBelt.</p>')}
{grow('Explain why updates fix memory bugs.',
      'Model overflows and compute mitigation odds.',
      'Harden, fuzz and migrate real code.')}
<p>The first rung costs nothing. If there is a line &ldquo;memory corruption&rdquo; in the notes on an update, you now know what it means, and that you should not wait until the weekend.</p>
''', kw=['beginner', 'expert', 'CTF', 'exploit development', 'AFL++', 'RustBelt'])

K.lesson('recap', 'Chapter summary', f'''
<h3>A second example: the fruit scales in Sion</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the Rhône valley in Switzerland a cooperative weighs apples and pears. The growers drive onto the scales with their trailers, a small device shows the weight, and at the end of the day it prints a list according to which they are paid. The device is from 1996, and the program in it is written in C.</p>
<p>In a record year Céline, who does the accounts, notices something odd. The grower Dubois delivered all day, and on his list it says 46.4 kilos. She looks at the slips: 6600 kilos altogether. Her colleague Matthieu, who is studying computing in the evenings, does the sum. The device counts in steps of 100 grams, so 66,000 steps. It has 16 bits for this number, and that goes up to 65,535. Then the mileage counter jumps to zero. 66,000 − 65,536 = 464. 46.4 kilos.</p>
<p>In 28 years nobody had ever delivered more than six and a half tonnes on one day.</p>
<p>While he is at it, he looks for other oddities. There is a grower called Zimmermann-Favre, and for her the price per kilo is wrong every year and is corrected by hand. &ldquo;It has always been like that,&rdquo; says Céline. There are 12 places for the name. The next tins contain the price. Her name has 16 letters and pours over the edge every year. The last letters become a price, and one that no fruit in the world has.</p>
<p>Nobody did any harm on purpose. But Matthieu says: &ldquo;If a name can change the price, then somebody could choose a name.&rdquo; The manufacturer no longer exists. They set up a small computer next to the scales that only takes over the raw number and does the sums itself, in a language that has edges. The old device may go on weighing. That it can do.</p>
<p>Mrs Zimmermann-Favre gets the correct price for the first time without having to ring up. She asks whether something is broken.</p>
<h3>A wrong belief: &ldquo;A good programmer does not make mistakes like that&rdquo;</h3>
<p>This sentence has been said for forty years. Good people did work on the programs with the 70 percent, with reviews, rules and tools. A pilot does not make many mistakes either, and still the lever for the landing gear has the shape of a wheel, so that he does not confuse it with another one in the dark.</p>
<p>One person can be careful for one evening. A million lines over ten years, changed by two hundred people, is a different matter. The question is not whether somebody will ever pour too much. The question is whether the tin has an edge.</p>
<h3>What you should take with you</h3>
<ul><li>In C nobody stops you at the edge of the tin. What counts is what is lying next to it.</li><li>The slip that says where to go on is lying in the same memory as the input. The seal in between notices it if somebody pours over it.</li><li>Moving everything at random helps if there are many places and one is not allowed to go on guessing for ever.</li><li>After giving back the flat, throw away the key.</li><li>Numbers have a last digit. Do the sum before you order the space.</li><li>Finding, softening and making impossible are three things. The last one is called: a language with edges.</li></ul>
<p>Something for today: look at what version of the system your phone, your television and your router are running, and when the last update came. Devices that have not had one for three years contain, according to everything you have read here, open tins. Think about whether the oldest of them still needs to be on the internet.</p>
{recap([
    '<b>Why</b>: C and C++ trust pointers, so bounds and lifetime mistakes become exploits. About 70% of serious bugs at Microsoft and in Chromium are memory safety bugs.',
    '<b>Stack overflow</b>: a long copy overwrites the return address. Canaries (1998), NX (2003 to 2004), then ROP (2007), then shadow stacks (2020).',
    '<b>ASLR</b>: random addresses. Same layout: (2<sup>n</sup> + 1)/2 guesses, fresh layout: 2<sup>n</sup>. 8 bits is weak, 28 bits strong. One pointer leak defeats it.',
    '<b>Heap bugs</b>: use after free, double free, integer overflow (mod 2<sup>32</sup> wrap), signedness. Check before arithmetic. MTE, hardened allocators.',
    '<b>Finding bugs</b>: AddressSanitizer, fuzzers such as AFL and OSS-Fuzz. Hardening flags. CHERI and Morello.',
    '<b>Safe languages</b>: Rust, Go, Java, Swift, Python remove the classes. Android memory bugs fell from 76% (2019) to 24% (2024).'],
    'Next, Application Security 2.2: building security into development, with threat modelling, code scanning and fuzzing.')}
{files('Three tasks: a safe 32 bit multiply, the expected ASLR guesses, and a bounded copy.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is a buffer overflow?', ['A full hard disk', 'Writing more data into a buffer than it can hold, overwriting nearby memory', 'Too many network packets', 'A slow program'], 1, 'Past the end.', 'In C nothing stops it.')
K.quiz('e', 'Why are most memory safety bugs found in C and C++ code?', ['These languages are old', 'They do not check bounds or object lifetimes automatically', 'They are compiled', 'They run on servers'], 1, 'No checks.', 'Safe languages check or prevent these errors.')
K.quiz('e', 'About what share of serious security bugs did Microsoft and Chromium report as memory safety bugs?', ['7%', '70%', '30%', '99%'], 1, 'Seventy.', 'Microsoft 2019, Chromium 2020.')
K.quiz('e', 'What does a stack canary do?', ['Encrypts the stack', 'Puts a random value before the return address and checks it before returning', 'Speeds up calls', 'Logs errors'], 1, 'Tripwire.', 'An overflow must change it to reach the return address.')
K.quiz('m', 'Why did NX (non executable memory) lead to return oriented programming?', ['NX made programs slow', 'Injected code could no longer run, so attackers reused short pieces of existing code', 'NX disabled ASLR', 'ROP is older'], 1, 'Code reuse.', 'Shacham showed ROP is Turing complete in 2007.')
K.quiz('m', 'A forking server keeps the same layout for every child. With 8 bits of ASLR, the expected number of guesses is', ['8', '128.5', '256', '65536'], 1, '(2<sup>n</sup> + 1)/2.', 'Each crash rules out one offset.')
K.quiz('m', 'What defeats ASLR completely?', ['A faster CPU', 'An information leak that reveals one pointer', 'A longer password', 'A firewall'], 1, 'Leak.', 'One address gives away the random offset.')
K.quiz('m', 'In use after free, why does the attacker allocate a new object of the same size?', ['To save memory', 'So the allocator reuses the freed block and the old pointer reads attacker data', 'To crash the program', 'To free more memory'], 1, 'Reuse.', 'Allocators often reuse the most recently freed block.')
K.quiz('m', 'In 32 bit unsigned arithmetic, 0x40000001 &times; 4 equals', ['4294967300', '4', '0', '1073741825'], 1, 'Wraps.', '2<sup>32</sup> + 4 mod 2<sup>32</sup> = 4.')
K.quiz('h', 'Why does a stack canary on x86-64 Linux have its lowest byte set to zero?', ['For speed', 'String functions stop at a zero byte, so a string overflow cannot copy past it to rewrite the canary', 'It is a bug', 'To mark the stack'], 1, 'Terminator.', 'It leaves 56 random bits.')
K.quiz('h', 'What does AddressSanitizer do?', ['Encrypts memory', 'Adds poisoned zones around allocations in test builds and stops at the first bad access', 'Removes bugs automatically', 'Replaces malloc in production'], 1, 'Detects.', 'About 2x slowdown, so used in testing and fuzzing.')
K.quiz('h', 'How does Rust prevent use after free without a garbage collector?', ['Runtime checks on every pointer', 'Ownership and lifetimes checked at compile time', 'It never frees memory', 'It uses reference counting only'], 1, 'Borrow checker.', 'Code that would use a dropped value does not compile.')
K.quiz('h', 'An Intel CET shadow stack protects', ['Function pointers', 'Return addresses, by keeping a protected second copy', 'Heap objects', 'Disk files'], 1, 'Backward edges.', 'Forward edges need other CFI checks.')
K.quiz('x', 'In the style of a Stanford CS 155 question: an attacker can brute force a forking server whose canary stays the same in every child. How many tries at most to learn a 7 random byte canary byte by byte?', ['2<sup>56</sup>', '7 &times; 256 = 1792', '256', '56'], 1, 'One byte at a time.', 'A crash or no crash reveals whether each byte guess was right, as in BROP (2014).')
K.quiz('x', 'In the style of an IIT Bombay CS 745 exam: which pair of bugs does a modern browser exploit usually chain?', ['Two XSS bugs', 'An information leak to defeat ASLR, then a memory corruption to take control', 'SQL injection and CSRF', 'Two phishing emails'], 1, 'Leak, then control.', 'Then often a sandbox escape as a third step.')

K.calc('e', 'Buffer 16 bytes, canary 8 bytes, return address 8 bytes. How many input bytes fully overwrite the return address?', '32', 'Add them.', ['16 bytes fill the buffer.', '8 more cover the canary.', eq('16 + 8 + 8 = 32')], check=32)
K.calc('e', 'How many possible offsets does 8 bits of ASLR give?', '256', '2<sup>8</sup>.', ['n = 8 bits.', 'Each bit doubles the count.', eq('256')], check=256)
K.calc('e', 'What is (0x40000001 &times; 4) mod 2<sup>32</sup>?', '4', 'Wrap.', ['0x40000001 &times; 4 = 0x100000004.', 'Drop the bit above 32.', eq('4')], check=(0x40000001 * 4) % 2 ** 32)
K.calc('m', 'Expected guesses for 16 bit ASLR when the layout stays the same?', '32768.5', '(2<sup>n</sup> + 1)/2.', ['2<sup>16</sup> = 65536.', 'Add 1 and halve.', eq('32768.5')], check=32768.5)
K.calc('m', 'Expected guesses for 8 bit ASLR when every try gets a fresh layout?', '256', 'Geometric mean 1/p.', ['p = 1/256 per try.', 'Mean of a geometric distribution = 1/p.', eq('256')], check=256)
K.calc('m', 'Chance of winning within 1000 tries against 16 bit ASLR with the same layout? Round to 4 decimals.', '0.0153', 'k / 2<sup>n</sup>.', ['k = 1000.', '1000 / 65536.', eq('0.0153')], check=round(1000 / 2 ** 16, 4))
K.calc('m', 'Random bits in a 64 bit canary whose low byte is always 0?', '56', '64 &minus; 8.', ['64 bits in all.', '8 are fixed.', eq('56 bits')], check=56)
K.calc('m', 'Maximum tries to learn 7 canary bytes one at a time, 256 values each?', '1792', '7 &times; 256.', ['Each byte needs at most 256 guesses.', '7 bytes.', eq('1792')], check=1792)
K.calc('h', 'Chance of winning within 256 tries against 8 bit ASLR with fresh layouts each time? Round to 4 decimals.', '0.6328', '1 &minus; (255/256)<sup>256</sup>.', ['Miss chance per try 255/256.', '(255/256)<sup>256</sup> = 0.3672.', eq('1 &minus; 0.3672 = 0.6328')], check=round(1 - (255 / 256) ** 256, 4))
K.calc('h', 'What is 0xFFFFFFF0 as a signed 32 bit integer?', '-16', 'x &minus; 2<sup>32</sup>.', ['0xFFFFFFF0 = 4294967280.', 'It is &ge; 2<sup>31</sup>, so subtract 2<sup>32</sup>.', eq('&minus;16')], check=-16)
K.calc('h', 'Against 28 bit ASLR with the same layout, at 1000 tries per second, expected hours? Round to 2 decimals.', '37.28', '(2<sup>28</sup> + 1)/2 tries.', ['(2<sup>28</sup> + 1)/2 = 134217728.5.', 'Divide by 1000 per second: 134218 s.', eq('/ 3600 = 37.28 hours')], check=round((2 ** 28 + 1) / 2 / 1000 / 3600, 2))
K.calc('h', 'A 4 byte buffer receives 0x40000001 &times; 4 bytes. How many bytes land outside it?', '4294967296', 'Total minus 4.', ['Total = 4294967300 bytes.', 'Minus the 4 that fit.', eq('2<sup>32</sup> = 4294967296')], check=2 ** 32)
K.calc('x', 'Smallest whole n so that same layout brute force at 10<sup>4</sup> tries per second takes at least a year on average (1 year = 3.156 &times; 10<sup>7</sup> s)?', '40', 'Solve (2<sup>n</sup> + 1)/2 &ge; 3.156 &times; 10<sup>11</sup>.', ['2<sup>n</sup> &ge; 6.31 &times; 10<sup>11</sup>.', 'log<sub>2</sub>(6.31 &times; 10<sup>11</sup>) = 39.2.', eq('n = 40')], check=40)
K.calc('x', 'Android memory safety bugs fell from 76% to 24% of all its vulnerabilities. By how many percentage points?', '52', 'Subtract.', ['76 &minus; 24.', 'Percentage points, not percent.', eq('52 points, a fall of about 68% in relative terms')], check=52)

K.assign('mul32', 'e', 'A safe 32 bit multiply',
         '<p>Write <code>mul32(a, b)</code> for non negative integers. Return a &times; b if it fits in an unsigned 32 bit integer (at most 2<sup>32</sup> &minus; 1), and return None if it would overflow. Check before multiplying, as you would in C.</p>',
         '''
def mul32(a, b):
    # your code here
    pass
''', [('mul32(1000, 4)', 4000), ('mul32(0x40000001, 4)', None), ('mul32(65535, 65537)', 4294967295), ('mul32(65536, 65536)', None), ('mul32(0, 999999999999)', 0)],
         '''
MAX = 2 ** 32 - 1

def mul32(a, b):
    if b != 0 and a > MAX // b:
        return None
    return a * b
''', 'Compare a with MAX // b instead of computing a * b first.', '<p>65535 &times; 65537 = 2<sup>32</sup> &minus; 1 exactly, the largest value that fits. In C the same check prevents the Stagefright style bug.</p>')
K.assign('aslr_expected', 'm', 'Expected ASLR guesses',
         '<p>Write <code>aslr_expected(bits, same_layout)</code>. With n random bits there are 2<sup>n</sup> offsets. If the layout stays the same after each crash, return (2<sup>n</sup> + 1) / 2. If every try gets a fresh layout, return 2<sup>n</sup>. Return a float.</p>',
         '''
def aslr_expected(bits, same_layout):
    # your code here
    pass
''', [('aslr_expected(8, True)', 128.5), ('aslr_expected(8, False)', 256.0), ('aslr_expected(16, True)', 32768.5), ('aslr_expected(1, False)', 2.0)],
         '''
def aslr_expected(bits, same_layout):
    n = 2 ** bits
    return (n + 1) / 2 if same_layout else float(n)
''', 'Without replacement the mean position is (n + 1) / 2, with replacement it is n.', '<p>Re-randomising roughly doubles the attacker’s work, but adding bits multiplies it, which is why 64 bit ASLR is the real fix.</p>')
K.assign('strlcpy', 'h', 'A bounded string copy',
         '<p>Write <code>strlcpy(dst_size, src)</code> that models the BSD function. It copies at most dst_size &minus; 1 characters of src (leaving room for the terminating zero byte) and returns <code>[copied, len(src)]</code>. If dst_size is 0, copy nothing. The caller detects truncation when the second value is at least dst_size.</p>',
         '''
def strlcpy(dst_size, src):
    # your code here
    pass
''', [('strlcpy(8, "alice")', ['alice', 5]), ('strlcpy(8, "AAAAAAAAAAAA")', ['AAAAAAA', 12]), ('strlcpy(1, "x")', ['', 1]), ('strlcpy(0, "x")', ['', 1]), ('strlcpy(6, "hello")', ['hello', 5])],
         '''
def strlcpy(dst_size, src):
    if dst_size == 0:
        return ["", len(src)]
    return [src[:dst_size - 1], len(src)]
''', 'Slice to dst_size - 1 and always report the full source length.', '<p>Returning the source length lets callers write if (strlcpy(...) &gt;= size) to catch truncation, which plain strncpy does not make easy, and strncpy may also leave the result without a terminating zero.</p>')

K.must('Memory safety', 'In bounds, while alive, right type. C and C++ do not check. About 70% of serious bugs (Microsoft 2019, Chromium 2020). Morris 1988, Aleph One 1996.')
K.must('Stack overflow', 'Long copy overwrites the return address. Canary (StackGuard 1998, 56 random bits), NX/DEP (2003 to 2004), ROP (Shacham 2007), shadow stack (CET 2020).')
K.must('ASLR', 'Same layout: (2<sup>n</sup> + 1)/2 guesses. Fresh: 2<sup>n</sup>. 32 bit 8 bits, 64 bit 28 bits. Shacham 2004: 16 bits in about 216 s. Leaks defeat it.')
K.must('Heap bugs', 'Use after free (reuse of freed block), double free, integer overflow mod 2<sup>32</sup>, signedness. Check before multiply. Stagefright 2015. MTE.')
K.must('Finding bugs', 'ASan, UBSan, coverage guided fuzzing (AFL 2013, libFuzzer, OSS-Fuzz). Hardening flags: stack protector, FORTIFY_SOURCE, PIE, RELRO, CET.')
K.must('Safe languages', 'Rust ownership and borrow checker, Go, Java, Swift, Python. Android: 76% (2019) to 24% (2024). ONCD 2024 report. CHERI and Morello.')

T = K.topic(
    slug='cy-memsafe', topic='cy-memsafe', step=(2, 'Secure software and ethical hacking', 'cy-a2', 'Memory safety bugs and their defences, building security into development, the ethical hacking method and the human side of attacks.', 'Advanced'),
    title='Memory safety: overflows, ASLR, use after free and Rust', short='Memory safety', badge='2.1', minutes=80,
    lead='Why bugs in C and C++ turn into takeovers and how defenders fight back: stack frames and buffer overflows byte by byte, stack canaries, NX and return oriented programming, the probability maths of ASLR brute force, use after free, double free and integer overflow on the heap, sanitisers and fuzzing, and how Rust and other memory safe languages remove whole bug classes.',
    desc='memory safety, buffer overflow, stack overflow, return address, shellcode, stack canary, StackGuard, NX bit, DEP, return oriented programming, ROP, ASLR, PIE, KASLR, brute force, information leak, heap, use after free, dangling pointer, double free, integer overflow, signedness, Stagefright, format string, AddressSanitizer, fuzzing, AFL, libFuzzer, OSS-Fuzz, control flow integrity, Intel CET, shadow stack, Arm MTE, CHERI, Rust, borrow checker, memory safe languages, Aleph One, Morris worm',
    summary='Stack overflows and canaries, NX and ROP, ASLR brute force maths, heap bugs and integer overflow, sanitisers, fuzzing and Rust.',
    keywords=['buffer overflow', 'stack canary', 'NX', 'ROP', 'ASLR', 'use after free', 'integer overflow', 'AddressSanitizer', 'fuzzing', 'Rust'],
    recap='<p>Memory bugs are the largest source of serious vulnerabilities. Layer mitigations so bugs are hard to exploit, fuzz with sanitisers to find them, and write new code in memory safe languages so they cannot exist.</p>',
    added='2026-11-15')
