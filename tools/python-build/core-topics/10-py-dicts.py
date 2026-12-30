# Core Python 3.4: dictionaries. Follows PCEP-30-02 section 3.3 (dictionaries: building, indexing, adding and
# removing keys, iterating through dictionaries and their keys and values, checking the existence of keys, keys(),
# items() and values() methods) and adds counting, grouping, nesting and the hash table behind dict, checked against
# the Python 3.14 tutorial section 5.5, the library reference section "Mapping Types: dict" and CPython dictobject.c.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items

chapter('py-dicts')
K = Kit()

K.code('make', r'''
phone = {"Asha": "98450 11111", "Ravi": "99001 22222"}
ages = dict(asha=21, ravi=23)              # keyword style, keys become strings
pairs = dict([("x", 1), ("y", 2)])         # from a list of pairs
empty = {}
print(phone)
print(ages, pairs, empty)
print(phone["Asha"])                       # look up by key
print(len(phone), "Ravi" in phone, "98450 11111" in phone)
''')

K.code('change', r'''
stock = {"apple": 10, "mango": 4}
stock["kiwi"] = 7            # a new key is added
stock["apple"] = 12          # an old key gets a new value
stock["mango"] += 1
print(stock)

del stock["kiwi"]            # remove, KeyError if missing
sold = stock.pop("apple")    # remove and return the value
print(sold, stock)
print(stock.pop("grape", 0)) # a default stops the KeyError
stock.update({"fig": 3, "mango": 9})
print(stock)
print(stock.popitem())       # removes the last added pair
print(stock)
''')

K.code('get', r'''
prices = {"tea": 10, "coffee": 25}
try:
    print(prices["juice"])
except KeyError as err:
    print("KeyError:", err)

print(prices.get("juice"))          # None, no error
print(prices.get("juice", 0))       # your own default
print(prices.setdefault("juice", 15), prices)   # adds it if missing
print(prices.setdefault("tea", 99), prices)     # keeps the old value
''')

K.code('loop', r'''
marks = {"Asha": 88, "Ravi": 72, "Meera": 95}

for name in marks:                 # looping gives the keys
    print(name, end=" ")
print()
for score in marks.values():
    print(score, end=" ")
print()
for name, score in marks.items():  # key and value together
    print(f"{name}: {score}")

print(list(marks.keys()), list(marks.values()))
print(max(marks, key=marks.get))   # the key with the largest value
print(sorted(marks.items(), key=lambda pair: pair[1], reverse=True))
''')

K.code('views', r'''
d = {"a": 1, "b": 2}
keys = d.keys()          # a live view, not a copy
d["c"] = 3
print(keys)              # the view sees the new key
print(keys & {"a", "z"}) # key views work like sets

try:
    for k in d:
        d["new_" + k] = 0    # changing the size while looping
except RuntimeError as err:
    print("RuntimeError:", err)

d = {"a": 1, "b": 2}
for k in list(d):            # loop over a copy of the keys instead
    d["new_" + k] = 0
print(d)
''')

K.code('count', r'''
text = "the cat and the hat and the bat"

counts = {}                     # 1. with if
for word in text.split():
    if word in counts:
        counts[word] += 1
    else:
        counts[word] = 1
print(counts)

counts = {}                     # 2. with get
for word in text.split():
    counts[word] = counts.get(word, 0) + 1
print(counts)

from collections import Counter # 3. with Counter
c = Counter(text.split())
print(c.most_common(2))
print(Counter("banana"))
''')

K.code('group', r'''
words = ["apple", "avocado", "banana", "blueberry", "cherry"]

groups = {}
for w in words:
    first = w[0]
    if first not in groups:
        groups[first] = []
    groups[first].append(w)
print(groups)

from collections import defaultdict
groups = defaultdict(list)      # a missing key starts as an empty list
for w in words:
    groups[w[0]].append(w)
print(dict(groups))
''')

K.code('nested', r'''
student = {
    "name": "Asha",
    "marks": {"maths": 91, "physics": 84},
    "clubs": ["chess", "music"],
}
print(student["marks"]["maths"])
print(student["clubs"][-1])
student["marks"]["chemistry"] = 77
print(student)

import json
text = json.dumps(student)          # to JSON text (Web 2.2 uses this a lot)
print(text)
back = json.loads(text)
print(back == student)
''')

K.code('merge', r'''
base = {"theme": "light", "size": 12}
user = {"size": 14, "lang": "hi"}

print(base | user)              # new dict, the right side wins (Python 3.9+)
merged = {**base, **user}       # the older way
print(merged)
base |= user                    # update in place
print(base)

squares = {n: n * n for n in range(1, 6)}       # dict comprehension
print(squares)
flipped = {v: k for k, v in squares.items()}
print(flipped)
print(dict.fromkeys(["a", "b"], 0))
print(dict(zip(["x", "y"], [10, 20])))
''')

K.code('keys', r'''
d = {}
d[1] = "int one"
d[1.0] = "float one"     # 1 == 1.0 and hash(1) == hash(1.0): the same key
d[True] = "true"         # True == 1 too
print(d)
print({(1, 2): "tuple key ok"})
try:
    d[[1, 2]] = "list"
except TypeError as err:
    print("TypeError:", err)
print(hash("hi") == hash("hi"), hash(10), hash(-1))
''')

K.code('internals', r'''
import sys
d = {}
last = sys.getsizeof(d)
print("empty dict:", last, "bytes")
for i in range(25):
    d[i] = i
    size = sys.getsizeof(d)
    if size != last:
        print("adding key number", len(d), "grew the dict to", size, "bytes")
        last = size
''')

