# Data 2.2: interfaces. Checked against the Go specification (interface types, method sets, implementing an interface,
# type assertions, type switches, the predeclared any), Effective Go (interfaces, conversions, the Stringer convention),
# the Go FAQ (why is my nil error value not equal to nil) and the io and fmt package docs (io.Reader, io.Writer,
# fmt.Stringer).
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-interfaces')
K = Kit()

K.lesson('what', 'Interfaces: what a thing can do', f'''
<h3>The notice in the shop window</h3>
<p>In a shop window there is a notice: &ldquo;Driver wanted. Must have a licence and be able to lift 20 kilos.&rdquo; It does not say, &ldquo;We are looking for Thomas&rdquo; or &ldquo;Graduates of the Müller driving school only&rdquo;. It says what somebody must be able to do. A man comes who has driven a lorry for thirty years, and a student who has had her licence since May. Both can do it, so both fit.</p>
<p>And neither of them had to know about the notice beforehand. Nobody wrote &ldquo;suitable for that shop&rdquo; on their licence.</p>
<p>In Go an interface is this notice. It lists what something must be able to do, meaning which methods it has. Whatever has these methods fits. Automatically.</p>
{gorun('shapes', """
package main

import (
	"fmt"
	"math"
)

type Shape interface {
	Area() float64
}

type Circle struct{ R float64 }
type Square struct{ S float64 }

func (c Circle) Area() float64 { return math.Pi * c.R * c.R }
func (s Square) Area() float64 { return s.S * s.S }

func total(shapes []Shape) float64 {
	sum := 0.0
	for _, s := range shapes {
		sum += s.Area()
	}
	return sum
}

func main() {
	all := []Shape{Circle{R: 1}, Square{S: 2}, Square{S: 3}}
	fmt.Printf("%.2f\\n", total(all))
}
""", {9: 'Shape is any type with an Area method returning float64.',
      16: 'Circle has Area, so it is a Shape. No implements keyword.',
      19: 'total works for every Shape, even ones written later.',
      22: 'The right Area method is picked at run time.'})}
<h3>Circles and squares on one list</h3>
<p><code>Shape</code> says: I need something that has an <code>Area()</code> and gives back a float64. <code>Circle</code> has one, <code>Square</code> has one. Nowhere in either does it say that they are shapes. The compiler looks for itself.</p>
<p><code>total</code> only knows the notice. It goes through the list, asks each one for its area, and adds up. The circle with radius 1 gives 3.14. The square with 2 gives 4, the one with 3 gives 9. Together 16.14, that is what stands there.</p>
<p>Now comes the point of it. Next year somebody writes a <code>Triangle</code> with an Area method. They put it on the list. <code>total</code> works. Nobody has touched it, nobody has built it anew, and the person who wrote it may have been on holiday.</p>
<h3>What it was like without it</h3>
<p>Without interfaces there would have to be a question in <code>total</code> for each kind. If it is a circle, calculate like this. If it is a square, like that. For each new shape one would have to open this function again, and all others that do something similar as well. In a large program these are 40 places, and at one of them somebody forgets it.</p>
<h3>Why it is good that nobody has to sign up</h3>
<p>In Java it says in the class, <code>implements Shape</code>. The author of the class must therefore know the interface. In Go it is the other way round. You can write an interface today that a type fits which somebody wrote ten years ago on another continent. You put up the notice, and people who have been able to do it for a long time fit.</p>
{note('Keep interfaces small. The most useful ones in the standard library have one or two methods: io.Reader, io.Writer, fmt.Stringer, error.', 'tip')}
<h3>Calculating it by hand</h3>
<p>Take a piece of paper and be <code>total</code>. The circle has a radius of 1. Area is pi times radius times radius, so 3.14159 times 1. The first square, 2 times 2, is 4. The second, 3 times 3, is 9. Added up, 16.14159. The program prints two places after the point, so 16.14.</p>
<p>While you were calculating, you had to look each time at what lay in front of you, and for the circle you used a different rule from the one for the squares. But the adding up was the same each time. This is precisely how the work is divided. The adding up belongs to <code>total</code>. The rule for the area belongs to the shape. Neither has to know how the other does it.</p>
<h3>Something that is useful straight away</h3>
<p>Imagine a program that sends messages. Today by email. <code>type Sender interface {{ Send(to, text string) error }}</code>. The rest of the program only knows Sender. Tomorrow text messages are added, and then a letter through a printing service. Three types with a Send method. Nothing else changes.</p>
<p>And in the test you do not want to write to real people. So you build a fourth one that sends nothing at all and only notes down what it should have sent. Then you look whether the right thing stands in the notes. The program does not notice that it is being tested. For most Go programmers this is the reason for which they write their first interface.</p>
''', kw=['interface', 'implicit implementation', 'method set', 'polymorphism', 'duck typing'])

