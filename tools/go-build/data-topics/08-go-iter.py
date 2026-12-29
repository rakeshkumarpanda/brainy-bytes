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
<h3>The sushi conveyor belt</h3>
<p>In some restaurants small plates go round on a belt. There is a cook in the middle. They put one plate on it, you take it, eat it, and look for the next. If you say, &ldquo;Thank you, I have had enough,&rdquo; the cook stops. They do not prepare 40 plates beforehand and hope that you eat them all.</p>
<p>In the restaurant next door everything is brought at once. The table is full, half of it gets cold, and half of it is thrown away.</p>
<p>Up to now you had the second restaurant. A function gives you a slice, the whole list, finished. If you only need the first three out of a million, bad luck, all of them have been produced. Since Go 1.23 there is the belt. It is called an iterator.</p>
{viz('goiter')}
<h3>Who does what</h3>
<p>In the animation the cook is called <code>Countdown</code> and the plates are 5, 4, 3, 2, 1. The cook calls <code>yield(5)</code>. This means, &ldquo;Here, a five.&rdquo; Your loop takes it, prints it, and says <code>true</code>, &ldquo;carry on&rdquo;. Then comes the four, then the three. At the two your loop says <code>break</code>. The cook gets a <code>false</code> and stops immediately. The one is never made.</p>
<p>Set the break to 0. Then nobody says stop, the cook gets to the end and stops by themselves.</p>
<p>Watch the order carefully. It goes back and forth. One plate, one bite, one plate, one bite. Never two plates one after the other.</p>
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
<h3>Reading the strange signature</h3>
<p><code>func(yield func(int) bool)</code>. This looks frightening. Take it slowly. It is a function. It gets something, and this something is again a function, called yield. One gives yield a number, and gets back a yes or no.</p>
<p>What is yield? It is the body of your loop. Go cuts out what stands between the curly brackets of your <code>for</code>, makes a function out of it, and hands it to the cook. The cook calls it for each plate. If you write <code>break</code>, then Go turns it into a <code>return false</code>. You see nothing of it. In your code there is a perfectly ordinary loop, and 5, 4, 3 and &ldquo;lift off&rdquo; come out.</p>
<h3>The one duty of the cook</h3>
<p>If yield says false, then stop. Immediately. If the cook goes on serving nevertheless, Go stops the program. This is why <code>if !yield(i) {{ return }}</code> stands everywhere. Learn this line by heart, then you can write iterators.</p>
{note('If an iterator keeps calling yield after it returned false, the program panics. Always check the result of yield.', 'warn')}
<h3>Writing it without the for</h3>
<p>It helps to do once by hand what Go does for you. Instead of the loop one could write a small function with the name <code>body</code>. It gets a number v. If v is 2, it returns false. Otherwise it prints v and returns true. And then one calls <code>Countdown(5)(body)</code>. This is precisely the same. The loop body has become a function, break has become false, and reaching the end of the body has become true.</p>
<p>Nobody writes it like this. But once you have seen it, the signature loses its terror. And you understand why in older Go code there are functions called <code>Walk</code> or <code>Range</code> that want to be given such a function. People did this for a long time by hand. Since Go 1.23 there is a nice way of writing it.</p>
<h3>Two seconds or no time at all</h3>
<p>Suppose that producing one value costs 1 millisecond, because something has to be calculated or fetched. The list has 10,000 values, and you are looking for the first that fits. It is number 12. With a slice all 10,000 are produced first, so 10 seconds, and then one looks. With an iterator 12 are produced, so 12 milliseconds. Nothing in the calculation has become faster. It is only that the unnecessary is not done.</p>
''', kw=['iterator', 'range over func', 'yield', 'Go 1.23', 'push iterator', 'break'])

K.lesson('seq', 'iter.Seq and the ready made iterators', f'''
<h3>A connection that everybody knows</h3>
<p>A belt is only useful if your chair is the right height for it. In the package <code>iter</code> there are therefore two agreed shapes. <code>iter.Seq[V]</code>: a single plate comes each time. <code>iter.Seq2[K, V]</code>: two things at once, a plate and a label. Everything that has one of these shapes can be put behind a <code>for range</code>.</p>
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
<h3>What comes along on the belt</h3>
<p><code>maps.Keys(prices)</code> serves the keys of the map one after the other, in any order. <code>slices.Sorted</code> collects them all and sorts them. So coffee, juice, tea, with 35, 50 and 20. In one line there is what needed five in the chapter on maps.</p>
<p><code>slices.All</code> serves pairs, number and value. 0a and 1b.</p>
<p><code>strings.Lines</code> cuts a text into lines. In the past <code>strings.Split</code> did this and made a finished list out of it. With a text of three lines this does not matter. With a log file of 2 gigabytes it does. With the belt there is only ever one line in your hand.</p>
<p><code>strings.SplitSeq</code> cuts at the comma, and <code>slices.Collect</code> makes a real slice out of it again. 3 pieces, a, b, c. This is the way back: from the belt onto the plate, when you need everything together.</p>
{table(['Function', 'Gives'], [
    ['<code>slices.All(s)</code>', 'iter.Seq2[int, E]: index and value'],
    ['<code>slices.Values(s)</code>', 'iter.Seq[E]'],
    ['<code>slices.Backward(s)</code>', 'iter.Seq2 from the end'],
    ['<code>slices.Collect(seq)</code>, <code>slices.Sorted(seq)</code>', 'a new slice'],
    ['<code>maps.Keys(m)</code>, <code>maps.Values(m)</code>, <code>maps.All(m)</code>', 'iterators over a map'],
    ['<code>maps.Collect(seq2)</code>', 'a new map'],
    ['<code>strings.Lines</code>, <code>SplitSeq</code>, <code>FieldsSeq</code> (Go 1.24)', 'text pieces without a slice']])}