K.lesson('idea', 'What a dictionary is', f'''
<h3>The spice rack with labels</h3>
<p>In one kitchen there are twenty identical jars on the shelf, without labels. The cook knows by heart: the paprika is the seventh from the left. If somebody else cooks, or if a jar is put back in the wrong place, there is cinnamon in the goulash. In another kitchen there is a label on each jar. Nobody counts. You read &ldquo;paprika&rdquo; and reach for it.</p>
<p>A list is the first kitchen. You get at something through its place. A dictionary is the second. You get at something through a label. The label is called the key, and what is behind it is the value.</p>
{src('Python 3.14 tutorial section 5.5, the library reference section on dict, and PCEP-30-02 section 3.3.')}
{wwh('A <b>dictionary</b> (type dict) stores <b>key and value pairs</b>. You look a value up by its key, not by a position: phone["Asha"] gives Asha\'s number.',
     'With a list you must remember that Asha is at index 0 and Ravi at 1, and finding someone means checking every item. A dict lets you use a meaningful name as the index and finds it in one step, however many entries there are.',
     'Each key is hashed to a number, and that number picks a slot in a table where the pair is stored. Keys must be unique and hashable. Values can be anything. Since Python 3.7 a dict also remembers the order in which keys were added.')}
{run('make')}
<p><code>phone["Asha"]</code> reads like a question: what is under Asha? The answer is the phone number. You do not have to know whether Asha was entered first or hundredth.</p>
<p>The last line shows a one-sidedness that you should remember. &ldquo;Ravi&rdquo; is in the phone book, says Python. The number 98450 11111 is not, says Python, although it is there. <code>in</code> looks only at the labels, not into the jars. In a printed phone book it is the same: you find the number for a name quickly, but the name for a number only by reading all of it.</p>
{scene('the contacts app on your phone', '<p>Your phone does not ask "which position is Ravi in?". You type the name and it shows the number. Names are keys and numbers are values. Two contacts cannot have exactly the same name, adding a new number for an old name replaces it, and the search is instant even with 2,000 contacts. That is a Python dict.</p>')}
<h3>Two rules for labels</h3>
<p>No label may occur twice. If you stick &ldquo;paprika&rdquo; on a second jar, nobody knows any more which one is meant. So Python simply replaces the contents: the old value is gone, the new one is there. And a label must not change while it is stuck on. The second rule you already know from the tuples.</p>
''', kw=['dictionary', 'dict', 'key', 'value', 'key value pair', 'mapping', 'lookup'])

K.lesson('change', 'Adding, changing and removing', f'''
<h3>The stock list at the greengrocer&rsquo;s</h3>
<p>On a slate in the storeroom it says: apple 10, mango 4. In the course of the day something is added, wiped out and corrected.</p>
{run('change')}
<p>It is noticeable that adding and changing look exactly the same. <code>stock["kiwi"] = 7</code> writes a new line, because there was no kiwi. <code>stock["apple"] = 12</code> overwrites the old line. Python does not ask whether you wanted that. A typing mistake such as <code>stock["aple"] = 12</code> therefore gives no error but a new line, and the real apple keeps its old number. If your number stubbornly refuses to change, look at the spelling of the key.</p>
<p>There are several ways of removing. <code>del</code> wipes out. <code>pop</code> wipes out and tells you what was there, which is good for a sale. With a second value in the brackets <code>pop</code> stays calm if there is nothing. <code>popitem</code> takes the line that was written last.</p>
{table(['Code', 'Does', 'If the key is missing'], [
    ['d[k] = v', 'Adds k, or replaces its value', 'Adds it'],
    ['del d[k]', 'Removes k', 'KeyError'],
    ['d.pop(k)', 'Removes k and returns its value', 'KeyError'],
    ['d.pop(k, default)', 'Same, with a default', 'Returns default'],
    ['d.popitem()', 'Removes and returns the last added pair', 'KeyError on an empty dict'],
    ['d.update(other)', 'Adds or replaces every pair of other', 'Adds them'],
    ['d.clear()', 'Empties the dict', '']])}
''', kw=['add key', 'update', 'del', 'pop', 'popitem', 'clear', 'KeyError'])

K.lesson('get', 'Safe lookups: get and setdefault', f'''
<h3>Asking at the reception desk</h3>
<p>You ask at a hotel: &ldquo;Is there a message for room 212?&rdquo; There are three ways the person behind the desk can react. She drops the phone and calls the police because there is no message. She says: &ldquo;No, there is none.&rdquo; Or she says: &ldquo;No, but here is a standard greeting for you.&rdquo;</p>
<p><code>d[key]</code> is the first. It is not hysterical, it is strict: if you say that the key must be there and it is not, then something is wrong, and that should be noticed. <code>d.get(key)</code> is the second and gives None. <code>d.get(key, 0)</code> is the third and gives what you have named as a substitute.</p>
{run('get')}
<p>Compare the last two lines. <code>setdefault</code> also asks, but if there is nothing, it writes in the substitute at the same time. For juice there is now 15 on the list. For tea there already was a price, so the 99 is ignored.</p>
{versus('Reading a key that may be missing', ['', 'd[k]', 'd.get(k, default)', 'k in d first'], [
    ['Missing key', 'KeyError', 'Returns default (None if not given)', 'You decide in an if'],
    ['Use when', 'The key must be there and a missing key is a bug', 'A missing key is normal', 'You need different code for the two cases']],
    'use d[k] when the key must exist, so mistakes show up as errors, and get() when a missing key is a normal case.')}
<h3>Which one is the right one</h3>
<p>Beginners like to use <code>get</code> everywhere, because then no error appears. That is like taking the battery out of the smoke alarm. If every order must have a price, then <code>prices.get("juice", 0)</code> gives you free juice, and nobody notices. Ask yourself: may this key be missing? If yes, <code>get</code>. If no, square brackets.</p>
''', kw=['get', 'default value', 'setdefault', 'KeyError', 'in operator'])

K.lesson('loop', 'Looping over a dict', f'''
<h3>Reading the whole notice board</h3>
<p>Sometimes one does not want to look up one thing but go through everything. With a dictionary there are three ways: only the labels, only the contents, or both together.</p>
{run('loop')}
<p>The first loop delivers the names. This surprises some people, who expected the pairs. The second goes through the values. The third, with <code>items()</code>, is the one you will use most often. In each round it delivers a pair, and the pair is unpacked into two names straight away.</p>
<p>Then two lines for everyday use. <code>max(marks, key=marks.get)</code> finds the name with the highest value. Read it like this: go through the names, and measure each one by what stands behind it. And with <code>sorted(marks.items(), ...)</code> a ranking is made of it.</p>
{note('for x in d gives the keys, not the values and not the pairs. Use d.values() for values and d.items() for (key, value) pairs. x in d also checks keys only.', 'exam')}
''', kw=['loop dict', 'keys', 'values', 'items', 'sort by value', 'max by value'])

