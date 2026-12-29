# Data 1.2: maps. Checked against the Go specification (map types, comparable keys, index expressions with the comma ok
# form, delete, clear, for range over maps with unspecified order), Effective Go (maps, sets), the Go blog "Faster Go maps
# with Swiss Tables" (Go 1.24 map implementation: groups of 8 slots with control bytes, 7/8 load factor), the maps
# package docs (Keys and Values return iterators since Go 1.23) and the runtime error text for concurrent map writes.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-maps')
K = Kit()

K.lesson('basics', 'Maps: look up by name', f'''
<h3>The cloakroom attendant</h3>
<p>At the opera you hand in your coat. The attendant gives you a tag, 214. After the performance you put the tag on the counter, and she goes straight to hook 214. She does not walk past 800 coats and ask each time, &ldquo;Is it this one?&rdquo;</p>
<p>With a slice you find something if you know the place. If you only know the name, you have to look through everything. A map is the cloakroom. You give it a key, and it goes straight to the value. &ldquo;rice&rdquo; gives 40. Whether there are ten things hanging in there or ten million makes hardly any difference.</p>
{gorun('maps', """
package main

import "fmt"

func main() {
	stock := map[string]int{
		"rice":  40,
		"sugar": 12,
	}
	stock["salt"] = 25
	stock["rice"] -= 5
	fmt.Println(stock["rice"], len(stock))

	n, ok := stock["tea"]
	fmt.Println(n, ok)

	delete(stock, "sugar")
	if _, ok := stock["sugar"]; !ok {
		fmt.Println("sugar is gone")
	}

	ages := make(map[string]int, 100)
	ages["Asha"] = 9
	fmt.Println(ages)
}
""", {6: 'A map literal: key type string, value type int.',
      10: 'Assigning adds a key or replaces its value.',
      14: 'The comma ok form: ok says if the key was there. A missing key gives the zero value 0.',
      17: 'delete removes a key. Deleting a missing key is fine.',
      22: 'make with a size hint saves the map from growing while you fill it.'})}
<h3>Going through the shop</h3>
<p><code>map[string]int</code> reads: a map with texts as keys and whole numbers as values. In the beginning there are rice and sugar. Salt is added simply by writing it in. From the rice 5 are taken away. The output says 35, and there are 3 kinds.</p>
<p>Then somebody asks about tea. There is none. In many languages the program would stop here. Go says <code>0 false</code>. The 0 is the zero value, and the false means: this was not in there at all.</p>
<h3>&ldquo;None&rdquo; and &ldquo;never heard of it&rdquo;</h3>
<p>This difference is important. If you only write <code>n := stock["tea"]</code>, you get 0. Is the tea sold out, or do you not stock tea at all? You cannot see it from the 0.</p>
<p>This is why there is the second value, by custom called <code>ok</code>. True means that the key was there, whatever the value is. If you are interested in the difference, take both. If you are not, take one. Both are good Go. But decide it on purpose.</p>
<p><code>delete</code> takes something out. If it was not there in the first place, nothing happens, no error.</p>
{table(['Code', 'Meaning'], [
    ['<code>m[k] = v</code>', 'Add or replace'],
    ['<code>v := m[k]</code>', 'Read. A missing key gives the zero value'],
    ['<code>v, ok := m[k]</code>', 'Read and know if the key exists'],
    ['<code>delete(m, k)</code>', 'Remove one key'],
    ['<code>clear(m)</code>', 'Remove every key (Go 1.21)'],
    ['<code>len(m)</code>', 'Number of keys']])}
<h3>What can be a tag</h3>
<p>A key must be something of which one can say clearly whether two are equal. Text, numbers, true and false. A struct made of these as well, which is very useful: a point with X and Y can be the key for a map of a game board. A slice cannot. You know why. It is a frame, and what can be seen in it can change at any moment. A tag whose number changes in your pocket is not a tag.</p>
{note('A nil map (var m map[string]int) can be read, but writing to it panics with assignment to entry in nil map. Always create maps with a literal or make.', 'warn')}
<h3>A map that was never set up</h3>
<p><code>var m map[string]int</code> is a cloakroom that exists only on the plan. You may ask whether something hangs there, and the answer is a polite &ldquo;no&rdquo;. But if you want to hang something up, the program stops: &ldquo;assignment to entry in nil map&rdquo;. There is not a single hook. This is different from the slice, to which one can append from nothing.</p>
<p>So a map needs either <code>make(map[string]int)</code> or curly brackets, <code>map[string]int{{}}</code>. It often goes wrong inside a struct. Somebody creates an order, the field with the notes is a map, nobody has set it up, and three weeks later the first person writes a note.</p>
<h3>Handing a map to a function</h3>
<p>If you give a map to a function, then it works in your cloakroom and not in a copy. A map variable is only a reference to the place where everything hangs. If the function deletes something, it is gone for you too. If you want to have a second cloakroom with the same content, there is <code>maps.Clone</code>.</p>
''', kw=['map', 'key value', 'comma ok', 'delete', 'clear', 'nil map', 'comparable keys', 'make'])

