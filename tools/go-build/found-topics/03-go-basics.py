# Foundations 2.1: variables, types, constants and zero values. Checked against the Go specification (go.dev/ref/spec:
# variable declarations, short variable declarations, zero values, numeric types, constants, iota, conversions),
# Effective Go and the Go tour (basics). int is 64 bits on 64 bit platforms. Integer overflow wraps around for
# unsigned and two's complement signed values at run time, while constant overflow is a compile error.
from cvkit import Kit, ladder, note, deep, table, steps, viz, eq, scene, fx
from coreaikit import wwh, versus, recap
from pykit import grow
from cykit import talk
from gokit import chapter, gorun, task

chapter('go-basics')
K = Kit()

K.lesson('vars', 'Variables: boxes with a name and a type', f'''
<h3>The spice shelf</h3>
<p>In a kitchen there are jars on a shelf. On each there is a label: &ldquo;Turmeric&rdquo;, &ldquo;Salt&rdquo;, &ldquo;Sugar&rdquo;. If you need something, you do not taste your way through all the jars. You read the label. And nobody would pour milk into the jar for salt.</p>
<p>A variable is such a jar. It has a name, so that one finds it again. It has something in it, the value. And it has a type, that is what kind of thing belongs in it. The first two are the same in every language. With the third Go is strict: a jar for whole numbers stays one for whole numbers, from the beginning to the end.</p>
{wwh('A variable is a name for a place in memory that holds one value of one fixed type.',
     'Programs need to remember things: a price, a name, a score. The type tells Go how much memory to use and which operations are allowed.',
     'var x int = 5, or var x = 5, or x := 5 inside a function. Go picks the type from the value when you leave it out.')}
{gorun('vars', """
package main

import "fmt"

var appName = "Brainy Bytes"

func main() {
	var age int = 12
	var price float64
	city := "Pune"
	a, b := 3, 4
	a, b = b, a
	fmt.Println(appName, age, price, city)
	fmt.Println("swapped:", a, b)
	fmt.Printf("%T %T %T\\n", age, price, city)
}
""", {5: 'A package level variable. := is not allowed outside functions, so var is used.',
      8: 'The long form: name, type and value.',
      9: 'No value given, so price gets the zero value of float64, which is 0.',
      10: 'The short form. Go sees a string value and makes city a string.',
      11: 'Two variables in one line.',
      12: 'Swap without a temporary variable. Go works out the right side first, then assigns.',
      15: 'Printf with %T prints the type of each value.'})}
<h3>Going through the jars</h3>
<p><code>var appName = "Brainy Bytes"</code> stands outside of all functions. Everybody in this package can see it. Out there only the long form with <code>var</code> is allowed.</p>
<p><code>var age int = 12</code>: this is the most detailed form. Name, type, value.</p>
<p><code>var price float64</code>: no value. In many languages this would be dangerous. In Go there is a 0 in it. The next section is about this.</p>
<p><code>city := "Pune"</code>: the short form. Go sees the quotation marks and knows that it is a text. This is what you will write nine times out of ten.</p>
<p>And then the line that newcomers from other languages look at twice: <code>a, b = b, a</code>. Swapping two values. In most languages one needs a third variable for it, just as one needs a third cup in order to swap tea and coffee. Go first looks at everything on the right side, remembers it, and only then puts it in on the left. The output says 4 3.</p>
<p>With <code>%T</code> one can have the type shown. int, float64, string. If you are ever not sure what you have in your hand, print it like this.</p>
<h3>The colon that is missing or is one too many</h3>
<p><code>:=</code> makes a new jar. <code>=</code> puts something new into an old one. If you write <code>x := 5</code> twice in the same place, Go complains that there is nothing new on the left. If you write <code>x = 5</code> without there being an x, it says that it does not know x. Both messages are clear, and in the first week you will see both of them every day.</p>
{versus('Three ways to declare', ['Form', 'Where allowed', 'When to use'], [
    ['var x int', 'Anywhere', 'You want the zero value first'],
    ['var x = 5', 'Anywhere', 'Package level variables'],
    ['x := 5', 'Inside functions only', 'Most local variables']], 'Inside functions, := is the everyday choice.')}
''', kw=['var', 'short variable declaration', ':=', 'type inference', 'swap', 'Printf %T'])

