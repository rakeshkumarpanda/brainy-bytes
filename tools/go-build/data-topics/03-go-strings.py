# Data 1.3: strings, bytes and runes. Checked against the Go specification (string types are immutable byte sequences,
# rune is an alias for int32, byte for uint8, for range over a string decodes UTF-8, conversions between string, []byte
# and []rune, raw string literals), the Go blog "Strings, bytes, runes and characters in Go", the strings, strconv,
# unicode and unicode/utf8 package docs, and the Go 1.27 release notes (strings.CutLast).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-strings')
K = Kit()

K.lesson('bytes', 'A string is a row of bytes', f'''
{talk('In Go a string is a row of bytes that cannot be changed. The text inside is almost always UTF-8, the same encoding web pages use. English letters take one byte each, but é takes two, a Hindi or Chinese letter takes three, and an emoji takes four. So len of a string counts bytes, not letters. A single character is called a rune, which is just a number, the Unicode code point. Try your own name in the animation and see how many bytes it needs.')}
{viz('gorunes')}
{gorun('runes', """
package main

import (
	"fmt"
	"unicode/utf8"
)

func main() {
	s := "Go café 世"
	fmt.Println(len(s), utf8.RuneCountInString(s))
	fmt.Println(s[0], string(s[0]))

	for i, r := range s {
		fmt.Printf("%d:%c ", i, r)
	}
	fmt.Println()

	rs := []rune(s)
	fmt.Println(len(rs), string(rs[len(rs)-1]))
}
""", {10: 'len counts bytes: 12. There are only 9 runes.',
      11: 's[0] is a byte, the number 71, which is the letter G.',
      13: 'range decodes UTF-8: i is the byte position, r the rune. Notice the jump after é.',
      18: 'Converting to []rune gives one element per character.'})}
{table(['Type', 'What it is', 'Example'], [
    ['string', 'Unchangeable bytes, usually UTF-8', '<code>"héllo"</code>'],
    ['byte', 'Alias for uint8, one byte', "<code>'A'</code> is 65"],
    ['rune', 'Alias for int32, one Unicode code point', "<code>'世'</code> is 19990"],
    ['[]byte', 'Changeable bytes', 'for files and the network'],
    ['[]rune', 'Changeable characters', 'for reversing or indexing letters']])}
''', kw=['string', 'UTF-8', 'byte', 'rune', 'code point', 'len', 'RuneCountInString', 'range over string'])

K.lesson('ops', 'Everyday string work', f'''
{talk('The strings package has the tools you use every day: does it contain a word, where is it, split a sentence into words, join them back, change case, trim spaces, replace text. Strings cannot be changed in place, so every one of these functions returns a new string. Raw strings, written between back quotes, keep backslashes and new lines exactly as typed, which is handy for paths and patterns.')}
{gorun('strops', """
package main

import (
	"fmt"
	"strings"
)

func main() {
	line := "  Pune, Mumbai, Delhi  "
	clean := strings.TrimSpace(line)
	cities := strings.Split(clean, ", ")
	fmt.Println(len(cities), cities[1])
	fmt.Println(strings.Join(cities, " | "))

	fmt.Println(strings.Contains(clean, "Mumbai"), strings.Index(clean, "Delhi"))
	fmt.Println(strings.ToUpper("chai"), strings.Repeat("ab", 3))
	fmt.Println(strings.ReplaceAll("a-b-c", "-", "+"))
	fmt.Println(strings.HasPrefix("golang", "go"), strings.Fields(" one  two "))

	name, domain, ok := strings.Cut("asha@example.com", "@")
	fmt.Println(name, domain, ok)

	path := `C:\\Users\\asha`
	fmt.Println(path)
}
""", {10: 'TrimSpace removes spaces at both ends. It returns a new string.',
      11: 'Split on a separator gives a []string.',
      15: 'Index gives the byte position, or -1.',
      18: 'Fields splits on any run of white space.',
      20: 'Cut splits at the first separator: before, after, and whether it was found.',
      23: 'A raw string between back quotes: the backslashes are kept as they are.'})}
{table(['Function', 'Result for the example'], [
    ['<code>strings.Count("cheese", "e")</code>', '3'],
    ['<code>strings.LastIndex("go gopher", "go")</code>', '3'],
    ['<code>strings.Title</code> (deprecated)', 'Use golang.org/x/text/cases'],
    ['<code>strings.EqualFold("Go", "GO")</code>', 'true (ignores case)'],
    ['<code>strings.CutLast("a/b/c", "/")</code> (Go 1.27)', '"a/b", "c", true'],
    ['<code>strings.TrimPrefix("v1.2", "v")</code>', '"1.2"']])}
''', kw=['strings package', 'Split', 'Join', 'TrimSpace', 'Contains', 'Cut', 'CutLast', 'raw string', 'ReplaceAll'])

