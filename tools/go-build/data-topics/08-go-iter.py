# Data 3.2: iterators and range over functions. Checked against the Go specification (for statements with range over
# function types func(yield func() bool), func(yield func(V) bool) and func(yield func(K, V) bool)), the iter package
# docs (Seq, Seq2, Pull), the Go 1.23 release notes (range over func, slices.All, slices.Values, slices.Collect,
# slices.Sorted, maps.Keys, maps.Values) and the Go 1.24 release notes (strings.Lines, strings.SplitSeq, strings.FieldsSeq).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-iter')
K = Kit()

K.lesson('what', 'Range over a function', f'''
{talk('Since Go 1.23, for range can loop over a function, not just over slices, maps and channels. Such a function is called an iterator. It takes one argument, a function named yield by convention, and calls yield once for each value. The body of your for loop becomes that yield function. When the loop body says break, yield returns false, and the iterator must stop at once. It is like a teacher handing out papers one by one, and stopping the moment a student says that is enough.')}
{viz('goiter')}
{gorun('countdown', """
package main

import "fmt"

func Countdown(n int) func(func(int) bool) {
	return func(yield func(int) bool) {
		for i := n; i >= 1; i-- {
			if !yield(i) {
				return
			}
		}
	}
}

func main() {
	for v := range Countdown(5) {
		if v == 2 {
			break
		}
		fmt.Println(v)
	}
	fmt.Println("lift off")
}
""", {5: 'Countdown returns an iterator: a function that takes yield.',
      8: 'Hand each value to the loop. If yield returns false, stop.',
      16: 'range calls the iterator. The loop body is the yield function.',
      18: 'break makes yield return false.'})}
{note('If an iterator keeps calling yield after it returned false, the program panics. Always check the result of yield.', 'warn')}
''', kw=['iterator', 'range over func', 'yield', 'Go 1.23', 'push iterator', 'break'])

K.lesson('seq', 'iter.Seq and the ready made iterators', f'''
{talk('The iter package gives names to the two common iterator shapes. iter dot Seq of V hands out one value at a time, and iter dot Seq2 of K and V hands out pairs, like index and value or key and value. The standard library now returns these in many places. slices dot All gives index and value, maps dot Keys gives the keys, and slices dot Collect turns any Seq back into a slice. Since Go 1.24 strings dot Lines and strings dot SplitSeq walk over text without building a big slice first.')}
{gorun('stdlib', """
package main

import (
	"fmt"
	"maps"
	"slices"
	"strings"
)

func main() {
	prices := map[string]int{"tea": 20, "coffee": 35, "juice": 50}
	for _, k := range slices.Sorted(maps.Keys(prices)) {
		fmt.Println(k, prices[k])
	}

	for i, v := range slices.All([]string{"a", "b"}) {
		fmt.Print(i, v, " ")
	}
	fmt.Println()

	text := "line one\\nline two\\nline three\\n"
	n := 0
	for line := range strings.Lines(text) {
		n++
		fmt.Print(n, ": ", line)
	}

	parts := slices.Collect(strings.SplitSeq("a,b,c", ","))
	fmt.Println(len(parts), parts)
}
""", {12: 'maps.Keys returns an iter.Seq[string]. slices.Sorted collects and sorts it.',
      16: 'slices.All is an iter.Seq2[int, string]: index and value.',
      23: 'strings.Lines (Go 1.24) yields each line with its newline.',
      28: 'SplitSeq yields the parts one by one. Collect builds a slice.'})}
{table(['Function', 'Gives'], [
    ['<code>slices.All(s)</code>', 'iter.Seq2[int, E]: index and value'],
    ['<code>slices.Values(s)</code>', 'iter.Seq[E]'],
    ['<code>slices.Backward(s)</code>', 'iter.Seq2 from the end'],
    ['<code>slices.Collect(seq)</code>, <code>slices.Sorted(seq)</code>', 'a new slice'],
    ['<code>maps.Keys(m)</code>, <code>maps.Values(m)</code>, <code>maps.All(m)</code>', 'iterators over a map'],
    ['<code>maps.Collect(seq2)</code>', 'a new map'],
    ['<code>strings.Lines</code>, <code>SplitSeq</code>, <code>FieldsSeq</code> (Go 1.24)', 'text pieces without a slice']])}
''', kw=['iter.Seq', 'iter.Seq2', 'slices.All', 'slices.Collect', 'maps.Keys', 'strings.Lines', 'SplitSeq', 'Go 1.24'])

