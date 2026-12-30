# Core Python 3.2: lists. Follows PCEP-30-02 section 3.1 (lists: constructing vectors, indexing and slicing, the
# len() function, list methods append(), insert(), index(), del, iterating through lists with the for loop,
# initializing loops, in and not in operators, list comprehensions, copying and cloning, lists in lists: matrices and
# cubes) and section 3.1's sorting (the bubble sort), checked against the Python 3.14 tutorial section 5.1 and the
# CPython 3.14 source of listobject.c for the growth rule.
from cvkit import Kit, fx, fxs, ladder, scene, note, deep, table, steps, viz, eq
from coreaikit import wwh, versus, recap, src
from pykit import chapter, run, lc, leet, files, grow, leet_items

chapter('py-lists')
K = Kit()

K.code('make', r'''
marks = [72, 45, 91, 38]
mixed = ["Asha", 21, 5.8, True]     # a list can hold any types
empty = []
letters = list("abc")               # list() turns any iterable into a list
numbers = list(range(1, 6))
print(marks, mixed, empty, letters, numbers)
print(len(marks), marks[0], marks[-1], marks[1:3])
print(91 in marks, 50 not in marks)
print(min(marks), max(marks), sum(marks), sum(marks) / len(marks))
''')

K.code('change', r'''
fruits = ["apple", "mango"]
fruits.append("banana")          # add one item at the end
print(fruits)
fruits.insert(1, "kiwi")         # add at position 1, the rest move right
print(fruits)
fruits.extend(["fig", "plum"])   # add every item of another list
print(fruits)
fruits[0] = "grape"              # replace one item
print(fruits)
fruits[1:3] = ["lime"]           # replace a slice, the list can shrink
print(fruits)
''')

K.code('remove', r'''
nums = [10, 20, 30, 20, 40]
nums.remove(20)          # removes the first 20 only
print(nums)
last = nums.pop()        # removes and returns the last item
print(last, nums)
first = nums.pop(0)      # removes and returns the item at index 0
print(first, nums)
del nums[0]              # del removes by index and returns nothing
print(nums)
nums.clear()
print(nums)
try:
    nums.remove(99)
except ValueError as err:
    print("ValueError:", err)
''')

K.code('search', r'''
colours = ["red", "green", "blue", "green"]
print(colours.index("green"))      # first position
print(colours.count("green"))      # how many times
print("pink" in colours)
try:
    colours.index("pink")
except ValueError as err:
    print("ValueError:", err)
''')

K.code('sort', r'''
nums = [5, 2, 9, 1, 7]
nums.sort()                      # changes the list, returns None
print(nums)
nums.sort(reverse=True)
print(nums)

words = ["banana", "Apple", "cherry", "fig"]
print(sorted(words))                    # new list, upper case first
print(sorted(words, key=str.lower))     # ignore case
print(sorted(words, key=len))           # shortest first, ties keep their order
print(words)                            # sorted() did not change words

result = nums.sort()
print(result)                           # a common mistake: sort() gives None
nums.reverse()
print(nums)
''')

K.code('alias', r'''
a = [1, 2, 3]
b = a            # b is another name for the same list
b.append(4)
print(a, b, a is b)

c = a[:]         # a copy (also a.copy() or list(a))
c.append(5)
print(a, c, a is c, a == c)

def add_item(items):
    items.append("new")      # changes the caller's list

shop = ["milk"]
add_item(shop)
print(shop)
''')

K.code('deep', r'''
import copy

grid = [[1, 2], [3, 4]]
shallow = grid.copy()          # new outer list, same inner lists
deep = copy.deepcopy(grid)     # copies everything
grid[0][0] = 99
print(shallow)                 # changed too
print(deep)                    # safe

bad = [[0] * 3] * 3            # three names for one inner list
bad[0][0] = 1
print(bad)
good = [[0] * 3 for _ in range(3)]
good[0][0] = 1
print(good)
''')

K.code('matrix', r'''
matrix = [
    [1, 2, 3],
    [4, 5, 6],
]
print(matrix[1][2])            # row 1, column 2
for row in matrix:
    for value in row:
        print(value, end=" ")
    print()

rows = len(matrix)
cols = len(matrix[0])
turned = []                    # transpose: rows become columns
for c in range(cols):
    new_row = []
    for r in range(rows):
        new_row.append(matrix[r][c])
    turned.append(new_row)
print(turned)
''')

K.code('bubble', r'''
def bubble_sort(items):
    items = items[:]                 # work on a copy
    n = len(items)
    for done in range(n - 1):
        swapped = False
        for i in range(n - 1 - done):
            if items[i] > items[i + 1]:
                items[i], items[i + 1] = items[i + 1], items[i]
                swapped = True
        print("after pass", done + 1, items)
        if not swapped:              # already sorted, stop early
            break
    return items

print(bubble_sort([5, 1, 4, 2, 8]))
''')

K.code('unpack', r'''
point = [3, 7]
x, y = point                     # unpack two items
print(x, y)
first, *rest = [10, 20, 30, 40]  # star takes the rest as a list
print(first, rest)
*start, last = "python"
print(start, last)
x, y = y, x                      # swap without a third name
print(x, y)
squares = [n * n for n in range(1, 6)]     # a list comprehension (more in Core 4.3)
evens = [n for n in range(10) if n % 2 == 0]
print(squares, evens)
''')

K.code('growth', r'''
import sys
items = []
last_size = sys.getsizeof(items)
print("empty list:", last_size, "bytes")
for i in range(20):
    items.append(i)
    size = sys.getsizeof(items)
    if size != last_size:
        print("after", len(items), "items the list grew to", size, "bytes")
        last_size = size
''')