K.lesson('loop', 'Looping, counting and sorting keys', f'''
<h3>The bag of marbles</h3>
<p>You put marbles into a bag, first the red one, then the blue one, then the green one. Then you take them out one after the other. Nobody would expect the red one to come first. In the bag there is no first.</p>
<p>A map is a bag. You can go through it with <code>range</code>, and each comes exactly once. But in which order nobody promises you.</p>
<h3>Go shakes the bag on purpose</h3>
<p>The makers of Go went one step further. They shake the bag before each time. If you run the same program twice, the order is different each time.</p>
<p>This looks like chicanery and is help. If the order happened to be the same in 99 of 100 cases, then you would build something on it without noticing. The test is green, the program goes to the customers, and there it goes wrong. By shaking, the mistake shows up on the first evening.</p>
{gorun('count', """
package main

import (
	"fmt"
	"slices"
	"strings"
)

func main() {
	text := "the cat and the dog and the bird"
	count := map[string]int{}
	for _, w := range strings.Fields(text) {
		count[w]++
	}

	words := make([]string, 0, len(count))
	for w := range count {
		words = append(words, w)
	}
	slices.Sort(words)
	for _, w := range words {
		fmt.Println(w, count[w])
	}
}
""", {12: 'count[w]++ works even for a new word, because a missing key reads as 0.',
      16: 'Collect the keys. The range order is random.',
      19: 'Sort the keys for a stable report.'})}
<h3>Counting words</h3>
<p>This program is worth learning by heart. You will need it a hundred times in your life.</p>
<p>&ldquo;the cat and the dog and the bird&rdquo;. <code>strings.Fields</code> makes eight words out of it. For each one there is <code>count[w]++</code>. The first time the word is not in the map at all, so 0 comes out, one is added, and 1 is put in. No check, no &ldquo;is it already there?&rdquo;. The zero value that you know from chapter 1.3 does the work.</p>
<p>Then the bag is tipped out into a slice, the slice is sorted, and one goes through it in this order. and 2, bird 1, cat 1, dog 1, the 3. If you leave out the sorting, the result is correct and looks different each time. For a report that somebody compares with yesterday&rsquo;s this is unusable.</p>
{note('Since Go 1.23 you can write <code>slices.Sorted(maps.Keys(count))</code> in one line, because maps.Keys returns an iterator (Data 3.2).', 'tip')}
<h3>Changing something while going through</h3>
<p>You may delete entries while you are going through a map. This is expressly allowed. If you add something while doing so, it can turn up later in the round or not. Nobody can tell you. So do not do it. Collect the new ones in a slice and put them in afterwards.</p>
<h3>Saying it in the order that people expect</h3>
<p>Nearly every list for people wants an order, and which one is a decision. By name, as in the program, so that one finds something. Or by number, so that the most frequent is at the top. For the second, one takes the words out into a slice as well, and sorts by comparing the numbers instead of the words. &ldquo;and 2&rdquo; and &ldquo;the 2&rdquo; would then be equal, so one needs a second rule for a tie, the name for instance. If you leave out this second rule, two equal ones swap places from one run to the next, and somebody will ask you why the report has changed although nothing has happened.</p>
<p>In the example each word occurs with its count: &ldquo;the&rdquo; 3, &ldquo;and&rdquo; 2, and the three animals once each. 3 + 2 + 1 + 1 + 1 is 8, as many as there were words. Do this check with every count you write. It takes three seconds and finds the mistakes that otherwise go to the customers.</p>
''', kw=['range over map', 'random order', 'word count', 'sorted keys', 'maps.Keys'])

