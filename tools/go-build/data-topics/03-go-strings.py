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
<h3>The suitcase with a fixed weight</h3>
<p>At the airport the scales do not count how many things are in your suitcase. They weigh. A coat weighs more than a pair of socks. &ldquo;I have only packed nine things,&rdquo; you say. &ldquo;Twelve kilos,&rdquo; says the scales. Both are true.</p>
<p>With text in Go it is the same. You see nine characters. The computer sees twelve bytes. An English letter weighs one, an é two, a Hindi or Chinese character three, an emoji four. <code>len</code> is the scales. It says 12 and not 9.</p>
{viz('gorunes')}
<h3>Weighing it piece by piece</h3>
<p>In the animation there is &ldquo;Go café 世&rdquo;. G, o, the space, c, a, f, each one byte. Then é, c3 a9, two bytes. The space, one. And 世, e4 b8 96, three. Together 12.</p>
<p>Look at the places as well. é begins at place 6. The next one begins at 8 and not at 7. If you go through with <code>range</code>, then Go tells you the place in bytes, and it jumps along with the characters. Now type your own name. If it is in Devanagari or has an accent in it, you will see at once why this chapter exists.</p>
<h3>Why it is done like this</h3>
<p>A computer only knows numbers. In the sixties people in America agreed that A is 65, and with 128 numbers they had everything that they needed. Then the rest of the world came along. Today there is one large list for all the scripts of the world, Unicode, with about 150,000 characters. Each has a number. 世 is number 19,990.</p>
<p>One could store each with four bytes. Then an English text would be four times as large as necessary. UTF-8 is cleverer. Frequent, old characters get one byte, rare ones more. And at the first byte one can see how many follow. Two of the three who invented Go, Ken Thompson and Rob Pike, thought this up in September 1992 on a paper place mat in a diner in New Jersey. No wonder that it fits so well into Go.</p>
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
<h3>Three ways of looking at the same text</h3>
<p><code>s[0]</code> gives 71. Not &ldquo;G&rdquo; but the number, since you have asked for a byte. <code>string(s[0])</code> makes the letter out of it again.</p>
<p><code>range</code> gives whole characters. In Go a character is called a rune, and this is nothing but its number in the large list.</p>
<p><code>[]rune(s)</code> spreads out the text so that each character has a place of its own. Now there are 9, and the last one is 世. If you had asked for the last byte with <code>s[len(s)-1]</code>, you would have got the 96, a third of a character. Half a character is what you see on badly made websites as a small black diamond with a question mark.</p>
{table(['Type', 'What it is', 'Example'], [
    ['string', 'Unchangeable bytes, usually UTF-8', '<code>"héllo"</code>'],
    ['byte', 'Alias for uint8, one byte', "<code>'A'</code> is 65"],
    ['rune', 'Alias for int32, one Unicode code point', "<code>'世'</code> is 19990"],
    ['[]byte', 'Changeable bytes', 'for files and the network'],
    ['[]rune', 'Changeable characters', 'for reversing or indexing letters']])}
