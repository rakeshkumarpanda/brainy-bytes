# Standard library 1.1: fmt, io, os and bufio. Checked against the fmt package docs (the verbs %v %+v %#v %T %d %s %q
# %x %f %e %g %t %p, width and precision, Printf, Sprintf, Fprintf, Errorf), the io package docs (Reader, Writer, Copy,
# ReadAll, EOF), os (ReadFile, WriteFile, Open, Create, MkdirTemp, Args, Exit), bufio (Scanner with a 64 KiB default
# token limit, Writer and Flush) and path/filepath.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task, sh

chapter('go-fmtio')
K = Kit()

K.lesson('fmt', 'Printing with fmt', f'''
<h3>The bill in the restaurant</h3>
<p>Look at a well made bill. On the left there are the dishes, all beginning at the same line. On the right there are the prices, and the decimal points stand exactly one below the other. You see at one glance what was expensive. On a badly made one, everything is squeezed together, and you have to follow each line with your finger.</p>
<p>Both contain the same information. The difference is only the form. In Go the package <code>fmt</code> takes care of the form.</p>
<p><code>Println</code> is the quick note. Everything one after the other, a space in between, finished. <code>Printf</code> is the beautiful bill. You give a pattern in which there are gaps, and for each gap you say how it is to be filled. These gaps begin with a percent sign and are called verbs.</p>
{viz('goverbs')}
<h3>Taking a gap apart</h3>
<p>In the animation the pattern is <code>%8.2f</code>, and the number is 3.14159. Read it from the back. The <code>f</code> stands for a number with a decimal point. The <code>.2</code> says two places after the point. The 8 says that the whole thing is to take up eight characters. &ldquo;3.14&rdquo; has four. So four spaces are put in front of it.</p>
<p>Now try an int with <code>%05d</code> and 42. Five characters, filled up with zeros: 00042. This is how invoice numbers look. And then take <code>%d</code> with 2.5. <code>%d</code> is for whole numbers. Go does not crash. It prints a strange text in which you see that something does not fit. If you ever find <code>%!d(float64=2.5)</code> in an email from a company, then you know what happened there.</p>
{table(['Verb', 'Prints', 'Example output'], [
    ['<code>%v</code>', 'Any value in its default form', '<code>{{Asha 30}}</code>'],
    ['<code>%+v</code>', 'Structs with field names', '<code>{{Name:Asha Age:30}}</code>'],
    ['<code>%#v</code>', 'Go syntax for the value', '<code>main.User{{Name:"Asha", Age:30}}</code>'],
    ['<code>%T</code>', 'The type', '<code>main.User</code>'],
    ['<code>%d</code>, <code>%x</code>, <code>%b</code>', 'Integer in base 10, 16, 2', '<code>255 ff 11111111</code>'],
    ['<code>%f</code>, <code>%.2f</code>, <code>%e</code>', 'Floats', '<code>3.141590 3.14 3.141590e+00</code>'],
    ['<code>%s</code>, <code>%q</code>', 'String, quoted string', '<code>hi "hi"</code>'],
    ['<code>%t</code>', 'Boolean', '<code>true</code>'],
    ['<code>%8.2f</code>, <code>%-10s</code>', 'Width 8 right aligned, width 10 left aligned', '<code>    3.14</code>']])}
<h3>The three that you need every day</h3>
<p><code>%v</code> prints anything, however it is. If you are in a hurry, take this. <code>%+v</code> prints structs with the names of their fields, and this is what you want when looking for a mistake. <code>%q</code> puts quotation marks around it. This sounds like a trifle. But with <code>%q</code> you see that a name is &ldquo;Asha &rdquo; with a space at the end, and this space has perhaps just cost you an hour.</p>
{gorun('verbs', """
package main

import "fmt"

type User struct {
	Name string
	Age  int
}

func main() {
	u := User{"Asha", 30}
	fmt.Printf("%v | %+v | %T %T\\n", u, u, 42, 2.5)
	fmt.Printf("%d %x %b %o\\n", 255, 255, 255, 255)
	fmt.Printf("[%8.2f] [%-8.2f] [%08.3f]\\n", 3.14159, 3.14159, 3.14159)
	fmt.Printf("%s %q %t\\n", "tea", "tea", true)

	items := []string{"Tea", "Samosa", "Lassi"}
	prices := []float64{15, 20, 45.5}
	for i, it := range items {
		fmt.Printf("%-8s %7.2f\\n", it, prices[i])
	}
	line := fmt.Sprintf("total=%.2f", 80.5)
	fmt.Println(line, len(line))
}
""", {11: 'The struct plain and with field names, then the types of two numbers.',
      12: 'The same number in base 10, 16, 2 and 8.',
      13: 'Width 8 with 2 decimals, right aligned, then left aligned (minus), then padded with zeros.',
      14: '%q adds double quotes and escapes, handy in logs.',
      19: 'A tidy bill: names padded to 8 on the left, prices right aligned in 7 columns.',
      21: 'Sprintf builds a string instead of printing it.'})}
<h3>Reading the output</h3>
<p>In the first line stands the same person twice, once bare, once with field names. Then the types of 42 and 2.5.</p>
<p>In the second there is 255 four times. <code>255 ff 11111111 377</code>. In base 10, 16, 2 and 8. The number is always the same. Only the way of writing it changes, as with 12 o&rsquo;clock and noon.</p>
<p>In the third there are brackets around it so that one can see the spaces. Right aligned, left aligned with a minus sign, and filled up with zeros.</p>
<p>Then comes the bill. <code>%-8s</code> for the name: eight characters, left. <code>%7.2f</code> for the price: seven characters, two places. 15.00, 20.00 and 45.50, with the points below one another.</p>
<p>At the end <code>Sprintf</code>. It prints nothing. It gives you the text so that you can do something with it. The S stands for string.</p>
{note('Printf does not add a new line. End the format with <code>\\n</code>. Run <code>go vet</code>: it catches a verb that does not match its argument, such as <code>%d</code> with a string.', 'tip')}
<h3>Building a table for a report</h3>
<p>Say that you want to print three towns with their number of inhabitants and the change in percent. Pattern: <code>%-12s %10d %+6.1f%%</code>. The town gets 12 characters on the left. The number gets 10 on the right. The change gets 6, with one decimal place and always with a sign, this is what the plus is for. And two percent signs one after the other make one real one.</p>
<p>For Pune it could say <code>Pune</code>, then a few spaces, then 3124458, then <code>+1.4%</code>. Draw it on squared paper, one character per square. You will see at once whether 12 is enough for the longest name. If a name is longer than its field, Go does not cut it off. It pushes everything after it to the right, and the table gets a bump. With <code>%-12.12s</code> it is cut off. The number after the point is a maximum here.</p>
<p>For tables whose width you do not know beforehand there is the package <code>text/tabwriter</code>. It first looks at everything, then takes the width that is needed. The command <code>go test</code> uses it for its own output.</p>
''', kw=['fmt', 'Printf', 'verbs', '%v', '%+v', '%T', 'Sprintf', 'width', 'precision'])