K.lesson('views', 'Views, and changing a dict while looping', f'''
<h3>The window and the photograph</h3>
<p>You can take a photograph of a garden or build in a window. The photograph shows how it was. The window shows how it is.</p>
<p><code>d.keys()</code> is a window. If afterwards something is added to the dictionary, you can see it through the window.</p>
{run('views')}
<p><code>c</code> was entered only after <code>keys</code> had been made, and it appears nevertheless. A second pleasant property: these windows can do the same as sets. <code>keys &amp; {{"a", "z"}}</code> gives the common labels.</p>
<h3>Do not paint the floor while you are walking on it</h3>
<p>In the middle part somebody goes through the dictionary and adds something in each round. Python stops with a RuntimeError. That is a kindness. With lists the same mistake went unnoticed and you had to find the skipped elements yourself. The solution is in the last part: with <code>list(d)</code> you take a photograph of the labels first and walk through the photograph. Then you may change the garden.</p>
{note('keys(), values() and items() return <b>views</b>: windows onto the dict that update by themselves. Adding or removing keys while you loop over a dict raises RuntimeError. Loop over list(d) instead.', 'warn')}
''', kw=['dict view', 'keys view', 'RuntimeError', 'changed size during iteration'])

K.lesson('count', 'Counting with a dict', f'''
<h3>The bird count on Sunday</h3>
<p>Once a year people sit in the garden for an hour and count birds. On the sheet of paper there is one line for each kind, with strokes behind it. If a robin comes, one looks: is there already a line for robins? If yes, one more stroke. If no, write a new line and make the first stroke.</p>
{run('count')}
<p>The first version is exactly this procedure, word for word. The second one says the same in one line: take the number of strokes so far, or 0 if there is no line, and add one. The third leaves the work to a tool that was made for it, <code>Counter</code>. All three get the same result. &ldquo;the&rdquo; occurs three times.</p>
<p>Do write the first version yourself a few times. Counting is the most frequent task for a dictionary, and many interview questions are nothing but a dressed-up bird count: are two words made of the same letters, which is the first letter that occurs only once, which product sells best.</p>
{note('Counting is the most common use of a dict. Learn the get(word, 0) + 1 line by heart, then use collections.Counter in real code. Counter also adds, subtracts and finds the most common items.', 'tip')}
''', kw=['counting', 'frequency', 'word count', 'get default', 'Counter', 'most_common'])

K.lesson('group', 'Grouping with a dict of lists', f'''
<h3>Sorting the laundry</h3>
<p>After washing there is a mountain of socks, shirts and towels. You make piles. For each piece you ask: which pile does it belong to? If the pile does not exist yet, you clear some room and begin it.</p>
<p>Counting was the simple case. There was a number behind each label. Now there is a whole list behind each label.</p>
{run('group')}
<p>For avocado the pile a already exists, so it is put on top. For banana a new one is begun. The second version uses <code>defaultdict(list)</code>, a dictionary that clears the room by itself. As soon as an unknown label is asked for, there is an empty list behind it. This saves the <code>if</code>.</p>
{wwh('<b>Grouping</b> puts items into buckets by some property: words by first letter, students by class, orders by date.',
     'Reports and summaries are built from groups: total sales per city, average mark per subject.',
     'Use the property as the key and a list as the value. Create the empty list the first time you see a key (or let defaultdict(list) do it), then append.')}
''', kw=['grouping', 'dict of lists', 'defaultdict', 'bucket', 'collections'])

K.lesson('nested', 'Nested dicts and JSON', f'''
<h3>The folder in the folder</h3>
<p>In a filing cabinet there is a folder for Asha. In it are her name, a smaller folder with marks, and a sheet with a list of her clubs. If you want to have the mark in maths, you say: cabinet, folder Asha, folder marks, sheet maths.</p>
{run('nested')}
<p><code>student["marks"]["maths"]</code> is this path, step by step. Read it from left to right. The first bracket gives you the small folder, the second reaches into it.</p>
<p>What you see here is the shape in which data travels through the internet today. It is called JSON. A weather service, a shop, a map, they all answer with folders inside folders. <code>json.dumps</code> turns the dictionary into a text that can be sent off, and <code>json.loads</code> builds it up again on the other side. The last line says True: nothing has been lost on the way.</p>
{note('A dict of dicts and lists looks exactly like JSON, the text format that web APIs use. json.dumps turns a dict into JSON text and json.loads turns it back. The web part of this subject uses this all the time.', 'tip')}
''', kw=['nested dict', 'JSON', 'json.dumps', 'json.loads', 'record'])

K.lesson('merge', 'Merging, comprehensions and other ways to build', f'''
<h3>House rules and personal wishes</h3>
<p>A hotel has standard settings for each room: light warm, temperature 20, wake-up call none. A guest has wishes: temperature 18. What applies in the end? The standard, except where the guest wanted something different.</p>
{run('merge')}
<p><code>base | user</code> puts the guest&rsquo;s sheet on top of the hotel&rsquo;s sheet. The theme comes from below, the size from above, and lang exists only above. The right side wins. If you swap the two, the hotel wins, and the guest has filled in the form for nothing. This is the most common mistake with it.</p>
<p><code>base |= user</code> writes into the hotel&rsquo;s own sheet, and then the next guest gets the wishes of this one. So use it only if you really mean it.</p>
<h3>Building in one line</h3>
<p>In the lower half dictionaries are built from a rule. <code>{{n: n * n for n in range(1, 6)}}</code> gives a square table. With <code>{{v: k for k, v in squares.items()}}</code> it is turned round, contents become labels. This only goes well if no value occurs twice, otherwise one of them is lost without a word. The last line joins two lists with the zip that you know from the chapter on loops.</p>
{table(['Way', 'Result'], [
    ['a | b', 'A new dict. For equal keys the value from b wins'],
    ['a |= b or a.update(b)', 'Changes a in place'],
    ['{**a, **b}', 'A new dict, works before Python 3.9'],
    ['{k: v for ...}', 'A dict comprehension'],
    ['dict.fromkeys(keys, value)', 'Every key gets the same value'],
    ['dict(zip(keys, values))', 'Pairs keys and values from two lists']])}
{note('dict.fromkeys(keys, []) gives every key the same list object. Appending to one changes all of them. Use a comprehension {k: [] for k in keys} instead.', 'warn')}
''', kw=['merge dicts', 'union operator', 'update', 'dict comprehension', 'fromkeys', 'zip'])