K.lesson('inside', 'Inside an interface value', f'''
<h3>The parcel with a label</h3>
<p>An interface variable is like a parcel with a label. On the label it says what is inside, &ldquo;Circle&rdquo;. And in it lies the thing itself, or a slip that says where it is. Two parts, always.</p>
<p>If somebody calls <code>s.Area()</code>, then Go reads the label, looks up how an area is calculated for a circle, and does it with the content.</p>
{viz('goiface')}
<h3>Trying out all five</h3>
<p>In the animation there is first a circle with radius 2. The label says Circle, the content shows the number, and Area gives 12.57. Take the square with 3 and you get 9 in the same way.</p>
<p>Then take the text &ldquo;hello&rdquo;. It does not get this far. A text has no Area method. It does not fit the notice, and the compiler says so before anything runs.</p>
<p>If you choose nothing, then both parts are empty. This is a nil interface. If somebody calls Area on it, the program stops.</p>
<p>And now the famous one. Choose a nil *Circle. This is a pointer to a circle that points nowhere. The content is empty. But on the label it says *Circle.</p>
<h3>The parcel with nothing in it</h3>
<p>You get a parcel. You ask yourself, &ldquo;Have I received a parcel?&rdquo; Yes. You open it. There is nothing in it. But that is a different question.</p>
<p><code>s == nil</code> asks: is there a parcel? It is there, with a label. So the answer is no, it is not nil. Although nothing is in it.</p>
{gorun('nilerr', """
package main

import "fmt"

type MyErr struct{}

func (e *MyErr) Error() string { return "my error" }

func check(fail bool) error {
	var p *MyErr
	if fail {
		p = &MyErr{}
	}
	return p
}

func checkFixed(fail bool) error {
	if fail {
		return &MyErr{}
	}
	return nil
}

func main() {
	fmt.Println(check(false) == nil)
	fmt.Println(checkFixed(false) == nil)
}
""", {10: 'A typed nil pointer.',
      14: 'Returning it as error fills the type part with *MyErr.',
      20: 'Return a plain nil for success.',
      24: 'false: the interface holds (*MyErr, nil), which is not nil.',
      25: 'true: both parts are empty.'})}
<h3>How this turns into a real bug</h3>
<p><code>check(false)</code> is supposed to say, &ldquo;Everything is fine.&rdquo; In it there is a pointer p to an error, which is empty. It is given back. The return type is <code>error</code>, an interface. So it is packed: label *MyErr, content nothing. Outside somebody asks, &ldquo;Is it nil?&rdquo; The output says <code>false</code>. So the caller believes that there was an error. And if they want to print it, a crash may even follow.</p>
<p><code>checkFixed</code> gives back a bare <code>nil</code> if everything is fine. No parcel. The output says <code>true</code>.</p>
<p>The rule is short. In a function that gives back an <code>error</code>, write <code>return nil</code> when all is well. Never give back a variable of your own error type that happens to be empty. Many experienced people have lost an afternoon to this.</p>
<h3>Copies in the parcel</h3>
<p>When you put a struct into an interface, a copy goes into the parcel. If you then change the original, the content of the parcel stays as it was. If you want both to be the same, then pack a pointer.</p>
<p>This also explains a message that everybody sees in the first month: &ldquo;method has pointer receiver&rdquo;. You have a type Counter, and its method <code>Add</code> has a star. You want to put a Counter into an interface that demands Add, and Go refuses. It is right. In the parcel there would be a copy, Add would change the copy, and nobody would ever see anything of it. So put in <code>&amp;counter</code>, the address. Then it fits.</p>
<h3>What it costs</h3>
<p>If you call a method through an interface, Go first has to look at the label and then in a small table. This takes about one or two billionths of a second longer than a direct call. If you do it a hundred times per second, nobody will ever notice. In a loop that goes through a hundred million pixels, you can measure it. In between lies nearly everything that people write.</p>
''', kw=['interface value', 'dynamic type', 'nil interface', 'typed nil', 'nil error gotcha'])