K.lesson('zero', 'Zero values: no garbage, ever', f'''
<h3>The hotel room and the previous guest</h3>
<p>You come into a hotel room. The bed has been made, the bin is empty, there is a clean towel. You do not find the socks of the person who was there before you. That is not a matter of course. Somebody cleaned up.</p>
<p>The memory of a computer is a house with billions of rooms, and they are rented out again and again. In C a program gets the room just as the last one left it. In a new variable there can be 0, or 48,271, or a piece of somebody&rsquo;s password. Programmers have hunted for such errors for weeks, because they only show up on some days.</p>
<p>Go cleans each room before it hands over the key.</p>
{viz('gozero')}
<h3>What clean means for each type</h3>
<p>In the animation you type names and types yourself, and Go shows what is in them. For numbers it is 0. For bool it is false. For text an empty text, so no letters, but still a proper text with which one can do things. For everything that points to something else it is <code>nil</code>, which means &ldquo;to nothing at the moment&rdquo;.</p>
<p>On the side there are the sizes. An int takes 8 bytes, a bool 1, a text 16. You may wonder about the 16. The text itself is not in there. In the jar there is only a slip on which it says where the text lies and how long it is. This is true however long the text is. With a slice it is 24, since a third number is added. We will come back to this in the next section, it explains a great deal.</p>
{table(['Type', 'Zero value', 'Example'], [
    ['int, float64, and all numbers', '0', 'var n int'],
    ['bool', 'false', 'var ok bool'],
    ['string', '"" (empty)', 'var s string'],
    ['pointer, slice, map, channel, func, interface', 'nil', 'var m map[string]int'],
    ['struct', 'every field at its zero value', 'var p Point is {0 0}'],
    ['array', 'every element at its zero value', 'var a [3]int is [0 0 0]']])}
<h3>Useful from the first moment</h3>
<p>The people who made Go turned this into a rule: arrange things in such a way that zero already works. An empty counter is a counter at 0. An empty text builder can be written into straight away. A lock that has just been made is open. You do not have to call any &ldquo;please get ready now&rdquo; first.</p>
<p>There is one exception which everybody falls over once. A map with the zero value nil can be read, but one cannot write into it. The program stops. You have to make a map first with <code>make</code>. If you ever see &ldquo;assignment to entry in nil map&rdquo;, then think of this paragraph.</p>
{note('A nil slice can be appended to and ranged over safely. A nil map can be read, but writing to it panics. Make maps with make or a literal before writing.', 'warn')}
''', kw=['zero value', 'nil', 'default value', 'empty string', 'false'])