K.lesson('idea', 'What a list is', f'''
<h3>The row of hooks in the kindergarten</h3>
<p>In the cloakroom of a kindergarten there is a row of hooks. Each child has one. The hooks are in a fixed order, and one can say &ldquo;the third from the left&rdquo;. New children get a hook at the end. If somebody moves away, the others move up. And on a hook there can hang a jacket, an umbrella or a bag, the hook does not mind.</p>
<p>A list is such a row. Many things under a single name, in an order that is kept, and it can be changed at any time.</p>
{src('Python 3.14 tutorial section 5.1 and PCEP-30-02 section 3.1.')}
{wwh('A <b>list</b> is an ordered collection of items in square brackets, such as [72, 45, 91]. The items can be of any type and a list can change: you can add, remove and replace items.',
     'With one variable per value, 500 student marks would need 500 names. A list keeps all of them under one name, keeps their order, and lets a loop visit each one. It is the most used collection in Python.',
     'Like a string, each item has an index from 0, and you can slice. Unlike a string, a list is <b>mutable</b>: methods such as append and sort change the list itself. In CPython a list is an array of references to objects, with some spare room at the end so adding is fast.')}
{run('make')}
<p><code>marks</code> is one name for four numbers. The square brackets make the list, the commas separate the elements. In the second list there are a text, a whole number, a decimal number and a True next to each other. That is allowed, even if in practice one usually collects things of the same kind.</p>
<p>The counting is the same as with texts: <code>marks[0]</code> is the first, <code>marks[-1]</code> the last, <code>marks[1:3]</code> a section. What you learnt about house numbers in the last chapter applies here without any change. In the last line you see the four questions that one asks most often of a list of numbers: the smallest, the largest, the sum and the average.</p>
{scene('a shopping list on the fridge', '<p>Your family keeps one shopping list on the fridge. Anyone can add "milk" at the bottom (append), squeeze "eggs" in at the top (insert), cross out "sugar" (remove) or put it in shop order (sort). Everyone looks at the same paper, so a change by one person is seen by all. That last point is exactly how two names for one Python list behave.</p>')}
<h3>Why not simply use many variables</h3>
<p>With <code>mark1</code>, <code>mark2</code> and <code>mark3</code> you could get by for a day. Then a fourth one arrives, and you have to rewrite every line in which something is added up. With a list the line <code>sum(marks)</code> stays the same, no matter whether there are four marks or four thousand. The amount is a matter of the data and no longer a matter of the program.</p>
''', kw=['list', 'mutable', 'square brackets', 'len', 'min max sum', 'in'])

K.lesson('change', 'Adding and changing items', f'''
<h3>The queue at the ice-cream van</h3>
<p>People are standing in a queue. Somebody joins at the end. That is easy, nobody has to move. Then a father lets his daughter in at the second place, and everyone behind her takes a step back. With three people nobody notices. With three thousand a wave runs through the crowd.</p>
{run('change')}
<p>Follow the list line by line. <code>append</code> puts banana at the end. <code>insert(1, ...)</code> squeezes kiwi in at place 1, and mango and banana move back. <code>extend</code> adds a whole second list. <code>fruits[0] = "grape"</code> replaces something without anybody having to move. And the last line is powerful: a section of two elements is replaced by a section with one, so the list becomes shorter.</p>
<p>Here is the big difference to texts. No new list was made in any of these lines. It is always the same row of hooks, only with different things on it.</p>
{table(['Method', 'What it does', 'Cost'], [
    ['append(x)', 'Add x at the end', 'O(1) on average'],
    ['insert(i, x)', 'Add x before index i, the rest move right', 'O(n)'],
    ['extend(items)', 'Add every item of another iterable at the end', 'O(k) for k new items'],
    ['items[i] = x', 'Replace one item', 'O(1)'],
    ['items[a:b] = other', 'Replace a slice with any number of items', 'O(n)']])}
<h3>Suitcase in a suitcase</h3>
<p><code>append</code> and <code>extend</code> get mixed up again and again. Imagine that you have a box with two apples and somebody hands you a bag with two pears. With <code>append</code> you put the whole bag into the box. The box then contains three things: apple, apple, bag. With <code>extend</code> you tip the bag out. The box then contains four pieces of fruit.</p>
{note('append adds one item, even if that item is a list. [1, 2].append([3, 4]) gives [1, 2, [3, 4]]. extend adds the items one by one and gives [1, 2, 3, 4].', 'exam')}
''', kw=['append', 'insert', 'extend', 'replace item', 'slice assignment', 'append vs extend'])

K.lesson('remove', 'Removing items', f'''
<h3>Four ways to leave the queue</h3>
<p>There are different ways to leave a queue. Somebody calls out a name: &ldquo;Mrs Haas, please come forward.&rdquo; Or the attendant says: &ldquo;The last one, please.&rdquo; Or: &ldquo;Number three.&rdquo; Or a thunderstorm comes and everybody leaves.</p>
{run('remove')}
<p><code>remove(20)</code> calls a name. It takes away the first 20 it finds, and the second one stays. <code>pop()</code> takes the last one and hands it over to you. This is important: you can catch the value and go on working with it. <code>pop(0)</code> takes the first one. <code>del</code> takes something away and says nothing. <code>clear()</code> is the thunderstorm.</p>
<p>The last call asks for something that is not there, and the answer is a ValueError. If you are not sure, ask first with <code>in</code>.</p>
{table(['Way', 'Removes', 'Gives back', 'If missing'], [
    ['remove(x)', 'The first item equal to x', 'None', 'ValueError'],
    ['pop()', 'The last item', 'The item', 'IndexError on an empty list'],
    ['pop(i)', 'The item at index i', 'The item', 'IndexError'],
    ['del items[i] or del items[a:b]', 'By index or slice', 'Nothing (it is a statement)', 'IndexError for a single index'],
    ['clear()', 'Everything', 'None', 'Never fails']])}
<h3>Do not saw off the branch you are sitting on</h3>
<p>Imagine a ticket inspector who walks through the train and sends out passengers without a ticket. He counts the seats: seat 4, get out. At this moment everybody behind it moves up by one. The passenger from seat 5 is now sitting on 4. The inspector goes on to seat 5 and has missed somebody.</p>
<p>This is what happens when you remove elements from a list while a <code>for</code> loop is running over it. No error appears. Some elements are simply skipped. The way out: walk over a copy, or build a new list with those that may stay. The second is almost always clearer.</p>
{note('Do not remove items from a list while a for loop is walking over it. The loop skips the item after each removal. Loop over a copy (for x in items[:]) or build a new list instead.', 'warn')}
''', kw=['remove', 'pop', 'del', 'clear', 'ValueError', 'IndexError', 'remove while looping'])

K.lesson('search', 'Finding items', f'''
<h3>The drawer with the loose photos</h3>
<p>In a drawer there are 400 photos in no particular order. You are looking for the one from Naples. There is no other way: you pick up one after another. If you are lucky it is the first one. If you are unlucky it is the last. If it is not there at all, you had all 400 in your hands.</p>
{run('search')}
<p><code>index</code> gives the place of the first hit, <code>count</code> gives the number of hits, <code>in</code> gives only yes or no. All three work through the list from the left. For 400 elements you do not notice it. If you do it in a loop for 100,000 customers, and the list also has 100,000 entries, then you wait. For exactly this case there are sets and dictionaries, and they come in the next two chapters.</p>
{note('x in items checks each item from the left until it finds a match, so it takes O(n) time. For many lookups in a big collection use a set or a dict (Core 3.3 and 3.4), which answer in O(1) on average.', 'tip')}
''', kw=['index', 'count', 'in', 'linear search', 'O(n)'])