K.lesson('build', 'Building strings and converting numbers', f'''
{talk('Adding strings with plus inside a big loop makes a new string every time and copies everything, which gets slow. strings.Builder collects the pieces in one growing buffer and gives you the final string once. For numbers, the strconv package converts both ways: Itoa turns an int into text and Atoi turns text into an int, with an error if the text is not a number. A common beginner mistake is string of 65, which gives the letter A, not the text 65.')}
{gorun('builder', """
package main

import (
	"fmt"
	"strconv"
	"strings"
)

func main() {
	var b strings.Builder
	for i := 1; i <= 5; i++ {
		b.WriteString(strconv.Itoa(i * i))
		if i < 5 {
			b.WriteByte(',')
		}
	}
	fmt.Println(b.String())

	n, err := strconv.Atoi("42")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("4x2")
	fmt.Println(err)

	f, _ := strconv.ParseFloat("3.75", 64)
	fmt.Println(f*2, strconv.FormatInt(255, 2), strconv.Quote("hi\\n"))
}
""", {10: 'A Builder starts empty and ready to use.',
      12: 'Itoa: int to text.',
      17: 'String() gives the result once at the end.',
      19: 'Atoi: text to int, plus an error.',
      21: 'A bad number gives a strconv.NumError.',
      24: 'FormatInt with base 2 gives binary. Quote adds quotes and escapes.'})}
{note('string(65) gives "A", because it treats the number as a rune. go vet warns about it. Use strconv.Itoa(65) for "65".', 'warn')}
''', kw=['strings.Builder', 'strconv', 'Itoa', 'Atoi', 'ParseFloat', 'FormatInt', 'string concatenation'])