K.lesson('types', 'The basic types', f'''
<h3>Which pot for which soup</h3>
<p>For an egg one takes the small pot. For a soup for twenty the large one. If one takes the large one for the egg, it works too, but it takes an age until the water boils. If one takes the small one for the soup, it runs over onto the cooker.</p>
<p>Numbers have pots of different sizes. An int8 has 8 places for zeros and ones. With 8 places one can form 256 different patterns. One half is for negative numbers, the other half for zero and the positive ones. So from −128 to 127. Not one more.</p>
{table(['Type', 'Size', 'Range or meaning'], [
    ['int, uint', '64 bits on 64 bit computers', 'The default whole number type'],
    ['int8, int16, int32, int64', '1, 2, 4, 8 bytes', 'int8 is -128 to 127'],
    ['uint8 (byte), uint16, uint32, uint64', '1, 2, 4, 8 bytes', 'uint8 is 0 to 255'],
    ['float32, float64', '4, 8 bytes', 'About 7 and 15 decimal digits'],
    ['complex64, complex128', '8, 16 bytes', 'Complex numbers'],
    ['bool', '1 byte', 'true or false'],
    ['string', '16 byte header', 'Read only bytes, usually UTF-8 text'],
    ['rune', '4 bytes', 'Same as int32, one Unicode code point']])}
{fx('Range of a signed n bit integer', '-2<sup>n-1</sup> to 2<sup>n-1</sup> - 1', 'int8: -128 to 127. int32: about plus or minus 2.1 billion.', key=True)}
{fx('Range of an unsigned n bit integer', '0 to 2<sup>n</sup> - 1', 'uint8: 0 to 255.', key=True)}
<h3>Working it out by hand</h3>
<p>Take n = 8. 2 to the power of 7 is 128. So the smallest is −128 and the largest is 127. Why one less at the top? Because the zero has to go somewhere, and it takes a place among the positive ones.</p>
<p>Without a sign, uint8, all 256 patterns are available for zero and above. 0 to 255. You know this number from colours. Red 255, green 0, blue 0. Each colour value has precisely one such small pot.</p>
{gorun('limits', """
package main

import (
	"fmt"
	"math"
)

func main() {
	fmt.Println("int8:", math.MinInt8, "to", math.MaxInt8)
	fmt.Println("uint8:", 0, "to", math.MaxUint8)
	fmt.Println("int64 max:", math.MaxInt64)
	var small int8 = 127
	small++
	fmt.Println("127 + 1 in an int8 wraps to", small)
	fmt.Println(0.1+0.2 == 0.3, math.Abs(0.1+0.2-0.3) < 1e-9)
}
""", {9: 'The math package has constants for the limits of every integer type.',
      13: 'small++ adds one. 127 is already the biggest int8.',
      14: 'At run time Go wraps around: 127 + 1 becomes -128. Go does not stop with an error.',
      15: 'Floating point numbers cannot store 0.1 exactly, so compare with a small tolerance.'})}
<h3>When the pot runs over</h3>
<p>The program puts 127 into an int8 and adds 1. The result is −128. No error, no warning. It is like the kilometre counter in an old car that jumps from 999,999 to 000,000.</p>
<p>This is not a funny detail. In 1996 a rocket was lost 37 seconds after take-off because a large number had been put into a pot that was too small for it. A well known video platform had to enlarge its view counter because one song got more views than an int32 can hold, about 2.1 billion.</p>
<p>For you this means: take <code>int</code>. It has 64 places and goes up to nine quintillion. The small pots are for when you have millions of values and every byte counts, or when a file format prescribes it.</p>
<h3>Why 0.1 plus 0.2 is not 0.3</h3>
<p>The last line prints <code>false true</code>. The first is the answer to the question whether 0.1 plus 0.2 is equal to 0.3. No!</p>
<p>Try to write one third as a decimal number. 0.3333, and at some point you stop. It is never quite right. For a computer which calculates with twos one tenth is such a number. It stores the nearest one that it has. The error only shows in the seventeenth place, but <code>==</code> is merciless.</p>
<p>From this there are two rules. Do not compare decimal numbers with <code>==</code>. Ask instead whether they are closer together than a tiny amount. The program does this with <code>math.Abs</code>, and there it says true. And never calculate money with float64. Count paise or cents as whole numbers. A shop that is one paisa out per receipt has a problem with the tax office at the end of the year.</p>
''', kw=['int', 'int64', 'uint8', 'byte', 'rune', 'float64', 'bool', 'string', 'overflow', 'floating point'])