K.lesson('inside', 'Inside a map: Swiss tables', f'''
<h3>How the attendant finds the hook</h3>
<p>With the opera it is simple, since on the tag there is a number. But in a map there is &ldquo;mango&rdquo;. How does one get from &ldquo;mango&rdquo; to a hook?</p>
<p>There is a small machine for this, the hash function. You throw in a text, and a large number falls out. Always the same one for the same text. For &ldquo;mango&rdquo; and &ldquo;mangos&rdquo; quite different ones. This number looks random and is not. It is a number for the hook that everybody can work out for themselves, without having to look it up anywhere.</p>
{viz('gomap')}
<h3>Following a mango</h3>
<p>In the animation there are two groups with eight hooks each. For each fruit the number is calculated. One part of it says which group. apple goes into group 1, banana into group 0. A second small part, seven bits, is noted on a tiny label at the hook.</p>
<p>Now you look for &ldquo;mango&rdquo;. The number is calculated again, it leads to group 1. There hang five fruits. Go does not read all five names. It looks at the small labels, all eight at once, that is one single command for the processor. Only one says 85. There the name is really compared. It fits.</p>
<p>So two steps: to the right group, a glance at eight labels. This is why it does not matter how full the opera house is. This way of building it is called a Swiss table, and it has been in Go since version 1.24. Before that it was made differently, and somewhat slower.</p>
<p>Then look for &ldquo;papaya&rdquo;. In the group no label matches, and there is an empty hook. So it is certain that it is not there. Even a &ldquo;no&rdquo; is quick.</p>
<h3>When it gets crowded</h3>
<p>If seven of eight hooks are taken, it gets tight. Then a larger cloakroom is set up and everything is hung up anew. You know this from the moves with append. And here too the same help applies: if you know the number, say it. <code>make(map[string]int, 10000)</code>.</p>
<p>A map never gets smaller again, by the way. If you delete everything, the hooks stay. If you once had a million in there and now need ten, then make a new one.</p>
{deep('why the order is random', '<p>Every range over a map starts at a random position. This is deliberate. Early Go versions had an order that looked stable but changed between releases and machines, and programs broke. Randomising it makes such bugs show up at once in tests.</p>')}
<h3>What happens with a bad machine</h3>
<p>Imagine a hash function that is too simple. It only takes the first letter. Then all the fruits with an &ldquo;a&rdquo; land in the same group, apple, apricot and avocado, and under &ldquo;x&rdquo; there is a yawning emptiness. In the worst case everything hangs in one place, and you are back to going past every coat.</p>
<p>A good one spreads things evenly, even if the texts are similar. &ldquo;user1&rdquo;, &ldquo;user2&rdquo; and &ldquo;user3&rdquo; land in completely different places. And Go adds a secret number that is different for each map. Otherwise somebody could pick a hundred thousand names on purpose that all land on the same hook, send them to your server, and it would be busy for hours with a single request. This has really happened with other languages, in 2011 nearly all of them had to be repaired. With the secret number nobody outside can know who will land where.</p>
''', kw=['hash table', 'Swiss table', 'Go 1.24', 'control byte', 'load factor', 'map growth'])

