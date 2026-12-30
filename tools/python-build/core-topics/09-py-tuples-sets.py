# Core Python 3.3: tuples and sets. Follows PCEP-30-02 section 3.2 (tuples: indexing, slicing, building, immutability,
# tuples vs lists: similarities and differences, lists inside tuples and tuples inside lists) and adds sets, which
# PCAP-31-03 expects, checked against the Python 3.14 tutorial sections 5.3 and 5.4 and the library reference
# section "Set Types: set, frozenset".
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items

chapter('py-tuples-sets')
K = Kit()

K.code('tuple', r'''
point = (3, 7)
colours = ("red", "green", "blue")
one = (5,)            # a tuple with one item needs the comma
not_tuple = (5)       # just the number 5 in brackets
empty = ()
packed = 1, 2, 3      # brackets are optional: the commas make the tuple
print(point, colours, one, not_tuple, empty, packed)
print(type(one), type(not_tuple))
print(colours[0], colours[-1], colours[1:])
print(len(colours), "green" in colours, colours.index("blue"), (1, 2, 1).count(1))
print((1, 2) + (3,), (0,) * 4)
''')

K.code('tupimm', r'''
days = ("Mon", "Tue", "Wed")
try:
    days[0] = "Sun"
except TypeError as err:
    print("TypeError:", err)

# A tuple cannot change, but a list inside it can
record = ("Asha", [80, 90])
record[1].append(75)
print(record)

days = days + ("Thu",)     # this builds a new tuple and moves the name
print(days)
''')

K.code('unpack', r'''
def min_max(numbers):
    return min(numbers), max(numbers)     # returns one tuple

low, high = min_max([4, 9, 1, 7])         # unpack it into two names
print(low, high)

students = [("Asha", 88), ("Ravi", 72), ("Meera", 95)]
for name, score in students:              # unpack in the loop
    print(name, score)

best = max(students, key=lambda pair: pair[1])
print("best:", best)
print(sorted(students, key=lambda pair: pair[1], reverse=True))

a, b = 1, 2
a, b = b, a        # swap: the right side is packed into a tuple first
print(a, b)
''')

K.code('tupkey', r'''
# Tuples can be dict keys and set items, lists cannot
distance = {("Delhi", "Agra"): 233, ("Mumbai", "Pune"): 149}
print(distance[("Delhi", "Agra")])

seen = {(0, 0), (1, 2)}
print((1, 2) in seen)

try:
    bad = {[1, 2]: "x"}
except TypeError as err:
    print("TypeError:", err)

print(hash((1, 2)) == hash((1, 2)))
''')

K.code('named', r'''
from collections import namedtuple

Point = namedtuple("Point", ["x", "y"])
p = Point(3, 4)
print(p, p.x, p.y, p[0])
print((p.x ** 2 + p.y ** 2) ** 0.5)
x, y = p                # still a tuple, so it unpacks
print(x + y)
print(p._replace(x=10)) # a new tuple, p is unchanged
''')

K.code('set', r'''
langs = {"python", "java", "python", "go"}
print(langs, len(langs))        # the repeat is gone, order is not fixed

empty = set()                   # {} would make an empty dict
print(type(empty), type({}))

nums = set([3, 1, 3, 2, 1])
print(nums)
print(set("banana"))

langs.add("rust")
langs.discard("cobol")          # no error if missing
langs.remove("java")            # KeyError if missing
print(sorted(langs))
print("go" in langs)
''')

K.code('setops', r'''
python_class = {"Asha", "Ravi", "Meera", "John"}
java_class = {"Ravi", "John", "Sara"}

print(python_class | java_class)      # union: in either class
print(python_class & java_class)      # intersection: in both
print(python_class - java_class)      # difference: only Python
print(python_class ^ java_class)      # symmetric difference: in exactly one

print({"Ravi", "John"} <= java_class)            # subset
print(python_class >= {"Asha"})                  # superset
print(python_class.isdisjoint({"Zara", "Leo"}))  # nothing in common
print(python_class.union(["Leo"]))               # the methods take any iterable
''')

K.code('dedupe', r'''
orders = ["tea", "coffee", "tea", "juice", "coffee", "tea"]

print(len(set(orders)), "different drinks")
print(sorted(set(orders)))

# set() loses the order. dict.fromkeys keeps the first time each item appears
print(list(dict.fromkeys(orders)))

# The same with a loop and a set of seen items
unique = []
seen = set()
for item in orders:
    if item not in seen:
        seen.add(item)
        unique.append(item)
print(unique)
''')

K.code('speed', r'''
import time

big_list = list(range(1_000_000))
big_set = set(big_list)

start = time.perf_counter()
for _ in range(20):
    999_999 in big_list
list_time = time.perf_counter() - start

start = time.perf_counter()
for _ in range(20):
    999_999 in big_set
set_time = time.perf_counter() - start

print("the list search is more than 100 times slower:", list_time > 100 * set_time)
''')

K.code('frozen', r'''
vowels = frozenset("aeiou")
print(vowels, "e" in vowels)
try:
    vowels.add("y")
except AttributeError as err:
    print("AttributeError:", err)

groups = {frozenset({"a", "b"}), frozenset({"b", "a"})}   # equal sets, so one item
print(len(groups))
squares = {n * n for n in range(-3, 4)}                   # a set comprehension
print(sorted(squares))
''')