K.lesson('conv', 'Conversions: Go never changes a type for you', f'''
<h3>Changing money at the border</h3>
<p>You come from India with rupees in your pocket and want to buy a coffee in Lisbon. The seller does not silently take the rupees and reckon it up somehow. You go to the counter, change them, get a receipt, and then you pay. It is a bit laborious. But you know precisely what happened to your money.</p>
<p>Some languages change money behind your back. <code>"5" + 3</code> gives &ldquo;53&rdquo; in one and 8 in another. In Go it gives an error. You have to go to the counter yourself.</p>
{gorun('conv', """
package main

import (
	"fmt"
	"strconv"
)

func main() {
	items := 7
	price := 12.5
	total := float64(items) * price
	fmt.Println("total:", total)
	x := 9.99
	fmt.Println("cut off:", int(x))
	s := strconv.Itoa(items) + " items"
	fmt.Println(s)
	n, err := strconv.Atoi("42")
	fmt.Println(n+1, err)
	_, err = strconv.Atoi("forty")
	fmt.Println("error:", err)
}
""", {11: 'float64(items) makes a float64 copy of items, so it can be multiplied by price.',
      14: 'int(x) drops the decimals and gives 9. It does not round. int(9.99) written with a constant would not even compile, because the constant does not fit an int exactly.',
      15: 'strconv.Itoa turns an int into its text form.',
      17: 'strconv.Atoi turns text into an int and also returns an error value.',
      19: 'Text that is not a number gives a non nil error. Always check it.'})}
<h3>What happens at the counter</h3>
<p>There are 7 items, a whole number. The price is 12.5, a decimal number. <code>items * price</code> would be refused. With <code>float64(items)</code> one makes a decimal number out of the 7, and then it works: 87.5.</p>
<p>The type is written like a function. <code>float64(...)</code>, <code>int(...)</code>. It always makes a new value. The original in <code>items</code> stays an int.</p>
<p><code>int(9.99)</code> gives 9. It does not round, it cuts off. This is where some people lose money without noticing it. If you want to round, use <code>math.Round</code> first and then change it.</p>
<h3>From text to number</h3>
<p>If somebody types something into a form, it is text, even if it looks like a number. &ldquo;42&rdquo; is two characters. <code>strconv.Atoi</code> makes 42 out of it. The name is old and comes from C, &ldquo;ASCII to integer&rdquo;. The other direction is called <code>Itoa</code>.</p>
<p>And here you see for the first time something that will accompany you through the whole language. <code>n, err := strconv.Atoi("42")</code>. Two things come back. The result, and an error. With &ldquo;42&rdquo; the error is nil, so nothing went wrong. With &ldquo;forty&rdquo; there is something in it: &ldquo;invalid syntax&rdquo;.</p>
<p>Go does not throw anything at you from behind. It puts the problem into your hand and says, &ldquo;Look at this first.&rdquo; Take a look at it, every time. Chapter 2.6 is about this alone.</p>
{note('string(65) is "A", not "65", because it treats 65 as a Unicode code point. Use strconv.Itoa(65) to get "65". go vet warns about string(int).', 'warn')}
''', kw=['type conversion', 'float64()', 'int()', 'strconv', 'Itoa', 'Atoi', 'string(int)'])