K.lesson('patterns', 'Sets, nested maps and safety', f'''
<h3>What one can build from a cloakroom</h3>
<p>With a few tricks a great deal comes out of a map. Four of them you will meet everywhere.</p>
{gorun('sets', """
package main

import "fmt"

type Student struct {
	Name  string
	Marks int
}

func main() {
	seen := map[string]struct{}{}
	for _, c := range []string{"red", "blue", "red", "green", "blue"} {
		seen[c] = struct{}{}
	}
	_, hasRed := seen["red"]
	fmt.Println(len(seen), hasRed)

	class := map[int]Student{1: {"Asha", 80}}
	s := class[1]
	s.Marks += 5
	class[1] = s
	fmt.Println(class[1])

	byCity := map[string][]string{}
	byCity["Pune"] = append(byCity["Pune"], "Ravi")
	byCity["Pune"] = append(byCity["Pune"], "Meera")
	fmt.Println(byCity)
}
""", {11: 'A set: struct{} values take zero bytes.',
      19: 'class[1].Marks += 5 would not compile. Copy the struct out first.',
      21: 'Then store it back.',
      25: 'append to a missing key works, since a nil slice is a fine start.'})}
<h3>The guest list</h3>
<p>You only want to know whether somebody is on it. There is no value. In other languages there is a type of its own for this, a set. In Go one takes a map in which the value is nothing. <code>struct{{}}</code> is a struct without a single field, and it takes up zero bytes. Five colours go in, with two duplicates. Three remain, and red is there.</p>
<p>Some people take <code>map[string]bool</code> for this. It costs one byte per entry and is easier to read. For small lists this is perfectly fine.</p>
<h3>The student with five more marks</h3>
<p>Asha has 80 and gets 5 more. One would like to write <code>class[1].Marks += 5</code>. Go says no.</p>
<p>The reason is the move. Values in a map do not have a fixed address, since at any time everything may be hung up anew. Go does not let you hold on to something that may be somewhere else in a moment. So: take out, change, put back. Three lines, and 85 comes out. If you do this often, then store pointers, <code>map[int]*Student</code>. Then only the slip with the address hangs on the hook, and the student stays where they are.</p>
<h3>Sorting into piles</h3>
<p><code>byCity["Pune"] = append(byCity["Pune"], "Ravi")</code>. The first time there is nothing under Pune. So nil comes out. To nil one can append. And it is put back. This one line groups anything by anything. Orders by customer, photographs by year.</p>
{table(['Need', 'Use'], [
    ['A set of strings', '<code>map[string]struct{}</code>'],
    ['Group items by key', '<code>map[string][]T</code>'],
    ['Change struct fields in place', '<code>map[K]*T</code>'],
    ['Many goroutines write', '<code>sync.Mutex</code> around the map, or <code>sync.Map</code>'],
    ['Compare two maps', '<code>maps.Equal(a, b)</code>'],
    ['Copy a map', '<code>maps.Clone(m)</code>']])}
<h3>Two people at one cloakroom</h3>
<p>If two goroutines write into the same map at the same time, then Go stops the program: &ldquo;concurrent map writes&rdquo;. One cannot catch it. This is harsh and intended. Two people who hang up coats at the same time while the hooks are being moved would lose coats without anybody noticing. Better a loud bang than quiet wrong numbers.</p>
<p>The remedy is a lock around it. There will be a chapter of its own on this.</p>
<h3>Remembering what has been calculated</h3>
<p>There is a fifth pattern that one meets often. Somebody asks for the distance from Pune to Nagpur. The calculation takes two seconds. Write the result into a map, with the two towns as the key. If the same question comes again, look there first. The second time it takes less than a millionth of a second.</p>
<p>It is the notepad next to the telephone. But a notepad gets full. If a different question comes each time, then the map grows without end, and at some point the memory is used up. So with such a memory you must also decide when something is thrown away. Up to a thousand entries for instance, or everything that is older than one hour. If you do not decide it, your server decides it for you, by night.</p>
''', kw=['set', 'struct{}', 'nested map', 'map of slices', 'concurrent map writes', 'sync.Map', 'maps.Clone'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Make a map, add, read, delete, loop.</p>',
        '<p>The comma ok form, nil maps, counting, sets, sorted output.</p>',
        '<p>Size hints, structs in maps, concurrency rules, the maps package and iterators.</p>',
        '<p>Swiss table internals, hash flooding protection with a random seed per map, and when a sorted slice or an array beats a map.</p>')}
{grow('Store and look up pairs.', 'Count, group and dedupe.', 'Pick the right structure for speed.')}
<h3>A second example: the seed library of Mrs Petrova</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In Plovdiv Mrs Petrova looks after a seed library. People borrow seeds in spring and bring some back in autumn. For years she had a long list in a notebook, in the order in which the seeds had come in. If somebody asked about &ldquo;Ox heart&rdquo;, she ran her finger down eleven pages.</p>
<p>Her grandson Kiril builds her a cabinet with small drawers, 64 of them. &ldquo;But I have 90 kinds,&rdquo; she says. &ldquo;And the alphabet will not work out. Under T there are 40 tomatoes, and under Q nothing.&rdquo; He thinks about it. &ldquo;Add up the letters. A is one, B is two. And then take the remainder when dividing by 64.&rdquo; She finds this mad. Then she tries it. &ldquo;Ox heart&rdquo; gives 91, remainder 27. She opens drawer 27, and there it lies. She does not have to remember anything. She only has to be able to add up.</p>
<p>In some drawers there are two or three bags. So that she does not have to read each one, Kiril sticks a coloured dot onto each, also according to a rule. Now a glance is enough. Only where the colour is right does she read the name.</p>
<p>One day a man asks about &ldquo;Black Krim&rdquo;. She goes to the drawer. Empty. &ldquo;I have no more of it,&rdquo; she says. &ldquo;Did you ever have it?&rdquo; asks the man. She does not know. An empty drawer looks the same either way. After that she puts a little card in each drawer that has ever had something in it, with the number, even if it is a 0. No card means: never heard of it.</p>
<p>A school class comes and wants to know what is in there. She opens the drawers in the order in which they stand. &ldquo;Why does aubergine come after pepper and then a cucumber?&rdquo; asks a girl. &ldquo;Because the cabinet does not know any alphabet.&rdquo; For the class she writes all the names on a sheet, sorts them, and then goes through it by the sheet.</p>
<p>When there are more than 56 kinds in it, it gets tight, and in some drawers there are five bags. Kiril builds one with 128. They have to work out the remainder anew for each bag, and it takes the whole of Sunday. &ldquo;You could have told me at the beginning that there would be so many,&rdquo; he says. &ldquo;You could have asked,&rdquo; she says.</p>
<p>A week later a letter comes from a gardener, &ldquo;The bag from drawer 27, please.&rdquo; In drawer 27 there are now radishes.</p>
<p>On the busiest day in March her neighbour helps her. Both sort bags in at the same time, both reach for the same drawer, one takes out the card while the other is writing on it. In the evening there are eleven bags that nobody can account for. The following year there is a small bell on the cabinet. Whoever has it in their hand may open it. The other one makes tea in the meantime.</p>
<h3>A wrong belief</h3>
<p>&ldquo;A map is always faster than a slice, so I always use it.&rdquo; For finding something by name among many it is. But if you have eight things, then going through them from front to back is often quicker than calculating a hash. And if you mostly go through all of them anyway, one after the other, then the slice wins by far, because everything lies next to each other. Ask yourself what you do most often. Looking up by name: a map. Going through, in order: a slice.</p>
{task('freq', 'e', 'Count the letters', '<p>Count how many times each letter appears in <code>"banana"</code> and print the count for a, b and n in that order, as <code>3 1 2</code>.</p>', """
package main

import "fmt"

func main() {
	word := "banana"
	count := map[rune]int{}
	_ = word
	fmt.Println(count['a'], count['b'], count['n'])
}
""", """
package main

import "fmt"

func main() {
	word := "banana"
	count := map[rune]int{}
	for _, r := range word {
		count[r]++
	}
	fmt.Println(count['a'], count['b'], count['n'])
}
""", '3 1 2\n', 'range over a string gives runes. count[r]++ does the rest.')}
''', kw=['beginner', 'expert', 'letter count'])

K.lesson('recap', 'Chapter summary', f'''
<p>Play Mrs Petrova. Take ten names of friends, add up the letters, A is 1, and take the remainder by 7. Write each name into one of seven boxes. Then somebody calls out a name to you, and you find the box without searching. Are there boxes with three names? That is a collision, and it is quite normal.</p>
<p>And say in one sentence what the difference is between <code>v := m[k]</code> and <code>v, ok := m[k]</code>. If a drawer with a 0 on a card occurs in your sentence, it is a good one.</p>
{recap([
    '<b>Maps</b> store key value pairs with fast lookup. Keys must be comparable.',
    '<b>Reading</b> a missing key gives the zero value. Use v, ok := m[k] to tell the difference.',
    '<b>Writing</b> to a nil map panics. Create maps with a literal or make.',
    '<b>Order</b> of range is random. Sort the keys when order matters.',
    '<b>Safety</b>: no concurrent writes without a lock. Struct values must be copied out to change a field.'],
    'Data 1.3: strings, bytes and runes.')}