K.lesson('idea', 'Two new collections: tuples and sets', f'''
<h3>The birth certificate and the bowl of keys</h3>
<p>Two things lie in the hallway of a flat. One is a birth certificate: name, date, place, in this order, stamped and signed. Nobody adds a line to it. If it changed every now and then, it would be worthless. The other is a bowl into which everybody throws their keys. Nobody asks which key lies on top. One only asks: is mine in there?</p>
<p>Lists are good for things that change and have an order. But the birth certificate needs less freedom than a list, and the bowl does not need any order. Python has something of its own for both. The certificate is a tuple. The bowl is a set.</p>
{src('Python 3.14 tutorial sections 5.3 and 5.4, the library reference section on set and frozenset, and PCEP-30-02 section 3.2.')}
{wwh('A <b>tuple</b> is an ordered sequence like a list, written with round brackets, that can never change. A <b>set</b> is a collection with no order and no repeats, written with curly brackets.',
     'A list is great for data that changes. But some data should not change (a date, a point on a map, a row from a database), and sometimes you only care whether something is present, not where. Tuples protect fixed data. Sets remove repeats and answer "is it in here?" almost instantly.',
     'A tuple is a fixed array of references, so it is a little smaller and faster than a list and can be used as a dict key. A set is a hash table (like a dict without values), so adding, removing and the in test take O(1) on average.')}
{scene('a train seat and a guest list', '<p>Your train seat is (coach "B2", seat 34). That pair must not change after booking: it is a tuple. A wedding guest list written by two families has many names twice. Turn both lists into sets, take the union, and every guest appears once. To find the guests both families invited, take the intersection.</p>')}
<h3>Why giving something up can be an advantage</h3>
<p>It sounds strange to learn a container that can do less than a list. But every restriction is also a promise. Whoever receives a tuple knows that nobody will change it behind their back. Whoever has a set knows that nothing occurs in it twice. A lock on a door restricts too, and people pay money for it.</p>
''', kw=['tuple', 'set', 'immutable', 'unique', 'hash table'])

K.lesson('tuple', 'Making and using tuples', f'''
<h3>Coordinates on a treasure map</h3>
<p>On a treasure map it says: 3 steps east, 7 steps north. These two numbers belong together. One alone is useless, swapped round they lead to the wrong tree, and a third one makes no sense. That is a typical tuple: few values, fixed places, each place with a meaning of its own.</p>
{run('tuple')}
<p>Much here is known from lists. The counting begins at 0, a section can be cut out, <code>len</code> and <code>in</code> work as usual.</p>
<p>Two lines deserve attention. <code>(5,)</code> has a comma that looks forgotten. <code>(5)</code> does not. The second line of the output shows the difference: the first is a tuple, the second simply the number 5. Round brackets are already used in calculations, so Python cannot tell from them alone what you mean. It is the comma that makes the tuple. That is also why <code>packed = 1, 2, 3</code> works, without any brackets.</p>
{note('The comma makes a tuple, not the brackets. (5) is the number 5. (5,) is a tuple with one item. This is a favourite exam trick.', 'exam')}
{table(['You can', 'Example'], [
    ['Index and slice', 't[0], t[-1], t[1:]'],
    ['Join and repeat', '(1, 2) + (3,), (0,) * 4'],
    ['Search', 'x in t, t.index(x), t.count(x)'],
    ['Loop and unpack', 'for a, b in pairs, x, y = point'],
    ['Not: append, remove, sort, item assignment', 'Use sorted(t) to get a sorted list']])}
<p>A tuple has only two methods, <code>index</code> and <code>count</code>. Everything that would change it is missing. You will not find an <code>append</code> that is refused. There simply is none.</p>
''', kw=['tuple', 'one item tuple', 'comma', 'tuple methods', 'count', 'index'])

K.lesson('tupimm', 'What "cannot change" means', f'''
<h3>The sealed cardboard box with a jar in it</h3>
<p>A box is taped up. On it is written: one book, one jar of biscuits. You cannot swap the book for another one. But the jar has a lid of its own, and somebody can put in more biscuits. The box still contains exactly the same two objects, one book and one jar.</p>
{run('tupimm')}
<p>The first attempt, to replace Mon with Sun, is refused. Then a mark is added to the list that lies inside a tuple, and that succeeds. This seems like a contradiction, but it is none. The tuple only promises which objects lie in it. It promises nothing about whether these objects can change.</p>
<p>At the end <code>days</code> has four entries. Was a tuple changed after all? No. A new one was made, and the name was moved to it. It is the same as with texts: a new stone instead of the old one.</p>
{note('A tuple holds references. You cannot change which objects it holds, but if one of them is a list, that list can still change. Such a tuple is not hashable, so it cannot be a dict key.', 'warn')}
<h3>Why a tuple does not simply become a list</h3>
<p>You could take a list everywhere and just not change it. Many people do this at first, and it works. But code is read more often than it is written, and whoever reads it cannot see your good intentions. With a list everybody asks themselves: does somebody add something here later? With a tuple the question is settled.</p>
<p>It is the difference between a note in pencil and one in ink. Both can say the same thing. But ink tells the reader: this is finished, you can rely on it.</p>
<p>There is a second difference, in the meaning. In a list there are usually many of the same: ten names, a hundred temperatures. In a tuple there are different things that belong together: a name, an age and a town. In a list the third place means nothing special. In a tuple it does. If you ask yourself which one you need, this question helps more than any table.</p>
''', kw=['immutable', 'tuple with list', 'TypeError', 'new tuple'])