K.lesson('io', 'Readers and Writers: the heart of io', f'''
<h3>Water does not care about the pipe</h3>
<p>Water comes from a spring, from a tank or from a well. It flows into a glass, into a washing machine or onto a field. In between there are pipes that all have the same thread. Nobody builds a special pipe for &ldquo;from the well to the washing machine&rdquo;.</p>
<p>In Go there are two threads. Whatever one can get bytes out of is a <code>Reader</code>. Whatever one can put bytes into is a <code>Writer</code>. You met them in the chapter on interfaces. Here you will see how the water really flows.</p>
{gorun('readers', """
package main

import (
	"bytes"
	"fmt"
	"io"
	"os"
	"strings"
)

func main() {
	src := strings.NewReader("Hello, Gopher!")
	buf := make([]byte, 5)
	for {
		n, err := src.Read(buf)
		fmt.Printf("read %d bytes: %q\\n", n, buf[:n])
		if err == io.EOF {
			break
		}
	}

	var out bytes.Buffer
	n, _ := io.Copy(&out, strings.NewReader("copied text"))
	fmt.Println(n, out.String())

	fmt.Fprintf(os.Stdout, "Fprintf writes to any %s\\n", "io.Writer")
	all, _ := io.ReadAll(io.LimitReader(strings.NewReader("abcdefgh"), 3))
	fmt.Println(string(all))
}
""", {12: 'A string becomes a Reader.',
      13: 'Read at most 5 bytes at a time.',
      15: 'n says how many bytes are real. Always use buf[:n].',
      17: 'io.EOF means the data has ended. It is not a failure.',
      22: 'bytes.Buffer is a Writer that keeps everything in memory.',
      23: 'Copy pumps from any Reader into any Writer and returns the byte count.',
      26: 'os.Stdout is also a Writer.',
      27: 'Readers can wrap readers: LimitReader stops after 3 bytes.'})}
<h3>Drinking with a small cup</h3>
<p>&ldquo;Hello, Gopher!&rdquo; has 14 characters. The cup, <code>buf</code>, holds 5. So one goes several times.</p>
<p>First sip: 5 bytes, &ldquo;Hello&rdquo;. Second: 5 bytes, &ldquo;, Gop&rdquo;. Third: only 4, &ldquo;her!&rdquo;, there was no more left. Fourth: 0 bytes, and with it the message <code>io.EOF</code>, &ldquo;end&rdquo;. This is not an error. It is the last page of a book.</p>
<p>Look closely at <code>buf[:n]</code>. In the third round there are only 4 fresh bytes in the cup. In the fifth place there is still the &ldquo;p&rdquo; from the round before. If you took the whole cup, you would read &ldquo;her!p&rdquo;. This is a classic mistake. Files come out a little bit too long, with rubbish at the end. So never take more than n.</p>
<h3>Let somebody else do the carrying</h3>
<p>Mostly you do not do this yourself. <code>io.Copy</code> goes back and forth until the end is reached, and says how much it was. 11 bytes, &ldquo;copied text&rdquo;. With a cup of 32 kilobytes. A film with 4 gigabytes therefore never needs more than 32 kilobytes of memory.</p>
<p><code>Fprintf</code> is Printf with an address in front. Where should it go? To the screen, into a file, to a browser. <code>io.LimitReader</code> is a tap that closes after 3 bytes. &ldquo;abc&rdquo;. This is useful when strangers send you something and you do not know how much. You say, &ldquo;At most 10 megabytes,&rdquo; and nobody can flood your cellar.</p>
{table(['Type', 'Reader', 'Writer'], [
    ['<code>*os.File</code>', 'yes', 'yes'],
    ['<code>strings.Reader</code>', 'yes', 'no'],
    ['<code>bytes.Buffer</code>', 'yes', 'yes'],
    ['<code>net.Conn</code>', 'yes', 'yes'],
    ['<code>http.Response.Body</code>', 'yes', 'no'],
    ['<code>gzip.Writer</code>', 'no', 'yes']])}
<h3>Pipes in a row</h3>
<p>The nicest thing about it is that one can screw pipes together. <code>gzip.NewWriter(file)</code> is a Writer that compresses and passes on to the file. <code>io.TeeReader(source, copy)</code> is a T piece: whatever flows through also flows into the copy. <code>io.MultiWriter(a, b)</code> writes to both.</p>
<p>An example from life. Somebody uploads a picture. You want to save it, and at the same time calculate a fingerprint, so that you can recognise whether you already have it. Without pipes: save it, open it again, read it again, calculate. With pipes: <code>io.Copy(io.MultiWriter(file, hash), upload)</code>. It flows through once and arrives in both places. With a picture of 5 megabytes it makes no difference. With 10,000 pictures you have saved 50 gigabytes of reading.</p>
<p>Each part has one single method and knows nothing about the others. This is why there are so many of them, and why they all fit.</p>
''', kw=['io.Reader', 'io.Writer', 'io.Copy', 'io.EOF', 'io.ReadAll', 'bytes.Buffer', 'Fprintf'])