K.lesson('keys', 'What can be a key', f'''
<h3>Three visiting cards for the same person</h3>
<p>A gentleman introduces himself once as &ldquo;1&rdquo;, once as &ldquo;1.0&rdquo; and once as &ldquo;True&rdquo;. At the reception desk they check: is that the same person? For Python the answer is yes, because 1 == 1.0 and 1 == True.</p>
{run('keys')}
<p>Three times something was entered, and only one entry remains. The label is still the first one, 1, and the contents are the last, &ldquo;true&rdquo;. You will rarely write such a thing on purpose. It happens when some of the keys come from one source as whole numbers and some from another as decimal numbers. Make sure that all keys have the same type.</p>
<p>More frequent is the opposite, by the way: 7 and &ldquo;7&rdquo; are not the same key. If a number comes out of a form as text, you search in vain for an entry that you can see right in front of you.</p>
<p>A list is refused as a key, for the reason with the filing cabinet: labels must not change.</p>
{note('Keys are compared with ==. Because 1 == 1.0 == True and they have the same hash, they are the same key: the dict keeps the first key object and the last value. Use one type for your keys.', 'exam')}
''', kw=['hashable', 'key types', '1 == 1.0', 'True as key', 'TypeError unhashable'])

K.lesson('hash', 'How a dict finds a key in one step', f'''
<h3>The librarian who does not search</h3>
<p>Back to the cloakroom attendant who calculates the hook number from the name. Now we look over her shoulder.</p>
<p>She has a row of 8 hooks. Somebody says &ldquo;apple&rdquo;. From the letters she works out a huge number according to a fixed rule. This is the hash. She divides it by 8, and the remainder says which hook. The same name always gives the same number, so she will also find it again.</p>
{viz('pydict')}
<p>Step through it slowly. Each key gets its number and its place. At some point two of them want the same place. That is called a collision, and it is nothing bad: the second one goes to another place, according to a rule that can be repeated when searching. When the sixth key arrives, something bigger happens. The row is two thirds full, and the attendant moves everything into a row with 16 hooks. If it became completely full, there would be so many collisions that she would be searching after all.</p>
<p>Then try the keys 3, 11 and 19. All three leave the remainder 3 when divided by 8, and you can see how the second and third have to give way.</p>
{run('internals')}
<p>Here the moves can be seen in the memory: with the 1st, 6th, 11th and 22nd key the dictionary suddenly grows. These are the same moments as in the animation.</p>
{wwh('A dict is a <b>hash table</b>. hash(key) gives a whole number, and that number decides where in the table the pair lives.',
     'Looking up a name in a list of a million names may need a million checks. A hash table needs about one or two, so dict lookup, insert and delete take O(1) time on average.',
     'CPython keeps two arrays. A small <b>index table</b> of size 8, 16, 32 ... holds entry numbers. An <b>entries</b> array holds (hash, key, value) in the order you added them, which is why dicts keep insertion order. The slot is hash mod size. If it is taken (a <b>collision</b>), Python probes other slots. When two thirds of the index table is used, the dict grows and every key is placed again.')}
{deep('Why hash(-1) is -2', '<p>Inside CPython, the C function that computes a hash returns &minus;1 to say "an error happened". So no object may have the hash &minus;1, and Python quietly uses &minus;2 for the number &minus;1. String hashes change every time Python starts (hash randomisation, PEP 456), to stop attackers from sending many keys that collide and make a web server slow.</p>')}
''', kw=['hash table', 'hashing', 'collision', 'probing', 'load factor', 'resize', 'compact dict', 'insertion order', 'hash randomisation'])

K.lesson('versus', 'dict compared with list and other mappings', f'''
<h3>Marks for thirty pupils</h3>
<p>You could put the names into one list and the marks into a second one, and hope that nobody ever sorts just one of the two. You could also make a list of pairs. Both work, and both get slow and fragile when there are more.</p>
{versus('Storing marks for 30 students', ['', 'two lists (names, marks)', 'list of pairs', 'dict'], [
    ['Get Ravi\'s mark', 'Find the index in names, then marks[i]: O(n)', 'Loop until the name matches: O(n)', 'marks["Ravi"]: O(1)'],
    ['Add a student', 'Append to both lists and keep them in step', 'Append a pair', 'marks["Zara"] = 80'],
    ['Repeated names', 'Allowed (can be a bug)', 'Allowed', 'Not possible, the key is unique'],
    ['Keeps order', 'Yes', 'Yes', 'Yes (insertion order)']],
    'whenever you find yourself searching a list for a name to get a value, use a dict.')}
{table(['Tool', 'Use it for'], [
    ['dict', 'Any key to value lookup'],
    ['collections.Counter', 'Counting things'],
    ['collections.defaultdict', 'Grouping, when missing keys need a starting value'],
    ['collections.OrderedDict', 'Moving keys to the end (move_to_end), an LRU cache'],
    ['types.MappingProxyType', 'A read only view of a dict']])}
<p>The question that decides is always the same: what do I look for? If it is &ldquo;the mark of Ravi&rdquo;, then Ravi is the key. If it is &ldquo;everybody with the mark 88&rdquo;, then the mark is the key, and behind it there is a list of names. For two questions you may also have two dictionaries. Memory is cheap, waiting is expensive.</p>
''', kw=['dict vs list', 'Counter', 'defaultdict', 'OrderedDict', 'MappingProxyType'])