K.lesson('const', 'Constants and iota', f'''
<h3>The number of days in a week</h3>
<p>Some things in a program must never change. The number of days in a week. Pi. How many attempts somebody has with the PIN. If one of them simply stands in the program as a 3, then nobody knows a year later what this 3 is, and whether it is the same as the 3 forty lines further down.</p>
<p>A constant gives the number a name and locks it. If somebody tries to change it, the program is not built.</p>
{gorun('iota', """
package main

import "fmt"

const Pi = 3.14159

type Level int

const (
	Debug Level = iota
	Info
	Warn
	Error
)

const (
	_  = iota
	KB = 1 << (10 * iota)
	MB
	GB
)

func main() {
	fmt.Println(Pi * 2)
	fmt.Println(Debug, Info, Warn, Error)
	fmt.Println(KB, MB, GB)
}
""", {5: 'An untyped constant. It becomes float64 where a float64 is needed.',
      7: 'A new type based on int, used for log levels.',
      10: 'iota is 0 on the first line of the block.',
      11: 'A line with no value repeats the line above with iota one higher, so Info is 1.',
      17: 'The blank identifier skips iota 0.',
      18: '1 shifted left by 10 times iota. iota is 1 here, so KB = 1024.',
      19: 'MB repeats the expression with iota 2: 1 shifted by 20 = 1048576.'})}
<h3>The counter that nobody expects</h3>
<p>In the second block there is a strange word, <code>iota</code>. It is a small counter. In each const block it begins at 0 and goes up by one with each line. In the block with the log levels it only stands in the first line. A line with nothing behind the name repeats the line above it, just with a higher counter. So Debug is 0, Info 1, Warn 2, Error 3.</p>
<p>Think of the numbered tickets in a waiting room. Nobody writes the number by hand. You pull one, and the next person automatically gets the next one. If somebody new is put in between, all of those after it move up by themselves.</p>
<h3>The trick with the sizes</h3>
<p>The third block looks like a riddle, and one can solve it in one minute. The first line throws away the 0, that is what the underscore does. In the second iota is 1. <code>1 &lt;&lt; (10 * 1)</code> means: take a 1 and move it 10 places to the left in the binary system. Each place doubles. 2 to the power of 10 is 1,024. This is a kilobyte.</p>
<p>In the third line there is nothing, so the same formula applies again with iota = 2. 20 places: 1,048,576. A megabyte. With 30 places it is a gigabyte, 1,073,741,824. One formula, three numbers.</p>
{fx('iota in a const block', 'first line 0, then 1, 2, 3 ...', 'It restarts at 0 in every new const block.', key=True)}
<h3>Constants without a type</h3>
<p><code>Pi</code> has no type in the program. Such a constant is like a guest who fits in everywhere. If you use it with a float64, it is one. With a float32 it is one of those. And up to this point it is calculated with far more places than any variable has. Only when it lands in a jar does it get the size of this jar.</p>
''', kw=['const', 'iota', 'enum', 'untyped constant', 'bit shift', 'KB MB GB'])

K.lesson('names', 'Names, scope and exported identifiers', f'''
<h3>The shop and the storeroom</h3>
<p>In a shop there is an area for customers and a door on which it says &ldquo;Staff only&rdquo;. Behind it are the boxes, the kettle, and the list with who still owes money. The customers do not need to see it, and the owner can rearrange things back there without asking anybody.</p>
<p>A package in Go is such a shop. What is in front is decided by a single letter. <code>Println</code> with a capital P: for everybody. <code>println</code> with a small one: only for the staff, so for code in the same package.</p>
<p>There is no public and no private as in other languages. You see it from the name itself, everywhere where it is used. At first this seems odd. After a month you miss it in all the other languages.</p>
<h3>Showing as little as possible</h3>
<p>Begin everything with a small letter. Make it large only when somebody outside really needs it. For what is in the shop window others rely on. You cannot simply take it away again. You can turn the storeroom upside down any evening.</p>
{gorun('scope', """
package main

import "fmt"

var count = 10

func main() {
	fmt.Println("package count:", count)
	count := 1
	if true {
		count := 2
		fmt.Println("inner block:", count)
	}
	fmt.Println("main's count:", count)
}
""", {5: 'Visible everywhere in this package. Lower case, so not exported.',
      9: 'A new variable called count that hides the package one inside main. This is shadowing.',
      11: 'Another new count, only inside the if block.',
      14: 'Back in main, the inner count is gone, so this is 1.'})}
<h3>Three jars with the same name</h3>
<p>In the program there are three variables with the name count. One out in the package, with 10. One in main, with 1. One inside the if block, with 2. Each time it is <code>:=</code>, so a new jar.</p>
<p>The inner one hides the outer one. It is still there, one just does not see it any longer, like a tall person in the cinema in the row in front. As soon as the block with the braces ends, the inner one is gone, and the one behind it can be seen again. This is why at the end it says 1 and not 2.</p>
<p>This is called shadowing. It is allowed, and it is one of the most frequent mistakes in Go. Mostly it happens with <code>err</code>. Somebody writes <code>:=</code> inside an if instead of <code>=</code>, believes that they have set the outer err, and has made a new one that disappears two lines later. If a variable has the wrong value and you swear that you have set it, then look for a colon too many.</p>
{note('Shadowing with := is a classic bug, especially with err. The tool go vet with the shadow analyzer, and linters like golangci-lint, can warn you.', 'warn')}
''', kw=['exported', 'capital letter', 'scope', 'shadowing', 'block', 'package level'])