<h3>When you need the slice after all</h3>
<p>On a belt a plate goes past once. You cannot say, &ldquo;Give me the seventh.&rdquo; You do not know how many there will be. You cannot sort it without waiting for all of them. As soon as you need one of these three, collect with Collect. It is not a defeat. It is just that you decide it now, instead of always having to pay for it.</p>
<h3>Getting the largest three</h3>
<p>A typical task: from the map with the prices you want the names of everything that costs more than 30, sorted. <code>maps.All</code> serves pairs, name and price. In a loop you append the names that are expensive enough to a slice, then sort. Coffee and juice are left.</p>
<p>Or a log file: <code>for line := range strings.Lines(text)</code>, and in the loop you count those that begin with &ldquo;ERROR&rdquo;. You never need the list of all lines, so none is ever created. If you used <code>Split</code> for it, then for a file with 3 million lines a list with 3 million entries would be made, 16 bytes for each, so 48 megabytes only for the list. And after counting it is thrown away.</p>
<p>You do not have to learn the names in the table. Remember the pattern. What serves is called All, Keys, Values. What collects is called Collect or Sorted.</p>
''', kw=['iter.Seq', 'iter.Seq2', 'slices.All', 'slices.Collect', 'maps.Keys', 'strings.Lines', 'SplitSeq', 'Go 1.24'])

K.lesson('write', 'Writing your own iterators', f'''
<h3>The street with the letter boxes</h3>
<p>A postwoman knows her street. She knows that house 7 has its entrance at the back, and that the letter box of number 9 hangs on the fence. A replacement asks her, &ldquo;Tell me one after the other where I have to go.&rdquo; She does not hand over her notes. She walks ahead and says, &ldquo;Here. And here. And here.&rdquo;</p>
<p>A type of your own can do the same thing. How it is organised inside is its own affair. It has a method <code>All</code>, and whoever wants to go through everything uses it.</p>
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
<h3>Going through a playlist</h3>
<p><code>Playlist</code> has songs in a slice, but one cannot see it from the outside. <code>All</code> serves number and title, and it counts from 1 because people do so. Whoever uses it writes <code>for n, s := range p.All()</code> and gets 1 Song A, 2 Song B. If next year the songs lie in a database, then nothing changes for them.</p>
<h3>An endless belt</h3>
<p><code>Evens</code> serves the even numbers. All of them. In the loop there is no end. With a slice this would be impossible, the memory would be full after a few seconds. As a belt it is no problem, since each number is only made when somebody asks for it. The end comes from whoever eats.</p>
<h3>Somebody at the belt who takes things off</h3>
<p><code>Filter</code> sits between the cook and you. It looks at each plate and lets only certain ones through. In the program those that are divisible by 3. From 0, 2, 4, 6, 8, 10, 12 and so on, 0, 6, 12 and 18 remain. After the fourth the loop says stop. The filter passes this on to the cook, and the cook stops.</p>
<p>How many numbers were made? From 0 to 18 in steps of two, these are ten. Not one too many. Count it yourself.</p>
<p>One can hang as many such stations in a row as one likes. Read a line, drop the empty ones, cut them up, keep only the errors. Each station has five lines, each can be tested on its own, and with a file of 2 gigabytes only one line is ever in the memory.</p>
{deep('pull iterators', '<p>The iterators above push values into your loop. Sometimes you need to pull values one at a time, for example to walk two sequences side by side. <code>next, stop := iter.Pull(seq)</code> turns a Seq into a next function that returns (value, ok). Call stop when you are done so the iterator can clean up.</p>')}
<h3>Tidying up belongs to it</h3>
<p>If the cook opened a file at the beginning, it has to be closed again, even if somebody says stop halfway through. A <code>defer file.Close()</code> at the top of the iterator does this. It runs when the function is left, no matter for which reason. This is a great advantage over a channel, where one often ends up with somebody who stands at the stove for ever and waits for a guest who left long ago.</p>
<h3>Two mistakes that everybody makes once</h3>
<p>The first: forgetting to look at what yield answers. <code>yield(v)</code> alone in a line, without the if. As long as nobody stops early, everything works. Then somebody writes a break in their loop, and the program goes down with &ldquo;range function continued iteration after function for loop body returned false&rdquo;. Go is strict here, and it is right.</p>
<p>The second: an iterator that can only be used once. If your <code>All</code> reads from an open file, then the first loop gets all the lines and the second gets none, since the file is at its end. This is not forbidden. But write it in the comment above it. Most people assume that they can begin at the front again, as they can with a slice.</p>
<h3>Naming</h3>
<p>By custom the method that serves everything is called <code>All</code>. <code>Backward</code> goes from the back. If one can choose, then the name says what comes, <code>Lines</code>, <code>Words</code>, <code>Orders</code>. A name beginning with &ldquo;Get&rdquo; or ending in &ldquo;Iterator&rdquo; is not usual in Go. One reads the whole line, <code>for order := range shop.Orders()</code>, and it should sound like a sentence.</p>
''', kw=['custom iterator', 'All method', 'Filter', 'lazy sequence', 'infinite iterator', 'iter.Pull'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
<h3>Pull instead of push</h3>
<p>Njeri between the two storytellers does what <code>iter.Pull</code> does. Normally the cook pushes, and your loop has to take what comes. But if you want to merge two sorted lists into one, then you have to look at both front plates and take the smaller one. With a loop over one belt this does not work, because the other one does not wait.</p>
<p><code>next, stop := iter.Pull(seq)</code> turns the belt round. Now you say <code>next()</code> and get one plate and a yes or no. For the second belt you do the same. You compare, take the smaller, and call <code>next</code> only on this side. And at the end <code>stop()</code>, best written with <code>defer</code> straight away, so that both of the cooks can go home.</p>
<p>Say that in one belt there are 1, 4, 9 and in the other 2, 3, 10. Front plates 1 and 2: take 1. Then 4 and 2: take 2. 4 and 3: take 3. 4 and 10: take 4. 9 and 10: take 9. In the end 10. Six comparisons at most, and never more than two numbers in your hand, even if in each belt there were a million. This is how large files are sorted that do not fit into the memory. One sorts small pieces, writes them away, and then lets the belts run side by side.</p>
{ladder('<p>Loop over slices.All, maps.Keys and strings.Lines with for range.</p>',
        '<p>Write an iterator with yield, iter.Seq and iter.Seq2, collect with slices.Collect.</p>',
        '<p>Chain iterators lazily, stop correctly on false, use iter.Pull for side by side walks.</p>',
        '<p>How the compiler rewrites the loop body into a closure, the cost compared with a plain loop, and when inlining makes it just as fast.</p>')}
{grow('Use iterators.', 'Write them.', 'Chain them efficiently.')}
<h3>A second example: Grandmother Nyambura&rsquo;s stories</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the evening Grandmother Nyambura tells stories in Nyeri, in the highlands of Kenya. There are eleven grandchildren. When a visitor from the radio comes, he wants to have &ldquo;all the stories&rdquo;. &ldquo;How many are there?&rdquo; he asks. She laughs. &ldquo;I do not know. I make the next one when you have heard this one.&rdquo;</p>
<p>This makes him nervous. He has a tape for 60 minutes. &ldquo;Then I tell until you raise your hand,&rdquo; she says. After four stories he raises it. She stops in the middle of a breath, and there is no fifth one anywhere.</p>
<p>The visitor before him was from a publishing house. He had wanted to have everything written down before he read the first one. It took two years, it became a book of 600 pages, and he read three.</p>
<p>The grandchildren have rules. After each story she looks round. If somebody nods, it goes on. If all are asleep, she stops. Once she did not look and went on telling for an hour to eleven sleeping children. &ldquo;This does not happen to you twice,&rdquo; says her daughter. &ldquo;She was so annoyed that she did not tell anything on the next evening.&rdquo;</p>
<p>Little Wambui does not like the stories with the hyena. So her older brother sits down next to her. When a story begins with a hyena, he covers her ears. Grandmother does not know about it. She tells as always. With Wambui only those without a hyena arrive. A cousin listens only to every second one, because he has to look after the goats in between. Both arrangements work at the same time, and nobody had to ask Grandmother to tell differently.</p>
<p>One granddaughter, Njeri, is studying. She wants to compare Grandmother&rsquo;s stories with those of the neighbour. For this it is not enough that somebody tells and tells. She needs one from here, then one from there, then again one from here. So she sits down between the two and says each time, &ldquo;Now you.&rdquo; And at the end she says to both, &ldquo;Thank you, that was it,&rdquo; because otherwise one of them would still be sitting there waiting for the sign.</p>
<p>&ldquo;And if I want to hear the third one again?&rdquo; asks Wambui. &ldquo;Then I have to begin at the front,&rdquo; says Grandmother. &ldquo;Or you write it down.&rdquo; Njeri has written down seven. For these one can say, &ldquo;Number three, please.&rdquo; For the others one has to come in the evening.</p>
<p>At the front, beside her chair, there is always a lamp. When the evening is over, she puts it out. No matter whether it was over because the stories were finished, because the children were asleep, or because it began to rain and everybody ran inside. The lamp is always out.</p>
<h3>A wrong belief</h3>
<p>&ldquo;Iterators are the modern way, so I will replace all my slices.&rdquo; A slice with 50 elements that you already have is the simplest and the fastest thing there is. <code>for i, v := range list</code> needs no belt. An iterator is worth it if the amount is large, if it is unknown, if people often stop early, or if nobody outside is to see how something is stored. In all other cases it is a belt for a single plate.</p>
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
<p>Play it with somebody. One is the cook and has small slips with numbers, but writes each one only when the other has said &ldquo;on&rdquo;. The other says &ldquo;on&rdquo; or &ldquo;stop&rdquo;. Then place a third person in between who only lets even numbers through. Notice how the &ldquo;stop&rdquo; goes backwards through the row.</p>
<p>And answer: how many numbers does <code>Evens</code> make if a loop stops after the first one? One. The zero.</p>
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