K.lesson('maths', 'The maths of hashing', f'''
<h3>How full may a car park be</h3>
<p>In a car park with 100 spaces and 30 cars you drive in and stop. With 95 cars you go round and round. The time you need does not depend on how large the car park is but on how full it is. That is the secret of dictionaries. The table grows along, so that it never gets fuller than two thirds.</p>
{fxs(fx('Slot of a key', 'slot = hash(key) mod table size', 'Table sizes are powers of 2, so this is just the last few bits of the hash.', key=True),
     fx('Load factor', '&alpha; = used slots / table size &le; 2/3', 'A CPython dict with 8 slots holds at most 5 keys. The 6th key makes it grow.', key=True),
     fx('New table size', 'smallest power of 2 &ge; 3 &times; (number of keys)', 'When the 6th key arrives, 5 keys are stored: 3 &times; 5 = 15, so the new size is 16.'),
     fx('Expected probes for a lookup that hits (uniform hashing)', 'about (1/&alpha;) ln(1/(1 &minus; &alpha;))', 'At &alpha; = 2/3 this is about 1.6 probes, so lookups stay fast.'),
     fx('Chance that two of k keys share a slot of m (birthday problem)', '1 &minus; e<sup>&minus;k(k &minus; 1)/(2m)</sup>', 'With 23 people and 365 days the chance of a shared birthday is above 50 percent. Collisions are normal, so tables must handle them.'))}
{steps('Worked example: when does a dict grow?', [
    'Start with 8 slots. The limit is 2/3 of 8 = 5.33, so 5 keys fit.',
    'The 6th key finds the table full and it grows to 16 slots (limit 10).',
    'The 11th key grows it to 32 slots (limit 21), and the 22nd key to 64.',
    eq('Growth at keys 6, 11 and 22, which matches the sizes printed by the program above')])}
<p>Compare the worked example with the output of the last program. The numbers 6, 11 and 22 come out of the calculation, and the program has measured the same ones. The first jump, at key number 1, is because an empty dictionary does not reserve any table at all yet.</p>
''', kw=['hash function', 'load factor', 'birthday problem', 'probes', 'power of two', 'resize'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the label to the open address</h3>
{ladder(
    '<p>A dict maps keys to values. d[key] reads, d[key] = value writes, and for key in d loops over the keys.</p>',
    '<p>Use get with a default, pop, update and items(). Count with get(k, 0) + 1 and group with a dict of lists. Keys must be hashable and unique.</p>',
    '<p>Use Counter and defaultdict, merge with |, build with comprehensions, never change the size while looping, and know that views are live. A nested dict is JSON.</p>',
    '<p>CPython dicts are compact, ordered hash tables with a separate sparse index and a dense entry array (Raymond Hettinger, Python 3.6), open addressing with perturbed probing, and key sharing between instances of the same class. Hash flooding attacks are why string hashes use SipHash with a random key.</p>')}
{grow('Make a dict, read, add and change values, and loop over keys and items.',
      'Count and group with a dict, use get and setdefault, and work with nested dicts and JSON.',
      'Explain hashing, collisions, load factor and growth, choose Counter, defaultdict or OrderedDict, and reason about the cost of every operation.')}
<h3>A second example: the lost property office of the ferry line</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Ullapool, on the west coast of Scotland, ferries leave for the islands. Whatever is left behind on board ends up with Morag. For years she wrote everything into a notebook, line by line. If somebody rang up and said &ldquo;a blue umbrella&rdquo;, she turned the pages.</p>
<p>She now has a small program. At first she used a list of pairs, but searching was just as slow as turning pages, only on a screen. Then she asked herself what people actually ask for. They say: an umbrella. So the kind of thing is the key, and behind it there is a list of the finds: <code>found["umbrella"]</code> gives eleven entries, and she reads them out.</p>
<p>The first version failed with the first umbrella: KeyError, because there was no pile yet. She used <code>defaultdict(list)</code>, and from then on each new kind began by itself.</p>
<p>In September she wanted to know what gets lost most often. A bird count: for each kind take the length of the list. Umbrellas 41, gloves 38, single gloves counted separately 29, and one accordion.</p>
<p>Then came something odd. A man rang up about his &ldquo;Umbrella&rdquo;, with a capital letter, and the program found nothing. For Python &ldquo;Umbrella&rdquo; and &ldquo;umbrella&rdquo; are two labels. Morag now sends every label through <code>strip()</code> and <code>lower()</code> before it goes in, and also before she searches. Both sides have to follow the same rule, otherwise it is no use.</p>
<p>And once she used <code>get</code> with an empty list as a substitute, so that nothing would crash. For weeks nobody noticed that a colleague had typed &ldquo;umbrela&rdquo; for everything. There were no umbrellas in the program and no error either. Since then the program asks when a new kind is entered: &ldquo;This kind does not exist yet. Really create it?&rdquo;</p>
<h3>What you should take with you</h3>
<ul><li>A dictionary finds a value through a label. The label is unique and does not change.</li><li><code>d[key]</code> insists, <code>d.get(key)</code> asks politely. Choose according to whether the key may be missing.</li><li>A loop delivers the keys. With <code>items()</code> you get both.</li><li>Count with <code>counts.get(x, 0) + 1</code>, group with a list behind each label.</li><li>When putting two together with <code>|</code>, the right side wins.</li><li>Looking something up takes the same time with ten entries as with ten million.</li></ul>
<p>Something for today: take your phone and look at the contacts. What is the key, what is the value? And what happens when two people have the same name?</p>
''', kw=['beginner', 'expert', 'compact dict', 'SipHash', 'key sharing'])

lc(1, 'Two Sum', 'two-sum', 'e', 'Dict of seen values', 'For each number x, the partner is target &minus; x. Keep a dict from value to index of the numbers seen so far.', r'''
def two_sum(nums, target):
    seen = {}
    for i in range(len(nums)):
        need = target - nums[i]
        if need in seen:
            return [seen[need], i]
        seen[nums[i]] = i
    return []
''', [('two_sum([2, 7, 11, 15], 9)', [0, 1]), ('two_sum([3, 2, 4], 6)', [1, 2]), ('two_sum([3, 3], 6)', [0, 1])])
lc(242, 'Valid Anagram', 'valid-anagram', 'e', 'Count letters', 'Two words are anagrams when every letter appears the same number of times.', r'''
def is_anagram(s, t):
    if len(s) != len(t):
        return False
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    for ch in t:
        if counts.get(ch, 0) == 0:
            return False
        counts[ch] = counts[ch] - 1
    return True
''', [('is_anagram("anagram", "nagaram")', True), ('is_anagram("rat", "car")', False)])
lc(387, 'First Unique Character in a String', 'first-unique-character-in-a-string', 'e', 'Count, then scan again', 'First count every letter. Then walk the text again and return the first index whose letter count is 1.', r'''
def first_uniq_char(s):
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    for i in range(len(s)):
        if counts[s[i]] == 1:
            return i
    return -1
''', [('first_uniq_char("leetcode")', 0), ('first_uniq_char("loveleetcode")', 2), ('first_uniq_char("aabb")', -1)])
lc(383, 'Ransom Note', 'ransom-note', 'e', 'Count and spend', 'Count the magazine letters. Each letter of the note uses one up.', r'''
def can_construct(ransom_note, magazine):
    counts = {}
    for ch in magazine:
        counts[ch] = counts.get(ch, 0) + 1
    for ch in ransom_note:
        if counts.get(ch, 0) == 0:
            return False
        counts[ch] = counts[ch] - 1
    return True
''', [('can_construct("a", "b")', False), ('can_construct("aa", "ab")', False), ('can_construct("aa", "aab")', True)])
lc(1512, 'Number of Good Pairs', 'number-of-good-pairs', 'e', 'Count as you go', 'Each new copy of a value makes a pair with every earlier copy, so add the count so far before increasing it.', r'''
def num_identical_pairs(nums):
    counts = {}
    pairs = 0
    for x in nums:
        pairs = pairs + counts.get(x, 0)
        counts[x] = counts.get(x, 0) + 1
    return pairs
''', [('num_identical_pairs([1, 2, 3, 1, 1, 3])', 4), ('num_identical_pairs([1, 1, 1, 1])', 6), ('num_identical_pairs([1, 2, 3])', 0)])
lc(169, 'Majority Element', 'majority-element', 'e', 'Count, or Boyer Moore voting', 'Count each value and return the one seen more than n/2 times. The O(1) memory trick is the Boyer Moore vote.', r'''
def majority_element(nums):
    candidate = None
    votes = 0
    for x in nums:
        if votes == 0:
            candidate = x
        if x == candidate:
            votes = votes + 1
        else:
            votes = votes - 1
    return candidate
''', [('majority_element([3, 2, 3])', 3), ('majority_element([2, 2, 1, 1, 1, 2, 2])', 2)])
lc(205, 'Isomorphic Strings', 'isomorphic-strings', 'e', 'Two dicts, one per direction', 'Each letter of s must always map to the same letter of t, and no two letters may map to the same one.', r'''
def is_isomorphic(s, t):
    s_to_t = {}
    t_to_s = {}
    for a, b in zip(s, t):
        if a in s_to_t and s_to_t[a] != b:
            return False
        if b in t_to_s and t_to_s[b] != a:
            return False
        s_to_t[a] = b
        t_to_s[b] = a
    return True
''', [('is_isomorphic("egg", "add")', True), ('is_isomorphic("foo", "bar")', False), ('is_isomorphic("badc", "baba")', False)])
lc(290, 'Word Pattern', 'word-pattern', 'e', 'Two dicts, one per direction', 'Split the text into words. Then it is Isomorphic Strings with letters on one side and words on the other.', r'''
def word_pattern(pattern, s):
    words = s.split()
    if len(words) != len(pattern):
        return False
    letter_to_word = {}
    word_to_letter = {}
    for letter, word in zip(pattern, words):
        if letter_to_word.get(letter, word) != word:
            return False
        if word_to_letter.get(word, letter) != letter:
            return False
        letter_to_word[letter] = word
        word_to_letter[word] = letter
    return True
''', [('word_pattern("abba", "dog cat cat dog")', True), ('word_pattern("abba", "dog cat cat fish")', False), ('word_pattern("aaaa", "dog cat cat dog")', False)])
lc(49, 'Group Anagrams', 'group-anagrams', 'm', 'Group by a sorted key', 'Anagrams have the same letters in sorted order. Use that sorted text as the dict key and a list of words as the value.', r'''
def group_anagrams(strs):
    groups = {}
    for word in strs:
        key = "".join(sorted(word))
        if key not in groups:
            groups[key] = []
        groups[key].append(word)
    return list(groups.values())
''', [('sorted(sorted(g) for g in group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]))', [['ate', 'eat', 'tea'], ['bat'], ['nat', 'tan']]), ('group_anagrams([""])', [['']])])
lc(347, 'Top K Frequent Elements', 'top-k-frequent-elements', 'm', 'Count, then bucket by count', 'Count each number. Put numbers into buckets by their count, then read the buckets from the highest count down.', r'''
def top_k_frequent(nums, k):
    counts = {}
    for x in nums:
        counts[x] = counts.get(x, 0) + 1
    buckets = []
    for _ in range(len(nums) + 1):
        buckets.append([])
    for value, count in counts.items():
        buckets[count].append(value)
    result = []
    for count in range(len(nums), 0, -1):
        for value in buckets[count]:
            result.append(value)
            if len(result) == k:
                return result
    return result
''', [('sorted(top_k_frequent([1, 1, 1, 2, 2, 3], 2))', [1, 2]), ('top_k_frequent([1], 1)', [1])])
lc(560, 'Subarray Sum Equals K', 'subarray-sum-equals-k', 'm', 'Prefix sums in a dict', 'A part from i to j sums to k when prefix[j] &minus; prefix[i] = k. Count how often each prefix sum has appeared.', r'''
def subarray_sum(nums, k):
    seen = {0: 1}
    total = 0
    count = 0
    for x in nums:
        total = total + x
        count = count + seen.get(total - k, 0)
        seen[total] = seen.get(total, 0) + 1
    return count
''', [('subarray_sum([1, 1, 1], 2)', 2), ('subarray_sum([1, 2, 3], 3)', 2), ('subarray_sum([1, -1, 0], 0)', 3)])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'two sum', 'valid anagram', 'group anagrams', 'top k frequent', 'subarray sum equals k', 'hash map'])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'A <b>dict</b> maps unique, hashable keys to any values. Write it as {key: value, ...}.',
    'd[k] reads (KeyError if missing), d.get(k, default) reads safely, d[k] = v adds or replaces.',
    'Remove with del, pop and popitem. Merge with update, | and |=.',
    'for k in d gives keys. Use values() and items() for the rest. Views are live, and changing the size while looping is an error.',
    'Count with d[k] = d.get(k, 0) + 1 or Counter. Group with a dict of lists or defaultdict(list).',
    'A dict is a hash table: lookup, insert and delete are O(1) on average. It grows when two thirds full and keeps insertion order.',
    '1, 1.0 and True are the same key. Lists cannot be keys.'],
    'Step 4 starts with functions: def, parameters, return values and every way to pass arguments.')}
{files('Three tasks: a word frequency table, invert a dict that has repeated values, and a tiny inventory with orders.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What does d = {"a": 1} then d["b"] = 2 do?', ['Error', 'Adds the key "b"', 'Replaces "a"', 'Nothing'], 1, 'New key.', 'Assigning to a new key adds it.')
K.quiz('e', 'What is {"a": 1, "b": 2}.get("c")?', ['0', 'None', 'KeyError', '""'], 1, 'No default given.', 'get returns None when the key is missing.')
K.quiz('e', 'What does for x in {"a": 1, "b": 2}: print(x) print?', ['1 and 2', 'a and b', 'The pairs', 'Error'], 1, 'Looping gives keys.', 'A dict loop gives its keys.')
K.quiz('m', 'What is len({"a": 1, "a": 2})?', ['2', '1', 'Error', '0'], 1, 'Keys are unique.', 'The second "a" replaces the first value.')
K.quiz('m', 'What is {"a": 1, "a": 2}["a"]?', ['1', '2', '[1, 2]', 'Error'], 1, 'The last one wins.', 'The later value replaces the earlier one.')
K.quiz('m', 'Which cannot be a dict key?', ['"name"', '42', '(1, 2)', '[1, 2]'], 3, 'Hashable only.', 'A list can change, so it is not hashable.')
K.quiz('m', 'What does 2 in {1: 2, 3: 4} give?', ['True', 'False', 'Error', '1'], 1, 'in checks keys.', '2 is a value, not a key.')
K.quiz('m', 'What is {"x": 1} | {"x": 5, "y": 2}?', ['{"x": 1, "y": 2}', '{"x": 5, "y": 2}', 'TypeError', '{"x": 6, "y": 2}'], 1, 'The right side wins.', 'For equal keys the value on the right is kept.')
K.quiz('h', 'What is len({1: "a", 1.0: "b", True: "c"})?', ['3', '1', '2', 'Error'], 1, '1 == 1.0 == True.', 'They are equal and hash the same, so they are one key.')
K.quiz('h', 'd = dict.fromkeys(["a", "b"], []) then d["a"].append(1). What is d["b"]?', ['[]', '[1]', 'None', 'Error'], 1, 'One shared list.', 'fromkeys uses the same list object for every key.')
K.quiz('h', 'A CPython dict starts with 8 slots. Which key added makes it grow for the first time?', ['The 8th', 'The 6th', 'The 5th', 'The 9th'], 1, 'Two thirds of 8.', 'At most 5 keys fit in 8 slots, so the 6th makes it grow.')
K.quiz('x', 'In the style of a Stanford CS106B exam: what is the average time to look up a key in a hash table with a good hash function and a load factor kept below a constant?', ['O(log n)', 'O(1)', 'O(n)', 'O(n log n)'], 1, 'The load factor is bounded.', 'Expected probes depend only on the load factor, not on n.')
K.quiz('x', 'In the style of an MIT 6.006 problem: 23 random keys go into a table of 365 slots. Is a collision more likely than not?', ['No, about 6 percent', 'Yes, just over 50 percent', 'No, it is impossible', 'Yes, about 99 percent'], 1, 'The birthday problem.', '1 &minus; e<sup>&minus;23 &times; 22 / 730</sup> is about 0.50, and the exact value is 0.507.')

K.calc('e', 'len({"a": 1, "b": 2, "c": 3})?', '3', 'Count the keys.', ['Three keys.', 'a, b, c.', eq('3')], check=3)
K.calc('e', 'sum({"a": 10, "b": 20, "c": 5}.values())?', '35', 'Add the values.', ['10 + 20 + 5.', 'values() gives the numbers.', eq('35')], check=35)
K.calc('e', 'Counter("banana")["a"]?', '3', 'Count the a letters.', ['b, a, n, a, n, a.', 'Three a letters.', eq('3')], check='banana'.count('a'))
K.calc('m', 'How many keys fit in a CPython dict of 16 slots before it grows?', '10', '&lfloor;2 &times; 16 / 3&rfloor;.', ['2/3 of 16 = 10.67.', 'Round down.', eq('10')], check=(2 * 16) // 3)
K.calc('m', 'Slot for the key 19 in a table of 8 slots (hash(19) = 19).', '3', '19 mod 8.', ['19 = 2 &times; 8 + 3.', 'Remainder 3.', eq('3')], check=19 % 8)
K.calc('m', 'Good pairs in [1, 1, 1, 1, 2, 2]: pairs i &lt; j with equal values.', '7', 'C(4, 2) + C(2, 2).', ['Four 1s give 4 &times; 3 / 2 = 6.', 'Two 2s give 1.', eq('7')], check=6 + 1)
K.calc('m', 'Number of different keys in {n % 5: n for n in range(100)}.', '5', 'Remainders 0 to 4.', ['n % 5 is one of 0, 1, 2, 3, 4.', 'Repeated keys replace values.', eq('5')], check=len({n % 5: n for n in range(100)}))
K.calc('h', 'Expected hit probes at load factor 2/3: (1/&alpha;) ln(1/(1 &minus; &alpha;)), to 2 decimal places.', '1.65', '1.5 &times; ln 3.', ['1/&alpha; = 1.5.', 'ln(1/(1/3)) = ln 3 = 1.0986.', eq('1.5 &times; 1.0986 = 1.65')], check=round(1.5 * 1.0986122886681098, 2))
K.calc('h', 'Approximate chance (percent, whole number) of at least one collision with 10 keys in 100 slots: 1 &minus; e<sup>&minus;k(k &minus; 1)/(2m)</sup>.', '36', 'k = 10, m = 100.', ['k(k &minus; 1)/(2m) = 90/200 = 0.45.', 'e<sup>&minus;0.45</sup> = 0.638.', eq('1 &minus; 0.638 = 0.362, about 36 percent')], check=round(100 * (1 - 2.718281828459045 ** -0.45)))
K.calc('x', 'In the style of a Carnegie Mellon 15-210 question: a dict grows its index table at keys 6, 11 and 22, starting from 8 slots. How many slots does it have after adding key number 43? (Each growth goes to the next power of 2 that is at least 3 times the keys already stored.)', '128', 'Find the growth points.', ['Growth at 6 (to 16), 11 (to 32), 22 (to 64).', 'A table of 64 holds &lfloor;2 &times; 64/3&rfloor; = 42 keys, so key 43 makes it grow.', '3 &times; 42 = 126, and the next power of 2 is 128.', eq('128 slots')], check=128)

K.assign('freq', 'e', 'Word frequency table',
         '<p>Write <code>word_freq(text)</code> that returns a dict from each lower case word to how many times it appears. Split on spaces with split().</p>',
         '''
def word_freq(text):
    # your code here
    pass
''', [('word_freq("The cat the hat")', {'the': 2, 'cat': 1, 'hat': 1}), ('word_freq("")', {}), ('word_freq("a a a")', {'a': 3})],
         '''
def word_freq(text):
    counts = {}
    for word in text.lower().split():
        counts[word] = counts.get(word, 0) + 1
    return counts
''', 'Lower case the text first. Then use counts[word] = counts.get(word, 0) + 1.', '<p>This is the core of every search engine index and of the bag of words model in NLP.</p>')
K.assign('invert', 'm', 'Invert a dict with repeated values',
         '<p>Write <code>invert(d)</code> that returns a new dict from each value of d to a sorted list of the keys that had that value. {"a": 1, "b": 2, "c": 1} becomes {1: ["a", "c"], 2: ["b"]}.</p>',
         '''
def invert(d):
    # your code here
    pass
''', [('invert({"a": 1, "b": 2, "c": 1})', {1: ['a', 'c'], 2: ['b']}), ('invert({})', {}), ('invert({"x": "y"})', {'y': ['x']})],
         '''
def invert(d):
    result = {}
    for key, value in d.items():
        if value not in result:
            result[value] = []
        result[value].append(key)
    for value in result:
        result[value].sort()
    return result
''', 'Loop over d.items(). Use the value as the new key and a list as the new value, then sort each list.', '<p>A plain {v: k for k, v in d.items()} loses keys when values repeat. Grouping into lists keeps them all.</p>')
K.assign('shop', 'm', 'A tiny inventory',
         '<p>Write <code>place_order(stock, order)</code>. Both are dicts from item to quantity. If every item of the order is in stock in enough quantity, take the quantities away from stock and return True. Otherwise change nothing and return False. Return the result and stock as a tuple.</p>',
         '''
def place_order(stock, order):
    # your code here
    pass
''', [('place_order({"pen": 5, "ink": 2}, {"pen": 2})', (True, {'pen': 3, 'ink': 2})), ('place_order({"pen": 5}, {"pen": 6})', (False, {'pen': 5})), ('place_order({"pen": 5}, {"cap": 1})', (False, {'pen': 5}))],
         '''
def place_order(stock, order):
    for item, qty in order.items():
        if stock.get(item, 0) < qty:
            return False, stock
    for item, qty in order.items():
        stock[item] = stock[item] - qty
    return True, stock
''', 'Check every item first with stock.get(item, 0). Change the stock only after all checks pass.', '<p>"Check everything, then change everything" keeps the data correct when one item fails. Databases call this a transaction (Advanced 6.2).</p>')

K.must('Dicts', 'Key to value mapping. Keys unique and hashable, values anything. Ordered by insertion since 3.7.')
K.must('Read safely', 'd[k] raises KeyError. d.get(k, default) does not. k in d checks keys only.')
K.must('Change', 'd[k] = v adds or replaces. del d[k], d.pop(k, default), d.popitem() (last added), update, |, |=.')
K.must('Loop', 'for k in d (keys), d.values(), d.items(). Do not add or remove keys while looping, use list(d).')
K.must('Patterns', 'Count: d[k] = d.get(k, 0) + 1 or Counter. Group: dict of lists or defaultdict(list). Two Sum: dict of seen values.')

T = K.topic(
    slug='py-dicts', topic='py-dicts', step=(3, 'Data collections', 'py-c3', 'Store and work with many values: strings, lists, tuples, sets and dictionaries.', 'Beginner'),
    title='Dictionaries: keys, values and hash tables', short='Dictionaries', badge='3.4', minutes=65,
    lead='Look things up by name instead of by position. Learn to make and change dicts, read keys safely, loop over keys, values and items, count and group, nest dicts like JSON, merge them, and see the hash table that finds any key in one step.',
    desc='dict literals and dict(), lookup and KeyError, adding and changing values, del, pop, popitem, update, get and setdefault, looping over keys, values and items, views, RuntimeError when changing size, counting with get and Counter, grouping with defaultdict, nested dicts and JSON, merging with | and update, dict comprehensions, fromkeys, hashable keys and 1 == 1.0 == True, hash tables, collisions, load factor, resizing and the birthday problem.',
    summary='dict basics, get and setdefault, keys values items, counting, grouping, nesting and JSON, merging, hash table internals.',
    keywords=['dictionary', 'dict', 'key value', 'get', 'items', 'Counter', 'defaultdict', 'JSON', 'hash table', 'hashing', 'collision', 'PCEP'],
    recap='<p>A dict finds a value by its key in one step. Count with it, group with it, nest it like JSON, and remember that keys must be hashable and unique.</p>',
    added='2026-11-07', leet=leet_items())