K.lesson('sort', 'Sorting: sort() and sorted()', f'''
<h3>Tidying the bookshelf or making a list</h3>
<p>You want to have your books in alphabetical order. You can move the books on the shelf. Then the old order is gone. Or you leave the shelf as it is and write a sorted list on a sheet of paper. Both are sorting. But only in the first case has the shelf changed.</p>
<p><code>sort()</code> moves the books. <code>sorted()</code> writes a new list.</p>
{run('sort')}
<p>The most frequent accident is in the third line from the end. Somebody writes <code>result = nums.sort()</code> and gets None. <code>sort()</code> has done its work in the shelf and has nothing to hand over. Python does this on purpose. It is a hint: here something was changed, not created.</p>
<h3>Sorted by what</h3>
<p>If you say &ldquo;sort these people&rdquo;, the question is: by age, by height, by name? With <code>key</code> you give the answer. <code>key=len</code> sorts words by length. <code>key=str.lower</code> compares the lower case versions, so that Apple does not come before banana only because of its capital letter. The words themselves remain as they are. Only the comparison uses the other version.</p>
<p>Look at the line sorted by length: fig comes first, then Apple, then banana and cherry. Both have six letters, and banana stands in front because it was in front before. Equals keep their order. That is called stable, and it has a pleasant effect. If you sort first by name and then by department, the names within each department remain in order.</p>
{versus('Two ways to sort', ['', 'items.sort()', 'sorted(items)'], [
    ['Changes the original', 'Yes', 'No'],
    ['Returns', 'None', 'A new list'],
    ['Works on', 'Lists only', 'Any iterable: tuples, strings, sets, dict keys'],
    ['Options', 'key=..., reverse=True', 'key=..., reverse=True']],
    'use sorted() when you want to keep the original, sort() when you do not need it and want to save memory.')}
{deep('Timsort and stability', '<p>Python sorts with Timsort (Powersort since Python 3.11), which finds runs that are already in order and merges them. It takes O(n log n) time in the worst case and O(n) when the data is already sorted. It is <b>stable</b>: items with equal keys keep their old order. That is why sorted(words, key=len) keeps "banana" before "cherry": both have 6 letters and "banana" came first.</p>')}
''', kw=['sort', 'sorted', 'key', 'reverse', 'stable sort', 'Timsort', 'None'])

K.lesson('alias', 'Names, aliases and copies', f'''
<h3>One dog with two names</h3>
<p>At home the dog is called Bruno. The neighbour calls him Bear and feeds him in secret. When Bear gets fatter, Bruno gets fatter. Nobody is surprised, because it is the same dog.</p>
<p>With lists almost everybody is surprised at first. <code>b = a</code> does not make a second list. It gives the same list a second name.</p>
{viz('pylist')}
<p>Go through the seven lines and keep an eye on the arrows. a and b lead to the same row. c is a real copy. <code>a.append(4)</code> shows itself in b as well, but not in c. In the last line comes <code>a = a + [5]</code>, and here something else happens: the plus builds a new list, and only the name a moves over to it. From then on a and b go their separate ways.</p>
{run('alias')}
<p>In the first line the 4 appears in both, and <code>a is b</code> says True. <code>is</code> asks whether it is the same dog. <code>==</code> asks whether two dogs look alike. For the copy c <code>is</code> says False.</p>
<p>The last part has consequences for all your future functions. The list <code>shop</code> was handed over to a function, and afterwards there is something new in it, although nothing was returned. The function did not receive a photo of the list but its address.</p>
{wwh('A variable does not hold the list. It holds a <b>reference</b> to the list. b = a gives the same list a second name (an <b>alias</b>).',
     'Copying a big list each time you pass it around would waste time and memory. Sharing is fast and lets a function change a list for its caller.',
     'Use a[:], a.copy() or list(a) when you really want a second, separate list. Use is to check if two names point to the same object, and == to check if two lists have equal items.')}
<h3>A wrong belief: this only happens with lists</h3>
<p>The rule is the same for numbers and texts. They too get a second name. You only never notice it, because a number cannot be changed. A dog that never changes can have as many names as it likes. The surprise needs two things: two names and something that can change.</p>
''', kw=['alias', 'reference', 'copy', 'a[:]', 'is vs ==', 'mutable argument'])

K.lesson('deep', 'Shallow copy, deep copy and lists of lists', f'''
<h3>The copied folder</h3>
<p>You copy a folder with a table of contents. On the sheet it says: &ldquo;Contract: see cabinet 4. Photos: see cabinet 7.&rdquo; You now have two tables of contents. But there is still only one cabinet 4. If somebody replaces the contract, it has been replaced for both.</p>
<p>That is a shallow copy. The outer list is new, but what lies in it are signposts, and they were only copied as signposts.</p>
{run('deep')}
<p>The 1 in the inner list was replaced by 99, and it also appears in the shallow copy. <code>deepcopy</code> on the other hand walks to all the cabinets and copies their contents too. This list shows the old value.</p>
{table(['Way', 'New outer list', 'New inner lists'], [
    ['b = a', 'No', 'No'],
    ['a[:], a.copy(), list(a)', 'Yes', 'No (shallow copy)'],
    ['copy.deepcopy(a)', 'Yes', 'Yes, at every level']])}
<h3>Three mirrors</h3>
<p>The second half contains a mistake that every programmer makes once. Somebody wants a field with three rows of three zeros and writes <code>[[0] * 3] * 3</code>. It looks right when printed. Then they change one place, and there is a 1 in all three rows. There were never three rows. It was one row that was looked at in three mirrors.</p>
<p>For the same thing with real rows you need the version with <code>for _ in range(3)</code>. It carries out the inner part three times and really builds three.</p>
{note('[[0] * 3] * 3 makes one inner list and three references to it, so changing one row changes all three. Build a grid with a comprehension: [[0] * 3 for _ in range(3)].', 'exam')}
''', kw=['shallow copy', 'deep copy', 'deepcopy', 'nested list', '2D list bug'])

