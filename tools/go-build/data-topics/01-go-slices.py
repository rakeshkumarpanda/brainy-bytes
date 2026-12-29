# Data 1.1: arrays and slices. Checked against the Go specification (array types, slice types, slice expressions, full
# slice expressions, append and copy, clear), the Go blog posts "Go Slices: usage and internals" and "Arrays, slices
# (and strings): The mechanics of append", runtime/slice.go (growslice: double below 256 elements, then about 1.25 times
# plus a constant, rounded up to a size class) and the slices package docs (Go 1.21 and newer).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-slices')
K = Kit()

K.lesson('arrays', 'Arrays: a fixed row of boxes', f'''
<h3>The egg box</h3>
<p>An egg box has room for six eggs. There are also boxes for ten and for twelve. But a box for six never becomes a box for seven. If you have a seventh egg, then you need another box. And if somebody asks you to &ldquo;bring a box for six&rdquo;, then it does not help to come with one for ten. It does not fit into the shelf.</p>
<p>In Go an array is such a box. A row of places, all for the same kind of thing, and the number is fixed for ever. It even belongs to the type. <code>[3]int</code> and <code>[4]int</code> are two different kinds of thing, just as six and ten are to the shelf.</p>
{gorun('arrays', """
package main

import "fmt"

func main() {
	var marks [3]int
	marks[0] = 90
	fmt.Println(marks, len(marks))

	days := [...]string{"Mon", "Tue", "Wed"}
	copyOf := days
	copyOf[0] = "Sun"
	fmt.Println(days, copyOf)

	grid := [2][3]int{{1, 2, 3}, {4, 5, 6}}
	fmt.Println(grid[1][2])
}
""", {6: 'An array of 3 ints. Every element starts at zero.',
      10: '[...] lets Go count the elements: the type is [3]string.',
      11: 'Assigning an array copies all of it.',
      12: 'Changing the copy does not change days.',
      15: 'An array of arrays: 2 rows, 3 columns.'})}
<h3>What the output shows</h3>
<p>The first line: <code>[90 0 0] 3</code>. Three places were made, only one was filled. In the others there is 0, because Go cleans each room before it hands over the key. You begin to count at 0, so <code>marks[0]</code> is the first.</p>
<p>In the second something happens that surprises people who come from Python or JavaScript. <code>copyOf := days</code> makes a real copy, all three words. The copy gets &ldquo;Sun&rdquo;, and the original keeps &ldquo;Mon&rdquo;. You have not written a second name on the same box. You have packed a second box with the same eggs.</p>
<p>The grid is a box in which there are boxes. Two rows with three columns each. <code>grid[1][2]</code> is row 1, column 2, counted from 0, so the last one: 6.</p>
<h3>Why you will hardly ever write one</h3>
<p>A box with a fixed size is good if the number never changes. Seven days, twelve months, 32 bytes for a fingerprint. For nearly everything else you do not know the number beforehand. How many orders come today, how many words a text has. For this there are slices. But they stand on arrays, as you will see in a moment, and nobody understands slices who has not seen the egg box.</p>
{note('Indexing past the end is caught. With a constant index the compiler refuses it. With a variable index the program panics with index out of range.', 'warn')}
<h3>What a function gets when you hand it an array</h3>
<p>A baker packs a box with three loaves and gives it to a messenger. In Go the messenger does not get this box. They get a second one, packed exactly the same. If they take a bite out of a loaf, the baker&rsquo;s loaf is whole. This also means that everything has to be packed twice. With three numbers nobody notices. With an array of a million numbers every single call would copy 8 megabytes.</p>
<p>This is the second reason why slices are used nearly everywhere. The frame weighs almost nothing, always 24 bytes on a 64 bit computer, whether there are five elements behind it or five million. A pointer to the first place, a length and a capacity, 8 bytes each.</p>
''', kw=['array', 'fixed length', 'array is a value', 'multi dimensional array', 'index out of range'])