K.lesson('files', 'Files and folders with os', f'''
<h3>Moving house with boxes or carrying everything at once</h3>
<p>If you want to bring a book from one room to the other, you take it in your hand. If you want to move a library, you do not take the whole library in your hand. You go with boxes.</p>
<p>With files it is the same. A list with settings: read everything at once, <code>os.ReadFile</code>. A log file with 20 gigabytes: open it, read it bit by bit, close it. If you read it all at once, the memory is full, and the operating system stops the program.</p>
{gorun('files', """
package main

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
)

func main() {
	dir, err := os.MkdirTemp("", "shop")
	if err != nil {
		fmt.Println(err)
		return
	}
	defer os.RemoveAll(dir)
	path := filepath.Join(dir, "list.txt")

	err = os.WriteFile(path, []byte("rice\\nmilk\\neggs\\n"), 0o644)
	fmt.Println("write error:", err)

	data, _ := os.ReadFile(path)
	fmt.Printf("%d bytes\\n", len(data))

	f, err := os.Open(path)
	if err != nil {
		fmt.Println(err)
		return
	}
	defer f.Close()
	sc := bufio.NewScanner(f)
	n := 0
	for sc.Scan() {
		n++
		fmt.Println(n, sc.Text())
	}
	fmt.Println("scan error:", sc.Err())

	_, err = os.ReadFile(filepath.Join(dir, "missing.txt"))
	fmt.Println(os.IsNotExist(err))
}
""", {11: 'A fresh temporary folder, so the example never touches your own files.',
      16: 'Clean up the folder when main ends.',
      17: 'filepath.Join uses the right slash for Windows, macOS or Linux.',
      19: 'One call writes the whole file. 0o644 is the permission.',
      22: 'One call reads it back.',
      25: 'Open for streaming, line by line.',
      30: 'Close it when main returns.',
      31: 'Scanner splits the stream into lines.',
      36: 'Always check sc.Err after the loop.',
      38: 'A missing file gives an error you can test.'})}
<h3>Following the shopping list</h3>
<p>The program first creates a folder of its own that nobody else uses, and clears it away at the end. This is how one also does it in tests.</p>
<p>Then the list is written, three lines, <code>write error: &lt;nil&gt;</code>. This <code>&lt;nil&gt;</code> is good news. After reading it back there are 15 bytes. Count: rice and a line break is 5, milk 5, eggs 5.</p>
<p>Then the same thing in small pieces. <code>os.Open</code> opens. Then the check whether it worked. And only then <code>defer f.Close()</code>. In precisely this order, since if opening has failed, then there is nothing to close. The Scanner serves one line after the other. 1 rice, 2 milk, 3 eggs.</p>
<p>After the loop there is <code>sc.Err()</code>. The loop ends when the file is finished. It also ends if in the middle the disk fails. From the outside both look the same. Only this line tells you which it was. Most people forget it.</p>
<p>And finally a file is looked for that does not exist. <code>true</code>, precisely this error was meant.</p>
<h3>The number 0o644</h3>
<p>Three digits, for three groups. The owner, the group, everybody else. 4 stands for reading, 2 for writing, added up 6 for both. So the owner may read and write, all the others may only read. For a file with passwords one takes 0o600. Then only the owner may do anything at all with it.</p>
{note('A bufio.Scanner refuses lines longer than 64 KiB by default. For huge lines call <code>sc.Buffer(make([]byte, 0, 1024*1024), 10*1024*1024)</code> or use <code>bufio.Reader.ReadString</code>.', 'warn')}
<h3>Writing without a half finished file</h3>
<p>Imagine that the power fails while you are writing. Half of the file is new, the other half is missing, and the old one is gone. For settings this is a disaster.</p>
<p>The trick: write the new one beside it, under a different name. When it is complete, rename it to the right name with <code>os.Rename</code>. Renaming happens in a single moment. Either the old one is there or the new one, never half of one. This is how editors and databases do it.</p>
<h3>Finding your way around in folders</h3>
<p><code>os.ReadDir</code> lists a folder. <code>filepath.WalkDir</code> goes through everything that is below, also the folders in the folders. For each thing it calls a function of yours with the path. Count all files that end in &ldquo;.jpg&rdquo;, and add up their sizes. Twelve lines, and you know why your disk is full.</p>
<p>One thing belongs to it that is easily overlooked. If a path comes from outside, from a web form for instance, then somebody can write <code>../../etc/passwd</code>. Two dots mean, &ldquo;one floor higher.&rdquo; So they climb out of your folder. Since Go 1.24 there is <code>os.OpenRoot("uploads")</code>. Whatever you open through it stays inside, no matter how many dots somebody types in. If you store files for strangers, then use it always.</p>
''', kw=['os.ReadFile', 'os.WriteFile', 'os.Open', 'defer Close', 'bufio.Scanner', 'filepath.Join', 'permissions'])

