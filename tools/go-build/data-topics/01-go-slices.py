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
{talk('An array is a row of boxes of one type, and its length is part of its type. A box of 6 eggs and a box of 12 eggs are different products, and in the same way [3]int and [4]int are different types. Arrays are values: when you assign one array to another, or pass it to a function, Go copies every element. That is why you rarely use arrays directly. You use slices, which sit on top of arrays.')}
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
{note('Indexing past the end is caught. With a constant index the compiler refuses it. With a variable index the program panics with index out of range.', 'warn')}
''', kw=['array', 'fixed length', 'array is a value', 'multi dimensional array', 'index out of range'])

K.lesson('slices', 'Slices: a window on an array', f'''
{talk('A slice is a small description of part of an array: a pointer to the first element, a length, and a capacity. Think of a train ticket that says start at coach 2 and you may use 3 coaches. The coaches belong to the train, not to the ticket. Many slices can look at the same array, so a change made through one slice is seen through the others. len is how many elements you can see, and cap is how far you could grow before running out of array.')}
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
{table(['Expression', 'Gives', 'Note'], [
    ['<code>s[i]</code>', 'one element', 'panics if i &gt;= len(s)'],
    ['<code>s[a:b]</code>', 'elements a up to b - 1', 'shares the array'],
    ['<code>s[:b]</code>, <code>s[a:]</code>', 'from the start, to the end', ''],
    ['<code>s[a:b:c]</code>', 'like s[a:b] with cap c - a', 'a later append cannot overwrite past c'],
    ['<code>len(s)</code>, <code>cap(s)</code>', 'visible length, room in the array', '']])}
''', kw=['slice', 'slice header', 'len', 'cap', 'make', 'nil slice', 'shared array', 'slice expression'])

K.lesson('append', 'append and how slices grow', f'''
{talk('append adds elements to the end of a slice and gives back the slice to use from now on. If the array has room, append writes into it. If it is full, append makes a bigger array, copies everything over, and returns a slice of the new array. That is why you must always write s equals append of s. Watch the animation: while the slice is small, the array doubles each time it fills up. When you know roughly how many items you will add, make the slice with that capacity and no copying is needed.')}
{viz('goslice')}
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
{note('Since Go 1.26, when a slice starts as nil and stays inside its function, the compiler may give it a small 32 byte buffer on the stack. For ints that is room for 4, so the first cap you see can be 4, not 1. The doubling after that is the same.', 'tip')}
{deep('the append aliasing trap', '<p>If two slices share an array and both still have spare capacity, appending to one can overwrite an element the other can see. The full slice expression <code>s[a:b:b]</code> sets cap equal to len, so the next append is forced to copy. Use it when you hand a part of your slice to someone else.</p>')}
''', kw=['append', 'capacity growth', 'copy', 'growslice', 'preallocate', 'aliasing'])

K.lesson('tools', 'The slices package and common moves', f'''
{talk('Since Go 1.21 the standard library has a slices package with the everyday jobs ready made: sort, search, find an element, reverse, remove, and find the biggest or smallest. Before it, people wrote little loops for all of these. There is also a built in function clear, which sets every element to its zero value. Use these helpers and your code will be shorter and easier to read.')}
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
{table(['Job', 'Code'], [
    ['Remove element i (order kept)', '<code>s = slices.Delete(s, i, i+1)</code>'],
    ['Insert v at i', '<code>s = slices.Insert(s, i, v)</code>'],
    ['Filter in place', '<code>s = slices.DeleteFunc(s, func(x int) bool {{ return x &lt; 0 }})</code>'],
    ['Stack push, pop', '<code>s = append(s, v)</code>, <code>v, s = s[len(s)-1], s[:len(s)-1]</code>'],
    ['Empty it but keep the array', '<code>s = s[:0]</code>'],
    ['Zero every element', '<code>clear(s)</code>']])}
''', kw=['slices package', 'slices.Sort', 'slices.Contains', 'BinarySearch', 'Delete', 'Insert', 'clear', 'stack'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Make a slice, index it, append to it, loop over it with range.</p>',
        '<p>len and cap, sharing arrays, make with capacity, copy, the slices package.</p>',
        '<p>Growth rules, the aliasing trap and full slice expressions, avoiding memory leaks by copying a small part out of a huge array.</p>',
        '<p>Escape analysis of slices, bounds check elimination, and choosing between a slice of structs and a slice of pointers for cache friendly code.</p>')}
{grow('Use slices daily.', 'Know when they share memory.', 'Tune them for speed.')}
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