K.lesson('unpack', 'Packing, unpacking and returning many values', f'''
<h3>A tray with two cups</h3>
<p>You order tea and coffee at the counter. The waiter does not walk twice. He puts both on one tray. At the table you take both cups off, and each goes to the right person. The tray itself no longer interests anybody.</p>
<p>A function may hand back only one thing. But this one thing may be a tray.</p>
{run('unpack')}
<p><code>return min(numbers), max(numbers)</code> packs both into one tuple, because the comma makes the tuple. <code>low, high = ...</code> takes them off again. Whoever reads the line sees two results and does not even notice the tray.</p>
<p>In the loop it is the same. Each element of <code>students</code> is a pair, and <code>for name, score in students</code> takes the pair apart in every round. That is much easier to read than <code>student[0]</code> and <code>student[1]</code>.</p>
<h3>A small question with key</h3>
<p><code>max(students, key=lambda pair: pair[1])</code> means: find the largest, and as a measure take the second part of the pair. <code>lambda</code> is a tiny function without a name, and it gets a section of its own later. For now read it as &ldquo;for each pair, look at the part number 1&rdquo;. Without this information Python would compare the names, and Ravi would win because R comes last in the alphabet.</p>
{wwh('<b>Packing</b> puts several values into one tuple: t = 1, 2, 3. <b>Unpacking</b> takes them out into names: a, b, c = t.',
     'A function can return only one object. Returning a tuple lets it give back several results at once, and unpacking gives each result a clear name.',
     'Python evaluates the right side fully first, packs it into a tuple, then assigns each item to the names on the left in order. That is why a, b = b, a swaps safely.')}
''', kw=['packing', 'unpacking', 'return multiple values', 'swap', 'list of tuples', 'sort by key'])

K.lesson('tupkey', 'Tuples as keys, and named tuples', f'''
<h3>The street sign needs both names</h3>
<p>There are thousands of streets called Station Road. Only together with the town does the name become unique. &ldquo;Station Road, Leeds&rdquo; is an address. In the same way a pair of values can be a key, and for that you need a tuple.</p>
{run('tupkey')}
<p>The distance from Delhi to Agra is found under the pair of both towns. With a list instead of a tuple as a key, Python refuses. The reason is easy to understand. Imagine a filing cabinet in which the folders are sorted by their label. If somebody changes the label while the folder is in the drawer, nobody will ever find it again. That is why only those things may be keys that cannot change. The word in the error message, unhashable, means precisely that. In the chapter on dictionaries we will see how the filing works.</p>
<h3>Fields with names</h3>
<p>With <code>point[0]</code> one has to know that the first place means the direction east. With two fields this is all right. With seven nobody knows it any more after a week. A named tuple gives each place a name.</p>
{run('named')}
<p><code>p.x</code> and <code>p[0]</code> are the same number. The third line calculates the distance from the starting point, 3 squared plus 4 squared gives 25, and the root is 5. <code>_replace</code> looks like a change, but a new point is made and the old one stays.</p>
{note('A named tuple gives each position a name, so p.x is clearer than p[0]. For records with many fields or that need to change, use a dataclass (Advanced 1.3).', 'tip')}
''', kw=['hashable', 'dict key', 'namedtuple', 'collections', 'record'])

K.lesson('versus1', 'Tuple or list', f'''
<h3>Which one do I take</h3>
{versus('Tuple compared with list', ['', 'tuple', 'list'], [
    ['Brackets', '( )', '[ ]'],
    ['Can change', 'No', 'Yes'],
    ['Hashable (dict key, set item)', 'Yes, if every item is hashable', 'No'],
    ['Memory for (1, 2, 3)', '72 bytes on CPython 3.14', '88 bytes'],
    ['Methods', 'count, index', 'about 11, including append and sort'],
    ['Meaning', 'A fixed record: (name, age), (x, y)', 'Many items of the same kind that grows or shrinks']],
    'use a tuple when the size and the items should stay the same, and a list when you will add, remove or sort.')}
<p>A rule of thumb helps in nine out of ten cases. Are they many things of the same kind, and could it be more or fewer tomorrow? Then a list: all marks, all customers, all files. Are they a few things of different kinds that belong together in fixed places? Then a tuple: name and age, width and height, day and month and year.</p>
''', kw=['tuple vs list', 'memory', 'hashable', 'record'])

K.lesson('set', 'Making sets and changing them', f'''
<h3>The guest list at the door</h3>
<p>At the entrance to a party there is a list with names. The bouncer is not interested in who registered first. He wants to know one thing: is this name on it? And if somebody has registered twice, they still only get in once.</p>
{run('set')}
<p><code>"python"</code> was put in twice and appears only once, so the length is 3. The order in which the elements are printed may differ from run to run. That is not a mistake. A bowl has no first key.</p>
<p>The next line shows a trap. Two empty curly brackets make an empty dictionary and not an empty set. The dictionary was there first and got the short way of writing. For an empty set you have to write <code>set()</code>.</p>
<p><code>discard</code> and <code>remove</code> both remove something. The difference shows when the thing is not there. <code>discard</code> shrugs its shoulders, <code>remove</code> complains. Use <code>remove</code> when a missing element would be a sign of a mistake, and <code>discard</code> when you do not care.</p>
{table(['Method', 'Does', 'If the item is missing'], [
    ['add(x)', 'Adds x (nothing happens if it is already there)', ''],
    ['remove(x)', 'Removes x', 'KeyError'],
    ['discard(x)', 'Removes x', 'Nothing happens'],
    ['pop()', 'Removes and returns some item (you cannot choose which)', 'KeyError on an empty set'],
    ['update(items)', 'Adds every item of an iterable', ''],
    ['clear()', 'Empties the set', '']])}
{note('{} is an empty dict, not an empty set. Write set() for an empty set. Also, a set can only hold hashable items: numbers, strings, tuples of them, but not lists or other sets.', 'exam')}
''', kw=['set', 'set()', 'add', 'remove', 'discard', 'pop', 'empty set', 'hashable'])