K.lesson('assert', 'Type assertions, type switches and any', f'''
<h3>Unpacking at customs</h3>
<p>At customs there are parcels. Most of them pass through, nobody has to know what is in them. But sometimes one has to look. &ldquo;Is this a book?&rdquo; If so, then one can open it and read it.</p>
<p>If you have an interface, you only know what is on the notice. If you want to get at the real thing again, you ask with a type assertion.</p>
{gorun('switch', """
package main

import "fmt"

func describe(v any) string {
	switch x := v.(type) {
	case int:
		return fmt.Sprint("int doubled is ", x*2)
	case string:
		return "string of length " + fmt.Sprint(len(x))
	case []int:
		return fmt.Sprint("slice with ", len(x), " items")
	case nil:
		return "nothing"
	default:
		return fmt.Sprintf("something else: %T", x)
	}
}

func main() {
	fmt.Println(describe(21))
	fmt.Println(describe("Go"))
	fmt.Println(describe([]int{1, 2}))
	fmt.Println(describe(nil))
	fmt.Println(describe(2.5))

	var v any = "hello"
	s, ok := v.(string)
	n, ok2 := v.(int)
	fmt.Println(s, ok, n, ok2)
}
""", {5: 'any is another name for interface{}: every type fits.',
      6: 'A type switch. In each case x has the type of that case.',
      15: '%T prints the dynamic type.',
      27: 'Assertion with comma ok: s = "hello", ok = true.',
      28: 'Wrong type: n = 0 and ok2 = false. Without ok it would panic.'})}
<h3>Sorting by kind</h3>
<p><code>describe</code> takes <code>any</code>. This is the notice on which nothing is required. Everybody fits. In return you know nothing about what you get.</p>
<p>The <code>switch</code> with <code>v.(type)</code> looks at the label and goes to the right shelf. For a 21 it is an int, so one can double it, 42. For &ldquo;Go&rdquo; it is a text of length 2. For the slice it counts 2 items. For nil there is a shelf of its own. And for 2.5 nobody has planned anything, so it ends up at the bottom, where <code>%T</code> prints the name of the type. float64.</p>
<p>Notice that x is something different in each case. In the first an int with which one can calculate, in the second a text that has a length. The compiler keeps track of it.</p>
<h3>With a second value or without</h3>
<p><code>s, ok := v.(string)</code>. If it is a text, you get it, and ok is true. <code>n, ok2 := v.(int)</code> does not fit. n is 0, ok2 is false. You know this pattern from the map.</p>
<p>Without the second value the program stops if it is wrong. Only do this if you are so sure that a stop would be the right thing.</p>
<h3>Do not use any for everything</h3>
<p>It is tempting to write <code>any</code> everywhere, since then everything fits. But then the compiler can no longer help you. It is like a cupboard with the label &ldquo;various things&rdquo;. Everything goes in, and nobody finds anything. Use <code>any</code> where it really can be anything, when printing for instance or with foreign JSON. In your own code say what you need.</p>
<h3>Asking whether something can do more</h3>
<p>One can not only ask, &ldquo;Are you a Circle?&rdquo; but also, &ldquo;Can you do this as well?&rdquo; <code>if c, ok := w.(io.Closer)</code> asks whether the thing that you have received as a Writer can also be closed. If so, one closes it. If not, one leaves it alone.</p>
<p>It is as if at the fair somebody asked the fiddler, &ldquo;Can you sing as well, by any chance?&rdquo; If they can, all the better. If not, it goes on with the fiddle. The standard library does this in many places. <code>io.Copy</code> for instance asks whether one of the two knows a shorter way, and if it does, then it saves itself the detour through its own memory.</p>
''', kw=['type assertion', 'comma ok', 'type switch', 'any', 'empty interface', '%T'])