K.lesson('slices', 'Slices: a window on an array', f'''
<h3>The window in the train</h3>
<p>You are standing on the platform, and a long train is stopping in front of you. You are looking through a frame that you hold in your hand. Through it you see coaches 2, 3 and 4. The coaches do not belong to your frame. The person next to you also has a frame, and in it one can see coaches 3 to 6. If somebody paints coach 3 red, then both of you see it red.</p>
<p>This is a slice. It has no elements of its own. It is a frame on an array that lies somewhere else. It consists of three numbers: where does it begin, how many do I see, and how many more are behind it up to the end of the train.</p>
{gorun('slices', """
package main

import "fmt"

func main() {
	nums := []int{10, 20, 30, 40, 50}
	mid := nums[1:4]
	fmt.Println(mid, len(mid), cap(mid))

	mid[0] = 99
	fmt.Println(nums)

	var empty []int
	fmt.Println(empty == nil, len(empty))

	scores := make([]int, 3, 10)
	fmt.Println(scores, len(scores), cap(scores))
}
""", {6: 'A slice literal makes an array and a slice that sees all of it.',
      7: 'nums[1:4] sees elements 1, 2 and 3. Its cap runs to the end of the array: 4.',
      10: 'mid shares the array with nums.',
      11: 'So nums changed too.',
      13: 'A nil slice: no array, len 0. You can still append to it.',
      16: 'make([]T, len, cap) prepares an array with room for 10.'})}
<h3>Three numbers at work</h3>
<p><code>nums</code> sees all five. <code>mid := nums[1:4]</code> begins at place 1 and ends before place 4. So 20, 30, 40. The end is never included. This seems odd at first, but it is practical: 4 minus 1 is 3, so one sees at once how long it is. And <code>nums[:2]</code> and <code>nums[2:]</code> fit together without a gap and without anything being there twice.</p>
<p><code>len(mid)</code> is 3, that is what one sees. <code>cap(mid)</code> is 4. Why four? From place 1 to the end of the train there are four coaches, 20, 30, 40 and 50. The 50 cannot be seen through the frame, but it is there.</p>
<p>Then <code>mid[0] = 99</code>, and <code>nums</code> is <code>[10 99 30 40 50]</code>. The coach was painted, and there is only this one. If you do not remember anything else from this chapter, then remember this line. Whoever gives a slice to a function gives it a frame on the same train. The function can paint your coaches.</p>
<h3>Nothing, empty and prepared</h3>
<p><code>var empty []int</code> is a frame without a train. It is nil, its length is 0, and you can add something to it straight away, one does not have to prepare anything.</p>
<p><code>make([]int, 3, 10)</code> orders a train with ten coaches and gives you a frame in which one can see three. Three zeros are visible, seven are waiting. What this is good for comes in the next section.</p>
{table(['Expression', 'Gives', 'Note'], [
    ['<code>s[i]</code>', 'one element', 'panics if i &gt;= len(s)'],
    ['<code>s[a:b]</code>', 'elements a up to b - 1', 'shares the array'],
    ['<code>s[:b]</code>, <code>s[a:]</code>', 'from the start, to the end', ''],
    ['<code>s[a:b:c]</code>', 'like s[a:b] with cap c - a', 'a later append cannot overwrite past c'],
    ['<code>len(s)</code>, <code>cap(s)</code>', 'visible length, room in the array', '']])}
<h3>Reaching beyond the edge</h3>
<p>If you ask for <code>s[7]</code> and there are only five, then the program stops: &ldquo;index out of range&rdquo;. It is meant to be so. In C you would simply get whatever lies in the memory there, perhaps rubbish, perhaps somebody&rsquo;s password. Many of the great security holes of the last thirty years were precisely this. Go looks at each access. It costs a tiny bit of time, and it is worth it.</p>
<h3>The habit that saves a lot of trouble</h3>
<p>Get used to saying aloud what a cut contains. <code>s[a:b]</code> has b minus a elements, begins with number a, and the one with the number b is not in it. For <code>nums[1:4]</code> this is three elements, numbers 1, 2 and 3. For the last two of any slice you write <code>s[len(s)-2:]</code>. If s has only one element, this goes wrong, because minus 1 comes out. So check the length first whenever the slice comes from outside.</p>
<p>A small calculation: a page of a web shop shows 20 products. Page 3 begins at 40 and ends before 60. If there are only 47 products, then <code>products[40:60]</code> stops the program. One takes the smaller of the two, <code>min(60, len(products))</code>, and gets the seven that are left. This one line is in every program that turns pages.</p>
''', kw=['slice', 'slice header', 'len', 'cap', 'make', 'nil slice', 'shared array', 'slice expression'])