K.lesson('setops', 'Union, intersection, difference', f'''
<h3>Two address books</h3>
<p>Ines and Bruno get married and put their address books together for the invitations. Four questions arise. Who should be invited altogether? Whom do both know? Whom does only Ines know, so that she has to introduce them? And who is known to exactly one of the two?</p>
<p>These four questions have names from mathematics, and Python has one sign for each of them.</p>
{viz('pyset')}
<p>Two circles overlap. What is in both lies in the middle. Choose the operations one after the other, and see which part lights up. With the difference it matters which side you begin with. What Ines knows and Bruno does not is something different from the reverse.</p>
{run('setops')}
<p>Union: five people, although 4 and 3 stood in the two sets. Ravi and John would have been counted twice. Intersection: those two. Difference: Asha and Meera attend only the Python class. The last kind: Asha, Meera and Sara, everybody who attends just one.</p>
<p>Further down the smaller-than sign does not ask about size but about containing. <code>{{"Ravi", "John"}} &lt;= java_class</code> means: are they all in there?</p>
{table(['Operator', 'Method', 'Means'], [
    ['A | B', 'A.union(B)', 'In A or B or both'],
    ['A &amp; B', 'A.intersection(B)', 'In both'],
    ['A &minus; B', 'A.difference(B)', 'In A but not in B'],
    ['A ^ B', 'A.symmetric_difference(B)', 'In exactly one of them'],
    ['A &lt;= B', 'A.issubset(B)', 'Every item of A is in B'],
    ['A &lt; B', '', 'Subset and not equal'],
    ['', 'A.isdisjoint(B)', 'No item in common']])}
{note('The operators need two sets. The methods accept any iterable, so A.union([1, 2]) works but A | [1, 2] raises TypeError.', 'exam')}
''', kw=['union', 'intersection', 'difference', 'symmetric difference', 'subset', 'superset', 'disjoint', 'Venn diagram'])

K.lesson('dedupe', 'Removing duplicates', f'''
<h3>The stamp collector&rsquo;s swap pile</h3>
<p>A collector tips a bag of stamps onto the table and wants to know how many different ones there are. He puts one of each kind into an album and the rest onto the swap pile.</p>
{run('dedupe')}
<p>Six orders, three different drinks. <code>set</code> throws out the repeats, but also forgets the order. If you want to keep the order in which things first appeared, <code>dict.fromkeys</code> is the trick, because a dictionary does not allow repeated keys and remembers the order.</p>
<p>The loop at the end does the same thing by hand. For each element it asks whether it has been seen. Two containers work hand in hand here: the list keeps the order, the set answers the question &ldquo;already seen?&rdquo; quickly. This pair will come up in countless tasks.</p>
{note('set(items) is the fastest way to remove repeats, but the order is lost. If order matters, use list(dict.fromkeys(items)), which keeps the first time each item appears.', 'tip')}
<h3>The order gets lost, and how you keep it</h3>
<p>If you turn a list into a set and back again, the duplicates are gone, and so is the order. With text it can even come out differently each time you start the program, because Python deliberately mixes the storage places of texts anew for every start. That surprises people, because in the first tests it often happened to be right.</p>
<p>If you need the order, there is a small trick: <code>list(dict.fromkeys(names))</code>. The keys of a dictionary are unique like in a set, but a dictionary remembers in which order they came. The first appearance counts, and later ones are left out. Imagine a guest book on the first page of which everyone may only sign once. The order of the signatures remains, and nobody is in it twice.</p>
<p>And when the order does not matter but the output is to look the same every time, for instance in a test, use <code>sorted(the_set)</code>. This gives you a list in a fixed order.</p>
''', kw=['remove duplicates', 'unique', 'dict.fromkeys', 'keep order', 'seen set'])

K.lesson('speed', 'Why sets are fast', f'''
<h3>The cloakroom without searching</h3>
<p>In a small theatre there is a cloakroom attendant with a peculiar system. You say your name, she works out a hook number from the letters, and she goes straight to this hook. She does not search. It takes her just as long with 50 coats as with 5,000.</p>
<p>That is how a set works. From the element a number is calculated, the hash, and this number says where it lies.</p>
{run('speed')}
<p>The list has a million numbers, and the one we are looking for is at the very end. For each question Python has to touch a million elements. The set touches about one. The program only checks whether it is more than a hundred times faster, and in truth it is usually many thousand times. The exact number depends on the computer, which is why only a yes or no is printed here.</p>
{wwh('A set stores each item in a table at a place worked out from the item hash, a number made from its value.',
     'To check x in a list, Python may have to look at every item. With a million items that is a million checks.',
     'To check x in a set, Python works out hash(x), jumps straight to that place in the table and looks at one or a few slots. The number of checks stays about the same for 10 items or 10 million items: O(1) on average. Core 3.4 shows the hash table step by step with the dict animation.')}
{versus('Checking membership', ['', 'x in list', 'x in set'], [
    ['Average time', 'O(n)', 'O(1)'],
    ['Keeps order and repeats', 'Yes', 'No'],
    ['Items must be', 'Anything', 'Hashable'],
    ['Extra memory', 'Less', 'More (the table has empty slots)']],
    'turn a list into a set once if you will check membership many times.')}
<h3>When it is worth the effort</h3>
<p>For a single question about ten elements it makes no difference, and making a set also takes time. It is worthwhile when you ask many times. A sentence to remember: if there is an <code>in</code> with a large list inside a loop, make a set out of the list before the loop. This one line has turned hours into seconds in many programs.</p>
''', kw=['hash', 'O(1) membership', 'performance', 'hash table', 'list vs set'])

K.lesson('frozen', 'frozenset and set comprehensions', f'''
<h3>The bowl under glass</h3>
<p>Sometimes one needs a set that nobody may change any more, for example the vowels of the alphabet, or a team whose members are fixed. For this there is <code>frozenset</code>, a bowl under a glass dome. You can look inside, but nothing goes in or out.</p>
{run('frozen')}
<p><code>add</code> does not exist here. Since a frozenset does not change, it may itself lie in another set. The two teams from a and b, and from b and a, are the same team, and therefore only one remains.</p>
<p>The last line builds a set in one go. From minus 3 to 3 that would be seven squares, but 9, 4 and 1 occur twice, and four are left.</p>
{note('A frozenset is a set that cannot change. Because it never changes it is hashable, so it can be a dict key or an item of another set.', 'tip')}
''', kw=['frozenset', 'set comprehension', 'hashable set', 'immutable set'])