K.lesson('write', 'Writing your own iterators', f'''
{talk('Your own types can offer iterators too. A method named All that returns an iter dot Seq lets people loop over your collection with a plain for range, without knowing how it is stored inside. Iterators can also be chained: a Filter takes a Seq and returns a new Seq that only passes some values on. Nothing runs until a loop pulls the values, so you can even describe an endless sequence, like all the even numbers, and only take the first few.')}
{gorun('custom', """
package main

import (
	"fmt"
	"iter"
)

type Playlist struct {
	songs []string
}

func (p *Playlist) All() iter.Seq2[int, string] {
	return func(yield func(int, string) bool) {
		for i, s := range p.songs {
			if !yield(i+1, s) {
				return
			}
		}
	}
}

func Evens() iter.Seq[int] {
	return func(yield func(int) bool) {
		for n := 0; ; n += 2 {
			if !yield(n) {
				return
			}
		}
	}
}

func Filter[T any](seq iter.Seq[T], keep func(T) bool) iter.Seq[T] {
	return func(yield func(T) bool) {
		for v := range seq {
			if keep(v) && !yield(v) {
				return
			}
		}
	}
}

func main() {
	p := &Playlist{songs: []string{"Song A", "Song B"}}
	for n, s := range p.All() {
		fmt.Println(n, s)
	}

	count := 0
	for v := range Filter(Evens(), func(n int) bool { return n%3 == 0 }) {
		fmt.Print(v, " ")
		count++
		if count == 4 {
			break
		}
	}
	fmt.Println()
}
""", {12: 'An All method returning iter.Seq2 is the usual way to make a type loopable.',
      22: 'An endless iterator: it only stops when yield returns false.',
      32: 'Filter wraps one Seq in another. It runs only when someone loops.',
      42: 'A plain for range over the custom type.',
      47: 'Evens that are also multiples of 3: 0 6 12 18, then break.'})}
{deep('pull iterators', '<p>The iterators above push values into your loop. Sometimes you need to pull values one at a time, for example to walk two sequences side by side. <code>next, stop := iter.Pull(seq)</code> turns a Seq into a next function that returns (value, ok). Call stop when you are done so the iterator can clean up.</p>')}
''', kw=['custom iterator', 'All method', 'Filter', 'lazy sequence', 'infinite iterator', 'iter.Pull'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Loop over slices.All, maps.Keys and strings.Lines with for range.</p>',
        '<p>Write an iterator with yield, iter.Seq and iter.Seq2, collect with slices.Collect.</p>',
        '<p>Chain iterators lazily, stop correctly on false, use iter.Pull for side by side walks.</p>',
        '<p>How the compiler rewrites the loop body into a closure, the cost compared with a plain loop, and when inlining makes it just as fast.</p>')}
{grow('Use iterators.', 'Write them.', 'Chain them efficiently.')}
{task('squares', 'm', 'An iterator of squares', '<p>Write <code>Squares(n int) iter.Seq[int]</code> that yields 1, 4, 9 and so on up to n squared. The program should print <code>[1 4 9 16]</code>.</p>', """
package main

import (
	"fmt"
	"iter"
	"slices"
)

func Squares(n int) iter.Seq[int] {
	return func(yield func(int) bool) {
	}
}

func main() {
	fmt.Println(slices.Collect(Squares(4)))
}
""", """
package main

import (
	"fmt"
	"iter"
	"slices"
)

func Squares(n int) iter.Seq[int] {
	return func(yield func(int) bool) {
		for i := 1; i <= n; i++ {
			if !yield(i * i) {
				return
			}
		}
	}
}

func main() {
	fmt.Println(slices.Collect(Squares(4)))
}
""", '[1 4 9 16]\n', 'Loop from 1 to n and yield i * i, stopping when yield returns false.')}
''', kw=['beginner', 'expert', 'squares iterator'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Range over func</b> (Go 1.23): the loop body becomes yield. break makes yield return false.',
    '<b>Shapes</b>: iter.Seq[V] for values, iter.Seq2[K, V] for pairs.',
    '<b>Library</b>: slices.All, Values, Backward, Collect, Sorted, maps.Keys, Values, All, strings.Lines and SplitSeq (Go 1.24).',
    '<b>Your own</b>: an All method returning a Seq, lazy Filter chains, endless sequences.',
    '<b>Rules</b>: always stop when yield returns false. iter.Pull for pulling values.'],
    'Concurrency: goroutines.')}
''', kw=['summary'])