K.lesson('append', 'append and how slices grow', f'''
<h3>Moving into a bigger flat</h3>
<p>A couple lives in a flat with one room. A child comes. They need two, so they move. The boxes are packed, carried over, unpacked, and the old flat is given up. A second child, they need three. If they now moved into a flat with precisely three rooms, they would have to move again at the next one. So they take four. One room stands empty at first, and with the next child nobody has to pack anything.</p>
<p><code>append</code> does precisely this. As long as there is an empty room, the new thing simply goes in. If there is none, a larger flat is looked for, twice the size, everything is carried over, and the old one is given up.</p>
{viz('goslice')}
<h3>Watching the moves</h3>
<p>In the animation we begin with no room at all. 10 arrives: a move, now there is room for one. 20: a move, room for two. 30: a move, room for four. 40 goes in without a move. 50: a move, eight. 60 goes in.</p>
<p>Six things and four moves. This sounds bad, but look at how it goes on. The next move only comes at the ninth, then at the seventeenth, then at the thirty-third. With a million things there are about 40 moves, and on average each thing is carried only a few times. If it moved each time with only one additional room, it would be half a million million carries. The doubling makes the difference between a blink of the eye and several minutes.</p>
<p>Now set the starting capacity to 4. The first four go in without a single move.</p>
{gorun('growth', """
package main

import "fmt"

func main() {
	s := make([]int, 0, 1)
	last := cap(s)
	for i := 0; i < 20; i++ {
		s = append(s, i)
		if cap(s) != last {
			fmt.Println("len", len(s), "cap", cap(s))
			last = cap(s)
		}
	}

	a := []int{1, 2, 3}
	b := make([]int, len(a))
	n := copy(b, a)
	b[0] = 100
	fmt.Println(a, b, n)
}
""", {6: 'Start with room for one int.',
      9: 'Always keep the result of append.',
      10: 'Print only when the capacity changes, which is when a new array was made.',
      18: 'copy copies min(len(dst), len(src)) elements and returns how many.',
      19: 'b has its own array, so a is not changed.'})}
{fx('Growth of a small slice', 'newcap = 2 &times; oldcap   (below 256 elements)', 'Above 256 elements the runtime adds about a quarter each time, then rounds the size up to a memory size class.', key=True)}
<h3>Reading the output</h3>
<p>It begins with room for one. At the second element the room becomes 2, at the third 4, at the fifth 8, at the ninth 16, at the seventeenth 32. Precisely the doubling.</p>
<p>Above 256 elements Go becomes more careful, since with a large flat twice as much would be a lot of empty rooms. Then it is about a quarter more each time.</p>
<p>If you know beforehand that 10,000 are coming, then say so: <code>make([]Order, 0, 10000)</code>. Length 0, room for 10,000. Not a single move. This is the simplest acceleration that exists in Go, and it costs you one number.</p>
<h3>Why one always writes s = append(s, x)</h3>
<p>After a move there is a new address. <code>append</code> gives it back to you. If you do not write it down, then you go on standing in front of the old flat. This is why the left side is needed. Newer versions of the tools complain if you forget it.</p>
<h3>The trap with two frames</h3>
<p>Now it gets tricky. Two frames on the same train. Behind the end of the first there is still room, but precisely there stand things that the second can see. If you now append something to the first, it goes into the place that is &ldquo;free&rdquo;, and the other one sees that something of theirs has been overwritten.</p>
{note('Since Go 1.26, when a slice starts as nil and stays inside its function, the compiler may give it a small 32 byte buffer on the stack. For ints that is room for 4, so the first cap you see can be 4, not 1. The doubling after that is the same.', 'tip')}
{deep('the append aliasing trap', '<p>If two slices share an array and both still have spare capacity, appending to one can overwrite an element the other can see. The full slice expression <code>s[a:b:b]</code> sets cap equal to len, so the next append is forced to copy. Use it when you hand a part of your slice to someone else.</p>')}
<h3>A copy when you need peace</h3>
<p>If you want to be sure that nobody paints your coaches any longer, make a copy. In the program <code>make</code> and <code>copy</code> do this: b gets 100 at the front, a stays 1. Even shorter is <code>slices.Clone(a)</code>. The rule for everyday life: as long as only one person holds the slice, everything is good. If you hand it on and both continue to write, make a copy.</p>
<h3>Calculating what the moves cost</h3>
<p>Take eight elements and begin with no room. Moves take place at elements 1, 2, 3 and 5. At the first there is nothing to carry. At the second one thing is carried, at the third two, at the fifth four. Together seven carries for eight elements. Now take 16 elements: 1 + 2 + 4 + 8 = 15 carries. For 32 it is 31. So however large it gets, each element is carried about once on average. This is what is meant when somebody says that append costs &ldquo;constant time on average&rdquo;.</p>
<p>With one additional room each time it would be 1 + 2 + 3 and so on up to 15 for 16 elements. This is 120. For 1,000 elements 499,500. The same task, the same computer, only a different idea about how large the next flat should be.</p>
<h3>The small third number</h3>
<p>There is a way to protect the neighbour. <code>a := s[0:2:2]</code> has a third number, and it limits the capacity. The frame then claims, &ldquo;Behind me the train ends.&rdquo; If you append something, a move is forced, and the neighbour&rsquo;s coach stays untouched. You will not write this often. But if you give a part of a slice to somebody else&rsquo;s code and do not know what it does with it, then these two characters are cheap insurance.</p>
''', kw=['append', 'capacity growth', 'copy', 'growslice', 'preallocate', 'aliasing'])

