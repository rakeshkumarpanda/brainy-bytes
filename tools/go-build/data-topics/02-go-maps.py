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
{talk('A map stores pairs: a key and its value. It is like a phone book, where you look up a name and get a number, or a school register where a roll number gives you a student. Finding a value by key is very fast, almost the same speed whether the map holds ten items or ten million. Keys must be a type that can be compared with equals, such as strings, numbers, or structs made of those. Slices and maps cannot be keys.')}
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
{table(['Code', 'Meaning'], [
    ['<code>m[k] = v</code>', 'Add or replace'],
    ['<code>v := m[k]</code>', 'Read. A missing key gives the zero value'],
    ['<code>v, ok := m[k]</code>', 'Read and know if the key exists'],
    ['<code>delete(m, k)</code>', 'Remove one key'],
    ['<code>clear(m)</code>', 'Remove every key (Go 1.21)'],
    ['<code>len(m)</code>', 'Number of keys']])}
{note('A nil map (var m map[string]int) can be read, but writing to it panics with assignment to entry in nil map. Always create maps with a literal or make.', 'warn')}
''', kw=['map', 'key value', 'comma ok', 'delete', 'clear', 'nil map', 'comparable keys', 'make'])

K.lesson('loop', 'Looping, counting and sorting keys', f'''
{talk('You can walk through a map with for range and get each key and value. But the order is not fixed. Go even shuffles the starting point on purpose, so nobody writes code that quietly depends on an order. When you need a stable order, for example to print a report, collect the keys into a slice, sort it, and then loop over the sorted keys. A very common job for maps is counting things, like how many times each word appears in a sentence.')}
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
{note('Since Go 1.23 you can write <code>slices.Sorted(maps.Keys(count))</code> in one line, because maps.Keys returns an iterator (Data 3.2).', 'tip')}
''', kw=['range over map', 'random order', 'word count', 'sorted keys', 'maps.Keys'])

K.lesson('inside', 'Inside a map: Swiss tables', f'''
{talk('How can a map find a key so fast? It turns the key into a big number called a hash. Since Go 1.24 Go uses a design called a Swiss table. Part of the hash picks a group of 8 slots, and the other 7 bits are saved in a tiny control byte for each slot. To look up a key, Go checks all 8 control bytes of a group at once, and only compares the full key when the small bits match. When the table is 7 eighths full, it grows to twice the size and every key moves.')}
{viz('gomap')}
{deep('why the order is random', '<p>Every range over a map starts at a random position. This is deliberate. Early Go versions had an order that looked stable but changed between releases and machines, and programs broke. Randomising it makes such bugs show up at once in tests.</p>')}
''', kw=['hash table', 'Swiss table', 'Go 1.24', 'control byte', 'load factor', 'map growth'])

K.lesson('patterns', 'Sets, nested maps and safety', f'''
{talk('Go has no set type, so people use a map whose values do not matter. map of string to struct with no fields uses no memory for the values. Maps can hold other maps or structs as values. Two rules catch beginners. First, you cannot change one field of a struct that sits inside a map directly. You read it out, change it, and put it back, or store pointers. Second, a map is not safe for two goroutines to write at the same time. Go stops the program with a fatal error, so use a mutex or sync.Map.')}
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
{table(['Need', 'Use'], [
    ['A set of strings', '<code>map[string]struct{{}}</code>'],
    ['Group items by key', '<code>map[string][]T</code>'],
    ['Change struct fields in place', '<code>map[K]*T</code>'],
    ['Many goroutines write', '<code>sync.Mutex</code> around the map, or <code>sync.Map</code>'],
    ['Compare two maps', '<code>maps.Equal(a, b)</code>'],
    ['Copy a map', '<code>maps.Clone(m)</code>']])}
''', kw=['set', 'struct{}', 'nested map', 'map of slices', 'concurrent map writes', 'sync.Map', 'maps.Clone'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Make a map, add, read, delete, loop.</p>',
        '<p>The comma ok form, nil maps, counting, sets, sorted output.</p>',
        '<p>Size hints, structs in maps, concurrency rules, the maps package and iterators.</p>',
        '<p>Swiss table internals, hash flooding protection with a random seed per map, and when a sorted slice or an array beats a map.</p>')}
{grow('Store and look up pairs.', 'Count, group and dedupe.', 'Pick the right structure for speed.')}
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