<h3>Working it out by hand</h3>
<p>Take the word &ldquo;naïve&rdquo;. n, a, v and e take one byte each, so four. The ï takes two. Together six bytes and five runes. In which place does the v begin? n is at 0, a at 1, ï at 2 and 3, so v is at 4. If you had counted by eye, you would have said 3. If somebody now writes <code>s[3]</code>, they get the second half of the ï.</p>
<p>Now cut the text off after three bytes, <code>s[:3]</code>. n, a, and half an ï. Go does not complain, because for Go it is only bytes. The mistake shows up later, when somebody wants to display it. So whenever you shorten text that people have written, go through it by runes and cut at a place that <code>range</code> has given you.</p>
<h3>How one recognises where a character begins</h3>
<p>A byte of an ordinary English letter is below 128. The first byte of a longer character begins with a pattern that says how many follow. All the following ones carry a pattern that says, &ldquo;I am only a continuation.&rdquo; If you jump into the middle of a text, you only have to go back a few steps until you find a beginning. If one byte is damaged, then one character is lost and not the whole rest. This is why UTF-8 has won. More than 98 of 100 web pages use it today.</p>
''', kw=['string', 'UTF-8', 'byte', 'rune', 'code point', 'len', 'RuneCountInString', 'range over string'])

K.lesson('ops', 'Everyday string work', f'''
<h3>The stonemason and the inscription</h3>
<p>An inscription is carved in stone. &ldquo;Pune&rdquo; has turned out to be &ldquo;pune&rdquo;. The stonemason cannot turn the small letter into a large one. He takes a new stone and carves it anew. The old one stays as it was.</p>
<p>In Go strings are of stone. No function changes a text. Each one gives you a new one. So <code>strings.ToUpper(name)</code> alone in a line does nothing. The new stone is made and immediately thrown away. It has to be <code>name = strings.ToUpper(name)</code>. Everybody gets caught by this once.</p>
<p>It has a great advantage. You can give a text to anybody without fear. Nobody can change it behind your back. With a slice you had to worry about that.</p>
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
<h3>Going through the everyday tools</h3>
<p>The line comes with spaces in front and behind, just as people type them in. <code>TrimSpace</code> cuts them off, but only at the edges. <code>Split</code> cuts at &ldquo;, &rdquo;, and three cities come out. <code>Join</code> is the reverse and puts something in between.</p>
<p><code>Index</code> says where Delhi begins: at byte 14. If it is not there, −1 comes back. Not 0, since at 0 the first letter stands.</p>
<p><code>Fields</code> is the friendly sister of Split. It cuts at spaces, no matter how many there are one after the other. For text typed by people it is nearly always the better one.</p>
<h3>The best one is Cut</h3>
<p>&ldquo;asha@example.com&rdquo; is to be divided at the @. In the past one looked for the place with Index, checked whether it is −1, and cut twice. In each of these steps one could be off by one. <code>strings.Cut</code> gives you three things: what is in front, what is behind, and whether the @ was there at all. This one function has made a great many bugs impossible. Look at the third value. If somebody has typed in &ldquo;asha&rdquo;, then it is false, and &ldquo;asha&rdquo; is the whole of it.</p>
{table(['Function', 'Result for the example'], [
    ['<code>strings.Count("cheese", "e")</code>', '3'],
    ['<code>strings.LastIndex("go gopher", "go")</code>', '3'],
    ['<code>strings.Title</code> (deprecated)', 'Use golang.org/x/text/cases'],
    ['<code>strings.EqualFold("Go", "GO")</code>', 'true (ignores case)'],
    ['<code>strings.CutLast("a/b/c", "/")</code> (Go 1.27)', '"a/b", "c", true'],
    ['<code>strings.TrimPrefix("v1.2", "v")</code>', '"1.2"']])}