K.lesson('stdin', 'Reading user input and buffered output', f'''
<h3>The assembly line for text</h3>
<p>Many of the best tools on a computer are tiny. One finds lines. One sorts. One counts. Each one takes text at the front and puts out text at the back, and with a small vertical stroke one connects them. A program of yours can join in. All it has to do is to read from <code>os.Stdin</code> and write to <code>os.Stdout</code>.</p>
{gorun('sum', """
package main

import (
	"bufio"
	"fmt"
	"os"
	"strconv"
	"strings"
)

func main() {
	in := bufio.NewScanner(os.Stdin)
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()

	total := 0
	for in.Scan() {
		for _, word := range strings.Fields(in.Text()) {
			n, err := strconv.Atoi(word)
			if err != nil {
				fmt.Fprintf(out, "skip %q\\n", word)
				continue
			}
			total += n
		}
	}
	fmt.Fprintln(out, "total:", total)
}
""", {12: 'Read the input one line at a time.',
      13: 'Buffer the output.',
      14: 'Without Flush the text may never appear.',
      18: 'Fields splits on any spaces or tabs.',
      19: 'Atoi turns text into an int, or returns an error.',
      21: 'Fprintf writes into the buffer.'}, stdin='10 20\n5 x 7\n')}
<h3>Going through what was typed in</h3>
<p>Two lines come in, <code>10 20</code> and <code>5 x 7</code>. The Scanner brings the lines, <code>Fields</code> cuts each into words, <code>Atoi</code> makes numbers of them. 10, 20 and 5 are added. The x is not a number. The program does not stop. It says <code>skip "x"</code> and goes on. 7 more, together 42.</p>
<p>This is a decision. One could also have stopped. With numbers for the tax office this would have been better. With a tool for in between, it is friendlier to go on and to say what was left out. The only bad thing would be to say nothing.</p>
<h3>The bus that only leaves when it is full</h3>
<p><code>bufio.NewWriter</code> collects. Each time something is really handed to the operating system, it takes some time, no matter whether it is one letter or 4,000. If you print a million lines individually, the bus drives a million times with one passenger. With the buffer it leaves when it is full.</p>
<p>At the end there are still a few people sitting in it who would like to get going. <code>out.Flush()</code> sends off the last bus. If you forget it, the last lines are missing, and it is always the last ones, and always only sometimes. This is why there is a defer for it directly beneath.</p>
{sh(['$ printf "10 20\\n5 x 7\\n" | go run .', 'skip "x"', 'total: 42'])}
<h3>Errors belong on a different track</h3>
<p>There is a third channel, <code>os.Stderr</code>. It is for messages to people. If your program is in the middle of a chain and prints &ldquo;Attention, x skipped&rdquo; on Stdout, then this sentence ends up as data in the next program. On Stderr it appears on the screen and does not get into the chain. <code>fmt.Fprintln(os.Stderr, "...")</code> is all that is needed.</p>
<h3>Three sources for the settings</h3>
<p>A tool gets to know in different ways what it is supposed to do. What stands behind the name when it is called, <code>os.Args</code>. What is in the environment, <code>os.Getenv("PORT")</code>. And what comes through Stdin. As a rule of thumb: what to do goes behind the name. Passwords and what differs from computer to computer goes into the environment. The data itself comes through the pipe.</p>
<p>Passwords never belong behind the name. Everybody on the same computer can see with one command which programs are running and with which arguments. This surprises many people.</p>
<p>At the end the program says how it went, with a number. 0 for good, everything else for bad. <code>os.Exit(1)</code>. The next one in the chain, or the server that builds your program, reads only this number. If your tool prints an error and still ends with 0, then for the rest of the world it was a success. And careful, <code>os.Exit</code> leaves at once. The defers do not run any more, and the last bus stays where it is.</p>
''', kw=['os.Stdin', 'bufio.Writer', 'Flush', 'strconv.Atoi', 'strings.Fields', 'user input'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Println, Printf with %v, %d, %s and %.2f.</p>',
        '<p>ReadFile and WriteFile, Scanner over a file, defer Close, filepath.Join.</p>',
        '<p>Design functions that take io.Reader and io.Writer so they work with files, networks and tests alike.</p>',
        '<p>Stream gigabyte files with constant memory, chain readers (gzip, TeeReader, MultiWriter), write custom Readers.</p>')}
{grow('Print neatly.', 'Read and write files.', 'Stream anything through Reader and Writer.')}
<h3>Calculating the buses</h3>
<p>A program writes 1 million lines with 50 bytes each. Each single handing over to the operating system costs about 1 microsecond. Without a buffer this is a million times, so 1 second only for driving. With a buffer of 4,096 bytes, 81 lines fit on the bus. Then there are about 12,300 trips, so 0.012 seconds. The content is precisely the same.</p>
<p>The same goes for reading. This is why one nearly always sees a <code>bufio</code> around a file. It is the cheapest acceleration in this chapter. Two lines, a factor of 80.</p>
<h3>A second example: the harbour office in Tromsø</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>In the harbour office in Tromsø Ragnhild Eira writes the arrivals board. For years she had written it by hand, as it came. &ldquo;Nordlys 14.30 quay 3. Havfrue quay 1 at 9.15.&rdquo; The people in front of it moved their lips while reading. Her niece draws lines on it with a pencil. The ship on the left, 12 characters. The time in the middle. The quay on the right, always with two digits, 03. &ldquo;Now I can see it from the café,&rdquo; says the owner of the café.</p>
<p>The passenger lists come by boat, by post, by telephone and lately by email. In the past there was a different form for each. Now there is a grey tray on the counter. It does not matter where the paper comes from. Whatever is in the tray is worked on, and what is finished goes into the blue one. The one who fetches from the blue one has never asked what the paper went through.</p>
<p>One list has 900 names. The trainee wants to learn it by heart, carry it over, and write it down. He gets as far as 40. &ldquo;Take it page by page,&rdquo; says Ragnhild. He makes himself a pad with 25 lines. For the last page he only has 12 names. But on the pad there are still the 13 from the page before, in pencil, not quite rubbed out. On that day 13 people arrive in Tromsø twice.</p>
<p>When the list ends, it says &ldquo;End&rdquo; at the bottom. Once it did not say so. The trainee thought, &ldquo;Then that was all.&rdquo; The fax had stopped in the middle. &ldquo;If there is no &rsquo;End&rsquo; there, ring them up,&rdquo; says Ragnhild. &ldquo;It is quiet when it is finished, and it is quiet when it is broken.&rdquo;</p>
<p>The post for the ships used to go out letter by letter. The boy ran to quay 5, came back, ran to quay 5. Now they collect until the bag is full. In the evening Ragnhild calls each time, &ldquo;Is there anything left in the bag?&rdquo; On one 23 December nobody had called. There were six letters in it, and they were found in January.</p>
<p>In the old log book she never crosses anything out. When a page has to be changed, she writes it out new, checks it, and only then exchanges it. &ldquo;And if there is a fire in between?&rdquo; asks the niece. &ldquo;Then either the old one is in the book or the new one,&rdquo; she says. &ldquo;But never half a page.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;io.EOF is an error, so I treat it like one.&rdquo; It is given back in the place for errors, but it only means that nothing more is coming. If your loop reports &ldquo;Error: EOF&rdquo; at the end, then it has read everything successfully and is complaining about it. The other way round there is <code>io.ErrUnexpectedEOF</code>. This one means, &ldquo;I was promised 100 bytes, and after 60 it was over.&rdquo; This is indeed a fault, a broken download for instance. Both sound alike and mean the opposite.</p>
{task('count', 'e', 'Count words', '<p>Count the words in the text with a Scanner set to <code>bufio.ScanWords</code> and print <code>words: 7</code>.</p>', """
package main

import (
	"bufio"
	"fmt"
	"strings"
)

func main() {
	text := "go is fun\\nand go is fast"
	sc := bufio.NewScanner(strings.NewReader(text))
	_ = sc
	fmt.Println("words: 0")
}
""", """
package main

import (
	"bufio"
	"fmt"
	"strings"
)

func main() {
	text := "go is fun\\nand go is fast"
	sc := bufio.NewScanner(strings.NewReader(text))
	sc.Split(bufio.ScanWords)
	n := 0
	for sc.Scan() {
		n++
	}
	fmt.Println("words:", n)
}
""", 'words: 7\n', 'Call sc.Split(bufio.ScanWords) before the loop, then count each Scan.')}
''', kw=['beginner', 'expert', 'count words'])

K.lesson('recap', 'Chapter summary', f'''
<p>Take a shop receipt and describe it with verbs. How many characters for the name, how many for the price, how many decimal places, left or right? Then write the Printf for one line and try it out with three products.</p>
<p>And answer in one sentence each: why <code>buf[:n]</code> and not <code>buf</code>? What does Flush do? What does <code>sc.Err()</code> tell you that the end of the loop does not?</p>
{recap([
    '<b>fmt</b>: Println, Printf with verbs, Sprintf for strings, Fprintf for any Writer. Width and precision shape the output.',
    '<b>io</b>: Reader and Writer are one method each. io.Copy, io.ReadAll, io.EOF.',
    '<b>os</b>: ReadFile, WriteFile, Open, Create, MkdirTemp. defer f.Close() after the error check.',
    '<b>bufio</b>: Scanner for lines and words (64 KiB limit), Writer with Flush for fast output.',
    '<b>filepath.Join</b> builds paths that work on every system.'],
    'Standard library 1.2: JSON.')}