''', kw=['summary'])

K.quiz('e', 'What does reading a missing key from map[string]int give?', ['An error', '0', 'nil', 'It panics'], 1, 'Zero value.', 'Missing keys read as the zero value of the value type.')
K.quiz('e', 'How do you remove a key?', ['m[k] = nil', 'delete(m, k)', 'remove(m, k)', 'm.Delete(k)'], 1, 'Built in function.', 'delete is a builtin.')
K.quiz('e', 'Which cannot be a map key?', ['string', 'int', '[]int', 'a struct of two ints'], 2, 'Must be comparable.', 'Slices cannot be compared with ==.')
K.quiz('e', 'Is the order of for range over a map fixed?', ['Yes, insertion order', 'No, it is unspecified and randomised', 'Yes, sorted', 'Only for strings'], 1, 'Random.', 'Never rely on map order.')
K.quiz('m', 'What happens on m["a"] = 1 when var m map[string]int?', ['Works', 'Panics: assignment to entry in nil map', 'Compile error', 'Adds nothing'], 1, 'nil map.', 'Make the map first.')
K.quiz('m', 'What does ok tell you in v, ok := m[k]?', ['If v is not zero', 'If the key exists', 'If the map is nil', 'If v changed'], 1, 'Presence.', 'ok is true only when the key is in the map.')
K.quiz('m', 'Best value type for a set of strings?', ['bool', 'struct{}', 'int', 'string'], 1, 'Zero bytes.', 'struct{} takes no memory.')
K.quiz('m', 'Does class[1].Marks = 90 compile for map[int]Student?', ['Yes', 'No, map elements are not addressable', 'Only with make', 'Only in Go 1.22'], 1, 'Copy out, change, store.', 'Or use map[int]*Student.')
K.quiz('h', 'Two goroutines write to one map without a lock. What happens?', ['Works', 'fatal error: concurrent map writes, the program stops', 'One write is lost silently', 'Compile error'], 1, 'Detected by the runtime.', 'Guard with a mutex or use sync.Map.')
K.quiz('h', 'Since which version is the Go map a Swiss table?', ['Go 1.18', 'Go 1.24', 'Go 1.0', 'Go 1.21'], 1, 'Faster maps.', 'Go 1.24 switched the implementation.')
K.quiz('x', 'Interview: why does Go randomise map iteration order?', ['For security only', 'So code never comes to depend on an order that is not promised', 'To be faster', 'Because of hashing bugs'], 1, 'Catch bugs early.', 'Programs that relied on the old order broke across versions.')

K.calc('e', 'Word count of "a b a c a". What is count["a"]?', '3', 'Count the a words.', ['Words: a, b, a, c, a.', 'a appears at 1, 3, 5.', eq('3')], check=3)
K.calc('e', 'How many keys does the set from red, blue, red, green, blue hold?', '3', 'Duplicates collapse.', ['red, blue, green.', 'Repeats overwrite.', eq('3 keys')], check=3)
K.calc('m', 'A Swiss table has 4 groups of 8 slots. How many keys fit before it must grow at 7/8 load?', '28', 'Slots times 7/8.', ['4 &times; 8 = 32 slots.', '32 &times; 7 / 8.', eq('28 keys')], check=28)
K.calc('m', 'stock: rice 40, sugar 12, salt 25. After rice -= 5 and delete sugar, what is the sum of the values?', '60', 'Add what is left.', ['rice = 35.', 'salt = 25.', eq('35 + 25 = 60')], check=60)
K.calc('h', 'A control byte keeps 7 bits of the hash. How many different h2 values are there?', '128', '2 to the 7.', ['7 bits.', '2^7.', eq('128')], check=128)
K.calc('h', 'With 128 possible h2 values, about what percent of non matching slots still match by chance?', '0.78', '1 / 128.', ['Chance = 1 / 128.', '= 0.0078.', eq('0.78 percent')], check=0.78, tol=0.02)

K.must('Basics', 'm := map[K]V{} or make(map[K]V, hint). m[k] = v, v, ok := m[k], delete(m, k), clear(m), len(m).')
K.must('Zero values', 'Missing keys read as zero. nil maps can be read but writing panics.')
K.must('Order', 'Range order is random. Collect and sort keys for stable output.')
K.must('Patterns', 'Set = map[T]struct{}. Group = map[K][]T. Change struct fields by copy and store or with pointers.')
K.must('Concurrency', 'Concurrent writes crash with fatal error. Use sync.Mutex or sync.Map. Swiss tables since Go 1.24.')

T = K.topic(
    slug='go-maps', topic='go-maps', step=(1, 'Collections', 'go-d1', 'Arrays, slices, maps, strings and runes.', 'Beginner'),
    title='Maps', short='Maps', badge='1.2', minutes=40,
    lead='Look things up by key: create maps, read with the comma ok form, count and group, sort keys, build sets, and see the Swiss table inside.',
    desc='Go maps, map literal, make, comma ok, delete, clear, nil map, range order, word count, sorted keys, sets with struct{}, map of slices, concurrent map writes, sync.Map, Swiss tables, Go 1.24, maps package',
    summary='Maps, comma ok, counting, sets, sorted keys and Swiss tables.',
    keywords=['map', 'comma ok', 'delete', 'set', 'Swiss table'],
    recap='<p>A map turns a key into a value quickly. Remember zero values for missing keys, random order, and no unguarded concurrent writes.</p>',
    added='2026-12-03')