<h3>Text just as it stands there</h3>
<p>With ordinary quotation marks the backslash has a special meaning. With backquotes it does not. Everything stays as you typed it, line breaks too. For paths in Windows, for search patterns and for a piece of JSON in a test this is the nicer way.</p>
<h3>A small chain with everyday text</h3>
<p>Somebody types a list of names into a field, &ldquo;Asha, Ravi ,Meera,,&rdquo;. One would like to have three clean names. Split at the comma: five pieces, some with spaces, two of them empty. Then go through each one, trim it, and only keep what is not empty. Asha, Ravi, Meera.</p>
<p>People never type the way one imagines it. Two commas, a space in front, a line break at the end from copying. If you write such a function, then use these cases as a test from the beginning. And compare names or email addresses with <code>EqualFold</code> if capital letters should not matter. &ldquo;Asha@Example.com&rdquo; and &ldquo;asha@example.com&rdquo; are the same mailbox to nearly everybody in the world, except to <code>==</code>.</p>
''', kw=['strings package', 'Split', 'Join', 'TrimSpace', 'Contains', 'Cut', 'CutLast', 'raw string', 'ReplaceAll'])

K.lesson('build', 'Building strings and converting numbers', f'''
<h3>Writing a letter anew for each word</h3>
<p>Imagine that somebody writes a letter like this. &ldquo;Dear&rdquo;. Then they take a new sheet and write &ldquo;Dear Mrs&rdquo;. Then a new sheet, &ldquo;Dear Mrs Okoye&rdquo;. For each word everything is copied out once more. With 5 words it is odd. With 1,000 words you have written half a million.</p>
<p>This is what happens if you put a text together in a loop with <code>+=</code>. Each is a new stone.</p>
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
<h3>The sheet on which one goes on writing</h3>
<p><code>strings.Builder</code> is a sheet on which one goes on writing. It starts empty, one does not have to prepare it. <code>WriteString</code> appends. At the end <code>String()</code> gives you the finished text, once.</p>
<p>In the program the square numbers from 1 to 5 are written down with commas in between. 1,4,9,16,25. Look at the question <code>if i &lt; 5</code>. There is no comma after the last. This little detail, the last comma, has annoyed programmers since time immemorial.</p>
<p>For three texts take the plus. It is shorter and just as quick. From a loop on take the builder. Inside it is a slice that moves house, so you already know how it works.</p>
<h3>Numbers and texts</h3>
<p><code>Atoi("42")</code> gives 42, so with 1 it is 43. <code>Atoi("4x2")</code> gives an error, and look at how good it is: <code>parsing "4x2": invalid syntax</code>. It tells you what it was given. If somebody sends you this message at night, you know at once where to look.</p>
<p><code>ParseFloat</code> does the same for decimal numbers, 3.75 times 2 is 7.5. <code>FormatInt(255, 2)</code> writes 255 in the binary system, eight ones.</p>
<h3>The letter A instead of 65</h3>
<p><code>string(65)</code>. You expect &ldquo;65&rdquo;. &ldquo;A&rdquo; comes out. Go reads the number as a character number in the large list. This is logical and still a trap. The tools warn you about it. Use <code>strconv.Itoa(65)</code> or <code>fmt.Sprint(65)</code>.</p>
{note('string(65) gives "A", because it treats the number as a rune. go vet warns about it. Use strconv.Itoa(65) for "65".', 'warn')}
<h3>How large the difference really is</h3>
<p>Calculate it once. You build a text from 10,000 pieces with 10 bytes each. The finished text has 100,000 bytes. With the builder about twice as much is copied, because of the moves. With the plus, piece number k means that everything before it is copied once more. On average this is 50,000 bytes, 10,000 times. So 500 million bytes. For a text that fits on 40 printed pages, half a gigabyte is pushed back and forth.</p>
<p>With five pieces it is 150 bytes, and any thought about it is a waste. So the question is never &ldquo;which one is faster?&rdquo; It is &ldquo;how many pieces can there be?&rdquo; If the number comes from outside and has no limit, take the builder.</p>
''', kw=['strings.Builder', 'strconv', 'Itoa', 'Atoi', 'ParseFloat', 'FormatInt', 'string concatenation'])

K.lesson('unicode', 'Changing text safely', f'''
<h3>Turning a necklace round</h3>
<p>On a thread there are beads. Somebody wants to turn the order round. If each bead is a single one, it is simple. But a few of the beads consist of three parts that belong together, and if one takes them apart and puts them back the other way round, then nothing fits any longer.</p>
<p>If you turn a text round byte by byte, this happens with every é and every न. So first into runes, then turn round.</p>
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
<h3>Looking at the output</h3>
<p>&ldquo;hello&rdquo; becomes &ldquo;olleh&rdquo;. And &ldquo;नमस&rdquo; becomes &ldquo;समन&rdquo;, each character whole. In the loop two fingers move towards each other from both ends, and they swap what they are pointing at. When they meet, it is finished. A text cannot be changed, a <code>[]rune</code> can. So: turn into a slice, change, turn back.</p>
<p>Then a sentence is counted, &ldquo;Room 42B, floor 3&rdquo;. 10 letters and 3 digits. <code>unicode.IsLetter</code> also knows Hindi, Greek and Arabic. If you had written &ldquo;between a and z&rdquo;, then the name Müller would have one letter too few, and with &ldquo;Иван&rdquo; there would be none at all. This is a mistake that people from half the world know from forms. &ldquo;Please use only letters,&rdquo; it says in red, and your name does consist of nothing but letters.</p>
<p>At the end a &ldquo;cat&rdquo; becomes a &ldquo;bat&rdquo;. With pure English text a <code>[]byte</code> is enough.</p>
{deep('reversing by runes is still not perfect', '<p>Some letters are made of several runes, such as a Hindi consonant with a vowel sign, or an emoji with a skin tone. Reversing rune by rune can split them. Full text handling uses grapheme clusters, for example with the golang.org/x/text packages.</p>')}
<h3>Even runes are not yet letters</h3>
<p>It would be nice if the story ended here. But type नमस्ते into the animation. You see three or four signs, depending on how you count, and there are six runes. The small vowel sign is a rune of its own that attaches itself to the consonant. With an emoji of a family there can be seven of them for one single picture.</p>
<p>So &ldquo;How many characters does this have?&rdquo; is a question without a simple answer. Ask instead what you need it for. For space in a database: bytes. For going through it safely: runes. For &ldquo;the user may type 20 characters&rdquo;, ask what the user would call one, and use a package that knows about it.</p>
''', kw=['[]rune', '[]byte', 'reverse string', 'unicode.IsLetter', 'unicode.IsDigit', 'grapheme'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Make strings, join them, print them, use len.</p>',
        '<p>Bytes against runes, the strings and strconv packages, Builder.</p>',
        '<p>UTF-8 decoding, avoiding copies with Builder and the bytes package, safe parsing with errors.</p>',
        '<p>Grapheme clusters, normalisation (NFC and NFD), and zero copy tricks the compiler applies to string and []byte conversions.</p>')}
{grow('Handle text.', 'Parse and format.', 'Handle every language correctly.')}
<h3>A second example: the engraver Mr Haddad</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mr Haddad engraves name plates in Marseille. He charges by the letter, 2 euros each. &ldquo;How do you count them?&rdquo; asks Mrs Lefèvre. &ldquo;With the machine.&rdquo; He has bought a new engraving machine, and it shows a number. &ldquo;LEFÈVRE. Eight.&rdquo; Mrs Lefèvre counts on her fingers. Seven. &ldquo;The machine says eight.&rdquo; He sees it himself now. For the È it has two strokes stored, and it counts strokes.</p>
<p>After her comes a man who wants a plate for his restaurant, in Chinese, two characters. &ldquo;Six,&rdquo; says the machine. From then on he counts with his finger.</p>
<p>A customer calls. On the plate there is &ldquo;Lefevre&rdquo;, without the accent. Could he quickly add it? &ldquo;It is brass,&rdquo; says Mr Haddad. &ldquo;I cannot add anything to brass. I can make you a new one.&rdquo; &ldquo;But it is only one tiny stroke.&rdquo; He makes a new one. The old one he keeps, nobody can say that it has changed.</p>
<p>His apprentice Zohra is to make a long plate for a school, with 40 names. She engraves the first name. Then she takes a new plate, engraves the first and the second. After the sixth plate he comes in. &ldquo;What are you doing?&rdquo; &ldquo;You said that one cannot add anything to brass.&rdquo; He laughs until he has to sit down. He shows her the tray in which one sets the letters out loosely, one after the other, until everything is right. Only then does one engrave, once.</p>
<p>Then there is the gentleman who wants to have a sign that can be read in a mirror, for an ambulance. The machine has a button, &ldquo;reverse&rdquo;. For AMBULANCE it works perfectly. Zohra tries it with LEFÈVRE. It takes the strokes one by one from the back, and the accent sits on the V. She does it by hand. First into whole letters, then turn round.</p>
<p>On a form that comes from the town hall it says, &ldquo;Name (only letters).&rdquo; The computer refuses &ldquo;Haddad-Benaïssa&rdquo;, his wife&rsquo;s name. He sends it in with a plate, engraved, as a present, and a note. &ldquo;All of these are letters. The line is for breathing.&rdquo;</p>
<p>In the evening a woman comes with a name in a script that he has never seen. Four signs, one with a little hook underneath and a dot above. &ldquo;How many letters is that?&rdquo; asks Zohra. He thinks for a long time. &ldquo;Ask her,&rdquo; he says. The woman looks at it. &ldquo;Three,&rdquo; she says. &ldquo;That one belongs to that one.&rdquo; He charges for three.</p>
<h3>A wrong belief</h3>
<p>&ldquo;With len I get the number of letters.&rdquo; With &ldquo;hello&rdquo; it is right. This is the trouble. You test it with English, it is right, and it goes out into the world. Then somebody called Zoë registers, the text is cut off after 20 bytes, in the middle of an emoji, and in the database there is something broken. Test with your own name, with a name with an accent, and with an emoji. Three tests, one minute.</p>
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
<p>Take five words from different languages and guess how many bytes each has. Then type them into the animation. If your guess is right with &ldquo;schön&rdquo; (6), &ldquo;नमस&rdquo; (9) and &ldquo;ok&rdquo; (2), you have understood the suitcase.</p>
<p>And think about which characters a form would have to allow so that all of your friends can write their name correctly. Do not forget the hyphen, the apostrophe and the space.</p>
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