K.lesson('tools', 'The slices package and common moves', f'''
<h3>The good knife and the food processor</h3>
<p>For a long time one had to do everything by hand in Go. Looking for something in a list? A loop. Turning it round? A loop. Taking out the largest? A loop. Each was only four lines, and in each a small mistake could be hiding.</p>
<p>Since Go 1.21 there is a food processor in the cupboard, the package <code>slices</code>.</p>
{gorun('pkg', """
package main

import (
	"fmt"
	"slices"
)

func main() {
	prices := []int{250, 99, 400, 99, 120}
	fmt.Println(slices.Contains(prices, 400), slices.Index(prices, 99))
	fmt.Println(slices.Max(prices), slices.Min(prices))

	sorted := slices.Clone(prices)
	slices.Sort(sorted)
	fmt.Println(sorted, prices)

	i, found := slices.BinarySearch(sorted, 250)
	fmt.Println(i, found)

	sorted = slices.Compact(sorted)
	slices.Reverse(sorted)
	fmt.Println(sorted)

	sorted = slices.Delete(sorted, 0, 1)
	fmt.Println(sorted)
}
""", {10: 'Contains and Index search from the start.',
      13: 'Clone makes a copy with its own array, so sorting it leaves prices alone.',
      17: 'BinarySearch needs a sorted slice. It returns the position and whether it was found.',
      20: 'Compact removes equal neighbours, so the two 99s become one.',
      24: 'Delete removes elements 0 up to 1 and returns the shorter slice.'})}
<h3>Going through it with prices</h3>
<p>There are five prices, and 99 occurs twice. Is 400 in it? Yes. Where is the first 99? In place 1. The largest is 400, the smallest 99.</p>
<p>Then <code>Clone</code> and <code>Sort</code>. Sorting changes the thing itself. If you forgot the Clone, then your original would be sorted too, and perhaps somebody was relying on the old order. In the output one sees both side by side, sorted and untouched.</p>
<h3>Looking something up like in a dictionary</h3>
<p><code>BinarySearch</code> finds 250 in place 3. It does not go through from the front. It opens the list in the middle: 120. Too small, so it must be on the right. Again in the middle. This is how you look for a word in a dictionary. With a million entries 20 looks are enough, instead of up to a million.</p>
<p>But this only works if it is sorted. In an unsorted list it looks in the wrong half and says &ldquo;not there&rdquo;, although it is. No error, no warning. So sort first, then search like this.</p>
<p><code>Compact</code> throws out equal neighbours. Neighbours, not all duplicates. This is why one sorts beforehand, so that equal ones stand next to each other. <code>Reverse</code> turns it round, <code>Delete</code> takes out a piece.</p>
{table(['Job', 'Code'], [
    ['Remove element i (order kept)', '<code>s = slices.Delete(s, i, i+1)</code>'],
    ['Insert v at i', '<code>s = slices.Insert(s, i, v)</code>'],
    ['Filter in place', '<code>s = slices.DeleteFunc(s, func(x int) bool { return x &lt; 0 })</code>'],
    ['Stack push, pop', '<code>s = append(s, v)</code>, <code>v, s = s[len(s)-1], s[:len(s)-1]</code>'],
    ['Empty it but keep the array', '<code>s = s[:0]</code>'],
    ['Zero every element', '<code>clear(s)</code>']])}
<h3>What sits in the table</h3>
<p>The fourth line is worth looking at. A pile onto which one puts things and takes them off again from the top, a stack, is nothing but a slice in Go. Put on with append, take off by reading the last one and making the frame one smaller. No extra class, no library.</p>
<p>And <code>s[:0]</code> is a clever trick. The frame is made so small that one sees nothing any more. The train stays there. If you fill it again, no new memory is needed. In programs that process thousands of things per second, one sees this often.</p>
''', kw=['slices package', 'slices.Sort', 'slices.Contains', 'BinarySearch', 'Delete', 'Insert', 'clear', 'stack'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Make a slice, index it, append to it, loop over it with range.</p>',
        '<p>len and cap, sharing arrays, make with capacity, copy, the slices package.</p>',
        '<p>Growth rules, the aliasing trap and full slice expressions, avoiding memory leaks by copying a small part out of a huge array.</p>',
        '<p>Escape analysis of slices, bounds check elimination, and choosing between a slice of structs and a slice of pointers for cache friendly code.</p>')}
{grow('Use slices daily.', 'Know when they share memory.', 'Tune them for speed.')}
<h3>A second example: the marquee of the Ferreira brothers</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>The Ferreira brothers rent out marquees for weddings in Minas Gerais. When a couple says how many guests are coming, it is never the final number. &ldquo;About 40.&rdquo; On the evening there are 130.</p>
<p>In the first year they brought a tent for exactly 40. When the forty-first came, they took it down, fetched one for 41, and put it up. That is a joke, but only just. In truth they fetched one for 60 at nine o&rsquo;clock, and one for 80 at ten. With each change everybody had to stand outside with their plates. The bride did not speak to them any more.</p>
<p>In the second year they learned it. &ldquo;If it gets too small, we fetch one that is twice as large straight away.&rdquo; From 40 to 80 to 160. Twice in one evening and no more. A few tables stood empty. Nobody complained about empty tables. And to the couples who sent them a list beforehand they came with the right one from the start.</p>
<p>After a move there was always somebody who went back to the old place. The uncle with the accordion had been in the toilet when the change took place. He came back to the old spot and played there, all alone in the dark, for ten minutes. &ldquo;You have to say where it is now,&rdquo; says his wife. Since then the younger brother has been calling out after each change, &ldquo;It goes on over THERE.&rdquo;</p>
<p>For a christening they put up one long table. The front half was for the family of the mother, the rear half for that of the father. Each family got a sheet: &ldquo;Your places, 1 to 10.&rdquo; &ldquo;Your places, 11 to 20.&rdquo; When three more came to the mother&rsquo;s family, somebody looked at the sheet, saw that the table goes on after place 10, and sat them down there. The father&rsquo;s family came back from the photograph and found strangers eating their soup. It was the same table all along. Nobody had done anything wrong, they had just added at the end of their own.</p>
<p>&ldquo;Next time, two tables,&rdquo; says the older brother. &ldquo;One for each. Then they can add as many as they like.&rdquo; It costs a tablecloth more.</p>
<p>In the store they keep the number tags for the coats in a wooden box, sorted. If somebody wants number 250, the aunt opens the box in the middle. She finds each one within five seconds. One evening a child tips out the box and puts everything back in quickly. The aunt opens the middle, goes to the right, goes to the left, and says with full conviction, &ldquo;There is no 250.&rdquo; The coat hung there until Tuesday.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A slice is a list that belongs to me.&rdquo; It is a view of something that may also belong to others. In Go nobody warns you when two frames show the same coach. Mostly this is good, since nothing has to be copied and it is quick. But if a value changes that you have not touched, then do not look for a ghost. Look for a second frame.</p>
{task('evens', 'e', 'Keep the even numbers', '<p>Make a new slice that holds only the even numbers of <code>nums</code> and print it. It should print <code>[2 8 10]</code>.</p>', """
package main

import "fmt"

func main() {
	nums := []int{3, 2, 7, 8, 10, 5}
	var evens []int
	fmt.Println(evens)
	_ = nums
}
""", """
package main

import "fmt"

func main() {
	nums := []int{3, 2, 7, 8, 10, 5}
	var evens []int
	for _, n := range nums {
		if n%2 == 0 {
			evens = append(evens, n)
		}
	}
	fmt.Println(evens)
}
""", '[2 8 10]\n', 'Loop with range and append when n % 2 == 0.')}
''', kw=['beginner', 'expert', 'filter slice'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a strip of paper with ten boxes, write numbers in them, and cut a small window out of a second sheet. Lay it over boxes 2 to 5. What is len, what is cap? Now &ldquo;append&rdquo; one more. Where does it land, and what was there before?</p>
<p>Then calculate: you begin with room for 1 and append 100 things. How often does it move? At 2, 3, 5, 9, 17, 33 and 65. Seven times. And how often if you say 100 beforehand? Not at all.</p>
{recap([
    '<b>Arrays</b> have a fixed length that is part of the type, and they are copied on assignment.',
    '<b>Slices</b> are a pointer, a length and a capacity over an array. Slicing shares the array.',
    '<b>append</b> writes in place while there is room, else it copies into a bigger array. Always use s = append(s, ...).',
    '<b>make</b> with a capacity avoids repeated copying. copy and slices.Clone give independent data.',
    '<b>slices</b> package: Sort, Contains, Index, BinarySearch, Max, Min, Reverse, Delete, Insert, Compact. clear zeroes.'],
    'Data 1.2: maps.')}
''', kw=['summary'])