K.lesson('levels', 'From beginner to expert', f'''
<h3>Where you stand</h3>
{ladder('<p>A variable is a labelled box. Its type says what fits inside.</p>',
        '<p>var and :=, zero values, basic types, conversions, constants and iota.</p>',
        '<p>Untyped constants with arbitrary precision, defined types, overflow behaviour, choosing sizes for memory.</p>',
        '<p>How types are laid out in memory with alignment and padding, and how the compiler treats constants and escape analysis.</p>')}
{grow('Make variables and print them.', 'Pick the right type every time.', 'Reason about memory layout.')}
<h3>A second example: the storeroom of the Ndiaye pharmacy</h3>
<p class="story-note"><em>This story is made up to show the idea. The people in it are not real.</em></p>
<p>Mrs Ndiaye runs a pharmacy in Saint-Louis. Her storeroom is legendary. Each drawer has a label, and on the label there are always two things: what is in it, and of which kind. &ldquo;Paracetamol, tablets.&rdquo; &ldquo;Cough syrup, millilitres.&rdquo;</p>
<p>A new assistant, Ousmane, wants to put 20 tablets in the drawer with the millilitres, because it is just empty. &ldquo;They fit in,&rdquo; he says. &ldquo;Of course they fit in,&rdquo; says Mrs Ndiaye. &ldquo;And tomorrow somebody reads 20 and pours 20 millilitres.&rdquo;</p>
<p>When a new drawer is set up, she writes a 0 on the sheet, even if nothing has arrived yet. Ousmane finds this unnecessary. &ldquo;It is empty anyway.&rdquo; &ldquo;An empty sheet can mean two things,&rdquo; she says. &ldquo;None there. Or, nobody has counted. With a 0 I know.&rdquo;</p>
<p>One day a delivery comes from Portugal, with the weights in pounds. Ousmane is about to add them to the kilos, it is only a number after all. She puts a pencil in his hand. &ldquo;First convert. On paper. So that I can see it tomorrow.&rdquo; He does it, and it annoys him, and in the third line he sees that the supplier had got a decimal point wrong.</p>
<p>With a small box for test strips the counter on the lid has only two places. In a good month they sell 103. On the lid it says 03. She orders more, and more again, until there are 400 strips in the storeroom. After that she buys one with six places. &ldquo;It costs the same,&rdquo; she says. &ldquo;I only saved in the wrong place.&rdquo;</p>
<p>There is a cupboard that customers can reach, with plasters and creams. And there is the storeroom. When a representative wants to rearrange the storeroom with her because it would be more practical for him, she smiles and closes the door. &ldquo;Out here you may say how you would like it. In there it is our business.&rdquo;</p>
<p>At the till there is a jar in which they collect small money for the children&rsquo;s ward. It says &ldquo;Collection&rdquo;. In the storeroom there is a second jar with &ldquo;Collection&rdquo;, for returned bottles. One evening Ousmane puts 5,000 francs from a customer into the one in the storeroom. The next day the till is short, and they search for two hours. &ldquo;Both have the same name,&rdquo; he says. She takes a pen and writes &ldquo;Bottles&rdquo; on the one at the back. &ldquo;Why did you not do that before?&rdquo; &ldquo;Because until yesterday I was the only one who worked here.&rdquo;</p>
<p>In the evening they calculate together. 0.1 grams and 0.2 grams of an active ingredient, weighed on the old scales, and it shows 0.2999. Ousmane wants to throw the scales out. &ldquo;They are fine,&rdquo; says Mrs Ndiaye. &ldquo;Never ask whether it is exactly 0.3. Ask whether it is close enough.&rdquo;</p>
<h3>A wrong belief</h3>
<p>&ldquo;All these types are just bureaucracy, I can do without them.&rdquo; Without them you do not save the thinking. You only move it to a later time. In a language without strict types you find out that there was a text in the variable when the program is already running and somebody is waiting. In Go you find out before you get up to fetch a coffee. The compiler is a colleague who checks every line in half a second, without rolling their eyes.</p>
{task('temp', 'e', 'Convert temperatures', '<p>Convert 37 degrees Celsius to Fahrenheit with F = C times 9 / 5 + 32, using float64, and print it with one decimal place using <code>%.1f</code>.</p>', """
package main

import "fmt"

func main() {
	c := 37
	f := c * 9 / 5 + 32
	fmt.Println(f)
}
""", """
package main

import "fmt"

func main() {
	c := 37.0
	f := c*9/5 + 32
	fmt.Printf("%.1f\\n", f)
}
""", '98.6\n', 'With ints, 37 times 9 / 5 cuts off the decimals. Make c a float64.')}
''', kw=['beginner', 'expert'])