K.lesson('std', 'Interfaces you meet every day', f'''
<h3>The garden hose</h3>
<p>A garden hose fits on the tap in the garden, on the one in the cellar, and on the pump. At the other end one can fit a sprinkler, a brush or a second hose. All of this because at some time people agreed on one connection. The manufacturer of the sprinkler has never seen your tap.</p>
<p>In Go there are two such connections, and half the standard library consists of things that fit them. <code>io.Reader</code>: bytes can be taken out of me. <code>io.Writer</code>: bytes can be put into me. One method each.</p>
{gorun('stringer', """
package main

import (
	"fmt"
	"io"
	"os"
	"strings"
)

type Temp float64

func (t Temp) String() string {
	return fmt.Sprintf("%.1f°C", float64(t))
}

type Upper struct{ w io.Writer }

func (u Upper) Write(p []byte) (int, error) {
	return u.w.Write([]byte(strings.ToUpper(string(p))))
}

func main() {
	fmt.Println(Temp(36.6))

	r := strings.NewReader("hello from a reader\\n")
	io.Copy(Upper{w: os.Stdout}, r)

	var _ io.Writer = Upper{}
}
""", {12: 'Temp has String(), so fmt prints it nicely.',
      18: 'Upper is an io.Writer that wraps another Writer.',
      26: 'io.Copy reads from any Reader and writes to any Writer.',
      28: 'A compile time check that Upper satisfies io.Writer.'})}
<h3>A temperature that introduces itself</h3>
<p><code>Temp</code> is a number with a method <code>String()</code>. If you print it, then fmt looks: is there a String on it? Yes. So <code>36.6°C</code> comes out and not 36.6. You have not told fmt anything about temperatures. It has put up a notice, &ldquo;Whoever has a String may introduce themselves&rdquo;, and you fit.</p>
<h3>A pipe in between</h3>
<p><code>Upper</code> is a Writer that has another Writer inside. What comes in is turned into capital letters and passed on. <code>io.Copy</code> takes from a Reader and gives to a Writer. It does not know that there is a text in front and the screen behind, and that somebody in between is shouting. HELLO FROM A READER.</p>
<p>In the same way one can put a compressor in between, or an encryption, or something that counts how many bytes have gone through. Each part knows only the connection. A download with a progress display, unpacked and checked at the same time, consists of four such pieces that one plugs together in five lines.</p>
{table(['Interface', 'Method', 'Who has it'], [
    ['error', '<code>Error() string</code>', 'every error value'],
    ['fmt.Stringer', '<code>String() string</code>', 'time.Duration, net.IP, your types'],
    ['io.Reader', '<code>Read(p []byte) (n int, err error)</code>', 'os.File, net.Conn, strings.Reader, http request body'],
    ['io.Writer', '<code>Write(p []byte) (n int, err error)</code>', 'os.Stdout, bytes.Buffer, http.ResponseWriter'],
    ['sort.Interface', '<code>Len, Less, Swap</code>', 'anything sort.Sort can sort'],
    ['http.Handler', '<code>ServeHTTP(w, r)</code>', 'every web handler']])}
<h3>Small notices are the strong ones</h3>
<p>In the table nearly every one has a single method. This is no coincidence. The more a notice demands, the fewer fit it. &ldquo;Driver with a licence&rdquo; finds many. &ldquo;Driver with a licence, a diploma in chemistry, and who plays the cello&rdquo; finds nobody. Rob Pike put it like this: &ldquo;The bigger the interface, the weaker the abstraction.&rdquo;</p>
{note('A common guideline is: accept interfaces, return concrete types. Functions that take an io.Reader work with files, network data and test strings alike.', 'tip')}
<h3>Why Read has such a strange shape</h3>
<p><code>Read(p []byte) (n int, err error)</code>. You hand over an empty tray, and the other one puts something on it and says how much. Not, &ldquo;Give me everything.&rdquo; There is a reason for this. A film has 4 gigabytes. If somebody said, &ldquo;Give me everything,&rdquo; the memory would be full. With the tray of 32 kilobytes one goes back and forth until somebody says, &ldquo;That was it.&rdquo; This message is called <code>io.EOF</code>, end of file, and it is not a mistake but a perfectly normal goodbye.</p>
<p>You will hardly ever call Read yourself. <code>io.Copy</code>, <code>bufio.Scanner</code> and <code>json.NewDecoder</code> do it for you. But you should know that behind them there is always the same tray.</p>
''', kw=['fmt.Stringer', 'io.Reader', 'io.Writer', 'io.Copy', 'error interface', 'accept interfaces return structs'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>Define an interface and pass different types to one function.</p>',
        '<p>Type assertions, type switches, any, Stringer, Reader and Writer.</p>',
        '<p>Small interfaces defined where they are used, the typed nil trap, compile time checks, interface embedding such as io.ReadWriter.</p>',
        '<p>Method tables (itabs) and the cost of dynamic calls, devirtualisation by the compiler, and how interfaces enable mocks in tests.</p>')}
{grow('Use interfaces.', 'Design small ones.', 'Know their cost and traps.')}
<h3>A second example: the village fair at Kirkwall</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Every August there is a fair in Kirkwall, and Isla Rendall organises it. In the first year she wrote to people by name. The accordion player, the potter, the woman with the honey. When the accordion player broke his wrist, there was no music. &ldquo;I had asked for Magnus,&rdquo; says Isla, &ldquo;and not for music.&rdquo;</p>
<p>The next year there are notices on the board in the harbour. &ldquo;Stage, 3 pm: somebody who can entertain people for twenty minutes.&rdquo; Seven people turn up. A fiddler, two children who juggle, and an old fisherman who tells stories. He had never thought of himself as an entertainer. He only stood there and talked, as he does every evening. &ldquo;Can you do it for twenty minutes?&rdquo; asks Isla. &ldquo;I have never managed it in less than two hours,&rdquo; he says.</p>
<p>For the generator the notice says, &ldquo;Anything with a blue plug.&rdquo; A tea urn gets connected, a loudspeaker, and a machine for candy floss from 1974. The generator does not know what candy floss is.</p>
<p>On one parcel in the lost property tent it says &ldquo;Hat&rdquo;. A man has been looking for his hat the whole day. He is told, &ldquo;We have something, a hat has been handed in.&rdquo; He opens it. The parcel is empty, the hat must have fallen out. &ldquo;So you do not have one,&rdquo; he says. &ldquo;We have a parcel for a hat,&rdquo; says the volunteer, and she is right too. After this incident there is a rule. If there is no hat, then there is to be no parcel either.</p>
<p>In the raffle everything is wrapped. The prizes are all handled in the same way, number drawn, handed over. Only once does somebody have to look. &ldquo;If there is something alive in it, it has to be given out first.&rdquo; The goldfish was at the very bottom.</p>
<p>The following year Isla is ambitious. &ldquo;Wanted for the stage: must be able to sing, dance, do sound engineering, and bring their own tent.&rdquo; The notice hangs there for six weeks. Nobody writes their name on it. Her sister takes it down, tears it into four pieces, and hangs up each piece on its own. By Thursday all four are filled.</p>
<h3>A wrong belief</h3>
<p>&ldquo;I ought to write an interface for every type, then it is well designed.&rdquo; In Java many people have learned it like this. In Go one waits. As long as there is only one kind of thing, no notice is needed. If a second one is added, or if for a test you want to put something else in place of the database, then write it. And write it where it is needed, in the place that uses it, and only with the methods that are really called there. &ldquo;Accept interfaces, return structs,&rdquo; they say in Go, and with this one gets quite far.</p>
{task('animals', 'e', 'Animals that speak', '<p>Make <code>Dog</code> and <code>Cat</code> fit <code>Speaker</code> so the program prints <code>Woof</code> then <code>Meow</code>.</p>', """
package main

import "fmt"

type Speaker interface {
	Speak() string
}

type Dog struct{}
type Cat struct{}

func main() {
	fmt.Println("add the methods")
}
""", """
package main

import "fmt"

type Speaker interface {
	Speak() string
}

type Dog struct{}
type Cat struct{}

func (Dog) Speak() string { return "Woof" }
func (Cat) Speak() string { return "Meow" }

func main() {
	for _, s := range []Speaker{Dog{}, Cat{}} {
		fmt.Println(s.Speak())
	}
}
""", 'Woof\nMeow\n', 'Give each type a Speak method, then loop over a []Speaker.')}
''', kw=['beginner', 'expert', 'speaker'])

K.lesson('recap', 'Chapter summary', f'''
<p>Look around you in the kitchen and find three &ldquo;interfaces&rdquo;. The socket. The bayonet of the light bulb. The slot of the toaster, into which everything goes that is flat and not wider than 3 centimetres. Say for each what the thing must be able to do and what does not matter at all.</p>
<p>Then explain the empty parcel to somebody in one sentence. If you say, &ldquo;The label is there, only nothing is in it,&rdquo; then you know why <code>check(false) == nil</code> printed <code>false</code>.</p>
{recap([
    '<b>Interfaces</b> list methods. Any type with those methods fits, with no keyword.',
    '<b>Inside</b>: a type part and a value part. nil only when both are empty, so return plain nil errors.',
    '<b>Assertions</b>: v.(T) with comma ok, and type switches for several types. any accepts everything.',
    '<b>Everyday interfaces</b>: error, Stringer, io.Reader, io.Writer, http.Handler.',
    '<b>Design</b>: keep them small, accept interfaces, return concrete types.'],
    'Data 2.3: errors.')}