K.lesson('matrix', 'Lists in lists: matrices', f'''
<h3>The seating plan</h3>
<p>In a cinema you say &ldquo;row 4, seat 7&rdquo;. You never need more than two numbers. A table in Python is a list of rows, and each row is a list of its own. With the first number you pick the row, with the second the place in it.</p>
{run('matrix')}
<p><code>matrix[1][2]</code> reads like this: take row 1, which is the second one, because counting begins at 0, so 4, 5, 6. From it take place 2, and that is 6.</p>
<p>In the second half rows and columns are swapped. Imagine turning a class photo so that those who were standing next to each other are now standing one behind the other. Outside runs the column, inside the row, and from each row one element is fetched. From two rows of three come three rows of two.</p>
{fxs(fx('Item of a matrix', 'matrix[row][col]', 'The first index picks the row, the second the column.', key=True),
     fx('Transpose', 'T[c][r] = M[r][c]', 'An r &times; c matrix becomes c &times; r.'),
     fx('Number of items', 'rows &times; cols', 'A 3D list (a cube) has rows &times; cols &times; depth items.'))}
''', kw=['matrix', '2D list', 'nested list', 'transpose', 'cube', 'rows columns'])

K.lesson('bubble', 'Bubble sort, step by step', f'''
<h3>The choir lines up by height</h3>
<p>Five singers are to stand in order of height. They only know one rule: look at your right neighbour. If you are taller, swap places. Then the next pair looks. When everyone has had a turn, the tallest is certain to be on the far right, because they won every comparison. Then it starts again from the left, this time without the last place.</p>
{run('bubble')}
<p>In the first pass the 5 wanders one place further until it meets the 8. After the first pass the 8 is at the end, after the second everything is in order. The third pass finds nothing left to swap, and that is why the program can stop. Without this last look it could not know that it is finished.</p>
{wwh('<b>Bubble sort</b> walks through the list and swaps any two neighbours that are in the wrong order. After each pass the largest item left "bubbles" to the end.',
     'It is the easiest sort to understand, which is why the PCEP exam asks about it. It shows the ideas behind every sort: compare, swap, and repeat until nothing is out of order.',
     'Pass k compares n &minus; 1 &minus; k pairs. If a whole pass makes no swap, the list is sorted and we stop.')}
{fxs(fx('Comparisons in the worst case', '(n &minus; 1) + (n &minus; 2) + ... + 1 = n(n &minus; 1)/2', '5 items need at most 10 comparisons, 1,000 items about 500,000. That is O(n<sup>2</sup>).', key=True),
     fx('Best case with the early stop', 'n &minus; 1 comparisons', 'An already sorted list needs one pass.'))}
<p>With 5 singers it is at most 10 comparisons. With 1,000 it is about 500,000, and with a million you would wait for days. Python&rsquo;s own <code>sorted</code> manages a million in well under a second on most computers. That does not make the exercise worthless. It shows you that two programs that do the same thing can be worlds apart.</p>
{note('Never use bubble sort in real code. sorted() is far faster. Learn it to understand sorting and to answer exam questions.', 'tip')}
''', kw=['bubble sort', 'swap', 'pass', 'O(n^2)', 'early stop', 'PCEP sorting'])

K.lesson('unpack', 'Unpacking, swapping and a first look at comprehensions', f'''
<h3>Unpacking the shopping bag</h3>
<p>Two things are in the bag, bread and milk. You take both out in one movement and put each in its place. You do not say: &ldquo;I now take out element number 0.&rdquo;</p>
{run('unpack')}
<p><code>x, y = point</code> is this movement. The number has to fit, otherwise there is an error. If you do not know how many there are, a star takes the rest: <code>first, *rest</code> puts 10 on one side and the other three into a list.</p>
<p>The last lines are an appetiser. <code>[n * n for n in range(1, 6)]</code> builds a list in a single line. Read it from the middle: for each n from 1 to 5 take n times n. That is called a comprehension and gets a section of its own later.</p>
{note('The number of names must match the number of items, unless one name has a star. a, b = [1, 2, 3] raises ValueError: too many values to unpack.', 'exam')}
''', kw=['unpacking', 'star unpacking', 'swap', 'list comprehension', 'ValueError too many values'])

K.lesson('growth', 'How CPython makes append fast', f'''
<h3>The restaurant that always keeps two tables free</h3>
<p>A clever landlord does not set exactly as many tables as there are guests. If he did, he would have to carry furniture with each new guest. He always sets up a few more. Only when these too are taken does he move into the next larger room, and then again with some to spare.</p>
<p>A Python list does the same. It reserves more places than it needs.</p>
{viz('pygrow')}
<p>Step through 30 appends. Most of the time nothing exciting happens: a free place is taken. Only now and then is everything moved into a larger room. The larger the list, the rarer the moves.</p>
{run('growth')}
<p>The size in bytes does not grow with each element but in jumps: after the 1st, the 5th, the 9th and the 17th. In between it stands still. The sixth, seventh and eighth guest find a table that is already laid.</p>
{wwh('A CPython list keeps a block of memory with more slots than it needs right now. len() is the number of slots in use, and the <b>capacity</b> is the number of slots it has.',
     'If the list grew by exactly one slot on every append, each append would copy every item into new memory: n appends would cost about n<sup>2</sup>/2 copies.',
     'When the list is full, CPython grows the capacity to about 1.125 times the new length plus a little (the rule in listobject.c is new = (n + n // 8 + 6) rounded down to a multiple of 4). Copies happen rarely, so the average cost of one append is O(1). This is called <b>amortised</b> O(1).')}
''', kw=['capacity', 'amortised', 'append O(1)', 'over allocation', 'sys.getsizeof', 'listobject.c'])

K.lesson('versus', 'Lists compared with other collections', f'''
<h3>Which container for what</h3>
<p>For soup one takes a plate with a rim, for soup on the way one takes a flask. Both hold soup. Before you store something, ask three questions. Does the order matter? Will something change? How will I look for things?</p>
{versus('Which collection to choose', ['', 'list', 'tuple', 'set', 'dict'], [
    ['Order kept', 'Yes', 'Yes', 'No', 'Yes (insertion order)'],
    ['Can change', 'Yes', 'No', 'Yes', 'Yes'],
    ['Repeats allowed', 'Yes', 'Yes', 'No', 'Keys no, values yes'],
    ['Find an item', 'O(n)', 'O(n)', 'O(1) average', 'O(1) average by key'],
    ['Written as', '[1, 2]', '(1, 2)', '{1, 2}', '{"a": 1}'],
    ['Best for', 'A changing sequence', 'A fixed record', 'Unique items and membership', 'Looking up a value by a key']],
    'start with a list. Switch to a tuple when the data must not change, a set when you test membership often, and a dict when you look things up by name.')}
{table(['Operation', 'Time'], [
    ['items[i], items[i] = x, len, append, pop()', 'O(1)'],
    ['insert(0, x), pop(0), remove(x), x in items, index(x)', 'O(n)'],
    ['sort(), sorted()', 'O(n log n)'],
    ['items[a:b] (copy of k items)', 'O(k)']])}
<p>If you look for things by their place or go through all of them, a list is right. If you look for things by a name, a dictionary is right. If you only want to know whether something is there, a set is right. If it should never change, a tuple is right.</p>
{note('pop(0) and insert(0, x) move every other item. For a queue that adds at one end and removes at the other, use collections.deque, which does both in O(1) (Advanced 4.2).', 'tip')}
''', kw=['list vs tuple', 'list vs set', 'time complexity', 'deque', 'choose collection'])