K.lesson('recap', 'Chapter summary', f'''
<p>Go through your kitchen or your bathroom and look for five things that have a label with a unit. Grams, millilitres, pieces. What would happen if the unit was missing? That is a variable without a type.</p>
<p>Then take a pencil: what is the largest number in an int16? 2 to the power of 15 is 32,768, so it is 32,767. And what comes out if one adds 1 to it? If you say −32,768 without hesitating, then you have understood the kilometre counter.</p>
{recap([
    '<b>Declare</b> with var (anywhere) or := (inside functions). The type is fixed for life.',
    '<b>Zero values</b>: 0, false, "" and nil. Never garbage.',
    '<b>Types</b>: int and float64 by default, sized ints, byte is uint8, rune is int32, string is read only bytes.',
    '<b>Conversions</b> are always written by you: float64(n), int(x), strconv.Itoa and Atoi.',
    '<b>Constants</b> are fixed at compile time. iota counts 0, 1, 2 in a const block. Capital letters export names.'],
    'Foundations 2.2: operators, if, for and switch.')}
''', kw=['summary'])

K.quiz('e', 'What is the zero value of a string?', ['nil', 'the empty string ""', '"0"', 'space'], 1, 'Text with nothing in it.', 'Strings start empty, never nil.')
K.quiz('e', 'Where can you use := ?', ['Anywhere', 'Only inside functions', 'Only at package level', 'Only in loops'], 1, 'Short form.', 'Package level declarations need var.')
K.quiz('e', 'What type is x after x := 3.5 ?', ['int', 'float64', 'float32', 'string'], 1, 'Decimal literal.', 'Untyped float constants default to float64.')
K.quiz('e', 'Which name is exported from its package?', ['total', 'Total', '_total', 'tOTAL'], 1, 'Capital first letter.', 'Names starting with an upper case letter are exported.')
K.quiz('m', 'x := 9.99. What does int(x) give?', ['10', '9', '9.99', 'compile error'], 1, 'It cuts.', 'Converting float to int drops the fraction.')
K.quiz('m', 'What is rune an alias for?', ['uint8', 'int32', 'int64', 'string'], 1, 'Unicode code point.', 'rune is int32, byte is uint8.')
K.quiz('m', 'In const ( A = iota B C ) what is C?', ['0', '1', '2', '3'], 2, 'Counts lines.', 'A 0, B 1, C 2.')
K.quiz('m', 'Writing to a nil map does what?', ['Creates it', 'Panics', 'Does nothing', 'Compile error'], 1, 'Reading is fine.', 'assignment to entry in nil map panics.')
K.quiz('h', 'var x int8 = 127, then x++. What is x?', ['128', '-128', '127', 'panic'], 1, 'Two’s complement.', 'Signed integers wrap around at run time.')
K.quiz('h', 'Why does var b byte = 300 fail to compile?', ['byte is text', 'The constant 300 overflows byte (0 to 255)', 'Bytes need make', 'It does compile'], 1, 'Constant overflow.', 'Constant overflow is a compile error, unlike run time overflow.')
K.quiz('h', 'What does string(65) give?', ['"65"', '"A"', 'error', '65'], 1, 'Code point.', 'It converts a code point. Use strconv.Itoa for "65".')
K.quiz('x', 'Interview: why does Go make you write conversions between int and float64?', ['For speed only', 'To avoid silent rounding and truncation bugs, the type of every expression is always clear', 'Because floats are slow', 'Historical accident'], 1, 'Explicit is safer.', 'No implicit numeric conversion means no hidden data loss.')