K.quiz('e', 'Are [3]int and [4]int the same type?', ['Yes', 'No, the length is part of the type', 'Only in Go 1.22', 'Only for ints'], 1, 'Length in the type.', 'Arrays of different lengths are different types.')
K.quiz('e', 'What must you do with the result of append?', ['Ignore it', 'Assign it back, usually to the same slice', 'Print it', 'Free it'], 1, 's = append(s, v)', 'append may return a slice over a new array.')
K.quiz('e', 'What is len of a nil slice?', ['nil', '0', '-1', 'It panics'], 1, 'Safe to use.', 'A nil slice has length 0 and you can append to it.')
K.quiz('e', 'Which package gives Sort, Contains and Max for slices?', ['sort only', 'slices', 'strings', 'container'], 1, 'Go 1.21.', 'The slices package works for any element type.')
K.quiz('m', 'nums := []int{10,20,30,40,50}. What is cap(nums[1:4])?', ['3', '4', '5', '2'], 1, 'From index 1 to the end of the array.', 'cap counts from the start of the slice to the end of the array.')
K.quiz('m', 'mid := nums[1:3], then mid[0] = 7. What happens to nums[1]?', ['Nothing', 'It becomes 7', 'It panics', 'It becomes 0'], 1, 'Shared array.', 'Slices made by slicing share the array.')
K.quiz('m', 'A nil []int gets 5 appends one by one. What is the final cap?', ['5', '8', '6', '10'], 1, 'Doubling 1, 2, 4, 8.', 'The fifth append needs a new array of 8.')
K.quiz('m', 'What does copy(dst, src) copy?', ['Always all of src', 'min(len(dst), len(src)) elements', 'cap(dst) elements', 'Nothing if dst is shorter'], 1, 'The shorter length.', 'It stops at the shorter of the two.')
K.quiz('h', 'Why use s[a:b:b] before handing a slice to other code?', ['It sorts it', 'cap equals len, so their append must copy and cannot overwrite your data', 'It is faster', 'It makes it read only'], 1, 'Full slice expression.', 'Limiting capacity stops shared overwrites.')
K.quiz('h', 'You keep a 10 byte slice of a 1 GB file buffer. What is the risk?', ['None', 'The whole 1 GB array stays in memory', 'It panics', 'It becomes nil'], 1, 'The array lives while any slice points at it.', 'Copy the small part out with slices.Clone or copy.')
K.quiz('x', 'Interview: what are the three fields of a slice header?', ['type, value, len', 'pointer, length, capacity', 'start, end, step', 'head, tail, size'], 1, 'ptr, len, cap.', 'The header is three machine words.')