K.lesson('unicode', 'Changing text safely', f'''
{talk('Because strings cannot change, to edit text you convert it to a slice, change the slice, and convert back. Use a byte slice for plain ASCII or for data from files and the network. Use a rune slice when you work with letters in any language, for example to reverse a word. The unicode package can tell you if a rune is a letter, a digit or a space, in every script, not just English.')}
{gorun('reverse', """
package main

import (
	"fmt"
	"unicode"
)

func reverse(s string) string {
	r := []rune(s)
	for i, j := 0, len(r)-1; i < j; i, j = i+1, j-1 {
		r[i], r[j] = r[j], r[i]
	}
	return string(r)
}

func main() {
	fmt.Println(reverse("hello"), reverse("नमस"))

	letters, digits := 0, 0
	for _, r := range "Room 42B, floor 3" {
		switch {
		case unicode.IsLetter(r):
			letters++
		case unicode.IsDigit(r):
			digits++
		}
	}
	fmt.Println(letters, digits)

	b := []byte("cat")
	b[0] = 'b'
	fmt.Println(string(b))
}
""", {9: 'Convert to runes so multi byte letters stay whole.',
      10: 'Swap from both ends towards the middle.',
      20: 'unicode.IsLetter works for every script.',
      29: 'A byte slice can be changed. The string "cat" itself never changes.'})}
{deep('reversing by runes is still not perfect', '<p>Some letters are made of several runes, such as a Hindi consonant with a vowel sign, or an emoji with a skin tone. Reversing rune by rune can split them. Full text handling uses grapheme clusters, for example with the golang.org/x/text packages.</p>')}
''', kw=['[]rune', '[]byte', 'reverse string', 'unicode.IsLetter', 'unicode.IsDigit', 'grapheme'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Make strings, join them, print them, use len.</p>',
        '<p>Bytes against runes, the strings and strconv packages, Builder.</p>',
        '<p>UTF-8 decoding, avoiding copies with Builder and the bytes package, safe parsing with errors.</p>',
        '<p>Grapheme clusters, normalisation (NFC and NFD), and zero copy tricks the compiler applies to string and []byte conversions.</p>')}
{grow('Handle text.', 'Parse and format.', 'Handle every language correctly.')}
{task('initials', 'e', 'Make initials', '<p>Print the initials of <code>"asha meera rao"</code> in capitals, as <code>AMR</code>.</p>', """
package main

import (
	"fmt"
	"strings"
)

func main() {
	name := "asha meera rao"
	out := ""
	_ = strings.Fields(name)
	fmt.Println(out)
}
""", """
package main

import (
	"fmt"
	"strings"
)

func main() {
	name := "asha meera rao"
	var b strings.Builder
	for _, w := range strings.Fields(name) {
		b.WriteString(strings.ToUpper(w[:1]))
	}
	fmt.Println(b.String())
}
""", 'AMR\n', 'strings.Fields, then the first byte of each word, then ToUpper.')}
''', kw=['beginner', 'expert', 'initials'])

K.lesson('recap', 'Chapter summary', f'''
{recap([
    '<b>Strings</b> are unchangeable UTF-8 bytes. len counts bytes.',
    '<b>Runes</b> are code points (int32). range over a string decodes them and gives byte positions.',
    '<b>strings</b>: Contains, Index, Split, Join, Fields, TrimSpace, ReplaceAll, Cut, CutLast (1.27).',
    '<b>Builder and strconv</b>: build in one buffer, convert numbers with Itoa, Atoi, ParseFloat, FormatInt.',
    '<b>Editing</b>: convert to []byte or []rune, change, convert back. unicode checks letters and digits in every script.'],
    'Data 2.1: structs, pointers and methods.')}