K.calc('e', 'How many values can a uint8 hold?', '256', '2 to the power 8.', ['8 bits.', '2<sup>8</sup>.', eq('256 values, 0 to 255')], check=256)
K.calc('e', 'What is the largest int16?', '32767', '2 to the 15 minus 1.', ['16 bits, one for the sign.', '2<sup>15</sup> = 32768.', eq('32768 - 1 = 32767')], check=32767)
K.calc('m', 'How many bytes do 1000 float64 values take?', '8000', '8 bytes each.', ['float64 is 8 bytes.', '1000 values.', eq('8000 bytes')], check=8000)
K.calc('m', 'With KB = 1 << 10, what is 1 << 20 divided by KB?', '1024', 'Subtract the exponents.', ['1 << 20 = 1048576.', 'KB = 1024.', eq('1048576 / 1024 = 1024')], check=1024)
K.calc('h', 'An int8 holds 120. You add 10 at run time. What does it hold?', '-126', 'Wrap at 128.', ['120 + 10 = 130.', '130 is past 127, wrap by 256.', eq('130 - 256 = -126')], check=-126)
K.calc('h', 'C = 37 as an int. F = C * 9 / 5 + 32 with integer maths. What is F?', '98', 'Integer division cuts.', ['37 &times; 9 = 333.', '333 / 5 = 66 (cut).', eq('66 + 32 = 98')], check=98)

K.must('Declare', 'var name type = value anywhere, name := value inside functions. Types never change.')
K.must('Zero values', 'Numbers 0, bool false, string "", pointers, slices, maps, channels, funcs and interfaces nil.')
K.must('Types', 'int and float64 by default. byte = uint8, rune = int32. Signed n bit range is -2^(n-1) to 2^(n-1) - 1.')
K.must('Conversions', 'Always explicit: float64(n), int(x) truncates, strconv.Itoa and Atoi for text. string(65) is "A".')
K.must('Constants', 'Fixed at compile time, can be untyped, iota counts from 0 per const block. Capital letter means exported.')

T = K.topic(
    slug='go-basics', topic='go-basics', step=(2, 'The building blocks', 'go-f2', 'Variables, types, control flow, functions, packages and modules.', 'Beginner'),
    title='Variables, types, constants and zero values', short='Variables and types', badge='2.1', minutes=50,
    lead='Make variables with var and :=, learn every basic type and its zero value, convert between types safely, and build enums with const and iota.',
    desc='Go variables, var, short variable declaration, zero value, int, float64, byte, rune, string, bool, conversion, strconv, Itoa, Atoi, constants, iota, exported names, scope, shadowing, overflow',
    summary='var and :=, zero values, basic types, conversions, constants and iota.',
    keywords=['variables', 'zero value', 'types', 'iota', 'conversion'],
    recap='<p>Every Go variable has one type for life and starts at its zero value. Conversions are always written out, and constants with iota make clean enums.</p>',
    added='2026-12-03')