K.quiz('e', 'Since which version can for range loop over a function?', ['Go 1.18', 'Go 1.23', 'Go 1.21', 'Go 1.0'], 1, 'Iterators.', 'Go 1.23 added range over func.')
K.quiz('e', 'What is the function passed to an iterator usually called?', ['next', 'yield', 'emit', 'send'], 1, 'Convention.', 'It is named yield.')
K.quiz('e', 'Which type hands out pairs?', ['iter.Seq', 'iter.Seq2', 'iter.Pair', 'iter.Map'], 1, 'Two values.', 'Seq2[K, V].')
K.quiz('e', 'What does slices.Collect do?', ['Sorts', 'Builds a slice from a Seq', 'Deletes', 'Counts'], 1, 'Gather.', 'It collects the values into a new slice.')
K.quiz('m', 'What does yield return after the loop body runs break?', ['true', 'false', 'nil', 'It panics'], 1, 'Stop signal.', 'false tells the iterator to stop.')
K.quiz('m', 'What happens if an iterator calls yield again after false?', ['Nothing', 'The program panics', 'The loop restarts', 'It is ignored'], 1, 'Broken contract.', 'The runtime detects it and panics.')
K.quiz('m', 'What does maps.Keys return in Go 1.23 and newer?', ['A sorted []K', 'An iter.Seq[K]', 'A map', 'A channel'], 1, 'An iterator.', 'Wrap it in slices.Sorted for a sorted slice.')
K.quiz('m', 'Which Go 1.24 function walks text line by line?', ['strings.Split', 'strings.Lines', 'bufio.Lines', 'strings.Each'], 1, 'New in 1.24.', 'strings.Lines returns an iter.Seq[string].')
K.quiz('h', 'Can an iterator be endless?', ['No', 'Yes, it runs until yield returns false', 'Only with goroutines', 'Only Seq2'], 1, 'Lazy.', 'Values are made only when the loop asks.')
K.quiz('h', 'What is iter.Pull for?', ['Faster loops', 'Getting values one at a time with a next function', 'Parallel loops', 'Sorting'], 1, 'Pull style.', 'It returns next and stop functions.')
K.quiz('x', 'Interview: why add iterators when channels can also stream values?', ['They are the same', 'Iterators need no goroutine or synchronisation, so they are far cheaper and stop cleanly', 'Channels are deprecated', 'Iterators are parallel'], 1, 'Cost.', 'A channel based generator needs a goroutine and can leak it.')

K.calc('e', 'Countdown(5) with break at 2. How many numbers are printed?', '3', '5, 4, 3.', ['5, 4 and 3 print.', 'At 2 it breaks.', eq('3 numbers')], check=3)
K.calc('e', 'slices.Collect(Squares(4)). What is the last element?', '16', '4 squared.', ['1, 4, 9, 16.', 'Last is 4 &times; 4.', eq('16')], check=16)
K.calc('m', 'Evens filtered to multiples of 3, first 4 values. What is their sum?', '36', '0, 6, 12, 18.', ['0 + 6 = 6.', '6 + 12 = 18.', eq('18 + 18 = 36')], check=36)
K.calc('m', 'How many times does the Countdown(5) iterator call yield when the loop breaks at 2?', '4', 'It yields 5, 4, 3, 2.', ['yield(5), yield(4), yield(3) return true.', 'yield(2) returns false.', eq('4 calls')], check=4)
K.calc('h', 'strings.SplitSeq("a,b,c,d", ",") collected. len?', '4', 'Commas plus one.', ['3 commas.', 'Parts = 3 + 1.', eq('4')], check=4)
K.calc('h', 'Evens up to the 4th multiple of 3 (0, 6, 12, 18). How many even numbers did Evens produce in total?', '10', '0 to 18 in steps of 2.', ['0, 2, 4 ... 18.', '18 / 2 + 1.', eq('10 values')], check=10)

K.must('Range over func', 'for v := range seq calls seq(yield). The body is yield. break makes yield return false.')
K.must('Types', 'iter.Seq[V] is func(yield func(V) bool). iter.Seq2[K, V] for pairs.')
K.must('Library', 'slices.All, Values, Backward, Collect, Sorted, maps.Keys, Values, All, Collect, strings.Lines, SplitSeq, FieldsSeq.')
K.must('Writing', 'Return a func(yield ...) bool loop. Check yield, return on false. All() methods make types loopable.')
K.must('Pull', 'next, stop := iter.Pull(seq). Call stop when done.')

T = K.topic(
    slug='go-iter', topic='go-iter', step=(3, 'Generic code and iteration', 'go-d3', 'Generics, generic methods and iterators.', 'Advanced'),
    title='Iterators and range over functions', short='Iterators', badge='3.2', minutes=40,
    lead='Loop over anything with for range: how yield works, iter.Seq and Seq2, the iterators in slices, maps and strings, and writing lazy iterators of your own.',
    desc='Go iterators, range over func, yield, iter.Seq, iter.Seq2, iter.Pull, slices.All, slices.Values, slices.Collect, slices.Sorted, maps.Keys, maps.Values, strings.Lines, strings.SplitSeq, Go 1.23, Go 1.24, lazy sequences',
    summary='Range over functions, yield, iter.Seq, library iterators and custom iterators.',
    keywords=['iterator', 'yield', 'iter.Seq', 'range over func', 'slices.Collect'],
    recap='<p>An iterator is a function that pushes values into your loop through yield. The standard library now offers them for slices, maps and strings.</p>',
    added='2026-12-03')
