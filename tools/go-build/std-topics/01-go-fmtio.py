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
{talk('Every program needs to show results. In Go, the fmt package does this job. Println prints values with spaces and a new line. Printf lets you control the shape of the output with verbs, small codes that start with a percent sign. Think of a bill printed at a shop counter: the item names line up on the left, the prices line up on the right with two decimals. Printf verbs with a width and a precision give you exactly that.')}
{viz('goverbs')}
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
{note('Printf does not add a new line. End the format with <code>\\n</code>. Run <code>go vet</code>: it catches a verb that does not match its argument, such as <code>%d</code> with a string.', 'tip')}
''', kw=['fmt', 'Printf', 'verbs', '%v', '%+v', '%T', 'Sprintf', 'width', 'precision'])

K.lesson('io', 'Readers and Writers: the heart of io', f'''
{talk('Go has two tiny interfaces that power almost all input and output. An io dot Reader has one method, Read, which fills a byte slice and says how many bytes it gave you. An io dot Writer has one method, Write. A file, a network connection, a string, a zip stream and an HTTP response body are all Readers or Writers. So one function such as io dot Copy can move data from any source to any target, the same way one water pipe fits any tap that follows the standard size.')}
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
{table(['Type', 'Reader', 'Writer'], [
    ['<code>*os.File</code>', 'yes', 'yes'],
    ['<code>strings.Reader</code>', 'yes', 'no'],
    ['<code>bytes.Buffer</code>', 'yes', 'yes'],
    ['<code>net.Conn</code>', 'yes', 'yes'],
    ['<code>http.Response.Body</code>', 'yes', 'no'],
    ['<code>gzip.Writer</code>', 'no', 'yes']])}
''', kw=['io.Reader', 'io.Writer', 'io.Copy', 'io.EOF', 'io.ReadAll', 'bytes.Buffer', 'Fprintf'])

K.lesson('files', 'Files and folders with os', f'''
{talk('Saving a shopping list or reading a settings file uses the os package. For small files, os dot WriteFile and os dot ReadFile do everything in one call. For big files, open the file and stream it, so you never hold the whole thing in memory. Always close what you open, with defer right after the error check. File permissions like 0644 mean the owner can read and write, and everyone else can only read.')}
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
{note('A bufio.Scanner refuses lines longer than 64 KiB by default. For huge lines call <code>sc.Buffer(make([]byte, 0, 1024*1024), 10*1024*1024)</code> or use <code>bufio.Reader.ReadString</code>.', 'warn')}
''', kw=['os.ReadFile', 'os.WriteFile', 'os.Open', 'defer Close', 'bufio.Scanner', 'filepath.Join', 'permissions'])

K.lesson('stdin', 'Reading user input and buffered output', f'''
{talk('Command line tools read what the user types from standard input, os dot Stdin, which is just another Reader. A bufio Scanner turns it into lines or words. When you print many lines, a bufio Writer collects them and sends them out in big chunks, which is much faster. Just remember to call Flush at the end, or the last lines stay stuck in the buffer. Try the program below with your own numbers in the input box.')}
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
{sh(['$ printf "10 20\\n5 x 7\\n" | go run .', 'skip "x"', 'total: 42'])}
''', kw=['os.Stdin', 'bufio.Writer', 'Flush', 'strconv.Atoi', 'strings.Fields', 'user input'])

K.lesson('levels', 'From beginner to expert', f'''
{ladder('<p>Println, Printf with %v, %d, %s and %.2f.</p>',
        '<p>ReadFile and WriteFile, Scanner over a file, defer Close, filepath.Join.</p>',
        '<p>Design functions that take io.Reader and io.Writer so they work with files, networks and tests alike.</p>',
        '<p>Stream gigabyte files with constant memory, chain readers (gzip, TeeReader, MultiWriter), write custom Readers.</p>')}
{grow('Print neatly.', 'Read and write files.', 'Stream anything through Reader and Writer.')}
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