K.lesson('maths', 'The maths of lists', f'''
<h3>Moving house with the double number of rooms</h3>
<p>Imagine a family that moves each time the house is full, always into a house twice the size. With 1,000 members they have moved at 1, 2, 4, 8 and so on up to 512. Each time everybody who was there had to carry a suitcase. How many suitcases were carried altogether?</p>
<p>1 plus 2 plus 4 up to 512 makes 1,023. That sounds like a lot, but there are 1,000 people. So on average it is about one suitcase each. If the family had moved with every single new member into a house that was one room larger, it would have been about half a million.</p>
{fxs(fx('Average cost of an append (amortised)', '(n + total copies) / n &lt; a small constant', 'With growth by a factor g &gt; 1 the copies form a geometric series n/g + n/g<sup>2</sup> + ... &lt; n/(g &minus; 1).', key=True),
     fx('Bubble sort comparisons', 'n(n &minus; 1)/2', 'The same sum as the triangle loop of Core 2.2.', key=True),
     fx('Number of slices items[a:b] with a &lt; b', 'C(n + 1, 2) = n(n + 1)/2', 'Choose 2 of the n + 1 cut points.'),
     fx('Mean of a list', 'sum(items) / len(items)', 'Undefined for an empty list: guard against ZeroDivisionError.'),
     fx('Binary search steps on a sorted list', '&lfloor;log<sub>2</sub> n&rfloor; + 1', 'A sorted list of 1,000,000 items needs at most 20 checks with bisect (Advanced 4.2).'))}
{steps('Worked example: total copies for 1,000 appends with doubling', [
    'With doubling, copies happen when the list has 1, 2, 4, 8, ..., 512 items.',
    'The copies add up to 1 + 2 + 4 + ... + 512.',
    eq('2<sup>10</sup> &minus; 1 = 1,023 copies, about 1 per append'),
    'CPython grows by about 1.125 instead of 2, which uses less memory and may copy up to about 8 items per append on average. Still a constant, so still O(1).'])}
<p>This way of calculating is called amortised: a rare expensive day is spread over the many cheap ones. You do that yourself when you say that a winter coat costs you 20 euros a year.</p>
''', kw=['amortised analysis', 'geometric series', 'bubble sort maths', 'binary search', 'mean'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>From the hook to the pointer</h3>
{ladder(
    '<p>A list holds many items in order under one name. Use index and slice to read, append to add, and a for loop to visit every item.</p>',
    '<p>Lists change in place. Know append vs extend, remove vs pop vs del, sort vs sorted, and that b = a shares one list. Copy with a[:].</p>',
    '<p>Copies are shallow unless you use deepcopy. Never build a grid with [[0] * n] * n. Know the cost of each method and choose deque, set or dict when a list is slow.</p>',
    '<p>A CPython list is a dynamic array of PyObject pointers with geometric over allocation, giving amortised O(1) append. Sorting uses an adaptive, stable merge sort (Timsort, with the Powersort merge policy since 3.11). Comparison sorts cannot beat &Omega;(n log n) comparisons in the worst case, because n! orders need log<sub>2</sub>(n!) yes or no answers to tell apart.</p>')}
{grow('Make lists, read items with index and slice, add with append and loop over them.',
      'Use every list method correctly, copy lists safely, work with 2D lists and write bubble sort by hand.',
      'Explain references, shallow and deep copies, the cost of each operation and the amortised analysis of append.')}
<h3>A second example: the waiting list of the sailing school</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Tarifa, right at the southern tip of Spain, Lucía runs a sailing school. Each course has eight places, and behind it there is a waiting list. She keeps both as Python lists.</p>
<p>New applications go to the end of the waiting list with <code>append</code>. If somebody cancels, Lucía removes them from the course with <code>remove</code> and fetches the first one from the waiting list with <code>pop(0)</code>. So far everything is smooth.</p>
<p>In June she prepares the July course. She writes <code>july = june</code> and begins to take out people from july who will not be there. The next morning three children are standing at the jetty without life jackets being ready for them. They had also vanished from the June list, because there had only ever been one list with two names. She writes <code>july = june.copy()</code>, and from then on each month has its own.</p>
<p>Then she wants to clear out the waiting list: everybody whose application is older than a year should go. She writes a loop and inside it <code>remove</code>. Of four old applications that stand directly one after another, two remain. The seats had moved up, and the loop had jumped over them. She turns the sentence round. Instead of removing the old ones she collects the recent ones into a new list. The line gets shorter and is right.</p>
<p>Finally she wants the course sorted by age. She writes <code>course = course.sort()</code>, and the course is None. Eight children, all gone, and it was only an equals sign too many. Since then there has been a yellow note on her screen: &ldquo;sort sorts and says nothing.&rdquo;</p>
<h3>What you should take with you</h3>
<ul><li>A list is an ordered row that can be changed. It counts from 0.</li><li><code>append</code> puts in one thing, <code>extend</code> tips out a bag.</li><li><code>b = a</code> is a second name and not a copy. For a copy use <code>a.copy()</code>, and for nested lists <code>copy.deepcopy(a)</code>.</li><li><code>sort()</code> changes the list and gives None. <code>sorted()</code> gives a new list.</li><li>Do not remove anything from a list while you are walking over it. Build a new one.</li><li>At the end a list is fast. At the front and when searching it has to do work.</li></ul>
<p>Something for today: look for a queue or a row in your surroundings and describe three things that happen in it with the words append, insert and pop. At the supermarket checkout you do not have to wait long.</p>
''', kw=['beginner', 'expert', 'dynamic array', 'lower bound sorting', 'Powersort'])

lc(1929, 'Concatenation of Array', 'concatenation-of-array', 'e', 'List repetition', 'The answer is the list followed by itself.', r'''
def get_concatenation(nums):
    return nums + nums
''', [('get_concatenation([1, 2, 1])', [1, 2, 1, 1, 2, 1]), ('get_concatenation([5])', [5, 5])])
lc(66, 'Plus One', 'plus-one', 'e', 'Walk from the right with a carry', 'Start at the last digit. A 9 becomes 0 and the carry moves left. If every digit was 9, put a 1 in front.', r'''
def plus_one(digits):
    digits = digits[:]
    i = len(digits) - 1
    while i >= 0:
        if digits[i] < 9:
            digits[i] = digits[i] + 1
            return digits
        digits[i] = 0
        i = i - 1
    return [1] + digits
''', [('plus_one([1, 2, 3])', [1, 2, 4]), ('plus_one([9, 9])', [1, 0, 0]), ('plus_one([0])', [1])])
lc(27, 'Remove Element', 'remove-element', 'e', 'Two pointers (read and write)', 'Keep a write position. Copy every item that is not val to the write position. Return how many you kept.', r'''
def remove_element(nums, val):
    write = 0
    for read in range(len(nums)):
        if nums[read] != val:
            nums[write] = nums[read]
            write = write + 1
    return write
''', [('remove_element([3, 2, 2, 3], 3)', 2), ('remove_element([0, 1, 2, 2, 3, 0, 4, 2], 2)', 5)])
lc(26, 'Remove Duplicates from Sorted Array', 'remove-duplicates-from-sorted-array', 'e', 'Two pointers', 'The list is sorted, so repeats sit next to each other. Write an item only when it differs from the last one written.', r'''
def remove_duplicates(nums):
    if not nums:
        return 0
    write = 1
    for read in range(1, len(nums)):
        if nums[read] != nums[write - 1]:
            nums[write] = nums[read]
            write = write + 1
    return write
''', [('remove_duplicates([1, 1, 2])', 2), ('remove_duplicates([0, 0, 1, 1, 1, 2, 2, 3, 3, 4])', 5)])
lc(283, 'Move Zeroes', 'move-zeroes', 'e', 'Two pointers', 'Move every non zero item forward to a write position, then fill the rest with zeros.', r'''
def move_zeroes(nums):
    write = 0
    for x in nums:
        if x != 0:
            nums[write] = x
            write = write + 1
    for i in range(write, len(nums)):
        nums[i] = 0
    return nums
''', [('move_zeroes([0, 1, 0, 3, 12])', [1, 3, 12, 0, 0]), ('move_zeroes([0])', [0])])
lc(121, 'Best Time to Buy and Sell Stock', 'best-time-to-buy-and-sell-stock', 'e', 'Running minimum', 'Keep the lowest price so far. Each day, check the profit if you sold today.', r'''
def max_profit(prices):
    lowest = prices[0]
    best = 0
    for price in prices:
        if price < lowest:
            lowest = price
        if price - lowest > best:
            best = price - lowest
    return best
''', [('max_profit([7, 1, 5, 3, 6, 4])', 5), ('max_profit([7, 6, 4, 3, 1])', 0)])
lc(88, 'Merge Sorted Array', 'merge-sorted-array', 'e', 'Three pointers from the back', 'Fill nums1 from its end. Each time place the bigger of the two last items.', r'''
def merge(nums1, m, nums2, n):
    i = m - 1
    j = n - 1
    k = m + n - 1
    while j >= 0:
        if i >= 0 and nums1[i] > nums2[j]:
            nums1[k] = nums1[i]
            i = i - 1
        else:
            nums1[k] = nums2[j]
            j = j - 1
        k = k - 1
    return nums1
''', [('merge([1, 2, 3, 0, 0, 0], 3, [2, 5, 6], 3)', [1, 2, 2, 3, 5, 6]), ('merge([0], 0, [1], 1)', [1])])
lc(118, "Pascal's Triangle", 'pascals-triangle', 'e', 'Build each row from the one above', 'Each row starts and ends with 1. Every inner number is the sum of the two numbers above it.', r'''
def generate(num_rows):
    triangle = []
    for r in range(num_rows):
        row = [1] * (r + 1)
        for c in range(1, r):
            row[c] = triangle[r - 1][c - 1] + triangle[r - 1][c]
        triangle.append(row)
    return triangle
''', [('generate(5)', [[1], [1, 1], [1, 2, 1], [1, 3, 3, 1], [1, 4, 6, 4, 1]]), ('generate(1)', [[1]])])
lc(189, 'Rotate Array', 'rotate-array', 'm', 'Three reversals', 'Reverse the whole list, then reverse the first k items and the rest. Use k % n first.', r'''
def reverse_part(nums, left, right):
    while left < right:
        nums[left], nums[right] = nums[right], nums[left]
        left = left + 1
        right = right - 1


def rotate(nums, k):
    n = len(nums)
    k = k % n
    reverse_part(nums, 0, n - 1)
    reverse_part(nums, 0, k - 1)
    reverse_part(nums, k, n - 1)
    return nums
''', [('rotate([1, 2, 3, 4, 5, 6, 7], 3)', [5, 6, 7, 1, 2, 3, 4]), ('rotate([-1, -100, 3, 99], 2)', [3, 99, -1, -100]), ('rotate([1, 2], 3)', [2, 1])])
lc(75, 'Sort Colors', 'sort-colors', 'm', 'Dutch national flag (three pointers)', 'Keep low, mid and high. A 0 swaps to low, a 2 swaps to high, a 1 just moves mid on.', r'''
def sort_colors(nums):
    low = 0
    mid = 0
    high = len(nums) - 1
    while mid <= high:
        if nums[mid] == 0:
            nums[low], nums[mid] = nums[mid], nums[low]
            low = low + 1
            mid = mid + 1
        elif nums[mid] == 1:
            mid = mid + 1
        else:
            nums[mid], nums[high] = nums[high], nums[mid]
            high = high - 1
    return nums
''', [('sort_colors([2, 0, 2, 1, 1, 0])', [0, 0, 1, 1, 2, 2]), ('sort_colors([2, 0, 1])', [0, 1, 2])])
lc(48, 'Rotate Image', 'rotate-image', 'm', 'Transpose, then reverse each row', 'Swap matrix[r][c] with matrix[c][r] above the diagonal, then reverse every row.', r'''
def rotate_image(matrix):
    n = len(matrix)
    for r in range(n):
        for c in range(r + 1, n):
            matrix[r][c], matrix[c][r] = matrix[c][r], matrix[r][c]
    for row in matrix:
        row.reverse()
    return matrix
''', [('rotate_image([[1, 2, 3], [4, 5, 6], [7, 8, 9]])', [[7, 4, 1], [8, 5, 2], [9, 6, 3]])])
lc(54, 'Spiral Matrix', 'spiral-matrix', 'm', 'Shrinking borders', 'Keep top, bottom, left and right borders. Walk right, down, left and up, moving a border in after each side.', r'''
def spiral_order(matrix):
    result = []
    top = 0
    bottom = len(matrix) - 1
    left = 0
    right = len(matrix[0]) - 1
    while top <= bottom and left <= right:
        for c in range(left, right + 1):
            result.append(matrix[top][c])
        top = top + 1
        for r in range(top, bottom + 1):
            result.append(matrix[r][right])
        right = right - 1
        if top <= bottom:
            for c in range(right, left - 1, -1):
                result.append(matrix[bottom][c])
            bottom = bottom - 1
        if left <= right:
            for r in range(bottom, top - 1, -1):
                result.append(matrix[r][left])
            left = left + 1
    return result
''', [('spiral_order([[1, 2, 3], [4, 5, 6], [7, 8, 9]])', [1, 2, 3, 6, 9, 8, 7, 4, 5]), ('spiral_order([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]])', [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7])])

K.lesson('leetcode', 'LeetCode practice', leet(), kw=['LeetCode', 'two pointers', 'move zeroes', 'best time to buy and sell stock', 'rotate array', 'spiral matrix', "Pascal's triangle"])

K.lesson('recap', 'Chapter summary', f'''
<h3>The chapter in short</h3>
{recap([
    'A <b>list</b> is an ordered, changeable collection in square brackets. Items can be of any type.',
    'Add with append, insert and extend. Remove with remove (by value), pop and del (by index) and clear.',
    'Find with in, index and count. All three walk the list, so they take O(n).',
    '<b>sort()</b> changes the list and returns None. <b>sorted()</b> returns a new list. Both take key and reverse and are stable.',
    'b = a shares one list. a[:], a.copy() and list(a) make a shallow copy, copy.deepcopy makes a full copy.',
    'Build grids with [[0] * n for _ in range(m)], never [[0] * n] * m.',
    'Bubble sort makes at most n(n &minus; 1)/2 comparisons. append is amortised O(1) because CPython keeps spare room.'],
    'Core 3.3 covers tuples (lists that cannot change) and sets (collections of unique items with fast membership).')}
{files('Three tasks: second largest without sorting, rotate a list by k, and flatten a list of lists.')}
''', kw=['summary', 'recap'])

K.quiz('e', 'What is [10, 20, 30][-1]?', ['10', '30', '20', 'IndexError'], 1, 'Last item.', '&minus;1 is the last index.')
K.quiz('e', 'Which method adds one item at the end?', ['add()', 'append()', 'insert()', 'push()'], 1, 'Python has no push.', 'append(x) adds x at the end.')
K.quiz('e', 'What is len([1, [2, 3], 4])?', ['4', '3', '2', '5'], 1, 'The inner list is one item.', 'Three items: 1, [2, 3] and 4.')
K.quiz('m', 'a = [1, 2] then a.append([3, 4]). What is a?', ['[1, 2, 3, 4]', '[1, 2, [3, 4]]', '[[1, 2], [3, 4]]', 'Error'], 1, 'append adds one item.', 'The whole list [3, 4] becomes one item.')
K.quiz('m', 'a = [3, 1, 2] then b = a.sort(). What is b?', ['[1, 2, 3]', '[3, 1, 2]', 'None', 'Error'], 2, 'sort() changes in place.', 'sort() returns None.')
K.quiz('m', 'a = [1, 2] then b = a then b.append(3). What is a?', ['[1, 2]', '[1, 2, 3]', '[3]', 'Error'], 1, 'One list, two names.', 'b is an alias of a.')
K.quiz('m', 'a = [1, 2, 3, 2] then a.remove(2). What is a?', ['[1, 3, 2]', '[1, 3]', '[1, 2, 3]', '[1, 2, 3, 2]'], 0, 'First match only.', 'remove deletes the first 2.')
K.quiz('m', 'g = [[0] * 2] * 2 then g[0][0] = 5. What is g?', ['[[5, 0], [0, 0]]', '[[5, 0], [5, 0]]', '[[5, 5], [0, 0]]', 'Error'], 1, 'Both rows are one list.', 'The outer * copies the reference, not the row.')
K.quiz('h', 'How many comparisons does bubble sort make in the worst case for 6 items (no early stop)?', ['36', '15', '30', '6'], 1, 'n(n &minus; 1)/2.', '6 &times; 5 / 2 = 15.')
K.quiz('h', 'What does sorted(["b", "C", "a"]) give?', ['["a", "b", "C"]', '["C", "a", "b"]', '["a", "C", "b"]', '["C", "b", "a"]'], 1, 'Upper case first.', '"C" (67) is less than "a" (97).')
K.quiz('h', 'Which is O(n) on a list of n items?', ['append(x)', 'pop()', 'insert(0, x)', 'items[5]'], 2, 'Who has to move?', 'Every item moves one place right.')
K.quiz('x', 'In the style of a Stanford CS106A exam: a = [1, 2, 3], b = a, a = a + [4], b += [5]. What are a and b?', ['a = [1, 2, 3, 4], b = [1, 2, 3, 5]', 'both [1, 2, 3, 4, 5]', 'a = [1, 2, 3, 4, 5], b = [1, 2, 3, 5]', 'a = [1, 2, 3, 4], b = [1, 2, 3, 4, 5]'], 0, 'a + [4] makes a new list.', 'After a = a + [4], a and b are different lists. b += [5] changes only the old list.')
K.quiz('x', 'In the style of a CMU 15-112 exam: x = [1, 2, 3, 4], then for v in x: x.remove(v). What is x?', ['[]', '[2, 4]', '[1, 3]', '[4]'], 1, 'The loop skips the item after each removal.', 'Remove 1 (index 0), the loop moves to index 1 which is now 3, remove 3. [2, 4] is left.')

K.calc('e', 'len([1, 2, 3] + [4, 5])?', '5', '3 + 2.', ['+ joins lists.', '3 items and 2 items.', eq('5')], check=len([1, 2, 3] + [4, 5]))
K.calc('e', 'sum([72, 45, 91, 38]) / 4?', '61.5', 'Mean.', ['Sum = 246.', '246 / 4.', eq('61.5')], check=sum([72, 45, 91, 38]) / 4)
K.calc('e', 'len([0] * 7)?', '7', 'Repeat 7 times.', ['[0] has 1 item.', '7 copies.', eq('7')], check=len([0] * 7))
K.calc('m', 'Worst case bubble sort comparisons for 10 items?', '45', 'n(n &minus; 1)/2.', ['n = 10.', '10 &times; 9 / 2.', eq('45')], check=10 * 9 // 2)
K.calc('m', 'Number of items in a 3 &times; 4 &times; 5 cube made of nested lists?', '60', 'Multiply.', ['3 layers.', '4 rows and 5 columns each.', eq('60')], check=3 * 4 * 5)
K.calc('m', 'CPython capacity when a list grows to hold 5 items: (5 + 5 // 8 + 6) rounded down to a multiple of 4.', '8', '11 rounded down.', ['5 // 8 = 0.', '5 + 0 + 6 = 11.', eq('11 rounded down to a multiple of 4 is 8')], check=(5 + (5 >> 3) + 6) & ~3)
K.calc('m', 'Copies with doubling for 64 appends: 1 + 2 + 4 + ... + 32.', '63', 'Geometric series.', ['Six terms.', '2<sup>6</sup> &minus; 1.', eq('63')], check=sum(2 ** i for i in range(6)))
K.calc('h', 'Most checks binary search needs for a sorted list of 1,000 items.', '10', '&lfloor;log<sub>2</sub> n&rfloor; + 1.', ['2<sup>9</sup> = 512 &le; 1,000 &lt; 1,024.', '&lfloor;log<sub>2</sub> 1000&rfloor; = 9.', eq('9 + 1 = 10')], check=(1000).bit_length())
K.calc('h', 'How many different orders can 5 different items be in? A comparison sort must tell them apart.', '120', '5!.', ['5 &times; 4 &times; 3 &times; 2 &times; 1.', 'log<sub>2</sub> 120 is about 6.9, so at least 7 comparisons are needed in the worst case.', eq('120')], check=120)
K.calc('x', 'In the style of a Princeton COS 226 question: a list grows by doubling from capacity 1. How many item copies are made in total while appending 1,000 items?', '1023', 'Copies at 1, 2, 4, ..., 512.', ['A resize happens when an append finds the list full at sizes 1, 2, 4, ..., 512.', 'Each resize copies the items already there.', eq('1 + 2 + ... + 512 = 1,023')], check=sum(2 ** i for i in range(10)))

K.assign('second', 'e', 'Second largest without sorting',
         '<p>Write <code>second_largest(nums)</code> that returns the second largest different value in a list with at least two different values. Use one loop and no sort.</p>',
         '''
def second_largest(nums):
    # your code here
    pass
''', [('second_largest([4, 9, 2, 7])', 7), ('second_largest([5, 5, 3])', 3), ('second_largest([-1, -5])', -5)],
         '''
def second_largest(nums):
    first = None
    second = None
    for x in nums:
        if first is None or x > first:
            second = first
            first = x
        elif x != first and (second is None or x > second):
            second = x
    return second
''', 'Keep two names, first and second. A new biggest pushes the old first down to second.', '<p>This is the running maximum pattern from Core 2.2 with one more name. It takes one pass, O(n), while sorting takes O(n log n).</p>')
K.assign('rot', 'm', 'Rotate a list to the right',
         '<p>Write <code>rotate_right(items, k)</code> that returns a new list with every item moved k places to the right, wrapping round. k can be bigger than the length. An empty list gives [].</p>',
         '''
def rotate_right(items, k):
    # your code here
    pass
''', [('rotate_right([1, 2, 3, 4, 5], 2)', [4, 5, 1, 2, 3]), ('rotate_right([1, 2, 3], 4)', [3, 1, 2]), ('rotate_right([], 3)', [])],
         '''
def rotate_right(items, k):
    if not items:
        return []
    k = k % len(items)
    return items[-k:] + items[:-k] if k else items[:]
''', 'Use k % len(items) first. Then the last k items come first: items[-k:] + items[:-k]. Watch out for k = 0.', '<p>When k is 0, items[-0:] is the whole list, so the k = 0 case needs its own branch. LeetCode 189 asks for the same in place.</p>')
K.assign('flat', 'm', 'Flatten a list of lists',
         '<p>Write <code>flatten(rows)</code> that turns a list of lists into one list with every item in order. [[1, 2], [3], []] becomes [1, 2, 3].</p>',
         '''
def flatten(rows):
    # your code here
    pass
''', [('flatten([[1, 2], [3], []])', [1, 2, 3]), ('flatten([])', []), ('flatten([["a"], ["b", "c"]])', ['a', 'b', 'c'])],
         '''
def flatten(rows):
    result = []
    for row in rows:
        for item in row:
            result.append(item)
    return result
''', 'Two loops: one over the rows and one over the items of each row. Append each item to a new list.', '<p>result.extend(row) does the inner loop for you. The one line version is [item for row in rows for item in row] (Core 4.3).</p>')

K.must('Lists', 'Ordered, changeable, any types. Index from 0, slice like strings. len, min, max, sum, in.')
K.must('Add and remove', 'append (one item), extend (many), insert(i, x). remove(x) first match, pop() last, pop(i), del items[i].')
K.must('Sorting', 'sort() changes the list and returns None. sorted() returns a new list. key= and reverse=. Stable.')
K.must('Copies', 'b = a is the same list. a[:] or a.copy() is a shallow copy. copy.deepcopy for nested lists. [[0]*n for _ in range(m)].')
K.must('Costs', 'append, pop(), index access O(1). insert(0), pop(0), in, remove O(n). Bubble sort n(n-1)/2 comparisons.')

T = K.topic(
    slug='py-lists', topic='py-lists', step=(3, 'Data collections', 'py-c3', 'Store and work with many values: strings, lists, tuples, sets and dictionaries.', 'Beginner'),
    title='Lists: storing, changing, sorting and copying', short='Lists', badge='3.2', minutes=65,
    lead='Keep many values in one place and change them. Learn to make lists, add, remove and find items, sort them two ways, understand names and copies, build matrices, write bubble sort by hand and see how CPython makes append fast.',
    desc='list literals, list(), indexing and slicing, append, insert, extend, slice assignment, remove, pop, del, clear, index, count, in, sort and sorted with key and reverse, stable sorting, aliases, shallow and deep copy, nested lists and matrices, bubble sort, unpacking, star unpacking, first list comprehensions, dynamic array growth and amortised O(1) append, time complexity of list operations.',
    summary='list methods, sort vs sorted, aliases and copies, matrices, bubble sort, unpacking, list growth and costs.',
    keywords=['lists', 'list methods', 'append', 'sort', 'sorted', 'copy', 'deepcopy', 'matrix', 'bubble sort', 'mutable', 'amortised', 'PCEP'],
    recap='<p>A list is an ordered, changeable sequence. Change it with its methods, copy it on purpose, sort it with sort or sorted, and know what each operation costs.</p>',
    added='2026-11-07', leet=leet_items())