K.lesson('maths', 'The maths of sets', f'''
<h3>The school trip and the double counting</h3>
<p>At a school 40 children learn Python and 30 learn Java. For the joint trip somebody orders a coach with 70 seats. Twelve seats stay empty. Twelve children learn both and were counted in both lists.</p>
{fxs(fx('Size of a union (inclusion and exclusion)', '|A &cup; B| = |A| + |B| &minus; |A &cap; B|', 'The middle part was counted twice, so take it away once.', key=True),
     fx('Three sets', '|A &cup; B &cup; C| = |A| + |B| + |C| &minus; |A &cap; B| &minus; |A &cap; C| &minus; |B &cap; C| + |A &cap; B &cap; C|', 'Add singles, take away pairs, add back the triple.'),
     fx('Symmetric difference', '|A &Delta; B| = |A| + |B| &minus; 2|A &cap; B|', 'A ^ B in Python.'),
     fx('Number of subsets (the power set)', '2<sup>n</sup>', 'Each item is in or out. {1, 2, 3} has 8 subsets.', key=True),
     fx("De Morgan's laws", 'not (A or B) = (not A) and (not B)', 'For sets inside a universe U: U &minus; (A &cup; B) = (U &minus; A) &cap; (U &minus; B).'))}
{steps('Worked example: students in at least one class', [
    '40 students take Python, 30 take Java and 12 take both.',
    'Use |A &cup; B| = |A| + |B| &minus; |A &cap; B|.',
    eq('40 + 30 &minus; 12 = 58 students'),
    'Students in exactly one class: 58 &minus; 12 = 46, which is |A ^ B|.'])}
<p>The idea behind the formula is simple: add everything together, and take away what you have counted twice. With three groups you take away the three overlaps, and then those who are in all three groups have been taken away once too often and have to be added again. Draw three circles on a piece of paper and it becomes clear at once.</p>
''', kw=['inclusion exclusion', 'power set', 'subsets', 'De Morgan', 'Venn diagram', 'set theory'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the bowl to the hash table</h3>
{ladder(
    '<p>A tuple is a list that cannot change. A set is a bag of unique items with no order.</p>',
    '<p>(5,) is a tuple, (5) is not. Tuples unpack and can be dict keys. Sets give union, intersection and difference, and set() is the empty set.</p>',
    '<p>Hashable means "has a hash that never changes", which needs an immutable value. Sets and dict keys need hashable items. Use a set to turn O(n) membership tests into O(1), and dict.fromkeys to remove repeats while keeping order.</p>',
    '<p>CPython sets use open addressing with a mix of linear and random probing and keep the table at most about 60 percent full. Set algebra is Boolean algebra: union is OR, intersection is AND, and the power set of an n item set has 2<sup>n</sup> members, which is why "try every subset" algorithms take exponential time.</p>')}
{grow('Make tuples and sets, unpack a tuple, and remove duplicates with set().',
      'Return several values, use tuples as keys, and solve problems with |, &amp;, &minus; and ^.',
      'Explain hashability, choose between list, tuple and set by their costs, and use inclusion and exclusion to count.')}
<h3>A second example: the seed swap in Todmorden</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Todmorden, a small town in the north of England, people meet in March to swap seeds. Priyanka looks after the lists. Each of the 60 participants writes down which kinds they bring and which they are looking for.</p>
<p>At first she wants to know how many different kinds there will be. Together the lists have 412 entries. She throws them all into one set, and there are 97. Tomatoes had been written down by almost everybody.</p>
<p>Then the actual question: who fits whom? For each person she has two sets, <code>offers</code> and <code>wants</code>. If Tom offers what Leah wants, then <code>tom.offers &amp; leah.wants</code> is not empty. She lets each pair be checked. With 60 people that is 1,770 pairs, and because the intersection of small sets is so quick, the result is there at once.</p>
<p>She notices something with the difference. <code>all_wants - all_offers</code> gives three kinds that somebody is looking for and nobody brings: quinoa, sweet cicely and a certain blue potato. She writes to the seed library and asks for these three. Without this line somebody would have gone home disappointed.</p>
<p>She keeps the pairs that swapped as tuples: <code>("Tom", "Leah", "blue bean")</code>. They go into a list, because swaps come one after another. Each swap by itself is a tuple, because once it has happened it does not change any more. And one day somebody asks: &ldquo;Did Tom and Leah swap with each other?&rdquo; The order does not matter here, Tom with Leah is the same as Leah with Tom. For that she uses <code>frozenset({{"Tom", "Leah"}})</code> as a key.</p>
<p>Four containers in one afternoon, and each one was chosen because of a question: does it change, does the order matter, may something occur twice.</p>
<h3>A wrong belief: a tuple cannot change</h3>
<p>&ldquo;A tuple is unchangeable&rdquo; is a sentence that everybody learns, and it is only half true. The tuple itself cannot get any other contents. But if there is a list in it, then somebody can put something into this list. The box is sealed, and yet the jar in it can be filled.</p>
<p>This has consequences. Such a tuple cannot be used as a key in a dictionary, because Python asks all the contents whether they are really fixed. The error says <code>unhashable type: 'list'</code>, and one searches for the list that one does not see at first. If something is to be fixed right down to the bottom, everything in it has to be fixed: tuples in tuples, texts, numbers, and <code>frozenset</code> instead of <code>set</code>.</p>
<h3>What you should take with you</h3>
<ul><li>A tuple is a small, fixed row. The comma makes it, not the bracket.</li><li>With tuples a function hands back several results at once.</li><li>Only what cannot change may be a key or lie in a set.</li><li>A set knows no order and no repeats. <code>set()</code> is the empty one, not <code>{{}}</code>.</li><li><code>|</code> everybody, <code>&amp;</code> both, <code>-</code> only the left one, <code>^</code> exactly one of the two.</li><li>For many <code>in</code> questions make a set of the list first.</li></ul>
<p>Something for today: write down five things that are in your bag and five that are in the bag of someone else. What is the intersection, and what is the difference in each direction?</p>
''', kw=['beginner', 'expert', 'hashable', 'open addressing', 'Boolean algebra'])

lc(217, 'Contains Duplicate', 'contains-duplicate', 'e', 'Seen set', 'Add each number to a set. If it is already there, you found a duplicate.', r'''
def contains_duplicate(nums):
    seen = set()
    for x in nums:
        if x in seen:
            return True
        seen.add(x)
    return False
''', [('contains_duplicate([1, 2, 3, 1])', True), ('contains_duplicate([1, 2, 3, 4])', False)])
lc(349, 'Intersection of Two Arrays', 'intersection-of-two-arrays', 'e', 'Set intersection', 'Turn both lists into sets and take the intersection.', r'''
def intersection(nums1, nums2):
    common = set(nums1) & set(nums2)
    return sorted(common)
''', [('intersection([1, 2, 2, 1], [2, 2])', [2]), ('intersection([4, 9, 5], [9, 4, 9, 8, 4])', [4, 9])])
lc(771, 'Jewels and Stones', 'jewels-and-stones', 'e', 'Set membership', 'Put the jewel letters in a set, then count the stones that are in it.', r'''
def num_jewels_in_stones(jewels, stones):
    jewel_set = set(jewels)
    count = 0
    for stone in stones:
        if stone in jewel_set:
            count = count + 1
    return count
''', [('num_jewels_in_stones("aA", "aAAbbbb")', 3), ('num_jewels_in_stones("z", "ZZ")', 0)])
lc(1832, 'Check if the Sentence Is Pangram', 'check-if-the-sentence-is-pangram', 'e', 'Set size', 'A pangram uses every letter a to z. The set of its letters has 26 items.', r'''
def check_if_pangram(sentence):
    return len(set(sentence)) == 26
''', [('check_if_pangram("thequickbrownfoxjumpsoverthelazydog")', True), ('check_if_pangram("leetcode")', False)])
lc(268, 'Missing Number', 'missing-number', 'e', 'Gauss sum', 'The numbers 0 to n add up to n(n + 1)/2. The missing one is that total minus the sum of the list.', r'''
def missing_number(nums):
    n = len(nums)
    expected = n * (n + 1) // 2
    return expected - sum(nums)
''', [('missing_number([3, 0, 1])', 2), ('missing_number([9, 6, 4, 2, 3, 5, 7, 0, 1])', 8), ('missing_number([0])', 1)])
lc(2215, 'Find the Difference of Two Arrays', 'find-the-difference-of-two-arrays', 'e', 'Set difference', 'A &minus; B and B &minus; A answer the two parts.', r'''
def find_difference(nums1, nums2):
    a = set(nums1)
    b = set(nums2)
    return [sorted(a - b), sorted(b - a)]
''', [('find_difference([1, 2, 3], [2, 4, 6])', [[1, 3], [4, 6]]), ('find_difference([1, 2, 3, 3], [1, 1, 2, 2])', [[3], []])])
lc(1436, 'Destination City', 'destination-city', 'e', 'Set difference', 'The destination is a city that appears as an end but never as a start.', r'''
def dest_city(paths):
    starts = set()
    ends = set()
    for start, end in paths:
        starts.add(start)
        ends.add(end)
    answer = ends - starts
    return answer.pop()
''', [('dest_city([["London", "New York"], ["New York", "Lima"], ["Lima", "Sao Paulo"]])', 'Sao Paulo'), ('dest_city([["A", "Z"]])', 'Z')])
lc(645, 'Set Mismatch', 'set-mismatch', 'e', 'Set and Gauss sum', 'The repeated number is sum(nums) &minus; sum(set(nums)). The missing number is n(n + 1)/2 &minus; sum(set(nums)).', r'''
def find_error_nums(nums):
    n = len(nums)
    unique_sum = sum(set(nums))
    repeated = sum(nums) - unique_sum
    missing = n * (n + 1) // 2 - unique_sum
    return [repeated, missing]
''', [('find_error_nums([1, 2, 2, 4])', [2, 3]), ('find_error_nums([1, 1])', [1, 2])])
lc(3, 'Longest Substring Without Repeating Characters', 'longest-substring-without-repeating-characters', 'm', 'Sliding window with a set', 'Grow the window on the right. While the new letter is already in the window, drop letters from the left.', r'''
def length_of_longest_substring(s):
    window = set()
    left = 0
    best = 0
    for right in range(len(s)):
        while s[right] in window:
            window.remove(s[left])
            left = left + 1
        window.add(s[right])
        if right - left + 1 > best:
            best = right - left + 1
    return best
''', [('length_of_longest_substring("abcabcbb")', 3), ('length_of_longest_substring("bbbbb")', 1), ('length_of_longest_substring("pwwkew")', 3), ('length_of_longest_substring("")', 0)])
lc(128, 'Longest Consecutive Sequence', 'longest-consecutive-sequence', 'm', 'Set, start only at the beginning of a run', 'Put all numbers in a set. Start counting only from x where x &minus; 1 is not in the set, so each run is walked once: O(n).', r'''
def longest_consecutive(nums):
    values = set(nums)
    best = 0
    for x in values:
        if x - 1 not in values:
            length = 1
            while x + length in values:
                length = length + 1
            if length > best:
                best = length
    return best
''', [('longest_consecutive([100, 4, 200, 1, 3, 2])', 4), ('longest_consecutive([0, 3, 7, 2, 5, 8, 4, 6, 0, 1])', 9), ('longest_consecutive([])', 0)])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'contains duplicate', 'intersection', 'pangram', 'missing number', 'sliding window', 'longest consecutive sequence'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'A <b>tuple</b> is an ordered sequence that cannot change. The comma makes it: (5,) is a tuple, (5) is an int.',
    'Tuples pack and unpack: return a, b gives a tuple, and x, y = point takes it apart.',
    'Tuples of hashable items can be dict keys and set items. Lists cannot.',
    'A <b>set</b> holds unique hashable items with no order. set() is empty, {} is a dict.',
    'add, remove (KeyError), discard (no error), pop (any item). | union, &amp; both, &minus; only in the first, ^ in exactly one.',
    'x in a set is O(1) on average, x in a list is O(n).',
    '|A &cup; B| = |A| + |B| &minus; |A &cap; B|, and a set of n items has 2<sup>n</sup> subsets.'],
    'Core 3.4 covers dictionaries: key and value pairs, every method, counting and grouping, and the hash table behind them.')}
{files('Three tasks: common friends of two people, the first repeated item, and all subsets of a small set.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is type((5,))?', ['int', 'tuple', 'list', 'set'], 1, 'The comma.', 'A trailing comma makes a one item tuple.')
K.quiz('e', 'What is type((5))?', ['int', 'tuple', 'list', 'set'], 0, 'Brackets only group.', '(5) is the number 5.')
K.quiz('e', 'What is len({1, 1, 2, 2, 3})?', ['5', '3', '2', '1'], 1, 'Repeats vanish.', 'The set is {1, 2, 3}.')
K.quiz('e', 'Which makes an empty set?', ['{}', 'set()', '[]', '()'], 1, '{} is something else.', '{} is an empty dict.')
K.quiz('m', 'What happens with t = (1, 2) then t.append(3)?', ['t is (1, 2, 3)', 'AttributeError', 'TypeError', 'Nothing'], 1, 'Tuples have no append.', "'tuple' object has no attribute 'append'.")
K.quiz('m', 'What is {1, 2, 3} - {2, 3, 4}?', ['{1}', '{4}', '{1, 4}', '{2, 3}'], 0, 'In the first, not the second.', 'Only 1 is in A and not in B.')
K.quiz('m', 'What is {1, 2, 3} ^ {2, 3, 4}?', ['{1}', '{1, 4}', '{2, 3}', '{1, 2, 3, 4}'], 1, 'In exactly one.', '1 is only in A, 4 is only in B.')
K.quiz('m', 'Which can be a set item?', ['[1, 2]', '{1, 2}', '(1, 2)', '{"a": 1}'], 2, 'Hashable only.', 'A tuple of ints is hashable. Lists, sets and dicts are not.')
K.quiz('m', 'What does s.discard(9) do when 9 is not in s?', ['KeyError', 'Nothing', 'Adds 9', 'Returns False and prints'], 1, 'Unlike remove.', 'discard never raises an error.')
K.quiz('h', 'What is t = (1, [2]) then t[1].append(3) then t?', ['TypeError', '(1, [2, 3])', '(1, [2])', '(1, 2, 3)'], 1, 'The list inside can change.', 'The tuple still holds the same list, which now has 3 in it.')
K.quiz('h', 'What is {1, 2} &lt; {1, 2}?', ['True', 'False', 'TypeError', '{1, 2}'], 1, 'Strict subset.', '&lt; needs a proper subset, so equal sets give False. &lt;= gives True.')
K.quiz('x', 'In the style of an MIT 6.042 (Mathematics for Computer Science) question: 100 people, 60 like tea, 50 like coffee, 15 like neither. How many like both?', ['10', '25', '35', '15'], 1, '|T &cup; C| = 85.', '60 + 50 &minus; 85 = 25.')
K.quiz('x', 'In the style of a Cambridge Part IA question: a, *b, c = (1, 2, 3, 4, 5). What is b?', ['(2, 3, 4)', '[2, 3, 4]', '[2, 3]', '2'], 1, 'Star unpacking gives a list.', 'Even from a tuple, the starred name always gets a list.')

K.calc('e', 'len((1, 2) + (3, 4, 5))?', '5', '2 + 3.', ['+ joins tuples.', '2 + 3 items.', eq('5')], check=len((1, 2) + (3, 4, 5)))
K.calc('e', 'len(set("mississippi"))?', '4', 'm, i, s, p.', ['Letters used: m, i, s, p.', 'Repeats vanish.', eq('4')], check=len(set('mississippi')))
K.calc('e', 'How many subsets does {a, b, c, d} have?', '16', '2<sup>n</sup>.', ['n = 4.', '2<sup>4</sup>.', eq('16')], check=2 ** 4)
K.calc('m', '|A &cup; B| when |A| = 40, |B| = 30, |A &cap; B| = 12.', '58', 'Inclusion and exclusion.', ['40 + 30 = 70.', 'Take away 12.', eq('58')], check=40 + 30 - 12)
K.calc('m', '|A ^ B| for the same sets.', '46', '|A| + |B| &minus; 2|A &cap; B|.', ['70 &minus; 24.', 'Or 58 &minus; 12.', eq('46')], check=70 - 24)
K.calc('m', 'len({1, 2, 3} | {3, 4} | {4, 5, 6})?', '6', '1 to 6.', ['Union of all three.', '{1, 2, 3, 4, 5, 6}.', eq('6')], check=len({1, 2, 3} | {3, 4} | {4, 5, 6}))
K.calc('m', 'How many subsets of {1, 2, 3, 4, 5} have exactly 2 items?', '10', 'C(5, 2).', ['Choose 2 from 5.', '5 &times; 4 / 2.', eq('10')], check=5 * 4 // 2)
K.calc('h', 'Three sets: |A| = |B| = |C| = 20, each pair shares 8, all three share 3. Find |A &cup; B &cup; C|.', '39', 'Add, take pairs, add triple.', ['20 + 20 + 20 = 60.', 'Take away 8 &times; 3 = 24.', eq('60 &minus; 24 + 3 = 39')], check=60 - 24 + 3)
K.calc('h', 'Numbers from 1 to 100 that divide by 2 or by 3.', '67', 'Inclusion and exclusion.', ['Divisible by 2: 50. By 3: 33.', 'By both (by 6): 16.', eq('50 + 33 &minus; 16 = 67')], check=len({n for n in range(1, 101) if n % 2 == 0 or n % 3 == 0}))
K.calc('x', 'In the style of a Putnam style counting question: how many numbers from 1 to 1000 are divisible by none of 2, 3 and 5?', '266', 'Inclusion and exclusion with three sets.', ['By 2: 500, by 3: 333, by 5: 200.', 'By 6: 166, by 10: 100, by 15: 66. By 30: 33.', 'Divisible by at least one: 500 + 333 + 200 &minus; 166 &minus; 100 &minus; 66 + 33 = 734.', eq('1000 &minus; 734 = 266')], check=sum(1 for n in range(1, 1001) if n % 2 and n % 3 and n % 5))

K.assign('friends', 'e', 'Common friends',
         '<p>Write <code>common_friends(a, b)</code> where a and b are lists of names. Return a sorted list of the names that are in both, each name once.</p>',
         '''
def common_friends(a, b):
    # your code here
    pass
''', [('common_friends(["Asha", "Ravi", "Asha"], ["Ravi", "John", "Asha"])', ['Asha', 'Ravi']), ('common_friends(["x"], ["y"])', []), ('common_friends([], ["y"])', [])],
         '''
def common_friends(a, b):
    both = set(a) & set(b)
    return sorted(both)
''', 'Turn both lists into sets and use &amp;. Then sorted() gives a list.', '<p>Social networks use exactly this to show "12 mutual friends". With sets it takes O(len(a) + len(b)) time.</p>')
K.assign('firstrep', 'm', 'First repeated item',
         '<p>Write <code>first_repeat(items)</code> that returns the first item that appears for the second time when you read from the left, or None if nothing repeats.</p>',
         '''
def first_repeat(items):
    # your code here
    pass
''', [('first_repeat([3, 1, 4, 1, 3])', 1), ('first_repeat(["a", "b"])', None), ('first_repeat("abca")', 'a')],
         '''
def first_repeat(items):
    seen = set()
    for item in items:
        if item in seen:
            return item
        seen.add(item)
    return None
''', 'Walk left to right with a set of items seen so far. The first item already in the set is the answer.', '<p>In [3, 1, 4, 1, 3] the answer is 1, not 3, because the second 1 comes before the second 3.</p>')
K.assign('subsets', 'h', 'All subsets of a small set',
         '<p>Write <code>all_subsets(items)</code> that takes a list of different items and returns a list of all its subsets, each one as a sorted tuple, and the whole list sorted. [1, 2] gives [(), (1,), (1, 2), (2,)].</p>',
         '''
def all_subsets(items):
    # your code here
    pass
''', [('all_subsets([1, 2])', [(), (1,), (1, 2), (2,)]), ('len(all_subsets([1, 2, 3, 4]))', 16), ('all_subsets([])', [()])],
         '''
def all_subsets(items):
    subsets = [[]]
    for item in items:
        new_ones = []
        for old in subsets:
            new_ones.append(old + [item])
        subsets = subsets + new_ones
    result = []
    for s in subsets:
        result.append(tuple(sorted(s)))
    return sorted(result)
''', 'Start with [[]]. For each item, make a copy of every subset so far with the item added. The count doubles each time.', '<p>The list doubles with every item, which is the 2<sup>n</sup> power set rule. With 30 items there are over a billion subsets, which is why such brute force methods only work for small inputs.</p>')

K.must('Tuples', 'Immutable ordered sequence. (5,) is a tuple, (5) is not. count and index only. Unpack with a, b = t.')
K.must('Hashable', 'Dict keys and set items must be hashable: numbers, strings, tuples of hashables, frozensets. Not lists, sets or dicts.')
K.must('Sets', 'Unique items, no order. set() is empty. add, remove (KeyError), discard (safe), pop (any item).')
K.must('Set algebra', '| union, & intersection, - difference, ^ symmetric difference, <= subset. Methods accept any iterable.')
K.must('Counting', '|A u B| = |A| + |B| - |A n B|. A set of n items has 2^n subsets. x in set is O(1) on average.')

T = K.topic(
    slug='py-tuples-sets', topic='py-tuples-sets', step=(3, 'Data collections', 'py-c3', 'Store and work with many values: strings, lists, tuples, sets and dictionaries.', 'Beginner'),
    title='Tuples and sets: fixed records and unique items', short='Tuples and sets', badge='3.3', minutes=55,
    lead='Learn the two other everyday collections. Tuples hold fixed records, unpack into names and work as dict keys. Sets keep each item once, answer "is it here?" in one step, and do union, intersection and difference like a Venn diagram.',
    desc='tuple literals, the one item tuple, packing and unpacking, returning many values, tuple immutability with mutable items inside, tuples as dict keys, hashability, namedtuple, tuple vs list, set literals and set(), add, remove, discard, pop, union, intersection, difference, symmetric difference, subset and superset, removing duplicates with and without order, why set membership is O(1), frozenset, set comprehensions, inclusion and exclusion and power sets.',
    summary='tuples, packing and unpacking, hashable keys, namedtuple, sets, set algebra, deduplication, O(1) membership, set maths.',
    keywords=['tuple', 'set', 'frozenset', 'unpacking', 'namedtuple', 'hashable', 'union', 'intersection', 'difference', 'Venn diagram', 'PCEP'],
    recap='<p>Use a tuple for a fixed record and a set for unique items and fast membership. Both rely on hashing, which Core 3.4 explains with the dict.</p>',
    added='2026-11-07', leet=leet_items())