K.calc('e', 's := make([]int, 2, 5). How many more appends fit before a new array?', '3', 'cap minus len.', ['len = 2.', 'cap = 5.', eq('5 - 2 = 3')], check=3)
K.calc('e', 'len of nums[2:5] for a slice of 8 elements?', '3', 'b minus a.', ['a = 2, b = 5.', 'Elements 2, 3, 4.', eq('5 - 2 = 3')], check=3)
K.calc('m', 'cap of s[2:5] when s has cap 8?', '6', 'From index 2 to the end.', ['cap(s) = 8.', 'The slice starts at 2.', eq('8 - 2 = 6')], check=6)
K.calc('m', 'cap of s[2:5:6]?', '4', 'c minus a.', ['a = 2, c = 6.', 'The third index caps it.', eq('6 - 2 = 4')], check=4)
K.calc('h', 's := make([]int, 0, 1), then 20 appends one by one. How many new arrays does append make?', '5', 'Caps 2, 4, 8, 16, 32.', ['Each cap change is a new array.', 'From cap 1: 2, 4, 8, 16 and 32 (to hold the 17th).', eq('5 arrays')], check=5)
K.calc('h', 'Same slice (cap 1, 20 appends). How many elements are copied in total?', '31', 'Copy the old ones at every growth.', ['Copies at growths from cap 1, 2, 4, 8, 16.', '1 + 2 + 4 + 8 + 16.', eq('31 copies')], check=31)