''', kw=['summary'])

K.quiz('e', 'How does a type implement an interface in Go?', ['implements keyword', 'By having all the methods', 'By embedding it', 'By registering it'], 1, 'Implicit.', 'Having the methods is enough.')
K.quiz('e', 'Which type does every value satisfy?', ['error', 'any', 'Stringer', 'object'], 1, 'No methods.', 'any is interface{} with no methods.')
K.quiz('e', 'What method makes a type an error?', ['String()', 'Error() string', 'Err()', 'Fail()'], 1, 'One method.', 'The error interface has Error() string.')
K.quiz('e', 'What does fmt use if your type has String() string?', ['Nothing', 'It prints the String() result', 'It panics', 'It prints the address'], 1, 'Stringer.', 'fmt checks for the Stringer interface.')
K.quiz('m', 'v holds "hi". What does n, ok := v.(int) give?', ['panic', '0 and false', '"hi" and true', 'compile error'], 1, 'comma ok.', 'A failed assertion with ok gives the zero value and false.')
K.quiz('m', 'And n := v.(int) without ok?', ['0', 'It panics', 'false', 'nil'], 1, 'No safety net.', 'interface conversion panic.')
K.quiz('m', 'A function returns a nil *MyErr as error. Is the result == nil?', ['Yes', 'No, the type part is set', 'Only on Linux', 'It panics'], 1, 'Typed nil.', 'Return a plain nil instead.')
K.quiz('m', 'What does io.Copy need?', ['Two files', 'A Writer and a Reader', 'Two strings', 'A channel'], 1, 'Interfaces.', 'Any Writer and any Reader.')
K.quiz('h', 'What does var _ io.Writer = Upper{} do?', ['Allocates a writer', 'Checks at compile time that Upper satisfies io.Writer', 'Nothing', 'Writes to stdout'], 1, 'Assertion trick.', 'Compilation fails if the method is missing.')
K.quiz('h', 'A method with a pointer receiver. Does T (not *T) satisfy the interface?', ['Yes', 'No, only *T has that method in its method set', 'Only if T is small', 'Only with any'], 1, 'Method sets.', 'The method set of T has only value receiver methods.')
K.quiz('x', 'Interview: why does Go prefer small interfaces defined by the user of a type?', ['Speed only', 'They are easy to satisfy and to mock, and avoid big shared contracts', 'They compile faster', 'Large ones are illegal'], 1, 'The bigger the interface, the weaker the abstraction.', 'A Go proverb.')

K.calc('e', 'Total area of Square{2} and Square{3}?', '13', 'Side squared.', ['4.', '9.', eq('4 + 9 = 13')], check=13)
K.calc('e', 'describe(21) doubles the int. What number does it print?', '42', 'x * 2.', ['x = 21.', '21 &times; 2.', eq('42')], check=42)
K.calc('m', 'Circle{1} plus Square{2} plus Square{3}, to 2 decimals?', '16.14', 'pi + 4 + 9.', ['pi &times; 1 &times; 1 = 3.14159.', '4 + 9 = 13.', eq('16.14')], check=16.14, tol=0.01)
K.calc('m', 'How many words does an interface value use on a 64 bit machine?', '2', 'Type and data.', ['One for the type (or method table).', 'One for the data pointer.', eq('2 words')], check=2)
K.calc('h', 'Bytes in an interface value on 64 bit?', '16', '2 words of 8.', ['Word = 8 bytes.', '2 words.', eq('16 bytes')], check=16)
K.calc('h', 'A type switch has cases int, string, []int, nil, default. describe(2.5) hits which case number (1 = int)?', '5', 'float64 is none of the first four.', ['Not int, string, []int or nil.', 'default is the 5th.', eq('case 5')], check=5)

K.must('Interfaces', 'A set of methods. Types satisfy them implicitly. Keep them small.')
K.must('Interface values', 'Type part plus data part. nil only if both are nil. Return a plain nil error.')
K.must('Getting the type back', 'v.(T) with comma ok, and switch x := v.(type). any accepts every type.')
K.must('Standard ones', 'error, fmt.Stringer, io.Reader, io.Writer, sort.Interface, http.Handler.')
K.must('Design', 'Accept interfaces, return structs. var _ I = (*T)(nil) checks at compile time.')

T = K.topic(
    slug='go-interfaces', topic='go-interfaces', step=(2, 'Types and behaviour', 'go-d2', 'Structs, pointers, methods, interfaces and errors.', 'Intermediate'),
    title='Interfaces', short='Interfaces', badge='2.2', minutes=50,
    lead='Write code that works with many types: implicit interfaces, what an interface value holds, the nil trap, type switches, any, and the io and fmt interfaces.',
    desc='Go interfaces, implicit implementation, interface value, dynamic type, nil interface, typed nil, type assertion, type switch, any, empty interface, fmt.Stringer, io.Reader, io.Writer, io.Copy, compile time interface check',
    summary='Interfaces, interface values, the nil trap, type switches and io interfaces.',
    keywords=['interface', 'any', 'type switch', 'Stringer', 'io.Reader'],
    recap='<p>An interface says what a value can do. Any type with the methods fits, and small interfaces like io.Reader let the whole library plug together.</p>',
    added='2026-12-03')