''', kw=['summary'])

K.quiz('e', 'What does len("héllo") return?', ['5', '6', '4', '10'], 1, 'é is 2 bytes.', 'len counts bytes: 6.')
K.quiz('e', 'Which type is a single Unicode character?', ['byte', 'rune', 'char', 'string'], 1, 'Go has no char.', 'rune is an alias for int32.')
K.quiz('e', 'Can you write s[0] = \'X\' on a string?', ['Yes', 'No, strings are immutable', 'Only for ASCII', 'Only with make'], 1, 'Unchangeable.', 'Convert to []byte first.')
K.quiz('e', 'Which function splits "a,b,c" on commas?', ['strings.Cut', 'strings.Split', 'strings.Fields', 'strconv.Split'], 1, 'Split.', 'strings.Split(s, ",").')
K.quiz('m', 'What does string(65) give?', ['"65"', '"A"', 'an error', '65'], 1, 'Rune conversion.', 'Use strconv.Itoa for "65".')
K.quiz('m', 'In for i, r := range "é!", what is i for "!"?', ['1', '2', '0', '3'], 1, 'Byte positions.', 'é takes bytes 0 and 1, so ! is at 2.')
K.quiz('m', 'Why use strings.Builder in a loop?', ['It is required', 'It avoids copying the whole string on every +', 'It sorts', 'It is thread safe'], 1, 'One buffer.', 'Repeated + copies again and again.')
K.quiz('m', 'What does strconv.Atoi("4x2") return?', ['42', '4 and nil', '0 and an error', 'It panics'], 2, 'Not a number.', 'A NumError and 0.')
K.quiz('h', 'To reverse "नमस" correctly at least rune by rune, convert to?', ['[]byte', '[]rune', 'string', 'int'], 1, 'Runes keep letters whole.', 'Bytes would break multi byte letters.')
K.quiz('h', 'What is the difference between a "..." and a `...` literal?', ['None', 'Back quotes make a raw string with no escapes', 'Back quotes are runes', 'Back quotes are bytes'], 1, 'Raw strings.', 'Escapes like <code>\\n</code> are not processed in raw strings.')
K.quiz('x', 'Interview: why is len(s) O(1) but counting characters O(n)?', ['It is not', 'The length in bytes is stored in the string header, but runes need decoding', 'Strings are cached', 'Because of maps'], 1, 'Header.', 'A string header holds a pointer and a byte length.')

K.calc('e', 'Bytes needed for "Go 世"?', '6', 'ASCII 1 byte, Chinese 3.', ['G, o and space: 3 bytes.', '世: 3 bytes.', eq('3 + 3 = 6')], check=6)
K.calc('e', 'Runes in "Go 世"?', '4', 'Count characters.', ['G, o, space, 世.', 'One rune each.', eq('4 runes')], check=4)
K.calc('m', 'Bytes in "café"?', '5', 'é is 2 bytes.', ['c, a, f: 3 bytes.', 'é: 2 bytes.', eq('3 + 2 = 5')], check=5)
K.calc('m', 'What is strconv.FormatInt(255, 2) as a number of 1 digits?', '8', '255 is 11111111.', ['255 = 2^8 - 1.', 'Binary 11111111.', eq('8 ones')], check=8)
K.calc('h', 'An emoji takes 4 bytes. Bytes in "hi" plus 3 emojis?', '14', 'ASCII plus emojis.', ['hi: 2 bytes.', '3 &times; 4 = 12.', eq('2 + 12 = 14')], check=14)
K.calc('h', 'Code point of rune \'A\' plus 1, printed with %c, is which code point number?', '66', '\'A\' is 65.', ['\'A\' = 65.', '65 + 1.', eq('66, the letter B')], check=66)

K.must('Strings', 'Unchangeable UTF-8 bytes. len is bytes. s[i] is a byte.')
K.must('Runes', 'rune = int32 code point. range decodes UTF-8. utf8.RuneCountInString counts characters.')
K.must('strings', 'Split, Join, Fields, Contains, Index, TrimSpace, ReplaceAll, HasPrefix, Cut, CutLast (Go 1.27), EqualFold.')
K.must('Build and parse', 'strings.Builder for loops. strconv.Itoa, Atoi, ParseFloat, FormatInt, Quote. string(65) is "A".')
K.must('Edit text', '[]byte for bytes, []rune for letters, then convert back. unicode.IsLetter and IsDigit.')

T = K.topic(
    slug='go-strings', topic='go-strings', step=(1, 'Collections', 'go-d1', 'Arrays, slices, maps, strings and runes.', 'Beginner'),
    title='Strings, bytes and runes', short='Strings and runes', badge='1.3', minutes=45,
    lead='See how Go stores text as UTF-8 bytes, count characters correctly, use the strings and strconv packages, build strings fast, and handle every language.',
    desc='Go strings, UTF-8, bytes, runes, len, range over string, strings package, Split, Join, Cut, CutLast, strings.Builder, strconv, Itoa, Atoi, raw strings, unicode, reverse a string',
    summary='Strings as UTF-8 bytes, runes, the strings and strconv packages and Builder.',
    keywords=['string', 'rune', 'UTF-8', 'strings', 'strconv'],
    recap='<p>A Go string is unchangeable UTF-8 bytes. Count and edit by runes when you work with letters, and use Builder and strconv for speed and safety.</p>',
    added='2026-12-03')