''', kw=['summary'])

K.quiz('e', 'Which verb prints a struct with its field names?', ['%v', '%+v', '%T', '%s'], 1, 'Plus.', '%+v adds the names.')
K.quiz('e', 'What does %.2f do to 3.14159?', ['3.14159', '3.14', '3', '3.1'], 1, 'Two decimals.', 'Precision 2.')
K.quiz('e', 'Which verb prints the type of a value?', ['%t', '%T', '%v', '%d'], 1, 'Capital T.', '%t is for booleans.')
K.quiz('e', 'Which function reads a whole file in one call?', ['os.Open', 'os.ReadFile', 'io.Copy', 'bufio.Scan'], 1, 'Small files.', 'It returns the bytes and an error.')
K.quiz('m', 'How many methods does io.Reader have?', ['0', '1', '2', '4'], 1, 'Read only.', 'Tiny interfaces are easy to satisfy.')
K.quiz('m', 'What does io.EOF mean?', ['A crash', 'The data has ended normally', 'Permission denied', 'Disk full'], 1, 'End of file.', 'Stop reading, it is not a failure.')
K.quiz('m', 'Where do you put defer f.Close()?', ['Before os.Open', 'Right after checking the error from os.Open', 'At the end of main', 'Never'], 1, 'After the check.', 'If Open failed, f is nil.')
K.quiz('m', 'What happens if you forget Flush on a bufio.Writer?', ['Nothing', 'The last buffered text may never be written', 'A compile error', 'A panic'], 1, 'Stuck bytes.', 'defer w.Flush().')
K.quiz('h', 'Default longest token a bufio.Scanner accepts?', ['4 KiB', '64 KiB', '1 MiB', 'Unlimited'], 1, 'MaxScanTokenSize.', 'Raise it with Buffer.')
K.quiz('h', 'Why accept io.Reader instead of a file name in a parse function?', ['Speed only', 'Then it works with files, network data and test strings alike', 'The compiler needs it', 'To avoid errors'], 1, 'Flexibility.', 'Tests can pass strings.NewReader.')
K.quiz('x', 'Interview: how do you process a 20 GB log file with low memory?', ['os.ReadFile', 'Open it and stream with bufio.Scanner or Reader, line by line', 'Load it into a map', 'Split it by hand'], 1, 'Stream.', 'Memory stays constant.')

K.calc('e', 'How many characters does <code>fmt.Sprintf("%8.2f", 3.14159)</code> produce?', '8', 'Width 8.', ['3.14 is 4 characters.', 'Padded with 4 spaces.', eq('8 characters')], check=8)
K.calc('e', 'Reading "Hello, Gopher!" (14 bytes) with a 5 byte buffer. How many reads return data?', '3', '5 + 5 + 4.', ['First 5 bytes.', 'Next 5 bytes.', 'Last 4 bytes.', eq('3 reads with data')], check=3)
K.calc('m', 'How many digits does <code>fmt.Sprintf("%b", 255)</code> print?', '8', 'Powers of 2.', ['255 = 256 &minus; 1.', '256 is 2 to the power 8.', eq('11111111 has 8 digits')], check=8)
K.calc('m', 'Permission 0644 in octal. What is it in decimal?', '420', '6*64 + 4*8 + 4.', ['6 &times; 64 = 384.', '4 &times; 8 = 32.', '4 &times; 1 = 4.', eq('384 + 32 + 4 = 420')], check=420)
K.calc('h', 'A 4096 byte bufio.Writer receives 10,000 lines of 41 bytes. About how many writes reach the OS?', '101', 'Total over buffer.', ['10,000 &times; 41 = 410,000 bytes.', '410,000 / 4096 = 100.1.', eq('about 101 writes instead of 10,000')], check=101)
K.calc('h', 'The input "10 20" then "5 x 7". What total does the sum program print?', '42', 'Skip x.', ['10 + 20 = 30.', '5 + 7 = 12.', eq('30 + 12 = 42')], check=42)

K.must('fmt', 'Println, Printf, Sprintf, Fprintf, Errorf. Verbs %v %+v %#v %T %d %s %q %f %t. Width and precision like %8.2f.')
K.must('io', 'Reader.Read(p) (n, err), Writer.Write(p). Use buf[:n]. io.EOF ends the stream. io.Copy, io.ReadAll.')
K.must('Files', 'os.ReadFile and os.WriteFile for small files. os.Open or os.Create, check err, then defer Close.')
K.must('bufio', 'Scanner for lines (Split(ScanWords) for words), check sc.Err(). Writer plus Flush.')
K.must('Paths and input', 'filepath.Join, os.MkdirTemp, os.Stdin, strconv.Atoi for numbers.')

T = K.topic(
    slug='go-fmtio', topic='go-fmtio', step=(1, 'Text, files and data', 'go-s1', 'Printing, files, JSON and time.', 'Intermediate'),
    title='fmt, io and files', short='fmt and io', badge='1.1', minutes=45,
    lead='Print neat output with fmt verbs, understand the io.Reader and io.Writer interfaces, read and write files with os, and handle input and output fast with bufio.',
    desc='Go fmt Printf verbs, %v %+v %T width precision, Sprintf, Fprintf, io.Reader, io.Writer, io.Copy, io.EOF, os.ReadFile, os.WriteFile, os.Open, defer Close, bufio.Scanner, bufio.Writer Flush, filepath.Join, os.Stdin',
    summary='fmt verbs, io.Reader and io.Writer, files with os and bufio.',
    keywords=['fmt', 'Printf', 'io.Reader', 'os.ReadFile', 'bufio'],
    recap='<p>fmt shapes output, io moves bytes between any Reader and Writer, os opens files, and bufio makes it fast.</p>',
    added='2026-12-03')