K.must('Arrays', 'Fixed length is part of the type. Copied on assignment and when passed.')
K.must('Slices', 'Header of pointer, len and cap. Slicing shares the array. nil slice is fine to append to.')
K.must('append', 's = append(s, v). New array when full: doubles while small, about 1.25 times later.')
K.must('Copies', 'copy(dst, src) or slices.Clone for independent data. make([]T, 0, n) to preallocate.')
K.must('slices', 'slices.Sort, Contains, Index, BinarySearch, Max, Min, Reverse, Delete, Insert, Compact. clear(s) zeroes.')

T = K.topic(
    slug='go-slices', topic='go-slices', step=(1, 'Collections', 'go-d1', 'Arrays, slices, maps, strings and runes.', 'Beginner'),
    title='Arrays and slices', short='Arrays and slices', badge='1.1', minutes=50,
    lead='Store lists of values: fixed arrays, flexible slices, how append grows them, when two slices share memory, and the slices package.',
    desc='Go arrays, slices, slice header, len, cap, make, append, capacity growth, copy, slice expressions, full slice expression, slices package, Sort, Contains, BinarySearch, Delete, Insert, clear',
    summary='Arrays, slices, len and cap, append growth, copy and the slices package.',
    keywords=['slice', 'array', 'append', 'cap', 'slices'],
    recap='<p>A slice is a small view of an array. append grows it by copying into bigger arrays, so preallocate when you can and copy when you must not share.</p>',
    added='2026-12-03')
